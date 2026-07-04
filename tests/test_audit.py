"""Tests for the cryptographic audit trail."""

from __future__ import annotations

import json

import pytest

from finguard_rag.audit import (
    create_audit_record,
    deserialize_audit,
    hash_text,
    serialize_audit,
    verify_audit,
)
from finguard_rag.exceptions import AuditIntegrityError
from finguard_rag.models import ValidationResult


# ===================================================================
# Hashing
# ===================================================================


class TestHashText:
    """Tests for hash_text()."""

    def test_deterministic(self) -> None:
        """Same input always produces the same hash."""
        text = "Revenue was $43.3 billion."
        assert hash_text(text) == hash_text(text)

    def test_different_inputs_different_hashes(self) -> None:
        assert hash_text("hello") != hash_text("world")

    def test_sha256_length(self) -> None:
        """SHA-256 hex digest is always 64 characters."""
        assert len(hash_text("test")) == 64

    def test_empty_string(self) -> None:
        result = hash_text("")
        assert isinstance(result, str)
        assert len(result) == 64


# ===================================================================
# Audit record creation
# ===================================================================


class TestCreateAuditRecord:
    """Tests for create_audit_record()."""

    def test_creates_record(self) -> None:
        source = "Revenue $43.3B."
        generated = "Revenue $43.3B."
        result = ValidationResult(
            is_compliant=True,
            source_hash=hash_text(source),
        )

        record = create_audit_record(source, generated, result)

        assert record.source_text_hash == hash_text(source)
        assert record.generated_text_hash == hash_text(generated)
        assert record.result.is_compliant is True
        assert record.evaluator_version == "0.1.0"
        assert record.created_at is not None

    def test_non_compliant_record(self) -> None:
        source = "Revenue $43.3B."
        generated = "Revenue $99.9B."
        result = ValidationResult(
            is_compliant=False,
            hallucinated_numbers=["99.9"],
            source_hash=hash_text(source),
        )

        record = create_audit_record(source, generated, result)
        assert record.result.is_compliant is False
        assert "99.9" in record.result.hallucinated_numbers


# ===================================================================
# Serialization roundtrip
# ===================================================================


class TestSerialization:
    """Tests for serialize_audit() and deserialize_audit()."""

    def test_roundtrip(self) -> None:
        source = "Revenue $43.3B."
        generated = "Revenue $43.3B."
        result = ValidationResult(
            is_compliant=True,
            source_hash=hash_text(source),
        )
        record = create_audit_record(source, generated, result)

        json_str = serialize_audit(record)
        restored = deserialize_audit(json_str)

        assert restored.source_text_hash == record.source_text_hash
        assert restored.generated_text_hash == record.generated_text_hash
        assert restored.result.is_compliant is True
        assert restored.evaluator_version == record.evaluator_version

    def test_serialized_is_valid_json(self) -> None:
        result = ValidationResult(
            is_compliant=True,
            source_hash=hash_text("test"),
        )
        record = create_audit_record("test", "test", result)
        json_str = serialize_audit(record)

        parsed = json.loads(json_str)
        assert "source_text_hash" in parsed
        assert "result" in parsed


# ===================================================================
# Integrity verification
# ===================================================================


class TestVerifyAudit:
    """Tests for verify_audit()."""

    def test_verification_succeeds(self) -> None:
        source = "Revenue $43.3B."
        result = ValidationResult(
            is_compliant=True,
            source_hash=hash_text(source),
        )
        record = create_audit_record(source, "Revenue $43.3B.", result)

        assert verify_audit(record, source) is True

    def test_verification_fails_on_tampered_source(self) -> None:
        source = "Revenue $43.3B."
        result = ValidationResult(
            is_compliant=True,
            source_hash=hash_text(source),
        )
        record = create_audit_record(source, "Revenue $43.3B.", result)

        with pytest.raises(AuditIntegrityError) as exc_info:
            verify_audit(record, "Revenue $99.9B.")  # tampered!

        assert exc_info.value.expected_hash == hash_text(source)
        assert exc_info.value.actual_hash == hash_text("Revenue $99.9B.")
