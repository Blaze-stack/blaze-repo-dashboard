from __future__ import annotations

from pathlib import Path

from blaze_repo_dashboard.loaders import load_chainlog_events, load_repo_metrics
from blaze_repo_dashboard.metrics import build_dashboard
from blaze_repo_dashboard.renderer import render_dashboard


FIXTURES = Path(__file__).parents[1] / "examples"


def test_render_dashboard_writes_index_and_assets(tmp_path: Path) -> None:
    repos = load_repo_metrics(FIXTURES / "repo-pulse-export.json")
    events = load_chainlog_events(FIXTURES / "chainlog-events.json")
    dashboard = build_dashboard(repos, events, title="Fixture Pulse")

    written = render_dashboard(dashboard, tmp_path / "site")

    assert {path.name for path in written} == {"index.html", "styles.css", "dashboard.js"}
    html = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert "Fixture Pulse" in html
    assert "Repository Index" in html
    assert "Blaze-stack/chainlog-anchor" in html
    assert "dashboard-data" in html
    assert "access_token" not in html
    assert (tmp_path / "site" / "assets" / "styles.css").exists()
    assert (tmp_path / "site" / "assets" / "dashboard.js").exists()
