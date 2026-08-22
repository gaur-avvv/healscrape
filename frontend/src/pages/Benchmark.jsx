import { useState } from "react";

export default function Benchmark() {
  const [results, setResults] = useState(null);
  const [running, setRunning] = useState(false);
  const [mutationType, setMutationType] = useState("class_rename");

  const runBenchmark = async () => {
    setRunning(true);
    try {
      const res = await fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/api/benchmark`);
      const data = await res.json();
      setResults(data);
    } catch {
      setResults({ recovery_rate: 0, total_mutations: 0, recovered: 0 });
    }
    setRunning(false);
  };

  const recoveryRate = results ? Math.round(results.recovery_rate * 100) : 0;

  return (
    <div>
      <h2 style={{ marginBottom: 24 }}>Chaos Benchmark</h2>

      <div className="card">
        <h3>Run Chaos Test</h3>
        <div style={{ display: "flex", gap: 12, alignItems: "center", marginTop: 8 }}>
          <select value={mutationType} onChange={(e) => setMutationType(e.target.value)}>
            <option value="class_rename">Class Rename</option>
            <option value="id_rename">ID Rename</option>
            <option value="tag_change">Tag Change</option>
            <option value="attribute_change">Attribute Change</option>
            <option value="wrapper_add">Wrapper Add</option>
            <option value="text_format">Text Format</option>
            <option value="order_change">Order Change</option>
            <option value="attribute_remove">Attribute Remove</option>
          </select>
          <button className="btn btn-danger" onClick={runBenchmark} disabled={running}>
            {running ? "Running..." : "Inject Mutations & Test"}
          </button>
        </div>
      </div>

      {results && (
        <div className="card">
          <h3>Results</h3>
          <p>Total Mutations: {results.total_mutations}</p>
          <p>Recovered: {results.recovered}</p>
          <p style={{ fontSize: 24, fontWeight: 700, color: recoveryRate >= 90 ? "var(--green)" : "var(--yellow)" }}>
            {recoveryRate}% Recovery
          </p>
          <div className="benchmark-bar">
            <div className="fill" style={{ width: `${recoveryRate}%` }} />
          </div>
          {recoveryRate >= 90 && (
            <p style={{ color: "var(--green)" }}>Target met: &gt;90% recovery rate</p>
          )}
        </div>
      )}

      <div className="card">
        <h3>Mutation Types</h3>
        <table>
          <thead>
            <tr>
              <th>Mutation</th>
              <th>Description</th>
              <th>Severity</th>
            </tr>
          </thead>
          <tbody>
            <tr><td>class_rename</td><td>Renames CSS classes on elements</td><td>Medium</td></tr>
            <tr><td>id_rename</td><td>Changes element ID values</td><td>High</td></tr>
            <tr><td>tag_change</td><td>Swaps tag names (e.g., h1 to div)</td><td>High</td></tr>
            <tr><td>attribute_change</td><td>Adds/modifies data attributes</td><td>Low</td></tr>
            <tr><td>wrapper_add</td><td>Wraps elements in new containers</td><td>Medium</td></tr>
            <tr><td>text_format</td><td>Changes text casing</td><td>Low</td></tr>
            <tr><td>order_change</td><td>Shuffles sibling order</td><td>Medium</td></tr>
            <tr><td>attribute_remove</td><td>Removes element attributes</td><td>High</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
