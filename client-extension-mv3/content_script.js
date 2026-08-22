// HealScrape Content Script
// Handles: DOM self-healing + network stream relay to dashboard

(() => {
  "use strict";

  let healAttempts = 0;
  const MAX_HEALS = 3;

  function isCorrupted(text) {
    if (!text || !text.trim()) return true;
    return false;
  }

  async function healWithGeminiNano(fieldKey, brokenSelector) {
    try {
      if (!window.ai || !window.ai.languageModel) return null;
      const cap = await window.ai.languageModel.capabilities();
      if (cap.available === "no") return null;

      const session = await window.ai.languageModel.create({
        systemPrompt: "Return a raw CSS selector. No markdown, no code fences.",
      });
      const result = await session.prompt(
        `Find CSS selector for '${fieldKey}'. Old selector '${brokenSelector}' broke. Page text:\n${document.body.innerText.substring(0, 2500)}`
      );
      session.destroy();
      return result.trim().replace(/```css|```/g, "").trim();
    } catch {
      return null;
    }
  }

  function dispatch(eventName, data) {
    window.dispatchEvent(new CustomEvent(eventName, { detail: data }));
  }

  async function checkHealth() {
    const config = await new Promise((r) =>
      chrome.storage.local.get(["targetSelector", "fieldKey"], r)
    );
    if (!config.targetSelector) return;

    const node = document.querySelector(config.targetSelector);
    const value = node ? node.textContent.trim() : null;

    if (isCorrupted(value)) {
      if (healAttempts < MAX_HEALS) {
        healAttempts++;
        const fixed = await healWithGeminiNano(config.fieldKey, config.targetSelector);
        if (fixed && document.querySelector(fixed)) {
          chrome.storage.local.set({ targetSelector: fixed });
          dispatch("AegisDataIngestionStream", {
            status: "LOCAL_HEALED",
            selector: fixed,
            dataValue: document.querySelector(fixed).textContent.trim(),
            timestamp: new Date().toLocaleTimeString(),
          });
          return;
        }
      }
      chrome.runtime.sendMessage({
        event: "ESCALATE_TO_BACKEND",
        url: window.location.href,
        brokenSelector: config.targetSelector,
        fieldKey: config.fieldKey,
        html: document.documentElement.outerHTML,
      });
      dispatch("AegisDataIngestionStream", {
        status: "ESCALATING",
        selector: config.targetSelector,
        dataValue: "...",
        timestamp: new Date().toLocaleTimeString(),
      });
    } else {
      healAttempts = 0;
      dispatch("AegisDataIngestionStream", {
        status: "SUCCESS",
        selector: config.targetSelector,
        dataValue: value,
        timestamp: new Date().toLocaleTimeString(),
      });
    }
  }

  // MutationObserver for dynamic SPAs
  new MutationObserver(checkHealth).observe(document.body, {
    childList: true,
    subtree: true,
  });

  // Periodic health check
  setInterval(checkHealth, 3000);

  // Listen for network captures from background
  chrome.runtime.onMessage.addListener((msg) => {
    if (msg.event === "SERVER_SIDE_STREAM_CAPTURED") {
      dispatch("AegisNetworkStreamDiscovered", msg.payload);
    }
    if (msg.event === "REPAIR_MATRIX_RECEIVED") {
      chrome.storage.local.set({ targetSelector: msg.selector });
      healAttempts = 0;
    }
  });

  console.log("[HealScrape] Active on:", window.location.href);
})();
