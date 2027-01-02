# Z4Y7 — Spec change: training data that nobody can confirm

**Status:** absorbed into [`license.md#fields`](../../common/license.md#fields), [`license.md#training-data-that-is-not-confirmed`](../../common/license.md#training-data-that-is-not-confirmed), [`license.md#validation-rules`](../../common/license.md#validation-rules), [`rules.md#rules`](../../model-addition-workflow/rules.md#rules), [`hand-over.md#session-steps`](../../model-addition-workflow/hand-over.md#session-steps), [`validation-and-publishing.md#publishing`](../../model-addition-workflow/validation-and-publishing.md#publishing), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (user: the answers of [Reason](#reason); PR: pending). The user confirmed item 1, the first sentence of item 4 and the first sentence of item 6. A session wrote the rest. To confirm: items 2, 3, 5, 7 and 8; the conditions of item 4; the rest of item 6.

## Decision

The headings of the status hold the text.

1. A dataset that is not confirmed stays in `license.training_data`, with a note in the sidecar. The
   model card has the same note.
2. The note is the new optional key `unconfirmed_reason` of a dataset entry: the source that names
   the dataset, what is not confirmed with the sizes, the places that the writer checked, and the
   date. `V-common.license-7` permits the key and refuses an empty one.
3. The key applies to the full family, also when only one size is not confirmed. The list can then
   be incomplete.
4. A model with such a dataset can get the verdict `describes` when everything else passes and the
   intake shows the research. Rows LC3 and LC4 are then `exact`, under the conditions of
   [Rules](../../model-addition-workflow/rules.md#rules). No other row can use this.
5. The publisher of the weights or of a start checkpoint must name the dataset. A third party is not
   enough. The rows need a named dataset for the training run and for each start checkpoint, else they
   stay `unverified`. When the publisher names a dataset, `training_data: unknown` is not permitted.
6. A host never calls such training data open. It shows "not confirmed" with the reason, and it says
   that the list can be incomplete. A limit of a listed dataset still counts.
7. The reviewer opens each place that the intake lists. The author does not have to ask the
   publisher.
8. Such a dataset is not in the `datasets` metadata of the model card.

## Reason

- The user, 2027-01-01: "we probably won't ever know, so we need a way to publish with a status like
  this that says something like unconfirmed and people can decide how to interpret it".
- The question: "Should the note be stored in the model file, so FreeMoCap can show it, as well as
  on the model's web page?" The answer: "Q183 deeming model sidecar when you say the model file.
  Otherwise, yes." The model file of the question is the sidecar, and not the ONNX file.
- The question: "If everything else passes and the research is shown, can the model be published as
  fully checked, with this note on it?" The user was told that "fully checked" means that the model
  works as described and the note is honest, and not that the training data is proven. The answer:
  "Q184, yes."
- The question: "Should FreeMoCap never say "Trained on open data" for a model with this note?" The
  answer: "Q185, yes."
- Before, a row with only a secondary source stayed `unverified`. Thus a publisher that names its data
  only in a paper stopped the model, and a publisher that names no data did not
  (`training_data: unknown`).

## Consequences

- `schema_version` stays `2.0.0-alpha.2`: no program release wrote it
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
  item 4). A sidecar with no such key does not change.
- skellytracker refuses an unknown key. A build of it without this change refuses a sidecar that has
  the key.
- No tool can check the research or the sizes: the reason is free text. The reviewer checks them.
- No ONNX file changes, and no parity run is necessary.
- The publish ban stays ([Publishing](../../model-addition-workflow/validation-and-publishing.md#publishing)).

## Evidence

Secondary, from Roboflow-Exporter ADR-7Q19, 2027-01-01: for RF-DETR nano, small and medium, the
checkpoint names COCO. For large, only the README does. Only the paper names Objects365, and the start
checkpoints are not public. The model card of DINOv2 names LVD-142M.

## Alternatives rejected

- Only the model card and the intake: the sidecar then shows the list as a fact.
- `training_data: unknown`: it hides the limits of the named datasets.
- A key `confirmed: false` beside a reason: two keys can disagree.
- A list of sizes on the entry: no host calculates with it, and the reason names the sizes.
- A new verdict: each tool and gate that reads a verdict changes, and a user does not see it.
