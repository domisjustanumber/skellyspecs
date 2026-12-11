# Phase 3: what skellytracker does next

You do not do phase 3. A skellytracker session does it. The user decides.

1. **A model with the verdict `describes`.** One non-spec PR (documentation only) in skellytracker
   adds the sidecar as a spec example (under `model-sidecars/examples/`), with its provenance record
   (in `model-sidecars/inventory.yaml`) and any new guidance from the intake. The procedure is
   [Reference examples](reference-examples.md) in this workflow.
   Its preconditions: your writer code writes the sidecar itself (not by hand), with
   `schema_version: "2.0.0-alpha.1"` (the current version in [`formats.toml`](../../formats.toml)) and only the keys that
   the spec defines; your checks pass; parity passes for at least one size. The
   procedure copies your sidecar byte for byte. If your sidecar breaks a spec rule, fix your writer code
   or write a change proposal. Nobody corrects the example by hand. An accepted spec change can make
   an example invalid. Then its content commit makes a spec-forced edit of the example
   ([When a spec change makes an example invalid](reference-examples.md#when-a-spec-change-makes-an-example-invalid);
   skellytracker ADR-C0YD item 4).
2. **A proposal.** skellytracker copies the current version of your proposal bundle byte for byte
   to `model-sidecars/proposals/<slug>/`. It records it as a short decision entry with status
   `proposed`. To change the proposal, pack a new version. skellytracker then replaces the copy in
   full and keeps the same entry ([Versions](hand-over.md#versions);
   skellytracker ADR-ZXD7). Each response gives the state
   of your bundle ([Responses](hand-over.md#responses)). The user accepts or rejects the proposal.
   After acceptance:
   - A content PR adds the normative text, the changelog row, the vectors and the reference
     implementation. It sets the decision entry to `accepted` (if it is not accepted yet). It also
     makes the spec-forced edit of each example that the change makes invalid
     (skellytracker ADR-C0YD item 4).
   - A non-spec PR (documentation only) adds the guidance, the implementation proposal (as
     implementer guidance and an item of the implementation plan), the example and its provenance
     record (skellytracker ADR-5WKW). It
     adds the scope-list row of the model, if it is new
     (skellytracker ADR-6GE2).
   - When skellytracker implements the spec, an implementation PR adds the code.
3. Then you write the sidecar with the new fields, and you finish phase 1 for the model.
4. A skellytracker session orders its commits with the skill
   `stack-commit` (`.claude/skills/stack-commit/SKILL.md` of skellytracker).
5. A skellytracker session can change the package code. A code defect gets its own PR
   ([section 3](../../AGENTS.md#3-install-and-test) of `AGENTS.md`;
   skellytracker ADR-V6G2).
6. **From the 2.0.0 pre-release.** skellytracker implements your proposal before the user decides.
   It applies your patch ([Patches](hand-over.md#patches)), runs your vectors through its code,
   loads your sidecar, runs your model on the reference image against your `parity/` output and puts
   the model in its catalog. Then it writes the response `verified`
   ([States](hand-over.md#states)). The user accepts only a `verified` proposal. A model with the
   verdict `describes` gets the model run and the catalog step only. This replaces "parity passes
   for at least one size" in item 1
   (skellytracker ADR-6J8E item 6).
