# 4NR5 — The branch of the program PRs holds only the sidecar spec, the pipeline spec and their tools

**Status:** accepted, 2026-12-23 (user); superseded by [1GQB](1GQB-main-holds-only-the-two-model-specs.md), 2026-12-24
(user; direct commit to `main`).

## Decision

1. **The branch.** The branch `dom/sidecars-pipelines` holds what the PRs of the same name in
   skellytracker and freemocap use. skellytracker pins a commit of it. The branch `main` keeps the
   complete repository.
2. **What stays.** These parts stay, with their tests:
   - `model-sidecars/`, `tracker-pipelines/` and `exporter-guide/`, with their logs;
   - each skill, each kit tool and each hook;
   - each tool for a model, a pipeline or a conformance suite.
3. **What the branch leaves out.**
   - The modules `recording-files/`, `certify-reports/` and `research/`, with their formats, tools, tests
     and the dependency groups `golden` and `conformance`.
   - The proposal records, except `simcc-score-map`. A test reads that record.
   - The root entries that are only about these modules, and the old entry 4EZ2 that nothing cites:
     CD4G, 5PP8, 25VV, 41VF, VJ14, TDB5, W4PF, 2C9V, YBT1, 46NQ, A8Y2, HH7B, 9SJA, Z89M, EMD7 and 4EZ2.
4. **Links.** A link to a part that the branch leaves out is a permalink to commit
   `afc6e6e8a9e79d792b44dbee67241061298ac4e1` of `main`.
5. **Direction.** The branch does not merge into `main`. A change lands on `main` first. Then it comes to
   the branch as a cherry-pick. This item is a choice of the agent.

## Reason

- The user: the branch that the PRs pin must not hold the parts that the PRs do not need. The tools, the
  skills, the guide and the templates to add a model must be in it.
- A reviewer of the PRs then reads only the specs that the PRs implement.

## Consequences

- The kit text still names some of these parts, for example in the value `NORMATIVE_DOCS` of `kit.toml`.
  A change of a kit value needs a pull of the kit, so the text stays.
- The two allowlists in `.gitleaks.toml` for the recording files stay. The secret scan reads the
  history of the branch, and the history holds these files.
- A cherry-pick that changes a rule file needs a new `accept-rules` run of `tools/format_versions.py`,
  because the links of some rule files differ from `main`.

## Alternatives rejected

- The removal of these parts from `main`: the other programs use them.
- The removal of each entry that no file cites from the module logs: it saves few files, and it needs
  more link repairs in decided entries.
