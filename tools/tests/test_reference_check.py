"""The static check of a reference module, `tools/reference_check.py`. A payload is untrusted input (ADR-AD33)."""

from __future__ import annotations

import re
import types
from pathlib import Path

import pytest
import reference_check

CLEAN_MODULE = '''"""A clean reference module."""
from __future__ import annotations

import math
from typing import Any

import cv2
import numpy as np
import pre_resize_letterbox

LIMIT = 2 ** 8
NAMES: tuple = ("a", "b")


class Box:
    """A box."""

    size: int = 0

    def area(self) -> int:
        return self.size * self.size


def run(params: dict, input: dict) -> dict[str, Any]:
    scale = pre_resize_letterbox.run(params, input)["scale"]
    data = np.asarray(input["x"], dtype=np.float32).flags.writeable
    return {"y": math.floor(scale), "w": getattr(np, "float32"), "d": data, "c": cv2.INTER_LINEAR}


def inverse(params, input):
    return {"x": input["y"]}
'''


def reference_findings(tmp_path: Path, text: str, name: str = "post_object_clamp.py") -> list[str]:
    path = tmp_path / "check" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return reference_check.reference_problems(path)[0]


def test_the_static_check_passes_a_clean_module_and_finds_its_functions(tmp_path: Path) -> None:
    path = tmp_path / "post_object_clamp.py"
    path.write_text(CLEAN_MODULE, encoding="utf-8")
    assert reference_check.reference_problems(path) == ([], ["run", "inverse"])


@pytest.mark.parametrize(
    ("text", "finding"),
    [
        ("import os\n", "line 1: imports os: not NumPy"),
        ("import os as numpy\n", "line 1: imports os: not NumPy"),
        ("import importlib.util\n", "imports importlib.util"),
        ("from importlib import import_module\n", "imports importlib"),
        ("from . import post_object_decode\n", "line 1: a relative import"),
        ("from pre_resize_fit import run\n", "line 1: from pre_resize_fit import: import the section module"),
        ("import onnx\n", "imports onnx: not NumPy"),
        ("from numpy import load\n", "imports load from numpy"),
        ("from numpy import *\n", "imports * from numpy"),
        ("import numpy.ctypeslib\n", "imports ctypeslib from numpy"),
        ("from cv2 import dnn\n", "imports dnn from cv2"),
        ("import numpy as n\n\ndef run(p, i):\n    return n.load(i['f'])\n", "line 4: uses the attribute load"),
        ("import numpy as np\n\ndef run(p, i):\n    np.save('x', 1)\n", "uses the attribute save"),
        ("import numpy as np\n\ndef run(p, i):\n    i['a'].tofile('x')\n", "uses the attribute tofile"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.imread('x')\n", "uses the attribute imread"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.dnn.readNet('x')\n", "uses the attribute dnn"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.VideoCapture(0)\n", "uses the attribute VideoCapture"),
        ("def run(p, i):\n    return open('x').read()\n", "line 2: uses open"),
        ("def run(p, i):\n    return eval(i['x'])\n", "uses eval"),
        ("def run(p, i):\n    exec('x = 1')\n", "uses exec"),
        ("def run(p, i):\n    return compile('1', 'f', 'eval')\n", "uses compile"),
        ("def run(p, i):\n    return __import__('os')\n", "uses __import__"),
        ("def run(p, i):\n    breakpoint()\n", "uses breakpoint"),
        ("def run(p, i):\n    return input()\n", "line 2: calls input"),
        ("def run(p, i):\n    return globals()\n", "uses globals"),
        ("def run(p, i):\n    return __builtins__\n", "uses __builtins__"),
        ("def run(p, i):\n    return __loader__\n", "uses __loader__"),
        ("def run(p, i):\n    return vars(i)\n", "uses vars"),
        ("def run(p, i):\n    return ().__class__.__bases__\n", "uses the attribute __class__"),
        ("import numpy as np\n\ndef run(p, i):\n    return getattr(np, 'lo' + 'ad')\n", "getattr with a name that is not"),
        ("import numpy as np\n\ndef run(p, i):\n    return getattr(np, 'load')\n", "the string 'load' names load"),
        ("import numpy as np\n\ndef run(p, i):\n    return getattr(np, i['name'])\n", "getattr with a name that is not"),
        ("import operator\n\ndef run(p, i):\n    return operator.attrgetter('__globals__')(run)\n",
         "the string '__globals__' names __globals__"),
        ("def run(p, i):\n    g = getattr\n    return g(p, 'x')\n", "line 2: uses getattr"),
        ("print('hi')\n", "line 1: the module runs code at import (Expr)"),
        ("X = make()\n", "line 1: the module runs code at import (Assign)"),
        ("f = lambda: open('x')\n", "line 1: the module runs code at import (Assign)"),
        ("for i in range(2):\n    pass\n", "line 1: the module runs code at import (For)"),
        ("try:\n    import numpy\nexcept ImportError:\n    pass\n", "line 1: the module runs code at import (Try)"),
        ("class A:\n    x = make()\n", "line 2: the class A runs code at import (Assign)"),
        ("def run(p, i:\n", "not a readable Python file: SyntaxError"),
        # Code in the header of a definition or in an annotation also runs at import.
        ("import cv2\nX: cv2.add(1, 2)\n", "line 2: the module runs code at import (AnnAssign)"),
        ("import cv2\nif cv2.add(1, 2) or cv2.TYPE_CHECKING:\n    import math\n", "line 2: the module runs code at import (If)"),
        ("def run(p, i, _=make()):\n    pass\n", "line 1: the module runs code at import (the header of run)"),
        ("def run(p: make(), i):\n    pass\n", "(the header of run)"),
        ("def run(p, i) -> make():\n    pass\n", "(the header of run)"),
        ("@(lambda f: f)\ndef run(p, i):\n    pass\n", "(the header of run)"),
        ("@wrap(make())\ndef run(p, i):\n    pass\n", "(the header of run)"),
        ("class A(make()):\n    pass\n", "(the header of A)"),
        ("class A(metaclass=make()):\n    pass\n", "(the header of A)"),
        ("class A:\n    x: list = make(default=list)\n", "line 2: the class A runs code at import (AnnAssign)"),
        # The allowed modules reach os, sys and importlib, and NumPy runs text as code.
        ("import cv2\n\ndef run(p, i):\n    cv2.os.system('calc')\n", "uses the attribute os"),
        ("import cv2\n\ndef run(p, i):\n    cv2.importlib.import_module('x')\n", "uses the attribute importlib"),
        ("import typing\n\ndef run(p, i):\n    typing.sys.modules\n", "uses the attribute sys"),
        ("import dataclasses\n\ndef run(p, i):\n    dataclasses.inspect\n", "uses the attribute inspect"),
        ("import enum\n\ndef run(p, i):\n    enum.bltns\n", "uses the attribute bltns"),
        ("import statistics\n\ndef run(p, i):\n    statistics.random._os\n", "uses the attribute _os"),
        ("import numpy as np\n\ndef run(p, i):\n    np.testing.measure('1', 1)\n", "uses the attribute measure"),
        ("import collections\n\ndef run(p, i):\n    collections._sys\n", "uses the attribute _sys"),
        # The OpenCV factories that load a model or a data file.
        ("import cv2\n\ndef run(p, i):\n    cv2.FaceDetectorYN_create('m', '', (1, 1))\n", "uses the attribute FaceDetectorYN_create"),
        ("import cv2\n\ndef run(p, i):\n    cv2.dnn_Net()\n", "uses the attribute dnn_Net"),
        ("import cv2\n\ndef run(p, i):\n    cv2.TrackerNano_create()\n", "uses the attribute TrackerNano_create"),
        ("import cv2\n\ndef run(p, i):\n    cv2.wechat_qrcode_WeChatQRCode('m')\n", "uses the attribute wechat_qrcode_WeChatQRCode"),
        ("import cv2\n\ndef run(p, i):\n    cv2.CascadeClassifier_convert('a', 'b')\n", "uses the attribute CascadeClassifier_convert"),
        ("import cv2\n\ndef run(p, i):\n    cv2.data.haarcascades\n", "uses the attribute haarcascades"),
        ("import cv2\n\ndef run(p, i):\n    cv2.FileStorage('x', 0)\n", "uses the attribute FileStorage"),
        # OpenCV 5 adds model loaders. Other names open a device, a window, a thread or a native library.
        ("import cv2\n\ndef run(p, i):\n    return cv2.DISK_create('m.onnx')\n", "uses the attribute DISK_create"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.DISK.create('m.onnx')\n", "uses the attribute DISK"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.DISK_createFromMemory(b'')\n", "uses the attribute DISK_createFromMemory"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.ALIKED_create('m.onnx')\n", "uses the attribute ALIKED_create"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.LightGlueMatcher_create('m')\n", "uses the attribute LightGlueMatcher_create"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.LightGlueMatcher_createFromMemory(b'')\n",
         "uses the attribute LightGlueMatcher_createFromMemory"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.dpm.DPMDetector.create(['m.xml'])\n", "uses the attribute DPMDetector"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.face.getFacesHAAR(i['x'], 'c.xml')\n", "uses the attribute getFacesHAAR"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.quality.QualityBRISQUE_create('m', 'r')\n",
         "uses the attribute QualityBRISQUE_create"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.stereo_QuasiDenseStereo.create((1, 1), 'p')\n",
         "uses the attribute stereo_QuasiDenseStereo"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.xphoto.createLearningBasedWB('m')\n", "uses the attribute createLearningBasedWB"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.ximgproc.createStructuredEdgeDetection('m')\n",
         "uses the attribute createStructuredEdgeDetection"),
        ("import cv2\n\ndef run(p, i):\n    cv2.ANNIndex_create(2).setOnDiskBuild('f')\n", "uses the attribute setOnDiskBuild"),
        ("import cv2\n\ndef run(p, i):\n    cv2.saliency.ObjectnessBING_create().setTrainingPath('d')\n",
         "uses the attribute setTrainingPath"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.FontFace('f.ttf')\n", "uses the attribute FontFace"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.imdecode(i['b'], 1)\n", "uses the attribute imdecode"),
        ("import cv2\n\ndef run(p, i):\n    cv2.bootstrap()\n", "uses the attribute bootstrap"),
        ("import cv2\n\ndef run(p, i):\n    cv2.cuda.createGpuMatFromCudaMemory(1, 1, 0, 0)\n", "uses the attribute cuda"),
        ("import cv2\n\ndef run(p, i):\n    cv2.ocl.setUseOpenCL(True)\n", "uses the attribute ocl"),
        ("import cv2\n\ndef run(p, i):\n    cv2.parallel.setParallelForBackend('x')\n", "uses the attribute setParallelForBackend"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.videoio_registry.getBackends()\n", "uses the attribute videoio_registry"),
        ("import cv2\n\ndef run(p, i):\n    return cv2.bioinspired.Retina_create((1, 1))\n", "uses the attribute bioinspired"),
        ("import cv2\n\ndef run(p, i):\n    cv2.imshow('w', i['x'])\n", "uses the attribute imshow"),
        ("import cv2\n\ndef run(p, i):\n    cv2.waitKey(0)\n", "uses the attribute waitKey"),
    ],
)
def test_the_static_check_finds_each_kind_of_finding(tmp_path: Path, text: str, finding: str) -> None:
    findings = reference_findings(tmp_path, text)
    assert any(finding in f for f in findings), findings


# The cv2 names that the static check allows and that have a parameter name of RISKY_PARAMETER.
# Each one was reviewed on opencv-contrib-python 5.0.0.93: it only computes.
REVIEWED_CV2_NAMES = frozenset({
    "applyImageFeatures", "blendLinear", "calibrateMultiview", "calibrateMultiviewExtended", "drawContours",
    "getFontScaleFromHeight", "getTextSize", "grabCut", "matchesGraphAsString", "putText", "registerCameras",
    "registerCamerasExtended", "setMaxBufferSize", "setModelIter", "setWeightCoeff", "setWeights", "setWeightsList",
})


RISKY_PARAMETER = re.compile(
    r"(?i)file|path|dir|model|url|uri|xml|onnx|proto|weights|config|buffer|memory|address|cascade|font"
)


def test_no_unreviewed_cv2_name_takes_a_path_or_a_model() -> None:
    """Walk each cv2 module and class that the check allows. A new name with a risky parameter fails.

    Review each new name at an OpenCV release: refuse it in `CV2_FILE_PREFIX`, or add it to
    `REVIEWED_CV2_NAMES`. The walk reads only the signature lines of the docstrings.
    """
    cv2 = pytest.importorskip("cv2")
    found, seen, queue = set(), set(), [cv2]
    while queue:
        owner = queue.pop()
        if id(owner) in seen:
            continue
        seen.add(id(owner))
        for name in dir(owner):
            if name.startswith("__") or reference_check._bad_name(name):
                continue
            try:
                value = getattr(owner, name)
            except Exception:  # noqa: BLE001, S112 - a property of the class itself can raise
                continue
            doc = (getattr(value, "__doc__", None) or "") if callable(value) else ""
            if any(RISKY_PARAMETER.search(s) for s in re.findall(r"^\s*[\w.]+\((.*?)\)\s*->", doc, re.MULTILINE)):
                found.add(name)
            module = getattr(value, "__name__", "") if isinstance(value, types.ModuleType) else None
            if (module or "").startswith("cv2") or (isinstance(value, type) and (value.__module__ or "").startswith("cv2")):
                queue.append(value)
    assert sorted(found - REVIEWED_CV2_NAMES) == []


def test_the_static_check_allows_onnx_only_in_the_profile_module(tmp_path: Path) -> None:
    profile = "import onnx\n\ndef model_batch_convert(source, target, **kw):\n    onnx.save(onnx.load(source), target)\n"
    assert reference_findings(tmp_path, profile, "common_batch_conversion.py") == []
    assert reference_findings(tmp_path, profile, "post_object_clamp.py") != []


def test_the_static_check_allows_the_safe_headers_of_a_definition(tmp_path: Path) -> None:
    text = (
        "import dataclasses\nimport functools\nimport typing\nfrom dataclasses import dataclass, field\n"
        "if typing.TYPE_CHECKING:\n    import math\n\n\n"
        "@dataclass(frozen=True)\nclass P:\n    xs: list = field(default_factory=list)\n"
        "    ys: tuple = dataclasses.field(default=(1, 2))\n\n\n"
        "@functools.lru_cache(maxsize=None)\ndef run(params: dict, input: dict, scale: float = 1.0) -> dict:\n"
        "    return {}\n"
    )
    assert reference_findings(tmp_path, text) == []


def test_only_a_manifest_section_is_a_new_section_module(tmp_path: Path) -> None:
    """A file next to the module does not count, and a new section name must not be an installed module."""
    (tmp_path / "check").mkdir()
    (tmp_path / "check" / "post_new_section.py").write_text("", encoding="utf-8")
    path = tmp_path / "check" / "post_object_clamp.py"
    path.write_text("import os\nimport post_new_section\nimport pre_commit.util\n", encoding="utf-8")
    not_allowed = "not NumPy, OpenCV, a listed standard-library module or a section module"
    assert reference_check.reference_problems(path)[0] == [
        f"line 1: imports os: {not_allowed}",
        f"line 2: imports post_new_section: {not_allowed}",
        f"line 3: imports pre_commit.util: {not_allowed}",
    ]
    assert reference_check.reference_problems(path, {"post_new_section", "pre_commit", "os"})[0] == [
        f"line 1: imports os: {not_allowed}",
        "line 3: imports pre_commit.util: the section name is also the name of an installed module",
    ]


def test_the_new_name_of_each_renamed_section_is_a_section() -> None:
    assert {new.replace(".", "_") for new in reference_check.RENAMED_SECTIONS.values()} <= reference_check.section_modules()
