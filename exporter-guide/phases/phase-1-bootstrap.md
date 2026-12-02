# Phase 1: bootstrap

Do this phase first. It makes the repository, the agent files, the decision log, the private-data
checks and the toolchain that phase 2 needs. It installs no upstream library, no execution-provider
pack, no dataset and no scorer.

Inputs: the skellytracker checkout `../freemocap/skellytracker`, a local checkout of the bootstrap
kit (freemocap/project, folder `agents-and-adr-process/`), and the answers of the user.

Outputs: a repository on its branch with the kit files, a decision log with its first entries, a
`pyproject.toml` that takes skellytracker, and one commit. Nothing is pushed.

## Steps

1. **Read.** Read the [README](../README.md) of the guide,
   [Role, sources and limits](../guide/role-and-limits.md), [The phases](README.md) and this page.
   Make the progress file ([Record your progress](README.md#record-your-progress)).
2. **Check the checkout.** Do the steps of
   [Where to read the spec](../sidecars/where-to-read.md#where-to-read-the-spec). Get the commit
   of the checkout
   ([The commit of the spec text](../../model-sidecars/model-addition-workflow/reading-the-spec.md#the-commit-of-the-spec-text)).
   **Stop** if a checkout does not exist or is not on its branch.
3. **Repository and branch.** The user names the repository and the branch.
   - For a new repository, the user makes it. Do not make a remote repository yourself.
   - For a rebuild, make a new branch with no history: `git switch --orphan <branch>`. Do not read
     a file of another branch.
   - Run `git status --short --ignored`. Untracked and ignored files of the old work can stay in
     the folder, for example old exports or old notes. Do not read them. **Stop** and ask the user
     what to do with them.
   - Record the repository name, the branch, the date, the skellyspecs commit of the spec text and
     the skellytracker commit of the package in the progress file.
4. **Scope.** Write a scope proposal in the progress file:
   - each family, its sizes and its precisions (`fp32`, `fp16`);
   - the upstream library and the version that you plan, with the date that you read it;
   - the EP keys of the fp16 GPU placement check, `cuda` and `trt-rtx`
     ([Opset and GPU placement](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement));
   - the items of [known open items](../sidecars/known-open-items.md) that apply to your exporter;
   - the questions of the bootstrap kit, each with the proposed answer of
     [kit values](../scaffold/kit-values.md).

   **Stop.** The user approves the scope and answers each kit question. Use the default of a kit
   question only when the user tells you to.
5. **Bootstrap kit.** Ask the user for the path of the kit checkout and the kit commit. Today the
   kit is not on the default branch of freemocap/project
   ([known open items](../sidecars/known-open-items.md#open-items-of-this-guide)). Read
   `agents-and-adr-process/README.md` of the kit at that commit, read-only. Do each step of its
   heading "Procedure", in its order, with these exporter additions:
   - Replace the example path `../project` of the kit commands with the path of your kit checkout,
     for example `../freemocap/project`.
   - Take the values of the kit placeholders from [kit values](../scaffold/kit-values.md) and from
     the answers of step 4.
   - Write the text of [project rules](../scaffold/agents-md-project-rules.md) in the project rules
     section of `AGENTS.md`.
   - Copy the fenced block of
     [The block for the exporter `AGENTS.md`](../sidecars/README.md#the-block-for-the-exporter-agentsmd)
     after that section, as [Agent files](../features/agent-files-and-decision-log.md#agent-files)
     tells.
   - Append the lines of [`gitignore-additions.txt`](../scaffold/gitignore-additions.txt) after the
     kit lines of `.gitignore`.
   - Do the commit step of the kit procedure only in step 8 of this page.
6. **Decision log.** The kit gives `decisions/` and its first entry. Add the entries of phase 1
   ([Decision log](../features/agent-files-and-decision-log.md#decision-log)). Get each ID with
   `uv run python tools/check_decision_log.py --new`.
7. **Toolchain.** Make `pyproject.toml` from [`pyproject.phase1.toml`](../scaffold/pyproject.phase1.toml).
   Merge the tool block of the kit procedure into it. Then:
   1. Resolve each version with an exact pin (`==`). Take each package that skellytracker also
      uses at its version in `../freemocap/skellytracker/uv.lock`.
   2. Run `uv sync`.
   3. Run `git -C ../freemocap/skellytracker status --porcelain`. **Stop** if it lists a file that
      the sync wrote.
   4. Run `uv run python -c "import skellytracker"`. **Stop** if the import fails.
   5. Run each check of the kit procedure. Each check must pass.
   6. Make the folders of [Repository layout](../guide/repository-layout.md) that phase 2 needs
      first. Record the folder names in your decision log.
8. **GitHub settings and commit.** Tell the user the GitHub settings of the kit procedure. Change
   none of them. Commit the result on your branch. Do not push.
9. **Report.** Write the [final report](../guide/final-report.md) of phase 1.

## Gate 1

Phase 2 starts only when each statement is true:

- The user approved the scope and answered each kit question.
- The placeholder search of the kit procedure finds nothing.
- Each check of the kit procedure passes.
- `pyproject.toml` has `requires-python = "==3.13.18"`, skellytracker from the local checkout, an
  exact pin for each dependency, and no `onnxruntime*` dependency.
- `import skellytracker` works in the exporter environment, and the checkout has no new file.
- The decision log has the entries of phase 1, and the log check passes.

## Done when

- Gate 1 is true.
- The commit of phase 1 is on your branch, and nothing is pushed.
