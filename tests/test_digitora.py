"""Automated tests covering Digitora algorithms, simulator edge cases, and Flask APIs."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from backend.barcode_validator import validate_barcode
from backend.card_validator import validate_card
from backend.check_digit import calculate_check_digit
from backend.error_simulator import simulate_error


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


# --- Barcode Validation Tests ---

def test_valid_ean13_sample():
    res = validate_barcode("4006381333931", "ean13")
    assert res["valid"] is True
    assert res["status"] == "valid"
    assert res["expected_check_digit"] == "1"


def test_valid_upca_sample():
    res = validate_barcode("036000291452", "upca")
    assert res["valid"] is True
    assert res["status"] == "valid"
    assert res["expected_check_digit"] == "2"


def test_wrong_barcode_check_digit():
    res = validate_barcode("4006381333939", "ean13")
    assert res["valid"] is False
    assert res["status"] == "invalid_check_digit"
    assert res["expected_check_digit"] == "1"
    assert res["entered_check_digit"] == "9"


def test_wrong_barcode_length():
    res = validate_barcode("400638133393", "ean13")
    assert res["valid"] is False
    assert res["status"] == "wrong_length"
    assert res["expected_length"] == 13
    assert res["actual_length"] == 12


def test_barcode_empty_and_non_digits():
    empty_res = validate_barcode("   ", "upca")
    assert empty_res["valid"] is False
    assert empty_res["status"] == "empty_input"

    alpha_res = validate_barcode("03600029145A", "upca")
    assert alpha_res["valid"] is False
    assert alpha_res["status"] == "invalid_characters"

    symbol_res = validate_barcode("036-000291452", "upca")
    assert symbol_res["valid"] is False
    assert symbol_res["status"] == "invalid_characters"


# --- Luhn / Card Validation Tests ---

def test_valid_and_invalid_luhn_samples():
    valid_res = validate_card("4242424242424242")
    assert valid_res["valid"] is True
    assert valid_res["status"] == "valid"
    assert "does not prove" in valid_res["disclaimer"].lower()

    wiki_valid = validate_card("79927398713")
    assert wiki_valid["valid"] is True

    invalid_res = validate_card("4242424242424243")
    assert invalid_res["valid"] is False
    assert invalid_res["status"] == "invalid_check_digit"
    assert invalid_res["expected_check_digit"] == "2"


def test_luhn_empty_and_non_digits():
    assert validate_card("")["status"] == "empty_input"
    assert validate_card("4242-4242-4242-4242")["status"] == "invalid_characters"
    assert validate_card("4242abcd")["status"] == "invalid_characters"
    assert validate_card("5")["status"] == "wrong_length"


# --- Check-Digit Calculator Tests ---

def test_calculate_check_digits():
    ean = calculate_check_digit("400638133393", "ean13")
    assert ean["success"] is True
    assert ean["check_digit"] == "1"
    assert ean["full_number"] == "4006381333931"

    upc = calculate_check_digit("03600029145", "upca")
    assert upc["success"] is True
    assert upc["check_digit"] == "2"
    assert upc["full_number"] == "036000291452"

    luhn = calculate_check_digit("7992739871", "luhn")
    assert luhn["success"] is True
    assert luhn["check_digit"] == "3"
    assert luhn["full_number"] == "79927398713"


def test_calculate_invalid_inputs():
    assert calculate_check_digit("", "ean13")["status"] == "empty_input"
    assert calculate_check_digit("4006381333931", "ean13")["status"] == "wrong_length"
    assert calculate_check_digit("abc", "upca")["status"] == "invalid_characters"


# --- Error Simulator Tests (including mathematical blind spots!) ---

def test_simulator_detects_single_digit_change_and_length_errors():
    single = simulate_error("4006381333931", "ean13", "single_digit_change", position=1, new_digit="5")
    assert single["success"] is True
    assert single["detected"] is True
    assert single["mutated_number"] == "5006381333931"

    missing = simulate_error("036000291452", "upca", "missing_digit", position=3)
    assert missing["success"] is True
    assert missing["detected"] is True
    assert missing["mutated_validation"]["status"] == "wrong_length"

    extra = simulate_error("036000291452", "upca", "extra_digit", position=3, new_digit="7")
    assert extra["success"] is True
    assert extra["detected"] is True
    assert extra["mutated_validation"]["status"] == "wrong_length"


def test_simulator_reports_actual_undetected_blind_spots():
    # EAN-13 adjacent swap where |a - b| == 5 (digits '0' and '5' at positions 1 and 2) is NOT detected!
    # 050000000000 -> weighted sum: 0*1 + 5*3 = 15 -> check digit 5 -> 0500000000005
    ean_swap_blindspot = simulate_error("0500000000005", "ean13", "adjacent_swap", position=1)
    assert ean_swap_blindspot["success"] is True
    assert ean_swap_blindspot["mutated_number"] == "5000000000005"
    assert ean_swap_blindspot["detected"] is False
    assert ean_swap_blindspot["outcome"] == "Not Detected"

    # Luhn adjacent swap of '0' and '9' is NOT detected!
    # Check digit for 409242424242424: let's verify valid Luhn number with 09
    calc = calculate_check_digit("409242424242424", "luhn")
    valid_luhn_with_09 = calc["full_number"]
    luhn_swap_blindspot = simulate_error(valid_luhn_with_09, "luhn", "adjacent_swap", position=2)
    assert luhn_swap_blindspot["success"] is True
    assert luhn_swap_blindspot["detected"] is False
    assert luhn_swap_blindspot["outcome"] == "Not Detected"


def test_simulator_requires_valid_starting_sample():
    res = simulate_error("4006381333939", "ean13", "single_digit_change")
    assert res["success"] is False
    assert res["status"] == "invalid_check_digit"


# --- Flask API Endpoint Tests ---

def test_api_endpoints(client):
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"

    barcode = client.post("/api/validate/barcode", json={"number": "4006381333931", "format": "ean13"})
    assert barcode.status_code == 200
    b_data = barcode.get_json()
    assert b_data["valid"] is True
    assert b_data["report"]["outcome"] == "Valid"

    card = client.post("/api/validate/card", json={"number": "4242424242424242"})
    assert card.status_code == 200
    c_data = card.get_json()
    assert c_data["valid"] is True
    assert c_data["report"]["sample"] == "4242********4242"

    calc = client.post("/api/calculate", json={"number": "03600029145", "format": "upca"})
    assert calc.status_code == 200
    assert calc.get_json()["check_digit"] == "2"

    sim = client.post("/api/simulate", json={
        "number": "4006381333931",
        "format": "ean13",
        "mistake_type": "adjacent_swap",
    })
    assert sim.status_code == 200
    assert sim.get_json()["success"] is True

    for route in [
        "/",
        "/barcode.html",
        "/card.html",
        "/calculator.html",
        "/simulator.html",
        "/reports.html",
        "/about.html",
        "/css/style.css",
        "/js/common.js",
        "/js/home.js",
        "/js/barcode.js",
        "/js/card.js",
        "/js/calculator.js",
        "/js/simulator.js",
        "/js/reports.js",
    ]:
        resp = client.get(route)
        assert resp.status_code == 200, f"Expected 200 for {route}, got {resp.status_code}"

    home = client.get("/")
    assert b"Digitora" in home.data
