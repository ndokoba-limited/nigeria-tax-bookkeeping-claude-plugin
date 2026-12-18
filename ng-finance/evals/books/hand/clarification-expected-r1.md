# Hand expectation, revision 1: "Transactions needing clarification" (update note; built in job B3)

Written by hand by Claude on 2026-11-05, after Anthony's acceptance of phase 1 and before any phase 2 code. Synthetic data only. This note amends `clarification-expected.md` (sha256 4907fce9a02911de323524afdedf6dad4fc9ec445333856849316648e663ff5b), which stays as it is. The source for runs C and C2 is `opening-expected-r1.md` in this folder.

## 0. What this note overrides

| Original section | Change |
|---|---|
| 1, reason E row | E also covers a supplier whose opening amount is an owner's estimate (rule 2.6b): every payment row to that supplier, in the seven categories of rule 2.6, is listed |
| 1, rows left off | unchanged, and confirmed by Anthony on 2026-11-05: F7 rows stay off the list. A row with an F7 estimate excess (K92-056) is still listed, by reason E, not because of the F7 |
| 3, reason E row | a second wording, for a supplier (section 1 below) |
| 4, answer E | also applies to a supplier: once the item is confirmed with its `amount`, its rows leave the list with no F4 |

Sections 2, 5, 6, 7 and 8 of the original stand. The K95, K92 run A and K92 run B lists are unchanged: none of them has a supplier on an estimate.

## 1. Reason E wording (set here)

| Creditor | Why listed | Question for the client |
|---|---|---|
| lender (unchanged) | `Repayment to <code>, whose opening amount is the owner's estimate (<owner_estimate>), not confirmed` | `What did the business owe <code> on <commencement date>, as <code> confirms it?` |
| supplier (new) | `Payment to <code>, whose opening amount is the owner's estimate (<owner_estimate>), not confirmed` | `What did the business owe <code> on <commencement date>, as <code> confirms it?` |

A supplier payment after the estimate is reached is listed too (K92-152). It was posted as a new purchase only because the estimate is used up, so a different confirmed figure would change it.

## 2. K92 run C (a second supplier, SUP2, on an estimate)

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-006 | 2024-05-11 | BK1 | 5,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-055 | 2024-07-15 | BK2 | 6,000.00 out | Firewood SUP2 (synthetic) | Payment to SUP2, whose opening amount is the owner's estimate (10,000.00), not confirmed | What did the business owe SUP2 on 2024-03-01, as SUP2 confirms it? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | In suspense: no rule or register entry says what this payment is | What was this 6,000.00 for? If it repaid a creditor (for example by cash), which creditor? |
| K92-056 | 2024-10-20 | BK2 | 7,000.00 out | Kiln transport SUP2 (synthetic) | Payment to SUP2, whose opening amount is the owner's estimate (10,000.00), not confirmed | What did the business owe SUP2 on 2024-03-01, as SUP2 confirms it? |
| K92-102 | 2025-03-20 | BK1 | 4,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-152 | 2025-05-12 | BK2 | 2,500.00 out | Firewood SUP2 (synthetic) | Payment to SUP2, whose opening amount is the owner's estimate (10,000.00), not confirmed | What did the business owe SUP2 on 2024-03-01, as SUP2 confirms it? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment: none.

Not listed: K92-007, the F7 excess of 3,000.00 posted to 5000 (SUP1 is confirmed).

The count line is `Listed: 9 rows (S 1, I 3, H 0, E 5). Resolved by adjustment: 0.` These match `opening-expected-r1.md` section 7:
- F1: K92-052, K92-053, K92-151;
- F3: K92-009;
- F8 OD5: K92-006, K92-102;
- F8 OD6: K92-055 and K92-056. The rows in the F8 text are those posted to 2600:SUP2.

K92-152 is listed by the rule of section 1, although it is not in the F8 text.

## 3. K92 run C2 (OD6 confirmed at 12,000.00)

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-006 | 2024-05-11 | BK1 | 5,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | In suspense: no rule or register entry says what this payment is | What was this 6,000.00 for? If it repaid a creditor (for example by cash), which creditor? |
| K92-102 | 2025-03-20 | BK1 | 4,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment: none.

K92-055, K92-056 and K92-152 leave the list with no F4, because OD6 is now confirmed (answer E). K92-056 is not listed for its F7 excess of 1,000.00 to 6300 (F7 rows stay off). The list is run A's list.

The count line is `Listed: 6 rows (S 1, I 3, H 0, E 2). Resolved by adjustment: 0.`

## 4. For B3

The JSON shape is the original's section 8. A supplier E line carries `reasons: ["E"]` and the supplier wording. B2b builds no part of this list: it is specified here for B3, and the books JSON of B2b gives B3 what it needs (the F1, F3 and F8 flags, the `creditors` list and the posted lines).
