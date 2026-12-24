"""The media files: Matroska, JPEG and fragmented MP4 (SPEC.md sections 6 and 9).

The parsers use only the standard library. The decoders use PyAV and Pillow through `pytest.importorskip`.
"""

from __future__ import annotations

import array
import struct
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from checks_timing import OVERFLOW, SILENCE, read_sidecar

# ---------------------------------------------------------------- Matroska (section 6)

EBML, SEGMENT, CLUSTER, SIMPLE_BLOCK, BLOCK_GROUP = 0x1A45DFA3, 0x18538067, 0x1F43B675, 0xA3, 0xA0
INFO, TRACKS, TRACK_ENTRY, VIDEO, PROJECTION = 0x1549A966, 0x1654AE6B, 0xAE, 0xE0, 0x7670
DOC_TYPE, DOC_TYPE_VERSION, TIMESTAMP_SCALE, CLUSTER_TIMESTAMP = 0x4282, 0x4287, 0x2AD7B1, 0xE7
TRACK_NUMBER, TRACK_TYPE, CODEC_ID, DEFAULT_DURATION = 0xD7, 0x83, 0x86, 0x23E383
MASTERS = {EBML, SEGMENT, CLUSTER, INFO, TRACKS, TRACK_ENTRY, VIDEO, PROJECTION}
# The elements that end a Cluster of unknown size: the children of the Segment.
SEGMENT_CHILDREN = {0x114D9B74, INFO, TRACKS, CLUSTER, 0x1C53BB6B, 0x1254C367, 0x1941A469, 0x1043A770}


def ebml_elements(data: bytes, at: int = 0, end: int | None = None, parent: int = 0, open_size: bool = False):
    """Yield (ID, payload offset, payload size, parent ID) for each complete element, in file order.

    The walk goes into each master element, also one of unknown size and one that the file end cuts.
    It stops at the first element that is not complete (SFF-740). It returns the offset of its stop.
    """
    end = len(data) if end is None else min(end, len(data))
    while at < end:
        id_length = 9 - data[at].bit_length()
        size_at = at + id_length
        if id_length > 4 or size_at >= end or data[size_at] == 0:
            return at
        element_id = int.from_bytes(data[at:size_at], "big")
        if open_size and parent == CLUSTER and element_id in SEGMENT_CHILDREN:
            return at
        size_length = 9 - data[size_at].bit_length()
        body = size_at + size_length
        if body > end:
            return at
        ones = (1 << (7 * size_length)) - 1
        size = int.from_bytes(data[size_at:body], "big") & ones
        unknown = size == ones
        if element_id in MASTERS:
            yield element_id, body, None if unknown else size, parent
            stop = end if unknown else body + size
            reached = yield from ebml_elements(data, body, stop, element_id, unknown)
            if not unknown and stop > end:
                return reached  # the file end cuts this master element
            at = reached if unknown else stop
            continue
        if unknown or body + size > end:
            return at
        yield element_id, body, size, parent
        at = body + size
    return at


@dataclass
class Block:
    track: int
    track_bytes: int  # the length of the track number in the block header (SFF-739)
    timestamp: int  # the Cluster timestamp plus the block timestamp, in TimestampScale units
    flags: int
    offset: int  # of the payload, from the start of the file
    size: int  # of the payload
    end: int


@dataclass
class Mkv:
    doc_type: str = ""
    doc_type_version_at: int = 0  # the offset of the payload of DocTypeVersion
    timestamp_scale: int | None = None
    tracks: list = field(default_factory=list)  # each: number, type, codec, default_duration
    blocks: list = field(default_factory=list)  # the complete SimpleBlocks, in file order
    ids: set = field(default_factory=set)
    header_end: int = 0  # the end of the header (SFF-910), 0 when it has no complete Tracks

    @property
    def blocks_end(self) -> int:
        """The offset after the last complete block, or the end of the header."""
        return self.blocks[-1].end if self.blocks else self.header_end


def parse_mkv(data: bytes) -> Mkv:
    assert data[:4] == b"\x1a\x45\xdf\xa3", "a camera file starts with the EBML magic (SFF-864)"
    out, cluster_time = Mkv(), 0
    for element_id, at, size, parent in ebml_elements(data):
        out.ids.add(element_id)
        if parent == SEGMENT and size is not None and at + size <= len(data) and TRACKS in out.ids and CLUSTER not in out.ids:
            out.header_end = at + size
        if size is None or element_id in MASTERS:
            if element_id == TRACK_ENTRY:
                out.tracks.append({})
            continue
        payload = data[at : at + size]
        number = int.from_bytes(payload, "big")
        if element_id == DOC_TYPE:
            out.doc_type = payload.decode()
        elif element_id == DOC_TYPE_VERSION:
            out.doc_type_version_at = at
        elif element_id == TIMESTAMP_SCALE:
            out.timestamp_scale = number
        elif parent == TRACK_ENTRY and element_id in (TRACK_NUMBER, TRACK_TYPE, DEFAULT_DURATION):
            out.tracks[-1][{TRACK_NUMBER: "number", TRACK_TYPE: "type", DEFAULT_DURATION: "default_duration"}[element_id]] = number
        elif parent == TRACK_ENTRY and element_id == CODEC_ID:
            out.tracks[-1]["codec"] = payload.decode()
        elif element_id == CLUSTER_TIMESTAMP:
            cluster_time = number
        elif element_id == SIMPLE_BLOCK:
            track_bytes = 9 - payload[0].bit_length()
            track = int.from_bytes(payload[:track_bytes], "big") & ((1 << (7 * track_bytes)) - 1)
            relative = int.from_bytes(payload[track_bytes : track_bytes + 2], "big", signed=True)
            header = track_bytes + 3
            out.blocks.append(
                Block(track, track_bytes, cluster_time + relative, payload[track_bytes + 2], at + header, size - header, at + size)
            )
    return out


def ebml_number(value: int, length: int | None = None) -> bytes:
    """An EBML variable-size integer, with the smallest length or with a given length."""
    length = length or next(n for n in range(1, 9) if value < (1 << (7 * n)) - 1)
    return ((1 << (7 * length)) | value).to_bytes(length, "big")


def ebml_element(element_id: int, payload: bytes | int | str) -> bytes:
    if isinstance(payload, int):
        payload = payload.to_bytes(max(1, (payload.bit_length() + 7) // 8), "big")
    elif isinstance(payload, str):
        payload = payload.encode()
    return element_id.to_bytes((element_id.bit_length() + 7) // 8, "big") + ebml_number(len(payload)) + payload


def container_ms(position: int, num: int, den: int) -> int:
    """The container timestamp of SFF-736: position / rate in ms, rounded half up."""
    return (2 * position * den * 1000 + num) // (2 * num)


def build_mkv(jpegs: list[bytes], width: int, height: int, track_bytes: list[int], num: int = 30, den: int = 1) -> bytes:
    """A small camera file, written with no muxer (SFT-713, decision G21H item 7).

    It has one `V_MJPEG` track with the number 1 and one Cluster for each 5 frames. `track_bytes` gives,
    for each frame, the length of the track number in its block header: 1 (`81`) or 2 (`40 01`).
    """
    header = ebml_element(
        EBML,
        ebml_element(0x4286, 1) + ebml_element(0x42F7, 1) + ebml_element(0x42F2, 4) + ebml_element(0x42F3, 8)
        + ebml_element(DOC_TYPE, "matroska") + ebml_element(DOC_TYPE_VERSION, 4) + ebml_element(0x4285, 2),
    )  # fmt: skip
    info = ebml_element(INFO, ebml_element(TIMESTAMP_SCALE, 1_000_000) + ebml_element(0x4D80, "sft713") + ebml_element(0x5741, "sft713"))
    video = ebml_element(VIDEO, ebml_element(0xB0, width) + ebml_element(0xBA, height))
    entry = (
        ebml_element(TRACK_NUMBER, 1) + ebml_element(0x73C5, 1) + ebml_element(TRACK_TYPE, 1)
        + ebml_element(CODEC_ID, "V_MJPEG") + ebml_element(DEFAULT_DURATION, 10**9 * den // num) + video
    )  # fmt: skip
    body = info + ebml_element(TRACKS, ebml_element(TRACK_ENTRY, entry))
    for first in range(0, len(jpegs), 5):
        start = container_ms(first, num, den)
        cluster = ebml_element(CLUSTER_TIMESTAMP, start)
        for position in range(first, min(first + 5, len(jpegs))):
            relative = container_ms(position, num, den) - start
            block = ebml_number(1, track_bytes[position]) + relative.to_bytes(2, "big") + b"\x80" + jpegs[position]
            cluster += ebml_element(SIMPLE_BLOCK, block)
        body += ebml_element(CLUSTER, cluster)
    return header + ebml_element(SEGMENT, body)


# ---------------------------------------------------------------- JPEG

SOI, SOS, DHT, APP0, APP1 = 0xD8, 0xDA, 0xC4, 0xE0, 0xE1


def jpeg_segments(data: bytes) -> list[tuple[int, int, int]]:
    """(marker, start, end) of each segment from SOI to the SOS header."""
    assert data[:2] == b"\xff\xd8", "a JPEG starts with SOI"
    out, at = [], 2
    while data[at] == 0xFF:
        marker = data[at + 1]
        end = at + 2 + int.from_bytes(data[at + 2 : at + 4], "big")
        out.append((marker, at, end))
        at = end
        if marker == SOS:
            break
    return out


def jpeg_without(data: bytes, markers: set[int]) -> bytes:
    """The JPEG with each segment of the given markers removed."""
    for marker, start, end in reversed(jpeg_segments(data)):
        if marker in markers:
            data = data[:start] + data[end:]
    return data


def jpeg_frame(data: bytes) -> tuple:
    """(marker, width, height, the H/V factors of each component) of the frame header of a JPEG."""
    for marker, start, _ in jpeg_segments(data):
        if 0xC0 <= marker <= 0xCF and marker not in (DHT, 0xC8, 0xCC):
            height, width, count = data[start + 5] << 8 | data[start + 6], data[start + 7] << 8 | data[start + 8], data[start + 9]
            return marker, width, height, tuple(data[start + 11 + 3 * i] for i in range(count))
    raise AssertionError("the JPEG has no frame header")


def exif_segment(orientation: int) -> bytes:
    """An APP1 segment with an EXIF orientation tag (0x0112)."""
    tiff = b"II*\x00" + struct.pack("<IH", 8, 1) + struct.pack("<HHIHH", 0x0112, 3, 1, orientation, 0) + bytes(4)
    payload = b"Exif\x00\x00" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def exif_orientation(data: bytes) -> int | None:
    for marker, start, end in jpeg_segments(data):
        if marker == APP1 and data[start + 4 : start + 10] == b"Exif\x00\x00":
            tiff = data[start + 10 : end]
            order = "<" if tiff[:2] == b"II" else ">"
            (ifd,) = struct.unpack(order + "I", tiff[4:8])
            (count,) = struct.unpack(order + "H", tiff[ifd : ifd + 2])
            for i in range(count):
                tag, _, _, value = struct.unpack(order + "HHIH", tiff[ifd + 2 + 12 * i : ifd + 12 + 12 * i])
                if tag == 0x0112:
                    return value
    return None


# ---------------------------------------------------------------- ISO BMFF (section 9)


def boxes(data: bytes, at: int, end: int) -> list[tuple[bytes, int, int]]:
    """(kind, payload offset, end offset) of each complete box from `at` to `end`. A torn box ends the walk."""
    out = []
    while at + 8 <= end:
        size, kind = int.from_bytes(data[at : at + 4], "big"), data[at + 4 : at + 8]
        body = at + 8
        if size == 1:
            size, body = int.from_bytes(data[at + 8 : at + 16], "big"), at + 16
        elif size == 0:
            size = end - at
        if size < body - at or at + size > end:
            break
        out.append((kind, body, at + size))
        at += size
    return out


def box(data: bytes, at: int, end: int, *path: bytes) -> tuple[int, int]:
    """(payload offset, end offset) of the first box of a path of kinds."""
    for kind in path:
        found = [(body, stop) for k, body, stop in boxes(data, at, end) if k == kind]
        assert found, f"the box {kind} exists"
        at, end = found[0]
    return at, end


@dataclass
class Mp4:
    kinds: list = field(default_factory=list)  # the kinds of the complete top boxes
    traks: int = 0
    mvex: bool = False
    timescale: int = 0
    moov_samples: int = 0  # the entries of stts, stsc and stco, and the samples of stsz
    entry: bytes = b""  # the kind of the sample entry
    channels: int = 0
    pre_skip: int = 0
    output_gain: int = 0
    fragments: list = field(default_factory=list)  # each complete: tfdt, samples, tfhd_flags, tfdt_version, truns, trafs
    complete_end: int = 0  # the offset after the last complete fragment, or after the moov


def parse_mp4(data: bytes) -> Mp4:
    out = Mp4()
    top = boxes(data, 0, len(data))
    out.kinds = [kind for kind, _, _ in top]
    assert out.kinds[:2] == [b"ftyp", b"moov"], "the audio file starts with ftyp and moov (SFF-760)"
    _, moov, moov_end = top[1]
    out.complete_end = moov_end
    inside = [kind for kind, _, _ in boxes(data, moov, moov_end)]
    out.traks, out.mvex = inside.count(b"trak"), b"mvex" in inside
    media, media_end = box(data, moov, moov_end, b"trak", b"mdia")
    mdhd, _ = box(data, media, media_end, b"mdhd")
    out.timescale = int.from_bytes(data[mdhd + (20 if data[mdhd] == 1 else 12) :][:4], "big")
    table, table_end = box(data, media, media_end, b"minf", b"stbl")
    for kind, body, _ in boxes(data, table, table_end):
        if kind in (b"stts", b"stsc", b"stco", b"co64"):
            out.moov_samples += int.from_bytes(data[body + 4 : body + 8], "big")
        elif kind == b"stsz":
            out.moov_samples += int.from_bytes(data[body + 8 : body + 12], "big")
    stsd, stsd_end = box(data, table, table_end, b"stsd")
    (first_entry, entry, entry_end) = boxes(data, stsd + 8, stsd_end)[0]
    out.entry = first_entry
    dops, _ = box(data, entry + 28, entry_end, b"dOps")  # 28 bytes: the fields of an audio sample entry
    _, out.channels, out.pre_skip, _, out.output_gain = struct.unpack(">BBHIh", data[dops : dops + 10])
    trex, _ = box(data, moov, moov_end, b"mvex", b"trex")
    trex_duration = int.from_bytes(data[trex + 12 : trex + 16], "big")
    for index, (kind, body, stop) in enumerate(top):
        if kind != b"moof":
            continue
        if index + 1 >= len(top) or top[index + 1][0] != b"mdat":
            break  # the mdat of this fragment is torn or absent (SFF-792)
        trafs = [(b_, s_) for k_, b_, s_ in boxes(data, body, stop) if k_ == b"traf"]
        traf, traf_end = trafs[0]
        parts = boxes(data, traf, traf_end)
        tfhd = next(b_ for k_, b_, _ in parts if k_ == b"tfhd")
        tfdt = next(b_ for k_, b_, _ in parts if k_ == b"tfdt")
        truns = [b_ for k_, b_, _ in parts if k_ == b"trun"]
        tfhd_flags = int.from_bytes(data[tfhd + 1 : tfhd + 4], "big")
        at = tfhd + 8 + (8 if tfhd_flags & 1 else 0) + (4 if tfhd_flags & 2 else 0)
        duration = int.from_bytes(data[at : at + 4], "big") if tfhd_flags & 8 else trex_duration
        samples = 0
        for trun in truns:
            flags = int.from_bytes(data[trun + 1 : trun + 4], "big")
            count = int.from_bytes(data[trun + 4 : trun + 8], "big")
            if not flags & 0x100:
                samples += count * duration
                continue
            at = trun + 8 + (4 if flags & 1 else 0) + (4 if flags & 4 else 0)
            step = 4 * sum(1 for bit in (0x100, 0x200, 0x400, 0x800) if flags & bit)
            samples += sum(int.from_bytes(data[at + i * step :][:4], "big") for i in range(count))
        version = data[tfdt]
        out.fragments.append(
            {
                "tfdt": int.from_bytes(data[tfdt + 4 : tfdt + (12 if version == 1 else 8)], "big"),
                "tfdt_version": version, "tfhd_flags": tfhd_flags, "truns": len(truns), "trafs": len(trafs),
                "samples": samples,
            }  # fmt: skip
        )
        out.complete_end = top[index + 1][2]
    return out


def media_complete_end(path: Path) -> int:
    """The offset after the last complete block of a camera file, or the last complete fragment of an audio file."""
    data = path.read_bytes()
    if path.suffix == ".mkv":
        return parse_mkv(data).blocks_end if len(data) >= 4 else 0
    has_header = [kind for kind, _, _ in boxes(data, 0, len(data))][:2] == [b"ftyp", b"moov"]
    return parse_mp4(data).complete_end if has_header else 0


def torn_bytes_of_pair(media: Path) -> int:
    """`torn_bytes` of a device pair, as the sum of SFF-791."""
    sidecar = read_sidecar(media.with_suffix(".csv"))
    tail = 0 if sidecar.finished else media.stat().st_size - media_complete_end(media)
    return sidecar.torn + tail


def audio_usable_samples(media: Path) -> int:
    """The usable length of an audio file (SFF-785)."""
    sidecar = read_sidecar(media.with_suffix(".csv"))
    mp4 = parse_mp4(media.read_bytes())
    held = max(0, sum(fragment["samples"] for fragment in mp4.fragments) - mp4.pre_skip)
    return min(sum(n for n in sidecar.integers("n_samples")), held)


def audio_whole_blocks(media: Path) -> int:
    """The number of first usable rows whose every sample is in a complete fragment (SFF-792).

    Sample n of a row is decoded sample n − `file_sample_offset`, and decoded sample 0 is the first
    sample after the pre-skip (SFF-766).
    """
    sidecar = read_sidecar(media.with_suffix(".csv"))
    mp4 = parse_mp4(media.read_bytes())
    held = sum(fragment["samples"] for fragment in mp4.fragments) - mp4.pre_skip
    offset = int(sidecar.header["file_sample_offset"])
    blocks = zip(sidecar.integers("first_sample"), sidecar.integers("n_samples"))
    return next((count for count, (first, n) in enumerate(blocks) if first + n - offset > held), len(sidecar.rows))


# ---------------------------------------------------------------- decoding (decision G21H item 8)


def decode_jpeg(data: bytes):
    """Decode one stored frame with PyAV. Return a Pillow image in RGB."""
    av = pytest.importorskip("av")
    pytest.importorskip("PIL")
    context = av.CodecContext.create("mjpeg", "r")
    frames = context.decode(av.Packet(data)) + context.decode(None)
    assert len(frames) == 1, "PyAV decodes one frame from the stored bytes"
    return frames[0].to_image().convert("RGB")


def count_packets(path: Path) -> int:
    """The number of frames that the pinned FFmpeg (through PyAV) finds in a camera file."""
    av = pytest.importorskip("av")
    with av.open(str(path)) as container:
        return sum(1 for packet in container.demux(video=0) if packet.size)


def decode_audio(path: Path) -> list:
    """Decode an audio file with PyAV. Return one float array for each channel.

    PyAV drops the pre-skip samples and applies no output gain, so index 0 is sample 0 (SFF-766).
    """
    av = pytest.importorskip("av")
    with av.open(str(path)) as container:
        channels = None
        for frame in container.decode(audio=0):
            assert frame.format.name == "fltp" and frame.sample_rate == 48000
            channels = channels or [array.array("f") for _ in frame.planes]
            for channel, plane in zip(channels, frame.planes):
                channel.frombytes(bytes(plane)[: 4 * frame.samples])
    return channels


def click_onsets(samples) -> list[int]:
    """The first sample of each click: a magnitude of 0.3 or more after 100 ms of quiet (G01_CHOICES item 11)."""
    loud = [i for i, v in enumerate(samples) if abs(v) >= 0.3]
    return [i for k, i in enumerate(loud) if k == 0 or i - loud[k - 1] > 4800]


# ---------------------------------------------------------------- SFT-711: the camera file


def check_camera_file(mkv_path: Path) -> Mkv:
    """SFT-711: one `V_MJPEG` track, one keyframe SimpleBlock for each frame, index timestamps, no rotation."""
    data = mkv_path.read_bytes()
    sidecar = read_sidecar(mkv_path.with_suffix(".csv"))
    mkv = parse_mkv(data)
    assert mkv.doc_type == "matroska"
    assert len(mkv.tracks) == 1 and mkv.tracks[0]["codec"] == "V_MJPEG" and mkv.tracks[0]["type"] == 1, "one V_MJPEG track"
    assert mkv.tracks[0]["number"] < 128
    assert BLOCK_GROUP not in mkv.ids and len(mkv.blocks) == len(sidecar.rows), "one SimpleBlock for each frame"
    num, den = (int(part) for part in sidecar.header["nominal_rate"].split("/"))
    assert mkv.timestamp_scale == 1_000_000
    assert mkv.tracks[0]["default_duration"] == 10**9 * den // num, "DefaultDuration is the frame period, rounded down"
    for position, block in enumerate(mkv.blocks):
        assert block.track == mkv.tracks[0]["number"]
        assert block.flags & 0x80 and not block.flags & 0x06, "each block is a keyframe and has no lacing (SFF-733)"
        assert block.timestamp == container_ms(position, num, den), "the timestamps are the index timestamps of SFF-736"
        payload = data[block.offset : block.offset + block.size]
        assert exif_orientation(payload) is None, "no EXIF orientation exists (SFF-735)"
        # The input of the tests has no APPn segment but JFIF. So any other APPn segment is added data (SFF-737).
        assert all(marker == APP0 for marker, _, _ in jpeg_segments(payload) if 0xE0 <= marker <= 0xEF)
    assert not {PROJECTION, 0x7671, 0x7672, 0x7673, 0x7674, 0x7675} & mkv.ids, "no rotation element exists (SFF-735)"
    assert count_packets(mkv_path) == len(sidecar.rows), "FFmpeg counts the frames of the sidecar"
    return mkv


# ---------------------------------------------------------------- SFT-720: the audio file and its sidecar


def check_audio_pair(m4a_path: Path) -> Mp4:
    """SFT-720: the boxes of SFF-760, the fragments, `dOps`, the `mfra` box, and the rows and counts of the sidecar."""
    mp4 = parse_mp4(m4a_path.read_bytes())
    sidecar = read_sidecar(m4a_path.with_suffix(".csv"))
    count = len(mp4.fragments)
    assert mp4.kinds == [b"ftyp", b"moov"] + [b"moof", b"mdat"] * count + [b"mfra"], "moof and mdat pairs, then mfra"
    assert mp4.traks == 1 and mp4.mvex and mp4.entry == b"Opus" and mp4.moov_samples == 0 and mp4.timescale == 48000
    for fragment in mp4.fragments:
        assert fragment["trafs"] == 1 and fragment["truns"] == 1 and fragment["tfdt_version"] == 1
        assert fragment["tfhd_flags"] & 0x020000, "tfhd has the flag default-base-is-moof"
    assert mp4.fragments[0]["tfdt"] == 0
    assert all(abs(fragment["samples"] - 48000) <= 960 for fragment in mp4.fragments[:-1]), "fragments of about 1 s"
    assert mp4.fragments[-1]["samples"] <= 48000 + 960
    assert mp4.channels in (1, 2) and mp4.channels == int(sidecar.header["channels"])
    assert mp4.output_gain == 0 and mp4.pre_skip > 0, "`dOps` has output gain 0 and a pre-skip"
    firsts, sizes, flags = (sidecar.integers(column) for column in ("first_sample", "n_samples", "flags"))
    assert firsts[0] == 0 and all(firsts[k] == firsts[k - 1] + sizes[k - 1] for k in range(1, len(firsts))), "contiguous rows"
    assert sidecar.integers("block") == list(range(len(firsts)))
    (end,) = sidecar.lines("end")
    silent = [size for size, flag in zip(sizes, flags) if flag & SILENCE]
    assert [int(end[key]) for key in ("rows", "samples", "gaps", "silence_samples")] == [len(firsts), sum(sizes), len(silent), sum(silent)]
    assert all(flag & ~(OVERFLOW | SILENCE) == 0 for flag in flags)
    # The bitrate is 0.5 to 1.2 times the setting of SFF-762 (128 kbit/s for each channel, VBR): the tolerance
    # of the Pass text of SFT-720. The click signal of the tests gives about 0.72 of the target on the golden files.
    target = 128 * mp4.channels
    kbits = len(m4a_path.read_bytes()) * 8 / (sum(sizes) / 48000) / 1000
    assert 0.5 * target <= kbits <= 1.2 * target, f"the bitrate {kbits:.0f} kbit/s is near {target} kbit/s (SFF-762)"
    return mp4


# ---------------------------------------------------------------- tracking Parquet (section 16)


def stored_size(camera_file: Path) -> tuple[int, int]:
    """The width and height of the stored JPEG frames of a camera file. PyAV decodes (decision G21H item 8)."""
    av = pytest.importorskip("av")
    with av.open(str(camera_file)) as container:
        stream = container.streams.video[0]
        return stream.width, stream.height
