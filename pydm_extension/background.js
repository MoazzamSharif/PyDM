const API = "http://127.0.0.1:8765";

// ── Intercept state (persisted in chrome.storage) ────────────────────────────
let interceptEnabled = true;

chrome.storage.local.get("interceptEnabled", (data) => {
  interceptEnabled = data.interceptEnabled !== false; // default ON
});

// ── Download interception (IDM-style) ────────────────────────────────────────
chrome.downloads.onCreated.addListener((item) => {
  if (!interceptEnabled) return;

  // Skip blob: URLs — they only exist inside the browser, can't be fetched externally
  if (item.url.startsWith("blob:")) return;
  // Skip data: URIs (inline base64 content)
  if (item.url.startsWith("data:")) return;

  // Cancel the browser download and hand off to PyDM
  chrome.downloads.cancel(item.id, () => {
    chrome.downloads.erase({ id: item.id });
    sendToPyDM(item.url);
  });
});

// ── Context menu: right-click any link ──────────────────────────────────────
chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({
    id: "pydm-download",
    title: "Download with PyDM",
    contexts: ["link", "page"]
  });
});

chrome.contextMenus.onClicked.addListener((info, tab) => {
  const url = info.linkUrl || info.pageUrl;
  if (url) sendToPyDM(url);
});

// ── Messages from popup ───────────────────────────────────────────────────────
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "DOWNLOAD") {
    sendToPyDM(msg.url).then(ok => sendResponse({ ok }));
    return true;
  }
  if (msg.type === "STATUS") {
    fetchStatus().then(data => sendResponse(data));
    return true;
  }
  if (msg.type === "PING") {
    ping().then(ok => sendResponse({ ok }));
    return true;
  }
  if (msg.type === "SET_INTERCEPT") {
    interceptEnabled = msg.enabled;
    chrome.storage.local.set({ interceptEnabled: msg.enabled });
    sendResponse({ ok: true });
    return true;
  }
  if (msg.type === "GET_INTERCEPT") {
    sendResponse({ enabled: interceptEnabled });
    return true;
  }
});

// ── Helpers ──────────────────────────────────────────────────────────────────
async function sendToPyDM(url) {
  try {
    const r = await fetch(`${API}/add`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url })
    });
    const data = await r.json();
    if (data.ok) {
      chrome.notifications.create({
        type: "basic",
        iconUrl: "icon48.png",
        title: "PyDM",
        message: `Queued: ${url.length > 60 ? url.slice(0, 57) + "…" : url}`
      });
    }
    return data.ok;
  } catch (e) {
    chrome.notifications.create({
      type: "basic",
      iconUrl: "icon48.png",
      title: "PyDM — Not Running",
      message: "Start PyDM on your computer first."
    });
    return false;
  }
}

async function fetchStatus() {
  try {
    const r = await fetch(`${API}/status`);
    return await r.json();
  } catch {
    return { tasks: [] };
  }
}

async function ping() {
  try {
    const r = await fetch(`${API}/ping`);
    const d = await r.json();
    return d.status === "ok";
  } catch {
    return false;
  }
}
