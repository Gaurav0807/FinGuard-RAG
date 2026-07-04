"""Strict validation engine for financial text compliance.

Compares entities extracted from the source text against those in the
LLM-generated text. Uses set-difference semantics: any entity in the
generated text that does **not** appear in the source text is treated
as a hallucination.

Numbers are normalized (commas stripped) before comparison to handle
formatting differences like ``1,234.56`` vs ``1234.56``. Original
representations are preserved in the error details and audit trail.
"""

from __future__ import annotations

from finguard_rag.audit import hash_text
from finguard_rag.exceptions import ComplianceHallucinationError
from finguard_rag.models import ValidationResult
from finguard_rag.parser import parse


# ---------------------------------------------------------------------------
# Normalization helpers
# ---------------------------------------------------------------------------


def _normalize_number(value: str) -> str:
    """Normalize a number string for comparison.

    Strips commas so that ``1,234.56`` and ``1234.56`` compare equal.
    Preserves everything else (signs, percent signs, magnitude suffixes).
    """
    return value.replace(",", "")


def _normalize_set(values: list[str], normalizer: callable = str) -> set[str]:  # type: ignore[type-arg]
    """Convert a list of string values into a normalized set."""
    return {normalizer(v) for v in values}


# ---------------------------------------------------------------------------
# Hallucination detection (set difference)
# ---------------------------------------------------------------------------


def _find_hallucinated(
    source_values: list[str],
    generated_values: list[str],
    normalizer: callable = str,  # type: ignore[type-arg]
) -> list[str]:
    """Return generated values not present in the source.

    Comparison uses the *normalizer* function so that formatting
    differences (e.g., commas in numbers) do not cause false positives.
    The returned list contains the **original** (un-normalized) strings
    from the generated text for accurate audit reporting.
    """
    source_normalized = _normalize_set(source_values, normalizer)
    hallucinated: list[str] = []
    for val in generated_values:
        if normalizer(val) not in source_normalized:
            hallucinated.append(val)
    return hallucinated


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def validate(source_text: str, generated_text: str) -> ValidationResult:
    """Strictly validate *generated_text* against *source_text*.

    Parses both texts, computes the set difference for numbers, dates,
    and currencies, and **raises** ``ComplianceHallucinationError`` if
    any hallucinated entities are found.

    Args:
        source_text: The authoritative financial source text.
        generated_text: The LLM-generated response to validate.

    Returns:
        A ``ValidationResult`` with ``is_compliant=True`` if the
        generated text is fully compliant.

    Raises:
        ComplianceHallucinationError: If hallucinated entities are detected.
    """
    result = validate_safe(source_text, generated_text)

    if not result.is_compliant:
        parts: list[str] = []
        if result.hallucinated_numbers:
            parts.append(f"numbers={result.hallucinated_numbers}")
        if result.hallucinated_dates:
            parts.append(f"dates={result.hallucinated_dates}")
        if result.hallucinated_currencies:
            parts.append(f"currencies={result.hallucinated_currencies}")

        raise ComplianceHallucinationError(
            f"Hallucinated entities detected: {', '.join(parts)}",
            hallucinated_numbers=result.hallucinated_numbers,
            hallucinated_dates=result.hallucinated_dates,
            hallucinated_currencies=result.hallucinated_currencies,
        )

    return result


def validate_safe(source_text: str, generated_text: str) -> ValidationResult:
    """Validate without raising — returns the result for batch pipelines.

    Same logic as ``validate()`` but returns the ``ValidationResult``
    regardless of compliance status. Useful for batch processing where
    exceptions would disrupt the pipeline.

    Args:
        source_text: The authoritative financial source text.
        generated_text: The LLM-generated response to validate.

    Returns:
        A ``ValidationResult`` (may have ``is_compliant=False``).
    """
    source_entities = parse(source_text)
    generated_entities = parse(generated_text)

    hallucinated_numbers = _find_hallucinated(
        source_entities.numbers,
        generated_entities.numbers,
        normalizer=_normalize_number,
    )
    hallucinated_dates = _find_hallucinated(
        source_entities.dates,
        generated_entities.dates,
    )
    hallucinated_currencies = _find_hallucinated(
        source_entities.currencies,
        generated_entities.currencies,
    )

    is_compliant = (
        not hallucinated_numbers
        and not hallucinated_dates
        and not hallucinated_currencies
    )

    return ValidationResult(
        is_compliant=is_compliant,
        hallucinated_numbers=hallucinated_numbers,
        hallucinated_dates=hallucinated_dates,
        hallucinated_currencies=hallucinated_currencies,
        source_hash=hash_text(source_text),
    )
