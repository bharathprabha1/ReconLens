from __future__ import annotations

import json
from dataclasses import dataclass
from decimal import Decimal

from app.ai.local_llm import LocalMistralClient
from app.ai.prompts import (
    INVESTIGATION_SYSTEM_PROMPT,
    build_investigation_prompt,
)
from app.exceptions import ReconciliationException


@dataclass(frozen=True, slots=True)
class InvestigationResult:
    exception_id: str
    title: str
    root_cause: str
    financial_impact: Decimal
    recommended_action: str
    confidence: str
    evidence_summary: list[str]
    ai_explanation: str | None = None


class AIInvestigator:
    """
    Explainable AI investigation layer.

    ReconLens remains authoritative for:
    - financial impact
    - reconciliation decisions
    - candidate scores
    - confidence
    - transaction IDs
    - evidence

    Mistral is used only to interpret structured evidence.
    """

    def __init__(
        self,
        llm_client: LocalMistralClient | None = None,
        use_llm: bool = True,
    ) -> None:
        self.llm_client = llm_client
        self.use_llm = use_llm

    def investigate(
        self,
        exception: ReconciliationException,
    ) -> InvestigationResult:

        evidence = exception.evidence

        if evidence is None:
            return InvestigationResult(
                exception_id=exception.exception_id,
                title="Insufficient investigation evidence",
                root_cause=exception.reason,
                financial_impact=exception.financial_impact,
                recommended_action=exception.recommended_action,
                confidence="low",
                evidence_summary=[],
                ai_explanation=None,
            )

        evidence_summary = self._build_evidence_summary(exception)

        deterministic = self._deterministic_investigation(
            exception,
            evidence_summary,
        )

        if not self.use_llm:
            return deterministic

        try:
            if self.llm_client is None:
                self.llm_client = LocalMistralClient()

            prompt = self._build_llm_prompt(
                exception,
                evidence_summary,
            )

            ai_explanation = self.llm_client.generate(
                prompt,
                max_tokens=350,
                temperature=0.1,
            )

            return InvestigationResult(
                exception_id=deterministic.exception_id,
                title=deterministic.title,
                root_cause=deterministic.root_cause,
                financial_impact=deterministic.financial_impact,
                recommended_action=deterministic.recommended_action,
                confidence=deterministic.confidence,
                evidence_summary=deterministic.evidence_summary,
                ai_explanation=ai_explanation,
            )

        except Exception:
            # AI failure must never break reconciliation.
            return deterministic

    @staticmethod
    def _build_evidence_summary(
        exception: ReconciliationException,
    ) -> list[str]:

        evidence = exception.evidence

        if evidence is None:
            return []

        summary: list[str] = []

        if evidence.internal is not None:
            internal = evidence.internal

            summary.extend(
                [
                    f"Internal record: {internal.record_id}",
                    f"Internal amount: {internal.amount} {internal.currency}",
                    f"Internal reference: {internal.reference_id or 'N/A'}",
                    (
                        "Internal date: "
                        f"{internal.transaction_date.date().isoformat()}"
                    ),
                ]
            )

        if evidence.external is not None:
            external = evidence.external

            summary.extend(
                [
                    f"External record: {external.record_id}",
                    f"External amount: {external.amount} {external.currency}",
                    f"External reference: {external.reference_id or 'N/A'}",
                    (
                        "External date: "
                        f"{external.transaction_date.date().isoformat()}"
                    ),
                ]
            )

        summary.append(
            f"Candidate count: {len(evidence.candidates)}"
        )

        for candidate in evidence.candidates[:3]:
            summary.append(
                (
                    f"Candidate {candidate.external_record_id}: "
                    f"{candidate.amount} {candidate.currency}; "
                    f"amount difference "
                    f"{candidate.amount_difference}; "
                    f"date difference "
                    f"{candidate.date_difference_days} day(s); "
                    f"score {candidate.score}; "
                    f"reference match "
                    f"{candidate.reference_match}"
                )
            )

        summary.extend(
            [
                f"Merchant match: {evidence.merchant_match}",
                f"Currency match: {evidence.currency_match}",
                f"Reference match: {evidence.reference_match}",
            ]
        )

        if evidence.amount_difference is not None:
            summary.append(
                f"Amount difference: {evidence.amount_difference}"
            )

        if evidence.date_difference_days is not None:
            summary.append(
                f"Date difference: {evidence.date_difference_days} day(s)"
            )

        return summary

    @staticmethod
    def _build_llm_prompt(
        exception: ReconciliationException,
        evidence_summary: list[str],
    ) -> str:

        payload = {
            "exception_id": exception.exception_id,
            "exception_type": exception.exception_type.value,
            "severity": exception.severity.value,
            "financial_impact": str(exception.financial_impact),
            "evidence": evidence_summary,
        }

        structured_payload = json.dumps(
            payload,
            indent=2,
        )

        return (
            f"{INVESTIGATION_SYSTEM_PROMPT}\n\n"
            f"{build_investigation_prompt(structured_payload)}"
        )

    def _deterministic_investigation(
        self,
        exception: ReconciliationException,
        evidence_summary: list[str],
    ) -> InvestigationResult:

        evidence = exception.evidence

        if (
            exception.exception_type.value == "unmatched_internal"
            and evidence is not None
        ):
            candidates = evidence.candidates

            if not candidates:
                return InvestigationResult(
                    exception_id=exception.exception_id,
                    title="Unmatched internal transaction",
                    root_cause=(
                        "No plausible external settlement candidate "
                        "was found within the configured matching window."
                    ),
                    financial_impact=exception.financial_impact,
                    recommended_action=(
                        "Review settlement timing, settlement files, "
                        "and source reference data."
                    ),
                    confidence="high",
                    evidence_summary=evidence_summary,
                    ai_explanation=None,
                )

            best = candidates[0]

            return InvestigationResult(
                exception_id=exception.exception_id,
                title="Unmatched internal transaction",
                root_cause=(
                    "No exact settlement match was found. "
                    f"The strongest candidate is {best.external_record_id}, "
                    f"but it differs by {best.amount_difference} "
                    f"{best.currency} in amount and has a "
                    f"{best.date_difference_days}-day date difference. "
                    "The reference does not match."
                ),
                financial_impact=exception.financial_impact,
                recommended_action=(
                    f"Investigate {best.external_record_id} as a possible "
                    "related settlement. Verify whether the amount "
                    "difference represents a fee, adjustment, split "
                    "settlement, timing difference, or incorrect "
                    "settlement reference before approving any resolution."
                ),
                confidence="medium",
                evidence_summary=evidence_summary,
                ai_explanation=None,
            )

        return InvestigationResult(
            exception_id=exception.exception_id,
            title="Reconciliation exception",
            root_cause=exception.reason,
            financial_impact=exception.financial_impact,
            recommended_action=exception.recommended_action,
            confidence="low",
            evidence_summary=evidence_summary,
            ai_explanation=None,
        )