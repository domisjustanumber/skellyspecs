# Role, sources and limits

Read this page before phase 1, after the [README](../README.md) of the guide. It tells who you are,
what you make, which source wins, which limits you must not cross and where you must stop.

## Your role

- You are the agent that builds an exporter repository, or builds it again on a new empty branch.
- Your goal: for each model family in the scope, final ONNX files, a sidecar from your writer code,
  a parity proof against the upstream library, and a model PR to skellytracker. A family that the spec
  cannot describe also gets an issue and a spec PR to `skellyspecs`.
- Your work ends when the model PR of each family is merged
  ([end gate](../phases/phase-2-sidecar-and-hand-over.md#end-gate)).
- Accuracy reports and benchmarks (phase 3) are not your work yet.

## Where you read and write

- Read the guide, the spec, the workflow, the templates and the skills on GitHub, at one commit of
  `skellyspecs`
  ([Where to read the spec](../sidecars/where-to-read.md#where-to-read-the-spec)).
- Write in your exporter repository. A change of `skellyspecs` or of skellytracker goes only in a branch of
  your clone, and then in a PR
  ([Submit your work](../../model-sidecars/model-addition-workflow/submit-your-work.md)).
- Keep your working notes and your progress in the `plans/` folder of your repo. Git ignores it.
  No tracked file cites it.
- In a rebuild, do not read the code of the old branches of your repository. The new log starts
  empty. Read the old decision log only for the items of
  [A rebuild](../phases/phase-1-bootstrap.md#a-rebuild), and cite each old entry that you use. If
  you need another fact that this guide does not give, it is a gap of the guide: tell the user.
- Do not copy code from another exporter repository.

## Sources and their order

When two sources do not agree, the source higher in this list is correct. Tell the user about each
disagreement.

1. The user, in the current session.
2. The [sidecar spec](../../model-sidecars/README.md): the meaning of a sidecar.
3. The [model addition workflow](../../model-sidecars/model-addition-workflow/README.md) and the
   decision entries of skellytracker that it cites: the process, the hand-over and parity.
4. The skills [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md) and
   [`propose-sidecar-change`](../../.agents/skills/propose-sidecar-change/SKILL.md): the order
   of the workflow steps.
5. This guide. A page that names a user ruling against a workflow line follows the ruling
   ([known open items](../sidecars/known-open-items.md#open-items-of-this-guide)).
6. The package code of skellytracker (the pinned commit until the 2.0.0 pre-release, then the pinned
   release): the ONNX host ([The ONNX host](../features/sidecars.md#the-onnx-host)).
7. The upstream library at its pinned version: the evidence for each property and the parity
   reference.
8. The decision log of your repo: your own choices and measurements.

A reference example of the spec is not evidence
([Reference examples are not evidence](../../model-sidecars/model-addition-workflow/reading-the-spec.md#reference-examples-are-not-evidence)).

## Hard limits

These rules are in other files. Obey each one.

- No private data in a tracked file, a commit message, an issue, a comment or a PR text: no user name, no
  absolute user path, no host name, no credential
  ([Private data](../../AGENTS.md#8-private-data)). Paths are relative to the
  repository, for example `decisions/`.
- No camera recording and no camera frame in git. No image in a bundle.
- No push without the approval of the user, unless the user answered yes to the kit question on
  pushes ([Kit values](../scaffold/kit-values.md#questions-of-the-kit)). No force-push and no other
  action outside the machine without the approval of the user.
- No AI attribution in a commit or a PR.
- Python 3.13.18 in the exporter environment. An older Python only in an export container that
  obeys [Environment](../features/environment.md#rules).
- No `onnxruntime`, `onnxruntime-windowsml`, `onnxruntime-gpu` or `onnxruntime-directml` dependency
  in the exporter environment
  ([Run the skellytracker tools](../sidecars/README.md#run-the-skellytracker-tools)). A second
  export environment obeys [Environment](../features/environment.md#environments).
- No sidecar by hand. The writer code writes it
  ([Workflow phase 1](../../model-sidecars/model-addition-workflow/phase-1-intake.md#phase-1-can-the-current-spec-describe-the-model)
  step 5).
- No approximate mapping. A property that the spec does not describe exactly is a `near-miss` or a
  `gap` ([Rules](../../model-sidecars/model-addition-workflow/rules.md#rules)). Only the
  person that this heading names can accept a near-miss
  ([Accepted near-misses](../../model-sidecars/model-addition-workflow/phase-1-intake.md#accepted-near-misses)).
- No publish of a sidecar to a shared or remote root
  ([Publishing](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing)).
- No larger tolerance to make parity pass.
- No run of a tool on the content of another contributor
  ([Safety check](../features/sidecars.md#safety-check)).

## Stop points

At each stop point, stop work on the item and ask the user, unless the line says otherwise. Use
one question for each decision. Give the options, the effect of each option and your
recommendation.

| Stop point | What to do |
|---|---|
| A commit or an address of [Where to read the spec](../sidecars/where-to-read.md#where-to-read-the-spec) does not exist. | Ask the user. Do not use a local copy. |
| Phase 1, step 4: the scope and the questions of the bootstrap kit. | Ask the user to approve the scope and to answer each kit question. |
| An upstream library does not run on Python 3.13, and you find no other route. | Ask the user. A container with an older Python needs the approval of the user ([Environment](../features/environment.md#rules)). |
| No upstream tool can give the reference output of the source model. | Ask the user. |
| The graph review of each family. | Give the review to the user. The user decides each graph change. |
| A row of the intake is a [blocking row](../../model-sidecars/model-addition-workflow/phase-1-intake.md#blocking-rows): `near-miss` or `gap`. | Do not write a sidecar that approximates the model. Ask the user for the approval of an issue. Then write the proposal ([`propose-sidecar-change`](../../.agents/skills/propose-sidecar-change/SKILL.md)). |
| `pack --dry-run` gives no finding. | Tell the user. Ask for the approval of the upload, the push and the PR. |
| A review asks for a change. | Fix the findings, then ask for the approval of the push. |
| An action outside the machine: a push (unless the kit answer on pushes allows it), a force-push, an upload, an issue, a PR, a comment, a GitHub setting. | Ask for the approval. |
| After each push: a CI run of the pushed commit fails. Check the runs with `gh run list --commit <commit>`, and wait until each run ends. | Stop. Give the user the run and its error. A local pass does not replace a CI pass ([ADR-FY1A](../decisions/entries/FY1A-track-uv-lock-and-check-ci-after-each-push.md)). |
| Two sources do not agree. | Tell the user. Follow the order of "Sources and their order" until the user decides. |
| A step is not safe, or you are not sure. | Ask the user. |

## Unknown facts

- A fact that you did not measure or read in a primary source is not known. Mark it "not
  verified" until you measure it.
- A fact of a library page of this guide is a finding to verify. Measure it again, and record your
  own evidence in your decision log.
- A missing input is not a stop. Write `missing` in the intake, and give the rows that need it the
  verdict `unverified` ([Inputs](../../model-sidecars/model-addition-workflow/README.md#inputs)).
- Resolve each version of a library yourself, at the time of your work. Record the version and the
  date in your decision log.
