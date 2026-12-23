"""Compare the resize output of two OpenCV versions (ADR-GAE1).

Run `save FILE` with the Python of each version. Then run `compare FILE_A FILE_B`. For example:
uv run --group specs python model-sidecars/decisions/scripts/gae1_opencv_versions.py save a.npz
"""

import sys

import cv2
import numpy as np

FILTERS = {"linear": cv2.INTER_LINEAR, "cubic": cv2.INTER_CUBIC, "area": cv2.INTER_AREA, "nearest": cv2.INTER_NEAREST}


def save(path: str) -> None:
    results = {"version": cv2.__version__}
    for height, width in ((480, 640), (720, 1280), (1080, 1920)):
        rows, columns = np.mgrid[:height, :width]
        smooth = np.stack([columns * 255 / width, rows * 255 / height, (columns + rows) % 256], -1)
        noise = np.random.default_rng(0).integers(0, 256, (height, width, 3))
        scale = 416 / width
        fit = np.array([[scale, 0, 0], [0, scale, (416 - height * scale) / 2]])
        turned = np.array([[0.296, -0.092, 20.3], [0.092, 0.296, 5.7]])
        for kind, image in (("smooth", smooth), ("noise", noise)):
            for dtype in ("uint8", "float32"):
                source = image.astype(np.uint8).astype(dtype)
                for name, flag in FILTERS.items():
                    key = f"{height} {kind}|{dtype} {name}"
                    results[f"{key} resize"] = cv2.resize(source, (416, 416), interpolation=flag)
                    if name != "area":  # `area` is not valid with the warp methods (ADR-KV0Q)
                        results[f"{key} warp fit"] = cv2.warpAffine(source, fit, (416, 416), flags=flag)
                        results[f"{key} warp turned"] = cv2.warpAffine(source, turned, (192, 256), flags=flag)
    np.savez(path, **results)


def compare(path_a: str, path_b: str) -> None:
    a, b = np.load(path_a), np.load(path_b)
    print("OpenCV", a["version"], "against", b["version"])
    worst: dict[str, tuple[float, float]] = {}
    for key in sorted(set(a.files) - {"version"}):
        difference = np.abs(a[key].astype(np.float64) - b[key].astype(np.float64))
        group = key.split("|")[1]
        largest, share = worst.get(group, (0.0, 0.0))
        worst[group] = max(largest, difference.max()), max(share, np.mean(difference > 0))
    for group, (largest, share) in sorted(worst.items()):
        print(f"{group}: max {largest:.4g}, at most {share:.2%} of the values")


if __name__ == "__main__":
    {"save": save, "compare": compare}[sys.argv[1]](*sys.argv[2:])
