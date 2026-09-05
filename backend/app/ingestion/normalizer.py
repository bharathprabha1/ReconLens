from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.ingestion.exceptions import NormalizationError
from app.ingestion.types import NormalizedRecord, RawRecord


class RecordNormalizer:
    """
    Converts raw CSV values into strongly typed financial records.
    """

    DATE_FORMATS = (
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S%z",
    )

    def normalize(
        self,
        record: RawRecord,
        record_type: str,
    ) -> NormalizedRecord:
        data = record.data

        try:
            external_id = self._required(
                data,
                "external_id",
                record,
            )

            merchant_id = int(
                self._required(
                    data,
                    "merchant_id",
                    record,
                )
            )

            amount = self._parse_amount(
                self._required(data, "amount", record),
                record,
            )

            currency = self._required(
                data,
                "currency",
                record,
            ).upper()

            transaction_date = self._parse_date(
                self._required(
                    data,
                    "transaction_date",
                    record,
                ),
                record,
            )

            reference_id = self._optional(
                data,
                "reference_id",
            )

            description = self._optional(
                data,
                "description",
            )

            return NormalizedRecord(
                record_type=record_type,
                external_id=external_id,
                merchant_id=merchant_id,
                amount=amount,
                currency=currency,
                transaction_date=transaction_date,
                reference_id=reference_id,
                description=description,
            )

        except NormalizationError:
            raise
        except (ValueError, TypeError) as exc:
            raise NormalizationError(
                f"Invalid data at {record.source}, "
                f"row {record.row_number}: {exc}"
            ) from exc

    @staticmethod
    def _required(
        data: dict[str, str],
        field: str,
        record: RawRecord,
    ) -> str:
        value = data.get(field, "").strip()

        if not value:
            raise NormalizationError(
                f"Missing required field '{field}' at "
                f"{record.source}, row {record.row_number}"
            )

        return value

    @staticmethod
    def _optional(
        data: dict[str, str],
        field: str,
    ) -> str | None:
        value = data.get(field, "").strip()
        return value or None

    @staticmethod
    def _parse_amount(
        value: str,
        record: RawRecord,
    ) -> Decimal:
        cleaned = value.replace(",", "").strip()

        try:
            amount = Decimal(cleaned)
        except InvalidOperation as exc:
            raise NormalizationError(
                f"Invalid amount '{value}' at "
                f"{record.source}, row {record.row_number}"
            ) from exc

        if not amount.is_finite():
            raise NormalizationError(
                f"Amount must be finite at "
                f"{record.source}, row {record.row_number}"
            )

        return amount

    @classmethod
    def _parse_date(
        cls,
        value: str,
        record: RawRecord,
    ) -> datetime:
        for date_format in cls.DATE_FORMATS:
            try:
                return datetime.strptime(value, date_format)
            except ValueError:
                continue

        raise NormalizationError(
            f"Invalid transaction date '{value}' at "
            f"{record.source}, row {record.row_number}. "
            f"Supported formats: {', '.join(cls.DATE_FORMATS)}"
        )   