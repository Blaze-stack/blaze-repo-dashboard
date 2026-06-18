"""Render dashboard payloads to static GitHub Pages assets."""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any


def render_dashboard(dashboard: dict[str, Any], output_dir: str | Path) -> list[Path]:
    """Write index.html and local assets for a static dashboard."""

    output = Path(output_dir)
    assets = output / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    files = [
        output / "index.html",
        assets / "styles.css",
        assets / "dashboard.js",
    ]
    files[0].write_text(_html_document(dashboard), encoding="utf-8")
    files[1].write_text(STYLES_CSS, encoding="utf-8")
    files[2].write_text(DASHBOARD_JS, encoding="utf-8")
    return files


def _html_document(dashboard: dict[str, Any]) -> str:
    title = html.escape(str(dashboard["title"]))
    generated = html.escape(str(dashboard["generated_at"]))
    summary = dashboard["summary"]
    repositories = dashboard["repositories"]
    languages = dashboard["languages"]
    recent_events = dashboard["recent_events"]
    attention = dashboard["attention"]
    json_payload = _safe_json(dashboard)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <link rel="stylesheet" href="assets/styles.css">
</head>
<body>
  <header class="hero">
    <div class="hero__copy">
      <p class="eyebrow">Blaze Stack Repository Pulse</p>
      <h1>{title}</h1>
      <p class="lede">Local repo-pulse and Chainlog exports, summarized for GitHub Pages.</p>
    </div>
    <div class="hero__meta">
      <span>Generated</span>
      <strong>{generated}</strong>
    </div>
  </header>

  <main class="shell">
    <section class="summary-grid" aria-label="Summary">
      {_summary_card("Repositories", summary["total_repositories"])}
      {_summary_card("Stars", summary["total_stars"])}
      {_summary_card("Open Issues", summary["open_issues"])}
      {_summary_card("Chainlog Events", summary["chainlog_events"])}
      {_summary_card("Average Health", _format_health(summary["average_health"]))}
      {_summary_card("Languages", summary["languages"])}
    </section>

    <section class="layout">
      <div class="panel panel--wide">
        <div class="panel__header">
          <div>
            <p class="eyebrow">Inventory</p>
            <h2>Repository Index</h2>
          </div>
          <span id="repo-count" class="count">{len(repositories)} repos</span>
        </div>
        <div class="filters" aria-label="Repository filters">
          <label>
            <span>Search</span>
            <input id="search-input" type="search" placeholder="Repo, topic, status, language">
          </label>
          <label>
            <span>Language</span>
            <select id="language-filter">
              <option value="">All languages</option>
              {_language_options(languages)}
            </select>
          </label>
          <label>
            <span>Status</span>
            <select id="status-filter">
              <option value="">All statuses</option>
              {_status_options(summary["status_counts"])}
            </select>
          </label>
          <label>
            <span>Health</span>
            <select id="health-filter">
              <option value="">All health</option>
              <option value="strong">85+</option>
              <option value="watch">70-84</option>
              <option value="risk">Below 70</option>
              <option value="unknown">Unknown</option>
            </select>
          </label>
          <label>
            <span>Sort</span>
            <select id="sort-select">
              <option value="stars">Stars</option>
              <option value="issues">Open issues</option>
              <option value="events">Chainlog events</option>
              <option value="health">Health</option>
              <option value="name">Name</option>
            </select>
          </label>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Repository</th>
                <th>Language</th>
                <th>Status</th>
                <th>Health</th>
                <th>Stars</th>
                <th>Issues</th>
                <th>Events</th>
                <th>Updated</th>
              </tr>
            </thead>
            <tbody id="repo-rows">
              {_repo_rows(repositories)}
            </tbody>
          </table>
        </div>
      </div>

      <aside class="stack">
        <section class="panel">
          <div class="panel__header">
            <div>
              <p class="eyebrow">Languages</p>
              <h2>Mix</h2>
            </div>
          </div>
          <div class="bars">
            {_language_bars(languages, summary["total_repositories"])}
          </div>
        </section>

        <section class="panel">
          <div class="panel__header">
            <div>
              <p class="eyebrow">Review</p>
              <h2>Attention Queue</h2>
            </div>
          </div>
          <div class="attention-list">
            {_attention_items(attention)}
          </div>
        </section>
      </aside>
    </section>

    <section class="panel">
      <div class="panel__header">
        <div>
          <p class="eyebrow">Chainlog</p>
          <h2>Recent Events</h2>
        </div>
      </div>
      <div class="event-grid">
        {_event_items(recent_events)}
      </div>
    </section>
  </main>

  <script id="dashboard-data" type="application/json">{json_payload}</script>
  <script src="assets/dashboard.js"></script>
</body>
</html>
"""


def _summary_card(label: str, value: Any) -> str:
    return f"""<article class="summary-card">
        <span>{html.escape(label)}</span>
        <strong>{html.escape(str(value))}</strong>
      </article>"""


def _language_options(languages: list[dict[str, Any]]) -> str:
    return "\n".join(
        f'<option value="{html.escape(row["language"])}">{html.escape(row["language"])}</option>' for row in languages
    )


def _status_options(status_counts: dict[str, int]) -> str:
    return "\n".join(
        f'<option value="{html.escape(status)}">{html.escape(status)} ({count})</option>'
        for status, count in sorted(status_counts.items())
    )


def _repo_rows(repositories: list[dict[str, Any]]) -> str:
    return "\n".join(_repo_row(repo) for repo in repositories)


def _repo_row(repo: dict[str, Any]) -> str:
    health = _format_health(repo["health_score"])
    updated = repo["last_commit_at"] or repo["updated_at"] or repo["latest_event_at"] or "Unknown"
    repo_link = _repo_link(repo)
    topics = ", ".join(repo["topics"][:4])
    description = repo["description"] or topics
    return f"""<tr>
        <td>
          <div class="repo-cell">
            {repo_link}
            <span>{html.escape(description)}</span>
          </div>
        </td>
        <td>{html.escape(repo["language"] or "Unknown")}</td>
        <td><span class="pill">{html.escape(repo["chainlog_status"])}</span></td>
        <td>{html.escape(health)}</td>
        <td>{repo["stars"]}</td>
        <td>{repo["open_issues"]}</td>
        <td>{repo["chainlog_events"]}</td>
        <td>{html.escape(updated)}</td>
      </tr>"""


def _repo_link(repo: dict[str, Any]) -> str:
    label = html.escape(repo["full_name"])
    url = _safe_href(repo["url"])
    if url:
        return f'<a href="{html.escape(url)}">{label}</a>'
    return f"<strong>{label}</strong>"


def _safe_href(value: str) -> str:
    url = str(value or "").strip()
    if url.lower().startswith(("https://", "http://")):
        return url
    return ""


def _language_bars(languages: list[dict[str, Any]], total_repositories: int) -> str:
    if not languages:
        return '<p class="empty">No language data found.</p>'
    total = max(total_repositories, 1)
    items = []
    for row in languages:
        percent = round((row["repositories"] / total) * 100)
        items.append(
            f"""<div class="bar-row">
          <div><strong>{html.escape(row["language"])}</strong><span>{row["repositories"]} repos</span></div>
          <div class="bar"><span style="width: {percent}%"></span></div>
        </div>"""
        )
    return "\n".join(items)


def _attention_items(attention: list[dict[str, Any]]) -> str:
    if not attention:
        return '<p class="empty">No repositories currently require attention.</p>'
    return "\n".join(
        f"""<article class="attention-item">
        <strong>{html.escape(repo["full_name"])}</strong>
        <span>{html.escape("; ".join(repo["attention_reasons"]))}</span>
      </article>"""
        for repo in attention
    )


def _event_items(events: list[dict[str, Any]]) -> str:
    if not events:
        return '<p class="empty">No Chainlog events supplied.</p>'
    return "\n".join(
        f"""<article class="event-card">
        <span class="pill">{html.escape(event["type"])}</span>
        <strong>{html.escape(event["title"])}</strong>
        <span>{html.escape(event["repo"])} - {html.escape(event["timestamp"] or "Unknown time")}</span>
      </article>"""
        for event in events[:12]
    )


def _format_health(value: float | None) -> str:
    if value is None:
        return "Unknown"
    if float(value).is_integer():
        return str(int(value))
    return f"{value:.1f}"


def _safe_json(data: dict[str, Any]) -> str:
    return (
        json.dumps(data, ensure_ascii=True, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


STYLES_CSS = """
:root {
  color-scheme: light;
  --bg: #f6f7f9;
  --panel: #ffffff;
  --ink: #18202f;
  --muted: #627083;
  --line: #dce2ea;
  --accent: #d64545;
  --accent-2: #0c8b7d;
  --accent-3: #f0b33d;
  --shadow: 0 20px 60px rgba(24, 32, 47, 0.08);
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  min-width: 320px;
  background: var(--bg);
  color: var(--ink);
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

a {
  color: inherit;
  text-decoration-color: rgba(214, 69, 69, 0.45);
  text-underline-offset: 0.2em;
}

.hero {
  display: flex;
  justify-content: space-between;
  gap: 32px;
  align-items: flex-end;
  padding: 48px min(5vw, 72px) 28px;
  background: #111827;
  color: #ffffff;
  border-bottom: 5px solid var(--accent);
}

.hero h1,
.panel h2 {
  margin: 0;
  letter-spacing: 0;
}

.hero h1 {
  max-width: 900px;
  font-size: clamp(2rem, 5vw, 4.75rem);
  line-height: 0.95;
}

.lede {
  margin: 18px 0 0;
  color: #cad3df;
  font-size: 1.05rem;
}

.hero__meta {
  min-width: 220px;
  padding: 16px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.08);
}

.hero__meta span,
.summary-card span,
.repo-cell span,
.bar-row span,
.event-card span,
.attention-item span,
.filters span {
  color: var(--muted);
}

.hero__meta span {
  display: block;
  color: #aeb8c5;
  font-size: 0.76rem;
  text-transform: uppercase;
}

.hero__meta strong {
  display: block;
  margin-top: 8px;
  word-break: break-word;
}

.shell {
  width: min(1480px, 100%);
  margin: 0 auto;
  padding: 28px min(5vw, 72px) 56px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(130px, 1fr));
  gap: 14px;
  margin-bottom: 18px;
}

.summary-card,
.panel {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  box-shadow: var(--shadow);
}

.summary-card {
  padding: 18px;
}

.summary-card span,
.eyebrow {
  display: block;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.summary-card strong {
  display: block;
  margin-top: 8px;
  font-size: 1.8rem;
}

.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 18px;
  align-items: start;
}

.stack {
  display: grid;
  gap: 18px;
}

.panel {
  padding: 20px;
  overflow: hidden;
}

.panel--wide {
  min-width: 0;
}

.panel__header {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  align-items: center;
  margin-bottom: 18px;
}

.eyebrow {
  margin: 0 0 6px;
  color: var(--accent);
}

.count,
.pill {
  display: inline-flex;
  align-items: center;
  min-height: 28px;
  padding: 4px 10px;
  border: 1px solid #cfd8e3;
  border-radius: 999px;
  background: #f8fafc;
  color: #445064;
  font-size: 0.82rem;
  font-weight: 700;
}

.filters {
  display: grid;
  grid-template-columns: minmax(220px, 1.4fr) repeat(4, minmax(128px, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}

.filters label {
  display: grid;
  gap: 6px;
}

.filters span {
  font-size: 0.72rem;
  font-weight: 700;
  text-transform: uppercase;
}

input,
select {
  width: 100%;
  min-height: 40px;
  border: 1px solid #ccd5df;
  border-radius: 8px;
  background: #ffffff;
  color: var(--ink);
  font: inherit;
  padding: 8px 10px;
}

.table-wrap {
  overflow-x: auto;
}

table {
  width: 100%;
  min-width: 940px;
  border-collapse: collapse;
}

th,
td {
  padding: 14px 12px;
  border-top: 1px solid var(--line);
  text-align: left;
  vertical-align: top;
}

th {
  color: #59667a;
  font-size: 0.75rem;
  text-transform: uppercase;
}

.repo-cell {
  display: grid;
  gap: 5px;
  min-width: 260px;
}

.repo-cell a,
.repo-cell strong {
  font-weight: 800;
}

.repo-cell span {
  max-width: 520px;
  font-size: 0.88rem;
}

.bars,
.attention-list,
.event-grid {
  display: grid;
  gap: 12px;
}

.bar-row {
  display: grid;
  gap: 8px;
}

.bar-row > div:first-child {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.bar {
  height: 9px;
  overflow: hidden;
  border-radius: 999px;
  background: #edf1f6;
}

.bar span {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--accent), var(--accent-3), var(--accent-2));
}

.attention-item,
.event-card {
  display: grid;
  gap: 7px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: #fbfcfe;
}

.event-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.empty {
  margin: 0;
  color: var(--muted);
}

@media (max-width: 1120px) {
  .summary-grid,
  .layout,
  .event-grid {
    grid-template-columns: 1fr 1fr;
  }

  .panel--wide {
    grid-column: 1 / -1;
  }

  .filters {
    grid-template-columns: 1fr 1fr;
  }
}

@media (max-width: 720px) {
  .hero {
    display: grid;
    padding-top: 34px;
  }

  .summary-grid,
  .layout,
  .event-grid,
  .filters {
    grid-template-columns: 1fr;
  }

  .summary-card strong {
    font-size: 1.45rem;
  }
}
"""


DASHBOARD_JS = """
(() => {
  const dataElement = document.getElementById("dashboard-data");
  if (!dataElement) return;

  const data = JSON.parse(dataElement.textContent);
  const repositories = data.repositories || [];
  const tbody = document.getElementById("repo-rows");
  const count = document.getElementById("repo-count");
  const controls = {
    search: document.getElementById("search-input"),
    language: document.getElementById("language-filter"),
    status: document.getElementById("status-filter"),
    health: document.getElementById("health-filter"),
    sort: document.getElementById("sort-select"),
  };

  const escapeHtml = (value) => String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");

  const healthLabel = (value) => {
    if (value === null || value === undefined || value === "") return "Unknown";
    const number = Number(value);
    return Number.isInteger(number) ? String(number) : number.toFixed(1);
  };

  const safeHref = (value) => {
    const text = String(value || "").trim();
    return /^https?:\\/\\//i.test(text) ? text : "";
  };

  const passesHealth = (repo, filter) => {
    if (!filter) return true;
    const score = repo.health_score;
    if (filter === "unknown") return score === null || score === undefined;
    if (score === null || score === undefined) return false;
    if (filter === "strong") return score >= 85;
    if (filter === "watch") return score >= 70 && score < 85;
    if (filter === "risk") return score < 70;
    return true;
  };

  const searchable = (repo) => [
    repo.full_name,
    repo.description,
    repo.language,
    repo.chainlog_status,
    ...(repo.topics || []),
  ].join(" ").toLowerCase();

  const sortRows = (rows, sortKey) => {
    const copy = [...rows];
    const byName = (a, b) => a.full_name.localeCompare(b.full_name);
    if (sortKey === "name") return copy.sort(byName);
    if (sortKey === "issues") return copy.sort((a, b) => b.open_issues - a.open_issues || byName(a, b));
    if (sortKey === "events") return copy.sort((a, b) => b.chainlog_events - a.chainlog_events || byName(a, b));
    if (sortKey === "health") {
      return copy.sort((a, b) => (b.health_score ?? -1) - (a.health_score ?? -1) || byName(a, b));
    }
    return copy.sort((a, b) => b.stars - a.stars || byName(a, b));
  };

  const rowTemplate = (repo) => {
    const updated = repo.last_commit_at || repo.updated_at || repo.latest_event_at || "Unknown";
    const href = safeHref(repo.url);
    const link = href
      ? `<a href="${escapeHtml(href)}">${escapeHtml(repo.full_name)}</a>`
      : `<strong>${escapeHtml(repo.full_name)}</strong>`;
    const detail = repo.description || (repo.topics || []).slice(0, 4).join(", ");
    return `<tr>
      <td><div class="repo-cell">${link}<span>${escapeHtml(detail)}</span></div></td>
      <td>${escapeHtml(repo.language || "Unknown")}</td>
      <td><span class="pill">${escapeHtml(repo.chainlog_status || "unknown")}</span></td>
      <td>${escapeHtml(healthLabel(repo.health_score))}</td>
      <td>${Number(repo.stars || 0)}</td>
      <td>${Number(repo.open_issues || 0)}</td>
      <td>${Number(repo.chainlog_events || 0)}</td>
      <td>${escapeHtml(updated)}</td>
    </tr>`;
  };

  const render = () => {
    const query = (controls.search?.value || "").trim().toLowerCase();
    const language = controls.language?.value || "";
    const status = controls.status?.value || "";
    const health = controls.health?.value || "";
    const sort = controls.sort?.value || "stars";

    const filtered = repositories.filter((repo) => {
      if (query && !searchable(repo).includes(query)) return false;
      if (language && repo.language !== language) return false;
      if (status && repo.chainlog_status !== status) return false;
      return passesHealth(repo, health);
    });

    const sorted = sortRows(filtered, sort);
    tbody.innerHTML = sorted.map(rowTemplate).join("");
    count.textContent = `${sorted.length} repo${sorted.length === 1 ? "" : "s"}`;
  };

  Object.values(controls).forEach((control) => {
    if (control) control.addEventListener("input", render);
  });
  render();
})();
"""
