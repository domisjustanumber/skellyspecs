# J4HZ — Smaller spec tools after the code review

**Status:** accepted, 2026-12-23 (user: approval of the changes of the code review of 2026-12). The items
marked "choice" are details that the implementing session chose.

## Decision

1. `tools/check_ste_tokens.py` compares a Markdown file with its version at a commit. It has no option
   `--allow` and no YAML reader of its own. It also reports a sign, a unit, a comparison sign, a changed
   word such as `float32`, and two swapped table cells. This replaces the command line of item 8 of
   [ADR-71ZK](71ZK-step-split-between-skellyspecs-and-skellytracker.md). The other rules of that item stay.
2. `tools/intake_bundle.py` has one command, `pack --dry-run`. It checks the payload folder in place.
   `tools/reference_check.py` has the static check of a reference module. `tools/parity_check.py` has the
   check of the parity files.
3. `tools/old_bundles.py` has the commands `list`, `verify`, `record` and `pack` for the bundles from before
   [ADR-S0TT](S0TT-spec-changes-and-models-come-as-issues-and-prs.md). The [open work](../open-work.md)
   gives the time to delete it.
4. Choice: the dry run gives a finding for a text file with a BOM or CRLF. Before, it converted a copy and
   gave no finding. A PR holds the file as it is.
5. Choice: the dry run gives a finding when `base`, `depends_on`, `contributes_to` or `related` is not
   empty, and when the slug of a proposal is the slug of an old record. No new bundle goes to `intakes/`.
6. Choice: private data, a bad link, a refused file and a missing external file are findings. They do not
   stop the check, so one run shows all of them.
7. `tools/sidecar_refs.py` reads its result again before it writes. It refuses a sidecar when a hash is not
   in its place. When a write fails, no file changes.
8. Choice: `tools/sidecar_refs.py` refuses a `$ref` in place of `precision_artifacts` or of one artifact.
   Such a `$ref` stays legal in the spec, but the tool cannot find the artifacts behind it.
9. A conformance run loads no maintenance tool. `tools/plain_data.py` holds the helpers that the vector
   tools share.

## Reason

- The old token tool had 758 lines, and it missed two swapped default cells, `-90` to `90`, and `10ms` to
  `20ms`.
- The dry run wrote a bundle to a temporary folder and then checked it as an old bundle. The current
  workflow has no such bundle.
- The hash tool could write a hash to a wrong place, or skip an artifact with no message.
- A conformance run of a program loaded 18 modules of this repository. It needs 3.

## Consequences

- skellytracker must change the imports of its gate in the commit that moves its pin to this commit.
- The token tool does not read setext headings, indented code blocks and table rows with no first pipe.

## Evidence

- The old and the new token tool ran on the 152 changed file pairs of the spec Markdown in the history of
  this repository. Each tool reports the same 150 pairs.
- `verify` of the old and of the new file ran on the 14 real bundles of `intakes/` in skellytracker. The
  198 findings are equal.
- `tools/make_vectors.py --check` passes. The vector files did not change.

## Alternatives rejected

- **Scan the fragment behind a `$ref` in place of the artifacts.** No sidecar uses this form. An error is
  smaller and safe.
- **Delete the old commands now.** The open work keeps them until the first model PR is merged.
