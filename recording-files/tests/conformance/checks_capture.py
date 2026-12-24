"""The take of a capture: the input that a test gives to `TakeWriter`, and the checks of the folder that it or a repair writes.

Each `check_*` function takes a folder or a file and asserts. The same check runs on the output of the writer and
on a golden folder.
"""

from __future__ import annotations

import array
import contextlib
import hashlib
import io
import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

from checks import (
    FORMAT_VERSION, LOCK, MANIFEST, MEDIA, RECORDING_LOCK, WRITER, capture_info, load_json, media_files,
    sha256, version_parts, write_json,
)  # fmt: skip
from checks_info import check_capture_info_members, check_manifest_members
from checks_media import (
    APP0, DHT, audio_whole_blocks, boxes, build_mkv, exif_segment, jpeg_frame, jpeg_without, parse_mkv,
    parse_mp4,
)  # fmt: skip
from checks_timing import (
    AUDIO_KEYS, CAMERA_TIME, DRIVER_TIME, ENCODE_SKIP, FILLED, GAP, HEX16, MISSING, REPEAT, TAKE_KEYS,
    VIDEO_COLUMNS, VIDEO_KEYS, Sidecar, check_sidecar_common, footer_values, read_sidecar, row_line,
    set_header,
)  # fmt: skip

# ---------------------------------------------------------------- synthetic input of the writer

WIDTH, HEIGHT = 64, 48


def jpeg(position: int = 0, width: int = WIDTH, height: int = HEIGHT, colour=(30, 40, 80)) -> bytes:
    """A synthetic JPEG frame from Pillow: baseline, 4:2:0, with a JFIF segment and the standard tables."""
    image_module = pytest.importorskip("PIL.Image")
    image = image_module.new("RGB", (width, height), colour)
    x = position % (width - 8)
    image.paste((200, 200, 60), (x, 20, x + 8, 28))
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def yuyv(position: int = 0, width: int = WIDTH, height: int = HEIGHT) -> bytes:
    """A raw frame in YUYV 4:2:2: 2 bytes for each pixel."""
    return bytes([(40 + position) % 256, 128, (40 + position) % 256, 128]) * (width * height // 2)


def nv12(position: int = 0, width: int = WIDTH, height: int = HEIGHT) -> bytes:
    """A raw frame in NV12 4:2:0: the Y plane, then one plane of interleaved U and V at half size."""
    return bytes([(40 + position) % 256]) * (width * height) + bytes([128, 128]) * (width * height // 4)


def click_pcm(n_samples: int, clicks: list[int], channels: int = 1) -> bytes:
    """Interleaved s16 silence at 48 kHz with a click of 48 samples at each given sample index."""
    pcm = array.array("h", bytes(2 * n_samples * channels))
    for first in clicks:
        for i in range(48):
            for channel in range(channels):
                pcm[(first + i) * channels + channel] = (24000 if i % 12 < 6 else -24000) * (48 - i) // 48
    return pcm.tobytes()


def camera(index: int, **changes) -> dict:
    """The input of one camera of `TakeWriter` (INTERFACE_NOTES_capture.md)."""
    out = {
        "camera_key": None,
        "key_origin": "computed",
        "user_name": "Fake camera A" if index == 0 else None,
        "device": {
            "model": f"Synthetic Camera Model {index}", "os_name": f"Synthetic Camera {index}", "vendor_id": "ffff",
            "product_id": f"{index + 1:04x}", "serial": "FAKE-SERIAL-A" if index == 0 else None,
            "port_path": f"FAKE-PORT-{index}", "os_device_id": None, "backend": "media_foundation", "os_index": index,
        },
        "requested": {"width": WIDTH, "height": HEIGHT, "framerate": 30, "capture_format": "MJPG", "exposure_mode": "manual"},
        "controls": {"exposure_us": {"value": 4000, "auto": False}},
        "exposure_step": None,
        "nominal_rate": "30/1",
        "display_rotation": 0,
    }  # fmt: skip
    out.update(changes)
    return out


def microphone(channels: int = 1) -> dict:
    return {"device_name": "Synthetic Microphone", "host_api": "Windows WASAPI", "device_channels": channels}


def trace(events: list):
    """The `trace` argument of the writer and of the repair: it adds each event to `events`."""
    return lambda event, path: events.append((event, path))


def record_take(
    writer, folder: Path, cameras: list[dict] | None = None, audio: dict | None = None, *, rec: str = "synthetic_take",
    frames: int = 12, blocks: int = 25, gap_camera: int | None = 1, after=lambda: None, sampled: bool = True, **options,
) -> dict:  # fmt: skip
    """Record a small synthetic take with `TakeWriter` and close it. Return the input, for the checks.

    Each camera gets `frames` JPEG frames. Camera `gap_camera` loses one source frame before position 5.
    The audio gets `blocks` blocks of 4,800 samples, with a click at sample 4,207 and then each 24,000.
    `after` is called after the take starts and after each write call (SFT-730).
    `sampled=False` gives no `sample_ns` (a converter has none).
    """
    cameras = [camera(0), camera(1)] if cameras is None else cameras
    take = writer.TakeWriter(folder, rec, cameras, audio, writer=WRITER, **options)
    after()
    start = take.take_start_host_ns
    sent = {"start": start, "jpegs": [[] for _ in cameras], "arrival_ns": [[] for _ in cameras], "source": [[] for _ in cameras]}
    for position in range(frames):
        for index in range(len(cameras)):
            data = jpeg(position, colour=(30 + 40 * index, 40, 80))
            number = 1000 + position + (1 if index == gap_camera and position >= 5 else 0)
            arrival = 33_333_333 * (position + 1) + 1000 * index
            take.write_frame(index, data, start + arrival, source_frame_number=number, sample_ns=start + arrival - 4_000_000 if sampled else None)
            after()
            sent["jpegs"][index].append(data)
            sent["arrival_ns"][index].append(arrival)
            sent["source"][index].append(number)
    if audio is not None:
        channels = min(audio["device_channels"], 2)
        sent["clicks"] = list(range(4207, 4800 * blocks - 48, 24000))
        pcm = click_pcm(4800 * blocks, sent["clicks"], channels)
        size = 4800 * 2 * channels
        for block in range(blocks):
            host = 100_000_000 * (block + 1) + 14_000_000
            take.write_audio(pcm[block * size : (block + 1) * size], start + host, adc_ns=start + host - 2_000_000)
            after()
    take.close()
    return sent


# ---------------------------------------------------------------- SFT-705: names and layout

RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"{port}{i}" for port in ("COM", "LPT") for i in "123456789¹²³")}
SUBFOLDERS = {MEDIA, "annotated_videos", "exports", "blender", "logs"}
LABEL = re.compile(r"[0-9a-f]{6,8}|cam[0-9]+")


def check_rec(rec: str) -> None:
    """SFF-715."""
    assert 1 <= len(rec.encode("utf-8")) <= 128
    assert not any(ord(c) < 32 or c == "\x7f" or c in './\\:*?"<>|' for c in rec)
    assert rec == rec.strip(" ") and rec.upper() not in RESERVED


def check_names_and_layout(folder: Path, label_length: int | None = 6) -> None:
    """SFT-705: each file has the name and the place of section 4. `label_length` None accepts `cam<N>` labels."""
    rec = load_json(folder / MANIFEST)["recording_name"]
    check_rec(rec)
    root_names = {
        MANIFEST, LOCK, RECORDING_LOCK, f"{rec}_info.json", f"{rec}_recording_info.json", f"{rec}_camera_calibration.toml",
        f"{rec}_data.parquet", f"{rec}_realtime_journal.bin", f"{rec}.blend",
    }  # fmt: skip
    for path in folder.iterdir():
        if path.is_dir():
            assert path.name in SUBFOLDERS, f"the subfolder {path.name} is in the layout of section 4"
        else:
            assert path.name in root_names, f"the root file {path.name} has a name of section 4"
    labels = []
    for path in (folder / MEDIA).iterdir():
        assert path.is_file() and path.name.startswith(rec + "."), f"{path.name} starts with <rec>"
        label, _, suffix = path.name[len(rec) + 1 :].rpartition(".")
        assert (label == "audio" and suffix in ("m4a", "csv")) or (LABEL.fullmatch(label) and suffix in ("mkv", "csv")), path.name
        if label != "audio":
            labels.append(label)
            other = "csv" if suffix == "mkv" else "mkv"
            assert path.with_suffix("." + other).is_file(), f"{path.name} has its {other} file"
    if label_length is not None:
        assert all(re.fullmatch(f"[0-9a-f]{{{label_length}}}", label) for label in labels), f"each label has {label_length} characters"
    assert len(set(labels)) * 2 == len(labels), "each label is different (SFF-720)"
    assert not list(folder.rglob("synchronized_videos_README.md")), "no synchronized_videos_README.md exists (SFF-722)"


# ---------------------------------------------------------------- SFT-708: the manifest

HASHED_ROLES = {"capture_info", "processing_info", "blend", "blender_output", "annotated_video"}
NULL_HASH_ROLES = {"tracking", "export", "realtime_journal", "log"}


def thousandths(n: int) -> float:
    return n / 1000


def check_manifest(folder: Path) -> dict:
    """SFT-708: the members of the manifest, the `sha256` of each `files` item and the summary (SFF-723, SFF-728)."""
    manifest = load_json(folder / MANIFEST)
    check_manifest_members(manifest)
    assert manifest["skellyspecs"] == "recording_manifest" and manifest["state"] in ("recording", "finished")
    assert [item["group_position"] for item in manifest["cameras"]] == list(range(len(manifest["cameras"])))
    assert [item["path"] for item in manifest["files"]] == sorted(item["path"] for item in manifest["files"])
    for item in manifest["files"]:
        if item["role"] in HASHED_ROLES:
            assert item["sha256"] == sha256(folder / item["path"]), item["path"]
        else:
            assert item["role"] in NULL_HASH_ROLES and item["sha256"] is None, item["path"]
    summary = manifest["summary"]
    assert summary["warnings"] == sorted({item["code"] for item in manifest["warnings"]})
    info = load_json(capture_info(folder))
    recording = manifest["state"] == "recording"
    last_arrivals = []
    assert len(summary["cameras"]) == len(manifest["cameras"])
    for item, camera_summary in zip(manifest["cameras"], summary["cameras"]):
        sidecar = read_sidecar(folder / item["timing"])
        key = item["camera_key"]
        config = info["camera_configs"][key if key != "0" else f"0:{item['camera_label']}"]
        num, den = (int(part) for part in sidecar.header["nominal_rate"].split("/"))
        expected = {
            "camera_label": item["camera_label"],
            "user_name": config["user_name"],
            "model": config["device"]["model"],
            "display_rotation": int(sidecar.header["display_rotation"]),
            "nominal_fps": thousandths((2000 * num + den) // (2 * den)),
            "exposure_us": config["controls"].get("exposure_us", {}).get("value"),
            "stored_px": None, "gaps": None, "filled": None, "missing": None,
        }  # fmt: skip
        if not recording:
            (end,) = sidecar.lines("end")
            mkv = (folder / item["video"]).read_bytes()
            # The first stored JPEG that is not a placeholder (ADR-76NN item 12), else the mode size
            # (ADR-5B03 item 5): no file holds the mode size, so any size passes.
            real = [row for row in sidecar.rows if row["byte_offset"] and not int(row["flags"]) & MISSING]
            first = mkv[int(real[0]["byte_offset"]) : int(real[0]["byte_offset"]) + int(real[0]["byte_size"])] if real else None
            stored = "{}x{}".format(*jpeg_frame(first)[1:3]) if real else camera_summary["stored_px"]
            assert re.fullmatch(r"[1-9][0-9]*x[1-9][0-9]*", stored or "")
            expected.update(stored_px=stored, gaps=int(end["gaps"]), filled=int(end["filled"]), missing=int(end["missing"]))
            arrivals = [value for value in sidecar.integers("arrival_ns") if value is not None]
            last_arrivals += arrivals[-1:]  # the last row that holds an `arrival_ns` (SFF-728)
        assert camera_summary == expected, f"the summary of camera {item['camera_label']} has the values of SFF-728"
    duration = None
    audio = manifest["audio"]
    if audio is None:
        assert summary["audio"] is None
    else:
        sidecar = read_sidecar(folder / audio["timing"])
        rate = int(sidecar.header["sample_rate"])
        if not recording:
            samples = int(sidecar.lines("end")[0]["samples"])
            duration = thousandths((2000 * samples + rate) // (2 * rate))
        expected = {"file": audio["audio"], "sample_rate": rate, "channels": int(sidecar.header["channels"]), "duration_s": duration}
        assert summary["audio"] == expected, "the summary has the `audio` object of SFF-728"
    if recording:
        assert summary["duration_s"] is None, "in a manifest with `state` `recording`, `duration_s` is null"
    elif last_arrivals:
        assert summary["duration_s"] == thousandths((max(last_arrivals) + 500_000) // 10**6)
    else:
        assert summary["duration_s"] == duration, "a take with no camera uses the audio value"
    return manifest


# ---------------------------------------------------------------- SFT-711: the camera file


def check_no_overlay_file(folder: Path) -> None:
    """SFT-711: the take folder of a capture holds only the files that the capture writer writes."""
    rec = load_json(folder / MANIFEST)["recording_name"]
    allowed = {MANIFEST, LOCK, RECORDING_LOCK, f"{rec}_info.json", MEDIA}
    assert {path.name for path in folder.iterdir()} <= allowed
    assert all(path.suffix in (".mkv", ".csv", ".m4a") for path in (folder / MEDIA).iterdir())


# ---------------------------------------------------------------- SFT-717: the video sidecar


def identity_keys(device: dict) -> set[str]:
    """The `camera_key` of each of the forms 1, 2 and 3 of SFF-752 that the `device` values can build.

    The file records no reason when a writer does not use a serial, so SFT-717 accepts each of these
    forms (ADR-E68K item 4).
    """
    start = f"{device['vendor_id'] or '0000'}:{device['product_id'] or '0000'}"
    forms = {"serial": device["serial"], "port": device["port_path"], "device": device["os_device_id"]}
    identities = [f"{start}:{form}:{value}" for form, value in forms.items() if value is not None]
    return {hashlib.sha256(identity.encode("utf-8")).digest()[:8].hex() for identity in identities}


def check_video_sidecars(folder: Path, capture: bool = True) -> list[Sidecar]:
    """SFT-717: the take keys, the camera keys, the rows, the flags and the `# end` counts of a finished take."""
    sidecars = [read_sidecar(path) for path in media_files(folder, ".csv")]
    videos = [s for s in sidecars if s.kind == "video"]
    assert all([s.header[key] for key in TAKE_KEYS] == [sidecars[0].header[key] for key in TAKE_KEYS] for s in sidecars), (
        "the take keys are equal in each sidecar (SFF-749)"
    )
    configs = load_json(capture_info(folder))["camera_configs"]
    keys = [s.header["camera_key"] for s in videos]
    assert len(set(keys)) == len(keys), "no two cameras of a take have the same `camera_key`"
    for sidecar in videos:
        key = sidecar.header["camera_key"]
        if capture:
            assert key != "0", "`camera_key` is not 0 for skellycam"
            config = configs[key]
            if config["key_origin"] == "computed":
                assert key in identity_keys(config["device"]), "a computed key is the hash of the identity string of form 1, 2 or 3"
            else:
                assert config["key_origin"] in ("confirmed_by_user", "assigned", "provisional") and HEX16.fullmatch(key) and int(key, 16)
        assert sidecar.integers("frame") == list(range(len(sidecar.rows))), "the rows count from 0"
        numbers, flags = sidecar.integers("source_frame_number"), sidecar.integers("flags")
        samples = sidecar.integers("sample_ns")
        for k, flag in enumerate(flags):
            before = numbers[k - 1] if k else None
            known = k > 0 and numbers[k] is not None and before is not None
            assert bool(flag & GAP) == (known and numbers[k] not in (before, before + 1)), f"the flag `gap` of row {k}"
            assert bool(flag & REPEAT) == (known and numbers[k] == before), f"the flag `repeat` of row {k}"
            assert flag & ~(GAP | FILLED | ENCODE_SKIP | REPEAT | MISSING | CAMERA_TIME | DRIVER_TIME) == 0
            kinds = (0, CAMERA_TIME, DRIVER_TIME) if samples[k] is not None else (0,)
            assert flag & (CAMERA_TIME | DRIVER_TIME) in kinds, f"the kind of `sample_ns` of row {k} (SFF-907)"
        (end,) = sidecar.lines("end")
        counts = [len(flags), *(sum(1 for flag in flags if flag & bit) for bit in (GAP, FILLED, MISSING, ENCODE_SKIP))]
        assert [int(end[key]) for key in ("rows", "gaps", "filled", "missing", "encode_skips")] == counts, "the `# end` counts agree"
    assert len({len(s.rows) for s in videos}) == 1, "each camera file of the take has the same number of rows"
    return sorted(videos, key=lambda s: int(s.header["group_position"]))


# ---------------------------------------------------------------- SFT-703: the version fields


def check_version_fields(folder: Path, version: str = FORMAT_VERSION) -> None:
    """SFT-703: `format_version` (major 2, minor 0, patch 0) and `writer` in each file of SFF-707 that the folder holds.

    `version` is `FORMAT_VERSION` before a final program release writes 2.0.0, and `RELEASED` for `prerelease_0`
    of G10 (SFF-710). No file holds `format_prerelease` (ADR-P3HY).

    The Parquet descriptor and the journal header are not in this check: checks_parquet.py and checks_journal.py have their parsers.
    """
    values = []
    for path in sorted(folder.rglob("*")):
        if "exports" in path.parts or "blender" in path.parts or not path.is_file():
            continue
        data = path.read_bytes()
        if path.suffix == ".csv" and data.startswith(b"# skellyspecs="):
            values.append((path.name, read_sidecar(path).header))
        elif path.suffix == ".json" and path.parent == folder:
            values.append((path.name, json.loads(data)))
        elif path.suffix == ".toml":
            values.append((path.name, tomllib.loads(data.decode("utf-8"))["metadata"]))
        elif path.suffix in (".mkv", ".m4a"):
            sidecar = read_sidecar(path.with_suffix(".csv"))
            for text in ("format_version", "skellyspecs", sidecar.header["writer"]):
                assert text.encode() not in data, f"{path.name} holds no version field and no writer string (SFF-707)"
    assert values
    for name, value in values:
        assert version_parts(value.get("format_version", ""))[:3] == (2, 0, 0), f"{name} has `format_version` 2.0.0"
        assert value["format_version"] == version, f"{name} has `format_version` {version} (SFF-710)"
        assert "format_prerelease" not in value, f"{name} has no `format_prerelease` (ADR-P3HY)"
        assert value.get("writer"), f"{name} has a `writer`"


# ---------------------------------------------------------------- SFT-713: the unusual camera file

UNUSUAL_KEY = hashlib.sha256(b"ffff:0001:port:FAKE-PORT-0").digest()[:8].hex()
UNUSUAL_TAKE_UUID = "00000000000040008000000000000713"
UNUSUAL_FRAMES = 8


def unusual_jpegs() -> list[bytes]:
    """Frames that test SFF-738: no JFIF, no DHT, an EXIF orientation tag (6: rotate by 90) and trailing bytes."""
    out = []
    for position in range(UNUSUAL_FRAMES):
        data = jpeg_without(jpeg(position), {APP0, DHT})
        out.append(data[:2] + exif_segment(6) + data[2:] + bytes(7))
    return out


def build_unusual_take(folder: Path) -> tuple[str, list[bytes], list[int]]:
    """Write the take of SFT-713: one camera pair and no other file. Return (name, stored frames, track bytes)."""
    jpegs = unusual_jpegs()
    track_bytes = [1 + position % 2 for position in range(len(jpegs))]
    data = build_mkv(jpegs, WIDTH, HEIGHT, track_bytes)
    label = UNUSUAL_KEY[:6]
    media = folder / MEDIA
    media.mkdir(parents=True)
    (media / f"sft713.{label}.mkv").write_bytes(data)
    header = {
        "skellyspecs": "video_timing", "format_version": FORMAT_VERSION, "writer": "sft713 1.0.0",
        "take_uuid": UNUSUAL_TAKE_UUID, "take_start_host_ns": 1000000000000, "take_start_utc_ns": 946684800000000000,
        "utc_offset_min": 0, "clock": "windows_qpc", "clock_hz": 10000000, "group_size": 1, "audio_count": 0,
        "group_position": 0, "camera_key": UNUSUAL_KEY, "camera_label": label, "nominal_rate": "30/1", "display_rotation": 0,
    }  # fmt: skip
    lines = [f"# {key}={value}" for key, value in header.items()] + [",".join(VIDEO_COLUMNS)]
    text = "".join(line + chr(10) for line in lines)
    for position, block in enumerate(parse_mkv(data).blocks):
        text += row_line([position, 100 + position, 33_400_000 * (position + 1), None, 0, block.offset, block.size])
    footer = [
        "# fit fitter=sft713 fitter_version=1.0.0 fitter_params={}",
        f"# fit_segment pos_first=0 pos_last={len(jpegs) - 1} t0_ns=33000000 period_ps=33400000000",
        f"# end rows={len(jpegs)} gaps=0 filled=0 missing=0 encode_skips=0",
    ]
    text += "".join(line + chr(10) for line in footer)
    (media / f"sft713.{label}.csv").write_bytes(text.encode())
    return f"{MEDIA}/sft713.{label}.mkv", jpegs, track_bytes


# ---------------------------------------------------------------- the audit of a reader

_AUDIT: dict = {"events": None, "installed": False}


def _audit_hook(event: str, args) -> None:
    events = _AUDIT["events"]
    if events is not None and event in AUDIT_EVENTS:
        events.append((event, str(args[0]) if args else ""))


AUDIT_EVENTS = {"glob.glob", "glob.glob/2", "pathlib.Path.glob", "pathlib.Path.rglob", "os.listdir", "os.scandir"}
GLOB_EVENTS = AUDIT_EVENTS - {"os.listdir", "os.scandir"}


@contextlib.contextmanager
def audit():
    """Collect the audit events of Python for a folder listing and for a glob search, as (event, path)."""
    if not _AUDIT["installed"]:
        sys.addaudithook(_audit_hook)  # a hook cannot be removed: it is idle outside this context
        _AUDIT["installed"] = True
    _AUDIT["events"] = events = []
    try:
        yield events
    finally:
        _AUDIT["events"] = None


def change_writer(folder: Path, new: str) -> None:
    """Change `writer` in each sidecar, in the manifest and in the capture info JSON of a capture-only take."""
    for path in media_files(folder, ".csv"):
        set_header(path, "writer", new)
    manifest = load_json(folder / MANIFEST)
    manifest["writer"] = new
    for item in manifest["files"]:
        if item["role"] == "capture_info":
            info = load_json(folder / item["path"])
            info["writer"] = new
            write_json(folder / item["path"], info)
            item["sha256"] = sha256(folder / item["path"])
    write_json(folder / MANIFEST, manifest)


# ---------------------------------------------------------------- SFT-708, SFT-730: the manifest while it records


def check_recording_manifest(folder: Path) -> dict:
    """SFT-708: the manifest of a take that records is complete, with `state` `recording` and the nulls of SFF-728."""
    manifest = load_json(folder / MANIFEST)
    check_manifest_members(manifest)
    assert manifest["state"] == "recording"
    summary = manifest["summary"]
    assert summary["duration_s"] is None
    assert all(item[key] is None for item in summary["cameras"] for key in ("stored_px", "gaps", "filled", "missing"))
    assert summary["audio"] is None or summary["audio"]["duration_s"] is None
    return manifest


def check_whole_writes_hold_lock(events: list, paths: list[str]) -> None:
    """Each read and each replace of a whole file is between a `lock` event and an `unlock` event of `.processing.lock`."""
    held, replaced = False, []
    for event, path in events:
        if path == LOCK and event in ("lock", "unlock"):
            assert held == (event == "unlock"), "the lock events are in pairs"
            held = event == "lock"
        elif event == "read" and path in paths:
            assert held, f"the writer holds {LOCK} while it reads {path} (SFF-789)"
        elif event == "replace":
            assert path in paths, f"only a whole file is replaced: {path}"
            assert held, f"the writer holds {LOCK} while it replaces {path} (SFF-789)"
            replaced.append(path)
        elif path in paths:
            raise AssertionError(f"a whole file is not written in place: {event} {path} (SFF-786)")
    assert not held and set(replaced) == set(paths)


def check_killed_folder(folder: Path) -> None:
    """SFT-730: after a kill, each whole file is complete or absent, with at most a `.tmp`, and each live file is a valid prefix."""
    for path in folder.iterdir():
        name = path.name.removesuffix(".tmp")
        assert name in (MANIFEST, LOCK, RECORDING_LOCK, MEDIA) or name.endswith("_info.json"), f"{path.name} is a file of a capture"
        if path.name == MANIFEST:
            manifest = load_json(path)
            check_manifest_members(manifest)
            assert manifest["state"] in ("recording", "finished")
        elif path.name.endswith("_info.json"):
            check_capture_info_members(load_json(path))
    assert (folder / LOCK).stat().st_size == 0, "the lock file is empty (SFF-789)"
    assert (folder / RECORDING_LOCK).stat().st_size == 0, "the lock file is empty (SFF-909)"
    for path in (folder / MEDIA).iterdir() if (folder / MEDIA).is_dir() else []:
        data = path.read_bytes()
        if path.suffix == ".csv":
            sidecar = read_sidecar(path)
            assert not sidecar.bad_crc, f"{path.name}: each complete row has a correct CRC"
            if "skellyspecs" in sidecar.header:
                keys = VIDEO_KEYS if sidecar.kind == "video" else AUDIO_KEYS
                assert list(sidecar.header) == keys[: len(sidecar.header)], f"{path.name}: the header is a prefix"
            for line in sidecar.footer:
                footer_values(line, sidecar.kind)
        elif path.suffix == ".mkv":
            assert data[:4] == b"\x1a\x45\xdf\xa3"[: len(data)]
            if len(data) > 4:
                assert all(data[block.offset : block.offset + 2] == b"\xff\xd8" for block in parse_mkv(data).blocks)
        else:
            assert path.suffix == ".m4a", path.name
            kinds = [kind for kind, _, _ in boxes(data, 0, len(data))]
            assert re.fullmatch(rb"(ftyp(moov((moofmdat)*(moof)?(mfra)?)?)?)?", b"".join(kinds)), f"{path.name}: {kinds}"


# ---------------------------------------------------------------- SFT-733: repair

REPAIR_LINE = re.compile(r"# repair cut_bytes=(0|[1-9][0-9]*) media_cut_bytes=(0|[1-9][0-9]*) repair_writer=.+")


def check_repaired_files(folder: Path, before: Path) -> None:
    """SFT-733: the sidecars and the audio file of a repaired take, against the files before the repair.

    Each byte before the cut is unchanged. Each sidecar has a fit, a repair line and an `# end` line.
    A video sidecar keeps only the rows whose frame has a complete block in the old camera file. An
    audio sidecar keeps only the rows whose every sample is in a complete fragment. The
    audio file is cut after its last complete fragment, with no `mfra` box. The repaired camera file
    is not in this check: its check is provisional (SFF-797).
    """
    sidecars = media_files(folder, ".csv")
    assert sidecars
    for path in sidecars:
        old_path = before / MEDIA / path.name
        old, new = read_sidecar(old_path), check_sidecar_common(path)
        repair_lines = [line for line in new.footer if line.startswith("# repair ")]
        assert len(repair_lines) == 1 and REPAIR_LINE.fullmatch(repair_lines[0]), "the repair line has its three keys, in order"
        assert any(line.startswith("# fit ") for line in new.footer) and new.repaired, "a fit, a repair line and an `# end` line"
        (repair,) = new.lines("repair")
        media = path.with_suffix(".m4a" if new.kind == "audio" else ".mkv")
        old_media, new_media = (before / MEDIA / media.name).read_bytes(), media.read_bytes()
        # The cut is at the first bad row (SFF-795). A camera pair keeps only the frames with a row and a block (SFF-797).
        if new.kind == "audio":
            # The sidecar keeps only the blocks whose every sample is in a complete fragment (SFF-795, ADR-7JJJ item 2).
            kept = audio_whole_blocks(before / MEDIA / media.name)
        else:
            kept = min(len(old.rows), len(parse_mkv(old_media).blocks))
        cut = old.rows_end - sum(len(line.encode()) + 1 for line in old.row_lines[kept : len(old.rows)])
        assert len(new.rows) == kept and len(old.data) - int(repair["cut_bytes"]) == cut, "the sidecar is cut at the right row"
        assert new.data[:cut] == old.data[:cut], "each byte before the cut is unchanged (SFF-794)"
        media_cut = len(old_media) - int(repair["media_cut_bytes"])
        assert new_media[:media_cut] == old_media[:media_cut], "each byte of the media file before the cut is unchanged"
        if new.kind == "audio":
            assert media_cut == parse_mp4(old_media).complete_end, "the audio file is cut after its last complete fragment"
            # The new file has no torn box, and the old complete fragments are the first ones. The kinds are those of SFF-760.
            kinds = boxes(new_media, 0, len(new_media))
            assert kinds[-1][2] == len(new_media), "the repaired audio file has no incomplete box"
            assert re.fullmatch(rb"ftypmoov(moofmdat)*", b"".join(kind for kind, _, _ in kinds)), "the repaired audio file keeps its box order and gets no `mfra` box"
            assert len(parse_mp4(new_media).fragments) == len(parse_mp4(old_media).fragments), "no complete fragment is lost, and none is added"


def strip_cut_bytes(data: bytes) -> bytes:
    return re.sub(rb"cut_bytes=[0-9]+ media_cut_bytes=[0-9]+", b"cut_bytes=N media_cut_bytes=N", data)
