function About() {
  return (
    <section className="card about-panel">
      <p className="eyebrow">About The System</p>
      <h2>BRSR Greenwashing Detection & Transparency Scoring</h2>
      <p className="lead">
        This dashboard is designed for ESG analysts, compliance teams, and sustainability leaders
        who need a faster way to read large BRSR disclosures.
      </p>
      <div className="about-grid">
        <article>
          <h3>What it does</h3>
          <p>
            The backend extracts report text, maps disclosures to SEBI principles, flags vague or
            hedged claims, and computes a transparency score.
          </p>
        </article>
        <article>
          <h3>Why it helps</h3>
          <p>
            It compresses long ESG reports into interpretable signals that teams can benchmark,
            review, and investigate quickly.
          </p>
        </article>
      </div>
    </section>
  );
}

export default About;
