from decimal import Decimal
from datetime import datetime

import pytest

from app.ai import AIInvestigator
from app.exceptions import (
    ExceptionEvidence,
    ExceptionSeverity,
    ExceptionType,
    ReconciliationException,
    RecordEvidence,
)


def create_test_exception() -> ReconciliationException:
    internal = RecordEvidence(
        record_id="PAY-003",
        record_type="payment",
        merchant_id=1,
        amount=Decimal("750.00"),
        currency="INR",
        transaction_date=datetime(2026, 9, 1),
        reference_id="REF-003",
    )

    evidence = ExceptionEvidence(
        internal=internal,
        external=None,
        amount_difference=None,
        date_difference_days=None,
        reference_match=False,
        merchant_match=False,
        currency_match=False,
        candidates=(),
    )

    return ReconciliationException(
        exception_id="RX-00003",
        exception_type=ExceptionType.UNMATCHED_INTERNAL,
        severity=ExceptionSeverity.MEDIUM,
        internal_record_id="PAY-003",
        external_record_id=None,
        financial_impact=Decimal("750.00"),
        reason=(
            "The internal transaction could not be matched "
            "to an external settlement record."
        ),
        recommended_action=(
            "Investigate settlement timing, reference data, "
            "and external settlement records."
        ),
        evidence=evidence,
    )


def test_ai_investigator_deterministic_mode():
    """
    Core backend test.

    Does not require llama_cpp, GPU, or the local Mistral model.
    """
    exception = create_test_exception()

    investigator = AIInvestigator(use_llm=False)

    result = investigator.investigate(exception)

    assert result.exception_id == "RX-00003"
    assert result.title == "Unmatched internal transaction"
    assert result.financial_impact == Decimal("750.00")
    assert result.confidence == "high"
    assert "No plausible external settlement candidate" in result.root_cause


@pytest.mark.llm
def test_ai_investigator_with_local_mistral():
    """
    GPU/LLM integration test.

    Run this test from .llm-venv, not the normal .venv.
    """
    from app.ai import LocalMistralClient

    exception = create_test_exception()

    llm = LocalMistralClient()
    investigator = AIInvestigator(
        llm_client=llm,
        use_llm=True,
    )

    result = investigator.investigate(exception)

    assert result.exception_id == "RX-00003"
    assert result.financial_impact == Decimal("750.00")
    assert result.ai_explanation is not None
    assert len(result.ai_explanation.strip()) > 0