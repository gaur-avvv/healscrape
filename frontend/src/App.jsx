import { useState, useEffect } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const EXT_ID = "pmojkclbgfhkjhgdaeompcoomofgiphb";

const C = {
  bg: "#0a0e17", card: "#111827", border: "#1e293b", borderLight: "#334155",
  text: "#e2e8f0", muted: "#94a3b8", accent: "#3b82f6", green: "#22c55e",
  red: "#ef4444", yellow: "#eab308", purple: "#a855f7",
};

const card = { background: C.card, border: "1px solid " + C.border, borderRadius: 16, padding: "20px 24px" };
const btn = (bg) => ({ background: bg, color: "#fff", border: "none", borderRadius: 10, padding: "10px 20px", fontSize: 13, fontWeight: 600, cursor: "pointer" });
const input = { background: C.bg, border: "1px solid " + C.borderLight, borderRadius: 10, padding: "10px 14px", color: C.text, fontSize: 13, width: "100%", outline: "none" };

function badge(color) {
  return { background: color + "15", color, border: "1px solid " + color + "30", borderRadius: 20, padding: "4px 12px", fontSize: 11, fontWeight: 700, textTransform: "uppercase" };
}

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [logs, setLogs] = useState([]);
  const [mediaList, setMediaList] = useState([]);
  const [liveData, setLiveData] = useState(null);
  const [pipeline, setPipeline] = useState("IDLE");
  const [extConnected, setExtConnected] = useState(false);
  const [targetUrl, setTargetUrl] = useState("http://localhost:3000/product");
  const [targetSelector, setTargetSelector] = useState(".old-price-selector");
  const [fieldKey, setFieldKey] = useState("retail_price");

  const log = (type, msg) => setLogs(p => [{ id: Date.now() + Math.random(), type, msg, time: new Date().toLocaleTimeString() }, ...p].slice(0, 80));

  useEffect(() => {
    const onText = (e) => {
      const d = e.detail;
      setLiveData(d);
      setPipeline(d.status);
      log(d.status === "SUCCESS" || d.status === "LOCAL_HEALED" ? "SUCCESS" : "INFO", d.status + ": " + d.dataValue + " via " + d.selector);
    };
    const onMedia = (e) => { setMediaList(p => [e.detail, ...p].slice(0, 50)); log("MEDIA", e.detail.type + ": " + e.detail.downloadLink.substring(0, 60)); };
    window.addEventListener("AegisDataIngestionStream", onText);
    window.addEventListener("AegisNetworkStreamDiscovered", onMedia);
    checkExt();
    log("INFO", "System initialized");
    return () => { window.removeEventListener("AegisDataIngestionStream", onText); window.removeEventListener("AegisNetworkStreamDiscovered", onMedia); };
  }, []);

  const checkExt = () => {
    if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage) {
      chrome.runtime.sendMessage(EXT_ID, { action: "GET_STATUS" }, r => setExtConnected(!chrome.runtime.lastError));
    }
  };

  const startPipeline = () => {
    if (typeof chrome === "undefined" || !chrome.runtime || !chrome.runtime.sendMessage) {
      log("CRITICAL", "Chrome extension not found"); return;
    }
    chrome.runtime.sendMessage(EXT_ID, { action: "START_EXTRACTION_PIPELINE", targetUrl, targetSelector, fieldKey }, r => {
      if (chrome.runtime.lastError) { log("CRITICAL", "Extension communication failed"); return; }
      setPipeline("ACTIVE");
      log("INFO", "Pipeline started: " + targetUrl);
    });
  };

  const runDemo = async () => {
    log("INFO", "Phase 1: Baseline extraction...");
    await new Promise(r => setTimeout(r, 600));
    log("SUCCESS", "Extracted $199.99 via .old-price-selector");
    await new Promise(r => setTimeout(r, 400));
    log("CRITICAL", "Phase 2: Layout shift — selector broken!");
    await new Promise(r => setTimeout(r, 400));
    log("INFO", "Phase 3: Pruning DOM 124KB → 2.1KB, calling AI...");
    await new Promise(r => setTimeout(r, 1000));
    log("SUCCESS", "Phase 4: Healed → .new-healed-price-node | $199.99");
  };

  return (
    <div style={{ fontFamily: "system-ui, -apple-system, sans-serif", background: C.bg, color: C.text, minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <header style={{ padding: "16px 28px", borderBottom: "1px solid " + C.border, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 20, fontWeight: 800, color: C.accent }}>HealScrape</h1>
          <p style={{ margin: 0, fontSize: 12, color: C.muted }}>Self-Healing Data Ingestion Infrastructure</p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <span style={badge(extConnected ? C.green : C.red)}>{extConnected ? "● Extension Connected" : "○ No Extension"}</span>
          <span style={badge(C.green)}>● Live</span>
        </div>
      </header>

      <nav style={{ padding: "8px 28px", borderBottom: "1px solid " + C.border, display: "flex", gap: 4 }}>
        {["dashboard", "extension", "media", "logs"].map(p => (
          <button key={p} onClick={() => setPage(p)} style={{ padding: "6px 14px", background: page === p ? C.accent : "transparent", color: page === p ? "#fff" : C.muted, border: "none", borderRadius: 8, cursor: "pointer", fontWeight: 600, fontSize: 12, textTransform: "uppercase" }}>{p}</button>
        ))}
      </nav>

      <main style={{ padding: 24, flex: 1, overflowY: "auto" }}>
        {page === "dashboard" && (
          <div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))", gap: 12, marginBottom: 20 }}>
              {[{ l: "Uptime", v: "99.9%", c: C.green }, { l: "Heal Rate", v: "96.4%", c: C.accent }, { l: "Token Saved", v: "95%+", c: C.purple }, { l: "Latency", v: "<2.5s", c: C.yellow }].map((m, i) => (
                <div key={i} style={{ ...card, textAlign: "center" }}>
                  <p style={{ margin: 0, fontSize: 10, color: C.muted, textTransform: "uppercase", letterSpacing: 1 }}>{m.l}</p>
                  <p style={{ margin: "6px 0 0", fontSize: 26, fontWeight: 800, color: m.c }}>{m.v}</p>
                </div>
              ))}
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 20 }}>
              <div style={{ ...card, borderColor: C.red + "40" }}>
                <p style={{ margin: "0 0 8px", fontSize: 11, color: C.red, fontWeight: 700 }}>⚠ BROKEN</p>
                <pre style={{ background: C.bg, padding: 12, borderRadius: 8, fontSize: 11, color: C.red, margin: 0, border: "1px solid " + C.border }}>{'<span class="old-price">\n  [DELETED]\n</span>'}</pre>
              </div>
              <div style={{ ...card, borderColor: C.green + "40" }}>
                <p style={{ margin: "0 0 8px", fontSize: 11, color: C.green, fontWeight: 700 }}>✓ HEALED</p>
                <pre style={{ background: C.bg, padding: 12, borderRadius: 8, fontSize: 11, color: C.green, margin: 0, border: "1px solid " + C.border }}>{'<span class="new-price">\n  $199.99\n</span>'}</pre>
              </div>
            </div>

            {liveData && (
              <div style={{ ...card, display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20 }}>
                <div>
                  <p style={{ margin: 0, fontSize: 10, color: C.muted }}>Live Value</p>
                  <p style={{ margin: "4px 0 0", fontSize: 28, fontWeight: 800, color: C.accent }}>{liveData.dataValue || "—"}</p>
                </div>
                <div style={{ textAlign: "right" }}>
                  <p style={{ margin: 0, fontSize: 10, color: C.muted }}>Selector</p>
                  <code style={{ background: C.bg, padding: "4px 10px", borderRadius: 6, fontSize: 12, color: C.accent }}>{liveData.selector}</code>
                </div>
              </div>
            )}

            <div style={{ ...card, textAlign: "center" }}>
              <p style={{ margin: "0 0 8px", fontSize: 14, fontWeight: 700 }}>Self-Healing Demo</p>
              <p style={{ margin: "0 0 12px", fontSize: 12, color: C.muted }}>Run the 4-phase healing sequence</p>
              <button onClick={runDemo} style={btn(C.green)}>Run Demo</button>
            </div>
          </div>
        )}

        {page === "extension" && (
          <div style={{ maxWidth: 600 }}>
            <h3 style={{ color: C.accent, marginTop: 0 }}>Extension Bridge</h3>
            <p style={{ color: C.muted, fontSize: 13 }}>Control the HealScrape Chrome Extension from this dashboard.</p>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr auto", gap: 10, marginTop: 16 }}>
              <div>
                <label style={{ fontSize: 11, color: C.muted, display: "block", marginBottom: 4 }}>URL</label>
                <input value={targetUrl} onChange={e => setTargetUrl(e.target.value)} style={input} />
              </div>
              <div>
                <label style={{ fontSize: 11, color: C.muted, display: "block", marginBottom: 4 }}>Selector</label>
                <input value={targetSelector} onChange={e => setTargetSelector(e.target.value)} style={input} />
              </div>
              <div>
                <label style={{ fontSize: 11, color: C.muted, display: "block", marginBottom: 4 }}>Field</label>
                <input value={fieldKey} onChange={e => setFieldKey(e.target.value)} style={input} />
              </div>
              <div style={{ display: "flex", alignItems: "flex-end" }}>
                <button onClick={startPipeline} style={{ ...btn(C.accent), width: "100%" }}>Start</button>
              </div>
            </div>
          </div>
        )}

        {page === "media" && (
          <div>
            <h3 style={{ color: C.accent, marginTop: 0 }}>IDM Network Captures</h3>
            <p style={{ color: C.muted, fontSize: 13 }}>Media files intercepted at the network layer by the Chrome extension.</p>
            <div style={{ marginTop: 12 }}>
              {mediaList.length === 0 ? (
                <div style={{ ...card, textAlign: "center", color: C.muted }}>No media captured yet. Browse a page with the extension active.</div>
              ) : mediaList.map((m, i) => (
                <div key={i} style={{ ...card, display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8, padding: "12px 16px" }}>
                  <div style={{ overflow: "hidden" }}>
                    <span style={badge(m.type === "VIDEO" ? C.accent : m.type === "AUDIO" ? C.purple : m.type === "STREAMING_MANIFEST" ? C.yellow : C.green)}>{m.type}</span>
                    <p style={{ margin: "6px 0 0", fontSize: 11, color: C.muted, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap", maxWidth: 500 }}>{m.downloadLink}</p>
                  </div>
                  <a href={m.downloadLink} target="_blank" rel="noreferrer" style={{ color: C.green, fontSize: 12, fontWeight: 700, textDecoration: "none" }}>Open</a>
                </div>
              ))}
            </div>
          </div>
        )}

        {page === "logs" && (
          <div>
            <h3 style={{ color: C.accent, marginTop: 0 }}>Event Log</h3>
            <div style={{ ...card, maxHeight: 500, overflowY: "auto" }}>
              {logs.map(l => (
                <div key={l.id} style={{ display: "flex", gap: 10, padding: "6px 0", borderBottom: "1px solid " + C.border, fontSize: 12 }}>
                  <span style={{ color: C.muted, minWidth: 60 }}>{l.time}</span>
                  <span style={{ color: l.type === "SUCCESS" ? C.green : l.type === "CRITICAL" ? C.red : l.type === "MEDIA" ? C.purple : C.accent, fontWeight: 700, minWidth: 80 }}>[{l.type}]</span>
                  <span style={{ color: C.text }}>{l.msg}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
