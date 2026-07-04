"""Tests for the strict validation engine."""

from __future__ import annotations

import pytest

from finguard_rag.exceptions import ComplianceHallucinationError
from finguard_rag.models import ValidationResult
from finguard_rag.validator import validate, validate_safe


# ===================================================================
# Compliant scenarios
# ===================================================================


class TestCompliantValidation:
    """Tests where generated text is fully compliant."""

    def test_exact_match(self) -> None:
        source = "Revenue was $43.3 billion in Q3 2024."
        generated = "Revenue of $43.3 billion was reported in Q3 2024."
        result = validate(source, generated)
        assert result.is_compliant is True
        assert result.hallucinated_numbers == []
        assert result.hallucinated_dates == []
        assert result.hallucinated_currencies == []

    def test_subset_of_source(self) -> None:
        source = "Revenue $43.3B, income $13.2B, CET1 15.3%, Q3 2024."
        generated = "Revenue was $43.3B in Q3 2024."
        result = validate(source, generated)
        assert result.is_compliant is True

    def test_comma_normalization(self) -> None:
        """1,234.56 in source should match 1234.56 in generated."""
        source = "Total was 1,234.56 units."
        generated = "Total was 1234.56 units."
        result = validate(source, generated)
        assert result.is_compliant is True

    def test_result_contains_source_hash(self) -> None:
        source = "Revenue $43.3B."
        generated = "Revenue $43.3B."
        result = validate(source, generated)
        assert result.source_hash != ""
        assert len(result.source_hash) == 64  # SHA-256 hex digest

    def test_result_has_timestamp(self) -> None:
        source = "Revenue $43.3B."
        generated = "Revenue $43.3B."
        result = validate(source, generated)
        assert result.timestamp is not None


# ===================================================================
# Hallucination detection
# ===================================================================


class TestHallucinationDetection:
    """Tests where generated text contains hallucinated entities."""

    def test_hallucinated_number_raises(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = "Revenue was $45.1 billion."

        with pytest.raises(ComplianceHallucinationError) as exc_info:
            validate(source, generated)

        assert any("45.1" in n for n in exc_info.value.hallucinated_numbers)

    def test_hallucinated_date_raises(self) -> None:
        source = "Report dated Q3 2024."
        generated = "Report dated Q4 2025."

        with pytest.raises(ComplianceHallucinationError) as exc_info:
            validate(source, generated)

        assert any("2025" in d for d in exc_info.value.hallucinated_dates)

    def test_swapped_currency_raises(self) -> None:
        source = "Amount was $100 USD."
        generated = "Amount was €100 EUR."

        with pytest.raises(ComplianceHallucinationError) as exc_info:
            validate(source, generated)

        assert "€" in exc_info.value.hallucinated_currencies or \
               "EUR" in exc_info.value.hallucinated_currencies

    def test_multiple_hallucinations(self) -> None:
        source = "Revenue $43.3B in Q3 2024."
        generated = "Revenue €50.0B in Q4 2025."

        with pytest.raises(ComplianceHallucinationError) as exc_info:
            validate(source, generated)

        err = exc_info.value
        assert len(err.hallucinated_numbers) > 0 or \
               len(err.hallucinated_dates) > 0 or \
               len(err.hallucinated_currencies) > 0

    def test_error_message_contains_details(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = "Revenue was $99.9 billion."

        with pytest.raises(ComplianceHallucinationError, match="Hallucinated"):
            validate(source, generated)


# ===================================================================
# Safe validation (no-raise mode)
# ===================================================================


class TestValidateSafe:
    """Tests for validate_safe() — returns result without raising."""

    def test_non_compliant_returns_result(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = "Revenue was $99.9 billion."

        result = validate_safe(source, generated)
        assert isinstance(result, ValidationResult)
        assert result.is_compliant is False
        assert any("99.9" in n for n in result.hallucinated_numbers)

    def test_compliant_returns_result(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = "Revenue was $43.3 billion."

        result = validate_safe(source, generated)
        assert result.is_compliant is True
        assert result.hallucinated_numbers == []

    def test_empty_texts(self) -> None:
        result = validate_safe("", "")
        assert result.is_compliant is True
