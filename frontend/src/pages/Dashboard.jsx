export default function Dashboard() {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth({ status: "unreachable" }))
      .finally(() => setLoading(false));
  }, []);

  const healthClass =
    !loading && health?.status === "ok" ? "healthy" : "degraded";

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <h2>Site Health</h2>
        <span className={`health-badge ${healthClass}`}>
          {loading ? "Checking..." : health?.status === "ok" ? "Healthy" : "API Unreachable"}
        </span>
      </div>

      <div className="metric-grid">
        <div className="card metric">
          <div className="value">--</div>
          <div className="label">Recovery Rate</div>
        </div>
        <div className="card metric">
          <div className="value">--</div>
          <div className="label">Active Strategies</div>
        </div>
        <div className="card metric">
          <div className="value">--</div>
          <div className="label">Repairs Today</div>
        </div>
        <div className="card metric">
          <div className="value">--</div>
          <div className="label">Drift Score</div>
        </div>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <h3>Strategy Graph</h3>
        <div className="strategy-graph">
          <div className="strategy-node active">CSS</div>
          <div className="strategy-node">JSON-LD</div>
          <div className="strategy-node">XPath</div>
          <div className="strategy-node">Semantic</div>
          <div className="strategy-node">SPA State</div>
        </div>
      </div>
    </div>
  );
}
