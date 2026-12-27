# 708M — Spec change: home-of-a-sidecar-with-both-roles

**Status:** absorbed into [`file-layout.md#file-extension-and-naming`](../../format/file-layout.md#file-extension-and-naming), [`file-layout.md#storage-layout`](../../format/file-layout.md#storage-layout), [`file-layout.md#sidecar-roots`](../../format/file-layout.md#sidecar-roots), [`identity.md#fields`](../../common/identity.md#fields), [`identity.md#keypoint-detector-id`](../../common/identity.md#keypoint-detector-id), [`identity.md#validation-rules`](../../common/identity.md#validation-rules), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Store a model that finds both people and points"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25.

## Decision

- Sections: `format.file_layout`, the headings "File extension and naming" and
  [Storage layout](../../format/file-layout.md#storage-layout), and `common.identity`, the headings
  [Fields](../../common/identity.md#fields),
  [Keypoint detector id](../../common/identity.md#keypoint-detector-id) and
  [Validation rules](../../common/identity.md#validation-rules).
- Change: the `role` of a sidecar gives its branch of the storage layout.
  1. New rule `V-common.identity-9`: a sidecar whose path under its sidecar root starts with
     `detectors/` must be in `detectors/keypoint_detectors/{family}/{group}/` when its `role`
     includes `keypoint_detector`, also when its `role` includes `object_detector`. Otherwise it
     must be in `detectors/object_detectors/{family}/`.
  2. `V-common.identity-7`, `V-common.identity-8` and `V-common.identity-9` do not check a
     sidecar whose path under its sidecar root does not start with `detectors/`, or a sidecar
     that a validator gets with no path under a sidecar root. `V-common.identity-7` and
     `V-common.identity-8` check only a sidecar with the role `keypoint_detector` that a
     `{family}/{group}/` folder of the keypoint branch holds. For each other sidecar of that
     branch, only `V-common.identity-9` fails. "Sidecar roots" of `format.file_layout` requires
     the storage layout only under `detectors/`: one sidecar file at the top of a folder that a
     user adds is valid (the user, 2026-12-25).
  3. A sidecar has both roles only when it declares the keypoints of each object: a
     `packed_keypoints` object or an `instance_keypoints` output. A detector that gives points
     with each box and does not declare them has the `role` `[object_detector]`: the author names
     the columns of the points in `fields`.
  4. The `model_id` of a sidecar with both roles is `{family}-{group}` or
     `{family}-{group}-{variant}`. `V-common.identity-7` and `V-common.identity-8` do not change
     ([ADR-52NQ](52NQ-model-id-suffix.md)).
  5. `{family}` is the model line, for example `yolo26`. A model line can have a sidecar in each
     branch. The family invariant applies to the sizes of one sidecar.
  6. The vector file of `common.identity` gets eleven validator cases.
  7. No key changes. Discovery does not change: it reads the keys of a file.
- Target spec version: `2.0.0`.
- Models: YOLO26 pose of Ultralytics-Exporter needs the change. RTMO of OpenMMLab-Exporter has the
  same form.
- Supersedes: none. Each rule of [ADR-52NQ](52NQ-model-id-suffix.md) stays.

## Reason

The storage layout gave `object_detectors/` to the role `object_detector` and
`keypoint_detectors/` to the role `keypoint_detector`. It gave no folder to a sidecar with both
roles. This was the first [spec defect](../open-work.md#spec-defects) of the open work. This
entry removes the item.

- The two one-stage pose exporters already write such a sidecar under `keypoint_detectors/`:
  Ultralytics-Exporter
  ([`yolo_sidecar.py:104-107`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L104-L107))
  and OpenMMLab-Exporter
  ([`rtmo/identity.py:42`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/rtmo/identity.py#L42)).
- A sidecar with both roles has the `keypoint` block and a keypoint set. The keypoint branch has
  the `{group}` folder that names this set. The object branch has no such folder.
- The rule starts from the `role`. A rule that starts from the folder lets a sidecar with both
  roles pass in a third folder, for example `detectors/pose/`.
- Item 2: the discovery rule finds a sidecar by its keys, in each folder of a root. One sidecar
  file at the top of a folder that a user adds is such a sidecar. `V-common.identity-7` and
  `V-common.identity-8` already check only a path under `detectors/keypoint_detectors/`.
- Item 3: without it, one detector with a few points for each box validates in the two branches.

The id. The grammar does not choose between `yolo26-coco17` and `yolo26-body`: `coco17` is a
keypoint set, `body` is a body region, and the two ids obey `V-common.identity-7` and
`V-common.identity-8`. Thus the id is advice of the heading "Authoring guidance" of
`common.identity`: write the keypoint set as `{group}` in each new sidecar, with the set name of
the other sidecars of that landmark schema. [ADR-52NQ](52NQ-model-id-suffix.md) added the
keypoint-set group because two keypoint sets of one body region got one id in one family. The
landed ids use it: `rtmw-wholebody133` and `rtmo-coco17-body7`.

## Consequences

- A detector whose sidecar declares a few points for each box, for example 7 points of a palm,
  has both roles and the `keypoint` block. It names a landmark schema of the registry
  (`V-post.keypoint.schema-10`). The registry reads a schema file only in `landmark_schemas/` of
  the package root and of the user root
  ([Landmark schema](../../post/keypoint/landmark-schema.md#behaviour), item 1). The spec gives no
  way to read a schema file from another sidecar root. This entry does not change that.
- Ultralytics-Exporter writes `yolo26-body` in `yolo26/body/`. That sidecar obeys the rules.
- skellytracker, to do: `V-common.identity-7` and `V-common.identity-8` only at the depth of
  item 2. The ten cases have no `verified_against`.

## Evidence

Parity: none. A folder and a name change no tensor and no decoded output.

## Alternatives rejected

- `detectors/object_detectors/` for a sidecar with both roles: that branch has no `{group}`
  folder, and the two exporters write the other branch.
- A rule on each path of a sidecar root: it fails one sidecar file at the top of a user folder.
- A rule that forbids a body region as the group: it changes the grammar of
  [ADR-52NQ](52NQ-model-id-suffix.md), and no model needs it.

## Notes at acceptance

- Plan decision: the group of YOLO26 pose is advice (`yolo26-coco17`), not a rule.
- Plan decision: item 3 has no `V-` rule. A validator cannot see columns that a sidecar does not
  declare as keypoints.
- The spec-defect item waits for an open bundle of a model with both roles. None is here:
  YOLO26 pose is the reason now.
