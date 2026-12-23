"""Leave out the tests of the spec tools when their dependency group `specs` is not installed.

The doc checks of CI install only the group `dev`. Run `uv run --group specs pytest` for all tests.
"""

import importlib.util

SPEC_TOOL_TESTS = (
    "test_changelog_revision.py",
    "test_examples.py",
    "test_intake_bundle.py",
    "test_land_fill.py",
    "test_old_bundles.py",
    "test_parity_check.py",
    "test_parity_sample.py",
    "test_pipeline_changelog.py",
    "test_pipeline_schema.py",
    "test_proposal_records.py",
    "test_reference_check.py",
    "test_retired_names.py",
    "test_sidecar_refs.py",
    "test_sidecar_trace.py",
    "test_traceability.py",
    "test_vectors.py",
)
NEEDED = ("numpy", "yaml", "cv2", "pydantic", "scipy")
if any(importlib.util.find_spec(name) is None for name in NEEDED):
    collect_ignore = [f"tools/tests/{name}" for name in SPEC_TOOL_TESTS]
