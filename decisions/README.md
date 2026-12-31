# Decision log

This root log records the technical decisions of skellyspecs for the whole repository, with their
reasons and evidence. Each module has its own log for its own decisions, for example
[model-sidecars/decisions/](../model-sidecars/decisions/README.md) ([ADR-YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 4). Read this file and
[open-work.md](open-work.md) before you change a spec, the README, the tools or
the agent instructions. The
[Rules](#rules) tell you which entries to read
([ADR-0001](entries/0001-decision-log-agents-md-and-private-data.md)).

Each entry gives the decision, its reason, the evidence (when there is evidence), the alternatives
rejected and a "Not repeated" section for pitfalls already found. When a decision changes, add a new
entry that supersedes the old entry in full. The body of a decided entry changes only by the edits
that the skill [`change-decision-log`](../.agents/skills/change-decision-log/SKILL.md) allows. To write an entry,
load that skill and use [template.md](template.md).

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [5EC2](entries/5EC2-recording-format-major-follows-the-app-major.md) | A break of the recording format waits for a new major of skellycam and freemocap and takes its number; a program can drop old majors | accepted |
| [YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md) | skellyspecs: four spec folders as modules, entry placement, rename edit, Apache-2.0 only, import from skellytracker | accepted |
| [P8EE](entries/P8EE-two-way-kit-sync.md) | Two-way kit sync: `kit_sync.py` and `kit.toml`; other-systems units skipped; local rules after the blocks; `entry_limit` 6 500; log-change rules in the skill | accepted |
| [4W0X](entries/4W0X-import-of-the-two-skellytracker-specs.md) | Import of `model-sidecars/` and `tracker-pipelines/` from skellytracker: script, link rules, tools, pins, changelog rows, six superseded entries | accepted |
| [MHY1](entries/MHY1-the-exporter-guide-leaves-draft.md) | Phases 1 and 2 of the exporter guide leave draft after the first test run; two waivers wait for the 2.0.0 pre-release | accepted |
| [GNN5](entries/GNN5-no-vector-runs-file-when-the-package-is-the-host.md) | A contributor whose ONNX host is the skellytracker package writes no `vector-runs.yaml` and closes no `vectors` item | accepted |
| [Z6JT](entries/Z6JT-standard-parity-image-set.md) | One standard parity image set for all exporters: 13 CC BY images of COCO val2017, picked by a script; no other dataset image; a stop-gap | accepted |
| [NRH7](entries/NRH7-import-of-the-exporter-guide.md) | The exporter guide moves now, as a draft: `exporter-guide/` from skellytracker, owned here; no module log yet; its script | accepted |
| [71ZK](entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md) | Step split: package steps and `intakes/` in skellytracker, spec text, vectors and records here; two commits for a landing; the checks and the trace tool | accepted |
| [TS5F](entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md) | An exporter writes two commits: the skellyspecs commit of the spec text and the skellytracker commit of the package | accepted |
| [NB40](entries/NB40-lf-line-ends-for-each-text-file.md) | LF line ends for each text file: `* text=auto eol=lf` first in `.gitattributes`; the golden files stay `-text` | accepted |
| [YA05](entries/YA05-skellyspecs-owns-each-file-format-version.md) | skellyspecs owns each file format version: one SemVer string, `alpha.N`, `formats.toml`, steps only on a spec change; replaces skellytracker ADR-6GE2; see 35EN | accepted |
| [6V2R](entries/6V2R-certify-report-format-in-skellyspecs.md) | The certify report format moves to the module `certify-reports/` with its 29 entries; the version stays `1.12.0` | accepted |
| [3P3G](entries/3P3G-formats-with-no-spec-yet.md) | Four formats outside skellyspecs get a `formats.toml` entry at `1.0.0-alpha.1` with `planned = true`; their specs come later | accepted |
| [T2EZ](entries/T2EZ-kit-1-0-0-skills-in-agents-skills-and-the-skipped-units.md) | Kit 1.0.0-alpha.0: skills in `.agents/skills/`, 19 skipped units, `release.py` stays; changes items 1 and 2 of P8EE | accepted |
| [7MDK](entries/7MDK-exporters-read-and-install-from-github.md) | An exporter reads the specs and installs skellytracker from GitHub at a commit, with no local checkout; supersedes 7JSR | accepted |
| [S0TT](entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md) | Spec changes come as issues and PRs, models as PRs to skellytracker; no hand-over folder, no section owner; supersedes 2QFX and K9X5 | accepted |
| [GWF3](entries/GWF3-one-conformance-process-for-each-implementer.md) | One conformance process: shared suites here; an adapter, pins, format declarations and expected results in each repository | accepted |
| [S79X](entries/S79X-ci-approval-until-the-first-merged-pr.md) | The CI of an outside PR waits for the maintainer only until its author has a merged commit or PR in that repository; changes S0TT item 8 | accepted |
| [1P7G](entries/1P7G-no-host-copy-of-the-sidecar-normalizer.md) | A host needs no copy of the sidecar normalizer; replaces the copy rule of YYP7 item 8 | accepted |
| [J4HZ](entries/J4HZ-smaller-spec-tools-after-the-code-review.md) | Smaller spec tools: a short token tool, a dry run that checks in place, old bundle commands in one file, a stricter hash tool; changes 71ZK item 8 | accepted |
| [6J86](entries/6J86-the-trace-tool-and-the-example-checks-run-here.md) | The trace tool resolves the examples itself, and the tests here check `TRACEABILITY.md`; only examples in it; replaces 71ZK item 7 and 4W0X item 9 | accepted |
| [18SZ](entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md) | The state of the sidecars and pipelines branches counts as a program release: sidecars `2.0.0-alpha.2`, pipelines `2.0.0-alpha.3` | accepted |
| [2T62](entries/2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md) | A host implements no pre-release value whose rules changed later, for sidecars and pipeline files; the example pipelines get the current value | accepted |
| [5F2Q](entries/5F2Q-the-format-number-of-a-parity-file-is-2.md) | `parity_format` of a parity file is 2, for the changes of ADR-5DVQ and ADR-90PV; it increases by one for each later change of the format | accepted |

### Proposed

These entries wait for a decision of the user. Section is the section or area of the change, or
`none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [2R1V](entries/2R1V-a-same-frame-check-beside-the-part-stepwise.md) | A same-frame check: a stepwise run with the upstream value at the port of a final output with no part `stepwise`, beside the part; needs DP0T | `none` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work is in [open-work.md](open-work.md).

## Rules

<!-- kit:reading-rules -->
- Read the Active entries that apply to your task. Then you do not repeat a settled question. Before
  you make a measurement, scan the rows of `evidence.md` of each log, and read the entries that
  apply. Then you do not repeat a completed measurement. `evidence.md` and its entries are not in
  the read path. Read a Proposed entry only for work in its section, or when a skill
  tells you to. Read an entry of [historical.md](historical.md) only to find the reason for a
  decision.
- A decision that a document or code refers to must be in an entry. "This log" in an older entry or
  in the Rules means all logs.
- Delete an open-work item when the work is done. Put a dated fact in `open-work.md` or in an
  entry, not in `AGENTS.md`.
- Before you add or change an entry, a status or a row of a table, load the skill
  [`change-decision-log`](../.agents/skills/change-decision-log/SKILL.md). It gives the rules for
  each change to a log.
<!-- /kit -->
