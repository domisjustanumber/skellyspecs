# KP71 — A change of a rule file needs a new format version or a note

**Status:** absorbed into [`README.md#file-format-versions-normative`](../../README.md#file-format-versions-normative), 2026-12-23
(direct commit to `main`). Accepted 2026-12-23 (user, in the task on the conformance process).

## Decision

1. `rules` of each format in `formats.toml` names the files that hold its rules.
2. `tools/format_versions.py check` fails when the text of these files is not the text that
   `rules_sha256` records for the current version. A change of line breaks and spaces only does not count.
3. `accept-rules` records the text. With no new version, it needs a note that tells why.
4. A format with `planned = true` has no rules files. Each other format has them.

## Reason

- The checks compared only version numbers. A rule could change with no new version, and no test saw it.
- A tool cannot tell a change of a rule from a better sentence. So a person or an agent states it, and the
  note is in the diff.
- [ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md) does not step a pre-release at each
  change. So a new version cannot be necessary for each change.

## Consequences

- Each change of the text of a rule file needs one more command.
- Two branches that change the rules of one format have a conflict in `formats.toml`. The second one runs
  `accept-rules` again.

## Alternatives rejected

- A comparison with the last commit. It needs the git history in CI, and it does not see a change of
  two commits.
- A list of each rule with its own version. The specs give the version of each rule in their text already.
