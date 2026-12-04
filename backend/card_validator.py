"""Luhn check-digit validation for sample test card numbers."""

from __future__ import annotations

from backend.check_digit import (
    clean_input,
    compute_luhn_check_digit,
    is_digits_only,
)


LUHN_DISCLAIMER = (
    "Passing the Luhn check only confirms that a sample number satisfies the mathematical "
    "Mod-10 checksum. It does not prove a card is genuine, active, issued, or approved."
)


def mask_sample_number(number: str) -> str:
    """Return a safely masked representation of a numeric sample for session logs."""
    if len(number) <= 6:
        return number
    if len(number) <= 10:
        return f"{number[:2]}{'*' * (len(number) - 4)}{number[-2:]}"
    return f"{number[:4]}{'*' * (len(number) - 8)}{number[-4:]}"


def validate_card(number: object) -> dict:
    """Validate a sample test number using the Luhn (Mod 10) algorithm."""
    cleaned = clean_input(number)

    if not cleaned:
        return {
            "valid": False,
            "status": "empty_input",
            "format": "Luhn",
            "format_key": "luhn",
            "input": cleaned,
            "message": "Please enter a sample test number to run the Luhn check.",
            "disclaimer": LUHN_DISCLAIMER,
        }

    if not is_digits_only(cleaned):
        return {
            "valid": False,
            "status": "invalid_characters",
            "format": "Luhn",
            "format_key": "luhn",
            "input": cleaned,
            "message": "Digits only: please remove any letters, spaces, hyphens, or symbols.",
            "disclaimer": LUHN_DISCLAIMER,
        }

    if not (2 <= len(cleaned) <= 19):
        return {
            "valid": False,
            "status": "wrong_length",
            "format": "Luhn",
            "format_key": "luhn",
            "input": cleaned,
            "expected_length": "2-19",
            "actual_length": len(cleaned),
            "message": (
                f"Invalid length for Luhn check: please enter between 2 and 19 digits "
                f"(standard test card numbers are 13-19 digits; you entered {len(cleaned)})."
            ),
            "disclaimer": LUHN_DISCLAIMER,
        }

    payload = cleaned[:-1]
    entered_check_digit = cleaned[-1]
    expected_check_digit, breakdown = compute_luhn_check_digit(payload)

    is_valid = entered_check_digit == expected_check_digit
    length_note = ""
    if len(cleaned) < 13:
        length_note = (
            f" Note: {len(cleaned)} digits is shorter than typical 13-19 digit test cards, "
            "though the Luhn formula still applies."
        )

    if is_valid:
        status = "valid"
        message = (
            f"Passes Luhn check! The entered check digit ({entered_check_digit}) matches "
            f"the expected check digit ({expected_check_digit}).{length_note}"
        )
    else:
        status = "invalid_check_digit"
        message = (
            f"Fails Luhn check: the final digit is {entered_check_digit}, "
            f"but the Luhn algorithm expects {expected_check_digit}.{length_note}"
        )

    return {
        "valid": is_valid,
        "status": status,
        "format": "Luhn",
        "format_key": "luhn",
        "input": cleaned,
        "masked_sample": mask_sample_number(cleaned),
        "payload": payload,
        "entered_check_digit": entered_check_digit,
        "expected_check_digit": expected_check_digit,
        "message": message,
        "disclaimer": LUHN_DISCLAIMER,
        "breakdown": breakdown,
    }
