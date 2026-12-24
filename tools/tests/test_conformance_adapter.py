"""The test adapter seam of recording-files/tests/conformance/conftest.py (decisions YBT1, K4Y1 and 57Z4).

The fixtures `reader` and `writer` give the module that `SKELLYSPECS_ADAPTER` names. With no
adapter, a test that calls one fails with one line. A part that the adapter does not have skips the
test. The check runs pytest on a copy of the conftest.
"""

from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFTEST = ROOT / "recording-files" / "tests" / "conformance" / "conftest.py"
STUB = """
def read_folder(path, records=False, scope='full'):
    return path, records, scope


class TakeWriter:
    def __init__(self, folder, *, mode='capture'):
        if mode != 'capture':
            raise NotImplementedError('no conversion')

    def write_audio(self):
        raise NotImplementedError('no audio')
"""
TESTS = """
import pytest


def test_sft_701_reader(reader):
    assert reader.read_folder('take', scope='player') == ('take', False, 'player')


def test_sft_702_no_function(reader):
    reader.audio_details('take')


def test_sft_703_not_implemented(writer):
    with pytest.raises(ValueError):
        writer.TakeWriter('take', mode='conversion')


def test_sft_704_method_not_implemented(writer):
    writer.TakeWriter('take').write_audio()
"""


def run_pytest(tmp_path: Path, adapter: str | None) -> subprocess.CompletedProcess:
    suite = tmp_path / "tests" / "conformance"
    suite.mkdir(parents=True)
    shutil.copy(CONFTEST.parents[2] / "conformance.md", tmp_path / "conformance.md")
    shutil.copy(CONFTEST, suite / "conftest.py")
    (suite / "test_stub.py").write_text(TESTS, encoding="utf-8")
    (tmp_path / "stub_adapter.py").write_text(STUB, encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if not key.startswith("SKELLYSPECS_")}
    env["PYTHONPATH"] = os.pathsep.join([str(tmp_path), str(ROOT / "tools")])
    if adapter is not None:
        env["SKELLYSPECS_ADAPTER"] = adapter
    command = [sys.executable, "-m", "pytest", str(suite), "-q", "-rs", "-p", "no:cacheprovider", "--rootdir", str(suite)]
    return subprocess.run(command, capture_output=True, text=True, env=env, cwd=tmp_path)  # noqa: S603


def test_a_part_that_the_adapter_does_not_have_skips_the_test(tmp_path):
    done = run_pytest(tmp_path, "stub_adapter")
    assert "1 passed, 3 skipped" in done.stdout, done.stdout + done.stderr
    for reason in ("stub_adapter has no audio_details", "no conversion", "no audio"):
        assert reason in done.stdout, reason


def test_no_adapter_fails_with_one_line(tmp_path):
    done = run_pytest(tmp_path, None)
    assert "4 failed" in done.stdout, done.stdout + done.stderr
    assert done.stdout.count("no adapter: set SKELLYSPECS_ADAPTER") == 4


def test_the_javascript_command_comes_from_the_adapter_folder(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("conformance_conftest_adapter", CONFTEST)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.shutil, "which", lambda name: "node")
    monkeypatch.delenv(module.JS_ADAPTER, raising=False)
    with pytest.raises(pytest.fail.Exception, match="no JavaScript test adapter is configured"):
        module.js_command(Path("take"))
    script = tmp_path / "bin" / "read-folder.mjs"
    script.parent.mkdir()
    script.write_text("", encoding="utf-8")
    monkeypatch.setenv(module.JS_ADAPTER, str(tmp_path))
    assert module.js_command(Path("take"), records=True) == ["node", str(script), "take", "--records"]
