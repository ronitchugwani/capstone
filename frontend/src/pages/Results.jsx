import { useLocation, useNavigate } from "react-router-dom";
import Charts from "../components/Charts";
import ScoreCard from "../components/ScoreCard";

const gradeVariantMap = {
  "A+": "success",
  A: "success",
  B: "info",
  C: "warning",
  D: "danger",
  E: "danger",
  F: "danger",
};

const riskVariantMap = {
  "Low Risk": "success",
  "Medium Risk": "warning",
  "High Risk": "danger",
  "Critical Risk": "danger",
};

function Results() {
  const location = useLocation();
  const navigate = useNavigate();
  const result = location.state?.result;

  if (!result) {
    return (
      <section className="empty-state card">
        <h2>No analysis result loaded</h2>
        <p>Upload a report or use the demo flow to view the dashboard.</p>
        <button type="button" className="primary-button" onClick={() => navigate("/")}>
          Go to Analyze
        </button>
      </section>
    );
  }

  const components = result.components || {};
  const flaggedSentences = Array.isArray(result.flagged_sentences) ? result.flagged_sentences : [];
  const componentCards = [
    { key: "C", label: "Completeness", value: components.C ?? 0, variant: "success" },
    { key: "S", label: "Specificity", value: components.S ?? 0, variant: "info" },
    { key: "V", label: "Clarity", value: components.V ?? 0, variant: "warning" },
    { key: "G", label: "SDG Alignment", value: components.G ?? 0, variant: "danger" },
  ];

  return (
    <section className="results-layout">
      <div className="results-header card">
        <div className="results-header-copy">
          <p className="eyebrow">Analysis Summary</p>
          <h2>{result.company || "Unknown Company"}</h2>
          <p className="lead">
            Review the transparency score, principle spread, and flagged sustainability claims.
          </p>
          <div className="results-meta-row">
            <span className={`badge badge-${gradeVariantMap[result.grade] || "info"}`}>
              Grade {result.grade || "--"}
            </span>
            <span className={`badge badge-${riskVariantMap[result.risk] || "warning"}`}>
              {result.risk || "--"}
            </span>
          </div>
        </div>

        <div className="headline-panel">
          <div className="headline-metric">
            <span className="metric-label">Transparency Score</span>
            <span className="metric-value">{result.ts ?? "--"}</span>
          </div>
          <div className="headline-aside">
            <div>
              <span className="mini-label">Sentences</span>
              <strong>{result.total_sentences ?? 0}</strong>
            </div>
            <div>
              <span className="mini-label">Principles</span>
              <strong>{Array.isArray(result.principles_found) ? result.principles_found.length : 0}</strong>
            </div>
          </div>
        </div>
      </div>

      <div className="score-grid">
        {componentCards.map((card) => (
          <ScoreCard
            key={card.key}
            code={card.key}
            label={card.label}
            value={card.value}
            suffix="%"
            variant={card.variant}
          />
        ))}
      </div>

      <Charts components={components} principleDistribution={result.principle_distribution || {}} />

      <div className="insight-grid">
        <article className="card info-card">
          <div className="section-heading">
            <h3>Principles Covered</h3>
          </div>
          {Array.isArray(result.principles_found) && result.principles_found.length > 0 ? (
            <div className="pill-row">
              {result.principles_found.map((principle) => (
                <span key={principle} className="pill">
                  {principle}
                </span>
              ))}
            </div>
          ) : (
            <p className="muted-text">No principles detected.</p>
          )}
        </article>

        <article className="card flag-panel">
          <div className="section-heading">
            <h3>Flagged Sentences</h3>
            <span className="section-note">Top 10 potential greenwashing statements</span>
          </div>
          {flaggedSentences.length > 0 ? (
            <div className="flag-list">
              {flaggedSentences.map((item, index) => {
                const sentence = typeof item === "string" ? item : item?.sentence || "No sentence available";
                const reason = typeof item === "string" ? "" : item?.reason || "";

                return (
                  <article key={`${sentence}-${index}`} className="flag-card">
                    <p>{sentence}</p>
                    {reason ? <span className="flag-reason">{reason}</span> : null}
                  </article>
                );
              })}
            </div>
          ) : (
            <p className="muted-text">No flagged sentences available for this run.</p>
          )}
        </article>
      </div>
    </section>
  );
}

export default Results;
