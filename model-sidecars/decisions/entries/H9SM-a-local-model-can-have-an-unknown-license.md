# H9SM — A local model can have an unknown license

**Status:** accepted, 2026-12-28 (user, who approved the text).

## Decision

1. A **local model** is one that a user made or converted, and that stays on the computers of that user.
2. `license.model.id` of a local model can be `unknown`. Nobody may publish the model or pass it on until the license is known.
3. A tool that converts the model of a user does no license research. For each value that the user did not give, it writes
   `unknown`, and the reason says that the user gave none.
4. `V-common.license-5` applies to a sidecar that is part of skellytracker, of a model source or of a pull request. A reader
   does not apply it to a sidecar of the user root.

## Reason

- FreeMoCap imports the DeepLabCut project of a user. The project file names no license, and the user of the model is its maker.
- The license tells other people if they can use a model. A model that nobody else gets needs no answer.

## Consequences

- A reader must know the root of a sidecar to check rule 5. Without that fact, it applies the rule.
- A host must show that the license of the model is unknown.

## Alternatives rejected

- **A field `local: true`.** The root already gives the fact, and a copied file would keep a wrong value.
- **No `license` block for a local model.** A host could not tell a local model from a sidecar with an error.
