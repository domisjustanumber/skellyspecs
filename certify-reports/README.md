# Certify report format

**Status:** draft. Format version 1.12.0.

This module holds the format of a certify report: the file that the certify checks of the freemocap
packages write, and that a person sends to skellycertify
([ADR-6V2R](../decisions/entries/6V2R-certify-report-format-in-skellyspecs.md)).

| File | Content |
|---|---|
| [`report-format.md`](report-format.md) | The format: the function of a package, the module report, the report file, the privacy rules, the evidence and the versions |
| [`decisions/`](decisions/README.md) | The decision log of the format and its [open work](decisions/open-work.md) |

## Version

skellyspecs gives the version of the format in [`formats.toml`](../formats.toml), and
[section 8](report-format.md#8-versioning-of-the-format) of the format is its changelog
([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

## What stays in skellycertify

skellycertify receives the reports. It keeps the relay, the issue form, the review steps
(`review.md`) and the reports. It pins a commit of skellyspecs and reads this format at that
commit.
