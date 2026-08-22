// HealScrape Content Script
// Runs inside target pages: validates data, heals locally via Gemini Nano, escalates to backend

(function () {
  "use strict";

  let healAttempts = 0;
  const MAX_LOCAL_ATTEMPTS = 3;

  function isDataCorrupted(textContent, fieldKey) {
    if (!textContent || textContent.trim() === "") return true;
    if (fieldKey.includes("price") || fieldKey.includes("cost")) {
      return !/[0-9]/.test(textContent);
    }
    return false;
  }

  async function attemptOnDeviceGeminiNanoHealing(fieldKey, brokenSelector) {
    try {
      if (!window.ai || !window.ai.languageModel) {
        console.warn("[HealScrape] window.ai not available");
        return null;
      }

      const capacities = await window.ai.languageModel.capabilities();
      if (capacities.available === "no") {
        console.warn("[HealScrape] Gemini Nano not available on this device");
        return null;
      }

      const session = await window.ai.languageModel.create({
        systemPrompt:
          "You are a web extraction assistant. Return a raw CSS selector matching the DOM text. No markdown, no code fences.",
      });

      const pageText = document.body.innerText.substring(0, 3000);
      const prompt = `Find the CSS selector for the element containing '${fieldKey}'. The old selector '${brokenSelector}' broke. Page text:\n${pageText}`;

      const result = await session.prompt(prompt);
      session.destroy();

      const cleaned = result.trim().replace(/```css|```/g, "").trim();
      console.log(`[HealScrape] Gemini Nano suggested: ${cleaned}`);
      return cleaned;
    } catch (e) {
      console.error("[HealScrape] Local Gemini Nano error:", e.message);
      return null;
    }
  }

  function dispatchDataPacket(statusStr, selectorUsed, dataValue) {
    const streamEvent = new CustomEvent("AegisDataIngestionStream", {
      detail: {
        status: statusStr,
        selector: selectorUsed,
        dataValue: dataValue,
        timestamp: new Date().toLocaleTimeString(),
      },
    });
    window.dispatchEvent(streamEvent);
  }

  async function checkAndHeal() {
    const config = await new Promise((resolve) => {
      chrome.storage.local.get(["targetSelector", "fieldKey"], resolve);
    });

    if (!config.targetSelector) return;

    const targetNode = document.querySelector(config.targetSelector);
    const extractedValue = targetNode ? targetNode.textContent.trim() : null;

    if (isDataCorrupted(extractedValue, config.fieldKey)) {
      console.warn(
        `[HealScrape] Data corruption detected on: ${config.targetSelector}`
      );

      if (healAttempts < MAX_LOCAL_ATTEMPTS) {
        healAttempts++;
        const patched = await attemptOnDeviceGeminiNanoHealing(
          config.fieldKey,
          config.targetSelector
        );

        if (patched && document.querySelector(patched)) {
          console.log(`[HealScrape] Locally healed: ${patched}`);
          chrome.storage.local.set({ targetSelector: patched });
          dispatchDataPacket(
            "LOCAL_HEALED",
            patched,
            document.querySelector(patched).textContent.trim()
          );
          return;
        }
      }

      console.log("[HealScrape] Escalating to FastAPI backend...");
      chrome.runtime.sendMessage({
        event: "ESCALATE_TO_BACKEND",
        url: window.location.href,
        brokenSelector: config.targetSelector,
        fieldKey: config.fieldKey,
        html: document.documentElement.outerHTML,
      });
      dispatchDataPacket("ESCALATING", config.targetSelector, "...");
    } else {
      healAttempts = 0;
      dispatchDataPacket("EXTRACTION_SUCCESS", config.targetSelector, extractedValue);
    }
  }

  const observer = new MutationObserver(() => {
    checkAndHeal();
  });

  observer.observe(document.body, { childList: true, subtree: true });

  setInterval(checkAndHeal, 3000);

  chrome.runtime.onMessage.addListener((message) => {
    if (message.event === "REPAIR_MATRIX_RECEIVED") {
      console.log(
        `[HealScrape] Remote heal received: ${message.selector}`
      );
      chrome.storage.local.set({ targetSelector: message.selector });
      healAttempts = 0;
    }
  });

  console.log("[HealScrape] Content script active on:", window.location.href);
})();
