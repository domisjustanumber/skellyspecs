# GWF3 — One conformance process for each repository that implements a spec

**Status:** accepted, 2026-12-23 (user; an agent chose the details, and the user accepted them).

## Decision

1. **The rule.** A repository reads the data of skellyspecs and runs its suites. It never imports
   the Python code of skellyspecs. A suite reaches the code of a repository only through its adapter.
2. **One home.** The process is in this repository only: [`implementer-guide.md`](../../implementer-guide.md)
   holds the rules, and `tools/` holds the runner and the launcher. The agents and ADR kit holds no part of it.
3. **The runner comes from the default pin.** The launcher of a repository exports each pinned
   commit and starts `tools/run_conformance.py` of the default pin. The launcher is the one file that a
   repository copies. The runner fails when the copy differs.
4. **The pins.** `[tool.skellyspecs]` of `pyproject.toml` holds the default pin and the list of the
   suites. A suite can have its own `commit`, because the formats change at different times. A
   repository moves a pin when it takes a change of that format. A pin in a workflow, in `kit.toml` or
   in a test goes.
5. **Expected results.** Each repository lists the tests that do not pass, with a reason. A result
   that is not listed is a failure, also a pass where the list says `fail`.
6. **New suites.** `model-sidecars/`, `tracker-pipelines/` and `certify-reports/` get a suite in
   `tests/conformance/`. Their checks come from the tests of skellytracker and from the two
   `certify-templates.yml` workflows. The suite of `recording-files/` keeps its seam
   ([ADR-K4Y1](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/recording-files/decisions/entries/K4Y1-test-adapter-seam-choices.md)).
7. **`verified_against` is a record.** It tells which implementations agreed when the vectors landed.
   No test of a repository reads it. The expected results of the repository are the current state.

8. **Declarations.** `[[tool.skellyspecs.format]]` gives the version that the repository writes and the
   majors that it reads (item 15 of [ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md)). The
   launcher checks them with `tools/format_declarations.py`. A newer version of a format is a warning.

## Reason

- One pin for all formats makes skellycam take each change of the recording files when it needs a
  change of the certify report. This occurred: the first form of this entry had one pin, and a recording
  test failed.
- The tests of skellytracker put `tools/` and `tools/tests/` of this repository on `sys.path` and
  imported private helpers. A rename here broke the tests there. The user did not intend an import.
- skellycam already ran a suite through an adapter at a pinned commit. This entry makes that way the
  one way.
- A runner that comes from the pinned commit cannot differ from the suites that it runs.
- The kit is no home for the process. Its test refuses the name of this repository in a kit text, and
  skellysync, skellyforge and the Blender addon do not use the kit.

## Consequences

- The environment of a repository needs the packages that a suite imports. The guide lists them.
- A spec change does not break a repository before the repository moves its pin.
- A check that runs on the package only stays in the package.

## Evidence

The suites ran against skellytracker at `bfa18c86` with its new adapter, on Windows with Python
3.13.18: `model-sidecars` 333 pass and 24 skip, the old resize functions 30 pass, 4 fail and 41 skip,
`tracker-pipelines` 150 pass, `certify-reports` 1 pass. Each skip and each failure has a row. The 12
numeric cases of `pre.resize.stretch` ran against package code for the first time, and all passed.

## Alternatives rejected

- skellyspecs as an installed package: each repository gets a dependency on it, and the user does not
  want an import.
- Example tests that each repository copies: the copies drift apart.
- The runner in the kit: see Reason.
- The removal of `verified_against`: the vector tools and the contribution steps use it.

## Open work

See [open-work.md](../open-work.md).

_Edited 2026-12-23 (this branch): link repair._
