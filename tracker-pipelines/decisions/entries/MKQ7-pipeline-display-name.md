# MKQ7 — A pipeline file has an optional `name` for people

**Status:** absorbed into [`file.md#fields`](../../file.md#fields), [`file.md#authoring-guidance`](../../file.md#authoring-guidance), [`timing.md#behaviour`](../../timing.md#behaviour), 2026-12-22 (absorb at landing). It was accepted on 2026-12-22 (user).

## Decision

1. A pipeline file has the optional top-level key `name`: the name of the pipeline for people, on one
   line. The default is empty.
2. A host shows `name` in a list of pipelines. It shows `pipeline_id` when `name` is empty.
3. `name` is not a part of the key of the pipeline, and `pipeline_sha256` does not hash it.

## Reason

- A menu of FreeMoCap showed the word "Experimental" for a pipeline, because the file had no name for
  people. The user: "it must say what the pipeline is called (RF-DETR+RTMW) as pulled from the pipeline
  file".
- A `pipeline_id` has only lowercase letters, digits, `_` and `-`, so it cannot hold `RF-DETR+RTMW`.

## Consequences

- A host that does not know `name` refuses a file that has it, because an unknown key is an error.
  A file with `name` thus writes `schema_version: "2.0.0-alpha.2"`.
- A file with no `name` stays valid.

## Alternatives rejected

- **A name from the sidecars of the nodes.** The `display_name` of each model gives
  "RF-DETR + RTMW WholeBody". Two pipelines with the same models then have the same name.
- **A required key.** Each existing file would stop loading.
