"""LibreYOLO on the 19 pictures. Run in export-env. argv: family, size, out folder, [half].

The rows come from `Original.detect` of the exporter: the decode of LibreYOLO with the two facts of ADR-D3TV. `own` is LibreYOLO as it is.
`sidecar` starts from the same raw outputs, and changes one step: each axis has its own scale, from the rounded size. For this, `_undo` of
LibreYOLO gives the scale 1 and the limits of the resized picture, and the result is then multiplied by source size / resized size.
"""
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.environ["LIBREYOLO_EXPORTER"])
from libreyolo_exporter.export.convert import go_offline  # noqa: E402

go_offline()
import torch  # noqa: E402
from libreyolo.postprocess import libreyolo26 as post  # noqa: E402

from libreyolo_exporter.export.checkpoint import build_network, read_checkpoint  # noqa: E402
from libreyolo_exporter.export.compare import Original, prepare, read_picture  # noqa: E402
from libreyolo_exporter.families import FIELDS, MIN_SCORE, POINT_FIELDS, load_family  # noqa: E402
from libreyolo_exporter.parity.upstream import pictures  # noqa: E402

torch.set_num_threads(int(os.environ["THREADS"]))
ROOT = Path(os.environ["LIBREYOLO_EXPORTER"], "temp")
family, size, out, half = load_family(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), "half" in sys.argv
checkpoint = read_checkpoint(ROOT / "checkpoints" / family.CHECKPOINTS[size][0])
original = Original(checkpoint, build_network(checkpoint))
network, undo = original.network, post._undo
if half:
    network.half()
raw = []


def run(x):
    raw[:] = network(x.half() if half else x)
    return tuple(raw)


def resized(input_size, original_size):
    _, left, top, _ = undo(input_size, original_size)
    _, new_h, new_w, _, _ = post.letterbox_shape(original_size[1], original_size[0], input_size, input_size)
    return 1.0, left, top, (new_w, new_h)


arrays = {}
for path in pictures(ROOT / "pictures"):
    image = read_picture(path)
    original.network = run
    own = original.detect(image, MIN_SCORE)
    kept = tuple(raw)
    original.network = lambda _, kept=kept: kept
    assert np.array_equal(original.detect(image, MIN_SCORE), own)
    post._undo = resized
    same = original.detect(image, MIN_SCORE)
    post._undo = undo
    height, width = image.shape[:2]
    _, new_h, new_w, _, _ = post.letterbox_shape(height, width, original.side, original.side)
    for axis, factor in enumerate((width / new_w, height / new_h)):
        same[:, [axis, axis + 2, *range(len(FIELDS) + axis, same.shape[1], len(POINT_FIELDS))]] *= factor
    assert np.array_equal(own[:, 4:6], same[:, 4:6])
    arrays |= {f"own/{path.name}": own, f"sidecar/{path.name}": same, f"input/{path.name}": prepare(image, original.side),
               f"shape/{path.name}": np.array([height, width, new_h, new_w])}
out.mkdir(parents=True, exist_ok=True)
np.savez(out / f"{family.MODEL_ID}-{size}{'.half' if half else ''}.npz", side=original.side, **arrays)
print(family.MODEL_ID, size, "half" if half else "float32", sum(len(v) for k, v in arrays.items() if k.startswith("own/")), "detections", flush=True)
