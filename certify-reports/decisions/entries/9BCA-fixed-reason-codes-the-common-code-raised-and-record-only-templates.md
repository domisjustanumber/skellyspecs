# 9BCA — Fixed reason codes, the common code `raised`, and templates for record-only codes

**Status:** accepted, 2026-12-14 (user; "Rework it", the answer to the gaps that the FreeMoCap task
found in the template file of freemocap).

## Decision

1. From 1.13.0, a reason code matches `^[a-z0-9][a-z0-9-]{0,63}$`. It is never the class name of
   an exception ([report-format.md 5.2](../../report-format.md#52-reason-codes)). A reader still
   accepts the older form in a report of a schema before 1.13.0.
2. A check that catches an error writes a code of the package that names the cause, when the check
   knows the cause. Else it writes the new common code `raised`
   ([5.3](../../report-format.md#53-common-reason-codes)). The class name of the exception is the
   fact `error`, with the new fact type `class-name`: `^[A-Za-z_][A-Za-z0-9_]{0,79}$`. The error
   number is the fact `errno` or `hresult` ([5.8](../../report-format.md#58-what-a-check-writes)
   rule 3, [5.9](../../report-format.md#59-failure-facts)).
   The fact type `word` keeps its own pattern `^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$`, so the facts
   `stage` and `active_providers` do not change.
3. A check with the result `not-run` or `record-only` and a reason can have `facts`
   ([3.4](../../report-format.md#34-check), [5.9](../../report-format.md#59-failure-facts)).
4. `results` of a template entry can hold `record-only`. A code that no check writes with `fail`
   needs no sentences ([failure-text.md 3](../../failure-text.md#3-an-entry)). The common entries
   of `timed-out`, `crashed` and `hung-at-exit` have `record-only`, because the row `exit` writes
   them with that result ([2.5](../../report-format.md#25-runtime-rules)).
5. These changes go into the pre-releases `1.13.0-alpha.3` of `certify-reports` and `1.0.0-alpha.2`
   of `certify-templates`.

## Reason

- The report format let a package use the class name of an exception as a reason code. The
  template checker allows only lower case codes. So such a code could never have an entry, and
  the CI of the package refuses a code with no entry.
- A class name is not a stable code. A new library version can raise another class for the same
  cause. One code with the class as a fact gives one entry and one text for the person, and the
  relay still groups the failures by the fact `error`.
- The format already writes a reason on a `record-only` row, for example `crashed` on the row
  `exit` and `over-frame-period` on the preview timing of freemocap. The templates allowed no entry
  for that result.

## Consequences

- skellytracker, skellycam and freemocap change each class-name code to a code of the package or
  to `raised`, with the facts `error` and `errno` or `hresult`.
- The relay accepts `facts` on a check with a reason, and refuses `facts` on a check with no reason.

## Alternatives rejected

- Let the template checker accept the class name as a code. Each exception class then needs its
  own entry and text, and a new class gives a code with no entry.
- Leave the codes of `record-only` checks out of the codes file of the CI. Then the CI does not
  find a code with no entry.

## Open work

[open-work.md](../open-work.md)
