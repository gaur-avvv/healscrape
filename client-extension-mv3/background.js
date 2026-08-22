// HealScrape Background Service Worker
// Handles: web dashboard bridge, network media interception, FastAPI escalation

const assetCache = new Set();

// 1. Web Dashboard Bridge
chrome.runtime.onMessageExternal.addListener((message, sender, sendResponse) => {
  if (message.action === "START_EXTRACTION_PIPELINE" || message.action === "START_MONITOR") {
    chrome.storage.local.set({
      targetSelector: message.targetSelector,
      fieldKey: message.fieldKey,
      targetUrl: message.targetUrl,
    }, () => {
      chrome.tabs.create({ url: message.targetUrl, active: true }, (tab) => {
        console.log("[HealScrape] Pipeline started: " + message.targetUrl + " (tab " + tab.id + ")");
      });
    });
    sendResponse({ status: "PIPELINE_INITIALIZED" });
  }
  if (message.action === "UPDATE_SELECTOR") {
    chrome.storage.local.set({ targetSelector: message.selector });
    sendResponse({ status: "SELECTOR_UPDATED" });
  }
  if (message.action === "GET_STATUS") {
    chrome.storage.local.get(["targetSelector", "fieldKey", "targetUrl"], (data) => {
      sendResponse(data);
    });
  }
  return true;
});

// 2. IDM-Core Network Media Interceptor via webRequest (where available)
// Note: declarativeNetRequest.onRuleMatchedDebug is debug-only in MV3.
// We use a combination approach: webRequest observer for logging + DNR for blocking.
chrome.webRequest.onCompleted.addListener(
  (details) => {
    if (details.tabId < 0) return;
    const url = details.url;
    if (url.startsWith("chrome-extension://") || assetCache.has(url)) return;

    const lower = url.toLowerCase();
    let type = "OTHER";
    if (lower.includes(".m3u8") || lower.includes(".mpd") || lower.includes(".ts")) type = "STREAMING_MANIFEST";
    else if (/\.(mp4|webm|mov|avi)$/.test(lower)) type = "VIDEO";
    else if (/\.(mp3|wav|aac|ogg)$/.test(lower)) type = "AUDIO";
    else if (/\.(png|jpg|jpeg|webp|gif|svg)$/.test(lower)) type = "IMAGE";

    if (type === "OTHER") return;

    assetCache.add(url);
    console.log("[HealScrape IDM] Captured [" + type + "]: " + url);

    const payload = { type, downloadLink: url, timestamp: new Date().toLocaleTimeString() };

    // Log to FastAPI backend
    fetch("http://localhost:8000/api/v1/log-media", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        domain_identifier: new URL(url).hostname,
        asset_classification: type,
        download_link: url,
      }),
    }).catch(() => {});

    // Forward to dashboard tab (localhost:5173)
    chrome.tabs.query({ url: ["http://localhost:5173/*", "http://localhost:3000/*"] }, (tabs) => {
      for (const tab of tabs) {
        chrome.tabs.sendMessage(tab.id, {
          event: "SERVER_SIDE_STREAM_CAPTURED",
          payload,
        }).catch(() => {});
      }
    });
  },
  { urls: ["<all_urls>"] },
  ["responseHeaders"]
);

// 3. FastAPI Escalation Handler
chrome.runtime.onMessage.addListener((message, sender) => {
  if (message.event === "ESCALATE_TO_BACKEND") {
    fetch("http://localhost:8000/api/v1/heal", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(message),
    })
      .then((r) => r.json())
      .then((data) => {
        if (data.healedSelector && sender.tab) {
          chrome.tabs.sendMessage(sender.tab.id, {
            event: "REPAIR_MATRIX_RECEIVED",
            selector: data.healedSelector,
          });
        }
      })
      .catch((e) => console.error("[HealScrape] Escalation failed:", e.message));
  }
  return true;
});

// 4. Tab change — clear cache
chrome.tabs.onActivated.addListener(() => assetCache.clear());
