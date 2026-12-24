# Spec change proposals

This folder holds the spec change proposals from before
[ADR-S0TT](../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md). No new
folder comes here: a spec change is now a PR. Each proposal has one
folder, `<slug>/`. The folder is a byte copy of one version of a `proposal` bundle, with its
`manifest.yaml`
([Tracked records](../model-addition-workflow/hand-over.md#tracked-records);
skellytracker ADR-ZXD7).

This branch holds only the record `simcc-score-map`, because a test and the section
[`post.keypoint.score_map`](../post/keypoint/score-map.md) use it. The other records are in the
[complete folder](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/model-sidecars/proposals/README.md).

The files are informative. Only the section files are normative. Each record has one decision entry `<id>-<slug>.md` in the
[spec log](../decisions/README.md). The status of that entry is the state of the proposal
([States](../model-addition-workflow/hand-over.md#states)).
[Submit your work](../model-addition-workflow/submit-your-work.md) gives the steps of a new change.
