"""Reference implementation of the pipeline section node.onnx_model: only the load cases.

Note:

- Section ID: node.onnx_model.
- Source: the section text tracker-pipelines/nodes/onnx_model.md.
- Imported section modules: pipeline_config. Fixtures: none.

The node runs a model, so it has no reference of its run. `load` checks the params that the
reference model can check with no sidecar.
"""

from __future__ import annotations

from typing import Any

import pipeline_config


def load(params: dict[str, Any], input: dict[str, Any]) -> dict[str, bool]:
    """Run a load case of the vector file on the reference model (`pipeline_config.load`)."""
    return pipeline_config.load(params, input)
