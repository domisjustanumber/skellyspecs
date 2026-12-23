"""The adapter fixture that the conformance suites share (implementer-guide.md).

A suite reaches an implementation only through its adapter: the module that `SKELLYSPECS_ADAPTER`
names. When the adapter does not have a function, or the function raises `NotImplementedError`, the
test is skipped. The runner then needs a row for it in the expected results.
"""

from __future__ import annotations

import importlib
import os
from typing import Any

import pytest


class Adapter:
    """The adapter module. A function that it does not have skips the test."""

    def __init__(self, name: str) -> None:
        self._name, self._module = name, importlib.import_module(name)

    def __getattr__(self, name: str) -> Any:
        function = getattr(self._module, name, None)
        if function is None:
            pytest.skip(f"{self._name} has no {name}")

        def call(*args: Any) -> Any:
            try:
                return function(*args)
            except NotImplementedError as error:
                pytest.skip(f"{self._name}.{name}: {error or 'not implemented'}")

        return call


@pytest.fixture(scope="session")
def adapter() -> Adapter:
    name = os.environ.get("SKELLYSPECS_ADAPTER")
    if not name:
        pytest.fail("no adapter: set SKELLYSPECS_ADAPTER to its importable module (implementer-guide.md)", pytrace=False)
    return Adapter(name)
