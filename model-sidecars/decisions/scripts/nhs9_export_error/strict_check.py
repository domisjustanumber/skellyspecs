"""skellytracker against `final_limit`, with no margin (ADR-NHS9). argv: author/upstream folder, reviewer folder, reviewer layout, [exact]. Needs only numpy.

Limit: the decode of the original on the ONNX outputs (E) against the original (R), largest value, and for the score also a row that only one side keeps.
Measured: skellytracker on the picture (P) against R. A coordinate has the rounding allowance; a score has none.
"""
import json, sys
from pathlib import Path
import numpy as np
from values import KINDS, compare, iou

D = Path(__file__).parent
UPSTREAM = (sys.argv[4:] or ["group"])[0]  # `exact`: see strict_ly_upstream.py
MODELS = [f"rfdetr-{s}" for s in ("nano", "small", "medium", "large")] + [f"libreyolo26{k}-{s}" for k in ("", "-coco17") for s in ("n", "s", "m", "l", "xl")]


def split(rows):
    found = {"boxes": rows[:, :4], "scores": rows[:, 4], "classes": rows[:, 5].astype(int)}
    if rows.shape[1] > 6:
        points = rows[:, 6:].reshape(len(rows), (rows.shape[1] - 6) // 3, 3)
        found |= {"points": points[..., :2], "point_scores": points[..., 2]}
    return found


def read(author, reviewer, layout, model, precision):
    """(key, scale, {R, E, P and their `low` sets}) for each picture."""
    up, pack = np.load(author / f"{model}.upstream-{UPSTREAM}.npz"), np.load(reviewer / f"{model}.reviewer-{layout}.npz")
    for key in sorted(n.removesuffix("/shape") for n in up.files if n.endswith("/shape")):
        shape = up[f"{key}/shape"]
        get = (lambda d, s, low: {n: d[f"{key}/{s}/{'low/' if low else ''}{n}"] for n in ("boxes", "scores", "classes")}) if model.startswith("rf") else \
              (lambda d, s, low: split(d[f"{key}/{s}{'/low' if low else ''}"]))
        scale = (shape[3] / shape[1], shape[2] / shape[0]) if model.startswith("rf") else (shape[3] / shape[1], shape[2] / shape[0])
        side = int(max(shape[2:4])) if model.startswith("rf") else int(shape[4])
        yield key, scale, side, {n + ("_low" if low else ""): get(d, s, low) for n, d, s in (("R", up, "ref"), ("E", up, precision), ("P", pack, precision)) for low in (False, True)}


def one_side(items, a, b):
    """Each row that only one of two sides keeps: key, its side, score, score of the same row of the other side below the threshold (or None), IoU."""
    raw, _ = compare([(k, v[a], v[b], s) for k, s, _, v in items])
    found = []
    for image, i, j, _, value in raw["box"]:
        if np.isinf(value):
            key, _, _, v = items[int(image)]
            mine, other, row = (a, b, int(i)) if i >= 0 else (b, a, int(j))
            low = v[other + "_low"]
            over = iou(np.asarray(v[mine]["boxes"][row : row + 1], float), np.asarray(low["boxes"], float))[0] * (np.asarray(low["classes"]) == v[mine]["classes"][row])
            best = int(over.argmax()) if len(over) else None
            partner = float(low["scores"][best]) if best is not None and over[best] > 0.9 else None
            found.append({"picture": key, "side": mine, "score": float(v[mine]["scores"][row]), "other": partner, "iou": float(over.max()) if len(over) else 0.0})
    return raw, found


def check(author, reviewer, layout, model, precision):
    items = list(read(author, reviewer, layout, model, precision))
    minimum = 0.5 if model.startswith("rf") else 0.25
    allowance = float(np.spacing(np.float32(items[0][2])))
    (limit_raw, limit_alone), (raw, alone) = one_side(items, "R", "E"), one_side(items, "R", "P")
    result = {"model": model, "precision": precision, "one_side_limit": limit_alone, "one_side": alone, "allowance": allowance, "kinds": {}}
    for kind in KINDS:
        if kind not in raw: continue
        at = np.where(np.isfinite(limit_raw[kind][:, 4]), limit_raw[kind][:, 4], -1)
        limit = at.max()
        if kind == "row_score":
            limit = max([limit, *(abs(x["score"] - x["other"]) for x in limit_alone if x["other"] is not None)])
        v = np.where(np.isfinite(raw[kind][:, 4]), raw[kind][:, 4], -1)
        room = limit + (allowance if kind in ("box", "keypoint") else 0)
        result["kinds"][kind] = {"limit": float(limit), "room": float(room), "value": float(v.max()), "ratio": float(v.max() / room), "over": int((v > room).sum()), "excess": float(v.max() - room), "count": len(v)}
    score_limit = result["kinds"]["row_score"]["limit"]
    for x in alone:
        x["passes"] = abs(x["score"] - minimum) <= score_limit
    result["pass"] = all(not k["over"] for k in result["kinds"].values()) and all(x["passes"] for x in alone)
    direct, _ = compare([(k, v["E"], v["P"], s) for k, s, _, v in items])
    result["package_against_E"] = {k: float(direct[k][:, 4].max()) for k in direct}
    return result


if __name__ == "__main__":
    author, reviewer, layout = D / sys.argv[1], D / sys.argv[2], sys.argv[3]
    done = []
    for model in MODELS:
        for precision in ("fp32", "fp16"):
            if (reviewer / f"{model}.reviewer-{layout}.npz").exists() and (author / f"{model}.upstream-{UPSTREAM}.npz").exists():
                done.append(r := check(author, reviewer, layout, model, precision))
                print(model, precision, "PASS" if r["pass"] else "FAIL", {k: f"{v['value']:.9g} of {v['room']:.9g} ({v['ratio']:.4f}), over {v['over']}/{v['count']}" for k, v in r["kinds"].items()},
                      "P-E", {k: f"{v:.2g}" for k, v in r["package_against_E"].items()}, "one side", r["one_side"], "limit side", r["one_side_limit"])
    (D / f"strict-{sys.argv[2]}-{layout}-{UPSTREAM}.json").write_text(json.dumps(done, indent=1))
