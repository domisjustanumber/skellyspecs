# 6CTF — Spec change: a-graph-output-that-outputs-does-not-list

**Status:** absorbed into [`outputs.md#behaviour`](../../common/outputs.md#behaviour), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Ignore extra model outputs"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-26.

## Decision

- Section: `common.outputs`.
- Change: [Outputs](../../common/outputs.md#behaviour) gets these sentences: "The ONNX graph
  can have an output tensor that `outputs` does not list. The host does not read that tensor,
  and the host does not refuse the file because of it. No rule of this section applies to it.
  A rule of another section that names each graph output applies to it, for example a step of
  the batch conversion."
- No field and no rule ID are new. The sidecar spec stays `2.0.0-alpha.2`, because no program
  release wrote it.

## Reason

- The hand landmark model of the scope list gives world landmarks. The closed set of
  `semantic` has no value for them, and no pipeline output has a place for them. The text
  did not say if a sidecar can leave such a tensor out.
- A graph with the tensor removed is another export for each such model. The rule lets an
  exporter keep the graph of the source.

## Evidence

- The rule comes from the section text. No host ran a file with such a tensor against this
  rule in this session.
- Secondary: the export of MediaPipe-Exporter-v2 at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local, keeps the world
  landmarks of the hand landmark model as a graph output. This session read its entry JFX7 and
  did not run its scripts.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| A semantic for world landmarks | The hand landmark model and the pose landmark model of MediaPipe. No pipeline output has a place for them. |
| A list in the sidecar of the tensors that the host does not read | None. The graph has the names. |

## Consequences

- skellytracker: the loader accepts a graph that has an output tensor outside `outputs`, as the text says.
- The parity gate reads only the tensors of `outputs`.

## Alternatives rejected

- A rule that each graph output is in `outputs`: it needs a `semantic` value with no decode.
