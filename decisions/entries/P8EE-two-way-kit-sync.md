# P8EE — This repository takes the two-way kit sync: tools/kit_sync.py, kit.toml and the kit units

**Status:** accepted, 2026-12-02 (user; the kit sync before the import from skellytracker).

## Decision

1. **Two-way sync.** This repository takes the agents and ADR kit of freemocap/project with
   `tools/kit_sync.py` (`check`, `pull`, `propose`) and a repository-owned `kit.toml`. The kit
   commit is `f6e8e41438334c77f176c513af262267a4db0bc5`, the commit that skellytracker took
   (skellytracker ADR-Q1NY). The older copy of the kit had no marker lines.
   [Section 4](../../AGENTS.md#4-project-rules) of `AGENTS.md` states the kit-text rule and the
   line-end rule.
2. **Skipped units.** This repository holds specs and has no certify self-test. `[sync] skip` holds
   the five units of the other-systems rule: `AGENTS.md#other-systems`,
   `.pre-commit-config.yaml#other-systems-hook`, `tools/check_other_systems.py`,
   `tools/tests/test_other_systems.py` and `.claude/skills/verify-on-other-systems/SKILL.md`.
3. **Values.** The values of the check tools are in the tables of `kit.toml`, not in the tools: the
   module log, the target branch, the entry limit, the allowed address, the link paths and the
   golden path. The link check covers the root `README.md` and the four spec folders, as before.
4. **Local rules are kept.** A block takes the kit text. Each local rule stays as repository text
   directly after its block:
   - a root tool that only one module uses counts as a file of that module
     ([section 5](../../AGENTS.md#5-decision-log), [ADR-YYP7](YYP7-skellyspecs-one-repository-for-the-specs.md) item 4);
   - the content of a plan includes its sections, its item numbers and its local PR labels
     ([section 6](../../AGENTS.md#6-git-rules));
   - the fifth edit `rename`
     ([Rules](../../.agents/skills/change-decision-log/SKILL.md#rules) of the skill, ADR-YYP7 item 5).
5. **Where the rules are.** The [Rules](../README.md#rules) of the index keep the rules for
   reading a log. The rules for a change to a log are in the skill
   [`change-decision-log`](../../.agents/skills/change-decision-log/SKILL.md#rules). The list of
   the absorb documents of [ADR-HH7B](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/decisions/entries/HH7B-absorb-documents-and-clean-up-timing.md) is the value
   `NORMATIVE_DOCS`. A status link to the old place of a rule gets a link repair.
6. **Evidence table.** Each log has an `evidence.md` with the Evidence table. The Active table
   holds only `accepted` entries. No log has an `evidence` entry at this commit.
7. **Three changes of kit text.** Each one waits for the kit (`[kit.pending]` of `kit.toml`).
   - `tools/check_decision_log.py` reads `entry_limit` from `kit.toml` (default 6 000). This
     repository sets 6 500 (ADR-YYP7 item 10). Without the key, two decided entries fail the check.
   - `tools/tests/test_private_data.py` builds its example term from two parts in each place. The
     kit text held the term as one word. The file then fails the private-data check in a clone
     whose `.private-terms` holds that word.
   - The test of the skipped folders in `tools/tests/test_links.py` sets `DOC_PATHS`. Without
     that line, it fails in a repository whose `doc_paths` do not hold `specs/`.
8. **Other systems.** A fact that this repository cannot verify on the system of the agent is a
   check in the self-test of each program that implements the fact: skellycam, skellysync,
   freemocap and the Blender addon. No script is run by hand. A fact stays "not verified" until a
   report gives its result. The [open work](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/recording-files/decisions/open-work.md) of
   `recording-files/` holds the list.

## Reason

- The user: each repository that uses the kit takes its changes and gives its own changes back.
- The import from skellytracker brings files that use the kit tools of that commit
  (`check_links.anchors`, `check_private_data.scan_text`).

## Alternatives rejected

- `tools/check_decision_log.py` in `[sync] skip`, to keep the limit of 6 500: the repository then
  gets no later change of that tool.
- The private term removed from the local `.private-terms`: the term then is not blocked here.

## Open work

See [open-work.md](../open-work.md).

_Edited 2026-12-14 (this PR): link repair._
_Edited 2026-12-23 (this branch): link repair._
