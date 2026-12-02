"""Pick the standard parity image set of entry Z6JT from COCO val2017.

Run it from the repository root:

    uv run --group specs python decisions/scripts/z6jt_parity_image_set.py --coco <folder>

``<folder>`` holds ``annotations/person_keypoints_val2017.json`` and ``images/val2017/``.
The script writes ``model-sidecars/model-addition-workflow/parity-images.yaml`` and prints the
number of candidates of each case.

The pool is each image of val2017 with the licence CC BY 2.0. The script goes through CASES in
order. If an image that it already picked meets the case, the case names that image. If not, it
picks the image with the lowest ID in the pool that meets the case. A person is an annotation of
the category ``person`` with ``iscrowd`` 0 and a box with a width and a height above 1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import cv2

LICENCE_NAME = "Attribution License"
OUT = Path("model-sidecars/model-addition-workflow/parity-images.yaml")


def iou(a: list[float], b: list[float]) -> float:
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    return inter / (a[2] * a[3] + b[2] * b[3] - inter)


def any_box(test):
    return lambda im: any(test(b, im) for b in im["persons"])


def overlap(im) -> bool:
    boxes = im["persons"]
    return any(iou(a, b) >= 0.5 for i, a in enumerate(boxes) for b in boxes[i + 1:])


CASES = (
    ("landscape-many", "a landscape image of 640x480 with 10 or more persons",
     lambda im: (im["w"], im["h"]) == (640, 480) and len(im["persons"]) >= 10),
    ("portrait-many", "a portrait image with the height 640 and 5 or more persons",
     lambda im: im["h"] == 640 and im["w"] < 640 and len(im["persons"]) >= 5),
    ("square", "a square image with a person",
     lambda im: im["w"] == im["h"] and im["persons"]),
    ("no-person-landscape", "a landscape image with no person annotation",
     lambda im: im["w"] > im["h"] and im["annotations"] == 0),
    ("no-person-portrait", "a portrait image with no person annotation",
     lambda im: im["h"] > im["w"] and im["annotations"] == 0),
    ("very-wide", "an image with a width of 2.5 times its height or more, with a person",
     lambda im: im["w"] >= 2.5 * im["h"] and im["persons"]),
    ("very-tall", "an image with a height of 1.9 times its width or more, with a person",
     lambda im: im["h"] >= 1.9 * im["w"] and im["persons"]),
    ("small-image", "an image with no side above 400, with a person",
     lambda im: max(im["w"], im["h"]) <= 400 and im["persons"]),
    ("odd-width", "an image with an odd width, with a person",
     lambda im: im["w"] % 2 == 1 and im["persons"]),
    ("odd-height", "an image with an odd height, with a person",
     lambda im: im["h"] % 2 == 1 and im["persons"]),
    ("one-large-person", "an image with exactly one person, whose box has 40% of the image area or more",
     lambda im: len(im["persons"]) == 1 and im["annotations"] == 1
     and im["persons"][0][2] * im["persons"][0][3] >= 0.4 * im["w"] * im["h"]),
    ("full-image-box", "a person box that is within 1 pixel of each edge of the image",
     any_box(lambda b, im: b[0] <= 1 and b[1] <= 1 and b[0] + b[2] >= im["w"] - 1 and b[1] + b[3] >= im["h"] - 1)),
    ("tiny-box", "a person box with a width and a height below 8",
     any_box(lambda b, im: b[2] < 8 and b[3] < 8)),
    ("box-left-edge", "a person box that starts within 1 pixel of the left edge",
     any_box(lambda b, im: b[0] < 1)),
    ("box-right-edge", "a person box that ends within 1 pixel of the right edge",
     any_box(lambda b, im: b[0] + b[2] > im["w"] - 1)),
    ("box-top-edge", "a person box that starts within 1 pixel of the top edge",
     any_box(lambda b, im: b[1] < 1)),
    ("box-bottom-edge", "a person box that ends within 1 pixel of the bottom edge",
     any_box(lambda b, im: b[1] + b[3] > im["h"] - 1)),
    ("tall-box", "a person box with a height of 4 times its width or more, and a width of 16 or more",
     any_box(lambda b, im: b[3] >= 4 * b[2] and b[2] >= 16)),
    ("wide-box", "a person box with a width of 2.5 times its height or more, and a height of 16 or more",
     any_box(lambda b, im: b[2] >= 2.5 * b[3] and b[3] >= 16)),
    ("overlap", "two person boxes with an IoU of 0.5 or more",
     overlap),
    ("crowd", "an image with a person and a crowd annotation",
     lambda im: im["persons"] and im["crowds"] > 0),
    ("grey", "an image file with one channel",
     lambda im: im["persons"] and im["channels"]() == 1),
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--coco", type=Path, required=True)
    coco = parser.parse_args().coco
    data = json.loads((coco / "annotations/person_keypoints_val2017.json").read_text(encoding="utf-8"))
    licence = next(item for item in data["licenses"] if item["name"] == LICENCE_NAME)
    folder = coco / "images/val2017"

    def channels(name: str):
        def read() -> int:
            image = cv2.imread(str(folder / name), cv2.IMREAD_UNCHANGED)
            return 1 if image.ndim == 2 else image.shape[2]
        return read

    pool = {}
    for image in data["images"]:
        if image["license"] == licence["id"]:
            pool[image["id"]] = {
                "id": image["id"], "file": image["file_name"], "w": image["width"], "h": image["height"],
                "flickr": image["flickr_url"], "persons": [], "crowds": 0, "annotations": 0,
                "channels": channels(image["file_name"]),
            }
    for annotation in data["annotations"]:
        image = pool.get(annotation["image_id"])
        if image is None or annotation["category_id"] != 1:
            continue
        image["annotations"] += 1
        if annotation["iscrowd"]:
            image["crowds"] += 1
        elif annotation["bbox"][2] > 1 and annotation["bbox"][3] > 1:
            image["persons"].append(annotation["bbox"])
    print(f"pool: {len(pool)} of {len(data['images'])} images with the licence '{LICENCE_NAME}'")

    picked: dict[int, list[str]] = {}
    for name, _text, test in CASES:
        chosen = next((key for key in picked if test(pool[key])), None)
        if chosen is None:
            chosen = next((key for key in sorted(pool) if test(pool[key])), None)
        if chosen is None:
            print(f"{name}: no image")
            continue
        picked.setdefault(chosen, []).append(name)
        print(f"{name}: {chosen:012d}")

    lines = [
        "# The standard parity image set (ADR-Z6JT). Do not edit this file by hand.",
        "# decisions/scripts/z6jt_parity_image_set.py wrote it.",
        "parity_images_format: 1",
        "source: coco-val2017",
        "annotations: person_keypoints_val2017.json",
        f"licence: {{name: CC BY 2.0, url: {licence['url']}}}",
        "cases:",
    ]
    lines += [f"  {name}: {text}" for name, text, _test in CASES]
    lines.append("images:")
    for key in sorted(picked):
        image = pool[key]
        digest = hashlib.sha256((folder / image["file"]).read_bytes()).hexdigest()
        lines += [
            f"  - key: coco_{key:012d}",
            f"    id: {key}",
            f"    sha256: {digest}",
            f"    size: [{image['w']}, {image['h']}]",
            f"    persons: {len(image['persons'])}",
            f"    cases: [{', '.join(picked[key])}]",
            f"    attribution: {image['flickr']}",
            "    stop_gap: true",
        ]
    OUT.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))
    print(f"wrote {OUT}: {len(picked)} images")


if __name__ == "__main__":
    main()
