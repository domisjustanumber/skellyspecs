# 71ZK — The steps of a spec change: which repository does each step

**Status:** accepted, 2026-12-02 (user: "yes to all" to the split and to the rule on names, in the session of this repository; an agent wrote the restatements, and items 3 to 8 apply item 1).

## Decision

The four skills, the model addition workflow and the exporter guide came from skellytracker
([ADR-4W0X](4W0X-import-of-the-two-skellytracker-specs.md),
[ADR-NRH7](NRH7-import-of-the-exporter-guide.md)). Their steps were written for one repository.

1. **The split.** A step that runs the skellytracker package is a step of skellytracker. A step
   that reads or changes only spec text, vectors, bundles or records is a step of this repository.
   The hand-over folder `intakes/` stays in skellytracker.
2. **Names stay.** The text work for this split renames no heading and no file of
   `model-sidecars/`, `tracker-pipelines/` and `exporter-guide/`. skellytracker links to them with
   relative links and checks each heading.
3. **The session of this repository** does these steps: `list`, `verify` and `record` of
   `tools/intake_bundle.py`, the review of a bundle, the `proposed` entry, the decision question,
   the content commit and the non-spec commit of a landing, the copy of an example, `land`,
   `fill` and `--check` of `tools/make_vectors.py`, `tools/make_pipeline_schema.py` and
   `tools/sidecar_refs.py`.
4. **The session of skellytracker** does these steps: the response files of a bundle, `verify`
   of its `tools/intake_gate.py` for a bundle with a pipeline file or a patch, `batch`, the
   acceptance gate, the copy of a landed sidecar and of the parity reference files into the
   package, the implementation of a section or a node, its `tools/run_checks.py` and the move of
   its pin.
5. **Two commits.** A landing has two commits. The first is the spec commit here: the text, the
   vectors and the record. The second is in skellytracker: the pin, with the package sidecar or
   the code.
6. **The checks before a commit here** are `uv run --group golden --group specs pytest`. They
   replace `tools/run_checks.py` in each step of this repository.
7. **The trace tool.** `tools/sidecar_trace_package.py` stays in skellytracker, because it needs
   the resolver of the package. Its commands `matrix`, `impact` and `examples` read this checkout,
   and `matrix` writes `model-sidecars/TRACEABILITY.md` here. The session of this repository runs
   them from the root of this repository:
   `uv run --project ../skellytracker --no-sync python -B ../skellytracker/tools/sidecar_trace_package.py <command>`.
8. **The STE token tool.** `tools/check_ste_tokens.py` and its test move here from skellytracker
   commit `1127abf1a40618d1be0b7f6cdc715fb4a6e0b814`. The tool reads only git and Markdown, and a rewording commit of spec text is
   made here.
9. **The checkouts of an exporter.** `../freemocap/skellyspecs` is on the branch `main`. The
   commit of the spec text is the commit of that checkout. `../freemocap/skellytracker` stays on
   its working branch `dom/sidecars-pipelines-jpegs` until the upstream PR merges. Then its
   branch is `development`.

## Reason

- No tool, test or reference module of this repository imports a package of another repository
  ([ADR-YYP7](YYP7-skellyspecs-one-repository-for-the-specs.md) item 3). The split follows that
  line: each step is where its code is.
- A spec change lands here first, and a program then moves its pin. So the checks of the package
  cannot block a spec commit.
- The session of skellytracker gave the same split as its first position, and it gave the list of
  items 3 and 4.

## Evidence

- `matrix --check` in the form of item 7, run from the root of this repository, gives
  "TRACEABILITY.md is current".
- `tools/check_ste_tokens.py` imports only the standard library. Its 101 tests pass here.
- The session of skellytracker reports: `verify` of its `tools/intake_gate.py` adds a finding to
  `verify` of `tools/intake_bundle.py` only for a bundle with a pipeline file or a patch.

## Open work

[open-work.md](../open-work.md)
