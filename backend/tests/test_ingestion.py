from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest

from app.ingestion.csv_reader import CSVReader
from app.ingestion.exceptions import (
    CSVReadError,
    CSVValidationError,
    NormalizationError,
)
from app.ingestion.normalizer import RecordNormalizer
from app.ingestion.types import NormalizedRecord, RawRecord


# ---------------------------------------------------------------------------
# CSV READER TESTS
# ---------------------------------------------------------------------------


def create_csv(tmp_path, content: str):
    """Create a temporary CSV file for testing."""
    file_path = tmp_path / "records.csv"
    file_path.write_text(content, encoding="utf-8")
    return file_path


def test_csv_reader_reads_valid_file(tmp_path):
    csv_file = create_csv(
        tmp_path,
        """external_id,merchant_id,amount,currency,transaction_date,reference_id,description
PAY-001,1,100.00,INR,2026-08-25,REF-001,Payment received
PAY-002,1,250.50,INR,2026-08-26,REF-002,Second payment
""",
    )

    reader = CSVReader()
    records = reader.read(csv_file)

    assert len(records) == 2

    assert records[0].source == str(csv_file)
    assert records[0].row_number == 2
    assert records[0].data["external_id"] == "PAY-001"
    assert records[0].data["amount"] == "100.00"
    assert records[1].data["external_id"] == "PAY-002"


def test_csv_reader_handles_empty_csv(tmp_path):
    csv_file = create_csv(
        tmp_path,
        "external_id,merchant_id,amount,currency,transaction_date\n",
    )

    reader = CSVReader()
    records = reader.read(csv_file)

    assert records == []


def test_csv_reader_missing_file_raises_error(tmp_path):
    missing_file = tmp_path / "missing.csv"

    reader = CSVReader()

    with pytest.raises(CSVReadError):
        reader.read(missing_file)


def test_csv_reader_missing_required_columns(tmp_path):
    csv_file = create_csv(
        tmp_path,
        """external_id,merchant_id,amount
PAY-001,1,100.00
""",
    )

    reader = CSVReader()

    with pytest.raises(CSVValidationError, match="currency"):
        reader.read(csv_file)


def test_csv_reader_accepts_utf8_bom(tmp_path):
    file_path = tmp_path / "records.csv"

    file_path.write_text(
        "\ufeffexternal_id,merchant_id,amount,currency,transaction_date\n"
        "PAY-001,1,100.00,INR,2026-08-25\n",
        encoding="utf-8",
    )

    reader = CSVReader()
    records = reader.read(file_path)

    assert len(records) == 1
    assert records[0].data["external_id"] == "PAY-001"


# ---------------------------------------------------------------------------
# NORMALIZER TESTS
# ---------------------------------------------------------------------------


def make_raw_record(
    data: dict[str, str],
    row_number: int = 2,
) -> RawRecord:
    return RawRecord(
        source="test.csv",
        row_number=row_number,
        data=data,
    )


def valid_raw_record() -> RawRecord:
    return make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100.00",
            "currency": "inr",
            "transaction_date": "2026-08-25",
            "reference_id": "REF-001",
            "description": "Payment received",
        }
    )


def test_normalizer_creates_normalized_record():
    normalizer = RecordNormalizer()

    result = normalizer.normalize(
        valid_raw_record(),
        record_type="payment",
    )

    assert isinstance(result, NormalizedRecord)

    assert result.record_type == "payment"
    assert result.external_id == "PAY-001"
    assert result.merchant_id == 1
    assert result.amount == Decimal("100.00")
    assert result.currency == "INR"
    assert result.transaction_date == datetime(2026, 8, 25)
    assert result.reference_id == "REF-001"
    assert result.description == "Payment received"


def test_normalizer_converts_amount_to_decimal():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "1,250.75",
            "currency": "INR",
            "transaction_date": "2026-08-25",
        }
    )

    result = RecordNormalizer().normalize(
        record,
        record_type="payment",
    )

    assert result.amount == Decimal("1250.75")


def test_normalizer_converts_currency_to_uppercase():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100",
            "currency": "usd",
            "transaction_date": "2026-08-25",
        }
    )

    result = RecordNormalizer().normalize(
        record,
        record_type="payment",
    )

    assert result.currency == "USD"


def test_normalizer_parses_datetime():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100",
            "currency": "INR",
            "transaction_date": "2026-08-25 14:30:00",
        }
    )

    result = RecordNormalizer().normalize(
        record,
        record_type="payment",
    )

    assert result.transaction_date == datetime(
        2026,
        8,
        25,
        14,
        30,
        0,
    )


def test_normalizer_supports_iso_datetime():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100",
            "currency": "INR",
            "transaction_date": "2026-08-25T14:30:00",
        }
    )

    result = RecordNormalizer().normalize(
        record,
        record_type="payment",
    )

    assert result.transaction_date == datetime(
        2026,
        8,
        25,
        14,
        30,
        0,
    )


def test_normalizer_handles_optional_fields():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100",
            "currency": "INR",
            "transaction_date": "2026-08-25",
        }
    )

    result = RecordNormalizer().normalize(
        record,
        record_type="payment",
    )

    assert result.reference_id is None
    assert result.description is None


def test_normalizer_missing_external_id_raises_error():
    record = make_raw_record(
        {
            "external_id": "",
            "merchant_id": "1",
            "amount": "100",
            "currency": "INR",
            "transaction_date": "2026-08-25",
        }
    )

    with pytest.raises(
        NormalizationError,
        match="external_id",
    ):
        RecordNormalizer().normalize(
            record,
            record_type="payment",
        )


def test_normalizer_invalid_merchant_id_raises_error():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "abc",
            "amount": "100",
            "currency": "INR",
            "transaction_date": "2026-08-25",
        }
    )

    with pytest.raises(NormalizationError):
        RecordNormalizer().normalize(
            record,
            record_type="payment",
        )


def test_normalizer_invalid_amount_raises_error():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "not-a-number",
            "currency": "INR",
            "transaction_date": "2026-08-25",
        }
    )

    with pytest.raises(
        NormalizationError,
        match="amount",
    ):
        RecordNormalizer().normalize(
            record,
            record_type="payment",
        )


def test_normalizer_invalid_date_raises_error():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100",
            "currency": "INR",
            "transaction_date": "25/08/2026",
        }
    )

    with pytest.raises(
        NormalizationError,
        match="transaction date",
    ):
        RecordNormalizer().normalize(
            record,
            record_type="payment",
        )


def test_normalizer_missing_currency_raises_error():
    record = make_raw_record(
        {
            "external_id": "PAY-001",
            "merchant_id": "1",
            "amount": "100",
            "currency": "",
            "transaction_date": "2026-08-25",
        }
    )

    with pytest.raises(
        NormalizationError,
        match="currency",
    ):
        RecordNormalizer().normalize(
            record,
            record_type="payment",
        )


def test_normalizer_preserves_record_type():
    record = valid_raw_record()

    result = RecordNormalizer().normalize(
        record,
        record_type="settlement",
    )

    assert result.record_type == "settlement"