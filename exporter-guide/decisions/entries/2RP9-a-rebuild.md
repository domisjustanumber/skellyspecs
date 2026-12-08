# 2RP9 — A rebuild: branch, old log, sizes, version and what carries over

**Status:** accepted, 2026-12-08 (user: rulings of the first test run, confirmed in the `skellyspecs` session on 2026-12-08).

## Decision

The rules are in [A rebuild](../../phases/phase-1-bootstrap.md#a-rebuild).

1. **Branch.** During a rebuild, `target_branch` of `kit.toml` is the rebuild branch. It goes back
   to `main` when the branch lands. The kit entry 0001 keeps its number. A PR targets `main`.
2. **The old log.** When the branch lands, the old entries leave `main`. `historical.md` of the new
   log gets one line with the old log and its last commit. No old entry is copied, and no ID
   changes.
3. **Sizes.** The scope compares its sizes with the package sidecars and with each size that a
   built-in pipeline pins. A pinned size leaves only by a ruling of the user. A first pass can
   take one size of each family.
4. **Version.** The new `version` is above the last release. The scaffold has `<version>`.
5. **Carry-over.** The rebuild can read the old decision log, not the old code. A ruling of the
   user and the licence research of a property carry over when the checkpoint SHA-256 and the spec
   text of the property did not change. A landed exporter choice stays unless the user rules
   otherwise. Each new entry cites the old entry. This replaces the line "Do not cite an entry of
   the old decision log" of [Where you read and write](../../guide/role-and-limits.md#where-you-read-and-write).
6. **Exporter choices.** A presentation value that the upstream does not give, for example a
   skeleton edge or an `overlay`, can be an exporter choice with a cited source
   ([Exporter choices](../../features/sidecars.md#exporter-choices)).
7. **Trial scripts.** The scripts of the OpenMMLab trial are tracked in `decisions/scripts/` with
   their entry. Their outputs stay outside git
   ([Trial](../../libraries/openmmlab-test-run.md#trial)).

## Reason

- Item 1: on the orphan branch, the kit entry 0001 collides with the entry 0001 of the old log on
  `main`. `--collisions` exits 1, and the pre-push hook stops each push. A re-ID of the kit entry
  breaks the kit text "(decision 0001)".
- Item 3: the scope of the first pass was yolox `m` and rtmw `l-256`. The built-in pipeline
  `yolox-rtmw-wholebody` pins rtmw `m`. A landing of rtmw v7 would remove that size and 8 other
  shipped sizes. No step found it before the pack. The user ruled: rtmw `m` replaces `l-256`, and
  the other sizes leave the package. Bundles v6 and v8 replaced v5 and v7.
- Item 4: the old exporter was at 0.4.0. Sidecars at 0.1.0 lose to the old sidecars in each root
  that holds both.
- Item 5: the old row D8 of yolox (`>=` against `>`) had a ruling of the user. About 18 licence
  pages, some behind bot walls, had a dated read. The property and the weights did not change.
- Item 6: the rebuild read "cite primary evidence" strictly and dropped the 65 dlib face edges and
  the 4-part overlay of the landed rtmw sidecar. The viewer then showed face points with no lines
  and no part colours. The user ruled to restore the 130 edges and the overlay.
- Item 7: the kit rule needs a tracked script for an entry with a measurement. The test run page
  said "Commit no file of the trial".

## Evidence

- OpenMMLab-Exporter, branch `v2`: ADR-7KRR items 5, 7 and 8, ADR-0XHV. skellytracker landed v6
  (response r7) and v8 (response r10).

## Alternatives rejected

- **A re-ID of the kit entry 0001.** It breaks the kit text.
- **Copy the old entries into the new log.** Their IDs collide, and the old evidence is of old
  code.
- **Record each ruling and licence page again.** It costs a full read of the same pages, and some
  pages refuse an automated read.
