"""Controlled typing-error simulator for EAN-13, UPC-A, and Luhn samples."""

from __future__ import annotations

from backend.barcode_validator import validate_barcode
from backend.card_validator import validate_card
from backend.check_digit import clean_input, format_display_name, normalize_format


MISTAKE_TYPES = {
    "single_digit_change": "Single-digit change",
    "adjacent_swap": "Adjacent digit swap",
    "missing_digit": "Missing digit",
    "extra_digit": "Extra digit",
}


def _validate_for_format(number: str, format_key: str) -> dict:
    if format_key in ("ean13", "upca"):
        return validate_barcode(number, format_key)
    return validate_card(number)


def _parse_optional_position(position: object) -> tuple[int | None, str | None]:
    """Parse an optional 1-based digit position from API input."""
    if position is None or position == "":
        return None, None
    try:
        pos = int(position)
    except (TypeError, ValueError):
        return None, "Position must be a whole number."
    return pos, None


def _explain_outcome(
    format_key: str,
    mistake_key: str,
    detected: bool,
    change_detail: str,
    mutated_result: dict,
    swapped_pair: tuple[str, str] | None = None,
) -> str:
    display_name = format_display_name(format_key)
    if detected:
        if mutated_result.get("status") == "wrong_length":
            return (
                f"Detected! {change_detail}. Because {display_name} requires a fixed length, "
                f"the validator caught this mistake immediately: {mutated_result['message']}"
            )
        return (
            f"Detected! {change_detail}. Running the {display_name} validator on the modified "
            f"sample caught the mistake: {mutated_result['message']}"
        )

    # Undetected mistake: explain mathematically why it slipped through!
    if mistake_key == "adjacent_swap" and format_key in ("ean13", "upca") and swapped_pair:
        a, b = swapped_pair
        return (
            f"Not detected! {change_detail}. In {display_name}, adjacent weights are 1 and 3, "
            f"so swapping digits '{a}' and '{b}' (which differ by 5) changes the weighted sum "
            f"by 2 × 5 = 10, leaving the remainder mod 10 unchanged!"
        )
    if mistake_key == "adjacent_swap" and format_key == "luhn" and swapped_pair:
        a, b = swapped_pair
        return (
            f"Not detected! {change_detail}. This is a classic Luhn blind spot: swapping '0' and '9' "
            f"leaves the Luhn sum unchanged (0 + 9 = 9 and 9 + 0 = 9), so {a}{b} and {b}{a} produce "
            f"the exact same check result."
        )
    if mistake_key in ("missing_digit", "extra_digit") and format_key == "luhn":
        return (
            f"Not detected! {change_detail}. Because Luhn supports variable-length numbers, "
            f"the modified number happened by coincidence to still satisfy the Mod-10 sum."
        )
    return (
        f"Not detected! {change_detail}. The modified sample still passed the {display_name} check."
    )


def simulate_error(
    number: object,
    fmt: object,
    mistake_type: object,
    position: object = None,
    new_digit: object = None,
) -> dict:
    """Create a controlled typing mistake on a valid sample and test whether it is detected."""
    format_key = normalize_format(fmt if isinstance(fmt, str) else None)
    if not format_key:
        return {
            "success": False,
            "status": "unsupported_format",
            "message": "Unsupported format. Please choose EAN-13, UPC-A, or Luhn.",
        }

    mistake_key = str(mistake_type or "").strip().lower()
    if mistake_key not in MISTAKE_TYPES:
        return {
            "success": False,
            "status": "unsupported_mistake",
            "message": (
                "Unsupported mistake type. Choose single_digit_change, "
                "adjacent_swap, missing_digit, or extra_digit."
            ),
        }

    cleaned = clean_input(number)
    original_result = _validate_for_format(cleaned, format_key)
    if not original_result.get("valid"):
        return {
            "success": False,
            "status": original_result.get("status", "invalid_starting_sample"),
            "format": format_display_name(format_key),
            "format_key": format_key,
            "mistake_type": mistake_key,
            "mistake_label": MISTAKE_TYPES[mistake_key],
            "original_number": cleaned,
            "original_validation": original_result,
            "message": (
                "Start with a valid sample number before simulating a mistake. "
                + original_result.get("message", "")
            ),
        }

    pos_1based, pos_err = _parse_optional_position(position)
    if pos_err:
        return {
            "success": False,
            "status": "invalid_position",
            "format": format_display_name(format_key),
            "format_key": format_key,
            "message": pos_err,
        }

    n = len(cleaned)
    swapped_pair: tuple[str, str] | None = None

    if mistake_key == "single_digit_change":
        idx = (pos_1based - 1) if pos_1based is not None else max(0, n // 2 - 1)
        if not (0 <= idx < n):
            return {
                "success": False,
                "status": "invalid_position",
                "message": f"Position must be between 1 and {n} for this {n}-digit sample.",
            }
        old_digit = cleaned[idx]
        if new_digit is not None and str(new_digit).strip() != "":
            nd = str(new_digit).strip()
            if len(nd) != 1 or not nd.isdigit():
                return {
                    "success": False,
                    "status": "invalid_new_digit",
                    "message": "Replacement digit must be a single digit from 0 to 9.",
                }
            if nd == old_digit:
                return {
                    "success": False,
                    "status": "no_change",
                    "message": f"Digit at position {idx + 1} is already {old_digit}; choose a different digit.",
                }
            replacement = nd
        else:
            replacement = str((int(old_digit) + 1) % 10)

        mutated = cleaned[:idx] + replacement + cleaned[idx + 1:]
        change_detail = f"Changed digit #{idx + 1} from '{old_digit}' to '{replacement}'"

    elif mistake_key == "adjacent_swap":
        if pos_1based is not None:
            idx = pos_1based - 1
            if not (0 <= idx < n - 1):
                return {
                    "success": False,
                    "status": "invalid_position",
                    "message": f"Swap position must be between 1 and {n - 1} for this {n}-digit sample.",
                }
            if cleaned[idx] == cleaned[idx + 1]:
                return {
                    "success": False,
                    "status": "no_change",
                    "message": (
                        f"Digits at positions {idx + 1} and {idx + 2} are both '{cleaned[idx]}', "
                        "so swapping them would not alter the number. Pick another position."
                    ),
                }
        else:
            # Find a pair of distinct adjacent digits near the middle first, or anywhere.
            candidate_indices = list(range(max(0, n // 2 - 1), n - 1)) + list(range(0, max(0, n // 2 - 1)))
            idx = next((i for i in candidate_indices if cleaned[i] != cleaned[i + 1]), -1)
            if idx == -1:
                return {
                    "success": False,
                    "status": "no_change",
                    "message": "All digits in this sample are identical, so no distinct adjacent swap is possible.",
                }

        a, b = cleaned[idx], cleaned[idx + 1]
        swapped_pair = (a, b)
        mutated = cleaned[:idx] + b + a + cleaned[idx + 2:]
        change_detail = f"Swapped adjacent digits at positions {idx + 1} and {idx + 2} ('{a}{b}' -> '{b}{a}')"

    elif mistake_key == "missing_digit":
        idx = (pos_1based - 1) if pos_1based is not None else max(0, n // 2 - 1)
        if not (0 <= idx < n):
            return {
                "success": False,
                "status": "invalid_position",
                "message": f"Position must be between 1 and {n} for this {n}-digit sample.",
            }
        removed = cleaned[idx]
        mutated = cleaned[:idx] + cleaned[idx + 1:]
        change_detail = f"Removed digit #{idx + 1} ('{removed}'), reducing length from {n} to {len(mutated)}"

    else:  # extra_digit
        idx = (pos_1based - 1) if pos_1based is not None else max(0, n // 2)
        if not (0 <= idx <= n):
            return {
                "success": False,
                "status": "invalid_position",
                "message": f"Insert position must be between 1 and {n + 1} for this {n}-digit sample.",
            }
        if new_digit is not None and str(new_digit).strip() != "":
            nd = str(new_digit).strip()
            if len(nd) != 1 or not nd.isdigit():
                return {
                    "success": False,
                    "status": "invalid_new_digit",
                    "message": "Extra digit must be a single digit from 0 to 9.",
                }
            inserted = nd
        else:
            ref_digit = int(cleaned[min(idx, n - 1)])
            inserted = str((ref_digit + 1) % 10)
        mutated = cleaned[:idx] + inserted + cleaned[idx:]
        change_detail = f"Inserted extra digit '{inserted}' at position {idx + 1}, increasing length from {n} to {len(mutated)}"

    mutated_result = _validate_for_format(mutated, format_key)
    detected = not bool(mutated_result.get("valid"))
    explanation = _explain_outcome(
        format_key=format_key,
        mistake_key=mistake_key,
        detected=detected,
        change_detail=change_detail,
        mutated_result=mutated_result,
        swapped_pair=swapped_pair,
    )

    return {
        "success": True,
        "status": "simulated",
        "format": format_display_name(format_key),
        "format_key": format_key,
        "mistake_type": mistake_key,
        "mistake_label": MISTAKE_TYPES[mistake_key],
        "original_number": cleaned,
        "mutated_number": mutated,
        "change_detail": change_detail,
        "detected": detected,
        "outcome": "Detected" if detected else "Not Detected",
        "mutated_validation": mutated_result,
        "message": explanation,
    }
