# Z9SG — Phase 1 and the kit, from the first test run

**Status:** accepted, 2026-12-08 (user: rulings of the first test run, confirmed in the `skellyspecs` session on 2026-12-08).

## Decision

1. **Kit commit first.** Step 4 of [Phase 1](../../phases/phase-1-bootstrap.md#steps) asks for
   the kit checkout and the kit commit, and reads the kit README, before it lists the kit
   questions. Step 5 uses that commit.
2. **Kit copy.** Step 5 copies each kit folder with `git archive` of the kit commit, not with
   `cp -r`.
3. **IDs before the toolchain.** Step 6 gets each ID with
   `uv run --no-project --python 3.13.18 python tools/check_decision_log.py --new`.
4. **Push answer.** When the user answers yes to the kit question on pushes, a push needs no
   approval. A force-push and each other action outside the machine still need it
   ([Hard limits](../../guide/role-and-limits.md#hard-limits)).
5. **Research module.** An exporter takes the kit module `research/`, with its log, and no other
   module ([Kit values](../../scaffold/kit-values.md#questions-of-the-kit)).
6. **Kit rows.** The agent checks each row of the kit values against the kit commit of the run. A
   difference is a gap of the guide.
7. **A ruling against a copied line.** It goes in one line after the copied project rules, with
   its decision entry.

## Reason

- Item 1: step 4 asked the kit questions, and only step 5 gave the kit.
- Item 2: the kit checkout has ignored `__pycache__/` folders. `cp -r` copies them, and it copies
  the working tree, not the kit commit.
- Item 3: step 6 ran `uv run` before step 7 makes `pyproject.toml`.
- Item 4: the user answered yes to the kit question on pushes. The hard limit forbade each push
  with no condition. The answer of the user wins.
- Items 5 and 6: the kit values said "Modules: no". The kit at 2caee87 always makes the module
  `research/`. The kit values were written against an older kit.
- Item 7: after the container ruling, a copied line was false for the repo, and the scaffold
  allowed no change.

## Evidence

- OpenMMLab-Exporter, branch `v2`, phase 1 with kit 2caee87: the agent used the `--no-project`
  form and `git -C <kit> archive <kit commit> agents-and-adr-process/bootstrap | tar -x
  --strip-components=2`.

## Alternatives rejected

- **Swap steps 6 and 7.** Each link to "phase 1, step 7" in the guide then changes.
- **Skip the kit research module.** It needs a change of the kit sync for each exporter.
