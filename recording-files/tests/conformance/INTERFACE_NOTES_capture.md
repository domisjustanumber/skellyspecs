# Interface notes: the capture tests (SFT-700 to SFT-734, SFT-771 to SFT-773, SFT-780 to SFT-790)

These notes belong to the test files `test_s02_03_conventions.py`, `test_s04_05_folder_manifest.py`,
`test_s06_camera.py`, `test_s07_10_sidecars_audio.py`, `test_s11_timing.py`,
`test_s12_crash_repair.py`, `test_s08_12_missing_frames.py`, `test_s08_sample_kind.py` and `test_s06_h264.py`, and to `checks_capture.py`,
`checks_h264.py` and `conftest.py`. They record what the tests
assume of the test adapter of an implementation: the Python adapter and the JavaScript adapter. `INTERFACE_NOTES_folder.md` holds
the same for SFT-735 to SFT-770.
The status of each choice is: proposed. The user did not review this file. The exception is the
configuration of the seam in section 1, which the user accepted ([ADR-K4Y1](../../decisions/entries/K4Y1-test-adapter-seam-choices.md)).

[ADR-G21H](../../decisions/entries/G21H-gate-2-tests-location-and-interfaces.md) fixes only the
names and the main arguments of the interface. [ADR-YBT1](../../../decisions/entries/YBT1-spec-only-test-adapter-and-labels.md) keeps them as the interface that a test adapter
exposes, not as a product API. The column "Fixed by G21H" shows which part of each row they fix.
Each other part is "assumed by the tests, not decided".

## 1. Names that the tests call

The tests get the Python adapter from the fixtures `reader` and `writer` of `conftest.py`. Both
fixtures give the module that the environment variable `SKELLYSPECS_ADAPTER` names. The child
process of SFT-730 also imports that module, with the `sys.path` of the test process, so
`TakeWriter` and `repair_take` must be attributes of it. The JavaScript adapter is the folder that
`SKELLYSPECS_JS_ADAPTER` names. The user accepted this configuration ([ADR-K4Y1](../../decisions/entries/K4Y1-test-adapter-seam-choices.md)).

| Name | Signature and shape | Fixed by G21H | Test |
|---|---|---|---|
| `read_folder` | `read_folder(path, records=False, scope="full")`. `path` is a `pathlib.Path`. The tests pass `records` and `scope` as keywords. The tests never read the return value. They give it to `canonical_json`. | The name, `path`, `records` and the return value (the reader result of SPEC.md section 23). The `scope` argument is assumed by the tests, not decided. | SFT-701 to SFT-704, SFT-706, SFT-707, SFT-709, SFT-710, SFT-713, SFT-714, SFT-716 to SFT-719, SFT-725, SFT-727 to SFT-729, SFT-731 to SFT-734 |
| `canonical_json` | `canonical_json(result) -> bytes`: the RFC 8785 bytes, with no line end. The tests parse these bytes with `json.loads`. | The name and the argument. The return type `bytes` is assumed by the tests, not decided. | The same tests as `read_folder` |
| `js_reader` (fixture) | `js_reader(folder, records=False) -> bytes`: the standard output of `node <JavaScript adapter>/bin/read-folder.mjs <folder> [--records]`. The test needs exit code 0. The output must be the `player` result. | The command (now the command of the JavaScript adapter) and `<folder>`. The flag `--records`, and the rule that the command gives the scope `player`, are assumed by the tests, not decided. | SFT-702, SFT-703, SFT-727, SFT-729 |
| `TakeWriter` | `TakeWriter(folder, rec, cameras, audio, *, writer, trace=None, mode="capture")`. See section 2 for the arguments. The constructor returns after it writes the manifest (`state` `recording`) and the capture info JSON. | The name only. Each argument is assumed by the tests, not decided. | SFT-700, SFT-703, SFT-705, SFT-708, SFT-711, SFT-712, SFT-715, SFT-717, SFT-720, SFT-722, SFT-725, SFT-726, SFT-730 |
| `TakeWriter.take_start_host_ns` | An `int`: the take start on the host clock, in ns. The tests read it after the constructor returns. | Assumed by the tests, not decided | SFT-708, SFT-712, SFT-717, SFT-722 |
| `TakeWriter.write_frame` | `write_frame(index, data, host_ns, *, source_frame_number, sample_ns=None, sample_kind=None, lost_data=False)`. `index` is the `group_position` of the camera. `data` is a `bytes` object: a JPEG, or a raw YUYV frame when the camera config has `capture_format` `YUYV`, or the bytes of one frame with its start codes when it has `H264`. `lost_data=True` says that the capture reports lost data in this H.264 frame. Only SFT-783 and SFT-784 give it. `host_ns` is an absolute host time (the take start plus the row time). `sample_ns` is absolute too, or `None`. `sample_kind` is the kind of `sample_ns` (SFF-907): `"camera"`, `"driver"`, or `None` for an unknown kind. Only SFT-780 gives it. `source_frame_number` is an `int` or `None`. `data` is `None` for a frame with a capture error: the writer writes a `missing` row with the times that it gets and a placeholder (SFF-756). | The name only | SFT-700, SFT-708, SFT-711, SFT-712, SFT-717, SFT-722, SFT-730, SFT-771, SFT-780, SFT-782 to SFT-784 |
| `TakeWriter.camera_stopped` | `camera_stopped(index, reason)`: the camera of `group_position` `index` stopped during the take. The test writes no frame of it after the call. At `close`, the writer writes a `missing` row with no times and a placeholder for each later multi-camera frame, to the largest number of rows of the take, and adds the warning `camera_dead` with the `detail` `last_frame=<p> reason=<reason>` (SFF-727, SFF-756). | Assumed by the tests, not decided ([ADR-5B03](../../decisions/entries/5B03-choices-for-the-format-changes-f1-to-f10.md) item 8) | SFT-771 |
| `TakeWriter.write_audio` | `write_audio(pcm, host_ns, *, adc_ns=None, dropped_before=0, overflow=False)`. `pcm` is interleaved 16-bit little-endian PCM at 48 kHz, with `min(device_channels, 2)` channels. `dropped_before` is the number of samples that the device dropped before this block. | The name only | SFT-700, SFT-708, SFT-720, SFT-722 |
| `TakeWriter.add_warning` | `add_warning(code, *, camera_key, detail)`. The manifest gets `{"code", "source": "skellycam", "camera_key", "detail"}`. | The name only | SFT-708 |
| `TakeWriter.close` | `close()`. It sets `state` `finished`, writes the summary and the `# end` lines, and adds the warning `camera_gap` for a camera with a gap. | The name only | All tests that record a take |
| `repair_take` | `repair_take(folder, *, writer, trace=None, fill_tail=False)`. `writer` is the writer string of the program that repairs. `fill_tail=True` runs the tail repair of SFF-795 after the agreement of the user. A program that has no tail repair for H.264 raises `ValueError` and changes nothing. The tests do not read the return value. | The name only | SFT-730, SFT-733, SFT-780, SFT-787 |
| `release_check` | `release_check() -> dict`. The test reads the key `"opus_encoder"`. Its value must be `"libopus"`. | The name only | SFT-721 |
| `camera_details` | `camera_details(folder, name) -> dict`. `name` is the `name` of a `files` item. The keys that the tests read: `format_version` (text, for example `"2.0.0-alpha.1"`), `writer` (text), `display_rotation` (int), `nominal_rate` (a pair of ints, `[num, den]`) and `strict_ns` (a list with one int for each usable frame that has a player time: the strict player times of SFF-782) and `video_codec` (`"mjpeg"` or `"h264"`). | The name only | SFT-703, SFT-709, SFT-713, SFT-718, SFT-728, SFT-785 |
| `frame_spans` | `frame_spans(folder, name, method=<default>) -> list` of `(offset, size)` pairs, one for each usable frame, in position order. The tests give `method` `"walk"` or `"csv"` in SFT-714 and no `method` in SFT-713. | The name only. `method` and its values are assumed by the tests, not decided. | SFT-713, SFT-714 |
| `read_frame` | `read_frame(folder, name, position) -> bytes`: the bytes of the block payload. The reader does not decode them. | The name only | SFT-713, SFT-714, SFT-718 |
| `position_at` | `position_at(folder, name, t_ns) -> int or None`: the position of the frame shown at the take time `t_ns` (SFF-783). It is never a `missing` row. `None` when no frame is shown: before the player time of position 0, or before the first row that is not `missing`. | The name only | SFT-728 |
| `camera_lost_at` | `camera_lost_at(folder, name) -> int or None`: N of "camera lost at frame N" (SFF-895), from the warning `camera_dead` of the manifest for the camera of the file. `None` when the camera has no such warning, or when its `detail` does not parse. | Assumed by the tests, not decided ([ADR-5B03](../../decisions/entries/5B03-choices-for-the-format-changes-f1-to-f10.md) item 8) | SFT-773 |
| `short_file_counts` | `short_file_counts(folder, name) -> [b, r] or None`: b and r of the warning `camera_file_short` of the manifest for the camera of the file (SFF-895). `None` when the camera has no such warning, or when its `detail` does not parse. | Assumed by the tests, not decided ([ADR-76NN](../../decisions/entries/76NN-details-for-the-format-changes-f1-to-f10.md) item 13) | SFT-773 |
| `audio_details` | `audio_details(folder, name) -> dict`. The keys that the tests read: `format_version`, `writer`, `pre_skip` (int), `fit_segments` (a list of dicts, each with `n0`, `t0_ns` and `period_fs`; an empty list when the reader computes no fit) and `usable_samples` (int, SFF-785). | The name only | SFT-703, SFT-723, SFT-729, SFT-732 |
| `sample_time_ns` | `sample_time_ns(folder, name, sample, microphone=False) -> int or None`: the take time of an audio sample. `None` when the reader has no fit, and when `sample` is at or after `usable_samples`. With `microphone=True`, the value is the fitted time minus `audio_latency_ns`. | The name only. `microphone` is assumed by the tests, not decided. | SFT-724, SFT-729 |

The tests use no `run_details`. The tests of the other file use it.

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

| Argument | Shape that the tests give | Fixed by G21H |
|---|---|---|
| `folder` | A `pathlib.Path` that does not exist yet, or that holds one earlier take (SFT-705). | Assumed by the tests, not decided |
| `rec` | The text `"synthetic_take"`, or `"take_a"` and `"take_b"`. | Assumed by the tests, not decided |
| `cameras` | A list of dicts. A dict has `camera_key` (a text or `None`), `key_origin` (`"computed"`, `"confirmed_by_user"`, `"assigned"` or `None`), `user_name`, `device` (`model`, `os_name`, `vendor_id`, `product_id`, `serial`, `port_path`, `os_device_id`, `backend`, `os_index`), `requested` (`width`, `height`, `framerate`, `capture_format`, `exposure_mode`), `controls` (a dict of `{name: {"value", "auto"}}`), `exposure_step`, `nominal_rate` (text such as `"30/1"`) and `display_rotation` (int). A camera with `capture_format` `H264` also has `h264`, and a camera whose stored frames a conversion encodes has `encode`: see below. The position of a dict in the list is its `group_position`. When `camera_key` is `None`, the writer computes the key from `device` (SFF-752). | Assumed by the tests, not decided |
| `audio` | `None`, or a dict with `device_name`, `host_api` and `device_channels`. | Assumed by the tests, not decided |
| `writer` | A keyword. The writer string, for example `"skellycam 2.0.0"`. | Assumed by the tests, not decided |
| `trace` | A keyword. A callable `trace(event, path)`. See section 3. | Assumed by the tests, not decided |
| `mode` | A keyword. `"conversion"` makes a converter run (SFT-705, SFT-717). The default is a capture. | Assumed by the tests, not decided |

The writer refuses with a `ValueError`. The constructor raises it for a nominal rate of `1001/1`
(SFT-711), for a camera whose H.264 it cannot store (SFT-783) and for a folder that holds a file of another take
(SFT-705). In the last case the test also asserts that no file changes, so the refusal comes before
the first write. The exception class is assumed by the tests, not decided.

The two members of a camera for H.264 ([ADR-J3Y3](../../decisions/entries/J3Y3-h264-camera-files-one-rule-for-two-forms.md) item 14) are assumed by the
tests, not decided:

- `h264` is a dict for a camera with `capture_format` `H264`. `frames_before` is a list of the frames
  that the camera sent before the take, each with its start codes. The list is empty when the camera
  sent none before the wait of SFF-911 ended. So the constructor has the parameter sets, or knows that
  it gets none, and the tests need no wait. `full_range` is what the writer knows of the camera: `True`,
  `False`, or `None` when it knows nothing. `key_frames_only` is `False` for a camera that is set to
  send P-frames.
- `encode` is `"h264"` for a camera of a conversion whose stored JPEG frames the writer encodes to the
  15-frame form. `write_frame` gets the JPEG frames.

The camera in SFT-717 (`encoder_failure`) sends a raw `YUYV` frame. An empty `bytes` object at one
position makes the JPEG encoder fail. The writer stores no frame for it. The next stored row has the
flag `encode_skip`. This way to force a failure is assumed by the tests, not decided.

## 3. The trace

`trace(event, path)` is called for the file system actions that the tests check. `event` and `path`
are text. `path` is relative to the take folder, with `/`. The tests use these events.

| Event | Path | Meaning | Test |
|---|---|---|---|
| `lock` and `unlock` | `.processing.lock` | The writer takes and releases the lock. The events come in pairs. | SFT-708, SFT-730, SFT-733 |
| `read` | `recording_manifest.json` or `<rec>_info.json` | The writer reads a whole file to change it. It must call this event after `lock` and before `unlock`. A writer that never reads a whole file calls no `read`. Assumed by the tests, not decided. | SFT-708, SFT-730, SFT-733 |
| `replace` | `recording_manifest.json` or `<rec>_info.json` | A whole file is replaced in one rename. A writer calls it for each whole-file write. A `replace` of a path that is not in the list of the test fails the test. | SFT-708, SFT-730, SFT-733 |
| `write` and `flush` | `synchronized_videos/<rec>.audio.m4a` | A write to the audio file, and the flush after it. Each `write` must have a `flush` as the next audio event. | SFT-720 |
| `fsync` | a live file | The writer forces a live file to disk. At least one such event must exist. | SFT-730 (provisional) |
| any event | `synchronized_videos/...` | `repair_take` calls the trace for its writes to media files and sidecars. At least one such event must exist for a media file and for a sidecar. All of them come before the `replace` of the manifest. Each event of a media file, other than `read` and `fsync`, comes before each such event of a sidecar: the repair cuts every media file before it changes a sidecar ([ADR-E68K](../../decisions/entries/E68K-camera-match-repair-order-and-g5-g6-files.md) item 3). A `replace` of a media path or a sidecar is allowed, and the lock check ignores it. | SFT-733 |

A write of a whole file with any other event (for example `write` of the manifest path) fails
`check_whole_writes_hold_lock`. The event names are assumed by the tests, not decided.

## 4. Other assumptions of the tests

- The names in `files` items are paths of the media file, for example `synchronized_videos/<name>.mkv`.
  The detail functions take the same text as `name`.
- The row of an audio sidecar is one row for each call of `write_audio` (SFT-722 reads the row index of
  the block with the overflow). The writer does not merge or split the blocks.
- The sidecar `sample_ns` of a frame is `sample_ns - take_start_host_ns`. An absent `sample_ns` gives an
  empty field.
- `record_take` of `checks_capture.py` is the writer run that most tests use. It writes 12 frames for
  each camera, with one lost source frame in camera 1 before position 5, and 25 audio blocks of 4,800
  samples. It calls an `after` function after each call (SFT-730).
- SFT-730 starts a child process with the interpreter of the test. The child imports `skellyspecs`
  and `checks_capture` and prints one line after the take starts and after each write call. Then it blocks
  on one byte of standard input. The test sends one byte for each step before its kill point, and then
  kills the child, so each of the 50 kill points is exact. After each kill, the test calls `repair_take`
  on the killed folder (the next writer). A repair of a take with no frame must work. Assumed by the
  tests, not decided.
- SFT-730 `lock_form` takes the lock of SFF-789 on `.processing.lock` in the test process, then
  calls `close` in a thread. The writer can wait for the lock or raise. The test accepts both, and
  checks only that the manifest does not change while the test holds the lock.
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
- The Opus encoder, PyAV and Pillow come from the `conformance` dependency group. A test that needs
  PyAV or Pillow is skipped when it is missing.

## 5. Parts that the tests do not run

- `test_sft_783_opencv`, `test_sft_783_opencv_on_golden` and `test_sft_789_opencv` need OpenCV, which is in the dependency group `specs`. Without it, they
  are skipped. To run them: `uv run --group conformance --group specs pytest recording-files/tests/conformance/test_s06_h264.py`.
- No test checks that a reader uses `Range` and `MatrixCoefficients` of the track to show a frame
  (SFF-914): the adapter gives the stored bytes and decodes nothing.
- A test with the mark `external` is skipped here: SFT-705 (the freemocap part), SFT-703 (the export
  inventory and the BVH metadata), SFT-708 (freemocap and the detection of two warnings), SFT-711
  (Blender), SFT-789 (Blender), SFT-712 (capture hardware), SFT-730 (a kill of freemocap), SFT-733 (the user question) and SFT-788 (freemocap).
- A test with the mark `provisional` is skipped: SFT-714 (CSV offsets, DT5), SFT-717 (the bit `filled`),
  SFT-724 (audio latency), SFT-725 (Linux and macOS), SFT-730 (fsync) and SFT-733 (the repaired camera
  file, DT-R1).
- The tests of SFT-703 on G10, of SFT-706 on G08 and of SFT-710 on G07 need golden folders that are not
  built yet. Each such test is skipped until the folder exists.
