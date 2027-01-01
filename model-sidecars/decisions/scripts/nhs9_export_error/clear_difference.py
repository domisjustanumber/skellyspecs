"""Items 3 and 4 of "The comparison with the original" in parity.md (ADR-NHS9, ADR-Z8BV), for RF-DETR and LibreYOLO26. numpy only.

It reads the arrays of `full/` and `strict/` beside this script. For each model:
- the effect of the accepted steps: `__accepted_` against `__final_`, in float32, over all images;
- the clear difference: skellytracker, which has the accepted steps, against `__final_`, over the dataset images and over all images.
"""
from pathlib import Path

import numpy as np
from strict_check import MODELS, read, split
from values import compare

D = Path(__file__).parent


def final(model, key):
    """The unchanged values of the original, from the run of the first table."""
    if model.startswith("libre"):
        return split(np.load(D / f"full/{model}.npz")[f"own/{key}"])
    data = np.load(D / f"full/{model.removeprefix('rfdetr-')}.npz")
    scores, chance = data[f"{key}/scores"], 1 / (1 + np.exp(-data[f"{key}/labels"].astype(np.float64)))
    # The run stored the class names. The class index is the column of the logit that gives the score.
    column = [int(np.abs(chance - s).argmin()) % chance.shape[1] for s in scores]
    return {"boxes": data[f"{key}/boxes"], "scores": scores, "classes": np.array(column, int)}


for model in MODELS:
    found = {p: list(read(D / "strict", D / "strict", "group", model, p)) for p in ("fp32", "fp16")}
    effect, _ = compare([(k, final(model, k), v["R"], s) for k, s, _, v in found["fp32"]])
    print(model, "effect of the accepted steps:", ", ".join(f"{kind} {rows[np.isfinite(rows[:, 4]), 4].max():.7f}, {int(np.isinf(rows[:, 4]).sum())} on one side" for kind, rows in effect.items()))
    for precision, where in ((p, w) for p in found for w in ("dataset", "all")):
        items = [item for item in found[precision] if where == "all" or item[0].startswith("coco_")]
        assert where == "all" or len(items) == 13
        raw, clear = compare([(k, final(model, k), v["P"], s) for k, s, _, v in items])
        alone = clear["one_side_ref"] + clear["one_side_got"]
        rows, bad = clear["pairs"] + alone, clear["moved_boxes"] + alone
        means = [float(r[np.isfinite(r[:, 4]), 4].mean()) for kind, r in raw.items() if "score" in kind]
        good = max(means) <= 0.05 and bad <= 0.1 * rows and clear["moved_points"] <= 0.1 * clear["points"]
        print(f"  {precision}, {where} images: {'no clear difference' if good else 'CLEAR DIFFERENCE'}, {bad} of {rows} detections, {clear['moved_points']} of {clear['points']} keypoints, largest score mean {max(means):.5f}")
