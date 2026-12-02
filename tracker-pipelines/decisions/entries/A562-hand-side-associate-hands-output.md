# A562 — Spec change: hand-side-associate-hands-output

**Status:** proposed, 2026-12-02 (proposal-hand-side-associate-hands-output@skellytracker@v2).

## Decision

**Proposed, not decided.** The record is
[`proposal.md`](../../proposals/hand-side-associate-hands-output/proposal.md).

- Section: new section `node.associate`, and `node.mediapipe_tasks`. Part 2 of the record also
  gives text for `pipeline.graph`, `pipeline.outputs` and `pipeline.taps`, as places of the same
  change. The manifest cannot list them: `tools/intake_bundle.py` refuses a node proposal with a
  section that is not `node.<type>`.
- Change:
  - A `keypoints` row gets the field `side`: 0 left, 1 right, -1 none. The variant `hand` of
    `mediapipe_tasks` sets it from the handedness label of MediaPipe, with no param and no score.
  - New node type `associate`. It gives each present row a track id for each camera, from a match
    of boxes and points with the minimum total cost. It votes the side over the last
    `side_vote_frames` matches of a track. Its input can have `I` > 1.
  - New output key `hands`, for a sided port with one group. Its delivered value has `side` and
    `track_ids`. The output schema gets the field `sided`.
  - A `keypoints` line of a tap gets the keys `side` and `track_id`.
  - New example `mediapipe-hands-tasks`. A reference module and 12 vector cases are new.
- Target spec version: the manifest gives `2.0.0`, the open target. The contributor reports that
  the user wants the change after 2.0.0. The user decides (see "Before acceptance").
- Models: none. The pipeline uses the MediaPipe Hand Landmarker of the `mediapipe_tasks` node.
- Supersedes: none.
- Related: skellytracker ADR-TH8E (v2.0.0 tracks one person; this change keeps
  `V-pipeline.graph-11` and changes the text of [Graph](../../graph.md#behaviour) item 8).

## Reason

A pipeline with only hands cannot load today. No output key delivers hand points:
`V-pipeline.outputs-1` allows only `wholebody`, `holistic` and `boxes`. The `hand` variant gives no
side. Each `track_ids` value is -1, and the spec has no `associate` node type. The pipeline
replaces the preset `mediapipe_hands` of freemocap/skellytracker. The user decided the design in a
session of skellytracker on 2026-12-02, as the record reports.

## Evidence

Part 5 of the record. The first two vector cases give the ids and the sides that two upstream tests
assert. Measured by the contributor (Windows, CPU, MediaPipe 1.2.2): the public freemocap sample
recording, 3 cameras, 222 frames each. With `max_instances: 2`, 24 to 35 % of the frames have 2
hands, and a frame takes 18 to 19 ms (mean).

Reported by the contributor on 2026-12-02, after the record, for the file of part 1
(`max_instances: 4`) on the same recording: 28 to 39 tracks for each camera in 222 frames, for the
two hands of one person. A track changes its side 6 to 12 times after the vote, and its label 13
to 36 times before the vote. A frame takes 24 to 26 ms (mean). The cause is the
cost gate: 22 to 35 of the new tracks of a camera start while a live track is free and the match
cost is above `max_match_cost`. A hand box is 58 to 80 pixels in a 720x1280 image, and
`keypoint_distance_px` is 200 pixels. With `keypoint_distance_px: 800` the count is 7 to 11. The
recording has no ground truth of the hand identity. No number of upstream exists for it.

`verify` of `tools/intake_bundle.py` gives no finding for version 2. The reference module was read
as text and not run. Its SHA-256 is
`f89f227ceb17e32956d87b34ec6f157040038135e8c6dabb9d48e811a7a2d2dc`.

## Open work

[open-work.md](../open-work.md)

## Before acceptance

Checklist and evidence:

- [ ] The vector file is `unverified`. (changed 2026-12-02) The contributor reports that its
      skellytracker node agrees with each of the 12 cases. The node is not committed, the run
      used a scratch adapter, and one author wrote the node and the reference module. The node
      uses the Hungarian method, and the reference module searches each assignment.
- [ ] (changed 2026-12-02) The measurement of the file of part 1 is in Evidence, and not in the
      record.
- [ ] The header paragraph of the record names two sections outside `node.*`. Part 2 changes
      three: `pipeline.taps` is the third.
- [ ] Part 2.1 does not list `reference/pipeline_config.py`, the JSON Schema and the changelog.
      Part 2.2 and part 2.5 give their changes.
- [ ] The steps 12 and 13 of `associate` come after the implementer guidance in the record. The
      landing puts them in the Behaviour list.

Questions for the user. Each one is a choice of the contributor in the record ("Open points"):

- [ ] The three sections outside `node.*` land with this proposal, as one change. The other way:
      a workflow and tool change first, so that a manifest can list them.
- [ ] The spec version of the change: `2.0.0`, or the next open target after its release.
- [ ] In the running mode `image`, `associate` gives no id.
- [ ] The key `hands` accepts a sided port with no `associate` node. Each track id is then -1.
- [ ] `V-node.associate-2`: on a port that is not sided, the file must give `side_vote_frames: 1`.
      The other way: the node ignores the param there.
- [ ] The names `HandKeypoints` and `sided`.
- [ ] A present row with no point gets no track.
- [ ] A replay gives -1 for a tap line with no `side` key or no `track_id` key. The other way: the
      replay refuses the line.
- [ ] Equal total costs: the node can take any one assignment (step 13). The other way: a tie
      order, as `assign_keypoints` has. The reference module takes the first assignment of its
      search, so a later vector with a tie would fix that order.
- [ ] The defaults of `associate` are the upstream numbers. `keypoint_distance_px` is in pixels,
      so its default depends on the image size and the hand size (see Evidence). The contributor
      recommends to keep the upstream defaults, and a default relative to the box size later.
- [ ] A `keypoints` line of a tap gets two keys, and the format name of the tap files stays
      `skellytracker.tap/1` ([Taps](../../taps.md#fields)). The other way: a new format name.

Landing:

- [ ] The copy of the reference module needs the approval of the user for its SHA-256.
- [ ] The landing has two commits: the spec commit in this repository, then the pin and the
      package commit in skellytracker. The acceptance gate of a 2.0.0 pre-release runs in
      skellytracker.
