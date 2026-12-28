# Decision log: historical entries

<!-- kit:historical-intro -->
These entries are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done`. They are not in the read path. Read an entry here only to find
the reason for a decision. The [index](README.md) has the Active and Proposed entries and the
[Rules](README.md#rules).
<!-- /kit -->

### Historical

| # | Decision | Status |
|---|----------|--------|
| [35EN](entries/35EN-skellyspecs-has-no-version-of-its-own.md) | skellyspecs has no version of its own; a code repository pins a full commit SHA, not a tag; replaces item 14 of YA05 | absorbed into [README.md](../README.md#file-format-versions-normative) |
| [0001](entries/0001-decision-log-agents-md-and-private-data.md) | Decision log and its rules; `AGENTS.md` files hold the instructions; `plans/` is local; no private data | absorbed into [`AGENTS.md#1-purpose`](../AGENTS.md#1-purpose), [`AGENTS.md#2-skills`](../AGENTS.md#2-skills), [`AGENTS.md#5-decision-log`](../AGENTS.md#5-decision-log), [`AGENTS.md#6-git-rules`](../AGENTS.md#6-git-rules), [`AGENTS.md#8-private-data`](../AGENTS.md#8-private-data), [`decisions/README.md#decision-log`](README.md#decision-log), [`decisions/README.md#rules`](README.md#rules), [`.agents/skills/change-decision-log/SKILL.md#rules`](../.agents/skills/change-decision-log/SKILL.md#rules), [`decisions/template.md#decision-log-entry-template`](template.md#decision-log-entry-template), [`tools/check_decision_log.py`](../tools/check_decision_log.py), [`tools/check_links.py`](../tools/check_links.py), [`tools/check_private_data.py`](../tools/check_private_data.py) |
| [5HS0](entries/5HS0-channels-and-sidecar-selection.md) | Channels of the sidecar roots; the selection of a sidecar by hash, pin, or newest of `builtin` and `prod`; the pinned node of skellytracker ADR-T0C1 | absorbed into [`file-layout.md#sidecar-roots`](../model-sidecars/format/file-layout.md#sidecar-roots), [`file-layout.md#selection`](../model-sidecars/format/file-layout.md#selection), [`onnx_model.md#fields`](../tracker-pipelines/nodes/onnx_model.md#fields), [`onnx_model.md#validation-rules`](../tracker-pipelines/nodes/onnx_model.md#validation-rules), [`file.md#behaviour`](../tracker-pipelines/file.md#behaviour) |
| [KP71](entries/KP71-a-rule-change-needs-a-version-or-a-note.md) | A change of a rule file of a format needs a new version, or a note in `formats.toml` | absorbed into [`README.md#file-format-versions-normative`](../README.md#file-format-versions-normative) |
| [4NR5](entries/4NR5-the-branch-of-the-program-prs-holds-only-the-two-model-specs.md) | The branch `dom/sidecars-pipelines` holds only the sidecar spec, the pipeline spec, the exporter guide and their tools; `main` keeps everything | superseded by 1GQB |
| [1GQB](entries/1GQB-main-holds-only-the-two-model-specs.md) | `main` holds only the sidecar spec, the pipeline spec, the exporter guide and their tools; `dom/sidecars-pipelines-jpegs` holds everything; replaces 4NR5 | absorbed into [`AGENTS.md#1-purpose`](../AGENTS.md#1-purpose), [`AGENTS.md#6-git-rules`](../AGENTS.md#6-git-rules) |
| [492R](entries/492R-the-bundle-holds-the-script-and-the-hashes-of-input-b.md) | The bundle folder `batch/` holds the script and the SHA-256 of each file of input B, and not the files | superseded by 2GS8 |
| [CTZ9](entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md) | Workflow change: an exporter uses the newest opset that leaves no node on the CPU EP, checks fp32 and fp16, and tries older opsets first | absorbed into [`validation-and-publishing.md#opset-and-gpu-placement`](../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), [`export-chain.md#rules`](../exporter-guide/features/export-chain.md#rules) |
