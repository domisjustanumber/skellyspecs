#!/usr/bin/env python3
"""Read, check and pack the old hand-over bundles in `intakes/`, from before ADR-S0TT.

Delete this file and `tools/tests/test_old_bundles.py` after the first model PR is merged
(`decisions/open-work.md`). No other file of this repository imports this one.

Usage, in the environment of this repository::

    uv run python -B tools/old_bundles.py list --root INTAKES
    uv run python -B tools/old_bundles.py verify BUNDLE --root INTAKES
    uv run python -B tools/old_bundles.py record BUNDLE --root INTAKES
    uv run python -B tools/old_bundles.py pack --from DIR --fields FILE.json --root INTAKES

`--root` is the hand-over folder `intakes/`. It has no default, because the tool has no path into
another repository (ADR-2DJ8, item 7). `verify` gives the format checks of `tools/intake_bundle.py`, and
the checks of the versions, the responses and the links between bundles. `record` copies the bytes of
the current version of a proposal bundle to its tracked record in this checkout. No command runs a file
of a bundle (ADR-AD33) or writes a response file: the skellytracker session writes them.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

import check_private_data
from intake_bundle import (
    BATCH_VERDICTS,
    BUNDLE_FORMAT,
    DATE,
    NAME,
    PATCH_SCOPE,
    REPO_ROOT,
    SIDECAR_ROOT,
    SPECS,
    BundleError,
    _is_str_list,
    _reference_findings,
    bundle_id,
    drift_findings,
    is_text,
    link_findings,
    manifest_problems,
    patch_findings,
    payload_findings,
    print_findings,
    refused_file,
    sha256,
    spec_folder,
)
from plain_data import read_yaml
from reference_check import SPEC, module_names
from vector_form import same_case

STATES = (
    "needs-contributor",
    "waiting",
    "recorded",
    "verified",  # the acceptance gate passed; from the 2.0.0 pre-release (ADR-6J8E, item 6)
    "accepted",
    "landed",
    "rejected",
    "resolved-otherwise",
    "closed",
)
FINISHED = {"landed", "rejected", "resolved-otherwise", "closed"}
# The states of a recorded proposal.
RECORDED = {"recorded", "verified", "accepted", "landed"}
UNREADABLE = {"_unreadable": True}
# The status of the spec-log entry of a proposal record is the authority for its state (ADR-ZXD7, item 3).
# Each status allows these response states; the first one is the state when the latest response disagrees.
ALLOWED_RESPONSES = {
    "proposed": ("recorded", "verified", "accepted", "needs-contributor"),
    "rejected": ("rejected", "resolved-otherwise"),
    "accepted": ("landed",),
    "absorbed into": ("landed",),
    "superseded by": ("landed",),
}

RESPONSE_KEYS = (
    "answers_version",
    "date",
    "state",
    "findings",
    "batch_conversion",
    "waiting_on",
    "records",
    "decision",
    "subject",
    "changes",
)

VERSION_HEADING = re.compile(r"^### (\d+\.\d+\.\d+)[ \t]*$", re.MULTILINE)
ENTRY_FILE = re.compile(r"^[0-9A-Za-z]{4}-(?P<slug>.+)\.md$")
ENTRY_STATUS = re.compile(r"^\*\*Status:\*\*\s*(proposed|accepted|absorbed into|superseded by|rejected)\b", re.MULTILINE)

BUNDLE_ID = re.compile(
    r"^(?P<kind>model|proposal|pipeline)-(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)@(?P<contributor>[a-z0-9][a-z0-9-]*)$"
)


def response_problems(response: object) -> list[str]:
    """Return one text for each problem in the schema of one response file."""
    if not isinstance(response, dict):
        return ["the response is not a mapping"]
    problems: list[str] = []
    allowed = set(RESPONSE_KEYS) | {"resolution"}
    problems += [f"missing key {key}" for key in sorted(set(RESPONSE_KEYS) - set(response))]
    problems += [f"unknown key {key}" for key in sorted(set(response) - allowed)]
    if not isinstance(response.get("answers_version"), int):
        problems.append("answers_version must be an integer")
    if not DATE.match(str(response.get("date", ""))):
        problems.append("date must be YYYY-MM-DD")
    state = response.get("state")
    if state not in STATES:
        problems.append(f"state must be one of {list(STATES)}")
    problems += [
        f"{key} must be a list of strings"
        for key in ("findings", "waiting_on", "records", "changes")
        if key in response and not _is_str_list(response[key])
    ]
    if response.get("batch_conversion") not in (None, *BATCH_VERDICTS):
        problems.append(f"batch_conversion must be null or one of {list(BATCH_VERDICTS)}")
    problems += [
        f"{key} must be a string or null"
        for key in ("decision", "subject")
        if not (response.get(key) is None or isinstance(response.get(key), str))
    ]
    if str(response.get("decision") or "").upper().startswith("ADR-"):
        problems.append("decision must be the bare ID, with no ADR- prefix")
    resolution = response.get("resolution")
    if state in ("rejected", "resolved-otherwise") and not isinstance(resolution, dict):
        problems.append(f"state {state} needs a resolution mapping")
    if state == "resolved-otherwise" and isinstance(resolution, dict):
        keys = ("by", "sections", "goals", "contributor_action")
        problems += [f"resolution needs the key {key}" for key in keys if key not in resolution]
        goals = resolution.get("goals")
        if not isinstance(goals, list) or not goals or any(
            not isinstance(g, dict)
            or not {"goal", "met_by", "status"} <= set(g)
            or g["status"] not in ("met", "not-met")
            for g in goals
        ):
            problems.append("each resolution goal needs goal, met_by and status met or not-met")
    if state == "rejected" and isinstance(resolution, dict) and not resolution.get("reason"):
        problems.append("a rejected response needs resolution.reason")
    return problems



# --------------------------------------------------------------------------------------------
# Reading the folder
# --------------------------------------------------------------------------------------------


def _numbered(folder: Path, prefix: str, suffix: str = "") -> list[tuple[int, Path]]:
    pattern = re.compile(rf"^{prefix}(\d+){re.escape(suffix)}$")
    found = []
    if folder.is_dir():
        for child in folder.iterdir():
            match = pattern.match(child.name)
            if match:
                found.append((int(match.group(1)), child))
    return sorted(found)


def read_manifest(version_dir: Path) -> dict | None:
    """Return the manifest, None when there is none, or UNREADABLE when it is not a JSON mapping."""
    path = version_dir / "manifest.yaml"
    if not path.is_file():
        return None
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return dict(UNREADABLE)
    return manifest if isinstance(manifest, dict) else dict(UNREADABLE)


def current_version(bundle_dir: Path) -> tuple[int, Path] | None:
    """Return the highest version folder that has a manifest, or None. A version with no manifest is in progress."""
    complete = [(k, d) for k, d in _numbered(bundle_dir, "v") if d.is_dir() and (d / "manifest.yaml").is_file()]
    return complete[-1] if complete else None


def responses(bundle_dir: Path) -> list[dict]:
    """Return the response files in order. The session writes them as JSON."""
    result = []
    for _, path in _numbered(bundle_dir / "responses", "r", ".yaml"):
        try:
            result.append(json.loads(path.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            result.append({"state": "unreadable"})
    return result


def version_headings(repo: Path = REPO_ROOT) -> list[str]:
    """Return the version headings of the changelog of the spec, for example `["2.0.0"]`.

    A heading is never a pre-release: the changelog gives a pre-release as a line under its version.
    """
    path = repo / SPEC / "changelog.md"
    return VERSION_HEADING.findall(path.read_text(encoding="utf-8")) if path.is_file() else []


def spec_version(repo: Path = REPO_ROOT) -> str | None:
    """Return the newest version heading of the changelog of the spec, for example `2.0.0`, or None."""
    found = version_headings(repo)
    return max(found, key=_version_key) if found else None


def _version_key(version: str) -> tuple[int, ...]:
    return tuple(int(part) for part in version.split("."))


def record_entries(repo: Path = REPO_ROOT) -> dict[str, list[Path]]:
    """Return the spec-log entry files `<id>-<slug>.md` of each record folder `proposals/<slug>/`.

    Each record has exactly one entry (ADR-ZXD7, item 3).
    """
    result: dict[str, list[Path]] = {}
    for slug, folder in record_dirs(repo).items():
        entries = sorted((folder.parents[1] / "decisions" / "entries").glob("*.md"))
        result[slug] = [e for e in entries if (m := ENTRY_FILE.match(e.name)) and m["slug"] == slug]
    return result


def record_dirs(repo: Path = REPO_ROOT) -> dict[str, Path]:
    """Return the record folder `proposals/<slug>/` of each slug, in the sidecar spec and the pipeline spec."""
    found: dict[str, Path] = {}
    for spec in SPECS:
        proposals = repo / spec / "proposals"
        for folder in sorted(proposals.iterdir()) if proposals.is_dir() else []:
            if folder.is_dir():
                found.setdefault(folder.name, folder)
    return found


def entry_statuses(repo: Path = REPO_ROOT) -> dict[str, str]:
    """Return the entry status of each proposal record, by the bundle ID of the record manifest.

    The check reads the status line of the entry as plain text. A record with no entry, or with a
    status that is not a proposal status, is not in the result.
    """
    result: dict[str, str] = {}
    for slug, paths in record_entries(repo).items():
        manifest = read_manifest(record_dirs(repo)[slug]) or {}
        status = ENTRY_STATUS.search(paths[0].read_text(encoding="utf-8")) if paths else None
        if status and all(isinstance(manifest.get(k), str) for k in ("kind", "name", "contributor")):
            result[bundle_id(manifest)] = status.group(1)
    return result


def _state(answers: list[dict], entry: str | None) -> str:
    """Return the state of a bundle: the latest response, unless the entry status does not allow it."""
    state = answers[-1].get("state", "unreadable") if answers else "submitted"
    allowed = ALLOWED_RESPONSES.get(entry or "")
    return state if allowed is None or state in allowed else allowed[0]


def bundles(root: Path, repo: Path = REPO_ROOT) -> dict[str, dict]:
    """Return each bundle in `root` with its current version, manifest, state, entry status and responses.

    A `closed` or `landed` model bundle with a version newer than the `answers_version` of its latest
    response is `submitted` again (ADR-P8Q0; ADR-2QFX).
    """
    found: dict[str, dict] = {}
    if not root.is_dir():
        return found
    statuses = entry_statuses(repo)
    for bundle_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        if not BUNDLE_ID.match(bundle_dir.name):
            continue
        current = current_version(bundle_dir)
        answers = responses(bundle_dir)
        entry = statuses.get(bundle_dir.name)
        state = _state(answers, entry)
        manifest = read_manifest(current[1]) if current else None
        if manifest is not None and manifest.get("_unreadable"):
            manifest, state = {}, "unreadable manifest"
        elif state in ("closed", "landed") and manifest and manifest.get("kind") == "model":
            if current[0] > answers[-1].get("answers_version", 0):
                state = "submitted"
        recorded = next(
            (a.get("date", "") for a in answers if a.get("state") in RECORDED), None
        )
        found[bundle_dir.name] = {
            "dir": bundle_dir,
            "version": current[0] if current else None,
            "manifest": manifest or {},
            "state": state if current else "in progress",
            "entry": entry,
            "responses": answers,
            "recorded": recorded,
        }
    return found


def _named_by(info: dict) -> set[str]:
    """Return the bundle IDs and the `proposal-<slug>@` prefixes that a bundle names.

    The `waiting_on` of the latest response also counts: a waiting model bundle names its proposals there.
    """
    manifest = info["manifest"]
    last = info["responses"][-1] if info["responses"] else {}
    names = (
        {manifest.get("base")}
        | set(manifest.get("depends_on") or [])
        | set(manifest.get("related") or [])
        | set(last.get("waiting_on") or [])
    )
    if manifest.get("contributes_to"):
        names.add(f"proposal-{manifest['contributes_to']}@")
    return {n for n in names if n}


def _names(name: str, bundle: str) -> bool:
    return bundle == name or (name.endswith("@") and bundle.startswith(name))



# --------------------------------------------------------------------------------------------
# pack
# --------------------------------------------------------------------------------------------


def _text_form(data: bytes, rel: str) -> bytes:
    """Return the text as UTF-8 with no BOM and LF line ends. Raise on a file that is not UTF-8."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise BundleError(f"{rel}: a text file must be UTF-8") from exc
    text = text.removeprefix("﻿").replace("\r\n", "\n")
    if "\r" in text:
        raise BundleError(f"{rel}: a text file must have LF line ends (lone CR found)")
    return text.encode("utf-8")


def pack(
    source: Path,
    fields: dict,
    root: Path,
    cwd: Path | None = None,
    today: str | None = None,
    repo: Path = REPO_ROOT,
) -> Path:
    """Write a new version of a bundle in the hand-over folder `root` and return its folder. The manifest is written last.

    `spec_version` is the newest version heading of the changelog of `repo` (ADR-ZXD7, item 2).
    Each later version keeps the `created` of version 1. The `external` paths are relative to
    the parent of `root`.
    """
    problems = manifest_problems(fields, computed=False)
    if problems:
        raise BundleError("bad fields file:\n  " + "\n  ".join(problems))
    if not source.is_dir():
        raise BundleError(f"{source} is not a folder")
    newest = spec_version(repo)
    if newest is None:
        raise BundleError(f"{SPEC}/changelog.md has no version heading")
    payload: dict[str, bytes] = {}
    for path in sorted(p for p in source.rglob("*") if p.is_file()):
        rel = path.relative_to(source).as_posix()
        if rel == "manifest.yaml":
            raise BundleError("the payload must not hold manifest.yaml: pack writes it")
        if reason := refused_file(rel):
            raise BundleError(reason)
        data = path.read_bytes()
        payload[rel] = _text_form(data, rel) if is_text(rel) else data
    if problems := patch_findings(fields, payload, lambda rel: payload[rel].decode("utf-8")):
        raise BundleError("bad patch:\n  " + "\n  ".join(problems))
    base = root.parent  # the checkout of the hand-over folder
    # The terms of this checkout, of the checkout of the hand-over folder and of the contributor repo.
    terms = list(dict.fromkeys(
        term for folder in (REPO_ROOT, base, cwd or Path.cwd()) for term in check_private_data.private_terms(folder)
    ))
    findings = [
        str(f)
        for rel, data in payload.items()
        if is_text(rel)
        for f in check_private_data.scan_text(rel, data.decode("utf-8"), terms)
    ]
    if findings:
        raise BundleError("private data in the payload:\n  " + "\n  ".join(findings))
    if findings := link_findings(source, payload, fields, repo):
        raise BundleError("links that fail from the record path:\n  " + "\n  ".join(findings))
    external = []
    for item in fields["external"]:
        target = (base / item["path"]).resolve()
        if not target.is_file():
            raise BundleError(f"external file not found: {item['path']}")
        if target.is_relative_to(base.resolve()):
            raise BundleError(f"external file must be outside the checkout of the hand-over folder: {item['path']}")
        external.append({**item, "sha256": sha256(target.read_bytes())})
    bundle_dir = root / bundle_id(fields)
    answers = responses(bundle_dir)
    state = _state(answers, entry_statuses(repo).get(bundle_id(fields)))
    if any(a.get("state") == "accepted" for a in answers):
        state = "accepted"
    if fields["kind"] == "proposal" and (state == "accepted" or state in FINISHED):
        raise BundleError(f"the bundle is {state}: write a new bundle with a new slug")
    existing = _numbered(bundle_dir, "v")
    version = existing[-1][0] + 1 if existing else 1
    created = [m.get("created") for _, d in existing for m in [read_manifest(d) or {}] if DATE.match(str(m.get("created")))]
    version_dir = bundle_dir / f"v{version}"
    version_dir.mkdir(parents=True)
    files = []
    for rel, data in payload.items():
        target = version_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        files.append({"path": rel, "sha256": sha256(data), "bytes": len(data)})
    manifest = {
        "bundle_format": BUNDLE_FORMAT,
        **{k: v for k, v in fields.items() if k != "bundle_format"},
        "spec_version": newest,
        "version": version,
        "created": created[0] if created else today or datetime.date.today().isoformat(),
        "files": files,
        "external": external,
    }
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    (version_dir / "manifest.yaml").write_bytes(text.encode("utf-8"))
    return version_dir



# --------------------------------------------------------------------------------------------
# record (standard library only; a byte copy, never a run: ADR-AD33)
# --------------------------------------------------------------------------------------------


def record_folder(manifest: dict, repo: Path = REPO_ROOT) -> Path:
    """Return the tracked record folder of a proposal or a contribution ([Tracked records] of hand-over.md)."""
    contribution = manifest.get("contributes_to")
    if contribution:
        return repo / spec_folder(manifest) / "proposals" / contribution / "contributions" / manifest["contributor"]
    return repo / spec_folder(manifest) / "proposals" / manifest["name"]


def record(name: str, root: Path, repo: Path = REPO_ROOT) -> Path:
    """Copy the current version of a proposal bundle byte for byte to its tracked record, and return the record.

    The bundle is in the hand-over folder `root`. The record is in the spec of `repo`.
    The copy replaces the old record in full. A proposal record keeps its `contributions/` folder.
    Each file is read as bytes and checked against the manifest before the copy, and the copy is
    read back after it. No file of the bundle is imported or run (ADR-AD33).
    """
    match = BUNDLE_ID.match(name)
    current = current_version(root / name) if match else None
    if current is None:
        raise BundleError(f"no complete version of the bundle {name} in {root}")
    version_dir = current[1]
    manifest = read_manifest(version_dir) or {}
    if problems := manifest_problems(manifest):
        raise BundleError("bad manifest; run verify:\n  " + "\n  ".join(problems))
    own = (manifest["kind"], manifest["name"], manifest["contributor"])
    if (match["kind"], match["name"], match["contributor"]) != own:
        raise BundleError("the manifest kind, name or contributor does not match the bundle ID; run verify")
    if manifest["kind"] != "proposal":
        raise BundleError("a model bundle gets no tracked record")
    contribution = manifest["contributes_to"]
    if contribution is not None and not NAME.match(contribution):
        raise BundleError(f"contributes_to must be a slug, not {contribution!r}")
    status = entry_statuses(repo).get(name)
    if not contribution and status not in (None, "proposed"):
        raise BundleError(f"the entry of the record is {status}: do not change the record")
    folder = record_folder(manifest, repo)
    old = read_manifest(folder)
    if old is not None and (old.get("kind"), old.get("name"), old.get("contributor")) != own:
        raise BundleError(f"{folder.relative_to(repo).as_posix()} is the record of another bundle; resolve the slug")
    listed = {f["path"]: f for f in manifest["files"]}
    on_disk = {p.relative_to(version_dir).as_posix() for p in version_dir.rglob("*") if p.is_file()}
    if on_disk - {"manifest.yaml"} != set(listed):
        raise BundleError("the files of the version are not the files of its manifest; run verify")
    payload = {"manifest.yaml": (version_dir / "manifest.yaml").read_bytes()}
    for rel, item in listed.items():
        if reason := refused_file(rel):
            raise BundleError(reason)
        payload[rel] = (version_dir / rel).read_bytes()
        if sha256(payload[rel]) != item["sha256"] or len(payload[rel]) != item["bytes"]:
            raise BundleError(f"{rel}: the hash or the size does not match the manifest; run verify")
    if folder.is_dir():
        for child in folder.iterdir():
            if not contribution and child.name == "contributions":
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
    for rel, data in payload.items():
        target = folder / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if changed := [rel for rel, data in payload.items() if (folder / rel).read_bytes() != data]:
        raise BundleError("the copy differs from the bundle: " + ", ".join(changed))
    return folder


# --------------------------------------------------------------------------------------------
# list
# --------------------------------------------------------------------------------------------


def list_lines(root: Path, repo: Path = REPO_ROOT) -> list[str]:
    """Return the text that `list` prints.

    A `waiting` model bundle gets the line `waiting_on no longer open: <ids>` when a bundle of the
    `waiting_on` of its latest response is finished. The session then writes its next response
    (ADR-FM0B).
    """
    found = bundles(root, repo)
    lines = []
    for bid, info in found.items():
        # A contribution is not named by the slug prefix that its siblings give; only its owner bundle is.
        sibling = bool(info["manifest"].get("contributes_to"))
        needed_by = sorted(
            other
            for other, o in found.items()
            if other != bid
            and any(_names(n, bid) and not (sibling and n.endswith("@")) for n in _named_by(o))
        )
        open_needers = [n for n in needed_by if found[n]["state"] not in FINISHED]
        last = info["responses"][-1] if info["responses"] else {}
        version = f"v{info['version']}" if info["version"] else "-"
        line = f"{bid} {version} {info['state']}"
        if info["responses"] and info["version"] and last.get("answers_version") != info["version"]:
            line += " (new version)"
        goals = (last.get("resolution") or {}).get("goals") or []
        not_met = any(isinstance(g, dict) and g.get("status") == "not-met" for g in goals)
        followed = any(bid in (o["manifest"].get("related") or []) for o in found.values())
        kept = info["state"] == "resolved-otherwise" and not_met and not followed
        if info["state"] in FINISHED and not open_needers and not kept:
            line += " (can delete)"
        lines.append(line)
        if needed_by:
            lines.append(f"  needed by: {', '.join(needed_by)}")
        if info["manifest"].get("kind") in ("model", "pipeline") and info["state"] == "waiting":
            done = [w for w in last.get("waiting_on") or [] if found.get(w, {}).get("state") in FINISHED]
            if done:
                lines.append(f"  waiting_on no longer open: {', '.join(done)}")
        if info["manifest"].get("sections"):
            lines.append(f"  sections: {', '.join(info['manifest']['sections'])}")
        if info["manifest"].get("spec_version"):
            lines.append(f"  spec_version: {info['manifest']['spec_version']}")
        lines.extend(
            f"  {f}" for f in last.get("findings") or [] if str(f).startswith("deferred:")
        )
    return lines



def _cases(data: object) -> dict[str, object]:
    cases = data.get("cases") if isinstance(data, dict) else None
    return {c["id"]: c for c in cases or [] if isinstance(c, dict) and "id" in c}



def verify(
    name: str,
    root: Path,
    repo: Path = REPO_ROOT,
    package_sidecars: Path | None = None,
    patch_scope: str = PATCH_SCOPE,
) -> list[str]:
    """Return the findings for the current version of one bundle in the hand-over folder `root`. An empty list means it passes.

    The external files resolve from the parent of `root`. `package_sidecars` is the folder of the
    package sidecars of a host. The pipeline check also finds a landed sidecar there. `patch_scope` is
    the folder that a patch can change. This tool names no folder of a host: the host gives it.
    """
    found = bundles(root, repo)
    info = found.get(name)
    if info is None:
        return [f"no bundle {name} in {root}"]
    if info["version"] is None:
        return [f"{name} has no complete version (no manifest.yaml)"]
    if info["state"] == "unreadable manifest":
        return [f"manifest: v{info['version']}/manifest.yaml is not a JSON mapping"]
    version_dir = info["dir"] / f"v{info['version']}"
    manifest = info["manifest"]
    findings = [f"manifest: {p}" for p in manifest_problems(manifest)]
    if findings:
        return findings
    match = BUNDLE_ID.match(name)
    if (match["kind"], match["name"], match["contributor"]) != (
        manifest["kind"], manifest["name"], manifest["contributor"]
    ):
        findings.append("the manifest kind, name or contributor does not match the bundle ID")
    if manifest["version"] != info["version"]:
        findings.append(f"manifest version {manifest['version']} is not the folder v{info['version']}")

    # The files of the manifest.
    listed = {f["path"]: f for f in manifest["files"]}
    on_disk = {p.relative_to(version_dir).as_posix() for p in version_dir.rglob("*") if p.is_file()}
    findings += [f"{rel}: the file is not in the manifest" for rel in sorted(on_disk - {"manifest.yaml"} - set(listed))]
    for rel, item in sorted(listed.items()):
        if rel not in on_disk:
            findings.append(f"{rel}: the file is missing")
            continue
        data = (version_dir / rel).read_bytes()
        if sha256(data) != item["sha256"] or len(data) != item["bytes"]:
            findings.append(f"{rel}: the hash or the size does not match the manifest")

    # The payload. A module can import the sections of this bundle, its owner, its `base` and its
    # `depends_on` (also from their records), never a file only because it is in the folder.
    contribution = manifest["kind"] == "proposal" and manifest["contributes_to"]
    owner_dirs = [
        o["dir"] / f"v{o['version']}"
        for o in found.values()
        if contribution
        and o["manifest"].get("kind") == "proposal"
        and o["manifest"].get("name") == manifest["contributes_to"]
        and not o["manifest"].get("contributes_to")
    ]
    linked = [manifest["base"], *manifest["depends_on"]] if manifest["kind"] == "proposal" else []
    manifests = [manifest, *(read_manifest(d) or {} for d in owner_dirs)]
    manifests += [found[b]["manifest"] for b in linked if b in found]
    manifests += [
        read_manifest(record_dirs(repo).get(m["name"], repo / SPEC / "proposals" / m["name"])) or {}
        for m in map(BUNDLE_ID.match, filter(None, linked)) if m
    ]
    sections = module_names(manifests)
    for folder in owner_dirs:
        prefix = f"{folder.parent.name}/{folder.name}/"
        findings += _reference_findings(folder, read_manifest(folder) or {}, sections, prefix)
    waiting = [
        found[b]["dir"] / f"v{found[b]['version']}" / "example"
        for b in manifest.get("depends_on") or []
        if b in found and found[b]["manifest"].get("kind") == "model"
    ]
    landed = [repo / SIDECAR_ROOT, *([package_sidecars] if package_sidecars else [])]
    findings += payload_findings(
        version_dir, manifest, root, repo,
        owners=owner_dirs, sections=sections, sidecar_folders=[*waiting, *landed], patch_scope=patch_scope,
    )
    for item in manifest["external"]:
        target = root.parent / item["path"]
        if target.is_file() and sha256(target.read_bytes()) != item["sha256"]:
            findings.append(f"external file does not match its sha256: {item['path']}")

    # Links between bundles, and the cases of a contribution.
    others = [*manifest["related"], manifest.get("base"), *(manifest.get("depends_on") or [])]
    findings += [f"the bundle {o} does not exist" for o in others if o and o not in found]
    if contribution:
        vectors = sorted(r for r in listed if r.startswith("vectors/") and r.endswith(".yaml"))
        if not vectors:
            findings.append("a contribution needs at least one vectors/<section ID>.yaml")
        if not owner_dirs:
            findings.append(f"no proposal bundle with the slug {manifest['contributes_to']}")
        for rel in (r for r in vectors if (version_dir / r).is_file()):
            mine = _cases(read_yaml(version_dir, rel)[0])
            theirs: dict[str, tuple[dict, object]] = {}
            for source in (s for s in [repo / spec_folder(manifest) / rel, *(d / rel for d in owner_dirs)] if s.is_file()):
                other, _ = read_yaml(source.parent, source.name)
                tolerance = other.get("tolerance") if isinstance(other, dict) else None
                theirs.update({i: (case, tolerance) for i, case in _cases(other).items()})
            findings += [
                f"{rel}: the case {case_id} differs from the owner case with the same id"
                for case_id in sorted(set(mine) & set(theirs))
                if not same_case(mine[case_id], *theirs[case_id])
            ]

    # Responses.
    for _, path in _numbered(info["dir"] / "responses", "r", ".yaml"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except ValueError:
            findings.append(f"responses/{path.name}: not JSON")
            continue
        findings.extend(f"responses/{path.name}: {p}" for p in response_problems(data))
    # A response answers an existing version; a higher number hides the next version from list (hand-over.md, Responses).
    answered = info["responses"][-1].get("answers_version") if info["responses"] else None
    if isinstance(answered, int) and info["version"] and not 1 <= answered <= info["version"]:
        findings.append(
            f"responses: the latest response gives answers_version {answered}, but the current version is "
            f"v{info['version']}; answers_version is the version that the response answers"
        )
    allowed = ALLOWED_RESPONSES.get(info["entry"] or "")
    latest = info["responses"][-1].get("state") if info["responses"] else "submitted"
    if allowed and latest not in allowed:
        findings.append(
            f"responses: the latest state {latest} does not agree with the entry status {info['entry']}; "
            f"the session writes a response {' or '.join(allowed)}"
        )

    # Spec drift: the changed sections since spec_commit, and a newer version in the checkout (ADR-ZXD7, item 2).
    # A finished bundle gets no drift finding: no later response asks for a new version (ADR-FM0B).
    # A new version of a closed or landed model bundle is not finished (ADR-P8Q0; ADR-2QFX).
    if latest in FINISHED and info["state"] in FINISHED:
        return findings
    findings += drift_findings(manifest, repo)
    headings = version_headings(repo)
    newest = max(headings, key=_version_key) if headings else None
    if headings and manifest["spec_version"] not in headings:
        findings.append(
            f"spec_version {manifest['spec_version']} is not a version heading of the changelog of this "
            "checkout; pack a new version"
        )
    elif newest and _version_key(newest) > _version_key(manifest["spec_version"]):
        findings.append(
            f"the checkout has the newer spec version {newest} (spec_version {manifest['spec_version']}); "
            "read its changes and pack a new version"
        )
    return findings


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    # Each sub-command takes --root after its name, as the usage of the module docstring shows.
    root = argparse.ArgumentParser(add_help=False)
    root.add_argument("--root", type=Path, required=True, help="the hand-over folder intakes/")
    commands = parser.add_subparsers(dest="command", required=True)
    pack_parser = commands.add_parser("pack", parents=[root], help="write a new version of a bundle")
    pack_parser.add_argument("--from", dest="source", type=Path, required=True)
    pack_parser.add_argument("--fields", type=Path, required=True)
    commands.add_parser("list", parents=[root], help="list the bundles and their states")
    for command, text in (
        ("verify", "check the current version of a bundle"),
        ("record", "copy the current version of a proposal bundle to its tracked record"),
    ):
        commands.add_parser(command, parents=[root], help=text).add_argument("bundle")
    args = parser.parse_args(argv)
    try:
        if args.command == "pack":
            version_dir = pack(args.source, json.loads(args.fields.read_text(encoding="utf-8")), args.root)
            print(f"packed {version_dir.parent.name} {version_dir.name}")
        elif args.command == "list":
            print("\n".join(list_lines(args.root)) or "no bundles")
        elif args.command == "record":
            folder = record(args.bundle, args.root)
            print(f"recorded {args.bundle} in {folder.relative_to(REPO_ROOT).as_posix()}")
        else:
            return print_findings(verify(args.bundle, args.root))
    except BundleError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
