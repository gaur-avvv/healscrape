export default function Repairs() {
  const repairs = [];

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>Repair Timeline</h2>

      <div className="card">
        <h3>Recent Repairs</h3>
        {repairs.length === 0 ? (
          <p style={{ opacity: 0.6 }}>No repair events yet. Run the demo to see healing in action.</p>
        ) : (
          <ul className="timeline">
            {repairs.map((r, i) => (
              <li key={i} className={r.status}>
                <div>{r.explanation}</div>
                <div className="time">{r.created_at}</div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
