"""The template file of a package follows `certify-reports/failure-text.md`."""

import tomllib
from pathlib import Path
from typing import Any

from check_certify_templates import check_file

COMMON = Path(__file__).resolve().parents[2] / "common-templates.toml"


def test_template_file(adapter: Any) -> None:
    """The file has no error, and it has an entry for each reason code of the package.

    `common-templates.toml` holds the entries of the common codes, so the package needs none for them.
    """
    common = set(tomllib.loads(COMMON.read_text(encoding="utf-8"))["codes"])
    codes = set(adapter.certify_reason_codes())
    assert codes, "the adapter gives no reason code"
    errors = check_file(adapter.certify_templates(), sorted(codes - common))
    assert not errors, "\n".join(errors)
