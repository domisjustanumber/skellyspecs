# 1GQB — `main` holds only the sidecar spec, the pipeline spec and their tools; a second branch holds the complete repository

**Status:** absorbed into [`AGENTS.md#1-purpose`](../../AGENTS.md#1-purpose), [`AGENTS.md#6-git-rules`](../../AGENTS.md#6-git-rules), 2026-12-24
(direct commit to `main`). Accepted 2026-12-24 (user, in the session of this repository).

## Decision

This entry supersedes [ADR-4NR5](4NR5-the-branch-of-the-program-prs-holds-only-the-two-model-specs.md).

1. **`main`.** The branch `main` holds the parts that item 2 of ADR-4NR5 lists, with their tests:
   - `model-sidecars/`, `tracker-pipelines/` and `exporter-guide/`, with their logs;
   - each skill, each kit tool and each hook;
   - each tool for a model, a pipeline or a conformance suite.

   The merge of the branch `dom/sidecars-pipelines` into `main` on 2026-12-24 made this state. The commit
   that the PR of skellytracker pins, `67da0589c3296ec84f48f650d6b575bc3cdbe409`, is now on `main`.
2. **The complete branch.** The branch `dom/sidecars-pipelines-jpegs` holds the complete repository. It
   starts at commit `b93a8e30cac01d4b71e3bcbe5919ab26a53391fe`, the head of `main` before the merge. It adds
   the parts that item 3 of ADR-4NR5 lists:
   - the modules `recording-files/`, `certify-reports/` and `research/`, with their formats, tools, tests
     and the dependency groups `golden` and `conformance`;
   - the proposal records;
   - the root entries that are only about these modules.
3. **Links.** On `main`, a link to a part that only the complete branch holds is a permalink to a commit
   of that branch. The links to commit `afc6e6e8a9e79d792b44dbee67241061298ac4e1` stay.
4. **Direction.** A change to a part of `main` lands on `main` first. Then `main` merges into the complete
   branch. A change to a part that only the complete branch holds lands on that branch.
5. **The return of a part.** A part of item 2 comes to `main` only with the word of the user. The user names
   the part: the complete branch in one merge, or one folder with its tools.
6. **The documents for a reader.** On `main`, `README.md` and `implementer-guide.md` describe only the parts
   of item 1. They do not name the complete branch. `AGENTS.md` and this entry name it.
7. **The first merge.** The first merge of `main` into the complete branch keeps the content of the
   complete branch. It adds only this entry, the entry 4NR5 and the text of items 1 to 6 in `AGENTS.md`. Each
   later merge of item 4 then brings only the new changes of `main`.

## Reason

- The user: `main` must hold what the open PRs of skellytracker and freemocap pin. A spec that no merged
  program implements must not be on `main`. A reviewer of these PRs must see only what is on `main`.
- ADR-4NR5 kept the complete repository on `main` because the other programs use it. Each of these programs
  pins a commit, not a branch. A merge keeps the history, so each pinned commit stays on the two branches.
- Without item 7, git reads the removal on `main` as a change of the two branches. A later merge then
  deletes each file of item 2 that the complete branch did not change, with no conflict.

## Consequences

- A checkout of `main` has no `recording-files/`, `certify-reports/` or `research/`. Work on these parts
  needs a worktree of the complete branch.
- A branch that started at `main` before the merge holds the complete repository. It merges into the
  complete branch. A merge of `main` into such a branch deletes the parts of item 2. Merge the complete
  branch into it instead.
- The branch `dom/sidecars-pipelines` is a part of the history of `main`. It needs no new commit.
- The three consequences of ADR-4NR5 stay, for `main`: the kit text still names some parts of item 2, the
  two allowlists in `.gitleaks.toml` for the recording files stay, and a merge of item 4 that changes a rule
  file needs a new `accept-rules` run of `tools/format_versions.py` on the complete branch.

## Alternatives rejected

- A reset of `main` to the head of `dom/sidecars-pipelines`: it rewrites the history of `main` and needs a
  force-push.
- One branch for the recording files and one for the certify reports: freemocap and skellycam pin one
  commit for the two suites, and `formats.toml`, the tools and the root log are common to the two.
- A branch that holds `main` and only the certify reports, made now: it is one more branch to keep merged.
  The user: make it from the complete branch when the certify reports are ready to come to `main` alone.
- The names `dom/native-jpeg` and `dom/recording-and-certify` for the complete branch: the branches of
  freemocap and skellytracker that pin this line have the name `dom/sidecars-pipelines-jpegs`.
