"""The static check of a reference module of a contributor (ADR-AD33, item 2).

The check reads a Python file as text with `ast`. It never imports, compiles or runs it. This module
uses only the standard library.
"""

from __future__ import annotations

import ast
import importlib.util
import re
import types
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC = "model-sidecars"
SECTION_FOLDERS = ("format", "common", "pre", "post")
PIPELINE_SPEC = "tracker-pipelines"  # node.<type> sections, records and entries (ADR-3SF2, item 7)

# The section IDs that ADR-88WQ and ADR-G3FA renamed. The frozen records and the decided entries keep the old
# IDs.
RENAMED_SECTIONS = {
    "post.det.outputs": "post.object.outputs",
    "post.det.decode": "post.object.decode",
    "post.det.selection.none": "post.object.selection.none",
    "post.det.selection.top_k": "post.object.selection.top_k",
    "post.det.selection.nms": "post.object.selection.nms",
    "post.pose.schema": "post.keypoint.schema",
    "post.pose.canonical_mapping": "post.keypoint.canonical_mapping",
    "post.pose.decode.simcc": "post.keypoint.decode.simcc",
    "post.pose.decode.coordinate": "post.keypoint.decode.coordinate",
    "post.pose.bottom_up": "post.keypoint.bottom_up",
    "post.overlay": "post.keypoint.overlay",
    "pre.resize.affine_person_crop": "pre.resize.affine_crop",
}

# The standard-library modules that a reference module can import. Each one only computes: it has
# no access to files, the network, processes, the environment or the interpreter.
REFERENCE_STDLIB = frozenset({
    "__future__",  # `annotations`
    "math", "cmath", "statistics",  # real and complex functions, means and medians
    "numbers", "fractions", "decimal",  # the number types and exact arithmetic
    "itertools", "functools", "operator",  # loops, `reduce` and the operators as functions
    "bisect", "heapq",  # sorted search and priority queues (top-k, NMS)
    "collections", "dataclasses", "enum", "typing", "copy",  # containers, records and type hints
})
REFERENCE_PACKAGES = frozenset({"numpy", "cv2"})
# Part 3 of a new profile of common.batch_conversion also imports onnx (ADR-JB5J).
PROFILE_MODULE = "common_batch_conversion"
# A use of one of these names gives a finding: code, the interpreter or the file system.
FORBIDDEN_NAMES = frozenset({
    "open", "eval", "exec", "compile", "__import__", "breakpoint", "help",
    "globals", "locals", "vars", "__builtins__", "__loader__", "__spec__", "__file__",
    "get_type_hints", "ForwardRef", "singledispatch", "singledispatchmethod",  # these evaluate annotation text
})
# The allowed modules expose these modules or entries as attributes, for example `cv2.os`,
# `typing.sys`, `enum.bltns` and `np.testing.measure` (which runs text as code). The check matches
# them on each attribute, on any receiver.
SYSTEM_NAMES = frozenset({
    "os", "sys", "importlib", "inspect", "builtins", "bltns", "subprocess", "types", "ctypes", "io",
    "pathlib", "shutil", "socket", "threading", "multiprocessing", "signal", "platform", "runpy",
    "pickle", "marshal", "gc", "tempfile", "glob", "urllib", "http", "codecs", "linecache",
    "tokenize", "pkgutil", "zipimport", "posix", "nt", "contextlib", "warnings", "copyreg",
    "modules", "environ", "getenv", "putenv", "system", "popen", "testing", "measure", "as_strided",
})
# A call that takes an attribute name: the name must be a string literal.
NAME_CALLS = {"getattr": slice(1, 2), "setattr": slice(1, 2), "delattr": slice(1, 2),
              "attrgetter": slice(None), "methodcaller": slice(0, 1)}
# The NumPy and OpenCV names that read or write a file, or load other code. The check matches
# them on each attribute, on any receiver.
FILE_NAMES = frozenset({
    "fromfile", "fromregex", "fromtextfile", "tofile", "memmap", "open_memmap", "genfromtxt",
    "DataSource", "ctypeslib", "f2py", "distutils", "imcount",
})
FILE_PREFIX = re.compile(r"^(load|save|read|write(?!able$)|dump|imread|imwrite)|_(load|save)", re.IGNORECASE)
# The OpenCV modules, classes and factories that load a model or a data file, also as the flat
# `dnn_*` and `<module>_*` aliases of opencv-contrib. The names after `haveImage` also decode bytes
# with an image codec, or open a device, a window, a thread or a native library. At each OpenCV
# release, `test_no_unreviewed_cv2_name_takes_a_path_or_a_model` names the new names to review.
CV2_FILE_PREFIX = re.compile(
    r"^(dnn|Face(Detector|Recognizer)|face_|(Base)?CascadeClassifier|haarcascade|HOGDescriptor|Tracker|legacy_"
    r"|rapid_|text(_|$)|wechat_qrcode|barcode|datasets|gapi|ml(_|$)|dpm_|linemod_|mcc_|ppf_match"
    r"|IStreamReader|utils(_|$)|File(Node|Storage)|Video(Capture|Writer)|samples|haveImage"
    r"|DISK|ALIKED|XFeat|LightGlueMatcher|createFromMemory|DPMDetector|getFacesHAAR|(quality_)?QualityBRISQUE"
    r"|(stereo_)?QuasiDenseStereo|createLearningBasedWB|createStructuredEdgeDetection|setOnDiskBuild|setBBResDir"
    r"|setTrainingPath|setParallelForBackend|FontFace|im(de|en)code|bootstrap$"
    r"|(bioinspired|cuda|ocl|ogl|videoio_registry|viz3d)(_|$)"
    r"|imshow|namedWindow|waitKey|pollKey|selectROI|startWindowThread|setMouseCallback|create(Trackbar|Button)"
    r"|destroy(All)?Window|moveWindow|resizeWindow|(get|set)WindowProperty|setWindowTitle|getWindowImageRect"
    r"|display(Overlay|StatusBar)|addText|(get|set)Trackbar|currentUIFramework)"
)
SECTION_MODULE = re.compile(r"^(format|common|pre|post|node)_[a-z0-9_]*[a-z0-9]$")
SAFE_DUNDERS = frozenset({"__name__", "__doc__", "__init__", "__post_init__", "__all__", "__main__"})
NOT_CONSTANT = (ast.Call, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
                ast.NamedExpr, ast.Await, ast.Yield, ast.YieldFrom)
# The one call that a class body can hold: a dataclass field with arguments that call nothing.
FIELD_CALLS = frozenset({"field", "dataclasses.field"})


def section_id(path: Path) -> str | None:
    match = re.search(r"^id:\s*(\S+)", path.read_text(encoding="utf-8"), re.MULTILINE)
    return match.group(1) if match else None


def section_modules(repo: Path = REPO_ROOT) -> set[str]:
    """Return the module name of each section of the spec, for example `pre_resize_letterbox`."""
    folders = [repo / SPEC / f for f in SECTION_FOLDERS] + [repo / PIPELINE_SPEC / "nodes"]
    ids = (section_id(p) for folder in folders for p in sorted(folder.rglob("*.md")))
    return {i.replace(".", "_") for i in ids if i}


def module_names(manifests: list) -> set[str]:
    """Return the module name of each string of the `sections` of the manifests, for example `post_object_clamp`."""
    sections = (s for m in manifests if isinstance(m, dict) for s in m.get("sections") or [])
    return {s.replace(".", "_") for s in sections if isinstance(s, str)}


def _bad_name(name: str) -> bool:
    """True for a name that reaches code, the interpreter, a process or a file."""
    private = name.startswith("_") and name not in SAFE_DUNDERS
    return (
        private or name in FORBIDDEN_NAMES or name in SYSTEM_NAMES or name in FILE_NAMES
        or bool(FILE_PREFIX.search(name)) or bool(CV2_FILE_PREFIX.match(name))
    )


def _runs(node: ast.AST | None) -> bool:
    """True when the expression calls code when Python evaluates it."""
    return node is not None and any(isinstance(n, NOT_CONSTANT) for n in ast.walk(node))


def _call_ok(node: ast.AST | None, callees: frozenset | None) -> bool:
    """True when the expression calls nothing, or is one call of `callees` (None: any) with arguments that call nothing."""
    if isinstance(node, ast.Call) and (callees is None or ast.unparse(node.func) in callees):
        return not any(_runs(p) for p in [node.func, *node.args, *(k.value for k in node.keywords)])
    return not _runs(node)


def _body_problems(body: list, where: str, in_class: bool = False) -> list[str]:
    """Return a finding for each statement of a module or class body that runs code at import.

    The header of a `def` or a `class` also runs at import: the decorators, the default values, the
    annotations, the bases and the keywords.
    """
    found = []
    for number, node in enumerate(body):
        docstring = number == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        if docstring or isinstance(node, (ast.Import, ast.ImportFrom, ast.Pass)):
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if isinstance(node, ast.ClassDef):
                header = [*node.bases, *(k.value for k in node.keywords)]
                found += _body_problems(node.body, f"the class {node.name}", in_class=True)
            else:
                a = node.args
                arguments = [*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg]
                header = [*a.defaults, *a.kw_defaults, node.returns, *(x.annotation for x in arguments if x)]
            if any(_runs(h) for h in header) or not all(_call_ok(d, None) for d in node.decorator_list):
                found.append(
                    f"line {node.lineno}: {where} runs code at import (the header of {node.name}); "
                    "a decorator can be one call with arguments that call nothing"
                )
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
        names = [n for t in targets for n in (t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t])]
        if (
            isinstance(node, (ast.Assign, ast.AnnAssign))
            and all(isinstance(n, ast.Name) for n in names)
            and _call_ok(node.value, FIELD_CALLS if in_class else frozenset())
            and not _runs(getattr(node, "annotation", None))
        ):
            continue
        test = ast.unparse(node.test) if isinstance(node, ast.If) else None
        type_checking = (
            test in ("TYPE_CHECKING", "typing.TYPE_CHECKING") and not node.orelse
            and all(isinstance(n, (ast.Import, ast.ImportFrom)) for n in node.body)
        )
        if not type_checking:
            found.append(
                f"line {node.lineno}: {where} runs code at import ({type(node).__name__}); "
                "use only a docstring, imports, constants and definitions"
            )
    return found


def reference_problems(path: Path, sections: object = ()) -> tuple[list[str], list[str]]:
    """Read one reference module as text and return (findings, the names of its top-level functions).

    The check parses the file with `ast` only. It never imports, compiles or runs it (ADR-AD33,
    item 2). A module can import NumPy, OpenCV, `REFERENCE_STDLIB` and a section module by its name:
    a section of the spec or a name in `sections` (the manifest `sections` of the bundle, its owner,
    its `base` and its `depends_on`, with `_` for `.`). A file next to the module does not count.
    `PROFILE_MODULE` can also import onnx. The check cannot prove that code is safe: the review of
    item 3 stays the gate.
    """
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
    except (OSError, UnicodeDecodeError, SyntaxError, ValueError) as exc:
        return [f"not a readable Python file: {type(exc).__name__}: {exc}"], []
    profile = path.stem == PROFILE_MODULE
    packages = REFERENCE_PACKAGES | ({"onnx"} if profile else set())
    spec_modules = section_modules()
    # A frozen record can import a section module by its old name (RENAMED_SECTIONS).
    spec_modules |= {o.replace(".", "_") for o, n in RENAMED_SECTIONS.items() if n.replace(".", "_") in spec_modules}
    # A new section name has a section folder prefix, so it cannot stand for `os`. It must also not
    # be an installed module, for example `pre_commit`: after the copy, the import would load that.
    # `find_spec` of a top-level name only searches the paths; it runs no code of the bundle.
    new = {n for n in sections if SECTION_MODULE.match(n)} - spec_modules
    installed = {n for n in new if importlib.util.find_spec(n) is not None}
    known = spec_modules | (new - installed)
    # The local names of onnx in a profile module: its own model files are its job.
    onnx_names = {
        (a.asname or a.name).split(".")[0]
        for n in ast.walk(tree) if profile and isinstance(n, ast.Import) for a in n.names if a.name.split(".")[0] == "onnx"
    }
    found = _body_problems(tree.body, "the module")
    named = set()  # the Name and Attribute nodes that a checked NAME_CALLS call uses
    for node in ast.walk(tree):
        line = f"line {getattr(node, 'lineno', '?')}"
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if isinstance(node, ast.ImportFrom) and node.level:
                found.append(f"{line}: a relative import")
                continue
            modules = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for module in modules:
                top, *rest = module.split(".")
                if isinstance(node, ast.ImportFrom) and top in known:
                    found.append(f"{line}: from {module} import: import the section module by its name")
                elif top in installed:
                    found.append(f"{line}: imports {module}: the section name is also the name of an installed module")
                elif top not in REFERENCE_STDLIB | packages | known:
                    found.append(f"{line}: imports {module}: not NumPy, OpenCV, a listed standard-library module or a section module")
                parts = rest + ([a.name for a in node.names] if isinstance(node, ast.ImportFrom) and top in packages else [])
                found += [f"{line}: imports {part} from {top}: it reaches a file or code" for part in parts
                          if part == "*" or (_bad_name(part) and not (top == "onnx" and profile))]
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else None
            if name == "input" and isinstance(func, ast.Name):
                found.append(f"{line}: calls input")
            if name in NAME_CALLS:
                named.add(func)
                if not all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in node.args[NAME_CALLS[name]]):
                    found.append(f"{line}: {name} with a name that is not a string literal")
        elif isinstance(node, ast.Name) and node not in named and (node.id in FORBIDDEN_NAMES or node.id in NAME_CALLS):
            found.append(f"{line}: uses {node.id}")
        elif isinstance(node, ast.Attribute) and node not in named and (_bad_name(node.attr) or node.attr in NAME_CALLS):
            root = node
            while isinstance(root, ast.Attribute):
                root = root.value
            if not (isinstance(root, ast.Name) and root.id in onnx_names and not node.attr.startswith("_")):
                found.append(f"{line}: uses the attribute {node.attr}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            parts = [p for p in node.value.split(".") if p.isidentifier() and p.strip("_") and _bad_name(p)]
            found += [f"{line}: the string {node.value!r} names {p}" for p in parts]
    functions = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return found, functions


def static_module(name: str, functions: list[str]) -> types.ModuleType:
    """Return a module object that has only the given function names. No line of the file runs."""
    module = types.ModuleType(name)
    for function in functions:
        def stub() -> None: ...
        stub.__module__ = name
        setattr(module, function, stub)
    return module
