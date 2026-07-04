"""Cryptographic audit trail for compliance tracking.

Every evaluation produces an immutable ``AuditRecord`` that ties the
validation result to SHA-256 hashes of both the source and generated
texts. This allows downstream compliance systems to verify that
neither text was modified after evaluation.
"""

from __future__ import annotations

import hashlib
import json

from finguard_rag.exceptions import AuditIntegrityError
from finguard_rag.models import AuditRecord, ValidationResult


# ---------------------------------------------------------------------------
# Version — imported at record creation time
# ---------------------------------------------------------------------------

_VERSION = "0.1.0"


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------


def hash_text(text: str) -> str:
    """Compute the SHA-256 hex digest of *text* (UTF-8 encoded).

    Args:
        text: The input string to hash.

    Returns:
        A 64-character lowercase hex string.
    """
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# Audit record creation
# ---------------------------------------------------------------------------


def create_audit_record(
    source_text: str,
    generated_text: str,
    result: ValidationResult,
) -> AuditRecord:
    """Build an immutable audit record from a validation result.

    The record includes SHA-256 hashes of both texts, the full
    validation result, the library version, and a UTC timestamp.

    Args:
        source_text: The source financial text that was validated against.
        generated_text: The LLM-generated text that was validated.
        result: The ``ValidationResult`` from the validation engine.

    Returns:
        An immutable ``AuditRecord``.
    """
    return AuditRecord(
        source_text_hash=hash_text(source_text),
        generated_text_hash=hash_text(generated_text),
        result=result,
        evaluator_version=_VERSION,
    )


# ---------------------------------------------------------------------------
# Serialization
# ---------------------------------------------------------------------------


def serialize_audit(record: AuditRecord) -> str:
    """Serialize an audit record to a JSON string.

    Uses Pydantic's ``model_dump_json()`` for deterministic, type-safe
    serialization with ISO-8601 datetime formatting.

    Args:
        record: The ``AuditRecord`` to serialize.

    Returns:
        A JSON string representation of the record.
    """
    return record.model_dump_json(indent=2)


def deserialize_audit(json_str: str) -> AuditRecord:
    """Deserialize a JSON string back into an ``AuditRecord``.

    Args:
        json_str: A JSON string previously produced by ``serialize_audit()``.

    Returns:
        The reconstructed ``AuditRecord``.
    """
    data = json.loads(json_str)
    return AuditRecord(**data)


# ---------------------------------------------------------------------------
# Integrity verification
# ---------------------------------------------------------------------------


def verify_audit(record: AuditRecord, source_text: str) -> bool:
    """Verify that the source text matches the hash in the audit record.

    Recomputes the SHA-256 hash of *source_text* and compares it to
    the ``source_text_hash`` stored in the *record*. Raises
    ``AuditIntegrityError`` on mismatch.

    Args:
        record: The ``AuditRecord`` to verify against.
        source_text: The source text to check.

    Returns:
        ``True`` if the hash matches.

    Raises:
        AuditIntegrityError: If the computed hash does not match.
    """
    actual_hash = hash_text(source_text)
    if actual_hash != record.source_text_hash:
        raise AuditIntegrityError(
            "Source text hash mismatch — the source document may have been "
            "modified after the audit record was created.",
            expected_hash=record.source_text_hash,
            actual_hash=actual_hash,
        )
    return True
