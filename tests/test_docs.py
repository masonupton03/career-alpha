"""Documentation checks. The daily job skips this file, so that a documentation
mistake can never cost a day of collection; tests.yml runs it on every push."""

import re
import subprocess

from careeralpha.config import ROOT, load_config


def test_readme_covers_what_a_reader_needs():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    badge = "https://github.com/masonupton03/career-alpha/actions/workflows/tests.yml"
    assert f"[![tests]({badge}/badge.svg?branch=main)]({badge})" in readme
    for source in load_config().enabled:
        assert f"| {source.employer} |" in readme, source.employer
    for needed in ("python -m careeralpha history", "python -m careeralpha verify", "search term",
                   "## Classification rule", "## Using the website", "## Limitations", "## Files",
                   "Verified successful GitHub Actions run dates"):
        assert needed in readme, needed
    for link in re.findall(r"\]\((?!https?:|#)([^)#]+)\)", readme):
        assert (ROOT / link).exists(), link


def test_readme_lists_every_file():
    """Raw snapshots are listed once, by their path pattern."""
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    missing = [f for f in tracked if not f.startswith("data/raw/") and f"| `{f}` |" not in readme]
    assert tracked and not missing
    assert "`data/raw/<date>/<source>.json.gz`" in readme
