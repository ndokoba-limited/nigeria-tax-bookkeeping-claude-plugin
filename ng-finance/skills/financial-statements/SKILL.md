---
name: financial-statements
description: Use when preparing a draft statement of accounts for a taxpayer to attest and an accountant to review, for a partnership, a small company or an individual with business income, in place of audited financial statements where the tax law allows it, for example for a tax return or a tax clearance certificate application. Builds the seven parts from the client's cash-basis books for one period: cover, accounting policies, statement of financial position, profit and loss account (with each partner's share for a partnership), notes, statement of cash flows, and supporting schedules with an unsigned attestation block. Stops when suspense is not nil, when a company year needs audited financial statements or fails the small-company test, or when attestation names are missing.
argument-hint: "<client> <period>"
---

# financial-statements

*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be reviewed and signed off by a licensed accountant before anything is filed.*

Status: built (Step 5.5, jobs B5 to B7; skill text B9). The statement is a draft for review: not audited, not attested. The plugin never signs, files or sends it.

## Data rule

Runs locally on the client's own folder, from the same books input and client file as the `books` skill. Never copy the statement, the signers' names or the books into this plugin.

## What you need

- The books input `<client folder>/reconciled/books/books-input.json` and the client file `<client folder>/<client>.local.md`, as built by the `books` skill (its step 1). The books must run without a stop.
- The period label: the year of the period's end, as the books print it (for example `2024`).
- An attestation file, JSON, `{"signers": [{"signer": ..., "name": ..., "supplied_by": ..., "date": "YYYY-MM-DD"}]}`, kept in the client folder. The signers:
  - a partnership: each partner with a share in the period, by partner code (for example `P1`);
  - a company: a principal officer, by the code of a director in force on the period's last day (NTAA s.11(1)(e));
  - an individual: one signer, `taxpayer`.
- For a company: the year's tax-tests result, the JSON that the `tax-tests` skill writes (`tax_tests.py`), for the calendar year of the period end.

## Steps

`${CLAUDE_PLUGIN_ROOT}` stands for this plugin's folder; Claude Code fills it in when it loads the skill. If `python` does not start Python 3, use the full path to a Python 3 interpreter, or `py -3` on Windows.

1. Run:

   `python "${CLAUDE_PLUGIN_ROOT}/scripts/statement_of_accounts.py" "<client folder>/reconciled/books/books-input.json" --period <period> --attestation "<client folder>/<signers file>.json" --profile "<client folder>/<client>.local.md" --out "<client folder>/reconciled/statement-<period>"`

   For a company add `--tax-tests "<folder>/<code>-YA<year>-tax-tests.json"`.

2. Exit 0: the statement is written. Exit 3: a stop block on stdout (fix its cause and run again). Exit 1: an input or usage error on stderr.

3. Give the draft to the taxpayer and the accountant. The attestation block stays unsigned until the taxpayer, each partner or the principal officer signs it outside this plugin.

## Outputs

`statement-of-accounts.md` and `statement-of-accounts.json` in the `--out` folder, for the one period named. The seven parts:
1. Cover: entity, period, basis, and the status line "draft statement of accounts for review, not audited, not attested".
2. Statement of accounting policies: cash basis from bank statements, no depreciation, how pass-through money, loans and own-account transfers are treated.
3. Statement of financial position: bank balances, fixed assets at cost, loans owed with the lender schedule, funds held for others, capital, current accounts and the result.
4. Profit and loss account, and each partner's share for a partnership; for an individual the business account with income by source beside it.
5. Notes: loans and interest, family and related-party transfers, drawings, the basis of preparation, and the flags (for example "interest split not supplied").
6. Statement of cash flows, built from the books' monthly cash flow.
7. Supporting schedules and attestation: an evidence index by reference only, and the unsigned attestation block in the wording of NTAA s.33(4)(a) (the information supplied is true and complete).

Left blank for the accountant and labelled so, never computed here:
- "Tax computation: supplied by the accountant, not computed here."
- "Capital allowances: supplied by the accountant, not computed here."
- For a company, "Effective tax rate computation: supplied by the accountant, not computed here."
- The tax adjustment of the cash-basis profit: the hand-off says the plugin makes no tax adjustment.

The income-computation report is not an input: the statement does not read it.

## Stops

Any books stop (B1 to B11, see the `books` skill) comes first. Then, in this order:

| Code | Stops when |
|---|---|
| A2 | a company year where `professional_services` is true in the tax-tests result: audited financial statements are needed, not a statement of accounts |
| A3 | a company year where the small-company test (2026 law) fails on turnover or fixed assets |
| A1 | suspense or reversals clearing is not nil at the period end (the stop names the rows); settle them in the books first |
| A4 | attestation names are missing: no attestation file, a partner with a share in the period has no name, no director in force, or no taxpayer name |

## Never

- Labels the output as anything other than a draft for review, not audited and not attested.
- Hides a suspense balance that is not nil (A1 stops instead).
- Produces a statement of accounts for a company year where `professional_services` is true.
- Signs, files, sends or uploads anything, computes tax, capital allowances or the effective tax rate, or says anything about the outcome of a tax clearance certificate application.
