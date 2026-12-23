"""score.py <size> <instances_val2017.json> <out folder of infer.py>: COCO AP of both arms, and a paired bootstrap over images of the AP difference."""
import sys, json, io, contextlib
from pathlib import Path
import numpy as np
from faster_coco_eval import COCO, COCOeval_faster
size, ann, folder, B = sys.argv[1], sys.argv[2], Path(sys.argv[3]), 200
z = np.load(folder / f"{size}.npz"); ids = [int(f[:12]) for f in z["files"]]
gt = json.load(open(ann)); cats = [c["id"] for c in gt["categories"]]
T, R = np.linspace(.5, .95, 10), np.linspace(0, 1, 101)
out = {"size": size, "images": len(ids)}
with contextlib.redirect_stdout(io.StringIO()):
    coco = COCO(ann)
    for a in ("off", "on"):
        rows = [{"image_id": i, "category_id": int(r[5]), "bbox": [float(v) for v in r[:4]], "score": float(r[4])} for i, d in zip(ids, z[a]) for r in d if int(r[5]) in cats]
        for name, sel in (("all", cats), ("person", [1])):
            e = COCOeval_faster(coco, coco.loadRes(rows), "bbox"); e.params.imgIds = ids; e.params.catIds = sel
            e.evaluate(); e.accumulate(); e.summarize(); out[f"{a}_{name}"] = [round(float(v) * 100, 2) for v in e.stats[:6]]
# own matcher, so that a bootstrap can weight the images
G = {}
for g in gt["annotations"]: G.setdefault((g["image_id"], g["category_id"]), []).append(g)
def match(arm):
    per = {c: [] for c in cats}
    for n, (i, d) in enumerate(zip(ids, z[arm])):
        for c in np.unique(d[:, 5].astype(int)):
            if c not in per: continue
            x = d[d[:, 5] == c]; x = x[np.argsort(-x[:, 4], kind="stable")][:100]
            g = sorted(G.get((i, c), []), key=lambda v: v["iscrowd"]); tp = np.zeros((10, len(x)), bool); ig = np.zeros((10, len(x)), bool)
            if g:
                b = np.array([v["bbox"] for v in g], float); cr = np.array([v["iscrowd"] for v in g], bool); y = x[:, :4].astype(float)
                iw = np.minimum(y[:, None, 0] + y[:, None, 2], b[None, :, 0] + b[None, :, 2]) - np.maximum(y[:, None, 0], b[None, :, 0])
                ih = np.minimum(y[:, None, 1] + y[:, None, 3], b[None, :, 1] + b[None, :, 3]) - np.maximum(y[:, None, 1], b[None, :, 1])
                inter = iw.clip(0) * ih.clip(0); ay = (y[:, 2] * y[:, 3])[:, None]; iou = inter / np.where(cr, ay, ay + b[:, 2] * b[:, 3] - inter)
                for t, th in enumerate(T):
                    used = np.zeros(len(g), bool)
                    for k in range(len(x)):
                        v = np.where(used & ~cr, -1, iou[k]); r = np.where(cr, -1, v); j = r.argmax()
                        if r[j] >= th: used[j] = True; tp[t, k] = True
                        elif (np.where(cr, v, -1) >= th).any(): ig[t, k] = True
            per[c].append((np.full(len(x), n), x[:, 4], tp, ig))
    f = {}
    for c, v in per.items():
        if v:
            im, s, tp, ig = np.concatenate([a[0] for a in v]), np.concatenate([a[1] for a in v]), np.concatenate([a[2] for a in v], 1), np.concatenate([a[3] for a in v], 1)
            o = np.argsort(-s, kind="stable"); f[c] = im[o], tp[:, o], ig[:, o]
    return f
pos = {c: np.zeros(len(ids)) for c in cats}
for n, i in enumerate(ids):
    for c in cats: pos[c][n] = sum(not v["iscrowd"] for v in G.get((i, c), []))
def ap(f, w):
    r = {}
    for c in cats:
        P = (pos[c] * w).sum()
        if P == 0: continue
        if c not in f: r[c] = 0.0; continue
        im, tp, ig = f[c]; k = w[im]; vals = []
        for t in range(10):
            a, b = np.cumsum(tp[t] * k), np.cumsum((~tp[t] & ~ig[t]) * k)
            rc, pr = a / P, a / np.maximum(a + b, 1e-12); pr = np.maximum.accumulate(pr[::-1])[::-1]
            j = np.searchsorted(rc, R, side="left"); vals.append(np.where(j < len(pr), pr[np.minimum(j, len(pr) - 1)], 0).mean())
        r[c] = float(np.mean(vals))
    return np.mean(list(r.values())) * 100, r.get(1, 0) * 100
F = {a: match(a) for a in ("off", "on")}; one = np.ones(len(ids))
out["own_off"], out["own_on"] = ap(F["off"], one), ap(F["on"], one)
rng = np.random.default_rng(0); D = []
for _ in range(B):
    w = np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)).astype(float); D.append(np.subtract(ap(F["on"], w), ap(F["off"], w)))
D = np.array(D); out["diff_on_minus_off_all_person"] = np.subtract(out["own_on"], out["own_off"]).round(3).tolist()
out["sd"] = D.std(0).round(3).tolist(); out["ci95"] = np.percentile(D, [2.5, 97.5], axis=0).T.round(3).tolist()
json.dump(out, open(folder / f"{size}.json", "w"), default=float); print(json.dumps(out, default=float))
