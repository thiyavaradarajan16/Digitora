"""Check-digit calculation helpers for EAN-13, UPC-A, and Luhn formats."""

from __future__ import annotations


SUPPORTED_FORMATS = {
    "ean13": "EAN-13",
    "ean-13": "EAN-13",
    "ean_13": "EAN-13",
    "upca": "UPC-A",
    "upc-a": "UPC-A",
    "upc_a": "UPC-A",
    "luhn": "Luhn",
    "card": "Luhn",
}


def normalize_format(fmt: str | None) -> str | None:
    """Normalize a format string to 'ean13', 'upca', or 'luhn'."""
    if not isinstance(fmt, str):
        return None
    key = fmt.strip().lower()
    mapped = SUPPORTED_FORMATS.get(key)
    if mapped == "EAN-13":
        return "ean13"
    if mapped == "UPC-A":
        return "upca"
    if mapped == "Luhn":
        return "luhn"
    return None


def format_display_name(format_key: str) -> str:
    """Return human-readable display name for a normalized format key."""
    return {
        "ean13": "EAN-13",
        "upca": "UPC-A",
        "luhn": "Luhn",
    }.get(format_key, format_key.upper())


def clean_input(value: object) -> str:
    """Convert input to stripped string; return empty string for None."""
    if value is None:
        return ""
    return str(value).strip()


def is_digits_only(value: str) -> bool:
    """Return True if value is non-empty and contains only ASCII digits 0-9."""
    return bool(value) and value.isascii() and value.isdigit()


def compute_ean13_check_digit(payload: str) -> tuple[str, dict]:
    """Compute the EAN-13 check digit from a 12-digit payload."""
    weights = [1 if i % 2 == 0 else 3 for i in range(12)]
    steps = []
    total = 0
    for idx, ch in enumerate(payload):
        digit = int(ch)
        weight = weights[idx]
        product = digit * weight
        total += product
        steps.append({
            "position": idx + 1,
            "digit": digit,
            "weight": weight,
            "contribution": product,
        })
    remainder = total % 10
    check_digit = str((10 - remainder) % 10)
    return check_digit, {
        "algorithm": "EAN-13 (Mod 10, alternating weights 1 and 3 from left)",
        "weighted_sum": total,
        "mod_10": remainder,
        "check_digit": check_digit,
        "steps": steps,
    }


def compute_upca_check_digit(payload: str) -> tuple[str, dict]:
    """Compute the UPC-A check digit from an 11-digit payload."""
    weights = [3 if i % 2 == 0 else 1 for i in range(11)]
    steps = []
    total = 0
    for idx, ch in enumerate(payload):
        digit = int(ch)
        weight = weights[idx]
        product = digit * weight
        total += product
        steps.append({
            "position": idx + 1,
            "digit": digit,
            "weight": weight,
            "contribution": product,
        })
    remainder = total % 10
    check_digit = str((10 - remainder) % 10)
    return check_digit, {
        "algorithm": "UPC-A (Mod 10, alternating weights 3 and 1 from left)",
        "weighted_sum": total,
        "mod_10": remainder,
        "check_digit": check_digit,
        "steps": steps,
    }


def compute_luhn_check_digit(payload: str) -> tuple[str, dict]:
    """Compute the Luhn check digit for a digit payload (without check digit)."""
    reversed_digits = list(reversed(payload))
    steps_reversed = []
    total = 0
    for idx, ch in enumerate(reversed_digits):
        digit = int(ch)
        doubled = idx % 2 == 0
        raw = digit * 2 if doubled else digit
        contribution = raw - 9 if (doubled and raw > 9) else raw
        total += contribution
        steps_reversed.append({
            "position": len(payload) - idx,
            "digit": digit,
            "doubled": doubled,
            "raw_value": raw,
            "contribution": contribution,
        })
    steps = list(reversed(steps_reversed))
    remainder = total % 10
    check_digit = str((10 - remainder) % 10)
    return check_digit, {
        "algorithm": "Luhn (Mod 10, doubling every second digit from the right)",
        "weighted_sum": total,
        "mod_10": remainder,
        "check_digit": check_digit,
        "steps": steps,
    }


def calculate_check_digit(number: object, fmt: object) -> dict:
    """Calculate the expected final check digit for a partial sample number."""
    format_key = normalize_format(fmt if isinstance(fmt, str) else None)
    cleaned = clean_input(number)

    if not format_key:
        return {
            "success": False,
            "status": "unsupported_format",
            "format": str(fmt or ""),
            "format_key": "",
            "input": cleaned,
            "message": "Unsupported format. Please choose EAN-13, UPC-A, or Luhn.",
        }

    display_name = format_display_name(format_key)

    if not cleaned:
        return {
            "success": False,
            "status": "empty_input",
            "format": display_name,
            "format_key": format_key,
            "input": cleaned,
            "message": f"Please enter the digits before the check digit for {display_name}.",
        }

    if not is_digits_only(cleaned):
        return {
            "success": False,
            "status": "invalid_characters",
            "format": display_name,
            "format_key": format_key,
            "input": cleaned,
            "message": "Digits only: please remove any letters, spaces, hyphens, or symbols.",
        }

    if format_key == "ean13":
        if len(cleaned) != 12:
            return {
                "success": False,
                "status": "wrong_length",
                "format": display_name,
                "format_key": format_key,
                "input": cleaned,
                "expected_length": 12,
                "actual_length": len(cleaned),
                "message": (
                    f"EAN-13 check-digit calculation requires exactly 12 payload digits "
                    f"(you entered {len(cleaned)}). The 13th digit is calculated for you."
                ),
            }
        check_digit, breakdown = compute_ean13_check_digit(cleaned)
    elif format_key == "upca":
        if len(cleaned) != 11:
            return {
                "success": False,
                "status": "wrong_length",
                "format": display_name,
                "format_key": format_key,
                "input": cleaned,
                "expected_length": 11,
                "actual_length": len(cleaned),
                "message": (
                    f"UPC-A check-digit calculation requires exactly 11 payload digits "
                    f"(you entered {len(cleaned)}). The 12th digit is calculated for you."
                ),
            }
        check_digit, breakdown = compute_upca_check_digit(cleaned)
    else:
        if not (1 <= len(cleaned) <= 18):
            return {
                "success": False,
                "status": "wrong_length",
                "format": display_name,
                "format_key": format_key,
                "input": cleaned,
                "expected_length": "1-18",
                "actual_length": len(cleaned),
                "message": (
                    f"Luhn check-digit calculation accepts 1 to 18 payload digits "
                    f"(you entered {len(cleaned)})."
                ),
            }
        check_digit, breakdown = compute_luhn_check_digit(cleaned)

    full_number = f"{cleaned}{check_digit}"
    return {
        "success": True,
        "status": "calculated",
        "format": display_name,
        "format_key": format_key,
        "input": cleaned,
        "check_digit": check_digit,
        "full_number": full_number,
        "message": (
            f"The {display_name} check digit for {cleaned} is {check_digit}, "
            f"making the complete valid sample {full_number}."
        ),
        "breakdown": breakdown,
    }
