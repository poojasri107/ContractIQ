/* ============================================================
   analysis.js
   Loads a single contract + its AI analysis, renders every section
   (summary, trust score seal, clauses, missing clauses, negotiation
   suggestions), and drives the contract-scoped AI chat.
   ============================================================ */

const params = new URLSearchParams(window.location.search);
const contractId = params.get("id");

document.addEventListener("DOMContentLoaded", async () => {
  requireAuth();
  renderSidebar("history");

  if (!contractId) {
    window.location.href = "history.html";
    return;
  }

  document.getElementById("deleteBtn").addEventListener("click", handleDelete);
  document.getElementById("chatSendBtn").addEventListener("click", sendChatMessage);
  document.getElementById("chatInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") sendChatMessage();
  });

  await loadContract();
});

async function loadContract() {
  const loadingState = document.getElementById("loadingState");
  const notAnalyzedState = document.getElementById("notAnalyzedState");
  const content = document.getElementById("content");

  try {
    const { contract, analysis } = await apiRequest(`/contracts/${contractId}`);
    document.getElementById("contractName").textContent = contract.original_filename;
    document.getElementById("contractMeta").textContent =
      `${contract.page_count} page(s) · uploaded ${formatDate(contract.upload_date)}`;

    loadingState.classList.add("hidden");

    if (!analysis) {
      notAnalyzedState.classList.remove("hidden");
      document.getElementById("runAnalysisBtn").addEventListener("click", runAnalysis);
      return;
    }

    renderAnalysis(analysis);
    content.classList.remove("hidden");
    await loadChatHistory();
  } catch (err) {
    loadingState.classList.add("hidden");
    showToast(err.message, "error");
  }
}

async function runAnalysis() {
  const btn = document.getElementById("runAnalysisBtn");
  btn.innerHTML = `<span class="spinner"></span> Analyzing…`;
  btn.disabled = true;

  try {
    const { analysis } = await apiRequest(`/contracts/${contractId}/analyze`, { method: "POST" });
    document.getElementById("notAnalyzedState").classList.add("hidden");
    renderAnalysis(analysis);
    document.getElementById("content").classList.remove("hidden");
    showToast("Analysis complete!", "success");
  } catch (err) {
    showToast(err.message, "error");
    btn.textContent = "Run AI Analysis";
    btn.disabled = false;
  }
}

function renderAnalysis(a) {
  // Trust score seal
  const seal = document.getElementById("trustSeal");
  seal.style.setProperty("--pct", a.trust_score ?? 0);
  seal.style.setProperty("--seal-color", a.trust_color || "#B3862C");
  document.getElementById("trustScoreValue").textContent = a.trust_score ?? "–";
  document.getElementById("trustLabelChip").textContent = a.trust_label ? `${a.trust_label} trust` : "";

  // Risk badge
  const riskBadge = document.getElementById("riskBadge");
  riskBadge.textContent = `${a.risk_level} risk`;
  riskBadge.className = `badge risk-${a.risk_level}`;

  document.getElementById("contractTypeChip").textContent = a.contract_type || "";
  document.getElementById("riskReason").textContent = a.risk_reason || "";
  document.getElementById("summaryText").textContent = a.summary || "";

  // Key parties
  const parties = a.key_parties || [];
  document.getElementById("partiesChips").innerHTML = parties.length
    ? parties.map((p) => `<span class="chip">${escapeHtml(p)}</span>`).join("")
    : `<span class="chip">Not specified</span>`;

  // Trust reasons / suggestions
  renderList("trustReasons", a.trust_reasons, (r) => `<li>&#8226; ${escapeHtml(r)}</li>`);
  renderList("trustSuggestions", a.trust_suggestions, (s) => `<li>&#8226; ${escapeHtml(s)}</li>`);

  // Important clauses
  renderClauseList(
    "importantClauses",
    a.important_clauses,
    (c) => `
      <div class="clause-item">
        <div class="clause-head">
          <span class="clause-title">${escapeHtml(c.title)}</span>
          <span class="badge risk-${c.risk || "Medium"}">${c.risk || "Medium"}</span>
        </div>
        <div class="clause-desc">${escapeHtml(c.description)}</div>
      </div>
    `,
    "No specific clauses were extracted."
  );

  // Missing clauses
  renderClauseList(
    "missingClauses",
    a.missing_clauses,
    (c) => `
      <div class="clause-item missing-item">
        <div class="clause-head"><span class="clause-title">${escapeHtml(c.clause)}</span></div>
        <div class="clause-desc">${escapeHtml(c.why_it_matters)}</div>
      </div>
    `,
    "No standard clauses appear to be missing. Nicely complete contract."
  );

  // Negotiation suggestions
  renderClauseList(
    "negotiationSuggestions",
    a.negotiation_suggestions,
    (c) => `
      <div class="clause-item suggestion-item">
        <div class="clause-head"><span class="clause-title">${escapeHtml(c.clause)}</span></div>
        <div class="clause-desc">${escapeHtml(c.suggestion)}</div>
      </div>
    `,
    "No specific negotiation points identified."
  );
}

function renderList(elId, items, template) {
  const el = document.getElementById(elId);
  if (!items || items.length === 0) {
    el.innerHTML = `<li style="color:var(--text-muted);">Not available.</li>`;
    return;
  }
  el.innerHTML = items.map(template).join("");
}

function renderClauseList(elId, items, template, emptyMessage) {
  const el = document.getElementById(elId);
  if (!items || items.length === 0) {
    el.innerHTML = `<p style="color:var(--text-muted); font-size:13.5px;">${emptyMessage}</p>`;
    return;
  }
  el.innerHTML = items.map(template).join("");
}

async function handleDelete() {
  if (!confirm("Delete this contract and its analysis permanently?")) return;
  try {
    await apiRequest(`/contracts/${contractId}`, { method: "DELETE" });
    showToast("Contract deleted.", "success");
    setTimeout(() => (window.location.href = "history.html"), 500);
  } catch (err) {
    showToast(err.message, "error");
  }
}

/* -------------------- Chat -------------------- */

async function loadChatHistory() {
  try {
    const { messages } = await apiRequest(`/contracts/${contractId}/chat`);
    if (messages.length > 0) {
      document.getElementById("chatEmpty").remove();
      messages.forEach((m) => appendChatBubble(m.role, m.message));
    }
  } catch (err) {
    // Non-fatal; chat history is optional
  }
}

function appendChatBubble(role, text) {
  const container = document.getElementById("chatMessages");
  const bubble = document.createElement("div");
  bubble.className = `chat-bubble ${role === "assistant" ? "assistant" : "user"}`;
  bubble.textContent = text;
  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

async function sendChatMessage() {
  const input = document.getElementById("chatInput");
  const message = input.value.trim();
  if (!message) return;

  const emptyEl = document.getElementById("chatEmpty");
  if (emptyEl) emptyEl.remove();

  appendChatBubble("user", message);
  input.value = "";
  input.disabled = true;

  const container = document.getElementById("chatMessages");
  const thinking = document.createElement("div");
  thinking.className = "chat-bubble assistant";
  thinking.innerHTML = `<span class="spinner dark"></span>`;
  container.appendChild(thinking);
  container.scrollTop = container.scrollHeight;

  try {
    const { reply } = await apiRequest(`/contracts/${contractId}/chat`, {
      method: "POST",
      body: { message },
    });
    thinking.textContent = reply;
  } catch (err) {
    thinking.textContent = "Sorry, something went wrong answering that. Please try again.";
    showToast(err.message, "error");
  } finally {
    input.disabled = false;
    input.focus();
  }
}
