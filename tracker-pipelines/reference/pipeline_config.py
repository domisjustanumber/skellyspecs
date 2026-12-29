"""Reference model of the pipeline config (draft pipeline spec).

This module is the source of the JSON Schema and of the node tables of the pipeline spec
(ADR-3SF2). ``tools/make_pipeline_schema.py`` makes both from it. Do not edit the schema or a
node table by hand.

The module imports only the standard library and pydantic. It loads by its path, so it is not
in a package. It holds:

- one params model for each node type. A param group, for example ``filter``, is a nested model, or
  a union of nested models with the discriminator ``method``. Each field has a description, and
  ``json_schema_extra`` with ``set_during_run`` (``PipelineRun.set_params`` can change the value
  during a run) and ``source`` (where the default comes from);
- one node class for each node type in ``NODE_TYPES``: the model of the node in a file, with
  ``input_ports`` and ``output_ports`` (port name to port types), ``timing_spans``, its point names
  and its own checks. The graph checks only loop over the nodes. A new node type needs its params model,
  its node class and its name in ``_Nodes``;
- ``PipelineConfig``, the model of one pipeline file, with the structural load checks of the
  pipeline spec. Each check raises ``ValueError`` with a message that starts with its rule ID.

The load checks that need a sidecar or an installed model (hashes, roles, decode params, point
names, geometries, ``max_instances`` limits) are not in this module. The host
does them at load.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from typing import Annotated, Any, ClassVar, Literal, get_args

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SerializerFunctionWrapHandler,
    StrictBool,
    StrictFloat,
    StrictInt,
    model_serializer,
    model_validator,
)

# The port types (pipeline.graph, Fields). A `flag` is one boolean for one camera on one frame.
PORT_TYPES = ("image", "boxes", "keypoints", "flag")
# The port types of an instance port. An `@prev` input names only such a port (V-pipeline.graph-12).
INSTANCE_TYPES = ("boxes", "keypoints")
# A name of a node, a pipeline, an output, a tap, a slot or a derived point.
NAME = r"^[a-z][a-z0-9_-]*$"
# The name of a source, as `source.name` of a sidecar (V-common.identity-6 of the sidecar spec).
SOURCE_NAME = r"^[a-z0-9]+(-[a-z0-9]+)*$"
# `<node>.<port>`, with an optional `@prev`.
PORT_REF = re.compile(r"^(?P<node>[a-z][a-z0-9_-]*)\.(?P<port>[a-z][a-z0-9_]*)(?P<prev>@prev)?$")
# A point name in the graph: `<group>/<point>` (pipeline.graph, Behaviour item 7).
POINT_NAME = re.compile(r"^(?P<group>[a-z][a-z0-9_-]*)/(?P<point>[^/\s]+)$")
SEMVER = r"^\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?$"
# The reserved node id of the timing span of one frame call.
RESERVED_NODE_ID = "pipeline"
# The reserved source of the graph: the camera frame of the call, as the port `frame.image`. It is the only image port.
FRAME = "frame"
FRAME_PORTS = {"image": "image"}
# The keys of the `outputs` block and the port type of each (pipeline.outputs, V-pipeline.outputs-1 and -4).
OUTPUT_TYPES = {"wholebody": "keypoints", "holistic": "keypoints", "hands": "keypoints", "boxes": "boxes"}
# The input name of a variadic node in the reference model. Its `inputs` is a list.
VARIADIC = "*"
# The optional inputs of `merge`: each part joins `body` and gives the group of its name (ADR-9HTX item 11).
MERGE_PARTS = ("left_hand", "right_hand", "face")
# The tolerance of the weight sum of a weighted derived point (sidecar spec, post.keypoint.schema).
WEIGHT_SUM_TOLERANCE = 1e-6


def param(default: Any = ..., *, description: str, set_during_run: bool, source: str, **constraints: Any) -> Any:
    """Return a pydantic field with the `set_during_run` and `source` marks of the pipeline spec."""
    return Field(default, description=description, json_schema_extra={"set_during_run": set_during_run, "source": source}, **constraints)


class Strict(BaseModel):
    """A model that refuses unknown keys, NaN and infinity."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


# ---------------------------------------------------------------------------------------------
# Params of the node types
# ---------------------------------------------------------------------------------------------


class OnnxModelParams(Strict):
    key: str = param(
        description="The catalog key of the model, `<model_id>@<source.name>`, with an optional pin `==<version>`.",
        set_during_run=False,
        source="ADR-7NY2 item 10; ADR-88WQ item 7",
    )
    sidecar_sha256: str | None = param(
        None,
        description="The SHA-256 of the sidecar file bytes. Required in a shipped or an exported file.",
        set_during_run=False,
        source="ADR-7NY2 item 10",
        pattern=r"^[0-9a-f]{64}$",
    )
    size: str = param(description="A size key of the `sizes` of the sidecar.", set_during_run=False, source="ADR-7NY2 item 10")
    precision: Literal["fp32", "fp16"] | None = param(
        None,
        description="The precision of the artifact. Empty: the host chooses. It takes fp32 on the CPU EP, and when the size has no fp16 artifact. On a GPU EP it takes fp16, but fp32 on an EP or a GPU where it knows a fault of fp16.",
        set_during_run=False,
        source="ADR-7NY2 item 10; ADR-ZDT1",
    )
    execution_provider: str | None = param(
        None,
        description="A key of the EP catalog for this node, for example `cuda`, `trt-rtx` or `cpu`. Empty: the EP of the run.",
        set_during_run=False,
        source="ADR-7NY2 item 12; ADR-9NW0 item 1",
    )
    ep_options: dict[str, str] = param(
        default_factory=dict,
        description="EP options for this node: option names and values that the EP catalog allows for its EP. Empty: the EP options of the run when the node uses the EP of the run, else none.",
        set_during_run=False,
        source="ADR-9NW0 item 2",
    )
    max_instances: int = param(
        1,
        description="The number of instance rows `I` that this node makes (object detector or one-stage model).",
        set_during_run=False,
        source="ADR-ZYS9 item 1",
        ge=1,
    )
    object_decode: dict[str, Any] = param(
        default_factory=dict,
        description="Changes of the fields of the `object.decode` block of the sidecar. The load checks each name against the sidecar.",
        set_during_run=False,
        source="ADR-7NY2 item 11; ADR-88WQ item 7",
    )
    # The allowed names are a closed list (V-node.onnx_model-7): a new name is a spec change.
    keypoint_decode: dict[Literal["clamp_keypoints", "min_crop_score"], StrictBool | StrictInt | StrictFloat] = param(
        default_factory=dict,
        description="Changes of the fields of the `keypoint.decode` block of the sidecar. It can hold `clamp_keypoints` and `min_crop_score`.",
        set_during_run=False,
        source="ADR-S1BF; ADR-7HRC",
    )
    side_from_class: dict[Literal["left", "right"], str] | None = param(
        None,
        description="The class name of the sidecar `keypoint.binary_class` that is the left side, and the one that is the right side. "
        "Present: the node sets the `side` of each row.",
        set_during_run=False,
        source="ADR-7HRC",
    )

    @model_validator(mode="after")
    def _keypoint_rules(self) -> OnnxModelParams:
        nms = self.object_decode.get("nms")
        if isinstance(nms, dict) and "method" in nms:
            raise ValueError("V-node.onnx_model-3: object_decode must not hold nms.method: only the sidecar gives the method")
        changes = self.keypoint_decode
        if not isinstance(changes.get("clamp_keypoints", False), bool):
            raise ValueError("V-node.onnx_model-7: the value of clamp_keypoints must be true or false")
        score = changes.get("min_crop_score", 0.0)
        if isinstance(score, bool) or not (math.isfinite(score) and 0 <= score < 1):
            raise ValueError("V-node.onnx_model-7: min_crop_score must be a finite number that is >= 0 and < 1")
        if "min_crop_score" in changes:
            changes["min_crop_score"] = float(score)  # the resolved form holds a float, as each number param: 0 and 0.0 give one hash
        sides = self.side_from_class
        if sides is not None and (set(sides) != {"left", "right"} or not sides["left"] or not sides["right"] or sides["left"] == sides["right"]):
            raise ValueError("V-node.onnx_model-8: side_from_class needs the keys left and right with two different class names")
        return self

    @model_serializer(mode="wrap")
    def _no_empty_keypoint_params(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Leave out an empty `keypoint_decode` and `side_from_class`, so that the hashes of a pipeline that does not use them stay (pipeline.file, Behaviour item 8)."""
        data = handler(self)
        for name in ("keypoint_decode", "side_from_class"):
            if not getattr(self, name):
                data.pop(name, None)
        return data


class MediapipeTasksParams(Strict):
    variant: Literal["body", "hand", "face", "holistic"] = param(
        description="The Tasks landmarker: pose (`body`), hand, face or holistic.", set_during_run=False, source="ADR-V7GZ item 4; ADR-88WQ item 4"
    )
    max_instances: int = param(
        1,
        description="`num_poses`, `num_hands` or `num_faces`. Holistic is single person: 1.",
        set_during_run=False,
        source="MediaPipe `num_poses`, `num_hands`, `num_faces` (Tasks default 1); ADR-V7GZ item 4",
        ge=1,
    )
    size: Literal["lite", "full", "heavy"] = param(
        "heavy",
        description="The model size of the pose landmarker. Only the variant `body` takes it (V-node.mediapipe_tasks-2).",
        set_during_run=False,
        source="MediaPipe asset `pose_landmarker_<size>`; MediapipePoseDetectorConfig.model_complexity",
    )
    min_detection_score: float = param(
        0.5,
        description="The minimum detection score (Holistic: the pose and the face detection).",
        set_during_run=False,
        source="MediaPipe `min_*_detection_confidence` (Tasks default 0.5)",
        ge=0.0,
        le=1.0,
    )
    min_presence_score: float = param(
        0.5,
        description="The minimum presence score (Holistic: the landmark score of each part).",
        set_during_run=False,
        source="MediaPipe `min_*_presence_confidence`, Holistic `min_*_landmarks_confidence` (Tasks default 0.5)",
        ge=0.0,
        le=1.0,
    )
    min_tracking_score: float = param(
        0.5,
        description="The minimum tracking score in VIDEO mode. Holistic has no tracking option.",
        set_during_run=False,
        source="MediaPipe `min_tracking_confidence` (Tasks default 0.5)",
        ge=0.0,
        le=1.0,
    )

    @model_validator(mode="after")
    def _single_person_holistic(self) -> MediapipeTasksParams:
        if self.variant == "holistic" and self.max_instances != 1:
            raise ValueError("V-node.mediapipe_tasks-1: the variant holistic is single person; max_instances must be 1")
        return self

    @model_validator(mode="after")
    def _size_only_for_body(self) -> MediapipeTasksParams:
        if self.variant != "body" and "size" in self.model_fields_set:
            raise ValueError(f"V-node.mediapipe_tasks-2: the variant {self.variant} does not take size")
        return self

    @model_serializer(mode="wrap")
    def _no_size_of_another_variant(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Leave out `size` when the variant does not take it, so that a dump loads again (pipeline.file, Behaviour item 8)."""
        data = handler(self)
        if self.variant != "body":
            data.pop("size", None)
        return data


# A derived point: passthrough (a name), mean (a list of names) or weighted (name to weight).
Derivation = str | list[str] | dict[str, float]


def derivation_sources(derivation: Derivation) -> list[str]:
    """Return the source point names of one derivation (sidecar spec, `keypoint.derived_points`)."""
    if isinstance(derivation, str):
        return [derivation]
    return list(derivation)


class BoxesFromPointsParams(Strict):
    points: list[str | list[str]] | None = param(
        None,
        description="The points of the box. A list of names is one point with aliases: the first present name counts. "
        "Empty: each present point of the input.",
        set_during_run=False,
        source="ADR-7NY2 item 6; ADR-RA0E item 2",
        min_length=1,
    )
    derived_points: dict[str, Derivation] = param(
        default_factory=dict,
        description="Derived point name to derivation, in the map form of the sidecar `keypoint.derived_points`: passthrough, mean or weighted.",
        set_during_run=False,
        source="ADR-7NY2 item 6; ADR-88WQ item 6",
    )
    size_rule: Literal["bounds", "alignment", "box"] = param(
        "bounds",
        description="`bounds`: the box around the points, in the rotated frame. `alignment`: centre at the start point, size 2 × the distance "
        "from start to end. `box`: the centre and the size of the row of the input `boxes`.",
        set_during_run=False,
        source="MediaPipe AlignmentPointsRectsCalculator; ADR-7NY2 item 6",
    )
    alignment_start: str | None = param(
        None, description="The start point of the alignment rule.", set_during_run=False, source="ADR-7NY2 item 6"
    )
    alignment_end: str | None = param(
        None, description="The end point of the alignment rule.", set_during_run=False, source="ADR-7NY2 item 6"
    )
    target_rotation_deg: float | None = param(
        None,
        description="The rotation target in degrees. Empty: rotation `none`, an axis-aligned box.",
        set_during_run=False,
        source="MediaPipe rect rotation; ADR-7NY2 item 6",
    )
    score_threshold: float = param(
        0.0,
        description="A point counts only when its score is greater than this value.",
        set_during_run=True,
        source="ADR-7NY2 item 6; ADR-88WQ item 6",
        ge=0.0,
    )
    shift_x: float = param(0.0, description="Shift along the box x axis, in box widths.", set_during_run=True, source="MediaPipe RectTransformationCalculator default")
    shift_y: float = param(0.0, description="Shift along the box y axis, in box heights.", set_during_run=True, source="MediaPipe RectTransformationCalculator default")
    square_long: bool = param(False, description="Make the box square with its longer side.", set_during_run=True, source="MediaPipe RectTransformationCalculator default")
    expand_ratio: float = param(
        1.0, description="Multiply the width and the height by this value.", set_during_run=True,
        source="MediaPipe RectTransformationCalculator scale default; ADR-88WQ item 4", gt=0.0,
    )
    min_previous_ratio: float | None = param(
        None, description="The smallest width and height, as a part of the box of `previous_boxes`. Empty: no floor.",
        set_during_run=True, source="BBoxPolicyConfig.min_shrink_ratio_per_frame; ADR-RA0E item 3", ge=0.0, le=1.0,
    )
    min_reference_ratio: float | None = param(
        None, description="The smallest width and height, as a part of the box of `reference_boxes`. Empty: no floor.",
        set_during_run=True, source="BBoxPolicyConfig.min_detected_bbox_ratio; ADR-RA0E item 3", ge=0.0,
    )
    min_size_px: float = param(
        0.0, description="The smallest width and height, in source-image pixels.", set_during_run=True,
        source="BBoxPolicyConfig.min_bbox_size_px; ADR-RA0E item 3", ge=0.0,
    )

    @model_validator(mode="after")
    def _rules(self) -> BoxesFromPointsParams:
        no_alignment = self.alignment_start is None or self.alignment_end is None
        if self.size_rule == "alignment" and no_alignment:
            raise ValueError("V-node.boxes_from_points-1: the size rule alignment needs alignment_start and alignment_end")
        for name, derivation in self.derived_points.items():
            if re.match(NAME, name) is None:
                raise ValueError(f"V-node.boxes_from_points-3: the derived point name {name!r} is not a name")
            if not derivation_sources(derivation):
                raise ValueError(f"V-node.boxes_from_points-5: the derived point {name!r} has no source")
            if isinstance(derivation, dict) and abs(math.fsum(derivation.values()) - 1.0) > WEIGHT_SUM_TOLERANCE:
                raise ValueError(f"V-node.boxes_from_points-5: the weights of {name!r} do not sum to 1")
        if self.size_rule != "alignment" and self.target_rotation_deg is not None and no_alignment:
            raise ValueError(
                "V-node.boxes_from_points-4: the size rule bounds or box with a target rotation needs "
                "alignment_start and alignment_end"
            )
        return self


class HoldBoxesParams(Strict):
    max_rotation_deg: float = param(
        40.0, description="Keep the previous box only when the rotation differs by this much or less.", set_during_run=True,
        source="MediaPipe Holistic hand RoiTrackingCalculator (face: 15)", ge=0.0,
    )
    max_offset: float = param(
        0.2, description="The largest x and y offset, as a part of the new box size.", set_during_run=True,
        source="MediaPipe Holistic hand RoiTrackingCalculator (face: 0.1)", ge=0.0,
    )
    max_size_change: float = param(
        0.4, description="The largest width and height difference, as a part of the new box size.", set_during_run=True,
        source="MediaPipe Holistic hand RoiTrackingCalculator (face: 0.3)", ge=0.0,
    )
    keypoint_margin: float = param(
        -0.1, description="Each previous point must be inside the new box grown by this part (negative: shrunk).", set_during_run=True,
        source="MediaPipe Holistic hand RoiTrackingCalculator (face: -0.2)",
    )

    @model_validator(mode="after")
    def _margin(self) -> HoldBoxesParams:
        if self.keypoint_margin <= -1.0:
            raise ValueError("V-node.hold_boxes-1: keypoint_margin must be greater than -1")
        return self


class GateParams(Strict):
    mode: Literal["is_empty", "is_present", "score_above", "is_true", "is_false"] = param(
        description="Pass `value` when `condition` is empty, is present, or has a score greater than `threshold` (a boxes or keypoints "
        "condition), or when the flag `condition` is true or false.",
        set_during_run=False, source="ADR-7NY2 item 6; ADR-9HTX item 9",
    )
    threshold: float | None = param(
        None, description="The score threshold of the mode `score_above`.", set_during_run=True, source="ADR-7NY2 item 6; ADR-88WQ item 6",
        ge=0.0,
    )
    points: list[str] | None = param(
        None,
        description="score_above on a keypoints `condition`: the points whose scores count. Empty: each point of the row.",
        set_during_run=False,
        source="ADR-HB6X",
        min_length=1,
    )

    @model_validator(mode="after")
    def _score_params(self) -> GateParams:
        if (self.mode == "score_above") != (self.threshold is not None):
            raise ValueError("V-node.gate-1: the mode score_above needs a threshold, and the other modes have none")
        if self.points is not None and self.mode != "score_above":
            raise ValueError("V-node.gate-5: points is only for the mode score_above")
        return self


class FlagWhenParams(Strict):
    mode: Literal["is_present", "is_empty", "score_above", "count_below"] = param(
        description="The test on all present rows of `value`: `is_empty`, `is_present`, `score_above` or `count_below`.",
        set_during_run=False,
        source="ADR-9HTX item 8; ADR-1T1X",
    )
    threshold: float | None = param(
        None, description="The score threshold of the mode `score_above`.", set_during_run=True, source="ADR-9HTX item 8", ge=0.0,
    )
    points: list[str] | None = param(
        None,
        description="score_above on a keypoints `value`: the points whose scores count. Empty: each point of the row.",
        set_during_run=False,
        source="ADR-HB6X",
        min_length=1,
    )
    count: int | None = param(
        None, description="The row count of the mode `count_below`: the test passes when `value` has fewer present rows.",
        set_during_run=False, source="ADR-1T1X", ge=1,
    )

    @model_validator(mode="after")
    def _score_params(self) -> FlagWhenParams:
        if (self.mode == "score_above") != (self.threshold is not None):
            raise ValueError("V-node.flag_when-1: the mode score_above needs a threshold, and the other modes have none")
        if (self.mode == "count_below") != (self.count is not None):
            raise ValueError("V-node.flag_when-1: the mode count_below needs a count, and the other modes have none")
        if self.points is not None and self.mode != "score_above":
            raise ValueError("V-node.flag_when-2: points is only for the mode score_above")
        return self

    @model_serializer(mode="wrap")
    def _no_count_of_another_mode(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Leave out `count` when the mode does not take it, so that the hash of a file with an older mode stays (pipeline.file, Behaviour item 8)."""
        data = handler(self)
        if self.mode != "count_below":
            data.pop("count", None)
        return data


class NoParams(Strict):
    """A node type with no params."""


class UnionBoxesParams(Strict):
    keep: Literal["first", "last"] = param(
        description="The candidates that stay. `first`: each candidate of the first input, and each later candidate that overlaps "
        "no candidate that stays. `last`: each candidate that no later candidate overlaps.",
        set_during_run=False,
        source="ADR-2JKJ; MediaPipe HandAssociationCalculator (`first`) and AssociationCalculator (`last`)",
    )
    iou_threshold: float = param(
        0.5, description="Two candidates overlap when the IoU of their upright boxes is greater than this value.",
        set_during_run=True, source="ADR-2JKJ; MediaPipe hand landmarker, min_tracking_confidence", ge=0.0, le=1.0,
    )
    max_instances: int = param(
        description="The number of instance rows `I` of the output.", set_during_run=False, source="ADR-2JKJ", ge=1,
    )
    image_overlap_test: bool = param(
        description="`true`: the overlap test in each running mode. `false`: no overlap test in the running mode `image`, where each candidate stays.",
        set_during_run=False, source="ADR-2JKJ; MediaPipe hand, face and pose landmarkers, stream mode",
    )


class UniqueKeypointsParams(Strict):
    base_points: list[str] = param(
        description="Two or more point names of the input. The base length of a row is the largest distance between two of them that are not missing.",
        set_during_run=False, source="ADR-RQ86", min_length=2,
    )
    distance_ratio: float = param(
        description="A point is near when its two positions are nearer than this ratio times the larger base length of the two rows.",
        set_during_run=True, source="ADR-RQ86", gt=0.0,
    )
    min_points: int = param(
        description="A row is a duplicate only when this number of points or more are near.",
        set_during_run=False, source="ADR-RQ86", ge=1,
    )
    iou_threshold: float = param(
        description="A row is a duplicate only when the IoU of the two point boxes is greater than this value.",
        set_during_run=True, source="ADR-RQ86", ge=0.0, le=1.0,
    )

    @model_validator(mode="after")
    def _check(self) -> UniqueKeypointsParams:
        if len(set(self.base_points)) != len(self.base_points):
            raise ValueError("V-node.unique_keypoints-1: base_points must hold each name one time only")
        return self


class AssignKeypointsParams(Strict):
    slots: dict[str, str] = param(
        description="Slot name to the target point that anchors the slot, for example `left_hand: body/left_wrist`. "
        "A slot with the name of a group of `target` replaces that group. A slot with another name adds a group.",
        set_during_run=False,
        source="ADR-KW76 items 2 and 3",
        min_length=1,
    )
    source_anchor: str = param(
        description="The point of `source` that the node compares with the slot anchors, for example `hand/root`.",
        set_during_run=False,
        source="ADR-KW76 item 6",
    )
    max_distance: float = param(
        description="The largest anchor distance, as a part of the diagonal of the box around the present points of the target row.",
        set_during_run=True,
        source="ADR-KW76 item 6",
        gt=0.0,
    )
    map: dict[str, str] = param(
        default_factory=dict,
        description="Target point to slot point `<slot>/<point>`, where `<point>` is a point of `source`. A present slot point replaces the target point.",
        set_during_run=False,
        source="ADR-KW76 item 4",
    )

    @model_validator(mode="after")
    def _slots(self) -> AssignKeypointsParams:
        for slot in self.slots:
            if re.match(NAME, slot) is None:
                raise ValueError(f"V-node.assign_keypoints-1: the slot name {slot!r} is not a name")
        for target, column in self.map.items():
            match = POINT_NAME.match(column)
            if match is None or match["group"] not in self.slots:
                raise ValueError(f"V-node.assign_keypoints-2: map {target!r}: {column!r} is not a slot point `<slot>/<point>`")
        return self


class AssociateParams(Strict):
    iou_weight: float = param(
        0.5, description="The weight of the box cost in the match cost.", set_during_run=False,
        source="upstream `MultiPersonTrackingConfig.iou_weight`", ge=0.0,
    )
    keypoint_weight: float = param(
        0.5, description="The weight of the point cost in the match cost.", set_during_run=False,
        source="upstream `MultiPersonTrackingConfig.keypoint_weight`", ge=0.0,
    )
    max_match_cost: float = param(
        0.8, description="A pair with a higher cost does not match.", set_during_run=False,
        source="upstream `MultiPersonTrackingConfig.max_match_cost`", ge=0.0, le=1.0,
    )
    max_age: int = param(
        10, description="A track with no match on more than this many frames in a row ends.", set_during_run=False,
        source="upstream `MultiPersonTrackingConfig.max_age`", ge=0,
    )
    keypoint_min_score: float = param(
        0.3, description="The point cost uses a point only when its score is at least this value in the track and in the row.",
        set_during_run=False, source="upstream `keypoint_distance_cost_matrix(confidence_threshold=0.3)`", ge=0.0, le=1.0,
    )
    keypoint_distance_px: float = param(
        200.0, description="The mean point distance, in pixels, that gives the point cost 1.", set_during_run=False,
        source="upstream `keypoint_distance_cost_matrix(normalization_px=200.0)`", gt=0.0,
    )
    predict_max_gap_ms: float = param(
        500.0, description="The node predicts the position of a track only when its last match is at most this many milliseconds old.",
        set_during_run=False, source="upstream `HandTrack.predicted`", ge=0.0,
    )
    side_vote_frames: int = param(
        5, description="The side of a track is the most common side of its last this-many matches. 1: the side of the frame.",
        set_during_run=False, source="upstream `HandTrack.sides` (`deque(maxlen=5)`)", ge=1,
    )

    @model_validator(mode="after")
    def _weights(self) -> AssociateParams:
        if not self.iou_weight + self.keypoint_weight > 0:
            raise ValueError("V-node.associate-1: iou_weight + keypoint_weight must be greater than 0")
        return self


class MergeParams(Strict):
    format: Literal["wholebody", "holistic"] = param(
        description="The layout of groups of the output. `wholebody`: `body`, `feet`, `face`, `left_hand`, `right_hand`, as "
        "`COCO_WholeBody`. `holistic`: `body`, `right_hand`, `left_hand`, `face`, as MediaPipe Holistic.",
        set_during_run=False,
        source="ADR-9HTX item 11",
    )
    map: dict[str, str] = param(
        default_factory=dict,
        description="Output point to part point `<part>/<point>`, for example `body/left_wrist: left_hand/root`. "
        "A present part point replaces the output point.",
        set_during_run=False,
        source="ADR-9HTX item 11",
    )

    @model_validator(mode="after")
    def _map(self) -> MergeParams:
        for point, part in self.map.items():
            match = POINT_NAME.match(part)
            if match is None or match["group"] not in MERGE_PARTS:
                raise ValueError(f"V-node.merge-9: map {point!r}: {part!r} is not a part point `<part>/<point>` of {', '.join(MERGE_PARTS)}")
        return self


class SmoothKeypointScoresParams(Strict):
    period_frames: int = param(
        description="The blending period, in frames on which the point has a measurement. "
        "The weight of the new score is `1 / (1 + period_frames)`.",
        set_during_run=True, source="ADR-PZ7S", ge=1,
    )


class OneEuroKeypointFilter(Strict):
    method: Literal["one_euro"] = param(description="The filter method.", set_during_run=False, source="KeypointSmoothingConfig.kind; ADR-HB6X")
    min_cutoff: float = param(1.0, description="one_euro: the minimum cutoff frequency, in Hz.", set_during_run=True, source="KeypointSmoothingConfig", gt=0.0)
    beta: float = param(
        0.0, description="one_euro: the speed coefficient, in Hz per px/s, or in Hz per box size per second with `speed_unit: box`.",
        set_during_run=True, source="KeypointSmoothingConfig", ge=0.0,
    )
    d_cutoff: float = param(1.0, description="one_euro: the cutoff frequency of the derivative, in Hz.", set_during_run=True, source="KeypointSmoothingConfig", gt=0.0)
    derivative_from: Literal["estimate", "input"] = param(
        "estimate", description="one_euro: the previous value of the speed. `estimate`: the filtered estimate. `input`: the input position of the last detection.",
        set_during_run=False, source="ADR-Z1QA",
    )
    speed_unit: Literal["px", "box"] = param(
        "px", description="one_euro: the unit of the speed. `px`: pixels per second. `box`: box sizes per second, with the size of the row of the input `boxes`.",
        set_during_run=False, source="ADR-Z1QA",
    )

    @model_serializer(mode="wrap")
    def _no_default_speed_params(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Leave out `derivative_from` and `speed_unit` with their defaults, so that the hash of a file that gives neither stays (pipeline.file, Behaviour item 8)."""
        data = handler(self)
        for name, default in (("derivative_from", "estimate"), ("speed_unit", "px")):
            if getattr(self, name) == default:
                data.pop(name, None)
        return data


class KalmanKeypointFilter(Strict):
    method: Literal["kalman"] = param(description="The filter method.", set_during_run=False, source="KeypointSmoothingConfig.kind; ADR-HB6X")
    process_noise_pos: float = param(
        30.0, description="kalman: the process noise of the position, in px² per second.", set_during_run=True,
        source="KalmanKeypointSmoothingConfig (1 px² per frame at 30 fps)", gt=0.0,
    )
    process_noise_vel: float = param(
        2700.0, description="kalman: the process noise of the velocity, in (px/s)² per second.", set_during_run=True,
        source="KalmanKeypointSmoothingConfig (0.1 (px/frame)² per frame at 30 fps)", gt=0.0,
    )
    measurement_noise: float = param(10.0, description="kalman: the measurement noise, in px².", set_during_run=True, source="KalmanKeypointSmoothingConfig", gt=0.0)


class SmoothKeypointsParams(Strict):
    filter: OneEuroKeypointFilter | KalmanKeypointFilter = param(
        default_factory=lambda: OneEuroKeypointFilter(method="one_euro"),
        description="The filter: its `method` and the params of that method.", set_during_run=True, source="ADR-HB6X", discriminator="method",
    )
    max_gap_ms: float | None = param(
        None, description="Hold the last value of a missing point for this many milliseconds after its last detection. Empty: no hold.",
        set_during_run=False, source="KeypointSmoothingConfig.max_gap_frames", gt=0.0,
    )
    max_velocity: float | None = param(
        None, description="Refuse a point that moves faster than this many pixels per second since its last detection. Empty: accept each point.",
        set_during_run=True, source="KeypointSmoothingConfig", gt=0.0,
    )
    reset_after_ms: float | None = param(
        None, description="Clear the filter state of a row after this many milliseconds with no valid point. Empty: no reset.",
        set_during_run=False, source="KeypointResetPolicyConfig", gt=0.0,
    )
    filter_z: StrictBool = param(
        False, description="Filter the z of each point as a third axis. `false`: the node does not filter z.",
        set_during_run=False, source="ADR-Z1QA",
    )

    @model_serializer(mode="wrap")
    def _no_default_filter_z(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        """Leave out `filter_z: false`, so that the hash of a file that does not give it stays (pipeline.file, Behaviour item 8)."""
        data = handler(self)
        if not self.filter_z:
            data.pop("filter_z", None)
        return data


class OneEuroBoxFilter(Strict):
    method: Literal["one_euro"] = param(description="The filter method.", set_during_run=False, source="ADR-RA0E item 5; ADR-HB6X")
    min_cutoff: float = param(
        3.0, description="one_euro: the minimum cutoff frequency, in Hz.", set_during_run=True,
        source="BBoxSmoothingConfig.min_cutoff of the branch sfn26; ADR-RA0E item 5", gt=0.0,
    )
    beta: float = param(
        0.02, description="one_euro: the speed coefficient, in Hz per px/s.", set_during_run=True,
        source="BBoxSmoothingConfig.beta of the branch sfn26; ADR-RA0E item 5", ge=0.0,
    )
    d_cutoff: float = param(
        1.0, description="one_euro: the cutoff frequency of the derivative, in Hz.", set_during_run=True,
        source="BBoxSmoothingConfig.d_cutoff of the branch sfn26; ADR-RA0E item 5", gt=0.0,
    )


class SmoothBoxesParams(Strict):
    filter: OneEuroBoxFilter = param(
        default_factory=lambda: OneEuroBoxFilter(method="one_euro"),
        description="The filter: its `method` and the params of that method.", set_during_run=True, source="ADR-HB6X",
    )
    reset_after_ms: float = param(
        500.0,
        description="Start the filter again when the time since the last box of the row is more than this many milliseconds.",
        set_during_run=False, source="BBoxSmoothingConfig.reset_after_seconds of the branch sfn26; ADR-RA0E item 5", gt=0.0,
    )


class MinKeypointScoreCheck(Strict):
    check: Literal["min_keypoint_score"] = Field(description="Fails when the mean score of the valid points is too low.")
    threshold: float = Field(0.3, description="The lowest mean score that passes.", ge=0.0)


class KeypointsWithinBboxRatioCheck(Strict):
    check: Literal["keypoints_within_bbox_ratio"] = Field(description="Fails when too few of the valid points are inside the box.")
    threshold: float = Field(0.5, description="The lowest part of the valid points inside the box that passes.", ge=0.0)


class BboxAreaCollapseCheck(Strict):
    check: Literal["bbox_area_collapse"] = Field(description="Fails when the box around the points is much smaller than the box.")
    min_area_ratio: float = Field(0.25, description="The lowest ratio of the two areas that passes.", ge=0.0)
    expand_ratio: float = Field(1.10, description="Multiplies the width and the height of the box around the points.", gt=0.0)
    min_score: float = Field(0.0, description="Only a point with this score or more counts. 0: each valid point counts.", ge=0.0)


class BoxMissingCheck(Strict):
    check: Literal["box_missing"] = Field(description="Fails when the row of `previous_boxes` is missing.")


FitnessCheck = Annotated[
    MinKeypointScoreCheck | KeypointsWithinBboxRatioCheck | BboxAreaCollapseCheck | BoxMissingCheck, Field(discriminator="check")
]


class RedetectTriggerParams(Strict):
    max_frames_without_redetect: int = param(
        description="The maximum number of frames from one detection request to the next. A fitness check can ask earlier. 1: ask on each frame.",
        set_during_run=True, source="BBoxPolicyConfig.redetect_interval; ADR-HB6X", ge=1,
    )
    fitness_checks: list[FitnessCheck] = param(
        default_factory=list, description="Checks on the previous frame that ask for a new detection.", set_during_run=False,
        source="BBoxPolicyConfig.fitness_checks",
    )


# ---------------------------------------------------------------------------------------------
# Node types
# ---------------------------------------------------------------------------------------------

# Gives the port type of a port reference, or None (`_ref_type`).
TypeOf = Callable[[str], str | None]


class NodeBase(Strict):
    """One node of a file, with the fixed facts and the own checks of its node type.

    A node class has comments and no docstring, because Pydantic writes a docstring to the schema.
    """

    id: str = Field(description="The node id. `pipeline` and `frame` are reserved.", pattern=NAME)
    description: str = Field("", description="Text for people about the node. It can have more than one line.")
    inputs: dict[str, str] = Field(
        default_factory=dict, description="Input name to `<node>.<port>`, with an optional `@prev`."
    )

    # Port name -> the port types that an input accepts, or that an output can give.
    input_ports: ClassVar[dict[str, tuple[str, ...]]]
    output_ports: ClassVar[dict[str, tuple[str, ...]]]
    required_inputs: ClassVar[tuple[str, ...]] = ()
    # The inputs that give an output with more than one port type its type (pipeline.graph, Behaviour item 4).
    any_from: ClassVar[tuple[str, ...]] = ()
    # The inputs whose box the node passes to its output with its rotation (V-pipeline.outputs-5).
    passes_boxes: ClassVar[tuple[str, ...]] = ()
    # The input whose instance rows the output keeps (pipeline.graph, Behaviour item 8). None, or not connected: the node is the instance source.
    rows_from: ClassVar[str | None] = None
    timing_spans: ClassVar[tuple[str, ...]] = ("run",)

    def input_items(self) -> list[tuple[str, str]]:
        """Return the (input name, reference) pairs of the node."""
        return list(self.inputs.items())

    def point_names(self) -> list[str]:
        """Return each name in the params that must be a point name of an input (V-pipeline.graph-8)."""
        return []

    def makes_rotated_box(self) -> bool:
        """Return True when the node can make a box with a rotation (V-pipeline.outputs-5)."""
        return False

    def check(self, type_of: TypeOf) -> None:
        """Raise when the node breaks a rule of its own node type that needs its inputs."""


class VariadicNodeBase(NodeBase):
    inputs: list[str] = Field(  # type: ignore[assignment]
        default_factory=list,
        description="A list of `<node>.<port>`, each with an optional `@prev`. At least one item.",
        json_schema_extra={"minItems": 1},
    )

    def input_items(self) -> list[tuple[str, str]]:
        return [(VARIADIC, ref) for ref in self.inputs]


def _check_run_if(node: NodeBase, rule: str, type_of: TypeOf) -> None:
    """Check that the optional input `run_if` of an inference node names a flag port."""
    given = type_of(node.inputs["run_if"]) if "run_if" in node.inputs else None
    if given is not None and given != "flag":
        raise ValueError(f"{rule}: {node.id}: run_if must name a flag port, but {node.inputs['run_if']!r} gives {given}")


class OnnxModelNode(NodeBase):
    type: Literal["onnx_model"]
    params: OnnxModelParams
    # `boxes` is for a top-down keypoint model only; the role of the sidecar decides the ports that it uses.
    # `run_if` is optional: when it is false, the node does not run (V-node.onnx_model-6).
    input_ports = {"image": ("image",), "boxes": ("boxes",), "run_if": ("flag",)}
    output_ports = {"boxes": ("boxes",), "keypoints": ("keypoints",)}
    required_inputs = ("image",)
    rows_from = "boxes"
    timing_spans = ("preprocess", "inference", "postprocess")

    def check(self, type_of: TypeOf) -> None:
        _check_run_if(self, "V-node.onnx_model-6", type_of)


class MediapipeTasksNode(NodeBase):
    type: Literal["mediapipe_tasks"]
    params: MediapipeTasksParams
    # `run_if` is optional, and not for the variant `holistic` (V-node.mediapipe_tasks-3).
    input_ports = {"image": ("image",), "run_if": ("flag",)}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("image",)

    def check(self, type_of: TypeOf) -> None:
        if self.params.variant == "holistic" and "run_if" in self.inputs:
            raise ValueError(f"V-node.mediapipe_tasks-3: {self.id}: the variant holistic takes no run_if")
        _check_run_if(self, "V-node.mediapipe_tasks-3", type_of)


class BoxesFromPointsNode(NodeBase):
    type: Literal["boxes_from_points"]
    params: BoxesFromPointsParams = Field(default_factory=BoxesFromPointsParams)
    # `previous_boxes` and `reference_boxes` are optional: they give the sizes of two size floors.
    # `boxes` gives the centre and the size of the size rule `box` (V-node.boxes_from_points-8).
    input_ports = {"keypoints": ("keypoints",), "boxes": ("boxes",), "previous_boxes": ("boxes",), "reference_boxes": ("boxes",)}
    output_ports = {"boxes": ("boxes",)}
    required_inputs = ("keypoints",)
    rows_from = "keypoints"

    def point_names(self) -> list[str]:
        params = self.params
        names = [name for entry in params.points or [] for name in ([entry] if isinstance(entry, str) else entry)]
        names += [name for name in (params.alignment_start, params.alignment_end) if name is not None]
        sources = [name for derivation in params.derived_points.values() for name in derivation_sources(derivation)]
        return [name for name in names if name not in params.derived_points] + sources

    def makes_rotated_box(self) -> bool:
        return self.params.target_rotation_deg is not None

    def check(self, type_of: TypeOf) -> None:
        for name, port in (("min_previous_ratio", "previous_boxes"), ("min_reference_ratio", "reference_boxes")):
            if getattr(self.params, name) is not None and port not in self.inputs:
                raise ValueError(f"V-node.boxes_from_points-6: {self.id}: {name} needs the input {port}")
        if ("boxes" in self.inputs) != (self.params.size_rule == "box"):
            raise ValueError(f"V-node.boxes_from_points-8: {self.id}: the input boxes and the size rule box need each other")


class HoldBoxesNode(NodeBase):
    type: Literal["hold_boxes"]
    params: HoldBoxesParams = Field(default_factory=HoldBoxesParams)
    input_ports = {"previous": ("boxes",), "current": ("boxes",), "previous_keypoints": ("keypoints",)}
    output_ports = {"boxes": ("boxes",)}
    required_inputs = ("previous", "current")
    passes_boxes = ("previous", "current")
    rows_from = "current"


class GateNode(NodeBase):
    type: Literal["gate"]
    params: GateParams
    input_ports = {"value": INSTANCE_TYPES, "condition": (*INSTANCE_TYPES, "flag")}
    output_ports = {"value": INSTANCE_TYPES}
    required_inputs = ("value", "condition")
    any_from = ("value",)
    passes_boxes = ("value",)
    rows_from = "value"

    def point_names(self) -> list[str]:
        return self.params.points or []


class FirstOfNode(VariadicNodeBase):
    type: Literal["first_of"]
    params: NoParams = Field(default_factory=NoParams)
    input_ports = {VARIADIC: INSTANCE_TYPES}
    output_ports = {"value": INSTANCE_TYPES}
    any_from = (VARIADIC,)
    passes_boxes = (VARIADIC,)
    rows_from = VARIADIC  # the first item: the items have one instance source (V-node.first_of-2)

    def check(self, type_of: TypeOf) -> None:
        # Each item counts, also an `@prev` item. V-pipeline.graph-3 refuses an item that is not an instance port.
        types = {type_of(ref) for ref in self.inputs} & set(INSTANCE_TYPES)
        if len(types) > 1:
            raise ValueError(f"V-node.first_of-1: {self.id}: the inputs have the port types {sorted(types)}")


class UnionBoxesNode(VariadicNodeBase):
    type: Literal["union_boxes"]
    params: UnionBoxesParams
    # The node runs on each frame: an empty input does not stop it. It is the instance source of its output.
    input_ports = {VARIADIC: ("boxes",)}
    output_ports = {"boxes": ("boxes",)}
    passes_boxes = (VARIADIC,)


class UniqueKeypointsNode(NodeBase):
    type: Literal["unique_keypoints"]
    params: UniqueKeypointsParams
    input_ports = {"keypoints": ("keypoints",)}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("keypoints",)
    rows_from = "keypoints"

    def point_names(self) -> list[str]:
        return list(self.params.base_points)


class AssignKeypointsNode(NodeBase):
    type: Literal["assign_keypoints"]
    params: AssignKeypointsParams
    input_ports = {"target": ("keypoints",), "source": ("keypoints",)}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("target", "source")
    rows_from = "target"

    def point_names(self) -> list[str]:
        return [*self.params.slots.values(), self.params.source_anchor, *self.params.map]


class AssociateNode(NodeBase):
    type: Literal["associate"]
    params: AssociateParams = Field(default_factory=AssociateParams)
    # The input can have `I` > 1: the node is not in the list of V-pipeline.graph-11. An `@prev` input also can.
    input_ports = {"keypoints": ("keypoints",)}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("keypoints",)
    rows_from = "keypoints"


class MergeNode(NodeBase):
    type: Literal["merge"]
    params: MergeParams
    # `body` is required. Each part is optional and joins `body` row for row (ADR-9HTX item 11).
    input_ports = {"body": ("keypoints",), **dict.fromkeys(MERGE_PARTS, ("keypoints",))}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("body",)
    rows_from = "body"

    def point_names(self) -> list[str]:
        return list(self.params.map)


class FlagWhenNode(NodeBase):
    type: Literal["flag_when"]
    params: FlagWhenParams
    # The node runs on each frame: an empty `value` does not stop it. The output is true or false.
    input_ports = {"value": INSTANCE_TYPES}
    output_ports = {"flag": ("flag",)}
    required_inputs = ("value",)

    def point_names(self) -> list[str]:
        return self.params.points or []


class SmoothKeypointScoresNode(NodeBase):
    type: Literal["smooth_keypoint_scores"]
    params: SmoothKeypointScoresParams
    input_ports = {"keypoints": ("keypoints",)}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("keypoints",)
    rows_from = "keypoints"


class SmoothKeypointsNode(NodeBase):
    type: Literal["smooth_keypoints"]
    params: SmoothKeypointsParams = Field(default_factory=SmoothKeypointsParams)
    # `boxes` is optional: it gives the size of the speed unit `box` (V-node.smooth_keypoints-4).
    input_ports = {"keypoints": ("keypoints",), "boxes": ("boxes",)}
    output_ports = {"keypoints": ("keypoints",)}
    required_inputs = ("keypoints",)
    rows_from = "keypoints"

    def check(self, type_of: TypeOf) -> None:
        # The method `kalman` has no `speed_unit`, so it takes no `boxes` input.
        if ("boxes" in self.inputs) != (getattr(self.params.filter, "speed_unit", "px") == "box"):
            raise ValueError(f"V-node.smooth_keypoints-4: {self.id}: the input boxes and the speed unit box need each other")


class SmoothBoxesNode(NodeBase):
    type: Literal["smooth_boxes"]
    params: SmoothBoxesParams = Field(default_factory=SmoothBoxesParams)
    input_ports = {"boxes": ("boxes",)}
    output_ports = {"boxes": ("boxes",)}
    required_inputs = ("boxes",)
    passes_boxes = ("boxes",)
    rows_from = "boxes"


class RedetectTriggerNode(NodeBase):
    type: Literal["redetect_trigger"]
    params: RedetectTriggerParams
    # The output is true when a new detection is needed, else false. Both inputs are optional, so the node runs on each frame.
    input_ports = {"previous_keypoints": ("keypoints",), "previous_boxes": ("boxes",)}
    output_ports = {"redetect": ("flag",)}

    def check(self, type_of: TypeOf) -> None:
        if "previous_boxes" not in self.inputs and any(check.check == "box_missing" for check in self.params.fitness_checks):
            raise ValueError(f"V-node.redetect_trigger-2: {self.id}: the check box_missing needs the input previous_boxes")


# Each node type, one time. `make_pipeline_schema.py` reads NODE_TYPES.
_Nodes = (
    OnnxModelNode | MediapipeTasksNode | BoxesFromPointsNode | HoldBoxesNode | GateNode | FirstOfNode | UnionBoxesNode
    | UniqueKeypointsNode | AssignKeypointsNode | AssociateNode | MergeNode | FlagWhenNode
    | SmoothKeypointScoresNode | SmoothKeypointsNode | SmoothBoxesNode | RedetectTriggerNode
)
NODE_TYPES: tuple[type[NodeBase], ...] = get_args(_Nodes)
NodeConfig = Annotated[_Nodes, Field(discriminator="type")]


# ---------------------------------------------------------------------------------------------
# The pipeline file
# ---------------------------------------------------------------------------------------------


class Tap(Strict):
    action: Literal["record", "replay"] = Field(description="`record` writes the port; `replay` reads it from files.")
    port: str = Field(description="`<node>.<port>`, with no `@prev`.")
    name: str = Field(description="The name of the tap and of its sub-folder.", pattern=NAME)


class Instrumentation(Strict):
    timing_spans: list[str] = Field(
        default_factory=list, description="`<node>.<span>`, `pipeline.run`, `frame.decode` or `frame.upload`. Empty: no timing span is on."
    )
    taps: list[Tap] = Field(default_factory=list, description="The record and replay taps.")


class Source(Strict):
    name: str = Field(
        description="Who made the file, for example `skellytracker`. The key is `<pipeline_id>@<name>`.", pattern=SOURCE_NAME
    )
    version: str = Field(description="The version of the file. Without a version pin, the newest version of a key in the channels builtin and prod wins, in PEP 440 order.", min_length=1)


class PipelineConfig(Strict):
    """One pipeline file: `<pipeline_id>.pipeline.yaml`."""

    schema_version: str = Field(description="The pipeline spec version, in SemVer, in quotes.", pattern=SEMVER)
    pipeline_id: str = Field(description="The id of the pipeline. The file name is `<pipeline_id>.pipeline.yaml`.", pattern=NAME)
    name: str = Field("", description="The name of the pipeline for people, on one line. A host shows `pipeline_id` when it is empty.", pattern=r"^[^\r\n]*$")
    source: Source = Field(description="The source of the file, as the sidecar `source`: `{name, version}`.")
    description: str = Field("", description="Text for people about the pipeline. It can have more than one line.")
    nodes: list[NodeConfig] = Field(description="The nodes, in any order.", min_length=1)
    outputs: dict[str, str] = Field(
        description="The delivered outputs: `wholebody`, `holistic`, `hands` or `boxes` to `<node>.<port>`, with no `@prev`. One key or more.",
        min_length=1,
        json_schema_extra={
            "properties": {key: {"type": "string", "description": f"A `{kind}` port."} for key, kind in OUTPUT_TYPES.items()},
            "additionalProperties": False,
        },
    )
    instrumentation: Instrumentation = Field(default_factory=Instrumentation, description="Timing spans and taps.")

    @model_validator(mode="after")
    def _structure(self) -> PipelineConfig:
        check_structure(self)
        return self


def _port(ref: str, nodes: dict[str, Any], rule: str, *, graph_input: bool = True) -> tuple[str, str, bool]:
    """Return the node id, the port and the `@prev` flag of `ref`, or raise.

    An output or a tap (`graph_input` false) must name an output port of a node, with no `@prev`.
    """
    match = PORT_REF.match(ref)
    if match is None:
        raise ValueError(f"{rule}: {ref!r} is not `<node>.<port>` with an optional `@prev`")
    node_id, port, prev = match["node"], match["port"], match["prev"] is not None
    if not graph_input and (prev or node_id == FRAME):
        raise ValueError(f"{rule}: {ref!r}: an output or a tap must not be `@prev` or the frame")
    if node_id == FRAME:
        if port not in FRAME_PORTS or prev:
            raise ValueError(f"{rule}: {ref!r}: the frame has only the port `image`, with no `@prev`")
        return node_id, port, prev
    if node_id not in nodes:
        raise ValueError(f"{rule}: {ref!r} names no node")
    if port not in nodes[node_id].output_ports:
        raise ValueError(f"{rule}: {ref!r} names no output port of a {nodes[node_id].type} node")
    return node_id, port, prev


def _ref_type(ref: str, nodes: dict[str, Any]) -> str | None:
    """Return the port type of a valid port reference. `x@prev` has the type of `x`.

    An output with more than one port type takes the type of its `any_from` inputs that are not
    `@prev` (pipeline.graph, Behaviour item 4). The result is None when these inputs give no type
    or more than one: the load then refuses the file with V-pipeline.graph-9 or V-node.first_of-1.
    Call it only after the cycle check: it follows only same-frame edges.
    """
    match = PORT_REF.match(ref)
    assert match is not None  # noqa: S101 (`_port` checked the reference)
    node_id, port = match["node"], match["port"]
    if node_id == FRAME:
        return FRAME_PORTS[port]
    kinds = nodes[node_id].output_ports[port]
    if len(kinds) == 1:
        return kinds[0]
    types = {_ref_type(ref, nodes) for ref in _type_refs(nodes[node_id])} - {None}
    return types.pop() if len(types) == 1 else None


def _type_refs(node: Any) -> list[str]:
    """Return the inputs that give the output of `node` its type: the `any_from` inputs that are not `@prev`."""
    return [ref for name, ref in node.input_items() if name in node.any_from and not ref.endswith("@prev")]


def check_structure(config: PipelineConfig) -> None:
    """Run the structural load checks of the pipeline spec on `config`."""
    nodes: dict[str, Any] = {}
    for node in config.nodes:
        if node.id in (RESERVED_NODE_ID, FRAME):
            raise ValueError(f"V-pipeline.graph-1: the node id {node.id!r} is reserved")
        if node.id in nodes:
            raise ValueError(f"V-pipeline.graph-1: the node id {node.id!r} is not unique")
        nodes[node.id] = node
    edges: dict[str, set[str]] = {node_id: set() for node_id in nodes}
    for node in config.nodes:
        for name, ref in node.input_items():
            if name not in node.input_ports:
                raise ValueError(f"V-pipeline.graph-5: {node.id}: a {node.type} node has no input {name!r}")
            source_id, _, prev = _port(ref, nodes, "V-pipeline.graph-2")
            if not prev and source_id != FRAME:
                edges[node.id].add(source_id)
        missing = [name for name in node.required_inputs if name not in node.inputs]
        if VARIADIC in node.input_ports and not node.inputs:
            missing = [VARIADIC]
        if missing:
            raise ValueError(f"V-pipeline.graph-6: {node.id}: missing input {missing[0]!r}")
    _check_acyclic(edges)
    for node in config.nodes:
        for name in node.point_names():
            if POINT_NAME.match(name) is None:
                raise ValueError(f"V-pipeline.graph-8: {node.id}: the point name {name!r} is not `<group>/<point>`")
        node.check(lambda ref: _ref_type(ref, nodes))
        for name, ref in node.input_items():
            accepted, given = node.input_ports[name], _ref_type(ref, nodes)
            if given is None:
                continue  # V-pipeline.graph-9 or V-node.first_of-1 refuses the node that gives this port
            if ref.endswith("@prev") and given not in INSTANCE_TYPES:
                raise ValueError(f"V-pipeline.graph-12: {node.id}.{name}: {ref!r} has the type {given}; `@prev` names only a boxes or a keypoints port")
            if given not in accepted:
                raise ValueError(f"V-pipeline.graph-3: {node.id}.{name} takes {' or '.join(accepted)}, but {ref!r} gives {given}")
        if node.any_from and not _type_refs(node):
            raise ValueError(f"V-pipeline.graph-9: {node.id}: each input that gives the output its type is `@prev`")
        _check_one_instance_source(node, nodes)
    for name, ref in config.outputs.items():
        if name not in OUTPUT_TYPES:
            raise ValueError(f"V-pipeline.outputs-1: the output key {name!r} is not one of {list(OUTPUT_TYPES)}")
        _port(ref, nodes, "V-pipeline.outputs-1", graph_input=False)
        given = _ref_type(ref, nodes)
        if given is not None and given != OUTPUT_TYPES[name]:
            raise ValueError(f"V-pipeline.outputs-4: the output {name} must name a {OUTPUT_TYPES[name]} port, but {ref!r} gives {given}")
    if "boxes" in config.outputs:
        _check_upright(config.outputs["boxes"], nodes)
    for span in config.instrumentation.timing_spans:
        node_id, _, span_name = span.partition(".")
        if (node_id, span_name) in ((RESERVED_NODE_ID, "run"), (FRAME, "decode"), (FRAME, "upload")):
            continue
        if node_id not in nodes or span_name not in nodes[node_id].timing_spans:
            raise ValueError(f"V-pipeline.timing-1: {span!r} names no timing span")
    tap_names: set[str] = set()
    for tap in config.instrumentation.taps:
        if tap.name in tap_names:
            raise ValueError(f"V-pipeline.taps-1: the tap name {tap.name!r} is not unique")
        tap_names.add(tap.name)
        _port(tap.port, nodes, "V-pipeline.taps-1", graph_input=False)


# Node type -> its rule and the inputs that must have one instance source (pipeline.graph, Behaviour item 8).
ONE_INSTANCE_SOURCE: dict[str, tuple[str, tuple[str, ...]]] = {
    "hold_boxes": ("V-node.hold_boxes-3", ("current", "previous", "previous_keypoints")),
    "merge": ("V-node.merge-7", ("body", *MERGE_PARTS)),
    "first_of": ("V-node.first_of-2", (VARIADIC,)),
    "boxes_from_points": ("V-node.boxes_from_points-7", ("keypoints", "previous_boxes", "reference_boxes", "boxes")),
    "gate": ("V-node.gate-3", ("value", "condition")),
    "smooth_keypoints": ("V-node.smooth_keypoints-5", ("keypoints", "boxes")),
}


def _instance(ref: str, nodes: dict[str, Any], seen: tuple[str, ...] = ()) -> tuple[str, int] | None:
    """Return the instance source and the `I` of a reference to a boxes or a keypoints port.

    At `I` > 1, each `@prev` adds one `@prev` to the instance source: `x@prev` is not row for row
    with `x` (pipeline.graph, Behaviour item 8). The result is None when a loop through `@prev`
    has no instance source. An `onnx_model` node with a `boxes` input counts as a top-down model,
    and each other one as an instance source: the host checks the role with the sidecar
    (V-node.onnx_model-2).
    """
    match = PORT_REF.match(ref)
    assert match is not None  # noqa: S101 (`_port` checked the reference)
    node = nodes[match["node"]]
    if node.id in seen:
        return None
    kept = next((item for name, item in node.input_items() if name == node.rows_from), None)
    found = (node.id, node.params.max_instances) if kept is None else _instance(kept, nodes, (*seen, node.id))
    if found is not None and match["prev"] is not None and found[1] > 1:
        return found[0] + "@prev", found[1]
    return found


def _check_one_instance_source(node: Any, nodes: dict[str, Any]) -> None:
    """Refuse a node whose inputs must go row for row and have two instance sources or two `I`."""
    rule, names = ONE_INSTANCE_SOURCE.get(node.type, ("", ()))
    refs = [ref for name, ref in node.input_items() if name in names and _ref_type(ref, nodes) in INSTANCE_TYPES]
    found = {source for source in (_instance(ref, nodes) for ref in refs) if source is not None}
    if node.type == "gate" and {rows for _, rows in found} == {1}:
        return  # at `I` = 1, a gate needs only the same number of rows
    if len(found) > 1:
        sources = ", ".join(f"{source} (I = {rows})" for source, rows in sorted(found))
        raise ValueError(f"{rule}: {node.id}: the inputs must have one instance source, but they have {sources}")


def _check_upright(ref: str, nodes: dict[str, Any]) -> None:
    """Refuse an output `boxes` that can hold a rotated box (V-pipeline.outputs-5).

    The walk follows each box that a node passes, also through `@prev`, to the node that makes
    the box. Only `boxes_from_points` with `target_rotation_deg` makes a rotated box.
    """
    todo, seen = [ref], set()
    while todo:
        node_id = PORT_REF.match(todo.pop())["node"]
        if node_id in seen:
            continue
        seen.add(node_id)
        node = nodes[node_id]
        if node.makes_rotated_box():
            raise ValueError(f"V-pipeline.outputs-5: the output boxes can hold a rotated box of the node {node_id} (target_rotation_deg)")
        todo += [item for name, item in node.input_items() if name in node.passes_boxes]


def _check_acyclic(edges: dict[str, set[str]]) -> None:
    """Raise when the same-frame edges make a cycle (`@prev` edges do not count)."""
    state: dict[str, int] = {}

    def visit(node_id: str, path: tuple[str, ...]) -> None:
        if state.get(node_id) == 2:
            return
        if state.get(node_id) == 1:
            cycle = " -> ".join((*path[path.index(node_id):], node_id))
            raise ValueError(f"V-pipeline.graph-4: the same-frame edges make a cycle: {cycle}")
        state[node_id] = 1
        for source_id in sorted(edges[node_id]):
            visit(source_id, (*path, node_id))
        state[node_id] = 2

    for node_id in sorted(edges):
        visit(node_id, ())


def load(params: dict[str, Any], input: dict[str, Any]) -> dict[str, bool]:
    """Run a load case of a vector file: `input.pipeline` is a pipeline file.

    The function has the calling convention of a node reference module. A file that the model
    refuses raises `ValueError` with the first rule ID of the load error. The model checks no
    rule that needs a sidecar: the model keys of a load case are placeholders.
    """
    try:
        PipelineConfig.model_validate(input["pipeline"])
    except ValueError as error:
        rule = re.search(r"V-[a-z_.]+-\d+", str(error))
        raise ValueError(f"{rule.group(0) if rule else 'no-rule'}: the pipeline does not load") from None
    return {"loads": True}
