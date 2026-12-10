"""SFT-741 to SFT-745: Blender outputs, annotated videos, exports and logs (SPEC.md section 18)."""

from __future__ import annotations

import checks_folder as checks
import pytest


@pytest.mark.external("Blender addon")
def test_sft_741_blender_outputs():
    """SFT-741 (external: Blender addon) Writer: Blender outputs. Checks: SFF-847, SFF-848, SFF-849. No golden part."""
    checks.not_run_here()


@pytest.mark.external("freemocap")
def test_sft_742_annotated_videos():
    """SFT-742 (external: freemocap) Writer: annotated videos. Checks: SFF-850, SFF-851, SFF-852, SFF-853, SFF-896, SFF-897. No golden part."""
    checks.not_run_here()


@pytest.mark.external("freemocap")
def test_sft_743_exports():
    """SFT-743 (external: freemocap) Writer: exports. Checks: SFF-854 to SFF-859. No golden part: G3 holds no export."""
    checks.not_run_here()


@pytest.mark.parametrize("base", ["G03", "G01"], ids=["g3", "g1"])
def test_sft_744_hidden_export_files(reader, variant, base):
    """SFT-744 Reader: hidden export files. Checks: SFF-860.

    The case `g1` is the same input on a copy of G1, for stage 1a (ADR-YT1F item 3).
    """
    folder = variant(base)
    (folder / "exports" / ".staging-1").mkdir(parents=True)
    (folder / "exports" / ".staging-1" / "part.csv").write_bytes(b"frame_number\r\n")
    (folder / "exports" / ".publication.json").write_bytes(b"{}\n")
    raw = checks.read_bytes("full", reader, None, folder)
    assert b".staging-1" not in raw and b".publication.json" not in raw and b"part.csv" not in raw


@pytest.mark.external("freemocap")
def test_sft_745_logs():
    """SFT-745 (external: freemocap) Writer: logs. Checks: SFF-861. No golden part."""
    checks.not_run_here()


@pytest.mark.external("skellycam")
def test_sft_774_player_opens_an_annotated_folder():
    """SFT-774 (external: skellycam) Player: one folder of annotated videos. Checks: SFF-898. No golden part."""
    checks.not_run_here()
