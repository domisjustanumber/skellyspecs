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
| Export a model to ONNX for skellytracker | The [exporter guide](exporter-guide/README.md) |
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

## How a program uses a spec

A program **pins** one commit of this repository: it names the exact commit that its tests use. The
shared tests are here, so each program passes the same tests. The program gives only an **adapter**: a small
file that connects the shared tests to its code. CI of the program runs them.

```mermaid
flowchart LR
  launcher["<b>Program</b><br/>Test launcher<br/>gets the pinned commit"]
  adapter["<b>Program</b><br/>Adapter<br/>calls the code, holds no expected value"]
  code["<b>Program</b><br/>Package code<br/>knows nothing of the tests"]
  suite["<b>skellyspecs</b><br/>Shared tests"]
  data["<b>skellyspecs</b><br/>Test data<br/>inputs and expected values"]
  launcher -. starts .-> suite
  suite -. reads .-> data
  suite -- imports --> adapter
  adapter -- imports --> code
  classDef here fill:#d5f0e6,stroke:#1f7a5c,color:#10352a
  classDef there fill:#e8e8ec,stroke:#6b6b78,color:#22222a
  class suite,data here
  class launcher,adapter,code there
```

The program must not import this repository. A program with no pin and no adapter has no proof that it
follows a spec. The [implementer guide](implementer-guide.md) gives the steps and the rules.

## How a change is made

In each diagram, a grey box is a step of the contributor. A green box is a step of the maintainer, or of
a session that works for the maintainer. The first line of a box gives the repository of the step, when
a diagram has more than one. "Approve the CI run" applies only until the contributor has one
merged PR in that repository.

### Change a format

The label `direction-ok` means that a PR is worth its work. Wait for it before you open the PR.
The merge is the acceptance. [CONTRIBUTING.md](CONTRIBUTING.md) gives each step.

```mermaid
flowchart TD
  issue["Open a 'Spec change' issue<br/>search the open issues first"] --> label["Add the label direction-ok<br/>or ask, or close with the reason"]
  label --> pr["Open a PR to skellyspecs<br/>text, decision, changelog, test"]
  pr --> ci["Approve the CI run<br/>read the code first"]
  ci --> merge["Review and merge<br/>the change is accepted"]
  merge --> pin["Each program moves its pin<br/>and changes its code in the same PR"]
  classDef you fill:#e8e8ec,stroke:#6b6b78,color:#22222a
  classDef maintainer fill:#d5f0e6,stroke:#1f7a5c,color:#10352a
  class issue,pr you
  class label,ci,merge,pin maintainer
```

### Add a model

A model goes to skellytracker, not to this repository. It comes here only when the spec cannot describe
it. [Submit your work](model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-model) gives
each step.

```mermaid
flowchart TD
  intake["<b>Exporter</b><br/>Fill in the intake<br/>compare the model with the spec"]
  issue["<b>skellyspecs</b><br/>Open an issue"] --> label["<b>skellyspecs</b><br/>Add the label direction-ok"]
  label --> specpr["<b>skellyspecs</b><br/>Open a spec PR<br/>text and test cases"]
  specpr --> specmerge["<b>skellyspecs</b><br/>Approve the CI run, review, merge"]
  pin["<b>skellytracker</b><br/>Move the pin<br/>add the code for the change"]
  sidecar["<b>Exporter</b><br/>Make the sidecar<br/>run the checks"] --> upload["<b>Exporter</b><br/>Upload the ONNX files<br/>to Hugging Face"]
  modelpr["<b>skellytracker</b><br/>Open a model PR<br/>sidecar, intake, reference files"] --> ci["<b>skellytracker</b><br/>Approve the CI run<br/>read the code first"]
  ci --> merge["<b>skellytracker</b><br/>Run the model by hand, review, merge<br/>CI runs no model yet"]
  intake -- gap --> issue
  specmerge --> pin
  pin --> sidecar
  intake -- no gap --> sidecar
  upload --> modelpr
  classDef you fill:#e8e8ec,stroke:#6b6b78,color:#22222a
  classDef maintainer fill:#d5f0e6,stroke:#1f7a5c,color:#10352a
  class intake,issue,specpr,sidecar,upload,modelpr you
  class label,specmerge,pin,ci,merge maintainer
```

### Add a pipeline or a node type

A pipeline that uses only the current node types goes directly to skellytracker. A new node type is a
change of the pipeline spec, so it comes here first.
[Pipeline contributions](tracker-pipelines/contributions.md) gives each step.

```mermaid
flowchart TD
  plan["<b>Exporter</b><br/>Plan the pipeline<br/>its models merge first"]
  issue["<b>skellyspecs</b><br/>Open an issue"] --> label["<b>skellyspecs</b><br/>Add the label direction-ok"]
  label --> specpr["<b>skellyspecs</b><br/>Open a node PR<br/>text and test cases"]
  specpr --> specmerge["<b>skellyspecs</b><br/>Approve the CI run, review, merge"]
  pin["<b>skellytracker</b><br/>Move the pin<br/>add the code of the node"]
  write["<b>Exporter</b><br/>Write the pipeline file<br/>run the checks"]
  pipepr["<b>skellytracker</b><br/>Open a pipeline PR<br/>the file, with its intake in the PR text"] --> ci["<b>skellytracker</b><br/>Approve the CI run<br/>read the code first"]
  ci --> merge["<b>skellytracker</b><br/>Review and merge"]
  plan -- a node type is missing --> issue
  specmerge --> pin
  pin --> write
  plan -- all node types exist --> write
  write --> pipepr
  classDef you fill:#e8e8ec,stroke:#6b6b78,color:#22222a
  classDef maintainer fill:#d5f0e6,stroke:#1f7a5c,color:#10352a
  class plan,issue,specpr,write,pipepr you
  class label,specmerge,pin,ci,merge maintainer
```

### The two shortcuts

A correction of a typo or a link needs no issue. Work that the maintainer asks a session for needs no
issue and no PR.

```mermaid
%%{init: {"flowchart": {"subGraphTitleMargin": {"top": 6, "bottom": 22}}}}%%
flowchart TD
  subgraph small["Small correction by a contributor"]
    direction TB
    fix["Open a PR, with no issue"] --> ci["Approve the CI run"]
    ci --> merge["Merge<br/>no format version changes"]
  end
  subgraph session["Work that the maintainer asks a session for"]
    direction TB
    ask["Ask for the change"] --> commit["The session commits to main<br/>on its computer, after the tests"]
    commit --> push["Approve the push"]
    push --> pin["The programs move their pins"]
  end
  classDef you fill:#e8e8ec,stroke:#6b6b78,color:#22222a
  classDef maintainer fill:#d5f0e6,stroke:#1f7a5c,color:#10352a
  class fix you
  class ci,merge,ask,commit,push,pin maintainer
  classDef repo fill:transparent,stroke:#8a8a99
  class small,session repo
```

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
