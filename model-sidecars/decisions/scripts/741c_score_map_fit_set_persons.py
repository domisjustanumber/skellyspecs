"""Count the persons of a COCO-WholeBody annotation file that have no labelled body point (ADR-741C).

The count tells whether "a part with no validity flag is labelled when one or more of its points have
`v > 0`" gives the same fit set as "the `body` points always" (`score-map-fit-v1`). For example:
uv run python model-sidecars/decisions/scripts/741c_score_map_fit_set_persons.py <path>/coco_wholebody_val_v1.0.json

Standard library only. It reads labels. It runs no model.
"""

import hashlib
import json
import sys
from pathlib import Path

PARTS = {"feet": "foot_kpts", "face": "face_kpts", "left_hand": "lefthand_kpts", "right_hand": "righthand_kpts"}
FLAGS = {"feet": "foot_valid", "face": "face_valid", "left_hand": "lefthand_valid", "right_hand": "righthand_valid"}


def labelled(points: list[float]) -> int:
    """The number of points with `v > 0` in a flat `x, y, v` list."""
    return sum(v > 0 for v in points[2::3])


def main(path: str) -> None:
    data = Path(path).read_bytes()
    print("SHA-256", hashlib.sha256(data).hexdigest())
    persons = [a for a in json.loads(data)["annotations"] if not a["iscrowd"] and a["bbox"][2] > 1 and a["bbox"][3] > 1]
    print("persons with iscrowd 0 and a box with width > 1 and height > 1:", len(persons))
    readings = {
        "one or more of the 133 points have v > 0": lambda a: labelled(a["keypoints"]) + sum(labelled(a[k]) for k in PARTS.values()) > 0,
        "num_keypoints > 0": lambda a: a["num_keypoints"] > 0,
    }
    for name, keep in readings.items():
        kept = [a for a in persons if keep(a)]
        no_body = [a for a in kept if labelled(a["keypoints"]) == 0]
        print(f"reading '{name}': {len(kept)} persons ({sum(a['image_id'] % 2 == 0 for a in kept)} with an even image_id)")
        print(f"  with no body point with v > 0: {len(no_body)}")
        for part, key in PARTS.items():
            flag = FLAGS[part]
            print(
                f"  {part}: {flag} true {sum(bool(a[flag]) for a in kept)};"
                f" true with no point with v > 0 {sum(bool(a[flag]) and labelled(a[key]) == 0 for a in kept)};"
                f" false with a point with v > 0 {sum(not a[flag] and labelled(a[key]) > 0 for a in kept)};"
                f" of the persons with no body point: true {sum(bool(a[flag]) for a in no_body)},"
                f" with a point with v > 0 {sum(labelled(a[key]) > 0 for a in no_body)}"
            )
    print("persons where num_keypoints is not the number of body points with v > 0:", sum(a["num_keypoints"] != labelled(a["keypoints"]) for a in persons))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
