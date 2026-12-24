# A562 — Spec change: hand-side-associate-hands-output

**Status:** absorbed into [`associate.md#fields`](../../nodes/associate.md#fields), [`associate.md#behaviour`](../../nodes/associate.md#behaviour), [`associate.md#validation-rules`](../../nodes/associate.md#validation-rules), [`mediapipe_tasks.md#behaviour`](../../nodes/mediapipe_tasks.md#behaviour), [`graph.md#behaviour`](../../graph.md#behaviour), [`outputs.md#fields`](../../outputs.md#fields), [`outputs.md#behaviour`](../../outputs.md#behaviour), [`outputs.md#validation-rules`](../../outputs.md#validation-rules), [`taps.md#fields`](../../taps.md#fields), [`taps.md#behaviour`](../../taps.md#behaviour), 2026-12-02 (absorb at landing; PR: pending). It was accepted on 2026-12-02 (user; proposal-hand-side-associate-hands-output@skellytracker@v2).

## Decision

The record is
[`proposal.md`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/tracker-pipelines/proposals/hand-side-associate-hands-output/proposal.md).

- Section: new section `node.associate`, and `node.mediapipe_tasks`. The text for `pipeline.graph`,
  `pipeline.outputs` and `pipeline.taps` lands with this proposal, as one change. The manifest
  cannot list them: `tools/intake_bundle.py` refuses a node proposal with a section that is not
  `node.<type>`.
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
- Target spec version: `2.0.0`, the open target.
- Models: none. The pipeline uses the MediaPipe Hand Landmarker of the `mediapipe_tasks` node.
- Supersedes: none.
- Related: skellytracker ADR-TH8E (v2.0.0 tracks one person; this change keeps
  `V-pipeline.graph-11` and changes the text of [Graph](../../graph.md#behaviour) item 8).

The user decided these points of the record ("Open points") as the record gives them:

- In the running mode `image`, `associate` gives no id.
- The key `hands` accepts a sided port with no `associate` node. Each track id is then -1.
- `V-node.associate-2`: on a port that is not sided, the file must give `side_vote_frames: 1`.
- The names `HandKeypoints` and `sided`.
- A present row with no point gets no track.
- A replay gives -1 for a tap line with no `side` key or no `track_id` key.
- Equal total costs: the node can take any one assignment. A tie order is out of scope.
- The defaults of `associate` are the upstream numbers. A default of `keypoint_distance_px`
  relative to the box size is a later proposal.
- The format name of the tap files stays `skellytracker.tap/1` ([Taps](../../taps.md#fields)).

## Reason

A pipeline with only hands could not load. No output key delivered hand points:
`V-pipeline.outputs-1` allowed only `wholebody`, `holistic` and `boxes`. The `hand` variant gave no
side. Each `track_ids` value was -1, and the spec had no `associate` node type. The pipeline
replaces the preset `mediapipe_hands` of freemocap/skellytracker.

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

Three implementations give the `expect` of each of the 12 cases, as the contributor reports: the
reference module (a search of each assignment), the skellytracker node (Hungarian method), and a
second author. The second author was an agent that saw only the record text and the cases with no
`expect`. The user set this agreement as the condition of the acceptance.

`verify` of `tools/intake_bundle.py` gives no finding for version 2. The reference module was read
as text before the copy. The user approved the copy for its SHA-256,
`f89f227ceb17e32956d87b34ec6f157040038135e8c6dabb9d48e811a7a2d2dc`.

## Open work

[open-work.md](../open-work.md)

## Notes at acceptance

- The vector file is `unverified`. The skellytracker node and the implementation of the second
  author are not committed. The skellytracker session gives the `verified_against` line when the
  node is committed.
- Editorial fixes of the landed text. The second author had to guess in ten places, and each
  guess was the reading of the reference module. [Node: associate](../../nodes/associate.md#behaviour)
  now states them: the box uses a point at any score (step 5); a present row with no point keeps
  its input side (step 5); a shared point is not missing in the track and in the row (step 6.3);
  the cost gate applies after the assignment (step 6.5); a new track goes after the tracks that
  stay (step 4); the motion is the row minus the last matched row, and it is `(0, 0)` with no
  common point (step 7); the tie of the vote (step 9); a track with no kept side keeps the input
  side (step 9); an empty input has the `timestamp_ms` of its frame (steps 2 and 3); the kind of
  each rule (Validation rules). The steps 12 and 13 are in the Behaviour list.
- The landing has two commits: the spec commit in this repository, then the pin and the package
  commit in skellytracker.

_Edited 2026-12-23 (this branch): link repair._
