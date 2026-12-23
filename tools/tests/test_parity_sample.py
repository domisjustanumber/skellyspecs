"""The sample parity files in `model-sidecars/examples/parity/` are what `tools/make_parity_sample.py` makes."""

from __future__ import annotations

from pathlib import Path

import make_parity_sample as mps
import numpy as np
import parity_check
import yaml


def test_the_tracked_sample_passes_the_parity_check_and_equals_a_new_build(tmp_path: Path) -> None:
    mps.build(tmp_path)
    assert parity_check.parity_problems(tmp_path) == []
    assert parity_check.parity_problems(mps.SAMPLE_DIR) == []
    new = yaml.safe_load((tmp_path / "parity.yaml").read_text(encoding="utf-8"))
    tracked = yaml.safe_load((mps.SAMPLE_DIR / "parity.yaml").read_text(encoding="utf-8"))
    # The time in a zip member changes the bytes of the array file, so compare the arrays.
    new["files"][0].pop("sha256")
    tracked["files"][0].pop("sha256")
    assert new == tracked
    with np.load(mps.SAMPLE_DIR / mps.ARRAY_FILE, allow_pickle=False) as data:
        assert set(data.files) == set(mps.arrays())
        for name, array in mps.arrays().items():
            assert data[name].dtype == array.dtype
            np.testing.assert_array_equal(data[name], array)
