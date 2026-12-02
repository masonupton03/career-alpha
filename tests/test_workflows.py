"""Static checks on the GitHub Actions workflows."""

import pytest

from careeralpha.config import ROOT


def workflow(name):
    return (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")


def test_daily_run_commits_data_and_has_no_source_count_gate():
    text = workflow("daily.yml")
    assert 'cron: "17 11 * * *"' in text and "workflow_dispatch" in text
    assert "concurrency:" in text and "cancel-in-progress: false" in text
    assert "git add -A -- data" in text and "gh workflow run tests.yml" in text
    assert "continue-on-error" not in text and "exit 1" not in text


@pytest.mark.parametrize("name", ["daily.yml", "pages.yml"])
def test_writing_workflows_are_limited_to_main_without_relying_on_the_event_payload(name):
    text = workflow(name)
    assert "if: github.ref == 'refs/heads/main'" in text and "github.event.repository" not in text


def test_data_commits_are_tested_and_deployed_by_dispatch():
    text = workflow("daily.yml")
    assert "actions: write" in text
    for name in ("tests.yml", "pages.yml"):
        assert f'gh workflow run {name} --ref "$GITHUB_REF_NAME"' in text
        assert "workflow_dispatch" in workflow(name)


def test_tests_run_on_every_push_with_read_access_only():
    text = workflow("tests.yml")
    assert "  push:\n" in text and "workflow_dispatch" in text
    assert "contents: read" in text and "write" not in text.split("permissions:")[1].split("jobs:")[0]


def test_documentation_checks_cannot_block_collection():
    assert "python -m pytest --ignore=tests/test_docs.py" in workflow("daily.yml")
    assert "- run: python -m pytest\n" in workflow("tests.yml")


def test_a_pages_problem_cannot_stop_the_daily_report():
    text = workflow("daily.yml")
    assert text.index("python -m careeralpha issue") < text.index("gh workflow run pages.yml")
    assert "if: always() && steps.commit.outputs.pushed == 'true'" in text
