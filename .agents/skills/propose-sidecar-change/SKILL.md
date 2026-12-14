---
name: propose-sidecar-change
description: Use this skill when the sidecar spec does not describe a model property exactly (a `near-miss` or a `gap`). Use it to write the eight-part spec change proposal, to open its GitHub issue, to put the change into a clone of `skellyspecs`, and to answer the review of its PR.
---

# Propose a sidecar spec change

This skill uses ASD-STE100 Simplified Technical English.

This skill is phase 2 of the new-model workflow. A proposal asks for one new or changed contract unit
of the spec ([Proposal forms](../../../model-sidecars/model-addition-workflow/hand-over.md#proposal-forms))
and for its implementation.

This skill wraps "Phase 2" of the
[model addition workflow](../../../model-sidecars/model-addition-workflow/phase-2-proposal.md#phase-2-propose-a-spec-change-and-its-implementation)
and the [change proposal template](../../../model-sidecars/templates/change-proposal.md). The
workflow and the template give the rules and the details. This skill gives the order of the steps,
the inputs, the outputs and the stop points. If this skill and the workflow do not agree, follow the
workflow. The spec is normative. The workflow is the same for an exporter and for a human
contributor.

## Where this skill runs

| Place | What you do | Where you stop |
|---|---|---|
| Your repo, for example an exporter | Open the issue. Write each proposal, and check it with `fill` and `pack --dry-run`. | When the issue has no label `direction-ok` yet. |
| Your clone of `skellyspecs` | Put the change in the spec files, with a `proposed` decision entry, and open the PR. | After the PR. The maintainer accepts or refuses it. |

**In an exporter repo:**

- This skill file is in the `skellyspecs` repo. Read it and each linked file on GitHub, at the commit
  that [Where to read the spec](../../../exporter-guide/sidecars/where-to-read.md#where-to-read-the-spec)
  gives. The relative links resolve there. You need no local copy.
- [Submit your work](../../../model-sidecars/model-addition-workflow/submit-your-work.md) gives the steps on GitHub. Each issue, comment, push
  and PR needs the word of the user.
- If your agent does not support skills, read this file. Then do its steps in order.

## Files

| File | Link |
|---|---|
| Model addition workflow, "Phase 2" | [phase-2-proposal.md](../../../model-sidecars/model-addition-workflow/phase-2-proposal.md#phase-2-propose-a-spec-change-and-its-implementation) |
| Submit your work | [submit-your-work.md](../../../model-sidecars/model-addition-workflow/submit-your-work.md) |
| Hand-over bundles | [hand-over.md](../../../model-sidecars/model-addition-workflow/hand-over.md) |
| Change proposal template | [change-proposal.md](../../../model-sidecars/templates/change-proposal.md) |
| Changelog, "Considered and deliberately not added" | [changelog.md](../../../model-sidecars/changelog.md#considered-and-deliberately-not-added) |
| Section map and validation index | [README.md](../../../model-sidecars/README.md#section-map) |
| skellytracker package code (for part 6) | skellytracker/ (`skellytracker` of skellytracker) |
| Decision log | [README.md](../../../model-sidecars/decisions/README.md) |

## Inputs

In an exporter repo:

- the intake of the `model` bundle, with its `near-miss` rows and `gap` rows (from the
  skill [`author-sidecar`](../author-sidecar/SKILL.md));
- the upstream evidence of each row;
- the committed host implementation of the exporter, if it exists;
- or a host implementation that does not agree with an existing reference implementation;
- the open issues and the open PRs of `skellyspecs` that cover the same property, if they exist.

If the evidence of a row is only a secondary source, you can still write its proposal. Follow the
evidence rule in [Rules](../../../model-sidecars/model-addition-workflow/rules.md#rules). Name the primary evidence
that is missing in part 1.

A gap that a session of `skellyspecs` finds goes on the spec-defect list of the
[`open-work.md`](../../../model-sidecars/decisions/open-work.md#spec-defects) of the spec log.

## Outputs

| Place | Output |
|---|---|
| GitHub | One issue for each contract unit. |
| Your repo | One `proposal` bundle for each contract unit: a local draft with the files of [Payload](../../../model-sidecars/model-addition-workflow/hand-over.md#payload). |
| Your repo | The parity script of part 5, committed. |
| Your repo | The issue and the PR of each proposal in the intake. |
| A branch of your `skellyspecs` fork | The section text, the changelog row, the reference module, the vectors, the changed examples and the decision entry with the status `proposed`. |
| GitHub | One PR for each contract unit. |

## Procedure in an exporter repo

### Step 1: Prepare

1. Do the steps of
   [Where to read the spec](../../../exporter-guide/sidecars/where-to-read.md#where-to-read-the-spec). Get the
   two commits
   ([The commit of the spec text](../../../model-sidecars/model-addition-workflow/reading-the-spec.md#the-commit-of-the-spec-text)).
2. If a commit or an address does not exist, stop. Ask the user what to do.
3. Find your model in
   [Scope of this revision](../../../model-sidecars/changelog.md#scope-of-this-revision). If it
   is not in the list, say so in part 1. Do not write a scope entry. The model joins the list on
   acceptance.
4. Read the table
   [Considered and deliberately not added](../../../model-sidecars/changelog.md#considered-and-deliberately-not-added).
   If your gap is in it, cite the row in part 1. Give the evidence that a model needs the feature now.
5. Do [Open an issue](../../../model-sidecars/model-addition-workflow/submit-your-work.md#open-an-issue) for each contract unit
   ([Step 2](#step-2-find-the-contract-units)). Search first. When an open issue or an open PR asks for the
   same change, add your evidence there and write no proposal.
6. Read each decision entry that the "Authoring guidance" or the "Implementer guidance" of your sections
   cites.
7. If the exporter has no git repo, follow
   [A contributor with no git repo](../../../model-sidecars/model-addition-workflow/README.md#a-contributor-with-no-git-repo).

### Step 2: Find the contract units

1. Group the `near-miss` rows and the `gap` rows of the intake by contract unit. A unit can change
   more than one section.
2. Write one proposal for each group. Do not put two contract units in one proposal. List each
   changed section in the manifest `sections`. Put first the section that is the Section cell of the
   entry.
3. Put a new role with its enum edits and path edits in one proposal (part 2 of
   [Phase 2](../../../model-sidecars/model-addition-workflow/phase-2-proposal.md#phase-2-propose-a-spec-change-and-its-implementation)).
4. If a proposal needs another proposal, write its issue in the header.

### Step 3: Write each proposal

1. Copy the change proposal template to `proposal.md` of your working draft of the bundle. `<slug>`
   is a short lowercase name of the change, with hyphens.
2. Follow [How to use this template](../../../model-sidecars/templates/change-proposal.md#how-to-use-this-template).
3. Fill in the [Header](../../../model-sidecars/templates/change-proposal.md#header).
4. Fill in the eight parts. Each part has its rules in the template and in the workflow:

   | Part | Template heading | What to check |
   |---|---|---|
   | 1 | [1. Gap](../../../model-sidecars/templates/change-proposal.md#1-gap) | Give a number where possible. |
   | 2 | [2. Spec change](../../../model-sidecars/templates/change-proposal.md#2-spec-change) | Write the exact normative text in ASD-STE100. List each place that the change edits. |
   | 3 | [3. Reference implementation](../../../model-sidecars/templates/change-proposal.md#3-reference-implementation) | Follow [Imports of other sections](../../../model-sidecars/model-addition-workflow/reference-implementations.md#imports-of-other-sections). Write `reference/<section_module>.py` in the proposal bundle. If no host code exists yet, write the functions from the text of part 2, and write `source commit: none (no host code)` in the note at the top of the file. |
   | 4 | [4. Vectors](../../../model-sidecars/templates/change-proposal.md#4-vectors) | Make the vectors with part 3. Verify the numeric cases against the host implementation. [4. Vectors](../../../model-sidecars/templates/change-proposal.md#4-vectors) gives the cases that the host runs (skellytracker ADR-ESP4). If you cannot, write `unverified: <reason>`. Give each pixel case a tolerance in `compare`. Write the author keys of the cases to `vectors/<section ID>.yaml` in the proposal bundle, in the case form of the template. Then run `fill` of `tools/make_vectors.py` as part 4 of the template gives. It writes `expect` (skellytracker ADR-8DSW). |
   | 5 | [5. Parity evidence](../../../model-sidecars/templates/change-proposal.md#5-parity-evidence) | Follow [Parity](../../../model-sidecars/model-addition-workflow/parity.md#parity). Commit the script. If you cannot run the script or commit it, write `to run` and describe the script. If you do not know the path or the commit of the script, write `unknown (<reason>)`. |
   | 6 | [6. skellytracker implementation proposal](../../../model-sidecars/templates/change-proposal.md#6-skellytracker-implementation-proposal) | Read the package code at the skellytracker commit. If a call site is not known, write `for the implementer`. |
   | 7 | [7. Exporter impact](../../../model-sidecars/templates/change-proposal.md#7-exporter-impact) | List each affected sidecar group: owner repo, inventory key or model, and change. |
   | 8 | [8. Alternatives considered](../../../model-sidecars/templates/change-proposal.md#8-alternatives-considered) | Include the near-miss and the reason to reject it. |

5. If a part has no content, write `none` and the reason. Do not delete a part.
6. Do not write a sidecar file of the model with the proposed fields. Part 2 can have YAML excerpts.
7. If your host code does not agree with an existing reference implementation, write a proposal. Do
   not write a second reference implementation
   ([Reference implementations](../../../model-sidecars/model-addition-workflow/reference-implementations.md#reference-implementations)).
8. From the 2.0.0 pre-release, part 3 holds no reference implementation. Give the change of the
   package code in a PR to skellytracker, and link it ([Patches](../../../model-sidecars/model-addition-workflow/hand-over.md#patches);
   skellytracker ADR-6J8E item 2).
   Verify the vectors of part 4 with the commit of that PR
   ([Independence](../../../model-sidecars/model-addition-workflow/sidecar-files.md#independence)).
9. A change of a pipeline node type is a node proposal, not a sidecar proposal. Follow
   [Change a node type](../../../tracker-pipelines/contributions.md#change-a-node-type).

### Step 4: Check and link

1. Name the issue of each proposal in the intake, in
   [Proposals and reference files](../../../model-sidecars/templates/model-intake.md#proposals-and-reference-files).
2. Do the checklist [Before you stop](../../../model-sidecars/templates/change-proposal.md#before-you-stop).
3. Run `fill` on each `vectors/<section ID>.yaml`, as
   [4. Vectors](../../../model-sidecars/templates/change-proposal.md#4-vectors) gives.
   `fill` runs the code of `--reference`. Give only the `reference/` folder of the payload of the
   same bundle. Never give the code of another contributor, also as a copy
   (skellytracker ADR-AD33).
4. Run `pack --dry-run` ([Pack a version](../../../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version)). Correct each finding.
5. Tell the user these items:
   - the issue of each proposal and its label;
   - the dependencies between the proposals;
   - the primary evidence that each proposal still needs;
   - the spec defects that you found and did not propose;
   - each result that is `to run`.
6. When the issue has the label `direction-ok`, do the
   [procedure in your clone](#procedure-in-your-clone-of-skellyspecs). Until then, continue with other work.

## Procedure in your clone of `skellyspecs`

Do this procedure when the issue has the label `direction-ok`. It puts the checked proposal into the files
of the spec. [Submit a spec change](../../../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-spec-change)
gives the branch, the commit and the PR around it.

### Step 1: Prepare

1. Read [section 4](../../../AGENTS.md#4-project-rules) and
   [section 5](../../../AGENTS.md#5-decision-log) of `AGENTS.md`, and
   [`model-sidecars/AGENTS.md`](../../../model-sidecars/AGENTS.md).
2. Read the [Rules](../change-decision-log/SKILL.md#rules) and the
   [entry template](../../../decisions/template.md) of the decision log.
3. Read [Rules for each spec edit](../change-sidecar-spec/spec-edit-rules.md#rules-for-each-spec-edit).

### Step 2: Get the proposal

1. Take the payload that passed `fill` and `pack --dry-run`
   ([Check locally](../../../model-sidecars/model-addition-workflow/submit-your-work.md#check-locally)). A payload with a
   finding is not ready.
2. Make your branch from the newest `upstream/main`. If a section file changed after the commit that you
   read, read the change. Correct part 2 and the vectors first when they no longer fit.

### Step 3: Copy the proposal into the spec folder

Do steps 3 to 9, 11 and 12 of
[Procedure B](../change-sidecar-spec/SKILL.md#procedure-b-land-an-accepted-proposal) of
`change-sidecar-spec`. They put part 2 in the section files, part 3 in `reference/`, part 4 in `vectors/`
and the edits of part 7 in the examples. Do not copy `proposal.md` into the repository.

### Step 4: Write the decision entry

1. Run `git fetch --all`. Then run `uv run python tools/check_decision_log.py --new`.
   Give the entry the ID of the `new:` line ([section 5](../../../AGENTS.md#5-decision-log) of
   `AGENTS.md`).
2. Name the file `model-sidecars/decisions/entries/<id>-<slug>.md`. Use the slug of the proposal. The title is
   "<id> — Spec change: <slug>".
3. Write the status line: `**Status:** proposed, <YYYY-MM-DD> (<your repo>; issue #<n>).`
4. In the Decision section, give these items in a list: the section, the change, the target spec version
   (the open target, for example `2.0.0`), the models, and the entries that the change supersedes.
5. In Reason, give the gap (part 1) in a few sentences. In Evidence, give the parity numbers, the script
   and its commit (part 5). In Alternatives rejected, give part 8. An issue and a PR are not in git, so
   the entry must hold each fact that a later reader needs.
6. Add the heading "Before acceptance" at the end. List the missing primary evidence, each `to run` result,
   each open question, each `needs-export` example and each plan decision of part 1. The user must
   confirm or refuse each plan decision
   ([User decisions](../../../model-sidecars/model-addition-workflow/rules.md#user-decisions);
   skellytracker ADR-FDTD). Write `none` when the list is empty.
7. Keep the entry inside the entry limit (skellytracker ADR-Z05A). Write it in ASD-STE100. Write the repo
   name with the ID of an exporter decision, for example "OpenMMLab-Exporter 0020".
8. Add the entry to the Proposed table of the [spec log](../../../model-sidecars/decisions/README.md), with
   the status `proposed`. Its Section cell is the section ID of the proposal in backticks.
9. If the change supersedes an accepted entry, restate each kept rule in full or by a link, as the
   [Rules](../change-decision-log/SKILL.md#rules) allow. The old entry changes its status only at the
   acceptance.

### Step 5: Check and submit

1. Run `uv run --group golden --group specs pytest`. It must pass.
2. Continue with step 4 of [Submit a spec change](../../../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-spec-change).
   Give parts 5, 6 and 7 of the proposal in the PR text. Link the issue for parts 1 and 8.
3. Stop. Tell the user the address of the PR.

### Record a new version

Do these steps when the review asks for a change.

1. Change the payload first. Run `fill` and `pack --dry-run` again.
2. Put the change in the same files of the branch, in a new commit. Change the entry where the facts
   change. Delete each item of "Before acceptance" that the commit closes.
3. Run `uv run --group golden --group specs pytest`. Ask the user for the push.

## Stop points

| Condition | Action |
|---|---|
| A commit or an address does not exist (exporter repo). | Stop. Ask the user what to do. |
| You come to your first local check (`batch`, `fill` or `pack --dry-run`) and the user has no clones. | Stop. Ask the user to fork the two repositories ([Make the two clones](../../../model-sidecars/model-addition-workflow/submit-your-work.md#make-the-two-clones)). |
| A step is visible outside the machine: an issue, a comment, a push or a PR. | Show the text to the user. Ask for the approval. |
| The issue has no label `direction-ok`. | Do not open the PR. |
| You opened the PR. | Stop. Tell the user its address. The maintainer accepts or refuses it. |
