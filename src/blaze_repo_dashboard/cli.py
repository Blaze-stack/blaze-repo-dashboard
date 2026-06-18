"""Command line interface for blaze-repo-dashboard."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from .loaders import load_chainlog_events, load_repo_metrics
from .metrics import build_dashboard
from .renderer import render_dashboard


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command == "build":
        return _build(args)
    parser.print_help()
    return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="blaze-repo-dashboard",
        description="Generate a static Blaze-stack GitHub and Chainlog dashboard.",
    )
    subparsers = parser.add_subparsers(dest="command")

    build = subparsers.add_parser("build", help="Build a static dashboard.")
    build.add_argument(
        "--metrics",
        "--input",
        action="append",
        required=True,
        dest="metrics",
        help="Path to a repo-pulse-chainlog JSON or SQLite export. Repeat for multiple inputs.",
    )
    build.add_argument(
        "--events",
        dest="events",
        help="Optional Chainlog events JSON or SQLite export.",
    )
    build.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output directory for index.html and assets.",
    )
    build.add_argument(
        "--title",
        default="Blaze Stack Repository Pulse",
        help="Dashboard title.",
    )
    return parser


def _build(args: argparse.Namespace) -> int:
    repo_metrics = []
    for source in args.metrics:
        repo_metrics.extend(load_repo_metrics(Path(source)))
    events = load_chainlog_events(Path(args.events)) if args.events else []

    dashboard = build_dashboard(repo_metrics, events, title=args.title)
    written = render_dashboard(dashboard, Path(args.output))

    print(f"Loaded {len(repo_metrics)} repository metric rows and {len(events)} Chainlog events.")
    print(f"Wrote {len(written)} dashboard files to {Path(args.output)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
