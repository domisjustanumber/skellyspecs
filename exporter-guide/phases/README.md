# The phases

Read this page after [Role, sources and limits](../guide/role-and-limits.md). It gives the phases,
their gates and how you record your progress. Each phase page gives the steps. A step does not state
a rule: it links the page that states it.

## Phases and gates

| Phase | Page | Needs | Gate |
|---|---|---|---|
| 1. Bootstrap | [Phase 1: bootstrap](phase-1-bootstrap.md) | `skellyspecs`, skellytracker and the bootstrap kit on GitHub, the user | [Gate 1](phase-1-bootstrap.md#gate-1) |
| 2a. Export | [Phase 2: export](phase-2-export.md) | Gate 1, the upstream library on Python 3.13 | The user decided the graph review of each family |
| 2b. Sidecar and hand-over | [Phase 2: sidecar and hand-over](phase-2-sidecar-and-hand-over.md) | The final ONNX files of phase 2a | [End gate](phase-2-sidecar-and-hand-over.md#end-gate) |
| 3. Accuracy and benchmarks | not written | — | — |

- Do the phases in this order. Do not start a phase before the gate of the earlier phase passes.
- In phase 2, you can do the steps of one family while another family waits for the user.
- Phase 3 is not a part of this guide yet. Do not start accuracy reports or benchmarks. Do not add a
  dataset or a scorer to the environment.

## The 2.0.0 pre-release

The skellytracker 2.0.0 pre-release is not published today. Phases 1 and 2 do not wait for it:

- Until it is published, the exporter takes skellytracker from GitHub, at one commit
  ([Run the skellytracker tools](../sidecars/README.md#run-the-skellytracker-tools)).
- When it is published, change the dependency to the exact pin of the release, sync again and run
  the checks of phase 1 again. Then each workflow rule with the marker "From the 2.0.0 pre-release"
  applies. Record the change in your decision log.

## Record your progress

1. Make a progress file in the `plans/` folder of your repo, for example `plans/progress.md`.
2. Copy into it the numbered steps of each phase page, as a checklist.
3. Mark each step when it is done. Add the date, and the commit or the decision entry that shows
   it.
4. At the start of each session, read the progress file first. Then read the phase page of the
   next step.

The progress file is not evidence. No tracked file, no issue and no PR cites it.

## Sub-agents

You can give one step to a sub-agent. The brief of the sub-agent must give:

- the step, its inputs, its outputs and its stop points, from the phase page;
- the pages of this guide that the step names;
- the rule that the sub-agent writes no decision entry: it reports each decision to you, and you
  record it;
- the hard limits of [Role, sources and limits](../guide/role-and-limits.md#hard-limits).

Check each fact that a sub-agent reports before you use it.

## Done when

The "Done when" items of each page are in [Acceptance](../guide/acceptance.md).
