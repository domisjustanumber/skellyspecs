"""Conformance tests SFT-711 to SFT-714: camera files (SPEC.md section 6).

The Pass text of each test is in recording-files/conformance.md. A test gets the reader or the writer from a
fixture, so it fails with one line until the implementation exists (decision G21H).
"""

from __future__ import annotations

import pytest

import checks
import checks_capture


@pytest.mark.parametrize("vector", ["two_cameras", "four_rotations", "rate_30000_1001", "rate_1001_1"])
def test_sft_711_camera_file(writer, tmp_path, vector):
    """SFT-711 Writer: the camera file. Checks: SFF-732, SFF-733, SFF-735, SFF-736, SFF-737.

    `two_cameras` is the input of G1 and `four_rotations` is the input of G4. The frame count of
    Blender is external (test_sft_711_external).
    """
    folder = tmp_path / "take"
    if vector == "rate_1001_1":
        with pytest.raises(ValueError):
            writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0, nominal_rate="1001/1")], None, writer=checks.WRITER)
        return
    cameras = {
        "two_cameras": [checks_capture.camera(0), checks_capture.camera(1)],
        "four_rotations": [checks_capture.camera(index, display_rotation=90 * index) for index in range(4)],
        "rate_30000_1001": [checks_capture.camera(0, nominal_rate="30000/1001")],
    }[vector]
    sent = checks_capture.record_take(writer, folder, cameras, checks_capture.microphone() if vector == "two_cameras" else None, gap_camera=None)
    sidecars = checks_capture.sidecars_by_position(folder)
    assert len(sidecars) == len(cameras)
    for index, sidecar in enumerate(sidecars):
        path = sidecar.path.with_suffix(".mkv")
        mkv = checks_capture.check_camera_file(path)
        data = path.read_bytes()
        # The writer adds nothing to a JPEG, so the bytes have no APPn timing data (SFF-737).
        assert [data[b.offset : b.offset + b.size] for b in mkv.blocks] == sent["jpegs"][index]
        if vector == "rate_30000_1001":
            assert mkv.tracks[0]["default_duration"] == 33_366_666
    checks_capture.check_no_overlay_file(folder)


@pytest.mark.parametrize("target", ["G01/take", "G04/take"])
def test_sft_711_check_on_golden(golden_or_skip, target):
    """SFT-711, the camera file check on a golden folder. Checks: SFF-732, SFF-733, SFF-735, SFF-736, SFF-737."""
    files = checks.media_files(golden_or_skip(*target.split("/")), ".mkv")
    assert files
    for path in files:
        checks_capture.check_camera_file(path)


@pytest.mark.external("Blender")
def test_sft_711_external():
    """SFT-711, the external sentence: Blender (pinned) counts the same number of frames. Checks: SFF-733."""


def _dht_tables(data: bytes) -> list[bytes]:
    """Each table of each DHT segment before the first SOS: the class and ID byte, the 16 counts and the values."""
    tables = []
    for marker, start, end in checks_capture.jpeg_segments(data):
        at = start + 4
        while marker == checks_capture.DHT and at < end:
            size = 17 + sum(data[at + 1 : at + 17])
            tables.append(data[at : at + size])
            at += size
    return tables


@pytest.mark.parametrize("vector", ["mjpeg_source", "raw_source", "raw_source_nv12", "h264_request", "no_dht"])
def test_sft_712_jpeg_bytes(writer, tmp_path, vector):
    """SFT-712 Writer: JPEG bytes. Checks: SFF-734, SFF-800.

    `mjpeg_source` is the synthetic form of the sentence about an MJPEG camera: the block payloads
    are the bytes that the test sent. The run with test hardware is external (test_sft_712_external).
    `no_dht`: the camera sends JPEGs with no DHT segment (ADR-6AT7 item 3). Pillow writes the tables of
    ITU-T T.81 Annex K.3, so the test takes the four tables from a JPEG of Pillow.
    """
    folder = tmp_path / "take"
    if vector == "no_dht":
        annex_k = _dht_tables(checks_capture.jpeg(0))
        # Table K.3, the DC luminance table: the class and ID byte 0x00, then the counts of the codes of each length.
        assert len(annex_k) == 4 and bytes([0x00, 0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]) in [t[:17] for t in annex_k]
        take = writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0)], None, writer=checks.WRITER)
        sent = [checks_capture.jpeg_without(checks_capture.jpeg(position), {checks_capture.DHT}) for position in range(5)]
        for position, data in enumerate(sent):
            take.write_frame(0, data, take.take_start_host_ns + 33_333_333 * (position + 1), source_frame_number=position)
        take.close()
        (path,) = checks.media_files(folder, ".mkv")
        data = path.read_bytes()
        for block, before in zip(checks_capture.parse_mkv(data).blocks, sent, strict=True):
            stored = data[block.offset : block.offset + block.size]
            segments = checks_capture.jpeg_segments(stored)
            (dht,) = [(start, end) for marker, start, end in segments if marker == checks_capture.DHT]
            assert segments[-1][0] == checks_capture.SOS and segments[-2][1:] == dht, "one DHT segment immediately before the first SOS"
            assert stored[: dht[0]] + stored[dht[1] :] == before, "no other byte changes"
            assert sorted(_dht_tables(stored)) == sorted(annex_k), "the four tables of Annex K.3, each one time"
        return
    if vector == "mjpeg_source":
        sent = checks_capture.record_take(writer, folder)
        for index, sidecar in enumerate(checks_capture.sidecars_by_position(folder)):
            data = sidecar.path.with_suffix(".mkv").read_bytes()
            assert [data[b.offset : b.offset + b.size] for b in checks_capture.parse_mkv(data).blocks] == sent["jpegs"][index]
        return
    raw = {"raw_source": ("YUYV", checks_capture.yuyv), "raw_source_nv12": ("NV12", checks_capture.nv12)}  # ADR-KJ91: NV12
    capture_format, frame = raw.get(vector, ("H264", None))
    requested = dict(checks_capture.camera(0)["requested"], capture_format=capture_format)
    if vector == "h264_request":
        with pytest.raises(ValueError):
            writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0, requested=requested)], None, writer=checks.WRITER)
        return
    take = writer.TakeWriter(folder, "synthetic_take", [checks_capture.camera(0, requested=requested)], None, writer=checks.WRITER)
    for position in range(5):
        arrival = take.take_start_host_ns + 33_333_333 * (position + 1)
        take.write_frame(0, frame(position), arrival, source_frame_number=position)
    take.close()
    (info,) = [config for config in checks.load_json(checks.capture_info(folder))["camera_configs"].values()]
    assert info["requested"]["capture_format"] == capture_format, "the capture info JSON records the format of the source"
    (path,) = checks.media_files(folder, ".mkv")
    data = path.read_bytes()
    blocks = checks_capture.parse_mkv(data).blocks
    assert len(blocks) == 5
    for block in blocks:
        payload = data[block.offset : block.offset + block.size]
        assert checks_capture.decode_jpeg(payload).size == (checks_capture.WIDTH, checks_capture.HEIGHT), "a raw source gives valid JPEG frames"


@pytest.mark.external("capture hardware")
def test_sft_712_external():
    """SFT-712, the external sentence: the block payloads are the bytes that an MJPEG camera sent. Checks: SFF-734."""


def test_sft_713_jpeg_and_block_parsing(reader, tmp_path):
    """SFT-713 Reader: JPEG and block parsing. Checks: SFF-738, SFF-739.

    The test builds the camera file at run time (decision G21H item 7): JPEGs with no JFIF, no DHT,
    trailing bytes and an EXIF orientation tag, in blocks with track numbers of 1 and 2 bytes.
    """
    folder = tmp_path / "take"
    name, jpegs, _ = checks_capture.build_unusual_take(folder)
    (item,) = checks.the_take(checks.read(reader, folder, records=True))["files"]
    assert item["state"] == "finished" and item["rows"] == len(jpegs) and len(item["records"]) == len(jpegs)
    blocks = checks_capture.parse_mkv((folder / name).read_bytes()).blocks
    assert [list(span) for span in reader.frame_spans(folder, name)] == [[b.offset, b.size] for b in blocks]
    for position, stored in enumerate(jpegs):
        data = reader.read_frame(folder, name, position)
        assert data == stored, "the reader returns the stored bytes: the bytes of the block payload"
        assert checks_capture.decode_jpeg(data).size == (checks_capture.WIDTH, checks_capture.HEIGHT), "PyAV decodes each frame"
    assert reader.camera_details(folder, name)["display_rotation"] == 0, "the reader gives no rotation from the EXIF tag"


def test_sft_713_built_file_self_test(tmp_path):
    """SFT-713, a self-test of the camera file that the test builds. It needs no reader. Checks: SFF-738, SFF-739."""
    name, jpegs, track_bytes = checks_capture.build_unusual_take(tmp_path / "take")
    path = tmp_path / "take" / name
    data = path.read_bytes()
    mkv = checks_capture.parse_mkv(data)
    assert set(track_bytes) == {1, 2} and [b.track_bytes for b in mkv.blocks] == track_bytes
    assert [b.track for b in mkv.blocks] == [1] * len(jpegs) and mkv.tracks[0]["codec"] == "V_MJPEG"
    assert [data[b.offset : b.offset + b.size] for b in mkv.blocks] == jpegs
    for stored in jpegs:
        markers = [marker for marker, _, _ in checks_capture.jpeg_segments(stored)]
        assert checks_capture.APP0 not in markers and checks_capture.DHT not in markers, "no JFIF and no DHT"
        assert checks_capture.exif_orientation(stored) == 6 and stored.endswith(b"\xff\xd9" + bytes(7)), "an EXIF tag and trailing bytes"
        assert checks_capture.decode_jpeg(stored).size == (checks_capture.WIDTH, checks_capture.HEIGHT)
    assert checks_capture.count_packets(path) == len(jpegs), "the pinned FFmpeg finds each frame"
    sidecar = checks_capture.check_sidecar_common(path.with_suffix(".csv"))
    assert [(int(row["byte_offset"]), int(row["byte_size"])) for row in sidecar.rows] == [(b.offset, b.size) for b in mkv.blocks]


def _check_unfinished_camera_files(reader, folder, method: str) -> None:
    take = checks.the_take(checks.read(reader, folder, records=True))
    cameras = checks.cameras_of(take)
    assert len(cameras) == 3
    for item in cameras:
        data = (folder / item["name"]).read_bytes()
        sidecar = checks_capture.read_sidecar(checks.sidecar_path(folder, item["name"]))
        blocks = checks_capture.parse_mkv(data).blocks  # the complete blocks, by a walk that does not use the test adapter
        usable = min(len(sidecar.rows), len(blocks))
        assert item["rows"] == len(sidecar.rows), "`rows` is the number of usable CSV rows"
        assert [record[0] for record in item["records"]] == list(range(usable)), "`records` holds only the usable frames"
        spans = reader.frame_spans(folder, item["name"], method=method)
        assert [list(span) for span in spans] == [[b.offset, b.size] for b in blocks[:usable]]
        for k in range(usable):  # row k belongs to the k-th complete block
            assert reader.read_frame(folder, item["name"], k) == data[blocks[k].offset : blocks[k].offset + blocks[k].size]


@pytest.mark.parametrize("case", ["audio_clean_kill", "audio_torn_fragment"])
def test_sft_714_unfinished_camera_file(reader, golden_or_skip, case):
    """SFT-714 Reader: an unfinished camera file, found by a walk. Checks: SFF-740, SFF-757."""
    _check_unfinished_camera_files(reader, golden_or_skip("G05", case), "walk")


def test_sft_714_missing_rows_with_no_block(reader, variant):
    """SFT-714, a `missing` row with empty byte fields in an unfinished camera file. Checks: SFF-740.

    The input is a copy of G18 whose sidecar of camera 2 has no `# repair` line and no `# end` line.
    """
    folder = variant("G18")
    timing = folder / checks.load_json(folder / checks.MANIFEST)["cameras"][2]["timing"]
    sidecar = checks_capture.read_sidecar(timing)
    timing.write_bytes(sidecar.data[: sidecar.rows_end])
    item = checks.cameras_of(checks.the_take(checks.read(reader, folder, records=True)))[2]
    assert (item["state"], item["rows"], item["torn_bytes"]) == ("unfinished", len(sidecar.rows), 0)
    assert [record[0] for record in item["records"]] == list(range(len(sidecar.rows))), "each row is usable"


@pytest.mark.provisional("desk test DT5 (SFF-757)")
@pytest.mark.parametrize("case", ["audio_clean_kill", "audio_torn_fragment"])
def test_sft_714_csv_offsets_provisional(reader, golden_or_skip, case):
    """SFT-714, the provisional check: the reader finds the same frames from the CSV offsets. Checks: SFF-740, SFF-757."""
    _check_unfinished_camera_files(reader, golden_or_skip("G05", case), "csv")
