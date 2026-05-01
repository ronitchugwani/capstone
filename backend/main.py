"""FastAPI entrypoint for the BRSR ESG analysis backend.

This module exposes a lightweight API layer for uploading PDF reports,
running the NLP pipeline, and returning JSON analysis results.
"""

from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from pipeline.pipeline import process_pdf


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
LOGGER = logging.getLogger(__name__)


app = FastAPI(
    title="BRSR Greenwashing Detection API",
    description="API for PDF-based ESG analysis and transparency scoring.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root() -> dict[str, str]:
    """Return a simple health check response."""

    return {"status": "BRSR API running"}


@app.post("/analyze", response_model=None)
async def analyze_pdf(file: UploadFile = File(...)) -> Any:
    """Accept a PDF upload, run the analysis pipeline, and return JSON results.

    The uploaded file is written to a temporary location and removed after the
    pipeline completes, regardless of success or failure.

    Args:
        file: Uploaded PDF file.

    Returns:
        The analysis result from the pipeline, or a JSON error payload if the
        request cannot be processed.
    """

    LOGGER.info("Received analyze request for file: %s", file.filename)

    if not file.filename:
        LOGGER.error("Analyze request failed: uploaded file has no filename")
        return JSONResponse(
            status_code=400,
            content={"error": "Uploaded file must have a filename.", "status": "failed"},
        )

    if Path(file.filename).suffix.lower() != ".pdf":
        LOGGER.error("Analyze request failed: non-PDF file uploaded: %s", file.filename)
        return JSONResponse(
            status_code=400,
            content={"error": "Only PDF files are supported.", "status": "failed"},
        )

    temp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            file_bytes = await file.read()
            temp_file.write(file_bytes)
            temp_path = temp_file.name

        LOGGER.info("Processing started for temporary file: %s", temp_path)
        result = process_pdf(temp_path)

        if result.get("status") == "failed":
            LOGGER.error("Pipeline returned failure for file %s: %s", file.filename, result)
            return JSONResponse(status_code=500, content=result)

        LOGGER.info("Processing completed successfully for file: %s", file.filename)
        return result
    except Exception as exc:
        LOGGER.error("Analyze request failed for file %s: %s", file.filename, exc, exc_info=True)
        return JSONResponse(
            status_code=500,
            content={"error": str(exc), "status": "failed"},
        )
    finally:
        await file.close()
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
                LOGGER.info("Deleted temporary file: %s", temp_path)
            except OSError as exc:
                LOGGER.error("Failed to delete temporary file %s: %s", temp_path, exc)
