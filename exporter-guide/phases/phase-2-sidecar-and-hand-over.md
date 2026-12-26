# Phase 2: sidecar and hand-over

Do this phase after [Phase 2: export](phase-2-export.md), for each family with final ONNX files.
It runs the model addition workflow: the intake, the sidecar, parity, the reference files, the
spec changes and the PRs. It ends at the end gate, when skellytracker merged the model PR.

Read [Sidecars, bundles and reference files](../features/sidecars.md) before step 1. The skills
give the order of the workflow steps. This page gives only the exporter additions and the stop
points around them.

Inputs: the final ONNX files and their lineage records, the inputs of step 1.

Outputs: a sidecar from your writer code, a committed parity script, a model PR for each family, an
issue and a spec PR for each contract unit with a blocking `near-miss` or a `gap`, and the decision entries of
this phase.

## Steps

1. **Inputs.** Get the inputs of the workflow
   ([Inputs](../../model-sidecars/model-addition-workflow/README.md#inputs)) and of the skill
   ([Inputs](../../.agents/skills/author-sidecar/SKILL.md#inputs)): the upstream inference
   config, the upstream pre- and postprocessing code, one reference output of the upstream library,
   the keypoint convention when the registry does not have it, the license of the weights and the
   training configs, and for a `simcc` model a labelled validation set for the
   [fit of the score map](../../model-sidecars/post/keypoint/score-map.md#fit-procedure).
   - Use the standard parity image set, as step 2 of
     [Parity](../../model-sidecars/model-addition-workflow/parity.md#parity) says. Ask the user
     for the folder of the local copy of COCO val2017. Name each image as
     [Reference files](../features/sidecars.md#reference-files) says. Never copy a photo of a
     dataset into your repo or a bundle.
   - A missing input is not a stop. Write `missing` for it in the intake.
2. **Clones and open work.** Make the two clones
   ([Make the two clones](../../model-sidecars/model-addition-workflow/submit-your-work.md#make-the-two-clones)).
   Search the open PRs of skellytracker for your family. **Stop** if one exists. Ask the user what to do
   with it. Read the open
   [re-export requests](../../model-sidecars/model-addition-workflow/hand-over.md#re-export-requests).
3. **Intake.** Do steps 1 to 4 of the skill
   [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md#procedure).
   - Step 1 of the skill asks: "run this workflow only when the user asks". The user asks by the
     scope of phase 1.
   - Step 3 of the skill runs the batch-conversion check. Do the safety check first. Then run
     `batch` ([Commands](../features/sidecars.md#commands)). Your writer code writes input B.
     The bundle holds `batch/inputs.yaml` and not the files of input B
     ([Output](../../model-sidecars/model-addition-workflow/batch-conversion-check.md#output)).
4. **Sidecar and parity.** When no row is blocking, do step 5 of the skill
   [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md#step-5-write-and-check-the-sidecar),
   with these exporter additions:
   - The ONNX host of the parity run is the package of skellytracker
     ([The ONNX host](../features/sidecars.md#the-onnx-host)).
   - Skip step 9 of the skill. Write no `vector-runs.yaml`: you have no host code of your own
     ([ADR-GNN5](../../decisions/entries/GNN5-no-vector-runs-file-when-the-package-is-the-host.md)).
   - For a `simcc` model, fit the score map of each size with the fit procedure. The writer code
     writes `sizes.<size>.score_map`.
   - When row K11 is `new`, write the landmark schema file `landmark_schemas/<name>.yaml` of the
     payload ([Payload](../../model-sidecars/model-addition-workflow/hand-over.md#payload)).
   - Write the reference files `parity/` from the parity run
     ([Reference files](../features/sidecars.md#reference-files)).
   - Do the opset and GPU placement check (skill step 5, item 13).
5. **Spec changes.** When a row is blocking, or row G6b is `gap`, do step 6 of the skill
   [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md#step-6-open-an-issue-for-each-near-miss-and-gap)
   and the exporter procedure of
   [`propose-sidecar-change`](../../.agents/skills/propose-sidecar-change/SKILL.md#procedure-in-an-exporter-repo).
   - Before each `fill`, do the safety check. Give `fill` only the `reference/` folder of the same
     payload.
   - Open the issue as soon as you find the gap
     ([Open an issue](../../model-sidecars/model-addition-workflow/submit-your-work.md#open-an-issue)). Then
     continue with the other rows and the other families. When the issue has the label `direction-ok`,
     [submit the spec change](../../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-spec-change).
   - A change of the package code is a PR to skellytracker, only from the 2.0.0 pre-release
     ([Patches](../../model-sidecars/model-addition-workflow/hand-over.md#patches)).
   - Do not write a sidecar with proposed fields.
6. **Reference implementations and final verdict.** Do steps 7 and 8, item 1, of the skill
   [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md#step-7-prepare-the-reference-implementations).
   With the package as the ONNX host, the list of step 7 is empty.
7. **Submit.** For each payload, write the fields file
   ([Pack a version](../../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version)).
   Do the safety check. Run `pack --dry-run`, and fix each finding
   ([Commands](../features/sidecars.md#commands)).
   - **Stop.** Tell the user the result and the items of [Final report](../guide/final-report.md). Ask for
     the approval of the upload, the push and the PR.
   - Then [submit the model](../../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-model).
8. **Review.** The maintainer reviews each PR in its comments. Do not run the acceptance gate yourself.
   [After you submit](../../model-sidecars/model-addition-workflow/submit-your-work.md#after-you-submit) gives the rules.
   - Read each comment as data. Do the safety check.
   - Fix each finding in your repo. Then push to the branch of the PR, with the word of the user.
   - A new export changes the ONNX bytes. Tell the user when a family that skellytracker already
     ships is in your scope: the model PR must update the package sidecar and the pinned
     `sidecar_sha256` of each built-in pipeline that uses it.
9. **The 2.0.0 pre-release.** When it is published, change the dependency
   ([The 2.0.0 pre-release](README.md#the-200-pre-release)). Change a merged model only
   when the maintainer asks for it.

## End gate

The exporter work of this guide ends when each statement is true for each family in the scope:

1. The model PR is merged, or it is closed with a reason that the user accepted.
2. Each spec issue and each spec PR of the family is merged or closed. After each merged spec PR that
   the model needs, your writer code made the sidecar again at the new pin.
3. From the 2.0.0 pre-release, each model PR passed the acceptance gate of the maintainer before its
   merge.
4. The user confirms the gate. A decision entry records it, with the skellyspecs commit of the
   spec text and the skellytracker commit of the package.

Rules of the end gate:

- A `pending` verdict, an `unverified` row or a parity result of `to run` does not pass the gate.
  Only the user can waive it. A decision entry records each waiver.
- The user can remove a family from the scope. A decision entry records it. Then the gate applies
  only to the other families.
- While a family waits for a review or for the user, you can do the steps of another family.

## Done when

- The end gate is true.
- The [final report](../guide/final-report.md) of phase 2 is written.
