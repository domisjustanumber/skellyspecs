"""infer.py <size> <images> <count> <out folder> [area]: run one RF-DETR size with antialias off and on, on the same images.

With `area`, the second arm is cv2.INTER_AREA. Run it in the root of Roboflow-Exporter, with its environment.
With RFDETR_CPU=1, it runs on the CPU provider of ONNX Runtime."""
import sys, time, os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
cv2.setNumThreads(1)
SIDE = {"nano": 384, "small": 512, "medium": 576, "large": 704}
MEAN, STD = np.float32([0.485, 0.456, 0.406]), np.float32([0.229, 0.224, 0.225])
_w = {}
def weights(n, m):
    """Rows of the antialiased triangle filter: the filter of PIL BILINEAR and of torchvision antialias=True."""
    if (n, m) not in _w:
        s = n / m; f = max(s, 1.0); c = (np.arange(m) + 0.5) * s
        x = np.arange(n) + 0.5
        lo, hi = np.floor(c - f + 0.5).clip(0), np.floor(c + f + 0.5).clip(max=n)
        w = (1 - np.abs(x[None] - c[:, None]) / f).clip(0) * ((np.arange(n)[None] >= lo[:, None]) & (np.arange(n)[None] < hi[:, None]))
        _w[n, m] = (w / w.sum(1, keepdims=True)).astype(np.float32)
    return _w[n, m]
def off(rgb, side): return cv2.resize(rgb.astype(np.float32) / 255, (side, side), interpolation=cv2.INTER_LINEAR)
def on(rgb, side):
    h, w = rgb.shape[:2]; x = rgb.astype(np.float32) / 255
    x = (weights(h, side) @ x.reshape(h, -1)).reshape(side, w, 3)
    return np.einsum("sw,hwc->hsc", weights(w, side), x, optimize=True)
def area(rgb, side): return cv2.resize(rgb.astype(np.float32) / 255, (side, side), interpolation=cv2.INTER_AREA)
def norm(x): return ((x - MEAN) / STD).transpose(2, 0, 1)
def read(p): return cv2.cvtColor(cv2.imread(str(p), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION), cv2.COLOR_BGR2RGB)
def session(size, b=6, gpu=True):
    import onnxruntime as ort
    so = ort.SessionOptions()
    if gpu:
        d = Path(os.environ["LOCALAPPDATA"]) / "skellytracker/eps/trt-rtx-cu13/0.5.0/onnxruntime_ep_nv_tensorrt_rtx"
        os.add_dll_directory(str(d))
        ort.register_execution_provider_library("NvTensorRTRTXExecutionProvider", str(d / "onnxruntime_providers_nv_tensorrt_rtx.dll"))
        dev = [x for x in ort.get_ep_devices() if x.ep_name == "NvTensorRTRTXExecutionProvider"][:1]; assert dev
        so.add_provider_for_devices(dev, {})
    return ort.InferenceSession(f"exports/detectors/object_detectors/rfdetr/rfdetr-{size}_b{b}_fp32.onnx", so, **({} if gpu else {"providers": ["CPUExecutionProvider"]}))
def decode(d, l, hw):
    s = 1 / (1 + np.exp(-l.astype(np.float64))).reshape(-1); k = np.argsort(-s, kind="stable")[:300]
    q, c = k // 91, k % 91; cx, cy, w, h = d[q].astype(np.float64).T
    H, W = hw
    return np.stack([(cx - w / 2) * W, (cy - h / 2) * H, w * W, h * H, s[k], c], 1).astype(np.float32)
if __name__ == "__main__":
    size, folder, count = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]); side = SIDE[size]
    out = Path(sys.argv[4]); out.mkdir(parents=True, exist_ok=True); second = area if sys.argv[5:] == ["area"] else on
    files = sorted(folder.glob("*.jpg")); files = files[:: max(1, len(files) // count)][:count]
    s = session(size, gpu="RFDETR_CPU" not in os.environ); print(size, s.get_providers(), len(files), flush=True)
    def pre(p):
        r = read(p); return r.shape[:2], norm(off(r, side)), norm(second(r, side))
    res = {"off": [], "on": []}; t = time.time()
    with ThreadPoolExecutor(10) as pool:
        for i in range(0, len(files), 24):
            got = list(pool.map(pre, files[i:i + 24]))
            for a, name in ((1, "off"), (2, "on")):
                for j in range(0, len(got), 6):
                    g = got[j:j + 6]; x = np.stack([v[a] for v in g] + [g[-1][a]] * (6 - len(g)))
                    d, l = s.run(["dets", "labels"], {"input": x})
                    res[name] += [decode(d[n], l[n], g[n][0]) for n in range(len(g))]
    print("seconds", round(time.time() - t, 1), flush=True)
    np.savez(out / f"{size}.npz", files=[p.name for p in files], **{k: np.stack(v) for k, v in res.items()})
