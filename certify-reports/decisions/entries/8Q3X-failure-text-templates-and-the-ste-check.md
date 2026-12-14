# 8Q3X — Failure descriptions from templates of each package, with a plain STE check

**Status:** absorbed into [`report-format.md` 5.10](../../report-format.md#510-failure-descriptions), [`failure-text.md` 1](../../failure-text.md#1-who-owns-what), [2](../../failure-text.md#2-the-template-file), [4](../../failure-text.md#4-placeholders), [5](../../failure-text.md#5-text-rules), [6](../../failure-text.md#6-the-checker), 2026-12-14 (#2). Accepted 2026-12-14 (user; "Yes, require it" on the certification design, and answers
Q2, Q11 and Q12 of the task "Add the certification report format changes to skellyspecs").

## Decision

1. The description of a failure issue comes from fixed templates. A plain script fills them. No AI
   model writes the text. [failure-text.md](../../failure-text.md) gives the format of a template
   file, with its own version `skellycertify.templates/1.0.0-alpha.1` in `formats.toml`.
2. Each package keeps one template file, `certify-templates.toml`, with one entry for each of its
   reason codes, beside the codes. The entry holds the meaning, the text for the person of 1.12.0
   and, for a code with the result `fail`, the sentences of the description. skellycertify reads
   the templates of the package version that the report names.
3. skellyspecs owns the form of the file, the placeholders, the name tables in `tables/`, the
   banned words and the checker `tools/check_certify_templates.py`. The entries of the common codes
   of 5.3 are in `common-templates.toml`.
4. The CI of each package runs the checker with the codes that it can write, and refuses a code
   with no entry. The CI of skellyspecs refuses a common code of a check or a section with no
   entry.
5. A placeholder takes its value only from a fixed table or from the failure state: the name of
   the package, the names of the package, the OS names, the PCI names of the PCI ID Project and the
   drivers that fail and pass.
6. The STE check is the STE writing rule of the repository, plain checks (at most 20 words in a
   sentence, a placeholder counts as 3; only the allowed characters and placeholders) and a short
   list of banned words, each with the text to use. There is no list of approved words. A person
   reviews each new sentence.

## Reason

- Reason codes belong to the packages ([report-format.md 5.4](../../report-format.md#54-codes-of-a-package)).
  A template file in skellyspecs alone cannot see a new code of a package, so only the CI of the
  package can refuse a code with no template.
- Text from fixed tables cannot carry personal data or text that a person wrote into an issue.
- The dictionary of ASD-STE100 is copyrighted. A list of approved words also needs an edit for
  each new word. The banned words catch the common slips at almost no cost.

## Consequences

- A package adds a code, its entry and its sentences in one commit.
- `tables/pci-names.toml` is made from `pci.ids` by `tools/make_pci_names.py`. It needs a new run
  when a new GPU or controller is missing.
- A script cannot check all of STE. The review of a person stays.

## Alternatives rejected

- One template file in skellyspecs for all codes. It cannot refuse a new code of a package.
- Descriptions that an AI model writes. Their text can change from run to run and cannot be checked.
- A full dictionary of approved words. It is copyrighted and costs an edit for each new word.

## Open work

[open-work.md](../open-work.md)
