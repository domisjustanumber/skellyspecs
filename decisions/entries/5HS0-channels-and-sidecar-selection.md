# 5HS0 — Channels of the sidecar roots, the selection of a sidecar, and the pinned node

**Status:** absorbed into [`file-layout.md#sidecar-roots`](../../model-sidecars/format/file-layout.md#sidecar-roots), [`file-layout.md#selection`](../../model-sidecars/format/file-layout.md#selection), [`onnx_model.md#fields`](../../tracker-pipelines/nodes/onnx_model.md#fields), [`onnx_model.md#validation-rules`](../../tracker-pipelines/nodes/onnx_model.md#validation-rules), [`file.md#behaviour`](../../tracker-pipelines/file.md#behaviour), 2026-12-08 (absorb at landing; PR: pending). It was accepted on 2026-12-08 (user).

## Decision

This entry puts items 5 to 8 of skellytracker ADR-T0C1 into the sidecar spec and the pipeline
spec.

1. **Channel.** Each sidecar root has a channel: `builtin`, `prod`, `experimental` or `user`. The
   place of the root gives the channel. A sidecar and a pipeline file have no channel field.
   `builtin` is the package root. `prod` and `experimental` are the two Hugging Face repositories
   that `skellytracker/core/model_zoo/model_sources.yaml` names. `user` is the user root and each
   source that a user adds.
2. **Selection.** A host selects one sidecar for a catalog key in this order:
   1. With a SHA-256 hash, for example `sidecar_sha256` of a pipeline node, the host uses the
      sidecar of the key that has that hash, in each version and each sidecar root. A version pin
      limits the search to that version. When no sidecar of the key has the hash, the load fails.
      The error names the hash and each version that the host found.
   2. Else, with a version pin, the host uses the sidecar of that version, in each channel.
   3. Else, the host uses the newest `source.version` in the channels `builtin` and `prod`, in PEP
      440 order. A sidecar in `experimental` or `user` is not a candidate. When the key has no
      sidecar in `builtin` or `prod`, the load fails. The error lists each version of the key and
      its channel.
3. **Pinned node.** `V-node.onnx_model-1` follows step 1 of item 2. The old rule compared
   `sidecar_sha256` with the newest sidecar of the key only.
4. **Pipeline files.** Each sidecar root can hold pipeline files in its folder `pipelines/`. A
   pipeline file has the channel of its root. Steps 2 and 3 of item 2 select a pipeline file for a
   pipeline key.

The text is in [Sidecar roots](../../model-sidecars/format/file-layout.md#sidecar-roots),
[Selection](../../model-sidecars/format/file-layout.md#selection), the
[`onnx_model` node](../../tracker-pipelines/nodes/onnx_model.md#fields) and
[Pipeline file](../../tracker-pipelines/file.md#behaviour).

## Reason

- The user accepted skellytracker ADR-T0C1 on 2026-12-08. Its item 7 is a change of the pipeline
  spec. Its items 5, 6 and 8 change the catalog rules that both specs use.
- Without item 3, a newer sidecar of a key from a source breaks each built-in pipeline that pins
  the older sidecar (skellytracker ADR-T0C1, Reason).
- The text "the newest version wins" was in the Implementer guidance of
  [Identity](../../model-sidecars/common/identity.md#implementer-guidance), which is not
  normative. The two specs depend on the rule, so it is now normative text of `format.file_layout`.
- When a key with no version has only `experimental` or `user` sidecars, the load fails (item 2,
  step 3). This is the literal reading of skellytracker ADR-T0C1 item 6. The user chose it over a
  fallback to the newest `experimental` or `user` sidecar.
- A version pin together with a hash limits the search, so that a config that gives both does not
  silently use a different version.

## Consequences

- The package code has no channels yet. It selects the newest version of all sidecar roots (`_select` of
  `skellytracker/core/detectors/catalog.py`), and compares the hash after the selection
  (`skellytracker/core/pipelines/_runtime/resolve.py`). Stage 2.6 of the skellytracker
  implementation plan changes it.
- A user who runs a model of a user source must pin its version, or run it through a pipeline node
  with `sidecar_sha256`.

## Alternatives rejected

- **A fallback to the newest `experimental` or `user` sidecar, with a warning.** A model that the
  project did not publish then runs with no pin.
- **A node with `sidecar_sha256` must not pin a version.** A new validation rule for no gain: the
  pin only limits the search.
