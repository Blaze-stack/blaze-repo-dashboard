# blaze-repo-dashboard

`blaze-repo-dashboard` turns local `repo-pulse-chainlog` JSON or SQLite exports into a polished static dashboard for the growing Blaze-stack GitHub and Chainlog ecosystem. It generates a self-contained `index.html` plus local CSS and JavaScript assets that can be published directly with GitHub Pages.

The tool is intentionally offline-first. It reads files you provide, performs local aggregation, and never calls the GitHub API, mutates repositories, prints tokens, or writes outside the output directory you choose.

## Features

- Load repository metrics from JSON or SQLite exports.
- Load optional Chainlog event JSON to enrich repository health and activity.
- Aggregate stars, forks, issue pressure, language mix, Chainlog status, and event volume.
- Render summary cards, language breakdowns, attention queues, recent events, and a searchable/filterable repository table.
- Write static assets suitable for GitHub Pages, Pages artifacts, or any static host.

## Install

Requires Python 3.9 or newer.

From this project folder:

```powershell
python -m pip install -e .
```

For development and tests:

```powershell
python -m pip install -e ".[dev]"
python -m pytest
```

## Inputs

### Repository metrics JSON

JSON may be a top-level list or a dictionary containing `repositories`, `repos`, `repo_metrics`, `metrics`, or `data`.

```json
{
  "repositories": [
    {
      "full_name": "Blaze-stack/chainlog-anchor",
      "description": "Anchors Chainlog proofs for repository activity.",
      "language": "Python",
      "stargazers_count": 42,
      "forks_count": 7,
      "open_issues_count": 3,
      "topics": ["chainlog", "proofs"],
      "health_score": 91,
      "chainlog_status": "healthy",
      "pushed_at": "2026-06-18T04:20:00Z"
    }
  ]
}
```

The loader accepts common GitHub export field names, including `name`, `owner`, `full_name`, `repo`, `repository`, `stars`, `forks`, `open_issues`, `stargazers_count`, `forks_count`, `open_issues_count`, `topics`, `health_score`, `chainlog_status`, `updated_at`, and `pushed_at`.

### Repository metrics SQLite

SQLite exports should contain one table with repository rows. Preferred table names are:

- `repositories`
- `repo_metrics`
- `repos`
- `metrics`

If none of those exist, the loader uses the first table with repository-like columns such as `full_name`, `name`, `repo`, or `repository`.

### Chainlog events JSON

Chainlog events are optional. JSON may be a top-level list or a dictionary containing `events`, `chainlog_events`, or `data`.

```json
{
  "events": [
    {
      "repo": "Blaze-stack/chainlog-anchor",
      "type": "release",
      "title": "Published v0.4.0 proof anchor",
      "severity": "info",
      "actor": "edie",
      "timestamp": "2026-06-18T05:10:00Z"
    }
  ]
}
```

## Build A Dashboard

Using the included fixtures:

```powershell
blaze-repo-dashboard build `
  --metrics examples/repo-pulse-export.json `
  --events examples/chainlog-events.json `
  --output site `
  --title "Blaze Stack Repository Pulse"
```

Equivalent module form:

```powershell
python -m blaze_repo_dashboard.cli build --metrics examples/repo-pulse-export.json --events examples/chainlog-events.json --output site
```

Multiple metrics inputs can be supplied by repeating `--metrics`:

```powershell
blaze-repo-dashboard build --metrics pulse.json --metrics extra.db --output site
```

## Output

The build command writes:

```text
site/
  index.html
  assets/
    dashboard.js
    styles.css
```

Open `site/index.html` locally or publish the entire `site` directory as a static artifact.

## GitHub Pages Deployment Notes

Recommended options:

1. Commit the generated `site/` directory to a `gh-pages` branch and set GitHub Pages to serve from that branch.
2. In GitHub Actions, run the build command and upload `site/` with `actions/upload-pages-artifact`, then deploy with `actions/deploy-pages`.
3. If another Blaze-stack publisher owns Pages deployment, hand it the generated `site/` directory without changing repository state from this tool.

The generator does not require GitHub credentials. If your upstream export workflow uses tokens, keep them in that workflow only. Do not place secrets in the JSON, SQLite, or generated static assets.

## Development

Run all tests:

```powershell
python -m pytest
```

Run a sample build:

```powershell
python -m blaze_repo_dashboard.cli build --metrics examples/repo-pulse-export.json --events examples/chainlog-events.json --output site
```
