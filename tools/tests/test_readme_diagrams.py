"""The pictures of README.md are the output of their tool, and README.md shows each one."""

import make_readme_diagrams


def test_the_pictures_are_current_and_the_readme_shows_each_one(tmp_path):
    make_readme_diagrams.main(tmp_path)
    made = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    kept = {path.name: path.read_bytes() for path in make_readme_diagrams.OUT.iterdir()}
    assert made == kept, "run `uv run python tools/make_readme_diagrams.py`"
    readme = (make_readme_diagrams.OUT.parent / "README.md").read_text(encoding="utf-8")
    assert [name for name in made if f"(images/{name})" not in readme] == []
