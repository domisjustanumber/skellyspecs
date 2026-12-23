"""Check a module report against `certify-reports/report-format.md` (ADR-EMD7).

`report_problems(report, codes)` gives one text for each broken rule. An empty list means that the
report obeys each rule that this tool checks. The conformance suite of `certify-reports` runs it on
the reports of each package.

It checks these sections of the format: the fields and their forms (3.1 to 3.5), the summary items
(3.7), the notices (3.8), the test media (3.9), the OS key (3.10), the reason codes (5.2, 5.3), the
failure facts with their types (5.9, `failure-facts.toml`), the privacy rules 1 to 7, 9, 10 and 21
(6), and the evidence that the package fields decide (7.1). The version of the schema is `current` of
`formats.toml`.

It does not check the Markdown part, a rule that needs the system or the code of the package, or a
field that the format does not define: a reader ignores such a field.

Standard library only.
"""

from __future__ import annotations

import math
import re
import tomllib
from collections.abc import Collection, Iterator
from datetime import datetime
from typing import Any

from check_certify_templates import FAILURE_FACTS_FILE, MODULE, load_failure_facts
from format_versions import load as load_formats

RESULTS = {"pass", "fail", "not-run", "record-only"}
ITEM_RESULTS = {"pass", "fail", "record-only", "partial", "skipped"}
GROUPS = {"ep", "gpu-jpeg", "codec", "camera", "usb-controller", "platform", "benchmark", "component"}
SKIP_REASONS = {"busy", "reviewed", "declined"}
GROUP_SKIP_REASONS = {"component": {"not-installed"}, "camera": {"cancelled", "interrupted", "over-budget"}}
PROVED = {"git", "record", "manifest"}
TREE_CHECKS = PROVED | {"build-file", "none"}
OBJECT_LISTS = ("checks", "sections", "summary", "cleanup", "notices", "test_media", "answers")
# The fields of an item of these lists, of a GPU and of a dependency that never hold a list or an object.
PLAIN_FIELDS = ("id", "name", "section", "result", "reason", "group", "device", "product", "source", "gate", "code")
PLAIN_FIELDS += ("tree_check", "driver_stack")
DISK_KINDS = {"nvme", "ssd", "hdd", "usb", "network", "unknown"}
MIB = 2**20

UTC = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
UUID4 = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}")
SEMVER = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(-[0-9A-Za-z.-]+)?(\+[0-9A-Za-z.-]+)?")
SHA1 = re.compile(r"[0-9a-f]{40}")
SHA256 = re.compile(r"[0-9a-f]{64}")
CHECK_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}")
CODE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,79}")
PCI_ID = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}")
CONTROLLER = re.compile(r"[0-9a-f]{4}:[0-9a-f]{4}|Apple[A-Za-z0-9]{1,40}")
MODE = re.compile(r"\d{1,5}x\d{1,5}@\d{1,3}(\.\d{1,3})?/[A-Za-z0-9 ]{4}")
OS_KEY = re.compile(r"[a-z0-9][a-z0-9._-]{0,31}-[a-z0-9][a-z0-9._]{0,31}-(x86_64|arm64)")
DRIVERS = {
    "nvidia": re.compile(r"\d{3}\.\d{1,3}(\.\d{1,2})?"),
    "wddm": re.compile(r"\d{1,5}(\.\d{1,5}){3}"),
    "rocm": re.compile(r"\d{1,3}\.\d{1,3}(\.\d{1,3})?"),
    "mesa": re.compile(r"\d{1,3}\.\d{1,3}(\.\d{1,3})?"),
    "intel-compute": re.compile(r"\d{1,3}\.\d{1,3}\.\d{1,6}(\.\d{1,6})?"),
    "apple": re.compile(r"\d{1,3}(\.\d{1,3}){0,2}"),
}
CAMERA_SOURCES = {
    "usb": None,
    "continuity-camera": "iPhone used as camera",
    "phone-link": "Phone used as camera",
    "phone-app": "Phone app camera",
    "obs-virtual": "OBS virtual camera",
    "v4l2loopback": "Virtual camera (v4l2loopback)",
    "gige-vision": "GigE Vision camera",
}

# Section 6. The number is the number of the rule. `_SEP` is a path separator, also URL-encoded.
_SEP = r"(?:[\\/]|%2[Ff]|%5[Cc])"
_START, _END = r"(?<![0-9A-Za-z])", r"(?![0-9A-Za-z])"
PRIVATE_TEXT = {
    1: re.compile(
        "|".join(
            (
                rf"{_START}[A-Za-z](?::|%3[Aa]){_SEP}",  # a drive
                r"\\\\[^\\\s]",  # a network share
                r"(?<![0-9A-Za-z:/])//[^/\s]+/[^/\s]",  # a network share with `/`, not the address of a web page
                rf"{_SEP}(?:home|[Uu]sers|root|media){_SEP}",
                r"/dev/[a-z0-9]+/by-",  # a device link, whose name can hold a serial number
                r"~(?:[A-Za-z_][0-9A-Za-z_.-]*)?[\\/]",
            )
        )
    ),
    3: re.compile(rf"{_START}(?:[0-9a-fA-F]{{4}}:)?[0-9a-fA-F]{{2}}:[0-9a-fA-F]{{2}}\.[0-7]{_END}"),
    4: re.compile(rf"{_START}(?:[0-9A-Fa-f]{{2}}[:-]){{5}}[0-9A-Fa-f]{{2}}{_END}"),
    5: re.compile(r"[^\s@]@(?:[^\W_]|[.-])+\.[^\W\d_]{2,}"),
    10: re.compile(r"Traceback \(most recent call last\)"),
    21: re.compile(
        rf"{_START}(?:(?:[0-9A-Fa-f]{{1,4}}:){{7}}[0-9A-Fa-f]{{1,4}}{_END}"
        r"|(?:[23][0-9A-Fa-f]{3}|[Ff][CcDd][0-9A-Fa-f]{2}|[Ff][Ee][89ABab][0-9A-Fa-f])(?::[0-9A-Fa-f]{1,4}){0,6}::)"
    ),
}
# Rule 2 compares a key in lower case, with no `_`, `-` and space.
PRIVATE_KEYS = {"hostname", "node", "user", "username", "email", "uuid", "mac", "macaddress"}
PRIVATE_KEYS |= {"busid", "pcibusid", "luid", "ip", "ipaddress"}
SERIAL_KEYS = ("serial", "serialnumber", "serialno")
MEDIA = (
    *(".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".mp4", ".avi", ".mkv", ".mov", ".webm"),
    *(".wav", ".mp3", ".flac"),
)


def _is(pattern: re.Pattern[str], value: Any) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _is_time(value: str) -> bool:
    try:
        return _is(UTC, value) and datetime.fromisoformat(value) is not None
    except ValueError:
        return False


def _text(value: Any, most: int, least: int = 1) -> bool:
    return isinstance(value, str) and least <= len(value) <= most


def _number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and 0 <= value < float("inf")


def _count(value: Any) -> bool:
    return type(value) is int and value >= 0


def _scalar(value: Any) -> bool:
    return value is None or isinstance(value, bool | int | float | str)


def common_codes() -> set[str]:
    """The common codes of a check or a section (5.3)."""
    with (MODULE / "common-templates.toml").open("rb") as file:
        return set(tomllib.load(file)["codes"])


def _fact_forms() -> dict[str, Any]:
    with FAILURE_FACTS_FILE.open("rb") as file:
        links = set(tomllib.load(file)["usb_link_words"])

    def words(pattern: re.Pattern[str], most: int) -> Any:
        return lambda v: isinstance(v, list) and len(v) <= most and all(_is(pattern, item) for item in v)

    def driver(value: Any) -> bool:
        stack, _, version = value.partition(" ") if isinstance(value, str) else ("", "", "")
        return stack in DRIVERS and _is(DRIVERS[stack], version)

    return {
        "word": lambda v: _is(WORD, v),
        "class-name": lambda v: _is(re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,79}"), v),
        "symbol": lambda v: _is(re.compile(r"[A-Za-z_][A-Za-z0-9_.:]{0,79}"), v),
        "integer": lambda v: type(v) is int and -(2**63) <= v < 2**63,
        "uint32": lambda v: type(v) is int and 0 <= v < 2**32,
        "index": _count,
        "mib": _count,
        "pci-id": lambda v: _is(PCI_ID, v),
        "usb-controller-id": lambda v: _is(CONTROLLER, v),
        "mode": lambda v: _is(MODE, v),
        "usb-link": lambda v: isinstance(v, str) and v in links,
        "driver": driver,
        "words": words(WORD, 16),
        "names": words(FILE_NAME, 32),
    }


FACT_TYPES = load_failure_facts()
FACT_FORMS = _fact_forms()


def _package(package: dict[str, Any]) -> Iterator[str]:
    for item in [package, *(package.get("dependencies") or [])]:
        where = "package" if item is package else f"package.dependencies {item.get('name')!r}"
        yield from (f"{where}: no {key}" for key in ("name", "version", "commit", "tree_modified") if key not in item)
        if not _text(item.get("name"), 200) or item["name"] != item["name"].lower():
            yield f"{where}.name is not a name in lower case"
        if item.get("commit") is not None and not _is(SHA1, item["commit"]):
            yield f"{where}.commit is not 40 lower-case hex digits"
        if not (item.get("tree_modified") is None or isinstance(item["tree_modified"], bool)):
            yield f"{where}.tree_modified"
        if "tree_check" in item and str(item["tree_check"]) not in TREE_CHECKS:
            yield f"{where}.tree_check {item['tree_check']!r}"
        if item.get("tree_rule") is not None and not _is(SHA256, item["tree_rule"]):
            yield f"{where}.tree_rule"


def _host(host: dict[str, Any]) -> Iterator[str]:
    for key in ("os", "cpu"):
        value = host.get(key)
        if value is not None and not (isinstance(value, dict) and all(_scalar(v) for v in value.values())):
            yield f"host.{key} is not a flat object"
            return
    system = host.get("os") or {}
    if system.get("key") is not None and not _is(OS_KEY, system["key"]):
        yield f"host.os.key {system['key']!r}"
    if system.get("distro") is not None and not _is(CODE, system["distro"]):
        yield f"host.os.distro {system['distro']!r}"
    gpus = host.get("gpus") or []
    if len(gpus) > 16:
        yield "host.gpus has more than 16 items"
    memory = {"host.memory_bytes": host.get("memory_bytes")}
    for index, gpu in enumerate(gpus):
        where = f"host.gpus[{index}]"
        if not _text(gpu.get("name"), 200) or not _text(gpu.get("id"), 40):
            yield f"{where}: name or id"
        yield from (
            f"{where}.{key}" for key in ("vendor", "driver_version") if not isinstance(gpu.get(key), str | None)
        )
        stack = gpu.get("driver_stack")
        if stack is not None and not (stack in DRIVERS and _is(DRIVERS[stack], gpu.get("driver_version"))):
            yield f"{where}: driver_version {gpu.get('driver_version')!r} has not the form of {stack!r}"
        memory |= {f"{where}.{key}": gpu.get(key) for key in ("vram_bytes", "shared_memory_bytes")}
    yield from (
        f"{where} {value!r} is not a whole count of MiB in bytes"
        for where, value in memory.items()
        if value is not None and not (_count(value) and value % MIB == 0)
    )
    disk = host.get("recording_disk")
    if disk is not None:
        speed = disk.get("write_mib_s") if isinstance(disk, dict) else None
        if not isinstance(disk, dict) or set(disk) - {"kind", "write_mib_s"} or str(disk.get("kind")) not in DISK_KINDS:
            yield f"host.recording_disk {disk!r}"
        elif speed is not None and not (_count(speed) and speed % 10 == 0):
            yield f"host.recording_disk.write_mib_s {speed!r}"


def _facts(row: dict[str, Any], where: str) -> Iterator[str]:
    if "facts" not in row:
        return
    facts = row["facts"]
    if row.get("result") != "fail" and row.get("reason") is None:
        yield f"{where}: facts with the result {row.get('result')!r} and no reason"
    if not isinstance(facts, dict) or len(facts) > 16:
        yield f"{where}: facts is not an object of at most 16 facts"
        return
    for name, value in facts.items():
        if name not in FACT_TYPES:
            yield f"{where}: {name!r} is not a fact of failure-facts.toml"
        elif not FACT_FORMS[FACT_TYPES[name]](value):
            yield f"{where}: the fact {name} {value!r} is not of the type {FACT_TYPES[name]}"
    for name in set(facts) & set(row.get("numbers") or {}):
        yield f"{where}: the fact {name} is also in numbers"


def _result(row: dict[str, Any], where: str, codes: Collection[str]) -> Iterator[str]:
    result, reason = row.get("result"), row.get("reason")
    if result not in RESULTS:
        yield f"{where}: result {result!r}"
    if "reason" not in row:
        yield f"{where}: no reason field"
    if reason is None:
        if result in ("fail", "not-run"):
            yield f"{where}: {result} with no reason"
    elif not _is(CODE, reason):
        yield f"{where}: the reason {reason!r} is not a reason code"
    elif reason not in codes:
        yield f"{where}: the reason {reason!r} is not a code of the package or of this format"
    if "module" in row and not _text(row["module"], 80):
        yield f"{where}: module {row['module']!r}"
    yield from _facts(row, where)


def _check(row: dict[str, Any], where: str, codes: Collection[str]) -> Iterator[str]:
    where = f"{where} {row.get('name')!r}"
    if not _is(CHECK_NAME, row.get("name")):
        yield f"{where}: the name has not the form of a check name"
    yield from _result(row, where, codes)
    numbers = row.get("numbers", {})
    if not isinstance(numbers, dict):
        yield f"{where}: numbers is not an object"
        return
    for key, value in numbers.items():
        if not (_scalar(value) or (isinstance(value, list) and all(_is(WORD, item) for item in value))):
            yield f"{where}: numbers.{key} is not flat"


def _sections(report: dict[str, Any], checks: list[dict[str, Any]], codes: Collection[str]) -> Iterator[str]:
    if "sections" not in report:
        return
    for index, section in enumerate(report["sections"]):
        where = f"sections[{index}]"
        if not _text(section.get("id"), 200) or not _text(section.get("name"), 200):
            yield f"{where}: id or name"
        yield from _result(section, where, codes)
        found = {check.get("result") for check in checks if check.get("section") == section.get("id")}
        expected = next((result for result in ("fail", "pass", "record-only", "not-run") if result in found), None)
        if expected and section.get("result") != expected:
            yield f"{where}: the result is {section.get('result')!r}, and its checks give {expected!r}"
    ids = {section.get("id") for section in report["sections"]}
    yield from (f"check {c.get('name')!r}: no section {c.get('section')!r}" for c in checks if c.get("section") not in ids)


def _camera(item: dict[str, Any], where: str) -> Iterator[str]:
    source, device, product = item.get("source", "usb"), item.get("device"), item.get("product")
    if source not in CAMERA_SOURCES:
        yield f"{where}: source {source!r}"
    elif source != "usb" and (device is not None or product is not None or item.get("name") != CAMERA_SOURCES[source]):
        yield f"{where}: a camera of the source {source} has its class text as its name, and no device and no product"
    if device is not None and not _is(PCI_ID, device):
        yield f"{where}: device {device!r} is not a USB id"
    if product is not None and (device is None or not _text(product, 60) or product != " ".join(product.split())):
        yield f"{where}: product {product!r}"


def _capacity(item: dict[str, Any], where: str) -> Iterator[str]:
    if item.get("name") != "USB controller" or not _is(CONTROLLER, item.get("device")):
        yield f"{where}: name or device of a USB controller"
    loads = item.get("capacity")
    if not isinstance(loads, list) or len(loads) > 8 or not all(isinstance(load, dict) for load in loads):
        yield f"{where}: capacity is not a list of at most 8 objects"
        return
    for load in loads:
        held = load.get("fps_held")
        if not (_count(load.get("cameras")) and load["cameras"] and _is(MODE, load.get("mode"))):
            yield f"{where}: capacity {load!r}"
        elif not (_number(held) and round(held, 1) == held):
            yield f"{where}: fps_held {held!r}"


def _summary(report: dict[str, Any], checks: list[dict[str, Any]]) -> Iterator[str]:
    names = {check.get("name") for check in checks}
    gpus = {gpu.get("id") for gpu in (report.get("host") or {}).get("gpus") or []}
    cameras: list[tuple[Any, Any]] = []
    platforms = 0
    for index, item in enumerate(report.get("summary") or []):
        group, device = item.get("group"), item.get("device")
        where = f"summary[{index}] ({group})"
        if group not in GROUPS:
            yield f"{where}: group {group!r}"
        if not _text(item.get("name"), 80):
            yield f"{where}: name {item.get('name')!r}"
        if "device" not in item:
            yield f"{where}: no device field"
        if group in ("ep", "gpu-jpeg", "benchmark", "codec") and device is not None and device not in gpus:
            yield f"{where}: device {device!r} is not the id of a GPU of host.gpus"
        if group in ("component", "platform") and device is not None:
            yield f"{where}: device is not null"
        if group == "camera":
            yield from _camera(item, where)
            if item.get("source", "usb") == "usb" and device is not None:
                cameras.append((device, item.get("product")))
        elif {"product", "source"} & set(item):
            yield f"{where}: product and source are only for a camera"
        if group == "usb-controller":
            yield from _capacity(item, where)
        elif "capacity" in item:
            yield f"{where}: capacity is only for a USB controller"
        if group == "codec":
            if item.get("codec") != "jpeg" or item.get("direction") not in ("encode", "decode"):
                yield f"{where}: codec or direction"
            if not _is(CODE, item.get("implementation")):
                yield f"{where}: implementation {item.get('implementation')!r}"
        elif {"codec", "direction", "implementation"} & set(item):
            yield f"{where}: codec, direction and implementation are only for a codec"
        if group == "platform":
            platforms += 1
        if group == "benchmark":
            if not _text(item.get("stage"), 80) or not _number(item.get("ms_per_frame")) or not _number(item.get("fps")):
                yield f"{where}: stage, ms_per_frame or fps"
            if {"result", "reason", "gate"} & set(item):
                yield f"{where}: a benchmark has no result, no reason and no gate"
            continue
        result, reason = item.get("result"), item.get("reason")
        if result not in ITEM_RESULTS:
            yield f"{where}: result {result!r}"
        allowed = SKIP_REASONS | GROUP_SKIP_REASONS.get(group, set())
        if (result == "skipped" and reason not in allowed) or (result != "skipped" and reason is not None):
            yield f"{where}: {result} with the reason {reason!r}"
        if "gate" in item and item["gate"] not in names:
            yield f"{where}: gate {item['gate']!r} is not a check of the report"
    if len(cameras) != len(set(cameras)):
        yield "summary: two items for one camera model"
    if platforms > 1:
        yield "summary: more than one platform item"


def _lists(report: dict[str, Any], codes: Collection[str]) -> Iterator[str]:
    for name in ("notices", "test_media"):
        if len(report.get(name, [])) > 50:
            yield f"{name} has more than 50 items"
    for index, notice in enumerate(report.get("notices", [])):
        values = notice.get("values", {})
        if notice.get("code") not in codes:
            yield f"notices[{index}]: {notice.get('code')!r} is not a code of the package"
        if not isinstance(values, dict) or len(values) > 8:
            yield f"notices[{index}]: values is not an object of at most 8 keys"
        elif not all((_scalar(v) and not isinstance(v, bool | str | None)) or _text(v, 80, 0) for v in values.values()):
            yield f"notices[{index}]: a value is not a number or a short string"
    for index, item in enumerate(report.get("test_media", [])):
        good = _text(item.get("name"), 120) and not re.search(r"[\\/]", item["name"])
        if not (good and _is(SHA256, item.get("sha256")) and _count(item.get("bytes"))):
            yield f"test_media[{index}]: name, sha256 or bytes"
        if item.get("source") not in ("bundled", "shared"):
            yield f"test_media[{index}]: source {item.get('source')!r}"


def _values(value: Any, where: str, media_name: bool = False) -> Iterator[str]:
    """The rules of each key and each value of the report: the privacy rules, and no number that JSON does not have."""
    if isinstance(value, dict):
        for key, item in value.items():
            plain = re.sub("[_ -]", "", key).lower()
            if plain in PRIVATE_KEYS or plain.endswith(SERIAL_KEYS):
                yield f"{where}: the key {key!r} (privacy rule 2)"
            yield from _values(key, where)
            exempt = key == "name" and re.fullmatch(r"report\.test_media\[\d+\]", where) is not None
            yield from _values(item, f"{where}.{key}", exempt)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _values(item, f"{where}[{index}]")
    elif isinstance(value, str):
        yield from (f"{where}: privacy rule {rule}" for rule, pattern in PRIVATE_TEXT.items() if pattern.search(value))
        if len(value) > 2000:
            yield f"{where}: more than 2000 characters (privacy rule 6)"
        if value.lower().endswith(MEDIA) and not media_name:
            yield f"{where}: the name of a media file (privacy rule 7)"
    elif isinstance(value, float) and not math.isfinite(value):
        yield f"{where}: the number {value} is not finite"


def _evidence(report: dict[str, Any], checks: list[dict[str, Any]]) -> Iterator[str]:
    evidence, package = report["evidence"], report["package"]
    reasons = evidence.get("reasons") if isinstance(evidence, dict) else None
    if not isinstance(reasons, list) or not all(_is(CODE, reason) for reason in reasons):
        yield "evidence.reasons is not a list of reason codes"
        return
    if evidence.get("valid") is not (not reasons):
        yield "evidence.valid is true only with no reason"
    dependencies = package.get("dependencies") or []
    due = {
        "no-version": not _is(SEMVER, package.get("version")),
        "no-commit": not _is(SHA1, package.get("commit")),
        "modified-tree": package.get("tree_modified") is not False,
        "tree-not-checked": package.get("tree_modified") is False and str(package.get("tree_check")) not in PROVED,
        "dependency-modified": any(
            item.get("tree_modified") is not False or item.get("tree_check") not in PROVED for item in dependencies
        ),
    }
    rows = [*checks, *report.get("summary", [])]
    due |= {code: any(row.get("reason") == code for row in rows) for code in ("cancelled", "interrupted")}
    yield from (f"evidence.reasons has no {reason}" for reason, needed in due.items() if needed and reason not in reasons)


def report_problems(report: Any, codes: Collection[str]) -> list[str]:
    """Each rule that the module report breaks. `codes` are the reason codes and the notice codes of the package."""
    if not isinstance(report, dict):
        return ["the report is not an object"]
    forms = {"schema": str, "package": dict, "kind": str, "created_utc": str, "host": dict, "checks": list}
    problems = [
        f"{name} is missing or has the wrong type"
        for name, form in (forms | {"evidence": dict}).items()
        if not isinstance(report.get(name), form)
    ]
    listed = {name: report.get(name, []) for name in OBJECT_LISTS}
    for part, name in (("package", "dependencies"), ("host", "gpus")):
        if isinstance(report.get(part), dict):
            listed[f"{part}.{name}"] = report[part].get(name) or []
    for name, items in listed.items():
        if not isinstance(items, list):
            problems.append(f"{name} is not a list")
            continue
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                problems.append(f"{name}[{index}] is not an object")
                continue
            nested = [key for key in PLAIN_FIELDS if isinstance(item.get(key), list | dict)]
            problems += [f"{name}[{index}].{key} is a list or an object" for key in nested]
    if problems:
        return problems  # each check below reads these fields

    known = set(codes) | common_codes()
    schema = next(fmt for fmt in load_formats() if fmt.id == "certify-reports")
    if report["schema"] != schema.value_prefix + schema.current:
        problems.append(f"schema {report['schema']!r} is not {schema.value_prefix + schema.current}")
    if "id" in report and not _is(UUID4, report["id"]):
        problems.append("id is not a version 4 UUID in lower case")
    if report["kind"] not in ("quick", "full"):
        problems.append(f"kind {report['kind']!r}")
    if not _is_time(report["created_utc"]):
        problems.append(f"created_utc {report['created_utc']!r}")
    if "seconds" in report and not _number(report["seconds"]):
        problems.append(f"seconds {report['seconds']!r}")
    problems += [*_package(report["package"]), *_host(report["host"])]
    for index, row in enumerate(report["checks"]):
        problems += _check(row, f"checks[{index}]", known)
    for index, row in enumerate(report.get("cleanup") or []):
        problems += _check(row, f"cleanup[{index}]", known)
        if row.get("result") != "fail":
            problems.append(f"cleanup[{index}] is not a step that failed")
    checks = report["checks"]
    names = [(row.get("section"), row.get("name")) for row in checks]
    problems += [f"check {name!r} is in the report more than one time" for name in {n for n in names if names.count(n) > 1}]
    problems += [*_sections(report, checks, known), *_summary(report, checks), *_lists(report, known)]
    return [*problems, *_evidence(report, checks), *_values(report, "report")]
