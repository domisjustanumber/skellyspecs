"""The realtime journal, and the realtime run of the Parquet that comes from it (SPEC.md section 17)."""

from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from pathlib import Path

from checks import committed, one
from checks_parquet import channel_key, descriptor, group_times, rows_of, time_faults
from checks_timing import strict_by_label

# ---------------------------------------------------------------- realtime journal (section 17)

MAGIC = b"SKRJ"
HEADER, DATA, EVENT, END = 1, 2, 3, 4
MISSING_VALUE = bytes.fromhex("0000c07f")  # SFF-845: a missing value in the digest


def frame_record(kind: int, payload: bytes) -> bytes:
    """One framed record of the journal (the table of section 17)."""
    body = bytes([kind]) + payload
    return MAGIC + len(body).to_bytes(4, "little") + body + zlib.crc32(body).to_bytes(4, "little")


def scan_journal(data: bytes) -> dict:
    """The scan of SFF-843. `good` holds (offset, type, payload) of each good record."""
    found: list[tuple[str, int]] = []
    good = []
    at = 0
    while (o := data.find(MAGIC, at)) >= 0:
        length = int.from_bytes(data[o + 4 : o + 8], "little") if len(data) >= o + 8 else None
        in_range = length is not None and 1 <= length <= 2**26
        if length is None or (in_range and len(data) < o + 12 + length):
            found.append(("cut", o))
        elif not in_range or zlib.crc32(data[o + 8 : o + 8 + length]) != int.from_bytes(data[o + 8 + length : o + 12 + length], "little"):
            found.append(("rejected", o))
        else:
            found.append(("good", o))
            good.append((o, data[o + 8], data[o + 9 : o + 8 + length]))
            at = o + 12 + length
            continue
        at = o + 4
    last_good = max((index for index, (kind, _) in enumerate(found) if kind == "good"), default=-1)
    tail = next((index for index, (kind, _) in enumerate(found) if kind == "cut" and index > last_good), None)
    before_tail = found if tail is None else found[:tail]
    if tail is not None:
        torn = len(data) - found[tail][1]
    else:
        torn = next((size for size in (3, 2, 1) if data.endswith(MAGIC[:size])), 0)
    return {
        "good": good, "records": len(good), "rejected_records": sum(kind != "good" for kind, _ in before_tail),
        "torn_bytes": torn, "has_end": any(kind == END for _, kind, _ in good), "torn_tail": tail is not None,
    }  # fmt: skip


def journal_counts(scan: dict) -> dict:
    return {member: scan[member] for member in ("records", "rejected_records", "torn_bytes")}


def journal_header(scan: dict) -> dict:
    return json.loads(scan["good"][0][2])


def data_records(scan: dict) -> list[tuple]:
    """(channel_index, frame_number, processed_ns, n, k, the bytes of the values) of each good data record."""
    return [(*struct.unpack_from("<HiqII", payload), payload[22:]) for _, kind, payload in scan["good"] if kind == DATA]


def counted_records(scan: dict) -> dict[tuple[int, int], tuple]:
    """The data records that count in SFF-845: the last in file order for each channel and frame."""
    return {(record[0], record[1]): record for record in data_records(scan)}


def journal_faults(folder: Path) -> list[str]:
    """The golden part of SFT-756: the good records of the journal of a take."""
    scan = scan_journal(one(folder, "*_realtime_journal.bin").read_bytes())
    faults = []
    if not scan["good"] or scan["good"][0][1] != HEADER:
        return ["the first record is not the header"]
    channels = {channel["channel_index"]: channel for channel in journal_header(scan)["channels"]}
    if any(channel["dtype"] != "float32" for channel in channels.values()):
        faults.append("a channel does not declare the dtype float32")
    if any(channel["kind"] == "TIMESTAMPS" for channel in channels.values()):
        faults.append("a channel has the kind TIMESTAMPS")
    frames = min(len(times) for times in strict_by_label(folder).values())
    for index, frame, _, n, k, values in data_records(scan):
        if len(values) != 4 * n * k:
            faults.append(f"a data payload of channel {index} does not have 22 + 4 × n × k bytes")
        if index not in channels:
            faults.append(f"a data record names the channel {index}, which the header does not declare")
        if not 0 <= frame < frames:
            faults.append(f"frame_number {frame} is not a position of a multi-camera frame of the take")
        for (value,) in struct.iter_unpack("<f", values[: len(values) // 4 * 4]):
            if math.isinf(value):
                faults.append("a value is infinite: a missing value is NaN")
    for _, kind, payload in scan["good"]:
        if kind == END:
            end = json.loads(payload)
            if "data_records" not in end or end.get("clean_close") is not True:
                faults.append("the end record does not have data_records and clean_close")
    return faults[:20]


def _percentile(latencies: list[int], part: float):
    """The nearest-rank percentile of SFF-834, in milliseconds, or null with no latency."""
    return sorted(latencies)[math.ceil(part * len(latencies)) - 1] / 10**6 if latencies else None


def realtime_runs(described: dict) -> list[str]:
    """The `run_id` of each run with a stage provenance of the origin `realtime` (SFF-835)."""
    return [
        run_id
        for run_id, run in described["runs"].items()
        if any(
            stage.get("origin") == "realtime"
            for processing in run["processing"].values()
            for stage in processing.get("stage_provenance", {}).get("stages", {}).values()
        )
    ]


def fold_faults(folder: Path) -> list[str]:
    """The golden part of SFT-751: the realtime run of a take against its journal and its timing sidecars."""
    scan = scan_journal(one(folder, "*_realtime_journal.bin").read_bytes())
    channels = {channel["channel_index"]: channel for channel in journal_header(scan)["channels"]}
    parquet = one(folder, "*_data.parquet")
    described = descriptor(parquet)
    counted = counted_records(scan)
    events = [json.loads(payload) for _, kind, payload in scan["good"] if kind == EVENT]
    faults = []
    if any(set(event) != {"time_ns", "stage", "parameter", "value"} for event in events):
        faults.append("an event does not have time_ns, stage, parameter and value")
    if any(event.get("stage") not in {"timing"} | {c["stage"] for c in channels.values()} for event in events):
        faults.append("an event names a stage that is not timing and not the stage of a channel: the fold must fail")
    runs = realtime_runs(described)
    if not runs:
        return ["no run has the origin realtime"]
    # The latency uses m at the time of the fold. After a repair the files hold only the new times,
    # so the check does not compare `latency_ms` of a repaired take (ADR-1P4N).
    repaired = any(item["state"] == "repaired" for take in committed(folder)["takes"] for item in take["files"])
    for run_id in runs:
        run = described["runs"][run_id]
        _, groups = group_times(folder, described, int(run_id))  # the sidecar times of the committed result, not the rows
        if run["checkpoints"] != []:
            faults.append(f"run {run_id}: a realtime run has checkpoints")
        for group, processing in run["processing"].items():
            for stage, provenance in processing["stage_provenance"]["stages"].items():
                at = f"run {run_id}, {group}, {stage}"
                coverage = provenance["coverage"]
                if provenance["origin"] != "realtime" or not isinstance(coverage, dict):
                    faults.append(f"{at}: the origin is not realtime, or coverage is not an object")
                    continue
                # The stage `timing` counts the records of each channel of the group (Q94).
                mine = {i for i, c in channels.items() if c["sensor_group"] == group and stage in ("timing", c["stage"])}
                records = [record for (index, _), record in counted.items() if index in mine]
                in_take = run["sensor_groups"][group]["sample_count"]
                processed = len({record[1] for record in data_records(scan) if record[0] in mine})
                latencies = [record[2] - groups[group][record[1]] for record in records] if group in groups else []
                if stage == "timing":  # one latency for each frame: the lowest of its records (Q94)
                    lowest: dict[int, int] = {}
                    for record, latency in zip(records, latencies):
                        lowest[record[1]] = min(latency, lowest.get(record[1], latency))
                    latencies = list(lowest.values())
                want = {
                    "frames_in_take": in_take, "frames_processed": processed, "skips": {"no_record": in_take - processed},
                    "journal_crc_rejects": scan["rejected_records"], "clean_close": scan["has_end"],
                    "latency_ms": {"p50": _percentile(latencies, 0.5), "p99": _percentile(latencies, 0.99)},
                    "events": [event for event in events if event.get("stage") == stage],
                }  # fmt: skip
                if repaired:
                    del want["latency_ms"]
                faults += [f"{at}: coverage.{member} is {coverage.get(member)}, not {value}" for member, value in want.items() if coverage.get(member) != value]
        by_key = {channel_key(channel): index for index, channel in channels.items()}
        frames_of: dict[int, set[int]] = {}
        for index, frame in counted:
            frames_of.setdefault(index, set()).add(frame)
        for row in rows_of(parquet):
            key = (row["sensor_group"], row["source"], row["reference_frame"], row["channel"])
            skipped = row["frame_number"] not in frames_of.get(by_key.get(key, -1), set())
            if str(row["run_id"]) == run_id and row["channel"] == "OVERLAY_2D" and skipped and row["value"] is not None:
                faults.append(f"run {run_id}: a skipped frame has a value that is not null")
                break
        faults += [f"run {run_id}: {fault}" for fault in time_faults(folder, int(run_id))]
    return faults[:20]


def journal_digest(folder: Path) -> tuple[int, str]:
    """The count and the digest of SFF-845, from the journal."""
    counted = counted_records(scan_journal(one(folder, "*_realtime_journal.bin").read_bytes()))
    digest, count = hashlib.sha256(), 0
    for key in sorted(counted):
        for (value,) in struct.iter_unpack("<f", counted[key][5]):
            digest.update(MISSING_VALUE if math.isnan(value) else struct.pack("<f", value))
            count += 1
    return count, digest.hexdigest()


def parquet_digest(folder: Path) -> tuple[int, str]:
    """The count and the digest of SFF-845, from the rows of the realtime run of the Parquet."""
    scan = scan_journal(one(folder, "*_realtime_journal.bin").read_bytes())
    channels = {channel["channel_index"]: channel for channel in journal_header(scan)["channels"]}
    parquet = one(folder, "*_data.parquet")
    (run_id,) = realtime_runs(descriptor(parquet))
    values = {
        (row["sensor_group"], row["source"], row["reference_frame"], row["channel"], row["frame_number"], row["name"], row["component"]): row["value"]
        for row in rows_of(parquet)
        if str(row["run_id"]) == run_id
    }  # fmt: skip
    digest, count = hashlib.sha256(), 0
    for index, frame in sorted(counted_records(scan)):
        channel = channels[index]
        for name in channel["names"]:
            for component in channel["components"]:
                value = values[(*channel_key(channel), frame, name, component)]
                digest.update(MISSING_VALUE if value is None else struct.pack("<f", value))
                count += 1
    return count, digest.hexdigest()
