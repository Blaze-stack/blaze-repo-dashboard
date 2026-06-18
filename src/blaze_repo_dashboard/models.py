"""Shared data models for repository pulse and Chainlog exports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class RepoMetric:
    """Normalized repository-level metrics from JSON or SQLite exports."""

    name: str
    owner: str = ""
    description: str = ""
    language: str = ""
    stars: int = 0
    forks: int = 0
    open_issues: int = 0
    watchers: int = 0
    default_branch: str = ""
    license: str = ""
    homepage: str = ""
    url: str = ""
    topics: tuple[str, ...] = ()
    health_score: float | None = None
    chainlog_status: str = ""
    chainlog_events: int = 0
    last_commit_at: str = ""
    updated_at: str = ""
    archived: bool = False
    private: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def full_name(self) -> str:
        if "/" in self.name or not self.owner:
            return self.name
        return f"{self.owner}/{self.name}"

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("extra", None)
        data["full_name"] = self.full_name
        data["topics"] = list(self.topics)
        return data


@dataclass(frozen=True)
class ChainlogEvent:
    """Normalized Chainlog event attached to a repository."""

    repo: str
    type: str
    title: str
    timestamp: str
    actor: str = ""
    severity: str = ""
    url: str = ""
    summary: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("extra", None)
        return data
