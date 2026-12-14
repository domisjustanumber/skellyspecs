# Agent files and decision log

Read this page in phase 1, steps 5 and 6. The bootstrap kit gives the agent files, the decision log
and their rules. This page gives only the exporter additions. For each other rule, read the kit.

## Agent files

1. Make `AGENTS.md` and `CLAUDE.md` with the kit procedure.
2. Write the text of [project rules](../scaffold/agents-md-project-rules.md) in the project rules
   section of `AGENTS.md`.
3. After that section, copy the fenced block of
   [The block for the exporter `AGENTS.md`](../sidecars/README.md#the-block-for-the-exporter-agentsmd)
   without change. Replace only `<commit>` in its source line with the commit of the `skellyspecs`
   checkout.
4. Do not copy the "Sidecars" section of the sidecar part, and do not add links to the block. The
   block names each file by its path from the root of the exporter.
5. At the start of each session, compare the block in your `AGENTS.md` with the block in the
   `skellyspecs` checkout. If the block in that checkout changed, copy it again, with the new
   commit. Commit the change by itself.
6. Do not copy a skill of skellytracker into the exporter. The block names the skills
   `author-sidecar` and `propose-sidecar-change` by their paths in the `skellyspecs` checkout.
7. Keep `AGENTS.md` short. A procedure goes in this guide or in a kit skill, not in `AGENTS.md`.
   The skills of the kit are in `.agents/skills/`.

## Decision log

The kit gives the log in `decisions/`, its rules, its first entry and the check
`tools/check_decision_log.py`. Get the ID of each new entry with
`uv run python tools/check_decision_log.py --new`. The kit gives the citation forms.

- Cite a skellytracker entry with the repository name, for example `skellytracker ADR-0GHT`
  ([Path bases](../../model-sidecars/model-addition-workflow/reading-the-spec.md#path-bases)).
- A user decision is not evidence. Record it in words, as a decision entry of your log
  ([User decisions](../../model-sidecars/model-addition-workflow/rules.md#user-decisions)).
- Put each script that made a measurement of an entry in `scripts/` of the log, as the kit says.
- A sub-agent writes no entry. It reports each decision to you.

### Entries that this guide requires

| Phase and step | Entry |
|---|---|
| 1, step 4 | The scope: the families, sizes, precisions, the upstream library and the target EP keys. |
| 1, step 5 | The kit version and the kit commit, the skipped units, and the answers of the user to the kit questions. |
| 1, step 7 | The dependency on skellytracker (the path source and the checkout commit), and the folder names of the repository. |
| 2, step 1 | The source of each family ([Source of a family](environment.md#source-of-a-family)), and the environments with their versions. |
| 2, step 4 | Each graph change that the user decided ([Graph review](graph-review.md#procedure)). |
| 2, step 5 | The fp16 conversion, and each cause of an export that is not deterministic. |
| 2, sidecar steps | The folder of the payload drafts. Each waiver of the user, for example of an `unverified` row. Each family that the user removes from the scope. |
| End gate | The result of the end gate, with the skellyspecs commit of the spec text and the skellytracker commit of the package, and each bundle ID and version. |
| From the 2.0.0 pre-release | The change from the path source to the exact pin of the release. |

## Done when

- `AGENTS.md` has the project rules and the block, with the commit of the `skellyspecs` checkout.
- Each entry of the table above that applies exists, and `uv run python tools/check_decision_log.py`
  passes.
