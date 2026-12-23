"""The implementation gives the result of each case of `tracker-pipelines/vectors/`."""

from pathlib import Path
from typing import Any

import pytest
from conformance_vectors import check_vector, vector_params


@pytest.mark.parametrize(("data", "case"), vector_params(Path(__file__).resolve().parents[2] / "vectors"))
def test_vector(adapter: Any, data: dict[str, Any], case: dict[str, Any]) -> None:
    check_vector(adapter, data, case)
