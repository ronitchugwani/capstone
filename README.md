# BRSR Greenwashing Detection & Transparency Scoring System

Production-grade FastAPI backend for analyzing Indian SEBI BRSR reports, classifying ESG disclosures across nine principles, detecting potential greenwashing, and computing a transparency score.

## Project Structure

```text
capstone/
├── app/
│   ├── api/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   └── schemas.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── logging.py
│   ├── domain/
│   │   ├── __init__.py
│   │   └── models.py
│   ├── extraction/
│   │   ├── __init__.py
│   │   └── pdf_extractor.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── classifier.py
│   │   └── greenwashing.py
│   ├── pipeline/
│   │   ├── __init__.py
│   │   └── pipeline.py
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   └── segmenter.py
│   ├── scoring/
│   │   ├── __init__.py
│   │   └── scoring.py
│   └── storage/
│       ├── __init__.py
│       ├── database.py
│       └── repository.py
├── requirements.txt
└── README.md
```

## Local Setup

1. Create and activate a Python 3.10+ virtual environment.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Install system dependencies:
   - PostgreSQL
   - Tesseract OCR
   - Poppler utilities for `pdf2image`
4. Export environment variables:

   ```bash
   set DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/brsr
   set ESG_BERT_MODEL_DIR=C:\path\to\local_models\esg-bert
   set NLI_MODEL_DIR=C:\path\to\local_models\bart-large-mnli
   set TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
   ```

5. Run the API:

   ```bash
   uvicorn app.api.main:app --reload
   ```

## Endpoints

- `POST /analyze` - Upload a BRSR PDF and run the full pipeline
- `GET /benchmark/{company}` - Return latest benchmark trends for a company
- `GET /risk-alert/{company}` - Return latest greenwashing risk alert
- `GET /health` - Health check
