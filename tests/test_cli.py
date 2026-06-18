from __future__ import annotations

from pathlib import Path

from blaze_repo_dashboard.cli import main


FIXTURES = Path(__file__).parents[1] / "examples"


def test_cli_build_command_writes_static_site(tmp_path: Path, capsys) -> None:
    output = tmp_path / "site"

    exit_code = main(
        [
            "build",
            "--metrics",
            str(FIXTURES / "repo-pulse-export.json"),
            "--events",
            str(FIXTURES / "chainlog-events.json"),
            "--output",
            str(output),
            "--title",
            "CLI Fixture Pulse",
        ]
    )

    assert exit_code == 0
    assert (output / "index.html").exists()
    assert (output / "assets" / "styles.css").exists()
    assert (output / "assets" / "dashboard.js").exists()
    stdout = capsys.readouterr().out
    assert "Loaded 3 repository metric rows and 3 Chainlog events." in stdout
    assert "Wrote 3 dashboard files" in stdout
