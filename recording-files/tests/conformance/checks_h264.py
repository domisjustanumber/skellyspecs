"""Shared helpers of the conformance tests SFT-782 to SFT-787: H.264 camera files (SFF-909 to SFF-915).

As `checks_capture.py`, this module imports no implementation. Its parsers use only the standard
library, and they do not share code with the golden generator. PyAV encodes the synthetic streams and
decodes the blocks.
"""

from __future__ import annotations

import io
from fractions import Fraction
from pathlib import Path

import pytest

import checks_capture as c

SLICE, IDR, SEI, SPS, PPS, AUD = 1, 5, 6, 7, 8, 9
LIMITED, FULL = 1, 2  # `Range` of Matroska
JPEG_MATRIX, UNKNOWN_MATRIX = 5, 2  # ITU-T H.273. 2 is also the default of the element, so a writer can leave it out.
ALL_INTRA = "keyint=1:bframes=0:repeat-headers=1"

# ---------------------------------------------------------------- the bit stream


def kind(unit: bytes) -> int:
    return unit[0] & 31


class Bits:
    """The bits of a NAL unit after its header byte, with no emulation prevention byte."""

    def __init__(self, unit: bytes):
        self.text, self.at = "".join(f"{byte:08b}" for byte in unit[1:].replace(b"\0\0\3", b"\0\0")), 0

    def u(self, count: int = 1) -> int:
        self.at += count
        return int(self.text[self.at - count : self.at], 2)

    def ue(self) -> int:
        zeros = self.text.index("1", self.at) - self.at
        self.at += zeros
        return self.u(zeros + 1) - 1

    def se(self) -> int:
        value = self.ue()
        return (value + 1) // 2 if value % 2 else -(value // 2)


def skip_scaling_matrix(bits: Bits) -> None:
    """The 8 scaling lists of a sequence parameter set that is not 4:4:4 (ITU-T H.264, 7.3.2.1.1.1)."""
    for size in [16] * 6 + [64] * 2:
        if bits.u():
            last = following = 8
            for _ in range(size):
                if following:
                    following = (last + bits.se()) % 256
                last = following or last


def parse_sps(unit: bytes) -> dict:
    """The facts of a sequence parameter set that the rules name."""
    bits = Bits(unit)
    out = {"profile": bits.u(8)}
    bits.u(16)
    start = bits.at
    out["id"] = bits.ue()
    out["rest"] = (bits.text[:start], bits.text[bits.at : bits.text.rindex("1")])  # each bit but those of the ID
    out |= {"chroma": 1, "depth": (8, 8)}
    if out["profile"] in (100, 110, 122, 244):
        out["chroma"] = bits.ue()
        out["depth"] = (8 + bits.ue(), 8 + bits.ue())
        bits.u()
        if bits.u():
            skip_scaling_matrix(bits)
    bits.ue()
    order = bits.ue()
    if order == 0:
        bits.ue()
    elif order == 1:
        bits.u()
        bits.se(), bits.se()
        for _ in range(bits.ue()):
            bits.se()
    bits.ue()
    bits.u()
    width, height = 16 * (bits.ue() + 1), 16 * (bits.ue() + 1)
    out["progressive"] = bool(bits.u())
    if not out["progressive"]:
        height *= 2
        bits.u()
    bits.u()
    if bits.u():  # the cropping, in units of 2 samples for a progressive 4:2:0 stream. The tests use no other size.
        left, right, top, bottom = (bits.ue() for _ in range(4))
        width, height = width - 2 * (left + right), height - 2 * (top + bottom)
    out |= {"size": (width, height), "range": None, "matrix": None}
    if bits.u():  # VUI
        if bits.u() and bits.u(8) == 255:
            bits.u(32)
        if bits.u():
            bits.u()
        if bits.u():
            bits.u(3)
            out["range"] = FULL if bits.u() else LIMITED
            if bits.u():
                bits.u(16)
                out["matrix"] = bits.u(8)
    return out


def pps_ids(unit: bytes) -> tuple[int, int]:
    """(the ID of the picture parameter set, the ID of its sequence parameter set)."""
    bits = Bits(unit)
    return bits.ue(), bits.ue()


def slice_header(unit: bytes) -> tuple[int, str, int]:
    """(the first macroblock, the slice type, the ID of the picture parameter set)."""
    bits = Bits(unit)
    return bits.ue(), "PBIpi"[bits.ue() % 5], bits.ue()


def is_key(units: list[bytes]) -> bool:
    return any(kind(unit) == IDR for unit in units)


def is_slice(unit: bytes) -> bool:
    return 1 <= kind(unit) <= 5


def units_of(payload: bytes) -> list[bytes]:
    """The NAL units of a block payload. The 4-byte lengths must divide it with no byte left (SFF-910)."""
    units, at = [], 0
    while at < len(payload):
        size = int.from_bytes(payload[at : at + 4], "big")
        assert 0 < size <= len(payload) - at - 4, "the lengths divide the payload with no byte left"
        units.append(payload[at + 4 : at + 4 + size])
        at += 4 + size
    return units


def config_sets(record: bytes) -> tuple[list[bytes], list[bytes]]:
    """The sequence and the picture parameter sets of an AVCDecoderConfigurationRecord with 4-byte lengths."""
    assert record[0] == 1 and record[4] & 3 == 3, "a configuration record of version 1 with 4-byte lengths"
    at, found = 5, []
    for mask in (31, 255):
        count, at, sets = record[at] & mask, at + 1, []
        for _ in range(count):
            size = int.from_bytes(record[at : at + 2], "big")
            sets.append(record[at + 2 : at + 2 + size])
            at += 2 + size
        found.append(sets)
    assert found[0] and found[1] and at <= len(record)
    assert record[1:4] == found[0][0][1:4], "the profile, the compatibility and the level are those of the first set"
    return found[0], found[1]


# ---------------------------------------------------------------- synthetic streams

BLACK = "black"


def marked_luma(position, width: int = c.WIDTH, height: int = c.HEIGHT) -> bytes:
    """8 vertical bars. Bar k is bright when bit k of the position is 1, else grey. `BLACK` gives a black picture."""
    if position == BLACK:
        return bytes(width * height)
    return b"".join(bytes([200 if position >> bar & 1 else 60]) * (width // 8) for bar in range(8)) * height


def marked_jpeg(position: int, width: int = c.WIDTH, height: int = c.HEIGHT) -> bytes:
    image = pytest.importorskip("PIL.Image").frombytes("L", (width, height), marked_luma(position, width, height)).convert("RGB")
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def encode(positions, params: str = ALL_INTRA, *, profile: str = "high", form: str = "yuv420p", crf: int = 18) -> list[list[bytes]]:
    """The NAL units of each frame of a small stream. It signals no colour range and no matrix, and has no SEI."""
    av = pytest.importorskip("av")
    context = av.CodecContext.create("libx264", "w")
    context.width, context.height, context.pix_fmt = c.WIDTH, c.HEIGHT, form
    context.time_base, context.framerate = Fraction(1, 30), Fraction(30)
    context.options = {"profile": profile, "crf": str(crf), "x264-params": params + ":threads=1"}
    packets = []
    for pts, position in enumerate(positions):
        frame = av.VideoFrame(c.WIDTH, c.HEIGHT, "gray")
        frame.planes[0].update(marked_luma(position))
        # Full range on the two sides keeps the levels, and x264 gets no range to signal.
        frame = frame.reformat(format=form, src_color_range=FULL, dst_color_range=FULL)
        frame.color_range, frame.pts, frame.time_base = 0, pts, Fraction(1, 30)
        packets += context.encode(frame)
    packets += context.encode(None)
    streams = [[part.rstrip(b"\0") for part in bytes(packet).split(b"\0\0\1")[1:]] for packet in packets]
    return [[unit for unit in units if kind(unit) != SEI] for units in streams]


def annex_b(units: list[bytes], short: bool = False, trailing: int = 0) -> bytes:
    """A frame as a camera sends it: a start code before each NAL unit, and zero bytes after each one.

    With `short`, only the first start code has 4 bytes.
    """
    return b"".join((b"\0\0\1" if short and k else b"\0\0\0\1") + unit + bytes(trailing) for k, unit in enumerate(units))


# ---------------------------------------------------------------- decoding


def pictures(private: bytes, payloads: list[bytes]) -> list:
    """The planes of the picture that PyAV makes from each block, as an array of the 4:2:0 planes.

    The time stamp joins a picture to its block, because a decoder can hold pictures back (SFF-914).
    """
    av = pytest.importorskip("av")
    context = av.CodecContext.create("h264", "r")
    context.extradata = private
    found = {}
    for position, payload in enumerate(payloads):
        packet = av.Packet(payload)
        packet.pts, packet.time_base = position, Fraction(1, 30)
        found |= {frame.pts: frame for frame in context.decode(packet)}
    found |= {frame.pts: frame for frame in context.decode(None)}
    assert list(found) == list(range(len(payloads))), "PyAV gives one picture for each block, in the order of the blocks"
    return [found[position].to_ndarray() for position in range(len(payloads))]


def mark_of(planes, height: int = c.HEIGHT, black: int = 0):
    """The position that a picture shows, or `BLACK`. `black` is the luma of black: 0, or 16 for a limited range (SFF-913)."""
    luma = planes[:height]
    if luma.max() <= black + 2:
        assert luma.min() >= black - 2, "each luma sample is at most 2 steps from black"
        assert 126 <= planes[height:].min() and planes[height:].max() <= 130, "each chroma sample is at most 2 steps from 128"
        return BLACK
    bars = luma.reshape(height, 8, -1).mean(axis=(0, 2))
    return sum(int(level > 130) << bar for bar, level in enumerate(bars))


# ---------------------------------------------------------------- the camera file (SFT-782)


def blocks_of(path: Path) -> tuple[dict, list[bytes]]:
    """The track and the block payloads of a camera file."""
    data = path.read_bytes()
    mkv = c.parse_mkv(data)
    return mkv.tracks[0], [data[block.offset : block.offset + block.size] for block in mkv.blocks]


def check_camera_file(path: Path) -> tuple[dict, list[bytes]]:
    """SFT-782: the track, the configuration record, the blocks and the stream of a finished H.264 camera file."""
    sidecar, mkv = c.read_sidecar(path.with_suffix(".csv")), c.parse_mkv(path.read_bytes())
    track, payloads = blocks_of(path)
    assert mkv.doc_type == "matroska" and len(mkv.tracks) == 1
    assert track["codec"] == "V_MPEG4/ISO/AVC" and track["type"] == 1 and track["number"] < 128, "one H.264 video track"
    assert c.BLOCK_GROUP not in mkv.ids and len(payloads) == len(sidecar.rows), "one SimpleBlock for each row"
    num, den = (int(part) for part in sidecar.header["nominal_rate"].split("/"))
    assert mkv.timestamp_scale == 1_000_000 and track["default_duration"] == 10**9 * den // num

    sps, pps = config_sets(track["codec_private"])
    facts = [parse_sps(unit) for unit in sps]
    assert len({fact["id"] for fact in facts}) == len(facts) and len({pps_ids(unit)[0] for unit in pps}) == len(pps), "one set for each ID"
    assert track["range"] in (LIMITED, FULL)
    for fact in facts:
        assert (fact["chroma"], fact["depth"], fact["progressive"]) == (1, (8, 8), True), "8-bit 4:2:0 and progressive"
        assert fact["size"] == (track["width"], track["height"]), "the track has the size after the cropping"
        assert fact["range"] in (None, track["range"]), "a signalled range agrees with `Range`"
        assert fact["matrix"] in (None, UNKNOWN_MATRIX, track.get("matrix", UNKNOWN_MATRIX)), "a signalled matrix agrees"

    others = 0  # the blocks with no key frame since the last key frame
    for position, (block, payload) in enumerate(zip(mkv.blocks, payloads)):
        units = units_of(payload)
        slices = [unit for unit in units if is_slice(unit)]
        headers = [slice_header(unit) for unit in slices]
        assert [first for first, _, _ in headers].count(0) == 1, "one block is one picture"
        assert "B" not in {word for _, word, _ in headers}, "no B-frame"
        assert not any(b"\0\0\1" in unit for unit in units), "no start code"
        assert {kind(unit) for unit in slices} in ({IDR}, {SLICE}), "each slice, or none, is of an IDR picture"
        assert bool(block.flags & 0x80) == is_key(units), "only a key frame has the keyframe flag"
        assert not block.flags & 0x06, "no lacing"
        assert block.track == track["number"] and block.timestamp == c.container_ms(position, num, den), "the time of SFF-736"
        assert all(unit in sps + pps for unit in units if kind(unit) in (SPS, PPS)), "`CodecPrivate` holds each set"
        assert {used for _, _, used in headers} <= {pps_ids(unit)[0] for unit in pps}
        others = 0 if is_key(units) else others + 1
        assert (position or is_key(units)) and others <= 14, "a key frame first, and at most 14 other blocks in a row"
    pictures(track["codec_private"], payloads)
    assert c.count_packets(path) == len(sidecar.rows), "FFmpeg counts the frames of the sidecar"
    return track, payloads


def check_sidecar(path: Path, encoded: bool) -> None:
    """SFT-784: the codec keys, and bit 8 of each row against the keyframe flag of its block."""
    sidecar = c.check_sidecar_common(path)
    assert list(sidecar.header)[len(c.VIDEO_KEYS) :] == c.CODEC_KEYS[: 1 + encoded], "the codec keys come after `display_rotation`"
    assert sidecar.header["video_codec"] == "h264"
    if encoded:
        assert len(sidecar.header["encoder"].split(" ")) >= 3, "the name, the version and the settings of the encoder"
    blocks = c.parse_mkv(path.with_suffix(".mkv").read_bytes()).blocks
    assert [(int(row["byte_offset"]), int(row["byte_size"])) for row in sidecar.rows] == [(b.offset, b.size) for b in blocks]
    assert [bool(flag & c.KEY) for flag in sidecar.integers("flags")] == [bool(b.flags & 0x80) for b in blocks]


# ---------------------------------------------------------------- changed copies of G19


def build_mkv(frames: list[list[bytes]], track: dict, *, live: bool = False) -> bytes:
    """A camera file at 30/1 with the parameters of `track`, written with no muxer, one Cluster for each 5 blocks.

    With `live`, the Segment and each Cluster have an unknown size, as in a file that a muxer did not close.
    """
    e = c.ebml_element

    def master(element_id: int, body: bytes) -> bytes:
        return element_id.to_bytes(4, "big") + b"\x01" + b"\xff" * 7 + body if live else e(element_id, body)

    head = e(
        c.EBML,
        e(0x4286, 1) + e(0x42F7, 1) + e(0x42F2, 4) + e(0x42F3, 8) + e(c.DOC_TYPE, "matroska") + e(c.DOC_TYPE_VERSION, 4) + e(0x4285, 2),
    )
    info = e(c.INFO, e(c.TIMESTAMP_SCALE, 1_000_000) + e(0x4D80, "sft785") + e(0x5741, "sft785"))
    colour = e(c.COLOUR, e(0x55B1, track.get("matrix", UNKNOWN_MATRIX)) + e(0x55B9, track["range"]))
    video = e(c.VIDEO, e(0xB0, track["width"]) + e(0xBA, track["height"]) + colour)
    entry = (
        e(c.TRACK_NUMBER, 1) + e(0x73C5, 1) + e(c.TRACK_TYPE, 1) + e(c.CODEC_ID, "V_MPEG4/ISO/AVC")
        + e(c.DEFAULT_DURATION, 33_333_333) + e(c.CODEC_PRIVATE, track["codec_private"]) + video
    )  # fmt: skip
    body = info + e(c.TRACKS, e(c.TRACK_ENTRY, entry))
    for first in range(0, len(frames), 5):
        start = c.container_ms(first, 30, 1)
        cluster = e(c.CLUSTER_TIMESTAMP, start)
        for position, units in enumerate(frames[first : first + 5], first):
            time = (c.container_ms(position, 30, 1) - start).to_bytes(2, "big")
            payload = b"".join(len(unit).to_bytes(4, "big") + unit for unit in units)
            cluster += e(c.SIMPLE_BLOCK, b"\x81" + time + (b"\x80" if is_key(units) else b"\0") + payload)
        body += master(c.CLUSTER, cluster)
    return head + master(c.SEGMENT, body)


def rewrite_sidecar(path: Path, *, codec: dict | None = None, row=lambda position, fields: fields, footer: list[str] | None = None) -> None:
    """Write a sidecar again. `codec` replaces the codec keys, `row` changes the fields of a row, and `footer` the footer."""
    sidecar = c.read_sidecar(path)
    header = dict(sidecar.header)
    if codec is not None:
        header = {key: value for key, value in header.items() if key not in c.CODEC_KEYS} | codec
    names = sidecar.columns[:-1]
    text = "".join(f"# {key}={value}\n" for key, value in header.items()) + ",".join(sidecar.columns) + "\n"
    for position, old in enumerate(sidecar.rows):
        new = row(position, {name: old[name] for name in names})
        text += c.row_line([new[name] for name in names])
    text += "".join(line + "\n" for line in (sidecar.footer if footer is None else footer))
    path.write_bytes(text.encode("utf-8"))


def put_video(path: Path, data: bytes) -> None:
    """Replace a camera file, and give its byte fields and its flag `key` to the rows. A row with no block keeps no byte field."""
    path.write_bytes(data)
    blocks = c.parse_mkv(data).blocks

    def row(position: int, fields: dict) -> dict:
        if position >= len(blocks):
            return fields | {"byte_offset": "", "byte_size": "", "flags": int(fields["flags"]) & ~c.KEY}
        block = blocks[position]
        flags = int(fields["flags"]) & ~c.KEY | (c.KEY if block.flags & 0x80 else 0)
        return fields | {"byte_offset": block.offset, "byte_size": block.size, "flags": flags}

    rewrite_sidecar(path.with_suffix(".csv"), row=row)
