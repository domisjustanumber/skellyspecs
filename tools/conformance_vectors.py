"""Check an implementation against the vector files, for the conformance suites (implementer-guide.md)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest
import yaml
from plain_data import ROUND_DIGITS, clean
from vector_form import DATA_ONLY, NO_RULE, agrees, exact_unless_fractional

RULE = re.compile(r"V-[a-z][a-z0-9_.]*[a-z0-9]-\d+")
PATH_RULES = {"V-common.identity-7", "V-common.identity-8", "V-common.identity-9"}  # the rules of the path under the sidecar root
# The adapter gets only what the function needs: no answer, and no name of an implementation.
GIVEN_KEYS = ("id", "function", "params", "input")


def vector_params(folder: Path) -> list[Any]:
    """Each case of each vector file of `folder`, as `(data of the file, case)`."""
    files = [yaml.safe_load(path.read_text(encoding="utf-8")) for path in sorted(folder.glob("*.yaml"))]
    return [pytest.param(data, case, id=f"{data['section']}:{case['id']}") for data in files for case in data["cases"]]


def result_of(adapter: Any, section: str, case: dict[str, Any]) -> dict[str, Any]:
    """The result of the implementation, in the form of `expect`. A `ValueError` is a refusal."""
    if case.get("function") == DATA_ONLY:
        path = case["input"].get("path")
        failed = set(adapter.failed_rules(case["input"]["sidecar"], path))
        return {"failed": sorted(failed & PATH_RULES if path else {rule for rule in failed if rule.startswith(f"V-{section}-")})}
    try:
        return adapter.run_case(section, {key: case[key] for key in GIVEN_KEYS if key in case})
    except ValueError as error:
        found = RULE.search(str(error))
        return {"error": found.group(0) if found else NO_RULE}


def check_vector(adapter: Any, data: dict[str, Any], case: dict[str, Any]) -> None:
    result = clean(result_of(adapter, data["section"], case), digits=ROUND_DIGITS)  # the form of `expect`
    tolerance = exact_unless_fractional(data["tolerance"], case["input"], case["expect"])
    assert agrees(result, case["expect"], case, tolerance), f"\ngiven:    {result}\nexpected: {case['expect']}"
