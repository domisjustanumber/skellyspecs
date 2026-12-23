"""The token list of `tools/check_ste_tokens.py`, on small texts."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import check_ste_tokens
import pytest

TABLE = "| Field | Default |\n|---|---|\n| `a` | 1 |\n| `b` | 2 |\n"
PROSE_TABLE = "| Field | Meaning |\n|---|---|\n| `a` | Old words. |\n"
RULES = "- [ ] `V-a-1` One.\n- [ ] `V-a-2` Two.\n"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        (TABLE, "| Field | Default |\n|---|---|\n| `a` | 2 |\n| `b` | 1 |\n"),
        ("Turn by -90 degrees.", "Turn by 90 degrees."),
        ("A 416x416 input.", "A 640x640 input."),
        ("Wait 10ms.", "Wait 20ms."),
        ("Below 1e-5.", "Below 2e-5."),
        ("The host uses float32.", "The host uses float64."),
        ("Keep x > 0.5.", "Keep x >= 0.5."),
        ("Keep a > b.", "Keep a >= b."),
        ("Use `a`.", "Use `b`."),
        ("`a` and `a`", "`a`"),
        ("## Fields\n", "### Fields\n"),
        ("[a](b.md)", "[a](c.md)"),
        ("---\nid: a\n---\n", "---\nid: b\n---\n"),
        ("```yaml\na: 1\n```\n", "```yaml\na:  1\n```\n"),
        (RULES, "- [ ] `V-a-2` One.\n- [ ] `V-a-1` Two.\n"),
        (PROSE_TABLE, PROSE_TABLE.replace("Meaning", "Type")),
    ],
)
def test_a_changed_token_is_listed(old: str, new: str) -> None:
    assert check_ste_tokens.changes(old, new)


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("The host passes `x` through 3 stages, see [a](b.md).\n", "Stages (3) take `x` from the host: [a](b.md) explains.\n"),
        ("a `b c` d", "a `b\nc` d"),
        ("It has 3. Then", "It has 3 then"),
        (PROSE_TABLE, PROSE_TABLE.replace("Old words.", "New text.")),
        (TABLE, TABLE.replace("|---|---|", "| --- | --- |")),
        (RULES, RULES.replace("One.", "First.")),
        ("# T\n\nText `x`.\n", "\ufeff# T\r\n\r\nText `x`.\r\n"),
        ("```\nx 1\n```\n\nText\n", "Text\n\n```\nx 1\n```\n"),
    ],
)
def test_a_rewording_that_keeps_each_token_is_not_listed(old: str, new: str) -> None:
    assert check_ste_tokens.changes(old, new) == []


def test_the_command_prints_utf8_and_exits_with_1_on_a_change(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):  # a git hook sets them to this repository
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("PYTHONUTF8", "0")
    file = tmp_path / "docs" / "a.md"
    file.parent.mkdir()
    file.write_text("Use x ≤ 3.\n", encoding="utf-8")
    identity = ["-c", "user.name=t", "-c", "user.email=info@freemocap.org"]
    for arguments in (["init", "--quiet"], ["add", "."], [*identity, "commit", "--quiet", "--no-verify", "-m", "one"]):
        subprocess.run(["git", *arguments], cwd=tmp_path, check=True)  # noqa: S603, S607

    def run() -> subprocess.CompletedProcess:
        command = [sys.executable, check_ste_tokens.__file__, "HEAD", "docs/a.md"]
        return subprocess.run(command, cwd=tmp_path, capture_output=True, check=False)  # noqa: S603

    assert (run().returncode, run().stdout) == (0, b"")
    file.write_text("Use x ≥ 3.\n", encoding="utf-8")
    result = run()
    assert result.returncode == 1, result.stderr
    assert "docs/a.md: operator '≤': 1 -> 0" in result.stdout.decode("utf-8")
