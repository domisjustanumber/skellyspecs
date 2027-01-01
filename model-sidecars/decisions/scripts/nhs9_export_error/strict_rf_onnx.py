"""skellytracker against `final_limit` (ADR-NHS9), RF-DETR, ONNX side. Run in the .venv of Roboflow-Exporter. argv: size, out, role [layout].

`author`: our tensor of each picture, and the ONNX outputs on it. `reviewer`: skellytracker on the pictures. Each role has its own process.
Layout `group` (default): the pictures of the list in groups of the batch. `single`: one picture in each call.
"""
import os, sys
from pathlib import Path
import numpy as np
from skellytracker.core.detectors import create_detector
from skellytracker.core.detectors.generic.inference import run_batches
from skellytracker.core.detectors.processing.pre.preprocess import BatchPreprocessor
from skellytracker.core.eps import session
sys.path.insert(0, os.environ["ROBOFLOW_EXPORTER"])
from roboflow_exporter.sidecar.writer import SOURCE, project_version

D = Path(__file__).parent
session.physical_cores = lambda: 2 * int(os.environ["THREADS"])
size, out, role, layout = sys.argv[1], Path(sys.argv[2]), sys.argv[3], (sys.argv[4:] or ["group"])[0]
out.mkdir(parents=True, exist_ok=True)
data = np.load(D / f"full/rfdetr-{size}.npz" if (D / f"full/rfdetr-{size}.npz").exists() else D / f"full/{size}.npz")
keys = sorted({n.split("/")[0] for n in data.files})
images = [data[f"{k}/image"] for k in keys]
calls = [images] if layout == "group" else [[i] for i in images]
arrays = {}
for precision in ("fp32", "fp16"):
    detector = create_detector(f"rfdetr@{SOURCE}=={project_version()}", execution_provider="cpu", size=size, precision=precision,
                               user_root=Path(os.environ["ROBOFLOW_EXPORTER"], "exports"))
    assert detector.session.get_session_options().intra_op_num_threads == int(os.environ["THREADS"])
    if role == "author":
        tensors = BatchPreprocessor(detector.sidecar, size, precision).preprocess(images)[0].copy()
        if precision == "fp32": arrays |= {f"{k}/input": t for k, t in zip(keys, tensors)}
        else: assert all(np.array_equal(arrays[f"{k}/input"], t) for k, t in zip(keys, tensors))
        parts = [run_batches(detector.session, detector.sidecar, tensors)] if layout == "group" else [run_batches(detector.session, detector.sidecar, t[None]) for t in tensors]
        for name in parts[0]:
            arrays |= {f"{k}/{precision}/{name}": row for k, row in zip(keys, np.concatenate([p[name] for p in parts]))}
    else:
        for limit, tag in ((None, ""), (0.3, "low/")):  # `low` only finds the row that one side does not keep
            found = [f for call in calls for f in detector.detect(call, min_score=limit)]
            for k, f in zip(keys, found):
                arrays |= {f"{k}/{precision}/{tag}boxes": f.boxes, f"{k}/{precision}/{tag}scores": f.scores, f"{k}/{precision}/{tag}classes": f.class_indices}
np.savez(out / f"rfdetr-{size}.{role}-{layout}.npz", **arrays)
