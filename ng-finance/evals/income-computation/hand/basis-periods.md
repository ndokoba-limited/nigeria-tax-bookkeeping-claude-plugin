# Hand-derived basis periods: synthetic inputs K99, K98, K97

Derived by hand by Claude on 2026-10-22, before D1 exists, from the printed PITA s.24 wording (PITA-C p.19; FA 2020 s.27, pp.16-17, same text) and the PITA Fifth Schedule rows in `references/tax/old-law-2023-2025.md`. No script was run. Synthetic data only (invented clients K99, K98, K97). Expected values for the D1 and D2 tests; D1 must reproduce this table exactly.

## The rule, as printed (s.24)

- (a) first year: "the income from the date on which the individual commenced such trade, business, profession or vocation in Nigeria to the end of its first accounting period"
- (b) second year: "the income from the first day after the trade or business' first accounting period to the end of its second accounting period"
- (c) third and each later year: "the profits from the day after the accounting period just ended"

Two readings applied (recorded as accountant questions):
1. The first year of assessment is the year of assessment of the calendar year in which the trade commenced.
2. s.24(c) gives a start and no end. For the third year, the basis period is taken to end at the end of accounting period 3 (the period that starts the day after accounting period 2, "the accounting period just ended" at the start of that year, ended).

Inputs checked against the D1 conditions: commencement on or after 1 January 2023; accounting period 1 starts on the commencement date; periods consecutive (each starts the day after the previous ends); none over 12 months. Period lengths: K99 period 1 = 306 days (1 Mar to 31 Dec 2023); K98 period 1 = 184 days (1 Jul to 31 Dec 2023); K97 period 1 = 231 days (15 May to 31 Dec 2023: 17 days in May + 214 days June to December); period 2 = 366 days (2024, leap year); period 3 = 365 days (2025). All three files pass, so no S18 or S23.

Overlaps and intervals (OL-092): none. The three basis periods in each file are consecutive and do not overlap, so the overlap and interval provisos of the Fifth Schedule "basis period" definition do not change anything. The allowance basis period is the income basis period (OL-091).

## Basis periods

### K99 (commencement 2023-03-01)

| YA | Rule | Basis period start | Basis period end | Accounting period used | Adjusted profit |
|---|---|---|---|---|---|
| 2023 | s.24(a), first year | 2023-03-01 (commencement) | 2023-12-31 (end of period 1) | 1 (2023-03-01 to 2023-12-31) | ₦18,500,000.00 |
| 2024 | s.24(b), second year | 2024-01-01 (day after period 1) | 2024-12-31 (end of period 2) | 2 (2024-01-01 to 2024-12-31) | ₦26,400,000.00 |
| 2025 | s.24(c), third year; reading 2 | 2025-01-01 (day after period 2) | 2025-12-31 (end of period 3) | 3 (2025-01-01 to 2025-12-31) | ₦31,750,000.00 |

### K98 (commencement 2023-07-01)

| YA | Rule | Basis period start | Basis period end | Accounting period used | Adjusted profit |
|---|---|---|---|---|---|
| 2023 | s.24(a), first year | 2023-07-01 (commencement) | 2023-12-31 (end of period 1) | 1 (2023-07-01 to 2023-12-31) | ₦12,300,000.00 |
| 2024 | s.24(b), second year | 2024-01-01 (day after period 1) | 2024-12-31 (end of period 2) | 2 (2024-01-01 to 2024-12-31) | ₦28,750,000.00 |
| 2025 | s.24(c), third year; reading 2 | 2025-01-01 (day after period 2) | 2025-12-31 (end of period 3) | 3 (2025-01-01 to 2025-12-31) | ₦33,100,000.00 |

### K97 (commencement 2023-05-15)

| YA | Rule | Basis period start | Basis period end | Accounting period used | Adjusted profit |
|---|---|---|---|---|---|
| 2023 | s.24(a), first year | 2023-05-15 (commencement) | 2023-12-31 (end of period 1) | 1 (2023-05-15 to 2023-12-31) | ₦24,000,000.01 |
| 2024 | s.24(b), second year | 2024-01-01 (day after period 1) | 2024-12-31 (end of period 2) | 2 (2024-01-01 to 2024-12-31) | ₦36,000,000.02 |
| 2025 | s.24(c), third year; reading 2 | 2025-01-01 (day after period 2) | 2025-12-31 (end of period 3) | 3 (2025-01-01 to 2025-12-31) | ₦45,000,000.01 |

## Allowance timing per asset

Rules used:
- OL-094: expenditure incurred before the trade starts, on an asset the individual owns, is deemed incurred on the first day of trade.
- OL-096: initial allowance once, for the YA in whose basis period the asset was first used for the trade.
- OL-098: annual allowance for each YA in whose basis period the asset was used, whether or not an initial allowance is also made (so the first year gets both).
- OL-100: initial and annual allowance only if, at the end of the basis period, the individual owned the asset and it was in use in the trade.
- OL-102: balancing allowance or charge for the YA in whose basis period the asset is disposed of.
- OL-092: no overlap or interval in these files, so no adjustment.
Amounts are not computed here; they belong to the hand calculation before D6a.

### K99

| Asset | Incurred | First used | Initial allowance | Annual allowance | Disposal | Why |
|---|---|---|---|---|---|---|
| A1 plant (OL-107) | 2023-03-10 | 2023-03-20 | YA 2023 | YA 2023, YA 2024; none in YA 2025 | 2025-09-30, YA 2025 (balancing adjustment) | First used inside the YA 2023 basis period (OL-096); in use at 31 Dec 2023 and 31 Dec 2024 (OL-098, OL-100); disposed of inside the YA 2025 basis period, so not owned at 31 Dec 2025 (no annual allowance, OL-100) and balancing adjustment in YA 2025 (OL-102) |
| A2 motor vehicle (OL-110), business use 3/4 | 2023-06-01 | 2023-06-05 | YA 2023 | YA 2023, YA 2024, YA 2025 | none | First used inside the YA 2023 basis period; in use at the end of each basis period; part use under OL-117 affects amounts, not timing |
| A3 furniture (OL-109), bought before trading | 2023-02-15, deemed 2023-03-01 | 2023-03-01 | YA 2023 | YA 2023, YA 2024, YA 2025 | none | Incurred before commencement, deemed incurred on the commencement day 2023-03-01 (OL-094), inside the YA 2023 basis period; first used that day (OL-096); in use at the end of each basis period |

### K98

| Asset | Incurred | First used | Initial allowance | Annual allowance | Disposal | Why |
|---|---|---|---|---|---|---|
| A1 plant (OL-107) | 2023-07-05 | 2023-07-10 | YA 2023 | YA 2023, YA 2024; none in YA 2025 | 2025-08-31, YA 2025 (balancing adjustment) | As K99 A1: first used inside the YA 2023 basis period; disposed of inside the YA 2025 basis period |
| A2 motor vehicle (OL-110), business use 4/5 | 2023-09-01 | 2023-09-04 | YA 2023 | YA 2023, YA 2024, YA 2025 | none | First used inside the YA 2023 basis period; in use at the end of each basis period |
| A3 furniture (OL-109), bought before trading | 2023-06-20, deemed 2023-07-01 | 2023-07-01 | YA 2023 | YA 2023, YA 2024, YA 2025 | none | Deemed incurred on the commencement day 2023-07-01 (OL-094); first used that day |

### K97

| Asset | Incurred | First used | Initial allowance | Annual allowance | Disposal | Why |
|---|---|---|---|---|---|---|
| A1 plant (OL-107) | 2023-05-20 | 2023-05-25 | YA 2023 | YA 2023, YA 2024; none in YA 2025 | 2025-06-30, YA 2025 (balancing adjustment) | As K99 A1: first used inside the YA 2023 basis period; disposed of inside the YA 2025 basis period |
| A2 motor vehicle (OL-110), business use 2/3 | 2023-08-01 | 2023-08-01 | YA 2023 | YA 2023, YA 2024, YA 2025 | none | First used inside the YA 2023 basis period; in use at the end of each basis period |
| A3 furniture (OL-109), bought before trading | 2023-05-02, deemed 2023-05-15 | 2023-05-15 | YA 2023 | YA 2023, YA 2024, YA 2025 | none | Deemed incurred on the commencement day 2023-05-15 (OL-094); first used that day |

Not decided here: whether a balancing adjustment is an allowance or a charge, and its amount (residue against disposal value, OL-101 to OL-103); the ₦10 retention (OL-099) does not bite in these three years for any asset. Both go into the hand calculation before D6a.
