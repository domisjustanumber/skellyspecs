"""The LibreYOLO26 files in skellytracker against LibreYOLO in float32. Run in the .venv of LibreYOLO-Exporter. argv: family, size, folder, [drift].

With `drift`, it compares LibreYOLO in float16 with itself in float32, and runs no ONNX file.
"""
import os
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [os.environ["LIBREYOLO_EXPORTER"], str(Path(__file__).parent)]
from values import report  # noqa: E402

from libreyolo_exporter.families import BATCH, FIELDS, MIN_SCORE, POINT_FIELDS, load_family, sidecar_path  # noqa: E402
from libreyolo_exporter.parity.host import compare_size, match, open_detector, rows_of  # noqa: E402

ROOT = Path(os.environ["LIBREYOLO_EXPORTER"])
family, size, folder = load_family(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
data = np.load(folder / f"{family.MODEL_ID}-{size}.npz")
names, side = [key.removeprefix("own/") for key in data.files if key.startswith("own/")], float(data["side"])


def split(rows):
    found = {"boxes": rows[:, :4], "scores": rows[:, 4], "classes": rows[:, 5].astype(int)}
    if rows.shape[1] > len(FIELDS):
        points = rows[:, len(FIELDS) :].reshape(len(rows), (rows.shape[1] - len(FIELDS)) // len(POINT_FIELDS), len(POINT_FIELDS))
        found |= {"points": points[..., :2], "point_scores": points[..., 2]}
    return found


def write(got, kind, name, **extra):
    """`kind` names the reference: `own` or `sidecar`. `old` is the pairing of host.py, for the numbers of the intake."""
    items, old = [], []
    for picture in names:
        ref, (height, width, new_h, new_w) = data[f"{kind}/{picture}"], data[f"shape/{picture}"].tolist()
        one = side / max(height, width)
        items.append((picture, split(ref), split(got[picture]), (one, one) if kind == "own" else (new_w / width, new_h / height)))
        old.append(match(ref, got[picture], one))
    report(items, folder, f"{family.MODEL_ID}-{size}.{name}", old_pairing={key: (max if key in ("pixels", "score") else sum)(o[key] for o in old) for key in old[0]}, **extra)


if "drift" in sys.argv:
    half = np.load(folder / f"{family.MODEL_ID}-{size}.half.npz")
    for kind in ("own", "sidecar"):
        write({picture: half[f"{kind}/{picture}"] for picture in names}, kind, f"drift-{kind}")
    sys.exit()

import cv2  # noqa: E402
from skellytracker.core.detectors.processing.pre.preprocess import BatchPreprocessor  # noqa: E402
from skellytracker.core.eps import session  # noqa: E402
from skellytracker.core.model_spec.loader import load_sidecar  # noqa: E402

session.physical_cores = lambda: 2 * int(os.environ["THREADS"])  # a CPU session takes half of it
sidecar = load_sidecar(sidecar_path(family, ROOT / "exports"), ROOT / "exports")
images = {picture: cv2.imread(str(ROOT / "temp/pictures" / picture), cv2.IMREAD_COLOR) for picture in names}
for precision in ("fp32", "fp16"):
    detector, _ = open_detector(sidecar, ROOT / "exports", family, size, precision, "cpu", BATCH)
    preprocessor, got, inputs = BatchPreprocessor(sidecar, size, precision), {}, 0.0
    for start in range(0, len(names), BATCH):
        group = names[start : start + BATCH]
        tensors, _ = preprocessor.preprocess([images[picture] for picture in group])
        inputs = max([inputs, *(float(np.abs(tensors[i] - data[f"input/{picture}"]).max()) for i, picture in enumerate(group))])
        for picture, found in zip(group, detector.detect([images[picture] for picture in group], min_score=MIN_SCORE), strict=True):
            got[picture] = rows_of(found)
    recorded = compare_size(detector, ROOT / "temp/parity-0.25" / f"{family.MODEL_ID}-{size}.npz", ROOT / "temp/pictures", BATCH)
    for kind in ("own", "sidecar"):
        write(got, kind, f"{precision}-{kind}", largest_input=inputs, cpu_threads=detector.session.get_session_options().intra_op_num_threads, host_py=recorded)
