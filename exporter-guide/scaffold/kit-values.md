# Kit values for an exporter

Use this page in steps 4 and 5 of [Phase 1: bootstrap](../phases/phase-1-bootstrap.md). It gives a
proposed answer to each question of the bootstrap kit, and the value of each kit placeholder for an
exporter. The kit is the source of the questions and the placeholders. This page does not copy them.
It names each question by its subject, not by its number, because the kit can change its order.

The user answers each question. A proposed answer below is not an answer. Check each row against
the kit at the kit commit of the run. A question or a placeholder of the kit that is not here, or
a row that does not agree with the kit, is a gap of this guide: ask the user, and tell the user
about the gap.

## Questions of the kit

| Subject of the kit question | Proposed answer for an exporter | Reason |
|---|---|---|
| The repo is public, or can become public | yes | An exporter is public or can become public. The private-data rule applies in both cases. |
| The branch that PRs target | `main` | One default branch. A rebuild branch merges into it later, when the user decides. During a rebuild, `target_branch` of `kit.toml` is the rebuild branch ([A rebuild](../phases/phase-1-bootstrap.md#a-rebuild)). |
| The kinds of change in separate PRs | code, docs, CI | The kit default |
| The normative documents in addition to `AGENTS.md` and the skills | none in the exporter | The sidecar spec, the workflow and this guide are in `skellyspecs`. The exporter does not change them. |
| A sibling repo with the same log rules | no | Each exporter takes its rules from the kit. It shares no log with another exporter. |
| ASD-STE100 for the docs | yes | The guide, the workflow and the skills use it. A bundle file is read in skellytracker. |
| Push without asking each time | no | The kit default. When the user answers yes, a push needs no approval. A force-push and each other action outside the machine still need it ([Hard limits](../guide/role-and-limits.md#hard-limits)). |
| Modules | only the kit module `research/` | The kit makes it, with its own log `research/decisions/`. The exporter has no other module. |

## Skipped units

The kit gives each repository all its units. An exporter does not need each of them. The user
approves this list in step 4. The kit README gives the unit IDs of each group
(heading "`kit.toml`"). Use the IDs of the kit commit of the run.

| Group of units | Proposed answer for an exporter | Reason |
|---|---|---|
| Other systems (the self-test rule) | skip | An exporter has no certify self-test. |
| The tree rule of certify | skip | The code of an exporter runs in no certify run. |
| The UI style | skip | An exporter has no UI. |
| The versions and releases | skip | `tools/release.py` makes a release only in a repository of the freemocap organization. The user gives the version of the exporter. Take the group when the exporter moves to that organization. |

Keep `tools/release.py` and its test. A commit hook runs its check. The check passes in a repository
with no bumpver config.

For each skipped unit, do these steps before the first `pull`:

1. Put its ID in `skip` of the table `[sync]` of `kit.toml`.
2. For a file, delete the file. For a skill, delete its folder.
3. For a block, delete the text from its line `kit:<name>` to its line `/kit`, with the two lines. In
   `AGENTS.md`, also delete the heading directly above the block. When the file then holds no unit,
   for example `certify-tree-rule.toml`, delete the file.
4. Delete the row of a skipped skill from the skills table of `AGENTS.md`.
5. Delete each line of `[values]` in `kit.toml` that only skipped units use: `SELF_TEST`, `CERTIFY_SPEC`
   and each `UI_` value. Keep `CERTIFY_REPO`: the block `file-formats` of `AGENTS.md` uses it, and
   an exporter keeps that block ([ADR-FR38](../decisions/entries/FR38-certify-repo-stays-in-an-exporter.md)).

Do not delete a table of `kit.toml`, also when its tool is skipped. A tool stops when a table is
missing.

## Placeholders

The kit gives the list of placeholders. For each placeholder, use the value below or the task that
gives it. Ask the user for each placeholder that this table does not give.

| Placeholder or value | Exporter value |
|---|---|
| The purpose of the project | One paragraph: the upstream library, the families, and "exports ONNX files and sidecars for skellytracker". |
| The install command | `uv sync` |
| The test command | `uv run pytest` |
| The project rules | The text of [project rules](agents-md-project-rules.md) |
| The path table of section 1 | One row for each folder of [Repository layout](../guide/repository-layout.md) that you made |
| The skills table | The skills of the kit that you took. Do not copy a skill of skellytracker or of `skellyspecs`. The "Sidecars" block names two skills of `skellyspecs` by path. |
| What an agent must not change before it reads the decision log (`AREAS`) | The export code, the sidecar writer, the parity code, the CI |
| The Python version of the doc checks | `3.13.18` |
| The default branch | The answer of the user |
| The normative documents | The answer of the user |
| A sibling path example (`SIBLING_PATH`) | The kit default. An exporter reads no sibling folder. |
| The values of the self-test, the certify contract and the UI | None, when the user skips their units ([Skipped units](#skipped-units)). Else **ask the user.** |
| The repository of the file format specs (`CERTIFY_REPO`) | `skellyspecs` |
| The allowed email addresses | **Ask the user.** Only a public contact address of the project. |
| The golden paths | none, unless the user names a folder of golden reference files |

## Done when

- The user answered each kit question.
- The user approved the skipped units, and nothing of them is in the repository.
- Each placeholder has a value, or the user decided to skip its kit unit.
