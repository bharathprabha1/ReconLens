from __future__ import annotations

import csv
from pathlib import Path

from app.ingestion.exceptions import CSVReadError, CSVValidationError
from app.ingestion.types import RawRecord


class CSVReader:
    """
    Reads financial records from CSV files.

    The reader is deliberately responsible only for CSV parsing.
    Business normalization happens separately.
    """

    def __init__(self, required_columns: set[str] | None = None) -> None:
        self.required_columns = required_columns or {
            "external_id",
            "merchant_id",
            "amount",
            "currency",
            "transaction_date",
        }

    def read(self, file_path: str | Path) -> list[RawRecord]:
        path = Path(file_path)

        if not path.exists():
            raise CSVReadError(f"CSV file does not exist: {path}")

        if not path.is_file():
            raise CSVReadError(f"CSV path is not a file: {path}")

        try:
            with path.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            ) as file:
                reader = csv.DictReader(file)

                if reader.fieldnames is None:
                    raise CSVValidationError(
                        "CSV file does not contain a header row."
                    )

                columns = {
                    column.strip()
                    for column in reader.fieldnames
                    if column is not None
                }

                missing = self.required_columns - columns

                if missing:
                    raise CSVValidationError(
                        "Missing required CSV columns: "
                        + ", ".join(sorted(missing))
                    )

                records: list[RawRecord] = []

                for row_number, row in enumerate(reader, start=2):
                    data = {
                        str(key).strip(): (value or "").strip()
                        for key, value in row.items()
                        if key is not None
                    }

                    records.append(
                        RawRecord(
                            source=str(path),
                            row_number=row_number,
                            data=data,
                        )
                    )

                return records

        except CSVValidationError:
            raise
        except OSError as exc:
            raise CSVReadError(
                f"Unable to read CSV file: {path}"
            ) from exc
        except csv.Error as exc:
            raise CSVReadError(
                f"Invalid CSV format: {path}"
            ) from exc