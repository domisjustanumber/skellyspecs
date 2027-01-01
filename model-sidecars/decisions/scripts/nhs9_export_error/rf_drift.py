"""rfdetr in float16 against itself in float32, on the tensors of reference.py. Run in export_env. argv: size, folder of the reference.

Two float16 modes: `cast` is the mode of R47F_precision_floor.py (model.to(float16)). `library` is rfdetr's own
`inference(compile=False, dtype="float16")`.
"""
import os
import sys
from pathlib import Path

import numpy as np
import torch

sys.path[:0] = [os.environ["ROBOFLOW_EXPORTER"], str(Path(__file__).parent)]
from values import report  # noqa: E402

from roboflow_exporter.families.rfdetr.upstream import load  # noqa: E402
from roboflow_exporter.parity.pairing import pair  # noqa: E402

torch.set_num_threads(int(os.environ["THREADS"]))
size, folder = sys.argv[1], Path(sys.argv[2])
data = np.load(folder / f"{size}.npz")
keys = sorted({name.split("/")[0] for name in data.files})
model = load(size, Path.home() / ".roboflow/models")


def decode(outputs, image):
    found = model.model.postprocess({k: outputs[k].float() for k in ("pred_boxes", "pred_logits")}, torch.tensor([image.shape[:2]]), score_threshold=0.5)[0]
    return {"boxes": found["boxes"].numpy(), "scores": found["scores"].numpy(), "classes": found["labels"].numpy()}


predictor = model.inference(compile=False, dtype="float16")
taken = {}
names = {"cast": {}, "library": {}}
base = {}
for key in keys:
    image = data[f"{key}/image"]
    base[key] = decode({"pred_boxes": torch.from_numpy(data[f"{key}/dets"])[None], "pred_logits": torch.from_numpy(data[f"{key}/labels"])[None]}, image)
    order = np.argsort(-base[key]["scores"], kind="stable")
    assert np.array_equal(np.sort(base[key]["scores"]), np.sort(data[f"{key}/scores"])), key  # the same decode as predict()
    found = predictor.predict(np.ascontiguousarray(image[..., ::-1]), threshold=0.5, include_source_image=False)
    names["library"][key] = {"boxes": found.xyxy, "scores": found.confidence, "classes": np.asarray(found.data.get("class_name", []), dtype="U32")}
network = model.model.model.eval().to(torch.float16)
for key in keys:
    with torch.no_grad():
        names["cast"][key] = decode(network(torch.from_numpy(data[f"{key}/input"])[None].to(torch.float16)), data[f"{key}/image"])
for mode, got in names.items():
    items, old = [], []
    for key in keys:
        height, width = data[f"{key}/image"].shape[:2]
        side_h, side_w = data[f"{key}/input"].shape[1:]
        ref = base[key] if mode == "cast" else {"boxes": data[f"{key}/boxes"], "scores": data[f"{key}/scores"], "classes": data[f"{key}/names"]}
        scale = (side_w / width, side_h / height)
        items.append((key, ref, got[key], scale))
        old.append(pair(*((s["boxes"], s["scores"], s["classes"].tolist()) for s in (ref, got[key])), np.tile(scale, 2)))
    report(items, folder, f"rfdetr-{size}.drift-{mode}", old_pairing={"box": max(o.box for o in old), "score": max(o.score for o in old), "unpaired": [x for o in old for x in o.unpaired]})
