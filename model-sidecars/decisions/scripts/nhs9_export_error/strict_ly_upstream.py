"""skellytracker against `final_limit` (ADR-NHS9), LibreYOLO26, upstream side. Run in export-env. argv: family, size, out, [layout].

The postprocess of LibreYOLO with the scale of the sidecar (the change of libre_reference.py), on the raw outputs of LibreYOLO in float32 and on the rows of the ONNX file.
"""
import os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, os.environ["LIBREYOLO_EXPORTER"])
from libreyolo_exporter.export.convert import go_offline
go_offline()
import torch
from libreyolo.postprocess import libreyolo26 as post
from libreyolo_exporter.export.checkpoint import build_network, read_checkpoint
from libreyolo_exporter.export.compare import Original, read_picture
from libreyolo_exporter.families import FIELDS, MIN_SCORE, POINT_FIELDS, load_family
ROOT, D = Path(os.environ["LIBREYOLO_EXPORTER"], "temp"), Path(__file__).parent
torch.set_num_threads(int(os.environ["THREADS"]))
family, size, out, layout = load_family(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), (sys.argv[4:] or ["group"])[0]
checkpoint = read_checkpoint(ROOT / "checkpoints" / family.CHECKPOINTS[size][0])
original = Original(checkpoint, build_network(checkpoint))
network, undo = original.network, post._undo
data = np.load(out / f"{family.MODEL_ID}-{size}.author-{layout}.npz")


def resized(input_size, original_size):
    _, left, top, _ = undo(input_size, original_size)
    _, new_h, new_w, _, _ = post.letterbox_shape(original_size[1], original_size[0], input_size, input_size)
    return 1.0, left, top, (new_w, new_h)


def from_rows(rows):
    """The ONNX rows as the raw outputs of LibreYOLO: the boxes, the scores of each class, and the keypoints and the quality of a pose model."""
    rows = torch.from_numpy(rows)[None]
    scores = torch.zeros(1, rows.shape[1], len(checkpoint.classes)).scatter(2, rows[..., 5:6].long(), rows[..., 4:5])
    pose = [rows[..., len(FIELDS):].reshape(1, rows.shape[1], -1, len(POINT_FIELDS)), rows[..., 4:5]] if checkpoint.task == "pose" else []
    return rows[..., :4], scores, *pose


post._undo = resized
cached = {}
for variant in (layout, "exact") if checkpoint.task == "pose" else (layout,):
    # `exact`: the score of a pose row is the class score itself (ADR-D3TV item 3). `Original.detect` gets it as score ** (1 - w) * score ** w in float32, which rounds.
    if variant == "exact":
        post.QUALITY_WEIGHT["pose"][size] = 0.0
    arrays = {}
    for name in sorted({n.rsplit("/", 1)[0] for n in data.files}):
        image = read_picture(ROOT / "pictures" / name)
        height, width = image.shape[:2]
        _, new_h, new_w, _, _ = post.letterbox_shape(height, width, original.side, original.side)
        raw = cached.setdefault(name, [])
        original.network = lambda x: raw or raw.extend(network(x)) or raw
        sources = {"ref": original.network, **{p: (lambda _, r=from_rows(data[f"{name}/{p}"]): r) for p in ("fp32", "fp16")}}
        for source, run in sources.items():
            original.network = lambda x, run=run: tuple(run(x))
            for limit, tag in ((MIN_SCORE, ""), (0.1, "/low")):
                rows = original.detect(image, limit)
                for axis, factor in enumerate((width / new_w, height / new_h)):
                    rows[:, [axis, axis + 2, *range(len(FIELDS) + axis, rows.shape[1], len(POINT_FIELDS))]] *= factor
                arrays[f"{name}/{source}{tag}"] = rows.astype(np.float32)  # the dtype of a final array
        arrays[f"{name}/shape"] = np.array([height, width, new_h, new_w, original.side])
    np.savez(out / f"{family.MODEL_ID}-{size}.upstream-{variant}.npz", **arrays)
