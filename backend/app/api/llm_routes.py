from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/ai", tags=["AI"])


class AIExplainRequest(BaseModel):
    exception: dict
    investigation: dict
    evidence: dict


@router.post("/explain")
def explain_exception(payload: AIExplainRequest) -> dict:
    """
    Generate an explainable investigation using the local
    Mistral 7B model running in the dedicated LLM environment.
    """

    project_root = Path(__file__).resolve().parents[3]

    worker = project_root / "backend" / "app" / "ai" / "llm_worker.py"

    llm_python = (
        project_root
        / ".llm-venv"
        / "Scripts"
        / "python.exe"
    )

    if not worker.exists():
        raise HTTPException(
            status_code=500,
            detail=f"LLM worker not found: {worker}",
        )

    if not llm_python.exists():
        raise HTTPException(
            status_code=500,
            detail=f"LLM Python environment not found: {llm_python}",
        )

    try:
        completed = subprocess.run(
            [
                str(llm_python),
                str(worker),
            ],
            input=json.dumps(payload.model_dump()),
            text=True,
            capture_output=True,
            timeout=120,
        )

    except subprocess.TimeoutExpired as exc:
        raise HTTPException(
            status_code=504,
            detail="Local Mistral inference timed out.",
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Unable to start local AI worker: {exc}",
        ) from exc

    if completed.returncode != 0:
        error = (
            completed.stderr.strip()
            or completed.stdout.strip()
            or "Unknown local AI worker error."
        )

        raise HTTPException(
            status_code=500,
            detail=error,
        )

    try:
        result = json.loads(
            completed.stdout.strip()
        )

    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=500,
            detail=(
                "Local AI worker returned invalid JSON: "
                + completed.stdout[-1000:]
            ),
        ) from exc

    if result.get("error"):
        raise HTTPException(
            status_code=500,
            detail=result["error"],
        )

    return result
