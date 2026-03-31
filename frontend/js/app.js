/**
 * app.js — RAG Document Search Frontend
 * Handles: file upload, document listing, chunks viewer, semantic search, chat (RAG)
 */

const API_BASE = "http://localhost:5000/api";

// ── DOM References ────────────────────────────────────────────────────────────
const dropZone       = document.getElementById("dropZone");
const fileInput      = document.getElementById("fileInput");
const uploadQueue    = document.getElementById("uploadQueue");
const allowedTypesEl = document.getElementById("allowedTypes");
const refreshDocsBtn = document.getElementById("refreshDocs");
const storeStats     = document.getElementById("storeStats");
const docList        = document.getElementById("docList");
const chatMessages   = document.getElementById("chatMessages");
const chatForm       = document.getElementById("chatForm");
const chatInput      = document.getElementById("chatInput");
const chatSendBtn    = document.getElementById("chatSendBtn");
const searchForm     = document.getElementById("searchForm");
const searchInput    = document.getElementById("searchInput");
const topKInput      = document.getElementById("topK");
const searchResults  = document.getElementById("searchResults");
const toastContainer = document.getElementById("toastContainer");
const modalOverlay   = document.getElementById("modalOverlay");
const modalTitle     = document.getElementById("modalTitle");
const modalMeta      = document.getElementById("modalMeta");
const modalBody      = document.getElementById("modalBody");
const modalClose     = document.getElementById("modalClose");

// ── Config (mirrors backend .env defaults) ────────────────────────────────────
const ALLOWED_EXTENSIONS = ["pdf","docx","doc","csv","txt","xlsx","xls","pptx","json","md"];
const MAX_FILE_SIZE_MB   = 20;

// ── Toast Notifications ───────────────────────────────────────────────────────

/**
 * Show a temporary toast notification.
 * @param {string} message
 * @param {"success"|"error"|"warning"|"info"} type
 * @param {number} duration - ms before auto-dismiss
 */
function showToast(message, type = "info", duration = 3500) {
  const toast = document.createElement("div");
  toast.className = `toast ${type}`;
  toast.textContent = message;
  toastContainer.appendChild(toast);
  setTimeout(() => toast.remove(), duration);
}

// ── File Validation (client-side) ─────────────────────────────────────────────

/**
 * Validate a File object before uploading.
 * @param {File} file
 * @returns {{ valid: boolean, error?: string }}
 */
function validateFile(file) {
  if (!file.name.includes("."))
    return { valid: false, error: "File has no extension." };

  const ext = file.name.split(".").pop().toLowerCase();
  if (!ALLOWED_EXTENSIONS.includes(ext))
    return { valid: false, error: `'.${ext}' is not supported. Allowed: ${ALLOWED_EXTENSIONS.join(", ")}.` };

  if (file.size === 0)
    return { valid: false, error: "File is empty." };

  if (file.size > MAX_FILE_SIZE_MB * 1024 * 1024)
    return { valid: false, error: `File exceeds ${MAX_FILE_SIZE_MB} MB limit.` };

  return { valid: true };
}

// ── Upload Queue UI ───────────────────────────────────────────────────────────

/**
 * Create a progress queue item for a file being uploaded.
 * @param {string} filename
 * @returns {{ setProgress: Function, setDone: Function, setError: Function }}
 */
function createQueueItem(filename) {
  const el = document.createElement("div");
  el.className = "queue-item";
  el.innerHTML = `
    <span class="q-name" title="${filename}">${filename}</span>
    <div class="q-bar"><div class="q-fill" style="width:0%"></div></div>
    <span class="q-status">Uploading…</span>
  `;
  uploadQueue.appendChild(el);

  const fill   = el.querySelector(".q-fill");
  const status = el.querySelector(".q-status");

  return {
    setProgress: (pct) => { fill.style.width = `${pct}%`; },
    setDone: (msg) => {
      el.classList.add("done");
      fill.style.width = "100%";
      status.textContent = msg;
      setTimeout(() => el.remove(), 3000);
    },
    setError: (msg) => {
      el.classList.add("error");
      fill.style.width = "100%";
      status.textContent = msg;
      setTimeout(() => el.remove(), 5000);
    },
  };
}

// ── Upload a Single File ──────────────────────────────────────────────────────

/**
 * Upload a single file to POST /api/upload with progress tracking.
 * @param {File} file
 */
function uploadFile(file) {
  const validation = validateFile(file);
  if (!validation.valid) {
    showToast(`${file.name}: ${validation.error}`, "error");
    return;
  }

  const item     = createQueueItem(file.name);
  const formData = new FormData();
  formData.append("file", file);

  const xhr = new XMLHttpRequest();

  xhr.upload.addEventListener("progress", (e) => {
    if (e.lengthComputable)
      item.setProgress(Math.round((e.loaded / e.total) * 90));
  });

  xhr.addEventListener("load", () => {
    item.setProgress(100);
    if (xhr.status === 200) {
      const data = JSON.parse(xhr.responseText);
      item.setDone(`✓ ${data.chunks_created} chunks indexed`);
      showToast(`'${file.name}' indexed successfully.`, "success");
      loadDocuments();
    } else {
      const err = tryParseError(xhr.responseText);
      item.setError(`✗ ${err}`);
      showToast(`Upload failed: ${err}`, "error");
    }
  });

  xhr.addEventListener("error", () => {
    item.setError("✗ Network error");
    showToast("Network error during upload.", "error");
  });

  xhr.open("POST", `${API_BASE}/upload`);
  xhr.send(formData);
}

/** Upload multiple files. @param {FileList|File[]} files */
function uploadFiles(files) {
  Array.from(files).forEach(uploadFile);
}

// ── Drag & Drop ───────────────────────────────────────────────────────────────

dropZone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => { uploadFiles(fileInput.files); fileInput.value = ""; });
dropZone.addEventListener("dragover",  (e) => { e.preventDefault(); dropZone.classList.add("drag-over"); });
dropZone.addEventListener("dragleave", ()  => dropZone.classList.remove("drag-over"));
dropZone.addEventListener("drop", (e) => {
  e.preventDefault();
  dropZone.classList.remove("drag-over");
  uploadFiles(e.dataTransfer.files);
});

// ── Document List ─────────────────────────────────────────────────────────────

/**
 * Fetch and render indexed documents from GET /api/documents.
 */
async function loadDocuments() {
  try {
    const res  = await fetch(`${API_BASE}/documents`);
    const data = await res.json();

    storeStats.textContent = `${data.total_chunks} chunks · ${data.documents.length} document(s)`;
    docList.innerHTML = "";

    if (!data.documents.length) {
      docList.innerHTML = `<li style="color:var(--text-muted);font-size:.8rem;cursor:default;border:none">No documents indexed yet.</li>`;
      return;
    }

    data.documents.forEach((name) => {
      const li = document.createElement("li");
      li.innerHTML = `
        <span title="${name}">${name}</span>
        <div class="doc-actions">
          <button class="btn-chunks" title="View chunks">👁 Chunks</button>
          <button class="btn-delete" title="Delete document">🗑</button>
        </div>
      `;
      li.querySelector(".btn-chunks").addEventListener("click", (e) => {
        e.stopPropagation();
        openChunksModal(name);
      });
      li.querySelector(".btn-delete").addEventListener("click", (e) => {
        e.stopPropagation();
        deleteDocument(name);
      });
      docList.appendChild(li);
    });
  } catch {
    showToast("Could not load document list.", "error");
  }
}

/**
 * Delete a document via DELETE /api/documents/<name>.
 * @param {string} name
 */
async function deleteDocument(name) {
  if (!confirm(`Remove '${name}' from the index?`)) return;
  try {
    const res  = await fetch(`${API_BASE}/documents/${encodeURIComponent(name)}`, { method: "DELETE" });
    const data = await res.json();
    if (res.ok) { showToast(data.message, "success"); loadDocuments(); }
    else          showToast(data.error || "Delete failed.", "error");
  } catch {
    showToast("Network error during delete.", "error");
  }
}

refreshDocsBtn.addEventListener("click", loadDocuments);

// ── Chunks Modal ──────────────────────────────────────────────────────────────

/**
 * Fetch and display all semantic chunks for a document in a modal.
 * Calls GET /api/documents/<name>/chunks
 * @param {string} docName
 */
async function openChunksModal(docName) {
  modalTitle.textContent = `Chunks — ${docName}`;
  modalMeta.textContent  = "Loading…";
  modalBody.innerHTML    = "";
  modalOverlay.classList.add("open");

  try {
    const res  = await fetch(`${API_BASE}/documents/${encodeURIComponent(docName)}/chunks`);
    const data = await res.json();

    if (!res.ok) {
      modalMeta.textContent = data.error || "Failed to load chunks.";
      return;
    }

    modalMeta.textContent = `${data.total} semantic chunks`;

    data.chunks.forEach((chunk) => {
      const card = document.createElement("div");
      card.className = "chunk-card";
      card.innerHTML = `
        <div class="chunk-num">Chunk #${chunk.index + 1}</div>
        <div class="chunk-text">${escapeHtml(chunk.text)}</div>
      `;
      modalBody.appendChild(card);
    });
  } catch {
    modalMeta.textContent = "Network error loading chunks.";
  }
}

/** Close the chunks modal. */
function closeModal() {
  modalOverlay.classList.remove("open");
  modalBody.innerHTML = "";
}

modalClose.addEventListener("click", closeModal);
modalOverlay.addEventListener("click", (e) => { if (e.target === modalOverlay) closeModal(); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

// ── Tab Switching ─────────────────────────────────────────────────────────────

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
    document.querySelectorAll(".tab-content").forEach((c) => c.classList.remove("active"));
    tab.classList.add("active");
    document.getElementById(`tab-${tab.dataset.tab}`).classList.add("active");
  });
});

// ── Chat ──────────────────────────────────────────────────────────────────────

/**
 * Append a message bubble to the chat window.
 * @param {"user"|"assistant"} role
 * @param {string} text
 * @returns {HTMLElement} The bubble element.
 */
function appendMessage(role, text) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  wrapper.appendChild(bubble);
  chatMessages.appendChild(wrapper);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return bubble;
}

chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = chatInput.value.trim();
  if (!query) return;

  if (query.length > 2000) { showToast("Query is too long (max 2000 characters).", "warning"); return; }

  appendMessage("user", query);
  chatInput.value = "";
  autoResizeTextarea(chatInput);

  const typingBubble = appendMessage("assistant", "Thinking…");
  typingBubble.closest(".message").classList.add("typing");
  chatSendBtn.disabled = true;

  try {
    const res  = await fetch(`${API_BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, top_k: 5 }),
    });
    const data = await res.json();
    typingBubble.closest(".message").classList.remove("typing");

    if (res.ok) {
      typingBubble.textContent = data.answer;
      if (data.sources?.length) {
        const src = document.createElement("div");
        src.className = "sources";
        src.textContent = `Sources: ${data.sources.join(", ")}`;
        typingBubble.closest(".message").appendChild(src);
      }
    } else {
      typingBubble.textContent = `Error: ${data.error || "Unknown error."}`;
    }
  } catch {
    typingBubble.textContent = "Network error. Is the backend running?";
  } finally {
    chatSendBtn.disabled = false;
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }
});

chatInput.addEventListener("input", () => autoResizeTextarea(chatInput));
chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); chatForm.dispatchEvent(new Event("submit")); }
});

/** Auto-resize textarea to fit content. @param {HTMLTextAreaElement} el */
function autoResizeTextarea(el) {
  el.style.height = "auto";
  el.style.height = `${Math.min(el.scrollHeight, 140)}px`;
}

// ── Semantic Search ───────────────────────────────────────────────────────────

searchForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const query = searchInput.value.trim();
  if (!query) { showToast("Please enter a search query.", "warning"); return; }
  if (query.length > 2000) { showToast("Query is too long (max 2000 characters).", "warning"); return; }

  const top_k = parseInt(topKInput.value, 10);
  if (isNaN(top_k) || top_k < 1 || top_k > 20) { showToast("Top K must be between 1 and 20.", "warning"); return; }

  searchResults.innerHTML = `<p style="color:var(--text-muted);font-size:.85rem">Searching…</p>`;

  try {
    const res  = await fetch(`${API_BASE}/search`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ query, top_k }),
    });
    const data = await res.json();
    searchResults.innerHTML = "";

    if (!res.ok) {
      showToast(data.error || "Search failed.", "error");
      searchResults.innerHTML = `<p style="color:var(--error)">${data.error}</p>`;
      return;
    }

    if (!data.results.length) {
      searchResults.innerHTML = `<p style="color:var(--text-muted);font-size:.85rem">${data.message || "No results found."}</p>`;
      return;
    }

    data.results.forEach((r) => {
      const card = document.createElement("div");
      card.className = "result-card";
      card.innerHTML = `
        <div class="result-meta">
          <span>📄 ${r.source}</span>
          <span class="score-badge">Score: ${r.score.toFixed(4)}</span>
        </div>
        <div class="result-text">${escapeHtml(r.text)}</div>
      `;
      searchResults.appendChild(card);
    });
  } catch {
    searchResults.innerHTML = `<p style="color:var(--error)">Network error. Is the backend running?</p>`;
  }
});

// ── Utilities ─────────────────────────────────────────────────────────────────

/** Safely parse error message from JSON response. @param {string} responseText @returns {string} */
function tryParseError(responseText) {
  try { return JSON.parse(responseText).error || "Unknown error."; }
  catch { return "Unknown error."; }
}

/** Escape HTML to prevent XSS. @param {string} str @returns {string} */
function escapeHtml(str) {
  return str
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ── Init ──────────────────────────────────────────────────────────────────────

function init() {
  allowedTypesEl.textContent = `Allowed: ${ALLOWED_EXTENSIONS.map(e => `.${e}`).join(", ")}  •  Max ${MAX_FILE_SIZE_MB} MB`;
  loadDocuments();
}

init();
