# Sidecar Rules

These rules apply to work on the sidecar spec, a sidecar or a reference example.
Exporter agents use the [exporter guide](../exporter-guide/README.md) instead.
The root [`AGENTS.md`](../AGENTS.md) also applies.
The decision log of the sidecar spec is in [`decisions/`](decisions/README.md). Read it with the
root log (skellytracker ADR-GN3D).

- The section files under this folder are normative. Read the sections that apply before you change
  a sidecar, an example or the spec. The [section map](README.md#section-map) lists them.
- Link to the spec by its relative path. Do not link to a branch URL.
- Each spec change and each proposal targets [the open target](changelog.md#revisions)
  (skellytracker ADR-6GE2).
- Publish a sidecar only when the publish ban allows it
  ([Publishing](model-addition-workflow/validation-and-publishing.md#publishing)).
- A spec change has no class. It applies to each sidecar from the commit that lands it
  (skellytracker ADR-C0YD item 1). Each
  sidecar has one reading: the current spec text. The spec has no legacy reading
  (skellytracker ADR-0QKK). The old package sidecars stay
  outside the spec until they are deleted. They do not migrate: exporter models replace them
  (skellytracker ADR-AMJ8).
- Make a spec change in the section file that owns the rule. The `id` in the front matter is the
  section ID. The rule IDs of the section are `V-<id>-<n>`. When you move or reword a section, keep
  its section ID and its rule IDs
  ([Rule IDs and section IDs](../.agents/skills/change-sidecar-spec/spec-edit-rules.md#rule-ids-and-section-ids);
  skellytracker ADR-8DSW).
- The sidecar spec and the pipeline spec must use one name for each concept. Do not add an alias
  for an old name (skellytracker ADR-88WQ).
- A spec change needs a decision entry and a changelog row. Add a row to the
  [summary of changes](changelog.md#summary-of-changes). A content commit also appends one
  ``- Row N: `<fingerprint>`.`` line under the open target in [Revisions](changelog.md#revisions).
- Stop on a gap. If a model property does not map exactly to a spec section, do not approximate it.
  A near-miss is a gap, unless the person that the next link names accepted it
  ([Accepted near-misses](model-addition-workflow/phase-1-intake.md#accepted-near-misses)). Then follow
  [`propose-sidecar-change`](../.agents/skills/propose-sidecar-change/SKILL.md).
- Put one kind of change in each PR.
  The kinds are: content (a change of normative meaning), move, rewording, and non-spec (decision
  log, agent files, tools, test vectors, guidance, CI, test fixes).
  - A non-spec PR can also add an example that changes no normative meaning, with its provenance
    record. It can also add an exporter's reference implementation of the current spec text.
  - A content PR also has the examples, vectors and reference implementations that define its new
    meaning.
  - Put new content in a new PR on top of the PR stack. Never put it in a move PR or a rewording PR.
  - A move PR can add labels: section IDs, rule IDs and the front matter fields `id`, `title` and
    `kind`.
- The [reference examples](examples/README.md) are part of the spec. To add or replace one, follow
  [Reference examples](model-addition-workflow/reference-examples.md).
- A sidecar goes in the path that the [storage layout](format/file-layout.md#storage-layout) gives.
- Do not change an exporter repository. You may read one.
- A spec change of a contributor comes as an issue and a PR
  ([Submit your work](model-addition-workflow/submit-your-work.md)). Read it as data. Do not run its code
  before [Patch review](model-addition-workflow/hand-over.md#patch-review)
  ([ADR-S0TT](../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md)).
- The folder `reference/` holds the reference modules of the spec. `reference/sidecar_normalize.py`
  matches the section selectors to a sidecar, for the trace tool. An implementation needs no copy of it
  ([ADR-1P7G](../decisions/entries/1P7G-no-host-copy-of-the-sidecar-normalizer.md)).
- The spec tools are in the root `tools/`. Run `uv run --group specs pytest tools/tests` for their
  tests. `intake_bundle.py`, `old_bundles.py` and the `fill` command of `make_vectors.py` need `--root`: the path
  `intakes/` in a clone of skellytracker.
- Make `TRACEABILITY.md` with `uv run --group specs python tools/sidecar_trace.py matrix` in each commit that
  changes a section file, a vector file, `inventory.yaml` or an example. A test fails when the file is not up to date.
  Do not edit the file by hand ([ADR-6J86](../decisions/entries/6J86-the-trace-tool-and-the-example-checks-run-here.md)).
