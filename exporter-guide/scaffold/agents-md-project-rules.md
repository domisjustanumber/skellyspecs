# Project rules for the exporter `AGENTS.md`

Use this page in step 5 of [Phase 1: bootstrap](../phases/phase-1-bootstrap.md). Copy the text
inside the fence into the project rules section of the exporter `AGENTS.md`. Replace `<branch>`
with your branch. Make no other change. A ruling of the user against a copied line goes in one
line after the copied text, with its decision entry. The text has no Markdown links, because
relative links break in another repo. It must stay under 2,000 characters.

```markdown
- This repo exports ONNX files and writes their sidecars for skellytracker. Follow the exporter
  guide `exporter-guide/README.md` of https://github.com/domisjustanumber/skellyspecs. Do its phases in
  order. Do not start a phase before the gate of the earlier phase passes.
- Record your progress in `plans/progress.md`. Read it at the start of each session.
- The exporter environment runs Python 3.13.18. An export environment with an older Python is
  only a container that the decision log records. Pin each dependency with `==`.
- Do not add `onnxruntime`, `onnxruntime-windowsml`, `onnxruntime-gpu` or `onnxruntime-directml`.
  skellytracker brings ONNX Runtime.
- skellytracker is the ONNX host. Until its 2.0.0 pre-release, take it from GitHub at a
  full commit SHA. Then pin the pre-release. Do not write host code for a spec section.
- Read `skellyspecs` and skellytracker on GitHub, not in a local copy. Never change their files,
  except in the hand-over of the guide. A change of the package code is a patch in a proposal bundle.
- Import only the public calls of skellytracker. Run its tools as commands.
- The sidecar writer code writes each sidecar. Never write a sidecar by hand.
- The user decides each graph change of the graph review.
- Never put an image or an ONNX file in git or in a bundle.
- Do not read the code of another branch of this repo or of another exporter. Work on `<branch>`.
```
