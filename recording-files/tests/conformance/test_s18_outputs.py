"""SFT-741 to SFT-745: Blender outputs, annotated videos, exports and logs (SPEC.md section 18)."""

from __future__ import annotations

import shutil
from pathlib import Path

import checks_capture as capture
import checks_folder as checks
import pytest

# SFF-850: Tables K.1 and K.2 of ITU-T T.81 at the IJG quality 90, in zigzag order as in a DQT segment.
# The first value of each can also be 8 (ADR-MZ9S).
QUALITY_90 = [bytes.fromhex(table) for table in (
    "0302020302020303030304030304050805050404050a070706080c0a0c0c0b0a"
    "0b0b0d0e12100d0e110e0b0b1016101113141515150c0f171816141812141514",
    "03040405040509050509140d0b0d141414141414141414141414141414141414"
    "1414141414141414141414141414141414141414141414141414141414141414",
)]


@pytest.mark.external("Blender addon")
def test_sft_741_blender_outputs():
    """SFT-741 (external: Blender addon) Writer: Blender outputs. Checks: SFF-847, SFF-848, SFF-849. No golden part."""
    checks.not_run_here()


@pytest.mark.external("freemocap")
def test_sft_742_annotated_videos():
    """SFT-742 (external: freemocap) Writer: annotated videos. Checks: SFF-850, SFF-851, SFF-852, SFF-853, SFF-896, SFF-897."""
    checks.not_run_here()


@pytest.mark.parametrize("run_id", [0, 1])
@pytest.mark.parametrize("golden_case", ["G01", "G18"])
def test_sft_742_golden_part(writer, golden, tmp_path, golden_case, run_id):
    """SFT-742 Writer: annotated videos of a golden take. Checks: SFF-850, SFF-852, SFF-896, SFF-897.

    The writer draws on each frame but the last one of each camera, which the run did not process.
    """
    if not hasattr(writer, "write_annotated_videos"):
        pytest.skip("the adapter has no write_annotated_videos")
    folder = tmp_path / "take"
    shutil.copytree(golden(golden_case), folder)
    before = capture.snapshot(folder)
    old = checks.manifest(folder)
    writer.write_annotated_videos(folder, run_id)

    place = "annotated_videos" if run_id == 0 else f"annotated_videos/run-{run_id}"
    end = ".annotated" if run_id == 0 else f".annotated.run-{run_id}"
    expected = {f"{place}/{Path(camera['video']).stem}{end}{suffix}" for camera in old["cameras"] for suffix in (".mkv", ".csv")}
    after = capture.snapshot(folder)
    others = {capture.MANIFEST, capture.LOCK}
    assert set(after) - set(before) - others == expected, "the names of section 18.2, and no partial file"
    assert all(after[path] == before[path] for path in set(before) - others), "no other file of the take changes"
    for camera in old["cameras"]:
        check_annotated(folder, camera, folder / f"{place}/{Path(camera['video']).stem}{end}.mkv")

    new = checks.manifest(folder)
    assert new["cameras"] == old["cameras"]
    items = {item["path"]: item for item in new["files"]}
    assert sorted(items.keys() - expected) == sorted(item["path"] for item in old["files"])
    assert {path: items[path] for path in expected} == {
        path: {"path": path, "role": "annotated_video", "owner": "freemocap", "sha256": after[path][0]} for path in expected
    }


def check_annotated(folder: Path, camera: dict, video: Path) -> None:
    source, output = capture.read_sidecar(folder / camera["timing"]), capture.check_sidecar_common(video.with_suffix(".csv"))
    assert output.header == source.header | {"format_version": capture.FORMAT_VERSION, "writer": output.header["writer"]}
    assert output.header["writer"].startswith("freemocap ") and output.footer == source.footer
    data, camera_data = video.read_bytes(), (folder / camera["video"]).read_bytes()
    mkv, camera_mkv = capture.parse_mkv(data), capture.parse_mkv(camera_data)
    assert len(mkv.tracks) == 1 and mkv.tracks[0]["codec"] == "V_MJPEG"
    assert capture.head_of(mkv) == capture.measured_head(output), "the measured rate of the rows (SFF-918)"
    assert [block.timestamp for block in mkv.blocks] == [block.timestamp for block in camera_mkv.blocks]
    assert all(block.flags & 0x80 and not block.flags & 0x06 for block in mkv.blocks), "keyframes with no lacing (SFF-733)"
    places = ("byte_offset", "byte_size", "crc32")
    kept = [[{k: v for k, v in row.items() if k not in places} for row in sidecar.rows] for sidecar in (source, output)]
    assert kept[0] == kept[1]
    assert [bool(row["byte_offset"]) for row in output.rows] == [bool(row["byte_offset"]) for row in source.rows]
    stored = [row for row in output.rows if row["byte_offset"]]
    assert [(int(row["byte_offset"]), int(row["byte_size"])) for row in stored] == [(b.offset, b.size) for b in mkv.blocks]
    for index, (row, block, old) in enumerate(zip(stored, mkv.blocks, camera_mkv.blocks, strict=True)):
        payload = data[block.offset : block.offset + block.size]
        if int(row["flags"]) & capture.MISSING or index == len(stored) - 1:
            assert payload == camera_data[old.offset : old.offset + old.size], "the bytes of the camera file, unchanged"
        else:
            assert has_quality_90(payload) and capture.exif_orientation(payload) is None


def has_quality_90(jpeg: bytes) -> bool:
    found = quantization_tables(jpeg)
    return [table[1:] for table in found] == [table[1:] for table in QUALITY_90] and all(table[0] in (3, 8) for table in found)


def quantization_tables(jpeg: bytes) -> list[bytes]:
    """The 8-bit quantization tables of a JPEG, in order of their ID."""
    found = {}
    for marker, start, end in capture.jpeg_segments(jpeg):
        at = start + 4
        while marker == 0xDB and at < end:
            assert jpeg[at] < 4, "an 8-bit table"
            found[jpeg[at]] = jpeg[at + 1 : at + 65]
            at += 65
    return [found[key] for key in sorted(found)]


@pytest.mark.external("freemocap")
def test_sft_743_exports():
    """SFT-743 (external: freemocap) Writer: exports. Checks: SFF-854 to SFF-859. No golden part: G3 holds no export."""
    checks.not_run_here()


@pytest.mark.parametrize("base", ["G03", "G01"], ids=["g3", "g1"])
def test_sft_744_hidden_export_files(reader, variant, base):
    """SFT-744 Reader: hidden export files. Checks: SFF-860.

    The case `g1` is the same input on a copy of G1, for stage 1a (ADR-YT1F item 3).
    """
    folder = variant(base)
    (folder / "exports" / ".staging-1").mkdir(parents=True)
    (folder / "exports" / ".staging-1" / "part.csv").write_bytes(b"frame_number\r\n")
    (folder / "exports" / ".publication.json").write_bytes(b"{}\n")
    raw = checks.read_bytes("full", reader, None, folder)
    assert b".staging-1" not in raw and b".publication.json" not in raw and b"part.csv" not in raw


@pytest.mark.external("freemocap")
def test_sft_745_logs():
    """SFT-745 (external: freemocap) Writer: logs. Checks: SFF-861. No golden part."""
    checks.not_run_here()


@pytest.mark.external("skellycam")
def test_sft_774_player_opens_an_annotated_folder():
    """SFT-774 (external: skellycam) Player: one folder of annotated videos. Checks: SFF-898. No golden part."""
    checks.not_run_here()
