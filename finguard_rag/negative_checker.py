"""Negative constraint checker for missing source data.

Verifies that when required data fields are absent from the source
text, the LLM correctly outputs the designated fallback phrase
instead of interpolating or fabricating data.
"""

from __future__ import annotations

from finguard_rag.exceptions import MissingFallbackError
from finguard_rag.models import DEFAULT_FALLBACK_PHRASE, NegativeCheckResult


def check_negative_constraint(
    source_text: str,
    generated_text: str,
    required_fields: list[str],
    fallback_phrase: str = DEFAULT_FALLBACK_PHRASE,
) -> NegativeCheckResult:
    """Check that the LLM uses the fallback phrase for missing data.

    For each field in *required_fields*, checks whether the source text
    contains the field (case-insensitive substring match). If a field is
    **absent** from the source, the generated text must contain the
    *fallback_phrase*.

    Args:
        source_text: The authoritative financial source text.
        generated_text: The LLM-generated response to check.
        required_fields: List of field names that must be present or
            explicitly handled with the fallback phrase.
        fallback_phrase: The exact phrase the LLM should use when source
            data is missing. Defaults to
            ``"Data not available in source document"``.

    Returns:
        A ``NegativeCheckResult`` indicating compliance status.

    Raises:
        MissingFallbackError: If the LLM failed to use the fallback
            phrase when required data was absent from the source.
    """
    source_lower = source_text.lower()
    generated_lower = generated_text.lower()
    fallback_lower = fallback_phrase.lower()

    missing_fields: list[str] = []

    for field in required_fields:
        if field.lower() not in source_lower:
            missing_fields.append(field)

    if not missing_fields:
        # All required fields are present in the source — no constraint to check.
        return NegativeCheckResult(
            is_compliant=True,
            missing_fields=[],
            fallback_used=False,
            expected_fallback=fallback_phrase,
        )

    # At least one required field is missing from the source.
    # The generated text MUST contain the fallback phrase.
    fallback_used = fallback_lower in generated_lower

    if not fallback_used:
        raise MissingFallbackError(
            f"LLM failed to use fallback phrase for missing fields: {missing_fields}. "
            f"Expected: '{fallback_phrase}'",
            missing_fields=missing_fields,
            expected_fallback=fallback_phrase,
        )

    return NegativeCheckResult(
        is_compliant=True,
        missing_fields=missing_fields,
        fallback_used=True,
        expected_fallback=fallback_phrase,
    )
