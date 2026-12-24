# 6V2R — The certify report format moves from skellycertify to skellyspecs

**Status:** accepted, 2026-12-11 (user; answer Q9 of the task "Move file format versions into
skellyspecs as SemVer", and [ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md) item 18).

## Decision

1. **Module.** The new module `certify-reports/` holds the certify report format.
   [`report-format.md`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/certify-reports/report-format.md) is a copy of `report-format.md` of
   skellycertify commit `cc7d6adb`. The copy is not a history split.
2. **Script.** [`import_from_skellycertify.py`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/decisions/scripts/import_from_skellycertify.py) made the
   copy. Its docstring gives the rules for each link.
3. **Entries.** The 29 entries of the format move to the module log
   [`certify-reports/decisions/`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/certify-reports/decisions/README.md) and keep their IDs. No
   ID is also an ID of this repository. The entries 0001, 6ARW, MM1F, TK35 and E6PB stay in
   skellycertify: they are about its log, its relay and its repository. A moved entry cites them as
   plain text `skellycertify ADR-<ID>`. The open work of the format moves with the entries. The open
   work of the relay stays.
4. **Owner.** skellyspecs gives the version of the format, as for each format
   ([ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md)). The owner of skellyspecs
   approves each change of the format. A change of the format has a decision entry in the module
   log.
5. **Version.** The schema id keeps the form `skellycertify.report/X.Y.Z`. The move changes no rule
   of the format, so the version stays `1.12.0`. `formats.toml` records `1.0.0` to `1.12.0` as
   released: the relay of skellycertify accepts each of them. Their first writer is not recorded.
   The next change of the format gives `1.13.0-alpha.1` or `2.0.0-alpha.1`.
6. **Changelog.** Section 8 of the format is its changelog. Each version of its list of changes is
   now a heading, with the same text. No other text of a change moves.
7. **skellycertify.** skellycertify keeps the relay, the issue form, `review.md` and the reports. Its
   `report-format.md` becomes a pointer to this module. It pins a commit of skellyspecs. Its log
   cites a moved entry as plain text `skellyspecs ADR-<ID>`.
8. **Kit values.** `module_logs` and `doc_paths` of `kit.toml` hold the new module. The kit value
   `NORMATIVE_DOCS` does not change in this commit: a change of a kit value goes through the kit.

## Reason

- The user's rule (2026-12-11): each file format takes its version from skellyspecs. The certify
  report is a file that the packages write and the relay reads.
- The user (answer Q9): move the format, keep the schema id, and keep the relay and the inbox in
  skellycertify.

## Evidence

- The script printed: 30 files moved, 533 links kept, 3 links with a new relative path, 29 links as
  code text, 2 links to a staying entry as plain text, and 13 decided entries with a link repair.

## Open work

See [open-work.md](../open-work.md) and the
[open work of the module](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/certify-reports/decisions/open-work.md).

_Edited 2026-12-23 (this branch): link repair._
