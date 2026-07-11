/* ============================================================
   auth.js
   Handles the login/register tab switching and form submissions
   on index.html.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  // If already logged in, skip straight to the dashboard.
  if (getToken()) {
    window.location.href = "dashboard.html";
    return;
  }

  const tabLogin = document.getElementById("tabLogin");
  const tabRegister = document.getElementById("tabRegister");
  const loginForm = document.getElementById("loginForm");
  const registerForm = document.getElementById("registerForm");
  const formError = document.getElementById("formError");

  function showError(msg) {
    formError.textContent = msg;
    formError.classList.add("visible");
  }
  function clearError() {
    formError.textContent = "";
    formError.classList.remove("visible");
  }

  tabLogin.addEventListener("click", () => {
    tabLogin.classList.add("active");
    tabRegister.classList.remove("active");
    loginForm.style.display = "block";
    registerForm.style.display = "none";
    clearError();
  });

  tabRegister.addEventListener("click", () => {
    tabRegister.classList.add("active");
    tabLogin.classList.remove("active");
    registerForm.style.display = "block";
    loginForm.style.display = "none";
    clearError();
  });

  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();
    const btn = document.getElementById("loginBtn");
    const originalText = btn.textContent;
    btn.innerHTML = `<span class="spinner"></span>`;
    btn.disabled = true;

    try {
      const email = document.getElementById("loginEmail").value.trim();
      const password = document.getElementById("loginPassword").value;
      const data = await apiRequest("/auth/login", {
        method: "POST",
        body: { email, password },
      });
      saveSession(data.token, data.user);
      window.location.href = "dashboard.html";
    } catch (err) {
      showError(err.message);
    } finally {
      btn.textContent = originalText;
      btn.disabled = false;
    }
  });

  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearError();
    const btn = document.getElementById("registerBtn");
    const originalText = btn.textContent;
    btn.innerHTML = `<span class="spinner"></span>`;
    btn.disabled = true;

    try {
      const name = document.getElementById("regName").value.trim();
      const email = document.getElementById("regEmail").value.trim();
      const password = document.getElementById("regPassword").value;
      const data = await apiRequest("/auth/register", {
        method: "POST",
        body: { name, email, password },
      });
      saveSession(data.token, data.user);
      window.location.href = "dashboard.html";
    } catch (err) {
      showError(err.message);
    } finally {
      btn.textContent = originalText;
      btn.disabled = false;
    }
  });
});
