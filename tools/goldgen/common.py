"""Shared code of the golden generator (decision G21H item 9).

The generator writes the golden folders of recording-files/SPEC.md Appendix A from synthetic input. This module
holds the parts that more than one golden folder uses. It is not the reader and not the writer of an
implementation: it writes each file directly from the text of the spec, and it derives each expected reader
result from its own input, not from a read of the files.

`jpeg_frame` needs the dependency group ``golden``. Each other function needs only the standard
library.
"""

from __future__ import annotations

import hashlib
import json
import zlib
from fractions import Fraction
from pathlib import Path

FORMAT_VERSION = "2.0.0-alpha.1"  # SFF-710
WRITER = "skellyspecs-goldgen 1.0.0"
FITTER = "goldgen-truth"
FITTER_VERSION = "1.0.0"
MEDIA_FOLDER = "synchronized_videos"

# ---------------------------------------------------------------- JSON and sums


def canonical_json(value: object) -> bytes:
    """The RFC 8785 form of a value that holds no float, no integer of 2^53 or more and only ASCII keys.

    Under these limits, sorted compact ``json.dumps`` gives the bytes of RFC 8785: the two differ only
    in the number form of a float and in the sort order of keys outside the Basic Multilingual Plane.
    """

    def check(v: object) -> None:
        if isinstance(v, dict):
            for key, item in v.items():
                assert isinstance(key, str) and key.isascii(), key
                check(item)
        elif isinstance(v, list):
            for item in v:
                check(item)
        elif isinstance(v, int) and not isinstance(v, bool):
            assert abs(v) < 2**53, v
        else:
            assert v is None or isinstance(v, (str, bool)), repr(v)

    check(value)
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def file_json(value: dict) -> bytes:
    """A JSON file of the take folder (SFF-700, SFF-702): the members stay in the order given."""
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode()


def thousandths(n: int) -> int | float:
    """n / 1000 as the JSON number of SFF-728: an integer when it has no fraction."""
    return n // 1000 if n % 1000 == 0 else n / 1000


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sums_text(folder: Path) -> str:
    """The text of ``SHA256SUMS``: one line for each file below ``folder``, in order of the path bytes."""
    paths = sorted(
        (p.relative_to(folder).as_posix().encode(), p)
        for p in folder.rglob("*")
        if p.is_file() and p.name != "SHA256SUMS"
    )
    return "".join(f"{sha256_hex(p.read_bytes())}  {rel.decode()}\n" for rel, p in paths)


# ---------------------------------------------------------------- timing sidecars (sections 7, 8, 10, 11)


def csv_row(fields: list) -> str:
    """One data row with its CRC and its LF (SFF-744). None is an empty field."""
    body = ",".join("" if f is None else str(f) for f in fields)
    return f"{body},{zlib.crc32(body.encode()):08x}\n"


def sidecar(header: dict, columns: list[str], rows: list[list], footer: list[str]) -> bytes:
    lines = [f"# {key}={'' if value is None else value}\n" for key, value in header.items()]
    lines.append(",".join([*columns, "crc32"]) + "\n")
    lines += [csv_row(row) for row in rows]
    lines += [line + "\n" for line in footer]
    return "".join(lines).encode()


def fit_line() -> str:
    return f"# fit fitter={FITTER} fitter_version={FITTER_VERSION} fitter_params={{}}"


def video_fitted_ns(t0_ns: int, period_ps: int, d: int) -> int:
    return t0_ns + d * period_ps // 1000  # SFF-777


def audio_fitted_ns(t0_ns: int, period_fs: int, n0: int, n: int) -> int:
    return t0_ns + (n - n0) * period_fs // 10**6  # SFF-779


def take_header(kind: str, take: dict, group_size: int, audio_count: int) -> dict:
    """The header keys from ``skellyspecs`` to ``audio_count`` (sections 8 and 10)."""
    return {
        "skellyspecs": kind,
        "format_version": FORMAT_VERSION,
        "writer": WRITER,
        "take_uuid": take["take_uuid"],
        "take_start_host_ns": take["take_start_host_ns"],
        "take_start_utc_ns": take["take_start_utc_ns"],
        "utc_offset_min": take["utc_offset_min"],
        "clock": take["clock"],
        "clock_hz": take["clock_hz"],
        "group_size": group_size,
        "audio_count": audio_count,
    }


# ---------------------------------------------------------------- camera identity (SFF-752, SFF-720)


def camera_key(identity: str) -> str:
    return hashlib.sha256(identity.encode()).digest()[:8].hex()


# ---------------------------------------------------------------- media (sections 6 and 9)
# The import of Pillow is inside the function, so that the default test run, which has no golden
# dependency, can import this module.


def jpeg_frame(width: int, height: int, position: int, shade: int, flash: bool) -> bytes:
    """A synthetic frame: a dark field with a square that moves with the position, or a white flash."""
    import io

    from PIL import Image, ImageDraw

    image = Image.new("RGB", (width, height), (255, 255, 255) if flash else (shade, 40, 80 - shade))
    if not flash:
        x = position % (width - 8)
        ImageDraw.Draw(image).rectangle((x, 20, x + 7, 27), fill=(200, 200, 60))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def container_ms(position: int, rate: Fraction) -> int:
    """The container timestamp of SFF-736: position / rate in ms, rounded half up."""
    return (2 * position * rate.denominator * 1000 + rate.numerator) // (2 * rate.numerator)


def _vint(data: bytes, at: int, keep_marker: bool) -> tuple[int, int]:
    length = 9 - data[at].bit_length()
    value = int.from_bytes(data[at : at + length], "big")
    return (value if keep_marker else value & ((1 << (7 * length)) - 1)), at + length


def ebml_children(data: bytes, start: int, end: int):
    """Yield (element ID, payload offset, payload size) for each element from start to end."""
    at = start
    while at < end:
        element_id, at = _vint(data, at, keep_marker=True)
        size, at = _vint(data, at, keep_marker=False)
        yield element_id, at, size
        at += size


SEGMENT, CLUSTER, SIMPLE_BLOCK = 0x18538067, 0x1F43B675, 0xA3


def click_pcm(n_samples: int, click_samples: list[int]) -> bytes:
    """Mono s16 silence with a click of 48 samples (1 ms at 48 kHz) at each given sample index."""
    import array

    pcm = array.array("h", bytes(2 * n_samples))
    for first in click_samples:
        for i in range(48):
            pcm[first + i] = (24000 if i % 12 < 6 else -24000) * (48 - i) // 48
    return pcm.tobytes()
