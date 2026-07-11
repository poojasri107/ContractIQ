/* ============================================================
   upload.js
   Handles drag-and-drop / click-to-browse PDF upload, then chains
   the upload -> analyze API calls with a visual step tracker.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  requireAuth();
  renderSidebar("upload");

  const dropzone = document.getElementById("dropzone");
  const fileInput = document.getElementById("fileInput");
  const progressCard = document.getElementById("progressCard");
  const progressFill = document.getElementById("progressFill");
  const fileNameLabel = document.getElementById("fileNameLabel");

  dropzone.addEventListener("click", () => fileInput.click());

  ["dragenter", "dragover"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("drag-over");
    })
  );

  ["dragleave", "drop"].forEach((evt) =>
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("drag-over");
    })
  );

  dropzone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  });

  fileInput.addEventListener("change", (e) => {
    const file = e.target.files[0];
    if (file) handleFile(file);
  });

  function setStep(stepKey, state) {
    const item = document.querySelector(`.step-item[data-step="${stepKey}"]`);
    if (!item) return;
    item.classList.remove("active", "done");
    if (state) item.classList.add(state);
  }

  async function handleFile(file) {
    if (file.type !== "application/pdf") {
      showToast("Only PDF files are supported.", "error");
      return;
    }
    if (file.size > 15 * 1024 * 1024) {
      showToast("File exceeds the 15MB limit.", "error");
      return;
    }

    dropzone.classList.add("hidden");
    progressCard.classList.remove("hidden");
    fileNameLabel.textContent = file.name;
    progressFill.style.width = "8%";
    setStep("upload", "active");

    try {
      // Step 1: upload + extract text
      const formData = new FormData();
      formData.append("file", file);
      const uploadResult = await apiRequest("/contracts/upload", {
        method: "POST",
        body: formData,
      });
      setStep("upload", "done");
      progressFill.style.width = "40%";

      const contractId = uploadResult.contract.id;

      // Step 2: run AI analysis
      setStep("analyze", "active");
      progressFill.style.width = "65%";
      await apiRequest(`/contracts/${contractId}/analyze`, { method: "POST" });
      setStep("analyze", "done");

      // Step 3: trust score (computed server-side as part of analyze)
      setStep("score", "active");
      progressFill.style.width = "95%";
      await new Promise((r) => setTimeout(r, 400)); // brief pause for visual continuity
      setStep("score", "done");
      progressFill.style.width = "100%";

      showToast("Analysis complete!", "success");
      setTimeout(() => {
        window.location.href = `analysis.html?id=${contractId}`;
      }, 500);
    } catch (err) {
      showToast(err.message, "error");
      progressCard.classList.add("hidden");
      dropzone.classList.remove("hidden");
    }
  }
});
