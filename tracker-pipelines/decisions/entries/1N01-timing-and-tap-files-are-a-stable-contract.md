# 1N01 — The timing file and the tap files are a stable contract, and the timing header names the model file and its input size

**Status:** absorbed into [`timing.md#fields`](../../timing.md#fields), [`timing.md#behaviour`](../../timing.md#behaviour), [`timing.md#implementer-guidance`](../../timing.md#implementer-guidance), [`taps.md#fields`](../../taps.md#fields), [`taps.md#behaviour`](../../taps.md#behaviour), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user).

## Decision

1. The sections `pipeline.timing` and `pipeline.taps` are `stable`.
2. The number at the end of `schema` changes only with a breaking change. A breaking change removes or
   renames a key, or changes the type, the unit or the meaning of a key. A new key keeps the number.
   A reader ignores a key that it does not know, and refuses a number that it does not know.
3. A node item has the new keys `artifact_filename`, `input_width` and `input_height`. They are null
   for a node that is not an `onnx_model` node. The numbers of the two schemas stay `1`.
4. The tap section states what the files already hold: source-image pixels with no clip, the flat list
   `x`, `y`, `score` for each point, and null for `x` and `y` of a missing point.
5. The aggregation helper refuses events of two or more model nodes.
6. skellybench reads the events itself. This replaces the rejected alternative "skellybench aggregates
   the raw events" of skellytracker ADR-0WTV.

## Reason

- skellybench runs skellytracker as a subprocess and reads only these files. It pins a commit, and it
  must know which changes can break it.
- The header had the hash of a model file, but not its name or its input size. A user had to type them.
- The helper gave the mean of the stage times of two models. In a run of 30 images on the CPU, it gave 232.6 ms for
  `inference`. The two nodes took 141.6 ms and 323.7 ms.
- skellybench reports the times of each node. The record of the helper has one value for each stage.

## Alternatives rejected

- **The helper gives the sum of the two models.** A sum hides which model is slow, and no caller needs it.
- **A key with the skellytracker commit.** The package reads its commit from its install record. An
  editable checkout has none there, so the key would be null for a benchmark run. `git` also finds
  changes that are not committed.
- **Boxes from a file as the input of a run.** The user did not ask for it.
