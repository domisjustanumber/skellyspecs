"""The local check of a draft, `tools/intake_bundle.py`."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import intake_bundle as ib
import pytest
import reference_check
from bundle_samples import (
    MALICIOUS,
    REPO_ROOT,
    SOURCE,
    YOLOX_SIDECAR,
    model_fields,
    nms_case,
    nms_vectors,
    payload,
    pipeline_fields,
    pipeline_file,
    pipeline_payload,
    proposal_fields,
)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "intakes"


def tree(folder: Path) -> dict[str, bytes]:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"change_class": "vnext"}, "unknown key change_class"),  # ADR-C0YD item 1
        ({"version": 3}, "unknown key version"),
        ({"spec_version": "2.0.0"}, "unknown key spec_version"),  # pack writes it (ADR-ZXD7)
        ({"spec_commit": "abc"}, "spec_commit"),
        ({"contributor": "Ultralytics-Exporter"}, "contributor"),
    ],
)
def test_a_bad_fields_file_stops_the_check(tmp_path: Path, root: Path, change: dict, message: str) -> None:
    source = payload(tmp_path, {"proposal.md": "text\n"})
    with pytest.raises(ib.BundleError, match=message):
        ib.dry_pack(source, proposal_fields(**change), root, cwd=tmp_path)


def test_the_fields_file_needs_a_reason_only_for_a_batch_check_to_run(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"intake.md": "text\n"})
    with pytest.raises(ib.BundleError, match="batch_conversion_reason"):
        ib.dry_pack(source, model_fields(batch_conversion="to run"), root, cwd=tmp_path)
    with pytest.raises(ib.BundleError, match="batch_conversion_reason"):
        ib.dry_pack(source, model_fields(batch_conversion_reason="no-signal"), root, cwd=tmp_path)
    good = model_fields(batch_conversion="to run", batch_conversion_reason="no-signal")
    assert ib.dry_pack(source, good, root, cwd=tmp_path) == []


@pytest.mark.parametrize(
    ("change", "finding"),
    [
        ({"base": "proposal-x@a"}, "base must be empty: no new bundle"),
        ({"depends_on": ["proposal-x@a"]}, "depends_on must be empty: no new bundle"),
        ({"related": ["proposal-x@a"]}, "related must be empty: no new bundle"),
        ({"name": "simcc-score-map"}, "the slug simcc-score-map is the slug of an old record"),
    ],
)
def test_a_draft_names_no_bundle_and_no_old_record(tmp_path: Path, root: Path, change: dict, finding: str) -> None:
    findings = ib.dry_pack(payload(tmp_path, {"proposal.md": "text\n"}), proposal_fields(**change), root, cwd=tmp_path)
    assert len(findings) == 1
    assert findings[0].startswith(finding)


def test_the_check_reads_the_private_terms_of_each_checkout(tmp_path: Path) -> None:
    """The terms of the folder above `--root` and of the contributor repo (ADR-2DJ8, item 7)."""
    checkout, contributor = tmp_path / "checkout", tmp_path / "contributor"
    source = payload(contributor, {"proposal.md": "zzmadeupterm, zzotherterm, /ho" + "me/someone/repo\n"})
    checkout.mkdir()
    (checkout / ".private-terms").write_text("zzmadeupterm\n", encoding="utf-8")
    (contributor / ".private-terms").write_text("zzotherterm\n", encoding="utf-8")
    findings = ib.dry_pack(source, proposal_fields(), checkout / "intakes", cwd=contributor)
    assert [f.startswith("private data: ") for f in findings] == [True] * 3, findings


def test_changed_sections_names_each_section_that_changed_since_the_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):  # a git hook sets them to this repository
        monkeypatch.delenv(name, raising=False)

    def git(*arguments: str) -> str:
        identity = ["-c", "user.name=t", "-c", "user.email=info@freemocap.org", "-c", "core.autocrlf=false"]
        command = ["git", "-C", str(tmp_path), *identity, *arguments]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603

    ids = {"model-sidecars/pre/resize.md": "pre.resize", "model-sidecars/post/object/nms.md": "post.object.nms",
           "model-sidecars/common/same.md": "common.same", "tracker-pipelines/nodes/gate.md": "node.gate",
           "model-sidecars/README.md": "readme", "tracker-pipelines/README.md": "readme"}
    for rel, section in ids.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(f"---\nid: {section}\n---\n", encoding="utf-8")
    git("init", "--quiet")
    git("add", ".")
    git("commit", "--quiet", "--no-verify", "-m", "one")
    old = git("rev-parse", "HEAD")
    assert ib.changed_sections(old, tmp_path) == []
    for rel in ids:
        if "same" not in rel:
            (tmp_path / rel).write_text((tmp_path / rel).read_text(encoding="utf-8") + "New.\n", encoding="utf-8")
    git("commit", "--quiet", "--no-verify", "-a", "-m", "two")
    assert ib.changed_sections(old, tmp_path) == ["node.gate", "post.object.nms", "pre.resize"]
    assert ib.changed_sections("0" * 40, tmp_path) is None


def test_the_check_finds_a_file_that_proposal_md_names_and_the_bundle_lacks(tmp_path: Path, root: Path) -> None:
    text = (
        "Code: `reference/post_object_selection_nms.py`.\n"
        "Target: `model-sidecars/reference/x.py`, `vectors/<section ID>.yaml`.\n"
    )
    source = payload(tmp_path, {"proposal.md": text})
    findings = ib.dry_pack(source, proposal_fields(), root, cwd=tmp_path)
    assert findings == ["reference/post_object_selection_nms.py: proposal.md names this file, but the bundle does not have it"]


def test_the_check_reads_the_form_of_each_vector_file(tmp_path: Path, root: Path) -> None:
    rel = "vectors/post.object.selection.nms.yaml"
    good = payload(tmp_path / "g", {"proposal.md": "text\n", rel: nms_vectors(nms_case(0))})
    assert ib.dry_pack(good, proposal_fields(), root, cwd=tmp_path) == []
    shared = nms_case(0)
    shared["input"] = {**shared["input"], "iou_threshold": 0.5}
    bad = payload(tmp_path / "b", {"proposal.md": "text\n", rel: nms_vectors(shared)})
    assert ib.dry_pack(bad, proposal_fields(), root, cwd=tmp_path) == [
        f"{rel}: suppress-overlap-and-threshold: params and input share the keys ['iou_threshold']"
    ]
    large = payload(tmp_path / "l", {"proposal.md": "text\n", rel: "cases: []\n" + "#" * ib.VECTOR_LIMIT})
    assert f"{rel}: a vector file must be 256 KiB or smaller" in ib.dry_pack(large, proposal_fields(), root, cwd=tmp_path)


def test_the_check_runs_the_bundle_reference_and_the_rules_of_part_2_4(tmp_path: Path, root: Path) -> None:
    rel = "vectors/post.object.clamp.yaml"
    vectors = {
        "section": "post.object.clamp",
        "tolerance": 0,
        "unverified": "only the proposal text",
        "cases": [
            {"id": "a", "params": {}, "input": {"x": 1}, "expect": {"y": 1}},
            {"id": "b", "function": "other", "params": {}, "input": {"x": 1}, "expect": {"y": 1}},
            {"id": "c", "checks": ["refused"], "params": {}, "input": {"x": -1},
             "expect": {"error": "V-post.object.clamp-1"}},
            {"id": "d", "checks": ["refused"], "params": {}, "input": {"x": -2},
             "expect": {"error": "V-post.object.clamp-2"}},
        ],
    }
    source = payload(tmp_path, {
        "proposal.md": "### 2.4 Validation rules\n\n- [ ] `V-post.object.clamp-1`: x must be 0 or more.\n",
        "reference/post_object_clamp.py": "def run(params, input):\n    return {'y': input['x']}\n",
        rel: json.dumps(vectors),
    })
    assert ib.dry_pack(source, proposal_fields(sections=["post.object.clamp"]), root, cwd=tmp_path) == [
        f"{rel}: b: no function other in post_object_clamp",
        f"{rel}: d: V-post.object.clamp-2 is not a defined rule ID",
    ]


def test_the_check_checks_the_model_payload_schemas(tmp_path: Path, root: Path) -> None:
    landed = (REPO_ROOT / "model-sidecars" / "vectors" / "post.object.selection.nms.yaml").read_bytes()
    runs = {"exporter": "Ultralytics-Exporter", "commit": SOURCE, "runs": [
        {"section": "post.object.selection.nms", "function": "a.py::f", "vectors_sha256": ib.sha256(landed),
         "cases": {"one": "pass", "two": "not used"}, "result": "maybe"},
        {"section": "post.object.selection.nms", "function": "a.py::f", "vectors_sha256": ib.sha256(landed),
         "cases": {"one": "skipped"}, "result": "pass"}]}
    provenance = {"examples": {"detectors/x.yaml": {"exporter": "E", "kind": "export"}}}
    source = payload(tmp_path, {
        "intake.md": "text\n",
        "vector-runs.yaml": json.dumps(runs),
        "example/provenance.yaml": json.dumps(provenance),
    })
    findings = ib.dry_pack(source, model_fields(), root, cwd=tmp_path)
    assert findings[0] == "vector-runs.yaml runs[1].result must be pass, fail or no vectors"
    assert findings[1] == "vector-runs.yaml runs[2].cases values must be pass, fail or not used"
    assert findings[2].startswith("example/provenance.yaml examples[detectors/x.yaml] must have the keys")
    assert len(findings) == 3


def test_the_check_finds_a_stale_vector_run_and_unreadable_payload_files(tmp_path: Path, root: Path) -> None:
    runs = {"exporter": "E", "commit": SOURCE, "runs": [
        {"section": "post.object.selection.nms", "function": "a.py::f", "vectors_sha256": "b" * 64,
         "cases": [], "result": "pass"}]}
    source = payload(tmp_path, {
        "intake.md": "text\n",
        "vector-runs.yaml": json.dumps(runs),
        "example/provenance.yaml": "examples: [unclosed\n",
        "batch/report.json": "{not json",
    })
    item = {"path": "../../Exporter/m.onnx", "role": "artifact", "size": "n", "batch": "dynamic",
            "precision": "fp32", "published": True}
    model = tmp_path / "Exporter" / "m.onnx"
    model.parent.mkdir(parents=True)
    model.write_bytes(b"x")
    intakes = tmp_path / "freemocap" / "skellytracker" / "intakes"
    findings = ib.dry_pack(source, model_fields(external=[item]), intakes, cwd=tmp_path)
    assert "vector-runs.yaml runs[1].cases must be a mapping" in findings
    assert any("vectors_sha256 is not the hash of the landed vector file" in f for f in findings)
    assert "example/provenance.yaml: not valid YAML/JSON" in findings
    assert "batch/report.json: not valid YAML/JSON" in findings


@pytest.mark.parametrize(
    ("files", "finding"),
    [
        ({"proposal.md": b"a\r\nb\n"}, "proposal.md: a text file must be UTF-8 with no BOM and LF line ends"),
        ({"proposal.md": b"\xef\xbb\xbfa\n"}, "proposal.md: a text file must be UTF-8 with no BOM and LF line ends"),
        ({"proposal.md": b"a\xff\n"}, "proposal.md: a text file must be UTF-8"),
        ({"proposal.md": b"x\n", "m.onnx": b"x"}, "m.onnx: do not copy ONNX files into a bundle; name them in external"),
        ({"proposal.md": b"x\n", "m.pyo": b"x"}, "m.pyo: do not put compiled files in a bundle; run Python with -B"),
        ({"proposal.md": b"x\n", "reference/__pycache__/m.txt": b"x"},
         "reference/__pycache__/m.txt: do not put compiled files in a bundle; run Python with -B"),
        ({"proposal.md": b"From plans/x.md.\n"}, "proposal.md:1: cites a plans/ path"),
        ({"notes.md": b"x\n"}, "proposal.md: a proposal bundle needs this file"),
        ({"proposal.md": b"x\n", "manifest.yaml": b"{}\n"},
         "manifest.yaml: a payload holds no manifest; the fields file is outside the payload folder"),
    ],
)
def test_the_check_reads_the_form_of_each_file(tmp_path: Path, root: Path, files: dict, finding: str) -> None:
    assert ib.dry_pack(payload(tmp_path, files), proposal_fields(), root, cwd=tmp_path) == [finding]


def test_the_check_finds_a_misplaced_module_a_foreign_section_and_an_old_or_unknown_commit(
    tmp_path: Path, root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"proposal.md": "x\n", "reference/pre_normalize.py": "import numpy as np\n", "vectors/pre.normalize.yaml": "cases: []\n"}
    findings = ib.dry_pack(payload(tmp_path, files), proposal_fields(spec_commit="f" * 40), root, cwd=tmp_path)
    assert "reference/pre_normalize.py: not reference/<section_module>.py of a section of the manifest" in findings
    assert "vectors/pre.normalize.yaml: the section pre.normalize is not in the manifest sections" in findings
    assert "spec_commit not found in this checkout; pack again on the current checkout" in findings
    fields = proposal_fields()
    monkeypatch.setattr(ib, "changed_sections", lambda *_: {fields["sections"][0], "pre.normalize"})
    assert ib.dry_pack(payload(tmp_path / "2", {"proposal.md": "x\n"}), fields, root, cwd=tmp_path) == [
        f"the section {fields['sections'][0]} changed since spec_commit; rebase on the current text"
    ]
    with pytest.raises(ib.BundleError, match="is not a folder"):
        ib.dry_pack(tmp_path / "gone", fields, root, cwd=tmp_path)


def test_the_check_reads_the_file_and_the_anchor_of_each_link(tmp_path: Path, root: Path) -> None:
    good = (
        "# Gap\n\nSee [the gap](#gap), [the map](../../README.md#section-map) and [notes](notes.md#notes).\n\n"
        "```markdown\n[Proposed heading](#not-yet)\n```\n"
    )
    bad = "See [new](#no-such-heading), [new](../../common/identity.md#no-such-heading) and [gone](../../no-such-file.md).\n"
    source = payload(tmp_path, {"proposal.md": good, "notes.md": "# Notes\n"})
    assert ib.dry_pack(source, proposal_fields(), root, cwd=tmp_path) == []
    source = payload(tmp_path, {"proposal.md": good + bad})
    assert ib.dry_pack(source, proposal_fields(), root, cwd=tmp_path) == [
        "proposal.md:8: the link #no-such-heading names a heading that does not exist",
        "proposal.md:8: the link ../../common/identity.md#no-such-heading names a heading that does not exist",
        "proposal.md:8: the link ../../no-such-file.md does not resolve from model-sidecars/proposals/box-clamp/",
    ]


def test_external_files_exist_outside_the_checkout_of_the_hand_over_folder(tmp_path: Path) -> None:
    root = tmp_path / "skellytracker" / "intakes"
    for folder in ("Exporter", "skellytracker"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "m.onnx").write_bytes(b"onnx")
    source = payload(tmp_path, {"proposal.md": "text\n"})

    def findings(path: str) -> list[str]:
        item = {"path": path, "role": "artifact", "size": "n", "batch": 3, "precision": "fp32", "published": True}
        return ib.dry_pack(source, proposal_fields(external=[item]), root, cwd=tmp_path)

    assert findings("../Exporter/m.onnx") == []
    assert findings("../Exporter/gone.onnx") == ["external file not found: ../Exporter/gone.onnx"]
    assert findings("../skellytracker/m.onnx") == [
        "external file must be outside the checkout of the hand-over folder: ../skellytracker/m.onnx"
    ]


def test_each_contributor_can_change_a_section_that_another_one_changed(tmp_path: Path, root: Path) -> None:
    """A section has no owner (ADR-S0TT). The tracked record `simcc-score-map` changed this section."""
    section = "post.keypoint.score_map"
    assert section in json.loads((REPO_ROOT / "model-sidecars/proposals/simcc-score-map/manifest.yaml").read_text(encoding="utf-8"))["sections"]
    source = payload(tmp_path, {"proposal.md": "text\n"})
    fields = proposal_fields(name="other", contributor="new-contributor", sections=[section])
    assert ib.dry_pack(source, fields, root, cwd=tmp_path) == []


def test_the_command_writes_nothing_and_requires_dry_run_and_root(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    source = payload(tmp_path, {"proposal.md": "From plans/x.md.\n"})
    (tmp_path / "fields.json").write_text(json.dumps(proposal_fields()), encoding="utf-8")
    before = tree(tmp_path)
    command = ["pack", "--dry-run", "--from", str(source), "--fields", str(tmp_path / "fields.json"),
               "--root", str(tmp_path / "skellytracker" / "intakes")]
    assert ib.main(command) == 1
    output = capsys.readouterr().out
    assert "dry run: nothing written" in output
    assert "proposal.md:1: cites a plans/ path" in output
    assert tree(tmp_path) == before
    for argument, rest in (("--dry-run", [command[0], *command[2:]]), ("--root", command[:-2])):
        with pytest.raises(SystemExit):
            ib.main(rest)
        assert argument in capsys.readouterr().err


def converts_findings(
    tmp_path: Path, published: tuple, sidecar_source: int | None, conversion: bool, sizes: dict | None = None,
    batches: tuple = (1, 2, 3, 6), profile: dict = ib.PROFILE, **fields,
) -> list[str]:
    """The findings of a model bundle (by default `converts`) with the given batches."""
    root = tmp_path / "freemocap" / "skellytracker" / "intakes"
    external = []
    for batch in batches:
        model = tmp_path / "Exporter" / f"m_b{batch}_fp32.onnx"
        model.parent.mkdir(parents=True, exist_ok=True)
        model.write_bytes(b"onnx")
        external.append({
            "path": f"../../Exporter/{model.name}", "role": "artifact", "size": "n", "batch": batch,
            "precision": "fp32", "published": batch in published,
        })
    entry = {
        "exporter": "E", "exporter_path": "x.yaml", "kind": "export", "exporter_layout_path": "x.yaml",
        "tracked": True, "commit": SOURCE,
    }
    batching: dict = {"batch": sidecar_source or 1}
    if sidecar_source:
        batching["batch_conversion"] = profile
    files = {
        "intake.md": "text\n",
        "example/provenance.yaml": json.dumps({"examples": {"detectors/x.yaml": entry}}),
        "example/detectors/x.yaml": json.dumps({"batching": batching} | ({"sizes": sizes} if sizes else {})),
    }
    if conversion:
        files["batch/conversion.yaml"] = json.dumps({"batching": {"batch_conversion": profile}})
    fields = {"batch_conversion": "converts", "batch_forced": None, "batch_forced_reason": None} | fields
    return ib.dry_pack(payload(tmp_path, files), model_fields(external=external, **fields), root, cwd=tmp_path)


SIDECAR_FINDING = (
    "publish rule: example/detectors/x.yaml must have batching.batch_conversion "
    "if and only if the published batch is 3"
)


def test_the_check_passes_a_b3_publish(tmp_path: Path) -> None:
    assert converts_findings(tmp_path, (3,), 3, conversion=True) == []


def test_the_check_checks_the_publish_rule(tmp_path: Path) -> None:
    assert converts_findings(tmp_path, (1, 3), 3, conversion=False) == [
        "publish rule: n fp32 must have exactly one published file, not 2",
        "publish rule: each published file must have one batch form (3, 1 or dynamic), not ['1', '3']",
        SIDECAR_FINDING,
    ]
    assert converts_findings(tmp_path / "b", (3,), None, conversion=False) == [
        SIDECAR_FINDING,
        "publish rule: example/detectors/x.yaml must have batching.batch: 3",
        "publish rule: batch/conversion.yaml must have batching.batch_conversion: {'profile_id': 'static-batch-v1'}",
    ]


def test_the_check_refuses_the_removed_source_batch_size(tmp_path: Path) -> None:
    old = {"profile_id": "static-batch-v1", "source_batch_size": 3}  # the form before ADR-JAA4
    assert converts_findings(tmp_path, (3,), 3, conversion=True, profile=old) == [
        f"publish rule: example/detectors/x.yaml must have batching.batch_conversion: {ib.PROFILE}",
        f"publish rule: batch/conversion.yaml must have batching.batch_conversion: {ib.PROFILE}",
    ]


UNVERIFIABLE = (
    "publish rule: the batch form {} is not allowed with batch_conversion 'to run' and batch_forced None; "
    "export the verification batches 1, 2, 3 and 6, or set batch_forced"
)


@pytest.mark.parametrize(
    ("published", "fields", "batches", "finding"),
    [
        ((1,), {"batch_conversion": "does not convert"}, (1, 2, 3, 6), None),
        ((3,), {"batch_conversion": "does not convert"}, (1, 2, 3, 6),
         "publish rule: the batch form 3 is not allowed with batch_conversion 'does not convert' and batch_forced None"),
        ((1,), {"batch_conversion": "converts"}, (1, 2, 3, 6),
         "publish rule: the batch form 1 is not allowed with batch_conversion 'converts' and batch_forced None"),
        ((1,), {"batch_conversion": "converts", "batch_forced": 1, "batch_forced_reason": "user choice"}, (1, 2, 3, 6),
         None),
        ((1,), {"batch_conversion": "not applicable", "batch_forced": 1, "batch_forced_reason": "user choice"}, (1,),
         None),
        (("dynamic",), {"batch_conversion": "not applicable", "no_static_reason": "the upstream export fixes a dynamic batch"}, ("dynamic",),
         "n fp32: the dynamic check has no batch/report.json; do not publish the dynamic export; "
         "publish another batch form or fix the export"),
        ((3,), {"batch_conversion": "to run", "batch_conversion_reason": "missing-verification-batch"}, (3,),
         (UNVERIFIABLE.format(3),
          "publish rule: a b3 publish needs the verification batches: ['n/fp32/b1', 'n/fp32/b2', 'n/fp32/b6']")),
        ((1,), {"batch_conversion": "to run", "batch_conversion_reason": "missing-verification-batch"}, (1,),
         UNVERIFIABLE.format(1)),
        ((1,), {"batch_conversion": "to run", "batch_conversion_reason": "no-signal"}, (1, 2, 3, 6), None),
        ((), {"batch_conversion": "converts"}, (1, 2, 3, 6),
         "publish rule: n fp32 must have exactly one published file, not 0"),
        ((), {"batch_conversion": "converts", "verdict": "pending"}, (1, 2, 3, 6), None),
    ],
)
def test_the_check_checks_the_publish_rule_for_every_verdict(
    tmp_path: Path, published: tuple, fields: dict, batches: tuple, finding: str | tuple | None
) -> None:
    source = 3 if published == (3,) else None
    findings = converts_findings(tmp_path, published, source, conversion=False, batches=batches, **fields)
    assert findings == (list(finding) if isinstance(finding, tuple) else [finding] if finding else []), findings


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"batch_forced": None, "batch_forced_reason": None}, "batch_conversion 'not applicable' needs batch_forced"),
        ({"batch_forced": None, "batch_forced_reason": None, "external": [{"batch": 1}]},
         "batch_conversion 'not applicable' needs batch_forced"),
        ({"batch_forced": 2}, "batch_forced must be null, 1 or 'dynamic'"),
        ({"batch_forced": True}, "batch_forced must be null, 1 or 'dynamic'"),
        ({"batch_forced_reason": ""}, "batch_forced_reason must give the reason"),
        ({"batch_forced": None}, "batch_forced_reason must be null unless batch_forced is set"),
        ({"batch_conversion": "to run", "batch_conversion_reason": "missing-verification-batch"},
         "batch_conversion_reason 'missing-verification-batch' is not possible with batch_forced"),
        ({"batch_forced": None, "batch_forced_reason": None, "external": [{"batch": "dynamic"}], "no_static_reason": "the upstream export fixes a dynamic batch",
          "batch_conversion": "to run", "batch_conversion_reason": "missing-verification-batch"},
         "or with only dynamic external files and no_static_reason"),
        ({"batch_forced": None, "batch_forced_reason": None, "external": [{"batch": "dynamic"}]},
         "only dynamic external files need no_static_reason"),
        ({"no_static_reason": "the upstream export fixes a dynamic batch"}, "no_static_reason must be null unless each external file is dynamic"),
        ({"batch_forced": None, "batch_forced_reason": None, "external": [{"batch": 1}], "no_static_reason": "x"},
         "no_static_reason must be null unless each external file is dynamic"),
        ({"external": [{"batch": "dynamic"}], "no_static_reason": "x"},
         "no_static_reason must be null unless each external file is dynamic and batch_forced is null"),
        ({"batch_forced": None, "batch_forced_reason": None, "external": [{"batch": "dynamic"}],
          "no_static_reason": " "}, "no_static_reason must be null or give the reason"),
    ],
)
def test_the_fields_file_gives_the_forced_batch_form(tmp_path: Path, root: Path, change: dict, message: str) -> None:
    with pytest.raises(ib.BundleError, match=re.escape(message)):
        ib.dry_pack(payload(tmp_path, {"intake.md": "text\n"}), model_fields(**change), root, cwd=tmp_path)


def test_the_check_finds_a_precision_that_the_sidecar_does_not_give(tmp_path: Path) -> None:
    assert converts_findings(tmp_path, (3,), 3, conversion=True, sizes={"nano": {"onnx": {
        "precision_artifacts": {"fp16": {"filename": "m_b3_fp32.onnx"}}}}}) == [
        "precision mismatch: m_b3_fp32.onnx is batch 3 fp32 in the manifest but not in example/detectors/x.yaml"
    ]


@pytest.mark.parametrize(
    ("report", "state"),
    [
        (None, "has no batch/report.json"),
        ({"dynamic_check": [{"size": "n", "precision": "fp32", "result": "to run", "reason": "no-signal"}]},
         "is to run (no-signal)"),
    ],
)
def test_the_check_needs_a_passed_dynamic_check_for_a_published_dynamic_file(
    tmp_path: Path, report: dict | None, state: str
) -> None:
    root = tmp_path / "freemocap" / "skellytracker" / "intakes"
    model = tmp_path / "Exporter" / "m_fp32.onnx"
    model.parent.mkdir(parents=True)
    model.write_bytes(b"onnx")
    item = {"path": "../../Exporter/m_fp32.onnx", "role": "artifact", "size": "n", "batch": "dynamic",
            "precision": "fp32", "published": True}
    files = {"intake.md": "text\n"} | ({"batch/report.json": json.dumps(report)} if report else {})
    assert ib.dry_pack(payload(tmp_path, files), model_fields(external=[item]), root, cwd=tmp_path) == [
        f"n fp32: the dynamic check {state}; do not publish the dynamic export; publish another batch form or fix the export"
    ]


def test_the_check_finds_a_published_dynamic_export_that_failed_the_dynamic_check(tmp_path: Path) -> None:
    root = tmp_path / "freemocap" / "skellytracker" / "intakes"
    model = tmp_path / "Exporter" / "m_fp32.onnx"
    model.parent.mkdir(parents=True)
    model.write_bytes(b"onnx")
    item = {
        "path": "../../Exporter/m_fp32.onnx", "role": "artifact", "size": "n", "batch": "dynamic",
        "precision": "fp32", "published": True,
    }
    report = {"dynamic_check": [{"size": "n", "precision": "fp32", "result": "fail"}]}
    source = payload(tmp_path, {"intake.md": "text\n", "batch/report.json": json.dumps(report)})
    assert ib.dry_pack(source, model_fields(external=[item]), root, cwd=tmp_path) == [
        "n fp32: the dynamic check is fail; do not publish the dynamic export; publish another batch form or fix the export"
    ]


@pytest.mark.parametrize(
    ("template", "name", "fields"),
    [("model-intake.md", "intake.md", model_fields), ("change-proposal.md", "proposal.md", proposal_fields)],
)
def test_an_unchanged_template_has_no_plans_path_and_no_broken_link(
    tmp_path: Path, root: Path, template: str, name: str, fields
) -> None:  # noqa: ANN001
    text = (REPO_ROOT / "model-sidecars" / "templates" / template).read_bytes()
    findings = ib.dry_pack(payload(tmp_path, {name: text}), fields(), root, cwd=tmp_path)
    assert [f for f in findings if "plans/" in f or "does not resolve" in f] == []


def test_the_unchanged_node_proposal_template_has_no_broken_link(tmp_path: Path) -> None:
    # A node proposal resolves its links from tracker-pipelines/proposals/<slug>/ (ADR-Y753 item 1).
    text = (REPO_ROOT / "tracker-pipelines" / "templates" / "node-proposal.md").read_bytes()
    (tmp_path / "proposal.md").write_bytes(text)
    assert ib.link_findings(tmp_path, ["proposal.md"], proposal_fields(sections=["node.gate"])) == []


@pytest.fixture
def marker(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "marker"
    monkeypatch.setenv("AD33_MARKER", str(path))
    return path


def test_the_malicious_module_writes_its_marker_when_it_runs(tmp_path: Path, marker: Path) -> None:
    """The proof that the tests below use a module that would leave a trace."""
    exec(compile(MALICIOUS, "malicious", "exec"), {})  # noqa: S102  # test code of this repo
    assert marker.read_text(encoding="utf-8") == "ran"


def test_the_check_reads_a_malicious_reference_module_and_never_runs_it(tmp_path: Path, root: Path, marker: Path) -> None:
    rel = "vectors/post.object.clamp.yaml"
    vectors = {"section": "post.object.clamp", "tolerance": 0, "unverified": "a test",
               "cases": [{"id": "a", "params": {}, "input": {"x": 1}, "expect": {"y": 1}}]}
    source = payload(tmp_path, {
        "proposal.md": "text\n", "reference/post_object_clamp.py": MALICIOUS, rel: json.dumps(vectors),
    })
    findings = ib.dry_pack(source, proposal_fields(sections=["post.object.clamp"]), root, cwd=tmp_path)
    module = "reference/post_object_clamp.py"
    at_import = "use only a docstring, imports, constants and definitions"
    assert findings == [
        f"{module}: line 2: the module runs code at import (Expr); {at_import}",
        f"{module}: line 3: the module runs code at import (With); {at_import}",
        f"{module}: line 1: imports os: not NumPy, OpenCV, a listed standard-library module or a section module",
        f"{module}: line 3: uses open",
        f"{module}: line 4: uses the attribute write",
        f"{module}: line 2: uses the attribute environ",
        f"{module}: line 3: uses the attribute environ",
    ]
    assert not marker.exists()


def test_a_section_name_that_is_a_path_never_loads_a_file(tmp_path: Path, marker: Path) -> None:
    import make_vectors as mv

    (tmp_path / "evil.py").write_text(MALICIOUS, encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        mv.load_reference(tmp_path.as_posix() + "/evil", mv.REFERENCE_DIR)
    assert not marker.exists()


@pytest.mark.parametrize(
    "entry", ["tools/make_vectors.py::main", "skellytracker/../tools/make_vectors.py::main", "skellytracker/x-y.py::f"]
)
def test_the_vector_form_refuses_an_entry_that_is_not_a_package_function(entry: str) -> None:
    """The form check imports nothing."""
    from vector_form import entry_problems

    assert entry_problems(entry) == [f"{entry}: not a skellytracker/<path>.py::<function> entry"]
    assert entry_problems("skellytracker/core/model_spec/rules.py::check_sidecar") == []


GOOD_PATCH = (
    "diff --git a/skellytracker/core/x.py b/skellytracker/core/x.py\n"
    "--- a/skellytracker/core/x.py\n+++ b/skellytracker/core/x.py\n@@ -1 +1 @@\n-a = 1\n+a = 2\n"
)


def test_a_patch_in_skellytracker_gives_no_finding(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "x\n", ib.PATCH_FILE: GOOD_PATCH})
    assert ib.dry_pack(source, proposal_fields(patch_release="v2.0.0-rc.1"), root, cwd=tmp_path) == []


@pytest.mark.parametrize(
    ("patch", "message"),
    [
        (GOOD_PATCH + "diff --git a/m.bin b/m.bin\nGIT binary patch\nliteral 1\n", "a binary change"),
        (GOOD_PATCH.replace("skellytracker/core/x.py", "pyproject.toml"), "pyproject.toml: a patch changes only skellytracker/"),
        (GOOD_PATCH.replace("core/x.py", "tests/conftest.py"), "tests/conftest.py: a patch changes only skellytracker/"),
        ("not a diff\n", "not a unified diff"),
    ],
)
def test_a_patch_outside_its_scope_is_a_finding(tmp_path: Path, root: Path, patch: str, message: str) -> None:
    source = payload(tmp_path, {"proposal.md": "x\n", ib.PATCH_FILE: patch})
    findings = ib.dry_pack(source, proposal_fields(patch_release="v2.0.0-rc.1"), root, cwd=tmp_path)
    assert any(message in f for f in findings), findings


def test_the_patch_scope_is_a_parameter_of_the_host() -> None:
    """`verify` takes the folder that a patch can change; `skellytracker/tests/repo_tools/intake_gate.py` gives `skellytracker/`."""
    assert ib.patch_problems(GOOD_PATCH, "skellytracker/") == []
    assert ib.patch_problems(GOOD_PATCH, "pkg/") == [
        f"{ib.PATCH_FILE}: skellytracker/core/x.py: a patch changes only pkg/ and no conftest.py; this stops the review"
    ]


@pytest.mark.parametrize(
    ("files", "fields", "message"),
    [
        ({"proposal.md": "x\n", ib.PATCH_FILE: GOOD_PATCH}, proposal_fields(), "set patch_release"),
        ({"proposal.md": "x\n"}, proposal_fields(patch_release="v2.0.0-rc.1"), "patch_release needs the file"),
        ({"intake.md": "x\n", ib.PATCH_FILE: GOOD_PATCH}, model_fields(), "only a proposal that is not a contribution"),
    ],
)
def test_a_patch_and_its_release_come_together(tmp_path: Path, root: Path, files: dict, fields: dict, message: str) -> None:
    findings = ib.dry_pack(payload(tmp_path, files), fields, root, cwd=tmp_path)
    assert len(findings) == 1
    assert message in findings[0]


def test_patch_release_is_optional_and_a_model_has_no_patch_release() -> None:
    assert not [p for p in ib.manifest_problems(proposal_fields(), computed=False) if "patch_release" in p]
    assert "unknown key patch_release" in ib.manifest_problems(model_fields(patch_release="v2.0.0"), computed=False)
    assert "patch_release must be null or the release tag of the patch" in ib.manifest_problems(
        proposal_fields(patch_release="v 2"), computed=False
    )


def test_a_pipeline_bundle_passes_with_the_hash_of_a_landed_sidecar(tmp_path: Path, root: Path) -> None:
    source = pipeline_payload(tmp_path, pipeline_file(ib.sha256(YOLOX_SIDECAR.read_bytes())))
    findings = ib.dry_pack(source, pipeline_fields(), root, cwd=tmp_path)
    assert findings == []


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (pipeline_file(), "a shipped pipeline file needs sidecar_sha256"),
        (pipeline_file("a" * 64), "is not the sidecar hash"),
        (pipeline_file(key="no-such-model@openmmlab-exporter"), "no landed sidecar and no depends_on model bundle"),
        (pipeline_file(name="skellytracker"), "source.name must be the contributor openmmlab-exporter"),
        (pipeline_file().replace("size: m", "size: m\n      size: t"), "duplicate key"),
        (pipeline_file().replace("outputs:", "unknown_key: 1\noutputs:"), "the pipeline spec refuses it"),
    ],
)
def test_the_check_checks_the_pipeline_file(tmp_path: Path, root: Path, text: str, message: str) -> None:
    source = pipeline_payload(tmp_path, text)
    findings = ib.dry_pack(source, pipeline_fields(), root, cwd=tmp_path)
    assert any(message in f for f in findings), findings


def test_a_pipeline_bundle_needs_its_files_and_node_sections(tmp_path: Path, root: Path) -> None:
    assert "sections of a pipeline must be the node sections node.<type> that it uses" in ib.manifest_problems(
        pipeline_fields(sections=["post.object.selection.nms"]), computed=False
    )
    findings = ib.dry_pack(payload(tmp_path, {"pipeline.md": "x\n"}), pipeline_fields(), root, cwd=tmp_path)
    assert "yolox-boxes.pipeline.yaml: a pipeline bundle needs this file" in findings


def test_a_node_proposal_belongs_to_the_pipeline_spec() -> None:
    node = proposal_fields(name="new-node", sections=["node.gate", "node.merge"])
    assert ib.spec_folder(node) == "tracker-pipelines"
    assert ib.spec_folder(proposal_fields()) == "model-sidecars"
    assert {"node_gate", "node_onnx_model", "pre_normalize"} <= reference_check.section_modules()
    assert reference_check.SECTION_MODULE.match("node_gate")
    assert "sections must be all node.<type> sections (pipeline spec) or none (sidecar spec)" in ib.manifest_problems(
        proposal_fields(sections=["node.gate", "pre.normalize"]), computed=False
    )


def test_a_node_proposal_link_resolves_from_the_pipeline_record_path(tmp_path: Path, root: Path) -> None:
    source = payload(tmp_path, {"proposal.md": "See [the gate](../../nodes/gate.md#behaviour).\n"})
    assert ib.dry_pack(source, proposal_fields(sections=["node.gate"]), root, cwd=tmp_path) == []
    assert "does not resolve from model-sidecars/proposals/box-clamp/" in ib.dry_pack(source, proposal_fields(), root, cwd=tmp_path)[0]
