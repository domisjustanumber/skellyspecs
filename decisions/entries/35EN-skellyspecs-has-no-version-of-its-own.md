# 35EN — skellyspecs has no version of its own

**Status:** absorbed into [`README.md#file-format-versions-normative`](../../README.md#file-format-versions-normative), 2026-12-14
(direct commit to `main`). Accepted 2026-12-14 (user, in the session of this repository).

## Decision

This entry replaces item 14 of [ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md). The
other items of YA05 do not change.

1. **No version.** skellyspecs has no version of its own, and it makes no release of itself. It
   gives the versions of the specs, and it holds their tests.
2. **Pin.** A code repository pins a full commit SHA of skellyspecs.
3. **Tags.** The tag `<format>/vX.Y.Z` marks the release of one format version. It is not the pin.

## Reason

- The user, in words: "skellyspecs doesn't have a version itself, it just manages versions of the
  specs and their relevant tests."
- One commit gives the version and the tests of each format. A tag of one format gives no statement
  about the other formats.
- skellycam already pins a commit of this repository in its CI.

## Alternatives rejected

- **A SemVer version of skellyspecs, with an exact tag as the pin** (item 14 of YA05). It is a second
  number beside the format versions, and no file records it.
