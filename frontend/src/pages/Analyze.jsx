import { useState } from "react";
import { useNavigate } from "react-router-dom";
import UploadBox from "../components/UploadBox";
import { analyzePDF } from "../services/api";
import sampleData from "../data/sampleData";

function Analyze() {
  const navigate = useNavigate();
  const [selectedFile, setSelectedFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setError("Select a PDF report before starting analysis.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const result = await analyzePDF(selectedFile);
      const fallbackCompany = selectedFile.name.replace(/\.pdf$/i, "");
      navigate("/results", {
        state: {
          result: {
            ...result,
            company:
              result?.company && !String(result.company).toLowerCase().startsWith("tmp")
                ? result.company
                : fallbackCompany,
          },
        },
      });
    } catch (requestError) {
      const message =
        requestError?.response?.data?.error ||
        requestError?.message ||
        "Analysis failed. Please try again.";
      setError(message);
    } finally {
      setLoading(false);
    }
  };

  const handleDemo = () => {
    navigate("/results", {
      state: { result: sampleData },
    });
  };

  return (
    <section className="analyze-page">
      <article className="analyze-intro">
        <p className="eyebrow">Upload BRSR Report</p>
        <h2>Analyze ESG disclosures with one PDF upload.</h2>
        <p className="lead">
          Drop a sustainability report, run the AI pipeline, and view transparency score,
          principle coverage, and flagged claims in a structured dashboard.
        </p>
      </article>

      <article className="upload-panel card upload-panel-centered">
        <UploadBox file={selectedFile} onFileSelected={setSelectedFile} disabled={loading} />

        {error ? <p className="status-banner error">{error}</p> : null}
        {loading ? (
          <div className="loading-row">
            <span className="spinner" />
            <span>Analyzing report, extracting evidence, and scoring transparency...</span>
          </div>
        ) : null}

        <div className="button-row">
          <button type="button" className="primary-button" onClick={handleAnalyze} disabled={loading}>
            {loading ? "Processing..." : "Analyze Report"}
          </button>
          <button type="button" className="secondary-button" onClick={handleDemo} disabled={loading}>
            Try Demo
          </button>
        </div>
      </article>
    </section>
  );
}

export default Analyze;
