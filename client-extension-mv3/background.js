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
        console.log(`[HealScrape] Pipeline started: ${message.targetUrl} (tab ${tab.id})`);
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

// 2. IDM-Core Network Media Interceptor
chrome.declarativeNetRequest.onRuleMatchedDebug.addListener((ruleInfo) => {
  const url = ruleInfo.request.url;
  if (url.startsWith("chrome-extension://") || assetCache.has(url)) return;
  assetCache.add(url);

  const lower = url.toLowerCase();
  let type = "OTHER";
  if (lower.includes(".m3u8") || lower.includes(".mpd") || lower.includes(".ts")) type = "STREAMING_MANIFEST";
  else if (lower.match(/\.(mp4|webm|mov|avi)$/)) type = "VIDEO";
  else if (lower.match(/\.(mp3|wav|aac|ogg)$/)) type = "AUDIO";
  else if (lower.match(/\.(png|jpg|jpeg|webp|gif|svg)$/)) type = "IMAGE";

  console.log(`[HealScrape IDM] Captured [${type}]: ${url}`);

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

  // Forward to dashboard
  chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
    if (tabs[0]) {
      chrome.tabs.sendMessage(tabs[0].id, {
        event: "SERVER_SIDE_STREAM_CAPTURED",
        payload,
      }).catch(() => {});
    }
  });
});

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
