"""The example sidecars of `model-sidecars/examples/`, and the keys that the sidecar spec defines.

`tools/tests/test_examples.py` and the conformance suite of `model-sidecars/` use it. The examples
follow the `detectors/` layout, so their `$ref` paths resolve with that folder as the sidecar root.
"""

import functools
import re
from pathlib import Path

import sidecar_sections
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_ROOT = REPO_ROOT / "model-sidecars" / "examples"
EXAMPLES_DETECTORS = EXAMPLES_ROOT / "detectors"


def is_sidecar(path: Path) -> bool:
    """The rule of `tools/sidecar_trace.py`: `schema_version`, and `model_id` equal to the file name."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return (
        isinstance(data, dict)
        and "schema_version" in data
        and data.get("model_id") == path.stem
    )


def example_paths() -> list[Path]:
    """Every example sidecar."""
    return sorted(p for p in EXAMPLES_DETECTORS.rglob("*.yaml") if is_sidecar(p))


def example_key(path: Path) -> str:
    return path.relative_to(EXAMPLES_ROOT).as_posix()


SPEC_ROOT = REPO_ROOT / "model-sidecars"
# The keys of these maps are names (sizes, precisions, overlay parts), not fields.
NAME_KEYED_MAPS = {
    "sizes",
    "precision_artifacts",
    "dtype",
    "normalization_by_precision",
    "parts",
    "groups",  # sizes.<size>.score_map.groups: the keys are landmark-schema group names
}
# These map keypoint names to sources. The check does not read inside them.
KEYPOINT_MAPS = {"derived_points"}
# The section of the landmark schema files defines the keys of a schema file, not of a sidecar.
SCHEMA_FILE_SECTION = SPEC_ROOT / "post" / "keypoint" / "landmark-schema.md"
REMOVED_KEYS = frozenset({"canonical_mapping"})  # ADR-23F5: the field left the sidecar spec


@functools.cache
def defined_keys() -> frozenset[str]:
    """Each name in backticks in a heading or a Field table of the spec index or a section file.

    The field path of each `selectors` item of a section also counts, for example
    `batching.batch_conversion`, which no Field table names. A dotted name such as `keypoint.skeletons[].edges` defines each of its parts. The index gives the
    top-level keys, for example `batching`. The check skips `post/keypoint/landmark-schema.md`,
    because it defines the keys of a schema file. `REMOVED_KEYS` holds a key that a frozen heading
    or a schema-file heading still names, for example `canonical_mapping`.
    shortcut: a name, not a path. A defined key in the wrong place passes. Check paths when the
    Fields tables give full paths.
    shortcut: the check does not read inside `derived_points`, and each word
    in backticks in a heading counts, also a value such as `none`. Parse the Field column only when
    a misspelt key passes.
    """
    names: set[str] = set()
    paths = [SPEC_ROOT / "sidecar-spec.md"]
    paths += [p for folder in ("format", "common", "pre", "post") for p in (SPEC_ROOT / folder).rglob("*.md")]
    paths.remove(SCHEMA_FILE_SECTION)
    for path in paths[1:]:
        front, _ = sidecar_sections.parse_front_matter(path.read_text(encoding="utf-8"), str(path))
        for selector in front.get("selectors") or []:
            names.update(re.findall(r"\w+", str(selector).split("=")[0]))
    for path in paths:
        fence = field_table = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("```"):
                fence = not fence
            field_table = line.startswith("|") and (field_table or line.startswith("| Field |"))
            if fence:
                continue
            text = line if line.startswith("#") else line.split("|")[1] if field_table else ""
            for name in re.findall(r"`([^`]+)`", text):
                names.update(re.findall(r"[$\w]+", name))
    names.update(("scale", "mean", "std"))  # `pre/normalization.md` gives the keys of a `custom` normalization in its Mode table
    return frozenset(names) - REMOVED_KEYS


def unknown_keys(node: object, parent: object = None) -> list[str]:
    if isinstance(node, list):
        return [key for item in node for key in unknown_keys(item, parent)]
    if not isinstance(node, dict):
        return []
    found = []
    for key, value in node.items():
        if parent not in NAME_KEYED_MAPS and str(key) not in defined_keys():
            found.append(str(key))
        if key not in KEYPOINT_MAPS:
            found += unknown_keys(value, key)
    return found
