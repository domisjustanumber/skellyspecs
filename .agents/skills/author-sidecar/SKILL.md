---
name: author-sidecar
description: Use this skill in an exporter repo when you add a model. Use it to fill in the model intake and to write the sidecar. Use it also to prove parity with the upstream library and to prepare the reference implementations of the host-side sections.
---

# Author a sidecar

This skill uses ASD-STE100 Simplified Technical English.

This skill is phase 1 of the new-model workflow. Phase 1 answers one question: can the current sidecar
spec describe the model exactly?

This skill wraps the
[model addition workflow](../../../model-sidecars/model-addition-workflow/README.md#model-addition-workflow), the "Sidecars" section
of the [exporter guide](../../../exporter-guide/sidecars/README.md#sidecars) and the
[model intake template](../../../model-sidecars/templates/model-intake.md). The workflow, the
guide and the template give the rules and the details. This skill gives the order of the steps, the
inputs, the outputs and the stop points. If this skill and the workflow or the guide do not agree,
follow the workflow or the guide. The spec is normative.

## Where this skill runs

- Run this skill in an exporter repo, for example OpenMMLab-Exporter. A contributor that is not an
  exporter can follow the same steps in its own repo
  ([Paths and words](../../../model-sidecars/model-addition-workflow/README.md#paths-and-words)).
- This skill file is in the `skellyspecs` repo. Read it and each linked file on GitHub, at the commit
  that [Where to read the spec](../../../exporter-guide/sidecars/where-to-read.md#where-to-read-the-spec)
  gives. The relative links resolve there. You need no local copy.
- You write in your repo. Only the last step writes in a clone of skellytracker
  ([Submit a model](../../../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-model)).
- If your agent does not support skills, read this file. Then do its steps in order.

## Files

| File | Link |
|---|---|
| Exporter guide, section "Sidecars" | [README.md](../../../exporter-guide/sidecars/README.md#sidecars) |
| Model intake template | [model-intake.md](../../../model-sidecars/templates/model-intake.md) |
| Section map | [README.md](../../../model-sidecars/README.md#section-map) |
| The model addition workflow | [README.md](../../../model-sidecars/model-addition-workflow/README.md#model-addition-workflow) |
| The skill for phase 2 | [propose-sidecar-change](../propose-sidecar-change/SKILL.md) |

## Inputs

Get these inputs before you start
([Inputs](../../../model-sidecars/model-addition-workflow/README.md#inputs)):

- the ONNX files of every size and precision, also at the
  [verification batches](../../../model-sidecars/common/batch-conversion.md#authoring-guidance)
  ([Publishing](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing)
  gives the exceptions);
- the upstream inference config (the test pipeline);
- the upstream preprocessing code and postprocessing code;
- one reference output of the upstream library on a known image;
- the upstream definition of the keypoint convention (its points and their groups), when the
  convention is not in the registry `skellytracker/core/model_zoo/landmark_schemas/`
  ([Landmark schema](../../../model-sidecars/post/keypoint/landmark-schema.md#behaviour);
  skellytracker ADR-23F5);
- the license of the weights, the upstream training config, and the config of each checkpoint
  that the training started from (`common.license`). When no primary evidence names the training data,
  [Rules](../../../model-sidecars/model-addition-workflow/rules.md#rules) gives the places to check;
- for a `simcc` model, a labelled validation set that the weights did not train on, for the fit of
  `sizes.<size>.score_map`: a dataset of the landmark schema of the model, or a mapped dataset
  ([Fit procedure](../../../model-sidecars/post/keypoint/score-map.md#fit-procedure);
  [ADR-F067](../../../model-sidecars/decisions/entries/F067-simcc-score-map.md);
  [ADR-741C](../../../model-sidecars/decisions/entries/741C-score-map-fit-generic-set.md)).

If an input is missing, do not stop. Write `missing` for it in the intake.

## Outputs

Write these files in a `model` bundle, a draft folder in your repo, or where the table says so
([Hand-over bundles](../../../model-sidecars/model-addition-workflow/hand-over.md)):

| Output | When |
|---|---|
| `intake.md` of the bundle `model-<model>@<contributor>` | Always. One bundle for each family. `<model>` is the `model_id` of the family. |
| The sidecar, from the sidecar writer code of the exporter | Only when no row is blocking and no row is `unverified`. |
| A draft of the sidecar, the rule walk and the parity plan, in the intake | When no row is blocking, and a row is `unverified`. The results are provisional. |
| `vector-runs.yaml` of the bundle | When a section that the model uses has numeric vector cases, and the exporter has host code of its own. |
| The parity script, committed in the exporter repo | When you can run the parity check. |
| `reference/<section_module>.py` of the bundle | For each section that the exporter implements on its host side and that has no reference implementation. |
| `example/` of the bundle | When the verdict is `describes`. |
| `landmark_schemas/<name>.yaml` of the bundle | When row K11 is `new`: the schema file, with its canonical mapping when the schema has one and with the mark of each crop-only group ([Landmark schema](../../../model-sidecars/post/keypoint/landmark-schema.md#fields); skellytracker ADR-23F5). |
| `batch/` of the bundle | When you run the batch-conversion check. [Publishing](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing) gives when you can skip it. |
| An issue, and a `proposal` bundle | The skill `propose-sidecar-change` makes them for each contract unit with a blocking `near-miss` or a `gap`. |
| `parity/` of the bundle | When the parity check ran ([Reference files](../../../model-sidecars/model-addition-workflow/parity.md#reference-files)). |

The PR to skellytracker is the hand-over ([Submit your work](../../../model-sidecars/model-addition-workflow/submit-your-work.md)).

## Procedure

From the 2.0.0 pre-release, the exporter runs the pinned skellytracker release as its ONNX host
([Patches](../../../model-sidecars/model-addition-workflow/hand-over.md#patches);
skellytracker ADR-6J8E item 1). Then
the host code of steps 5 and 8 is that release. Step 7 does not apply. A section that the release
does not implement is a gap: its proposal links a PR to skellytracker (step 6).

### Step 1: Prepare

1. Before the overhaul of the exporter, run this workflow only when the user asks. Then write only the
   files of your bundles, unless the user permits more
   ([How to use this guide](../../../exporter-guide/sidecars/README.md#how-to-use-this-guide)).
2. Do the steps of
   [Where to read the spec](../../../exporter-guide/sidecars/where-to-read.md#where-to-read-the-spec). Get the
   two commits
   ([The commit of the spec text](../../../model-sidecars/model-addition-workflow/reading-the-spec.md#the-commit-of-the-spec-text)).
3. If a commit or an address does not exist, stop. Ask the user what to do.
4. Read the [model addition workflow](../../../model-sidecars/model-addition-workflow/README.md#model-addition-workflow) and
   [Read the spec](../../../model-sidecars/model-addition-workflow/reading-the-spec.md#read-the-spec) before your first intake.
5. Read the [Rules](../../../model-sidecars/model-addition-workflow/rules.md#rules) of the workflow.
6. If the exporter has no git repo, follow
   [A contributor with no git repo](../../../model-sidecars/model-addition-workflow/README.md#a-contributor-with-no-git-repo).

### Step 2: Start the intake

1. Copy the model intake template to `intake.md` of your working draft of the `model` bundle.
2. Read the open issues and PRs of `skellyspecs` that name your model, and the
   [Re-export requests](../../../model-sidecars/model-addition-workflow/hand-over.md#re-export-requests).
   When the user opens a re-export item, do it first
   (skellytracker ADR-C0YD).
3. Follow [How to use this template](../../../model-sidecars/templates/model-intake.md#how-to-use-this-template).
4. Fill in [Inputs before you start](../../../model-sidecars/templates/model-intake.md#inputs-before-you-start).
5. Fill in the [Header](../../../model-sidecars/templates/model-intake.md#header). Write the
   `skellyspecs` commit from step 1.

### Step 3: Fill in the property table

1. Do step 1 of
   [Phase 1](../../../model-sidecars/model-addition-workflow/phase-1-intake.md#phase-1-can-the-current-spec-describe-the-model).
   Then do step 1b of phase 1, the batch-conversion check
   ([Batch-conversion check](../../../model-sidecars/model-addition-workflow/batch-conversion-check.md#batch-conversion-check)).
   Fill in
   [Batch conversion check](../../../model-sidecars/templates/model-intake.md#batch-conversion-check)
   with its evidence. Then do step 2 of phase 1. Write one row for each property of the runtime
   contract, and also row G6b.
2. Use the hint for each part of the
   [property table](../../../model-sidecars/templates/model-intake.md#property-table). The hints are
   in [Mapping hints for phase 1](../../../model-sidecars/model-addition-workflow/mapping-hints.md#mapping-hints-for-phase-1):

   | Part of the property table | Hints to use |
   |---|---|
   | [Graph](../../../model-sidecars/templates/model-intake.md#graph) | "Graph" and "NMS inside the graph" |
   | [Family](../../../model-sidecars/templates/model-intake.md#family) | "Identity" and "Family" |
   | [Preprocessing](../../../model-sidecars/templates/model-intake.md#preprocessing) | "Preprocessing" |
   | [Outputs and decode](../../../model-sidecars/templates/model-intake.md#outputs-and-decode) | "Outputs and decode" |
   | [Pose](../../../model-sidecars/templates/model-intake.md#pose) | "Pose" |
   | [License](../../../model-sidecars/templates/model-intake.md#license) | The headings "Fields", "Behaviour" and "Authoring guidance" of [`common.license`](../../../model-sidecars/common/license.md) |
   | [YAML](../../../model-sidecars/templates/model-intake.md#yaml) | [Sidecar YAML](../../../model-sidecars/model-addition-workflow/sidecar-files.md#sidecar-yaml) |
   | [Path in the storage layout](../../../model-sidecars/templates/model-intake.md#path-in-the-storage-layout) | [Path](../../../model-sidecars/model-addition-workflow/sidecar-files.md#path) |
   | [Steps outside the model contract](../../../model-sidecars/templates/model-intake.md#steps-outside-the-model-contract) | Step 1 of phase 1 (the runtime contract) |

3. Read the "Authoring guidance" heading of each section that a row names. If the heading has text,
   use it.
4. Record the upstream evidence of each row. Follow the evidence rule in
   [Rules](../../../model-sidecars/model-addition-workflow/rules.md#rules). Do not paste private data: no user
   paths, hostnames, email addresses or raw environment dumps
   ([Private data](../../../AGENTS.md#8-private-data)).
5. For a value that the exporter chooses (a name, a YAML rule or a path), follow
   [Rules](../../../model-sidecars/model-addition-workflow/rules.md#rules).
6. Do not copy a value from a reference example. Reference examples are not evidence.
7. Give each row a verdict. Use the test in
   [Verdicts](../../../model-sidecars/model-addition-workflow/phase-1-intake.md#verdicts).
8. Compare each row with
   [Near-misses seen so far](../../../model-sidecars/model-addition-workflow/mapping-hints.md#near-misses-seen-so-far).
   A known near-miss must not get the verdict `exact`.
9. In each row that is not `exact`, write what differs or what is missing.
10. If you find a spec defect that no row of this model needs, do not propose it. Write it in the
    [Final verdict](../../../model-sidecars/templates/model-intake.md#final-verdict) table. Tell the
    user in step 8.

### Step 4: Choose the next step

First, try to get the missing evidence of each `unverified` row. Then give the row its verdict.

Then use the first row of this table that applies. A blocking row is a `near-miss` or `gap` row other
than row G6b and other than an accepted near-miss
([Blocking rows](../../../model-sidecars/model-addition-workflow/phase-1-intake.md#blocking-rows)).
A blocking row comes before an `unverified` row.

| The rows | The next step |
|---|---|
| A row is blocking. Other rows can be `unverified`. | The final verdict is `does not describe`. Do not write a sidecar that approximates the model. Write `skipped` in "The sidecar", "Validation checklist" and "Parity proof" of the intake. List the `unverified` rows in "Missing evidence and runs" of the final verdict. Go to step 6. |
| No row is blocking. A row is `unverified`. | The final verdict is `pending`. Go to step 5. Use the value that you expect for each `unverified` row. Mark each result that depends on an `unverified` row as provisional. |
| No row is blocking, and row G6b is `gap`. | Go to step 5. Write the sidecar without `batching.batch_conversion`, in a fallback form (b1 or `dynamic`). Then do step 6 for row G6b only: the proposal for a new profile. |
| Every row is `exact` or `out of scope`. | Go to step 5. |

A row that is `out of scope` needs no proposal. Tell the user about the row in step 8.

### Step 5: Write and check the sidecar

Do this step when no row is blocking (step 5 of
[Phase 1](../../../model-sidecars/model-addition-workflow/phase-1-intake.md#phase-1-can-the-current-spec-describe-the-model)).

1. Let the sidecar writer code of the exporter write the sidecar. Do not write the sidecar by hand.
   Follow [Sidecar YAML](../../../model-sidecars/model-addition-workflow/sidecar-files.md#sidecar-yaml).
   The writer writes `schema_version` as a quoted string: the current version of `model-sidecars`
   in [`formats.toml`](../../../formats.toml), today `"2.0.0-alpha.2"`
   ([Schema versioning](../../../model-sidecars/format/versioning.md#behaviour);
   [ADR-YA05](../../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
2. If you cannot change the writer code yet, write the exact YAML as a draft in
   [The sidecar](../../../model-sidecars/templates/model-intake.md#the-sidecar).
3. If a row is `unverified`, do not change the writer code for that row. Write the draft with the
   value that you expect. Name each `unverified` row in "The sidecar" of the intake.
4. Check the path of the sidecar against [Path](../../../model-sidecars/model-addition-workflow/sidecar-files.md#path). The
   spec path is the sidecar value of row L1.
5. If the exporter writes the sidecar to a different folder, write the exporter path in row L1 as an
   exporter defect. An example is a folder that is not a group, such as `rtmo/body7/` (`V-common.identity-8`). Report the defect to
   the user in step 8.
6. Compare your values with the reference example of the same family, if one exists. Write each
   difference in "The sidecar" of the intake.
7. Choose the published batch artifacts. Follow
   [Publishing](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing).
8. Do each item of the [Validation checklist](../../../model-sidecars/templates/model-intake.md#validation-checklist).
   Follow [Validation](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#validation). Write the rule ID of each
   rule that you checked. When row K11 is `new`, check by hand that `keypoint.point_names` equals
   the `points` of the groups of the new schema file, in order (`V-post.keypoint.schema-10`). Do not
   copy the file to the `landmark_schemas/` folder of a user root: when skellytracker lands the same
   name in the package, your copy still wins over the package file
   ([ADR-D1JC](../../../model-sidecars/decisions/entries/D1JC-a-user-landmark-schema-wins.md)).
9. Run the numeric vector cases of each section that the model uses through the host code. Record
   each section in `vector-runs.yaml` of the bundle
   ([Payload](../../../model-sidecars/model-addition-workflow/hand-over.md#payload)).
   [4. Vectors](../../../model-sidecars/templates/change-proposal.md#4-vectors) gives the cases
   that the host runs.
   Skip this step when your ONNX host is the skellytracker package: you have no host code, and
   you write no `vector-runs.yaml` ([ADR-GNN5](../../../decisions/entries/GNN5-no-vector-runs-file-when-the-package-is-the-host.md)).
10. Prove parity. Follow [Parity](../../../model-sidecars/model-addition-workflow/parity.md#parity). Fill in
   [Parity proof](../../../model-sidecars/templates/model-intake.md#parity-proof). Fill in each cell
   that you can, also when the result is `to run`: the gates, the test images, the upstream reference
   and the script.
11. Commit the parity script in the exporter repo. If you cannot run the script or commit it, write
    `to run` as the result. If you do not know the path or the commit of the script, write
    `unknown (<reason>)`.
12. If parity fails, you missed or misjudged a property. Go back to step 3. Do not make the tolerance
    larger.
13. Do [Opset and GPU placement](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement).
    Fill in "Opset and GPU placement" of the intake. Report each node on the CPU EP to the user in
    step 8 as an exporter defect
    ([ADR-CTZ9](../../../decisions/entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md)).

### Step 6: Open an issue for each `near-miss` and `gap`

Do this step when a row is blocking, also when other rows are `unverified`. Do it also for row G6b
when it is `gap`. A blocking near-miss is a gap. An accepted near-miss gets no issue.

1. Group the blocking `near-miss` rows and the `gap` rows by contract unit. A unit can change more than one
   section.
2. For each group, run the skill [`propose-sidecar-change`](../propose-sidecar-change/SKILL.md). Give
   it the intake file and the rows of the group. It opens the issue first, so that the decision of the
   maintainer does not wait for the end of your work.
3. In each vector file of a proposal bundle, write only the author keys. Then run `fill` of
   `tools/make_vectors.py` before `pack --dry-run`. `fill` writes `expect`
   ([4. Vectors](../../../model-sidecars/templates/change-proposal.md#4-vectors);
   skellytracker ADR-8DSW, item 6).
   `fill` runs the code of `--reference`. Give only the reference folder of your own payload. Do
   not give a folder of skellytracker. Never give the code of
   another contributor or of a record, also as a copy
   (skellytracker ADR-AD33).
4. Write the issue and the PR of each proposal in
   [Proposals and reference files](../../../model-sidecars/templates/model-intake.md#proposals-and-reference-files).

### Step 7: Prepare the reference implementations

Do this step for every final verdict, also after step 6. Follow
[Reference implementations](../../../model-sidecars/model-addition-workflow/reference-implementations.md#reference-implementations).

1. List each section that the exporter implements on its host side.
2. For each section, follow
   [When to do the step](../../../model-sidecars/model-addition-workflow/reference-implementations.md#when-to-do-the-step).
   If a reference implementation of the section exists, use it or match it in the host code. Do
   [The step](../../../model-sidecars/model-addition-workflow/reference-implementations.md#the-step)
   for each section that you do not skip.
3. Fill in the reference table in
   [Proposals and reference files](../../../model-sidecars/templates/model-intake.md#proposals-and-reference-files).

### Step 8: Write the final verdict and stop

1. Run the committed parity check at the final commit of the host code, after the vector runs of
   step 5 and the reference modules of step 7. Its result is the parity result of the intake
   (skellytracker ADR-37CD). Then write the
   [Final verdict](../../../model-sidecars/templates/model-intake.md#final-verdict):
   `describes`, `does not describe` or `pending`. A blocking row gives `does not describe`, also
   when other rows are `unverified`.
2. Run `pack --dry-run` on the `model` bundle
   ([Pack a version](../../../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version)). Correct each finding.
3. Publish a sidecar only when the publish ban allows it
   ([Publishing](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing)).
4. Tell the user these items:
   - the final verdict;
   - the files that you wrote;
   - the missing inputs;
   - the `unverified` rows, and the evidence that each row needs;
   - the `out of scope` rows;
   - the exporter defects;
   - the spec defects that you found and did not propose;
   - each result that is `to run`;
   - the result of `batch` and of `pack --dry-run`;
   - the issue and the PR of each proposal.
5. With the verdict `describes`, ask the user for the approval of the upload and of the PR. Then do
   [Submit a model](../../../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-model). With another verdict, stop: the
   model waits for its issues, its spec PRs or its missing evidence.
6. To add a pipeline that uses the model, follow
   [Add a pipeline](../../../tracker-pipelines/contributions.md#add-a-pipeline).

## Stop points

| Condition | Action |
|---|---|
| A commit or an address does not exist. | Stop. Ask the user what to do. |
| You come to your first local check (`batch`, `fill` or `pack --dry-run`) and the user has no clones. | Stop. Ask the user to fork the two repositories ([Make the two clones](../../../model-sidecars/model-addition-workflow/submit-your-work.md#make-the-two-clones)). |
| A step is visible outside the machine: an issue, a comment, an upload, a push or a PR. | Show the text to the user. Ask for the approval. |
| A row is blocking, also when other rows are `unverified`. | Do not write the sidecar. Run `propose-sidecar-change` (step 6). Then do steps 7 and 8, and stop. |
| No row is blocking, and you cannot get the evidence of an `unverified` row. | Do steps 5, 7 and 8 with provisional results. The final verdict is `pending`. |
| Parity fails while every row is `exact` or `out of scope`. | Go back to step 3. Do not make the tolerance larger. |
| You wrote the intake, the proposals and the reference files. | Stop. Report to the user. |
