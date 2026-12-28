"""Conformance tests SFT-782 to SFT-790: H.264 camera files, and the measured rate in the head of each camera file (SPEC.md section 6, continued).

The Pass text of each test is in recording-files/conformance.md. A test gets the reader or the writer from a
fixture, so it fails with one line until the implementation exists (decision G21H). The rules are in
the decisions J3Y3 and 3YWS.
"""

from __future__ import annotations

import json

import pytest

import checks_capture as c
import checks_h264 as h

G19_MISSING = [{0, 5, 6, 39}, {20}, set()]


def h264_camera(index: int, before: list[bytes], *, full_range: bool | None = True, key_frames_only: bool = True) -> dict:
    """The input of a camera that sends H.264 (INTERFACE_NOTES_capture.md, section 2)."""
    requested = dict(c.camera(index)["requested"], capture_format="H264")
    stream = {"frames_before": before, "full_range": full_range, "key_frames_only": key_frames_only}
    return c.camera(index, requested=requested, h264=stream)


def video_of(folder, index: int):
    return folder / c.load_json(folder / c.MANIFEST)["cameras"][index]["video"]


def flags_of(path) -> list[int]:
    return c.read_sidecar(path.with_suffix(".csv")).integers("flags")


def marks(track: dict, payloads: list[bytes]) -> list:
    return [h.mark_of(planes, track["height"], 0 if track["range"] == h.FULL else 16) for planes in h.pictures(track["codec_private"], payloads)]


# ---------------------------------------------------------------- the writer


def record_capture(writer, folder) -> None:
    """A capture of 12 multi-camera frames. Camera 0 sends all-intra H.264 with no signalled range, and camera 1 JPEG."""
    stream = h.encode(range(12))
    assert h.parse_sps(stream[0][0])["range"] is None, "the synthetic camera signals no range"
    cameras = [h264_camera(0, [h.annex_b(stream[0])]), c.camera(1)]
    take = writer.TakeWriter(folder, "synthetic_take", cameras, None, writer=c.WRITER)
    for position, units in enumerate(stream):
        arrival = take.take_start_host_ns + 33_333_333 * (position + 1)
        take.write_frame(0, h.annex_b(units), arrival, source_frame_number=position)
        take.write_frame(1, h.marked_jpeg(position), arrival, source_frame_number=position)
    take.close()


def record_conversion(writer, folder) -> None:
    """A conversion of 40 JPEG frames of 1920x1080, with a `missing` row 20. The height is no multiple of 16."""
    camera = c.camera(0, camera_key="0", key_origin=None, encode="h264")
    camera["requested"] |= {"width": 1920, "height": 1080}
    take = writer.TakeWriter(folder, "synthetic_take", [camera], None, writer=c.WRITER, mode="conversion")
    for position in range(40):
        arrival = take.take_start_host_ns + 33_333_333 * (position + 1)
        data = None if position == 20 else h.marked_jpeg(position, 1920, 1080)
        take.write_frame(0, data, arrival, source_frame_number=position)
    take.close()


def record_silent(writer, folder) -> None:
    """Camera 0 sent no frame when the wait before the take ended. Its first frame comes later, with its parameter sets."""
    late = h.annex_b(h.encode([1])[0])
    take = writer.TakeWriter(folder, "synthetic_take", [h264_camera(0, []), c.camera(1)], None, writer=c.WRITER)
    for position in range(5):
        arrival = take.take_start_host_ns + 33_333_333 * (position + 1)
        if position == 3:
            take.write_frame(0, late, arrival, source_frame_number=0)
        take.write_frame(1, h.marked_jpeg(position), arrival, source_frame_number=position)
    take.close()


FRAMES, LAST_FRAME, REASON = 12, 9, "test stop"
LOST_DATA, P_FRAME, OTHER_SETS, NO_SETS = 0, 4, 7, 8
LOST_ROWS = [LOST_DATA, P_FRAME, OTHER_SETS, 10, 11]


def record_losses(writer, folder) -> dict[int, list[bytes]]:
    """The capture of SFT-783. Return the NAL units of each good frame of camera 0."""
    stream = h.encode(range(FRAMES))
    sets, other = stream[0][:2], h.encode([OTHER_SETS], profile="main", crf=30)[0]
    assert other[0] != sets[0], "the other parameter sets differ"
    inter = h.encode([3, P_FRAME], "keyint=250:bframes=0:scenecut=0")[1]
    assert [h.slice_header(unit)[1] for unit in inter] == ["P"]
    good = {p: units for p, units in enumerate(stream) if p <= LAST_FRAME and p not in LOST_ROWS}
    good[NO_SETS] = [unit for unit in good[NO_SETS] if not h.kind(unit) in (h.SPS, h.PPS)]
    good[2] = [bytes([9, 0x10]), *good[2]]  # an access unit delimiter is a NAL unit of the camera too

    # Only the first of three frames before the take has the parameter sets.
    before = [h.annex_b(stream[0]), *(h.annex_b(units[2:]) for units in stream[1:3])]
    take = writer.TakeWriter(folder, "synthetic_take", [h264_camera(0, before), c.camera(1)], None, writer=c.WRITER)
    start = take.take_start_host_ns
    for position in range(FRAMES):
        arrival = start + 33_333_333 * (position + 1)
        if position <= LAST_FRAME:
            units = good.get(position) or {LOST_DATA: stream[0], P_FRAME: inter, OTHER_SETS: other}[position]
            data = h.annex_b(units, short=True, trailing=2 * (position % 2))
            lost = position == LOST_DATA
            take.write_frame(0, data[:-9] if lost else data, arrival, source_frame_number=100 + position, sample_ns=arrival - 4_000_000, lost_data=lost)
        if position == LAST_FRAME:
            take.camera_stopped(0, REASON)
        take.write_frame(1, h.marked_jpeg(position), arrival, source_frame_number=position)
    take.close()
    return good


def test_sft_782_capture(writer, tmp_path):
    """SFT-782 Writer: the H.264 camera file, from an all-intra camera. Checks: SFF-909, SFF-910."""
    record_capture(writer, tmp_path / "take")
    c.check_video_sidecars(tmp_path / "take")
    c.check_manifest(tmp_path / "take")
    track, payloads = h.check_camera_file(video_of(tmp_path / "take", 0))
    assert track["range"] == h.FULL, "the writer knows the range of the camera, and the stream does not signal it"
    assert all(h.is_key(h.units_of(payload)) for payload in payloads)
    assert marks(track, payloads) == list(range(12))
    c.check_camera_file(video_of(tmp_path / "take", 1))


def test_sft_782_conversion(writer, tmp_path):
    """SFT-782 Writer: the H.264 camera file, from an encoder. Checks: SFF-909, SFF-910."""
    record_conversion(writer, tmp_path / "take")
    c.check_video_sidecars(tmp_path / "take", capture=False)
    track, payloads = h.check_camera_file(video_of(tmp_path / "take", 0))
    assert (track["width"], track["height"], track["matrix"]) == (1920, 1080, h.JPEG_MATRIX)
    assert h.parse_sps(h.config_sets(track["codec_private"])[0][0])["matrix"] == h.JPEG_MATRIX, "the stream signals the matrix too"
    assert marks(track, payloads) == [h.BLACK if p == 20 else p for p in range(40)]
    assert [p for p, flag in enumerate(flags_of(video_of(tmp_path / "take", 0))) if flag & c.MISSING] == [20]
    # Frame 1 has a bright bar 0 (200) and 7 grey bars (60). In a limited range, a level v is 16 + 219 * v / 255.
    bars = h.pictures(track["codec_private"], payloads)[1][:1080].reshape(1080, 8, -1).mean(axis=(0, 2))
    levels = (200, 60) if track["range"] == h.FULL else (188, 68)
    assert abs(bars[0] - levels[0]) <= 4 and abs(bars[1:].mean() - levels[1]) <= 4, "`Range` is that of the samples"


@pytest.mark.parametrize(
    ("signal", "known", "stored"),
    [("", False, h.LIMITED), (":videoformat=pal", True, h.LIMITED), (":fullrange=on", None, h.FULL)],
    ids=["known_limited", "signalled_limited", "signalled_full"],
)
def test_sft_782_range(writer, tmp_path, signal, known, stored):
    """SFT-782 Writer: `Range` of three other cameras. The signal of the stream wins. Checks: SFF-909, SFF-913."""
    stream = h.encode(range(3), h.ALL_INTRA + signal)
    assert h.parse_sps(stream[0][0])["range"] == (stored if signal else None)
    camera = h264_camera(0, [h.annex_b(stream[0])], full_range=known)
    take = writer.TakeWriter(tmp_path / "take", "synthetic_take", [camera], None, writer=c.WRITER)
    for position, units in enumerate(stream):
        arrival = take.take_start_host_ns + 33_333_333 * (position + 1)
        take.write_frame(0, h.annex_b(units), arrival, source_frame_number=position, lost_data=position == 1)
    take.close()
    track, payloads = h.check_camera_file(video_of(tmp_path / "take", 0))
    assert track["range"] == stored and marks(track, payloads) == [0, h.BLACK, 2]


def test_sft_782_camera_with_no_frame(writer, tmp_path):
    """SFT-782 Writer: a camera that sent no parameter sets before the take. Checks: SFF-909, SFF-911, SFF-913."""
    folder = tmp_path / "take"
    record_silent(writer, folder)
    path = video_of(folder, 0)
    track, payloads = h.check_camera_file(path)
    assert (track["width"], track["height"], track["range"]) == (c.WIDTH, c.HEIGHT, h.LIMITED), "the mode size, and `Range` 1"
    assert track.get("matrix", h.UNKNOWN_MATRIX) == h.UNKNOWN_MATRIX
    assert marks(track, payloads) == [h.BLACK] * 5, "no later frame of the camera is in the take"
    assert [flag & (c.MISSING | c.KEY) for flag in flags_of(path)] == [c.MISSING | c.KEY] * 5
    manifest = c.check_manifest(folder)
    (dead,) = [warning for warning in manifest["warnings"] if warning["code"] == "camera_dead"]
    assert dead["camera_key"] == manifest["cameras"][0]["camera_key"] and dead["detail"].startswith("last_frame=none reason=")


@pytest.mark.parametrize("index", [0, 1])
def test_sft_782_check_on_golden(golden_or_skip, index):
    """SFT-782, the camera file check on G19. Checks: SFF-909, SFF-910, SFF-913."""
    track, payloads = h.check_camera_file(video_of(golden_or_skip("G19"), index))
    assert (track["range"], track.get("matrix", h.UNKNOWN_MATRIX)) == (h.FULL, [h.UNKNOWN_MATRIX, h.JPEG_MATRIX][index])
    assert marks(track, payloads) == [h.BLACK if p in G19_MISSING[index] else p for p in range(40)]


def test_sft_783_capture_with_losses(writer, tmp_path):
    """SFT-783 Writer: the capture of H.264. Checks: SFF-910, SFF-911, SFF-913."""
    folder = tmp_path / "take"
    good = record_losses(writer, folder)
    path = video_of(folder, 0)
    track, payloads = h.check_camera_file(path)
    sidecar = c.check_video_sidecars(folder)[0]
    assert len(payloads) == FRAMES
    for position, units in good.items():
        assert h.units_of(payloads[position]) == units, "the NAL units of the camera, unchanged and in order"
    lost = [p for p, flag in enumerate(sidecar.integers("flags")) if flag & c.MISSING]
    assert lost == LOST_ROWS and all(sidecar.integers("flags")[p] & c.KEY for p in lost)
    assert len({payloads[p] for p in lost}) == 1, "the same bytes for each `missing` row"
    assert marks(track, payloads) == [h.BLACK if p in lost else p for p in range(FRAMES)]
    for p, row in enumerate(sidecar.rows):
        times = [100 + p, 33_333_333 * (p + 1), 33_333_333 * (p + 1) - 4_000_000] if p <= LAST_FRAME else ["", "", ""]
        assert [row[key] for key in ("source_frame_number", "arrival_ns", "sample_ns")] == [str(value) for value in times]

    camera_sps, camera_pps = good[1][:2]
    own = h.units_of(payloads[LOST_DATA])
    assert [h.kind(unit) for unit in own[:2]] == [h.SPS, h.PPS] and h.is_key(own), "a key frame that starts with its own sets"
    assert h.parse_sps(own[0])["id"] != h.parse_sps(camera_sps)["id"] and h.pps_ids(own[1])[0] != h.pps_ids(camera_pps)[0]
    assert h.parse_sps(own[0])["rest"] == h.parse_sps(camera_sps)["rest"], "the set of the camera, except for its ID"
    assert h.config_sets(track["codec_private"])[0][0] == camera_sps, "the sets of the camera come first"

    manifest = c.check_manifest(folder)
    key = manifest["cameras"][0]["camera_key"]
    assert c.capture_info_of(folder)["camera_configs"][key]["requested"]["capture_format"] == "H264"
    assert manifest["warnings"] == [
        {"code": "camera_dead", "source": "skellycam", "camera_key": key, "detail": f"last_frame={LAST_FRAME} reason={REASON}"}
    ]


def test_sft_783_other_bad_frames(writer, tmp_path):
    """SFT-783, the second run: the last parameter sets before the take, IDs that are not 0, and three other bad frames.

    Checks: SFF-911, SFF-913.
    """
    stream = h.encode(range(6), h.ALL_INTRA + ":sps-id=1")
    sps, pps = stream[0][:2]
    old = h.encode([0], h.ALL_INTRA + ":sps-id=1", profile="main")[0]
    other_pps = h.encode([2], h.ALL_INTRA + ":sps-id=1:cabac=0")[0]
    assert h.parse_sps(sps)["id"] == h.pps_ids(pps)[0] == 1 and old[0] != sps
    assert other_pps[0] == sps and other_pps[1] != pps and h.pps_ids(other_pps[1]) == h.pps_ids(pps)
    # An I slice in a NAL unit that is not of an IDR picture. Only its type is of interest: a writer stores no byte of it.
    intra = [sps, pps, bytes([stream[1][2][0] & 0xE0 | h.SLICE]) + stream[1][2][1:]]
    assert h.slice_header(intra[2])[1] == "I"
    sent = {0: stream[0], 1: intra, 2: other_pps, 3: [sps, pps], 4: stream[4], 5: stream[5]}

    before = [h.annex_b(old), h.annex_b(stream[0])]
    take = writer.TakeWriter(tmp_path / "take", "synthetic_take", [h264_camera(0, before)], None, writer=c.WRITER)
    for position, units in sent.items():
        arrival = take.take_start_host_ns + 33_333_333 * (position + 1)
        take.write_frame(0, h.annex_b(units), arrival, source_frame_number=position)
    take.close()
    path = video_of(tmp_path / "take", 0)
    track, payloads = h.check_camera_file(path)
    assert h.config_sets(track["codec_private"])[0][0] == sps, "the last sets that the camera sent before the take"
    assert [p for p, flag in enumerate(flags_of(path)) if flag & c.MISSING] == [1, 2, 3]
    assert marks(track, payloads) == [0, h.BLACK, h.BLACK, h.BLACK, 4, 5]
    own = h.units_of(payloads[1])
    assert h.parse_sps(own[0])["id"] != 1 and h.pps_ids(own[1])[0] != 1, "IDs that the camera does not use"


def opencv_mark(picture):
    """The mark of a picture that OpenCV gives. It converts to RGB, so black is a grey level near 0."""
    grey = picture.mean(axis=2)
    bars = grey.reshape(c.HEIGHT, 8, -1).mean(axis=(0, 2))
    return h.BLACK if grey.max() <= 6 else sum(int(level > 130) << bar for bar, level in enumerate(bars))


def opencv_marks(path) -> list:
    """The mark of each picture that OpenCV gives."""
    cv2 = pytest.importorskip("cv2")
    capture, found = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG), []
    while (read := capture.read())[0]:
        found.append(opencv_mark(read[1]))
    return found


def test_sft_783_opencv(writer, tmp_path):
    """SFT-783, the sentence about OpenCV. It needs the pinned OpenCV of the dependency group `specs`. Checks: SFF-913."""
    pytest.importorskip("cv2")
    record_losses(writer, tmp_path / "take")
    assert opencv_marks(video_of(tmp_path / "take", 0)) == [h.BLACK if p in LOST_ROWS else p for p in range(FRAMES)]


@pytest.mark.parametrize("index", [0, 1])
def test_sft_783_opencv_on_golden(golden_or_skip, index):
    """SFT-783, the sentence about OpenCV, on G19. Checks: SFF-913."""
    expected = [h.BLACK if p in G19_MISSING[index] else p for p in range(40)]
    assert opencv_marks(video_of(golden_or_skip("G19"), index)) == expected


@pytest.mark.parametrize("vector", ["inter_frames", "4_2_2", "10_bit", "interlaced"])
def test_sft_783_refused_camera(writer, tmp_path, vector):
    """SFT-783, the four cameras that the writer refuses. Checks: SFF-911."""
    stream = {
        "inter_frames": lambda: h.encode([0]),
        "4_2_2": lambda: h.encode([0], profile="high422", form="yuv422p"),
        "10_bit": lambda: h.encode([0], profile="high10", form="yuv420p10le"),
        "interlaced": lambda: h.encode([0], h.ALL_INTRA + ":interlaced=1"),
    }[vector]()
    camera = h264_camera(0, [h.annex_b(stream[0])], key_frames_only=vector != "inter_frames")
    with pytest.raises(ValueError):
        writer.TakeWriter(tmp_path / "take", "synthetic_take", [camera], None, writer=c.WRITER)


@pytest.mark.parametrize("vector", ["capture", "conversion", "no_frame", "losses"])
def test_sft_784_sidecar(writer, tmp_path, vector):
    """SFT-784 Writer: the sidecar of an H.264 camera file. Checks: SFF-912, SFF-913."""
    folder = tmp_path / "take"
    {"capture": record_capture, "conversion": record_conversion, "no_frame": record_silent, "losses": record_losses}[vector](writer, folder)
    h.check_sidecar(video_of(folder, 0).with_suffix(".csv"), encoded=vector == "conversion")
    # The counts of the `# end` line, and no codec key and no bit 8 for the JPEG camera beside it.
    c.check_video_sidecars(folder, capture=vector != "conversion")


def test_sft_784_jpeg_sidecar(writer, tmp_path):
    """SFT-784, a JPEG run: neither codec key and no bit 8. Checks: SFF-912."""
    c.record_take(writer, tmp_path / "take")
    for sidecar in c.check_video_sidecars(tmp_path / "take"):
        assert list(sidecar.header) == c.VIDEO_KEYS
        assert not any(flag & c.KEY for flag in sidecar.integers("flags"))


def test_sft_784_check_on_golden(golden_or_skip):
    """SFT-784, the sidecar checks on G19. Checks: SFF-912, SFF-913."""
    folder = golden_or_skip("G19")
    videos = c.check_video_sidecars(folder)
    for index in (0, 1):
        h.check_sidecar(videos[index].path, encoded=index == 1)
    assert list(videos[2].header) == c.VIDEO_KEYS
    c.check_manifest(folder)


# ---------------------------------------------------------------- the reader


def check_frames(reader, folder, index: int, expected: list) -> None:
    """Decode the frame of each usable row from its last key row, through the bytes that the reader gives (SFF-914)."""
    path = video_of(folder, index)
    name = path.relative_to(folder).as_posix()
    track, stored = h.blocks_of(path)
    flags = flags_of(path)
    given = [reader.read_frame(folder, name, k) for k in range(len(expected))]
    assert given == stored[: len(expected)], "`read_frame` gives the bytes of the block"
    for k, mark in enumerate(expected):
        first = max(row for row in range(k + 1) if flags[row] & c.KEY)
        assert marks(track, given[first : k + 1])[-1] == mark, f"the frame of row {k}"


def g19_copy(variant, vector: str):
    """G19, or a copy of it with one change of camera 1 (SFT-785)."""
    folder = variant("G19")
    path = video_of(folder, 1)
    if vector == "long_group":  # key frames at rows 0 and 21, so 20 other blocks follow each other
        frames = h.encode([h.BLACK if p in G19_MISSING[1] else p for p in range(40)], "keyint=21:bframes=0:scenecut=0:repeat-headers=1")
        sets = [frames[0][0], frames[0][1]]
        record = b"\1" + sets[0][1:4] + b"\xff\xe1" + len(sets[0]).to_bytes(2, "big") + sets[0] + b"\1" + len(sets[1]).to_bytes(2, "big") + sets[1]
        h.put_video(path, h.build_mkv(frames, h.blocks_of(path)[0] | {"codec_private": record + b"\xfd\xf8\xf8\0"}))
        assert [p for p, flag in enumerate(flags_of(path)) if flag & c.KEY] == [0, 21]
    elif vector == "other_encoder":
        h.rewrite_sidecar(path.with_suffix(".csv"), codec={"video_codec": "h264", "encoder": "another 1 text=2"})
    return folder


VECTORS_785 = ["g19", "long_group", "other_encoder"]


@pytest.mark.parametrize("impl", c.IMPLS)
@pytest.mark.parametrize("vector", VECTORS_785)
def test_sft_785_result(reader, js_reader, expected, variant, vector, impl):
    """SFT-785 Reader: an H.264 pair, the result. Checks: SFF-914."""
    assert c.result_bytes(impl, reader, js_reader, g19_copy(variant, vector)) == expected("G19", "take", c.scope_of(impl))


@pytest.mark.parametrize("vector", VECTORS_785)
def test_sft_785_frames(reader, variant, vector):
    """SFT-785 Reader: an H.264 pair, the frame of each row and the codec. Checks: SFF-914."""
    folder = g19_copy(variant, vector)
    for index in (0, 1):
        check_frames(reader, folder, index, [h.BLACK if p in G19_MISSING[index] else p for p in range(40)])
    names = [camera["video"] for camera in c.load_json(folder / c.MANIFEST)["cameras"]]
    assert [reader.camera_details(folder, name)["video_codec"] for name in names] == ["h264", "h264", "mjpeg"]


def complete_short(path, blocks: int, *, key: bool = False) -> None:
    """Make the pair of camera 0 a short file that a program completed (SFF-894), with `blocks` blocks."""
    track, payloads = h.blocks_of(path)
    count = len(payloads)
    path.write_bytes(h.build_mkv([h.units_of(payload) for payload in payloads[:blocks]], track, live=True))
    h.put_video(path, path.read_bytes())

    def row(position: int, fields: dict) -> dict:
        if position < blocks:
            return fields
        empty = dict.fromkeys(("source_frame_number", "arrival_ns", "sample_ns"), "")
        return fields | empty | {"flags": c.MISSING | (c.KEY if key else 0)}

    timing = path.with_suffix(".csv")
    h.rewrite_sidecar(timing, row=row)
    missing = sum(1 for flag in flags_of(path) if flag & c.MISSING)
    repair = "# repair cut_bytes=0 media_cut_bytes=0 repair_writer=skellycam 2.0.0"
    h.rewrite_sidecar(timing, footer=[repair, f"# end rows={count} gaps=0 filled=0 missing={missing} encode_skips=0"])


@pytest.mark.parametrize("impl", c.IMPLS)
@pytest.mark.parametrize("vector", ["other_codec", "no_codec", "jpeg_as_h264", "first_row_no_key", "key_with_no_block"])
def test_sft_786_refused_pair(reader, js_reader, expected, variant, vector, impl):
    """SFT-786 Reader: refused H.264 pairs. Checks: SFF-914."""
    folder = variant("G19")
    index = {"no_codec": 1, "jpeg_as_h264": 2}.get(vector, 0)
    path = video_of(folder, index)
    timing = path.with_suffix(".csv")
    if vector == "other_codec":
        h.rewrite_sidecar(timing, codec={"video_codec": "h265"})
    elif vector == "no_codec":
        h.rewrite_sidecar(timing, codec={})
    elif vector == "jpeg_as_h264":
        h.rewrite_sidecar(timing, codec={"video_codec": "h264"}, row=lambda _, fields: fields | {"flags": int(fields["flags"]) | c.KEY})
    elif vector == "first_row_no_key":
        c.set_row(timing, 0, "flags", flags_of(path)[0] & ~c.KEY)
    else:
        complete_short(path, 39, key=True)
    found = c.cameras_of(c.only_take(json.loads(c.result_bytes(impl, reader, js_reader, folder))))
    want = c.cameras_of(c.only_take(json.loads(expected("G19", "take", c.scope_of(impl)))))
    assert (found[index]["state"], found[index]["reason"]) == ("invalid", "bad_metadata")
    assert [item for k, item in enumerate(found) if k != index] == [item for k, item in enumerate(want) if k != index]


def open_take(folder) -> None:
    """Give the manifest the `state` of a take that did not end, so that a repair has work."""
    manifest = c.load_json(folder / c.MANIFEST)
    manifest["state"] = "recording"
    c.write_json(folder / c.MANIFEST, manifest)


@pytest.mark.parametrize(("vector", "index", "row"), [("frame", 0, 8), ("placeholder", 0, 6), ("in_a_group", 1, 22)])
def test_sft_787_cut_pair(reader, writer, variant, vector, index, row):
    """SFT-787, a cut H.264 pair, before and after its repair. Checks: SFF-914, SFF-915."""
    folder = variant("G19")
    path = video_of(folder, index)
    timing = path.with_suffix(".csv")
    data, sidecar = path.read_bytes(), c.read_sidecar(timing)
    blocks = c.parse_mkv(data).blocks
    path.write_bytes(data[: blocks[row].offset + blocks[row].size // 2])
    timing.write_bytes(sidecar.data[: sidecar.rows_end])
    open_take(folder)
    expected = [h.BLACK if p in G19_MISSING[index] else p for p in range(row)]

    item = c.cameras_of(c.only_take(c.read(reader, folder, records=True)))[index]
    assert item["state"] == "unfinished" and [record[0] for record in item["records"]] == list(range(row))
    check_frames(reader, folder, index, expected)

    writer.repair_take(folder, writer="skellycam 2.0.1")
    assert path.read_bytes() == data[: blocks[row - 1].end], "the repair cuts the file after its last whole block, and appends nothing"
    repaired = c.read_sidecar(timing)
    assert repaired.repaired and repaired.row_lines == sidecar.row_lines[:row] and repaired.header == sidecar.header
    item = c.cameras_of(c.only_take(c.read(reader, folder, records=True)))[index]
    assert (item["state"], item["rows"]) == ("repaired", row)
    check_frames(reader, folder, index, expected)


def test_sft_787_pair_with_no_block(reader, variant):
    """SFT-787, a completed file with no block: no row has byte fields, so no row needs the flag `key`. Checks: SFF-914."""
    folder = variant("G19")
    complete_short(video_of(folder, 0), 0)
    item = c.cameras_of(c.only_take(c.read(reader, folder, records=True)))[0]
    assert (item["state"], item["rows"], len(item["records"])) == ("repaired", 40, 40)


def test_sft_787_short_pair_and_tail_repair(reader, writer, variant):
    """SFT-787, a completed short file, and its tail repair with `fill_tail`. Checks: SFF-914, SFF-915."""
    folder = variant("G19")
    path = video_of(folder, 0)
    timing = path.with_suffix(".csv")
    complete_short(path, 38)
    item = c.cameras_of(c.only_take(c.read(reader, folder, records=True)))[0]
    assert (item["state"], item["rows"], len(item["records"])) == ("repaired", 40, 40)
    media, sidecar, before = path.read_bytes(), c.read_sidecar(timing), c.snapshot(folder)
    try:
        writer.repair_take(folder, writer="skellycam 2.0.1", fill_tail=True)
    except ValueError:  # a program that cannot make the placeholder
        assert c.snapshot(folder) == before, "the program refuses the tail repair and changes nothing"
        return
    filled = c.read_sidecar(timing)
    kept = sidecar.rows_end - sum(len(line) + 1 for line in sidecar.row_lines[38:])
    assert path.read_bytes().startswith(media) and filled.data[:kept] == sidecar.data[:kept], "no byte before the cut changes"
    (repair,) = filled.lines("repair")
    assert (int(repair["cut_bytes"]), repair["media_cut_bytes"]) == (len(sidecar.data) - kept, "0")
    track, payloads = h.blocks_of(path)
    blocks = c.parse_mkv(path.read_bytes()).blocks
    assert len(blocks) == len(filled.rows) == 40
    sps, pps = h.config_sets(track["codec_private"])
    for k in (38, 39):
        assert filled.rows[k] | {"crc32": ""} == {
            "frame": str(k), "source_frame_number": "", "arrival_ns": "", "sample_ns": "", "flags": str(c.MISSING | c.KEY),
            "byte_offset": str(blocks[k].offset), "byte_size": str(blocks[k].size), "crc32": "",
        }  # fmt: skip
        assert blocks[k].timestamp == c.container_ms(k, 30, 1), "the time of SFF-736"
        assert blocks[k].flags & 0x80 and h.is_key(h.units_of(payloads[k]))
        assert all(u in sps + pps for u in h.units_of(payloads[k]) if h.kind(u) in (h.SPS, h.PPS))
    check_frames(reader, folder, 0, [h.BLACK if p in {0, 5, 6, 38, 39} else p for p in range(40)])


@pytest.mark.external("freemocap")
def test_sft_788_external():
    """SFT-788 Writer: the annotated video of an H.264 camera file. Checks: SFF-916."""


# ---------------------------------------------------------------- the measured rate in the head (SFT-789, SFT-790)

RATES = {"30_as_29.38": ("30/1", 29.38), "30_as_30.02": ("30/1", 30.02), "60_as_59.4": ("60/1", 59.4), "ntsc_as_29.9": ("30000/1001", 29.9)}


def record_rate(writer, folder, form: str, nominal: str, real: float, frames: int = 300) -> bytes:
    """A take of one camera with a nominal and a real rate. Return the bytes of its camera file before its normal end."""
    stream = h.encode(range(frames)) if form == "all_intra" else [h.marked_jpeg(p) for p in range(frames)]
    if form == "all_intra":
        camera, stream = h264_camera(0, [h.annex_b(stream[0])]), [h.annex_b(units) for units in stream]
    else:
        camera = c.camera(0) if form == "jpeg" else c.camera(0, camera_key="0", key_origin=None, encode="h264")
    camera["nominal_rate"] = nominal
    mode = {"mode": "conversion"} if form == "15_frames" else {}
    take = writer.TakeWriter(folder, "synthetic_take", [camera], None, writer=c.WRITER, **mode)
    for position, data in enumerate(stream):
        # The arrival times are up to 1 ms late, so they give another period than a fit.
        arrival = take.take_start_host_ns + 5_000_000 + round(position * 10**9 / real) + position * 104_729 % 1_000_003
        take.write_frame(0, data, arrival, source_frame_number=position)
    live = video_of(folder, 0).read_bytes()
    take.close()
    return live


@pytest.mark.parametrize("form", ["jpeg", "all_intra", "15_frames"])
@pytest.mark.parametrize("rate", RATES)
def test_sft_789_rate(writer, tmp_path, rate, form):
    """SFT-789 Writer: the measured rate in the head of a camera file. Checks: SFF-736, SFF-918."""
    nominal, real = RATES[rate]
    live = record_rate(writer, tmp_path / "take", form, nominal, real)
    path = video_of(tmp_path / "take", 0)
    sidecar = c.check_measured_file(path)
    assert len(sidecar.rows) == 300
    scale, period = c.head_of(c.parse_mkv(path.read_bytes()))
    assert abs(period * real / 10**9 - 1) < 0.0005, "the period of the real rate"
    assert period.bit_length() > 24 and (rate != "60_as_59.4" or c.nominal_head(sidecar)[1].bit_length() <= 24), "one more byte"
    assert c.head_of(c.parse_mkv(live)) == c.nominal_head(sidecar), "the nominal values before the normal end"


def test_sft_789_fit(writer, tmp_path):
    """SFT-789: the times come from the fit when the sidecar has one (SFF-781). Checks: SFF-918."""
    record_rate(writer, tmp_path / "take", "jpeg", "30/1", 29.38)
    assert c.check_measured_file(video_of(tmp_path / "take", 0)).lines("fit_segment"), "a finished capture has a fit (SFT-726)"


@pytest.mark.parametrize("form", ["jpeg", "all_intra", "15_frames"])
def test_sft_789_opencv(writer, tmp_path, form):
    """SFT-789, the sentence about OpenCV. It needs the pinned OpenCV of the dependency group `specs`. Checks: SFF-918."""
    cv2 = pytest.importorskip("cv2")
    record_rate(writer, tmp_path / "take", form, "30/1", 29.38)
    capture = cv2.VideoCapture(str(video_of(tmp_path / "take", 0)), cv2.CAP_FFMPEG)
    assert capture.get(cv2.CAP_PROP_FRAME_COUNT) == 300
    for position in (150, 299, 1, 0):
        capture.set(cv2.CAP_PROP_POS_FRAMES, position)
        assert opencv_mark(capture.read()[1]) == position % 256, f"a jump to frame {position}"


def test_sft_789_missing_rows_and_gap(writer, tmp_path):
    """SFT-789: a gap, and `missing` rows at the start and at the end of camera 0. Checks: SFF-918."""
    folder, period = tmp_path / "take", 34_036_759
    take = writer.TakeWriter(folder, "synthetic_take", [c.camera(0), c.camera(1)], None, writer=c.WRITER)
    for position in range(20):
        arrival = take.take_start_host_ns + period * (position + 1)
        number = position + 3 * (position >= 8)  # the camera lost 3 source frames before position 8
        if position < 16:
            take.write_frame(0, h.marked_jpeg(position) if position else None, arrival + period * (number - position), source_frame_number=number)
        if position == 15:
            take.camera_stopped(0, REASON)
        take.write_frame(1, h.marked_jpeg(position), arrival, source_frame_number=position)
    take.close()
    sidecar = c.check_measured_file(video_of(folder, 0))
    assert [p for p, flag in enumerate(sidecar.integers("flags")) if flag & c.MISSING] == [0, 16, 17, 18, 19]
    assert [p for p, flag in enumerate(sidecar.integers("flags")) if flag & c.GAP] == [8]
    c.check_measured_file(video_of(folder, 1))


@pytest.mark.parametrize("frames", [0, 1])
def test_sft_789_nominal(writer, tmp_path, frames):
    """SFT-789: a run with no frame and a run with one frame have the nominal values. Checks: SFF-918."""
    record_rate(writer, tmp_path / "take", "jpeg", "30/1", 29.38, frames)
    path = video_of(tmp_path / "take", 0)
    assert len(c.check_measured_file(path).rows) == frames
    assert c.head_of(c.parse_mkv(path.read_bytes())) == (1_000_000, 33_333_333)


NOMINAL_FILES = {"G05/audio_clean_kill": {0, 1, 2}, "G05/audio_torn_fragment": {0, 1, 2}, "G18/take": {2}, "G18/no_block": {1}}


@pytest.mark.parametrize("target", ["G01/take", "G04/take", "G12/take", "G19/take", *NOMINAL_FILES])
def test_sft_789_check_on_golden(golden_or_skip, target):
    """SFT-789 on golden folders. An unfinished file and a file that a program completed have the nominal values. Checks: SFF-736, SFF-918."""
    folder = golden_or_skip(*target.split("/"))
    for index in range(len(c.load_json(folder / c.MANIFEST)["cameras"])):
        path = video_of(folder, index)
        if index in NOMINAL_FILES.get(target, ()):
            sidecar = c.read_sidecar(path.with_suffix(".csv"))
            assert c.head_of(c.parse_mkv(path.read_bytes())) == c.nominal_head(sidecar)
        else:
            c.check_measured_file(path)


@pytest.mark.external("Blender")
def test_sft_789_external():
    """SFT-789, the external sentence: Blender (pinned) counts the same number of frames. Checks: SFF-918."""


HEADS = {"29.38": (1_021_103, 34_036_759), "nominal": (1_000_000, 33_333_333), "other_scale": (2_000_000, 33_333_333)}


@pytest.mark.parametrize("impl", c.IMPLS)
@pytest.mark.parametrize("head", HEADS)
@pytest.mark.parametrize("name", ["G01", "G19"])
def test_sft_790_result(reader, js_reader, expected, variant, name, head, impl):
    """SFT-790 Reader: a camera file with the nominal values or with the measured values, the result. Checks: SFF-919."""
    folder = variant(name)
    for path in c.media_files(folder, ".mkv"):
        c.set_head(path, *HEADS[head])
    assert c.result_bytes(impl, reader, js_reader, folder) == expected(name, "take", c.scope_of(impl))


@pytest.mark.parametrize("head", HEADS)
@pytest.mark.parametrize("name", ["G01", "G19"])
def test_sft_790_frames(reader, golden_or_skip, variant, name, head):
    """SFT-790 Reader: the frames and the strict player times do not change. Checks: SFF-919."""
    original, folder = golden_or_skip(name), variant(name)
    for path in c.media_files(folder, ".mkv"):
        c.set_head(path, *HEADS[head])
        assert c.head_of(c.parse_mkv(path.read_bytes())) == HEADS[head]
        file, frames = path.relative_to(folder).as_posix(), h.blocks_of(original / path.relative_to(folder))[1]
        assert [reader.read_frame(folder, file, k) for k in range(len(frames))] == frames
        assert reader.camera_details(folder, file) == reader.camera_details(original, file)
