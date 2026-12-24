"""Conformance tests SFT-783 and SFT-784: a media file with no block or fragment, and a damaged finished sidecar.

The Pass text of each test is in recording-files/conformance.md. The inputs are copies of G1 that a
test changes (decision DJK6).
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import checks
import checks_capture

CAMERA, AUDIO = 0, 2  # the item in `files` of G1: cameras in order of `group_position`, then the audio
ROWS = 3
# vector: (the item, the rows of the sidecar, the bytes that the media file keeps after its header).
# None: the header itself is cut in the middle. "empty": the media file has 0 bytes.
VECTORS = {
    "camera_no_cluster": (CAMERA, ROWS, 0), "camera_torn_block": (CAMERA, ROWS, 40), "camera_no_row": (CAMERA, 0, 0),
    "camera_torn_header": (CAMERA, ROWS, None), "camera_0_bytes": (CAMERA, ROWS, "empty"),
    "audio_no_fragment": (AUDIO, ROWS, 0), "audio_torn_fragment": (AUDIO, ROWS, 40), "audio_no_row": (AUDIO, 0, 0),
    "audio_torn_header": (AUDIO, ROWS, None), "audio_0_bytes": (AUDIO, ROWS, "empty"),
}  # fmt: skip


def _names(folder: Path) -> list[str]:
    manifest = checks.load_json(folder / checks.MANIFEST)
    return [*(camera["video"] for camera in manifest["cameras"]), manifest["audio"]["audio"]]


def _set_recording(folder: Path) -> None:
    checks.write_json(folder / checks.MANIFEST, checks.load_json(folder / checks.MANIFEST) | {"state": "recording"})


def _cut_sidecar(path: Path, rows: int) -> None:
    """Keep the first `rows` rows of a sidecar and no footer line."""
    sidecar = checks_capture.read_sidecar(path)
    path.write_bytes(sidecar.data[: sidecar.rows_end - sum(len(line) + 1 for line in sidecar.row_lines[rows:])])


def _header(media: Path) -> tuple[int, int]:
    """An offset in the middle of the header of a media file, and the end of the header (SFF-910)."""
    data = media.read_bytes()
    if media.suffix == ".mkv":
        (tracks,) = [at for element_id, at, _, _ in checks_capture.ebml_elements(data) if element_id == checks_capture.TRACKS]
        return tracks + 5, checks_capture.parse_mkv(data).header_end
    (_, moov, end) = checks_capture.boxes(data, 0, len(data))[1]
    return moov + 5, end


def _cut_take(folder: Path, vector: str) -> tuple[Path, int]:
    """Cut one pair of a copy of G1. Return its media file and the offset where a repair cuts it."""
    index, rows, kept = VECTORS[vector]
    media = folder / _names(folder)[index]
    middle, end = _header(media)
    size, cut = {None: (middle, 0), "empty": (0, 0)}.get(kept) or (end + kept, end)
    media.write_bytes(media.read_bytes()[:size])
    _cut_sidecar(media.with_suffix(".csv"), rows)
    _set_recording(folder)
    return media, cut


def _item(result: dict, media: Path) -> dict:
    (item,) = [item for item in checks.the_take(result)["files"] if item["name"].endswith("/" + media.name)]
    return item


@pytest.mark.parametrize("impl", checks.IMPLS)
@pytest.mark.parametrize("vector", VECTORS)
def test_sft_783_reader(reader, js_reader, variant, vector, impl):
    """SFT-783 Reader: a media file with no block and no fragment. Checks: SFF-740, SFF-791, SFF-792, SFF-910."""
    folder = variant("G01")
    media, cut = _cut_take(folder, vector)
    item = _item(json.loads(checks.read_bytes(impl, reader, js_reader, folder)), media)
    assert (item["state"], item["reason"], item["rows"]) == ("unfinished", None, VECTORS[vector][1])
    assert item["torn_bytes"] == media.stat().st_size - cut == checks_capture.torn_bytes_of_pair(media)
    assert item["records"] == [] and item["fit"] is False and "missing_fit" in item["warnings"]


@pytest.mark.parametrize("vector", VECTORS)
def test_sft_783_repair(writer, reader, variant, vector):
    """SFT-783 Writer: the repair of such a pair, in a take whose other pairs are finished. Checks: SFF-795, SFF-910."""
    folder = variant("G01")
    media, cut = _cut_take(folder, vector)
    before = {path.name: path.read_bytes() for path in (folder / checks.MEDIA).iterdir()}
    writer.repair_take(folder, writer=checks.REPAIR_WRITER)
    assert media.read_bytes() == before[media.name][:cut]
    old, new = before[media.with_suffix(".csv").name], checks_capture.check_sidecar_common(media.with_suffix(".csv"))
    assert new.rows == [] and old.startswith(new.data[: new.rows_end]), "no row has a block, so the repair keeps no row"
    assert [line.split(" ")[1] for line in new.footer] == ["repair", "end"], "no fit line for a sidecar with no row"
    (repair,) = new.lines("repair")
    assert int(repair["cut_bytes"]) == len(old) - new.rows_end and int(repair["media_cut_bytes"]) == len(before[media.name]) - cut
    for path in (folder / checks.MEDIA).iterdir():
        assert path.stem == media.stem or path.read_bytes() == before[path.name], f"the repair does not change {path.name}"
    assert checks.load_json(folder / checks.MANIFEST)["state"] == "finished"
    item = _item(checks.read(reader, folder, records=True), media)
    assert (item["state"], item["rows"], item["torn_bytes"], item["fit"], item["records"]) == ("repaired", 0, 0, False, [])
    assert "missing_fit" in item["warnings"]


def test_sft_783_check_on_golden(golden_or_skip):
    """SFT-783, the camera file with no block in G18: its header ends at the end of the file. Checks: SFF-910."""
    folder = golden_or_skip("G18", "no_block")
    media = folder / checks.load_json(folder / checks.MANIFEST)["cameras"][1]["video"]
    assert not checks_capture.parse_mkv(media.read_bytes()).blocks
    assert checks_capture.media_complete_end(media) == media.stat().st_size


def _flip_one_bit(path: Path) -> int:
    """Flip one bit in the middle row of a sidecar. Return the position of the row."""
    sidecar = checks_capture.read_sidecar(path)
    row = len(sidecar.rows) // 2
    data = bytearray(sidecar.data)
    data[data.index(b"\n" + sidecar.row_lines[row].encode() + b"\n") + 1] ^= 1
    path.write_bytes(data)
    return row


@pytest.mark.parametrize("impl", checks.IMPLS)
def test_sft_784_reader(reader, js_reader, variant, impl):
    """SFT-784 Reader: a finished sidecar with one wrong row. Checks: SFF-746, SFF-747, SFF-759, SFF-791."""
    folder = variant("G01")
    names = _names(folder)
    rows = {index: _flip_one_bit(checks.sidecar_path(folder, names[index])) for index in (CAMERA, AUDIO)}
    files = checks.the_take(json.loads(checks.read_bytes(impl, reader, js_reader, folder)))["files"]
    for index, row in rows.items():
        item = files[index]
        assert (item["state"], item["reason"], item["rows"], item["torn_bytes"]) == ("damaged", "crc_mismatch", row, 0)
        assert item["fit"] is False and "missing_fit" in item["warnings"], "the reader does not use the fit lines"
        assert len(item["records"]) == row > 1
    assert all(record[4] == record[2] for record in files[CAMERA]["records"]), "the player time is the arrival time"
    segments = checks_capture.audio_fit_of_reader(checks_capture.read_sidecar(checks.sidecar_path(folder, names[AUDIO])))
    assert [record[4] for record in files[AUDIO]["records"]] == [
        checks_capture.audio_fitted_ns(segments, block, first) for block, first, *_ in files[AUDIO]["records"]
    ], "the fit of SFF-784 from the rows before the wrong row"


def test_sft_784_repair(writer, variant):
    """SFT-784 Writer: a repair of the take does not change a finished pair, also when it is damaged. Checks: SFF-795."""
    folder = variant("G01")
    names = _names(folder)
    _flip_one_bit(checks.sidecar_path(folder, names[CAMERA]))
    _cut_sidecar(checks.sidecar_path(folder, names[1]), ROWS)
    _set_recording(folder)
    before = {path: path.read_bytes() for path in (folder / checks.MEDIA).iterdir()}
    writer.repair_take(folder, writer=checks.REPAIR_WRITER)
    for path, data in before.items():
        assert path.stem == Path(names[1]).stem or path.read_bytes() == data, f"the repair does not change {path.name}"
    repaired = checks_capture.read_sidecar(checks.sidecar_path(folder, names[1]))
    assert repaired.repaired and len(repaired.rows) == ROWS
