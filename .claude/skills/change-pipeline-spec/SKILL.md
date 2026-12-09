---
name: change-pipeline-spec
description: Use this skill in skellytracker when you land a pipeline bundle or an accepted node proposal of the pipeline spec. Use it also when a re-exported sidecar changes the sidecar_sha256 of a landed pipeline, and for any other edit to the pipeline spec.
---

# Change the pipeline spec

This skill uses ASD-STE100 Simplified Technical English.

This skill lands the contributions of [Pipeline contributions](../../../tracker-pipelines/contributions.md).
The session of this repository does its steps. A step that runs the skellytracker package is a step
of the skellytracker session ([ADR-71ZK](../../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)). The user decides each acceptance. The bundle rules are in
[Hand-over bundles](../../../model-sidecars/model-addition-workflow/hand-over.md)
(skellytracker ADR-3SF2 item 7;
skellytracker ADR-271H). The rules of
[`change-sidecar-spec`](../change-sidecar-spec/SKILL.md) apply where this skill links to them.

## Read first

1. Read [`tracker-pipelines/AGENTS.md`](../../../tracker-pipelines/AGENTS.md) and the
   [pipeline spec](../../../tracker-pipelines/README.md).
2. Read the [pipeline log](../../../tracker-pipelines/decisions/README.md) and its
   [open work](../../../tracker-pipelines/decisions/open-work.md).
3. Before you run a tool on bundle content, do the safety check of
   [Session steps](../../../model-sidecars/model-addition-workflow/hand-over.md#session-steps)
   (skellytracker ADR-AD33). A pipeline file is
   data, but a node proposal can hold a reference module.

## Procedure A: land a pipeline bundle

1. The skellytracker session runs `uv run python -B skellytracker/tests/repo_tools/intake_gate.py verify <bundle id>` in
   skellytracker. It also runs the load checks of the package on the pipeline file. Each finding gives the response
   `needs-contributor`. If a `depends_on` bundle has not landed, the response is `waiting`, with that
   bundle in `waiting_on`.
2. Ask the user to accept the pipeline. Use the form of
   [Decision questions](../../../model-sidecars/model-addition-workflow/hand-over.md#decision-questions).
3. Copy `<pipeline_id>.pipeline.yaml` byte for byte. Before stage 1.10 of the
   implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker), the target is
   `tracker-pipelines/examples/`. After stage 1.10, the target is `core/model_zoo/pipelines/` of
   skellytracker, with a test that loads the pipeline by its key and runs one frame. That copy is
   a step of the skellytracker session.
4. Add the entry of the file to `tracker-pipelines/inventory.yaml`, with `bundle: <bundle id>@v<k>`.
5. Run `uv run --group golden --group specs pytest`. `tools/tests/test_pipeline_schema.py` validates each
   example with the reference model.
6. Put the file and its inventory entry in one non-spec commit. Then the skellytracker session
   writes the response `landed` with the commit subject. Give it the subject
   ([Responses](../../../model-sidecars/model-addition-workflow/hand-over.md#responses)).

## Procedure B: land an accepted node proposal

A node proposal has only `node.<type>` sections. Its record is `tracker-pipelines/proposals/<slug>/`,
and its entry is in the pipeline log.

1. Record the proposal as the skill
   [`propose-sidecar-change`](../propose-sidecar-change/SKILL.md) records a sidecar proposal.
   `tools/intake_bundle.py record` writes the record in `tracker-pipelines/proposals/`. The entry goes
   in `tracker-pipelines/decisions/entries/`, with its row in the Proposed table of the pipeline log.
2. Make the content commit. Do steps 1, 3 to 6, 10 and 11 of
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
4. Land the vectors with this command. Give `--contribution` and `--replaces` as step 9 of
   Procedure B of `change-sidecar-spec` gives them.

   ```sh
   uv run --group specs python tools/make_vectors.py land tracker-pipelines/proposals/<slug>/vectors/node.<type>.yaml [--contribution <contribution record file>...] --replaces [<id>...]
   ```

5. Apply part 7: change each pipeline file that the change makes invalid.
6. Run `uv run --group golden --group specs pytest`. Put the change in one content commit.
7. Make the non-spec commit on top of the content commit. Do steps 14, 15, 18 and 19 of
   Procedure B of `change-sidecar-spec`, with the pipeline paths. Step 15 is a step of the
   skellytracker session: tell it the item. When the non-spec commit would hold only the absorb,
   put the absorb in the content commit. Step 19 absorbs the entry of the
   pipeline log when the absorb documents state each of its rules
   (skellytracker ADR-W823).
   Steps 16 and 17 do not apply: a node proposal has no intake and names no model. Run
   `uv run --group golden --group specs pytest`.
8. Do step 20 of Procedure B of `change-sidecar-spec`, without its first sentence. The
   skellytracker session writes the response `landed` for each bundle of the proposal, after the
   spec commit is on `main`. Give it the commit subject and each editorial fix. Procedure E reads the records in
   `tracker-pipelines/proposals/` and the Proposed table of the pipeline log.
9. In the implementation stage, the skellytracker session implements the node type with the skill
   `implement-pipeline-node` (`.claude/skills/implement-pipeline-node/SKILL.md` of skellytracker). This is step 21.

## Procedure C: update the pinned hashes after a re-export

When a re-exported sidecar lands, its bytes change. Each landed pipeline that pins the old
`sidecar_sha256` then fails to load. The session updates the hash. The contributor sends no new
version (skellytracker ADR-271H item 5).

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
| `verify` gives a finding. | Write `needs-contributor`. Do not land. |
| A `depends_on` bundle has not landed. | Write `waiting`. |
| A node proposal changes model processing. | Stop. It is a sidecar proposal ([Pipeline Spec Rules](../../../tracker-pipelines/AGENTS.md)). |
| The user has not decided. | Ask. Then stop. |
