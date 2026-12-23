"""Sample fields files and payloads of a contribution. The tests of the bundle tools use them, also in skellytracker."""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
HEAD = subprocess.run(  # noqa: S603
    ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],  # noqa: S607
    capture_output=True,
    text=True,
    check=True,
).stdout.strip()
SOURCE = "a" * 40


def proposal_fields(name: str = "box-clamp", contributor: str = "ultralytics-exporter", **extra) -> dict:
    return {
        "bundle_format": 1,
        "kind": "proposal",
        "name": name,
        "contributor": contributor,
        "source_commit": SOURCE,
        "spec_commit": HEAD,
        "sections": ["post.object.selection.nms"],
        "base": None,
        "depends_on": [],
        "contributes_to": None,
        "related": [],
        "external": [],
        **extra,
    }


def model_fields(**extra) -> dict:
    return {
        "bundle_format": 1,
        "kind": "model",
        "name": "yolo26",
        "contributor": "ultralytics-exporter",
        "source_commit": SOURCE,
        "spec_commit": HEAD,
        "sections": ["post.object.selection.nms"],
        "related": [],
        "verdict": "describes",
        "batch_conversion": "not applicable",
        "batch_conversion_reason": None,
        "batch_forced": "dynamic",
        "batch_forced_reason": "the exporter makes only a dynamic export",
        "no_static_reason": None,
        "external": [],
        **extra,
    }


YOLOX_SIDECAR = REPO_ROOT / "model-sidecars/examples/detectors/object_detectors/yolox-person/yolox-person.yaml"


def pipeline_fields(**extra) -> dict:
    return {
        "bundle_format": 1,
        "kind": "pipeline",
        "name": "yolox-boxes",
        "contributor": "openmmlab-exporter",
        "source_commit": SOURCE,
        "spec_commit": HEAD,
        "sections": ["node.onnx_model"],
        "depends_on": [],
        "related": [],
        "external": [],
        **extra,
    }


def pipeline_file(sha: str | None = None, name: str = "openmmlab-exporter", key: str = "yolox-person@openmmlab-exporter") -> str:
    sha_line = f"\n      sidecar_sha256: {sha}" if sha else ""
    return (
        'schema_version: "2.0.0"\npipeline_id: yolox-boxes\n'
        f'source: {{name: {name}, version: "0.1.0"}}\n'
        "nodes:\n  - id: person\n    type: onnx_model\n    inputs: {image: frame.image}\n"
        f"    params:\n      key: {key}\n      size: m{sha_line}\n"
        "outputs:\n  boxes: person.boxes\n"
    )


def payload(tmp_path: Path, files: dict[str, str | bytes]) -> Path:
    source = tmp_path / "payload"
    for rel, data in files.items():
        path = source / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return source


def pipeline_payload(tmp_path: Path, text: str) -> Path:
    """The payload folder of a `pipeline` bundle whose pipeline file holds `text`."""
    return payload(tmp_path, {"pipeline.md": "A YOLOX box pipeline.\n", "yolox-boxes.pipeline.yaml": text})


NMS_VECTORS = REPO_ROOT / "model-sidecars" / "vectors" / "post.object.selection.nms.yaml"


def nms_vectors(*cases: dict) -> str:
    """The landed nms vector file with `cases` in place of its cases."""
    data = yaml.safe_load(NMS_VECTORS.read_text(encoding="utf-8"))
    return yaml.safe_dump({**data, "cases": list(cases)}, sort_keys=False)


def nms_case(number: int, **changes) -> dict:
    case = yaml.safe_load(NMS_VECTORS.read_text(encoding="utf-8"))["cases"][number]
    return {**case, **changes}


# A reference module that writes the file AD33_MARKER when it runs.
MALICIOUS = (
    "import os\n"
    "os.makedirs(os.path.dirname(os.environ['AD33_MARKER']), exist_ok=True)\n"
    "with open(os.environ['AD33_MARKER'], 'w') as handle:\n    handle.write('ran')\n\n\n"
    "def run(params, input):\n    return {'y': input['x']}\n"
)
