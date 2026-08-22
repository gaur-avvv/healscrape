// HealScrape Sidepanel UI Controller
const logBox = document.getElementById("logBox");
const statusText = document.getElementById("statusText");
const currentSelector = document.getElementById("currentSelector");
const currentField = document.getElementById("currentField");
const currentUrl = document.getElementById("currentUrl");

function addLog(type, msg) {
  const entry = document.createElement("div");
  entry.style.cssText = "margin-bottom:4px;";
  const colors = { SUCCESS: "#3fb950", HEALING: "#d29922", CRITICAL: "#f85149", INFO: "#58a6ff", MEDIA: "#a855f7" };
  entry.innerHTML = '<span style="color:#484f58">[' + new Date().toLocaleTimeString() + ']</span> <span style="font-weight:700;color:' + (colors[type] || "#8b949e") + '">[' + type + ']</span> ' + msg;
  logBox.prepend(entry);
  if (logBox.children.length > 30) logBox.lastChild.remove();
}

function updateConfig() {
  chrome.storage.local.get(["targetSelector", "fieldKey", "targetUrl"], (data) => {
    if (data.targetSelector) currentSelector.textContent = data.targetSelector;
    if (data.fieldKey) currentField.textContent = data.fieldKey;
    if (data.targetUrl) currentUrl.textContent = data.targetUrl;
  });
}

chrome.runtime.onMessage.addListener((message) => {
  if (message.event === "REPAIR_MATRIX_RECEIVED") {
    addLog("SUCCESS", "Remote heal received: " + message.selector);
    statusText.textContent = "Healed: " + message.selector;
  }
});

setInterval(updateConfig, 1000);
updateConfig();
addLog("INFO", "HealScrape sidepanel initialized");
