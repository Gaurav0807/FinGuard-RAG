Developed with 🧠 by **[Shoaib Alam](https://alamshoaib134.github.io/)** (AI Engineer at JPMC | NLP Researcher @ IIT Gandhinagar | Hybrid RAG Pioneer)
---
# FinGuard-RAG

**Fiduciary-Grade RAG Evaluator for Institutional Finance**

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-pytest-orange.svg)](tests/)

A deterministic testing framework that strictly validates LLM-generated responses against source financial text. Mathematically flags hallucinated numbers, mismatched dates, and swapped currency symbols — built for zero-tolerance compliance environments.

## Why FinGuard-RAG?

In institutional finance, a single hallucinated number can trigger regulatory violations, erroneous trades, or compliance failures. Traditional RAG evaluation metrics (BLEU, ROUGE, BERTScore) are probabilistic and insufficient for fiduciary-grade validation.

**FinGuard-RAG** takes a different approach:

- **Deterministic**: No ML inference, no external API calls — pure regex-based extraction
- **Strict**: Every number, date, and currency in the LLM output must exist in the source text
- **Auditable**: SHA-256 cryptographic hashes tie every evaluation to its source document
- **Compliant**: Designed for the audit pipelines of tier-1 financial institutions

## Installation

```bash
pip install finguard-rag
```

Or install from source for development:

```bash
git clone https://github.com/alamshoaib134/FinGuard-RAG.git
cd FinGuard-RAG
pip install -e ".[dev]"
```

## Quick Start

### Validate LLM Output Against Source

```python
from finguard_rag import validate, ComplianceHallucinationError

source_text = """
As of Q3 2024, JPMorgan Chase reported total revenue of $43.3 billion,
with net income of $13.2 billion. The CET1 capital ratio stood at 15.3%.
"""

generated_text = """
JPMorgan Chase achieved total revenue of $43.3 billion in Q3 2024,
with net income of $13.2 billion and a CET1 ratio of 15.3%.
"""

try:
    result = validate(source_text, generated_text)
    print("✅ Compliant — no hallucinations detected")
except ComplianceHallucinationError as e:
    print(f"🚨 Hallucination detected: {e}")
```

### Detect Hallucinated Numbers

```python
from finguard_rag import validate, ComplianceHallucinationError

source_text = "Revenue was $43.3 billion in Q3 2024."
generated_text = "Revenue was $45.1 billion in Q3 2024."  # ← Hallucinated!

try:
    result = validate(source_text, generated_text)
except ComplianceHallucinationError as e:
    print(f"Hallucinated values: {e.hallucinated_numbers}")
    # Output: Hallucinated values: ['45.1']
```

### Check Negative Constraints

```python
from finguard_rag import check_negative_constraint

source_text = "Revenue was $43.3 billion."  # No EPS data
generated_text = "Revenue was $43.3 billion. Data not available in source document."

result = check_negative_constraint(
    source_text=source_text,
    generated_text=generated_text,
    required_fields=["EPS"],
    fallback_phrase="Data not available in source document",
)
print(f"Compliant: {result.is_compliant}")  # True
```

### Generate Audit Trail

```python
from finguard_rag import validate_safe, create_audit_record

result = validate_safe(source_text, generated_text)
audit = create_audit_record(source_text, generated_text, result)

print(audit.model_dump_json(indent=2))
# {
#   "source_text_hash": "a1b2c3...",
#   "generated_text_hash": "d4e5f6...",
#   "result": { "is_compliant": true, ... },
#   "evaluator_version": "0.1.0",
#   "created_at": "2024-01-15T10:30:00Z"
# }
```

## Core Features

| Feature | Description |
|---|---|
| **Deterministic Parser** | Extracts numbers, dates, and currencies using regex — no ML models |
| **Strict Validator** | Set-difference comparison; any hallucinated entity raises `ComplianceHallucinationError` |
| **Negative Constraint Checker** | Verifies LLM uses fallback phrases when source data is missing |
| **Audit Trail Logger** | SHA-256 hashed, JSON-serializable audit records for compliance tracking |

## Architecture

```
Source Text ──→ Parser ──→ ExtractedEntities ──┐
                                                ├──→ Validator ──→ ValidationResult
Generated Text ──→ Parser ──→ ExtractedEntities ┘         │
                                                           ↓
                                                     Audit Trail
```

## Development

```bash
# Run tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=finguard_rag --cov-report=term-missing

# Type checking (optional)
mypy finguard_rag/
```

## License

Apache 2.0 — see [LICENSE](LICENSE) for details.
