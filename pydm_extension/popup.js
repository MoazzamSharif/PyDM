const urlInput    = document.getElementById("url-input");
const btnSend     = document.getElementById("btn-send");
const btnPage     = document.getElementById("btn-page");
const btnCurrent  = document.getElementById("btn-current");
const toast       = document.getElementById("toast");
const dot         = document.getElementById("status-dot");
const statusLbl   = document.getElementById("status-label");
const queueList   = document.getElementById("queue-list");
const interceptTgl= document.getElementById("intercept-toggle");

// ── Ping PyDM on open ────────────────────────────────────────────────────────
chrome.runtime.sendMessage({ type: "PING" }, ({ ok } = {}) => {
  if (ok) {
    dot.classList.add("online");
    statusLbl.textContent = "PyDM running";
    statusLbl.classList.add("online");
    refreshQueue();
  } else {
    statusLbl.textContent = "PyDM offline";
  }
});

// ── Load saved intercept state ───────────────────────────────────────────────
chrome.runtime.sendMessage({ type: "GET_INTERCEPT" }, ({ enabled } = {}) => {
  interceptTgl.checked = enabled !== false;
});

interceptTgl.addEventListener("change", () => {
  chrome.runtime.sendMessage({ type: "SET_INTERCEPT", enabled: interceptTgl.checked });
});

// ── Tab URL button — fills the input ────────────────────────────────────────
btnCurrent.addEventListener("click", () => {
  chrome.tabs.query({ active: true, currentWindow: true }, ([tab]) => {
    if (tab?.url) urlInput.value = tab.url;
  });
});

// ── Send Tab button — instantly sends current page to PyDM ──────────────────
btnPage.addEventListener("click", () => {
  chrome.tabs.query({ active: true, currentWindow: true }, ([tab]) => {
    if (tab?.url) send(tab.url);
  });
});

// ── Download typed URL ───────────────────────────────────────────────────────
btnSend.addEventListener("click", () => {
  const url = urlInput.value.trim();
  if (!url) { showToast("Paste a URL first", false); return; }
  send(url);
});

urlInput.addEventListener("keydown", e => {
  if (e.key === "Enter") btnSend.click();
});

// ── Send URL to PyDM ─────────────────────────────────────────────────────────
function send(url) {
  btnSend.disabled = btnPage.disabled = true;
  chrome.runtime.sendMessage({ type: "DOWNLOAD", url }, ({ ok } = {}) => {
    btnSend.disabled = btnPage.disabled = false;
    showToast(ok ? "✓ Queued in PyDM!" : "✗ PyDM not running", ok);
    if (ok) { urlInput.value = ""; setTimeout(refreshQueue, 600); }
  });
}

// ── Toast ────────────────────────────────────────────────────────────────────
function showToast(msg, ok) {
  toast.textContent = msg;
  toast.className = ok ? "ok" : "err";
  clearTimeout(toast._t);
  toast._t = setTimeout(() => { toast.className = ""; }, 3000);
}

// ── Queue refresh ─────────────────────────────────────────────────────────────
function refreshQueue() {
  chrome.runtime.sendMessage({ type: "STATUS" }, (data = {}) => {
    const tasks = data.tasks || [];
    if (!tasks.length) {
      queueList.innerHTML = '<div id="empty-msg">No active downloads</div>';
      return;
    }
    queueList.innerHTML = tasks.map(t => `
      <div class="task-item state-${t.state}">
        <div class="task-name">${escHtml(t.filename)}</div>
        <div class="task-meta">
          <span class="state-tag">${t.state}</span>
          <span>${t.progress}%</span>
          <span>${t.speed}</span>
          ${t.eta !== "—" ? `<span>ETA ${t.eta}</span>` : ""}
        </div>
        <div class="task-bar">
          <div class="task-fill" style="width:${t.progress}%"></div>
        </div>
      </div>
    `).join("");
  });
}

function escHtml(s) {
  return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}

setInterval(refreshQueue, 2000);
