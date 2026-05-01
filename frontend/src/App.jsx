import { NavLink, Route, Routes } from "react-router-dom";
import Analyze from "./pages/Analyze";
import Results from "./pages/Results";
import About from "./pages/About";

function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-block">
          <p className="eyebrow">AI Transparency Suite</p>
          <h1 className="brand-title">BRSR ESG Intelligence</h1>
          <p className="brand-subtitle">Upload, analyze, and review transparency signals from BRSR disclosures.</p>
        </div>
        <nav className="topnav">
          <NavLink to="/" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            Analyze
          </NavLink>
          <NavLink
            to="/results"
            className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
          >
            Results
          </NavLink>
          <NavLink
            to="/about"
            className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
          >
            About
          </NavLink>
        </nav>
      </header>

      <main className="page-shell">
        <Routes>
          <Route path="/" element={<Analyze />} />
          <Route path="/results" element={<Results />} />
          <Route path="/about" element={<About />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
