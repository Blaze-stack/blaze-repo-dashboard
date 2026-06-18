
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
    return /^https?:\/\//i.test(text) ? text : "";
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
