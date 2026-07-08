"""FinGuard-RAG: Fiduciary-Grade RAG Evaluator.

A deterministic testing framework for institutional finance that
validates LLM-generated responses against source financial text.

Public API
----------
- ``validate``: Strict validation (raises on hallucination)
- ``validate_safe``: Batch-safe validation (returns result)
- ``parse``: Extract entities from text
- ``extract_numbers``, ``extract_dates``, ``extract_currencies``: Individual extractors
- ``check_negative_constraint``: Verify fallback phrase usage
- ``create_audit_record``, ``verify_audit``: Audit trail management
- ``ComplianceHallucinationError``, ``MissingFallbackError``, ``AuditIntegrityError``: Exceptions
"""

from __future__ import annotations

from finguard_rag.audit import create_audit_record, serialize_audit, verify_audit
from finguard_rag.exceptions import (
    AuditIntegrityError,
    ComplianceHallucinationError,
    FinGuardError,
    MissingFallbackError,
)
from finguard_rag.negative_checker import check_negative_constraint
from finguard_rag.parser import extract_currencies, extract_dates, extract_numbers, parse
from finguard_rag.validator import validate, validate_safe
from finguard_rag.batch import (
    BatchResult,
    ValidationPair,
    validate_batch,
)
__version__ = "0.1.0"

__all__ = [
    # Core validation
    "validate",
    "validate_safe",
    # Parsing
    "parse",
    "extract_numbers",
    "extract_dates",
    "extract_currencies",
    # Negative constraints
    "check_negative_constraint",
    # Batch validation
    "ValidationPair",
    "BatchResult",
    "validate_batch",
    # Audit
    "create_audit_record",
    "serialize_audit",
    "verify_audit",
    # Exceptions
    "FinGuardError",
    "ComplianceHallucinationError",
    "MissingFallbackError",
    "AuditIntegrityError",
    # Version
    "__version__",
]
