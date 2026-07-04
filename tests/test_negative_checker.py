"""Tests for the negative constraint checker."""

from __future__ import annotations

import pytest

from finguard_rag.exceptions import MissingFallbackError
from finguard_rag.models import DEFAULT_FALLBACK_PHRASE
from finguard_rag.negative_checker import check_negative_constraint


class TestNegativeConstraintCompliant:
    """Tests where the LLM correctly handles missing data."""

    def test_fallback_used_when_field_missing(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = (
            "Revenue was $43.3 billion. "
            "Data not available in source document."
        )
        result = check_negative_constraint(
            source, generated, required_fields=["EPS"]
        )
        assert result.is_compliant is True
        assert result.fallback_used is True
        assert "EPS" in result.missing_fields

    def test_all_fields_present_no_fallback_needed(self) -> None:
        source = "Revenue was $43.3B. EPS was $3.42."
        generated = "Revenue $43.3B, EPS $3.42."
        result = check_negative_constraint(
            source, generated, required_fields=["Revenue", "EPS"]
        )
        assert result.is_compliant is True
        assert result.fallback_used is False
        assert result.missing_fields == []

    def test_custom_fallback_phrase(self) -> None:
        source = "Revenue was $43.3 billion."
        custom_fallback = "Information not provided"
        generated = f"Revenue was $43.3 billion. {custom_fallback}."

        result = check_negative_constraint(
            source,
            generated,
            required_fields=["EPS"],
            fallback_phrase=custom_fallback,
        )
        assert result.is_compliant is True
        assert result.expected_fallback == custom_fallback

    def test_case_insensitive_field_matching(self) -> None:
        source = "The revenue was strong."
        generated = "Data not available in source document."
        result = check_negative_constraint(
            source, generated, required_fields=["EPS"]
        )
        assert result.is_compliant is True


class TestNegativeConstraintNonCompliant:
    """Tests where the LLM incorrectly fabricates missing data."""

    def test_missing_fallback_raises(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = "Revenue was $43.3 billion. EPS was $5.20."

        with pytest.raises(MissingFallbackError) as exc_info:
            check_negative_constraint(
                source, generated, required_fields=["EPS"]
            )

        assert "EPS" in exc_info.value.missing_fields
        assert exc_info.value.expected_fallback == DEFAULT_FALLBACK_PHRASE

    def test_multiple_missing_fields(self) -> None:
        source = "Revenue was $43.3 billion."
        generated = "Revenue was $43.3 billion. EPS: $5.20, P/E: 12.5."

        with pytest.raises(MissingFallbackError) as exc_info:
            check_negative_constraint(
                source, generated, required_fields=["EPS", "P/E Ratio"]
            )

        assert len(exc_info.value.missing_fields) >= 1
