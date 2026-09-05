from __future__ import annotations

import os
import tempfile
from dataclasses import asdict, is_dataclass
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.audit import AuditService
from app.schemas.reconciliation import ReconciliationResponse
from app.services import ReconciliationService


router = APIRouter()

# In-memory audit trail.
# This will later be replaceable with persistent database storage.
audit_service = AuditService()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "ReconLens",
        "version": "0.1.0",
    }


def _serialize(value):
    """
    Convert ReconLens domain objects into JSON-safe structures.

    Dataclasses are explicitly supported because several ReconLens
    result objects use slots=True and therefore do not have __dict__.
    """

    if value is None:
        return None

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (str, int, float, bool)):
        return value

    if is_dataclass(value):
        return _serialize(asdict(value))

    if isinstance(value, dict):
        return {
            str(key): _serialize(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [_serialize(item) for item in value]

    if hasattr(value, "isoformat"):
        return value.isoformat()

    if hasattr(value, "__dict__"):
        return {
            key: _serialize(item)
            for key, item in vars(value).items()
        }

    return str(value)


@router.post(
    "/reconcile",
    response_model=ReconciliationResponse,
)
async def reconcile(
    internal_file: UploadFile = File(...),
    external_file: UploadFile = File(...),
) -> ReconciliationResponse:
    """
    Reconcile an internal CSV file against an external CSV file.

    Pipeline:

        Internal CSV
              +
        External CSV
              ↓
        ReconciliationService
              ↓
        Deterministic reconciliation
              ↓
        Exception classification
              ↓
        Candidate discovery
              ↓
        AI investigation
              ↓
        API response
    """

    if not internal_file.filename:
        raise HTTPException(
            status_code=400,
            detail="Internal CSV file is required.",
        )

    if not external_file.filename:
        raise HTTPException(
            status_code=400,
            detail="External CSV file is required.",
        )

    if not internal_file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Internal file must be a CSV file.",
        )

    if not external_file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="External file must be a CSV file.",
        )

    internal_path: Path | None = None
    external_path: Path | None = None

    try:
        internal_data = await internal_file.read()
        external_data = await external_file.read()

        if not internal_data:
            raise HTTPException(
                status_code=400,
                detail="Internal CSV file is empty.",
            )

        if not external_data:
            raise HTTPException(
                status_code=400,
                detail="External CSV file is empty.",
            )

        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".csv",
            delete=False,
        ) as internal_temp:
            internal_temp.write(internal_data)
            internal_path = Path(internal_temp.name)

        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".csv",
            delete=False,
        ) as external_temp:
            external_temp.write(external_data)
            external_path = Path(external_temp.name)

        service = ReconciliationService()

        result = service.reconcile_csv(
            internal_path,
            external_path,
        )

        serialized_result = _serialize(result)

        # --------------------------------------------------------------
        # Attach each AI investigation to its corresponding exception.
        # --------------------------------------------------------------

        exceptions = serialized_result.get(
            "exceptions",
            [],
        )

        investigations = serialized_result.get(
            "investigations",
            [],
        )

        investigations_by_id = {
            investigation["exception_id"]: investigation
            for investigation in investigations
        }

        for exception in exceptions:
            exception["ai_investigation"] = (
                investigations_by_id.get(
                    exception["exception_id"]
                )
            )

        # The public API exposes AI investigation inside each
        # exception rather than as a separate top-level collection.
        serialized_result.pop(
            "investigations",
            None,
        )

        return ReconciliationResponse.model_validate(
            serialized_result
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    finally:
        if internal_path and internal_path.exists():
            os.unlink(internal_path)

        if external_path and external_path.exists():
            os.unlink(external_path)


# ======================================================================
# HUMAN-IN-THE-LOOP EXCEPTION RESOLUTION
# ======================================================================


@router.post("/exceptions/{exception_id}/approve")
async def approve_exception(
    exception_id: str,
    reason: str = "Approved by finance operator.",
) -> dict:
    """
    Approve an exception resolution.

    The financial decision remains human-controlled.
    ReconLens records the decision in the audit trail.
    """

    event = audit_service.record(
        exception_id=exception_id,
        action="approve_resolution",
        actor="finance_operator",
        status="approved",
        reason=reason,
    )

    return {
        "status": "approved",
        "exception_id": exception_id,
        "message": "Exception resolution approved.",
        "audit_event": _serialize(event),
    }


@router.post("/exceptions/{exception_id}/reject")
async def reject_exception(
    exception_id: str,
    reason: str = "Rejected by finance operator.",
) -> dict:
    """
    Reject an exception resolution.

    The rejection is recorded for auditability.
    """

    event = audit_service.record(
        exception_id=exception_id,
        action="reject_resolution",
        actor="finance_operator",
        status="rejected",
        reason=reason,
    )

    return {
        "status": "rejected",
        "exception_id": exception_id,
        "message": "Exception resolution rejected.",
        "audit_event": _serialize(event),
    }


@router.get("/exceptions/{exception_id}/audit")
async def get_exception_audit(
    exception_id: str,
) -> dict:
    """
    Return the audit history for an exception.
    """

    events = audit_service.list_events(
        exception_id=exception_id
    )

    return {
        "exception_id": exception_id,
        "events": _serialize(events),
        "count": len(events),
    }