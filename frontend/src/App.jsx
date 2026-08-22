import { useState, useEffect } from "react";
import Dashboard from "./pages/Dashboard";
import Benchmark from "./pages/Benchmark";
import Repairs from "./pages/Repairs";
import StrategyGraph from "./pages/StrategyGraph";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

export default function App() {
  const [page, setPage] = useState("dashboard");

  return (
    <div className="app">
      <aside className="sidebar">
        <h1>HealScrape</h1>
        <nav>
          <a href="#" className={page === "dashboard" ? "active" : ""} onClick={() => setPage("dashboard")}>
            Dashboard
          </a>
          <a href="#" className={page === "strategies" ? "active" : ""} onClick={() => setPage("strategies")}>
            Strategies
          </a>
          <a href="#" className={page === "repairs" ? "active" : ""} onClick={() => setPage("repairs")}>
            Repairs
          </a>
          <a href="#" className={page === "benchmark" ? "active" : ""} onClick={() => setPage("benchmark")}>
            Benchmark
          </a>
        </nav>
      </aside>
      <main className="main">
        {page === "dashboard" && <Dashboard api={API} />}
        {page === "strategies" && <StrategyGraph api={API} />}
        {page === "repairs" && <Repairs api={API} />}
        {page === "benchmark" && <Benchmark api={API} />}
      </main>
    </div>
  );
}
