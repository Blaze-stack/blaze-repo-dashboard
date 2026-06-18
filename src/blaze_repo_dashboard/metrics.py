"""Aggregate repository metrics into a dashboard-friendly payload."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from .models import ChainlogEvent, RepoMetric


def build_dashboard(
    repo_metrics: list[RepoMetric],
    chainlog_events: list[ChainlogEvent] | None = None,
    *,
    title: str = "Blaze Stack Repository Pulse",
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Build a serializable dashboard payload from normalized metrics."""

    events = chainlog_events or []
    generated = generated_at or datetime.now(timezone.utc)
    deduped_repos = _dedupe_repos(repo_metrics)
    events_by_repo = _events_by_repo(events)

    repository_rows = [
        _repository_row(metric, events_by_repo)
        for metric in sorted(deduped_repos, key=lambda repo: (-repo.stars, repo.full_name.lower()))
    ]
    event_rows = sorted((event.to_dict() for event in events), key=lambda row: _date_sort_key(row["timestamp"]), reverse=True)

    summary = _summary(repository_rows, event_rows)
    languages = _language_breakdown(repository_rows)

    return {
        "title": title,
        "generated_at": generated.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "summary": summary,
        "languages": languages,
        "repositories": repository_rows,
        "recent_events": event_rows[:100],
        "attention": _attention_queue(repository_rows),
    }


def _dedupe_repos(repo_metrics: list[RepoMetric]) -> list[RepoMetric]:
    merged: dict[str, RepoMetric] = {}
    for metric in repo_metrics:
        key = _repo_key(metric.full_name)
        existing = merged.get(key)
        if existing is None or _date_sort_key(metric.updated_at or metric.last_commit_at) >= _date_sort_key(
            existing.updated_at or existing.last_commit_at
        ):
            merged[key] = metric
    return list(merged.values())


def _events_by_repo(events: list[ChainlogEvent]) -> dict[str, list[ChainlogEvent]]:
    grouped: dict[str, list[ChainlogEvent]] = defaultdict(list)
    for event in events:
        grouped[_repo_key(event.repo)].append(event)
        if "/" in event.repo:
            grouped[_repo_key(event.repo.split("/")[-1])].append(event)
    for repo_events in grouped.values():
        repo_events.sort(key=lambda event: _date_sort_key(event.timestamp), reverse=True)
    return grouped


def _repository_row(metric: RepoMetric, events_by_repo: dict[str, list[ChainlogEvent]]) -> dict[str, Any]:
    repo_events = events_by_repo.get(_repo_key(metric.full_name)) or events_by_repo.get(_repo_key(metric.name)) or []
    latest_event = repo_events[0] if repo_events else None
    event_count = max(metric.chainlog_events, len(repo_events))
    status = metric.chainlog_status or ("active" if event_count else "untracked")

    return {
        **metric.to_dict(),
        "chainlog_status": status,
        "chainlog_events": event_count,
        "latest_event_at": latest_event.timestamp if latest_event else "",
        "latest_event_type": latest_event.type if latest_event else "",
        "attention_reasons": _attention_reasons(metric, status, event_count),
    }


def _summary(repositories: list[dict[str, Any]], events: list[dict[str, Any]]) -> dict[str, Any]:
    scores = [repo["health_score"] for repo in repositories if repo["health_score"] is not None]
    status_counts = Counter(repo["chainlog_status"] or "unknown" for repo in repositories)
    return {
        "total_repositories": len(repositories),
        "total_stars": sum(repo["stars"] for repo in repositories),
        "total_forks": sum(repo["forks"] for repo in repositories),
        "open_issues": sum(repo["open_issues"] for repo in repositories),
        "chainlog_events": sum(repo["chainlog_events"] for repo in repositories) or len(events),
        "average_health": round(sum(scores) / len(scores), 1) if scores else None,
        "languages": len({repo["language"] for repo in repositories if repo["language"]}),
        "archived": sum(1 for repo in repositories if repo["archived"]),
        "private": sum(1 for repo in repositories if repo["private"]),
        "status_counts": dict(sorted(status_counts.items())),
    }


def _language_breakdown(repositories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    totals: dict[str, dict[str, Any]] = {}
    for repo in repositories:
        language = repo["language"] or "Unknown"
        totals.setdefault(language, {"language": language, "repositories": 0, "stars": 0, "open_issues": 0})
        totals[language]["repositories"] += 1
        totals[language]["stars"] += repo["stars"]
        totals[language]["open_issues"] += repo["open_issues"]
    return sorted(totals.values(), key=lambda row: (-row["repositories"], row["language"].lower()))


def _attention_queue(repositories: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates = [repo for repo in repositories if repo["attention_reasons"]]
    candidates.sort(
        key=lambda repo: (
            repo["health_score"] if repo["health_score"] is not None else 101,
            -repo["open_issues"],
            repo["full_name"].lower(),
        )
    )
    return candidates[:12]


def _attention_reasons(metric: RepoMetric, status: str, event_count: int) -> list[str]:
    reasons: list[str] = []
    if metric.health_score is not None and metric.health_score < 70:
        reasons.append("Health below 70")
    if metric.open_issues >= 20:
        reasons.append("High open issue count")
    if status.lower() in {"needs-attention", "risk", "warning", "blocked", "stale"}:
        reasons.append("Chainlog status requires review")
    if event_count == 0:
        reasons.append("No Chainlog events")
    if metric.archived:
        reasons.append("Repository archived")
    return reasons


def _repo_key(value: str) -> str:
    text = str(value or "").strip().lower()
    if "github.com/" in text:
        text = text.split("github.com/", 1)[1]
    text = text.removeprefix("https://").removeprefix("http://").removesuffix(".git")
    return text.strip("/")


def _date_sort_key(value: str) -> datetime:
    if not value:
        return datetime.min.replace(tzinfo=timezone.utc)
    text = str(value).strip()
    if text.endswith("Z"):
        text = f"{text[:-1]}+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return datetime.min.replace(tzinfo=timezone.utc)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)
