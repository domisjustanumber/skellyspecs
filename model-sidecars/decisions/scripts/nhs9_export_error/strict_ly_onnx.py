"""skellytracker against `final_limit` (ADR-NHS9), LibreYOLO26, ONNX side. Run in the .venv of LibreYOLO-Exporter. argv: family, size, out, role [layout]. Roles and layouts as in strict_rf_onnx.py."""
import os, sys
from pathlib import Path
import cv2, numpy as np
from skellytracker.core.detectors.generic.inference import run_batches
from skellytracker.core.eps import session
from skellytracker.core.model_spec.loader import load_sidecar
sys.path.insert(0, os.environ["LIBREYOLO_EXPORTER"])
from libreyolo_exporter.families import BATCH, load_family, sidecar_path
from libreyolo_exporter.parity.host import open_detector, rows_of
ROOT, D = Path(os.environ["LIBREYOLO_EXPORTER"]), Path(__file__).parent
session.physical_cores = lambda: 2 * int(os.environ["THREADS"])
family, size, out, role, layout = load_family(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), sys.argv[4], (sys.argv[5:] or ["group"])[0]
out.mkdir(parents=True, exist_ok=True)
data = np.load(D / f"full/{family.MODEL_ID}-{size}.npz")
names = [k.removeprefix("own/") for k in data.files if k.startswith("own/")]
sidecar, arrays = load_sidecar(sidecar_path(family, ROOT / "exports"), ROOT / "exports"), {}
images = [cv2.imread(str(ROOT / "temp/pictures" / n), cv2.IMREAD_COLOR) for n in names]
tensors = np.stack([data[f"input/{n}"] for n in names])  # of LibreYOLO. That of skellytracker is equal in each bit
calls = [list(range(len(names)))] if layout == "group" else [[i] for i in range(len(names))]
for precision in ("fp32", "fp16"):
    detector, _ = open_detector(sidecar, ROOT / "exports", family, size, precision, "cpu", BATCH)
    assert detector.session.get_session_options().intra_op_num_threads == int(os.environ["THREADS"])
    for call in calls:
        if role == "author":
            arrays |= {f"{names[i]}/{precision}": row for i, row in zip(call, run_batches(detector.session, sidecar, tensors[call])["detections"])}
        else:
            for limit, tag in ((None, ""), (0.1, "/low")):
                arrays |= {f"{names[i]}/{precision}{tag}": rows_of(f) for i, f in zip(call, detector.detect([images[i] for i in call], min_score=limit))}
np.savez(out / f"{family.MODEL_ID}-{size}.{role}-{layout}.npz", **arrays)
