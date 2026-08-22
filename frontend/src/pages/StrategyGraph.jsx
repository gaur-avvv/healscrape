import { useState, useEffect } from "react";

export default function StrategyGraph({ api }) {
  const [sites, setSites] = useState([]);
  const [selectedSite, setSelectedSite] = useState(null);
  const [strategies, setStrategies] = useState([]);

  useEffect(() => {
    fetch(`${api}/api/sites`).then((r) => r.json()).then(setSites);
  }, [api]);

  useEffect(() => {
    if (selectedSite) {
      fetch(`${api}/api/sites/${selectedSite}/strategies`).then((r) => r.json()).then(setStrategies);
    }
  }, [api, selectedSite]);

  const strategyColors = {
    css: "#58a6ff",
    jsonld: "#3fb950",
    spa_state: "#d29922",
    api: "#bc8cff",
    semantic: "#f778ba",
    xpath: "#79c0ff",
  };

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>Strategy Graph</h2>

      <div className="card">
        <h3>Select Site</h3>
        <select onChange={(e) => setSelectedSite(e.target.value)} value={selectedSite || ""}>
          <option value="">-- Select a site --</option>
          {sites.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
      </div>

      <div className="card">
        <h3>Extraction Pipeline</h3>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "16px 0" }}>
          {["api", "jsonld", "spa_state", "css", "xpath", "semantic"].map((tier) => (
            <div key={tier} className="strategy-node active" style={{ borderColor: strategyColors[tier] }}>
              {tier}
            </div>
          ))}
        </div>
        <p style={{ opacity: 0.7, fontSize: 13 }}>
          Strategies are tried left-to-right. On failure, the router skips to the next tier.
        </p>
      </div>

      {strategies.length > 0 && (
        <div className="card">
          <h3>Active Strategies</h3>
          <table>
            <thead>
              <tr><th>Type</th><th>Priority</th><th>Success</th><th>Failure</th><th>Avg Quality</th><th>Last Used</th></tr>
            </thead>
            <tbody>
              {strategies.map((s) => (
                <tr key={s.id}>
                  <td style={{ color: strategyColors[s.strategy_type] || "var(--text)" }}>{s.strategy_type}</td>
                  <td>{s.priority}</td>
                  <td>{s.success_count}</td>
                  <td>{s.failure_count}</td>
                  <td>{s.avg_quality_score.toFixed(2)}</td>
                  <td>{s.last_used ? new Date(s.last_used).toLocaleString() : "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
