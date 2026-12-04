"""EAN-13 and UPC-A barcode validation logic."""

from __future__ import annotations

from backend.check_digit import (
    clean_input,
    compute_ean13_check_digit,
    compute_upca_check_digit,
    format_display_name,
    is_digits_only,
    normalize_format,
)


BARCODE_SPECS = {
    "ean13": {"length": 13, "compute": compute_ean13_check_digit},
    "upca": {"length": 12, "compute": compute_upca_check_digit},
}


def validate_barcode(number: object, fmt: object) -> dict:
    """Validate an EAN-13 or UPC-A barcode sample number."""
    format_key = normalize_format(fmt if isinstance(fmt, str) else None)
    cleaned = clean_input(number)

    if format_key not in BARCODE_SPECS:
        return {
            "valid": False,
            "status": "unsupported_format",
            "format": str(fmt or ""),
            "format_key": "",
            "input": cleaned,
            "message": "Unsupported barcode format. Please choose EAN-13 or UPC-A.",
        }

    display_name = format_display_name(format_key)
    spec = BARCODE_SPECS[format_key]
    expected_length = spec["length"]

    if not cleaned:
        return {
            "valid": False,
            "status": "empty_input",
            "format": display_name,
            "format_key": format_key,
            "input": cleaned,
            "message": f"Please enter a {display_name} sample number to validate.",
        }

    if not is_digits_only(cleaned):
        return {
            "valid": False,
            "status": "invalid_characters",
            "format": display_name,
            "format_key": format_key,
            "input": cleaned,
            "message": "Digits only: please remove any letters, spaces, hyphens, or symbols.",
        }

    if len(cleaned) != expected_length:
        return {
            "valid": False,
            "status": "wrong_length",
            "format": display_name,
            "format_key": format_key,
            "input": cleaned,
            "expected_length": expected_length,
            "actual_length": len(cleaned),
            "message": (
                f"Wrong length for {display_name}: expected exactly {expected_length} digits, "
                f"but received {len(cleaned)}."
            ),
        }

    payload = cleaned[:-1]
    entered_check_digit = cleaned[-1]
    expected_check_digit, breakdown = spec["compute"](payload)

    is_valid = entered_check_digit == expected_check_digit
    if is_valid:
        message = (
            f"Valid {display_name} sample! The entered final digit ({entered_check_digit}) "
            f"matches the calculated check digit ({expected_check_digit})."
        )
        status = "valid"
    else:
        message = (
            f"Invalid {display_name} check digit: entered {entered_check_digit}, "
            f"but the calculated check digit should be {expected_check_digit}."
        )
        status = "invalid_check_digit"

    return {
        "valid": is_valid,
        "status": status,
        "format": display_name,
        "format_key": format_key,
        "input": cleaned,
        "payload": payload,
        "entered_check_digit": entered_check_digit,
        "expected_check_digit": expected_check_digit,
        "message": message,
        "breakdown": breakdown,
    }
