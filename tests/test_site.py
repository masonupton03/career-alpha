import re

import pytest

from build_site import build
from financeradar import history
from financeradar.config import ROOT, load_config


def project(tmp_path):
    for name, text in {"site/index.html": "x", "site/assets/app.js": "x", "site/.DS_Store": "x",
                       "data/history.csv": "h", "data/status.json": "{}",
                       "data/raw/2026-01-01/a.json.gz": "raw", "financeradar/x.py": "x",
                       "tests/t.py": "x", "docs/d.md": "x"}.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path


def test_artifact_holds_only_website_files_and_the_two_data_files(tmp_path):
    root, out = project(tmp_path), tmp_path / "_site"
    expected = ["assets/app.js", "data/history.csv", "data/status.json", "index.html"]
    assert build(root, out) == expected
    assert sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()) == expected


@pytest.mark.parametrize("extra", ["site/raw.json.gz", "site/notes.md", "site/tool.py", "site/data/history.csv"])
def test_unexpected_files_stop_the_build(tmp_path, extra):
    root = project(tmp_path)
    path = root / extra
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x")
    with pytest.raises(ValueError):
        build(root, tmp_path / "_site")


def test_the_real_site_builds(tmp_path):
    assert "index.html" in build(ROOT, tmp_path / "out")


def test_pages_deploys_only_the_built_directory():
    text = (ROOT / ".github/workflows/pages.yml").read_text()
    assert "path: _site" in text and "scripts/build_site.py" in text
    assert "permissions: {}" in text and "contents: write" not in text


def test_pages_is_redeployed_when_the_site_or_data_change():
    pages = (ROOT / ".github/workflows/pages.yml").read_text()
    assert '"site/**"' in pages and '"data/history.csv"' in pages
    assert "gh workflow run pages.yml" in (ROOT / ".github/workflows/daily.yml").read_text()


def test_the_real_artifact_carries_posting_metadata_only(tmp_path):
    out = tmp_path / "out"
    files = build(ROOT, out)
    assert [f for f in files if f.startswith("data/")] == ["data/history.csv", "data/status.json"]
    assert not any(f.endswith((".gz", ".py", ".md")) for f in files)
    header = (out / "data/history.csv").read_text(encoding="utf-8").splitlines()[0]
    assert header == ",".join(history.COLUMNS) and "description" not in header


def test_readme_covers_what_a_reader_needs():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    badge = "https://github.com/masonupton03/finance-radar/actions/workflows/tests.yml"
    assert f"[![tests]({badge}/badge.svg?branch=main)]({badge})" in readme
    for source in load_config().enabled:
        assert f"| {source.employer} |" in readme, source.employer
    for needed in ("python -m financeradar history", "python -m financeradar verify", "search term",
                   "## Classification rule", "## Using the website", "## Limitations", "## Files",
                   "Verified successful GitHub Actions run dates"):
        assert needed in readme, needed
    for link in re.findall(r"\]\((?!https?:|#)([^)#]+)\)", readme):
        assert (ROOT / link).exists(), link
