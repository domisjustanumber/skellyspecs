# script-purpose: record (it made the evidence of one decision entry; no step runs it)
"""Compare the side of each MediaPipe hand row with the nearest wrist of the MediaPipe body model.

The body model names its wrists by the anatomy of the subject (`left_wrist`, `right_wrist`). The
script runs the `hand` variant and the `body` variant of the skellytracker node `mediapipe_tasks`
in the running mode `image`, on single frames, with no `associate` node and no vote. A hand is
"unclear" when its wrist is more than 0.25 of the distance between the two body wrists from the
nearer body wrist, or when the body wrists are less than 40 pixels apart.

Frames: the 30 packaged test frames of skellytracker, and each 6th frame of each camera of the
public freemocap sample recording, which the skellytracker tests download to
`~/freemocap_data/recordings/freemocap_test_data/synchronized_videos`. These camera images are not
mirrored. With `--flip`, the script mirrors each frame left to right before the two models run.

Run it in the environment of the skellytracker checkout, from the root of that checkout:

    uv run --no-sync python -B <this file>
    uv run --no-sync python -B <this file> --flip
"""

from __future__ import annotations

import collections
import pathlib
import sys
import zipfile

import cv2
import mediapipe
import numpy as np

from skellytracker.core.pipelines._runtime import mediapipe_tasks as node
from skellytracker.core.pipelines.config import MediapipeTasksParams

LEFT, RIGHT = 0, 1  # the values of `side`
STEP = 6


def frames(flip: bool) -> dict[str, np.ndarray]:
    images: dict[str, np.ndarray] = {}
    packaged = pathlib.Path(node.__file__).parents[2] / "model_zoo" / "test_media" / "quick_frames.zip"
    with zipfile.ZipFile(packaged) as archive:
        for name in archive.namelist():
            images["packaged:" + name[-12:]] = cv2.imdecode(np.frombuffer(archive.read(name), np.uint8), cv2.IMREAD_COLOR)
    folder = pathlib.Path.home() / "freemocap_data" / "recordings" / "freemocap_test_data" / "synchronized_videos"
    for video in sorted(folder.glob("*.mp4")):
        capture = cv2.VideoCapture(str(video))
        count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        for index in range(0, count, STEP):
            capture.set(cv2.CAP_PROP_POS_FRAMES, index)
            ok, image = capture.read()
            if ok:
                images[f"{video.stem[-4:]}:{index}"] = image
        capture.release()
    return {name: np.ascontiguousarray(image[:, ::-1]) if flip else image for name, image in images.items()}


def main(flip: bool) -> None:
    hands = node.MediapipeTasksRunner(MediapipeTasksParams(variant="hand", max_instances=2), "image", "hands")
    body = node.MediapipeTasksRunner(MediapipeTasksParams(variant="body", max_instances=1), "image", "body")
    left_wrist, right_wrist = body.point_names.index("body/left_wrist"), body.point_names.index("body/right_wrist")
    hand_wrist = hands.point_names.index("hands/wrist")
    tally: dict[str, collections.Counter[str]] = collections.defaultdict(collections.Counter)
    try:
        for name, image in frames(flip).items():
            found_body, found_hands = body.run(image), hands.run(image)
            if not found_body.present[0]:
                continue
            wrists = {LEFT: found_body.xy[0, left_wrist], RIGHT: found_body.xy[0, right_wrist]}
            apart = float(np.linalg.norm(wrists[LEFT] - wrists[RIGHT]))
            for row in np.flatnonzero(found_hands.present):
                distance = {side: float(np.linalg.norm(found_hands.xy[row, hand_wrist] - point)) for side, point in wrists.items()}
                near = min(distance, key=distance.get)
                if apart < 40 or distance[near] > 0.25 * apart:
                    result = "unclear"
                else:
                    result = "same" if int(found_hands.side[row]) == near else "opposite"
                tally[name.split(":")[0]][result] += 1
    finally:
        hands.close()
        body.close()
    print("mediapipe", mediapipe.__version__, "| frames mirrored left to right:", flip)
    print("source same opposite unclear")
    total: collections.Counter[str] = collections.Counter()
    for source, counts in tally.items():
        total.update(counts)
        print(source, counts["same"], counts["opposite"], counts["unclear"])
    print("total", total["same"], total["opposite"], total["unclear"])


if __name__ == "__main__":
    main("--flip" in sys.argv[1:])
