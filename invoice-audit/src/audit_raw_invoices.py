"""Audit raw invoice data. Reads the files and reports problems; changes nothing."""
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CENT = Decimal("0.01")


def load_csv(path, missing_markers):
    # Read everything as text. Only the documented markers count as missing.
    return pd.read_csv(path, dtype=str, keep_default_na=False,
                       na_values=missing_markers, encoding="utf-8")


def missing_percentages(df):
    return (df.isna().mean() * 100).round(3).to_dict()


def counts(series):
    result = series.fillna("MISSING").value_counts()
    return {str(k): int(v) for k, v in result.items()}


def to_number(series):
    return pd.to_numeric(series, errors="coerce")


def unreadable_numbers(series):
    return int((series.notna() & to_number(series).isna()).sum())


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def mismatches(reported, first, second, operation, tolerance):
    """Compare a reported amount with one recalculated from two columns."""
    checked = failed = skipped = 0
    for r, a, b in zip(reported, first, second):
        if pd.isna(r) or pd.isna(a) or pd.isna(b):
            skipped += 1
            continue
        checked += 1
        expected = money(operation(Decimal(a), Decimal(b)))
        if abs(Decimal(r) - expected) > tolerance:
            failed += 1
    return {"checked": checked, "failed": failed, "skipped_missing_input": skipped}


def subtotal_check(invoices, lines, tolerance):
    """Compare each header subtotal with the sum of its line totals."""
    headers = invoices.drop_duplicates()  # in memory only; the file is untouched
    conflicting = headers["invoice_id"].duplicated(keep=False)
    totals = {}
    for invoice_id, value in zip(lines["invoice_id"], lines["line_total"]):
        current = totals.get(invoice_id, Decimal("0"))
        if current is None or pd.isna(value):
            totals[invoice_id] = None  # one missing line makes the sum unknown
        else:
            totals[invoice_id] = current + Decimal(value)

    checked = failed = skipped = 0
    for invoice_id, subtotal in zip(headers.loc[~conflicting, "invoice_id"],
                                    headers.loc[~conflicting, "subtotal"]):
        total = totals.get(invoice_id)
        if total is None or pd.isna(subtotal):
            skipped += 1
            continue
        checked += 1
        if abs(Decimal(subtotal) - total) > tolerance:
            failed += 1
    return {"checked": checked, "failed": failed, "skipped_missing_input": skipped,
            "skipped_conflicting_ids": int(headers.loc[conflicting, "invoice_id"].nunique())}


def quantiles(series):
    values = to_number(series).dropna()
    levels = {"p01": .01, "p05": .05, "p50": .50, "p95": .95, "p99": .99}
    return {name: round(float(values.quantile(q, interpolation="linear")), 2)
            if len(values) else None for name, q in levels.items()}


def audit(invoices, lines, config):
    tolerance = Decimal(config["money_tolerance"])
    snapshot = pd.Timestamp(config["snapshot_date"])
    currency = invoices["currency"].str.strip().str.upper()
    vendor = invoices["vendor_id"].str.strip().replace("", pd.NA)
    tax = to_number(invoices["tax_rate"])
    quantity = to_number(lines["quantity"])
    price = to_number(lines["unit_price"])
    invoice_date = pd.to_datetime(invoices["invoice_date"], format="%Y-%m-%d", errors="coerce")
    due_date = pd.to_datetime(invoices["due_date"], format="%Y-%m-%d", errors="coerce")
    ids = invoices["invoice_id"].dropna()

    return {
        "snapshot_date": config["snapshot_date"],
        "row_counts": {"invoices": len(invoices), "line_items": len(lines)},
        "missing_value_percent": {
            "invoices": missing_percentages(invoices),
            "line_items": missing_percentages(lines),
        },
        "unique_vendor_count": int(vendor.nunique()),
        "currency_distribution_raw": counts(invoices["currency"]),
        "currency_distribution_normalized": counts(currency),
        "tax_rate_distribution": counts(invoices["tax_rate"]),
        "total_amount_quantiles": {
            "pooled_data_check_only": quantiles(invoices["total_amount"]),
            "by_currency": {code: quantiles(group) for code, group
                            in invoices["total_amount"].groupby(currency)},
        },
        "issues": {
            "duplicate_invoice_ids_beyond_first": int(ids.duplicated().sum()),
            "exact_duplicate_invoice_rows": int(invoices.duplicated().sum()),
            "missing_vendor_ids": int(vendor.isna().sum()),
            "vendor_ids_with_extra_spaces": int(
                (invoices["vendor_id"].notna()
                 & (invoices["vendor_id"] != invoices["vendor_id"].str.strip())).sum()),
            "currency_codes_needing_normalization": int((invoices["currency"] != currency).sum()),
            "invalid_tax_rates": int(((tax < config["tax_rate_min"])
                                      | (tax > config["tax_rate_max"])).sum()),
            "unreadable_tax_rates": unreadable_numbers(invoices["tax_rate"]),
            "negative_quantities": int((quantity < 0).sum()),
            "zero_quantities": int((quantity == 0).sum()),
            "fractional_quantities": int((quantity.notna() & (quantity % 1 != 0)).sum()),
            "negative_unit_prices": int((price < 0).sum()),
            "future_invoice_dates": int((invoice_date > snapshot).sum()),
            "invalid_invoice_dates": int((invoices["invoice_date"].notna() & invoice_date.isna()).sum()),
            "due_before_invoice_date": int((due_date < invoice_date).sum()),
            "line_items_without_invoice": int((~lines["invoice_id"].isin(ids)).sum()),
            "invoices_without_line_items": int((~ids.drop_duplicates().isin(lines["invoice_id"])).sum()),
        },
        "arithmetic_checks": {
            "line_total": mismatches(lines["line_total"], lines["quantity"], lines["unit_price"],
                                     lambda q, p: q * p, tolerance),
            "tax_amount": mismatches(invoices["tax_amount"], invoices["subtotal"], invoices["tax_rate"],
                                     lambda s, r: s * r, tolerance),
            "total_amount": mismatches(invoices["total_amount"], invoices["subtotal"],
                                       invoices["tax_amount"], lambda s, t: s + t, tolerance),
            "subtotal": subtotal_check(invoices, lines, tolerance),
        },
    }


def main():
    config = json.loads((ROOT / "configs/audit_config.json").read_text(encoding="utf-8"))
    raw = ROOT / "data/raw"
    invoices = load_csv(raw / "invoices.csv", config["missing_markers"])
    lines = load_csv(raw / "line_items.csv", config["missing_markers"])
    output = ROOT / "reports/day1_invoice_audit.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(audit(invoices, lines, config), indent=2), encoding="utf-8")
    print(f"Audit written to {output}")


if __name__ == "__main__":
    main()