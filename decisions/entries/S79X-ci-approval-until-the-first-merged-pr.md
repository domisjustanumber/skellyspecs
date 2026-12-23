# S79X — The CI of an outside PR waits for approval until the first merge of its author

**Status:** accepted, 2026-12-23 (user: approval of the first PR of a contributor is enough). It stays
accepted: `CONTRIBUTING.md` is not an absorb document.

## Decision

1. The approval policy of GitHub for a PR of a fork stays `first_time_contributors` in `skellyspecs` and
   `skellytracker`. The maintainer approves each CI run of a contributor until that contributor has a merged
   commit or PR in the repository. After that, CI runs with no approval.
2. This replaces the approval of each run in item 8 of
   [ADR-S0TT](S0TT-spec-changes-and-models-come-as-issues-and-prs.md), and the first item of its Consequences.
   Each other rule of item 8 stays: a machine that GitHub hosts, no secret, a read-only token, and
   Patch review before a run on a developer system.
3. When a repository gets an Actions secret, a runner of its own or a token with write permission in the CI of
   a PR, decide this again first.

## Reason

- The code of a PR can reach nothing of value. An approval of each run is work with no gain.

## Evidence

- Read on 2026-12-23 from the GitHub API and the workflow files: the two repositories have no Actions secret and
  no runner of their own. Their default token has read permission.

## Alternatives rejected

- **Approval for all outside contributors.** This was the earlier plan. It adds a step to each PR.
