"""The RF-DETR files in skellytracker against rfdetr in float32. Run in the .venv of Roboflow-Exporter. argv: size, folder of the reference."""
import os
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [os.environ["ROBOFLOW_EXPORTER"], str(Path(__file__).parent)]
from skellytracker.core.detectors import create_detector  # noqa: E402
from skellytracker.core.detectors.generic.object_detector import decode_objects  # noqa: E402
from skellytracker.core.detectors.processing.pre.preprocess import BatchPreprocessor  # noqa: E402
from skellytracker.core.eps import session  # noqa: E402
from values import report  # noqa: E402

from roboflow_exporter.parity.pairing import pair  # noqa: E402
from roboflow_exporter.sidecar.writer import SOURCE, project_version  # noqa: E402

session.physical_cores = lambda: 2 * int(os.environ["THREADS"])  # a CPU session takes half of it
size, folder = sys.argv[1], Path(sys.argv[2])
data = np.load(folder / f"{size}.npz")
keys = sorted({name.split("/")[0] for name in data.files})
for precision in ("fp32", "fp16"):
    detector = create_detector(f"rfdetr@{SOURCE}=={project_version()}", execution_provider="cpu", size=size, precision=precision,
                               user_root=Path(os.environ["ROBOFLOW_EXPORTER"], "exports"))
    sidecar, batch = detector.sidecar, detector.session.get_inputs()[0].shape[0]
    preprocessor = BatchPreprocessor(sidecar, size, precision)
    outputs = [spec.name for spec in sidecar.outputs]
    items, old, inputs = {"export": [], "chain": []}, {"export": [], "chain": []}, []
    for key in keys:
        item = {name: data[f"{key}/{name}"] for name in ("image", "input", "boxes", "scores", "names")}
        tensors, geometries = preprocessor.preprocess([item["image"]])
        inputs.append(float(np.abs(tensors[0] - item["input"]).max()))
        fed = np.repeat(item["input"][None], batch, axis=0).astype(np.float32)
        raw = dict(zip(outputs, detector.session.run(outputs, {sidecar.input.name: fed}), strict=True))
        height, width = item["image"].shape[:2]
        scale = (item["input"].shape[2] / width, item["input"].shape[1] / height)
        ref = {"boxes": item["boxes"], "scores": item["scores"], "classes": item["names"]}
        for part, found in (("export", decode_objects(raw, sidecar, detector.decode, geometries)[0]), ("chain", detector.detect([item["image"]])[0])):
            got = {"boxes": found.boxes, "scores": found.scores, "classes": np.array([detector.classes[i] for i in found.class_indices], dtype="U32")}
            items[part].append((key, ref, got, scale))
            old[part].append(pair(*((s["boxes"], s["scores"], s["classes"].tolist()) for s in (ref, got)), np.tile(scale, 2)))
    for part in items:
        report(items[part], folder, f"rfdetr-{size}.{precision}-{part}", batch=batch, largest_input=max(inputs), cpu_threads=detector.session.get_session_options().intra_op_num_threads,
               old_pairing={"box": max(o.box for o in old[part]), "score": max(o.score for o in old[part]), "unpaired": [x for o in old[part] for x in o.unpaired]})
