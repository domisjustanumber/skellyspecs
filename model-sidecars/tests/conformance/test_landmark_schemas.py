"""Each landmark schema file of the implementation follows the landmark schema rules (ADR-23F5, ADR-3DQA).

- `V-post.keypoint.landmark_schema-1` to `-4`, `V-post.keypoint.canonical_mapping-1` and `-2` on each schema file;
- `V-post.keypoint.schema-10` and `-11` on each keypoint example.
"""

import math
import re
from pathlib import Path
from typing import Any

import pytest
from plain_data import unique_yaml
from sidecar_examples import EXAMPLES_ROOT, example_key, example_paths

SCHEMA_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
GROUP_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
BAD_CHARACTER = re.compile(r"[/\s]")


@pytest.fixture
def schemas(adapter: Any) -> list[tuple[Path, dict]]:
    """Each schema file of the registry folder of the implementation, with its data."""
    return [(path, load(path)) for path in sorted(adapter.landmark_schema_folder().glob("*.yaml"))]


def load(path: Path) -> dict:
    """Load a schema file and refuse a repeated key (V-post.keypoint.landmark_schema-1)."""
    return unique_yaml(path.read_text(encoding="utf-8"))


def point_names(schema: dict) -> list[str]:
    return [point for group in schema["groups"] for point in group["points"]]


def test_the_registry_holds_coco_wholebody(schemas: list[tuple[Path, dict]]) -> None:
    assert "COCO_WholeBody.yaml" in [path.name for path, _ in schemas]


def test_schema_file_has_its_keys(schemas: list[tuple[Path, dict]]) -> None:
    """V-post.keypoint.landmark_schema-1."""
    for path, schema in schemas:
        assert {"name", "source", "groups"} <= set(schema) <= {"name", "source", "groups", "canonical_mapping"}
        assert schema["name"] == path.stem
        assert SCHEMA_NAME.fullmatch(schema["name"])
        assert isinstance(schema["source"], str) and schema["source"].strip()


def test_schema_file_has_valid_groups(schemas: list[tuple[Path, dict]]) -> None:
    """V-post.keypoint.landmark_schema-2."""
    for path, schema in schemas:
        groups = schema["groups"]
        assert isinstance(groups, list) and groups
        names = []
        for group in groups:
            assert isinstance(group, dict), group
            assert {"name", "points"} <= set(group) <= {"name", "points", "crop_only"}, group
            assert isinstance(group["name"], str) and GROUP_NAME.fullmatch(group["name"]), group["name"]
            points = group["points"]
            assert isinstance(points, list) and points, group["name"]
            assert all(isinstance(point, str) for point in points), group["name"]
            names.append(group["name"])
        assert len(names) == len(set(names)), names


def test_schema_file_has_unique_point_names(schemas: list[tuple[Path, dict]]) -> None:
    """V-post.keypoint.landmark_schema-3."""
    for path, schema in schemas:
        names = point_names(schema)
        assert len(names) == len(set(names))
        assert not [name for name in names if BAD_CHARACTER.search(name)]


def crop_only_groups(schema: dict) -> list[dict]:
    return [group for group in schema["groups"] if group.get("crop_only") is True]


def test_schema_file_has_valid_crop_only_groups(schemas: list[tuple[Path, dict]]) -> None:
    """V-post.keypoint.landmark_schema-4."""
    for path, schema in schemas:
        for group in schema["groups"]:
            assert isinstance(group.get("crop_only", False), bool), (path.name, group["name"])


def is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def test_schema_file_has_a_valid_canonical_mapping(schemas: list[tuple[Path, dict]]) -> None:
    """V-post.keypoint.canonical_mapping-1 and V-post.keypoint.canonical_mapping-2."""
    for path, schema in schemas:
        mapping = schema.get("canonical_mapping")
        if mapping is None:
            continue
        groups = {group["name"] for group in schema["groups"]}
        points = set(point_names(schema))
        crop_groups = {group["name"] for group in crop_only_groups(schema)}
        crop_points = {point for group in crop_only_groups(schema) for point in group["points"]}
        assert isinstance(mapping, dict) and mapping
        for region, entries in mapping.items():
            assert region in groups and region != "face", region
            assert region not in crop_groups, region
            assert isinstance(entries, dict) and entries, region
            for name, source in entries.items():
                assert isinstance(name, str) and not BAD_CHARACTER.search(name), (region, name)
                if isinstance(source, str):
                    sources = [source]
                elif isinstance(source, list):
                    assert source and all(isinstance(s, str) for s in source), (region, name)
                    sources = source
                else:
                    assert isinstance(source, dict) and source, (region, name)
                    assert all(isinstance(s, str) and is_number(w) for s, w in source.items()), (region, name)
                    assert abs(math.fsum(source.values()) - 1) <= 1e-6, (region, name)
                    sources = list(source)
                assert set(sources) <= points, (region, name, set(sources) - points)
                assert not set(sources) & crop_points, (region, name, set(sources) & crop_points)


@pytest.mark.parametrize("path", example_paths(), ids=example_key)
def test_keypoint_example_names_a_registered_schema(adapter: Any, schemas: list[tuple[Path, dict]], path: Path) -> None:
    """V-post.keypoint.schema-10 and V-post.keypoint.schema-11."""
    sidecar = adapter.resolve_sidecar(path, EXAMPLES_ROOT)
    if "keypoint_detector" not in sidecar["role"]:
        return
    keypoint = sidecar["keypoint"]
    schema = {file.stem: data for file, data in schemas}[keypoint["landmark_schema"]]
    assert keypoint["point_names"] == point_names(schema)
    assert not [name for name in keypoint["point_names"] if BAD_CHARACTER.search(name)]
