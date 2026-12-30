# Data Quality Report: Invoice Audit

## Scope
I audited 50,000 invoices and 150,000 line items against the snapshot date of 22 December 2026. The raw files were not changed.

## Key Issues

| Issue | Count | Business impact | Recommended fix |
|---|---|---|---|
| Duplicate invoice rows | 250 | Possible double payment | Hold and review copies |
| Missing vendor IDs | 505 | Supplier cannot be verified | Require an ID before approval |
| Invalid tax rates | 295 | Incorrect tax reporting | Accept only 0 to 1 |
| Negative quantities | 460 | Distorted totals | Confirm whether these are returns |
| Negative unit prices | 210 | Understated charges | Verify against source invoices |
| Future invoice dates | 195 | Wrong accounting period | Check dates with vendors |
| Line items without invoices | 240 | Charges cannot be traced | Recover missing headers |

## Calculation Errors
Recalculation found mismatches in 1,250 line totals, 820 subtotals, 295 tax amounts and 435 total amounts. These could cause overpayment or underpayment. Affected invoices should be held until the source figures are confirmed.

## Missing and Inconsistent Values
Vendor ID is missing in 1.01% of invoices. Some tax amounts, totals, quantities, prices and line totals are also blank. In addition, 555 currency codes have inconsistent spacing or capitals, and 220 vendor IDs contain extra spaces. Standardising these during cleaning would prevent grouping errors.

## Priorities
First, I would resolve duplicates and calculation errors because they directly affect payments. Next, I would check missing vendors and invalid tax rates. Validation rules at data entry could stop many of these problems recurring.

## Limitations
One record may appear under several issues, so counts should not be added. A flagged record needs investigation and is not necessarily wrong. Amounts in different currencies are not converted, so pooled quantiles are only a data check.