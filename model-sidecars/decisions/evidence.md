# Decision log: evidence entries

These entries are `evidence`: measurements. They are not in the read path. Scan these rows before
you make a measurement, and read the entries that apply ([Rules](../../decisions/README.md#rules)). An entry that an
accepted entry uses, or that a later measurement replaces, is in [historical.md](historical.md).

### Evidence

| # | Decision | Status |
|---|----------|--------|
| [2FDJ](entries/2FDJ-rfdetr-antialias-in-training-and-its-effect.md) | RF-DETR: training very probably used an antialiased resize; antialias in the host gives at most +0.37 AP; no spec change | evidence |
