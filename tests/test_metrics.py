from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from blaze_repo_dashboard.loaders import load_chainlog_events, load_repo_metrics
from blaze_repo_dashboard.metrics import build_dashboard
from blaze_repo_dashboard.models import RepoMetric


FIXTURES = Path(__file__).parents[1] / "examples"


def test_build_dashboard_summary_and_attention() -> None:
    repos = load_repo_metrics(FIXTURES / "repo-pulse-export.json")
    events = load_chainlog_events(FIXTURES / "chainlog-events.json")

    dashboard = build_dashboard(
        repos,
        events,
        title="Test Pulse",
        generated_at=datetime(2026, 6, 18, 12, 0, tzinfo=timezone.utc),
    )

    assert dashboard["title"] == "Test Pulse"
    assert dashboard["summary"]["total_repositories"] == 3
    assert dashboard["summary"]["total_stars"] == 88
    assert dashboard["summary"]["average_health"] == 77.7
    assert dashboard["summary"]["chainlog_events"] == 3
    assert dashboard["repositories"][0]["full_name"] == "Blaze-stack/chainlog-anchor"
    assert dashboard["repositories"][2]["attention_reasons"] == [
        "Health below 70",
        "High open issue count",
        "Chainlog status requires review",
    ]


def test_build_dashboard_deduplicates_newer_repo_rows() -> None:
    repos = [
        RepoMetric(name="example", owner="Blaze-stack", stars=1, updated_at="2026-06-17T00:00:00Z"),
        RepoMetric(name="example", owner="Blaze-stack", stars=9, updated_at="2026-06-18T00:00:00Z"),
    ]

    dashboard = build_dashboard(repos, [], generated_at=datetime(2026, 6, 18, 12, 0, tzinfo=timezone.utc))

    assert dashboard["summary"]["total_repositories"] == 1
    assert dashboard["summary"]["total_stars"] == 9
    assert dashboard["repositories"][0]["full_name"] == "Blaze-stack/example"
