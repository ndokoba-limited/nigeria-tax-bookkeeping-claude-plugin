---
name: tax-status
description: Use when summarising a client's tax position for a year of assessment.
argument-hint: "<client> <year of assessment>"
---

# tax-status

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built as a guide (Step 5e). No script: it computes nothing.

Arguments: `<client>` is the client code (for example `K99`). `<year of assessment>` is 2023, 2024 or 2025, or all three.

It tells you which skills to run, in order, and how to put their printed outputs into one summary per year of assessment and regime. Every figure in the summary is copied from a named source output. It adds no figure of its own.

## Directs to, in order

1. **tax-tagging**: still a stub. Nothing is tagged yet, so the summary shows "not built" on its line.
2. **tax-tests** (built in Step 5c): one run per year of assessment. Output: one line per test with PASS, FAIL, N/A or STOP. The summary takes each result from the line with that test key.
3. **income-computation** (built in Step 5d): a partnership under the old law (PITA), YA 2023 to 2025. Output: the income report. The summary takes the Status line, and each partner's Tax payable line from "Computation per partner".
4. **tcc-pack** (built in Step 5e): the draft TCC working table, made from the saved income report. The summary takes each partner's Tax paid and Tax outstanding or nil from the PITA s.85(3) column set, and Overpaid from the Overpaid line.

Run each skill as its own SKILL.md says. Use the markdown output (the default) as the source. Never read a JSON `text` field for figures.

## tax-tests for a partnership

- The VAT monthly-returns test (`vat_monthly_returns_calendar_year`) runs for a partnership. Copy its result.
- The four company tests (`small_company`, `medium_company`, `large_company`, `min_tax_turnover_floor`) show N/A with "this test applies to companies". Copy N/A; never rerun them as a company.
- BOUNDARY applies to companies only (the OL-048 and OL-054 amounts). A partnership never shows it.

## The summary: one table per year of assessment and regime

Use this layout and these rows, one table per year. Repeat the four partner rows for each partner, in the order of the report. The only regime built is the old law (PITA).

```
## <client>, YA <year>, old law (PITA)

| Item | Figure | Source |
|---|---|---|
| tax-tagging | not built | tax-tagging SKILL.md (stub) |
| tax-tests: VAT monthly returns (calendar year <calendar year>) | <result> | tax-tests output YA <year>, line vat_monthly_returns_calendar_year |
| tax-tests: the four company tests | N/A (companies only) | tax-tests output YA <year>, lines small_company to min_tax_turnover_floor |
| income-computation status | <COMPLETE or stopped: code> | income report, Status line (Stop line when INCOMPLETE) |
| <partner> tax payable | <figure> | income report, "<partner> (share <share>), YA <year>", line Tax payable |
| <partner> tax paid | <figure> | tcc-pack output, Partner <partner>, PITA s.85(3) column set, row <year>, Tax paid |
| <partner> tax outstanding or nil | <figure> | tcc-pack output, Partner <partner>, PITA s.85(3) column set, row <year>, Tax outstanding or nil |
| <partner> overpaid | <figure> | tcc-pack output, Partner <partner>, Overpaid line, <year> |
```

- Copy each figure exactly as printed, with its commas and kobo, or "nil" as printed. No new arithmetic: no sums, no differences, no rounding.
- A stopped skill shows "stopped: <code>" on each of its rows, never a figure. For income-computation and tcc-pack the code is on the Stop line under "Status: INCOMPLETE"; name that Stop line as the source. A tax-tests line with STOP shows "stopped: STOP" and the row or input its note names.
- When income-computation stopped, do not run tcc-pack. The report lists no partners, so the partner rows become one row: "partner figures | stopped: <S code> | income report, Stop line".
- Tax paid and tax outstanding are the same in both column sets of the tcc-pack output. The summary names the PITA s.85(3) set as its source. It does not rule which law governs; both sets stay in the tcc-pack output for the accountant.
- Tax payable per partner includes the other income that partner declared in income-computation. Each partner confirms the declaration before the summary goes to the accountant.
- Overpaid is shown for the accountant only (OL-033). It is not a refund or a credit.

## What is not built

Companies (CIT), individuals outside a partnership, YA 2026 and the 2026 law, and tax-tagging.

## Never

- Send or file anything.
- State or imply that a certificate will be issued, or that any tax must be paid by a date.
- Compute penalties or interest (OL-035, OL-036).
- Read a `text` field for figures.
- Take figures from anywhere but the named source outputs.
- Accept a client's real data into a worker session.
- Edit a source output or the summary's figures by hand, or work around a stop.
- Compute a figure.
