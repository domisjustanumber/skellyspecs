# Final report

Use this page at the end of each phase and at each stop point. It gives the form of your report to
the user. Write the report in the session. Do not commit it. Follow the private-data rules: no user
name, no absolute path, no host name.

## Form

Write these parts, in this order. Write `none` in a part with no content.

1. **State.** The phase and the step where you stopped, and why: a gate passed, or a stop point.
2. **Repository.** The branch, the commit, the skellyspecs commit of the spec text, the
   skellytracker commit of the package
   ([ADR-TS5F](../../decisions/entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md)),
   and the kit commit.
3. **Scope.** Each family, its sizes and precisions, and the families that the user removed.
4. **Files.** Each ONNX file of each family: size, batch, precision, `published` and SHA-256.
5. **Issues and PRs.** The address and the state of each one (open, merged or closed), and the result of
   `pack --dry-run` for each payload that has no PR yet.
6. **Verdicts.** The final verdict of each intake: `describes`, `does not describe` or `pending`.
7. **Open rows.** Each `unverified` row with the evidence that it needs, each `out of scope` row,
   each `near-miss` row and each `gap` row with its issue. An accepted near-miss has no issue:
   give the acceptance and who gave it.
8. **Results to run.** Each parity result, gate or check that is `to run`, with the reason.
9. **Defects.** Each exporter defect, each spec defect that you did not propose, and each
   disagreement between two sources.
10. **Decisions.** Each decision entry that you added, by ID, with one line.
11. **Questions.** Each question for the user, one decision for each question, with the options and
    your recommendation.
12. **Checks.** Each check of your repo that you ran and its result.

At the end of phase 2, also give the items of the skill `author-sidecar`, step 8, item 4
([Step 8](../../.agents/skills/author-sidecar/SKILL.md#step-8-write-the-final-verdict-and-stop)),
and the items of the skill `propose-sidecar-change`, step 4, item 5
([Step 4](../../.agents/skills/propose-sidecar-change/SKILL.md#step-4-check-and-link)).

## Done when

- The report has the twelve parts.
- Each issue and each PR of the report has its address and its state.
