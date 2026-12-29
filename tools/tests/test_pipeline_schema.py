"""The pipeline schema and the node tables agree with the reference model (ADR-3SF2 item 3).

`tools/make_pipeline_schema.py` writes `tracker-pipelines/pipeline.schema.json` and the tables of
`tracker-pipelines/nodes/<type>.md` from `tracker-pipelines/reference/pipeline_config.py`. These tests
check two things:

- the tool on small fixtures in `tmp_path`: it writes the files, `--check` then passes, a stale
  table fails, and a node file without markers fails;
- this repository: the committed schema and tables are current. Each param has a `description`,
  `set_during_run` (a bool) and `source` (a string). The front matter `id` of `nodes/<type>.md` is
  `node.<type>`. Each port type is a known port
  type. Each `tracker-pipelines/examples/*.pipeline.yaml` passes `PipelineConfig.model_validate`.
  The structural checks refuse a small config for each newer rule (point-name prefixes, list
  inputs, `any` types, outputs and taps with no `@prev` or frame port, an output key that is not
  `wholebody`, `holistic`, `hands` or `boxes`, an output port of the wrong type, and an output `boxes` that
  can hold a rotated box).

The repository tests skip when the reference model does not exist. The example test also skips
when there are no examples.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pytest
import yaml

import make_pipeline_schema as mps
import sidecar_sections as ss

PORT_TYPES = {"image", "boxes", "keypoints", "flag"}

FIXTURE_MODEL = '''
from typing import ClassVar, Literal

from pydantic import BaseModel, Field


class GateParams(BaseModel):
    threshold: float = Field(
        0.5, ge=0, le=1, description="The limit | bound.",
        json_schema_extra={"set_during_run": True, "source": "a test"},
    )
    mode: Literal["a", "b"] = Field(
        description="The mode.", json_schema_extra={"set_during_run": False, "source": "a test"}
    )


class GateNode(BaseModel):
    type: Literal["gate"]
    params: GateParams
    input_ports: ClassVar = {"value": ("boxes", "keypoints")}
    output_ports: ClassVar = {"value": ("boxes", "keypoints")}


class PipelineConfig(BaseModel):
    schema_version: str


NODE_TYPES = (GateNode,)
'''

NODE_FILE = (
    "---\nid: node.gate\n---\n# Gate\n\n<!-- node-table:params -->\n<!-- /node-table:params -->\n\n"
    "Prose stays.\n\n<!-- node-table:ports -->\nold\n<!-- /node-table:ports -->\n"
)


@pytest.fixture
def spec(tmp_path: Path) -> tuple[Path, Path]:
    """A fixture reference model and a pipeline folder with one node file."""
    model = tmp_path / "reference" / "pipeline_config.py"
    model.parent.mkdir()
    model.write_text(FIXTURE_MODEL, encoding="utf-8")
    base = tmp_path / "pipeline"
    (base / "nodes").mkdir(parents=True)
    (base / "nodes" / "gate.md").write_text(NODE_FILE, encoding="utf-8")
    return model, base


def test_the_tool_writes_the_files_and_then_the_check_passes(spec: tuple[Path, Path]) -> None:
    model, base = spec
    assert mps.run(model, base) == 0
    schema = json.loads((base / "pipeline.schema.json").read_text(encoding="utf-8"))
    assert schema["properties"]["schema_version"]["type"] == "string"
    assert b"\r\n" not in (base / "pipeline.schema.json").read_bytes()
    node = (base / "nodes" / "gate.md").read_text(encoding="utf-8")
    assert node.startswith("---\nid: node.gate\n---\n# Gate\n") and "Prose stays." in node
    assert (
        "| `threshold` | `float` | >= 0, <= 1 | `0.5` | yes | The limit \\| bound. | a test |" in node
    )
    assert "| `mode` | `Literal['a', 'b']` |  | required | no | The mode. | a test |" in node
    assert "| `value` | input | `boxes`, `keypoints` |\n| `value` | output | `boxes`, `keypoints` |\n" in node
    assert "\nold\n" not in node
    assert mps.run(model, base, check=True) == 0


def test_a_stale_table_fails_the_check_and_the_check_writes_nothing(
    spec: tuple[Path, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    model, base = spec
    mps.run(model, base)
    node = base / "nodes" / "gate.md"
    stale = node.read_text(encoding="utf-8").replace("`0.5`", "`0.4`")
    node.write_text(stale, encoding="utf-8")
    capsys.readouterr()
    assert mps.run(model, base, check=True) == 1
    assert capsys.readouterr().out == "differs: nodes/gate.md\n"
    assert node.read_text(encoding="utf-8") == stale


@pytest.mark.parametrize(
    "broken",
    [NODE_FILE.replace("<!-- /node-table:ports -->", ""), NODE_FILE + NODE_FILE, None],
    ids=["missing-marker", "two-pairs", "no-node-file"],
)
def test_a_node_file_without_one_marker_pair_fails_and_nothing_is_written(
    spec: tuple[Path, Path], capsys: pytest.CaptureFixture[str], broken: str | None
) -> None:
    model, base = spec
    node = base / "nodes" / "gate.md"
    if broken is None:
        node.unlink()
    else:
        node.write_text(broken, encoding="utf-8")
    assert mps.run(model, base) == 1
    assert capsys.readouterr().out.startswith("nodes/gate.md: ")
    assert not (base / "pipeline.schema.json").exists()


def test_no_reference_model_is_not_an_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert mps.run(tmp_path / "pipeline_config.py", tmp_path, check=True) == 0
    assert len(capsys.readouterr().out.splitlines()) == 1


# ---------------------------------------------------------------------------
# This repository
# ---------------------------------------------------------------------------

needs_model = pytest.mark.skipif(
    not mps.MODEL.is_file(), reason="tracker-pipelines/reference/pipeline_config.py does not exist yet"
)


@needs_model
def test_the_committed_schema_and_tables_are_current() -> None:
    assert mps.run(check=True) == 0, "run: uv run python tools/make_pipeline_schema.py"


@needs_model
def test_each_param_has_a_description_live_and_source() -> None:
    for node in mps.load_model().NODE_TYPES:
        for name, field in node.model_fields["params"].annotation.model_fields.items():
            extra = field.json_schema_extra
            where = f"{mps.type_name(node)}.{name}"
            assert field.description, f"{where}: no description"
            assert isinstance(extra, dict), f"{where}: no json_schema_extra"
            assert isinstance(extra.get("set_during_run"), bool), f"{where}: set_during_run must be a bool"
            assert isinstance(extra.get("source"), str) and extra["source"], f"{where}: no source"


@needs_model
def test_each_node_class_has_a_section_file_and_known_port_types() -> None:
    for node in mps.load_model().NODE_TYPES:
        name = mps.type_name(node)
        path = mps.PIPELINE_DIR / "nodes" / f"{name}.md"
        assert path.is_file(), f"no node file {path.name}"
        front, _ = ss.parse_front_matter(path.read_text(encoding="utf-8"), path.name)
        assert front.get("id") == f"node.{name}", f"{path.name}: the id must be node.{name}"
        assert {kind for kinds in (*node.input_ports.values(), *node.output_ports.values()) for kind in kinds} <= PORT_TYPES, name


EXAMPLES = sorted((mps.PIPELINE_DIR / "examples").glob("*.pipeline.yaml"))


@needs_model
@pytest.mark.skipif(not EXAMPLES, reason="no pipeline examples yet")
@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_each_example_and_its_resolved_form_pass_the_model(path: Path) -> None:
    """The resolved form loads, and gives the same resolved form (pipeline.file, Behaviour item 8)."""
    model = mps.load_model().PipelineConfig
    resolved = model.model_validate(yaml.safe_load(path.read_text(encoding="utf-8"))).model_dump(mode="json")
    assert model.model_validate(resolved).model_dump(mode="json") == resolved


def _config(nodes: list[dict], outputs: dict | None = None, taps: list[dict] | None = None) -> dict:
    """A small pipeline config with a person detector `person` and a body model `body`."""
    base = [
        {"id": "person", "type": "onnx_model", "inputs": {"image": "frame.image"}, "params": {"key": "p@x", "size": "m"}},
        {"id": "body", "type": "onnx_model", "inputs": {"image": "frame.image", "boxes": "person.boxes"},
         "params": {"key": "b@x", "size": "m"}},
    ]
    return {
        "schema_version": "2.0.0", "pipeline_id": "t", "source": {"name": "skellytracker", "version": "2.0.0"},
        "nodes": base + nodes, "outputs": outputs or {"wholebody": "body.keypoints"},
        "instrumentation": {"taps": taps or []},
    }


TRIGGER = {"id": "need", "type": "redetect_trigger", "params": {"max_frames_without_redetect": 30}}
BOX = {"id": "box", "type": "boxes_from_points", "inputs": {"keypoints": "body.keypoints"}}
TURNED = {**BOX, "params": {"size_rule": "alignment", "alignment_start": "body/a", "alignment_end": "body/b", "target_rotation_deg": 90}}


@needs_model
@pytest.mark.parametrize(
    ("config", "rule"),
    [
        (_config([{**BOX, "params": {"points": ["left_wrist"]}}]), "V-pipeline.graph-8"),
        (_config([{**BOX, "params": {"points": ["hand.wrist"]}}]), "V-pipeline.graph-8"),
        (_config([{**BOX, "params": {"points": ["body/a"], "derived_points": {"m": {"body/a": 0.5, "body/b": 0.4}}}}]),
         "V-node.boxes_from_points-5"),
        (_config([{"id": "pick", "type": "first_of", "inputs": ["person.boxes", "body.keypoints"]}]), "V-node.first_of-1"),
        (_config([{"id": "pick", "type": "first_of", "inputs": ["body.keypoints"]},
                  {"id": "crop", "type": "smooth_boxes", "inputs": {"boxes": "pick.value"}}]), "V-pipeline.graph-3"),
        (_config([{"id": "pass", "type": "gate", "inputs": {"value": "body.keypoints@prev", "condition": "person.boxes"},
                   "params": {"mode": "is_present"}}]), "V-pipeline.graph-9"),
        (_config([{"id": "pick", "type": "first_of", "inputs": ["body.keypoints@prev"]}]), "V-pipeline.graph-9"),
        (_config([{"id": "pick", "type": "first_of", "inputs": ["person.boxes", "body.keypoints@prev"]}]), "V-node.first_of-1"),
        (_config([{"id": "pass", "type": "gate", "inputs": {"value": "frame.image", "condition": "person.boxes"}, "params": {"mode": "is_present"}}]),
         "V-pipeline.graph-3: pass.value takes boxes or keypoints, but 'frame.image' gives image"),
        (_config([{"id": "pick", "type": "first_of", "inputs": ["person.boxes", "frame.image"]}]), "V-pipeline.graph-3: pick.\\*"),
        (_config([TRIGGER,
                  {"id": "pass", "type": "gate", "inputs": {"value": "person.boxes", "condition": "need.redetect@prev"},
                   "params": {"mode": "is_true"}}]), "V-pipeline.graph-12: pass.condition"),
        (_config([{"id": "other", "type": "onnx_model", "inputs": {"image": "frame.image", "run_if": "person.boxes"},
                   "params": {"key": "p@x", "size": "m"}}]), "V-node.onnx_model-6"),
        (_config([TRIGGER,
                  {"id": "whole", "type": "mediapipe_tasks", "inputs": {"image": "frame.image", "run_if": "need.redetect"},
                   "params": {"variant": "holistic"}}]), "V-node.mediapipe_tasks-3"),
        (_config([{"id": "hands", "type": "mediapipe_tasks", "inputs": {"image": "frame.image", "run_if": "body.keypoints"},
                   "params": {"variant": "hand"}}]), "V-node.mediapipe_tasks-3"),
        (_config([{**TRIGGER, "inputs": {"image": "frame.image"}}]), "V-pipeline.graph-5"),
        (_config([{"id": "other", "type": "onnx_model", "inputs": {"image": "person.boxes"}, "params": {"key": "p@x", "size": "m"}}]),
         "V-pipeline.graph-3: other.image takes image, but 'person.boxes' gives boxes"),
        (_config([], outputs={"wholebody": "body.keypoints@prev"}), "V-pipeline.outputs-1"),
        (_config([], outputs={"wholebody": "frame.image"}), "V-pipeline.outputs-1"),
        (_config([], outputs={"node_ran": "body.keypoints"}), "V-pipeline.outputs-1: the output key 'node_ran'"),
        (_config([], outputs={"boxes": "body.keypoints"}), "V-pipeline.outputs-4: the output boxes must name a boxes port"),
        (_config([TRIGGER], outputs={"holistic": "need.redetect"}), "V-pipeline.outputs-4"),
        (_config([TURNED], outputs={"boxes": "box.boxes"}), "V-pipeline.outputs-5: .* box"),
        (_config([TURNED, {"id": "pass", "type": "gate", "inputs": {"value": "box.boxes", "condition": "person.boxes"},
                           "params": {"mode": "is_present"}}], outputs={"boxes": "pass.value"}), "V-pipeline.outputs-5: .* box"),
        (_config([], taps=[{"action": "record", "port": "frame.image", "name": "img"}]), "V-pipeline.taps-1"),
        (_config([{"id": "m", "type": "assign_keypoints", "inputs": {"target": "body.keypoints", "source": "body.keypoints"},
                   "params": {"slots": {"hand": "body/wrist"}, "source_anchor": "body/wrist", "max_distance": 0.15,
                              "map": {"body/wrist": "face/tip"}}}]), "V-node.assign_keypoints-2"),
        (_config([{"id": "m", "type": "assign_keypoints", "inputs": {"target": "body.keypoints", "source": "body.keypoints"},
                   "params": {"slots": {"hand": "body/wrist"}, "source_anchor": "body/wrist"}}]), "max_distance"),
        (_config([{"id": "m", "type": "merge", "inputs": {"body": "body.keypoints"},
                   "params": {"format": "wholebody", "map": {"body/wrist": "hand/root"}}}]), "V-node.merge-9"),
        (_config([{"id": "m", "type": "merge", "inputs": {"left_hand": "body.keypoints"}, "params": {"format": "wholebody"}}]),
         "V-pipeline.graph-6: m: missing input 'body'"),
        (_config([{"id": "m", "type": "merge", "inputs": {"body": "body.keypoints"}}]), "format"),
        (_config([{"id": "m", "type": "concat", "inputs": ["body.keypoints"]}]), "concat"),
        (_config([{"id": "hands", "type": "mediapipe_tasks", "inputs": {"image": "frame.image"},
                   "params": {"variant": "hand", "size": "heavy"}}]), "V-node.mediapipe_tasks-2"),
        (_config([{**BOX, "params": {"min_previous_ratio": 0.995}}]), "V-node.boxes_from_points-6"),
        (_config([{**BOX, "inputs": {"keypoints": "body.keypoints", "previous_boxes": "person.boxes"},
                   "params": {"min_reference_ratio": 0.5}}]), "V-node.boxes_from_points-6"),
        (_config([{"id": "need", "type": "redetect_trigger",
                   "params": {"max_frames_without_redetect": 30, "fitness_checks": [{"check": "box_missing", "threshold": 0.5}]}}]), "box_missing.threshold\n  Extra inputs"),
        (_config([{"id": "need", "type": "redetect_trigger",
                   "params": {"max_frames_without_redetect": 30, "fitness_checks": [{"check": "min_keypoint_score", "threshold": None}]}}]),
         "min_keypoint_score.threshold\n  Input should be a valid number"),
        (_config([{"id": "carry", "type": "hold_boxes", "inputs": {"previous": "carry.boxes@prev", "current": "person.boxes"},
                   "params": {"keypoint_margin": math.nan}}]), "keypoint_margin\n  Input should be a finite number"),
        (_config([{**BOX, "params": {"points": ["body/a"], "derived_points": {"m": {"body/a": math.inf}}}}]), "finite number"),
        (_config([{"id": "need", "type": "redetect_trigger",
                   "params": {"max_frames_without_redetect": 30, "fitness_checks": [{"check": "box_missing"}]}}]), "V-node.redetect_trigger-2"),
        (_config([{"id": "crop", "type": "smooth_boxes", "inputs": {"boxes": "person.boxes"},
                   "params": {"filter": {"method": "ema"}}}]), "one_euro"),
        (_config([{"id": "crop", "type": "smooth_boxes", "inputs": {"boxes": "person.boxes"},
                   "params": {"min_cutoff": 3.0}}]), "Extra inputs"),
        (_config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints"},
                   "params": {"filter": {"method": "kalman", "beta": 0.1}}}]), "filter.kalman.beta"),
        (_config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints"},
                   "params": {"filter": {"beta": 0.1}}}]), "discriminator 'method'"),
        (_config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints"},
                   "params": {"filter": {"method": "kalman", "speed_unit": "box"}}}]), "filter.kalman.speed_unit"),
        (_config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints"},
                   "params": {"filter": {"method": "one_euro", "speed_unit": "box"}}}]), "V-node.smooth_keypoints-4"),
        (_config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints", "boxes": "person.boxes"}}]),
         "V-node.smooth_keypoints-4"),
        (_config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints", "boxes": "person.boxes"},
                   "params": {"filter": {"method": "kalman"}}}]), "V-node.smooth_keypoints-4"),
        (_config([{"id": "other", "type": "onnx_model", "inputs": {"image": "frame.image"}, "params": {"key": "o@x", "size": "m"}},
                  {"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints", "boxes": "other.boxes"},
                   "params": {"filter": {"method": "one_euro", "speed_unit": "box"}}}]), "V-node.smooth_keypoints-5"),
        (_config([{"id": "need", "type": "redetect_trigger"}]), "params"),
        (_config([{"id": "need", "type": "redetect_trigger", "params": {}}]), "max_frames_without_redetect"),
        (_config([{"id": "pass", "type": "gate", "inputs": {"value": "person.boxes", "condition": "body.keypoints"},
                   "params": {"mode": "score_above", "threshold": 0.1, "points": ["right_wrist"]}}]), "V-pipeline.graph-8"),
        (_config([{"id": "pass", "type": "gate", "inputs": {"value": "person.boxes", "condition": "body.keypoints"},
                   "params": {"mode": "is_present", "points": ["body/right_wrist"]}}]), "V-node.gate-5"),
        (_config([{"id": "seen", "type": "flag_when", "inputs": {"value": "body.keypoints"},
                   "params": {"mode": "is_present", "points": ["body/right_wrist"]}}]), "V-node.flag_when-2"),
        (_config([{"id": "tracked", "type": "associate", "inputs": {"keypoints": "body.keypoints"},
                   "params": {"iou_weight": 0.0, "keypoint_weight": 0.0}}]), "V-node.associate-1"),
        (_config([], outputs={"hands": "person.boxes"}), "V-pipeline.outputs-4: the output hands must name a keypoints port"),
        (_config([{**BOX, "id": "pipeline"}]), "V-pipeline.graph-1"),
        (_config([{**BOX, "id": "frame"}]), "V-pipeline.graph-1"),
        (_config([{**BOX, "id": "body"}]), "V-pipeline.graph-1"),
        (_config([{**BOX, "inputs": {"keypoints": "body"}}]), "V-pipeline.graph-2"),
        (_config([{**BOX, "inputs": {"keypoints": "nobody.keypoints"}}]), "V-pipeline.graph-2"),
        (_config([{**BOX, "inputs": {"keypoints": "body.points"}}]), "V-pipeline.graph-2"),
        (_config([{"id": "other", "type": "onnx_model", "inputs": {"image": "frame.image@prev"}, "params": {"key": "p@x", "size": "m"}}]),
         "V-pipeline.graph-2"),
        (_config([{**BOX, "inputs": {"keypoints": "again.keypoints"}},
                  {"id": "again", "type": "onnx_model", "inputs": {"image": "frame.image", "boxes": "box.boxes"},
                   "params": {"key": "b@x", "size": "m"}}]), "V-pipeline.graph-4"),
        ({**_config([]), "instrumentation": {"timing_spans": ["body.nothing"]}}, "V-pipeline.timing-1"),
    ],
    ids=["no-prefix", "dot-form", "weight-sum", "first-of-types", "any-type-inferred",
         "gate-value-prev", "first-of-only-prev", "first-of-types-prev", "gate-takes-no-image", "first-of-takes-no-image", "prev-of-a-flag",
         "run-if-not-a-flag", "run-if-on-holistic", "run-if-of-a-hand-not-a-flag", "trigger-has-no-image", "image-input-gets-boxes",
         "output-prev", "output-frame", "output-unknown-key", "output-wrong-type", "output-flag", "output-rotated",
         "output-rotated-through-gate", "tap-frame", "assign-map-column", "assign-no-max-distance",
         "merge-map-part", "merge-no-body", "merge-no-format", "no-concat",
         "mediapipe-size-not-body", "floor-no-previous-boxes", "floor-no-reference-boxes",
         "box-missing-field", "check-field-null", "nan-param", "infinite-weight", "box-missing-no-previous-boxes", "unknown-box-method", "flat-filter-param", "param-of-the-other-method", "filter-no-method",
         "speed-unit-of-the-other-method", "speed-unit-box-no-boxes", "boxes-with-speed-unit-px", "boxes-with-kalman", "boxes-of-another-instance-source",
         "trigger-no-params", "trigger-no-maximum", "gate-point-no-prefix", "gate-points-mode", "flag-when-points-mode",
         "associate-no-weight", "hands-wrong-type",
         "reserved-id-pipeline", "reserved-id-frame", "duplicate-id", "ref-no-port", "ref-unknown-node", "ref-unknown-port", "frame-prev",
         "cycle", "unknown-timing-span"],
)
def test_the_reference_model_refuses_the_new_structural_cases(config: dict, rule: str) -> None:
    with pytest.raises(ValueError, match=rule):
        mps.load_model().PipelineConfig.model_validate(config)


@needs_model
def test_the_schema_of_outputs_has_the_four_keys_and_no_other_key() -> None:
    outputs = mps.load_model().PipelineConfig.model_json_schema()["properties"]["outputs"]
    assert set(outputs["properties"]) == {"wholebody", "holistic", "hands", "boxes"}
    assert outputs["additionalProperties"] is False and outputs["minProperties"] == 1


@needs_model
def test_the_reference_model_accepts_the_new_optional_forms() -> None:
    """`points` can be empty, a floor has its input, `box_missing` has `previous_boxes`, and a filter group has its params."""
    nodes = [
        {"id": "need", "type": "redetect_trigger",
         "inputs": {"previous_boxes": "crop.boxes@prev"},
         "params": {"max_frames_without_redetect": 30, "fitness_checks": [{"check": "box_missing"}]}},
        {"id": "again", "type": "onnx_model", "inputs": {"image": "frame.image", "run_if": "need.redetect"}, "params": {"key": "p@x", "size": "m"}},
        {"id": "box", "type": "boxes_from_points",
         "inputs": {"keypoints": "body.keypoints@prev", "previous_boxes": "crop.boxes@prev", "reference_boxes": "person.boxes"},
         "params": {"min_previous_ratio": 0.995, "min_reference_ratio": 0.5, "min_size_px": 80}},
        {"id": "plain", "type": "boxes_from_points", "inputs": {"keypoints": "body.keypoints"}},
        {"id": "crop", "type": "smooth_boxes", "inputs": {"boxes": "box.boxes"},
         "params": {"filter": {"method": "one_euro", "min_cutoff": 4.0}, "reset_after_ms": 400}},
        {"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints"}},
    ]
    config = mps.load_model().PipelineConfig.model_validate(_config(nodes))
    by_id = {node.id: node for node in config.nodes}
    assert by_id["plain"].params.points is None
    assert by_id["crop"].params.filter.model_dump() == {"method": "one_euro", "min_cutoff": 4.0, "beta": 0.02, "d_cutoff": 1.0}
    assert by_id["soft"].params.filter.method == "one_euro"


@needs_model
def test_object_decode_cannot_hold_the_nms_method() -> None:
    """`V-node.onnx_model-3`: a file cannot set `nms.method`, also not to the value of the sidecar. Another field of `nms` loads."""
    model = mps.load_model().PipelineConfig

    def config(nms: dict) -> dict:
        params = {"key": "p@x", "size": "m", "object_decode": {"nms": nms}}
        return _config([{"id": "palm", "type": "onnx_model", "inputs": {"image": "frame.image"}, "params": params}])

    assert model.model_validate(config({"post_nms_top_k": 1})).nodes[-1].params.object_decode == {"nms": {"post_nms_top_k": 1}}
    for method in ("weighted", "hard"):
        with pytest.raises(ValueError, match="V-node.onnx_model-3"):
            model.model_validate(config({"method": method}))


@needs_model
def test_keypoint_decode_holds_only_its_two_fields() -> None:
    """`V-node.onnx_model-7`: the reference model checks the name and the value type. The host checks the role."""
    model = mps.load_model().PipelineConfig

    def config(changes: dict) -> dict:
        params = {"key": "p@x", "size": "m", "keypoint_decode": changes}
        return _config([{"id": "pose", "type": "onnx_model", "inputs": {"image": "frame.image"}, "params": params}])

    assert model.model_validate(config({"clamp_keypoints": False})).nodes[-1].params.keypoint_decode == {"clamp_keypoints": False}
    assert model.model_validate(config({"min_crop_score": 0})).nodes[-1].params.keypoint_decode == {"min_crop_score": 0}
    whole, real = (model.model_validate(config({"min_crop_score": value})).model_dump_json() for value in (0, 0.0))
    assert whole == real  # one resolved form, so one `pipeline_sha256`
    refused = ({"method": "simcc"}, {"clamp_keypoints": "yes"}, {"clamp_keypoints": 1}, {"min_crop_score": True},
               {"min_crop_score": "0.1"}, {"min_crop_score": 1}, {"min_crop_score": math.nan})
    for changes in refused:
        with pytest.raises(ValueError):
            model.model_validate(config(changes))


@needs_model
def test_side_from_class_needs_two_class_names_and_is_absent_when_not_given() -> None:
    """`V-node.onnx_model-8`: the reference model checks the keys and that the names differ (ADR-7HRC)."""
    model = mps.load_model().PipelineConfig

    def config(sides: dict) -> dict:
        params = {"key": "h@x", "size": "m", "side_from_class": sides}
        return _config([{"id": "hand", "type": "onnx_model", "inputs": {"image": "frame.image", "boxes": "person.boxes"}, "params": params}])

    dump = model.model_validate(config({"left": "right", "right": "left"})).model_dump(mode="json")
    assert [node["params"].get("side_from_class") for node in dump["nodes"]] == [None, None, {"left": "right", "right": "left"}]
    assert "side_from_class" not in dump["nodes"][0]["params"]
    for sides in ({"left": "left"}, {"left": "a", "right": "a"}, {"left": "", "right": "b"}, {"left": "a", "right": "b", "both": "c"}):
        with pytest.raises(ValueError):
            model.model_validate(config(sides))


@needs_model
def test_a_flag_when_node_of_an_older_mode_has_no_count_and_keeps_the_pipeline_hash() -> None:
    """The resolved form of a `flag_when` node holds `count` only with the mode `count_below` (ADR-1T1X).

    The reference model of the commit before the param gave the hash below for this config:
    `tracker-pipelines/reference/pipeline_config.py` at 8933612.
    """
    model = mps.load_model().PipelineConfig

    def flag(params: dict) -> dict:
        return _config([{"id": "lost", "type": "flag_when", "inputs": {"value": "body.keypoints@prev"}, "params": params}])

    dump = model.model_validate(flag({"mode": "is_empty"})).model_dump(mode="json")
    assert dump["nodes"][-1]["params"] == {"mode": "is_empty", "threshold": None, "points": None}
    hashed = {key: dump[key] for key in ("schema_version", "nodes", "outputs")}
    canonical = json.dumps(hashed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == "fc8524f3b02cf173fe2d60956117ab67d872c3cbdfd7c77209fe1df044b1fb07"
    counted = model.model_validate(flag({"mode": "count_below", "count": 2})).model_dump(mode="json")
    assert counted["nodes"][-1]["params"]["count"] == 2
    assert model.model_validate(counted) == model.model_validate(flag({"mode": "count_below", "count": 2}))  # a dump loads again


@needs_model
def test_a_smooth_keypoints_node_with_the_default_options_keeps_the_pipeline_hash() -> None:
    """The resolved form of a `smooth_keypoints` node holds `derivative_from`, `speed_unit` and `filter_z` only with a value that is not the default (ADR-Z1QA).

    The reference model of the commit before the params gave the hash below for this config:
    `tracker-pipelines/reference/pipeline_config.py` at e94ca95.
    """
    model = mps.load_model().PipelineConfig

    def soft(params: dict, inputs: dict | None = None) -> dict:
        return _config([{"id": "soft", "type": "smooth_keypoints", "inputs": {"keypoints": "body.keypoints", **(inputs or {})}, "params": params}])

    written = {"filter": {"method": "one_euro", "derivative_from": "estimate", "speed_unit": "px"}, "filter_z": False}
    for params in ({}, written):
        dump = model.model_validate(soft(params)).model_dump(mode="json")
        assert dump["nodes"][-1]["params"] == {
            "filter": {"method": "one_euro", "min_cutoff": 1.0, "beta": 0.0, "d_cutoff": 1.0},
            "max_gap_ms": None, "max_velocity": None, "reset_after_ms": None,
        }
        hashed = {key: dump[key] for key in ("schema_version", "nodes", "outputs")}
        canonical = json.dumps(hashed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        assert hashlib.sha256(canonical).hexdigest() == "85f4fd09c022b10d89238affa312c66d5740dbf99dffe44efbc735b09fa3d060"
    chosen = soft({"filter": {"method": "one_euro", "derivative_from": "input", "speed_unit": "box"}, "filter_z": True}, {"boxes": "person.boxes"})
    dump = model.model_validate(chosen).model_dump(mode="json")
    assert dump["nodes"][-1]["params"]["filter"] == {
        "method": "one_euro", "min_cutoff": 1.0, "beta": 0.0, "d_cutoff": 1.0, "derivative_from": "input", "speed_unit": "box",
    }
    assert dump["nodes"][-1]["params"]["filter_z"] is True
    assert model.model_validate(dump) == model.model_validate(chosen)  # a dump loads again


@needs_model
def test_an_empty_keypoint_decode_is_absent_and_keeps_the_pipeline_hash() -> None:
    """The resolved form of a config with no `keypoint_decode` has the hash that it had before the param (ADR-S1BF).

    The reference model of the commit before the param gave the hash below for `_config([])`:
    `tracker-pipelines/reference/pipeline_config.py` at 3bf40f1.
    """
    dump = mps.load_model().PipelineConfig.model_validate(_config([])).model_dump(mode="json")
    assert all("keypoint_decode" not in node["params"] for node in dump["nodes"])
    hashed = {key: dump[key] for key in ("schema_version", "nodes", "outputs")}
    canonical = json.dumps(hashed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == "8b6aa517d8aa7700d056d41e7e657c064822c88c40abbcd43dd1a3ac0c009695"


@needs_model
def test_a_resolved_form_has_only_the_params_that_apply() -> None:
    """Each fitness check has its own fields, and only the variant `body` has `size`. The resolved form loads again."""
    model = mps.load_model().PipelineConfig
    checks = ["min_keypoint_score", "keypoints_within_bbox_ratio", "bbox_area_collapse", "box_missing"]
    nodes = [
        {**TRIGGER, "inputs": {"previous_boxes": "person.boxes"},
         "params": {"max_frames_without_redetect": 30, "fitness_checks": [{"check": check} for check in checks]}},
        *({"id": variant, "type": "mediapipe_tasks", "inputs": {"image": "frame.image"}, "params": {"variant": variant}}
          for variant in ("hand", "face", "holistic")),
        {"id": "pose", "type": "mediapipe_tasks", "inputs": {"image": "frame.image"}, "params": {"variant": "body"}},
    ]
    resolved = model.model_validate(_config(nodes)).model_dump(mode="json")
    params = {node["id"]: node["params"] for node in resolved["nodes"]}
    assert params["need"]["fitness_checks"] == [
        {"check": "min_keypoint_score", "threshold": 0.3},
        {"check": "keypoints_within_bbox_ratio", "threshold": 0.5},
        {"check": "bbox_area_collapse", "min_area_ratio": 0.25, "expand_ratio": 1.10, "min_score": 0.0},
        {"check": "box_missing"},
    ]
    assert params["pose"]["size"] == "heavy"
    assert not [name for name in ("hand", "face", "holistic") if "size" in params[name]]
    assert model.model_validate(resolved).model_dump(mode="json") == resolved


@needs_model
def test_the_params_table_names_the_params_of_a_group() -> None:
    """A group param has one row for each param of each method, and the shared `method` has one row."""
    model = mps.load_model()
    lines = mps.params_table(model.SmoothKeypointsNode).splitlines()[2:]
    names = [line.split("`")[1] for line in lines]
    assert names == ["filter", "filter.method", "filter.min_cutoff", "filter.beta", "filter.d_cutoff", "filter.derivative_from",
                     "filter.speed_unit", "filter.process_noise_pos", "filter.process_noise_vel", "filter.measurement_noise",
                     "max_gap_ms", "max_velocity", "reset_after_ms", "filter_z"]
    assert "one_euro" in lines[1] and "kalman" in lines[1]


# The tracked loop of ADR-2JKJ, with placeholder model keys: `@prev` at `I` > 1, `count_below` and `union_boxes`.
LOOP = [
    {"id": "next_roi", "type": "boxes_from_points", "inputs": {"keypoints": "hands.keypoints@prev"},
     "params": {"points": ["hands/wrist", "hands/middle_finger_mcp"], "size_rule": "bounds",
                "alignment_start": "hands/wrist", "alignment_end": "hands/middle_finger_mcp", "target_rotation_deg": 90}},
    {"id": "need_palm", "type": "flag_when", "inputs": {"value": "next_roi.boxes"}, "params": {"mode": "count_below", "count": 2}},
    {"id": "palm", "type": "onnx_model", "inputs": {"image": "frame.image", "run_if": "need_palm.flag"},
     "params": {"key": "palm@x", "size": "default", "max_instances": 2}},
    {"id": "roi", "type": "union_boxes", "inputs": ["next_roi.boxes", "palm.boxes"],
     "params": {"keep": "first", "iou_threshold": 0.5, "max_instances": 3, "image_overlap_test": True}},
    {"id": "hands", "type": "onnx_model", "inputs": {"image": "frame.image", "boxes": "roi.boxes"},
     "params": {"key": "hand@x", "size": "default"}},
]


def _loop(**union: object) -> dict:
    nodes = [{**node, **union} if node["id"] == "roi" else node for node in LOOP]
    return _config(nodes, outputs={"hands": "hands.keypoints"})


@needs_model
def test_a_value_of_an_earlier_frame_with_more_than_one_row_has_its_own_instance_source() -> None:
    """Graph item 8: at `I` > 1, each `@prev` adds one `@prev` to the instance source, so `x@prev` does not pair with `x`."""
    model = mps.load_model().PipelineConfig

    def loop(node: dict, rows: int = 3) -> dict:
        return _config([*_loop(params={"keep": "first", "max_instances": rows, "image_overlap_test": True})["nodes"][2:], node], outputs={"hands": "hands.keypoints"})

    def hold(previous: str, current: str) -> dict:
        return {"id": "held", "type": "hold_boxes", "inputs": {"previous": previous, "current": current}}

    # `roi` is a union with 3 rows. `next_roi.boxes` comes from `hands.keypoints@prev`, so its instance source is `roi@prev`.
    for previous, current in (("roi.boxes@prev", "roi.boxes"), ("next_roi.boxes@prev", "next_roi.boxes"), ("next_roi.boxes", "roi.boxes")):
        with pytest.raises(ValueError, match="V-node.hold_boxes-3"):
            model.model_validate(loop(hold(previous, current)))
    model.model_validate(loop(hold("next_roi.boxes", "roi.boxes@prev")))  # the two are of one frame of `roi`
    model.model_validate(loop(hold("roi.boxes@prev", "roi.boxes"), rows=1))  # at `I` = 1, `x@prev` has the instance source of `x`
    gate = {"id": "kept", "type": "gate", "inputs": {"value": "roi.boxes", "condition": "next_roi.boxes"}, "params": {"mode": "is_present"}}
    with pytest.raises(ValueError, match="V-node.gate-3"):
        model.model_validate(loop(gate))
    model.model_validate(loop(gate, rows=1))


@needs_model
def test_union_boxes_takes_a_list_and_needs_keep_max_instances_and_image_overlap_test() -> None:
    model = mps.load_model().PipelineConfig
    roi = model.model_validate(_loop()).model_dump(mode="json")["nodes"][5]
    assert roi["inputs"] == ["next_roi.boxes", "palm.boxes"]
    assert roi["params"] == {"keep": "first", "iou_threshold": 0.5, "max_instances": 3, "image_overlap_test": True}
    off = model.model_validate(_loop(params={"keep": "first", "max_instances": 3, "image_overlap_test": False}))
    assert off.model_dump(mode="json")["nodes"][5]["params"]["image_overlap_test"] is False
    last = model.model_validate(_loop(params={"keep": "last", "max_instances": 3, "image_overlap_test": True}))
    assert last.model_dump(mode="json")["nodes"][5]["params"]["keep"] == "last"
    whole, real = (model.model_validate(_loop(params={"keep": "first", "iou_threshold": value, "max_instances": 3, "image_overlap_test": True})).model_dump_json()
                   for value in (0, 0.0))
    assert whole == real  # one resolved form, so one `pipeline_sha256`
    for union in ({"params": {"keep": "score", "max_instances": 3, "image_overlap_test": True}}, {"params": {}},
                  {"params": {"keep": "first", "image_overlap_test": True}}, {"params": {"max_instances": 3, "image_overlap_test": True}},
                  {"params": {"keep": "first", "max_instances": 3}},  # `keep`, `max_instances` and `image_overlap_test` have no default
                  {"params": {"keep": "first", "iou_threshold": 1.5, "max_instances": 3, "image_overlap_test": True}},
                  {"params": {"keep": "first", "max_instances": 3, "image_overlap_test": "image"}},
                  {"inputs": {"boxes": "palm.boxes"}}, {"inputs": []}, {"inputs": ["hands.keypoints@prev"]}):
        with pytest.raises(ValueError):
            model.model_validate(_loop(**union))
    with pytest.raises(ValueError, match="V-pipeline.outputs-5"):  # the node passes the rotated box of next_roi
        model.model_validate(_config(LOOP, outputs={"boxes": "roi.boxes"}))
    with pytest.raises(ValueError, match="V-node.flag_when-1"):
        model.model_validate(_config([{"id": "few", "type": "flag_when", "inputs": {"value": "person.boxes"}, "params": {"mode": "count_below"}}]))


@needs_model
def test_unique_keypoints_needs_each_param_and_two_or_more_different_base_points() -> None:
    """node.unique_keypoints: no param has a default, and `V-node.unique_keypoints-1` refuses one name and a name that is there two times."""
    model = mps.load_model().PipelineConfig
    params = {"base_points": ["hand/a", "hand/b", "hand/c"], "distance_ratio": 0.2, "min_points": 10, "iou_threshold": 0.2}

    def config(**change: object) -> dict:
        node = {"id": "unique", "type": "unique_keypoints", "inputs": {"keypoints": "body.keypoints"}, "params": {**params, **change}}
        return _config([node], outputs={"wholebody": "unique.keypoints"})

    model.model_validate(config())
    model.model_validate(config(base_points=["hand/a", "hand/b"]))
    model.model_validate(config(base_points=["hand/a", "hand/b", "hand/c", "hand/d"]))
    with pytest.raises(ValueError, match="V-node.unique_keypoints-1"):
        model.model_validate(config(base_points=["hand/a", "hand/b", "hand/a"]))
    with pytest.raises(ValueError, match="base_points"):
        model.model_validate(config(base_points=["hand/a"]))
    with pytest.raises(ValueError, match="V-pipeline.graph-8"):
        model.model_validate(config(base_points=["hand/a", "hand/b", "c"]))
    for name in params:
        node = {"id": "unique", "type": "unique_keypoints", "inputs": {"keypoints": "body.keypoints"},
                "params": {key: value for key, value in params.items() if key != name}}
        with pytest.raises(ValueError, match=name):
            model.model_validate(_config([node]))


@needs_model
def test_smooth_keypoint_scores_needs_a_whole_period_frames_of_1_or_more() -> None:
    """node.smooth_keypoint_scores: `period_frames` has no default, and `V-pipeline.graph-7` refuses 0, a fraction and a second param (ADR-PZ7S)."""
    model = mps.load_model().PipelineConfig

    def config(params: dict) -> dict:
        node = {"id": "calm", "type": "smooth_keypoint_scores", "inputs": {"keypoints": "body.keypoints"}, "params": params}
        return _config([node], outputs={"wholebody": "calm.keypoints"})

    for period in (1, 9):
        dump = model.model_validate(config({"period_frames": period})).model_dump(mode="json")
        assert dump["nodes"][-1]["params"] == {"period_frames": period}
        assert model.model_validate(dump) == model.model_validate(config({"period_frames": period}))  # a dump loads again
    for params in ({}, {"period_frames": 0}, {"period_frames": -1}, {"period_frames": 2.5}, {"period_frames": None}):
        with pytest.raises(ValueError, match="period_frames"):
            model.model_validate(config(params))
    with pytest.raises(ValueError, match="period_ms"):
        model.model_validate(config({"period_frames": 9, "period_ms": 300}))
    with pytest.raises(ValueError, match="V-pipeline.graph-6"):  # the input `keypoints` is required
        model.model_validate(_config([{"id": "calm", "type": "smooth_keypoint_scores", "params": {"period_frames": 9}}]))
    with pytest.raises(ValueError, match="V-pipeline.graph-3"):  # the port takes no boxes
        model.model_validate(_config([{"id": "calm", "type": "smooth_keypoint_scores", "inputs": {"keypoints": "person.boxes"},
                                       "params": {"period_frames": 9}}]))
