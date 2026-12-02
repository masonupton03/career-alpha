"""Documentation checks. The daily job skips this file, so that a documentation
mistake can never cost a day of collection; tests.yml runs it on every push."""

import re

from financeradar.config import ROOT, load_config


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
