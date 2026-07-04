"""Custom exception hierarchy for FinGuard-RAG.

All exceptions carry structured metadata for audit logging and
compliance reporting. The hierarchy is intentionally flat to keep
the API surface small and predictable.
"""

from __future__ import annotations

from typing import Any


class FinGuardError(Exception):
    """Base exception for all FinGuard-RAG errors.

    Attributes:
        message: Human-readable error description.
        details: Structured metadata dict for audit logging.
    """

    def __init__(self, message: str, *, details: dict[str, Any] | None = None) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(message)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.message!r}, details={self.details!r})"


class ComplianceHallucinationError(FinGuardError):
    """Raised when the generated text contains entities not present in the source.

    This is the primary compliance error. Any hallucinated number, date,
    or currency symbol triggers this exception immediately.

    Attributes:
        hallucinated_numbers: Numbers found in generated text but not in source.
        hallucinated_dates: Dates found in generated text but not in source.
        hallucinated_currencies: Currencies found in generated text but not in source.
    """

    def __init__(
        self,
        message: str,
        *,
        hallucinated_numbers: list[str] | None = None,
        hallucinated_dates: list[str] | None = None,
        hallucinated_currencies: list[str] | None = None,
    ) -> None:
        self.hallucinated_numbers = hallucinated_numbers or []
        self.hallucinated_dates = hallucinated_dates or []
        self.hallucinated_currencies = hallucinated_currencies or []
        details = {
            "hallucinated_numbers": self.hallucinated_numbers,
            "hallucinated_dates": self.hallucinated_dates,
            "hallucinated_currencies": self.hallucinated_currencies,
        }
        super().__init__(message, details=details)


class MissingFallbackError(FinGuardError):
    """Raised when the LLM fails to use the designated fallback phrase.

    When source data is incomplete and a required field is missing,
    the LLM must output the fallback phrase instead of interpolating.

    Attributes:
        missing_fields: Fields absent from the source text.
        expected_fallback: The fallback phrase that should have been used.
    """

    def __init__(
        self,
        message: str,
        *,
        missing_fields: list[str] | None = None,
        expected_fallback: str = "",
    ) -> None:
        self.missing_fields = missing_fields or []
        self.expected_fallback = expected_fallback
        details = {
            "missing_fields": self.missing_fields,
            "expected_fallback": self.expected_fallback,
        }
        super().__init__(message, details=details)


class AuditIntegrityError(FinGuardError):
    """Raised when audit hash verification fails.

    This indicates the source text has been modified after the audit
    record was created, or the record itself has been tampered with.

    Attributes:
        expected_hash: The hash stored in the audit record.
        actual_hash: The hash recomputed from the current source text.
    """

    def __init__(
        self,
        message: str,
        *,
        expected_hash: str = "",
        actual_hash: str = "",
    ) -> None:
        self.expected_hash = expected_hash
        self.actual_hash = actual_hash
        details = {
            "expected_hash": self.expected_hash,
            "actual_hash": self.actual_hash,
        }
        super().__init__(message, details=details)
