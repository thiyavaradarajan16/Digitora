# Digitora — Smart Barcode & Card Number Validator Lab

Digitora is an educational full-stack web application built with **HTML5, CSS3, JavaScript, Python, and Flask**. It demonstrates how check digits help catch common typing mistakes in **EAN-13**, **UPC-A**, and **Luhn (Mod-10)** sample numbers — and where mathematical blind spots allow certain mistakes to slip through.

> **Safety & Project Limits:** Digitora is an educational tool only. It does not connect to banks, payment networks, identity databases, or barcode registries. A passing checksum only verifies mathematical formatting; use sample numbers only and never enter real card numbers, CVVs, PINs, or passwords.

## Features

- **Home Dashboard (`index.html`)**: Overview, live backend health indicator, core workflow guide, and navigation.
- **Barcode Validator (`barcode.html`)**: Validates 13-digit EAN-13 and 12-digit UPC-A sample barcodes with step-by-step weighted sum breakdown.
- **Card Number Validator (`card.html`)**: Runs the Luhn (Mod-10) algorithm on safe test numbers with clear disclaimers.
- **Check-Digit Calculator (`calculator.html`)**: Calculates the expected check digit for partial EAN-13, UPC-A, and Luhn numbers with one-click clipboard copy.
- **Error Simulator (`simulator.html`)**: Applies single-digit changes, adjacent digit swaps, missing digits, and extra digits to valid samples and reports the *actual* validator outcome (including real blind spots like `0↔5` swaps in EAN-13/UPC-A and `0↔9` swaps in Luhn).
- **Validation Reports (`reports.html`)**: Session-scoped history log with tool filters, summary counters, masked Luhn samples, and a Clear History control.
- **About & Algorithms (`about.html`)**: Algorithm comparison table and educational guide.

## Project Structure

```text
Digitora/
├── app.py
├── requirements.txt
├── README.md
├── backend/
│   ├── __init__.py
│   ├── barcode_validator.py
│   ├── card_validator.py
│   ├── check_digit.py
│   ├── error_simulator.py
│   └── report_generator.py
├── frontend/
│   ├── index.html
│   ├── barcode.html
│   ├── card.html
│   ├── calculator.html
│   ├── simulator.html
│   ├── reports.html
│   ├── about.html
│   ├── css/style.css
│   └── js/
│       ├── common.js
│       ├── home.js
│       ├── barcode.js
│       ├── card.js
│       ├── calculator.js
│       ├── simulator.js
│       └── reports.js
└── tests/
    └── test_digitora.py
```

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Check whether the Flask backend is running |
| `POST` | `/api/validate/barcode` | Validate an EAN-13 or UPC-A sample barcode |
| `POST` | `/api/validate/card` | Run Luhn check on a sample test number |
| `POST` | `/api/calculate` | Calculate the check digit for a payload |
| `POST` | `/api/simulate` | Simulate a typing mistake and report actual detection |

## Setup & Running Locally

```bash
cd Digitora
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

By default, the server starts at `http://127.0.0.1:5050` (override with the `PORT` environment variable).

## Running Automated Tests

```bash
cd Digitora
.venv/bin/pytest -v tests/test_digitora.py
```
