"""The module report of a package follows `certify-reports/report-format.md`."""

from typing import Any

from check_certify_report import report_problems


def test_module_reports(adapter: Any) -> None:
    """Each report obeys the format. Together, the reports have a check that passed and a check with facts that failed."""
    codes = set(adapter.certify_reason_codes())
    reports = list(adapter.certify_reports())
    problems = [f"report {index}: {text}" for index, item in enumerate(reports) for text in report_problems(item, codes)]
    assert not problems, "\n".join(problems)
    checks = [check for report in reports for check in report["checks"]]
    assert any(check["result"] == "pass" for check in checks), "no report has a check that passed"
    assert any(check["result"] == "fail" and check.get("facts") for check in checks), "no failed check has facts"
