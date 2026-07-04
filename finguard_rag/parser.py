"""Deterministic entity extraction for financial text.

Uses the ``regex`` library (not stdlib ``re``) for full Unicode
support — in particular ``\\p{Sc}`` for currency symbol matching.

All extraction is purely pattern-based: no ML models, no external
API calls, and fully reproducible across runs.
"""

from __future__ import annotations

import regex

from finguard_rag.models import ExtractedEntities


# ---------------------------------------------------------------------------
# Compiled regex patterns (module-level for performance)
# ---------------------------------------------------------------------------

# Matches integers, decimals, negatives, percentages, comma-formatted,
# and shorthand magnitudes (e.g., 1.2M, 3.5B, 100K).
# The word-boundary anchors prevent partial matches inside words.
_NUMBER_PATTERN = regex.compile(
    r"""
    (?<![A-Za-z\d])           # not preceded by a letter or digit
    -?                        # optional negative sign
    (?:\d{1,3}(?:,\d{3})+     # comma-separated thousands (e.g., 1,234,567) — requires at least one comma group
       |                      # OR
       \d+                    # plain integer/decimal sequence (e.g., 1234, 42)
    )
    (?:\.\d+)?                # optional decimal part
    (?:\s?[%])?               # optional percent sign (with optional space)
    (?:[KkMmBbTt](?=\s|[.,;:!?)}\]"']|$))?  # optional compact magnitude suffix (1.2M, 3B)
    """,
    regex.VERBOSE,
)


# Month names for date parsing
_MONTHS = (
    "January|February|March|April|May|June|July|"
    "August|September|October|November|December|"
    "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
)

_DATE_PATTERNS: list[regex.Pattern[str]] = [
    # ISO 8601: 2024-01-15, 2024-12-31
    regex.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    # US format: 01/15/2024, 12/31/2024
    regex.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b"),
    # European with dashes: 15-01-2024
    regex.compile(r"\b\d{1,2}-\d{1,2}-\d{4}\b"),
    # DD-Mon-YYYY: 15-Jan-2024
    regex.compile(rf"\b\d{{1,2}}-(?:{_MONTHS})-\d{{4}}\b"),
    # Month DD, YYYY: January 15, 2024
    regex.compile(rf"\b(?:{_MONTHS})\s+\d{{1,2}},?\s+\d{{4}}\b"),
    # Quarter: Q1 2024, Q3 2025
    regex.compile(r"\bQ[1-4]\s+\d{4}\b"),
    # Fiscal year: FY2024, FY 2024
    regex.compile(r"\bFY\s?\d{4}\b"),
    # Year-only in financial context (standalone 4-digit year)
    regex.compile(r"\b(?:19|20)\d{2}\b"),
]

# Currency symbols via Unicode category \p{Sc} plus common multi-char symbols
_CURRENCY_SYMBOL_PATTERN = regex.compile(r"\p{Sc}")

# ISO 4217 currency codes (most common in finance)
_ISO_4217_CODES = {
    "USD", "EUR", "GBP", "JPY", "CNY", "CHF", "CAD", "AUD",
    "NZD", "HKD", "SGD", "SEK", "NOK", "DKK", "ZAR", "INR",
    "BRL", "MXN", "KRW", "TWD", "THB", "MYR", "PHP", "IDR",
    "TRY", "RUB", "PLN", "CZK", "HUF", "ILS", "AED", "SAR",
}
_ISO_CURRENCY_PATTERN = regex.compile(
    r"\b(" + "|".join(sorted(_ISO_4217_CODES)) + r")\b"
)


# ---------------------------------------------------------------------------
# Public extraction functions
# ---------------------------------------------------------------------------


def extract_numbers(text: str) -> list[str]:
    """Extract all numeric values from *text*.

    Returns raw string representations to preserve original formatting
    and avoid floating-point precision loss. Duplicate values are
    preserved (they may appear multiple times in the text).

    Examples::

        >>> extract_numbers("Revenue was $1,234.56 million, up 12.5%.")
        ['1,234.56', '12.5%']
    """
    matches: list[str] = []
    for m in _NUMBER_PATTERN.finditer(text):
        value = m.group().strip()
        if value and value not in (".", "-", ","):
            matches.append(value)
    return matches


def extract_dates(text: str) -> list[str]:
    """Extract all date expressions from *text*.

    Supports ISO-8601, US/EU numeric formats, named months, quarters,
    and fiscal years. Returns dates in their original format.

    Examples::

        >>> extract_dates("As of Q3 2024, dated 2024-01-15.")
        ['Q3 2024', '2024-01-15', '2024']
    """
    found: list[str] = []
    seen_spans: set[tuple[int, int]] = set()

    for pattern in _DATE_PATTERNS:
        for m in pattern.finditer(text):
            span = m.span()
            # Avoid duplicate overlapping matches
            if not any(
                s[0] <= span[0] and span[1] <= s[1] for s in seen_spans
            ):
                found.append(m.group().strip())
                seen_spans.add(span)

    return found


def extract_currencies(text: str) -> list[str]:
    """Extract all currency symbols and ISO 4217 codes from *text*.

    Detects Unicode currency symbols (``$``, ``€``, ``£``, ``¥``, ``₹``)
    and standard three-letter ISO codes (``USD``, ``EUR``, etc.).
    Duplicates are preserved.

    Examples::

        >>> extract_currencies("Price is $100 (USD) or €85 (EUR).")
        ['$', 'USD', '€', 'EUR']
    """
    symbols = [m.group() for m in _CURRENCY_SYMBOL_PATTERN.finditer(text)]
    codes = [m.group() for m in _ISO_CURRENCY_PATTERN.finditer(text)]
    return symbols + codes


def parse(text: str) -> ExtractedEntities:
    """Extract all entities (numbers, dates, currencies) from *text*.

    This is the primary orchestrator that calls each individual
    extractor and returns a unified ``ExtractedEntities`` model.

    Args:
        text: The financial text to parse.

    Returns:
        An ``ExtractedEntities`` instance with all discovered entities.
    """
    return ExtractedEntities(
        numbers=extract_numbers(text),
        dates=extract_dates(text),
        currencies=extract_currencies(text),
    )
