# Validation and publishing

These rules apply to each contributor that writes a sidecar.

## Validation

- The validation rules are in the section files. Each section file has a "Validation rules" heading,
  and each rule there has a rule ID (`V-<section-id>-<n>`). The validation index is the heading
  "Validation rules" in [`model-sidecars/README.md`](../README.md). It links to the
  rules of each section.
- Walk the "Validation rules" of every section that the sidecar uses.
- Each rule applies to every sidecar. Each sidecar has one reading: the current spec text. A key
  that the spec does not define is invalid (`V-format.composition-5`;
  skellytracker ADR-0QKK).
- Record `V-format.versioning-1` (the valid `schema_version` values) as `pass` or `fail`. Until
  `2.0.0` is released, only the recorded pre-releases of `2.0.0` pass. Record `V-format.versioning-2`
  (a host rejects a version that it does not implement) as
  `n/a until a final release loads the target`. For the open target `2.0.0`, that release is
  skellytracker `2.0.0`. Both rules are in
  [`model-sidecars/format/versioning.md`](../format/versioning.md)
  (skellytracker ADR-ZXD7;
  skellytracker ADR-6GE2).
- Record the rule ID (`V-<section-id>-<n>`) of each rule that you checked in the intake.
- If a row of the intake is blocking ([Blocking rows](phase-1-intake.md#blocking-rows)), do not
  walk the checklist. Write `skipped`.
- If a row is `unverified` and no row is blocking, walk the checklist on the draft. Mark
  each result that depends on an `unverified` row as provisional.
- Run the checks of your repo. Use a skellytracker sidecar checker only if the spec or this section
  names it.
- You can run `load_sidecar` of `skellytracker/core/model_spec/loader.py`, with `check_sidecar` of
  `skellytracker/core/model_spec/rules.py`, to check a sidecar. Run it at one skellytracker commit.
  Write that commit as the "skellytracker commit of the package" and in the column "How checked".
  These functions do not check each rule: `implemented_by` and `status` in the front matter of each
  section give the package checks. Walk each other rule by hand, or with the checks of your repo
  ([ADR-T52S](../decisions/entries/T52S-package-check-with-the-model-spec-loader.md)).
- Do not use the old loader `skellytracker/core/sidecar/` to check a sidecar. It rejects
  each `schema_version` of spec 2.0.0 (see "Publishing").

## Opset and GPU placement

The rules on the opset and on the nodes on the CPU EP are in
[ADR-CTZ9](../../decisions/entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md). It replaces skellytracker ADR-NPX6.

- Export each ONNX file at the newest opset that leaves no node on the CPU EP on `cuda` and on
  `trt-rtx`. Your export tool and the pinned ONNX Runtime must both support it. A newer opset is
  not always better: an EP can have no kernel for the new version of an operator, and ONNX Runtime
  then runs that node, or its shape steps, on the CPU EP.
- Run each fp32 file and each fp16 file on each GPU EP that you can run, at each batch form that
  you publish. Record the count of the nodes on the CPU EP and their op types. Use the EP
  packs `cuda` and `trt-rtx` of the EP catalog. Before the model has a sidecar, build the session
  with `build_session(<file>, execution_provider=<key>)` of `skellytracker.core.eps`, and read
  `cpu_nodes` and `cpu_op_types` of its report. With a sidecar, the `execution` block of the run
  timing gives the same two values ([Timing](../../tracker-pipelines/timing.md#fields)).
- A node on the CPU EP is an exporter defect when the session runs on `cuda` or `trt-rtx`. Export
  the model again at each older opset that the export tool can write, one after the other. Stop at
  the first one that leaves no node on the CPU EP. Export it from the upstream model: the export tool can write other operators at another opset,
  and a conversion of the ONNX file does not do that. If no opset removes the node, change the
  graph. If no change removes it, measure the time of each form that you tried, keep the fastest
  one, and write the node, the times and the reason in the intake: the count does not give the
  cost. On each other GPU EP, also
  `coreml`, the count is a record.
- Record in the intake each opset that you tried, with its count for each EP. If you keep an
  older opset for another reason, write that reason.
- Compare each fp16 file with the fp32 file of the same size on each deciding EP, before the
  hand-over ([Fit procedure](../post/keypoint/score-map.md#fit-procedure), step 9, defines a
  deciding EP). The batch-conversion check and the reference files run on the CPU EP. They do
  not show a defect that an fp16 file has only on a GPU EP
  ([ADR-V59Y](../decisions/entries/V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md);
  [ADR-A1C0](../decisions/entries/A1C0-deciding-eps-and-lost-inputs-of-the-comparison-of-fp16-with-fp32.md)):
  - Use real inputs: at least the input tensors of the items of the parity run
    ([Manifest](parity.md#manifest)). You can add more real inputs, because one row of a small
    set is a large share. Do not use zeros or random values. Each limit below applies to the
    full set of inputs of one fp16 file on one EP.
  - Run the two files on the same EP with the package and its EP pack, in the environment that
    holds skellytracker. This run runs ONNX files, so it is not a run of the environment of the
    upstream library.
  - Compare the results of the decode of the sidecar, with its selection and its thresholds, in
    model-input pixels, before the unprojection.
  - A detection is one row of an object detector, or the instance of one crop of a top-down
    model. A file reports each row that the decode keeps. A file reports the instance of a crop
    when the instance is present
    ([Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class)). When
    the sidecar has no crop score, a file reports the instance of each crop.
  - A pair is one detection that the two files report. For a top-down model, the two instances
    of the same crop are a pair. For rows, make the pairs in each input one to one, from two
    rows of the same class, the largest IoU first. The IoU of a pair must be above 0. A
    one-side detection is a detection that has no partner.
  - Scores. The decode gives these kinds of score: the score of a row, the score of a keypoint,
    the crop score and the value of a binary class. For each kind that the model has, the mean
    of `|fp16 - fp32|` must be 0.05 or smaller. The mean is over the pairs. For the score of a
    keypoint, it is over each keypoint of each pair. A one-side detection is in no mean.
    The `score` component of a `keypoint_coordinates` output is a score of a keypoint. The
    limit is on the mean: one large difference does not fail a file. Example: an
    exporter session measured the `score` component of one body model, fp16 against fp32, for
    525 keypoints of 15 crops. On `trt-rtx`, the largest difference is 0.106 and the mean is
    0.0022. On the CPU EP, the largest difference is 0.00077. The difference on `trt-rtx` is
    recorded as behaviour of that EP, and this mean is in the limit of the score. No session
    ran the comparison of this heading for that model
    ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).
  - Detections. Each pair and each one-side detection is one position. A one-side detection
    fails, also when its score is near a threshold. A pair that has boxes fails when the IoU of
    its two boxes is below 0.9 and one of the four box coordinates differs by more than 1 px.
    At most 10 % of these positions can fail.
  - Keypoints. Each keypoint of each pair is one position. A keypoint that has a coordinate
    that is not finite in the two results is not a position. A keypoint fails when it has such
    a coordinate in one result only. It also fails when the distance between its two `(x, y)`
    positions is larger than the larger of 1 px and 1 % of the box diagonal. The box diagonal
    is that of the fp32 box of the pair. For a top-down model, it is the diagonal of the model
    input. At most 10 % of these positions can fail. This share is apart from the share of the
    detections.
  - The comparison has no limit for a depth value `z` of a keypoint.
  - Lost inputs. The reference is the fp32 file on the CPU EP, because an fp32 file can be
    wrong on a GPU EP. An fp16 file loses an input on an EP when each value of the outputs of
    the reference for that input is finite, and the fp16 file on that EP gives a value that is
    not finite for it. A file that loses one input or more fails. This check has no share: the
    two shares above pass a file that loses few inputs.
  - An fp16 file passes on an EP when each score mean and the two shares are in their limits,
    and it loses no input. A share with no position passes: a model with no keypoints has no
    keypoint position. A file with no pair fails. Do not hand over a file that fails on a
    deciding EP as it is.
  - The comparison finds a fault that changes many values. It does not find a fault that
    changes few values: the overflow test below is for that fault. Each fp16 file must pass
    both.
  - Record in the intake, for each fp16 file and each EP: the EP key, the count of the inputs,
    the count of the pairs, the mean of each kind of score, the two shares with their counts
    (the positions that fail, the one-side detections and all positions), the count of the lost
    inputs, and the result.
- Compare each fp32 file on `trt-rtx`, `cuda` and `directml`, each on an NVIDIA GPU, with the same
  file on the CPU EP, before the hand-over. The other checks of the values of an fp32 file run on
  the CPU EP. They do not show a defect that the file has only on a GPU EP
  ([ADR-JVH3](../decisions/entries/JVH3-an-fp32-file-passes-on-three-gpu-eps-before-it-is-published.md)):
  - Do the comparison of fp16 with fp32 above, with the same inputs, definitions and limits. The
    fp32 file on the GPU EP takes the place of the fp16 file. The fp32 file on the CPU EP takes
    the place of the fp32 file. Only the rule that the two files run on the same EP does not
    apply.
  - Run a b3 file with its batch of three. Run a `dynamic` file with a batch of three to nine
    inputs. Put another image in each slot of a batch, or another crop for a top-down model. A
    fault can be in the later slots only, and equal inputs can hide it. In a batch of ten or
    more, one wrong slot can stay in the limit of 10 %. A b1 file has one slot: run it with one
    input at a time.
  - An fp32 file that fails on one of the three EPs is not published. Do not hand it over as it
    is.
  - If you cannot run one of the three EPs, write `to run` with the reason for that EP. `to run`
    is not a pass. It does not stop the hand-over, but do not publish the file until it passes on
    each of the three EPs.
  - A result on another GPU EP, or on a GPU of another maker, is a record.
  - Record in the intake, for each fp32 file and each EP, the values of the fp16 comparison, the
    size of the batch and the model of the GPU.
  - A model can have no fp16 file. Then no fp16 result is necessary.
- Test each fp16 file for an overflow before the hand-over
  ([ADR-D5SZ](../decisions/entries/D5SZ-overflow-test-of-an-fp16-file-before-the-hand-over.md)):
  - A checked tensor is each tensor that has the element type float16 in the fp16 file: each
    output of a node and each initializer. A tensor that stays float32 in the fp16 file is not
    checked. Thus a file that keeps one layer in float32 can pass.
  - The twin of a checked tensor is the tensor of the same name in the fp32 file of the same
    size. For the output of a Cast node that the conversion added, the twin is the tensor that
    the Cast node reads. Where the conversion renamed the output of the last node before a
    final Cast, the twin is the output of that Cast. Write each checked tensor with no twin in
    the intake.
  - Run the fp32 file on the CPU EP, with the graph optimization off and each twin that is not
    an initializer as an output: a GPU EP fuses nodes and does not give each value. Use the
    input tensors of the items of the parity run. Run in the environment that holds
    skellytracker
    ([ADR-9FK6](../../exporter-guide/decisions/entries/9FK6-onnxruntime-in-a-second-export-environment.md)).
  - The largest absolute value of each twin must be 32752 or smaller. This is half of 65504, the
    largest finite float16 number. The limit is the half because the result changes with the
    inputs.
  - Write the largest value and its tensor in the intake.
  - Do not hand over a file that fails as it is. Change the conversion, for example keep the
    node in float32, and export again.
- If you cannot run `cuda` or `trt-rtx`, export at opset 20 or older, and write `to run` with the
  reason for that EP. In the measurements of
  [ADR-CTZ9](../../decisions/entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md),
  the opsets 21 to 23 moved nodes to the CPU EP, and 20 did not. The opset is not confirmed until
  a person with that EP runs the check.
- The fp16 check of a score map runs on each deciding EP
  ([Fit procedure](../post/keypoint/score-map.md#fit-procedure), step 9, defines a deciding EP).
  The [model intake](../templates/model-intake.md#batch-conversion-check) names the deciding EPs of the
  package. If you cannot run a deciding EP, write `to run` with the reason for that EP in row K12
  of the intake. `to run` is not a pass: list it with the results to run of the Final verdict
  table.
- In the fp16 checks, a result on a GPU EP that is not a deciding EP is a record. Write each
  record in the intake with the EP key, the model of the GPU, the version of its driver, and the
  versions of ONNX Runtime and of the EP. It is valid for that GPU only, and it stops no file and no map.

## Publishing

- The publish ban. Do not publish a sidecar to a shared or remote sidecar root, for example a
  Hugging Face repo, until a final skellytracker release loads its `schema_version`. The ban applies
  to each target. A pre-release does not end it. Keep the sidecar in your repo, in the model PR to
  skellytracker and in the spec examples. One exception: in the implementation stage, skellytracker can use a private Hugging
  Face test repo ([Authoring guidance](../format/versioning.md#authoring-guidance) of
  `format.versioning`; skellytracker ADR-6GE2).
- skellytracker `2.0.0` ships the SemVer loader. The release of the spec version `2.0.0` ends the
  ban for `"2.0.0"`. The old package loader `skellytracker/core/sidecar/` requires a CalVer string
  and rejects SemVer.
- A sidecar with a pre-release `schema_version`, for example `"2.0.0-alpha.2"`, is a test sidecar.
  Put it only in the private test repo and in the spec examples. Only a host that lists that
  pre-release loads it. After the release of its version, export the sidecar again ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- Each spec change and each proposal targets the open target. Until its release, the open target
  is `2.0.0`. A content commit adds its rows to the summary of changes and appends
  one ``- Row N: `<fingerprint>`.`` line under the open target in
  [Revisions](../changelog.md#revisions). No commit bumps the version.
- The release has no step that replaces a version in the spec
  (skellytracker ADR-ZXD7). When the first final program release writes the open target, a
  skellyspecs commit sets `- Released: yes.` under its version heading and runs
  `tools/format_versions.py bump model-sidecars release`. A released version does not change. After
  a release, the next spec change runs `bump model-sidecars major`, `minor` or `patch` and adds the
  heading of the new version. The version does not follow the release number of skellytracker
  ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- When `tools/format_versions.py bump model-sidecars alpha` gives a new pre-release, the same commit
  appends one ``- Pre-release X.Y.Z-alpha.N: row N.`` line under the open target.
- The `2.0.0` release stops when a section is `draft`. The user then graduates the section or
  removes its fields from the release. The release also stops when an example or a package sidecar
  has `batching.batch_conversion` and the `validate` or `load` status of `common.batch_conversion`
  is not `implemented`. The skill `change-sidecar-spec` gives both stops
  (skellytracker ADR-QMKS).
- The model card of a published model lists each deviation from the upstream model: each accepted
  near-miss with its size and who accepted it, and for each fp16 file the 95 % point and the largest
  value of each kind
  ([ADR-Z8BV](../decisions/entries/Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md)).
  When the score of the row is another score of the upstream, the card names the two scores, and it
  gives the mean and the largest difference between them
  ([ADR-110M](../decisions/entries/110M-item-3-compares-the-same-score-of-the-upstream.md)).
- When an entry of `license.training_data` has `unconfirmed_reason`, the model card has the heading
  "Training data that is not confirmed". It gives each such dataset, its license, the reason and the
  sizes, and it says that the list can be incomplete. Do not put such a dataset in the `datasets`
  metadata of the card: that list has no place for the reason
  ([ADR-Z4Y7](../decisions/entries/Z4Y7-training-data-that-nobody-can-confirm.md)).
- The batch artifacts. A sidecar has one `batching.batch` for every size and every precision: b3,
  b1 or `dynamic` ([Batch forms](../common/sizes-and-artifacts.md#batch-forms);
  skellytracker ADR-JAA4). You publish one artifact for each size
  and precision, in that form.
  - b3 is the goal. The sidecar has `batching.batch: 3` and
    `batching.batch_conversion: {profile_id: static-batch-v1}`. b3 needs the
    verdict `converts` of the [batch-conversion check](batch-conversion-check.md#batch-conversion-check). Thus
    `external` lists the [verification batches](../common/batch-conversion.md#authoring-guidance) of each size and precision.
  - b1 and `dynamic` are the fallbacks. The sidecar has `batching.batch: 1` or
    `batching.batch: dynamic`, and no `batch_conversion`. A fallback is allowed with the verdict
    `does not convert`. It is also allowed when the person who runs the exporter forces it.
  - A model that cannot export a static graph publishes `dynamic`. Write why in
    `no_static_reason` of the manifest, and in the intake. Then the family does not need
    `batch_forced`, and V0 gives `not applicable` for it. If the model can export a static graph,
    run the check, or force `dynamic`.
  - The batch-conversion check runs by default. To force a fallback, write `batch_forced` (`1` or
    `dynamic`) and `batch_forced_reason` in the manifest ([Manifest](hand-over.md#manifest)). Write
    the same choice and reason in the intake. With `batch_forced: 1`, you can skip the run of
    `batch`. With `batch_forced: dynamic`, or with `no_static_reason`, skip only the verification
    exports. Then run `batch` for the dynamic check (V6). A skipped check has the verdict
    `not applicable`. With `batch_forced`, publish only that form.
  - `dynamic` needs a passed dynamic check of the batch-conversion check (V6). If it fails, do not
    publish the `dynamic` export.
  - With the verdict `to run`, mark as `published` the files of the form that you plan. The verdict
    of the reviewer then decides ([The session run](hand-over.md#the-session-run)). b3 needs the
    verdict `converts` of the reviewer. The reason `missing-verification-batch` allows no form: export the
    verification batches, force a fallback form, or, if the model cannot export a static graph,
    give `no_static_reason` (skellytracker ADR-ESP4).
  - The other files of the check (for example b2 and b6, and b1 of a b3 family) have
    `published: false` in `external` of the fields file. Do not publish them.
  - No validation rule checks the publication. `pack --dry-run` of `tools/intake_bundle.py` checks this rule for
    each verdict. `V-common.sizes_and_artifacts-12` checks the batch form of the sidecar.

## `source` and hashes

Each sidecar has a top-level `source`. It also has a `sha256` on every `$ref` and every `filename`
artifact (skellytracker ADR-0QKK). The spec text is in these
section files:

- `source`: section `common.identity`, in
  [`model-sidecars/common/identity.md`](../common/identity.md) (rules `V-common.identity-4`
  to `V-common.identity-6`).
- The hashes of `$ref`, and the rules for the bytes of a file: section
  `format.composition`, in [`model-sidecars/format/composition.md`](../format/composition.md)
  (the heading "Reference hashes").
- The hash of an artifact and the reserved placeholder: section `common.sizes_and_artifacts`, in
  [`model-sidecars/common/sizes-and-artifacts.md`](../common/sizes-and-artifacts.md) (the heading
  `sizes.<size>.onnx`).

Rules:

- Write a top-level `source` with exactly two fields. `name` is the package name of your repo, for
  example the exporter package `openmmlab-exporter`. `version` is the released version of that
  package, for example `0.1.0`. Write `name` in the form that rule `V-common.identity-6` gives.
- Do not write `source.name: skellytracker`. That name is reserved for the sidecars of the
  skellytracker package.
- Write each sidecar and each fragment as UTF-8 without a BOM, with LF line endings. A file with CRLF
  line endings fails the check. On Windows, `Path.write_text` writes CRLF when you do not give
  `newline="\n"`.
- Fill in the hashes with `tools/sidecar_refs.py` of `skellyspecs`. First put the ONNX files in the folder of the
  sidecar. Then run this command from the root of your repo:
  `uv run --with pyyaml==6.0.3 https://raw.githubusercontent.com/domisjustanumber/skellyspecs/<commit>/tools/sidecar_refs.py --write <sidecar>`.
  `<commit>` is the `skellyspecs` commit of the spec text that you read.
  - The tool needs only the standard library and PyYAML. It does not import `skellytracker`. Thus the
    Python of your repo can run it.
  - The tool adds or updates only the `sha256` entries in the files of the sidecar tree. It keeps
    all other bytes. It does not change line endings: on a CRLF file or a file with a BOM, it stops
    with an error and changes no file.
- Then check the hashes. Run the same command with `--check` in place of `--write`. The check must
  pass. It fails on a hash that does not match, on a missing hash, on a CRLF file and on a BOM.
- Never write the placeholder hash (64 zeros). It is valid only in the spec's own examples. Thus do
  not use the option `--placeholder`.
- Publish a sidecar to a shared folder or a Hugging Face repo only when the publish ban allows it
  (see "Publishing").
