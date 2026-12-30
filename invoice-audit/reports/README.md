# Invoice Audit

Audits raw invoice and line-item data for quality problems and writes the results to JSON. It does not clean or change the data.

## Project Structure
- `src/`: audit script
- `tests/`: unit tests
- `configs/`: audit settings
- `data/raw/`: input CSVs (not committed)
- `data/quarantine/`: reserved for rejected records
- `reports/`: JSON results and written report

## Installation
Requires Git and Python 3.13. Commands are for Windows PowerShell.

```powershell
git clone https://github.com/m-affan-ai/septaneuron-ai-ml-internship.git
cd septaneuron-ai-ml-internship\invoice-audit
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Dataset Setup
Extract `Invoice_Audit_Interns.zip` and copy `invoices.csv` and `line_items.csv` into `data/raw/`.

## Run
```powershell
python src/audit_raw_invoices.py
python -m pytest
```
Results are saved to `reports/day1_invoice_audit.json`.

## Key Findings
- 250 duplicate invoice rows
- 505 missing vendor IDs
- 295 invalid tax rates
- 1,250 line-total mismatches

See [the full report](reports/data_quality_report.md).

## Assumptions
- Future dates are those after the snapshot date, 2026-12-22.
- Valid tax rates range from 0 to 1.
- Empty values and `N/A` are treated as missing.
- Money differences above 0.01 are flagged.
- Currencies are not converted.