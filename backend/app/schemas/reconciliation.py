from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class RecordEvidenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    record_id: str
    record_type: str
    merchant_id: int
    amount: float
    currency: str
    transaction_date: str
    reference_id: str | None = None
    description: str | None = None


class CandidateEvidenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    external_record_id: str
    score: float
    amount: float
    currency: str
    transaction_date: str
    amount_difference: float
    date_difference_days: int
    reference_id: str | None
    reference_match: bool
    reason: str


class ExceptionEvidenceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    internal: RecordEvidenceResponse | None
    external: RecordEvidenceResponse | None
    amount_difference: float | None
    date_difference_days: int | None
    reference_match: bool
    merchant_match: bool
    currency_match: bool
    candidates: list[CandidateEvidenceResponse]


class AIInvestigationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exception_id: str
    title: str
    root_cause: str
    financial_impact: float
    recommended_action: str
    confidence: str
    ai_explanation: str | None = None
    evidence_summary: list[str]


class MatchResultResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    matched: bool
    score: float
    reason: str
    internal_record_id: str
    external_record_id: str | None = None


class ReconciliationSummaryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_internal: int
    total_external: int
    matched: int
    unmatched_internal: int
    unmatched_external: int
    discrepancies: int


class ReconciliationExceptionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exception_id: str
    exception_type: str
    severity: str
    internal_record_id: str | None
    external_record_id: str | None
    financial_impact: float
    reason: str
    recommended_action: str
    evidence: ExceptionEvidenceResponse | None = None

    ai_investigation: AIInvestigationResponse | None = None


class ReconciliationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    results: list[MatchResultResponse]
    summary: ReconciliationSummaryResponse
    exceptions: list[ReconciliationExceptionResponse]