"""The H.264 parts of the golden generator (recording-files/SPEC.md, SFF-909 to SFF-913; decision J3Y3).

x264 (in PyAV) encodes the frames. The black placeholder of a camera needs no encoder: `placeholder`
builds it from the sequence parameter set of the camera. It is a copy of the function in the script of
decision J3Y3, because a decision script does not change.
"""

from __future__ import annotations

import io
import re
from fractions import Fraction

from goldgen import common

SLICE, IDR, SEI, SPS, PPS, AUD = 1, 5, 6, 7, 8, 9


def kind(unit: bytes) -> int:
    return unit[0] & 31


def units(stream: bytes) -> list[bytes]:
    """The NAL units of a stream with start codes."""
    return [part.rstrip(b"\0") for part in re.split(b"\0\0\1", stream)[1:]]


def encode(pictures: list[bytes], width: int, height: int, options: dict, *, full_range: bool = False, matrix: int = 2) -> list[list[bytes]]:
    """The NAL units of each frame. A picture is its luma plane, and its chroma is grey.

    The stream signals a colour range only with `full_range`, and a matrix only when `matrix` is not 2.
    """
    import av

    form = "yuvj420p" if full_range else "yuv420p"
    context = av.CodecContext.create("libx264", "w")
    context.width, context.height, context.pix_fmt = width, height, form
    context.time_base, context.framerate, context.colorspace = Fraction(1, 30), Fraction(30), matrix
    context.thread_count = 1  # the bytes do not depend on the number of cores
    context.options = options
    frames = []
    for position, luma in enumerate(pictures):
        frame = av.VideoFrame(width, height, form)
        for plane, samples in zip(frame.planes, (luma, *[b"\x80" * (width * height // 4)] * 2)):
            row = width if plane.width == width else width // 2
            assert plane.line_size == row, "the rows have no padding"
            plane.update(samples)
        frame.pts, frame.time_base = position, Fraction(1, 30)
        frames += context.encode(frame)
    frames += context.encode(None)
    assert len(frames) == len(pictures)
    return [units(bytes(packet)) for packet in frames]


def payload(frame: list[bytes]) -> bytes:
    """The block payload of a frame: a 4-byte length before each NAL unit (SFF-910)."""
    return b"".join(len(unit).to_bytes(4, "big") + unit for unit in frame)


def codec_private(frames: list[list[bytes]]) -> bytes:
    """The configuration record of SFF-909. It holds each parameter set of the frames, in order, one time.

    The frames of the camera or of the encoder come first, because the record starts with the profile,
    the compatibility and the level of the first set.
    """
    sps, pps = (list(dict.fromkeys(u for frame in frames for u in frame if kind(u) == wanted)) for wanted in (SPS, PPS))
    record = b"\1" + sps[0][1:4] + b"\xff"  # 6 bits of 1, then the length size minus 1: 3
    for lead, sets in ((0xE0, sps), (0, pps)):
        record += bytes([lead | len(sets)]) + b"".join(len(u).to_bytes(2, "big") + u for u in sets)
    return record + b"\xfd\xf8\xf8\0"  # the profile High: 4:2:0, 8 bits, 8 bits, no extension set


def mux(frames: list[list[bytes]], private: bytes, rate: Fraction, *, colour_range: int, matrix: int) -> bytes:
    """A finished camera file with ready frames. No frame is encoded again."""
    import av

    stream = b"".join(b"\0\0\0\1" + unit for unit in frames[0])  # it gives the muxer the frame size
    sink = io.BytesIO()
    with av.open(io.BytesIO(stream), format="h264") as template, av.open(
        sink, "w", format="matroska", options={"fflags": "+bitexact"}
    ) as container:
        track = container.add_stream_from_template(template.streams.video[0])
        track.codec_context.extradata = private
        track.codec_context.color_range, track.codec_context.colorspace = colour_range, matrix
        track.codec_context.framerate, track.time_base = rate, Fraction(1, 1000)
        for position, frame in enumerate(frames):
            packet = av.Packet(payload(frame))
            packet.stream, packet.time_base = track, Fraction(1, 1000)
            packet.pts = packet.dts = common.container_ms(position, rate)
            packet.is_keyframe = is_key(frame)
            container.mux(packet)
    return sink.getvalue()


def is_key(frame: list[bytes]) -> bool:
    return any(kind(unit) == IDR for unit in frame)


# ---------------------------------------------------------------- the black placeholder of a camera (SFF-913)


def _ue(value: int) -> str:
    bits = f"{value + 1:b}"
    return "0" * (len(bits) - 1) + bits


def _nal(header: int, bits: str) -> bytes:
    """The NAL unit of a bit string: the stop bit, the padding and the emulation prevention bytes."""
    bits += "1"
    bits += "0" * (-len(bits) % 8)
    out, zeros = bytearray([header]), 0
    for byte in int(bits, 2).to_bytes(len(bits) // 8, "big"):
        if zeros >= 2 and byte <= 3:
            out.append(3)
            zeros = 0
        out.append(byte)
        zeros = zeros + 1 if byte == 0 else 0
    return bytes(out)


class _Bits:
    def __init__(self, unit: bytes):
        self.text, self.at = "".join(f"{byte:08b}" for byte in unit[1:].replace(b"\0\0\3", b"\0\0")), 0

    def u(self, count: int) -> int:
        self.at += count
        return int(self.text[self.at - count : self.at], 2)

    def ue(self) -> int:
        zeros = self.text.index("1", self.at) - self.at
        self.at += zeros
        return self.u(zeros + 1) - 1


def placeholder(sps: bytes, black: int, new_id: int = 1) -> list[bytes]:
    """[SPS, PPS, IDR slice] of a picture whose luma is `black`. The SPS is that of the camera with another ID."""
    bits = _Bits(sps)
    profile = bits.u(8)
    bits.u(16)
    id_start = bits.at
    bits.ue()
    id_end = bits.at
    if profile in (100, 110, 122, 244):
        assert bits.ue() == 1  # 4:2:0
        assert (bits.ue(), bits.ue(), bits.u(1), bits.u(1)) == (0, 0, 0, 0)  # 8-bit, no scaling matrix
    frame_num_bits = bits.ue() + 4
    order_type = bits.ue()
    assert order_type in (0, 2)
    order_bits = bits.ue() + 4 if order_type == 0 else 0
    bits.ue()
    bits.u(1)
    macroblocks = (bits.ue() + 1) * (bits.ue() + 1)
    assert bits.u(1) == 1  # progressive
    body = bits.text[: bits.text.rindex("1")]
    own_sps = _nal(sps[0], body[:id_start] + _ue(new_id) + body[id_end:])
    # CAVLC, first QP 28, the slice controls the deblocking filter
    own_pps = _nal(0x68, _ue(new_id) + _ue(new_id) + "00" + _ue(0) * 3 + "000" + _ue(3) + _ue(0) * 2 + "100")
    header = _ue(0) + _ue(7) + _ue(new_id) + "0" * frame_num_bits + _ue(0) + "0" * order_bits + "00" + _ue(0) + _ue(1)
    # Each macroblock: Intra 16x16 with DC prediction. At QP 28 one DC level is one step of each sample, so the level
    # of the first macroblock moves the first prediction (128) to black. Each other macroblock has no coefficient.
    level = f"{2 * (128 - black) - 3 - 30:012b}"
    first = _ue(3) + "11" + "000101" + "0" * 15 + "1" + level + "1"
    return [own_sps, own_pps, _nal(0x65, header + first + (_ue(3) + "111") * (macroblocks - 1))]
