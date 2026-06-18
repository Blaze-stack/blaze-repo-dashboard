"""Static dashboard generator for Blaze-stack repository pulse exports."""

from .loaders import load_chainlog_events, load_repo_metrics
from .metrics import build_dashboard
from .renderer import render_dashboard

__all__ = [
    "build_dashboard",
    "load_chainlog_events",
    "load_repo_metrics",
    "render_dashboard",
]

__version__ = "0.1.0"
