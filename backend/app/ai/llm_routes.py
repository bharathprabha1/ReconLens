from __future__ import annotations

import json
import subprocess
from pathlib import Path

from fastapi import APIRouter, HTTPException

router = APIRouter(prefix="/ai", tags=["AI"])


@router.post("/explain")
def explain_exception(payload: dict) -> dict:
    """
    Generate an evidence-grounded explanation using the local
    Mistral 7B model running in the dedicated .llm-venv.
    """

    project_root = Path(__file__).resolve().parents[3]

    llm_python = project_root / ".llm-venv" / "Scripts" / "python.exe"
    worker = project_root / "backend" / "app" / "ai" / "llm_worker.py"

    if not llm_python.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Local LLM Python environment not found: {llm_python}",
        )

    if not worker.exists():
        raise HTTPException(
            status_code=500,
            detail=f"LLM worker not found: {worker}",
        )

    try:
        process = subprocess.run(
            [
                str(llm_python),
                str(worker),
                json.dumps(payload, default=str),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )

        if process.returncode != 0:
            raise RuntimeError(
                process.stderr.strip()
                or "Local Mistral worker failed."
            )

        output = process.stdout.strip()

        if not output:
            raise RuntimeError("Local Mistral returned an empty response.")

        return json.loads(output)

    except subprocess.TimeoutExpired as exc:
        raise HTTPException(
            status_code=504,
            detail="Local Mistral investigation timed out.",
        ) from exc

    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=500,
            detail="Local Mistral returned invalid JSON.",
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Local AI investigation failed: {exc}",
        ) from exc