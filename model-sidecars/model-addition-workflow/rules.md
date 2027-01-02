# Rules

- The spec is normative. Do not change its meaning in your docs or code.
- If a model property does not map exactly to the spec, do not use an approximate mapping. Write a
  change proposal (phase 2) and stop.
- Known case: a model whose points only place the crop of the next model is a keypoint model, for
  example a hand re-crop model with the two points `crop_center` and `crop_scale`. Describe it with
  `role: [keypoint_detector]`, and put these points in a crop-only group of its landmark schema
  ([Crop-only groups](../post/keypoint/landmark-schema.md#crop-only-groups)). A model that also
  gives landmarks has the two kinds of group in one schema. Do not put such a point in a group of
  landmarks: a host reads each point of that group as a landmark of the subject. Do not propose a
  role for such a model ([ADR-3DQA](../decisions/entries/3DQA-crop-only-group-of-a-landmark-schema.md)).
- The evidence for a row is an upstream file and line, an upstream config key, or a read of the ONNX
  graph (the command, and the node or tensor name). For a `license` row, the license page of the
  weights or of a dataset is also primary evidence. Give its URL and the date that you read it
  (skellytracker ADR-V8FK). A
  page or a README of the owner of a dataset is enough evidence for the license and the contents of
  that dataset, for example the datasets that a combined annotation file holds. Give its URL, its
  commit or the date that you read it
  (skellytracker ADR-A2CW). A plan, a paper, a README, the notes of a
  contributor (for example an exporter) and a spec reference example are secondary sources. Mark a secondary citation with
  `(secondary)`. A row that has only a secondary source is `unverified`. The next three bullets give
  the exceptions.
- Training data that nobody can confirm: only rows LC3 and LC4
  ([ADR-Z4Y7](../decisions/entries/Z4Y7-training-data-that-nobody-can-confirm.md)).
  Such a row is `exact` when all of these are true:
  - The publisher of the weights, or of a start checkpoint, names each dataset in a public source.
    Mark it `(secondary)`. At least one dataset is named for the training run, and at least one for each
    start checkpoint.
  - The intake shows the research for each size: the metadata in the checkpoint file; the upstream
    training config and code; the README, the model card and the release page; the paper; and the same
    places for each start checkpoint. For each place, give the address, the date and what it says, or
    say that it does not exist.
  - None of these places gives primary evidence for the dataset and the size.
  - Each dataset with no primary evidence for one size or more has `unconfirmed_reason`
    ([Training data that is not confirmed](../common/license.md#training-data-that-is-not-confirmed)).
  - When a source of the publisher says that another model made labels for the training, the sidecar
    follows [Labels that another model made](../common/license.md#labels-that-another-model-made)
    ([ADR-ATK9](../decisions/entries/ATK9-labels-that-another-model-made.md)).

  The verdict `exact` then says that the sidecar tells correctly what is known. It does not say that
  the data is proven. If one of these is not true, the row stays `unverified`. No other row can use
  this bullet: a decode, a resize, a normalization and the license of the weights need their own
  evidence.
- A `near-miss` or a `gap` compares the property with the spec text. If only a secondary source shows
  the property, still give the row its `near-miss` or `gap` verdict. Mark the source `(secondary)`.
  Name the missing primary evidence in the row. The proposal of the row names it in part 1. Before
  the user accepts the proposal, part 1 must cite the primary evidence. An accepted near-miss has
  no proposal: its row must cite the primary evidence
  ([Accepted near-misses](phase-1-intake.md#accepted-near-misses)).
- An exporter document is a secondary source. A user decision cannot make it primary.
- A committed check can map a claim of a document to an upstream file and line. The check table must
  pin a full 40-character SHA on the default branch of the upstream repo. If the check passes, cite
  that upstream file and line as the primary evidence. Also cite the check ID and the document line,
  with the commit of the check table (skellytracker ADR-2XW6 item 8).
- A claim that no passing check maps to an upstream line stays `(secondary)`.
- A value that you choose (in an exporter, the exporter chooses it) has no upstream evidence.
  Examples are a name, a rule for the YAML file and a path. The model intake template lists these
  rows (heading "Verdicts"). For these rows
  (skellytracker ADR-ESP4):
  - Judge the verdict against the spec only. The sidecar value is what the spec requires.
  - Cite your code that writes the value. If no such code exists, write `none yet (no code)`. If you
    cannot read the code, write `not read (<reason>)`.
  - Such a row is not `unverified` only because the code does not exist or you cannot read it. In
    that case, write `not checked` in the last column.
  - If the exporter writes a different value today, the verdict stays `exact`. Write the exporter
    defect in the last column.
  - Such a row is a `gap` only when the spec has no rule for the role of the model (a new role), for
    example no `model_id` rule or no branch of the storage layout. The proposal of the role covers
    the row.
- Publish a sidecar only when the publish ban allows it
  ([Publishing](validation-and-publishing.md#publishing)).

## User decisions

skellytracker ADR-2XW6 item 8 makes this heading the home of these rules.

- A user decision is not evidence. It can choose a policy or a value. It cannot show an upstream
  property.
- A submission must not rely on a user decision that only a plan holds. Write each user decision in
  words. Do not cite its item number. Do not cite the path of the plan.
- If the decision is about your exporter, record it as an entry in the decision log of your repo.
  Cite the entry by the repo name, the ID and the commit.
- If the decision is about the spec, list it under "Plan decisions" in part 1 of the proposal. The
  user confirms or refuses it before acceptance. The decision entry of the proposal records it in
  words.
- If the decision is about the workflow or these rules, give it to the maintainer as a
  workflow finding, with the answer to "general rule or this intake only?"
  ([Questions before a pack](hand-over.md#questions-before-a-pack)). The user of `skellyspecs` decides each
  workflow finding. A spec PR or a model PR does not change the workflow
  ([Workflow changes](hand-over.md#workflow-changes),
  skellytracker ADR-ZXD7).

## Sources

skellytracker ADR-2XW6 item 8 makes this heading the home of these forms.

- Use the citation forms of [`AGENTS.md`](../../AGENTS.md#5-decision-log) and of the decision-log
  [Rules](../../.agents/skills/change-decision-log/SKILL.md#rules) also in an intake, a
  proposal, a reference file and spec guidance. The rule "Do not cite or link `plans/`"
  also applies to a bundle file of any repo. Cite upstream code, and the code of another repo, with
  a GitHub permalink. The permalink must pin a full 40-character SHA on the default branch of that
  repo. A permalink to an older commit of the default branch stays valid. In a new version, change
  only the permalinks whose cited lines changed (skellytracker ADR-37CD). The next bullets give the other forms.
- Cite an untracked plan or note of your repo as `the untracked <topic> plan of <repo> (secondary)`.
  Do not write its path or an item number. `pack --dry-run` gives a finding for each line of a
  bundle file that contains `plans/` ([Pack a version](hand-over.md#pack-a-version)).
- If the upstream source gives only a tag, find its SHA with `git rev-list -n 1 <tag>`. Make sure
  that the SHA is on the default branch with
  `git merge-base --is-ancestor <sha> origin/<default-branch>`. Write the SHA, then the tag.
- A commit that is not on the default branch of its repo is a secondary source. Give the repo, the
  full SHA and the branch.
- For a file of a released package, give the package name, the version, the name of the
  distribution file and the path of the file in the distribution. Example: `mediapipe==0.10.14`,
  `<wheel file name>`, `mediapipe/python/solutions/hands.py:79-83`.
- A file that git does not track is not evidence ([Parity](parity.md)). Cite the committed script
  that makes the file and the commit of the script. Give the full SHA-256 of the file.
- Cite a landed change by its entry `ADR-<ID>`. Cite an open change by the address of its issue or its PR,
  then write `(not accepted, secondary)`.
- Do not cite a bundle: it is only in your repo or on your disk.
- A GitHub permalink to a repo of a freemocap exporter is allowed. This is also true when the repo is
  private ([Private data](../../AGENTS.md#8-private-data)).
