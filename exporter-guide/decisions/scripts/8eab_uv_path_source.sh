#!/usr/bin/env bash
# The measurement of entry 8EAB: does `uv sync` take a changed path source that is not editable?
# Run it in an empty folder: bash 8eab_uv_path_source.sh
set -eu
root=$(pwd)
mkdir -p dep/depkg app
cat > dep/pyproject.toml <<'TOML'
[build-system]
requires = ["flit_core >=3.2,<4"]
build-backend = "flit_core.buildapi"
[project]
name = "depkg"
dynamic = ["version", "description"]
TOML
printf '"""dep."""\n__version__ = "0.1.0"\nVALUE = "old"\n' > dep/depkg/__init__.py
commit() { git -C "$root/dep" -c user.name=test -c user.email=test@example.invalid commit -qam "$1"; }
git -C dep init -q
printf '__pycache__/\ndist/\n' > dep/.gitignore
git -C dep add -A
commit one
cat > app/pyproject.toml <<'TOML'
[project]
name = "app"
version = "0.1.0"
requires-python = ">=3.13"
dependencies = ["depkg"]
[tool.uv.sources]
depkg = { path = "../dep", editable = false }
TOML
cd app
value() { uv run --no-sync python -c 'import depkg; print(depkg.VALUE)'; }
uv --version
uv sync -q
echo "first sync: $(value)"
sed -i 's/old/new/' ../dep/depkg/__init__.py
commit two
uv sync -q
echo "plain sync after the change: $(value)"
uv sync -q --reinstall-package depkg
echo "sync with --reinstall-package: $(value)"
echo "files that git reports in the package folder, also ignored files:"
git -C ../dep status --porcelain --ignored
