"""Batch validation with progress tracking.

Simple batch processing for validating multiple text pairs.

"""


from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from finguard_rag.models import ValidationResult
from finguard_rag.validator import validate_safe


@dataclass
class ValidationPair:
    """A pair of texts to validate: source (truth) and generated (LLM output)."""

    source: str
    generated: str


@dataclass
class BatchResult:
    """Results of batch validation.

    Attributes:
        results: List of ValidationResult objects (one per pair).
        passed: Number of pairs that passed.
        failed: Number of pairs that failed.
        total: Total number of pairs.
        pass_rate: Percentage of pairs that passed (0-100).
    """

    results: list[ValidationResult] = field(default_factory=list)
    passed: int = 0
    failed: int = 0
    total: int = 0

    def __post_init__(self) -> None:
        """Calculate passed/failed counts."""
        if self.results:
            self.total = len(self.results)
            self.passed = sum(1 for r in self.results if r.is_compliant)
            self.failed = self.total - self.passed

    @property
    def pass_rate(self) -> float:
        """Return pass rate as percentage (0-100)."""
        if self.total == 0:
            return 0.0
        return (self.passed / self.total) * 100

    def summary(self) -> str:
        """Return readable summary."""
        return (
            f"Batch Validation Summary\n"
            f"├─ Total: {self.total}\n"
            f"├─ Passed: {self.passed} ({self.pass_rate:.1f}%)\n"
            f"└─ Failed: {self.failed}"
        )


def validate_batch(
    pairs: list[ValidationPair],
    progress_callback: Callable[[int, int], None] | None = None,
    silent: bool = False,
) -> BatchResult:
    """Validate a batch of text pairs one by one.

    Args:
        pairs: List of ValidationPair objects to validate.
        progress_callback: Optional function to track progress: fn(current, total).
        silent: If True, suppress progress output and summary.

    Returns:
        BatchResult with all validation results and summary metrics.

    Example with custom progress callback:
        def my_progress(current, total):
             pct = (current / total) * 100
             print(f"Progress: {pct:.0f}%")
        result = validate_batch(pairs, progress_callback=my_progress)
        Progress: 33%
        Progress: 67%
        Progress: 100%
    """
    def default_progress(current: int, total: int) -> None:
        pct = (current / total) * 100 if total > 0 else 0
        print(f"[{current}/{total}] {pct:.1f}% complete")

    callback = progress_callback or (lambda c, t: None if silent else default_progress(c, t))
    results = []

    for i, pair in enumerate(pairs):
        result = validate_safe(pair.source, pair.generated)
        results.append(result)
        callback(i + 1, len(pairs))

    batch_result = BatchResult(results=results)

    if not silent:
        print(batch_result.summary())

    return batch_result


__all__ = [
    "ValidationPair",
    "BatchResult",
    "validate_batch",
]