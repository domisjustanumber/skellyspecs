# S9WV — Stored transforms, the Euler order and undefined cases

**Status:** absorbed into [`SPEC.md#15-calibration-toml`](../../SPEC.md#15-calibration-toml), [`SPEC.md#16-tracking-parquet`](../../SPEC.md#16-tracking-parquet), [`SPEC.md#21-legacy-folders`](../../SPEC.md#21-legacy-folders), [`SPEC.md#22-privacy-and-safety`](../../SPEC.md#22-privacy-and-safety), [`SPEC.md#23-the-reader-result`](../../SPEC.md#23-the-reader-result), [`SPEC.md#5-the-recording-manifest`](../../SPEC.md#5-the-recording-manifest), [`parts/parquet-descriptor.md#reference-frames`](../../parts/parquet-descriptor.md#reference-frames), [`parts/parquet-descriptor.md#cameramodel-closed`](../../parts/parquet-descriptor.md#cameramodel-closed), [`parts/parquet-descriptor.md#eulerconvention-closed`](../../parts/parquet-descriptor.md#eulerconvention-closed), [`parts/parquet-descriptor.md#channels-and-their-contents`](../../parts/parquet-descriptor.md#channels-and-their-contents), 2026-12-23 (on `main`; was accepted, 2026-12-23 (user: approved the changes of the review of 2026-12-23)).

## Decision

1. `sequence` of `EulerConvention` is intrinsic, in the order of the letters.
2. `alignment` and `additional_transform` are p' = R p + t, in the axes of `basis`. `alignment` comes
   first. The stored points and the stored camera geometry already include the two steps. This entry
   replaces the sentence of item 8 of [ADR-XR63](XR63-reader-rules-of-the-golden-review.md) that puts
   the camera geometry in the world of the calibration TOML: that is true only with no step.
3. `OVERLAY_REPROJECTIONS` is a kind of the live overlay. No writer of version 2.0.0 stores it.
4. `calibration_camera` is null when the take has no calibration, or when the TOML has no table for the
   camera.
5. A writer leaves out a control with the value null from `controls_at_calibration`, because TOML has no
   null (SFF-802).
6. With no calibration TOML that a reader can read, the reader makes no geometry comparison and gives
   no `calibration_mismatch` (SFF-837).
7. The board signal of the row V1h–V1h' is a `charuco_board_object` whose text holds `name=` (SFF-878).
8. `may_contain_private_data` follows the files of the take also when the manifest is `invalid`
   (SFF-883).
9. The three integers of the journal item are null when the reader reads no record: `not_checked`,
   `missing`, `invalid` or `unsupported_version` (SFF-885).
10. The change needs no new pre-release number. It is an internal draft change (SFF-710).

## Reason

- Points 1 and 2: another program can read the values, but not what they mean. It can get a wrong
  rotation with no error.
- Points 3 to 9: the spec named the member and gave no result for the case. Each has one obvious answer.
- Point 8: the safe answer is true. An `invalid` manifest gives no `privacy` list.

## Consequences

- No committed golden file changes. The new tests use copies that they change.
- An input of SFT-754 turns camera 1 about the three axes in the TOML and in the Parquet. The other
  inputs have only cameras with no rotation, so a wrong quaternion order passed them.

## Evidence

- freemocap at c27fc299, `mocap_alignment.py`, `calibration_transform.py` and `reference_transform.py`:
  the order of the two steps, and the change of the camera geometry with the points.
- skellyforge at df76390, `euler_sequence.py`: the intrinsic order.
- freemocap v1.6.0 and v1.7.0: only the board class of v1.7.0 has a `name`.
- With the new input of SFT-754, the relative poses of the two files agree to 1e-14. With the quaternion
  in the order x, y, z, w, or with a transposed rotation, a value of the rotation matrix differs by 1.4.
  With only the rigid change of the world, the two wrong forms agree to 1e-14.

## Alternatives rejected

- **A step for the reader that applies the transforms.** The stored values already include them.
- **`calibration_mismatch` when the TOML is missing.** The manifest and the links already report that
  file.

## Open work

The cases of SFF-837 with a camera that has no partner have no obvious answer. The new parts of
SFT-738, SFT-754, SFT-757, SFT-764, SFT-766 and SFT-767 wait for the gate 2 look of the user:
[open-work.md](../open-work.md).
