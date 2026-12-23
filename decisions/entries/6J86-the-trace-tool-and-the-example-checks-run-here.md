# 6J86 — The trace tool and the checks of the examples run in this repository

**Status:** accepted, 2026-12-23 (user: approval of the change of the review of 2026-12-23; an agent chose items 2 to 4).
It stays accepted: no absorb document says that item 7 of ADR-71ZK and item 9 of ADR-4W0X end.

## Decision

1. This entry replaces item 7 of [ADR-71ZK](71ZK-step-split-between-skellyspecs-and-skellytracker.md)
   and item 9 of [ADR-4W0X](4W0X-import-of-the-two-skellytracker-specs.md). Their other items do not
   change. This repository runs `matrix`, `impact` and `examples` of `tools/sidecar_trace.py` itself,
   with no code of skellytracker. The docstring of [`sidecar_trace.py`](../../tools/sidecar_trace.py) gives the commands.
2. [`sidecar_resolve.py`](../../tools/sidecar_resolve.py) resolves each `$ref` by the rules of
   [File composition](../../model-sidecars/format/composition.md). It is a tool of this repository.
   It is not an implementation for other repositories.
3. The matrix holds only the examples of this repository. `sidecar_trace.py` has no resolver argument and no package
   root, and `TRACEABILITY.md` has no Root column.
4. `uv run --group specs pytest` fails when `TRACEABILITY.md` is not up to date. It also runs
   `test_sidecar_examples.py` of the conformance suite with the resolver of item 2. The check of the rules
   (`load_sidecar`) stays a check of an implementation, so it skips here.

## Reason

- The trace tool and the example checks needed skellytracker only to follow `$ref`. A bad example or
  a stale matrix was visible only in another repository.
- A repository must not import the Python code of this one
  ([ADR-GWF3](GWF3-one-conformance-process-for-each-implementer.md) item 1). A resolver argument needs such an import.

## Consequences

- The matrix no longer says which examples skellytracker also ships (`example, package`), and the
  tool no longer compares the bytes of the two files. Only skellytracker used the two, in
  `test_package_traceability.py`. A check of the package copies is a check of skellytracker.
- A skellytracker branch that has the entry point `sidecar_trace_package.py` deletes it, with its test
  file and its step in `tools/run_checks.py`, when it moves its pin past this entry.

## Evidence

- The new matrix is equal to the old one, except for the Root column.
- `test_sidecar_examples.py` with the new resolver: each test passes, except the two skips of item 4.

## Alternatives rejected

- **A package root that skellytracker can still give.** The committed file then differs from the
  file that skellytracker makes.
- **The Root column as a hand-written list.** Nothing here can check it.
