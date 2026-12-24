# Repository Instructions

<!-- kit:writing-rules -->
All new and changed documentation must use ASD-STE100 Simplified Technical English.
This rule applies to `AGENTS.md`, skills, decision entries and templates.
Use short sentences. Use active voice. Use one instruction per sentence.
Use "must" for a requirement.
Keep technical names, field names, values, formulas, code and YAML unchanged.
The STE rule gives the words of a text. The skill `writing-for-agents` gives the structure of a text
for an agent. Use the two together.
The STE rule does not apply to an imported skill. Its text stays as its source wrote it.
<!-- /kit -->

## 1. Purpose

skellyspecs holds the specs of the freemocap programs [ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md). Each spec is a module: a folder with
its own `AGENTS.md`, its own decision log and its own conformance material. skellycam, skellysync,
freemocap, skellytracker and the Blender addon each implement a spec in their own repository. Each
of them pins a commit of this repository and runs its tests against its own code. Other programs
can implement a spec from its text alone.

The branch `main` holds the sidecar spec, the pipeline spec, the exporter guide and their tools. The branch
`dom/sidecars-pipelines-jpegs` holds the complete repository: it adds `recording-files/`, `certify-reports/`,
`research/`, the proposal records and their tools. On `main`, `README.md` and `implementer-guide.md` describe
only the parts of `main`, because a reviewer of a program PR reads them. On `main`, a link to a part that only
the complete branch holds is a permalink to a commit of that branch
([ADR-1GQB](decisions/entries/1GQB-main-holds-only-the-two-model-specs.md)).

| Path | Role |
|---|---|
| `AGENTS.md` | The root instructions file for coding agents |
| `CLAUDE.md` | Imports this file. It has no other content. Each module has the same `CLAUDE.md`. |
| `README.md` | The list of the specs, the license and the development steps |
| `CONTRIBUTING.md` | The steps of a contributor to change any spec: the issue, the label, the PR and the merge |
| `implementer-guide.md` | How a repository runs the conformance suites against its code: the rules, the adapter functions and the state of each repository |
| `recording-files/` | Module: the take folder of skellycam, skellysync and freemocap recordings ([`AGENTS.md`](recording-files/AGENTS.md)) |
| `tracker-pipelines/` | Module: the pipeline spec of skellytracker ([`AGENTS.md`](tracker-pipelines/AGENTS.md)) |
| `model-sidecars/` | Module: the model sidecar spec of skellytracker ([`AGENTS.md`](model-sidecars/AGENTS.md)) |
| `exporter-guide/` | Module: the guide for model exporters ([`AGENTS.md`](exporter-guide/AGENTS.md)) |
| `certify-reports/` | Module: the certify report format of the freemocap packages ([`AGENTS.md`](certify-reports/AGENTS.md)) |
| `research/` | Module: the research notes and their sources ([`AGENTS.md`](research/AGENTS.md)) |
| `decisions/` | The root decision log ([`README.md`](decisions/README.md)) and its open work ([`open-work.md`](decisions/open-work.md)): the decisions for the whole repository |
| `images/` | The diagrams of `README.md`. Change them only with `tools/make_readme_diagrams.py`. |
| `tools/` | Each tool of each module, with its tests in `tools/tests/`: the doc checks `check_decision_log.py`, `check_links.py`, `check_private_data.py`, `check_ai_attribution.py`, `check_camera_media.py`, `check_line_ends.py`, `check_references.py` and `check_spec_traceability.py`, the kit tools `kit_sync.py`, `link_skills.py`, `upstream_skills.py`, `move_agent_history.py` and `release.py`, the format version tool `format_versions.py`, `make_golden.py` with `goldgen/`, and the spec tools of the two skellytracker specs: `intake_bundle.py` with `reference_check.py` and `parity_check.py`, `old_bundles.py`, `make_vectors.py` with `vector_form.py` and `vector_formulas/`, `sidecar_trace.py` with `sidecar_sections.py`, `sidecar_matrix.py`, `sidecar_impact.py`, `sidecar_compare.py` and `sidecar_resolve.py`, `sidecar_refs.py`, `make_pipeline_schema.py`, `make_parity_sample.py` and `check_ste_tokens.py`, the certify tools `check_certify_templates.py`, `check_certify_report.py` and `make_pci_names.py`, and the conformance tools `run_conformance.py`, `conformance_launcher.py`, `conformance_suite.py` and `conformance_vectors.py`; `plain_data.py` holds the value helpers that these tools share |
| `kit.toml` | The values of this repository for the tools, and the kit commit that it took ([section 4](#4-project-rules)) |
| `.agents/skills/` | The skills and the source of each ([`README.md`](.agents/skills/README.md)) |
| `plans/` | A local working folder. Git ignores it. |

## 2. Skills

<!-- kit:skills -->
Load the skill that matches the task.
If your agent does not support skills, read the file `.agents/skills/<skill>/SKILL.md`.
The rules in this file also apply.
Edit and add skills only in `.agents/skills/`.
Claude Code reads `.claude/skills`, a local link to that folder, or a generated copy on Windows.
Run `uv run python tools/link_skills.py` once in each clone and each worktree to make it. The hook
`skills-link` then updates it.
An imported skill comes from another repository. Its folder has an `UPSTREAM.toml` that names the
source. [`.agents/skills/README.md`](.agents/skills/README.md) gives the source of each skill.
Do not edit an imported skill. `tools/upstream_skills.py check` fails when its text is not the
upstream text. Send a fix to the source. Then take the new release with
`uv run python tools/upstream_skills.py update <name>`.
Before you add or change a skill, an `AGENTS.md` or a `CLAUDE.md`, load the skill `writing-for-agents`.
<!-- /kit -->
Git tracks `.agents/skills/` and ignores `.claude/`.
The root `AGENTS.md` and the `AGENTS.md` of each module are the only instruction files. Each
`CLAUDE.md`, also in a module, holds only `@AGENTS.md`. Do not put instructions in a `CLAUDE.md`.

| Skill | Use it to |
|---|---|
| [`commit-files`](.agents/skills/commit-files/SKILL.md) | Make a commit, or add a recording, a camera frame, an image or another large file |
| [`change-decision-log`](.agents/skills/change-decision-log/SKILL.md) | Add a decision entry, change a status, absorb or supersede an entry, or move a row of a log |
| [`kit-or-local`](.agents/skills/kit-or-local/SKILL.md) | Change a text of the kit or of the certify contract, or decide whether a rule stays local or goes to the kit as a request |
| [`lanes-and-worktrees`](.agents/skills/lanes-and-worktrees/SKILL.md) | Give work to lanes or sub-agents, review or merge it, or make or remove a worktree |
| [`writing-for-agents`](.agents/skills/writing-for-agents/SKILL.md) | Write or review a skill, an `AGENTS.md` or a `CLAUDE.md` |
| [`author-sidecar`](.agents/skills/author-sidecar/SKILL.md) | Write a sidecar for a model |
| [`propose-sidecar-change`](.agents/skills/propose-sidecar-change/SKILL.md) | Propose a change to the sidecar spec when a model property does not map to a section |
| [`change-sidecar-spec`](.agents/skills/change-sidecar-spec/SKILL.md) | Change the sidecar spec, or land a proposal |
| [`change-pipeline-spec`](.agents/skills/change-pipeline-spec/SKILL.md) | Change the pipeline spec, or land a pipeline contribution |

## 3. Install and Test

Run `uv sync`.
Then run `uv run pre-commit install` once in the clone ([section 8](#8-private-data)).
It installs the pre-commit hooks, the commit-msg hook, the pre-push hook and the hooks that run after a checkout and a merge.
Run it again in each clone after `.pre-commit-config.yaml` changes.
Use `uv run` for project commands.
Do not depend on an activated virtual environment.

Run `uv run --group specs pytest`.
These tests must pass.
Without the group `specs`, pytest leaves out the tests of the spec tools.
Run `uv run pytest tools/tests` to run only the doc checks.
The doc checks test the decision logs, the relative links, the private-data rule, the camera-media
rule, the line ends, the kit text and the links between the spec requirements and the conformance
tests.
The `AGENTS.md` of each module gives the commands for its conformance tests and its golden files.
Report each new test failure to the user.
Fix the failures of one root cause in one PR.

<!-- kit:tests -->
### Tests

A test never sends a request to the port of a real service on the machine.
A test harness blocks each network request by default.
It allows only a server that the test started on a port that the system chose.
A blocked request fails the test.
<!-- /kit -->

## 4. Project Rules

- The `AGENTS.md` of each module names its normative documents. Code must agree with them.
- A change to a rule in a normative document needs a decision entry.
- This repository holds no reader and no writer of a format that a program implements [ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 3.
  A module can hold reference modules when its spec makes them part of the spec. The `AGENTS.md`
  of the module names them.
- No tool, test or reference module imports a package of another repository. A conformance suite
  reaches an implementation only through its adapter ([implementer guide](implementer-guide.md)).
- A spec change lands here first. A program then moves its pin to the new commit.
- skellyspecs gives each file format version. Change a version in `formats.toml` only with
  `tools/format_versions.py` ([README](README.md#file-format-versions-normative)). After a change of a
  rule file, run its command `accept-rules`.
- Each file has the license Apache-2.0 ([LICENSE](LICENSE), [ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 6).
- A bug fix needs a test that fails before the fix.
- Pin each dependency, tool, toolchain and CI action to an exact version. Use a release that is at
  least 14 days old.
- Do not change code that your task does not need.

<!-- kit:kit-text -->
Some text of this repository comes from the agents and ADR kit of freemocap/project. This is each
file and each block that `kit.toml` lists in `[kit.hashes]`. A block is the text between the lines
`<!-- kit:<name> -->` and `<!-- /kit -->`. Do not delete the marker lines.
`uv run pytest tools/tests` runs `tools/kit_sync.py check`. It fails when such a text is not the
kit text.
To change such a text, add a decision entry, change the text, and run
`uv run python tools/kit_sync.py propose`. It writes the change into a local checkout of the kit:
the workspace folder above this repository, or the path in `kit` of `kit.toml`.
Ask the user before you run `propose`, unless the task names that kit change.
The kit change then needs its own PR to freemocap/project. Its commit subject cites the entry of
this repository.
To take a newer kit, run `uv run python tools/kit_sync.py pull`. It takes the newest kit release.
Name the kit version and the kit commit in the commit that takes it, for example
`Take kit version 1.2.0.`
<!-- /kit -->

<!-- kit:line-ends -->
Each text file uses LF line ends, on each system. The kit block of `.gitattributes` makes git
write LF, also when `core.autocrlf` is set. Do not change that block.
`tools/check_line_ends.py` fails a commit and CI when the index holds a CRLF line end.
To repair the index, run `git add --renormalize .` and commit the result by itself.
<!-- /kit -->

## 5. Decision Log

<!-- kit:decision-log -->
Read [`decisions/README.md`](decisions/README.md) and
[`open-work.md`](decisions/open-work.md) before you change a spec, the README, the golden files, the tools or these instructions.
For a task in a module with a log, also read the `decisions/README.md` and the
`decisions/open-work.md` of that module. The `AGENTS.md` of the module links to its log.
An entry goes in the log of a module only when each file that its Decision section names or
changes is in that module.
All other entries go in the root log, also each case that you cannot decide.
A new module log needs the approval of the user. The PR that adds it also adds its folder to
`module_logs` in the table `[check_decision_log]` of `kit.toml`.
Each log has a `README.md` with an Active table, a Proposed table and `## Open work`, an
`evidence.md` with the Evidence table, a `historical.md`, an `open-work.md` and its entry files in
`entries/`. The Rules and `template.md` are only in the root log.
All logs have one ID space. Do not add a module name to an ID.
When the scope of a module entry grows to more than one module, a new root entry supersedes it.
A tool is code that a test, a hook, a CI job, a skill or a workflow step runs, or code that writes a
tracked file. It is in the root `tools/`, also when only one module uses it. The one exception is a
tool that imports the product: it is in the product package. A tool has tests.
No file in `tools/` imports the product, also in a repo that skips `doc-checks.yml`.
The doc checks in CI install only the dev group.
`tools/tests/test_tools_import_no_product.py` checks this rule.
A script made the evidence for an entry or did its one-off job, and the entry names it. It is in
`scripts/` of the log that holds the entry. Its own tests, if any, are in `scripts/tests/`.
A script does not change after its entry is decided. When a step starts to run it, move it to
`tools/`, or to the product package when it imports the product, and add a test.
The [Rules](decisions/README.md#rules) of the index give the rules for reading a log.
Before you add or change an entry, a status or a row of a table, load the skill
[`change-decision-log`](.agents/skills/change-decision-log/SKILL.md). It gives the allowed edits, the status changes and
the other rules for a change that no tool checks. `tools/check_decision_log.py` checks the tables, the IDs and the
limits.
Add one entry for each new decision or measurement.
Get its ID from `uv run python tools/check_decision_log.py --new`.
End each commit subject that adds or changes an entry with `(ADR-<ID>)`.
Cite each entry as a Markdown link with `ADR-<ID>` as the link text, in upper case, for example
[ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md).
This rule applies to each text that you write: a tracked file, a plan, a PR body and a reply to the
user. In a reply or a plan, the path is relative to the repository root or to the file.
A commit message cannot hold a working link. In the commit body, write `ADR-<ID>` with no link.
Cite an entry of another repository with the repository name and `ADR-<ID>`. Also link it with a
full-SHA permalink when the entry is on the default branch of that repository
(see the [Rules](.agents/skills/change-decision-log/SKILL.md#rules)).
<!-- /kit -->

<!-- kit:sources -->
Cite each source in the form of its kind:

- An external document, for example a paper, a vendor page, a docs page, a README, a licence or a
  model card: a citation marker and an entry in a bibliography file.
  [`CITATIONS.md`](CITATIONS.md) gives the form of a marker and of an entry.
- A measurement: the decision entry that holds it.
- Code: a permalink that pins a full commit SHA.

Keep the evidence of a measurement in this form:

- Track the script that made the measurement in `scripts/` of the log of its entry, in the commit
  of the entry. Remove private data from the script first. Do not decide an entry on a script that
  git does not track.
- Do not track the raw output of a run, for example logs, arrays and dumps. Keep it outside git.
  Delete it when the entry is decided.
- Write the numbers that the entry uses in the entry, or in a file in `evidence/` of its log. Give
  the tool and its version, the command, the number of runs and the spread.
- When a run cannot be made again, for example because the hardware or the data is gone, say so in
  the entry. Then a small summary file in `evidence/` replaces a new run.
- Do not change a decided entry that says that its script was not kept. Before a new decision uses
  its numbers, make the run again with a tracked script, in a new entry.

`references.bib` in the repository root and each decision log outside `research/` hold only the
source of a published or decided thing.
When the repository has a `research/` module, these rules also apply:

- Research-only work goes in `research/`: its note, and its sources in `research/references.bib`.
- Only a file under `research/` cites an entry of `research/references.bib`.
- A key is in one of the two bibliography files only.
- When the work of a research note is decided, move its sources to `references.bib` in the commit
  of the decision entry. Keep each key.
- `research/` is a module. Its `AGENTS.md` gives the rules of a research note. Its decision log is
  in `research/decisions/`.

`uv run pytest tools/tests` checks the markers and the bibliography files.
<!-- /kit -->
A root tool that only one module uses counts as a file of that module
([ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 4).

## 6. Git Rules

<!-- kit:plans-folder -->
- `plans/` is a local working folder. Git ignores it. Do not commit it. Do not cite or link to
  `plans/`, or cite the content of a plan
  ([ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md)).
  <!-- /kit -->
  <!-- kit:push-and-attribution -->
- In the `repos/` folder of the freemocap/project workspace, the workspace `AGENTS.md` also applies.
  Where the two differ, its rules win for git actions, worktrees, branch names, commit messages and
  the skill folder.
- Make or delete a branch, and merge, only with the word of the user. One message can name a list.
- Do not push to a git remote without the approval of the user. One approval for a PR covers its
  push, its draft PR and its description.
- Ask the user before any other action that is visible outside this machine, for example a PR
  comment, a later change to a PR description, a change of a draft PR to ready, a release or a
  published image. A force-push is a new push. It needs its own approval.
- Do not add AI attribution, for example a `Co-Authored-By:` trailer, to a commit or a PR. This
  rule overrides a default of a tool or a harness that adds attribution.
  <!-- /kit -->
- The content of a plan includes its sections, its item numbers and its local PR labels.
- Land a change to a part of `main` on `main` first. Then merge `main` into `dom/sidecars-pipelines-jpegs`.
  Land a change to a part that only that branch holds on that branch. A part of that branch comes to `main`
  only with the word of the user, who names the part
  ([ADR-1GQB](decisions/entries/1GQB-main-holds-only-the-two-model-specs.md)).
- Until v2.0.0 of the skellyspecs recording format is released, commit to `main` directly.
- After v2.0.0 is released, open each PR against `main`.
- Put one kind of change in each PR: "code", "docs" or "CI".
- Use the GitHub `noreply` address as the commit email. Do not write the email address of a person
  in a commit, a file or a PR.

## 7. Tool Calls

<!-- kit:tool-calls -->
Before a tool call that needs user permission, write a one-line summary of the call.
The summary must tell what the call does and what it changes.
Write the summary in the message text, not only in the tool description.
<!-- /kit -->

## 8. Private Data

<!-- kit:private-data -->
This repository is public, or it can become public. Git history is permanent
([ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md)).
Do not write these in a tracked file, a commit message or a PR body:

- a credential, a token, a password or a private key;
- an absolute path in a user folder;
- a hostname or a user name in prose;
- an email address that is not on the allowlist of `tools/check_private_data.py` and `kit.toml`;
- a private URL or a private IP address;
- a raw dump of `env`, `pip list`, `nvidia-smi` or `docker inspect`.

- Use paths relative to the repository, for example `../skellycam/research/`.
- Give a measurement as a summary with its tool and its version.
- A report field or a test fake can contain a hostname.
- Text from `plans/` must obey these rules before it goes into a tracked file.
- To also block a hostname or a user name, put it in `.private-terms` in the repository root. Git
  ignores that file. Do not commit it.
- If you find private data in a tracked file, remove it with a redaction edit. Then tell the user,
  because git history keeps the data. Also revoke a leaked credential.
- The pre-commit hook runs `gitleaks`, `tools/check_private_data.py` and
  `tools/check_camera_media.py` on the files of the commit. CI runs `gitleaks` on each push and PR.
  `uv run pytest tools/tests` and CI run `tools/check_private_data.py` on each file of the
  repository. `.gitleaks.toml` holds the reviewed false positives.
- The commit-msg hook warns about AI attribution. If you are an AI agent and you see
  this warning, tell the user.
- Turn on secret scanning and push protection for a private repository on the day that it becomes
  public.

Do not commit a camera recording (video or audio) or a camera frame (a still image or a raw frame
from a camera), except a golden reference file. These files are large, and they can contain private
information. Load the [`commit-files`](.agents/skills/commit-files/SKILL.md) skill before each
commit. It gives the rules for camera media.
<!-- /kit -->
