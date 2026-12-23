"""hires.py <size> <3dpw> <out folder>: labelled persons of 1080p frames, and the FreeMoCap sample recording, antialias off and on."""
import sys, os, glob, json, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np, infer
from look import U
size, R = sys.argv[1], Path(sys.argv[2]); side = infer.SIDE[size]; ses = infer.session(size)
def run(frames):
    """frames: a list of callables that give an RGB image. Return {arm: [detections]}."""
    res = {"off": [], "on": []}
    def pre(f): r = f(); return r.shape[:2], infer.norm(infer.off(r, side)), infer.norm(infer.on(r, side))
    with ThreadPoolExecutor(10) as pool:
        for i in range(0, len(frames), 24):
            got = list(pool.map(pre, frames[i:i + 24]))
            for a, name in ((1, "off"), (2, "on")):
                for j in range(0, len(got), 6):
                    g = got[j:j + 6]; d, l = ses.run(["dets", "labels"], {"input": np.stack([v[a] for v in g] + [g[-1][a]] * (6 - len(g)))})
                    res[name] += [infer.decode(d[n], l[n], g[n][0]) for n in range(len(g))]
    return res
def iou(a, b):
    w = np.minimum(a[0] + a[2], b[:, 0] + b[:, 2]) - np.maximum(a[0], b[:, 0]); h = np.minimum(a[1] + a[3], b[:, 1] + b[:, 3]) - np.maximum(a[1], b[:, 1])
    n = w.clip(0) * h.clip(0); return n / (a[2] * a[3] + b[:, 2] * b[:, 3] - n)
t = time.time(); files, truth, seq = [], [], []
for p in sorted((R / "sequenceFiles").glob("*/*.pkl")):
    if not (R / "imageFiles" / p.stem).is_dir(): continue
    k = U(p.open("rb"), encoding="latin1").load()["poses2d"]
    for f in sorted((R / "imageFiles" / p.stem).glob("*.jpg")):
        n = int(f.stem.split("_")[1]); files.append(f); seq.append(p.stem)
        truth.append([a[n][:, a[n][2] > .3][:2] for a in k if n < len(a) and (a[n][2] > .3).sum() >= 8])
res = run([lambda f=f: infer.read(f) for f in files]); rows = []
for n, people in enumerate(truth):
    for j in people:
        x, y = j; box = np.array([x.min(), y.min(), np.ptp(x), np.ptp(y)]); s, best = [], []
        for arm in ("off", "on"):
            d = res[arm][n]; d = d[d[:, 5] == 1]; inside = ((x[None] > d[:, 0:1]) & (x[None] < d[:, 0:1] + d[:, 2:3]) & (y[None] > d[:, 1:2]) & (y[None] < d[:, 1:2] + d[:, 3:4])).mean(1)
            m = d[(iou(box, d) >= .4) & (inside >= .8)]; s.append(m[0, 4] if len(m) else 0.0); best.append(m[0, :4] if len(m) else None)
        rows.append((seq[n], *s, iou(best[0], best[1][None])[0] if best[0] is not None and best[1] is not None else np.nan))
s = np.array([r[1:3] for r in rows]); q = np.array([r[0] for r in rows]); names = np.unique(q); rng = np.random.default_rng(0)
def m(v): return np.array([(v >= .5).mean() * 100, (v >= .7).mean() * 100, v.mean()])
idx = {k: np.where(q == k)[0] for k in names}
B = np.array([(lambda w: m(s[w, 1]) - m(s[w, 0]))(np.concatenate([idx[k] for k in rng.choice(names, len(names))])) for _ in range(2000)])
out = {"size": size, "3dpw": {"frames": len(files), "people": len(rows), "sequences": len(names), "recall@.5 recall@.7 meanscore off": m(s[:, 0]).round(3).tolist(), "on": m(s[:, 1]).round(3).tolist(),
  "diff": (m(s[:, 1]) - m(s[:, 0])).round(3).tolist(), "ci95": np.percentile(B, [2.5, 97.5], axis=0).T.round(3).tolist(), "only_on@.5": int(((s[:, 1] >= .5) & (s[:, 0] < .5)).sum()), "only_off@.5": int(((s[:, 0] >= .5) & (s[:, 1] < .5)).sum()),
  "iou off/on median p5": np.nanpercentile([r[3] for r in rows], [50, 5]).round(3).tolist(), "all person dets >=.5 off/on": [int(sum((d[:, 4] >= .5)[d[:, 5] == 1].sum() for d in res[a])) for a in ("off", "on")]}}
fm = []
for v in sorted(glob.glob(os.path.expanduser("~/.cache/skellytracker/test_data/freemocap_test_data/synchronized_videos/*.mp4"))):
    c = cv2.VideoCapture(v); ims = []
    while True:
        ok, im = c.read()
        if not ok: break
        ims.append(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    r = run([lambda i=i: i for i in ims]); top = {a: [d[d[:, 5] == 1][0] if (d[:, 5] == 1).any() else np.zeros(6) for d in r[a]] for a in r}
    a, b = np.array(top["off"]), np.array(top["on"]); both = (a[:, 4] >= .5) & (b[:, 4] >= .5)
    fm.append({"frames": len(ims), "found off/on": [int((a[:, 4] >= .5).sum()), int((b[:, 4] >= .5).sum())], "mean score": [round(float(a[:, 4].mean()), 4), round(float(b[:, 4].mean()), 4)],
      "iou median min": [round(float(f([iou(x, y[None])[0] for x, y in zip(a[both], b[both])])), 3) for f in (np.median, np.min)], "frame-to-frame box jitter px (median 2nd difference)": [round(float(np.median(np.abs(np.diff(v[:, :4], 2, axis=0)))), 3) for v in (a, b)]})
out["freemocap"] = fm; out["seconds"] = round(time.time() - t, 1)
json.dump(out, open(Path(sys.argv[3]) / f"hires-{size}.json", "w"), default=float); print(json.dumps(out, default=float))
