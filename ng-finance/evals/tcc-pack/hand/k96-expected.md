# Hand calculation: K96 end to end (5f oracle)

Calculated by hand by Claude on 2026-10-27, before any script has run on K96. No script was run. Synthetic data only: an invented client (Kingfisher Beadworks (synthetic)), invented figures, fake TINs and fake references. Rules and readings as in the 5d hand files (`evals/income-computation/hand/`) and the 5e oracle (`hand/tcc-expected.md`); nothing new is decided here.

Inputs: `evals/income-computation/inputs/K96-partnership-short-first.json` and `evals/tcc-pack/inputs/K96-tcc.json`. Run with `--assume OL-128=agreed-share` (there are allowances to allocate). OL-127 is not needed (the cap never binds).

Shape (owner's 5f rulings, 2026-10-27): two partners at 1/2 each; trade commencing 2023-05-31, so the first basis period is short; P2 declares other income every year; both column sets; payments mix direct and deducted at source with credit notes; P1 has no payment for YA 2025; P1 overpays YA 2024; several exact values round at the kobo, two of them exactly half a kobo.

## 1. Basis periods (OL-004, PITA s.24; OL-091; OL-092)

Same two readings as `hand/basis-periods.md`: the first YA is the calendar year of commencement; s.24(c) ends at the end of accounting period 3. Accounting period 1 starts on the commencement date; periods are consecutive; none is over 12 months. Period 1 is 215 days (1 day in May + 30 + 31 + 31 + 30 + 31 + 30 + 31). No overlap or interval (OL-092). The allowance basis period is the income basis period (OL-091).

| YA | Rule | Basis period | Accounting period used | Adjusted profit |
|---|---|---|---|---|
| 2023 | s.24(a), first year | 2023-05-31 to 2023-12-31 | 1 | 9,876,543.21 |
| 2024 | s.24(b), second year | 2024-01-01 to 2024-12-31 | 2 | 21,450,000.00 |
| 2025 | s.24(c), third year; reading 2 | 2025-01-01 to 2025-12-31 | 3 | 27,300,000.35 |

## 2. Capital allowances (PITA Fifth Schedule)

One asset, A1 plant (OL-107: initial 20%, annual 10%), cost 1,500,000.00, wholly business use (no OL-117 restriction), not from a connected seller, no disposal.

- Incurred 2023-05-10, before commencement: deemed incurred on the first day of trade, 2023-05-31 (OL-094). First used 2023-05-31, inside the YA 2023 basis period.
- Initial allowance (OL-096): 20% x 1,500,000 = **300,000.00**, YA 2023.
- Annual allowance (OL-098, OL-100): 10% x (1,500,000 - 300,000) = **120,000.00** in each of YA 2023, 2024 and 2025 (owned and in use at the end of each basis period). The first year gets both.
- No time proration for the short first period (`hand-calculation-notes.md`; accountant question): YA 2023 gets the full annual allowance.
- Residue (OL-101): end 2023 1,080,000; end 2024 960,000; end 2025 840,000. The ₦10 retention (OL-099) does not bite.

Partnership allowances: YA 2023 **420,000.00**; YA 2024 **120,000.00**; YA 2025 **120,000.00**. No balancing charge in any year.

## 3. Allocation to partners (OL-001; OL-119; OL-122; OL-123; OL-125; OL-128 assumed)

- Profit share = adjusted profit x 1/2 (OL-001). Allowances by the agreed share, 1/2 (OL-128, assumed). Charge share 0 every year.
- Cap A = 66⅔% of the partner's partnership assessable profit (profit share + charge share; OL-125). Cap B = 66⅔% of (partnership assessable profit + other income), the S26 test. For P1 (no other income) B = A. Allowances due (210,000; 60,000; 60,000) are far below A every year: deducted in full, nothing carried forward (OL-123), no S26 or S13.
- Total income (PITA s.36(1)) = profit share + charge share + other income - allowances deducted.
- P2's other income (input): YA 2023 850,000.00; YA 2024 1,120,000.40; YA 2025 1,305,000.00.

| Partner | YA | Profit share (exact -> kobo) | Allowance share | Other income | Cap A (exact -> kobo) | Cap B (exact -> kobo) | Total income (exact -> kobo) |
|---|---|---|---|---|---|---|---|
| P1 | 2023 | 9,876,543.21 / 2 = 4,938,271.605 -> **4,938,271.61** | 210,000.00 | 0.00 | 9,876,543.21 / 3 = 3,292,181.07 | 3,292,181.07 | 4,938,271.605 - 210,000 = 4,728,271.605 -> **4,728,271.61** |
| P1 | 2024 | 10,725,000.00 | 60,000.00 | 0.00 | 7,150,000.00 | 7,150,000.00 | **10,665,000.00** |
| P1 | 2025 | 27,300,000.35 / 2 = 13,650,000.175 -> **13,650,000.18** | 60,000.00 | 0.00 | 27,300,000.35 / 3 = 9,100,000.11666... -> 9,100,000.12 | 9,100,000.12 | 13,590,000.175 -> **13,590,000.18** |
| P2 | 2023 | 4,938,271.605 -> **4,938,271.61** | 210,000.00 | 850,000.00 | 3,292,181.07 | 2/3 x 5,788,271.605 = 11,576,543.21 / 3 = 3,858,847.73666... -> 3,858,847.74 | 4,938,271.605 + 850,000 - 210,000 = 5,578,271.605 -> **5,578,271.61** |
| P2 | 2024 | 10,725,000.00 | 60,000.00 | 1,120,000.40 | 7,150,000.00 | 2/3 x 11,845,000.40 = 23,690,000.80 / 3 = 7,896,666.9333... -> 7,896,666.93 | 10,725,000 + 1,120,000.40 - 60,000 = **11,785,000.40** |
| P2 | 2025 | 13,650,000.175 -> **13,650,000.18** | 60,000.00 | 1,305,000.00 | 9,100,000.12 | 2/3 x 14,955,000.175 = 29,910,000.35 / 3 = 9,970,000.11666... -> 9,970,000.12 | 13,650,000.175 + 1,305,000 - 60,000 = 14,895,000.175 -> **14,895,000.18** |

Half-kobo cases: 4,938,271.605, 4,728,271.605 and 5,578,271.605 end in exactly half a kobo and round up to .61; 13,650,000.175, 13,590,000.175 and 14,895,000.175 round up to .18. Rounding half down or truncating would print .60 and .17.

## 4. CRA, chargeable income and tax (OL-006, OL-007; OL-012 to OL-017; OL-018)

- CRA = the higher of 200,000 or 1% of gross income, plus 20% of gross income; gross income = total income (OL-007, 5d decision). Every total income here is below 20,000,000, so CRA = 200,000 + 20% x total income and chargeable income = 80% x total income - 200,000.
- Every chargeable income is above 3,200,000: band tax = 560,000 (OL-012 to OL-016: 21,000 + 33,000 + 75,000 + 95,000 + 336,000) + 24% x (chargeable - 3,200,000) (OL-017). Tax payable = band tax.
- Minimum tax = 1% of total income (OL-018), strict test: it never binds here (no S14).

| Partner | YA | Total income | CRA (exact -> kobo) | Chargeable (exact -> kobo) | OL-017 amount taxed | OL-017 tax (exact -> kobo) | Tax payable (exact -> kobo) | Minimum tax (exact -> kobo) |
|---|---|---|---|---|---|---|---|---|
| P1 | 2023 | 4,728,271.605 | 200,000 + 945,654.321 = 1,145,654.321 -> 1,145,654.32 | 3,782,617.284 - 200,000 = 3,582,617.284 -> **3,582,617.28** | 382,617.284 -> 382,617.28 | 91,828.14816 -> 91,828.15 | 651,828.14816 -> **651,828.15** | 47,282.71605 -> 47,282.72 |
| P1 | 2024 | 10,665,000.00 | 200,000 + 2,133,000 = 2,333,000.00 | **8,332,000.00** | 5,132,000.00 | 1,231,680.00 | **1,791,680.00** | 106,650.00 |
| P1 | 2025 | 13,590,000.175 | 200,000 + 2,718,000.035 = 2,918,000.035 -> **2,918,000.04** | 10,872,000.14 - 200,000 = **10,672,000.14** | 7,472,000.14 | 1,793,280.0336 -> 1,793,280.03 | 2,353,280.0336 -> **2,353,280.03** | 135,900.00175 -> 135,900.00 |
| P2 | 2023 | 5,578,271.605 | 200,000 + 1,115,654.321 = 1,315,654.321 -> 1,315,654.32 | 4,462,617.284 - 200,000 = 4,262,617.284 -> **4,262,617.28** | 1,062,617.284 -> 1,062,617.28 | 255,028.14816 -> 255,028.15 | 815,028.14816 -> **815,028.15** | 55,782.71605 -> 55,782.72 |
| P2 | 2024 | 11,785,000.40 | 200,000 + 2,357,000.08 = 2,557,000.08 | 9,428,000.32 - 200,000 = **9,228,000.32** | 6,028,000.32 | 1,446,720.0768 -> 1,446,720.08 | 2,006,720.0768 -> **2,006,720.08** | 117,850.004 -> 117,850.00 |
| P2 | 2025 | 14,895,000.175 | 200,000 + 2,979,000.035 = 3,179,000.035 -> **3,179,000.04** | 11,916,000.14 - 200,000 = **11,716,000.14** | 8,516,000.14 | 2,043,840.0336 -> 2,043,840.03 | 2,603,840.0336 -> **2,603,840.03** | 148,950.00175 -> 148,950.00 |

Working for the 24% lines: 0.24 x 382,617.284 = 76,523.4568 + 15,304.69136 = 91,828.14816; 0.24 x 1,062,617.284 = 212,523.4568 + 42,504.69136 = 255,028.14816; 0.24 x 7,472,000.14 = 1,793,280 + 0.0336; 0.24 x 6,028,000.32 = 1,446,720 + 0.0768; 0.24 x 8,516,000.14 = 2,043,840 + 0.0336. Half-kobo case: CRA 2,918,000.035 and 3,179,000.035 round up to .04.

Exact fractions of the tax lines (for the JSON `exact` fields): P1 651,828 + 463/3125 = 2036962963/3125; 1,791,680; 2,353,280 + 21/625 = 1470800021/625. P2 815,028 + 463/3125 = 2546962963/3125; 2,006,720 + 48/625 = 1254200048/625; 2,603,840 + 21/625 = 1627400021/625.

## 5. Partnership totals and reconciliation (5d D6b rules)

| YA | Adjusted profit | Charges | Allowances | Other income | Total income (exact -> kobo) | Tax payable (exact -> kobo) |
|---|---|---|---|---|---|---|
| 2023 | 9,876,543.21 | 0.00 | 420,000.00 | 850,000.00 | 4,728,271.605 + 5,578,271.605 = **10,306,543.21** | 651,828.14816 + 815,028.14816 = 1,466,856.29632 -> **1,466,856.30** |
| 2024 | 21,450,000.00 | 0.00 | 120,000.00 | 1,120,000.40 | 10,665,000 + 11,785,000.40 = **22,450,000.40** | 1,791,680 + 2,006,720.0768 = 3,798,400.0768 -> **3,798,400.08** |
| 2025 | 27,300,000.35 | 0.00 | 120,000.00 | 1,305,000.00 | 13,590,000.175 + 14,895,000.175 = **28,485,000.35** | 2,353,280.0336 + 2,603,840.0336 = 4,957,120.0672 -> **4,957,120.07** |

Reconciliation (difference = rounded total - sum of rounded partner lines; only non-zero lines printed):

| YA | Line | Sum of rounded partner lines | Rounded total | Difference |
|---|---|---|---|---|
| 2023 | profit_share | 4,938,271.61 x 2 = 9,876,543.22 | 9,876,543.21 | **-0.01** |
| 2023 | total_income | 4,728,271.61 + 5,578,271.61 = 10,306,543.22 | 10,306,543.21 | **-0.01** |
| 2025 | profit_share | 13,650,000.18 x 2 = 27,300,000.36 | 27,300,000.35 | **-0.01** |
| 2025 | total_income | 13,590,000.18 + 14,895,000.18 = 28,485,000.36 | 28,485,000.35 | **-0.01** |
| 2025 | tax_payable | 2,353,280.03 + 2,603,840.03 = 4,957,120.06 | 4,957,120.07 | **+0.01** |

No difference on charge_share or allowance_share in any year, and none in YA 2024. Tax payable YA 2023: 651,828.15 + 815,028.15 = 1,466,856.30 = rounded total (no line). The YA 2025 tax_payable line is the first fixture case where the tax line itself differs.

## 6. TCC working table (OL-042, OL-043, NTAA-053; OL-044; NTAA-054; OL-046, NTAA-056)

Application year 2026: the three preceding years are YA 2023, 2024 and 2025. Rules as in `hand/tcc-expected.md`: tax payable = the report's exact value rounded half up to the kobo; paid = sum of the partner's payments for the YA (direct and deducted at source with its credit note, OL-046, NTAA-056); outstanding = payable - paid if above zero, else nil; overpaid = paid - payable if above zero, else nil (both differences of kobo values); total profits read as total income (PITA s.36(1)), accountant to confirm.

Payments:

| Partner | YA | Kind | Amount | Date paid | Evidence | Credit note |
|---|---|---|---|---|---|---|
| P1 | 2023 | deducted at source | 150,000.00 | 2023-10-31 | SYNTH-RCPT-9601 | SYNTH-CN-9601 |
| P1 | 2023 | direct | 501,828.15 | 2024-03-28 | SYNTH-RCPT-9602 | none |
| P1 | 2024 | direct | 1,800,000.00 | 2025-03-28 | SYNTH-RCPT-9603 | none |
| P2 | 2023 | direct | 815,028.15 | 2024-03-28 | SYNTH-RCPT-9604 | none |
| P2 | 2024 | deducted at source | 56,000.40 | 2024-07-31 | SYNTH-RCPT-9605 | SYNTH-CN-9602 |
| P2 | 2024 | direct | 1,900,000.00 | 2025-03-28 | SYNTH-RCPT-9606 | none |
| P2 | 2025 | direct | 2,603,840.03 | 2026-03-30 | SYNTH-RCPT-9607 | none |

Years with no payment: P1 2025; P2 none.

### Partner P1 (share 1/2), TIN SYNTH-TIN-0008

PITA s.85(3) column set (OL-044):

| YA | Chargeable income | Tax payable | Tax paid | Tax outstanding or nil | TIN |
|---|---|---|---|---|---|
| 2023 | 3,582,617.28 | 651,828.15 | 150,000.00 + 501,828.15 = 651,828.15 | 651,828.15 - 651,828.15 = **nil** | SYNTH-TIN-0008 |
| 2024 | 8,332,000.00 | 1,791,680.00 | 1,800,000.00 | **nil** | SYNTH-TIN-0008 |
| 2025 | 10,672,000.14 | 2,353,280.03 | 0.00 (no payment) | **2,353,280.03** | SYNTH-TIN-0008 |

NTAA s.72(3) column set (NTAA-054):

| YA | Total profits | Chargeable income | Tax payable | Tax paid | Tax outstanding |
|---|---|---|---|---|---|
| 2023 | 4,728,271.61 | 3,582,617.28 | 651,828.15 | 651,828.15 | nil |
| 2024 | 10,665,000.00 | 8,332,000.00 | 1,791,680.00 | 1,800,000.00 | nil |
| 2025 | 13,590,000.18 | 10,672,000.14 | 2,353,280.03 | 0.00 | 2,353,280.03 |

Overpaid (OL-033, for the accountant): 2023 nil; 2024 1,800,000.00 - 1,791,680.00 = **8,320.00**; 2025 nil.

Kobo rule: YA 2023 payable exact 651,828.14816 against paid 651,828.15: on the exact value 0.00184 would be overpaid; on the kobo rule the difference is zero, so outstanding nil and overpaid nil. YA 2025 outstanding 2,353,280.03 (not 2,353,280.0336).

### Partner P2 (share 1/2), TIN SYNTH-TIN-0009

PITA s.85(3) column set (OL-044):

| YA | Chargeable income | Tax payable | Tax paid | Tax outstanding or nil | TIN |
|---|---|---|---|---|---|
| 2023 | 4,262,617.28 | 815,028.15 | 815,028.15 | **nil** | SYNTH-TIN-0009 |
| 2024 | 9,228,000.32 | 2,006,720.08 | 56,000.40 + 1,900,000.00 = 1,956,000.40 | 2,006,720.08 - 1,956,000.40 = **50,719.68** | SYNTH-TIN-0009 |
| 2025 | 11,716,000.14 | 2,603,840.03 | 2,603,840.03 | **nil** | SYNTH-TIN-0009 |

NTAA s.72(3) column set (NTAA-054):

| YA | Total profits | Chargeable income | Tax payable | Tax paid | Tax outstanding |
|---|---|---|---|---|---|
| 2023 | 5,578,271.61 | 4,262,617.28 | 815,028.15 | 815,028.15 | nil |
| 2024 | 11,785,000.40 | 9,228,000.32 | 2,006,720.08 | 1,956,000.40 | 50,719.68 |
| 2025 | 14,895,000.18 | 11,716,000.14 | 2,603,840.03 | 2,603,840.03 | nil |

Overpaid: 2023 nil; 2024 nil; 2025 nil.

Kobo rule: YA 2025 payable exact 2,603,840.0336 against paid 2,603,840.03: nil, not 0.0036.

Paid and outstanding are the same in both column sets for every partner and year.

### Partnership annex (not a TCC figure)

Adjusted profit and total income from the report totals; tax payable total = the report's exact total rounded; sum of partners = sum of the partner kobo payables; paid, outstanding and overpaid summed per partner, never netted across partners.

| YA | Adjusted profit | Total income | Tax payable (partnership total) | Sum of partners' tax payable | Tax paid | Tax outstanding | Overpaid |
|---|---|---|---|---|---|---|---|
| 2023 | 9,876,543.21 | 10,306,543.21 | 1,466,856.30 | 651,828.15 + 815,028.15 = 1,466,856.30 | 651,828.15 + 815,028.15 = 1,466,856.30 | nil | nil |
| 2024 | 21,450,000.00 | 22,450,000.40 | 3,798,400.08 | 1,791,680.00 + 2,006,720.08 = 3,798,400.08 | 1,800,000.00 + 1,956,000.40 = 3,756,000.40 | 0 + 50,719.68 = 50,719.68 | 8,320.00 + 0 = 8,320.00 |
| 2025 | 27,300,000.35 | 28,485,000.35 | 4,957,120.07 | 2,353,280.03 + 2,603,840.03 = **4,957,120.06** | 0.00 + 2,603,840.03 = 2,603,840.03 | 2,353,280.03 + 0 = 2,353,280.03 | nil |

YA 2025: the partnership total (4,957,120.07) and the sum of the partners' kobo payables (4,957,120.06) differ by one kobo, the reconciliation line in section 5. The annex prints both; nothing is adjusted.

Check (paid + outstanding - overpaid = sum of partners' tax payable): 2023 1,466,856.30 + 0 - 0 = 1,466,856.30; 2024 3,756,000.40 + 50,719.68 - 8,320.00 = 3,798,400.08; 2025 2,603,840.03 + 2,353,280.03 - 0 = 4,957,120.06.

## 7. Cases covered

- Short first basis period (215 days) with the full annual allowance: YA 2023.
- Pre-trading expenditure deemed incurred on commencement (OL-094): A1.
- Declared other income: P2, every year, one with kobo (1,120,000.40).
- Half-kobo rounding up: profit share and total income YA 2023 (.605) and YA 2025 (.175); CRA YA 2025 (.035).
- Kobo rule on the TCC difference: P1 YA 2023 (exact .14816, paid .15) and P2 YA 2025 (exact .0336, paid .03).
- Tax deducted at source with a credit note: P1 YA 2023 (SYNTH-CN-9601), P2 YA 2024 (SYNTH-CN-9602, with kobo .40).
- No payment in a year: P1 YA 2025. Overpayment: P1 YA 2024 (8,320.00). Part payment: P2 YA 2024 (50,719.68 outstanding).
- Reconciliation: a one-kobo difference on the tax payable line (YA 2025, +0.01), shown in the report and visible in the annex.
