# Choices made for G2, G4, G5, G6, G11, G12, G18 and G19 that the spec does not give

**Accepted by the user on 2026-11-16 as conventions of the golden folders**
([ADR-2MQE](../decisions/entries/2MQE-tests-prerelease-serial-and-exports.md) item 7). An item is a
rule of the format only where the spec states it. A decision of the same day replaced items 2, 3
and 4 ([ADR-B6WH](../decisions/entries/B6WH-repair-equal-pair-cut-and-no-normal-end.md)). [ADR-E68K](../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 3
decided item 6, and [ADR-W5AK](../decisions/entries/W5AK-details-for-the-decisions-q83-to-q111.md)
items 1, 2, 3 and 10 confirmed items 2, 3 and 5.
[ADR-FB8P](../decisions/entries/FB8P-refused-pairs-rotation-member-invalid-files-audio-records-legacy-subfolders.md)
decided items 8, 9 and 10.
[ADR-7JJJ](../decisions/entries/7JJJ-audio-repair-refused-header-values-and-the-rules-of-w5ak.md)
item 2 replaced item 5 on 2026-11-17, and
[ADR-783H](../decisions/entries/783H-text-corrections-of-the-second-golden-review.md) item 9 gave the
audio `records` of G05 and G06. Each of these items gives its decision.
[ADR-64ER](../decisions/entries/64ER-unknown-major-form-audio-fit-rows-and-refused-pair-counts.md)
item 2 decided item 46 on 2026-11-17, and
[ADR-3GWN](../decisions/entries/3GWN-jitter-in-the-g5-audio-rows-after-the-cut.md) decided the
jitter of item 47. The user accepted the audio members `held_samples` and `complete_blocks` of
item 29 as a convention of the golden folders
([ADR-SM53](../decisions/entries/SM53-choices-for-the-decisions-of-round-7.md) item 3), and the
values of the jitter of item 47 (ADR-SM53 item 4), on 2026-11-17. The user accepted items 48 to
52 of section 11 (G18) on 2026-11-21 ([ADR-5B03](../decisions/entries/5B03-choices-for-the-format-changes-f1-to-f10.md) item 8), and item 53 (the case `no_block`) on 2026-11-21
([ADR-76NN](../decisions/entries/76NN-details-for-the-format-changes-f1-to-f10.md) item 13). The user accepted
items 54 to 58 (G19) at gate 2 on 2026-12-25. The user accepted item 59 at gate 2 of
[ADR-3YWS](../decisions/entries/3YWS-the-measured-rate-is-in-the-head-of-a-camera-file.md) on 2026-12-28. No other item is open.

This file is for the eight golden folders that `tools/goldgen/capture_cases.py` makes: G02, G04, G05,
G06, G11, G12, G18 and G19. Most choices apply to more than one folder, so the folders have one file.
The conventions of [G01_CHOICES.md](G01_CHOICES.md) apply and are not repeated here: the writer
string, the take keys, the frame size of 64 × 48 pixels, the JPEG quality, the fit `goldgen-truth`,
the JSON white space, the synthetic devices, `SHA256SUMS` and `<case>.truth.json`.
`tools/tests/test_g_capture.py` checks the files against the spec text.

G05 and G06 are **provisional**
([ADR-G21H](../decisions/entries/G21H-gate-2-tests-location-and-interfaces.md) item 6). They wait for
the desk tests DT-R1 and DT5.

## 1. Contradictions and points that the user decided

1. **`reason` of a `damaged` file.** SFF-746 and SFT-716 say that a row with a wrong CRC makes the
   file `damaged` with the reason `crc_mismatch`. Choice: the result of camera 2 of G05 has `state`
   `damaged` and `reason` `crc_mismatch`, as the spec says. `tools/tests/test_golden_files.py`
   accepts a reason for the states `invalid` and `damaged`.
2. **A repair makes each camera pair equal.** Decision
   ([ADR-B6WH](../decisions/entries/B6WH-repair-equal-pair-cut-and-no-normal-end.md) items 1 and
   4): the repair cuts a sidecar at its first bad row (a row that is not complete or that has a
   wrong CRC). It cuts the sidecar and the camera file back to the frames that have a complete row
   and a complete block. So after the repair, rows = blocks. In G06, camera 0 keeps 17 frames (22
   rows, 17 blocks), camera 1 keeps 15 (21 rows and a torn row, 15 blocks) and camera 2 keeps 9 (9
   good rows, 20 blocks). Before this decision, the generator cut each file on its own, and the
   pairs of G06 `repaired` had 22/17, 21/15 and 9/20 rows and blocks. That did not agree with
   SFF-759. The audio pair has its own rule (item 5). [ADR-W5AK](../decisions/entries/W5AK-details-for-the-decisions-q83-to-q111.md)
   item 2 confirms this: n is the smaller of "rows before the first bad row" and "complete blocks",
   and both files are cut to n. A reader refuses a repaired camera
   pair whose rows and blocks differ, as it refuses a finished pair (ADR-W5AK item 10). SFT-719 makes that vector at test time from a copy of G06 `repaired`.
3. **The repaired camera file of G06 has no normal end yet.** The rule changed
   ([ADR-GAZ1](../decisions/entries/GAZ1-a-repaired-camera-file-gets-its-index.md)): the repair now writes the normal
   end of SFF-917. The generator makes G06 again after the user reviews the text
   ([open-work.md](../decisions/open-work.md)). Until then, G06 shows the old rule. The old decision (ADR-B6WH item 3): the repair writes
   no Cues and does not write the SeekHead again, because these writes change bytes before the cut.
   The repaired camera file is the crashed file, cut after the block of its last kept row. Nothing
   is appended. When the cut is in a Cluster, the size of that Cluster still goes past the end of
   the file. SFF-797 is provisional (DT-R1). A reader reads a repaired camera file as it reads an
   unfinished one, and all its rows are usable frames
   ([ADR-W5AK](../decisions/entries/W5AK-details-for-the-decisions-q83-to-q111.md) items 1 and 3).
4. **The repaired audio file gets no `mfra` box.** Decision (ADR-B6WH item 3): the repaired audio
   file is the crashed file, cut after its last complete fragment. A reader accepts the file.
5. **A sidecar with more samples than its audio file.** The muxer holds the open fragment in memory,
   so the crashed audio file holds less audio than the 21 rows of its sidecar (100,800 samples).
   Decision ([ADR-7JJJ](../decisions/entries/7JJJ-audio-repair-refused-header-values-and-the-rules-of-w5ak.md)
   item 2, which replaces "SFF-795 keeps each row"): the repair cuts the audio sidecar to the blocks
   whose every sample is in a complete fragment of the cut file. The cut file holds one fragment of
   50 packets of 960 samples: 48,000 samples, minus the pre-skip of 312, gives 47,688 samples. So
   the repaired sidecar keeps 9 rows of 4,800 samples (43,200 samples, `samples=43200`), and the
   manifest summary has `duration_s` 0.9, from the `# end` line (SFF-728). Before the decision, the
   sidecar kept 21 rows and the summary had `duration_s` 2.1.
6. **The steps of a repair and `interrupted_repair`.** Decision
   ([ADR-E68K](../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 3,
   which replaces the order "one pair before the next"): a repair does each step for the
   whole take before it starts the next step. (1) It cuts every media file. (2) It cuts every
   sidecar. (3) It writes the fit lines and the `# end` line to every sidecar. (4) It writes the
   manifest. An interrupted repair leaves the manifest in the state `recording`. A repair that
   stops in step 3 can leave some sidecars `repaired` and the others `unfinished`
   ([ADR-158N](../decisions/entries/158N-details-for-the-decisions-of-round-3.md) item 12).
   `interrupted_repair` is a repair that stopped in step 3. In step 3, the repair writes the fit
   lines of each sidecar, then the `# repair` lines, then the `# end` lines (SFT-733,
   [ADR-158N](../decisions/entries/158N-details-for-the-decisions-of-round-3.md) item 3). It stopped in
   the write of the `# repair` line of camera 2. So each sidecar is `unfinished`, as Appendix A says.
   The bytes of the case did not change. `test_sft_733_check_on_golden` checks that each media file
   and each sidecar of the case has its cut. The trace of SFT-733 shows only that each media file
   is cut before the first write to a sidecar.
7. **SFT-768 and the `gap` warning of G12.** SFT-768 names camera 0 as the only camera of G12 with
   the warning `gap`. A frame that the encoder lost makes a jump of the source frame number, and so
   the flag `gap` on the same row (SFF-756). Choice: the `encode_skip` row of camera 3 is row 0,
   where `gap` is always 0. So SFT-768 stays true. Alternative: an `encode_skip` row in the middle,
   with the flags 5, and a change of SFT-768.

## 2. Choices for the reader results (all folders)

8. **`records` of an `invalid` item** (SFF-885). The spec gives null for `rows`, `torn_bytes` and
   `fit`, and says nothing for `records`. Choice: null ("a member that does not apply is null").
   Alternative: `[]`. Decision
   ([ADR-FB8P](../decisions/entries/FB8P-refused-pairs-rotation-member-invalid-files-audio-records-legacy-subfolders.md)
   item 3): an `invalid` item has no `records`.
9. **`warnings` of an `invalid` item** (SFF-891, Appendix A). Choice: `["prerelease"]`, because
   Appendix A says that each file of each case has the warning. It has no `gap`: it has no usable
   row. Alternative: `[]`. Decision (ADR-FB8P item 3): the item has `prerelease` when the reader
   can read its `format_version` and it has a pre-release tag
   ([ADR-P3HY](../decisions/entries/P3HY-one-semver-format-version-and-no-inner-versions.md)).
10. **An `invalid` pair and the take** (SFF-869). SFF-865 takes only a sidecar with no media file out
    of the count of camera files. Choice: a pair with an `invalid` sidecar counts, so each take of
    G11 is `complete`, with no `incomplete_take`. Alternative: `incomplete`. Decision (ADR-FB8P
    item 1): the pair counts for the take state, so the take stays `complete`.
11. **An `invalid` sidecar and the take checks** (SFF-729, SFF-871, SFF-872). Choice: a reader takes
    only `take_uuid`, `group_position`, `camera_key` and `camera_label` from a sidecar that it
    refuses. So G11 has no `summary_stale` (cases `rate_0_1`, `rate_2_20_plus_1`, `rotation_45`,
    `bad_label`) and no `take_fact_mismatch` (case `unknown_clock`: `clock` is a take key). The
    parts of the link checks that need that sidecar are not evaluated (SFF-872). `take_uuid`,
    `camera_key` and `rotation` are `ok` from their other parts. The user decided the same rule on
    2026-11-16: a refused sidecar causes no `summary_stale` and no `take_fact_mismatch`
    ([ADR-XR63](../decisions/entries/XR63-reader-rules-of-the-golden-review.md)).
12. **"Usable rows" for the file warnings** (SFF-887). Choice: the rows that SFF-746 lets the reader
    use, also a row whose block is not complete. In each folder here, the flagged rows have complete
    blocks, so the two readings give the same result.
13. **`player_ns` of a `damaged` file** (SFF-781). The file has no `# end` line, so it has no fit
    that the reader uses: `fit` false, `missing_fit` and the arrival time, as for `unfinished`.
14. **`torn_bytes` needs a walk** (SFF-791). "After its last complete block" counts blocks, not rows.
    Camera 2 of G05 has 20 complete blocks and 9 usable rows. Its media part is 0. A reader that
    finds blocks only from the CSV offsets gets another number.
15. **Take state of a crashed take** (SFF-869). Each crashed, damaged or repaired pair counts as a
    file. So each take of G05 and G06 is `complete` with `warnings` `[]`.

## 3. G02

16. Appendix A says "G1 with stereo audio". Choice: the same `take_uuid`, `<rec>`, cameras and audio
    rows as G1 (convention 19 of G01_CHOICES.md). Only four files differ from `G01/take`: the audio
    file, one line of the audio sidecar (`channels=2`), `device_channels` of the capture info JSON,
    and in the manifest the `sha256` of that JSON and `summary.audio.channels`. Alternative: a new
    `take_uuid`.
17. The spec gives no content for the two channels. Choice: the left channel is the audio of G1. The
    right channel is the same signal at half the level (peak 12,000). The bitrate setting is
    256 kbit/s (SFF-762). `take.truth.json` has the truth of G1 and `audio.peaks`.
18. The reader result holds no fact of the channels, so the two results of G02 have the bytes of the
    results of `G01/take`.

## 4. G04

19. Appendix A does not say if G4 has audio. Choice: no audio. `audio_count` is 0, and `audio` is
    null in the manifest, in its summary and in the capture info JSON. Alternative: the audio of G1.
20. Stored size. Choice: each camera stores 64 × 48 pixels, the orientation of the sensor (SFF-735).
    The upright picture of the cameras with 90 and 270 is 48 × 64 pixels. Alternative: one upright
    picture of 64 × 48 for each camera, and stored frames of 48 × 64.
21. Colours. The upright picture has a field of (60, 60, 60) and a corner of 16 × 16 pixels in each
    corner: top left (220, 30, 30), top right (30, 200, 30), bottom right (30, 30, 220), bottom left
    (220, 220, 30). A light square moves 1 pixel to the right in each frame. A stored frame is the
    upright picture after a turn of `display_rotation` degrees counter-clockwise. The test accepts a
    difference of 16 in each channel at the centre of a corner.
22. Six frames for each camera, `nominal_rate` 30/1, source frame numbers from 1000, 2000, 3000 and
    4000. Only camera 0 has `sample_ns`. `take_uuid` ends in `0004`, and `<rec>` is
    `g04_synthetic_take`.

## 5. G05

23. **The stand-in camera file (provisional).** The generator muxes 26 JPEG frames with PyAV into a
    seekable sink in memory, with the muxer options `fflags=+bitexact` and `flush_packets=1`. It
    copies the bytes of the sink before `close()`. The copy holds: the EBML header; a Segment with
    an unknown size (`01 FF FF FF FF FF FF FF`); a Void of 152 bytes in the place of the SeekHead;
    Info, with a Void in the place of its CRC-32 and a Void in the place of `Duration`; Tracks;
    Tags; and one Cluster for each 5 frames, each with a known size and a CRC-32 element. It holds
    no SeekHead, no Duration, no Cues and no frame of the Cluster that the muxer still holds in
    memory. Each Cluster and each block has the bytes and the offset that it has in the finished
    file. Each camera file of G05 is a prefix of that copy:
    - camera 0: the copy cut 100 bytes into the JPEG of block 17. 17 complete blocks, 107 bytes
      after block 16;
    - camera 1: the copy cut 100 bytes into the JPEG of block 15. 15 complete blocks, 123 bytes
      after block 14 (the start of a Cluster and part of a block);
    - camera 2: the first four Clusters. 20 complete blocks, no byte after block 19.

    A real writer must flush each block (SFF-787). How it does that with this muxer is not decided
    (DT5). So the real file can differ.
24. The scenario is a loss of power, about 2.1 s after the take start. Each live file is a prefix of
    the bytes that its writer gave to the operating system. Rows for frames 20 and 21 exist, and
    their blocks do not: the `byte_offset` of these rows is the place that the block gets in a
    longer file (SFF-757, provisional).
25. `nominal_rate` is 10/1, so that 2.1 s need only 22 frames. Two audio fragments of 1 s need that
    time.
26. Sidecars. Camera 0: 22 rows and a clean end. One source frame is lost before position 5, so
    that the repair of G06 gives `camera_gap`. Camera 1: 21 rows, then the first 37 bytes of row 21
    (the cut is in the CRC field). Camera 2: 22 complete rows. Row 9 has a wrong CRC: its CRC field
    is the correct CRC with the lowest bit changed. Audio: 21 rows of 4,800 samples and a clean end.
    No sidecar has a footer line.
27. Audio. The audio is the first 2.1 s of the audio of G1, with the jitter of item 47. The copy before `close()` holds `ftyp`,
    `moov` and two complete fragments. `audio_clean_kill` is that copy. `audio_torn_fragment` is
    that copy, cut in the middle of the `mdat` of the second fragment: its `moof` is complete. The
    two cases differ only in this file.
28. The old manifest is the manifest of the take start: `state` `recording`, `warnings` `[]`, and
    null in `duration_s`, `stored_px`, `gaps` and `filled` (SFF-724, SFF-728). The capture info JSON
    is present (SFF-801). `recording_manifest.json.tmp` holds the first half of the bytes of the old
    manifest: a write that the crash stopped. It is not valid JSON. Alternative: a complete new
    manifest. The take has no `.processing.lock` file. Besides the device pairs and the `.tmp` file,
    each case of G05 and G06 holds only the manifest and the capture info JSON, and no Parquet and
    no TOML ([ADR-E68K](../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md)
    item 6).
29. `take.truth.json` of each case holds, for each file, `complete_blocks` or `complete_fragments`,
    `sidecar_torn_bytes` and `media_torn_bytes`, and for audio the fit of the reader (`reader_fit`,
    SFF-784, for SFT-729). For audio, it also holds `held_samples` (SFF-785) and `complete_blocks`,
    the number of blocks whose every sample is in a complete fragment (SFF-792): 95,688 and 19 in
    `audio_clean_kill` (two fragments, 96,000 samples, minus the pre-skip of 312), 47,688 and 9 in
    `audio_torn_fragment`.
47. **The jitter of the audio rows after the cut.** Decision
    ([ADR-3GWN](../decisions/entries/3GWN-jitter-in-the-g5-audio-rows-after-the-cut.md)): the rows
    whose block is not in `records` get a jitter of `adc_ns`, so that a fit from only the rows in
    `records` gives other `fitted_ns` than the fit of item 46. Choice (ADR-SM53 item 4, accepted):
    −25,000 ns in row 19 and +40,000 ns in row 20. These rows are after the cut in both cases. The
    `period_fs` of `reader_fit` is 20833773125. A fit from only the rows in `records` has
    20833356458, and its `fitted_ns` are up to 36,001 ns early in `audio_clean_kill` and up to
    16,001 ns early in `audio_torn_fragment`. No byte of G06 changes: its audio sidecars keep only
    rows 0 to 8.

## 6. G06

30. G06 has the `take_uuid` and the `<rec>` of G05 (`g05_synthetic_take`). It is the same take.
31. The fit of the repair (SFF-795 says "computes the fit from the rows"). Choice: the line that made
    the rows, with `fitter=goldgen-truth`, one segment from row 0 to the last kept row. A real
    repair computes its fit from the rows.
32. `repair_writer` and the manifest `writer` are `skellyspecs-goldgen 1.0.0`. So `writer` of
    the manifest does not change in the repair, and the test sees a change only in `state`,
    `warnings` and `summary`.
33. The repair writes the manifest by SFF-786, through `recording_manifest.json.tmp`. So the case
    `repaired` has no `.tmp` file and no `stray_tmp`. `interrupted_repair` keeps the old manifest
    and the old `.tmp` file.
34. In `interrupted_repair`, the torn `# repair` line of camera 2 has 20 bytes. Cameras 0 and 1 have
    a complete `# repair` line. The audio sidecar has its 9 kept rows (item 5) and only the fit
    lines.
46. **The rows of the fit of the reader** (SFF-784). In G05,
    the reader computes its fit from the 21 rows that SFF-746 lets it use, also from the rows whose
    block is not in `records`. So `reader_fit` of G05 did not change. Alternative: the fit from the
    rows of `records` only. Decision of 2026-11-17
    ([ADR-64ER](../decisions/entries/64ER-unknown-major-form-audio-fit-rows-and-refused-pair-counts.md)
    item 2): the fit from the 21 rows.

## 7. G11

35. Each case changes the sidecar of camera 1. Camera 0 stays valid, so the rule "the camera with
    the lowest `group_position`" (SFF-871) never needs a refused file.
36. The three row vectors change row 1 and give the row a new, correct CRC. So the row has one
    fault. `leading_zero`: `source_frame_number` `0501`. `plus_sign`: `arrival_ns` `+70571479`.
    `row_integer_2_53`: `source_frame_number` `9007199254740992`.
37. The header vectors: `nominal_rate=0/1`; `nominal_rate=1048577/1`; `display_rotation=45`;
    `camera_label=nothex` (not hexadecimal, not the start of the key; the file names do not
    change); no `nominal_rate` line (`missing_key`); `clock=fake_clock`.
38. The folder has 2.3 MB, because each of the nine cases is a whole copy of `G01/take`.

## 8. G12

39. Twelve frames for each camera and four audio blocks of 4,800 samples of silence. `take_uuid`
    ends in `0012`.
40. Camera 0: segments for positions 0 to 5 (`t0_ns` 33483200, `period_ps` 33333400000) and 6 to 11
    (`t0_ns` 400000000, `period_ps` 33366700000). Source frame 1003 is lost, so row 3 has `gap`. In
    the second segment, d counts from the source frame number of position 6.
41. Camera 1: `period_ps` 33333333333. Camera 2: the footer is only the `# end` line. Audio:
    `period_fs` 20833333333.
42. Camera 3: "two rows with equal fitted times" has no cause in the spec. Choice: row 7 has the
    source frame number of row 6 and the flag `repeat` (8), so d is equal. Alternative: a second
    segment that starts at the last fitted time of the first. The JPEG of row 7 is not a copy of the
    JPEG of row 6.
45. **The Parquet of SFT-748** ([ADR-2MQE](../decisions/entries/2MQE-tests-prerelease-serial-and-exports.md)
    item 5). Choice: `G12/equal_fitted_times.parquet`, beside the case, so that the reader result of
    the take does not change. It holds one channel: `TIMESTAMPS` `capture` of camera 3, in the
    sensor group of that camera alone, with the 12 strict player times of SFF-782 in seconds
    (SFF-828). Its descriptor holds only `runs.0.sensor_groups`, because the vector needs only the
    times. Alternative: a full descriptor, or the Parquet in the take, which changes the result.

## 9. What the pinned tools cannot do exactly

43. PyAV 19.0.2 has no call that flushes the open Cluster. So a file before `close()` holds only
    whole Clusters, and the cuts of item 23 make the torn blocks.
44. The MP4 muxer gives a fragment to its output only when the fragment is complete (SFF-764). So a
    torn fragment is also made by a cut.

## 10. The requirement of each value

`links` are the same in each case, except `frames`: `take_uuid`, `camera_key`, `rotation` and
`files` are `ok`; `dimensions`, `hashes` and `calibration` are `not_checked` (no Parquet and no
TOML, SFF-872). Each take is `complete` (SFF-869), with `manifest` `present` (SFF-867), `warnings`
`[]` and one `folder_files` item (the capture info JSON, `["prerelease"]`, SFF-891).

- **G02 `take`**: each value as in `G01/take` (recording-files/golden/README.md).
- **G04 `take`**: four files `finished` with `fit` true (SFF-747) and 6 rows; `player_ns` is the
  fitted time (SFF-777, SFF-781); `frames` is `ok` for `full` (four finished files with 6 rows,
  SFF-872) and `not_checked` for `player` (SFF-892).
- **G05, both cases**: `folder_warnings` `["stray_tmp"]` (SFF-790). Cameras 0 and 1 and the audio
  are `unfinished`: no `# end` line (SFF-747). Camera 2 is `damaged` with `crc_mismatch`, and
  `rows` is 9: the read stops at row 9 (SFF-746). `rows` 22, 21 and 21 count the complete rows
  (SFF-746, SFF-885). `records` has 17, 15 and 9 frames: a row and a complete block (SFF-740).
  The audio `records` has 19 blocks in `audio_clean_kill` and 9 in `audio_torn_fragment`: the
  blocks whose every sample is in a complete fragment (SFF-792, item 29).
  `torn_bytes` (SFF-791): camera 0, 0 + 107; camera 1, 37 + 123 = 160; camera 2, 0 + 0 (the bad
  row and the rows after it are complete lines); audio, 0 in `audio_clean_kill` and 0 + 5,870 in
  `audio_torn_fragment` (SFF-792). `fit` false, `missing_fit` and `player_ns` = `arrival_ns` for
  each camera (SFF-781). Camera 0 has `gap` (SFF-887). For audio, `fit` false and `missing_fit`,
  and `fitted_ns` is from the fit of the reader: `t0_ns` 12344678, `period_fs` 20833773125
  (SFF-784, SFF-779, item 47). `frames` is `not_checked` in the two scopes: no file is `finished` (SFF-872).
- **G06 `repaired`**: each file `repaired`: a `# repair` line and a last `# end` line (SFF-795).
  `torn_bytes` 0 (SFF-791). `fit` true and `player_ns` from the fit lines (SFF-781, SFF-777).
  `rows` and `records` 17, 15, 9 and 9: each camera pair has equal rows and blocks (item 2), and
  the audio sidecar keeps only its whole blocks (item 5).
  Camera 0 has `gap`. No `folder_warnings` (item 33). `frames` is `not_checked`: a `repaired` file
  is not in the row-count part (SFF-872).
- **G06 `interrupted_repair`**: each file `unfinished`, `fit` false, `missing_fit`, also with fit
  lines (SFF-747, SFF-798). `rows` and `records` 17, 15, 9 and 9, from the cuts of items 2 and 5.
  `player_ns` = `arrival_ns`; audio `fitted_ns` from the fit of the reader of its 9 rows
  (SFF-784): `period_fs` 20833356458, not the value of G05 (item 47).
  `torn_bytes`: 20 for camera 2, the torn footer line (SFF-746); 0 for each other file, because
  each media file is cut. `folder_warnings` `["stray_tmp"]`. The repair stopped in step 3 of the
  decided order (item 6).
- **G11, each case**: camera 1 is `invalid`, with `rows`, `torn_bytes`, `fit` and `records` null
  (SFF-885, item 8) and `["prerelease"]` (item 9). The reason: `leading_zero`, `plus_sign` and
  `row_integer_2_53`, `bad_metadata` (SFF-701); `rate_0_1` and `rate_2_20_plus_1`, `bad_rate`
  (SFF-750); `rotation_45`, `bad_rotation` (SFF-751); `bad_label`, `bad_label` (SFF-753), with
  `camera_label` null (SFF-885); `missing_key`, `missing_metadata` (SFF-748); `unknown_clock`,
  `bad_metadata` (SFF-772). Camera 0 and the audio are as in G1. `frames` is `not_checked` in the
  two scopes: only one camera file is `finished` (SFF-872). So the two results of a case have the
  same bytes.
- **G12 `take`**: each file `finished`, 12 rows (audio 4). Camera 0: `fit` true, `["gap",
  "prerelease"]`, `player_ns` from two segments (SFF-777). Camera 1: `fit` true, times rounded down
  (SFF-777). Camera 2: `fit` false, `missing_fit`, `player_ns` = `arrival_ns` (SFF-781, SFF-885).
  Camera 3: `["encode_skip","prerelease"]` (SFF-887); records 6 and 7 have the same `player_ns`,
  because `records` hold p and not the strict time (SFF-782). Audio: `fitted_ns` by SFF-779.
  `frames` is `ok` for `full` and `not_checked` for `player`. In `equal_fitted_times.parquet`, the
  times of rows 6 and 7 differ by 1 ns (item 45).

## 11. G18

G18 shows the changes F-1, F-2 and F-4
([ADR-6AT7](../decisions/entries/6AT7-format-changes-f1-to-f10-missing-frames-and-short-files.md)).

48. **The case.** One case `take`: the cameras 0, 1 and 2 of `capture_cases.camera`, 12 frames each,
    the rate 30/1 and no audio. Camera 0 has the capture error at position 4. Camera 1 stops after
    position 6. The process of camera 2 hangs in the write of block 8, and it ends (the reason
    `hang`).
49. **The placeholder** (SFF-756). Pillow writes a black RGB image of 64 × 48 pixels at the JPEG
    quality of the frames. So it has the size, the 3 components and the factors 2x2, 1x1, 1x1 of the
    frames. Each `missing` row with a block holds the same bytes.
50. **The fit of camera 1.** Its fit line holds each position (SFF-776), also the rows with no time.
    Those rows have no player time (SFF-781), so their `player_ns` is null.
51. **The short file of camera 2.** The camera file is a stand-in, as in item 23: the muxer output
    before `close()`, cut after block 7. The process left 37 bytes of block 8, so the `# repair` line
    has `media_cut_bytes=37`. The sidecar had no torn row, so `cut_bytes=0`. The sidecar has no fit
    line: it shows the completion of a program with no fitter (SFF-894). The fit lines of cameras 0
    and 1 come from the generator, as in each golden folder. The pair is provisional, as G05 (DT-R1
    and DT5).
52. **The manifest warnings** (SFF-727). They are in order of `group_position`, and `camera_dead`
    comes before `camera_file_short` for one camera. The reasons are `stopped` and `hang`.
53. **The case `no_block`** ([ADR-76NN](../decisions/entries/76NN-details-for-the-format-changes-f1-to-f10.md) item 13). Two cameras with 6 frames each, and another
    `take_uuid`. Row 0 of camera 0 is a `missing` row with its times and a placeholder (F-10 with no
    earlier real frame). The process of camera 1 hangs before its first block reaches the file: the
    camera file is the muxer output before `close()`, cut before the first Cluster, and the process
    left 37 bytes of that Cluster. Each row of camera 1 is `missing`, with no block and no times. The
    stand-in muxes frames, because with six equal placeholders the muxer gave no Cluster before
    `close()`. `stored_px` of camera 1 is the mode size, 64x48 (SFF-728).

- **G18 `take`**: cameras 0 and 1 `finished`, `fit` true; camera 2 `repaired`, `fit` false,
  `missing_fit` (SFF-747, SFF-795). `rows` 12 for each camera: the `missing` rows count (SFF-885).
  The `records` of a row with no `arrival_ns` have null times (SFF-781, SFF-885). `torn_bytes` 0.
  `frames` is `ok` for `full` (two finished files with 12 rows) and `not_checked` for `player`.
- **G18 `no_block`**: camera 0 `finished`, `fit` true, 6 rows; camera 1 `repaired`, `fit` false,
  `missing_fit`, 6 rows, each `records` item with null times. `frames` is `not_checked` in the two
  scopes: only one camera file is `finished` (SFF-872).

## 12. G19

G19 shows H.264 camera files
([ADR-J3Y3](../decisions/entries/J3Y3-h264-camera-files-one-rule-for-two-forms.md) item 15).

54. **The case.** One case `take`: the cameras 0, 1 and 2 of `capture_cases.camera`, 40 frames each, the
    rate 30/1 and no audio. Each `missing` row keeps its times, as a frame with a capture error does. So
    the manifest has no warning.
55. **The mark of a frame.** 8 vertical bars of 8 pixels. Bar k is bright (luma 200) when bit k of the
    position is 1, else grey (luma 60). The chroma is grey. Position 0 is grey and not black.
56. **Camera 0.** x264 in PyAV encodes each frame as a key frame with its own parameter sets, at crf 18.
    The generator removes the text of x264 (the SEI unit), because a camera sends none. The stream
    signals no colour range, and `Range` is 2. The placeholder is the black picture that needs no
    encoder: 56 bytes for a frame of 64 x 48 pixels.
57. **Camera 1.** x264 encodes the pictures at crf 23 with `keyint=15`, `bframes=0` and `scenecut=0`, so
    the key frames are rows 0, 15 and 30. The stream signals the full range and the matrix 5. The
    first block keeps the SEI unit of x264. The value of `encoder` names the build of x264 that this unit
    gives. The placeholder of row 20 is a black picture that x264 made. It is not a key frame.
58. **Camera 2.** Pillow writes the same marks as JPEG frames.

- **G19 `take`**: each camera `finished`, `fit` true, 40 rows, no warning but `prerelease`. `frames` is
  `ok` for `full` and `not_checked` for `player`.

## 13. The measured rate, in each folder

59. **The head of a camera file.** Each camera file with a normal end has the two values of SFF-918, also in
    the folders that this file does not cover. The generator computes them from the player times of its input,
    and writes them into the bytes of the nominal values. A camera whose fit has the nominal period keeps the
    nominal values. These files also have them: each file of G05 (no normal end), camera 2 of G18 `take` and
    camera 1 of G18 `no_block` (SFF-894). Only the camera files and `SHA256SUMS` changed. The files of G06 have
    the nominal values until the repair gives them the normal end of SFF-917.

## 14. The version 2.0.0-alpha.2, in each folder

60. **The version field.** Each file with a `format_version` has `2.0.0-alpha.2`, except the cases of G10 and
    G11 that need another version ([ADR-3T7M](../decisions/entries/3T7M-a-published-change-of-the-draft-gets-a-new-number.md)).
    The hashes and sizes that depend on these bytes changed with them. No media file changed.
