# Rules for each spec edit

This file is a part of the skill [`change-sidecar-spec`](SKILL.md).

## Spec structure

- Each section file under `model-sidecars/` holds one part of the spec with its own algorithm or
  its own implementing function. One contract unit can change more than one section file
  ([Proposal forms](../../../model-sidecars/model-addition-workflow/hand-over.md#proposal-forms)).
- `model-sidecars/README.md` is the only entry point of the spec. Its
  [section map](../../../model-sidecars/README.md#section-map) gives each section ID and its
  file (skellytracker ADR-CN15).
- `model-sidecars/sidecar-spec.md` is frozen. Do not add a heading to it. Do not add a stub for
  a removed heading. Change it only to repair a link. Stage 2.3 of the
  implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker) deletes it
  (skellytracker ADR-CN15).
- `model-sidecars/` holds `README.md` (the entry point: the section map, the reading order, the
  section-ID index and the terms), `TRACEABILITY.md` (generated), `inventory.yaml`, `changelog.md`, `format/`, `common/`,
  `pre/`, `post/`, `examples/detectors/`, `vectors/<section-id>.yaml`,
  `reference/<section_module>.py`, `templates/` and `model-addition-workflow/` (the process to add a
  model and to request a spec change; it is not a section). The draft exporter guide is in
  `exporter-guide/`.

## One algorithm in one place

- Write each algorithm in one section only.
- Put each rule in the section of the field that it constrains. The other sections link to it
  (skellytracker ADR-8DSW).
- Find each place that the change edits. Part 2 of the proposal lists these places. Examples are the
  closed sets that the change extends, the section map, the validation index and the rules that name
  a changed value.

## Rule IDs and section IDs

- Keep the section ID and the rule IDs of each section. A text change does not change an ID.
- A rule ID has the form `V-<section-id>-<n>`. It has no version part. Give a new rule the next free
  `<n>` of its section.
- A rule ID never shifts. A change that deletes a rule leaves its number unused, so the IDs of a
  section can have gaps. Do not renumber a rule
  (skellytracker ADR-6GE2).
- For a new section, propose the ID in the scheme `<format|common|pre|post>.<area>[.<name>]`. Add the
  section to the [section map](../../../model-sidecars/README.md#section-map) and to the
  [validation index](../../../model-sidecars/README.md#validation-rules).

## Front matter

- Each section file starts with YAML front matter. The docstring of
  `FrontMatter` (`tools/sidecar_trace.py` of skellytracker) gives its fields. `FrontMatter` checks them when
  `tools/sidecar_trace.py` loads the sections.
- The front matter has no `since` and no `changed_in`. The [changelog](../../../model-sidecars/changelog.md)
  is the one record of the changes
  (skellytracker ADR-0QKK item 4).
- The body has these headings, in this order: Fields, Behaviour (the forward algorithm and its exact
  inverse), Validation rules, Implementer guidance, Authoring guidance, Examples. The first three are
  normative. The last three are informative.
- For a new section, set `external_impl: []`. Set each step of `implemented_by` to `missing`. Set each step of `status` to
  `missing`. Set `status.spec` to `draft`. Add the draft banner as the first body line after the
  title (skellytracker ADR-QMKS).
- No test fails a draft section for an open item of its Gate column. Only the release stop acts on
  a draft section (skellytracker ADR-QMKS).
- Change `selectors` when the change adds or removes a value that selects the section. A common
  section that is one optional key, for example `batching.batch_conversion`, has one key-presence
  selector (skellytracker ADR-QMKS).
- A preprocessor has an `inverse` step only when the section has an "Inverse" heading.

## One reading

A spec change has no class (skellytracker ADR-C0YD item 1).

- Each sidecar has one reading: the current text of the spec. Do not add a legacy reading, a
  "Legacy behaviour" heading, a version mark on a rule, an index row or an availability row
  (skellytracker ADR-0QKK item 1).

## `changelog.md`

- Add one row to the [summary of changes](../../../model-sidecars/changelog.md#summary-of-changes).
- Append one line ``- Row N: `<fingerprint>`.`` under the open target heading of
  [Revisions](../../../model-sidecars/changelog.md#revisions). `N` is the highest row of the
  summary of changes. Run `uv run pytest tools/tests/test_changelog_revision.py`. When the
  fingerprint is not current, the test fails and gives the new value. Do not bump the version
  (skellytracker ADR-6GE2 item 4).
- Write new rows and lines in ASD-STE100. Do not reword the existing rows. Do not change an earlier
  line of Revisions.
- Do not reuse the number of a deleted row, because decided entries cite rows by number.
- The open target has the line `- Released: no.`. The session of the release sets
  `- Released: yes.` and runs `tools/format_versions.py bump model-sidecars release` in the release PR ([procedure D](SKILL.md#procedure-d-another-spec-edit), a skellytracker
  release). A released version does not change.
- After a release, the next content change runs `bump model-sidecars major`, `minor` or `patch`
  and adds the heading of that version, with `- Released: no.`. It also adds the row of that
  version to the [`schema_version` history](../../../model-sidecars/changelog.md#schema_version-history)
  ([ADR-YA05](../../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- When `bump model-sidecars alpha` gives a new pre-release, the same commit appends
  ``- Pre-release X.Y.Z-alpha.N: row N.`` under the open target. `N` after `row` is the last row
  that the pre-release holds.

## The open target

- Each spec change and each proposal targets
  [the open target](../../../model-sidecars/changelog.md#revisions): the next spec version in
  [`formats.toml`](../../../formats.toml) (skellytracker ADR-6GE2; [ADR-YA05](../../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- If a model that needs the change is not in
  [Scope of this revision](../../../model-sidecars/changelog.md#scope-of-this-revision), add the
  model to the list in the non-spec commit of the change
  (skellytracker ADR-6GE2).
- Publish a sidecar only when the publish ban allows it
  ([Publishing](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing)).

## Examples and vectors

- The reference examples belong to the spec. The doc tests check that each example parses, resolves and has provenance. They also check that each example has only keys that the spec defines (`V-format.composition-5`; skellytracker ADR-0QKK item 11). No test runs the other `V-` rules on them yet (see stage 1.4 of the implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker)).
- Each example is a file under `model-sidecars/examples/`, in the `detectors/` layout of the package,
  so that `$ref` paths resolve. The examples use unchanged copies of their fragments, under
  `model-sidecars/examples/detectors/shared/` or next to the sidecar. Each fragment has an entry in
  `fragments` of `model-sidecars/inventory.yaml` (skellytracker ADR-VV8B).
- Each example has a provenance entry in `model-sidecars/inventory.yaml`: its source, the exporter, the
  path of the exporter copy, its `kind`, whether git tracks that copy, the exporter commit of the code
  that writes it, and the edits made to the copy. `kind: export` is a copy of exporter output
  (skellytracker ADR-C0YD).
- `inventory.yaml` is docs only. skellytracker does not read it at run time. It is not the index of a
  remote sidecar folder. It holds only the data that a scan cannot find: the provenance of each
  example and each fragment, and the `no_model` reasons.
- A test vector is a small worked case: concrete inputs to the algorithm of one section, and the exact
  expected output. There is one file for each section ID in `model-sidecars/vectors/`. A file holds
  numbers only: no images and no ONNX files.
- Write a validator case in the vector file of the section that owns the rule
  (skellytracker ADR-8DSW;
  [Section status](../../../model-sidecars/README.md#section-status)).
- Vectors are informative. Vector cases are geometry and small arrays. Pixel-exact resize output is
  out of scope, because it depends on OpenCV internals. A pixel case, if one is necessary, states a
  tolerance.
- Each vector file has `verified_against`, the list of the independent implementations that gave the
  same results, or `unverified: <reason>`.
  [Independence](../../../model-sidecars/model-addition-workflow/sidecar-files.md#independence)
  gives the implementations that count, and when a vector is fully verified
  (skellytracker ADR-ESP4).
- `tools/make_vectors.py` computes the vectors with the producer of each section. The producer is
  `model-sidecars/reference/<section_module>.py` when it exists, else
  `tools/vector_formulas/<section_module>.py`. While a reference is the producer and the formula
  module has `run`, the two must agree within the tolerance
  (skellytracker ADR-8DSW).
- Each name in `checks` is `refused` or a key of `CHECKS` in
  `tools/vector_formulas/<section_module>.py`. An unknown name stops the generator. A case with an
  `error` result must list `refused`. Use `refused` only in such a case.
- `tools/make_vectors.py` writes `expect` in each file of `model-sidecars/vectors/`. A person
  edits the other keys. Then the person runs `uv run python tools/make_vectors.py`. Do not edit
  `expect` by hand. The only exception is a validator case with `function: none`: its author writes
  its `expect`
  (skellytracker ADR-8DSW).
- The generator calls each case through `make_vectors.outcome`. `outcome` changes a `ValueError`
  into the `error` expect: the rule ID at the start of the message, or `no-rule`. A broken case or
  formula calls `vector_form.defect`. Its `CaseDefect`, and any other exception, stops the
  generator.
- The vectors of skellytracker and of a proposal use one form
  (skellytracker ADR-8DSW). Part 4 of the
  [change proposal template](../../../model-sidecars/templates/change-proposal.md#4-vectors)
  gives it. `tools/vector_form.py` checks it, and `tools/tests/test_vectors.py` runs that check: the
  top-level keys and the case keys and their order, a `note` in each `no-rule` case,
  `function: none` only with `failed`, different keys in `params` and `input`, a `function` that is
  in the producer, an error as a rule ID or `no-rule`, the check `refused` exactly in each `error`
  case, the rule IDs in `failed`, the place, `params` and `input` of each `<id>-inverse` case, NaN,
  and the entries of `verified_against`.
- A `verified_against` entry is a skellytracker function (`skellytracker/<path>.py::function`) or
  an exporter function (`{<Exporter repo>: <file>::<function>}`). The vector tools check each entry
  for its form only. `skellytracker/tests/spec/test_package_verified_against.py` imports the module of each
  skellytracker entry and checks that the entry names a function.
- A vector file must be 256 KiB or smaller. The limit applies to the file that
  `tools/make_vectors.py` writes, with the cases of each proposal for the section.
- A content change updates the vectors of its section in the same commit.
- A vector that does not agree with the normative text is a spec defect. Correct the text or the
  generator in a content commit.
- Do not mark a vector verified when it comes only from a reading of the text.
- Do not correct an example by hand. A spec-forced edit is not a correction. If a content change
  makes an example invalid, do the spec-forced edit in the same content commit
  ([When a spec change makes an example invalid](../../../model-sidecars/model-addition-workflow/reference-examples.md#when-a-spec-change-makes-an-example-invalid);
  skellytracker ADR-C0YD item 4). Do not land a
  content commit that leaves an example invalid. If a user ruling names the example, remove it with
  step 12 of that heading
  (skellytracker ADR-C0YD).

## Reference implementations

- A reference implementation is informative spec code. It is the smallest function that implements
  exactly the text of one section. Its imports follow
  [Imports of other sections](../../../model-sidecars/model-addition-workflow/reference-implementations.md#imports-of-other-sections). There is one
  function for each algorithm. Its docstring cites the section ID.
- A function or a value marked `Fixture of <section ID>` is temporary. It is not a second reference
  implementation. Replace it when the module of its section lands (procedure B, step 13).
- The file is `model-sidecars/reference/<section_module>.py`. `<section_module>` is the section ID with
  each dot replaced by an underscore, for example `pre_resize_letterbox`.
- Only two things add a reference implementation: an accepted proposal (procedure B), and an exporter
  that implements a section on its host side and contributes it (procedure C).
- When the host code of an exporter and an existing reference disagree, the exporter writes a
  proposal. It does not write a second reference.
- `tools/tests` runs each reference function against the vectors of its section.

## Impact

1. Run `uv run --project ../skellytracker --no-sync python -B ../skellytracker/skellytracker/tests/repo_tools/sidecar_trace_package.py impact <GIT_RANGE>` on the change of the content commit
   only. Before you commit it, use `HEAD` for the uncommitted changes. After you commit it, use
   `<content commit>^..<content commit>`. Do not use a range that holds other commits.
2. Write the models, the exporters, the skellytracker functions, the tests and the vectors of the
   report in the PR body.
3. Compare the report with the part 7 table of the proposal. An example that the change makes
   invalid and that part 7 does not list is a landing stop: the response is `needs-contributor`, and
   the contributor sends a follow-up bundle with the missing row
   ([When a spec change makes an example invalid](../../../model-sidecars/model-addition-workflow/reference-examples.md#when-a-spec-change-makes-an-example-invalid);
   skellytracker ADR-C0YD item 4).
   Name each exporter that must regenerate its sidecars. Do not add an item under
   [Re-export requests](../../../model-sidecars/decisions/open-work.md#re-export-requests): the
   part 7 row is the request
   (skellytracker ADR-C0YD).
4. Regenerate the traceability matrix with `uv run --project ../skellytracker --no-sync python -B ../skellytracker/skellytracker/tests/repo_tools/sidecar_trace_package.py matrix`. Do not edit
   `model-sidecars/TRACEABILITY.md` by hand.

The trace tool scans only `model-sidecars/examples/` for sidecars.
The old package sidecars stay outside the spec until they are deleted. They do not migrate:
exporter models replace them
(skellytracker ADR-AMJ8).
The tool uses the discovery rule of
[`format.file_layout`](../../../model-sidecars/format/file-layout.md#discovery). It keys each sidecar as
`<model_id>@<source>`, because one `model_id` can have two sources, and it resolves composition with
`resolve_sidecar_composition`. It normalizes each resolved sidecar with the spec defaults, and it
matches the sidecar against the `selectors` of each section.
The normalization and the selector matching are pure functions on the resolved dict. Their lead
copy is `model-sidecars/reference/sidecar_normalize.py`, and the tool loads it. The package
copy `skellytracker/core/model_spec/sidecar_normalize.py` must have the same code
(`skellytracker/tests/spec/test_sidecar_normalize.py` of skellytracker). Change the lead copy first.
The resolver is the one part that needs the package: `skellytracker/tests/repo_tools/sidecar_trace_package.py` of skellytracker gives
`resolve_sidecar_composition` and the package sidecar root to the tool.
`TRACEABILITY.md` gives: model against section; section to skellytracker functions to tests; section
to exporter functions; and the `status` of each section. Each `implemented_by` entry that is
`missing` is backlog of the implementation stage. `sidecar_trace.py examples` compares each example
with its exporter copy through a sibling checkout. It writes to standard output only. CI does not run
it.

## Guidance

- Write guidance only under the "Implementer guidance" and "Authoring guidance" headings. Guidance is
  informative.
- Each statement must have a source: a repo, a file and a commit. Cite the primary evidence that the
  proposal names. If the proposal has only a secondary source, cite the recorded proposal and mark the
  statement `(secondary)`. Use the forms of
  [Sources](../../../model-sidecars/model-addition-workflow/rules.md#sources)
  (skellytracker ADR-FDTD).
- If an exporter and the normative text do not agree, do not resolve it in the guidance. Record a
  `proposed` decision entry with [`propose-sidecar-change`](../propose-sidecar-change/SKILL.md).

## Meaning check

Do these checks for each reworded section file
(skellytracker ADR-8DSW):

1. Run `uv run python tools/check_ste_tokens.py --rev <REV> <FILE>`. It lists each change of the
   multiset of inline-code tokens, numbers, code blocks and the field, type and default cells of the
   tables. The reviewing session must approve each difference. Put the approved differences in an
   `--allow` file.
2. Get a claims list from two agents in new contexts. Neither agent is the rewriter. Each agent lists
   the normative claims of the old text: requirements, defaults, conditions, enums, algorithm steps
   and exceptions. The claims list is the union of the two lists. Each validation rule with an ID is
   also a claim.
3. Get a claims check from a third agent in a new context. For each claim, it quotes the sentence of
   the new text that states it, with a verdict: `same`, `changed` or `missing`. Then it lists the
   claims of the new text that the old text does not make. The reviewing session decides each item
   that is not `same`.
4. Get a clarity probe from a fourth agent in a new context. It reads only the new text, and it
   answers questions with exact answers from the vectors. Each answer must be correct. Rewrite the
   unclear text that causes a wrong answer. Ask the old text the same questions. Its wrong answers are
   clarity defects that the rewrite must correct.
5. Put the claims tables, the approved token differences and the probe results in the PR body.

Reword after the split and the tools, with one commit for each batch of sections. A lint for sentence
length and passive voice gives advice only. Do not reword the existing changelog rows, the YAML of
`examples/` and `vectors/`, or quoted upstream code.

## Stage

- Do not change an exporter repo.
