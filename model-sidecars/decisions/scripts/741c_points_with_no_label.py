"""List the points of a COCO-format annotation file that no person record labels (ADR-741C).

A point is one `x, y, v` triple of a keypoint list of a person record. The script counts, for each
point, the person records with `v > 0`. A point with the count 0 is an unannotated point of a
score-map fit on that file. For example:
uv run python model-sidecars/decisions/scripts/741c_points_with_no_label.py <file> keypoints foot_kpts face_kpts lefthand_kpts righthand_kpts

The arguments after the file are the keypoint lists of a record, in the order of the points. The
default is `keypoints`. Standard library only. It reads labels. It runs no model.
"""

import hashlib
import json
import sys
from pathlib import Path


def main(path: str, keys: list[str]) -> None:
    data = Path(path).read_bytes()
    print("SHA-256", hashlib.sha256(data).hexdigest())
    records = json.loads(data)["annotations"]
    labels = [[v > 0 for key in keys for v in record[key][2::3]] for record in records]
    assert len({len(row) for row in labels}) == 1, "each record must have a position field for each point"
    counts = [sum(column) for column in zip(*labels)]
    print(f"person records: {len(records)}; points: {len(counts)}; fewest records with v > 0 for a point: {min(counts)}")
    print("points (index from 0) with v > 0 in no record:", [index for index, count in enumerate(counts) if count == 0])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2:] or ["keypoints"])
