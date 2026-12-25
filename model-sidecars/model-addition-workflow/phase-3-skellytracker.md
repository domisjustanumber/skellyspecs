# Phase 3: what skellytracker does next

You do not do phase 3. The maintainer does it: the user of the two repositories, or an agent that works for
the user. The user decides each merge.

1. **A spec PR.** The maintainer reviews it on GitHub ([Session steps](hand-over.md#session-steps)) and runs
   its CI only after a review of its code. The merge is the acceptance
   ([States](hand-over.md#states); [ADR-S0TT](../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md)). Then:
   - A non-spec commit adds the guidance, the implementation proposal (as implementer guidance and an item
     of the implementation plan; skellytracker ADR-5WKW) and the scope-list row of the model, if it is new
     (skellytracker ADR-6GE2).
   - skellytracker moves its pin of `skellyspecs` to a commit that has the change.
   - When skellytracker implements the spec, an implementation PR adds the code. A code defect gets its own
     PR (skellytracker ADR-V6G2).
2. **The model.** You write the sidecar with the new fields at the new pin, finish phase 1 and
   [submit the model](submit-your-work.md#submit-a-model).
3. **A model PR.** The maintainer reviews it in skellytracker. Its preconditions: your writer code writes the
   sidecar itself (not by hand), with `schema_version: "2.0.0-alpha.2"` (the current version in
   [`formats.toml`](../../formats.toml)) and only the keys that the spec defines; your checks pass; parity
   passes for at least one size. Nobody corrects the sidecar by hand. If it breaks a spec rule, fix your
   writer code or open a spec change issue.
4. **A spec example.** When the model covers something that no other example covers, the maintainer adds its
   sidecar as a [reference example](reference-examples.md). An accepted spec change can make
   an example invalid. Then the spec PR makes a spec-forced edit of the example
   ([When a spec change makes an example invalid](reference-examples.md#when-a-spec-change-makes-an-example-invalid);
   skellytracker ADR-C0YD item 4).
5. **From the 2.0.0 pre-release.** Before the user decides, the maintainer runs the acceptance gate of
   skellytracker on the PR: your vectors run through its code, your sidecar loads, and your model runs on the
   reference images against your `parity/` output. The user accepts only a PR that passed
   (skellytracker ADR-6J8E item 6). This replaces "parity passes for at least one size" in item 3.
