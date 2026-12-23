"""Replace each `$ref` of a sidecar with the content of its target (`model-sidecars/format/composition.md`).

This is a tool of this repository, for the trace tool and the checks of the examples. It is not an
implementation for other repositories, and it does not validate the resolved sidecar. The checks of
this repository also run the suite `model-sidecars/tests/conformance/test_sidecar_examples.py` with
this module as the adapter.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import yaml

from plain_data import unique_yaml


def resolve_sidecar(path: Path, root: Path) -> Any:
    """Return the resolved content of the sidecar at `path`. Each file must stay inside `root`.

    Raise a `ValueError` that names the file and the rule that it breaks. `V-format.composition-5`
    is not checked here: `unknown_keys` of `sidecar_examples.py` checks it.
    """
    path, root = Path(path).resolve(), Path(root).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"{path}: the sidecar is outside the root {root}")
    return _parse(path.read_bytes(), path, root, (path,))


def _parse(data: bytes, path: Path, root: Path, stack: tuple[Path, ...]) -> Any:
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"{path}: V-format.composition-3: the file starts with a byte order mark")
    if b"\r" in data:
        raise ValueError(f"{path}: V-format.composition-3: the file has CRLF line endings")
    try:
        node = unique_yaml(data.decode("utf-8"))  # refuses a duplicate key: V-format.composition-6
    except (UnicodeDecodeError, yaml.YAMLError) as error:
        raise ValueError(f"{path}: cannot read the YAML: {error}") from error
    return _resolve(node, path, root, stack)


def _resolve(node: Any, path: Path, root: Path, stack: tuple[Path, ...]) -> Any:
    if isinstance(node, list):
        return [_resolve(item, path, root, stack) for item in node]
    if not isinstance(node, dict):
        return node
    if "$ref" not in node:
        return {key: _resolve(value, path, root, stack) for key, value in node.items()}
    where = f"{path}: `$ref` {node['$ref']!r}"
    if set(node) != {"$ref", "sha256"} or not isinstance(node["$ref"], str):
        raise ValueError(f"{where}: V-format.composition-1: the directive must have exactly a `$ref` path and `sha256`")
    if not isinstance(node["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", node["sha256"]):
        raise ValueError(f"{where}: V-format.composition-2: `sha256` must be a string of 64 lowercase hex characters")
    target = (path.parent / node["$ref"]).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"{where}: V-format.composition-4: the target is outside the root {root}")
    if target in stack:
        cycle = " -> ".join(str(file) for file in (*stack, target))
        raise ValueError(f"{where}: V-format.composition-1: cycle: {cycle}")
    if not target.is_file():
        raise ValueError(f"{where}: V-format.composition-1: the target does not exist")
    data = target.read_bytes()
    if hashlib.sha256(data).hexdigest() != node["sha256"]:
        raise ValueError(f"{where}: V-format.composition-2: `sha256` does not match the target")
    return _parse(data, target, root, (*stack, target))
