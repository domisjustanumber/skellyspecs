"""The commands for the old hand-over bundles, `tools/old_bundles.py`. Delete this file with the tool."""

from __future__ import annotations

import json
from pathlib import Path

import old_bundles
import pytest
import yaml
from bundle_samples import (
    MALICIOUS,
    model_fields,
    nms_case,
    nms_vectors,
    payload,
    proposal_fields,
)
from intake_bundle import VECTOR_LIMIT, BundleError, manifest_problems, sha256


def respond(root: Path, bundle: str, number: int, **fields) -> None:
    response = {
        "answers_version": 1,
        "date": "2026-10-28",
        "state": "recorded",
        "findings": [],
        "batch_conversion": None,
        "waiting_on": [],
        "records": [],
        "decision": None,
        "subject": None,
        "changes": [],
        **fields,
    }
    folder = root / bundle / "responses"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"r{number}.yaml").write_text(json.dumps(response), encoding="utf-8")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "intakes"


def test_pack_writes_lf_text_hashes_and_a_yaml_readable_manifest(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "﻿line 1\r\nline 2\r\n", "data.npy": b"\x93NUMPY\0\r\n"})
    version_dir = old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, today="2026-10-28")
    assert version_dir == root / "proposal-box-clamp@ultralytics-exporter" / "v1"
    assert (version_dir / "proposal.md").read_bytes() == b"line 1\nline 2\n"
    assert (version_dir / "data.npy").read_bytes() == b"\x93NUMPY\0\r\n"
    manifest = yaml.safe_load((version_dir / "manifest.yaml").read_text(encoding="utf-8"))
    assert manifest == json.loads((version_dir / "manifest.yaml").read_text(encoding="utf-8"))
    assert manifest["version"] == 1
    assert manifest["created"] == "2026-10-28"
    assert {f["path"]: f["bytes"] for f in manifest["files"]} == {"data.npy": 9, "proposal.md": 14}
    assert manifest["spec_version"] == old_bundles.spec_version()
    assert manifest_problems(manifest) == []
    again = old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    assert again.name == "v2"
    assert old_bundles.read_manifest(again)["created"] == "2026-10-28"  # the created of version 1 (ADR-ZXD7)


def test_pack_adds_the_sha256_of_an_external_file(tmp_path: Path) -> None:
    root = tmp_path / "freemocap" / "skellytracker" / "intakes"
    model = tmp_path / "Exporter" / "m_b3_fp32.onnx"
    model.parent.mkdir(parents=True)
    model.write_bytes(b"onnx")
    item = {"path": "../../Exporter/m_b3_fp32.onnx", "role": "artifact", "size": "n", "batch": 3,
            "precision": "fp32", "published": True}
    source = payload(tmp_path, {"intake.md": "intake\n"})
    version_dir = old_bundles.pack(source, model_fields(external=[item]), root, cwd=tmp_path)
    manifest = old_bundles.read_manifest(version_dir)
    assert manifest["external"][0]["sha256"] == sha256(b"onnx")


def test_list_gives_states_reverse_links_and_can_delete(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    old_bundles.pack(source, proposal_fields(contributor="roboflow-exporter", base="proposal-box-clamp@ultralytics-exporter"), root, cwd=tmp_path)
    old_bundles.pack(source, proposal_fields(name="old", contributor="roboflow-exporter"), root, cwd=tmp_path)
    (root / "proposal-draft@roboflow-exporter" / "v1").mkdir(parents=True)
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1)
    respond(root, "proposal-old@roboflow-exporter", 1, state="closed")
    respond(root, "proposal-old@roboflow-exporter", 2, state="closed", findings=["deferred: wait for the release"])
    lines = old_bundles.list_lines(root)
    assert "proposal-box-clamp@ultralytics-exporter v1 recorded" in lines
    assert "  needed by: proposal-box-clamp@roboflow-exporter" in lines
    assert "proposal-old@roboflow-exporter v1 closed (can delete)" in lines
    assert "  deferred: wait for the release" in lines
    assert "proposal-draft@roboflow-exporter - in progress" in lines


def test_a_good_bundle_verifies(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "See [the spec](../../README.md).\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    assert old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root) == []


def test_verify_finds_changed_bytes_text_form_plans_links_and_size(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {
        "proposal.md": "text\n",
        "notes.md": "From plans/x.md.\n",
        "vectors/post.object.selection.nms.yaml": "cases: []\n" + "#" * VECTOR_LIMIT,
    })
    version_dir = old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    (version_dir / "proposal.md").write_bytes(b"text\r\n")
    (version_dir / "notes.md").write_bytes(b"From plans/x.md. See [gone](../../no-such-file.md).\n")
    findings = old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root)
    assert "proposal.md: the hash or the size does not match the manifest" in findings
    assert "proposal.md: a text file must be UTF-8 with no BOM and LF line ends" in findings
    assert "notes.md:1: cites a plans/ path" in findings
    assert any("the link ../../no-such-file.md does not resolve" in f for f in findings)
    assert "vectors/post.object.selection.nms.yaml: a vector file must be 256 KiB or smaller" in findings


def test_verify_finds_an_unknown_spec_commit_and_no_spec_findings_once_finished(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n"})
    old_bundles.pack(source, proposal_fields(spec_commit="0" * 40), root, cwd=tmp_path)
    findings = old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root)
    assert findings == ["spec_commit not found in this checkout; pack again on the current checkout"]
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1, state="landed")
    assert old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root) == []


def test_a_new_version_of_a_closed_model_bundle_is_submitted_again(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"intake.md": "text\n"})
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path)
    name = "model-yolo26@ultralytics-exporter"
    respond(root, name, 1, state="closed", findings=["LC2: no known license of the weights"])
    assert f"{name} v1 closed (can delete)" in old_bundles.list_lines(root)
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path)
    assert f"{name} v2 submitted (new version)" in old_bundles.list_lines(root)


def test_a_new_version_of_a_landed_model_bundle_is_submitted_again(tmp_path: Path, root: Path) -> None:
    """A re-export of a landed model waits for a response: no `(can delete)`, and `verify` checks it."""
    source = payload(tmp_path, {"intake.md": "text\n"})
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path)
    name = "model-yolo26@ultralytics-exporter"
    respond(root, name, 1, state="landed")
    assert f"{name} v1 landed (can delete)" in old_bundles.list_lines(root)
    old_bundles.pack(source, model_fields(spec_commit="0" * 40), root, cwd=tmp_path)
    assert f"{name} v2 submitted (new version)" in old_bundles.list_lines(root)
    assert "spec_commit not found in this checkout; pack again on the current checkout" in old_bundles.verify(name, root)


def test_list_marks_a_waiting_model_whose_waiting_on_is_finished(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    old_bundles.pack(source, proposal_fields(name="other-clamp"), root, cwd=tmp_path)
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path)
    waits = ["proposal-box-clamp@ultralytics-exporter", "proposal-other-clamp@ultralytics-exporter"]
    respond(root, "model-yolo26@ultralytics-exporter", 1, state="waiting", waiting_on=waits)
    respond(root, waits[0], 1)
    assert not any("no longer open" in line for line in old_bundles.list_lines(root))
    respond(root, waits[0], 2, state="landed")
    assert f"  waiting_on no longer open: {waits[0]}" in old_bundles.list_lines(root)


def test_verify_checks_the_contribution_cases(tmp_path: Path, root: Path) -> None:
    owner_case = nms_vectors(nms_case(0, id="one"), nms_case(1, id="three"))
    owner = payload(tmp_path / "o", {"proposal.md": "text\n", "vectors/post.object.selection.nms.yaml": owner_case})
    old_bundles.pack(owner, proposal_fields(), root, cwd=tmp_path)
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1)
    beyond = nms_case(0, id="one")
    beyond["expect"] = {**beyond["expect"], "scores": [0.9, 0.7001]}
    other_params = nms_case(1, id="three")  # the same expect, other params
    other_params["params"] = {**other_params["params"], "iou_threshold": 0.4}
    other_case = nms_vectors(beyond, nms_case(2, id="two"), other_params)
    contribution = payload(tmp_path / "c", {"evidence.md": "text\n", "vectors/post.object.selection.nms.yaml": other_case})
    old_bundles.pack(contribution, proposal_fields(contributor="openmmlab-exporter", contributes_to="box-clamp"), root, cwd=tmp_path)
    findings = old_bundles.verify("proposal-box-clamp@openmmlab-exporter", root)
    assert findings == [
        "vectors/post.object.selection.nms.yaml: the case one differs from the owner case with the same id",
        "vectors/post.object.selection.nms.yaml: the case three differs from the owner case with the same id",
    ]


def test_a_contribution_uses_the_reference_and_the_part_2_4_rules_of_its_owner(tmp_path: Path, root: Path) -> None:
    rel = "vectors/post.object.clamp.yaml"

    def vectors(*cases: dict) -> str:
        return json.dumps({"section": "post.object.clamp", "tolerance": 0, "unverified": "the proposal text", "cases": list(cases)})

    owner = payload(tmp_path / "o", {
        "proposal.md": "### 2.4 Validation rules\n\n- [ ] `V-post.object.clamp-1`: x must be 0 or more.\n",
        "reference/post_object_clamp.py": "def run(params, input):\n    return {'y': input['x']}\n",
        rel: vectors({"id": "a", "params": {}, "input": {"x": 1}, "expect": {"y": 1}}),
    })
    old_bundles.pack(owner, proposal_fields(sections=["post.object.clamp"]), root, cwd=tmp_path)
    contribution = payload(tmp_path / "c", {"evidence.md": "text\n", rel: vectors(
        {"id": "b", "params": {}, "input": {"x": 2}, "expect": {"y": 2}},
        {"id": "c", "checks": ["refused"], "params": {}, "input": {"x": -1}, "expect": {"error": "V-post.object.clamp-1"}},
    )})
    old_bundles.pack(contribution, proposal_fields(sections=["post.object.clamp"], contributor="openmmlab-exporter",
                                          contributes_to="box-clamp"), root, cwd=tmp_path)
    assert old_bundles.verify("proposal-box-clamp@openmmlab-exporter", root) == []


def test_a_contribution_case_within_the_tolerance_or_with_its_own_verified_against_is_equal(
    tmp_path: Path, root: Path
) -> None:
    owner = payload(tmp_path / "o", {"proposal.md": "text\n", "vectors/post.object.selection.nms.yaml": nms_vectors(nms_case(0))})
    old_bundles.pack(owner, proposal_fields(), root, cwd=tmp_path)
    within = nms_case(0, verified_against=[{"OpenMMLab-Exporter": "ref/nms.py::run"}])
    within["expect"] = {**within["expect"], "scores": [0.900004, 0.7]}  # tolerance 0.00001
    landed = nms_case(1, verified_against=[{"OpenMMLab-Exporter": "ref/nms.py::run"}])  # the landed case
    contribution = payload(tmp_path / "c", {
        "evidence.md": "text\n", "vectors/post.object.selection.nms.yaml": nms_vectors(within, landed),
    })
    old_bundles.pack(contribution, proposal_fields(contributor="openmmlab-exporter", contributes_to="box-clamp"), root, cwd=tmp_path)
    assert old_bundles.verify("proposal-box-clamp@openmmlab-exporter", root) == []


def test_a_bad_manifest_does_not_stop_list_or_verify(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    for name, text in (("bad", '{"kind": "model",'), ("list", "[1]")):
        version_dir = old_bundles.pack(source, proposal_fields(name=name), root, cwd=tmp_path)
        (version_dir / "manifest.yaml").write_text(text, encoding="utf-8")
    lines = old_bundles.list_lines(root)
    assert "proposal-bad@ultralytics-exporter v1 unreadable manifest" in lines
    assert "proposal-list@ultralytics-exporter v1 unreadable manifest" in lines
    assert "proposal-box-clamp@ultralytics-exporter v1 submitted" in lines
    assert old_bundles.verify("proposal-bad@ultralytics-exporter", root) == [
        "manifest: v1/manifest.yaml is not a JSON mapping"
    ]
    assert manifest_problems([1]) == ["the manifest is not a mapping"]


@pytest.mark.parametrize("path", ["C:/Windows/win.ini", "C:x"])
def test_a_manifest_file_path_must_not_be_a_drive_path(path: str) -> None:
    manifest = {**proposal_fields(), "version": 1, "created": "2026-10-29",
                "files": [{"path": path, "sha256": "a" * 64, "bytes": 1}]}
    assert "files[1].path must be relative, with '/' and no '..'" in manifest_problems(manifest)


def test_pack_refuses_a_new_version_of_a_finished_proposal_but_not_of_a_model(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n", "intake.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1, state="accepted")
    respond(root, "proposal-box-clamp@ultralytics-exporter", 2, state="needs-contributor")
    with pytest.raises(BundleError, match="is accepted: write a new bundle with a new slug"):
        old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path)
    respond(root, "model-yolo26@ultralytics-exporter", 1, state="landed")
    assert old_bundles.pack(source, model_fields(), root, cwd=tmp_path).name == "v2"


def test_list_marks_new_versions_sections_and_keeps_sibling_contributions_apart(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n", "evidence.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1)
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    for contributor in ("aa-exporter", "bb-exporter"):
        old_bundles.pack(source, proposal_fields(contributor=contributor, contributes_to="box-clamp"), root, cwd=tmp_path)
    respond(root, "proposal-box-clamp@aa-exporter", 1, state="closed")
    lines = old_bundles.list_lines(root)
    assert "proposal-box-clamp@ultralytics-exporter v2 recorded (new version)" in lines
    assert "  sections: post.object.selection.nms" in lines
    assert "proposal-box-clamp@aa-exporter v1 closed (can delete)" in lines
    assert not any("needed by: proposal-box-clamp@bb-exporter" in line for line in lines)


def test_list_keeps_a_resolved_otherwise_bundle_with_a_not_met_goal(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n", "intake.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path)
    resolution = {"by": ["AB12"], "sections": ["x"], "contributor_action": "x",
                  "goals": [{"goal": "g", "met_by": "x h", "status": "not-met"}]}
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1, state="resolved-otherwise", resolution=resolution)
    assert "proposal-box-clamp@ultralytics-exporter v1 resolved-otherwise" in old_bundles.list_lines(root)
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path)
    respond(root, "model-yolo26@ultralytics-exporter", 1, state="waiting",
            waiting_on=["proposal-box-clamp@ultralytics-exporter"])
    lines = old_bundles.list_lines(root)
    assert "  needed by: model-yolo26@ultralytics-exporter" in lines


def fake_repo(tmp_path: Path, changelog: str = "### 2.0.0\n") -> Path:
    """A synthetic checkout with only a changelog. `record` adds proposal records and their entries."""
    repo = tmp_path / "repo"
    (repo / "model-sidecars").mkdir(parents=True)
    (repo / "model-sidecars" / "changelog.md").write_text(changelog, encoding="utf-8")
    return repo


def record(repo: Path, status: str, created: str = "2026-10-28", **fields) -> None:
    """Add the record `proposals/<name>/` and its spec-log entry `AB12-<name>.md`."""
    manifest = {**proposal_fields(**fields), "version": 1, "created": created, "spec_version": "2.0.0"}
    folder = repo / "model-sidecars" / "proposals" / manifest["name"]
    folder.mkdir(parents=True)
    (folder / "manifest.yaml").write_text(json.dumps(manifest), encoding="utf-8")
    entries = repo / "model-sidecars" / "decisions" / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    text = f"# AB12 - A proposal\n\n**Status:** {status}, 2026-11-03 (user; PR: pending).\n"
    (entries / f"AB12-{manifest['name']}.md").write_text(text, encoding="utf-8")


def test_spec_version_is_the_newest_version_heading(tmp_path: Path) -> None:
    text = "## Revisions\n\n### 9.1.0\n\n- Pre-release 10.0.0-rc.1: row 3.\n\n### 10.0.0\n\n### Scope of this revision\n"
    assert old_bundles.spec_version(fake_repo(tmp_path, text)) == "10.0.0"
    assert old_bundles.spec_version(fake_repo(tmp_path / "x", "## Revisions\n")) is None


def test_pack_needs_a_version_heading(tmp_path: Path, root: Path) -> None:
    with pytest.raises(BundleError, match="no version heading"):
        old_bundles.pack(payload(tmp_path, {"proposal.md": "x\n"}), proposal_fields(), root, cwd=tmp_path,
                repo=fake_repo(tmp_path, "# Changelog\n"))


def test_verify_finds_a_spec_version_that_is_not_a_heading_or_is_old_and_a_missing_one(
    tmp_path: Path, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n"})
    version_dir = old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=fake_repo(tmp_path, "### 1.9.0\n"))
    assert old_bundles.read_manifest(version_dir)["spec_version"] == "1.9.0"
    assert old_bundles.list_lines(root)[1:3] == ["  sections: post.object.selection.nms", "  spec_version: 1.9.0"]
    assert old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root) == [
        "spec_version 1.9.0 is not a version heading of the changelog of this checkout; pack a new version"
    ]
    with monkeypatch.context() as patch:
        patch.setattr(old_bundles, "version_headings", lambda repo=None: ["1.9.0", "2.0.0"])
        assert old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root) == [
            "the checkout has the newer spec version 2.0.0 (spec_version 1.9.0); read its changes and pack a new version"
        ]
    manifest = old_bundles.read_manifest(version_dir)
    del manifest["spec_version"]
    (version_dir / "manifest.yaml").write_text(json.dumps(manifest), encoding="utf-8")
    assert old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root) == [
        "manifest: missing key spec_version; pack a new version"
    ]


def test_the_entry_status_gives_the_state_and_a_response_must_agree(tmp_path: Path, root: Path) -> None:
    repo = fake_repo(tmp_path)
    source = payload(tmp_path, {"proposal.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=repo)
    name = "proposal-box-clamp@ultralytics-exporter"
    respond(root, name, 1, state="recorded")
    record(repo, "rejected")
    assert f"{name} v1 rejected (can delete)" in old_bundles.list_lines(root, repo)
    assert (
        "responses: the latest state recorded does not agree with the entry status rejected; "
        "the session writes a response rejected or resolved-otherwise"
    ) in old_bundles.verify(name, root, repo)
    with pytest.raises(BundleError, match="is rejected"):
        old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=repo)
    entry = repo / "model-sidecars" / "decisions" / "entries" / "AB12-box-clamp.md"
    entry.write_text("**Status:** proposed, 2026-11-03.\n", encoding="utf-8")
    assert f"{name} v1 recorded" in old_bundles.list_lines(root, repo)
    assert not any(f.startswith("responses:") for f in old_bundles.verify(name, root, repo))
    assert old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=repo).name == "v2"
    entry.write_text("**Status:** absorbed into [x](x.md).\n", encoding="utf-8")
    assert f"{name} v2 landed (new version) (can delete)" in old_bundles.list_lines(root, repo)


def test_answers_version_must_name_an_existing_version(tmp_path: Path, root: Path) -> None:
    repo = fake_repo(tmp_path)
    source = payload(tmp_path, {"proposal.md": "text\n"})
    old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=repo)
    name = "proposal-box-clamp@ultralytics-exporter"
    finding = (
        "responses: the latest response gives answers_version 2, but the current version is v1; "
        "answers_version is the version that the response answers"
    )
    respond(root, name, 1, state="needs-contributor", answers_version=2)
    assert finding in old_bundles.verify(name, root, repo)
    respond(root, name, 2, state="needs-contributor", answers_version=1)
    assert not any(f.startswith("responses: the latest response gives") for f in old_bundles.verify(name, root, repo))
    assert old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=repo).name == "v2"
    assert f"{name} v2 needs-contributor (new version)" in old_bundles.list_lines(root, repo)


def test_responses_are_json_that_yaml_also_reads(tmp_path: Path, root: Path) -> None:
    respond(root, "proposal-box-clamp@ultralytics-exporter", 1, state="rejected", resolution={"reason": "no"})
    text = (root / "proposal-box-clamp@ultralytics-exporter" / "responses" / "r1.yaml").read_text(encoding="utf-8")
    assert yaml.safe_load(text) == json.loads(text)
    assert old_bundles.response_problems(json.loads(text)) == []
    bad = {**json.loads(text), "state": "resolved-otherwise", "decision": "ADR-AB79"}
    problems = old_bundles.response_problems(bad)
    assert "decision must be the bare ID, with no ADR- prefix" in problems
    assert "resolution needs the key goals" in problems
    resolution = {"by": ["AB12"], "sections": ["x"], "goals": [{"status": "met"}], "contributor_action": "x"}
    assert "each resolution goal needs goal, met_by and status met or not-met" in old_bundles.response_problems(
        {**bad, "decision": None, "resolution": resolution}
    )


def test_each_sub_command_takes_root_after_its_name(root: Path, capsys: pytest.CaptureFixture) -> None:
    assert old_bundles.main(["list", "--root", str(root)]) == 0
    assert capsys.readouterr().out == "no bundles\n"


@pytest.mark.parametrize(
    "argv", [["pack", "--from", "x", "--fields", "f"], ["list"], ["verify", "b"], ["record", "b"]],
)
def test_each_sub_command_requires_root(argv: list[str], capsys: pytest.CaptureFixture) -> None:
    """The tool has no default path into another repository (ADR-2DJ8, item 7)."""
    with pytest.raises(SystemExit) as exit_info:
        old_bundles.main(argv)
    assert exit_info.value.code == 2
    assert "--root" in capsys.readouterr().err


def tree(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def entry(repo: Path, slug: str, status: str) -> None:
    entries = repo / "model-sidecars" / "decisions" / "entries"
    entries.mkdir(parents=True, exist_ok=True)
    (entries / f"AB12-{slug}.md").write_text(f"# AB12 - A proposal\n\n**Status:** {status}, 2026-11-09.\n", encoding="utf-8")


def test_record_replaces_the_record_with_a_byte_copy_and_keeps_its_contributions(tmp_path: Path, root: Path) -> None:
    repo = fake_repo(tmp_path)
    name = "proposal-box-clamp@ultralytics-exporter"
    first = old_bundles.pack(payload(tmp_path, {"proposal.md": "v1\n", "old.md": "old\n"}), proposal_fields(), root,
                    cwd=tmp_path, repo=repo)
    folder = old_bundles.record(name, root, repo)
    assert folder == repo / "model-sidecars" / "proposals" / "box-clamp"
    assert tree(folder) == tree(first)
    (folder / "contributions" / "aa-exporter").mkdir(parents=True)
    (folder / "contributions" / "aa-exporter" / "evidence.md").write_bytes(b"e\n")
    entry(repo, "box-clamp", "proposed")
    second = old_bundles.pack(payload(tmp_path / "next", {"proposal.md": "v2\n"}), proposal_fields(), root, cwd=tmp_path, repo=repo)
    old_bundles.record(name, root, repo)
    assert tree(folder) == {**tree(second), "contributions/aa-exporter/evidence.md": b"e\n"}
    contribution = old_bundles.pack(payload(tmp_path / "c", {"evidence.md": "c\n"}),
                           proposal_fields(contributor="bb-exporter", contributes_to="box-clamp"), root,
                           cwd=tmp_path, repo=repo)
    copy = old_bundles.record("proposal-box-clamp@bb-exporter", root, repo)
    assert copy == folder / "contributions" / "bb-exporter"
    assert tree(copy) == tree(contribution)
    entry(repo, "box-clamp", "accepted")
    with pytest.raises(BundleError, match="the entry of the record is accepted"):
        old_bundles.record(name, root, repo)


def test_record_refuses_a_changed_file_a_model_and_the_record_of_another_bundle(tmp_path: Path, root: Path) -> None:
    repo = fake_repo(tmp_path)
    source = payload(tmp_path, {"proposal.md": "text\n", "intake.md": "text\n"})
    version_dir = old_bundles.pack(source, proposal_fields(), root, cwd=tmp_path, repo=repo)
    (version_dir / "proposal.md").write_bytes(b"changed\n")
    with pytest.raises(BundleError, match="the hash or the size does not match"):
        old_bundles.record("proposal-box-clamp@ultralytics-exporter", root, repo)
    (version_dir / "extra.md").write_bytes(b"x\n")
    with pytest.raises(BundleError, match="not the files of its manifest"):
        old_bundles.record("proposal-box-clamp@ultralytics-exporter", root, repo)
    old_bundles.pack(source, model_fields(), root, cwd=tmp_path, repo=repo)
    with pytest.raises(BundleError, match="a model bundle gets no tracked record"):
        old_bundles.record("model-yolo26@ultralytics-exporter", root, repo)
    old_bundles.pack(source, proposal_fields(contributor="roboflow-exporter"), root, cwd=tmp_path, repo=repo)
    old_bundles.record("proposal-box-clamp@roboflow-exporter", root, repo)
    (version_dir / "proposal.md").write_bytes(b"text\n")
    (version_dir / "extra.md").unlink()
    with pytest.raises(BundleError, match="is the record of another bundle"):
        old_bundles.record("proposal-box-clamp@ultralytics-exporter", root, repo)
    kept = old_bundles.read_manifest(repo / "model-sidecars" / "proposals" / "box-clamp")
    assert kept["contributor"] == "roboflow-exporter"


def test_a_contribution_gets_the_findings_of_its_owner_module(tmp_path: Path, root: Path) -> None:
    rel = "vectors/post.object.clamp.yaml"
    vectors = {"section": "post.object.clamp", "tolerance": 0, "unverified": "a test",
               "cases": [{"id": "a", "params": {}, "input": {"x": 1}, "expect": {"y": 1}}]}
    owner = payload(tmp_path / "o", {"proposal.md": "text\n", "reference/post_object_clamp.py": MALICIOUS})
    old_bundles.pack(owner, proposal_fields(sections=["post.object.clamp"]), root, cwd=tmp_path)
    contribution = payload(tmp_path / "c", {"evidence.md": "text\n", rel: json.dumps(vectors)})
    old_bundles.pack(contribution, proposal_fields(sections=["post.object.clamp"], contributor="openmmlab-exporter",
                                          contributes_to="box-clamp"), root, cwd=tmp_path)
    findings = old_bundles.verify("proposal-box-clamp@openmmlab-exporter", root)
    prefix = "proposal-box-clamp@ultralytics-exporter/v1/reference/post_object_clamp.py: "
    assert [f[: len(prefix)] for f in findings] == [prefix] * 7


def test_verify_allows_the_sections_of_a_depends_on_bundle_and_refuses_a_shim_file(tmp_path: Path, root: Path) -> None:
    other = payload(tmp_path / "o", {"proposal.md": "text\n", "reference/post_new_thing.py": "def run(params, input):\n    return {}\n"})
    old_bundles.pack(other, proposal_fields(name="new-thing", sections=["post.new_thing"]), root, cwd=tmp_path)
    module = "import post_new_thing\nimport pre_commit\n\n\ndef run(params, input):\n    return post_new_thing.run(params, input)\n"
    source = payload(tmp_path / "s", {
        "proposal.md": "text\n", "reference/post_object_clamp.py": module, "reference/pre_commit.py": '"""A shim."""\n',
    })
    old_bundles.pack(source, proposal_fields(sections=["post.object.clamp"], depends_on=["proposal-new-thing@ultralytics-exporter"]),
            root, cwd=tmp_path)
    findings = [f for f in old_bundles.verify("proposal-box-clamp@ultralytics-exporter", root) if f.startswith("reference/")]
    assert findings == [
        "reference/post_object_clamp.py: line 2: imports pre_commit: not NumPy, OpenCV, a listed standard-library module "
        "or a section module",
        "reference/pre_commit.py: not reference/<section_module>.py of a section of the manifest",
    ]


def test_a_verified_response_agrees_with_a_proposed_entry_and_owns_its_sections() -> None:
    response = {"answers_version": 1, "date": "2026-11-12", "state": "verified", "findings": [],
                "batch_conversion": None, "waiting_on": [], "records": [], "decision": None,
                "subject": None, "changes": []}
    assert not old_bundles.response_problems(response)
    assert old_bundles._state([response], "proposed") == "verified"
    assert "verified" in old_bundles.RECORDED
