// HealScrape Sidepanel UI Controller
const logBox = document.getElementById("logBox");
const statusText = document.getElementById("statusText");
const currentSelector = document.getElementById("currentSelector");
const currentField = document.getElementById("currentField");
const currentUrl = document.getElementById("currentUrl");

function addLog(type, msg) {
  const entry = document.createElement("div");
  entry.className = `log-entry log-${type}`;
  entry.textContent = `[${new Date().toLocaleTimeString()}] ${msg}`;
  logBox.prepend(entry);
  if (logBox.children.length > 50) logBox.lastChild.remove();
}

function updateConfig() {
  chrome.storage.local.get(["targetSelector", "fieldKey", "targetUrl"], (data) => {
    if (data.targetSelector) currentSelector.textContent = data.targetSelector;
    if (data.fieldKey) currentField.textContent = data.fieldKey;
    if (data.targetUrl) currentUrl.textContent = data.targetUrl;
  });
}

chrome.runtime.onMessage.addListener((message) => {
  if (message.event === "LOCAL_HEAL_SUCCESS") {
    addLog("SUCCESS", `Locally healed: ${message.selector}`);
    statusText.textContent = "Locally Healed (Gemini Nano)";
  }
  if (message.event === "ESCALATE_TO_BACKEND") {
    addLog("HEALING", "Escalating to FastAPI backend...");
    statusText.textContent = "Escalating to Backend...";
  }
  if (message.event === "BACKEND_HEAL_COMPLETE") {
    addLog("SUCCESS", `Backend healed: ${message.data?.healedSelector || "done"}`);
    statusText.textContent = "Backend Heal Complete";
  }
  if (message.event === "BACKEND_HEAL_FAILED") {
    addLog("CRITICAL", `Backend failed: ${message.error}`);
    statusText.textContent = "Heal Failed";
  }
  if (message.event === "HEAL_STATUS_UPDATE") {
    addLog("INFO", `Status: ${message.status}`);
    statusText.textContent = message.status;
  }
});

setInterval(updateConfig, 1000);
updateConfig();
addLog("INFO", "HealScrape sidepanel initialized");
