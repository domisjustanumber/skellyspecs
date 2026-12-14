# Certify Report Format Rules

These rules apply to work on the certify report format. The root [`AGENTS.md`](../AGENTS.md) also
applies.

- The decision log of the format is in [`decisions/`](decisions/README.md). Read it with the root
  log. An entry whose files are all in `certify-reports/` goes there. An entry with files in another
  module goes in the [root log](../decisions/README.md).
- Each change of the format has a decision entry, a step of the version with
  `tools/format_versions.py bump certify-reports`, and a heading in
  [section 8](report-format.md#8-versioning-of-the-format)
  ([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- When the relay of skellycertify checks a field or a value that a change touches, the change also
  needs a change of the relay. Name that work in [`decisions/open-work.md`](decisions/open-work.md).
  This repository does not change skellycertify.
