# Implementer guide

This guide tells a repository how to test its code against the specs of skellyspecs
([ADR-GWF3](decisions/entries/GWF3-one-conformance-process-for-each-implementer.md)). It is normative
for each repository that implements a spec of this repository.

## The rule

A repository reads the data of skellyspecs and runs its suites. It never imports the Python code of
skellyspecs. skellyspecs never names the code of a repository in a test.

```text
the tests of the repository            skellyspecs, exported at the pinned commit
---------------------------            ------------------------------------------
test_skellyspecs.py  ----- starts ---> tools/run_conformance.py
(the launcher)                              | starts pytest in a new process
                                            v
adapter  <----------- imports -------- <module>/tests/conformance/
   | imports                           (the suite: inputs, expected values, checks)
   v
the package code
```

## The parts

| Part | Place | Job |
|---|---|---|
| Suite | `<module>/tests/conformance/` of skellyspecs | It holds each input, each expected value and each check |
| Adapter | the tests of the repository | It calls the package code and returns plain data. It holds no expected value |
| Configuration | `[tool.skellyspecs]` in `pyproject.toml` of the repository | The pin and the list of the suites |
| Expected results | the tests of the repository | It lists each test that does not pass, with the reason |
| Launcher | the tests of the repository, `test_skellyspecs.py` | It exports the pinned commit and starts the runner. It is a copy of [`tools/conformance_launcher.py`](tools/conformance_launcher.py) |
| Runner | [`tools/run_conformance.py`](tools/run_conformance.py) of skellyspecs | It runs a suite and compares the results with the expected results |

## Rules for a repository

1. Pin a full commit SHA of skellyspecs as the default. Give a suite its own `commit` when its format
   must stay at another commit. Give the pipelines and the sidecars the same commit: a pipeline file
   names the hash of a sidecar. Write a pin only in `[tool.skellyspecs]`.
2. Move the pin of a format when the repository takes a change of that format, in the commit that
   changes the code.
3. Declare the version that the repository writes and the majors that it reads, for each format. Declare
   only what the code does.
4. Do not import a module of skellyspecs. Do not put a folder of skellyspecs on `sys.path`. A test
   can read a data file, for example a YAML, TOML or JSON file. A script can start a tool of
   skellyspecs as a command.
5. Do not copy a test, a vector or an expected value from skellyspecs. When a check is missing, add
   it to the suite.
6. Copy the launcher with no change. The runner fails when the copy differs from the launcher of the
   default pin.
7. Write one adapter for each implementation. When a repository has two functions for one section,
   it has two adapters and two suites with the same `path`.
8. Give each test that does not pass a row in the expected results, with its reason. A test with no
   row must pass.
9. Run each suite in CI. The launcher fails in CI when it cannot find a pinned commit. On a
   developer system it skips.

## Configuration

```toml
[tool.skellyspecs]
repository = "https://github.com/domisjustanumber/skellyspecs"
commit = "<full SHA>"                            # the default pin, also of the runner

[[tool.skellyspecs.suite]]
name = "model-sidecars"                          # a unique name
path = "model-sidecars/tests/conformance"        # a suite of the next table
adapter = "package.tests.spec_adapter"           # an importable module of the repository
expected = "package/tests/spec_expected.toml"    # optional
pytest_args = ["-k", "pre.resize.fit"]           # optional: run a part of the suite
commit = "<full SHA>"                            # optional: the pin of this suite

[[tool.skellyspecs.format]]
id = "tracker-pipelines"                         # an id of formats.toml
writes = "2.0.0-alpha.1"                         # the version that the code writes
reads = [2]                                      # the majors that the code reads
written_in = ["package/pipelines/a.yaml"]        # optional: the files whose text holds that version
```

[`tools/format_declarations.py`](tools/format_declarations.py) lists the checks of the declarations.
Their rules are in [File format versions](README.md#file-format-versions-normative).

The file of the expected results has one table for each row. The first row that matches a test
applies. `*` matches any text. A row that matches no test is an error, so an old row cannot stay.

```toml
[[result]]
test = "test_vector[pre.resize.stretch:*"
outcome = "skip"                                 # pass, fail or skip
reason = "The package has no code for this section."
```

## The suites and their adapter functions

A test is skipped when the adapter does not have a function, or when the function raises
`NotImplementedError`. This is the rule for a method of `TakeWriter` of `recording-files` too: the class has
the method, and the method raises `NotImplementedError`. A refusal of the package is a `ValueError` with the rule ID in its message.

| Suite | Adapter functions | The repository also needs |
|---|---|---|
| `model-sidecars/tests/conformance` | `run_case(section, case)`, `failed_rules(sidecar, path)`, `resolve_sidecar(path, root)`, `load_sidecar(path, root)`, `landmark_schema_folder()` | `numpy`, `pyyaml` |
| `tracker-pipelines/tests/conformance` | `run_case(section, case)`, `pipeline_config_schema()`, `pipeline_schema_file()`, `pipeline_versions()` | `numpy`, `pyyaml` |
| `certify-reports/tests/conformance` | `certify_templates()`, `certify_reason_codes()`, `certify_reports()` | nothing |
| `recording-files/tests/conformance` | [The test adapter](recording-files/conformance.md#the-test-adapter) | PyAV, `numpy`, `pyarrow` |

- `case` of `run_case` has the keys `id`, `function`, `params` and `input` of the vector file. The
  function returns the form of `expect`, as plain data or NumPy values. The suite rounds the result
  and compares it.
- `failed_rules` returns the ID of each rule that the sidecar breaks. `path` is the path under the
  sidecar root, or `None`.
- Each folder and each file is a `pathlib.Path`.
- `certify_reports` returns module reports, each as the `dict` that `certify()` of the package gives.
  Make them with the real report code of the package on stand-ins of the hardware, and give at least one
  run with a check that passed and one run with a check that failed with facts.
  [`tools/check_certify_report.py`](tools/check_certify_report.py) lists the rules that the suite checks.
- `certify_reason_codes` returns each reason code and each notice code that the package can write. The
  common codes are not necessary.

Each suite needs `pytest`.

## Procedures

### Add a repository

1. Add `[tool.skellyspecs]` with the pin and the suites to `pyproject.toml`.
2. Write the adapter.
3. Copy `tools/conformance_launcher.py` to `test_skellyspecs.py` in the tests of the repository.
4. Run `pytest <path>/test_skellyspecs.py`. The output lists each test that does not agree.
5. Correct the code, or add a row with a reason.
6. In CI, run `python <path>/test_skellyspecs.py fetch` before the tests. It gets only the pinned
   commits, into `.skellyspecs/`. No test uses the network.
7. Add the repository to [the table of the state](#the-state-of-each-repository).

### Change what the code writes

A field, a value or a rule of a file format changes in skellyspecs first.

1. Change the spec, its suite and its version in skellyspecs ([File format versions](README.md#file-format-versions-normative)).
   Land that commit.
2. In the repository, change the code, the pin, `writes` and `reads` in one commit
   ([Move the pin of a format](#move-the-pin-of-a-format)).

When a suite does not see the change, add the check to the suite in step 1. A code change that makes a
suite fail, with no spec change, is a defect of the code.

### Move the pin of a format

1. Change `commit` of the suite. For the default pin, change `commit` of `[tool.skellyspecs]` and copy
   the launcher again.
2. Give a suite that must not move its own `commit`.
3. Run the suites. Correct the code, or change the rows.
4. Change `writes` and `reads` when the code writes or reads another version.

### Read an old major after a break

1. Keep the suite of the old major. Set its `commit` to the tag commit of the last version of that
   major, for example of `recording-files/v2.3.0`. Its adapter gives only the reader.
2. Add a suite for the new major at a newer commit.
3. To drop the old major, delete its suite and its number in `reads`, in a new major version of the
   program.

### Test a spec change that is not committed

Run the runner of the skellyspecs checkout in the environment of the repository:
`python ../skellyspecs/tools/run_conformance.py --project . <suite>`.

### Add a suite

1. Put the tests in `<module>/tests/conformance/`. Import the fixture `adapter` of
   [`tools/conformance_suite.py`](tools/conformance_suite.py) in its `conftest.py`.
2. Give each test function a name that is unique in the suite.
3. Import only the standard library, `pytest`, the modules of `tools/` and the packages of the table.
4. Add the suite to the table.

## The state of each repository

| Repository | Suites | Not done |
|---|---|---|
| skellytracker | `model-sidecars` (two adapters), `tracker-pipelines`, `certify-reports` | The exporter tools `intake_gate.py` and `sidecar_trace_package.py` and their three test files import tools of skellyspecs ([open work](decisions/open-work.md)) |
| OpenMMLab-Exporter | none | Nothing. It writes `model-sidecars`, and skellytracker is its host |
| skellycam | `recording-files` (the writer, at an older pin), `certify-reports`, on the branch `dom/native-jpeg-next` | The reader. The suite of `recording-files` still has tests that skellycam expects to fail |
| freemocap | `certify-reports`, `recording-files` (the annotated videos, SFT-742) | The other files that it writes for `recording-files`: the processing info JSON and the Parquet descriptor have the old integer `schema_version`. The reader. The check of the release set |
| skellysync | none | `recording-files` |
| Blender addon | none | `recording-files`. It reads only take manifests now |
| skellycertify | none | There is no suite for a program that reads a certify report |
| skellyforge | none | It implements no spec of this repository |
