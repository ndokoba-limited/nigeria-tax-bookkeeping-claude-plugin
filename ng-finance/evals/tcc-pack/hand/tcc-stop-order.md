# tcc_summary stop order (5e, fixed before E2)

Written by Claude on 2026-10-23 from Anthony's E2 instruction, before any E2 code. The checks run in this fixed order; the first stop wins, so one input gives one first stop. Every stop raises a code, a reason and a ref (the row or input), like StopRun in 5d, and gives no figures.

| Step | Check | Stop | Ref |
|---|---|---|---|
| a | tcc input structure: only known keys at every level; every item has exactly value, supplied_by (non-empty text) and date (YYYY-MM-DD); amounts are numbers above zero and a whole number of kobo; kind is "direct" or "deducted_at_source"; a credit note reference only on tax deducted at source; no partner code or evidence ref listed twice; withheld_not_remitted is true or false; application_year is a whole number; client_code equal in both files (when the report gives a client code; a report with none stops T1 at step b) | T5 | the input path, for example `payments[2].amount` |
| b | report status is "COMPLETE"; then (added in E3-a) the report has `header` (object), `basis_periods`, `allowances`, `computation` (lists), `totals`, `for_the_accountant` (objects), and the header has `client_code`, `regime` (text), `client_name` (text or null), `years`, `assumptions`, `tcc_notes`, `notes` (lists) and `reference_sha256` (object): otherwise "not a complete income report"; then (added in the E3 fix 1) every nested key read later, in this order: header year items (whole numbers) and assumptions, tcc_notes and notes items (text); each computation entry's code, share (text) and years (list), each year line's ya, total_income, chargeable_income and tax_payable (money objects whose exact is an integer or a fraction with a non-zero denominator), cap_a (object or null) and minimum_tax.binds (true or false), and the line years equal to the header years; totals for every header year with adjusted_profit, total_income and tax_payable; each basis period's ya, start and end (real YYYY-MM-DD dates) and rule; each allowance's years with ya, initial and annual; for_the_accountant with only assumptions_applied (text items) and open_rows_relied_on (row, status, rule as text, no other key); with four checks added in E4 step 1, run in this order within the list above: (1) every money exact read (the line and totals figures, and the allowance initial and annual) is never negative, checked as each money field is read; (2) each computation entry's share passes money.share ("1" or digits over digits, above 0 and at most 1), checked with its code; (3) after the computation entries, the partners' shares add up to exactly 1; (4) after the totals for the header years, no totals key other than the header years as text | T1 | `status`, or the missing or wrong key's path (1-based labels), for example `computation` or `header.years`, `computation[1].years[2].tax_payable.exact`, `totals.2024`, `basis_periods[3].end`, `for_the_accountant.open_rows_relied_on[1].rule`; for the four E4 checks: `computation[1].years[1].tax_payable.exact` (a negative), `computation[1].share`, `computation` (shares do not add up to 1), `totals.2099` (a year beyond the header years) |
| c | regime is "old law (PITA)" and every year is 2023, 2024 or 2025; an application year after 2026 needs YA 2026 ("2026 regime not implemented") | T2 | `header.regime`, `header.years` or `application_year` |
| d | reference sha256 in the report header equals the sha256 of the files in --ref-dir | T3 | `header.reference_sha256` |
| e | application_year is 2026 and the report years are exactly 2023, 2024, 2025 (the 3 years immediately before it; OL-042, OL-043, NTAA-053) | T4 | `application_year` |
| f | every partner in the report has a tcc partner entry with a non-empty TIN | T6 | `partners` (the partner code) or `partners[n].tin` |
| g | every payment names a partner and a year that are in the report; every tcc partner entry names a partner in the report (placed here by Claude; for Anthony's review) | T8 | `payments[n]` or `partners[n].code` |
| h | every payment has an evidence reference that is in the evidence list; tax deducted at source has a credit note reference that is in the evidence list | T7 | `payments[n].evidence_ref` or `payments[n].credit_note_ref` |
| i | no evidence reference is used on more than one payment | T10 | `payments[n].evidence_ref` (the second use) |
| j | withheld_not_remitted is false for every partner (OL-045) | T9 | `partners[n].withheld_not_remitted` |
| k | no report line has minimum_tax.binds true | T11 | `computation[j].years[k].minimum_tax` |

Application year: 2026 runs. 2027 or later stops T2 at step c (it needs YA 2026). 2025 or earlier stops T4 at step e.

## First stop wins: four pairs

| Problems in one run | First stop | Why |
|---|---|---|
| an unknown key in the tcc input, and an INCOMPLETE report | T5 | step a runs before step b |
| an INCOMPLETE report, and application_year 2025 | T1 | step b runs before step e |
| a changed reference file (sha256 mismatch), and application_year 2025 | T3 | step d runs before step e |
| a partner with no TIN, and a payment for a partner not in the report | T6 | step f runs before step g |
