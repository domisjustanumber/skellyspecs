"""The score of RF-DETR: which calculation of the sigmoid gives which bits, and what each way to make the two sides equal does to the check.

Run in export_env. The package uses float32(1) / (float32(1) + np.exp(-x)) in numpy, rfdetr uses torch.sigmoid. THREADS gives the number of threads.
"""
import os, sys
from pathlib import Path
import numpy as np, torch, onnx
import onnxruntime as ort
from onnx import TensorProto, helper
from values import pairs

torch.set_num_threads(int(os.environ["THREADS"]))
D = Path(__file__).parent
graph = helper.make_graph([helper.make_node("Sigmoid", ["x"], ["y"])], "g", [helper.make_tensor_value_info("x", TensorProto.FLOAT, [None, None])], [helper.make_tensor_value_info("y", TensorProto.FLOAT, [None, None])])
session = ort.InferenceSession(helper.make_model(graph, opset_imports=[helper.make_opsetid("", 20)], ir_version=9).SerializeToString(), providers=["CPUExecutionProvider"])
WAYS = {
    "torch.sigmoid": lambda x: torch.from_numpy(x).sigmoid().numpy(),
    "numpy float32 (skellytracker)": lambda x: np.float32(1) / (np.float32(1) + np.exp(-x)),
    "torch float32, written out": lambda x: (1 / (1 + torch.exp(-torch.from_numpy(x)))).numpy(),
    "float64, then float32": lambda x: (1 / (1 + np.exp(-x.astype(np.float64)))).astype(np.float32),
    "float64": lambda x: 1 / (1 + np.exp(-x.astype(np.float64))),
    "ONNX Sigmoid": lambda x: session.run(None, {"x": x})[0],
}
total = {}
for size in ("nano", "small", "medium", "large"):
    path = D / f"strict/rfdetr-{size}.upstream-group.npz"
    if not path.exists(): continue
    up, au, rev = np.load(path), np.load(D / f"strict/rfdetr-{size}.author-group.npz"), np.load(D / f"strict/rfdetr-{size}.reviewer-group.npz")
    keys = sorted(n.removesuffix("/shape") for n in up.files if n.endswith("/shape"))
    for precision in ("fp32", "fp16"):
        worst = {}
        for key in keys:
            a, r = au[f"{key}/{precision}/labels"], up[f"{key}/ref_logits"]
            made = {n: (f(a), f(r)) for n, f in WAYS.items()}
            keep = (made["float64"][0] > 0.5)
            ulp = np.spacing(made["torch.sigmoid"][0][keep])
            for n, (e, _) in made.items():
                t = total.setdefault(n, [0, 0, 0.0, 0.0])
                gap = np.abs(e[keep].astype(float) - made["torch.sigmoid"][0][keep].astype(float))
                t[0] += int((gap != 0).sum()); t[1] += int(keep.sum())
                if keep.any(): t[2], t[3] = max(t[2], gap.max()), max(t[3], (gap / ulp).max())
            # the package gives the numpy bits for its own rows
            have = np.sort(rev[f"{key}/{precision}/scores"]); want = np.sort(made["numpy float32 (skellytracker)"][0][made["numpy float32 (skellytracker)"][0] > 0.5])
            assert len(have) == len(want) and np.array_equal(have.astype(np.float32), want), (size, precision, key)
            # the logit of each final row of the original, and the pairs of the gate (the two files can give an object in another slot)
            sides = [{n: up[f"{key}/{s}/{n}"] for n in ("boxes", "scores", "classes")} for s in ("ref", precision)]
            slot = [[np.flatnonzero((made["torch.sigmoid"][1 - i] == score) & (np.arange(a.shape[1]) == c))[0] for score, c in zip(s["scores"], s["classes"])] for i, s in enumerate(sides)]
            couples = pairs(*({k: v.astype(float) if k == "boxes" else v for k, v in s.items()} for s in sides))
            left, right = [slot[0][i] for i, _, _ in couples], [slot[1][j] for _, j, _ in couples]
            for name, (package, reference) in {
                "today: torch in the reference, numpy in skellytracker": ("numpy float32 (skellytracker)", "torch.sigmoid"),
                "skellytracker in float64, then float32": ("float64, then float32", "torch.sigmoid"),
                "the written-out numpy formula in the reference too": ("numpy float32 (skellytracker)", "numpy float32 (skellytracker)"),
                "float64, then float32, on both sides": ("float64, then float32", "float64, then float32"),
            }.items():
                if couples:
                    ref = made[reference][1].flat[left].astype(float)
                    w = worst.setdefault(name, [0.0, 0.0])
                    w[0] = max(w[0], np.abs(made[reference][0].flat[right].astype(float) - ref).max())
                    w[1] = max(w[1], np.abs(made[package][0].flat[right].astype(float) - ref).max())
        for name, (limit, value) in worst.items():
            print(f"{size} {precision} | {name} | limit {limit:.9g} | skellytracker {value:.9g} | over by {value - limit:.3g} | {'pass' if value <= limit else 'FAIL'}")
print()
for n, (different, count, gap, steps) in total.items():
    print(f"{n}: {different} of {count} scores above 0.5 are not equal to torch.sigmoid, largest {gap:.3g}, {steps:.1f} float32 steps")
