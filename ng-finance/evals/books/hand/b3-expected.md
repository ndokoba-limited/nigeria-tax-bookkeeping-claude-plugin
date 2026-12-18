# Hand oracle: B3 outputs (Step 5.5, job B3)

Written by hand by Claude on 2026-11-05, before any B3 code. Synthetic data only (K95 Kestrel Looms (synthetic); K92 Savanna Clayworks (synthetic)), with invented codes and invented amounts. Nothing here comes from the B11 acceptance case.

Sources, each in `evals\books\hand\` of the plugin:

| File | sha256 | Used for |
|---|---|---|
| `books-expected.md` | 2f76becf9476806602603308a4995bfd933b16a248f8b1e2aa94d23b349cc589 | K95 cash book (9), customer and supplier ledgers (12), profit and loss (14), statement of financial position (15), monthly cash flow (18), hand-off (19), the kobo rule (6) |
| `opening-expected.md` | 8583e7b089643512289a52431c97060e664440de9870988b6f56470ee92546f7 | K92 runs A and B: profit and loss (5.6), statement of financial position (5.7, 6.4) |
| `opening-expected-r1.md` | 803f2426632063af41db459c4e7c804f024f88d7be9455726a7d7045727fc4fa | K92 runs C and C2: profit and loss (5.5, 6.6), statement of financial position (5.6, 6.6) |
| `clarification-expected.md` | 4907fce9a02911de323524afdedf6dad4fc9ec445333856849316648e663ff5b | the clarification list design and the K95, A and B lists |
| `clarification-expected-r1.md` | 12b7fa92dd977e5a39d3a467c00bf44af3fbd5d8f9e6cfbf6bf1f75144d5b8bc | the supplier reason E and the C and C2 lists |

Section 1 holds the output contract. Section 2 holds the rules for a run with an opening position, which no earlier hand file covers. Sections 3 to 7 hold the expected values. Every choice made here is marked **set here** and listed again in section 8.

## 1. Output contract (set here)

1. **Script.** A new script, `scripts/books_report.py`, writes the B3 outputs:

       python books_report.py INPUT.json [--profile CLIENT.local.md] --out DIR

   It runs `books.run` and stops or fails exactly as `books.py` does: exit 3 with the same stop text, or exit 1. On success it writes `DIR/books-report.md` and `DIR/books-report.json` (UTF-8, `\n` line ends) and exits 0. `books.py` and its stdout are not changed, so the K95 output stays 382bb616.
2. **Stdout on success**, ASCII only, so a cp1252 console can print it:
   - the status line;
   - `Wrote <path to books-report.md>`;
   - `Wrote <path to books-report.json>`;
   - the clarification count line (section 1.7).
3. **The first line** of the markdown file is the status line of `books-expected.md` section 0. The first key of the JSON is `status_line`.
4. **Markdown layout:**
   - `## Period <label> (<start> to <end>)` for each period, with these subsections in this order:
     - `### Cash book`
     - `### Customer and supplier ledgers`
     - `### Profit and loss account (cash basis)`
     - `### Statement of financial position`
     - `### Monthly cash flow (lender view)`
     - `### Flags`
   - then `## Hand-off to the accountant`;
   - then `## Transactions needing clarification`, laid out as in `clarification-expected.md` section 8.
5. **JSON keys:**
   - `status_line`, `client_code`, `client_name`;
   - `periods`: a list. Each period has `period`, `start`, `end`, `cash_book`, `customer_ledger`, `unassigned_receipts`, `supplier_ledger`, `unassigned_payments`, `profit_and_loss`, `financial_position`, `cash_flow` and `flags`;
   - `handoff`;
   - `clarifications`.

   Every amount is a money object `{text, exact}`, as in the books JSON.
6. **Two runs on the same input give byte-identical files.** No time stamps and no paths appear in the files.
7. **Count line:** `Listed: <n> rows (S <a>, I <b>, H <c>, E <d>). Resolved by adjustment: <m>.`
8. **Rounding line.** The one-kobo rule of `books-expected.md` section 6 is printed in B3 wherever the hand file prints it: in the statement of financial position (equity block) and in the hand-off (the partner shares against the profit). The partner allocation report of section 16 stays in job B4.

## 2. Statement rules (set here)

### 2.1 Cash book

- Each period has one cash book per bank account (in `accounts` order). It lists the rows posted to that account, in posting order.
- The contra is the accounts of the entry's other lines, in line order. For an own-account pair it is the other bank.
- `opening` is the ledger balance at the period start plus any O entry dated on the period's first day. An O entry dated later is a row of its own: its id is the entry (for example `O24-2`), its contra is `3160`, and it is a receipt.
- The running balance runs from `opening`. `Total` gives the receipts, the payments and the closing balance.
- An account with no rows in the period prints `<code>, opening <x>: no rows; closing <x>.`

### 2.2 Customer and supplier ledgers

These are as in `books-expected.md` 3.1, read from the categories after adjustments.
- Counterparties are in profile order, and rows in posting order.
- A supplier payment counts at its full cash amount, also when part of it cleared 2500 or 2600 (cash basis). For example, K92-007's 8,000.00 counts in full.

### 2.3 Profit and loss account

- Every income and expense account is printed, in chart order, with nil lines printed 0.00.
- Total income is 4000 plus 4100. Total expenses is the other accounts. The profit is total income less total expenses.

### 2.4 Statement of financial position (after closing)

- **Assets:** 1500 "Fixed assets at cost", then each bank by code, then total assets.
- **Liabilities**, printed as credits (so a debit balance prints with a leading minus):
  - each loan, "Loan <id> (<lender>)";
  - with an opening position, each lender opening debt, "Opening debt <id> (<code>)";
  - "Funds held for others" (2200);
  - "Suspense" (2300);
  - "Reversals clearing" (2400);
  - with an opening position, "Opening creditors" (2500) and "Repaid, opening balance not supplied" (2600);
  - total liabilities.
- **Net assets.**
- **Equity**, printed as credits:
  - "Gifts received" (3150);
  - with an opening position, "Opening balance, not yet attributed" (3160);
  - "<partner> current account", one per partner;
  - the rounding line when needed;
  - total equity.

### 2.5 Monthly cash flow (lender view)

**Columns, in this order (set here):** Opening, Sales, Other, Held in, Gifts, Loans in, Unsettled in, Operating, Interest, Assets, Principal, Opening creditors, Held out, Drawings, Unsettled out, Net, Closing cash. K95's hand table (section 18) has no Opening, Opening creditors or Unsettled out column, and for K95 all three are nil.

**What each line of a journal entry counts as.** A cash-in column takes the credit less the debit of its lines. A cash-out column takes the debit less the credit.

| Line | Column |
|---|---|
| a bank ledger's debit in an O entry | Opening (in) |
| 4000 | Sales (in) |
| 4100 | Other (in) |
| `2200:<code>` credit | Held in |
| `2200:<code>` debit | Held out (out) |
| 3150 | Gifts (in) |
| a `loans` ledger, credit | Loans in |
| a `loans` ledger debit, an opening-debt ledger, or `2600:<lender>` | Principal (out) |
| `2500:<code>` or `2600:<supplier>` | Opening creditors (out) |
| 2300 credit | Unsettled in |
| 2300 debit | Unsettled out (out) |
| 5000, 6100 to 6600, 6900 | Operating (out) |
| 6800 | Interest (out) |
| 1500 | Assets (out) |
| a partner's drawings (`33n0`) | Drawings (out) |
| 2400, and own-account pairs | left out (net nil) |

- **Net** is the cash in less the cash out. **Closing cash** is the month before's closing cash plus Net, starting from nil.
- A month is listed when one of its columns is not nil. Each period ends with a total row whose closing cash is the period end's.
- **The lender view keeps old debts apart from operating costs.** Paying an opening supplier debt is not an expense of the period, so it is in Opening creditors, not in Operating. Operating plus Interest therefore still equals the period's total expenses.

### 2.6 Hand-off

Each period gives its start and end, the cash-basis profit, each partner's printed share, and the rounding difference (or "none"), as in `books-expected.md` section 19.

## 3. K95 (as supplied)

- **Cash book:** `books-expected.md` 9.1 to 9.5.
- **Customer and supplier ledgers:** 12.
- **Profit and loss:** 14.
- **Statement of financial position:** 15, including the 2027 rounding line, -0.01.
- **Monthly cash flow:** 18, with Opening, Opening creditors and Unsettled out nil in every month.
- **Hand-off:** 19.

No figure is changed.

### 3.1 Transactions needing clarification, K95

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K95-106 | 2024-03-18 | BK1 | 50,000.00 out | Loan repayment LND1 (synthetic) | Interest split not supplied: whole amount treated as principal of L1 (LND1) | How much of this 50,000.00 paid to LND1 was interest? |
| K95-110 | 2024-07-08 | BK1 | 52,000.00 out | Money sent to FAM1 (synthetic) | Paid out 12,000.00 more than was held for FAM1: posted as family support to the drawings of P1 | Was the 12,000.00 support from P1, or was more money held for FAM1 that is not in these statements? |
| K95-403 | 2027-03-15 | BK1 | 18,000.00 in | Transfer from SYNTH-X (synthetic) | In suspense: no rule or register entry says what this credit is | Who sent this 18,000.00, and what was it for: a sale, a loan, a gift, money held for someone, or something else? |

Resolved by adjustment:

| Row | Date | Account | Amount | Narration | Flag | Reason | Supplied by | Date supplied |
|---|---|---|---|---|---|---|---|---|
| K95-107 | 2024-04-02 | BK1 | 25,000.00 in | Transfer from GFT1 (synthetic) | Adjustment applied: row K95-107, uncategorized to gift_received, supplied by synthetic on 2026-11-04 | client confirms the credit is a gift (synthetic) | synthetic | 2026-11-04 |

Count: `Listed: 3 rows (S 1, I 1, H 1, E 0). Resolved by adjustment: 1.`

Reasons: K95-106 I; K95-110 H; K95-403 S.

## 4. K92 run A

### 4.1 Cash book

Period 2024. BK1, opening 40,000.00 (O24-1, 2024-03-01, is on the period's first day):

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K92-001 | 2024-03-05 | 4000 | 50,000.00 | | 90,000.00 |
| K92-002 | 2024-03-20 | 2112, 6800 | | 12,500.00 | 77,500.00 |
| K92-003 | 2024-04-02 | 2111 | | 8,000.00 | 69,500.00 |
| K92-004 | 2024-04-15 | 2500:SUP1 | | 15,000.00 | 54,500.00 |
| K92-005 | 2024-05-10 | 3150 | 25,000.00 | | 79,500.00 |
| K92-006 | 2024-05-11 | 2600:CHR1 | | 5,000.00 | 74,500.00 |
| K92-007 | 2024-06-03 | 2500:SUP1, 5000 | | 8,000.00 | 66,500.00 |
| K92-008 | 2024-06-20 | 1020 | | 10,000.00 | 56,500.00 |
| K92-009 | 2024-09-09 | 2300 | | 6,000.00 | 50,500.00 |
| K92-010 | 2024-10-10 | 6200 | | 7,000.00 | 43,500.00 |
| K92-011 | 2024-11-05 | 2112, 6800 | | 12,500.00 | 31,000.00 |
| K92-012 | 2024-12-31 | 6100 | | 50.00 | 30,950.00 |
| Total | | | 75,000.00 | 84,050.00 | 30,950.00 |

Period 2024. BK2, opening 0.00:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K92-051 | 2024-06-20 | 1010 | 10,000.00 | | 10,000.00 |
| K92-052 | 2024-07-01 | 2113 | | 4,000.00 | 6,000.00 |
| K92-053 | 2024-08-14 | 2113 | | 2,000.00 | 4,000.00 |
| Total | | | 10,000.00 | 6,000.00 | 4,000.00 |

Period 2025. BK1, opening 30,950.00:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K92-101 | 2025-02-03 | 4000 | 60,000.00 | | 90,950.00 |
| K92-102 | 2025-03-20 | 2600:CHR1 | | 4,000.00 | 86,950.00 |
| K92-103 | 2025-04-14 | 2111 | | 12,000.00 | 74,950.00 |
| K92-104 | 2025-05-05 | 5000 | | 9,000.00 | 65,950.00 |
| K92-105 | 2025-07-21 | 2112, 6800 | | 25,000.00 | 40,950.00 |
| K92-106 | 2025-12-31 | 6100 | | 50.00 | 40,900.00 |
| Total | | | 60,000.00 | 50,050.00 | 40,900.00 |

Period 2025. BK2, opening 4,000.00:

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K92-151 | 2025-06-10 | 2113 | | 3,000.00 | 1,000.00 |
| Total | | | 0.00 | 3,000.00 | 1,000.00 |

Checks: 40,000 + 75,000 - 84,050 = 30,950; 30,950 + 60,000 - 50,050 = 40,900; each Balance equals the row's statement balance in `opening-expected.md` 4.2.

### 4.2 Customer and supplier ledgers

| Period | Customer ledger | Unassigned receipts | Supplier ledger | Unassigned payments |
|---|---|---|---|---|
| 2024 | CUS1: K92-001 50,000.00 (total 50,000.00) | none | SUP1: K92-004 15,000.00, K92-007 8,000.00 (total 23,000.00) | none |
| 2025 | CUS1: K92-101 60,000.00 (total 60,000.00) | none | SUP1: K92-104 9,000.00 (total 9,000.00) | none |

The customer ledger equals 4000 in both periods: 50,000.00 and 60,000.00.

### 4.3 Profit and loss, statement of financial position

The profit and loss is `opening-expected.md` 5.6, and the statement of financial position is 5.7. The totals:
- total assets 34,950.00 and 41,900.00;
- total liabilities 96,500.00 and 54,000.00;
- total equity -61,550.00 and -12,100.00;
- no rounding line.

Net assets equal total equity: -61,550.00 and -12,100.00.

### 4.4 Monthly cash flow (lender view)

Only the columns with a figure in the run are shown. Opening, Sales, Gifts, Operating, Interest, Principal, Opening creditors and Unsettled out are given; Other, Held in, Loans in, Unsettled in, Assets, Held out and Drawings are nil in every month. "-" is nil.

| Month | Opening | Sales | Gifts | Operating | Interest | Principal | Opening creditors | Unsettled out | Net | Closing cash |
|---|---|---|---|---|---|---|---|---|---|---|
| 2024-03 | 40,000.00 | 50,000.00 | - | - | 2,500.00 | 10,000.00 | - | - | 77,500.00 | 77,500.00 |
| 2024-04 | - | - | - | - | - | 8,000.00 | 15,000.00 | - | -23,000.00 | 54,500.00 |
| 2024-05 | - | - | 25,000.00 | - | - | 5,000.00 | - | - | 20,000.00 | 74,500.00 |
| 2024-06 | - | - | - | 3,000.00 | - | - | 5,000.00 | - | -8,000.00 | 66,500.00 |
| 2024-07 | - | - | - | - | - | 4,000.00 | - | - | -4,000.00 | 62,500.00 |
| 2024-08 | - | - | - | - | - | 2,000.00 | - | - | -2,000.00 | 60,500.00 |
| 2024-09 | - | - | - | - | - | - | - | 6,000.00 | -6,000.00 | 54,500.00 |
| 2024-10 | - | - | - | 7,000.00 | - | - | - | - | -7,000.00 | 47,500.00 |
| 2024-11 | - | - | - | - | 2,000.00 | 10,500.00 | - | - | -12,500.00 | 35,000.00 |
| 2024-12 | - | - | - | 50.00 | - | - | - | - | -50.00 | 34,950.00 |
| **2024** | **40,000.00** | **50,000.00** | **25,000.00** | **10,050.00** | **4,500.00** | **39,500.00** | **20,000.00** | **6,000.00** | **34,950.00** | **34,950.00** |
| 2025-02 | - | 60,000.00 | - | - | - | - | - | - | 60,000.00 | 94,950.00 |
| 2025-03 | - | - | - | - | - | 4,000.00 | - | - | -4,000.00 | 90,950.00 |
| 2025-04 | - | - | - | - | - | 12,000.00 | - | - | -12,000.00 | 78,950.00 |
| 2025-05 | - | - | - | 9,000.00 | - | - | - | - | -9,000.00 | 69,950.00 |
| 2025-06 | - | - | - | - | - | 3,000.00 | - | - | -3,000.00 | 66,950.00 |
| 2025-07 | - | - | - | - | 1,500.00 | 23,500.00 | - | - | -25,000.00 | 41,950.00 |
| 2025-12 | - | - | - | 50.00 | - | - | - | - | -50.00 | 41,900.00 |
| **2025** | **-** | **60,000.00** | **-** | **9,050.00** | **1,500.00** | **42,500.00** | **-** | **-** | **6,950.00** | **41,900.00** |

Checks:
- Each closing cash equals BK1 + BK2 at the month end (4.1; `opening-expected.md` 5.9). For example, 2024-06 is 56,500 + 10,000 = 66,500.
- Operating plus interest equals the total expenses in 5.6: 10,050 + 4,500 = 14,550 and 9,050 + 1,500 = 10,550.
- 2024 Principal: 10,000 (K92-002) + 8,000 (003) + 5,000 (006, 2600:CHR1) + 4,000 (052) + 2,000 (053) + 10,500 (011) = 39,500. 2025: 4,000 + 12,000 + 3,000 + 23,500 = 42,500.
- Opening creditors 2024: 15,000 (K92-004) + 5,000 (K92-007) = 20,000. The 3,000 excess of K92-007 is in Operating.
- Net 2024: 40,000 + 50,000 + 25,000 - (10,050 + 4,500 + 39,500 + 20,000 + 6,000) = 34,950.

The T1 pair (K92-008, K92-051) is left out.

### 4.5 Hand-off

| Period | Cash-basis profit | P1 | P2 | Rounding difference |
|---|---|---|---|---|
| 2024-03-01 to 2024-12-31 | 35,450.00 | 17,725.00 | 17,725.00 | none |
| 2025-01-01 to 2025-12-31 | 49,450.00 | 24,725.00 | 24,725.00 | none |

### 4.6 Transactions needing clarification, run A

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-006 | 2024-05-11 | BK1 | 5,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | In suspense: no rule or register entry says what this payment is | What was this 6,000.00 for? If it repaid a creditor (for example by cash), which creditor? |
| K92-102 | 2025-03-20 | BK1 | 4,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment: none.

Count: `Listed: 6 rows (S 1, I 3, H 0, E 2). Resolved by adjustment: 0.`

Reasons: K92-006 E; K92-052 I; K92-053 I; K92-009 S; K92-102 E; K92-151 I.

## 5. K92 run B

- **Cash book:** as run A (4.1), with two contra changes:
  - K92-006 and K92-102 have contra 2114;
  - K92-009 has contra 2111.
- **Customer and supplier ledgers:** as 4.2.
- **Profit and loss:** as run A. The statement of financial position is `opening-expected.md` 6.4: total assets 34,950.00 and 41,900.00; total liabilities 109,500.00 and 67,000.00; total equity -74,550.00 and -25,100.00.
- **Monthly cash flow:** as run A (4.4), except:
  - **2024-09:** Unsettled out nil, and Principal 6,000.00 (K92-009 now repays IND1);
  - **2024 totals:** Principal 45,500.00 and Unsettled out nil. Every other total is as run A, and Net and closing cash are unchanged;
  - K92-006 and K92-102 stay in Principal (2114 now, 2600:CHR1 in run A).
- **Hand-off:** as 4.5.

### 5.1 Transactions needing clarification, run B

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment:

| Row | Date | Account | Amount | Narration | Flag | Reason | Supplied by | Date supplied |
|---|---|---|---|---|---|---|---|---|
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | Adjustment applied: row K92-009, uncategorized to loan_repayment, supplied by synthetic on 2026-11-05 | client says the cash was paid to IND1 (synthetic) | synthetic | 2026-11-05 |

Count: `Listed: 3 rows (S 0, I 3, H 0, E 0). Resolved by adjustment: 1.`

Reasons: K92-052 I; K92-053 I; K92-151 I.

## 6. K92 run C

- **Customer and supplier ledgers:**

  | Period | Customer ledger | Unassigned receipts | Supplier ledger | Unassigned payments |
  |---|---|---|---|---|
  | 2024 | CUS1: K92-001 50,000.00, K92-054 15,500.00 (total 65,500.00) | none | SUP1: K92-004 15,000.00, K92-007 8,000.00 (total 23,000.00). SUP2: K92-055 6,000.00, K92-056 7,000.00 (total 13,000.00) | none |
  | 2025 | CUS1: K92-101 60,000.00 (total 60,000.00) | none | SUP1: K92-104 9,000.00 (total 9,000.00). SUP2: K92-152 2,500.00 (total 2,500.00) | none |

- **Cash book, BK2 2024** (BK1 is as run A):

  | Row | Date | Contra | Receipt | Payment | Balance |
  |---|---|---|---|---|---|
  | K92-051 | 2024-06-20 | 1010 | 10,000.00 | | 10,000.00 |
  | K92-052 | 2024-07-01 | 2113 | | 4,000.00 | 6,000.00 |
  | K92-054 | 2024-07-10 | 4000 | 15,500.00 | | 21,500.00 |
  | K92-055 | 2024-07-15 | 2600:SUP2 | | 6,000.00 | 15,500.00 |
  | K92-053 | 2024-08-14 | 2113 | | 2,000.00 | 13,500.00 |
  | K92-056 | 2024-10-20 | 2600:SUP2, 6300 | | 7,000.00 | 6,500.00 |
  | Total | | | 25,500.00 | 19,000.00 | 6,500.00 |

- **Cash book, BK2 2025,** opening 6,500.00:

  | Row | Date | Contra | Receipt | Payment | Balance |
  |---|---|---|---|---|---|
  | K92-152 | 2025-05-12 | 5000 | | 2,500.00 | 4,000.00 |
  | K92-151 | 2025-06-10 | 2113 | | 3,000.00 | 1,000.00 |
  | Total | | | 0.00 | 5,500.00 | 1,000.00 |

- **Profit and loss:** `opening-expected-r1.md` 5.5.
- **Statement of financial position:** r1 5.6. Total assets 37,450.00 and 41,900.00; total liabilities 86,500.00 and 44,000.00; total equity -49,050.00 and -2,100.00.

### 6.1 Monthly cash flow, run C: the months and totals that differ from run A

| Month | Opening | Sales | Gifts | Operating | Interest | Principal | Opening creditors | Unsettled out | Net | Closing cash |
|---|---|---|---|---|---|---|---|---|---|---|
| 2024-07 | - | 15,500.00 | - | - | - | 4,000.00 | 6,000.00 | - | 5,500.00 | 72,000.00 |
| 2024-08 | - | - | - | - | - | 2,000.00 | - | - | -2,000.00 | 70,000.00 |
| 2024-09 | - | - | - | - | - | - | - | 6,000.00 | -6,000.00 | 64,000.00 |
| 2024-10 | - | - | - | 10,000.00 | - | - | 4,000.00 | - | -14,000.00 | 50,000.00 |
| 2024-11 | - | - | - | - | 2,000.00 | 10,500.00 | - | - | -12,500.00 | 37,500.00 |
| 2024-12 | - | - | - | 50.00 | - | - | - | - | -50.00 | 37,450.00 |
| **2024** | **40,000.00** | **65,500.00** | **25,000.00** | **13,050.00** | **4,500.00** | **39,500.00** | **30,000.00** | **6,000.00** | **37,450.00** | **37,450.00** |
| 2025-02 | - | 60,000.00 | - | - | - | - | - | - | 60,000.00 | 97,450.00 |
| 2025-03 | - | - | - | - | - | 4,000.00 | - | - | -4,000.00 | 93,450.00 |
| 2025-04 | - | - | - | - | - | 12,000.00 | - | - | -12,000.00 | 81,450.00 |
| 2025-05 | - | - | - | 11,500.00 | - | - | - | - | -11,500.00 | 69,950.00 |
| 2025-06 | - | - | - | - | - | 3,000.00 | - | - | -3,000.00 | 66,950.00 |
| 2025-07 | - | - | - | - | 1,500.00 | 23,500.00 | - | - | -25,000.00 | 41,950.00 |
| 2025-12 | - | - | - | 50.00 | - | - | - | - | -50.00 | 41,900.00 |
| **2025** | **-** | **60,000.00** | **-** | **11,550.00** | **1,500.00** | **42,500.00** | **-** | **-** | **4,450.00** | **41,900.00** |

The months 2024-03 to 2024-06 are as run A.

Working:
- **2024-07:** K92-052 4,000 Principal; K92-054 15,500 Sales; K92-055 6,000 Opening creditors (2600:SUP2). Net 15,500 - 10,000 = 5,500, so closing is 66,500 + 5,500 = 72,000 = BK1 56,500 + BK2 15,500.
- **2024-10:** K92-010 7,000 rent and the 3,000 excess of K92-056 make Operating 10,000. Opening creditors is 4,000 (K92-056 to 2600:SUP2). Closing 50,000 = BK1 43,500 + BK2 6,500.
- **2025-05:** K92-104 9,000 + K92-152 2,500 = 11,500 Operating. Closing 69,950 = BK1 65,950 + BK2 4,000.
- Operating plus interest equals total expenses (r1 5.5): 13,050 + 4,500 = 17,550 and 11,550 + 1,500 = 13,050.

### 6.2 Hand-off, run C

| Period | Cash-basis profit | P1 | P2 | Rounding difference |
|---|---|---|---|---|
| 2024-03-01 to 2024-12-31 | 47,950.00 | 23,975.00 | 23,975.00 | none |
| 2025-01-01 to 2025-12-31 | 46,950.00 | 23,475.00 | 23,475.00 | none |

### 6.3 Transactions needing clarification, run C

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

Count: `Listed: 9 rows (S 1, I 3, H 0, E 5). Resolved by adjustment: 0.`

Reasons: K92-006 E; K92-052 I; K92-055 E; K92-053 I; K92-009 S; K92-056 E; K92-102 E; K92-152 E; K92-151 I.

## 7. K92 run C2

- **Ledgers and cash book:** as run C (6), with two contra changes: K92-055 has contra 2500:SUP2, and K92-056 has contra 2500:SUP2, 6300.
- **Statement of financial position:** `opening-expected-r1.md` 6.6. Total assets 37,450.00 and 41,900.00; total liabilities 96,500.00 and 54,000.00; total equity -59,050.00 and -12,100.00.
- **Monthly cash flow:** as run C (6.1), except:
  - **2024-07:** Opening creditors 6,000.00 (now 2500:SUP2);
  - **2024-10:** Operating 8,000.00 and Opening creditors 6,000.00, which is K92-056 clearing 6,000 of 2500:SUP2, with 1,000 excess. Net and closing cash are unchanged;
  - **2024 totals:** Operating 11,050.00 and Opening creditors 32,000.00. Every other total is as run C;
  - **2025:** as run C.

  Check: 11,050 + 4,500 = 15,550, the 2024 total expenses in r1 6.6.

### 7.1 Hand-off, run C2

| Period | Cash-basis profit | P1 | P2 | Rounding difference |
|---|---|---|---|---|
| 2024-03-01 to 2024-12-31 | 49,950.00 | 24,975.00 | 24,975.00 | none |
| 2025-01-01 to 2025-12-31 | 46,950.00 | 23,475.00 | 23,475.00 | none |

### 7.2 Transactions needing clarification, run C2

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K92-006 | 2024-05-11 | BK1 | 5,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-052 | 2024-07-01 | BK2 | 4,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 4,000.00 paid to APP1 was interest? |
| K92-053 | 2024-08-14 | BK2 | 2,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 2,000.00 paid to APP1 was interest? |
| K92-009 | 2024-09-09 | BK1 | 6,000.00 out | Cash withdrawal ATM (synthetic) | In suspense: no rule or register entry says what this payment is | What was this 6,000.00 for? If it repaid a creditor (for example by cash), which creditor? |
| K92-102 | 2025-03-20 | BK1 | 4,000.00 out | Transfer to CHR1 (synthetic) | Repayment to CHR1, whose opening amount is the owner's estimate (15,000.00), not confirmed | What did the business owe CHR1 on 2024-03-01, as CHR1 confirms it? |
| K92-151 | 2025-06-10 | BK2 | 3,000.00 out | Loan app repayment APP1 (synthetic) | Interest split not supplied: whole amount treated as principal of OD3 (APP1) | How much of this 3,000.00 paid to APP1 was interest? |

Resolved by adjustment: none.

Count: `Listed: 6 rows (S 1, I 3, H 0, E 2). Resolved by adjustment: 0.`

Reasons: K92-006 E; K92-052 I; K92-053 I; K92-009 S; K92-102 E; K92-151 I.

## 8. Choices set here, for Anthony

1. **A new script.** `scripts/books_report.py` writes the B3 outputs, so `books.py` and the K95 books stdout (382bb616) are unchanged.
2. **One report per run.** It covers every period, as `books-report.md` and `books-report.json` in `--out`. Build plan decision 13 names a folder per period (`books\<period>\`), which is not done here.
3. **The rounding line is printed in B3** in the statement of financial position and the hand-off, because `books-expected.md` 15 and 19 print it. B4 keeps the partner allocation report (16).
4. **Three new cash-flow columns** (2.5): Opening, Opening creditors and Unsettled out. A supplier opening debt paid in the period is shown apart from Operating.
5. **The cash book's opening includes O entries dated on the period's first day.** A later O entry is a receipt row (2.1).
6. **The supplier ledger counts a payment at its full cash amount,** also when part of it cleared an opening debt (2.2).
7. **The SFP lines for an opening position:** opening debts, Opening creditors, Repaid not supplied, and 3160 (2.4).
8. **The resolved-by-adjustment table** has the JSON fields as columns (Flag, Reason, Supplied by, Date supplied), in place of the original's one "Resolved as" cell.
