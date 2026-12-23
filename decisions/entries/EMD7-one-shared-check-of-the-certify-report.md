# EMD7 — One shared check of the certify report of each package

**Status:** absorbed into [`implementer-guide.md#the-suites-and-their-adapter-functions`](../../implementer-guide.md#the-suites-and-their-adapter-functions),
[`implementer-guide.md#change-what-the-code-writes`](../../implementer-guide.md#change-what-the-code-writes),
[`tools/check_certify_report.py`](../../tools/check_certify_report.py), 2026-12-23 (direct commit to `main`).
Accepted 2026-12-23 (user, in the task on the conformance process).

## Decision

1. `tools/check_certify_report.py` checks a module report against
   [`report-format.md`](../../certify-reports/report-format.md). Its docstring gives the sections.
2. The suite `certify-reports` runs it on the reports that `certify_reports()` of each adapter gives.
3. A package makes these reports with its real report code. One check passed, and one check failed with facts.
4. A program changes what it writes only after the spec changed.

## Reason

- The suite checked only the template file. skellytracker, skellycam and freemocap each had their own
  copy of the report rules, and the copies were different: only one of them checked the types of the facts.
- A report of a real run needs hardware. The packages have stand-ins of the hardware in their tests.

## Consequences

- A package that moves its pin past this entry gives `certify_reports()`, or a row with a reason in its
  expected results.
- A package keeps its own tests for the rules that only it knows, for example its list of check names.

## Alternatives rejected

- A JSON Schema. It cannot check a rule between two fields, for example the evidence reasons.
- The checks of the relay of skellycertify. The relay accepts more than a writer can write, and it is
  JavaScript.
