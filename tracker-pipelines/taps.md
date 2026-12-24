---
id: pipeline.taps
title: Taps
kind: pipeline
vectors: null
status: {spec: stable}
---

# Taps

A tap writes the value of a port to files, or reads the value of a port from files. A `record` tap writes the value during the run. A `replay` tap reads the value, and the upstream nodes do not run. This section gives the tap fields, the tap folder, the file forms and the manifest `tap.json` (skellytracker ADR-Q59W item 5).

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `instrumentation.taps` | array | no | The taps. Default: no tap. |
| `instrumentation.taps[].action` | enum | yes | `record` writes the port. `replay` reads the port from files. |
| `instrumentation.taps[].port` | string | yes | The port reference `<node>.<port>`, with no `@prev`. The frame port `frame.image` is not a tap port. |
| `instrumentation.taps[].name` | name | yes | The name of the tap and of its sub-folder. |

The layout of one tap:

```text
<tap folder>/<name>/
  tap.json                 # the manifest, written last
  <port_type>.jsonl        # boxes or keypoints: one line for each present row; flag: one line for each frame and camera
```

The file form of each port type:

| Port type | File form |
|-----------|-----------|
| `keypoints` | `keypoints.jsonl`: COCO keypoint records. `keypoints` is one flat list with `x`, `y` and `score` for each point, in the order of `point_names`. The `score` of a point is the score after the score map ([Outputs](outputs.md#fields)). A missing point has null for `x` and `y`, and the score 0 ([ADR-1N01](decisions/entries/1N01-timing-and-tap-files-are-a-stable-contract.md)). `score` is the `instance_score` of the row. `raw_score` is the list of the `raw_score` of each point, in the order of `point_names` (skellytracker ADR-PX6Z). `side` is the `side` of the row. `track_id` is the `track_ids` value of the row. The tap applies no rescoring. A consumer applies its own rule, for example the `score_mode` of mmpose, from `instance_score` and the point scores. |
| `flag` | `flag.jsonl`: one line for each frame and each camera, with `flag` `true` or `false` (skellytracker ADR-9HTX item 19). A flag has no rows, so its lines have no `row`. |
| `boxes` | `boxes.jsonl`: COCO result records with `box: [cx, cy, w, h, rotation]`. `bbox` is `[x, y, width, height]`: the axis-aligned bounds of the box. `score` is the `instance_score` of the row. `class` is the class name from the `class_names` of the output schema, in place of `category_id`, or null for a row with the `class_index` -1. The consumer maps the name to the category id of its data set. A class index plus 1 is not a COCO category id ([Object decode](../model-sidecars/post/object/decode.md#authoring-guidance); skellytracker ADR-2RWC). |

Each position and each size in `boxes.jsonl` and `keypoints.jsonl` is in source-image pixels ([Graph](graph.md#behaviour) item 3). The tap does not clip a box or a point, so a value can be negative or outside the image ([ADR-1N01](decisions/entries/1N01-timing-and-tap-files-are-a-stable-contract.md)).

Each line of `boxes.jsonl` and `keypoints.jsonl` is one present row. An image with no present row has no line. Each such line has the keys `image_id`, `frame_index`, `camera_id` and `row`. `row` is the row index of the line, in `[0, I)`. The lines of one image are in ascending `row` order. The images are in the order of the image list. A padding row has no line. Each line of `flag.jsonl` has the keys `image_id`, `frame_index`, `camera_id` and `flag`.

The fields of `tap.json`:

| Field | Description |
|-------|-------------|
| `schema` | `skellytracker.tap/1`. |
| `skellytracker_version` | The version of skellytracker that wrote the tap. |
| `run_id` | The id of the run that wrote the tap. |
| `port` | The port reference of the tap. |
| `port_type` | The port type of the tap port. |
| `point_names` | The point names of a `keypoints` port, else null. |
| `class_names` | The class names of a `boxes` port, as the output schema gives them, else null. |
| `geometry` | The geometry of a `keypoints` port, else null. |
| `upstream_sha256` | The SHA-256 of the canonical JSON ([Timing](timing.md#behaviour) item 5) of the list of the resolved configs of the tapped node and of each node upstream of it, also through `@prev` inputs, sorted by node id. A resolved config is the item of the node in `PipelineConfig.model_dump(mode="json")`, without its `description` (skellytracker ADR-2RWC). |
| `nodes` | The node items of the timing header ([Timing](timing.md#fields)) of the tapped node and its upstream nodes, each with `artifact_sha256`. |
| `image_list_sha256` | The hash of the image list ([Timing](timing.md#behaviour) item 6), or null. |
| `camera_ids` | The camera ids of the run. |
| `running_mode` | The running mode of the run. |
| `pipeline_sha256` | The `pipeline_sha256` of the run ([Timing](timing.md#behaviour) item 5). It is information only. |
| `record_count` | The number of JSONL lines. |
| `external_source` | Optional. The name of the source of a `boxes` tap that no run made, for example `coco-val2017-ground-truth`. A run does not write this key ([ADR-0N3Y](decisions/entries/0N3Y-boxes-from-outside-a-run.md)). |

## Behaviour

1. The run parameter tap folder gives the folder of the taps. Each tap has one sub-folder with its name. There is no default folder in the repository (skellytracker ADR-Q59W item 5).
2. **Record.** A `record` tap refuses a sub-folder that exists and is not empty. It writes the value of its port on each frame. It writes `tap.json` last: to a temporary file, then a rename. A sub-folder with no `tap.json` holds a partial record. After the first frame, a run with a `record` tap refuses `set_params`, so the params of a record do not change during the record ([Running](running.md#behaviour) item 11; skellytracker ADR-N5BM). Before the first frame, `set_params` can still change them. The `upstream_sha256` and the `pipeline_sha256` of `tap.json` are thus those of the config at the close of the tap ([ADR-NS7J](decisions/entries/NS7J-set-params-with-the-timing-header-and-the-taps.md)).
3. **Replay.** A `replay` tap reads the value of its port from its files. Each line fills the row that its `row` gives. Each other row is a padding row. A `keypoints` or `boxes` line gives the `instance_score` of its row from its `score`. A `keypoints` line gives the `raw_score` of its row from its `raw_score`. A `keypoints` line gives the `side` of its row from its `side`, and the `track_ids` value of its row from its `track_id`. A line with no `side` key gives -1. A line with no `track_id` key gives -1. A `flag` line gives the flag of its frame and camera. A `boxes` line gets its box from its `box`, and its `class_index` from its `class` and the `class_names` of the output schema of the port (`V-pipeline.taps-7`). A null `class` gives -1. A port whose node is an instance source has its present rows first ([Graph](graph.md#behaviour) item 8), so its lines have the rows `0` to `n - 1`. A port of a fan-out child can have a padding row before a present row (`V-pipeline.taps-6`). The node of that port and its upstream nodes do not run when nothing else uses them ([Running](running.md#behaviour)).
4. **Match.** A replay compares `tap.json` with the run. These fields must agree: `schema`, `port`, `port_type`, `upstream_sha256`, `image_list_sha256`, `camera_ids`, `running_mode`, and the `sidecar_sha256`, the `artifact_sha256` and the `used_ep` of each node item (`V-pipeline.taps-3`). The device is information only. The pipeline file can differ, so `pipeline_sha256` is information only. The tap has no hash of its data files. The run makes this comparison at its start. A run with a `replay` tap refuses a `set_params` call for the node of the replayed port and for each node upstream of it, also before the first frame, because the data of the tap comes from the params of the record ([`V-pipeline.running-10`](running.md#validation-rules); [ADR-NS7J](decisions/entries/NS7J-set-params-with-the-timing-header-and-the-taps.md)).

   **Boxes from outside a run.** A program that is not a run can write a `boxes` tap, for example from hand-labelled boxes. Its `tap.json` gives the true source in `external_source` (`V-pipeline.taps-8`). For such a tap, the replay compares only `schema`, `port`, `port_type`, `image_list_sha256`, `camera_ids` and `running_mode`, because no model of the run made the boxes. `tap.json` needs no other key. The replay still checks each line. The replay cannot check that the name is true. The node item of the replayed node gets the name in its `external_source` ([Timing](timing.md#fields)), in the timing header and in the `tap.json` of each `record` tap downstream. A replay refuses a tap with such a node item (`V-pipeline.taps-3`), because its values come from boxes that the models of the file did not make ([ADR-0N3Y](decisions/entries/0N3Y-boxes-from-outside-a-run.md)).

5. **No video replay yet.** A replay refuses a tap with `image_list_sha256: null`. Thus only a tap of the COCO input form can be replayed in this version.
6. In the COCO input form, `image_id` comes from the COCO file ([Timing](timing.md#behaviour) item 6). For video, `image_id` is `frame_index × n_cameras + camera_index`. `camera_index` is the position of the camera id in the camera ids of the run.
7. The tap files of dataset images must not be committed to a repository (skellytracker ADR-Q59W item 5).
8. **Versions.** The number at the end of `schema` changes only with a breaking change. A breaking change removes or renames a key, or changes the type, the unit or the meaning of a key. A change that only adds a key keeps the number. A reader must ignore a key that it does not know, and it must refuse a number that it does not know ([ADR-1N01](decisions/entries/1N01-timing-and-tap-files-are-a-stable-contract.md)).

## Validation rules

- [ ] `V-pipeline.taps-1` Each tap must name an existing node and an output port of the type of that node, with no `@prev`. The frame port `frame.image` must not be a tap port. Each tap name must be a name and must be unique in the file. A tap port has the type `boxes`, `keypoints` or `flag`. No tap reads an image, because `frame.image` is the only image port (skellytracker ADR-9HTX item 4).
- [ ] `V-pipeline.taps-2` A run of a file with a tap must have a tap folder.
- [ ] `V-pipeline.taps-3` A replay must refuse a tap with no `tap.json`, a tap with `image_list_sha256: null`, a tap with a node item whose `external_source` is not null, and a tap whose `tap.json` does not agree with the run in a field of [Behaviour](#behaviour) item 4.
- [ ] `V-pipeline.taps-4` The files of a replay tap must cover each frame and each camera of the run. A replay of a `flag` port must have exactly one line for each frame and each camera, with `flag` true or false, because a flag is never empty.
- [ ] `V-pipeline.taps-5` A record tap must refuse a sub-folder that exists and is not empty.
- [ ] `V-pipeline.taps-6` A replay must refuse a line whose `row` is not an integer in `[0, I)`, and a `row` that occurs twice for one image. For a port whose node is an instance source, it must also refuse the lines of an image whose `row` values are not `0` to `n - 1`, with `n` the number of lines of that image.
- [ ] `V-pipeline.taps-7` A replay must refuse a `boxes` line whose `class` is not null and is not a name of the `class_names` of the output schema of the port.
- [ ] `V-pipeline.taps-8` A replay must refuse a tap whose `external_source` is not null and is not a string with at least one character that is not a space, and a tap with an `external_source` whose port does not have the type `boxes`.

## Implementer guidance

- The reference model checks `V-pipeline.taps-1` in `check_structure`. (skellytracker `tracker-pipelines/reference/pipeline_config.py`)
- A `replay` tap takes the place of the old `precomputed` detector (skellytracker ADR-7NY2 item 13).
- The first draft compared a hash of the whole pipeline file. A replay config always differs from its record config, because it has the `replay` tap. `upstream_sha256` holds only the nodes that make the tapped value.

## Authoring guidance

- To test a pose model with boxes from outside a run, write `tap.json` and `boxes.jsonl`, and replay them on the `boxes` port of the detector node. That node does not run, but the file must have it. Set its `max_instances` to at least the largest number of boxes of one image, because the replay refuses each other row (`V-pipeline.taps-6`).
- To measure one inference node, replay its upstream outputs ([Timing](timing.md#authoring-guidance); skellytracker ADR-Q59W item 4).

## Examples

The example [`yolox-rtmw-measured`](examples/yolox-rtmw-measured.pipeline.yaml) records the boxes and the keypoints of a benchmark run.

```yaml
instrumentation:
  taps:
    - {action: replay, port: person.boxes, name: person-boxes}
    - {action: record, port: wholebody.keypoints, name: wholebody-keypoints}
```
