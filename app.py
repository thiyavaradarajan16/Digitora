"""Digitora Flask application serving the frontend lab and JSON validation APIs."""

from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from backend.barcode_validator import validate_barcode
from backend.card_validator import validate_card
from backend.check_digit import calculate_check_digit
from backend.error_simulator import simulate_error
from backend.report_generator import build_validation_report


BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR / "frontend"

PAGE_FILES = {
    "": "index.html",
    "index.html": "index.html",
    "barcode": "barcode.html",
    "barcode.html": "barcode.html",
    "card": "card.html",
    "card.html": "card.html",
    "calculator": "calculator.html",
    "calculator.html": "calculator.html",
    "simulator": "simulator.html",
    "simulator.html": "simulator.html",
    "reports": "reports.html",
    "reports.html": "reports.html",
    "about": "about.html",
    "about.html": "about.html",
}


def create_app() -> Flask:
    """Create and configure the Digitora Flask application."""
    app = Flask(__name__, static_folder=None)

    @app.get("/")
    def home():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<page>")
    def serve_page(page: str):
        filename = PAGE_FILES.get(page)
        if not filename:
            return jsonify({"error": "Page not found."}), 404
        return send_from_directory(FRONTEND_DIR, filename)

    @app.get("/css/<path:filename>")
    def serve_css(filename: str):
        return send_from_directory(FRONTEND_DIR / "css", filename)

    @app.get("/js/<path:filename>")
    def serve_js(filename: str):
        return send_from_directory(FRONTEND_DIR / "js", filename)

    @app.get("/api/health")
    def health():
        return jsonify({
            "status": "ok",
            "service": "Digitora",
            "version": "1.0",
        })

    @app.post("/api/validate/barcode")
    def api_validate_barcode():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"valid": False, "status": "invalid_request", "message": "Expected a JSON object."}), 400

        number = data.get("number", "")
        fmt = data.get("format", "ean13")
        result = validate_barcode(number, fmt)

        if result.get("input"):
            result["report"] = build_validation_report(
                test_type="Barcode Validator",
                format_name=result.get("format", str(fmt)),
                format_key=result.get("format_key", ""),
                sample_number=result["input"],
                outcome="Valid" if result.get("valid") else "Invalid",
                summary=result.get("message", ""),
            )
        return jsonify(result)

    @app.post("/api/validate/card")
    def api_validate_card():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"valid": False, "status": "invalid_request", "message": "Expected a JSON object."}), 400

        number = data.get("number", "")
        result = validate_card(number)

        if result.get("input"):
            result["report"] = build_validation_report(
                test_type="Card Validator",
                format_name="Luhn",
                format_key="luhn",
                sample_number=result["input"],
                outcome="Valid" if result.get("valid") else "Invalid",
                summary=result.get("message", ""),
            )
        return jsonify(result)

    @app.post("/api/calculate")
    def api_calculate():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"success": False, "status": "invalid_request", "message": "Expected a JSON object."}), 400

        number = data.get("number", "")
        fmt = data.get("format", "ean13")
        result = calculate_check_digit(number, fmt)

        if result.get("success"):
            result["report"] = build_validation_report(
                test_type="Check-Digit Calculator",
                format_name=result["format"],
                format_key=result["format_key"],
                sample_number=result["full_number"],
                outcome="Calculated",
                summary=result["message"],
            )
        return jsonify(result)

    @app.post("/api/simulate")
    def api_simulate():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({"success": False, "status": "invalid_request", "message": "Expected a JSON object."}), 400

        number = data.get("number", "")
        fmt = data.get("format", "ean13")
        mistake_type = data.get("mistake_type", "single_digit_change")
        position = data.get("position")
        new_digit = data.get("new_digit")

        result = simulate_error(
            number=number,
            fmt=fmt,
            mistake_type=mistake_type,
            position=position,
            new_digit=new_digit,
        )

        if result.get("success"):
            result["report"] = build_validation_report(
                test_type="Error Simulator",
                format_name=result["format"],
                format_key=result["format_key"],
                sample_number=result["original_number"],
                mutated_sample=result["mutated_number"],
                mistake_type=result["mistake_label"],
                outcome=result["outcome"],
                detected=result["detected"],
                summary=result["message"],
            )
        return jsonify(result)

    return app


app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5051"))
    app.run(host="127.0.0.1", port=port, debug=False)
