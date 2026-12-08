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
| The skills table | The skills of the kit. Do not copy a skill of skellytracker. The "Sidecars" block names the two skellytracker skills by path. |
| The default branch | The answer of the user |
| The normative documents | The answer of the user |
| A sibling path example | `../freemocap/skellytracker/` |
| The values of the self-test and the certify contract | **Ask the user.** An exporter has no self-test of its own. The user decides if the block of the kit about other systems applies, or if the repo skips it. |
| The allowed email addresses | **Ask the user.** Only a public contact address of the project. |
| The golden paths | none, unless the user names a folder of golden reference files |

## Done when

- The user answered each kit question.
- Each placeholder has a value, or the user decided to skip its kit unit.
