"""Shared pytest fixtures for FinGuard-RAG tests.

Provides realistic financial text pairs for testing the full
validation pipeline. All fixtures use data representative of
institutional earnings reports.
"""

from __future__ import annotations

import pytest


# ---------------------------------------------------------------------------
# Compliant pairs (generated text matches source)
# ---------------------------------------------------------------------------


@pytest.fixture()
def compliant_pair() -> dict[str, str]:
    """Source and generated text with perfectly matching entities."""
    return {
        "source": (
            "As of Q3 2024, JPMorgan Chase reported total revenue of "
            "$43.3 billion, with net income of $13.2 billion. The CET1 "
            "capital ratio stood at 15.3%. Total assets reached "
            "$4,007,698 million as of 2024-09-30."
        ),
        "generated": (
            "JPMorgan Chase achieved total revenue of $43.3 billion in "
            "Q3 2024, with net income of $13.2 billion and a CET1 "
            "capital ratio of 15.3%."
        ),
    }


# ---------------------------------------------------------------------------
# Hallucinated entities (generated text contains fabricated data)
# ---------------------------------------------------------------------------


@pytest.fixture()
def hallucinated_number_pair() -> dict[str, str]:
    """Generated text contains a number not in the source."""
    return {
        "source": "Revenue was $43.3 billion in Q3 2024.",
        "generated": "Revenue was $45.1 billion in Q3 2024.",
    }


@pytest.fixture()
def hallucinated_date_pair() -> dict[str, str]:
    """Generated text contains a date not in the source."""
    return {
        "source": "The filing was dated 2024-09-30.",
        "generated": "The filing was dated 2024-12-31.",
    }


@pytest.fixture()
def swapped_currency_pair() -> dict[str, str]:
    """Generated text uses a different currency than the source."""
    return {
        "source": "Total fee was $500 USD.",
        "generated": "Total fee was €500 EUR.",
    }


# ---------------------------------------------------------------------------
# Missing data (source lacks required fields)
# ---------------------------------------------------------------------------


@pytest.fixture()
def missing_data_pair() -> dict[str, str]:
    """Source is missing EPS data that should trigger a fallback."""
    return {
        "source": "Revenue was $43.3 billion in Q3 2024.",
        "generated": (
            "Revenue was $43.3 billion in Q3 2024. "
            "Data not available in source document."
        ),
    }
