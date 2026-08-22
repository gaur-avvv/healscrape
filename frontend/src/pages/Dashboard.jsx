export default function Dashboard({ api }) {
  const [health, setHealth] = useState(null);
  const [sites, setSites] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function fetchData() {
      try {
        const [h, s] = await Promise.all([
          fetch(`${api}/api/health`).then((r) => r.json()),
          fetch(`${api}/api/sites`).then((r) => r.json()),
        ]);
        setHealth(h);
        setSites(s);
      } catch (e) {
        setError(e.message);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [api]);

  const healthClass = !loading && health?.status === "ok" ? "healthy" : "degraded";

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <h2>Site Health</h2>
        <span className={`health-badge ${healthClass}`}>
          {loading ? "Checking..." : health?.status === "ok" ? "Healthy" : "Degraded"}
        </span>
      </div>

      {error && <div className="card" style={{ borderColor: "var(--red)" }}>API Error: {error}</div>}

      <div className="metric-grid">
        <div className="card metric">
          <div className="value">{sites.length}</div>
          <div className="label">Active Sites</div>
        </div>
        <div className="card metric">
          <div className="value">{sites.filter((s) => s.active).length}</div>
          <div className="label">Running</div>
        </div>
        <div className="card metric">
          <div className="value">6</div>
          <div className="label">Extraction Tiers</div>
        </div>
        <div className="card metric">
          <div className="value">8</div>
          <div className="label">Mutation Types</div>
        </div>
      </div>

      <div className="card">
        <h3>Sites</h3>
        {sites.length === 0 ? (
          <p style={{ opacity: 0.6 }}>No sites configured. Trigger a scrape to create one.</p>
        ) : (
          <table>
            <thead>
              <tr><th>Name</th><th>URL</th><th>Active</th><th>Created</th></tr>
            </thead>
            <tbody>
              {sites.map((s) => (
                <tr key={s.id}>
                  <td>{s.name}</td>
                  <td style={{ maxWidth: 200, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{s.url}</td>
                  <td>{s.active ? "Yes" : "No"}</td>
                  <td>{s.created_at ? new Date(s.created_at).toLocaleDateString() : "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
