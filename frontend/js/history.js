/* ============================================================
   history.js
   Fetches the user's full contract list and renders it as a
   scannable list of cards with risk badge, trust seal, and
   view/delete actions.
   ============================================================ */

document.addEventListener("DOMContentLoaded", async () => {
  requireAuth();
  renderSidebar("history");
  await loadHistory();
});

async function loadHistory() {
  const container = document.getElementById("historyContainer");
  try {
    const { contracts } = await apiRequest("/contracts");

    if (!contracts || contracts.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <div class="icon">&#128193;</div>
          <p>No contracts uploaded yet.</p>
          <a href="upload.html" class="btn btn-gold" style="display:inline-flex;">Upload your first contract</a>
        </div>`;
      return;
    }

    container.innerHTML = contracts
      .map(
        (c) => `
        <div class="history-card">
          <div class="trust-seal small" style="--pct:${c.trust_score || 0};">
            <div class="seal-inner"><div class="seal-score">${c.trust_score ?? "–"}</div></div>
          </div>
          <div>
            <div class="hc-name">${escapeHtml(c.original_filename)}</div>
            <div class="hc-meta">${formatDate(c.upload_date)} · ${c.page_count} page(s)</div>
          </div>
          <div class="hc-risk">
            ${c.risk_level ? `<span class="badge risk-${c.risk_level}">${c.risk_level}</span>` : `<span class="badge neutral">${c.status}</span>`}
          </div>
          <div class="hc-actions" style="display:flex; gap:8px;">
            <a class="btn btn-outline btn-sm" href="analysis.html?id=${c.id}">View</a>
            <button class="btn btn-danger btn-sm" onclick="deleteContract(${c.id})">Delete</button>
          </div>
        </div>
      `
      )
      .join("");
  } catch (err) {
    container.innerHTML = `<div class="empty-state">Could not load history: ${escapeHtml(err.message)}</div>`;
  }
}

async function deleteContract(id) {
  if (!confirm("Delete this contract permanently?")) return;
  try {
    await apiRequest(`/contracts/${id}`, { method: "DELETE" });
    showToast("Contract deleted.", "success");
    await loadHistory();
  } catch (err) {
    showToast(err.message, "error");
  }
}
