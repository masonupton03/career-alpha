"""Static checks on the GitHub Actions workflows."""

from financeradar.config import ROOT


def workflow(name):
    return (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")


def test_daily_run_commits_data_and_has_no_source_count_gate():
    text = workflow("daily.yml")
    assert 'cron: "17 11 * * *"' in text and "workflow_dispatch" in text
    assert "concurrency:" in text and "cancel-in-progress: false" in text
    assert "git add -A -- data" in text and "gh workflow run tests.yml" in text
    assert "continue-on-error" not in text and "exit 1" not in text


def test_tests_run_on_every_push_with_read_access_only():
    text = workflow("tests.yml")
    assert "  push:\n" in text and "workflow_dispatch" in text
    assert "contents: read" in text and "write" not in text.split("permissions:")[1].split("jobs:")[0]
