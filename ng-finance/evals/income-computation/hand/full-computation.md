# Full hand calculation: synthetic inputs K99, K98, K97

Calculated by hand by Claude on 2026-10-23, before D6a exists. No script was run. Synthetic data only. Brings together `hand/basis-periods.md`, `hand/capital-allowances.md`, `hand/disposals-and-part-use.md`, `hand/allocation.md` and `hand/cra-and-bands.md`, and adds the minimum-tax check, partnership totals and reconciliation lines. Run with `--assume OL-128=agreed-share` (applied in every file: each has allowances to allocate). OL-127 is not needed in any file (the cap never binds).

## Chain per line

basis period (s.24) -> profit share (OL-001) -> charge share and allowance share (OL-128 assumed) -> allowances due (+ brought forward, OL-123) -> cap 66⅔% of partnership assessable profit (OL-125) -> deducted -> carried forward -> other income -> total income (s.36(1)) = profit share + charge share + other income - deducted -> CRA (OL-006, gross income = total income) -> chargeable income (floored at 0) -> tax by band (OL-012 to OL-017) -> minimum tax 1% of total income (OL-018) against band tax, strict test (binds only if minimum tax > band tax) -> tax payable = band tax.

Every fixture partner has chargeable income above 3,200,000, so the band lines are always: OL-012 300,000 at 7% = 21,000; OL-013 300,000 at 11% = 33,000; OL-014 500,000 at 15% = 75,000; OL-015 500,000 at 19% = 95,000; OL-016 1,600,000 at 21% = 336,000; OL-017 (chargeable - 3,200,000) at 24%. The table gives the OL-017 amount; the first five lines total 560,000.

No partner in any file has brought-forward or carried-forward allowances (allowances due = allowance share = deducted).

## K99 (commencement 2023-03-01; P1 1/2, P2 1/2; no other income; P1 and P2 identical)

| YA | Basis period | Profit share | Charge share | Allowance share = due = deducted | Cap | Total income | CRA | Chargeable | OL-017 amount at 24% | Band tax = tax payable | Minimum tax (1%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | 2023-03-01 to 2023-12-31 (s.24(a)) | 9,250,000 | 0 | 788,750 | 6,166,666.67 (18,500,000/3) | 8,461,250 | 1,892,250 | 6,569,000 | 3,369,000 -> 808,560 | **1,368,560** | 84,612.50 < 1,368,560: no stop |
| 2024 | 2024-01-01 to 2024-12-31 (s.24(b)) | 13,200,000 | 0 | 270,000 | 8,800,000 | 12,930,000 | 2,786,000 | 10,144,000 | 6,944,000 -> 1,666,560 | **2,226,560** | 129,300 < 2,226,560 |
| 2025 | 2025-01-01 to 2025-12-31 (s.24(c)) | 15,875,000 | 110,000 | 190,000 | 10,656,666.67 (31,970,000/3) | 15,795,000 | 3,359,000 | 12,436,000 | 9,236,000 -> 2,216,640 | **2,776,640** | 157,950 < 2,776,640 |

## K98 (commencement 2023-07-01; P1 3/5 no other income; P2 2/5 with other income)

P1:

| YA | Basis period | Profit share | Allowance share = deducted | Cap | Total income | CRA | Chargeable | OL-017 amount at 24% | Tax payable | Minimum tax |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | 2023-07-01 to 2023-12-31 (s.24(a)) | 7,380,000 | 982,500 | 4,920,000 | 6,397,500 | 1,479,500 | 4,918,000 | 1,718,000 -> 412,320 | **972,320** | 63,975 |
| 2024 | 2024 calendar year (s.24(b)) | 17,250,000 | 337,500 | 11,500,000 | 16,912,500 | 3,582,500 | 13,330,000 | 10,130,000 -> 2,431,200 | **2,991,200** | 169,125 |
| 2025 | 2025 calendar year (s.24(c)) | 19,860,000 | 349,500 | 13,240,000 | 19,510,500 | 4,102,100 | 15,408,400 | 12,208,400 -> 2,930,016 | **3,490,016** | 195,105 |

P2 (charge share 0 every year):

| YA | Profit share | Allowance share = deducted | A / B | Other income | Total income | CRA | Chargeable | OL-017 amount at 24% | Tax payable | Minimum tax |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | 4,920,000 | 655,000 | 3,280,000 / 4,080,000 | 1,200,000 | 5,465,000 | 1,293,000 | 4,172,000 | 972,000 -> 233,280 | **793,280** | 54,650 |
| 2024 | 11,500,000 | 225,000 | 7,666,666.67 / 8,566,666.67 | 1,350,000 | 12,625,000 | 2,725,000 | 9,900,000 | 6,700,000 -> 1,608,000 | **2,168,000** | 126,250 |
| 2025 | 13,240,000 | 233,000 | 8,826,666.67 / 9,776,667.17 | 1,425,000.75 | 14,432,000.75 | 3,086,400.15 | 11,345,600.60 | 8,145,600.60 -> 1,954,944.144 | **2,514,944.144** (2,514,944.14) | 144,320.0075 |

## K97 (commencement 2023-05-15; P1, P2, P3 each 1/3; no other income; identical)

| YA | Profit share (exact) | Charge share | Allowance share = deducted | Total income (exact) | CRA (exact) | Chargeable (exact) | OL-017 amount at 24% | Tax payable (exact) | Display | Minimum tax (exact) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2023 | 2,400,000,001/300 (8,000,000.00333) | 0 | 492,500 | 2,252,250,001/300 (7,507,500.00333) | 200,000 + 2,252,250,001/1,500 | 5,806,000 + 1/375 | 2,606,000 + 1/375 -> 625,440 + 2/3125 | **1,185,440 + 2/3125** | 1,185,440.00 | 2,252,250,001/30,000 (75,075.00003) |
| 2024 | 1,800,000,001/150 (12,000,000.00667) | 0 | 167,500 | 1,774,875,001/150 (11,832,500.00667) | 200,000 + 1,774,875,001/750 | 9,266,000 + 2/375 | 6,066,000 + 2/375 -> 1,455,840 + 4/3125 | **2,015,840 + 4/3125** | 2,015,840.00 | 1,774,875,001/15,000 (118,325.00007) |
| 2025 | 4,500,000,001/300 (15,000,000.00333) | 320,000/3 (106,666.67) | 342,500/3 (114,166.67) | 4,497,750,001/300 (14,992,500.00333) | 200,000 + 4,497,750,001/1,500 | 11,794,000 + 1/375 | 8,594,000 + 1/375 -> 2,062,560 + 2/3125 | **2,622,560 + 2/3125** | 2,622,560.00 | 4,497,750,001/30,000 (149,925.00003) |

Minimum tax: no partner-year binds in any file. The largest ratio is K98 P2 YA 2025, 144,320.0075 against 2,514,944.144. No S14.

## Partnership totals per YA (exact sums of the partner lines)

| File | YA | Adjusted profit (= sum of profit shares) | Charges | Allowances | Other income | Total income | Tax payable (exact) | Display |
|---|---|---|---|---|---|---|---|---|
| K99 | 2023 | 18,500,000 | 0 | 1,577,500 | 0 | 16,922,500 | 2,737,120 | 2,737,120.00 |
| K99 | 2024 | 26,400,000 | 0 | 540,000 | 0 | 25,860,000 | 4,453,120 | 4,453,120.00 |
| K99 | 2025 | 31,750,000 | 220,000 | 380,000 | 0 | 31,590,000 | 5,553,280 | 5,553,280.00 |
| K98 | 2023 | 12,300,000 | 0 | 1,637,500 | 1,200,000 | 11,862,500 | 1,765,600 | 1,765,600.00 |
| K98 | 2024 | 28,750,000 | 0 | 562,500 | 1,350,000 | 29,537,500 | 5,159,200 | 5,159,200.00 |
| K98 | 2025 | 33,100,000 | 0 | 582,500 | 1,425,000.75 | 33,942,500.75 | 6,004,960.144 | 6,004,960.14 |
| K97 | 2023 | 24,000,000.01 | 0 | 1,477,500 | 0 | 22,522,500.01 | 3,556,320 + 6/3125 | 3,556,320.00 |
| K97 | 2024 | 36,000,000.02 | 0 | 502,500 | 0 | 35,497,500.02 | 6,047,520 + 12/3125 | 6,047,520.00 |
| K97 | 2025 | 45,000,000.01 | 320,000 | 342,500 | 0 | 44,977,500.01 | 7,867,680 + 6/3125 | 7,867,680.00 |

## Reconciliation lines (D6b)

- Lines that get one: profit share, charge share, allowance share, total income and tax payable. (Charge share is added to Anthony's list of four because K97 YA 2025 needs it; for Anthony to confirm.)
- Each partner line and the partnership total are rounded half up to the kobo from their own exact values. The partnership total's exact value is the exact sum of the partner lines.
- Sign convention: difference = rounded partnership total - sum of the rounded partner lines. Positive: the rounded partner lines add up to less than the total. A line is printed only when the difference is not zero; nothing is adjusted.

| File | YA | Line | Rounded partner lines | Sum | Rounded total | Difference |
|---|---|---|---|---|---|---|
| K97 | 2023 | profit share | 8,000,000.00 x 3 | 24,000,000.00 | 24,000,000.01 | **+0.01** |
| K97 | 2023 | total income | 7,507,500.00 x 3 | 22,522,500.00 | 22,522,500.01 | **+0.01** |
| K97 | 2024 | profit share | 12,000,000.01 x 3 | 36,000,000.03 | 36,000,000.02 | **-0.01** |
| K97 | 2024 | total income | 11,832,500.01 x 3 | 35,497,500.03 | 35,497,500.02 | **-0.01** |
| K97 | 2025 | profit share | 15,000,000.00 x 3 | 45,000,000.00 | 45,000,000.01 | **+0.01** |
| K97 | 2025 | charge share | 106,666.67 x 3 | 320,000.01 | 320,000.00 | **-0.01** |
| K97 | 2025 | allowance share | 114,166.67 x 3 | 342,500.01 | 342,500.00 | **-0.01** |
| K97 | 2025 | total income | 14,992,500.00 x 3 | 44,977,500.00 | 44,977,500.01 | **+0.01** |

Tax payable, K97: 1,185,440.00 x 3 = 3,556,320.00 against 3,556,320.00 (YA 2023); 2,015,840.00 x 3 = 6,047,520.00 against 6,047,520.00 (YA 2024); 2,622,560.00 x 3 = 7,867,680.00 against 7,867,680.00 (YA 2025). No tax line differs. K99 and K98: no line differs in any year (K98 P2 YA 2025 tax 2,514,944.14 + P1 3,490,016.00 = 6,004,960.14 = rounded total).

## Stop order (D6a calls the checks in this fixed order; the first stop wins)

| Step | Check | Stops |
|---|---|---|
| a | Document and input structure: unknown keys at every level; ITEM structure (value, supplied_by, date) | S5 |
| b | Entity must be partnership | S19 |
| c | Unsupported inputs, in this order: cessation_date (OL-005, OL-124); life_insurance_premium (OL-008, OL-009 cited, not fetched); partner_changes (OL-120); OL-010 or OL-011 amounts | S7, S16, S17, S24 |
| d | basis_periods.derive | S1, S2, S5, S6, S23, S18 (and S3, S4 for a refused or changed row) |
| e | Years consecutive from the commencement year | S18 |
| f | capital_allowances.schedule | S9, S8, S10, S5, S18 |
| g | ca_disposals.apply | S11, S5, S27 |
| h | partner_allocation.allocate | S25, S20, S21, S22, S12, S13, S26 |
| i | pit_reliefs_bands.apply (S24 already caught at c) | S4 for a changed row |
| j | Partner employment-income flag true (OL-019, OL-020 checked; OL-021 OPEN, cited); then minimum tax per partner per YA (OL-018, strict test) | S15, then S14 |

Within j, S15 comes before S14: if a partner's minimum-wage exemption may apply, the minimum-tax test itself is uncertain.

Cross-check against Anthony's arithmetic (2026-10-23): K99 P1 tax payable 1,368,560 / 2,226,560 / 2,776,640; K99 partnership tax 2,737,120 / 4,453,120 / 5,553,280; K98 P1 YA 2023 total income 6,397,500, CRA 1,479,500, chargeable 4,918,000, tax 972,320; K99 P1 YA 2023 minimum tax 84,612.50, well under the band tax. All agree.
