# 7KBV — SFT-742 gets a golden part: each writer of annotated videos runs it through the adapter

**Status:** absorbed into [`conformance.md#blender-outputs-annotated-videos-exports-and-logs-section-18`](../../conformance.md#blender-outputs-annotated-videos-exports-and-logs-section-18), 2026-12-23
(direct commit to `main`). Accepted 2026-12-23 (user, in the task on the checks of each file format).

## Decision

1. SFT-742 has a golden part. The adapter function `write_annotated_videos(folder, run_id)` writes the
   annotated videos of a copy of G1 and of G18, for run 0 and run 1. The test checks the files.
2. The golden part checks the names, the blocks, the quantization tables, the sidecar and the manifest
   (SFF-850, SFF-852, SFF-896, SFF-897). It does not check the drawing (SFF-851) or the reader result.
3. The writer does not draw on the last frame of each camera. So the test also sees a frame that the
   run did not process.
4. An adapter with no such function skips the test.

## Reason

- freemocap writes these files, and no shared test saw a change of their form.
- The full test needs a posthoc run. The golden part needs the writer only, and runs in some seconds.

## Consequences

- The case `no_block` of G18 is not an input. Its one camera file has a header and no frame, and
  FFmpeg does not open it.
- The other files that freemocap writes have no golden part of a writer: the processing info JSON, the
  Parquet, the calibration TOML and the exports. freemocap moves them to the format first.

## Alternatives rejected

- A test in freemocap only. It holds its own copy of each expected value.

## Open work

None.
