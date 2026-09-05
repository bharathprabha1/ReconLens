from __future__ import annotations

from pathlib import Path

from app.ingestion import CSVReader, RecordNormalizer
from app.ingestion.types import NormalizedRecord
from app.reconciliation import ReconciliationEngine
from app.reconciliation.config import ReconciliationConfig
from app.reconciliation.types import MatchResult, ReconciliationSummary


class ReconciliationRunResult:
    """
    Result returned by the reconciliation service.
    """

    def __init__(
        self,
        results: list[MatchResult],
        summary: ReconciliationSummary,
    ) -> None:
        self.results = results
        self.summary = summary


class ReconciliationService:
    """
    Application service that connects CSV ingestion
    with the deterministic reconciliation engine.
    """

    def __init__(
        self,
        reader: CSVReader | None = None,
        normalizer: RecordNormalizer | None = None,
        engine: ReconciliationEngine | None = None,
        config: ReconciliationConfig | None = None,
    ) -> None:
        self.reader = reader or CSVReader()
        self.normalizer = normalizer or RecordNormalizer()

        self.engine = engine or ReconciliationEngine(
            config=config,
        )

    def load_csv(
        self,
        file_path: str | Path,
    ) -> list[NormalizedRecord]:
        """
        Read and normalize records from a CSV file.

        The record_type is read directly from each raw CSV record
        and passed to the normalizer.
        """
        raw_records = self.reader.read(file_path)

        return [
            self.normalizer.normalize(
                record,
                record.record_type,
            )
            for record in raw_records
        ]

    def reconcile_csv(
        self,
        internal_file: str | Path,
        external_file: str | Path,
    ) -> ReconciliationRunResult:
        """
        Load two CSV files, normalize their records,
        reconcile them, and return the results.
        """
        internal_records = self.load_csv(internal_file)
        external_records = self.load_csv(external_file)

        results, summary = self.engine.reconcile(
            internal_records,
            external_records,
        )

        return ReconciliationRunResult(
            results=results,
            summary=summary,
        )