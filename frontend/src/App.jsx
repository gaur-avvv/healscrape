import { useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [health, setHealth] = useState(null);
  const [error, setError] = useState(null);

  const fetchHealth = async () => {
    try {
      const res = await fetch(`${API}/api/health`);
      const data = await res.json();
      setHealth(data);
      setError(null);
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <div style={{ fontFamily: "sans-serif", padding: 20, background: "#0d1117", color: "#c9d1d1", minHeight: "100vh" }}>
      <h1 style={{ color: "#58a6ff" }}>HealScrape</h1>
      <p>API URL: {API}</p>
      {error && <p style={{ color: "#f85149" }}>Error: {error}</p>}
      {health && <p style={{ color: "#3fb950" }}>API Status: {health.status}</p>}
      <button onClick={fetchHealth} style={{ padding: "8px 16px", background: "#238636", color: "white", border: "none", borderRadius: 6, cursor: "pointer", marginTop: 10 }}>
        Test API Connection
      </button>
      <nav style={{ marginTop: 20, display: "flex", gap: 10 }}>
        <button onClick={() => setPage("dashboard")} style={{ padding: "6px 12px", background: page === "dashboard" ? "#238636" : "#30363d", color: "white", border: "none", borderRadius: 4 }}>Dashboard</button>
        <button onClick={() => setPage("strategies")} style={{ padding: "6px 12px", background: page === "strategies" ? "#238636" : "#30363d", color: "white", border: "none", borderRadius: 4 }}>Strategies</button>
        <button onClick={() => setPage("repairs")} style={{ padding: "6px 12px", background: page === "repairs" ? "#238636" : "#30363d", color: "white", border: "none", borderRadius: 4 }}>Repairs</button>
        <button onClick={() => setPage("benchmark")} style={{ padding: "6px 12px", background: page === "benchmark" ? "#238636" : "#30363d", color: "white", border: "none", borderRadius: 4 }}>Benchmark</button>
      </nav>
      <div style={{ marginTop: 20, padding: 16, background: "#161b22", borderRadius: 8, border: "1px solid #30363d" }}>
        <h3>{page.charAt(0).toUpperCase() + page.slice(1)}</h3>
        <p style={{ opacity: 0.7 }}>Page content for {page}</p>
      </div>
    </div>
  );
}
