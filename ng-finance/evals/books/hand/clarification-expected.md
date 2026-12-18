# Hand expectation: "Transactions needing clarification" (Step 5.5, job B2b part 2; built in job B3)

Written by hand by Claude on 2026-11-05, before any code. Synthetic data only. The sources are:
- the K95 fixture (55c298ff) as supplied, with its hand file `books-expected.md` (2f76becf);
- K92 runs A and B, from `opening-expected.md` in this folder.

This is a design for the hand-off of job B3. No code is written in B2b.

## 1. What the list is

The list is one section of the hand-off for the accountant and the client. It is titled "Transactions needing clarification". There is one list per run, covering every period, in posting order (date-time, then row id). A row is listed once, even when more than one reason applies; its reasons are then joined with "; ".

A row is listed when any of these hold:

| Reason code | Listed when | Source flag |
|---|---|---|
| S | the row posted to suspense 2300 and suspense is not nil at the end of the row's period | F3 |
| I | a loan repayment with no interest split (not listed in its loan's or opening debt's `repayments`) | F1 |
| H | funds held out above the held balance | F2 |
| E | a repayment to a creditor whose opening amount is an owner's estimate | F8 |

Rows that are left off the list (set here):
- rows posted to 2400 (reversals clearing, net nil);
- F7 supplier-excess rows. The excess is posted to an expense by rule, so nothing is asked of the client. Anthony may rule to add F7 as a fifth reason.
- rows already resolved by an adjustment (F4). These are shown in the "Resolved by adjustment" part (section 4).

## 2. Columns

| Column | Content |
|---|---|
| Row | row id |
| Date | `YYYY-MM-DD` from `trans_date` |
| Account | the account code (BK1) |
| Amount | the amount with its side: `<amount> in` for a credit row, `<amount> out` for a debit row |
| Narration | the row's `remarks`, as given |
| Why listed | the reason text in section 3 |
| Question for the client | the question text in section 3 |

## 3. Reason and question wording (set here; fills from the row and the profile)

| Code | Why listed | Question for the client |
|---|---|---|
| S, money in | `In suspense: no rule or register entry says what this credit is` | `Who sent this <amount>, and what was it for: a sale, a loan, a gift, money held for someone, or something else?` |
| S, money out | `In suspense: no rule or register entry says what this payment is` | `What was this <amount> for? If it repaid a creditor (for example by cash), which creditor?` |
| I | `Interest split not supplied: whole amount treated as principal of <id> (<code>)` | `How much of this <amount> paid to <code> was interest?` |
| H | `Paid out <excess> more than was held for <code>: posted as family support to the drawings of <partner>` | `Was the <excess> support from <partner>, or was more money held for <code> that is not in these statements?` |
| E | `Repayment to <code>, whose opening amount is the owner's estimate (<owner_estimate>), not confirmed` | `What did the business owe <code> on <commencement date>, as <code> confirms it?` |

For a cash withdrawal in suspense, the money-out question covers the owner's case: "If it repaid a creditor, which creditor?".

## 4. How a profile adjustment resolves a row

The client's answer goes into the Books profile, and the books are re-run. The row then leaves the list and appears once under "Resolved by adjustment". It carries the F4 text and the adjustment's reason, `supplied_by` and `date`.

| Answer | Profile change |
|---|---|
| S: the row is a sale, a gift, a loan repayment, money held, and so on | an `adjustments` item: `{row_id, category, counterparty, reason, supplied_by, date}`. For a loan repayment, also a `repayments` entry `{row_id, interest}` on the creditor's loan or opening debt |
| I: the interest figure | a `repayments` entry `{row_id, interest}` on the loan or opening debt. This is not an adjustment, because the category does not change. The row leaves the list with no F4 |
| H: more was held | the client supplies the missing statement rows (the books cannot invent a receipt); or an `adjustments` item that recategorises the row as `family_support` |
| E: the confirmed figure | the opening debt item changes to `opening_basis` confirmed with its `amount`. Its repayments leave the list with no F4 |

## 5. K95 (as supplied)

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K95-106 | 2024-03-18 | BK1 | 50,000.00 out | Loan repayment LND1 (synthetic) | Interest split not supplied: whole amount treated as principal of L1 (LND1) | How much of this 50,000.00 paid to LND1 was interest? |
| K95-110 | 2024-07-08 | BK1 | 52,000.00 out | Money sent to FAM1 (synthetic) | Paid out 12,000.00 more than was held for FAM1: posted as family support to the drawings of P1 | Was the 12,000.00 support from P1, or was more money held for FAM1 that is not in these statements? |
| K95-403 | 2027-03-15 | BK1 | 18,000.00 in | Transfer from SYNTH-X (synthetic) | In suspense: no rule or register entry says what this credit is | Who sent this 18,000.00, and what was it for: a sale, a loan, a gift, money held for someone, or something else? |

Resolved by adjustment:

| Row | Date | Account | Amount | Narration | Resolved as |
|---|---|---|---|---|---|
| K95-107 | 2024-04-02 | BK1 | 25,000.00 in | Transfer from GFT1 (synthetic) | `Adjustment applied: row K95-107, uncategorized to gift_received, supplied by synthetic on 2026-11-04`; reason: client confirms the credit is a gift (synthetic) |

Checks against `books-expected.md` section 8:
- The F1 rows are K95-106, and the F2 rows are K95-110.
- The F3 rows are K95-403 (2027). Suspense is nil at the end of 2023 to 2026, and no row before K95-403 posted to 2300.
- The F4 rows are K95-107.

## 6. K92 run A (estimate)

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-006 | 2024-05-11 | BK1 | 5,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | In suspense: no rule or register entry says what this payment is | What was this 6,000.00 for? If it repaid a creditor (for example by cash), which creditor? |
| K92-102 | 2025-03-20 | BK1 | 4,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment: none.

Not listed: K92-007, the F7 excess of 3,000.00 posted to 5000 (section 1).

Count: 6 rows.
- reason E: 2 rows;
- reason I: 3 rows;
- reason S: 1 row.

These match the flags in `opening-expected.md` 5.8:
- F1: K92-052, K92-053, K92-151;
- F3: K92-009;
- F8: K92-006, K92-102.

## 7. K92 run B (the re-run)

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment:

| Row | Date | Account | Amount | Narration | Resolved as |
|---|---|---|---|---|---|
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | `Adjustment applied: row K92-009, uncategorized to loan_repayment, supplied by synthetic on 2026-11-05`; reason: client says the cash was paid to IND1 (synthetic); the row is now listed on OD1 with interest 0 |

The profile change behind the K92-009 line is:

```json
"adjustments": [
  {"row_id": "K92-009", "category": "loan_repayment", "counterparty": "IND1",
   "reason": "client says the cash was paid to IND1 (synthetic)", "supplied_by": "synthetic", "date": "2026-11-05"}
]
```

and in OD1, `"repayments"` gains `{"row_id": "K92-009", "interest": 0}`.

K92-006 and K92-102 leave the list without an adjustment, because OD5 is now confirmed at 13,000.00 (section 4, answer E).

Count: 3 rows, all reason I, plus 1 resolved. These match `opening-expected.md` 6.5: F1 K92-052, K92-053, K92-151, and F4 K92-009.

## 8. Output shape for B3 (set here)

In markdown, the section heading is `## Transactions needing clarification`. It holds:
- the list table (section 2 columns);
- then `### Resolved by adjustment` with its table;
- then a count line, `Listed: <n> rows (S <a>, I <b>, H <c>, E <d>). Resolved by adjustment: <m>.`

For K95 the count line is `Listed: 3 rows (S 1, I 1, H 1, E 0). Resolved by adjustment: 1.`.

In JSON, the key is `"clarifications"`, with:
- `"listed"`: a list of `{row, date, account, amount, side, narration, reasons: [codes], why, question}`;
- `"resolved"`: a list of `{row, date, account, amount, side, narration, flag, reason, supplied_by, date_supplied}`.

The list is part of the B3 hand-off output, not of the books JSON of B2. The K95 books output (382bb616) is therefore not changed by it.
