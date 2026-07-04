"""Tests for the deterministic entity parser."""

from __future__ import annotations

import pytest

from finguard_rag.parser import (
    extract_currencies,
    extract_dates,
    extract_numbers,
    parse,
)


# ===================================================================
# Number extraction
# ===================================================================


class TestExtractNumbers:
    """Tests for extract_numbers()."""

    def test_integer(self) -> None:
        assert "500" in extract_numbers("The fund holds 500 shares.")

    def test_decimal(self) -> None:
        result = extract_numbers("EPS was 3.42 per share.")
        assert "3.42" in result

    def test_negative_number(self) -> None:
        result = extract_numbers("Net change was -2.5 points.")
        assert "-2.5" in result

    def test_comma_formatted(self) -> None:
        result = extract_numbers("Revenue reached $1,234,567.")
        assert "1,234,567" in result

    def test_decimal_with_commas(self) -> None:
        result = extract_numbers("Total: 1,234.56 million.")
        assert "1,234.56" in result

    def test_percentage(self) -> None:
        result = extract_numbers("CET1 ratio was 15.3%.")
        assert "15.3%" in result

    def test_multiple_numbers(self) -> None:
        text = "Revenue $43.3B, income $13.2B, ratio 15.3%."
        result = extract_numbers(text)
        assert len(result) >= 3

    def test_empty_string(self) -> None:
        assert extract_numbers("") == []

    def test_no_numbers(self) -> None:
        assert extract_numbers("No numeric data here.") == []

    def test_magnitude_suffix(self) -> None:
        result = extract_numbers("AUM of $1.2T under management.")
        assert any("1.2" in n for n in result)


# ===================================================================
# Date extraction
# ===================================================================


class TestExtractDates:
    """Tests for extract_dates()."""

    def test_iso_format(self) -> None:
        result = extract_dates("Filed on 2024-01-15.")
        assert "2024-01-15" in result

    def test_us_format(self) -> None:
        result = extract_dates("Date: 01/15/2024.")
        assert "01/15/2024" in result

    def test_named_month(self) -> None:
        result = extract_dates("Published January 15, 2024.")
        assert any("January" in d for d in result)

    def test_quarter(self) -> None:
        result = extract_dates("As of Q3 2024, results improved.")
        assert "Q3 2024" in result

    def test_fiscal_year(self) -> None:
        result = extract_dates("FY2024 outlook is positive.")
        assert any("FY" in d for d in result)

    def test_abbreviated_month(self) -> None:
        result = extract_dates("Report dated 15-Jan-2024.")
        assert "15-Jan-2024" in result

    def test_empty_string(self) -> None:
        assert extract_dates("") == []

    def test_no_dates(self) -> None:
        # "hello world" contains no date patterns
        assert extract_dates("hello world") == []


# ===================================================================
# Currency extraction
# ===================================================================


class TestExtractCurrencies:
    """Tests for extract_currencies()."""

    def test_dollar_sign(self) -> None:
        result = extract_currencies("Price is $100.")
        assert "$" in result

    def test_euro_sign(self) -> None:
        result = extract_currencies("Cost: €85.")
        assert "€" in result

    def test_pound_sign(self) -> None:
        result = extract_currencies("Fee: £50.")
        assert "£" in result

    def test_yen_sign(self) -> None:
        result = extract_currencies("Amount: ¥1000.")
        assert "¥" in result

    def test_rupee_sign(self) -> None:
        result = extract_currencies("Total: ₹500.")
        assert "₹" in result

    def test_iso_usd(self) -> None:
        result = extract_currencies("Denominated in USD.")
        assert "USD" in result

    def test_iso_eur(self) -> None:
        result = extract_currencies("Paid in EUR.")
        assert "EUR" in result

    def test_multiple_currencies(self) -> None:
        result = extract_currencies("$100 USD or €85 EUR.")
        assert "$" in result
        assert "USD" in result
        assert "€" in result
        assert "EUR" in result

    def test_empty_string(self) -> None:
        assert extract_currencies("") == []


# ===================================================================
# Unified parse()
# ===================================================================


class TestParse:
    """Tests for the unified parse() orchestrator."""

    def test_mixed_content(self) -> None:
        text = (
            "As of Q3 2024, JPMorgan reported revenue of $43.3 billion (USD), "
            "net income of $13.2 billion, and CET1 ratio of 15.3%."
        )
        entities = parse(text)

        # Numbers
        assert any("43.3" in n for n in entities.numbers)
        assert any("13.2" in n for n in entities.numbers)
        assert any("15.3%" in n for n in entities.numbers)

        # Dates
        assert any("Q3 2024" in d for d in entities.dates)

        # Currencies
        assert "$" in entities.currencies
        assert "USD" in entities.currencies

    def test_empty_text_returns_empty_entities(self) -> None:
        entities = parse("")
        assert entities.numbers == []
        assert entities.dates == []
        assert entities.currencies == []

    def test_entities_are_frozen(self) -> None:
        entities = parse("$100")
        with pytest.raises(Exception):
            entities.numbers = ["changed"]  # type: ignore[misc]
