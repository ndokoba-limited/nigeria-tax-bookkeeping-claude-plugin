# Hand calculation: TCC working table per partner, with the partnership annex (5e oracle)

Calculated by hand by Claude on 2026-10-23, before any script exists for 5e and before any script has run on the tcc inputs. Synthetic data only: invented payments, fake TINs and fake references. Tax figures come from `evals/income-computation/hand/full-computation.md` (5d, accepted).

## Rules applied (Anthony's 5e decisions and changes, 2026-10-23)

- Table per partner. The partnership annex is "not a TCC figure".
- Columns: total profits (NTAA-054, read as total income, PITA s.36(1); accountant to confirm), chargeable income (OL-044, NTAA-054), tax payable, tax paid, tax outstanding or nil, overpaid, TIN (OL-044). Both column sets shown until the accountant rules.
- Kobo rule: tax payable = the report's exact value rounded half up to the kobo. Paid is in kobo (sum of the partner's payments for the YA, direct and deducted at source). Outstanding = payable minus paid if above zero, else "nil". Overpaid = paid minus payable if above zero, else "nil". Both are differences of kobo values; "nil" means a zero kobo difference.
- Tax deducted at source counts as paid (OL-046; NTAA-056), with its credit note reference.
- Application year 2026: the 3 preceding years are YA 2023, 2024, 2025 (OL-042, OL-043; NTAA-053).
- Total profits and chargeable income are shown rounded half up from the report's exact values.

## Input design used by these figures (E1 builds the files to match)

Per fixture: `client_code`, `application_year` 2026, `partners` (code, TIN, withheld_not_remitted false), `payments` (partner code, YA, kind, amount, date paid, evidence reference, and a credit note reference for tax deducted at source), and an `evidence` index (one entry per reference). Every reference is used once.

TINs (fake, cannot be real): K99 P1 SYNTH-TIN-0001, P2 SYNTH-TIN-0002; K98 P1 SYNTH-TIN-0003, P2 SYNTH-TIN-0004; K97 P1 SYNTH-TIN-0005, P2 SYNTH-TIN-0006, P3 SYNTH-TIN-0007.

## K99 (P1 1/2, P2 1/2)

Payments:

| Partner | YA | Kind | Amount | Date paid | Evidence | Credit note |
|---|---|---|---|---|---|---|
| P1 | 2023 | direct | 1,368,560.00 | 2024-03-28 | SYNTH-RCPT-9901 | |
| P1 | 2024 | direct | 2,000,000.00 | 2025-03-28 | SYNTH-RCPT-9902 | |
| P2 | 2023 | deducted at source | 100,000.00 | 2023-09-30 | SYNTH-RCPT-9903 | SYNTH-CN-9901 |
| P2 | 2023 | direct | 1,268,560.00 | 2024-03-28 | SYNTH-RCPT-9904 | |
| P2 | 2024 | direct | 2,300,000.00 | 2025-03-28 | SYNTH-RCPT-9905 | |
| P2 | 2025 | direct | 2,776,640.00 | 2026-03-30 | SYNTH-RCPT-9906 | |

P1 has no payment for YA 2025.

Table, P1 (TIN SYNTH-TIN-0001):

| YA | Total profits | Chargeable income | Tax payable (exact -> kobo) | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 8,461,250.00 | 6,569,000.00 | 1,368,560 -> 1,368,560.00 | 1,368,560.00 | 1,368,560.00 - 1,368,560.00 = 0: **nil** | nil |
| 2024 | 12,930,000.00 | 10,144,000.00 | 2,226,560 -> 2,226,560.00 | 2,000,000.00 | 2,226,560.00 - 2,000,000.00 = **226,560.00** | nil |
| 2025 | 15,795,000.00 | 12,436,000.00 | 2,776,640 -> 2,776,640.00 | 0.00 (no payment) | **2,776,640.00** | nil |

Table, P2 (TIN SYNTH-TIN-0002):

| YA | Total profits | Chargeable income | Tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 8,461,250.00 | 6,569,000.00 | 1,368,560.00 | 100,000.00 + 1,268,560.00 = 1,368,560.00 | **nil** | nil |
| 2024 | 12,930,000.00 | 10,144,000.00 | 2,226,560.00 | 2,300,000.00 | nil | 2,300,000.00 - 2,226,560.00 = **73,440.00** |
| 2025 | 15,795,000.00 | 12,436,000.00 | 2,776,640.00 | 2,776,640.00 | **nil** | nil |

Annex (partnership, not a TCC figure). Adjusted profit and total income from the report totals; tax payable total = the report's exact total rounded; partner sums are sums of the partner kobo lines:

| YA | Adjusted profit | Total income | Tax payable (total, rounded) | Sum of partners' tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|---|
| 2023 | 18,500,000.00 | 16,922,500.00 | 2,737,120.00 | 1,368,560.00 x 2 = 2,737,120.00 | 1,368,560.00 + 1,368,560.00 = 2,737,120.00 | 0 + 0 = 0.00 | 0.00 |
| 2024 | 26,400,000.00 | 25,860,000.00 | 4,453,120.00 | 4,453,120.00 | 2,000,000.00 + 2,300,000.00 = 4,300,000.00 | 226,560.00 + 0 = 226,560.00 | 0 + 73,440.00 = 73,440.00 |
| 2025 | 31,750,000.00 | 31,590,000.00 | 5,553,280.00 | 5,553,280.00 | 0 + 2,776,640.00 = 2,776,640.00 | 2,776,640.00 + 0 = 2,776,640.00 | 0.00 |

Outstanding and overpaid are summed per partner, never netted across partners (P1 owing does not cancel P2's overpayment).

## K98 (P1 3/5, P2 2/5 with other income)

Payments:

| Partner | YA | Kind | Amount | Date paid | Evidence | Credit note |
|---|---|---|---|---|---|---|
| P1 | 2023 | direct | 972,320.00 | 2024-03-28 | SYNTH-RCPT-9801 | |
| P1 | 2024 | direct | 2,991,200.00 | 2025-03-28 | SYNTH-RCPT-9802 | |
| P1 | 2025 | direct | 3,000,000.00 | 2026-03-30 | SYNTH-RCPT-9803 | |
| P2 | 2024 | deducted at source | 50,000.50 | 2024-06-30 | SYNTH-RCPT-9804 | SYNTH-CN-9801 |
| P2 | 2024 | direct | 2,117,999.50 | 2025-03-28 | SYNTH-RCPT-9805 | |
| P2 | 2025 | direct | 2,514,944.14 | 2026-03-30 | SYNTH-RCPT-9806 | |

P2 has no payment for YA 2023.

Table, P1 (TIN SYNTH-TIN-0003):

| YA | Total profits | Chargeable income | Tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 6,397,500.00 | 4,918,000.00 | 972,320.00 | 972,320.00 | **nil** | nil |
| 2024 | 16,912,500.00 | 13,330,000.00 | 2,991,200.00 | 2,991,200.00 | **nil** | nil |
| 2025 | 19,510,500.00 | 15,408,400.00 | 3,490,016.00 | 3,000,000.00 | 3,490,016.00 - 3,000,000.00 = **490,016.00** | nil |

Table, P2 (TIN SYNTH-TIN-0004):

| YA | Total profits | Chargeable income | Tax payable (exact -> kobo) | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 5,465,000.00 | 4,172,000.00 | 793,280 -> 793,280.00 | 0.00 (no payment) | **793,280.00** | nil |
| 2024 | 12,625,000.00 | 9,900,000.00 | 2,168,000 -> 2,168,000.00 | 50,000.50 + 2,117,999.50 = 2,168,000.00 | **nil** | nil |
| 2025 | 14,432,000.75 | 11,345,600.60 | 2,514,944.144 -> **2,514,944.14** (0.004 is below half a kobo) | 2,514,944.14 | 2,514,944.14 - 2,514,944.14 = **nil** | nil |

The YA 2025 line is the kobo-rule case: against the exact value 2,514,944.144, the payment would leave 0.004 unpaid; on the kobo rule the difference is zero, so "nil".

Annex (not a TCC figure):

| YA | Adjusted profit | Total income | Tax payable (total, rounded) | Sum of partners' tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|---|
| 2023 | 12,300,000.00 | 11,862,500.00 | 1,765,600.00 | 972,320.00 + 793,280.00 = 1,765,600.00 | 972,320.00 + 0 = 972,320.00 | 0 + 793,280.00 = 793,280.00 | 0.00 |
| 2024 | 28,750,000.00 | 29,537,500.00 | 5,159,200.00 | 2,991,200.00 + 2,168,000.00 = 5,159,200.00 | 2,991,200.00 + 2,168,000.00 = 5,159,200.00 | 0.00 | 0.00 |
| 2025 | 33,100,000.00 | 33,942,500.75 | 6,004,960.144 -> 6,004,960.14 | 3,490,016.00 + 2,514,944.14 = 6,004,960.14 | 3,000,000.00 + 2,514,944.14 = 5,514,944.14 | 490,016.00 + 0 = 490,016.00 | 0.00 |

## K97 (P1, P2, P3 each 1/3)

Payments:

| Partner | YA | Kind | Amount | Date paid | Evidence | Credit note |
|---|---|---|---|---|---|---|
| P1 | 2023 | direct | 1,185,440.00 | 2024-03-28 | SYNTH-RCPT-9701 | |
| P1 | 2024 | direct | 2,015,840.01 | 2025-03-28 | SYNTH-RCPT-9702 | |
| P2 | 2023 | direct | 1,185,439.99 | 2024-03-28 | SYNTH-RCPT-9703 | |
| P2 | 2024 | direct | 2,015,840.00 | 2025-03-28 | SYNTH-RCPT-9704 | |
| P2 | 2025 | deducted at source | 22,560.00 | 2025-08-31 | SYNTH-RCPT-9705 | SYNTH-CN-9701 |
| P2 | 2025 | direct | 2,600,000.00 | 2026-03-30 | SYNTH-RCPT-9706 | |

P1 has no payment for YA 2025. P3 has no payment in any year.

Tax payable, each partner (from `full-computation.md`), exact to kobo:
- YA 2023: 1,185,440 + 2/3125 = 1,185,440.00064 -> **1,185,440.00** (0.00064 is below half a kobo).
- YA 2024: 2,015,840 + 4/3125 = 2,015,840.00128 -> **2,015,840.00**.
- YA 2025: 2,622,560 + 2/3125 = 2,622,560.00064 -> **2,622,560.00**.

Total profits and chargeable income, each partner, exact to kobo:
- YA 2023: total income 7,507,500 + 1/300 = 7,507,500.00333 -> 7,507,500.00; chargeable 5,806,000 + 1/375 = 5,806,000.00267 -> 5,806,000.00.
- YA 2024: total income 11,832,500 + 1/150 = 11,832,500.00667 -> **11,832,500.01**; chargeable 9,266,000 + 2/375 = 9,266,000.00533 -> **9,266,000.01**.
- YA 2025: total income 14,992,500 + 1/300 -> 14,992,500.00; chargeable 11,794,000 + 1/375 -> 11,794,000.00.

Table, P1 (TIN SYNTH-TIN-0005):

| YA | Total profits | Chargeable income | Tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 7,507,500.00 | 5,806,000.00 | 1,185,440.00 | 1,185,440.00 | 1,185,440.00 - 1,185,440.00 = **nil** (not 0.00064: the kobo rule) | nil |
| 2024 | 11,832,500.01 | 9,266,000.01 | 2,015,840.00 | 2,015,840.01 | nil | 2,015,840.01 - 2,015,840.00 = **0.01** |
| 2025 | 14,992,500.00 | 11,794,000.00 | 2,622,560.00 | 0.00 (no payment) | **2,622,560.00** | nil |

Table, P2 (TIN SYNTH-TIN-0006):

| YA | Total profits | Chargeable income | Tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 7,507,500.00 | 5,806,000.00 | 1,185,440.00 | 1,185,439.99 | 1,185,440.00 - 1,185,439.99 = **0.01** | nil |
| 2024 | 11,832,500.01 | 9,266,000.01 | 2,015,840.00 | 2,015,840.00 | **nil** | nil |
| 2025 | 14,992,500.00 | 11,794,000.00 | 2,622,560.00 | 22,560.00 + 2,600,000.00 = 2,622,560.00 | **nil** | nil |

Table, P3 (TIN SYNTH-TIN-0007):

| YA | Total profits | Chargeable income | Tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|
| 2023 | 7,507,500.00 | 5,806,000.00 | 1,185,440.00 | 0.00 | **1,185,440.00** | nil |
| 2024 | 11,832,500.01 | 9,266,000.01 | 2,015,840.00 | 0.00 | **2,015,840.00** | nil |
| 2025 | 14,992,500.00 | 11,794,000.00 | 2,622,560.00 | 0.00 | **2,622,560.00** | nil |

Annex (not a TCC figure). Totals from the report: adjusted profit 24,000,000.01 / 36,000,000.02 / 45,000,000.01; total income 22,522,500.01 / 35,497,500.02 / 44,977,500.01; tax payable total exact 3,556,320 + 6/3125 / 6,047,520 + 12/3125 / 7,867,680 + 6/3125, rounded 3,556,320.00 / 6,047,520.00 / 7,867,680.00.

| YA | Adjusted profit | Total income | Tax payable (total, rounded) | Sum of partners' tax payable | Paid | Outstanding | Overpaid |
|---|---|---|---|---|---|---|---|
| 2023 | 24,000,000.01 | 22,522,500.01 | 3,556,320.00 | 1,185,440.00 x 3 = 3,556,320.00 | 1,185,440.00 + 1,185,439.99 + 0 = 2,370,879.99 | 0 + 0.01 + 1,185,440.00 = 1,185,440.01 | 0.00 |
| 2024 | 36,000,000.02 | 35,497,500.02 | 6,047,520.00 | 2,015,840.00 x 3 = 6,047,520.00 | 2,015,840.01 + 2,015,840.00 + 0 = 4,031,680.01 | 0 + 0 + 2,015,840.00 = 2,015,840.00 | 0.01 + 0 + 0 = 0.01 |
| 2025 | 45,000,000.01 | 44,977,500.01 | 7,867,680.00 | 2,622,560.00 x 3 = 7,867,680.00 | 0 + 2,622,560.00 + 0 = 2,622,560.00 | 2,622,560.00 + 0 + 2,622,560.00 = 5,245,120.00 | 0.00 |

Check on the annex: in every fixture and year, paid + outstanding - overpaid = sum of partners' tax payable. For example K97 YA 2023: 2,370,879.99 + 1,185,440.01 - 0 = 3,556,320.00; K99 YA 2024: 4,300,000.00 + 226,560.00 - 73,440.00 = 4,453,120.00.

## Cases covered (Anthony's change 6)

- No payment by a partner in a year: K99 P1 YA 2025; K98 P2 YA 2023; K97 P1 YA 2025; K97 P3 every year.
- WHT credit with its credit note reference: K99 P2 YA 2023 (SYNTH-CN-9901); K98 P2 YA 2024 (SYNTH-CN-9801, with kobo 0.50); K97 P2 YA 2025 (SYNTH-CN-9701).
- Overpayment: K99 P2 YA 2024 (73,440.00); K97 P1 YA 2024 (0.01).
- Part payment: K99 P1 YA 2024; K98 P1 YA 2025; K97 P2 YA 2023 (one kobo short).
- Kobo rule, exact value above the kobo: K97 every year (+2/3125, +4/3125) and K98 P2 YA 2025 (2,514,944.144).
