from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.ai import AIInvestigator, InvestigationResult
from app.exceptions import ExceptionClassifier, ReconciliationException
from app.reconciliation import ReconciliationEngine
from app.reconciliation.types import (
    CanonicalRecord,
    MatchResult,
    ReconciliationSummary,
)
from app.services.candidate_service import CandidateDiscoveryService


@dataclass(frozen=True, slots=True)
class ReconciliationRunResult:
    results: list[MatchResult]
    summary: ReconciliationSummary
    exceptions: list[ReconciliationException]
    investigations: list[InvestigationResult]


class ReconciliationService:
    """
    Complete ReconLens reconciliation pipeline.

    Flow:
        CSV files
          ↓
        Canonical records
          ↓
        Deterministic reconciliation
          ↓
        Exception classification
          ↓
        Candidate discovery
          ↓
        AI investigation
    """

    def __init__(
        self,
        engine: ReconciliationEngine | None = None,
        classifier: ExceptionClassifier | None = None,
        candidate_service: CandidateDiscoveryService | None = None,
        ai_investigator: AIInvestigator | None = None,
    ) -> None:
        self.engine = engine or ReconciliationEngine()
        self.classifier = classifier or ExceptionClassifier()

        self.candidate_service = (
            candidate_service or CandidateDiscoveryService()
        )

        # Keep the normal backend independent from llama_cpp.
        # Local Mistral will be connected separately through
        # the dedicated LLM environment.
        self.ai_investigator = ai_investigator or AIInvestigator(
            use_llm=False
        )

    def reconcile(
        self,
        internal_records: list[CanonicalRecord],
        external_records: list[CanonicalRecord],
    ) -> ReconciliationRunResult:
        """
        Run deterministic reconciliation, classify exceptions,
        discover candidates, and generate investigations.
        """

        # --------------------------------------------------------------
        # 1. Deterministic reconciliation
        # --------------------------------------------------------------

        results, summary = self.engine.reconcile(
            internal_records,
            external_records,
        )

        # --------------------------------------------------------------
        # 2. Classify unmatched records
        # --------------------------------------------------------------

        exceptions: list[ReconciliationException] = []

        for index, result in enumerate(results, start=1):

            if result.matched:
                continue

            internal_record = next(
                (
                    record
                    for record in internal_records
                    if record.external_id == result.internal_record_id
                ),
                None,
            )

            # Candidate discovery is performed for unmatched
            # internal records.
            candidates = []

            if internal_record is not None:
                candidates = self.candidate_service.find_candidates(
                    internal_record,
                    external_records,
                )

            exception = self.classifier.classify(
                result=result,
                sequence_number=index,
                internal_record=internal_record,
                external_record=None,
                candidates=candidates,
            )

            if exception is not None:
                exceptions.append(exception)

        # --------------------------------------------------------------
        # 3. AI investigation
        # --------------------------------------------------------------

        investigations: list[InvestigationResult] = []

        for exception in exceptions:
            investigation = self.ai_investigator.investigate(
                exception
            )

            investigations.append(investigation)

        # --------------------------------------------------------------
        # 4. Return complete reconciliation result
        # --------------------------------------------------------------

        return ReconciliationRunResult(
            results=results,
            summary=summary,
            exceptions=exceptions,
            investigations=investigations,
        )

    def reconcile_csv(
        self,
        internal_path: Path,
        external_path: Path,
    ) -> ReconciliationRunResult:
        """
        Load internal and external CSV files and run
        the complete reconciliation pipeline.
        """

        internal_records = self._load_csv(
            internal_path,
            record_type="payment",
        )

        external_records = self._load_csv(
            external_path,
            record_type="settlement",
        )

        return self.reconcile(
            internal_records,
            external_records,
        )

    @staticmethod
    def _load_csv(
        path: Path,
        record_type: str,
    ) -> list[CanonicalRecord]:
        """
        Convert CSV rows into ReconLens canonical records.
        """

        records: list[CanonicalRecord] = []

        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:

            reader = csv.DictReader(file)

            # ----------------------------------------------------------
            # Validate CSV headers
            # ----------------------------------------------------------

            required_columns = {
                "external_id",
                "merchant_id",
                "amount",
                "currency",
                "transaction_date",
            }

            if reader.fieldnames is None:
                raise ValueError(
                    f"CSV file has no header: {path.name}"
                )

            missing = required_columns - set(reader.fieldnames)

            if missing:
                raise ValueError(
                    f"Missing required columns in {path.name}: "
                    f"{', '.join(sorted(missing))}"
                )

            # ----------------------------------------------------------
            # Convert rows
            # ----------------------------------------------------------

            for row_number, row in enumerate(reader, start=2):

                try:
                    external_id = str(
                        row["external_id"]
                    ).strip()

                    if not external_id:
                        raise ValueError(
                            "external_id cannot be empty"
                        )

                    merchant_id = int(
                        str(row["merchant_id"]).strip()
                    )

                    amount = Decimal(
                        str(row["amount"]).strip()
                    )

                    currency = str(
                        row["currency"]
                    ).strip().upper()

                    if not currency:
                        raise ValueError(
                            "currency cannot be empty"
                        )

                    transaction_date = datetime.fromisoformat(
                        str(
                            row["transaction_date"]
                        ).strip()
                    )

                    reference_id = (
                        str(
                            row["reference_id"]
                        ).strip()
                        if row.get("reference_id")
                        else None
                    )

                    description = (
                        str(
                            row["description"]
                        ).strip()
                        if row.get("description")
                        else None
                    )

                    records.append(
                        CanonicalRecord(
                            record_type=record_type,
                            external_id=external_id,
                            merchant_id=merchant_id,
                            amount=amount,
                            currency=currency,
                            transaction_date=transaction_date,
                            reference_id=reference_id,
                            description=description,
                        )
                    )

                except (ValueError, TypeError, KeyError) as exc:
                    raise ValueError(
                        f"Invalid data in {path.name}, "
                        f"row {row_number}: {exc}"
                    ) from exc

        return records