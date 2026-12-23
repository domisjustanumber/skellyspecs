# Failure text

**Status:** draft. Format version 1.0.0-alpha.2. skellyspecs gives the version in
[`formats.toml`](../formats.toml) ([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

This document gives the template file of a package: the file that holds the text of each reason
code of the package, for a person and for a failure issue
([ADR-8Q3X](decisions/entries/8Q3X-failure-text-templates-and-the-ste-check.md)). The certify jobs
of skellycertify and of each package write the description at the top of each failure issue from
these templates. A plain script fills them. No AI model writes the text.

## 1. Who owns what

- skellyspecs owns this document, the [word list of the failure facts](failure-facts.toml), the
  [name tables](tables/) and the checker `tools/check_certify_templates.py`.
- Each package owns its reason codes ([report-format.md 5.4](report-format.md#54-codes-of-a-package)).
  So each package keeps its own template file, with one entry for each of its reason codes.
- skellyspecs owns the common reason codes of
  [report-format.md 5.3](report-format.md#53-common-reason-codes). Their entries are in
  [`common-templates.toml`](common-templates.toml).
- The CI of each package runs the checker on its template file, with the list of the reason codes
  that its code can write. The CI refuses a code with no entry, and a code that a check can write
  with the result `fail` but that has no sentences. So a package adds a code, its entry and its
  sentences in one commit.
- The CI of skellyspecs runs the checker on `common-templates.toml`, with each code of a check or
  a section in the table of 5.3. A new common code needs its entry in the same commit.

## 2. The template file

The template file is the file `certify-templates.toml` in the root of the repository of the
package. It is TOML, in UTF-8, with `\n` line ends. For each reason code, it replaces the list of
[report-format.md 5.4](report-format.md#54-codes-of-a-package): it gives the meaning, the text for
the person and the sentences of the code. A package can keep its old list until it writes this
file. Its top-level keys are:

| Key | Required | Meaning |
|---|---|---|
| `format` | yes | `skellycertify.templates/1.0.0-alpha.2` ([section 8](#8-versions)). |
| `package` | yes | The distribution name of the package in lower case, for example `skellytracker`. |
| `names` | yes | A list of the fixed names of the summary items of the package, for example `CUDA`, `TensorRT RTX` or `Logitech C922`. Only a name of this list goes into `{item_name}`. Each name has at most 60 characters and uses only the characters of [section 5](#5-text-rules). |
| `checks` | yes | A table. Each key is a check name of the list of check names of the package, in its template form ([report-format.md 5.7](report-format.md#57-the-list-of-check-names-of-a-package)). Each value is a short text of the check for a person, for example `"<label>:probe" = "probe"`. |
| `codes` | yes | A table. Each key is a reason code of the package. Each value is an entry ([section 3](#3-an-entry)). |

## 3. An entry

| Key | Required | Meaning |
|---|---|---|
| `meaning` | yes | One sentence of meaning, for the team. |
| `results` | yes | A list of the results that a check writes with this code: one or more of `fail`, `not-run` and `record-only`. A notice code ([report-format.md 3.8](report-format.md#38-notices)) has `notice`. A code that no check writes with `fail` needs only `meaning` and one of `text` and `team_note` ([ADR-9BCA](decisions/entries/9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md)). |
| `text` | one of `text` and `team_note` | The text for the person of [report-format.md 5.4](report-format.md#54-codes-of-a-package): at most 200 characters. |
| `team_note` | one of `text` and `team_note` | `true` when the code is a note for the team and has no text for the person. |
| `summary` | when `results` has `fail` | One to three sentences: what fails, on what, and what it stops. |
| `affects.all` | when `results` has `fail` | One sentence for a failure with no passing driver, or for a failure that does not depend on a driver. |
| `affects.drivers` | no | One or two sentences for a failure that occurs with some drivers and not with others. |
| `fix.none` | when `results` has `fail` | One or two sentences when no workaround is known. |
| `fix.driver` | no | One sentence when a driver that passes is known. |
| `fix.other` | no | One sentence when another item of the same group passes on the same device, for example another EP on the same GPU. |
| `checks` | no | A table. Each key is a check name of the `checks` table. Each value is a table with one or more of the sentence keys above. These sentences replace the sentences of the entry for that check only. |

A key that this table does not give is an error.

## 4. Placeholders

A sentence can hold only these placeholders. Each value comes from a fixed table or from the
failure state of skellycertify, never from the text of a report. So no text that a person or a
system wrote goes into a description.

| Placeholder | Value | Source |
|---|---|---|
| `{package}` | The name of the package that wrote the report. | `package.name` of the report |
| `{item_name}` | The `name` of the summary item when it is in `names`. Else a fixed text of its group: `the camera vvvv:pppp`, `the GPU vvvv:dddd` or `this item`. | `names` of the template file |
| `{other_item_name}` | The name of another item of the same group that passes on the same device, from `names`. | the failure state, `names` |
| `{check_text}` | The text of the check in `checks`. Else the check name in its template form. | `checks` of the template file |
| `{os_name}` | The text of the OS key in [`tables/os-names.toml`](tables/os-names.toml). When the OS key is `null`, `this system` ([ADR-TGN3](decisions/entries/TGN3-format-1-13-0-alpha-4-camera-not-reached-privacy-forms-and-nvidia-versions.md)). | the OS key ([report-format.md 3.10](report-format.md#310-the-os-key)) |
| `{gpu_name}` | The name of the PCI id of the GPU in [`tables/pci-names.toml`](tables/pci-names.toml). Else `GPU vvvv:dddd`. | `device` of the item |
| `{controller_name}` | The name of the PCI id of the USB host controller in `tables/pci-names.toml`. Else `USB controller vvvv:dddd`. | `device` of a `usb-controller` item, or the fact `controller` |
| `{failing_drivers}` | At most 3 drivers that fail, newest first, for example `ROCm 6.4.1`. | the failure state |
| `{passing_drivers}` | At most 3 drivers that pass, newest first. | the failure state |
| `{newest_passing_driver}` | The newest driver that passes. | the failure state |

A driver is the text of its stack and its version ([report-format.md 3.3](report-format.md#33-host),
"Driver of a GPU"): `NVIDIA driver 591.44`, `Windows driver 32.0.15.6094`, `ROCm 6.4.1`,
`Mesa 24.2.8`, `Intel compute runtime 24.35.30872` or `macOS 15.2`. The relay checks the form of
each driver version, so a driver value holds only digits, dots and the fixed words of its stack.

`tables/pci-names.toml` is a trimmed copy of the `pci.ids` file of the PCI ID Project, made by
`tools/make_pci_names.py`. It holds only the names of GPUs and of USB host controllers.

## 5. Text rules

Each sentence obeys the writing rule of [`AGENTS.md`](../AGENTS.md): ASD-STE100 Simplified
Technical English. The checker checks these statements. A person reviews each new or changed
sentence in its pull request, because a script cannot check all of STE.

1. A sentence ends with `.`. A value of a sentence key has the count of sentences that
   [section 3](#3-an-entry) gives for the key. The checker checks only the largest count, three.
2. A sentence has at most 20 words. A placeholder counts as 3 words.
3. A sentence holds only the placeholders of [section 4](#4-placeholders), each in `{` and `}`.
4. A sentence uses only the characters of a clean note (rule 18 of
   [report-format.md section 6](report-format.md#6-privacy-rules)) with no line feed, and `{` and
   `}` of a placeholder. It holds no `://` and no `www.`.
5. A sentence holds no word or phrase of [`tables/banned-words.toml`](tables/banned-words.toml), in
   any case. The table gives the text to use.
6. A `text` obeys rules 4 and 5, has at most 200 characters, and holds no `{` and no `}`.
7. A name of `names` and a text of `checks` obey rule 4, have at most 60 characters and hold no `{`
   and no `}`.

The banned words are a short list of common slips. They are not a dictionary of STE. Words that are
not on the list pass the checker.

## 6. The checker

`uv run python tools/check_certify_templates.py FILE [--codes CODE ...] [--codes-file PATH]`

- It checks the form of the file ([section 2](#2-the-template-file), [section 3](#3-an-entry)) and
  the text rules of [section 5](#5-text-rules).
- `--codes` and `--codes-file` give the reason codes that the code of the package can write. The
  codes file holds one code on each line. The checker refuses each given code that has no entry.
- It prints one line for each error and exits 1 when it finds an error.
- A package runs it in its CI at the skellyspecs commit that it pins.

## 7. How the job writes a description

The job of skellycertify and the job of each package write the same description from the same
entry. The description has three parts, in this order: `## Summary`, `## Who it affects` and
`## What users can do`.

1. The job takes the entry of the reason code of the failure, and the sentences of the check in
   `checks` of the entry when it has them.
2. Summary: `summary`.
3. Who it affects: `affects.drivers` when the failure state has at least one driver that fails and
   one driver that passes on the same key, and the entry has `affects.drivers`. Else `affects.all`.
4. What users can do: `fix.driver` when a driver that passes is known and the entry has it. Else
   `fix.other` when another item passes on the same device and the entry has it. Else `fix.none`.
5. The job replaces each placeholder with its value of [section 4](#4-placeholders).
6. When the failure has a code with no entry, for example a code of an old report, the job writes
   `This failure has no description yet.` and adds the label `needs-description`.

## 8. Versions

- The value of `format` has the form `skellycertify.templates/<major>.<minor>.<patch>`.
  skellyspecs gives the version in [`formats.toml`](../formats.toml). Change it only with
  `tools/format_versions.py bump certify-templates`.
- A new optional key or a new placeholder is a minor change. A new required key, a removed key or a
  changed meaning is a major change. A fix of this text with no change of the file is a patch.
- A reader of major version N reads each file of major version N. It refuses a file of another
  major version.

### Changes of the format

#### 1.0.0

The first version: the template file of a package, its entries, the placeholders, the text rules
and the checker
([ADR-8Q3X](decisions/entries/8Q3X-failure-text-templates-and-the-ste-check.md)).

`1.0.0-alpha.2` changes two points of the pre-release ([ADR-9BCA](decisions/entries/9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md)):

- `results` can hold `record-only`, the result of a check that only records facts
  ([report-format.md 5.1](report-format.md#51-results)). A code of `record-only` needs no sentences.
- The common template file has an entry for the new common code `raised`.
