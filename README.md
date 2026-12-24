# skellyspecs

The freemocap programs give files to each other. skellycam records a take, and freemocap opens it. An
exporter describes a model, and skellytracker runs it. This repository says exactly what is in each of
these files, so that the programs agree and a new program can join from the text alone.

- **It holds specs and tests.** It is not a package. A program must not import it
  ([ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md)).
- **The spec changes first.** A change of a file format merges here. Then each program changes its code.
- **Each format has its own version.** A new version of one format does not change the others.
- **Most formats are still drafts.** Only the certify report format has a released version.
  [`formats.toml`](formats.toml) gives the current version of each format.

## Start here

| You want to | Read |
|---|---|
| Know what a file holds | The spec in [The specs](#the-specs) |
| Read or write one of these files in your program | The spec, then the [implementer guide](implementer-guide.md) |
| Export a model to ONNX for skellytracker | [Model exporters](#model-exporters), then the [exporter guide](exporter-guide/README.md) |
| Add a finished model or a pipeline | [Add a model](#add-a-model) or [Add a pipeline or a node type](#add-a-pipeline-or-a-node-type) |
| Change a format | [Change a format](#change-a-format), then [CONTRIBUTING.md](CONTRIBUTING.md) |
| Work on this repository, as a person or an agent | [AGENTS.md](AGENTS.md) and [Development](#development) |

## The specs

| Spec | The file | Written by | Read by |
|---|---|---|---|
| [`recording-files/`](recording-files/README.md) | The **take folder** of one recording: the videos, the audio, the timing files and the results | skellycam, freemocap, skellysync | The same programs, the Blender addon |
| [`model-sidecars/`](model-sidecars/README.md) | A **sidecar**: a YAML file beside an ONNX model that tells how to run it | The exporters, skellytracker | skellytracker |
| [`tracker-pipelines/`](tracker-pipelines/README.md) | A **pipeline**: a YAML file that connects models and other steps (**nodes**) into one graph | skellytracker | skellytracker |
| [`certify-reports/`](certify-reports/README.md) | A **certify report**: the result of the self-test of a program on one computer | skellytracker, skellycam, freemocap | skellycertify |

The table shows the planned programs also. The
[state of each repository](implementer-guide.md#the-state-of-each-repository) shows what each one tests now.

Two more folders are not specs of a file: [`exporter-guide/`](exporter-guide/README.md) tells how to build
a model exporter, and [`research/`](research/README.md) holds research notes. Each folder has its own rules
in `AGENTS.md` and its own `decisions/`, which gives the reason for each rule.

### What a spec holds

The sidecar spec and the pipeline spec hold these parts:

| Part | Use |
|---|---|
| Rules | They say what a valid file is. Each rule has an ID, for example `V-pipeline.file-1`. |
| Examples | Complete files that you can copy from |
| Reference programs | Small Python versions of each calculation, to compare your code with |
| Test vectors | An input and its correct result, for example an image size and the resize that it must give |
| Conformance tests | They run the code of a program on the vectors and compare the results |

Many errors of skellytracker start with the ID of a rule. Search this repository for the ID to find the rule.
Each file gives the version of its format. skellytracker refuses a file with a version that it does not read.

## How a program uses a spec

A program **pins** one commit of this repository: it names the exact commit that its tests use. The
shared tests are here, so each program passes the same tests. The program gives only an **adapter**: a small
file that connects the shared tests to its code. CI of the program runs them.

![How a program uses a spec, with one column for the program and one for skellyspecs. The test launcher of the program gets the pinned commit and starts the shared tests of skellyspecs. The shared tests read the test data, which holds the inputs and the expected values. They import the adapter of the program. The adapter imports the package code and holds no expected value. The package code knows nothing of the tests.](images/use-a-spec.svg)

The program must not import this repository. A program with no pin and no adapter has no proof that it
follows a spec. The [implementer guide](implementer-guide.md) gives the steps and the rules.

## How a change is made

Each diagram shows if a step is for the contributor or for the maintainer. The maintainer steps include
the steps of a session that works for the maintainer. When a diagram has steps in more than one
repository, each repository has its own column. "Approve the CI run" applies only until the contributor
has one merged PR in that repository.

### Change a format

The label `direction-ok` means that a PR is worth its work. Wait for it before you open the PR.
The merge is the acceptance. [CONTRIBUTING.md](CONTRIBUTING.md) gives each step.

![The steps to change a format, with one column for the contributor and one for the maintainer. 1. The contributor opens a Spec change issue. 2. The maintainer adds the label direction-ok, or asks, or closes the issue with the reason. 3. The contributor opens a PR to skellyspecs with the text, the decision, the changelog and the test. 4. The maintainer approves the CI run. 5. The maintainer reviews and merges. 6. The maintainer moves the pin in each program and changes its code in the same PR.](images/change-a-format.svg)

This table gives the spec and the code for a change that skellytracker uses. The code paths are in
`skellytracker/core/` of the skellytracker repository.

| You want to add | Spec to change | Code to change after the merge |
|---|---|---|
| A node type, or a setting of a node | [`tracker-pipelines/nodes/`](tracker-pipelines/nodes) | `pipelines/` |
| A step before the model, for example a new resize | [`model-sidecars/pre/`](model-sidecars/pre) | `detectors/processing/pre/` |
| A new way to read the output of a model | [`model-sidecars/post/`](model-sidecars/post) | `detectors/processing/post/` |

A new sidecar field also needs a change in `model_spec/`, which reads and checks the file.

### Add a model

A model goes to skellytracker, not to this repository. It comes here only when the spec cannot describe
it. [Submit your work](model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-model) gives
each step.

![The steps to add a model, with one column each for the exporter, skellyspecs and skellytracker. 1. The contributor fills in the intake, which compares the model with the spec. With no gap, step 6 is next. With a gap: 2. The contributor opens an issue in skellyspecs. 3. The maintainer adds the label direction-ok. 4. The contributor opens a spec PR. 5. The maintainer approves the CI run, reviews and merges, then moves the pin in skellytracker and adds the code for the change. 6. The contributor makes the sidecar and runs the checks. 7. The contributor uploads the ONNX files to Hugging Face. 8. The contributor opens a model PR in skellytracker. 9. The maintainer approves the CI run. 10. The maintainer runs the model by hand, reviews and merges.](images/add-a-model.svg)

### Add a pipeline or a node type

A pipeline that uses only the current node types goes directly to skellytracker. A new node type is a
change of the pipeline spec, so it comes here first.
[Pipeline contributions](tracker-pipelines/contributions.md) gives each step.

![The steps to add a pipeline, with one column each for the exporter, skellyspecs and skellytracker. 1. The contributor plans the pipeline. When all node types exist, step 6 is next. When a node type is missing: 2. The contributor opens an issue in skellyspecs. 3. The maintainer adds the label direction-ok. 4. The contributor opens a node PR. 5. The maintainer approves the CI run, reviews and merges, then moves the pin in skellytracker and adds the code of the node. 6. The contributor writes the pipeline file and runs the checks. 7. The contributor opens a pipeline PR in skellytracker. 8. The maintainer approves the CI run. 9. The maintainer reviews and merges.](images/add-a-pipeline.svg)

### The two shortcuts

A correction of a typo or a link needs no issue. Work that the maintainer asks a session for needs no
issue and no PR.

![The two shortcuts, with one column for each. Small correction: the contributor opens a PR with no issue, the maintainer approves the CI run, then merges. No format version changes. Work asked of a session: the maintainer asks for the change, the session commits to main on its computer after the tests, the maintainer approves the push, then the programs move their pins.](images/two-shortcuts.svg)

## Model exporters

An exporter is a separate repository that makes the models of one library ready for skellytracker. It
converts each model to ONNX and writes its sidecar. It then checks that the ONNX model gives the same results
as the original. A user of skellytracker does not need an exporter. The user downloads only the finished files.

The [exporter guide](exporter-guide/README.md) tells how to build one, from an empty repository to the PR that
adds the model to skellytracker. An agent can follow it. The part about accuracy reports and benchmarks is not
written yet.

| Exporter | Models |
|---|---|
| [OpenMMLab-Exporter](https://github.com/domisjustanumber/OpenMMLab-Exporter) | YOLOX person detector, RTMW whole body |
| [Roboflow-Exporter](https://github.com/domisjustanumber/Roboflow-Exporter) | RF-DETR in four sizes |

### A possible next exporter: DeepLabCut

`tools/dlc_inference/` of skellytracker builds a trained DeepLabCut (DLC) model again with no DLC installation.
It exports the model to ONNX and compares the results with the original.
[DeepLabCut-Exporter](https://github.com/domisjustanumber/DeepLabCut-Exporter) holds a copy as the start of an
exporter. These tools support one DLC network (ResNet-50 with group normalization), in FP32 only.

These models run only in the legacy tracker of skellytracker now. For a pipeline, the exporter must do this work:

1. **Write the sidecar.** The exported model gives x, y and confidence values. The spec has the decode method
   `coordinate` for this output, so a spec change is probably not necessary. Nobody has tried it yet.
2. **Give the names of the points.** Each DLC project has its own keypoints. Thus each trained model needs its
   own list of point names.
3. **Write a pipeline file.** freemocap shows the pipelines of the user folder in its menu.

## Development

Run `uv sync`. Then run `uv run pre-commit install` once in each clone. Run all tests with
`uv run --group golden --group specs pytest`. They test this repository: its text, its links, its data and its tools.
They do not test a program. [AGENTS.md](AGENTS.md) gives the rules for a change.

## File format versions (normative)

skellyspecs gives the version of each file format of its specs. A code repository takes the version
from skellyspecs. It does not set a format version
([ADR-YA05](decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

- **Scope.** A file format is in scope when one program writes a file and another program, or a
  later release of the same program, reads it. These are not in scope: development tools,
  experiments, fixtures, external standards, configs that a person writes and that have no version
  field, and network data that is not a file.
- **SemVer.** A format version is SemVer `MAJOR.MINOR.PATCH`. A new major: a reader of an older major
  cannot read the file. A new minor: an added field, value or rule that a reader of an older minor
  can skip. A new patch: the spec text changes and the files do not.
- **One string.** A file records its format version as one SemVer string in its version field.
- **Pre-release.** A format version that no final program release wrote is a pre-release. Its files
  record `X.Y.Z-alpha.N`. `N` starts at 1. The spec of each format says when `N` increases. When the
  spec gives no rule, `N` increases at the first spec change after a program release (a pre-release
  too) wrote files of `alpha.N`.
- **Steps.** A format version increases only when the spec of the format changes. A program release
  with no format change makes no format version. A format version is not the release number of a
  program.
- **Writer.** A writer writes the newest format version that it implements.
- **Reader.** A reader declares the majors that it reads. It reads each version of these majors and
  skips the fields that it does not know. It refuses a file of each other major.
- **Old majors.** A program can stop to read an old major. It drops the oldest major first, and only
  in a new major version of the program ([ADR-5EC2](decisions/entries/5EC2-recording-format-major-follows-the-app-major.md)).
- **Major of the recording files.** The programs of `major_follows` in `formats.toml`, skellycam and
  freemocap, share the major of the format ([ADR-5EC2](decisions/entries/5EC2-recording-format-major-follows-the-app-major.md)):
  - A change that an older reader cannot read waits for a new major version of each of these programs.
  - The format takes the number of that major. When the programs have different majors, the number is
    the next one above the highest, and each program takes it. A format major can skip numbers.
  - So a file of format major N opens in version N or later of each program, until the program drops N.
  - A new major of a program with no such change does not change the format version.
  - A minor and a patch of the format do not follow a program.
  - A change is a break only for the files that a final program release has written. A file that only
    pre-releases wrote can still change.
  - A program that refuses a file of a higher major N tells the user to install version N or later.
- **Registry.** [`formats.toml`](formats.toml) lists each format, its version field, its current
  version and its released versions. For each released version, it records the date and the program
  release that first wrote it. `uv run python tools/format_versions.py show` prints the table.
- **Release of a format version.** Run `uv run python tools/format_versions.py bump <format>
  release --first-written-by "<program> <version>"`. In the same commit, add the changelog heading
  of the version. Tag the commit `<format>/vX.Y.Z`. To start the next version, run `bump <format>
  major`, `minor` or `patch`. A major of the recording files needs `--to N`. `uv run pytest tools/tests` runs `format_versions.py check`. It fails
  when a changelog has no heading for a version, or when a scanned file gives a version that is not
  in `formats.toml`.
- **Rule files.** `rules` of `formats.toml` names the files that hold the rules of a format. When their
  text changes, `format_versions.py check` fails until one of these is done:
  - The format changed: step the version with `bump`, then run `uv run python tools/format_versions.py accept-rules <format>`.
  - The format did not change, or the rule **Pre-release** asks for no new version: run `accept-rules
    <format> --note "<why no new version>"`. The note goes into `formats.toml`, and a reviewer reads it.
- **Changelog.** Each spec has a changelog with one heading for each version. `changelog` of
  `formats.toml` names it. Each field and each rule of a spec gives the version that added it.
- **No version of skellyspecs.** skellyspecs has no version of its own, and it makes no release of
  itself. A tag `<format>/vX.Y.Z` marks the release of one format version
  ([ADR-35EN](decisions/entries/35EN-skellyspecs-has-no-version-of-its-own.md)).
- **Code repositories.** A code repository pins a full commit SHA of skellyspecs, not a tag. A format
  can have its own pin. The repository declares, in `[tool.skellyspecs]` of its `pyproject.toml`, the
  version that it writes and the majors that it reads, for each format. Its tests check the
  declaration against `formats.toml` of the pinned commits ([implementer guide](implementer-guide.md)).
  The pin tells what the repository is tested against. The format version tells which files work
  together. The release CI of freemocap makes the table of what each program of the release
  set writes and reads, and fails when a reader in the set cannot read the major of a writer in the
  set. This check is not built yet ([state of each repository](implementer-guide.md#the-state-of-each-repository)).

## Licenses

Each file of this repository, also the spec text, has the license Apache-2.0 ([LICENSE](LICENSE),
[ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 6).
