export default function Repairs({ api }) {
  const [sites, setSites] = useState([]);
  const [selectedSite, setSelectedSite] = useState(null);
  const [repairs, setRepairs] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetch(`${api}/api/sites`).then((r) => r.json()).then(setSites);
  }, [api]);

  useEffect(() => {
    if (selectedSite) {
      setLoading(true);
      fetch(`${api}/api/sites/${selectedSite}/repairs`)
        .then((r) => r.json())
        .then(setRepairs)
        .finally(() => setLoading(false));
    }
  }, [api, selectedSite]);

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>Repair Timeline</h2>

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
        <h3>Recent Repairs</h3>
        {loading ? (
          <p>Loading...</p>
        ) : repairs.length === 0 ? (
          <p style={{ opacity: 0.6 }}>No repair events yet. Trigger a mutation to see healing in action.</p>
        ) : (
          <ul className="timeline">
            {repairs.map((r) => (
              <li key={r.id} className={r.status === "healed" ? "healed" : "failed"}>
                <div><strong>{r.field_name || "unknown"}</strong> — {r.explanation || r.failure_type}</div>
                <div style={{ fontSize: 12, marginTop: 4, opacity: 0.7 }}>
                  Drift: {r.drift_score?.toFixed(3) ?? "-"} | Quality: {r.quality_before?.toFixed(2) ?? "-"} → {r.quality_after?.toFixed(2) ?? "-"}
                </div>
                <div className="time">{new Date(r.created_at).toLocaleString()}</div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
