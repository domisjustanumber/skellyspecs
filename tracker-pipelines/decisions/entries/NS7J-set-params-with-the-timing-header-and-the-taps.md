# NS7J — `set_params` writes a new timing header, and a run refuses it upstream of a replay tap

**Status:** absorbed into [`timing.md#behaviour`](../../timing.md#behaviour), [`taps.md#behaviour`](../../taps.md#behaviour), [`running.md#behaviour`](../../running.md#behaviour), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user: the owner approved the change of the review of 2026-12-23).

## Decision

1. After a `set_params` call that the run accepts, the run writes a new timing header line before the
   next event.
2. A run with a `replay` tap refuses a `set_params` call for the node of the replayed port and for
   each node upstream of it, also through `@prev` inputs (`V-pipeline.running-10`).
3. The `upstream_sha256` and the `pipeline_sha256` of the `tap.json` of a `record` tap are those of the
   config at the close of the tap.

## Reason

- A header applies to the events after it, and it holds `pipeline_sha256`. After `set_params`, the old header gave the
  hash of another config.
- The data of a replay tap comes from the params of the record. A changed param upstream of it has no
  effect on that data, so the run would not agree with its config.
- `set_params` can change a param before the first frame. A `tap.json` with the hashes of the start then
  describes a config that made no value of the tap.

## Consequences

- No file format changes. skellytracker already does this.

## Alternatives rejected

- **A run with a `record` tap refuses each `set_params` call.** A host sets params before the first
  frame, and the record then holds only the changed params.
