"""Compare two filters of OpenCV with the text of the sidecar spec (ADR-KV0Q).

Run: uv run --group specs python model-sidecars/decisions/scripts/kv0q_opencv_filters.py
"""

import cv2
import numpy as np

SIZES = ((640, 416), (1920, 416), (1280, 640))


def main() -> None:
    print("OpenCV", cv2.__version__)
    image = np.random.default_rng(0).integers(0, 256, (480, 640, 3), np.uint8)
    image = cv2.GaussianBlur(image, (0, 0), 2)
    matrix = np.array([[0.4, 0, 0], [0, 0.4, 0]])
    area, linear = (cv2.warpAffine(image, matrix, (256, 192), flags=flag) for flag in (cv2.INTER_AREA, cv2.INTER_LINEAR))
    print("warpAffine: area equals linear:", np.array_equal(area, linear))
    for source, target in SIZES:
        ramp = np.arange(source, dtype=np.float32)[None]
        taken = cv2.resize(ramp, (target, 1), interpolation=cv2.INTER_NEAREST)[0]
        formula = np.arange(target) * source // target
        print(f"nearest, {source} to {target}: {int((taken != formula).sum())} columns differ, at most by {int(abs(taken - formula).max())}")


if __name__ == "__main__":
    main()
