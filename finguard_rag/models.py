"""Pydantic v2 data models for FinGuard-RAG.

All models are immutable (frozen) to guarantee audit integrity.
Numeric values are stored as strings to preserve original precision
and formatting — no floating-point conversion is ever performed.
"""

from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Default constants
# ---------------------------------------------------------------------------

DEFAULT_FALLBACK_PHRASE: str = "Data not available in source document"
"""Default fallback phrase when source data is missing."""


# ---------------------------------------------------------------------------
# Extracted entities
# ---------------------------------------------------------------------------


class ExtractedEntities(BaseModel):
    """Holds entities extracted from a text block.

    Values are stored as raw strings to preserve the original
    representation found in the source/generated text. Comparison
    logic normalizes these strings (e.g., stripping commas) without
    mutating the stored values.
    """

    model_config = {"frozen": True}

    numbers: list[str] = Field(
        default_factory=list,
        description="Numeric values as raw strings (e.g., '1,234.56', '12.5%').",
    )
    dates: list[str] = Field(
        default_factory=list,
        description="Date strings in their original format.",
    )
    currencies: list[str] = Field(
        default_factory=list,
        description="Currency symbols ('$', '€') and/or ISO 4217 codes ('USD').",
    )


# ---------------------------------------------------------------------------
# Validation result
# ---------------------------------------------------------------------------


class ValidationResult(BaseModel):
    """Outcome of a strict validation pass.

    If ``is_compliant`` is True, all hallucinated_* lists will be empty.
    The ``source_hash`` ties this result to a specific source document
    chunk for traceability.
    """

    model_config = {"frozen": True}

    is_compliant: bool = Field(
        description="True if no hallucinated entities were detected.",
    )
    hallucinated_numbers: list[str] = Field(
        default_factory=list,
        description="Numbers in generated text not found in source.",
    )
    hallucinated_dates: list[str] = Field(
        default_factory=list,
        description="Dates in generated text not found in source.",
    )
    hallucinated_currencies: list[str] = Field(
        default_factory=list,
        description="Currencies in generated text not found in source.",
    )
    source_hash: str = Field(
        default="",
        description="SHA-256 hex digest of the source text.",
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp of the validation run.",
    )


# ---------------------------------------------------------------------------
# Negative constraint result
# ---------------------------------------------------------------------------


class NegativeCheckResult(BaseModel):
    """Outcome of a negative constraint check.

    Tracks whether the LLM correctly used the designated fallback
    phrase when required data was absent from the source text.
    """

    model_config = {"frozen": True}

    is_compliant: bool = Field(
        description="True if the LLM handled missing data correctly.",
    )
    missing_fields: list[str] = Field(
        default_factory=list,
        description="Required fields absent from the source text.",
    )
    fallback_used: bool = Field(
        default=False,
        description="Whether the fallback phrase was found in generated text.",
    )
    expected_fallback: str = Field(
        default=DEFAULT_FALLBACK_PHRASE,
        description="The fallback phrase the LLM should have used.",
    )


# ---------------------------------------------------------------------------
# Audit record
# ---------------------------------------------------------------------------


class AuditRecord(BaseModel):
    """Immutable audit entry tying a validation result to its source.

    The cryptographic hashes allow downstream systems to verify that
    the source and generated texts have not been modified after evaluation.
    """

    model_config = {"frozen": True}

    source_text_hash: str = Field(
        description="SHA-256 hex digest of the source text.",
    )
    generated_text_hash: str = Field(
        description="SHA-256 hex digest of the generated text.",
    )
    result: ValidationResult = Field(
        description="The full validation outcome.",
    )
    evaluator_version: str = Field(
        description="Version of finguard-rag that produced this record.",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="UTC timestamp when this audit record was created.",
    )
