# The interface of the test adapter

This page gives what the tests of this folder call and read. An implementation writes its test adapter from it.
[conformance.md, "The test adapter"](../../conformance.md#the-test-adapter) is normative. It gives the names, the two
environment variables, and the rule for a part that an adapter does not have. Each argument, each
shape and each trace event on this page is a choice of the tests, not a decision of the user, unless an entry is
cited. To find the tests that use a name, search this folder for it.

## 1. Names that the tests call

The fixtures `reader` and `writer` give the Python adapter. The child process of SFT-730 also imports it, with the
`sys.path` of the test process, so `TakeWriter` must be an attribute of the module.

| Name | Signature and shape |
|---|---|
| `read_folder` | `read_folder(path, records=False, scope="full")`. `path` is a `pathlib.Path`. The tests pass `records` and `scope` as keywords. The tests never read the return value. They give it to `canonical_json`. |
| `canonical_json` | `canonical_json(result) -> bytes`: the RFC 8785 bytes, with no line end. The tests parse these bytes with `json.loads`, and compare them with the bytes of `<case>.<scope>.json`. |
| `js_reader` (fixture) | `js_reader(folder, records=False) -> bytes`: the standard output of `node <JavaScript adapter>/bin/read-folder.mjs <folder> [--records]`. The test needs exit code 0. The output must be the `player` result. |
| `TakeWriter` | `TakeWriter(folder, rec, cameras, audio, *, writer, trace=None, mode="capture")`. See section 2 for the arguments. The constructor returns after it writes the manifest (`state` `recording`) and the capture info JSON. |
| `TakeWriter.take_start_host_ns` | An `int`: the take start on the host clock, in ns. The tests read it after the constructor returns. |
| `TakeWriter.write_frame` | `write_frame(index, data, host_ns, *, source_frame_number, sample_ns=None, sample_kind=None)`. `index` is the `group_position` of the camera. `data` is a `bytes` object: a JPEG, or a raw frame when the camera config has the `capture_format` `YUYV` or `NV12`. `host_ns` is an absolute host time (the take start plus the row time). `sample_ns` is absolute too, or `None`. `sample_kind` is the kind of `sample_ns` (SFF-907): `"camera"`, `"driver"`, or `None` for an unknown kind. Only SFT-780 gives it. `source_frame_number` is an `int` or `None`. `data` is `None` for a frame with a capture error: the writer writes a `missing` row with the times that it gets and a placeholder (SFF-756). |
| `TakeWriter.camera_stopped` | `camera_stopped(index, reason)`: the camera of `group_position` `index` stopped during the take. The test writes no frame of it after the call. At `close`, the writer writes a `missing` row with no times and a placeholder for each later multi-camera frame, to the largest number of rows of the take, and adds the warning `camera_dead` with the `detail` `last_frame=<p> reason=<reason>` (SFF-727, SFF-756). ([ADR-5B03](../../decisions/entries/5B03-choices-for-the-format-changes-f1-to-f10.md) item 8). |
| `TakeWriter.write_audio` | `write_audio(pcm, host_ns, *, adc_ns=None, dropped_before=0, overflow=False)`. `pcm` is interleaved 16-bit little-endian PCM at 48 kHz, with `min(device_channels, 2)` channels. `dropped_before` is the number of samples that the device dropped before this block. |
| `TakeWriter.add_warning` | `add_warning(code, *, camera_key, detail)`. The manifest gets `{"code", "source": "skellycam", "camera_key", "detail"}`. |
| `TakeWriter.close` | `close()`. It sets `state` `finished`, writes the summary and the `# end` lines, and adds the warning `camera_gap` for a camera with a gap. |
| `repair_take` | `repair_take(folder, *, writer, trace=None)`. `writer` is the writer string of the program that repairs. The tests do not read the return value. |
| `release_check` | `release_check() -> dict`. The test reads the key `"opus_encoder"`. Its value must be `"libopus"`. |
| `camera_details` | `camera_details(folder, name) -> dict`. `name` is the `name` of a `files` item. The keys that the tests read: `format_version` (text), `writer` (text), `display_rotation` (int), `nominal_rate` (a pair of ints, `[num, den]`) and `strict_ns` (a list with one int for each usable frame that has a player time: the strict player times of SFF-782). |
| `frame_spans` | `frame_spans(folder, name, method=<default>) -> list` of `(offset, size)` pairs, one for each usable frame, in position order. The tests give `method` `"walk"` or `"csv"` in SFT-714 and no `method` in SFT-713. |
| `read_frame` | `read_frame(folder, name, position) -> bytes`: the bytes of the block payload. The reader does not decode them. |
| `position_at` | `position_at(folder, name, t_ns) -> int or None`: the position of the frame shown at the take time `t_ns` (SFF-783). It is never a `missing` row. `None` when no frame is shown: before the player time of position 0, or before the first row that is not `missing`. |
| `camera_lost_at` | `camera_lost_at(folder, name) -> int or None`: N of "camera lost at frame N" (SFF-895), from the warning `camera_dead` of the manifest for the camera of the file. `None` when the camera has no such warning, or when its `detail` does not parse. ([ADR-5B03](../../decisions/entries/5B03-choices-for-the-format-changes-f1-to-f10.md) item 8). |
| `short_file_counts` | `short_file_counts(folder, name) -> [b, r] or None`: b and r of the warning `camera_file_short` of the manifest for the camera of the file (SFF-895). `None` when the camera has no such warning, or when its `detail` does not parse. ([ADR-76NN](../../decisions/entries/76NN-details-for-the-format-changes-f1-to-f10.md) item 13). |
| `audio_details` | `audio_details(folder, name) -> dict`. The keys that the tests read: `format_version`, `writer`, `pre_skip` (int), `fit_segments` (a list of dicts, each with `n0`, `t0_ns` and `period_fs`; an empty list when the reader computes no fit) and `usable_samples` (int, SFF-785). |
| `sample_time_ns` | `sample_time_ns(folder, name, sample, microphone=False) -> int or None`: the take time of an audio sample. `None` when the reader has no fit, and when `sample` is at or after `usable_samples`. With `microphone=True`, the value is the fitted time minus `audio_latency_ns`. |
| `run_details` | `run_details(folder) -> list[dict]`: one item for each run of the Parquet of the take, in order of `run_id`. Each item has `run_id` (int), `geometry` and `rows`. `geometry` is `"stored"` when the reader uses `camera_geometry` of the run, `"calibration"` when it uses the TOML, and `None` when the run has no camera geometry. `rows` is a list with one tuple for each Parquet row, in file order: `(timestamp_s, sensor_group, frame_number, source, reference_frame, channel, name, component, value, units)`. `value` is the Python float of the column that the `dtype` of the channel names, or `None`. `frame_number` is a Python int for an int32 file and for an int64 file. Two results compare with `==`. |
| `write_annotated_videos` | `write_annotated_videos(folder, run_id)`. `folder` is a take folder with a manifest. `run_id` is an `int`. The tests do not read the return value. |

### Members of the reader result that the tests read

The members are those of SFF-885. The tests read them from the parsed canonical JSON.

- Result: `takes`, `folder_state`, `folder_warnings`, `other_files` (`name`, `state`, `reason`) and
  `legacy`.
- Take: `take_uuid`, `recording_name`, `state`, `manifest`, `warnings`, `files`, `folder_files` and `links`.
- Item of `files`: `name`, `kind`, `state`, `reason`, `camera_key`, `camera_label`, `rows`,
  `torn_bytes`, `fit`, `warnings` and `records`.
- Item of `records`: the tests read index 0 (the position), 2 (`arrival_ns`) and 4 (`player_ns`) for a
  camera. They read index 0, 1 and 4 (`block`, `first_sample` and `fitted_ns`) for audio.

## 2. Arguments of `TakeWriter`

| Argument | Shape that the tests give |
|---|---|
| `folder` | A `pathlib.Path` that does not exist yet, or that holds one earlier take (SFT-705). |
| `rec` | The text `"synthetic_take"`, or `"take_a"` and `"take_b"`. |
| `cameras` | A list of dicts. A dict has `camera_key` (a text or `None`), `key_origin` (`"computed"`, `"confirmed_by_user"`, `"assigned"` or `None`), `user_name`, `device` (`model`, `os_name`, `vendor_id`, `product_id`, `serial`, `port_path`, `os_device_id`, `backend`, `os_index`), `requested` (`width`, `height`, `framerate`, `capture_format`, `exposure_mode`), `controls` (a dict of `{name: {"value", "auto"}}`), `exposure_step`, `nominal_rate` (text such as `"30/1"`) and `display_rotation` (int). The position of a dict in the list is its `group_position`. When `camera_key` is `None`, the writer computes the key from `device` (SFF-752). |
| `audio` | `None`, or a dict with `device_name`, `host_api` and `device_channels`. |
| `writer` | A keyword. The writer string, for example `"skellycam 2.0.0"`. |
| `trace` | A keyword. A callable `trace(event, path)`. See section 3. |
| `mode` | A keyword. `"conversion"` makes a converter run (SFT-705, SFT-717). The default is a capture. |

The writer refuses with a `ValueError`. The constructor raises it for a nominal rate of `1001/1`
(SFT-711), for `capture_format` `H264` (SFT-712) and for a folder that holds a file of another take
(SFT-705). In the last case the test also asserts that no file changes, so the refusal comes before
the first write.

The camera in SFT-717 (`encoder_failure`) sends a raw `YUYV` frame. An empty `bytes` object at one
position makes the JPEG encoder fail. The writer stores no frame for it. The next stored row has the
flag `encode_skip`.

## 3. The trace

`trace(event, path)` is called for the file system actions that the tests check. `event` and `path`
are text. `path` is relative to the take folder, with `/`. The tests use these events.

| Event | Path | Meaning |
|---|---|---|
| `lock` and `unlock` | `.processing.lock` | The writer takes and releases the lock. The events come in pairs. |
| `read` | `recording_manifest.json` or `<rec>_info.json` | The writer reads a whole file to change it. It must call this event after `lock` and before `unlock`. A writer that never reads a whole file calls no `read`. |
| `replace` | `recording_manifest.json` or `<rec>_info.json` | A whole file is replaced in one rename. A writer calls it for each whole-file write. A `replace` of a path that is not in the list of the test fails the test. In SFT-735, a take has two `replace` events of `<rec>_info.json`. |
| `write` and `flush` | `synchronized_videos/<rec>.audio.m4a` | A write to the audio file, and the flush after it. Each `write` must have a `flush` as the next audio event. |
| `fsync` | a live file | The writer forces a live file to disk. At least one such event must exist. |
| any event | `synchronized_videos/...` | `repair_take` calls the trace for its writes to media files and sidecars. At least one such event must exist for a media file and for a sidecar. All of them come before the `replace` of the manifest. Each event of a media file, other than `read` and `fsync`, comes before each such event of a sidecar: the repair cuts every media file before it changes a sidecar ([ADR-E68K](../../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 3). A `replace` of a media path or a sidecar is allowed, and the lock check ignores it. |

A write of a whole file with any other event (for example `write` of the manifest path) fails
`check_whole_writes_hold_lock`.

## 4. Other assumptions about the adapter

- The names in `files` items are paths of the media file, for example `synchronized_videos/<name>.mkv`.
  The detail functions take the same text as `name`.
- The row of an audio sidecar is one row for each call of `write_audio` (SFT-722 reads the row index of
  the block with the overflow). The writer does not merge or split the blocks.
- The sidecar `sample_ns` of a frame is `sample_ns - take_start_host_ns`. An absent `sample_ns` gives an
  empty field.
- `record_take` of `checks_capture.py` is the writer run that most tests use. It writes 12 frames for
  each camera, with one lost source frame in camera 1 before position 5, and 25 audio blocks of 4,800
  samples. It calls an `after` function after each call (SFT-730).
- SFT-730 starts a child process with the interpreter of the test. The child imports the adapter
  and `checks_capture` and prints one line after the take starts and after each write call. Then it blocks
  on one byte of standard input. The test sends one byte for each step before its kill point, and then
  kills the child, so each of the 50 kill points is exact. After each kill, the test calls `repair_take`
  on the killed folder (the next writer). A repair of a take with no frame must work.
- SFT-730 `lock_form` takes the lock of SFF-789 on `.processing.lock` in the test process, then
  calls `close` in a thread. The writer can wait for the lock or raise. The test accepts both, and
  checks only that the manifest does not change while the test holds the lock.
- SFT-782 calls `repair_take` on the folder of a take that a `TakeWriter` of the test process
  records. It also makes a `TakeWriter` for a folder that holds only `.recording.lock`, while the test
  holds the exclusive lock of that file. Each call must raise an `OSError` (a `TimeoutError` is one) or
  a `ValueError`. The writer can wait before it raises.
- SFT-717 accepts a `computed` key that is the hash of any of the forms 1, 2 and 3 of SFF-752 that
  the `device` values of the capture info JSON can build. The file records no reason when a writer
  does not use a serial
  ([ADR-E68K](../../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 4).
- SFT-719 makes two inputs at test time: a copy of G1 (a finished pair) and a copy of G6 `repaired`
  (a repaired pair). In each, the sidecar of camera 0 gets one row more than its camera file has
  blocks. Each pair is `invalid` with `bad_metadata`
  ([ADR-W5AK](../../decisions/entries/W5AK-details-for-the-decisions-q83-to-q111.md) item 10).
- SFT-733 checks on G6 `interrupted_repair` that each media file has the bytes of G6 `repaired` and
  that each sidecar has the rows of G6 `repaired`: the repair stopped after the cuts
  ([ADR-E68K](../../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 3).
- SFT-733, the repair that stopped in the `# end` pass: a copy of G6 `repaired` with the manifest
  of `interrupted_repair`, and with no `# end` line in the last sidecar in the order of the file
  names (camera `e40ba1`)
  ([ADR-158N](../../decisions/entries/158N-details-for-the-decisions-of-round-3.md) item 12).
- In the reader result, the `camera_key` 0 is the text `"0"`. In the capture info JSON, the key of its camera config
  is `0:<camera_label>`. The manifest, the TOML and the Parquet descriptor hold `"0"` (SFT-763).
- The Opus encoder, PyAV and Pillow come from the `conformance` dependency group. A test that needs
  PyAV or Pillow is skipped when it is missing.

## 5. Inputs that a test makes

"G3 with X" is a copy of G3 that the test changes. These are the choices in the copies:

- A changed JSON file is written with an indent of 2 spaces and one LF (the convention of the golden
  folders). A changed TOML is written by `checks_info.toml_text`.
- When a test changes the Parquet, it also writes the new `parquet_sha256` in the processing info
  JSON. When it changes the TOML, it also writes the new `sha256` in the manifest. So only the
  vector of the test differs from G3.
- SFT-747 and SFT-770 write the changed Parquet with pyarrow as one row group for each write call
  of pyarrow, not one row group for each channel. This breaks only a writer rule (SFF-823).
- SFT-754: "moved 10 mm" adds 10 to `translation[0]` of the camera with `index` 0. The rigid change
  is a rotation by the Rodrigues vector (0.1, −0.2, 0.3) and a shift of (100, −50, 25) mm. The
  `calibration_uuid` does not change.
- SFT-757: the cut record is `SKRJ`, a `length` of 2^20, the type 2 and 10 zero bytes, put before
  the last good record. The torn tail is the last good record without its last 5 bytes. The test
  copies have no end record.
- SFT-761 and SFT-762: the extra sidecar is a copy of the sidecar of camera 1 with `camera_key`
  `abcdef0123456789`, `camera_label` `abcdef` and `group_position` 2. The other take has the
  `take_uuid` `0000000000004000800000000000ffff`. The clock vector writes `linux_monotonic`.
- SFT-736: the `key_origin` vectors change the first camera config of the capture info JSON of G3:
  `"remembered"`, and null with a `camera_key` that is not 0. Each is `invalid` with `bad_schema`
  ([ADR-W5AK](../../decisions/entries/W5AK-details-for-the-decisions-q83-to-q111.md) item 7). The
  vector `provisional` changes the first camera config of a copy of G1. The capture info JSON stays
  `present`
  ([ADR-6AT7](../../decisions/entries/6AT7-format-changes-f1-to-f10-missing-frames-and-short-files.md) item 6).
- SFT-761: the two sidecars whose `take_uuid` the reader cannot read are copies of the third
  sidecar of the case `sidecar_of_another_take`: one with no `take_uuid` line (`missing_metadata`),
  and one with `# take_uuid=nothex` (`bad_metadata`). Each reason is from SFF-748. Each sidecar is
  `invalid` in `other_files`, with `orphan_file`
  ([ADR-E68K](../../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 5).
- SFT-769: the folders with one file alone hold the TOML of G3, the Parquet of G3 or the journal of
  G13. Each is `unreadable` in the scopes `full` and `player` and for the JS reader. In the scope
  `player`, the item is `not_in_format`, with no `orphan_file`
  ([ADR-W5AK](../../decisions/entries/W5AK-details-for-the-decisions-q83-to-q111.md) item 8). The test does not assert the item of the scope `full`.
- SFT-765: the four folders are copies of the case `v1a` of G15 with the folder name `old_session`.
  Each TOML that the test adds holds only `[cam_0]` with a zero `rotation`.
- SFT-767: the test adds its files to a copy of G16 with the role `export` and `sha256` null. It
  also adds `canary.pkl` and an NPZ member whose load creates a canary file, because the pickle of
  G16 is harmless (G16_CHOICES.md item 3). The test never loads them.
- SFT-768: the empty annotated video is `annotated_videos/<rec>.<label of camera 0>.annotated.mkv`,
  with the role `annotated_video`, the owner `freemocap` and the SHA-256 of zero bytes.
- SFT-770: the test changes the first model that has a joint. The copies are: `detector_type`
  deleted; `scale_reference_name` = 5; `skeleton.x_unknown` = 1; `child` of the first joint =
  `no_such_segment`; `handedness` of the first segment frame as `1.0` and the first `position`
  value of the first landmark as `0`; `anchor_segment_name` deleted and `observation_frame` of the
  first segment null
  ([ADR-H2HQ](../../decisions/entries/H2HQ-descriptor-members-deferred-points-and-old-audio.md) item 2).

Checks that are not in a Pass text but that the tests add, each on committed files and with no
implementation:

- `test_sft_768_committed_results` applies the form rules of SFT-768 to each committed
  `<case>.full.json` and `<case>.player.json`.
- `test_sft_769_committed_results` applies the `player` rules of SFT-769 to each committed pair.
- SFT-770 checks its own copies with the structure check of `checks_descriptor.py`, so that a copy has
  the fault that the test wants. It uses the reader mode of the check: a member whose row gives a
  default can be absent, and a member that a writer omits can be null. SFT-746 uses the writer
  mode, in which each member whose row gives a default must be present.

## 6. Pass sentences with no assertion, or with a weaker assertion

| Test | Sentence | Reason |
|---|---|---|
| SFT-736 | "each config is linked to the camera of its key" | The reader result holds no value of a camera config. The test asserts that the check `camera_key` is `ok` and that the result is the committed result of G3. |
| SFT-737 (golden part) | "after each write"; "The file is rewritten after the export" | G3 holds one state of the files and no export. The test checks the hash and the members of that state. |
| SFT-738 (golden part) | The triangulated point (X, Y, Z) → (−Y, X, Z) | It needs a triangulation of freemocap. The tolerance of "`world_orientation` is the transpose" is 1e-9 in each value: the test chose it. |
| SFT-739 (golden part) | The alignment; the kills | They need a run of freemocap. |
| SFT-740 | "The camera tables are linked by `camera_key`, in order of `index`" | The result does not show the order. The test puts the camera tables of G14 in the other order in the file and asserts that `camera_key` and `calibration` are `ok` and that the take has no `calibration_mismatch`. |
| SFT-740 | "ignores the second TOML" | The test asserts that `links` and `folder_files` are those of the committed result. It does not assert the place of the second TOML in the result (see section 3). |
| SFT-746 | "the codec is ZSTD at level 3" | A Parquet file does not hold the level. The test asserts the codec only. |
| SFT-746 | "the writer rules of each model and of its nested types" | The check does not have the rules of `SuperquadricContours` that need the compiled volume: "the x distance between the eyes fits in the volume", and the two rules of `nose`. The part does not give their formulas. |
| SFT-747 | "read every value bit-exactly" | The reference is the member `parquet` of `recording-files/golden/G03/take.truth.json`: the SHA-256 of the values that the generator gave to the Parquet writer ([recording-files/golden/README.md](../../golden/README.md)). The test computes the digest from the values of each reader, pyarrow too, with its own code (`checks_parquet.values_sha256`), and compares the number of rows. |
| SFT-751 (golden part) | The posthoc run, the repair, the manifest with `state` `recording` | They need a run of freemocap. |
| SFT-752 | "no counts" | The test asserts that the take has only the members of SFF-885 and that the result holds no text of the note. The comparison with the committed result is in SFT-768. |
| SFT-753 | "No other file holds them" | No rule tells how to find ChArUco corners in an unknown file. No assertion. |
| SFT-756 (golden part) | "Each result kind of SFF-842 that the session made is in the journal"; "Missing values are NaN"; `data_records` "the number of data records that the writer wrote" | A golden file does not show what a session made or what the writer wrote. The test asserts that no value is infinite, and that an end record, when G13 has one, has the two members. |
| SFT-757 | "the reader skips the record with a wrong CRC, finds the next record after the zero hole and stops at the torn tail" | The test asserts the three counts: they equal the committed result and the scan of SFF-843 in `checks_journal.scan_journal`. |
| SFT-757 | The state of the copy with the cut record and of the copy that ends with 2 bytes of `magic` | The Pass text gives only a count for these two copies. The test asserts the counts. |
| SFT-758 (golden part) | "The count and the digest of the check equal the values that the test computes from the G13 journal" | No committed file holds the two values. The test computes them from the journal and from the rows of the realtime run of the Parquet, and asserts that they are equal. |
| SFT-762 | "the values of `group_position` 0 are used" | The result holds no `clock`. The test asserts only `take_fact_mismatch`. |
| SFT-762 | "each take is reported" (G9) | The test asserts that `takes` has one item for each `take_uuid` of the timing sidecars of the case. |
| SFT-764 | The folder with no era signal and the folder with two chains: the exact range | The test compares `legacy` with the committed result and asserts `ambiguous` true. |
| SFT-766 | The privacy list of G7 and of "G1 with its camera pairs deleted" | The list is a writer rule. The test checks the manifest of G3. For the two other inputs it checks only the reader member. |
| SFT-768 | "The states follow the order of SFF-886" | One result cannot show an order of two states. The test asserts that each state and each code is in its list. The comparison with the committed results checks the order. |
| SFT-769 | "The checks `take_uuid`, `camera_key`, `rotation` and `files` have only the parts that need no TOML, Parquet or journal" | The result does not show the parts. The comparison with the committed `player` result checks them. The test leaves `links` out of the comparison of the two scopes. |
| SFT-741, SFT-742 | "A `<rec>.blend1` is not in the reader result"; "A `.partial.mkv` or `.partial.csv` file is not in the reader result" | No golden folder holds such a file, so no test of this repository runs these two reader sentences (SFF-849, SFF-852). |

## 7. Points that the text does not decide

- **SFT-751, the stages of a realtime run.** SFF-834 gives `coverage` "for one sensor group and
  stage". It does not say which stages of a realtime run have a stage provenance. `fold_faults`
  checks each stage that the run has. For the stage `timing`, it counts the records of each channel
  of the group and takes the lowest latency of each frame ([ADR-1P4N](../../decisions/entries/1P4N-timing-coverage-of-a-realtime-run-and-latency-at-the-fold.md)).
  m comes from the sidecar times in the committed reader result, not from the rows of the run. When a camera file of the
  committed result has the state `repaired`, the files do not hold m at the time of the fold. Then
  `fold_faults` does not compare `latency_ms`. The run of freemocap in SFT-751 checks that a repair
  does not change it.
- **SFT-761, the sidecar "of the take with no media file".** The text does not say if the sidecar
  is a third sidecar or the sidecar of a deleted camera file. The test adds a third sidecar,
  because the Pass text says "It gives no `extra_files`".
- **SFT-763, "G3 with one `camera_key` 0".** No golden case has this vector. The test changes six
  files of a copy of G3 (section 4). The form of key 0 in the manifest, the TOML and the
  descriptor is a choice: the spec gives it only for the sidecar (`0`) and the capture info JSON
  (`0:<camera_label>`).
- **SFT-757, `torn_bytes` with no torn tail.** By SFF-843, a file whose last good record ends by
  chance with the byte `S` has `torn_bytes` 1. `scan_journal` follows the text.
- **SFT-744, SFT-752 and the other tests with no "Python and JS".** These tests run only the
  Python reader with the scope `full`, as "How to read a test" says. A rule such as SFF-860 also
  applies to the scope `player`, but only SFT-768 and SFT-769 run that scope.
