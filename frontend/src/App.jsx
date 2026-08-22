import { useState, useEffect } from "react";
import Dashboard from "./pages/Dashboard";
import Benchmark from "./pages/Benchmark";
import Repairs from "./pages/Repairs";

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
          <a href="#" className={page === "repairs" ? "active" : ""} onClick={() => setPage("repairs")}>
            Repair Timeline
          </a>
          <a href="#" className={page === "benchmark" ? "active" : ""} onClick={() => setPage("benchmark")}>
            Chaos Benchmark
          </a>
        </nav>
      </aside>
      <main className="main">
        {page === "dashboard" && <Dashboard />}
        {page === "repairs" && <Repairs />}
        {page === "benchmark" && <Benchmark />}
      </main>
    </div>
  );
}
