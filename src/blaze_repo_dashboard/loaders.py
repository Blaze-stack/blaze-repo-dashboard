"""Load repo-pulse-chainlog JSON and SQLite exports."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from .models import ChainlogEvent, RepoMetric

JSON_REPO_COLLECTION_KEYS = ("repositories", "repos", "repo_metrics", "metrics", "data")
JSON_EVENT_COLLECTION_KEYS = ("events", "chainlog_events", "data")
SQLITE_REPO_TABLES = ("repositories", "repo_metrics", "repos", "metrics")
SQLITE_EVENT_TABLES = ("chainlog_events", "events", "repo_events")
SQLITE_SUFFIXES = {".db", ".sqlite", ".sqlite3"}


def load_repo_metrics(path: str | Path) -> list[RepoMetric]:
    """Load and normalize repository metrics from a JSON or SQLite export."""

    source = Path(path)
    _ensure_readable(source)
    records = (
        _load_sqlite_records(source, SQLITE_REPO_TABLES, ("full_name", "name", "repo", "repository"))
        if source.suffix.lower() in SQLITE_SUFFIXES
        else _load_json_records(source, JSON_REPO_COLLECTION_KEYS)
    )
    return [_normalize_repo_metric(record) for record in records]


def load_chainlog_events(path: str | Path | None) -> list[ChainlogEvent]:
    """Load and normalize optional Chainlog events from JSON or SQLite."""

    if path is None:
        return []
    source = Path(path)
    _ensure_readable(source)
    records = (
        _load_sqlite_records(source, SQLITE_EVENT_TABLES, ("repo", "repository", "type", "event_type"))
        if source.suffix.lower() in SQLITE_SUFFIXES
        else _load_json_records(source, JSON_EVENT_COLLECTION_KEYS)
    )
    return [_normalize_chainlog_event(record) for record in records]


def _ensure_readable(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Input file does not exist: {path}")
    if not path.is_file():
        raise ValueError(f"Input path is not a file: {path}")


def _load_json_records(path: Path, collection_keys: Iterable[str]) -> list[dict[str, Any]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc

    records = _extract_collection(payload, collection_keys)
    normalized: list[dict[str, Any]] = []
    for record in records:
        if isinstance(record, dict):
            normalized.append(record)
        else:
            raise ValueError(f"Expected object records in {path}, got {type(record).__name__}")
    return normalized


def _extract_collection(payload: Any, collection_keys: Iterable[str]) -> list[Any]:
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        raise ValueError("Export must be a JSON object or array.")

    for key in collection_keys:
        value = _case_get(payload, key)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            nested = _extract_collection(value, collection_keys)
            if nested:
                return nested

    if _looks_like_single_record(payload):
        return [payload]
    raise ValueError(f"Could not find a record collection. Expected one of: {', '.join(collection_keys)}")


def _load_sqlite_records(path: Path, candidate_tables: Iterable[str], required_columns: Iterable[str]) -> list[dict[str, Any]]:
    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        table_name = _pick_sqlite_table(connection, tuple(candidate_tables), tuple(required_columns))
        quoted = table_name.replace('"', '""')
        rows = connection.execute(f'SELECT * FROM "{quoted}"').fetchall()
        return [dict(row) for row in rows]


def _pick_sqlite_table(
    connection: sqlite3.Connection,
    candidate_tables: tuple[str, ...],
    required_columns: tuple[str, ...],
) -> str:
    table_rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    tables = [row["name"] for row in table_rows]
    if not tables:
        raise ValueError("SQLite export does not contain user tables.")

    table_lookup = {table.lower(): table for table in tables}
    for candidate in candidate_tables:
        actual = table_lookup.get(candidate.lower())
        if actual and _table_has_any_column(connection, actual, required_columns):
            return actual

    for table in tables:
        if _table_has_any_column(connection, table, required_columns):
            return table
    raise ValueError(
        "SQLite export does not contain a compatible table. "
        f"Looked for columns like: {', '.join(required_columns)}"
    )


def _table_has_any_column(connection: sqlite3.Connection, table_name: str, required_columns: tuple[str, ...]) -> bool:
    quoted = table_name.replace('"', '""')
    columns = connection.execute(f'PRAGMA table_info("{quoted}")').fetchall()
    lower_columns = {row["name"].lower() for row in columns}
    return any(column.lower() in lower_columns for column in required_columns)


def _normalize_repo_metric(item: dict[str, Any]) -> RepoMetric:
    full_name = _coalesce(item, "full_name", "fullName", "repository_full_name", "repo_full_name")
    repository = _coalesce(item, "repository", "repo")
    repo_owner = ""
    repo_name = ""

    if isinstance(repository, dict):
        full_name = full_name or _coalesce(repository, "full_name", "fullName")
        repo_name = _text(_coalesce(repository, "name"))
        repo_owner = _owner_text(_coalesce(repository, "owner", "organization", "org"))
    elif repository and not full_name:
        full_name = _text(repository)

    owner = _owner_text(_coalesce(item, "owner", "organization", "org")) or repo_owner
    name = _text(_coalesce(item, "name", "repo_name", "repository_name")) or repo_name

    if full_name:
        full_name_text = _clean_repo_name(_text(full_name))
        if "/" in full_name_text:
            inferred_owner, inferred_name = full_name_text.split("/", 1)
            owner = owner or inferred_owner
            name = name or inferred_name
        else:
            name = name or full_name_text

    if not name:
        raise ValueError(f"Repository record is missing a name or full_name: {item!r}")

    return RepoMetric(
        name=name,
        owner=owner,
        description=_text(_coalesce(item, "description", "summary")),
        language=_text(_coalesce(item, "language", "primary_language")),
        stars=_to_int(_coalesce(item, "stargazers_count", "stars", "star_count")),
        forks=_to_int(_coalesce(item, "forks_count", "forks", "fork_count")),
        open_issues=_to_int(_coalesce(item, "open_issues_count", "open_issues", "issues_open", "openIssues")),
        watchers=_to_int(_coalesce(item, "watchers_count", "watchers", "subscribers_count")),
        default_branch=_text(_coalesce(item, "default_branch", "defaultBranch")),
        license=_license_text(_coalesce(item, "license", "license_name", "spdx_id")),
        homepage=_text(_coalesce(item, "homepage", "homepage_url", "pages_url")),
        url=_text(_coalesce(item, "html_url", "url", "web_url")),
        topics=_to_topics(_coalesce(item, "topics", "tags")),
        health_score=_to_optional_float(_coalesce(item, "health_score", "health", "score", "pulse_score")),
        chainlog_status=_text(_coalesce(item, "chainlog_status", "status", "risk_status")),
        chainlog_events=_to_int(_coalesce(item, "chainlog_events", "event_count", "events_count")),
        last_commit_at=_text(
            _coalesce(item, "last_commit_at", "latest_commit_at", "pushed_at", "last_activity_at")
        ),
        updated_at=_text(_coalesce(item, "updated_at", "last_seen_at", "scanned_at")),
        archived=_to_bool(_coalesce(item, "archived", "is_archived")),
        private=_to_bool(_coalesce(item, "private", "is_private")),
        extra={str(key): value for key, value in item.items() if key not in {"token", "access_token", "secret"}},
    )


def _normalize_chainlog_event(item: dict[str, Any]) -> ChainlogEvent:
    repository = _coalesce(item, "repo", "repository", "repository_full_name", "repo_name", "full_name", "project")
    repo = ""
    if isinstance(repository, dict):
        repo = _text(_coalesce(repository, "full_name", "fullName", "name"))
    else:
        repo = _text(repository)

    if not repo:
        raise ValueError(f"Chainlog event is missing a repository reference: {item!r}")

    event_type = _text(_coalesce(item, "type", "event_type", "kind", "category")) or "event"
    title = _text(_coalesce(item, "title", "name", "message", "summary")) or event_type
    timestamp = _text(_coalesce(item, "timestamp", "created_at", "occurred_at", "date", "time"))

    return ChainlogEvent(
        repo=_clean_repo_name(repo),
        type=event_type,
        title=title,
        timestamp=timestamp,
        actor=_text(_coalesce(item, "actor", "user", "author")),
        severity=_text(_coalesce(item, "severity", "level", "status")),
        url=_text(_coalesce(item, "url", "html_url", "link")),
        summary=_text(_coalesce(item, "summary", "body", "description")),
        extra={str(key): value for key, value in item.items() if key not in {"token", "access_token", "secret"}},
    )


def _case_get(mapping: dict[str, Any], key: str) -> Any:
    if key in mapping:
        return mapping[key]
    lower_key = key.lower()
    for actual_key, value in mapping.items():
        if str(actual_key).lower() == lower_key:
            return value
    return None


def _coalesce(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = _case_get(mapping, key)
        if value not in (None, ""):
            return value
    return None


def _looks_like_single_record(payload: dict[str, Any]) -> bool:
    record_keys = {
        "full_name",
        "fullname",
        "repo",
        "repository",
        "name",
        "type",
        "event_type",
        "timestamp",
        "created_at",
    }
    return any(str(key).lower() in record_keys for key in payload)


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _owner_text(value: Any) -> str:
    if isinstance(value, dict):
        return _text(_coalesce(value, "login", "name", "owner"))
    return _text(value)


def _license_text(value: Any) -> str:
    if isinstance(value, dict):
        return _text(_coalesce(value, "spdx_id", "key", "name"))
    return _text(value)


def _to_int(value: Any) -> int:
    if value in (None, ""):
        return 0
    if isinstance(value, bool):
        return int(value)
    try:
        return int(float(str(value).replace(",", "")))
    except (TypeError, ValueError):
        return 0


def _to_optional_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def _to_topics(value: Any) -> tuple[str, ...]:
    if value in (None, ""):
        return ()
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("["):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = text
            else:
                return _to_topics(parsed)
        return tuple(part.strip() for part in text.split(",") if part.strip())
    if isinstance(value, Iterable) and not isinstance(value, (bytes, dict)):
        return tuple(_text(part) for part in value if _text(part))
    return (_text(value),)


def _clean_repo_name(value: str) -> str:
    text = value.strip()
    if "github.com/" in text:
        text = text.split("github.com/", 1)[1]
    text = text.removeprefix("https://").removeprefix("http://")
    text = text.removesuffix(".git")
    return text.strip("/")
