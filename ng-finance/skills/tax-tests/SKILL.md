---
name: tax-tests
description: Use when running threshold tests on a client's tax position.
user-invocable: false
---

# tax-tests

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 5c). Tested on synthetic inputs only.

## Data rule

Client figures stay local. Run the script on the client's own folder. Never copy client inputs or outputs into this plugin, and never send them to a worker.

## Inputs

One JSON file with client_code, entity (company, partnership or individual), year_of_assessment, and inputs. Every input carries value, supplied_by and date. An input without supplied_by or date counts as missing.

- `gross_turnover`: turnover net of equity contributions, per OL-050 and NTA-006.
- `taxable_supplies_calendar_year`: taxable supplies for one calendar year, with capital-asset and business-disposal sales removed, per OL-079 and NTAA-029. Carries `calendar_year`.
- `total_fixed_assets`.
- `professional_services`: true or false. Supplied by the accountant or owner. Never inferred.

Amounts are read from the reference rows. Never type them from memory.

Regime: YA 2023 to YA 2025 runs the old law tests. YA 2026 runs the 2026 law tests. Any other year gives one STOP line that names the rows.

## Steps

1. Put the input JSON in the client's own folder.
2. Run the tests. Example on the synthetic input:
   `python "${CLAUDE_PLUGIN_ROOT}/scripts/tax_tests.py" --input "${CLAUDE_PLUGIN_ROOT}/evals/tax-tests/inputs/K99-company-YA2025.json" --out-dir "<folder>"`
   Keep the quotes: plugin and client paths can contain spaces.
   For a client run, point `--input` at the client's JSON and `--out-dir` at the client's folder. Optional flags: `--refs <dir>` and `--assume ROW=label`.
3. The script writes `<client>-YA<year>-tax-tests.json` and `.md` in the out folder and prints the markdown. Exit code is 0 when no line is STOP and 2 otherwise.
4. Read the printed lines. Resolve every STOP before anything is filed.
5. Run the unit tests (synthetic inputs only):
   `python "${CLAUDE_PLUGIN_ROOT}/evals/tax-tests/test_tax_tests.py"`

## Tests

Old law (YA 2023 to YA 2025):

| key | applies to | rows | wording checked | rule |
|---|---|---|---|---|
| small_company | company | OL-048, OL-050 | OL-048 "or less"; OL-050 "contributions from equity participants" | turnover at or below the amount read from OL-048 |
| medium_company | company | OL-049 | "above", "below" | turnover above the low amount and below the high amount read from OL-049 |
| large_company | company | OL-049 | "above", "below" | turnover at or above the high amount read from OL-049 |
| min_tax_turnover_floor | company | OL-054 | "below" | minimum tax not applied when turnover is below the amount read from OL-054 |
| vat_monthly_returns_calendar_year | all | OL-078, OL-079 | OL-078 "calendar year", "reach"; OL-079 "capital-asset" | taxable supplies in the calendar year at or above the amount read from OL-078 |

2026 law (YA 2026):

| key | applies to | rows | wording checked | rule |
|---|---|---|---|---|
| small_company_2026 | company | NTA-003, NTA-004, NTA-005, NTA-006 | NTA-003 "or less"; NTA-004 "not exceeding"; NTA-005 "professional services"; NTA-006 "contributions from equity participants" | turnover at or below the amount read from NTA-003 and fixed assets at or below the amount read from NTA-004 and not professional services |
| small_business_vat | all | NTAA-006, NTAA-007, NTAA-008, NTAA-029 | NTAA-006 "or less"; NTAA-007 "not more than"; NTAA-008 "professional services"; NTAA-029 "capital-asset" | turnover at or below the amount read from NTAA-006 and fixed assets at or below the amount read from NTAA-007 and not professional services |

Each test reads its amounts with the reference rows and checks the wording first. A refused row or a wording change gives STOP on that line only. The other lines still run.

## Results

- `PASS`: the condition is met.
- `FAIL`: the condition is not met.
- `N/A`: the entity is not covered. The line gives the reason.
- `STOP`: a needed row is refused, the wording changed, or an input is missing. The message names the row or input. Resolve a STOP. Never work around it.
- `BOUNDARY`: old law, company. When gross turnover equals the amount read from OL-048 and that equals the amount read from OL-054, both the small_company line and the min_tax_turnover_floor line carry BOUNDARY. Both results are shown. No choice is made. The accountant rules.

Each line records the test key, label, regime, rows used, amounts read from the rows, client values, the comparison as text, the result, flags and a note. VAT lines carry the label "calendar year" and the input's `calendar_year`.

The output header (JSON and markdown) carries client_code, entity, year_of_assessment, regime, run date, reference file sha256, assumptions used and an input provenance table.

## Assumptions

`scripts/ref_rows.py` refuses a row whose status is not VERIFIED, or whose year-of-assessment cell for the year is not "Y" (for example "to 30 Apr", "from 1 May" or "-"). NTA and NTAA rows apply to YA 2026 only. Use `--assume ROW=label` to accept a refused row only on the owner's instruction. Every assumption is printed in the output header. A year with no column at all cannot be assumed.

## Not covered

CIT computation, the minimum tax amount and VAT amounts. Those belong to other skills.
