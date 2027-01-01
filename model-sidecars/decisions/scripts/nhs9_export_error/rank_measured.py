"""The 95 % points of the runs of this folder, with the nearest-rank definition of parity.md (ADR-NHS9), over the dataset images. numpy only.

argv: a run folder, or more than one. It reads the `.npy` and `.json` files that `values.report` wrote there. `values.py` gives an
interpolated 95 % point in its JSON file: the numbers of the entry come from this script.
"""
import json
import sys
from pathlib import Path

import numpy as np

DATASET_IMAGES = 13  # they come first: the items are in the order of their names, and the names start with `coco_`
LIMITS = {"box": 1, "keypoint": 1, "row_score": 0.01, "keypoint_score": 0.01}


def rank95(values):
    """The smallest value that at least 95 % of the values do not exceed."""
    return np.sort(values)[-(-95 * len(values) // 100) - 1]


assert rank95(np.arange(1, 141)) == 133 and rank95(np.arange(1, 21)) == 19 and rank95(np.array([5.0])) == 5
for folder in map(Path, sys.argv[1:]):
    for path in sorted(folder.glob("*.json")):
        parts = []
        for kind, limit in LIMITS.items():
            if (file := folder / f"{path.stem}.{kind}.npy").exists():
                rows = np.load(file)
                values = rows[rows[:, 0] < DATASET_IMAGES, 4]
                finite = values[np.isfinite(values)]
                over = " OVER" if "fp32" not in path.stem and rank95(values) > limit else ""
                parts.append(f"{kind} 95 % {rank95(values):.4f}, largest {finite.max():.7f}, {len(values)} values, {len(values) - len(finite)} on one side{over}")
        clear = json.loads(path.read_text(encoding="utf-8"))["clear"]["pass"]
        print(folder.name, path.stem, "" if clear else "CLEAR DIFFERENCE", "|", " | ".join(parts))
