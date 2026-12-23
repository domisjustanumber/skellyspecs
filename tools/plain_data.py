"""The plain data of a YAML file: the strict load, and the values that a vector file holds."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import yaml

# The decimals of a fraction in `expect`.
ROUND_DIGITS = 6
# From this size, a float is always whole; an int of it would write all of its digits.
EXACT_INT_LIMIT = 2.0**53


class _UniqueKeyLoader(yaml.SafeLoader):
    """A safe loader that refuses a duplicate key."""


def _mapping(loader: _UniqueKeyLoader, node: yaml.MappingNode, deep: bool = False) -> dict[Any, Any]:
    keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
    if len(keys) != len(set(map(str, keys))):
        raise yaml.YAMLError(f"duplicate key in the mapping at line {node.start_mark.line + 1}")
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def unique_yaml(text: str) -> Any:
    """Load YAML safely and refuse a duplicate key (V-pipeline.file-5)."""
    return yaml.load(text, Loader=_UniqueKeyLoader)  # noqa: S506 - a SafeLoader subclass


def read_yaml(folder: Path, rel: str) -> tuple[Any, str | None]:
    """Return (data, None), or (None, finding) for a file that YAML (or JSON) cannot read."""
    try:
        return yaml.safe_load((folder / rel).read_text(encoding="utf-8")), None
    except (yaml.YAMLError, ValueError):
        return None, f"{rel}: not valid YAML/JSON"


def clean(value: Any, *, digits: int | None = None) -> Any:
    """Return `value` as plain data; a whole float becomes an int.

    With `digits`, a fraction is rounded to that many decimals. Without it,
    a float keeps its exact value (inputs and parameters are never rounded).
    NaN and infinity stay as they are.
    """
    if value is None or isinstance(value, (bool, str)):
        return value
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        number = float(value)
        if not math.isfinite(number):
            return number
        if digits is not None:
            number = round(number, digits)
        if abs(number) >= EXACT_INT_LIMIT:
            return number
        return int(number) if number == int(number) else number
    if isinstance(value, dict):
        return {str(k): clean(item, digits=digits) for k, item in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean(item, digits=digits) for item in value]
    raise TypeError(f"cannot write {type(value).__name__}")
