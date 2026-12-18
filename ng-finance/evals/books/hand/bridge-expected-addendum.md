# Addendum to bridge-expected.md (B9 phase 2, Anthony's corrections of 2026-12-01)

Written by hand by Claude on 2026-12-01, before any bridge code exists. The id hashes were worked with a plain command, `printf '%s' '<string>' | sha256sum`, in the Bash tool, from the strings written below by hand; no bridge code was used. This addendum replaces bridge-expected.md section 1.3 and every row id in sections 5 and 6, and adds the coverage lines to section 4. Everything else in bridge-expected.md stands.

## A1. Row ids (replaces 1.3; Anthony's correction 1)

`<code>-<YYYYMMDD>-<nn>-<h>`: the account's books profile code, the row's date, its position among that account's rows on that day in balance-chain order (two digits from `01`, three if a day has more than 99 rows), and `h`, the first 8 hex characters of the sha256 of the row's own text, UTF-8: date-time (`YYYY-MM-DD HH:MM:SS`), debit, credit and balance (each with two decimals, no thousands comma), reference and remarks, joined with `|`. Reference and remarks are the text the bank profile gives (empty text where the bank has none).

Why 1.3 was wrong: `books.py` `apply_adjustments` matches on `row_id` alone. Anthony swapped the ids of K95-107 (adjusted to `gift_received`) and K95-003 (`customer_income`, 85,000.00) and `books.py` exited 0, so the adjustment went to the wrong row with no stop. A loan `repayments` entry checks only the category and the lender, so two repayments to one lender on one day could swap too. With `h`, a row that moves or changes gets a new id, and an adjustment, repayment or asset entry that names the old id stops (B4 or B7).

## A2. Hand strings and hashes

| Row | String hashed | h |
|---|---|---|
| r1 | `2024-01-03 09:15:00\|0.00\|120000.00\|120000.00\|HW-0001\|Payment for order (synthetic)` | 79e3935b |
| r2 | `2024-01-10 14:00:00\|30000.00\|0.00\|90000.00\|HW-0002\|Yarn purchase (synthetic)` | 55e622a0 |
| r3 | `2024-01-10 14:00:00\|10.75\|0.00\|89989.25\|HW-0003\|Value added tax on transfer fee` | c225b725 |
| r4 | `2024-01-15 11:00:00\|25000.00\|0.00\|64989.25\|HW-0004\|Own transfer to HERON WALLET (synthetic)` | 4b7eaaa9 |
| r5 | `2024-01-20 16:30:00\|8000.00\|0.00\|56989.25\|HW-0005\|POS purchase at SYNTH STORE` | 28f9bdb9 |
| r6 | `2024-01-20 16:45:00\|0.00\|8000.00\|64989.25\|HW-0005_RVSL\|Reversal POS purchase` | 57b23677 |
| r7 | `2024-02-02 10:00:00\|0.00\|15000.00\|79989.25\|HW-0006\|From FAMILY ONE SYNTH (synthetic)` | a189de7e |
| r8 | `2024-02-09 12:00:00\|10000.00\|0.00\|69989.25\|HW-0007\|To FAMILY ONE SYNTH (synthetic)` | c4703ebf |
| r9 | `2024-02-14 09:00:00\|0.00\|40000.00\|109989.25\|HW-0008\|Transfer (synthetic)` | 1fc182d7 |
| r10 | `2024-02-20 15:00:00\|20000.00\|0.00\|89989.25\|HW-0009\|To PARTNER ONE SYNTH (synthetic)` | d6ed71c4 |
| r11 | `2024-02-29 23:00:00\|50.00\|0.00\|89939.25\|HW-0010\|SMS alert charge` | 21138caa |
| w1 | `2024-01-15 11:00:00\|0.00\|25000.00\|25000.00\|HW-1001\|Own transfer from HERON MAIN (synthetic)` | 78cdd5af |
| w2 | `2024-01-25 13:00:00\|6500.00\|0.00\|18500.00\|HW-1002\|Dye purchase (synthetic)` | 114c9905 |
| s1 | `2024-02-12 00:00:00\|0.00\|7500.00\|7500.00\|\|TRF FROM CUST ONE SYNTH` | 5830ef6f |
| s2 | `2024-02-29 00:00:00\|50.00\|0.00\|7450.00\|\|SMS alert charge` | 625cd919 |
| w3 (V1) | `2024-02-05 08:30:00\|18000.00\|0.00\|500.00\|HW-1003\|Own transfer to HERON STANBIC (synthetic)` | bdb465e3 |
| m1 (V13) | `2024-03-29 23:00:00\|50.00\|0.00\|64939.25\|HW-0011\|SMS alert charge` | 8019a0e6 |
| x1 (V14) | `2024-02-14 08:00:00\|50.00\|0.00\|69939.25\|HW-0012\|SMS alert charge` | 97602f20 |
| r9 moved (V14) | `2024-02-14 09:00:00\|0.00\|40000.00\|109939.25\|HW-0008\|Transfer (synthetic)` | 67676b00 |
| r10 moved (V14) | `2024-02-20 15:00:00\|20000.00\|0.00\|89939.25\|HW-0009\|To PARTNER ONE SYNTH (synthetic)` | 5786c60f |
| r11 moved (V14) | `2024-02-29 23:00:00\|50.00\|0.00\|89889.25\|HW-0010\|SMS alert charge` | 9c18c28b |

In the table the `|` inside a string is written `\|` for markdown; the string hashed has a plain `|`. Stanbic has no reference, so s1 and s2 have two `|` in a row.

## A3. Base rows: new ids (replaces the id column of section 5)

| Section 5 id | New id |
|---|---|
| BK1-20240103-01 | BK1-20240103-01-79e3935b |
| BK1-20240110-01 | BK1-20240110-01-55e622a0 |
| BK1-20240110-02 | BK1-20240110-02-c225b725 |
| BK1-20240115-01 | BK1-20240115-01-4b7eaaa9 |
| BK1-20240120-01 | BK1-20240120-01-28f9bdb9 |
| BK1-20240120-02 | BK1-20240120-02-57b23677 |
| BK1-20240202-01 | BK1-20240202-01-a189de7e |
| BK1-20240209-01 | BK1-20240209-01-c4703ebf |
| BK1-20240214-01 | BK1-20240214-01-1fc182d7 |
| BK1-20240220-01 | BK1-20240220-01-d6ed71c4 |
| BK1-20240229-01 | BK1-20240229-01-21138caa |
| BK2-20240115-01 | BK2-20240115-01-78cdd5af |
| BK2-20240125-01 | BK2-20240125-01-114c9905 |
| BK3-20240212-01 | BK3-20240212-01-5830ef6f |
| BK3-20240229-01 | BK3-20240229-01-625cd919 |

Every other cell of section 5 is unchanged. Variant V1 (section 6) names `BK2-20240205-01-bdb465e3`. No other variant in section 6 names a row.

## A4. Coverage (Anthony's correction 2)

No stop: books for part of a year are legitimate. For each account, in books profile order, the bridge prints the date range it can read from the files; then, for each account and each books period in order, one `Not covered` line for each part of the period, from the later of the period start and the account's `opened` date to the period end, that no file's stated range covers, a date gap between two files included.

Which bank profiles give a stated range, as they are today:
- Moniepoint: yes. `parse_file` reads the summary label `Date:` (`dd/mm/yyyy - dd/mm/yyyy`) into `date_range_start` and `date_range_end`.
- GTBank: no. `parse_file` reads `Account No`, `Currency`, the balances and the totals from the account table, and no period.
- Stanbic IBTC: no. Its docstring says row 1 holds the date range as text, but `parse_file` reads only the account number and the two balances from it.
- Access Bank: no. `parse_file` reads the account number, currency and balances from the first page's text, and no period.

Change needed to read Stanbic's range (listed, not made in B9; **choice A4-1**): in `scripts/bank_profiles/stanbic.py` `parse_file`, read the period from the row-1 text into `header["date_range_start"]` and `header["date_range_end"]`, and record its format in the docstring. The exact text format must first be confirmed on a real Stanbic export, locally (the K91 cell `01-Feb-2024 to 29-Feb-2024` is invented and confirms nothing). Until then Stanbic prints "range not read". GTBank and Access would need the same kind of change, also confirmed on real exports first.

A profile with no stated range: the bridge prints that the range was not read, with the first and last row dates, and prints no `Not covered` line for that account, because no part of a period can be shown uncovered from rows alone (a statement can cover days with no row). **Choice A4-2**, set here.

Lines (dates `YYYY-MM-DD`; "file" or "files" by count):

```
<code>: statements cover <start> to <end>[ and <start> to <end> ...] (stated ranges of <n> files)
<code>: range not read (<bank> gives no stated range); rows from <first> to <last>; coverage not checked
Not covered: <code> <start> to <end> (period <label>)
Not covered: <code> <start> to <end> (period <label>, gap between files)
```

A gap is a part between the end of one file's range and the start of the next; the label "gap between files" is used for that part only. A period label is the year of the period's end, as in `books.py` (`label = str(end.year)`).

## A5. Base run stdout (replaces section 4)

Exit 0:

```
Books input from bank statements for the books script: categories from the client's register only; no row edited.
Accounts: 3. Rows: 15.
BK1: 11 rows, 2 files, checks passed 7 of 7, chain ties 0
BK2: 2 rows, 1 file, checks passed 7 of 7, chain ties 0
BK3: 2 rows, 1 file, checks passed 6 of 6, chain ties 0
BK1: statements cover 2024-01-01 to 2024-02-29 (stated ranges of 2 files)
BK2: statements cover 2024-01-01 to 2024-01-31 (stated range of 1 file)
BK3: range not read (stanbic gives no stated range); rows from 2024-02-12 to 2024-02-29; coverage not checked
Not covered: BK1 2024-03-01 to 2024-12-31 (period 2024)
Not covered: BK2 2024-02-01 to 2024-12-31 (period 2024)
Reversal pairs netted: 1 (2 rows)
Own-account transfer pairs: 1 (2 rows)
Categories: bank_fee 3, customer_income 1, drawings 1, funds_held_in 1, funds_held_out 1, own_account_transfer 2, purchases 2, reversed_no_effect 2, uncategorized 2
Unsettled rows (uncategorized): 2
Wrote <out>
```

The two files of BK1 join with no gap (31 January, then 1 February), so the cover is one range.

## A6. Variant V13: a missing month between two files with equal balances

Change: BK1's second file is `moniepoint/K91-BK1-2024-03.xlsx` in place of `K91-BK1-2024-02.xlsx`. Summary as 3.1 except Date `01/03/2024 - 31/03/2024`, Opening Balance 64,989.25, Closing Balance 64,939.25, Total Debit 50.00, Total Credit 0. One row:

| # | Date | Type | Ref | Debit | Credit | Before | After | Beneficiary | Source | Narration |
|---|---|---|---|---|---|---|---|---|---|---|
| m1 | 2024-03-29 23:00:00 | CHARGE | HW-0011 | 50.00 | 0 | 64,989.25 | 64,939.25 | | | SMS alert charge |

`merge_chunks` finds no gap (the January closing equals the March opening), every check passes, and there is no stop. Exit 0:

```
Books input from bank statements for the books script: categories from the client's register only; no row edited.
Accounts: 3. Rows: 11.
BK1: 7 rows, 2 files, checks passed 7 of 7, chain ties 0
BK2: 2 rows, 1 file, checks passed 7 of 7, chain ties 0
BK3: 2 rows, 1 file, checks passed 6 of 6, chain ties 0
BK1: statements cover 2024-01-01 to 2024-01-31 and 2024-03-01 to 2024-03-31 (stated ranges of 2 files)
BK2: statements cover 2024-01-01 to 2024-01-31 (stated range of 1 file)
BK3: range not read (stanbic gives no stated range); rows from 2024-02-12 to 2024-02-29; coverage not checked
Not covered: BK1 2024-02-01 to 2024-02-29 (period 2024, gap between files)
Not covered: BK1 2024-04-01 to 2024-12-31 (period 2024)
Not covered: BK2 2024-02-01 to 2024-12-31 (period 2024)
Reversal pairs netted: 1 (2 rows)
Own-account transfer pairs: 1 (2 rows)
Categories: bank_fee 3, customer_income 1, own_account_transfer 2, purchases 2, reversed_no_effect 2, uncategorized 1
Unsettled rows (uncategorized): 1
Wrote <out>
```

m1's id: `BK1-20240329-01-8019a0e6`, category `bank_fee`.

## A7. Variant V14: an adjustment that names an id from before a row moved

V14a, the adjustment on the base fixture. The books profile gains one adjustment:

```json
{"row_id": "BK1-20240214-01-1fc182d7", "category": "customer_income", "counterparty": "CUS1", "reason": "Owner confirmed a customer payment (synthetic)", "supplied_by": "synthetic", "date": "2026-12-01"}
```

The bridge output is the base output (adjustments are not the bridge's). `books.py "<out>" --profile "<client file>"` exits 0, and row BK1-20240214-01-1fc182d7 is posted as customer income from CUS1.

V14b, the row moves. As V14a, and the February file gains, before r9 in file order, a row x1: `2024-02-14 08:00:00`, CHARGE, Ref HW-0012, debit 50.00, Before 69,989.25, After 69,939.25, "SMS alert charge". The rows after it move by 50.00: r9 After 109,939.25, r10 Before 109,939.25 After 89,939.25, r11 Before 89,939.25 After 89,889.25. Summary: Total Debit 30,100.00, Closing Balance 89,889.25. Bridge: exit 0, 16 rows, BK1 12 rows, `bank_fee 4`, every other count as A5. The 14 February rows are `BK1-20240214-01-97602f20` (x1, bank_fee) and `BK1-20240214-02-67676b00` (r9); r10 is `BK1-20240220-01-5786c60f`, r11 `BK1-20240229-01-9c18c28b`. `books.py` then stops, exit 3:

```
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.
Stop: B4
Reason: <books.REASONS["B4"], word for word>
Row or input: BK1-20240214-01-1fc182d7
Detail: an adjustment names a row that does not exist
```

Under the phase 1 id (no `h`), x1 would have taken `BK1-20240214-01`, and the adjustment would have posted a 50.00 bank charge as customer income with no stop. That is the defect this addendum corrects.

## A8. Open items logged with this addendum (Anthony's rulings of 2026-12-01)

- `load_statement.py` does not print the bank profile flags (failed status, negative amount, broken chain, chain tie, file gap); the bridge stops on them or counts the ties.
- Cross-bank own-account pairing, and any same-bank pair whose times differ, must be decided before the first real run with such a transfer. Today a user has no way past I8.
- GTBank and Access have no bridge fixture: a local check on a real export comes before their first real use.
- Stanbic, GTBank and Access give no stated range (A4-1).
