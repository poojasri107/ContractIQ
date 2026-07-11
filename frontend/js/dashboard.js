/* ============================================================
   dashboard.js
   Loads aggregate stats from /api/dashboard/stats and renders
   stat cards, the recent-contracts list, and a simple CSS-only
   risk breakdown bar chart (no chart library needed).
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  requireAuth();
  renderSidebar("dashboard");

  try {
    const { stats } = await apiRequest("/dashboard/stats");
    renderStatGrid(stats);
    renderRecent(stats.recent_contracts);
    renderRiskBreakdown(stats.risk_breakdown, stats.analyzed_count);
  } catch (err) {
    showToast(err.message, "error");
  }
});

function renderStatGrid(stats) {
  const grid = document.getElementById("statGrid");
  const avgTrust = stats.avg_trust_score !== null ? stats.avg_trust_score : "—";

  grid.innerHTML = `
    <div class="card stat-card">
      <div class="label">Total Contracts</div>
      <div class="value">${stats.total_contracts}</div>
    </div>
    <div class="card stat-card">
      <div class="label">Analyzed</div>
      <div class="value">${stats.analyzed_count}</div>
    </div>
    <div class="card stat-card">
      <div class="label">Avg. Trust Score</div>
      <div class="value">${avgTrust}</div>
    </div>
    <div class="card stat-card">
      <div class="label">Pending Analysis</div>
      <div class="value">${stats.total_contracts - stats.analyzed_count}</div>
    </div>
  `;
}

function renderRecent(contracts) {
  const el = document.getElementById("recentList");
  if (!contracts || contracts.length === 0) {
    el.innerHTML = `<div class="empty-state"><div class="icon">&#128196;</div>No contracts yet. <a href="upload.html" style="color:var(--gold); font-weight:600;">Upload your first one</a>.</div>`;
    return;
  }

  el.innerHTML = contracts
    .map(
      (c) => `
      <div class="history-card" style="padding:12px 4px; border:none; border-bottom:1px solid var(--line);">
        <div class="trust-seal small" style="--pct:${c.trust_score || 0};">
          <div class="seal-inner"><div class="seal-score">${c.trust_score ?? "–"}</div></div>
        </div>
        <div>
          <div class="hc-name">${escapeHtml(c.original_filename)}</div>
          <div class="hc-meta">${formatDate(c.upload_date)}</div>
        </div>
        <div>${c.risk_level ? `<span class="badge risk-${c.risk_level}">${c.risk_level}</span>` : `<span class="badge neutral">Pending</span>`}</div>
        <a class="btn btn-outline btn-sm" href="analysis.html?id=${c.id}">View</a>
      </div>
    `
    )
    .join("");
}

function renderRiskBreakdown(breakdown, total) {
  const el = document.getElementById("riskBreakdown");
  if (!breakdown || breakdown.length === 0 || !total) {
    el.innerHTML = `<div class="empty-state" style="padding:30px 10px;">No analyzed contracts yet.</div>`;
    return;
  }

  const order = ["High", "Medium", "Low"];
  const map = {};
  breakdown.forEach((b) => (map[b.risk_level] = b.count));

  el.innerHTML = order
    .map((level) => {
      const count = map[level] || 0;
      const pct = total ? Math.round((count / total) * 100) : 0;
      const colorVar = level === "High" ? "var(--risk-high)" : level === "Medium" ? "var(--risk-medium)" : "var(--risk-low)";
      return `
        <div style="margin-bottom:14px;">
          <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px;">
            <span>${level} risk</span><span style="color:var(--text-muted);">${count}</span>
          </div>
          <div class="progress-track">
            <div class="progress-fill" style="width:${pct}%; background:${colorVar};"></div>
          </div>
        </div>
      `;
    })
    .join("");
}
