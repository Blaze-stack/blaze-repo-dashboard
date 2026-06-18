from __future__ import annotations

import sqlite3
from pathlib import Path

from blaze_repo_dashboard.loaders import load_chainlog_events, load_repo_metrics


FIXTURES = Path(__file__).parents[1] / "examples"


def test_load_repo_metrics_from_json_fixture() -> None:
    repos = load_repo_metrics(FIXTURES / "repo-pulse-export.json")

    assert len(repos) == 3
    assert repos[0].full_name == "Blaze-stack/chainlog-anchor"
    assert repos[0].stars == 42
    assert repos[1].topics == ("metrics", "chainlog", "dashboard")


def test_load_chainlog_events_from_json_fixture() -> None:
    events = load_chainlog_events(FIXTURES / "chainlog-events.json")

    assert len(events) == 3
    assert events[0].repo == "Blaze-stack/chainlog-anchor"
    assert events[2].severity == "warning"


def test_load_repo_metrics_from_sqlite(tmp_path: Path) -> None:
    db_path = tmp_path / "pulse.sqlite"
    with sqlite3.connect(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE repositories (
                full_name TEXT,
                language TEXT,
                stars INTEGER,
                forks INTEGER,
                open_issues INTEGER,
                topics TEXT,
                health_score REAL,
                updated_at TEXT
            )
            """
        )
        connection.execute(
            """
            INSERT INTO repositories VALUES (
                'Blaze-stack/edgepower-cli',
                'Python',
                12,
                2,
                5,
                'edge, cli',
                88.5,
                '2026-06-18T00:00:00Z'
            )
            """
        )

    repos = load_repo_metrics(db_path)

    assert len(repos) == 1
    assert repos[0].full_name == "Blaze-stack/edgepower-cli"
    assert repos[0].topics == ("edge", "cli")
    assert repos[0].health_score == 88.5
