"""The pipeline model of the implementation agrees with the spec (ADR-3SF2 item 3)."""

import json
import re
from pathlib import Path
from typing import Any

MODULE = Path(__file__).resolve().parents[2]
SCHEMA = MODULE / "pipeline.schema.json"


def test_the_config_model_has_the_schema_of_the_spec(adapter: Any) -> None:
    assert adapter.pipeline_config_schema() == json.loads(SCHEMA.read_text(encoding="utf-8"))


def test_the_shipped_schema_file_is_a_copy(adapter: Any) -> None:
    assert adapter.pipeline_schema_file().read_bytes() == SCHEMA.read_bytes(), "copy tracker-pipelines/pipeline.schema.json"


def test_the_versions_are_the_versions_of_the_changelog(adapter: Any) -> None:
    """V-pipeline.file-1: the version headings and the pre-release lines."""
    revisions = (MODULE / "changelog.md").read_text(encoding="utf-8").split("\n## Revisions\n")[1]
    versions = re.findall(r"^### (\d+\.\d+\.\d+)$", revisions, re.M) + re.findall(r"^- Pre-release (\S+):", revisions, re.M)
    assert versions and sorted(adapter.pipeline_versions()) == sorted(versions)
