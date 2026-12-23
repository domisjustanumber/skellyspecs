# TGN3 — Format 1.13.0-alpha.4: a camera that the run did not reach, more privacy forms and the NVIDIA versions of Linux

**Status:** absorbed into [report-format.md 3.1](../../report-format.md#31-fields),
[3.3](../../report-format.md#33-host),
[3.6](../../report-format.md#36-example-skellytracker),
[3.7](../../report-format.md#37-summary),
[3.10](../../report-format.md#310-the-os-key),
[4.2](../../report-format.md#42-layout),
[6](../../report-format.md#6-privacy-rules),
[8](../../report-format.md#8-versioning-of-the-format),
[failure-text.md 4](../../failure-text.md#4-placeholders), 2026-12-23 (direct commit).
Accepted 2026-12-23 (user: the approval of the changes of the skellyspecs review, findings
4, 16, 17 and 18; the points marked "choice" are choices of the agent).

## Decision

1. A `camera` summary item is `skipped` with `cancelled`, `interrupted` or `over-budget` when no check
   of the camera model ran because the run stopped or its time limit was used up
   ([3.7](../../report-format.md#37-summary)). Choice: only a `camera` item can have these reasons, the
   order is `interrupted`, `cancelled`, `over-budget`, each before `busy`, and the Markdown shows `skipped (cancelled)`,
   `skipped (interrupted)` and `skipped (time limit)` ([4.2](../../report-format.md#42-layout)).
2. A summary item is `fail` when a check of it failed, and the failure is fatal for the item or no
   check of the item passed. The package names its fatal failures (choice).
3. The pattern of an NVIDIA driver version is `^\d{3}\.\d{1,3}(\.\d{1,2})?$`
   ([3.3](../../report-format.md#33-host)).
4. The privacy rules 1 to 5 refuse more forms, and the new rule 21 refuses an IPv6 address
   ([section 6](../../report-format.md#6-privacy-rules)).
5. The clean step of a note gives a note that obeys each privacy rule (rule 18). The filter of a product
   text removes a space at the end after the cut (rule 16).
6. Each number is finite. `created_utc` is a date and a time that exist. `write_mib_s` can be absent
   ([3.1](../../report-format.md#31-fields), [3.3](../../report-format.md#33-host)).
7. The OS key of openSUSE Tumbleweed has the version `rolling`
   ([3.10](../../report-format.md#310-the-os-key)). An OS key of `null` gives `this system` in a failure
   description ([failure-text.md 4](../../failure-text.md#4-placeholders)). Both are choices.
8. The reason of a JPEG check of skellytracker has `-` for each `_`
   ([3.6](../../report-format.md#36-example-skellytracker)).
9. A driver version obeys rule 20 only where the pattern of rule 20 matches it. So
   `Windows driver 32.0.15.6094` keeps its dots ([3.3](../../report-format.md#33-host)).
10. These changes step the pre-release to `1.13.0-alpha.4`. The template format keeps its version,
    because no template file changes.

## Reason

- Each camera model must have a summary item. After a cancel, an interruption or a used time limit, no
  allowed result was true for a camera with no check that ran.
- NVIDIA gives Linux drivers with two or three parts, and the second part can have three digits. The old
  pattern refused `535.104.05`, `570.169` and `570.133.07`.
- The old privacy patterns passed a disk below `/media/`, a device link with a serial number, `//server/`,
  a home folder with a name, a URL-encoded path, a value after `_`, an IPv6 address, an email address with
  letters that are not ASCII, and keys such as `serialNumber`.
- A note that obeyed the clean step could still break rule 1, 3 or 7. The relay then refused the report,
  and the person could not know why.
- The checker raised an exception for a list item that is not an object. It now lists each such item.
- The packages already write `1.13.0-alpha.3`. A new number tells the two sets of rules apart.

## Consequences

- The relay, skellytracker, skellycam and freemocap must change
  ([open-work.md](../open-work.md)).
- A relative path with a folder `home`, `users`, `root` or `media` inside it is refused, as `/home/` was
  before.

## Alternatives rejected

- `partial` for a camera with no check that ran. It says that some checks passed.
- The new reasons for each group. An EP that did not run has no item, so it needs no result.
- A pattern for each short IPv6 address. It also finds names of C++ code, for example `face::add`. So an
  address outside the global, local and link ranges, for example `::1`, passes. It identifies no system.
- A count of sentences for each key in the template checker. Two landed template files have one sentence
  too many. Those files change first.

## Open work

[open-work.md](../open-work.md)
