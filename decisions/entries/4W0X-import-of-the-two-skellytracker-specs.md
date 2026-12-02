# 4W0X — Import of the sidecar spec and the pipeline spec from skellytracker

**Status:** accepted, 2026-12-02 (user; the import that [ADR-YYP7](YYP7-skellyspecs-one-repository-for-the-specs.md) item 7 gives).

## Decision

1. **Source.** `model-sidecars/` is a copy of `specs/model-sidecar/` and `tracker-pipelines/` is a
   copy of `specs/pipeline/` of skellytracker commit `54c879e21af5113669b37fe25506e495dd26ecbc`. The copy is not a history split.
   The exporter guide is not in this import.
2. **Script.** [`import_from_skellytracker.py`](../scripts/import_from_skellytracker.py) made the
   copy. Its docstring gives the rules:
   - a file of a proposal record is a byte copy;
   - the path text `specs/model-sidecar` is `model-sidecars`, and `specs/pipeline` is
     `tracker-pipelines`, except in a decided entry and in a script of a log;
   - a link to a file that has a place here gets its new relative path;
   - a link to an entry of the skellytracker root log is the plain text `skellytracker ADR-<ID>`;
   - each other link that leaves the two folders is its text and the path from the skellytracker
     root as code text;
   - a decided entry with a changed link gets one `_Edited` line with the kind `link repair`.
3. **Logs.** Each of the two folders keeps its module log. Each entry keeps its ID. No ID is also
   an ID of this repository. `module_logs` of `kit.toml` holds the two logs.
   `last_unlimited_entry` is 25, as in skellytracker: the entries 0008 to 0012 are older than the
   entry limit.
4. **Entries that a skellytracker entry supersedes.** The check tool needs a superseding entry of
   this repository. This entry is that entry for six entries of `model-sidecars/`. It changes no
   rule. The entry of skellytracker stays the source of the decision:
   0009 (skellytracker ADR-KDBD), 0012 (skellytracker ADR-0QKK), 0010 (skellytracker ADR-90CE),
   0011 and CRV0 (skellytracker ADR-JAA4), and YNX0 (skellytracker ADR-SS2E). The spec text states
   the rules that stay.
5. **Changelogs.** The path text is in normative files, so the fingerprint of each spec changes.
   Row 54 of the [sidecar changelog](../../model-sidecars/changelog.md#summary-of-changes) and row
   47 of the [pipeline changelog](../../tracker-pipelines/changelog.md) record the move. No rule
   for a sidecar or a pipeline changes. The vector file `post.unprojection.yaml` was made again:
   its note text wraps at a different word.
6. **Tools.** The 16 tool files and the 12 test files of the lists `MOVING` and `MOVING_TESTS` of
   skellytracker `tools/tests/test_intake_gate.py` are in `tools/` and `tools/tests/`, with the
   two folder names replaced. `tools/tests/conftest.py` is the kit file of both repositories.
7. **Pins.** The dependency group `specs` has the pins of skellytracker: numpy 2.5.5,
   opencv-contrib-python 5.1.0.95, pydantic 2.14.3, PyYAML 6.0.3 and scipy 1.18.1. The group
   `golden` goes from numpy 2.4.6 to 2.5.5, so that one numpy serves all groups.
   `tools/make_golden.py --check` gives the same golden files. `exclude-newer` goes to 2026-11-18,
   14 days before this entry. The root `conftest.py` leaves out the tests of the spec tools when
   the group is not installed, because the doc checks of CI install only `dev`.
8. **Skills.** The four skills come in two commits: a byte copy, then the port by the script with
   the argument `skills`.
9. **`TRACEABILITY.md`.** The matrix needs the sidecar resolver of the skellytracker package. It
   is made there, from the tool of the commit that skellytracker pins.

## Reason

- [ADR-YYP7](YYP7-skellyspecs-one-repository-for-the-specs.md) items 2, 7, 8 and 9.

## Evidence

- The script printed: 948 links to the root log as plain text, 117 links with a new relative
  path, 20 links as code text, 273 path texts, 47 record files as byte copies, and 24 decided
  entries with a link repair. For the skills: 110, 215, 17 and 67.
- pytest 9.1.1 with the groups `golden` and `specs`, on Windows 11: each test of the spec tools
  passes on numpy 2.5.5.

## Open work

See [open-work.md](../open-work.md).
