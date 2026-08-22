// HealScrape Background Service Worker
// Routes messages between web dashboard, content scripts, and FastAPI backend

let activeTabId = null;
let activeConfig = { targetSelector: "", fieldKey: "", targetUrl: "" };

chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true });
  console.log("[HealScrape] Extension installed and ready");
});

chrome.action.onClicked.addListener((tab) => {
  chrome.sidePanel.open({ tabId: tab.id });
});

chrome.runtime.onMessageExternal.addListener((message, sender, sendResponse) => {
  console.log("[HealScrape Background] External message from:", sender.origin, message);

  if (message.action === "START_EXTRACTION_PIPELINE" || message.action === "START_MONITOR") {
    activeConfig = {
      targetSelector: message.targetSelector,
      fieldKey: message.fieldKey,
      targetUrl: message.targetUrl,
    };

    chrome.storage.local.set(activeConfig, () => {
      chrome.tabs.create({ url: message.targetUrl, active: true }, (tab) => {
        activeTabId = tab.id;
        console.log(`[HealScrape] Pipeline started for tab ${tab.id}: ${message.targetUrl}`);
      });
    });

    sendResponse({ status: "PIPELINE_INITIALIZED", tabId: activeTabId });
  }

  if (message.action === "UPDATE_SELECTOR") {
    activeConfig.targetSelector = message.selector;
    chrome.storage.local.set({ targetSelector: message.selector });
    if (activeTabId) {
      chrome.tabs.sendMessage(activeTabId, {
        event: "REPAIR_MATRIX_RECEIVED",
        selector: message.selector,
      });
    }
    sendResponse({ status: "SELECTOR_UPDATED" });
  }
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.event === "LOCAL_HEAL_SUCCESS") {
    console.log(`[HealScrape] Local heal success: ${message.selector}`);
    chrome.runtime.sendMessage({
      event: "HEAL_STATUS_UPDATE",
      status: "LOCAL_HEALED",
      selector: message.selector,
    });
    sendResponse({ received: true });
  }

  if (message.event === "ESCALATE_TO_BACKEND" || message.event === "ESCALATE_TO_FASTAPI") {
    console.log("[HealScrape] Escalating to FastAPI backend...");

    fetch("http://localhost:8000/api/scrape-url", {
      method: "GET",
    }).catch(() => {});

    fetch("http://localhost:8000/api/heal", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        url: message.url || message.targetUrl,
        brokenSelector: message.brokenSelector || message.selector,
        fieldKey: message.fieldKey || activeConfig.fieldKey,
        rawHtml: message.html || "",
        screenshot: message.screenshot || "",
      }),
    })
      .then((res) => res.json())
      .then((data) => {
        if (data.healedSelector && sender.tab) {
          chrome.tabs.sendMessage(sender.tab.id, {
            event: "REPAIR_MATRIX_RECEIVED",
            selector: data.healedSelector,
          });
        }
        chrome.runtime.sendMessage({
          event: "BACKEND_HEAL_COMPLETE",
          data: data,
        });
      })
      .catch((err) => {
        console.error("[HealScrape] FastAPI escalation failed:", err.message);
        chrome.runtime.sendMessage({
          event: "BACKEND_HEAL_FAILED",
          error: err.message,
        });
      });

    sendResponse({ status: "ESCALATION_SENT" });
  }

  if (message.event === "GET_STATUS") {
    sendResponse({ activeConfig, activeTabId });
  }

  return true;
});

chrome.tabs.onRemoved.addListener((tabId) => {
  if (tabId === activeTabId) {
    activeTabId = null;
    console.log("[HealScrape] Active tab closed, clearing pipeline");
  }
});
