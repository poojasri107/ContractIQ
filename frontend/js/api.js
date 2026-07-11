/* ============================================================
   api.js
   Shared helpers used by every page: API base URL, authenticated
   fetch wrapper, toast notifications, and auth guard/logout.
   ============================================================ */

// Change this if your Flask backend runs on a different host/port.
const API_BASE = "http://localhost:5000/api";

function getToken() {
  return localStorage.getItem("contractiq_token");
}

function getUser() {
  try {
    return JSON.parse(localStorage.getItem("contractiq_user") || "null");
  } catch (e) {
    return null;
  }
}

function saveSession(token, user) {
  localStorage.setItem("contractiq_token", token);
  localStorage.setItem("contractiq_user", JSON.stringify(user));
}

function clearSession() {
  localStorage.removeItem("contractiq_token");
  localStorage.removeItem("contractiq_user");
}

/**
 * Redirects to the login page if there is no active session.
 * Call this at the top of every protected page.
 */
function requireAuth() {
  if (!getToken()) {
    window.location.href = "index.html";
  }
}

function logout() {
  clearSession();
  window.location.href = "index.html";
}

/**
 * Wrapper around fetch() that:
 *  - prefixes API_BASE
 *  - attaches the Bearer token
 *  - parses JSON
 *  - redirects to login on 401
 *
 * `options.body` may be a plain object (auto JSON-encoded) or a FormData
 * instance (used as-is, for file uploads).
 */
async function apiRequest(path, options = {}) {
  const headers = options.headers || {};
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;

  let body = options.body;
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method: options.method || "GET",
      headers,
      body,
    });
  } catch (networkErr) {
    throw new Error("Could not reach the ContractIQ server. Is the Flask backend running?");
  }

  let data = {};
  try {
    data = await response.json();
  } catch (e) {
    data = {};
  }

  if (response.status === 401) {
    clearSession();
    window.location.href = "index.html";
    throw new Error(data.message || "Session expired.");
  }

  if (!response.ok) {
    throw new Error(data.message || `Request failed (${response.status}).`);
  }

  return data;
}

/** Simple toast notification, auto-dismisses after 3.5s. */
function showToast(message, type = "info") {
  const existing = document.querySelector(".toast");
  if (existing) existing.remove();

  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  document.body.appendChild(toast);

  setTimeout(() => toast.remove(), 3500);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatDate(dateStr) {
  try {
    const d = new Date(dateStr.replace(" ", "T"));
    return d.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
  } catch (e) {
    return dateStr;
  }
}

/** Renders the shared sidebar nav into any element with id="sidebar". */
function renderSidebar(activePage) {
  const el = document.getElementById("sidebar");
  if (!el) return;
  const user = getUser() || { name: "User", email: "" };

  const items = [
    { key: "dashboard", href: "dashboard.html", icon: "&#9673;", label: "Dashboard" },
    { key: "upload", href: "upload.html", icon: "&#8593;", label: "Upload Contract" },
    { key: "history", href: "history.html", icon: "&#128337;", label: "Analysis History" },
  ];

  el.innerHTML = `
    <div class="brand-mark"><span class="dot"></span> ContractIQ</div>
    <ul class="nav-list">
      ${items
        .map(
          (i) => `
        <li>
          <a class="nav-item ${i.key === activePage ? "active" : ""}" href="${i.href}">
            <span class="ic">${i.icon}</span> ${i.label}
          </a>
        </li>`
        )
        .join("")}
    </ul>
    <div class="sidebar-footer">
      <div class="user-chip">
        <strong>${escapeHtml(user.name)}</strong>
        ${escapeHtml(user.email)}
      </div>
      <button class="btn btn-outline btn-block btn-sm" id="logoutBtn" style="color:#fff;border-color:rgba(255,255,255,0.25);">Log out</button>
    </div>
  `;

  const logoutBtn = document.getElementById("logoutBtn");
  if (logoutBtn) logoutBtn.addEventListener("click", logout);
}
