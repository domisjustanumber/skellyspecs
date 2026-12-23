# 1P7G — A host needs no copy of the sidecar normalizer

**Status:** accepted, 2026-12-23 (user).

## Decision

1. `model-sidecars/reference/sidecar_normalize.py` serves the trace tool of this repository. A host needs no
   copy of it, and a host copy does not have to be equal to it. This replaces the last two sentences of
   item 8 of [ADR-YYP7](YYP7-skellyspecs-one-repository-for-the-specs.md). The other rules of that item stay.
2. The `selectors` of a section file stay the condition for the section. A host writes its capability check
   from them, in the form that it wants.

## Reason

- skellytracker replaced its copy by one function with three conditions: one for each spec section that it
  does not run. It uses no selector at run time.
- The rule kept the capability check and the trace tool equal. With no second user of the code, it only
  added a copy and a test.

## Consequences

- No test compares the conditions of skellytracker with the `selectors`. A change of a selector of a section
  that skellytracker does not run needs the same change in its `unimplemented_sections`.
