"""The timing sidecars: the CSV form, the fit and the times of a camera and of the audio (SPEC.md sections 7, 8, 10 and 11).

The parser is independent of the test adapter.
"""

from __future__ import annotations

import json
import re
import zlib
from dataclasses import dataclass, field
from pathlib import Path

from checks import MANIFEST, committed, load_json

# ---------------------------------------------------------------- timing sidecars (sections 7, 8, 10)

TAKE_KEYS = [
    "take_uuid", "take_start_host_ns", "take_start_utc_ns", "utc_offset_min", "clock", "clock_hz", "group_size",
    "audio_count",
]  # fmt: skip
COMMON_KEYS = ["skellyspecs", "format_version", "writer", *TAKE_KEYS]
VIDEO_KEYS = [*COMMON_KEYS, "group_position", "camera_key", "camera_label", "nominal_rate", "display_rotation"]
AUDIO_KEYS = [*COMMON_KEYS, "sample_rate", "channels", "codec", "file_sample_offset", "audio_latency_ns"]
VIDEO_COLUMNS = ["frame", "source_frame_number", "arrival_ns", "sample_ns", "flags", "byte_offset", "byte_size", "crc32"]
AUDIO_COLUMNS = ["block", "first_sample", "n_samples", "host_ns", "adc_ns", "flags", "crc32"]
INTEGER_KEYS = [
    "take_start_host_ns", "take_start_utc_ns", "utc_offset_min", "group_size", "audio_count", "group_position",
    "display_rotation", "sample_rate", "channels", "file_sample_offset",
]  # fmt: skip
INTEGER_OR_EMPTY_KEYS = ["clock_hz", "audio_latency_ns"]
FOOTER_KEYS = {
    "fit": ["fitter", "fitter_version", "fitter_params"],
    "repair": ["cut_bytes", "media_cut_bytes", "repair_writer"],
    ("video", "fit_segment"): ["pos_first", "pos_last", "t0_ns", "period_ps"],
    ("audio", "fit_segment"): ["row_first", "row_last", "n0", "t0_ns", "period_fs"],
    ("video", "end"): ["rows", "gaps", "filled", "missing", "encode_skips"],
    ("audio", "end"): ["rows", "samples", "gaps", "silence_samples"],
}
INTEGER = re.compile(r"0|-?[1-9][0-9]*")  # SFF-701
HEX8 = re.compile(r"[0-9a-f]{8}")
HEX16 = re.compile(r"[0-9a-f]{16}")
UUID4 = re.compile(r"[0-9a-f]{12}4[0-9a-f]{3}[89ab][0-9a-f]{15}")  # SFF-703
GAP, FILLED, ENCODE_SKIP, REPEAT, MISSING = 1, 2, 4, 8, 16  # SFF-756
CAMERA_TIME, DRIVER_TIME = 32, 64  # SFF-907
OVERFLOW, SILENCE = 1, 2  # SFF-768


def crc_text(text: str) -> str:
    return f"{zlib.crc32(text.encode()):08x}"


def row_line(fields: list) -> str:
    """A data row with its CRC and its LF (SFF-744). None gives an empty field."""
    text = ",".join("" if value is None else str(value) for value in fields)
    return f"{text},{crc_text(text)}\n"


@dataclass
class Sidecar:
    """A timing sidecar, read strictly (SFF-746), with no use of the test adapter."""

    path: Path
    data: bytes
    header: dict = field(default_factory=dict)
    columns: list = field(default_factory=list)
    rows: list = field(default_factory=list)  # the usable rows, each a dict of texts
    row_lines: list = field(default_factory=list)  # each complete data line, also after a wrong CRC
    footer: list = field(default_factory=list)  # the complete footer lines
    torn: int = 0  # the bytes of a last line with no LF
    bad_crc: bool = False
    rows_end: int = 0  # the byte offset after the last usable row

    @property
    def kind(self) -> str:
        return {"video_timing": "video", "audio_timing": "audio"}[self.header["skellyspecs"]]

    @property
    def finished(self) -> bool:
        return self.torn == 0 and bool(self.footer) and self.footer[-1].startswith("# end")

    def lines(self, word: str) -> list[dict]:
        """The values of each complete footer line with this word."""
        return [footer_values(line, self.kind)[1] for line in self.footer if line.split(" ")[1] == word]

    @property
    def repaired(self) -> bool:
        return self.finished and any(line.startswith("# repair ") for line in self.footer)

    def integers(self, column: str) -> list:
        return [int(row[column]) if row[column] else None for row in self.rows]


def footer_values(line: str, kind: str) -> tuple[str, dict]:
    """The word and the values of a footer line. The keys must be in the order of the spec (SFF-745)."""
    assert line.startswith("# "), line
    word, _, rest = line[2:].partition(" ")
    keys = FOOTER_KEYS.get(word) or FOOTER_KEYS[(kind, word)]
    parts = rest.split(" ", len(keys) - 1)
    assert len(parts) == len(keys), f"the line has each key, with single spaces: {line}"
    values = {}
    for key, part in zip(keys, parts):
        assert part.startswith(key + "="), f"the keys are in the order {keys}: {line}"
        values[key] = part[len(key) + 1 :]
    return word, values


def read_sidecar(path: Path) -> Sidecar:
    data = path.read_bytes()
    out = Sidecar(path, data)
    *complete, last = data.split(b"\n")
    out.torn = len(last)
    at, state = 0, "header"
    for raw in complete:
        line = raw.decode("utf-8")
        end = at + len(raw) + 1
        if state == "header" and line.startswith("# "):
            key, _, value = line[2:].partition("=")
            out.header[key] = value
        elif state == "header":
            out.columns, state, out.rows_end = line.split(","), "rows", end
        elif state == "rows" and not line.startswith("#"):
            out.row_lines.append(line)
            body, _, crc = line.rpartition(",")
            fields = line.split(",")
            if not out.bad_crc and len(fields) == len(out.columns) and crc == crc_text(body):
                out.rows.append(dict(zip(out.columns, fields)))
                out.rows_end = end
            else:
                out.bad_crc = True  # the read stops at this row
        else:
            state = "footer"
            out.footer.append(line)
        at = end
    return out


def set_header(path: Path, key: str, value) -> None:
    """Change one header value of a sidecar. A header line has no CRC."""
    data = path.read_bytes()
    changed, count = re.subn(rb"(?m)^# " + key.encode() + rb"=.*$", f"# {key}={value}".encode(), data, count=1)
    assert count == 1, key
    path.write_bytes(changed)


def set_row(path: Path, index: int, column: str, value) -> None:
    """Change one field of one data row of a sidecar, and write the correct CRC of the new row."""
    sidecar = read_sidecar(path)
    row = dict(sidecar.rows[index], **{column: value})
    old = sidecar.row_lines[index] + "\n"
    new = row_line([row[name] for name in sidecar.columns[:-1]])
    assert sidecar.data.count(old.encode()) == 1
    path.write_bytes(sidecar.data.replace(old.encode(), new.encode()))


def video_fitted_ns(sidecar: Sidecar) -> list[int]:
    """The fitted time of each usable row of a video sidecar, from its fit lines (SFF-777)."""
    numbers = sidecar.integers("source_frame_number")
    times = {}
    for segment in sidecar.lines("fit_segment"):
        first, last, t0, period = (int(segment[key]) for key in FOOTER_KEYS[("video", "fit_segment")])
        for p in range(first, min(last, len(numbers) - 1) + 1):
            both = numbers[p] is not None and numbers[first] is not None
            d = numbers[p] - numbers[first] if both else p - first
            times[p] = t0 + d * period // 1000
    return [times[p] for p in range(len(numbers))]


def audio_fit_of_lines(sidecar: Sidecar) -> list[dict]:
    return [{key: int(value) for key, value in segment.items()} for segment in sidecar.lines("fit_segment")]


def audio_fit_of_reader(sidecar: Sidecar) -> list[dict]:
    """The one segment that a reader computes from the usable rows, or no segment (SFF-784)."""
    if len(sidecar.rows) < 2:
        return []
    a, b = sidecar.rows[0], sidecar.rows[-1]
    time_a, time_b = (int(row["adc_ns"] or row["host_ns"]) for row in (a, b))
    n_a, n_b = int(a["first_sample"]), int(b["first_sample"])
    if n_b <= n_a:
        return []
    period_fs = (time_b - time_a) * 10**6 // (n_b - n_a)
    if period_fs <= 0:
        return []
    return [{"row_first": int(a["block"]), "row_last": int(b["block"]), "n0": n_a, "t0_ns": time_a, "period_fs": period_fs}]


def audio_fitted_ns(segments: list[dict], row: int, sample: int) -> int | None:
    """The fitted time of a sample of a row (SFF-779). A fit of the reader has one segment for each row."""
    if not segments:
        return None
    inside = [s for s in segments if s["row_first"] <= row <= s["row_last"]]
    segment = inside[0] if inside else segments[0]
    return segment["t0_ns"] + (sample - segment["n0"]) * segment["period_fs"] // 10**6


# ---------------------------------------------------------------- SFT-715: the common CSV rules


def check_sidecar_common(path: Path) -> Sidecar:
    """SFT-715: the header keys in order, the column line, rows with correct CRCs, the footer forms, `# end` last."""
    sidecar = read_sidecar(path)
    lines = sidecar.data.decode("utf-8").split("\n")
    assert sidecar.torn == 0 and lines[-1] == "", "each line ends with LF"
    keys, columns = (VIDEO_KEYS, VIDEO_COLUMNS) if sidecar.kind == "video" else (AUDIO_KEYS, AUDIO_COLUMNS)
    assert list(sidecar.header) == keys, "the header keys of the kind, in order (SFF-742)"
    assert lines[: len(keys)] == [f"# {key}={value}" for key, value in sidecar.header.items()]
    assert all(re.fullmatch(r"[a-z0-9_]+", key) for key in sidecar.header)
    assert sidecar.columns == columns, "the column line follows the header (SFF-743)"
    assert not sidecar.bad_crc and len(sidecar.rows) == len(sidecar.row_lines), "each row has its fields and a correct CRC"
    # The value of `fitter_params` is a JSON object (SFF-776): it holds quotes. Every other byte holds none.
    unquoted = [line.split("fitter_params=")[0] for line in lines]
    assert not any('"' in line or "'" in line for line in unquoted), "no field is quoted (SFF-741)"
    assert all(" " not in line for line in sidecar.row_lines), "a field holds no space"
    assert sidecar.footer and sidecar.footer[-1].startswith("# end "), "the `# end` line is last (SFF-745)"
    assert len(keys) + 1 + len(sidecar.rows) + len(sidecar.footer) == len(lines) - 1, "no row follows a footer line"
    for line in sidecar.footer:
        footer_values(line, sidecar.kind)  # the keys in the order of the spec, with single spaces
        assert "  " not in line.split("fitter_params=")[0].split("repair_writer=")[0]
    return sidecar


# ---------------------------------------------------------------- SFT-726: the fit


def check_fit(path: Path) -> None:
    """SFT-726: one `# fit` line, and segments that hold each position or row, in order, with no gap or overlap."""
    sidecar = read_sidecar(path)
    assert sidecar.finished
    fit_lines = [line for line in sidecar.footer if line.startswith("# fit ")]
    assert len(fit_lines) == 1, "a finished sidecar has one `# fit` line"
    match = re.fullmatch(r"# fit fitter=[^ ]+ fitter_version=[^ ]+ fitter_params=(.*)", fit_lines[0])
    assert match, "`fitter_params` is the last key of the `# fit` line"
    assert isinstance(json.loads(match.group(1)), dict), "`fitter_params` is a JSON object on one line"
    first, last, period = ("pos_first", "pos_last", "period_ps") if sidecar.kind == "video" else ("row_first", "row_last", "period_fs")
    segments = sidecar.lines("fit_segment")
    assert segments and sidecar.footer.index(fit_lines[0]) < min(i for i, line in enumerate(sidecar.footer) if line.startswith("# fit_segment"))
    expected = 0
    for segment in segments:
        assert int(segment[first]) == expected and int(segment[last]) >= expected, "no gap and no overlap"
        assert int(segment[period]) > 0
        expected = int(segment[last]) + 1
        if sidecar.kind == "video":
            numbers = [n for n in sidecar.integers("source_frame_number")[int(segment[first]) : expected] if n is not None]
            assert numbers == sorted(numbers), "a segment starts where the source frame number starts again (SFF-776)"
        else:
            assert int(segment["n0"]) == int(sidecar.rows[int(segment[first])]["first_sample"])
    assert expected == len(sidecar.rows), "the segments hold each position or row"


# ---------------------------------------------------------------- the audit of a reader


def sidecars_by_position(folder: Path) -> list[Sidecar]:
    """The video sidecars of a take with a manifest, in order of `group_position`."""
    return [read_sidecar(folder / item["timing"]) for item in load_json(folder / MANIFEST)["cameras"]]


# ---------------------------------------------------------------- the reader result (section 23)


def strict_ns(player_ns: list[int]) -> list[int]:
    """The strict player times of SFF-782."""
    strict: list[int] = []
    for p in player_ns:
        strict.append(max(p, strict[-1] + 1) if strict else p)
    return strict


def strict_by_label(folder: Path) -> dict[str, list[int]]:
    """The strict player times of each camera of a golden case, from the `records` of its committed result."""
    files = [item for take in committed(folder)["takes"] for item in take["files"] if item["kind"] == "camera"]
    return {item["camera_label"]: strict_ns([record[4] for record in item["records"]]) for item in files}
