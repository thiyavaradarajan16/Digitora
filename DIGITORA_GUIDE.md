# Digitora: Run Guide and Validator Explanations

Digitora is an educational web app built with Flask, Python, HTML, CSS, and JavaScript. Flask serves the site and performs checksum calculations. The browser sends sample inputs to Flask's JSON endpoints and displays the results. It does not connect to banks, payment networks, barcode registries, or identity databases.

## Start the app

Open a terminal in the folder containing `app.py` and `requirements.txt`.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python app.py
```

### Windows PowerShell

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

When Flask reports that it is running, visit **http://127.0.0.1:5050**. Leave the terminal open while using the site. Press **Ctrl+C** in that terminal to stop it. If port 5050 is busy, set a different port before starting: `PORT=5053 python app.py` on macOS/Linux, or `$env:PORT=5053; python app.py` in PowerShell. Then visit `http://127.0.0.1:5053`.

The home page shows the backend status. You can also open `/api/health` on the same host and port; a running backend returns JSON with `"status":"ok"`.

## How the checks work

A check digit is a final digit derived mathematically from the preceding digits. It catches many common input mistakes, but does not establish that a number is issued, assigned, genuine, active, or usable. Use sample values only. Never enter a real card number, CVV, PIN, or password.

### EAN-13 barcode

Enter exactly 13 digits. The first 12 are the payload; the last digit is checked. Starting at the left, multiply payload digits by alternating weights **1, 3, 1, 3, ...** and add the products. The expected check digit is `(10 - (sum mod 10)) mod 10`. For example, payload `400638133393` produces check digit `1`, so `4006381333931` passes. The result page can show each digit's contribution.

### UPC-A barcode

Enter exactly 12 digits: 11 payload digits and one check digit. Starting at the left, weights alternate **3, 1, 3, 1, ...**. Add the weighted values and use the same Mod-10 formula. Payload `03600029145` produces check digit `2`, so `036000291452` passes. The fixed length catches missing and extra digits before checksum comparison.

### Luhn (Mod-10)

The card validator accepts 2–19 digits; typical sample card-like values have 13–19. The last digit is the check digit. To calculate it from the payload, start at the payload's rightmost digit and move left, doubling every other digit starting with that rightmost payload digit. Subtract 9 from doubled values above 9, add the contributions, then use `(10 - (sum mod 10)) mod 10` to get the expected final digit. For example, payload `7992739871` produces `3`, so `79927398713` passes. Luhn is a typo check only; it does not prove a card is authentic or active. Because Luhn allows variable lengths, a changed-length value may occasionally still pass.

### Check-digit calculator

Enter a payload without its final digit. EAN-13 requires 12 payload digits, UPC-A requires 11, and Luhn accepts 1–18. The calculator returns the digit to append, the completed sample, and the calculation breakdown. It does not look up whether a number is assigned in the real world.

### Error simulator

Start with a valid sample, then choose a single-digit change, adjacent swap, missing digit, or extra digit. Digitora runs the regular validator on the altered value and reports whether it passes. EAN-13 and UPC-A reject missing or extra digits because their lengths are fixed. Luhn's flexible length means a changed-length value can pass by coincidence. Checksums also have blind spots: certain adjacent EAN-13/UPC-A digits that differ by 5 can swap without changing the Mod-10 remainder, and a Luhn `0`/`9` adjacent swap can also go undetected.

## Pages, reports, and implementation

- Home: links to tools and checks backend health.
- Barcode Validator: validates EAN-13 and UPC-A samples.
- Card Validator: checks sample numbers with Luhn.
- Calculator: calculates a missing final digit.
- Error Simulator: demonstrates detected and missed typing errors.
- Reports: shows results from the current browser tab. History uses `sessionStorage`, keeps at most 100 entries, and can be cleared; Luhn values are masked in report records.
- About: compares the algorithms and their limits.

Flask serves HTML, CSS, and JavaScript from `frontend/`. JavaScript calls `/api/health`, `/api/validate/barcode`, `/api/validate/card`, `/api/calculate`, and `/api/simulate`. Python implementations are in `backend/`.

## Automated checks

After installing requirements, run:

```bash
.venv/bin/pytest -v tests/test_digitora.py
```

On Windows, run `.venv\Scripts\pytest.exe -v tests\test_digitora.py`.
