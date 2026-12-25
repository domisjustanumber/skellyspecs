"""The pipeline model of the implementation agrees with the spec (ADR-3SF2 item 3)."""

import json
import tomllib
from pathlib import Path
from typing import Any

MODULE = Path(__file__).resolve().parents[2]
SCHEMA = MODULE / "pipeline.schema.json"


def test_the_config_model_has_the_schema_of_the_spec(adapter: Any) -> None:
    assert adapter.pipeline_config_schema() == json.loads(SCHEMA.read_text(encoding="utf-8"))


def test_the_shipped_schema_file_is_a_copy(adapter: Any) -> None:
    assert adapter.pipeline_schema_file().read_bytes() == SCHEMA.read_bytes(), "copy tracker-pipelines/pipeline.schema.json"


def test_the_versions_are_the_released_versions_and_the_current_one(adapter: Any) -> None:
    """V-pipeline.file-6: a host implements no older pre-release, because its rules changed (ADR-2T62)."""
    formats = tomllib.loads((MODULE.parent / "formats.toml").read_text(encoding="utf-8"))["format"]
    pipelines = next(fmt for fmt in formats if fmt["id"] == "tracker-pipelines")
    versions = {pipelines["current"], *(item["version"] for item in pipelines.get("version", []))}
    assert sorted(adapter.pipeline_versions()) == sorted(versions)
