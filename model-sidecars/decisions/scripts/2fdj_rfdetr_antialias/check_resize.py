"""check_resize.py <images>: compare the two resizes of infer.py with torchvision and PIL, on every 500th image.

Run it in the export environment of Roboflow-Exporter. It prints the differences on the scale 0 to 255."""
import sys
from pathlib import Path
import infer, numpy as np, torchvision.transforms.functional as F
from PIL import Image
diff, change = {}, []
for p in sorted(Path(sys.argv[1]).glob("*.jpg"))[::500]:
    im = Image.open(p).convert("RGB"); t = F.to_tensor(im); rgb = np.asarray(im)
    for s in (384, 704):
        off, on = (f(rgb, s).transpose(2, 0, 1) for f in (infer.off, infer.on))
        for name, ours, theirs in (("off, antialias=False", off, F.resize(t, [s, s], antialias=False)), ("on, antialias=True", on, F.resize(t, [s, s], antialias=True)), ("on, PIL", on, F.to_tensor(F.resize(im, [s, s])))):
            e = np.abs(ours - theirs.numpy()) * 255; diff.setdefault(name, []).append((e.max(), e.mean()))
        change.append((s, round(float(np.abs(on - off).mean() * 255), 2)))
for name, v in diff.items(): print(name, "max", round(float(max(x[0] for x in v)), 4), "mean", round(float(np.mean([x[1] for x in v])), 5))
print("mean change by antialias (side, value)", change)
