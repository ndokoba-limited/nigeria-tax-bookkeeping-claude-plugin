# Expected report text: synthetic inputs (D6b)

Written by hand by Claude on 2026-10-23, before D6b exists. No script was run. Synthetic data only. Values from `hand/full-computation.md`; each displayed figure is rounded half up (halves away from zero) to the kobo from its own exact value.

## Number formats

- Money: thousands separators, two decimals, no currency sign, a leading "-" for negatives (e.g. `13,240,000.00`, `0.00`, `-0.01`). Section headers say amounts are in naira.
- Reconciliation differences: a leading "+" for positive values (`+0.01`, `-0.01`).
- Rates: whole percentages as `7%`; a third, a half or two thirds as `33⅓%`, `12½%`, `66⅔%`.
- Shares: the fraction as text (`2/5`, `1/3`, `1`).
- Dates: `YYYY-MM-DD`.

## (a) K98 P2, YA 2025: the partner block in the markdown report (exact text)

```
### P2 (share 2/5), YA 2025

| Line | Amount | Rows |
|---|---|---|
| Basis period | 2025-01-01 to 2025-12-31 (s.24(c)) | OL-004, OL-091 |
| Profit share | 13,240,000.00 | OL-001 |
| Balancing charge share | 0.00 | OL-122, OL-128 |
| Allowance share | 233,000.00 | OL-128 |
| Allowances brought forward | 0.00 | OL-123 |
| Allowances due | 233,000.00 | OL-123 |
| Cap on partnership assessable profit | 8,826,666.67 | OL-125 |
| Cap including other income (S26 test) | 9,776,667.17 | OL-125 |
| Allowances deducted | 233,000.00 | OL-125 |
| Allowances carried forward | 0.00 | OL-123 |
| Other income | 1,425,000.75 | input |
| Total income (s.36(1)) | 14,432,000.75 | PITA s.36(1) |
| CRA | 3,086,400.15 | OL-006, OL-007 |
| Chargeable income | 11,345,600.60 | OL-006 |
| Band OL-012: 300,000.00 at 7% | 21,000.00 | OL-012 |
| Band OL-013: 300,000.00 at 11% | 33,000.00 | OL-013 |
| Band OL-014: 500,000.00 at 15% | 75,000.00 | OL-014 |
| Band OL-015: 500,000.00 at 19% | 95,000.00 | OL-015 |
| Band OL-016: 1,600,000.00 at 21% | 336,000.00 | OL-016 |
| Band OL-017: 8,145,600.60 at 24% | 1,954,944.14 | OL-017 |
| Tax payable | 2,514,944.14 | OL-012 to OL-017 |
| Minimum tax (1% of total income) | 144,320.01: not above tax payable, no stop | OL-018 |
```

Rounding of each line from its own exact value: cap 26,480,000/3 = 8,826,666.666... -> 8,826,666.67; cap with other income 29,330,001.50/3 = 9,776,667.1666... -> 9,776,667.17; OL-017 band tax 1,954,944.144 -> 1,954,944.14; tax payable 2,514,944.144 -> 2,514,944.14; minimum tax 144,320.0075 -> 144,320.01. Every other line is exact to the kobo.

## (b) K97 reconciliation block (exact text)

```
## Reconciliation (naira)

Each line is rounded from its own exact value. Difference = rounded partnership total minus the sum of the rounded partner lines; shown only when not zero; nothing is adjusted.

| YA | Line | Sum of rounded partner lines | Rounded total | Difference |
|---|---|---|---|---|
| 2023 | profit_share | 24,000,000.00 | 24,000,000.01 | +0.01 |
| 2023 | total_income | 22,522,500.00 | 22,522,500.01 | +0.01 |
| 2024 | profit_share | 36,000,000.03 | 36,000,000.02 | -0.01 |
| 2024 | total_income | 35,497,500.03 | 35,497,500.02 | -0.01 |
| 2025 | profit_share | 45,000,000.00 | 45,000,000.01 | +0.01 |
| 2025 | charge_share | 320,000.01 | 320,000.00 | -0.01 |
| 2025 | allowance_share | 342,500.01 | 342,500.00 | -0.01 |
| 2025 | total_income | 44,977,500.00 | 44,977,500.01 | +0.01 |
```

Rows are in YA order, then in the order profit_share, charge_share, allowance_share, total_income, tax_payable. No tax_payable row appears (no tax difference in any year). For K99 and K98 the block reads "No differences." in place of the table.

## (c) INCOMPLETE report: K99 run without --assume (stop S12), markdown (exact text)

```
# Income computation: K99 (Kestrel Weaving (synthetic))

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: INCOMPLETE

- Stop: S12
- Reason: allocating allowances and charges by the agreed share is not in the law text (OL-128 OPEN): run with --assume OL-128=agreed-share
- Row or input: OL-128
- Stopped at step: h (allocation to partners)
- Checks passed before the stop: a (structure and unknown keys), b (entity), c (unsupported inputs), d (basis periods), e (years from the commencement year), f (capital allowances), g (part use and disposals)

No tax figures are given.

## Provenance

| Input | Supplied by | Date |
|---|---|---|
| inputs.entity | synthetic | 2026-10-22 |
| inputs.years_of_assessment | synthetic | 2026-10-22 |
| inputs.commencement_date | synthetic | 2026-10-22 |
| inputs.agro_allied_or_manufacturing | synthetic | 2026-10-22 |
| inputs.accounting_periods[1].start | synthetic | 2026-10-22 |
| inputs.accounting_periods[1].end | synthetic | 2026-10-22 |
| inputs.accounting_periods[1].adjusted_profit | synthetic | 2026-10-22 |
| inputs.accounting_periods[2].start | synthetic | 2026-10-22 |
| inputs.accounting_periods[2].end | synthetic | 2026-10-22 |
| inputs.accounting_periods[2].adjusted_profit | synthetic | 2026-10-22 |
| inputs.accounting_periods[3].start | synthetic | 2026-10-22 |
| inputs.accounting_periods[3].end | synthetic | 2026-10-22 |
| inputs.accounting_periods[3].adjusted_profit | synthetic | 2026-10-22 |
| inputs.partners[1].share | synthetic | 2026-10-22 |
| inputs.partners[1].no_other_income | synthetic | 2026-10-22 |
| inputs.partners[1].salary_and_interest_on_capital_nil | synthetic | 2026-10-22 |
| inputs.partners[1].employment_income_at_or_below_minimum_wage | synthetic | 2026-10-22 |
| inputs.partners[2].share | synthetic | 2026-10-22 |
| inputs.partners[2].no_other_income | synthetic | 2026-10-22 |
| inputs.partners[2].salary_and_interest_on_capital_nil | synthetic | 2026-10-22 |
| inputs.partners[2].employment_income_at_or_below_minimum_wage | synthetic | 2026-10-22 |
| inputs.assets[1].class_row | synthetic | 2026-10-22 |
| inputs.assets[1].cost | synthetic | 2026-10-22 |
| inputs.assets[1].date_incurred | synthetic | 2026-10-22 |
| inputs.assets[1].date_first_used | synthetic | 2026-10-22 |
| inputs.assets[1].business_use_share | synthetic | 2026-10-22 |
| inputs.assets[1].connected_seller | synthetic | 2026-10-22 |
| inputs.assets[1].disposal.disposal_date | synthetic | 2026-10-22 |
| inputs.assets[1].disposal.disposal_value | synthetic | 2026-10-22 |
| inputs.assets[2].class_row | synthetic | 2026-10-22 |
| inputs.assets[2].cost | synthetic | 2026-10-22 |
| inputs.assets[2].date_incurred | synthetic | 2026-10-22 |
| inputs.assets[2].date_first_used | synthetic | 2026-10-22 |
| inputs.assets[2].business_use_share | synthetic | 2026-10-22 |
| inputs.assets[2].connected_seller | synthetic | 2026-10-22 |
| inputs.assets[2].disposal | synthetic | 2026-10-22 |
| inputs.assets[3].class_row | synthetic | 2026-10-22 |
| inputs.assets[3].cost | synthetic | 2026-10-22 |
| inputs.assets[3].date_incurred | synthetic | 2026-10-22 |
| inputs.assets[3].date_first_used | synthetic | 2026-10-22 |
| inputs.assets[3].business_use_share | synthetic | 2026-10-22 |
| inputs.assets[3].connected_seller | synthetic | 2026-10-22 |
| inputs.assets[3].disposal | synthetic | 2026-10-22 |
```

The file ends with a single newline after the last table row. No tax figure, no total and no partial computed line (profit share, allowance, total income, CRA, chargeable income, band or minimum tax) appears anywhere in it; the only digits are the stop code, step letters, row ids, list indexes and provenance dates. The provenance table lists paths, suppliers and dates only, never input values. It is included only when step (a) passed.

## (d) JSON key names and CLI exit codes

Complete run, top-level keys in this order: `status` ("COMPLETE"), `header`, `basis_periods`, `allowances`, `allocation`, `computation`, `totals`, `reconciliation`, `provenance`, `for_the_accountant`.

- `header`: `client_code`, `client_name`, `entity`, `years`, `regime`, `reference_sha256` (file name -> hex), `assumptions`, `tcc_notes`, `notes`, and `as_of` only when `--as-of` is given.
- Money values everywhere: an object `{"text": "13,240,000.00", "exact": "<fraction>"}`, where `exact` is the Python Fraction as text (`"13240000"`, `"314368018/125"`).
- `computation`: list of partners `{code, share, years: [line, ...]}`; each line has `ya`, the money fields `profit_share`, `charge_share`, `allowance_share`, `brought_forward`, `allowances_due`, `cap_a`, `cap_b` (null when exempt), `allowances_deducted`, `carried_forward`, `other_income`, `total_income`, `cra`, `chargeable_income`, `tax_payable`, `bands` (list of `{row, rate, amount_taxed, tax}`), `minimum_tax` (`{rate, amount, binds}`), and `rows` (row ids used, as computed).
- `totals`: YA (as text) -> `adjusted_profit`, `charges`, `allowances`, `other_income`, `total_income`, `tax_payable`.
- `reconciliation`: YA (as text) -> list of `{line, sum_of_rounded_partner_lines, rounded_total, difference}` for non-zero differences only (an empty list when none).
- `provenance`: list of `{path, supplied_by, date}`.
- `for_the_accountant`: `{assumptions_applied: [...], open_rows_relied_on: [{row, status, rule}]}`.

INCOMPLETE run, top-level keys in this order: `status` ("INCOMPLETE"), `client_code`, `client_name`, `stop` (`code`, `reason`, `ref`, `step`, `step_name`, `passed`: list of step letters), `message` ("No tax figures are given."), `provenance` (empty list when step (a) did not pass), and `as_of` only when given.

Exit codes: **0** complete; **3** INCOMPLETE (any StopRun); **1** usage or file error (bad arguments, missing or unreadable input file, invalid JSON, duplicate keys, NaN or Infinity, bad `--as-of` date, missing reference folder). Usage errors print to stderr and never print tax figures.
