# 3T7M — A published change of the draft gets a new pre-release number

**Status:** absorbed into [`SPEC.md#3-versioning`](../../SPEC.md#3-versioning),
[`README.md#versioning-normative`](../../README.md#versioning-normative), 2026-12-28 (local commit; was accepted, 2026-12-28 (user)).

## Decision

1. The take folder has the version `2.0.0-alpha.2`. It holds the changes of
   [ADR-J3Y3](J3Y3-h264-camera-files-one-rule-for-two-forms.md),
   [ADR-MZ9S](MZ9S-the-first-table-value-of-an-annotated-jpeg-can-be-8.md),
   [ADR-GAZ1](GAZ1-a-repaired-camera-file-gets-its-index.md) and
   [ADR-3YWS](3YWS-the-measured-rate-is-in-the-head-of-a-camera-file.md). These entries left the version open.
2. Each published draft that changes a rule of the files adds 1 to `N` of `2.0.0-alpha.N`. A draft is
   published when it is on a branch of the public repository. This replaces the rule of SFF-710 that `N`
   stays 1 until an external review.

## Reason

Programs already write files of the published draft. With one number for two sets of rules, a person cannot
tell which rules a file follows.

## Consequences

- The writer of each program writes `2.0.0-alpha.2` from the commit that moves its pin.
- A reader reads the two numbers in the same way (SFF-891).
- The repair rule of ADR-GAZ1 is published before its review. It stays provisional.

## Open work

None.
