# 3P3G — Four formats outside skellyspecs get a version now and a spec later

**Status:** accepted, 2026-12-11 (user; answer Q20 of the task "Move file format versions into
skellyspecs as SemVer").

## Decision

This entry applies
[ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md) item 1 to four formats that have
no spec in skellyspecs.

1. **Formats.** These formats get an entry in [`formats.toml`](../../formats.toml) now:
   - `skelly-asset`: the skelly mesh asset of the Blender addon (`schema_version`).
   - `addon-packages`: the package catalog and the build identity of the Blender addon
     (`schema_version`).
   - `tensor-manifest`: the manifest of the NumPy datasets of skellyforge (`version`).
   - `stl-objects`: the STL object definition of skellyforge (`schema_version`).
2. **Version.** Each of the four formats starts at `1.0.0-alpha.1`. No program release wrote a
   SemVer version of these files, so the old integer versions stop. A code repository writes
   `1.0.0-alpha.1` as text when it changes its field.
3. **Planned.** An entry has `planned = true`, the repository that holds its code in `owner`, an
   empty `spec` and `changelog`, and no `scan`. `tools/format_versions.py check` accepts only a
   pre-release for a planned format, and `bump ... release` refuses it.
4. **Spec.** Each format gets its spec in a task of its own. The spec, its changelog and its scan
   come before its first release. Then the entry is no longer planned.

## Reason

- The rule of the user in ADR-YA05: each file format gets its version from skellyspecs, in SemVer.
- A version in `formats.toml` now lets the code repositories change their fields before the
  specs are written.

## Alternatives rejected

- **Wait for the specs.** The code repositories would keep integer versions until each spec is
  written.
- **An empty spec folder for each format.** A folder with no spec text tells a reader nothing.
