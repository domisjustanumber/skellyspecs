# P5TB — Format 1.13.0: failure facts from one word list

**Status:** absorbed into [`report-format.md` 3.4](../../report-format.md#34-check), [5.7](../../report-format.md#57-the-list-of-check-names-of-a-package), [5.8](../../report-format.md#58-what-a-check-writes), [5.9](../../report-format.md#59-failure-facts), 2026-12-14 (#2). Accepted 2026-12-14 (user; answers Q3 and Q4 of the task "Add the certification report
format changes to skellyspecs").

## Decision

1. A check or a section with the result `fail` can have `facts`: a flat object of at most 16
   failure facts ([report-format.md 3.4](../../report-format.md#34-check),
   [5.9](../../report-format.md#59-failure-facts)). `numbers` keeps the measurements.
2. skellyspecs owns the word list of the facts, [`failure-facts.toml`](../../failure-facts.toml).
   Each fact has a fixed type. A key that is not in the list is an error. A new fact needs a change
   of the list, a decision entry and a minor step of the format.
3. The first list: `error`, `hresult`, `errno`, `code`, `exit_code`, `stage`, `call`,
   `failed_index`, `requested_mode`, `granted_mode`, `usb_link`, `controller`, `hub_depth`,
   `active_providers`, `peak_vram_mib`, `driver` and `loaded_libraries`.
4. `loaded_libraries` holds base names of files only, from a fixed list of the package, with no
   path.
5. Each entry of the list of check names of a package can have `failure_facts`: the facts that the
   check can write. The package tests that a run writes no other fact for that check.
6. From 1.13.0, a check writes the facts of rules 3 and 4 of
   [5.8](../../report-format.md#58-what-a-check-writes) in `facts`, not in `numbers`.

## Reason

- skellycertify groups failures and writes their descriptions. It needs the same names for the
  same facts in each package. Facts in `numbers` have names that each package chooses.
- A fixed type for each fact keeps free text, paths and personal data out of the report.
- A separate object keeps the measurements of a passing check and the facts of a failure apart.

## Consequences

- skellytracker moves `error`, `hresult`, `errno`, `code` and `exit_code` from `numbers` to
  `facts`. A reader of an older report reads them from `numbers`.
- A package that needs a new fact waits for a change of skellyspecs.

## Alternatives rejected

- Facts in `numbers` with names that each package chooses. skellycertify cannot compare them.
- A list of facts for each package. A fact with one meaning gets two names.
- Free text with the error message. Rule 10 of section 6 forbids it, and it can hold a path or a
  name.

## Open work

[open-work.md](../open-work.md)
