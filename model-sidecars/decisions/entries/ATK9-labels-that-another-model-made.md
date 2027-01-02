# ATK9 — Spec change: labels that another model made

**Status:** absorbed into [`license.md#fields`](../../common/license.md#fields), [`license.md#training-data-that-is-not-confirmed`](../../common/license.md#training-data-that-is-not-confirmed), [`license.md#labels-that-another-model-made`](../../common/license.md#labels-that-another-model-made), [`rules.md#rules`](../../model-addition-workflow/rules.md#rules), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (user: "Yes to both.", to two questions, one of them in [Reason](#reason); PR: pending). The user confirmed items 1 and 2, and was told item 3 before the answer. A session wrote item 4 and the words of item 2 on the known limits. To confirm: these two.

## Decision

The headings of the status hold the text.

1. A model that made labels for the training of this model counts as a distillation teacher when the
   publisher of the weights clearly says so. Its datasets are then in `license.training_data`, as
   [ADR-1BS2](1BS2-distillation-teacher-is-a-start-checkpoint.md) says.
2. When the sources of the publisher are not clear, its datasets are not in the list. The
   `unconfirmed_reason` of the dataset whose labels it may have made names the doubt, with the known
   limits of the training data of that model.
3. A published dataset that came with its labels is not a case of this rule.
4. Such a doubt is enough for `unconfirmed_reason`, also when the dataset itself is confirmed. The
   reason then says that the dataset is confirmed.

## Reason

- The question, 2027-01-01: "Should we list the other model's training data only when the maker
  clearly says its labels trained this model, and otherwise just mention the doubt in the note?" The
  answer: "Yes to both."
- A model that learns from labels learns from the outputs of the model that made them. This is the
  same idea as ADR-1BS2.
- To list a dataset on an unclear sentence gives the model limits that it may not have. To say nothing
  hides limits that it may have.

## Consequences

- This entry adds a use of the key of
  [ADR-Z4Y7](Z4Y7-training-data-that-nobody-can-confirm.md). Its other items do not change.
- `schema_version` stays `2.0.0-alpha.2`, and no validation rule changes.

## Evidence

Secondary, from a session of Roboflow-Exporter, 2027-01-01:

- The RF-DETR paper (arXiv 2511.09554v2) names SAM2 labels of Objects365 for the segmentation family
  in its main text. Appendix A names them for "the segmentation and detection heads". Thus it is not
  clear for the detection models.
- SAM2 was trained on SA-1B (research only), SA-V (CC BY 4.0) and a set that is not public (arXiv
  2408.00714v2).
- **Correction of the Evidence of ADR-Z4Y7.** It says that the start checkpoints of RF-DETR are not
  public. That is wrong. On 2027-01-01, the start checkpoints of nano, small and medium answered on
  the download site of Roboflow. Nobody has read them yet. The name of the one of large is not known.
  The decision of ADR-Z4Y7 does not depend on this sentence.

## Alternatives rejected

- List the datasets in each case: the list then states a doubt as a fact.
- Ignore the labels: the limits of the other model are then hidden.
