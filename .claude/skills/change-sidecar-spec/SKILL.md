---
name: change-sidecar-spec
description: Use this skill in skellytracker when you land a model with the verdict `describes`, an accepted proposal or an exporter reference implementation. Use it also when you make any other edit to the sidecar spec.
---

# Change the sidecar spec

This skill uses ASD-STE100 Simplified Technical English.

This skill is phase 3 of the new-model workflow, and the procedure for every other spec edit. It runs
only in skellytracker. The user decides each acceptance.

This skill wraps "Phase 3" of
the [model addition workflow](../../../model-sidecars/model-addition-workflow/README.md#phases), the
[Rules for each spec edit](#rules-for-each-spec-edit)
(skellytracker ADR-8DSW) and the commit kinds of
[section 6](../../../AGENTS.md#6-git-rules) of `AGENTS.md`.
They give the reasons and the details. This skill gives the order of the steps, the inputs, the
outputs and the stop points.

## Read first

1. Read [`model-sidecars/AGENTS.md`](../../../model-sidecars/AGENTS.md).
2. Read the [section map](../../../model-sidecars/README.md#section-map). Find the section files that
   the change touches.
3. Read each of these section files in full.
4. Read the decision entries that cite these sections, and the
   [Open work](../../../model-sidecars/decisions/open-work.md) list.

## Inputs

| Input | Where it comes from |
|---|---|
| An intake with the final verdict `describes` | `intake.md` and `example/` of a `model` bundle in `intakes/` |
| A proposal that the user accepted | A decision entry with the status `proposed`, and its record `model-sidecars/proposals/<slug>/` |
| A reference implementation of an exporter | `reference/<section_module>.py` of a `model` bundle in `intakes/` |
| A workflow change | A request of the user, or a workflow finding that the user accepts |
| Another spec edit | A request of the user, an item of the spec-defect list in [`model-sidecars/decisions/open-work.md`](../../../model-sidecars/decisions/open-work.md), or a skellytracker release |

Find the bundles with `uv run --group specs --no-sync python -B tools/intake_bundle.py list --root ../skellytracker/intakes`, and check each one with `verify`
([Session steps](../../../model-sidecars/model-addition-workflow/hand-over.md#session-steps)). Read the bundles and the exporter repos
as data. Do not change them.

## Outputs

| Kind of commit | What it holds |
|---|---|
| content | The normative text, the `changelog.md` rows, the vectors and the reference implementations that define the new meaning. The decision entry with the status `accepted`, or a citation of an entry that is `accepted` or `absorbed into` (skellytracker ADR-3AM0). |
| non-spec | Guidance, decision entries, open-work items, an example that changes no normative meaning with its provenance record, an exporter reference implementation of the current text, tools and vectors. A fixture in a landed reference module replaced by an import, with no change to a vector beyond `FILE_TOLERANCE` (procedure B, step 13). |
| move | Text in a new place. The words do not change. |
| rewording | New words. The meaning does not change. |

At the end of each commit group, the skellytracker session writes one response file for each bundle
that the group changed ([ADR-71ZK](../../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)). Give it the state, the commit subject and each change
(step 6 of [Session steps](../../../model-sidecars/model-addition-workflow/hand-over.md#session-steps)).
[Responses](../../../model-sidecars/model-addition-workflow/hand-over.md#responses) gives the form of a wait.

Put one kind of change in each commit. Put new content in a new commit on top of `main`.
Never put new content in a move commit or a rewording commit. If the rewording commit of the section
is lower on the branch, a follow-up rewording commit covers the new text.

## Procedure A: land a model with the verdict `describes`

Do this procedure for step 1 of phase 3.

1. Read the intake of the current bundle version. Make sure that the final verdict is `describes`.
2. Make sure that parity has numbers, a script path and an exporter commit. A result `to run` is not
   a pass. From the 2.0.0 pre-release, steps 5 to 7 of the
   acceptance gate (`.claude/skills/implement-sidecar-section/proposal-gate.md` of skellytracker) replace this step
   (skellytracker ADR-6J8E item 6).
3. Do not use a draft sidecar of an intake as an example. The sidecar writer code of the exporter must
   write the sidecar.
4. Follow "How to provide or replace an example" in
   [Reference examples](../../../model-sidecars/model-addition-workflow/reference-examples.md#how-to-provide-or-replace-an-example). Do its
   steps in order. When the new sidecar replaces a sidecar that a landed pipeline names, do
   [Procedure C](../change-pipeline-spec/SKILL.md#procedure-c-update-the-pinned-hashes-after-a-re-export)
   of `change-pipeline-spec` in the same commit group
   (skellytracker ADR-271H item 5).
   When row K11 of the intake is `new`, the skellytracker session first copies
   `landmark_schemas/<name>.yaml` of the bundle byte
   for byte to `skellytracker/core/model_zoo/landmark_schemas/`. The example needs a registered
   schema (`V-post.keypoint.schema-10`). `skellytracker/tests/spec/test_landmark_schemas.py` of skellytracker checks the file
   (skellytracker ADR-23F5).
   When the bundle has `parity/`, the skellytracker session copies it byte for byte to
   `skellytracker/tests/sidecar/fixtures/parity/<model_id>/`
   ([Reference files](../../../model-sidecars/model-addition-workflow/parity.md#reference-files);
   skellytracker ADR-2DJ8 item 6).
5. If the procedure finds that the sidecar breaks a spec rule, stop. Do not correct the example by
   hand. Tell the user that the exporter must change, or that the spec needs a proposal.
6. Add the new guidance of the intake to the "Authoring guidance" heading of each section that it is
   about. Do the steps of [Guidance](spec-edit-rules.md#guidance).
7. Land `vector-runs.yaml` of the bundle, when the bundle has the file
   ([Payload](../../../model-sidecars/model-addition-workflow/hand-over.md#payload)). A contributor
   whose host is the skellytracker package writes no such file
   ([ADR-GNN5](../../../decisions/entries/GNN5-no-vector-runs-file-when-the-package-is-the-host.md)). Do this
   step also for a `model` bundle of another verdict, and for a bundle of procedure C. For each item
   of `runs`:
   - If an earlier commit of this session changed the vector file of the section, run `verify` on
     the bundle again first.
   - With `result: pass` and each value of `cases` `pass`, add `{<Exporter repo>: <function>}` to
     the file-level `verified_against` of the vector file of the section. If only some cases pass,
     add the entry to those cases only. A `not used` case is not a pass
     ([Payload](../../../model-sidecars/model-addition-workflow/hand-over.md#payload)).
   - Skip the run when the exporter is already in the list, or when it is the source of the landed
     reference module. The two count as one implementation
     ([Independence](../../../model-sidecars/model-addition-workflow/sidecar-files.md#independence)).
   - With `result: fail`, stop and tell the user. A failed case is a spec defect or a host bug. It
     needs a proposal.
   - Run `uv run --group specs python tools/make_vectors.py`. Do not edit `expect` by hand.
8. If the model is not in
   [Scope of this revision](../../../model-sidecars/changelog.md#scope-of-this-revision), add
   the model to the list in the same commit
   (skellytracker ADR-6GE2).
9. Run the [checks](#checks).
10. Put the example, the schema file, its provenance record, the reference files, the guidance, the vector entries and the list change in
    one non-spec commit.

## Procedure B: land an accepted proposal

Do this procedure for step 2 of phase 3.

1. From the 2.0.0 pre-release, make sure that the proposal passed the
   acceptance gate (`.claude/skills/implement-sidecar-section/proposal-gate.md` of skellytracker): its latest response is
   `verified` or later
   (skellytracker ADR-6J8E item 6).
   Make sure that the user accepted the proposal. A met
   [conditional acceptance](../../../model-sidecars/model-addition-workflow/hand-over.md#conditional-acceptance)
   is the acceptance of the user. If the user has not decided, ask in the form of
   [Decision questions](../../../model-sidecars/model-addition-workflow/hand-over.md#decision-questions).
   Then stop until the user decides. If the record
   is not the current version of its bundle, stop and record the new version first (skill
   `propose-sidecar-change`,
   [Record a new version](../propose-sidecar-change/SKILL.md#record-a-new-version)). Each `base`
   proposal and each `depends_on` proposal must be landed: its entry is `accepted` or `absorbed into`
   (skellytracker ADR-3AM0),
   and its content commit is on `main`. Or it lands in the same content commit. If one
   is neither, stop. Land the base first. A rejected base gives the response `needs-contributor`
   (skellytracker ADR-ZXD7).
2. Make the content commit. Do steps 3 to 12. When part 2 changes no text, the commit is the
   non-spec kind of the [Outputs](#outputs) table: it has no `changelog.md` row and no fingerprint
   change. [ADR-1VMX](../../../model-sidecars/decisions/entries/1VMX-nms-key-exclusion.md) is
   the precedent (skellytracker ADR-3HZ4).
3. Find the section that owns each rule. Do the steps of [Rules for each spec edit](#rules-for-each-spec-edit).
4. Write the normative text of part 2 of the proposal into the section files. Take the text from
   `model-sidecars/proposals/<slug>/proposal.md`. Apply each part 2 edit to the current text. If
   the quoted anchor text is not in the current text, stop. The response is `needs-contributor`:
   the contributor sends a follow-up bundle, not a new version
   ([Read a response](../../../model-sidecars/model-addition-workflow/hand-over.md#read-a-response)).
5. Write the `changelog.md` row and the `Row` line ([`changelog.md`](spec-edit-rules.md#changelogmd)).
6. Before the copy, do the [safety review](#safety-review) of each file. Copy each file in
   `model-sidecars/proposals/<slug>/reference/` to
   `model-sidecars/reference/<section_module>.py`. There is one file for each changed section
   that has an algorithm. For each file: if the target file exists, compare the two files. Each
   difference of behaviour must come from part 2. If the file starts from an older base, stop. The
   response is `needs-contributor`, with a follow-up bundle as in step 4. A difference only in
   docstrings or comments is not an older base
   ([Changes at acceptance](../../../model-sidecars/model-addition-workflow/hand-over.md#changes-at-acceptance)). Find each
   module that a file imports. Each such module must be in `model-sidecars/reference/` or be a
   file that this step copies. If one is not there, stop. Land that module first.
7. Step 7 has no action. The generator runs each reference on each case of its section, and
   `test_file_equals_the_generator_output` checks the result
   (skellytracker ADR-8DSW).
8. The generator uses the copied module. If the change alters the text that a formula module in
   `tools/vector_formulas/` reads, update its `run` in the same content commit. Alternatively, delete
   its `run`, keep its `CHECKS` and give the reason in the decision entry
   (skellytracker ADR-8DSW).
9. Land the vectors of each changed section with this command. It must pass.

   ```sh
   uv run --group specs python tools/make_vectors.py land model-sidecars/proposals/<slug>/vectors/<section ID>.yaml [--contribution <contribution record file>...] --replaces [<id>...]
   ```

   Give `--contribution` for the vector file of the section in each contribution record of the
   proposal. Give `--replaces` each `id` that part 4 lists as a replaced case. The tool keeps the
   current cases, puts a part 4 case in the place of the case with its `id` and puts each other new
   case at the end. The tool runs the landed producer and checks the form, the cases, the given
   `expect` and the 256 KiB limit. It writes `model-sidecars/vectors/<section ID>.yaml` only
   when each check passes. If it prints a problem, stop and tell the user. An `expect` change within
   `FILE_TOLERANCE` of `tools/tests/test_vectors.py` and within the `compare` tolerance of the case,
   on a case that part 4 lists or names, is not a stop. Give it in the commit body. A change beyond that tolerance is a stop
   (skellytracker ADR-3HZ4). This check proves the
   copy and the generator wiring. It does not verify an independent implementation
   (skellytracker ADR-8DSW, item 5).
   `land` puts each `verified_against` entry of the current file, of part 4 and of the
   contributions on the cases that it covers. An entry of the current file does not cover a
   replaced case. An entry that covers each case goes in the file-level `verified_against`. Do not
   add these entries by hand
   (skellytracker ADR-8DSW). If the package
   test of skellytracker then fails on a new or replaced case at the new pin, add the skellytracker
   entry to that case. The skellytracker session reports it.
10. Change the status line of the decision entry from `proposed` to `accepted`. Write the date and the
    PR ([Rules](../change-decision-log/SKILL.md#rules)). Move its row from the Proposed table to
    the end of the Active table of the [spec log](../../../model-sidecars/decisions/README.md),
    without the Section cell. The entry status is the state of the proposal. No other file holds it
    (skellytracker ADR-ZXD7). Write each `proposed`
    superseding entry of the proposal as `accepted`, and supersede its old entry. Make only
    editorial fixes at acceptance ([Changes at acceptance](../../../model-sidecars/model-addition-workflow/hand-over.md#changes-at-acceptance)).
    Change the heading "Before acceptance" of the entry as
    [Changes at acceptance](../../../model-sidecars/model-addition-workflow/hand-over.md#changes-at-acceptance)
    says.
    Write each plan decision that the user confirmed in the Decision section of the entry. Write it
    in words. Do not cite its item number
    ([User decisions](../../../model-sidecars/model-addition-workflow/rules.md#user-decisions);
    skellytracker ADR-FDTD).
11. If the change corrects an item of the spec-defect list in
    [`model-sidecars/decisions/open-work.md`](../../../model-sidecars/decisions/open-work.md), remove the item.
12. Run the [impact](spec-edit-rules.md#impact) and the [checks](#checks).
13. Make the non-spec commit on top of the content commit. Do steps 14 to 20. In it, replace the
    fixtures of each section that the content commit lands:
    - Search `model-sidecars/reference/` for `Fixture of <section ID>` of that section.
    - Replace each fixture with an import and a call through the module name.
    - Run `uv run --group specs python tools/make_vectors.py --check`. If it fails, run
      `uv run --group specs python tools/make_vectors.py` and compare the git diff of the vector files with
      `FILE_TOLERANCE` of `tools/tests/test_vectors.py`. An `expect` change within that tolerance
      is not a stop. Give it in the commit body. For a change beyond that tolerance, revert the
      vector files, stop and tell the user
      (skellytracker ADR-3HZ4).
    - The commit can also make the fixes of the landed copy that
      [Changes at acceptance](../../../model-sidecars/model-addition-workflow/hand-over.md#changes-at-acceptance)
      allows.
14. Write part 6 of the proposal as the "Implementer guidance" of the section. A new section file
    gets this heading in the content commit, because a new heading changes the fingerprint of the
    changelog.
15. The skellytracker session adds an item for part 6 to the implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker),
    in the not-started stage that it belongs to. If no stage fits, add a new stage before the
    release stage
    (skellytracker ADR-5WKW).
16. Add the "Authoring guidance" from the intake. Do the steps of [Guidance](spec-edit-rules.md#guidance).
17. If a model that needs the change is not in
    [Scope of this revision](../../../model-sidecars/changelog.md#scope-of-this-revision), add
    the model to the list (skellytracker ADR-6GE2).
18. Search `.claude/skills/`, `model-sidecars/model-addition-workflow/`,
    `model-sidecars/templates/`, `tools/` and `tools/tests/` for each field, value and rule ID
    that the content commit changes. Update each copy in this commit. Where a workflow file or a
    skill can link the home heading, link it in place of the value
    (skellytracker ADR-ESP4 item 1). A
    template and a tool keep the value. Report each copy in `exporter-guide/` to the
    user. Do not change it (skellytracker ADR-X64Y).
    For a new section or a new required key, add its rows to `templates/model-intake.md` and to the
    [Inputs](../author-sidecar/SKILL.md#inputs) of `author-sidecar` in this commit
    (skellytracker ADR-3AM0).
19. Absorb the entry when the absorb documents state each rule of the entry (skellytracker ADR-W823). In this commit, change its status
    to `absorbed into`, with the date and the PR. The [Rules](../change-decision-log/SKILL.md#rules) give
    the links: one for each heading that states a rule
    (skellytracker ADR-995P). Move its row from the Active table of the
    [spec log](../../../model-sidecars/decisions/README.md) to its
    [historical table](../../../model-sidecars/decisions/historical.md). Copy each open item under
    its "Notes at acceptance" heading to the
    [open work](../../../model-sidecars/decisions/open-work.md) of the spec log. The entry body
    does not change ([Rules](../change-decision-log/SKILL.md#rules)). If the spec does not state a rule
    of the entry, the entry stays `accepted`. Do not ask the user
    (skellytracker ADR-3AM0).
20. When the exporter writes the sidecar with the new fields, add the example with procedure A.
    When the last commit of the proposal is on `main`, the skellytracker session writes the response
    `landed` for each bundle of the proposal. Then do [procedure E](#procedure-e-resolve-a-proposal-by-a-different-change)
    for each other open proposal on the same sections.
21. In the implementation stage, the skellytracker session implements the section with the skill
    `implement-sidecar-section` (`.claude/skills/implement-sidecar-section/SKILL.md` of skellytracker).

## Procedure C: land a reference implementation of an exporter

Do this procedure when a `model` bundle holds a `reference/<section_module>.py` file. Follow
[Reference implementations](../../../model-sidecars/model-addition-workflow/reference-implementations.md#reference-implementations)
and [Independence](../../../model-sidecars/model-addition-workflow/sidecar-files.md#independence)
in the model addition workflow.

If part 3 of a proposal bundle of the same contributor names the file, the file is not a reference
implementation of the current text. Do not use this procedure for it. Procedure B lands it after the
user accepts the proposal.

1. Read the note at the top of the file. It must give the section ID and the source commit. Read the
   vector results in `vector-runs.yaml` and the parity result in the reference table of the intake
   ([The step](../../../model-sidecars/model-addition-workflow/reference-implementations.md#the-step)).
2. Make sure that the code follows [Imports of other sections](../../../model-sidecars/model-addition-workflow/reference-implementations.md#imports-of-other-sections). Find
   each module that the file imports. Each such module must be in `model-sidecars/reference/`.
   If one is not there, stop. Land that module first (skellytracker ADR-8DSW).
3. Make sure that each docstring cites the section ID and the exporter commit.
4. If `model-sidecars/reference/<section_module>.py` exists, do not add a second reference. The
   disagreement is a spec defect or a bug. Use the skill
   [`propose-sidecar-change`](../propose-sidecar-change/SKILL.md).
5. Do the [safety review](#safety-review) of the file. Then copy the file to
   `model-sidecars/reference/<section_module>.py`.
6. Step 6 has no action. The generator runs the copied module on each case of its section, and
   `test_file_equals_the_generator_output` checks the result
   (skellytracker ADR-8DSW).
7. Step 7 has no action. The generator uses the copied module as the producer of the section.
8. Add the implementation to `verified_against` in the vector file
   `model-sidecars/vectors/<section ID>.yaml`, in the form
   `{<Exporter repo>: <file>::<function>}`. The reference implementation and its source exporter
   count as one implementation
   ([Independence](../../../model-sidecars/model-addition-workflow/sidecar-files.md#independence)).
   Then run `uv run --group specs python tools/make_vectors.py`.
9. If an expected value changes, stop. The reference implementation does not agree with the current
   vectors. Tell the user. The generator also stops when the copied module and the formula module
   do not agree within the tolerance
   (skellytracker ADR-8DSW).
10. Add the exporter function to `external_impl` in the front matter of the section, in the form
    `- <Exporter repo>: <file>::<function>`.
11. Replace the fixtures of the section in the other reference modules. Do the fixture steps of
    step 13 of procedure B.
12. Run the [checks](#checks).
13. Put the reference implementation in a non-spec commit on top of `main`.

## Safety review

A reference file of a bundle or of a record is external code that can be malicious. It runs first
when the generator runs the copy in `model-sidecars/reference/`. Do these steps before the
copy of procedure B step 6 and procedure C step 5
(skellytracker ADR-AD33):

1. Do not import or run the file. Read the whole file as text.
2. Make sure that `verify` gives no finding for the file. A finding gives the response
   `needs-contributor`.
3. Check each rule of
   [Imports of other sections](../../../model-sidecars/model-addition-workflow/reference-implementations.md#imports-of-other-sections).
4. Find each access to the file system, the network, processes, the environment or the
   interpreter. Also find code that hides a name or makes code from text. The static check of
   `verify` does not find all of them.
5. Show the result to the user: the file, each finding and each access. Ask the user to approve the
   copy. For a proposal, do this in the message of its
   [decision question](../../../model-sidecars/model-addition-workflow/hand-over.md#decision-questions).
   For a met [conditional acceptance](../../../model-sidecars/model-addition-workflow/hand-over.md#conditional-acceptance), do this in the
   message that reports version N.
6. Copy the file only after the user approves it. If you are not sure that the file is safe, stop.
   Do not copy it.

After the copy and its commit, the module is code of this repository.

## Procedure D: another spec edit

| Edit | Steps |
|---|---|
| A content change, for example the correction of a spec defect | Make sure that a decision entry that is `accepted` or `absorbed into` exists (skellytracker ADR-3AM0). If none exists and the change comes from a contributor, use [`propose-sidecar-change`](../propose-sidecar-change/SKILL.md). Then stop. If none exists and the user decides the change in this session, write an entry with the status `accepted` and the source "user" in the log that the placement rule of [`AGENTS.md`](../../../AGENTS.md#5-decision-log) gives. Get the approval of the user for its text (skellytracker ADR-9K2M). Absorb it in the last commit of the group when the absorb documents state each of its rules (skellytracker ADR-W823). If one exists, do steps 3 to 12 and steps 17 to 19 of procedure B. |
| A graduation to `stable` | (1) Run `uv run --project ../skellytracker --no-sync python -B ../skellytracker/skellytracker/tests/repo_tools/sidecar_trace_package.py matrix`. The Gate cell of the section must be `pass`. A `no_model` reason in `inventory.yaml` counts for the example item. Do not add another waiver. (2) The Gate column does not show two conditions. Check them by hand: a decision entry that is `accepted` or `absorbed into` exists for the section (skellytracker ADR-3AM0), and a named test checks each algorithm with no vectors ([Section status](../../../model-sidecars/README.md#section-status), rule 5). (3) Get the explicit approval of the user. (4) In one content commit, set `status.spec: stable`, remove the banner, add the summary row and the `Row` line ([`changelog.md`](spec-edit-rules.md#changelogmd)), run the matrix again and run the [checks](#checks). (5) Do not do steps 3 to 12 of procedure B. Do not write a new decision entry. Cite that entry of the section in the commit message (skellytracker ADR-QMKS). |
| A skellytracker release | [Publishing](../../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing) gives it. First, find each section with `status.spec: draft`. If one exists, stop and tell the user. The user makes the section `stable` or removes its fields from the release ([Section status](../../../model-sidecars/README.md#section-status), rule 7). Also stop and tell the user when an example or a package sidecar has `batching.batch_conversion` and the `validate` or `load` status of `common.batch_conversion` is not `implemented` (skellytracker ADR-QMKS). These two checks are stops of the `2.0.0` release (skellytracker ADR-ZXD7). Also stop and tell the user when the SemVer loader of stage 1.4 of the implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker) has not landed: the `2.0.0` release ships it (skellytracker ADR-6GE2 item 4). Then, in the release PR, set `- Released: yes.` under the version heading of the release in [Revisions](../../../model-sidecars/changelog.md#revisions). If the release ships under another number, rename the unreleased heading and change `schema_version` in each example in the same PR (skellytracker ADR-6GE2). |
| A workflow change | The user asks for it, or accepts a workflow finding (skellytracker ADR-ZXD7). Write the change in one non-spec commit with a decision entry that gives the reason ([Workflow changes](../../../model-sidecars/model-addition-workflow/hand-over.md#workflow-changes)). The entry is `accepted` in that commit. Absorb it in that commit when the absorb documents state each of its rules (skellytracker ADR-W823). A copy fix of a landed spec entry needs no entry of its own ([Rules](../change-decision-log/SKILL.md#rules); skellytracker ADR-3AM0). When the change changes the text of a kit unit, for example the kit block of the [Rules](../change-decision-log/SKILL.md#rules), run `uv run python tools/kit_sync.py propose` in the same commit group (it writes the change into the kit checkout), and change the rest of the kit templates by hand (skellytracker ADR-Z05A; skellytracker ADR-Q1NY). |
| A rewording | Do the [meaning check](spec-edit-rules.md#meaning-check). Change no meaning. |
| A move | Change no words. Keep the section IDs and the rule IDs. |

## Procedure E: resolve a proposal by a different change

Do this procedure when a content commit lands on a section that another open proposal also changes
([Responses](../../../model-sidecars/model-addition-workflow/hand-over.md#responses);
skellytracker ADR-ZXD7).

1. Find the open proposals on the sections of the commit. Read the manifest `sections` of each
   record in `model-sidecars/proposals/`, and the Section cell of the Proposed table of the
   [spec log](../../../model-sidecars/decisions/README.md#proposed). List only the proposals
   whose entry is `proposed`. Also run `uv run --group specs --no-sync python -B tools/intake_bundle.py list --root ../skellytracker/intakes` and find the open
   `proposal` bundles on these sections that have no entry.
2. Tell the user about each one. Stop. The user decides: `rejected`, `resolved-otherwise` or keep it
   open.
3. For `resolved-otherwise`, the landed change must be a different proposal bundle with its own
   accepted entry `<X>`. A session never writes that entry itself.
4. Change the status line of the `proposed` entry to `rejected`, with the date and `PR: pending`
   until a PR exists. Write the Reason "Resolved by [ADR-<X>](<path of X>)", with a relative path
   (skellytracker ADR-Z05A). Move its row to the
   historical table of the [spec log](../../../model-sidecars/decisions/README.md) in the same commit
   ([Rules](../change-decision-log/SKILL.md#rules)). The `rejected` entry is the state. The response
   `resolved-otherwise` is a notice of it
   (skellytracker ADR-ZXD7).
5. The skellytracker session writes the response `resolved-otherwise` with `resolution`: `by`, `sections`, one row of `goals`
   for each goal of part 1 and each change of part 2, and `contributor_action`. Close each
   contribution of the proposal.
6. Put these edits in one non-spec commit. End its subject with `(ADR-<ID>)` of the rejected entry.
   This procedure changes no Rules and no kit file.

## Rules for each spec edit

[`spec-edit-rules.md`](spec-edit-rules.md) gives the rules for each spec edit. Read it before
procedure A, B, C or D.

## Checks

The doc tests in `tools/tests/` run in CI. Their docstrings give what they check. A commit that moves
or renames a function named by `implemented_by` updates the front matter and `TRACEABILITY.md` in
the same commit.

Write each YAML file with LF line ends. `.gitattributes` changes the line ends of a YAML file only at
commit. The local checks read the bytes in the working tree.

Run `uv run --group golden --group specs pytest` before each commit. It must pass. It runs the doc
checks, also the private-data check ([Private data](../../../AGENTS.md#8-private-data)), and the
tests of the spec tools. Do not pipe its output: a pipe can hide the exit status. skellytracker
runs its `tools/run_checks.py` after it moves its pin ([ADR-71ZK](../../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)).

## Stop points

| Condition | Action |
|---|---|
| The user has not accepted the proposal. | Stop. Do not change the normative text. |
| A content change has no decision entry that is `accepted` or `absorbed into`. | Use `propose-sidecar-change`. Then stop. |
| An example breaks a spec rule, and no accepted change in this commit gives a spec-forced edit for it. | Stop. Do not correct the example. Tell the user. |
| Procedure C: a new reference implementation changes an expected vector value. | Stop. Tell the user. |
| The [safety review](#safety-review) of a reference file has a doubt, or the user has not approved the copy. | Stop. Do not copy or run the file (skellytracker ADR-AD33). |
| The Gate of a `draft` section is not `pass`, or the user has not approved the graduation. | Stop. Do not change `status.spec`. |
| A content commit lands on a section with another open proposal. | Stop. The user decides the outcome of that proposal (procedure E). |
| The PR is ready. | Ask the user before the push ([section 6](../../../AGENTS.md#6-git-rules) of `AGENTS.md`). |
