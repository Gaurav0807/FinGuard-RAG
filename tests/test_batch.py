"""Tests for batch validation."""

from __future__ import annotations

import pytest

from finguard_rag.batch import ValidationPair, BatchResult, validate_batch


@pytest.fixture()
def compliant_pairs() -> list[ValidationPair]:
    """Pairs that all pass validation."""
    return [
        ValidationPair("Revenue $43.3 billion in Q3 2024.", "Revenue $43.3 billion in Q3 2024."),
        ValidationPair("Net income $13.2 billion.", "Net income $13.2 billion."),
        ValidationPair("CET1 ratio 15.3%.", "CET1 ratio 15.3%."),
    ]


@pytest.fixture()
def mixed_pairs() -> list[ValidationPair]:
    """Mix of passing and failing pairs."""
    return [
        ValidationPair("Revenue $43.3 billion.", "Revenue $43.3 billion."),  # PASS
        ValidationPair("Revenue $43.3 billion.", "Revenue $99.9 billion."),  # FAIL
        ValidationPair("Q3 2024 results.", "Q3 2024 results."),  # PASS
        ValidationPair("Filed 2024-09-30.", "Filed 2024-12-31."),  # FAIL
    ]


class TestValidateBatch:
    """Test batch validation."""

    def test_all_pass(self, compliant_pairs: list[ValidationPair]) -> None:
        """All pairs pass."""
        result = validate_batch(compliant_pairs, silent=True)
        assert result.total == 3
        assert result.passed == 3
        assert result.failed == 0
        assert result.pass_rate == 100.0

    def test_mixed_pass_fail(self, mixed_pairs: list[ValidationPair]) -> None:
        """Mix of pass and fail."""
        result = validate_batch(mixed_pairs, silent=True)
        assert result.total == 4
        assert result.passed == 2
        assert result.failed == 2
        assert result.pass_rate == 50.0

    def test_empty_batch(self) -> None:
        """Empty batch."""
        result = validate_batch([], silent=True)
        assert result.total == 0
        assert result.pass_rate == 0.0

    def test_progress_callback(self, compliant_pairs: list[ValidationPair]) -> None:
        """Progress callback is called."""
        calls = []

        def track(current: int, total: int) -> None:
            calls.append((current, total))

        validate_batch(compliant_pairs, progress_callback=track, silent=True)
        assert len(calls) == 3
        assert calls[-1] == (3, 3)

    def test_summary(self, mixed_pairs: list[ValidationPair]) -> None:
        """Summary format is correct."""
        result = validate_batch(mixed_pairs, silent=True)
        summary = result.summary()
        assert "Batch Validation Summary" in summary
        assert "Total: 4" in summary
        assert "50.0%" in summary


class TestBatchResult:
    """Test BatchResult data model."""

    def test_pass_rate_half(self) -> None:
        """2 pass, 2 fail = 50%."""
        result = BatchResult(results=[
            type('obj', (object,), {'is_compliant': True})(),
            type('obj', (object,), {'is_compliant': False})(),
        ])
        assert result.pass_rate == 50.0

    def test_pass_rate_empty(self) -> None:
        """Empty batch has 0% pass rate."""
        result = BatchResult(results=[])
        assert result.pass_rate == 0.0


class TestValidationPair:
    """Test ValidationPair model."""

    def test_simple_pair(self) -> None:
        """Create simple pair."""
        pair = ValidationPair("Revenue $43.3B", "Revenue $43.3B")
        assert pair.source == "Revenue $43.3B"
        assert pair.generated == "Revenue $43.3B"


class TestBatchIntegration:
    """Integration tests."""

    def test_10_items(self) -> None:
        """Process 10 items."""
        pairs = [
            ValidationPair(f"Revenue $43.3B Q{i}", f"Revenue $43.3B Q{i}")
            for i in range(10)
        ]
        result = validate_batch(pairs, silent=True)
        assert result.total == 10
        assert result.passed == 10
