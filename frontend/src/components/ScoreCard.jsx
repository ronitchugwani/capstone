function ScoreCard({ code, label, value, suffix = "", variant = "neutral" }) {
  return (
    <article className={`score-card ${variant}`}>
      <div className="score-card-top">
        <span className="score-code">{code}</span>
        <span className="score-label">{label}</span>
      </div>
      <strong className="score-value">
        {value}
        {suffix}
      </strong>
    </article>
  );
}

export default ScoreCard;
