# D1JC — A landmark schema of the user root wins over the package file with the same name

**Status:** absorbed into [`landmark-schema.md#behaviour`](../../post/keypoint/landmark-schema.md#behaviour), 2026-12-23 (was accepted, 2026-12-23 (user)).

## Decision

1. When the package root and the user root each have a landmark schema file for a name, the registry uses the
   file of the user root. This replaces the error for a name in two files (skellytracker ADR-23F5).
2. `V-post.keypoint.landmark_schema-4` goes. Its number stays unused.
3. Choice of the agent: a file that breaks a rule is an error only for the sidecars that name its schema. The
   registry does not use the package file in its place.
4. The spec version stays `2.0.0-alpha.1`: no program release wrote it yet.

## Reason

- User: "if the user adds something, it should probably take priority over the built-in, as the user will be
  adding it on top of the defaults".
- Item 2: `name` equals the file name, so one root cannot hold two files for a name. With item 1, the rule
  can never fail.
- Item 3: a silent use of the package file hides the fault from the user who added the file.

## Consequences

- A user file also changes the schema of a package model that names it. `V-post.keypoint.schema-10` and `-11`
  still apply, so a file with other points or another order makes that model fail to load.
- A model of the package keeps its own rule: a user sidecar cannot take its place
  ([Identity](../../common/identity.md)).
