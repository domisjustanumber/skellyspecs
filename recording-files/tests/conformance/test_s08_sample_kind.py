"""Conformance tests SFT-780 and SFT-781: the kind of the sample time (SPEC.md section 8).

The Pass text of each test is in recording-files/conformance.md. A test gets the reader or the writer from a
fixture, so it fails with one line until the implementation exists (decision G21H). The kind of a
time is in decision 8G5Y.
"""

from __future__ import annotations

import json
from itertools import cycle

import pytest

import checks
import checks_capture
import checks_timing

FRAMES, LAST_FRAME = 8, 6
KIND = checks_timing.CAMERA_TIME | checks_timing.DRIVER_TIME
CAMERA_0 = [  # (the sample time minus the take start or None, the kind) of rows 0 to 6 of camera 0
    (29_000_000, "camera"), (62_000_000, "driver"), (95_000_000, None), (None, None), (162_000_000, "camera"), (-1_000, "camera"), (0, "driver"),
]  # fmt: skip
ERROR_POSITION = 4
BITS = [[32, 64, 0, 0, 32, 32, 64, 0], [64] * FRAMES]


def _record(writer, folder, kinds: bool) -> tuple[bytes, list]:
    """Record the take of SFT-780. Return its manifest from before `close`, and its video sidecars.

    `kinds=False` gives the same times with an unknown kind.
    """
    take = writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0), checks_capture.camera(1)], None, writer=checks.WRITER)
    start = take.take_start_host_ns
    for position in range(FRAMES):
        arrival = 33_333_333 * (position + 1)
        for index in (0, 1):
            if index == 0 and position > LAST_FRAME:
                continue
            sample, kind = CAMERA_0[position] if index == 0 else (arrival - 4_000_000, "driver")
            data = None if (index, position) == (0, ERROR_POSITION) else checks_capture.jpeg(position, colour=(30 + 40 * index, 40, 80))
            take.write_frame(
                index, data, start + arrival, source_frame_number=1000 + position,
                sample_ns=None if sample is None else start + sample, sample_kind=kind if kinds else None,
            )  # fmt: skip
        if position == LAST_FRAME:
            take.camera_stopped(0, "test stop")
    live_manifest = (folder / checks.MANIFEST).read_bytes()
    take.close()
    return live_manifest, checks_capture.check_video_sidecars(folder)


def _kinds(sidecar) -> list[int]:
    return [flag & KIND for flag in sidecar.integers("flags")]


def test_sft_780_kind_of_each_row(writer, tmp_path):
    """SFT-780 Writer: the kind of the sample time. Checks: SFF-755, SFF-756, SFF-758, SFF-907."""
    _, videos = _record(writer, tmp_path / "kinds", kinds=True)
    _, unknown = _record(writer, tmp_path / "unknown", kinds=False)
    assert [_kinds(video) for video in videos] == BITS
    assert videos[0].integers("sample_ns") == [*(sample for sample, _ in CAMERA_0), None], "a time of 0 or less is a time"
    for video, plain in zip(videos, unknown):
        assert not any(_kinds(plain)), "an unknown kind has neither bit"
        assert [flag & ~KIND for flag in video.integers("flags")] == plain.integers("flags"), "the other bits do not change"
        assert video.lines("end") == plain.lines("end"), "the `# end` counts do not count the kind"
    counts = [
        [(camera["gaps"], camera["filled"], camera["missing"]) for camera in checks_capture.check_manifest(tmp_path / name)["summary"]["cameras"]]
        for name in ("kinds", "unknown")
    ]
    assert counts[0] == counts[1], "the counts of the manifest do not count the kind"


def test_sft_780_repair(writer, tmp_path):
    """SFT-780, the repaired take: a repair keeps the bits. Checks: SFF-907."""
    folder = tmp_path / "take"
    live_manifest, videos = _record(writer, folder, kinds=True)
    (folder / checks.MANIFEST).write_bytes(live_manifest)
    for video in videos:  # the state that a kill in `close` leaves: each row, and no footer
        video.path.write_bytes(video.data[: video.rows_end])
    writer.repair_take(folder, writer=checks.REPAIR_WRITER)
    for index, repaired in enumerate(checks_timing.sidecars_by_position(folder)):
        assert repaired.repaired and repaired.rows, "the repair keeps rows"
        assert _kinds(repaired) == BITS[index][: len(repaired.rows)]


@pytest.mark.parametrize("impl", checks.IMPLS)
@pytest.mark.parametrize("bits", [(32,), (64,), (96,), (32, 64)], ids=["camera", "driver", "both", "in_turn"])
def test_sft_781_reader(reader, js_reader, golden_or_skip, variant, impl, bits):
    """SFT-781 Reader: the kind of the sample time. Checks: SFF-908."""

    def files(folder) -> list:
        take = checks.the_take(json.loads(checks.read_bytes(impl, reader, js_reader, folder)))
        return [(item["name"], item["state"], item["reason"], item["warnings"]) for item in take["files"]]

    folder = variant("G01")
    path = checks.sidecar_path(folder, checks.load_json(folder / checks.MANIFEST)["cameras"][0]["video"])
    timed = [(k, int(row["flags"])) for k, row in enumerate(checks_timing.read_sidecar(path).rows) if row["sample_ns"]]
    assert timed, "camera 0 of G1 has sample times"
    for (k, flag), bit in zip(timed, cycle(bits)):
        checks_timing.set_row(path, k, "flags", flag | bit)
    assert files(folder) == files(golden_or_skip("G01"))
