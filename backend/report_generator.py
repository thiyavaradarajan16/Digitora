"""Format test outcomes and safe session report records for the Digitora interface."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from backend.card_validator import mask_sample_number


def _safe_sample_label(sample: str, format_key: str) -> str:
    """Mask long Luhn samples so reports never store full card-like sequences unmasked."""
    if not sample:
        return ""
    if format_key == "luhn":
        return mask_sample_number(sample)
    return sample


def build_validation_report(
    test_type: str,
    format_name: str,
    format_key: str,
    sample_number: str,
    outcome: str,
    summary: str,
    mistake_type: str | None = None,
    detected: bool | None = None,
    mutated_sample: str | None = None,
) -> dict:
    """Create a structured, session-safe report entry for the frontend history table."""
    safe_original = _safe_sample_label(sample_number, format_key)
    safe_mutated = _safe_sample_label(mutated_sample, format_key) if mutated_sample else None

    return {
        "id": uuid4().hex[:10],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "test_type": test_type,
        "format": format_name,
        "format_key": format_key,
        "sample": safe_original,
        "mutated_sample": safe_mutated,
        "mistake_type": mistake_type or "None",
        "outcome": outcome,
        "detected": detected,
        "summary": summary,
    }
