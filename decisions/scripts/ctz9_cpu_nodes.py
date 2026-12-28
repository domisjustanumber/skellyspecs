"""Count the nodes on the CPU EP of ONNX files on one GPU EP (ADR-CTZ9).

Run it in an environment that holds skellytracker and the EP pack:

    python decisions/scripts/ctz9_cpu_nodes.py cuda <file or folder> ...
"""

import collections
import sys
from pathlib import Path

import onnx
from skellytracker.core.eps import build_session

key, *paths = sys.argv[1:]
for path in (Path(name) for name in paths):
    for file in sorted(path.rglob("*.onnx")) if path.is_dir() else [path]:
        opset = next(item.version for item in onnx.load(file).opset_import if item.domain == "")
        session, report = build_session(file, execution_provider=key)
        groups = [group for group in session.get_provider_graph_assignment_info() if group.ep_name == "CPUExecutionProvider"]
        ops = collections.Counter(node.op_type for group in groups for node in group.get_nodes())
        print(file.name, f"opset {opset}, nodes on the CPU EP: {report.cpu_nodes}", dict(ops), flush=True)
        del session
