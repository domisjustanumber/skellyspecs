# NRH7 — Import of the exporter guide from skellytracker, before an exporter test run

**Status:** accepted, 2026-12-02 (user: "Ensure the exporter-guide is also moved across and now owned by this repo").

## Decision

1. **The guide moves now.** `exporter-guide/` is a copy of `specs/draft/exporter-guide/` of
   skellytracker commit `54c879e21af5113669b37fe25506e495dd26ecbc`, the commit of
   [ADR-4W0X](4W0X-import-of-the-two-skellytracker-specs.md). This replaces one sentence of
   [ADR-YYP7](YYP7-skellyspecs-one-repository-for-the-specs.md) item 2: "It comes only after an
   exporter test run passes." Each other rule of that entry stays.
2. **Owner.** This repository owns the guide. A change to the guide lands here. The guide stays a
   draft until an exporter rebuild passes with it
   ([Status and owner](../../exporter-guide/README.md#status-and-owner)).
3. **Module files.** The folder has an `AGENTS.md` and a `CLAUDE.md`. It has no module log yet. An
   entry for the guide goes in the root log. The first entry that only the guide needs adds the
   module log.
4. **Script.** [`import_exporter_guide.py`](../scripts/import_exporter_guide.py) made the copy with
   the rules of `import_from_skellytracker.py`. It also replaced the path text
   `specs/draft/exporter-guide` by `exporter-guide` in the files of the first import. A decided
   entry and a file of a proposal record keep their text.
5. **Changes by hand.**
   - Seven references to the guide were code text after the first import. They are links again:
     five in the skills `author-sidecar` and `propose-sidecar-change`, one in
     `model-sidecars/AGENTS.md` and one in `model-sidecars/post/object/selection-top-k.md`.
   - The texts of the guide about the move tell the state after it: the second item of
     [Status and owner](../../exporter-guide/README.md#status-and-owner),
     [After the move](../../exporter-guide/README.md#after-the-move) and one row of
     `sidecars/known-open-items.md`.
6. **Paths in the pages.** The pages of the guide still give each path in the skellytracker
   checkout, as the files of the first import do.
   [After the move](../../exporter-guide/README.md#after-the-move) gives the place of each folder.

## Reason

- The user wants all the specs in one repository now. The other two specs moved, and the guide
  links to them in many places.

## Evidence

- The script printed: 24 guide files, 117 links with a new relative path, 48 links to the root log
  as plain text, 1 link as code text, 21 path texts, and 16 path texts in the files of the first
  import.

## Open work

See [open-work.md](../open-work.md).
