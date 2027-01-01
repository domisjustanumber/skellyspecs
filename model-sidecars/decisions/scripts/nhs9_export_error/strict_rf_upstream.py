"""skellytracker against `final_limit` (ADR-NHS9), RF-DETR, upstream side. Run in export_env. argv: size, out, [layout]. rfdetr in float32 on our tensor, and its decode on the ONNX outputs."""
import os, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, os.environ["ROBOFLOW_EXPORTER"])
from roboflow_exporter.families.rfdetr.upstream import load
torch.set_num_threads(int(os.environ["THREADS"]))
D, size, out, layout = Path(__file__).parent, sys.argv[1], Path(sys.argv[2]), (sys.argv[3:] or ["group"])[0]
data, theirs = np.load(out / f"rfdetr-{size}.author-{layout}.npz"), np.load(D / f"full/{size}.npz")
model = load(size, Path.home() / ".roboflow/models")
network = model.model.model.eval()
arrays = {}
STD = np.array([0.229, 0.224, 0.225])[:, None, None] * 255
for key in sorted({n.split("/")[0] for n in data.files}):
    image, tensor = theirs[f"{key}/image"], data[f"{key}/input"]
    with torch.no_grad():
        raw = network(torch.from_numpy(tensor)[None])
    sources = {"ref": raw, **{p: {"pred_boxes": torch.from_numpy(data[f"{key}/{p}/dets"])[None], "pred_logits": torch.from_numpy(data[f"{key}/{p}/labels"])[None]} for p in ("fp32", "fp16")}}
    for name, outputs in sources.items():
        for limit, tag in ((0.5, ""), (0.3, "low/")):
            found = model.model.postprocess({k: outputs[k] for k in ("pred_boxes", "pred_logits")}, torch.tensor([image.shape[:2]]), score_threshold=limit)[0]
            arrays |= {f"{key}/{name}/{tag}{a}": found[b].numpy() for a, b in (("boxes", "boxes"), ("scores", "scores"), ("classes", "labels"))}
    arrays[f"{key}/ref_logits"] = raw["pred_logits"][0].numpy()
    arrays[f"{key}/shape"] = np.array([*image.shape[:2], *tensor.shape[1:]])
    arrays[f"{key}/pixel"] = np.abs((tensor.astype(np.float64) - theirs[f"{key}/input"]) * STD).max()
np.savez(out / f"rfdetr-{size}.upstream-{layout}.npz", **arrays)
