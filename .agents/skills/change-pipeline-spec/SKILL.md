---
name: change-pipeline-spec
description: Use this skill when you review or land a PR with a pipeline file or with a change of a node type. Use it also when a re-exported sidecar changes the sidecar_sha256 of a landed pipeline, and for any other edit to the pipeline spec.
---

# Change the pipeline spec

This skill uses ASD-STE100 Simplified Technical English.

This skill lands the contributions of [Pipeline contributions](../../../tracker-pipelines/contributions.md).
The session of this repository does its steps. A step that runs the skellytracker package is a step
of the skellytracker session ([ADR-71ZK](../../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)). The user decides each acceptance. The work comes as a PR
([Submit your work](../../../model-sidecars/model-addition-workflow/submit-your-work.md);
[ADR-S0TT](../../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md);
skellytracker ADR-3SF2 item 7;
skellytracker ADR-271H). The rules of
[`change-sidecar-spec`](../change-sidecar-spec/SKILL.md) apply where this skill links to them.

## Read first

1. Read [`tracker-pipelines/AGENTS.md`](../../../tracker-pipelines/AGENTS.md) and the
   [pipeline spec](../../../tracker-pipelines/README.md).
2. Read the [pipeline log](../../../tracker-pipelines/decisions/README.md) and its
   [open work](../../../tracker-pipelines/decisions/open-work.md).
3. Before you run the code of a PR, do the safety check of
   [Session steps](../../../model-sidecars/model-addition-workflow/hand-over.md#session-steps)
   (skellytracker ADR-AD33). A pipeline file is
   data, but a node change can hold a reference module.

## Procedure A: land a pipeline bundle

1. The PR adds `<pipeline_id>.pipeline.yaml` in the place that
   [Add a pipeline](../../../tracker-pipelines/contributions.md#add-a-pipeline) gives, with its entry in
   `tracker-pipelines/inventory.yaml` when the place is in `skellyspecs`. The key `bundle` of the entry is
   the PR, for example `skellyspecs#12`.
2. Make sure that the sidecar of each `onnx_model` node has landed and has the `sidecar_sha256` of the
   file. If one has not, the PR waits for its model PR.
3. The tests must pass: `uv run --group golden --group specs pytest` in `skellyspecs`
   (`tools/tests/test_pipeline_schema.py` validates each example with the reference model). In
   skellytracker, a test loads the pipeline by its key and runs one frame.
4. Ask the user to accept the pipeline. Use the form of
   [Decision questions](../../../model-sidecars/model-addition-workflow/hand-over.md#decision-questions). The merge lands it.

## Procedure B: land an accepted node proposal

A node proposal has only `node.<type>` sections. It comes as an issue and a spec PR. Its entry is in
`tracker-pipelines/decisions/entries/`, with its row in the Proposed table of the pipeline log.

1. The table of [Procedure B](../change-sidecar-spec/SKILL.md#procedure-b-land-an-accepted-proposal) of
   `change-sidecar-spec` tells which steps the contributor does in the PR. Steps 3 to 6 below are also
   steps of the contributor.
2. The PR is the content commit. Do steps 1, 3 to 6, 10 and 11 of
   [Procedure B](../change-sidecar-spec/SKILL.md#procedure-b-land-an-accepted-proposal) of
   `change-sidecar-spec`, and steps 3 to 6 below. Use the pipeline paths: the section files are in
   `tracker-pipelines/nodes/`, the reference modules go to `tracker-pipelines/reference/`, the changelog
   is `tracker-pipelines/changelog.md`, and the log and the open work are those of the pipeline log.
   From the 2.0.0 pre-release, the proposal must pass the
   acceptance gate (`.claude/skills/implement-sidecar-section/proposal-gate.md` of skellytracker) first.
   - Step 10 makes the entry `accepted` in the content commit. Its row moves from the Proposed table
     to the Active table of the pipeline log.
   - A new section file gets its "Implementer guidance" and "Authoring guidance" headings in the
     content commit, because a new heading changes the fingerprint of the changelog. Step 14 then
     has no action for it.
   - A new node section needs its tolerance in `FILE_TOLERANCE` of `tools/tests/test_vectors.py`.
     A new output key changes the key set in `tools/tests/test_pipeline_schema.py`.
   - Steps 7, 8, 12 and 13 do not apply. No formula module in `tools/vector_formulas/` is for a node
     type. `tools/sidecar_trace.py` does not read the pipeline spec. The pipeline reference modules
     have no fixtures. Step 4 below is step 9.
3. Apply part 2.2 of the proposal to `tracker-pipelines/reference/pipeline_config.py`. Run
   `uv run --group specs python tools/make_pipeline_schema.py` to make the JSON Schema and the node tables. Do not
   edit them by hand.
4. Land the vectors with this command. Give `--replaces` as step 9 of
   Procedure B of `change-sidecar-spec` gives them.

   ```sh
   uv run --group specs python tools/make_vectors.py land <payload folder>/vectors/node.<type>.yaml --replaces [<id>...]
   ```

5. Apply part 7: change each pipeline file that the change makes invalid.
6. Run `uv run --group golden --group specs pytest`. Put the change in one content commit.
7. After the merge, make the non-spec commit on `main`. Do steps 14, 15, 18 and 19 of
   Procedure B of `change-sidecar-spec`, with the pipeline paths. Step 15 is a step of the
   skellytracker session: tell it the item. When the non-spec commit would hold only the absorb,
   put the absorb in the content commit. Step 19 absorbs the entry of the
   pipeline log when the absorb documents state each of its rules
   (skellytracker ADR-W823).
   Steps 16 and 17 do not apply: a node proposal has no intake and names no model. Run
   `uv run --group golden --group specs pytest`.
8. Do procedure E of `change-sidecar-spec` for each other open issue and PR on the same node type.
9. In the implementation stage, the skellytracker session implements the node type with the skill
   `implement-pipeline-node` (`.claude/skills/implement-pipeline-node/SKILL.md` of skellytracker). This is step 21.

## Procedure C: update the pinned hashes after a re-export

When a re-exported sidecar lands, its bytes change. Each landed pipeline that pins the old
`sidecar_sha256` then fails to load. The PR that changes the sidecar also updates the hash
(skellytracker ADR-271H item 5).

1. Find each pipeline file in `tracker-pipelines/examples/` with a
   `onnx_model` node whose `key` names the sidecar.
2. Set its `sidecar_sha256` to the SHA-256 of the bytes of the new sidecar.
3. Add the edit `sidecar_sha256 of <key> updated after a re-export` to the entry of the file in
   `tracker-pipelines/inventory.yaml`, if the file has an entry.
4. Put the edits in the commit group that lands the sidecar.
5. The skellytracker session does the same steps for each file in `core/model_zoo/pipelines/` of
   skellytracker, in the commit that moves its pin.

## Procedure D: another pipeline spec edit

Follow the [Rules for each spec edit](../change-sidecar-spec/SKILL.md#rules-for-each-spec-edit) of
`change-sidecar-spec`, with the pipeline paths. A change of normative meaning needs a decision entry
and a row in `tracker-pipelines/changelog.md`. Absorb that entry in the last commit of the group when
the absorb documents state each of its rules (skellytracker ADR-W823).

## Stop points

| Condition | Action |
|---|---|
| A check fails. | Request changes. Do not merge. |
| A PR that this PR needs is not merged. | Wait. Add the label `blocked`. |
| A node proposal changes model processing. | Stop. It is a sidecar proposal ([Pipeline Spec Rules](../../../tracker-pipelines/AGENTS.md)). |
| The user has not decided. | Ask. Then stop. |
