# Hand calculation: company books and statement for K94 (Step 5.5, job B6, phase 1)

Written by hand by Claude on 2026-11-27, before any B6 code exists and before any script has read `K94-books-company.json` or `K94-tax-tests-2026.json` (both written by hand in this folder; hashes logged in `progress.md`). No script was run to produce any expected value in this file. Every figure is worked here from the fixture rows. Synthetic data only.

Sources:
- `02-build-plan.md` job B6, section 2 item 10 and section 4 (A2, A3);
- `books-expected.md` (2f76becf) sections 1 to 7 (rules) and 5 (A-stop wording);
- `b3-expected.md` (7d1f121a) section 2;
- `b5-expected.md` (7f498bc7) sections 3, 4 and 8, and its addenda 0e097a4f, 91ec3a4e and f217d645;
- `references/tax/nta-2025.md` NTA-003 to NTA-006 (₦50,000,000 or less; not exceeding ₦250,000,000; professional services never small);
- `scripts/tax_tests.py` (its `small_company_2026` line).

Choices made here are marked **set here** and listed in section 25 for Anthony's ruling.

Phase 2 changes only what section 22 lists. The partnership path is unchanged, so the K95 and K92 outputs do not change (section 23).

## 1. Input contract for a company (set here)

1. **Entity.** `books_profile.entity.value` `company` is accepted by the books. `individual` stays the input error of `books.check_supported` until B7.
2. **Directors, a new list key, `directors`.**
   - Required for a company and refused for any other entity (B1). `partners` stays refused for a company (B1, as today).
   - Each item: `code`, `from`, `to` (null for open), `supplied_by`, `date`.
   - Codes are unique (B1, "'D1' is listed twice"), so a director has one entry and dates cannot overlap.
   - Directors carry no share. There is no B8 check for a company.
3. **A new counterparty role, `shareholder`.**
4. **A new category, `share_capital`.**
   - A credit only (a debit row stops B4: no account for a debit row).
   - It needs a counterparty with role `shareholder`, and posts Cr 3010 Share capital.
   - `categorize.py` gets no rule for it in B6. A row reaches it by an adjustment (K94-001) or by the input row's own category (K94-002).
5. **`drawings` for a company.**
   - The counterparty must be a director code (B4, "category 'drawings' needs a director code").
   - A debit row (money to the director) posts Dr `2700:<code>`; a credit row (money from the director) posts Cr `2700:<code>`.
   - No new category is added.
6. **Family counterparties.** `drawings_partner` keeps its name. For a company it must name a director (B4, "drawings_partner 'X' of 'FAM1' is not a director").
   - `family_support`, and the excess of `funds_held_out` over the held balance, post Dr `2700:<director>`.
7. **The tax-tests result.**
   - The company statement takes `--tax-tests FILE`: the JSON that `tax_tests.py` writes for the year.
   - It reads the header (`client_code`, `entity`, `regime`) and the line with key `small_company_2026`: its `result`, `client_values` and `amounts`.
   - B6 accepts a 2026-law result only (section 21.3).
   - `K94-tax-tests-2026.json` is the tax-tests input. Phase 2 runs `tax_tests.py` on it, and on the variants of section 21, to make the files the statement reads.

## 2. Chart of accounts: additions for a company (set here)

| Code | Name | Kind |
|---|---|---|
| 2700 | Directors' loan accounts | liability head; one sub-ledger `2700:<code>` per director, named `Director's loan account: <code>`; a debit balance means the director owes the company |
| 3010 | Share capital | equity: amounts paid in through the bank by shareholders |
| 3800 | Retained result | equity: each period's result after closing, carried forward |

- 3210 to 3290 and 3310 to 3390 (partner current and drawings accounts) are not used for a company.
- 3900 "Result for the period" is used as for a partnership and closes to nil.
- Codes kept free for later full books are listed in section 24.

## 3. Category-to-account table: changes for a company (set here)

| Category | Debit row | Credit row | Counterparty |
|---|---|---|---|
| `share_capital` | none (B4) | 3010 | required, role shareholder |
| `drawings` | `2700:<director>` | `2700:<director>` | required, a director code |
| `family_support` | `2700:<drawings_partner>` | none | required, role family |
| `funds_held_out` | `2200:<code>`, then any excess to `2700:<drawings_partner>` | none | required, role family |

Every other category maps as in `books-expected.md` section 3.

## 4. Posting and closing rules for a company (set here)

- Every bank row is one journal entry, as for a partnership. Entry ids are J for rows, O for opening entries and C for closing entries.
- **C<yy>-1 (`close`):** as for a partnership. Each income and expense account closes to 3900.
- **C<yy>-2 (`retain`):** 3900 closes to 3800 Retained result. A profit is Dr 3900 and Cr 3800; a loss is Dr 3800 and Cr 3900. With a nil result the entry has no lines, as an empty C2 today.
- **No C<yy>-3.** A company has no drawings accounts to close, and the directors' loan accounts carry forward.
- The trial balance (before closing) lists, in this order:
  - the banks;
  - 1500;
  - each loan, then each opening-debt ledger with an opening position;
  - 2200, 2300 and 2400, then 2500 and 2600 with an opening position;
  - 2700 (all directors summed, as 2200 is);
  - 3010;
  - 3150, then 3160 with an opening position;
  - 3800;
  - the income and expense accounts.
- The period object's `shares` is `{}` for a company.

## 5. Stops and checks for a company (set here; wording follows `books-expected.md` section 5)

| Check | Stop | Detail | Ref |
|---|---|---|---|
| company without `directors` | B1 | `missing key 'directors' (a company needs directors)` | `books_profile.directors` |
| `directors` for a partnership | B1 | `directors is for a company only` | `books_profile.directors` |
| a director code listed twice | B1 | `'D1' is listed twice` | `books_profile.directors[n]` |
| `drawings` with a code that is not a director | B4 | `category 'drawings' needs a director code` | the row |
| `drawings_partner` of a family counterparty is not a director | B4 | `drawings_partner 'X' of 'FAM1' is not a director` | the row |
| `share_capital` on a debit row | B4 | `category 'share_capital' has no account for a debit row` | the row |
| `share_capital` with a counterparty that is not a shareholder | B4 | `counterparty 'CUS1' has role customer; category 'share_capital' needs shareholder` | the row |

The B4 and B8 reason lines in `books.REASONS` are not changed. A company never reaches B8.

### 5.1 Statement stops for a company, in this order

| Order | Code | Reason (`books-expected.md` section 5) | Row or input | Detail |
|---|---|---|---|---|
| 1 | any B stop | as `books.py` prints it | | |
| 2 | A2 | company year where professional_services is true: audited financial statements are needed, not a statement of accounts | `<label>` | `professional_services is true in the tax-tests result (YA <ya>)` |
| 3 | A3 | company year where the small-company test fails on turnover or fixed assets | `<label>: turnover`, `<label>: fixed assets`, or `<label>: turnover, fixed assets` | `small-company test (2026 law) fails: <parts>`, where each part is `gross turnover <x> above <limit>` or `total fixed assets <x> above <limit>`, joined by `; ` |
| 4 | A1 | as B5 | as B5 | as B5 |
| 5 | A4 | attestation names missing for the statement | `principal officer` | `no attestation file given`, `no attestation name supplied`, or `no director in force on the period's first day` |

- A2 reads `client_values.professional_services` of the `small_company_2026` line.
- A3 compares `client_values.gross_turnover` with the NTA-003 amount, and `client_values.total_fixed_assets` with the NTA-004 amount. Both come from the same line's `amounts`, so the limits are the reference table's, not the script's.
- A turnover equal to the limit passes, and so does a fixed-assets figure equal to its limit.
- A3 is reached only when professional services is false. For a company the signer is a principal officer: at least one director in force on the period's first day (section 20.4).

## 6. Flags: one new flag (set here)

F9, after F8 in the flag order, at the period end, one per director in profile order whose loan account has a debit balance:

`F9: Director's loan account overdrawn at the period end: <code> owes the company <x>, for the accountant`

## 7. Periods

K94 commences on 2025-04-01. It has periods 2025 (2025-04-01 to 2025-12-31, 9 months) and 2026 (calendar year). One bank account BK1 (ledger 1010) opens on 2025-04-01 with a 0.00 balance, so there is no opening position and no O entry.

## 8. Cash book

### 8.1 Period 2025, BK1 (ledger 1010), opening 0.00

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K94-001 | 2025-04-01 | 3010 | 100,000.00 | | 100,000.00 |
| K94-002 | 2025-04-01 | 3010 | 50,000.00 | | 150,000.00 |
| K94-003 | 2025-04-10 | 2700:D1 | 80,000.00 | | 230,000.00 |
| K94-004 | 2025-04-15 | 1500 | | 120,000.00 | 110,000.00 |
| K94-005 | 2025-05-05 | 4000 | 150,000.00 | | 260,000.00 |
| K94-006 | 2025-05-31 | 6100 | | 50.00 | 259,950.00 |
| K94-007 | 2025-06-10 | 6200 | | 30,000.00 | 229,950.00 |
| K94-008 | 2025-07-01 | 5000 | | 25,000.00 | 204,950.00 |
| K94-009 | 2025-08-20 | 2700:D1 | | 40,000.00 | 164,950.00 |
| K94-010 | 2025-09-15 | 4000 | 95,000.55 | | 259,950.55 |
| K94-011 | 2025-10-05 | 6600 | | 12,000.00 | 247,950.55 |
| K94-012 | 2025-12-31 | 6100 | | 50.00 | 247,900.55 |
| Total | | | 475,000.55 | 227,100.00 | 247,900.55 |

Check: receipts 100,000 + 50,000 + 80,000 + 150,000 + 95,000.55 = 475,000.55. Payments 120,000 + 50 + 30,000 + 25,000 + 40,000 + 12,000 + 50 = 227,100.00. 0 + 475,000.55 - 227,100 = 247,900.55. Each balance equals the row's statement balance.

### 8.2 Period 2026, BK1, opening 247,900.55

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K94-101 | 2026-01-20 | 4000 | 210,000.00 | | 457,900.55 |
| K94-102 | 2026-02-10 | 2700:D1 | | 60,000.00 | 397,900.55 |
| K94-103 | 2026-03-15 | 6200 | | 30,000.00 | 367,900.55 |
| K94-104 | 2026-05-05 | 5000 | | 48,500.00 | 319,400.55 |
| K94-105 | 2026-06-30 | 6500 | | 15,000.00 | 304,400.55 |
| K94-106 | 2026-08-10 | 2700:D1 | 15,000.00 | | 319,400.55 |
| K94-107 | 2026-10-01 | 6400 | | 9,999.45 | 309,401.10 |
| K94-109 | 2026-11-20 | 2700:D1 | | 7,000.00 | 302,401.10 |
| K94-108 | 2026-12-31 | 6100 | | 50.00 | 302,351.10 |
| Total | | | 225,000.00 | 170,549.45 | 302,351.10 |

Check: payments 60,000 + 30,000 + 48,500 + 15,000 + 9,999.45 + 7,000 + 50 = 170,549.45. 247,900.55 + 225,000 - 170,549.45 = 302,351.10. K94-109 is dated before K94-108, so it posts first (posting order is date-time, then id).

## 9. Journal

### 9.1 Period 2025

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J25-01 | K94-001 | 1010 | 3010 | 100,000.00 |
| J25-02 | K94-002 | 1010 | 3010 | 50,000.00 |
| J25-03 | K94-003 | 1010 | 2700:D1 | 80,000.00 |
| J25-04 | K94-004 | 1500 | 1010 | 120,000.00 |
| J25-05 | K94-005 | 1010 | 4000 | 150,000.00 |
| J25-06 | K94-006 | 6100 | 1010 | 50.00 |
| J25-07 | K94-007 | 6200 | 1010 | 30,000.00 |
| J25-08 | K94-008 | 5000 | 1010 | 25,000.00 |
| J25-09 | K94-009 | 2700:D1 | 1010 | 40,000.00 |
| J25-10 | K94-010 | 1010 | 4000 | 95,000.55 |
| J25-11 | K94-011 | 6600 | 1010 | 12,000.00 |
| J25-12 | K94-012 | 6100 | 1010 | 50.00 |
| C25-1 | close | 4000 245,000.55 | 5000 25,000.00; 6100 100.00; 6200 30,000.00; 6600 12,000.00; 3900 177,900.55 | 245,000.55 |
| C25-2 | retain | 3900 177,900.55 | 3800 177,900.55 | 177,900.55 |

K94-001 posts as `share_capital` SH1 by its adjustment (F4).

### 9.2 Period 2026

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J26-01 | K94-101 | 1010 | 4000 | 210,000.00 |
| J26-02 | K94-102 | 2700:D1 | 1010 | 60,000.00 |
| J26-03 | K94-103 | 6200 | 1010 | 30,000.00 |
| J26-04 | K94-104 | 5000 | 1010 | 48,500.00 |
| J26-05 | K94-105 | 6500 | 1010 | 15,000.00 |
| J26-06 | K94-106 | 1010 | 2700:D1 | 15,000.00 |
| J26-07 | K94-107 | 6400 | 1010 | 9,999.45 |
| J26-08 | K94-109 | 2700:D1 | 1010 | 7,000.00 |
| J26-09 | K94-108 | 6100 | 1010 | 50.00 |
| C26-1 | close | 4000 210,000.00 | 5000 48,500.00; 6100 50.00; 6200 30,000.00; 6400 9,999.45; 6500 15,000.00; 3900 106,450.55 | 210,000.00 |
| C26-2 | retain | 3900 106,450.55 | 3800 106,450.55 | 106,450.55 |

## 10. Ledgers (balance-sheet accounts; Dr positive)

| Account | Period | Opening | Postings | Closing |
|---|---|---|---|---|
| 1010 BK1 | 2025 | nil | J25 rows as 8.1 | Dr 247,900.55 |
| 1010 BK1 | 2026 | Dr 247,900.55 | J26 rows as 8.2 | Dr 302,351.10 |
| 1500 Fixed assets at cost | 2025 | nil | J25-04 Dr 120,000.00 | Dr 120,000.00 |
| 1500 | 2026 | Dr 120,000.00 | none | Dr 120,000.00 |
| 2700:D1 Director's loan account: D1 | 2025 | nil | J25-03 Cr 80,000.00; J25-09 Dr 40,000.00 | Cr 40,000.00 |
| 2700:D1 | 2026 | Cr 40,000.00 | J26-02 Dr 60,000.00; J26-06 Cr 15,000.00; J26-08 Dr 7,000.00 | Dr 12,000.00 |
| 3010 Share capital | 2025 | nil | J25-01 Cr 100,000.00; J25-02 Cr 50,000.00 | Cr 150,000.00 |
| 3010 | 2026 | Cr 150,000.00 | none | Cr 150,000.00 |
| 3800 Retained result | 2025 | nil | C25-2 Cr 177,900.55 | Cr 177,900.55 |
| 3800 | 2026 | Cr 177,900.55 | C26-2 Cr 106,450.55 | Cr 284,351.10 |
| 3900 Result for the period | each | nil | C<yy>-1 Cr, C<yy>-2 Dr, equal | nil |

D2 has no posting, so it has no ledger. Income and expense accounts close to nil by C<yy>-1. Before closing they hold the balances in section 11.

## 11. Trial balance (before closing entries)

| Account | 2025 Dr | 2025 Cr | 2026 Dr | 2026 Cr |
|---|---|---|---|---|
| 1010 BK1 | 247,900.55 | | 302,351.10 | |
| 1500 Fixed assets at cost | 120,000.00 | | 120,000.00 | |
| 2200, 2300, 2400 | | 0.00 each | | 0.00 each |
| 2700 Directors' loan accounts | | 40,000.00 | 12,000.00 | |
| 3010 Share capital | | 150,000.00 | | 150,000.00 |
| 3150 Gifts received | | 0.00 | | 0.00 |
| 3800 Retained result | | 0.00 | | 177,900.55 |
| 4000 Sales and customer income | | 245,000.55 | | 210,000.00 |
| 4100 Other income | | 0.00 | | 0.00 |
| 5000 Purchases and cost of sales | 25,000.00 | | 48,500.00 | |
| 6100 Bank charges | 100.00 | | 50.00 | |
| 6200 Rent | 30,000.00 | | 30,000.00 | |
| 6300 Transport | 0.00 | | 0.00 | |
| 6400 Utilities | 0.00 | | 9,999.45 | |
| 6500 Wages | 0.00 | | 15,000.00 | |
| 6600 Professional fees | 12,000.00 | | 0.00 | |
| 6800 Interest paid | 0.00 | | 0.00 | |
| 6900 Other expenses | 0.00 | | 0.00 | |
| **Total** | **435,000.55** | **435,000.55** | **537,900.55** | **537,900.55** |

Additions:
- 2025 Dr: 247,900.55 + 120,000 + 25,000 + 100 + 30,000 + 12,000 = 435,000.55. Cr: 40,000 + 150,000 + 245,000.55 = 435,000.55.
- 2026 Dr: 302,351.10 + 120,000 + 12,000 + 48,500 + 50 + 30,000 + 9,999.45 + 15,000 = 537,900.55. Cr: 150,000 + 177,900.55 + 210,000 = 537,900.55.

## 12. Profit and loss account (cash basis)

| Line | 2025 | 2026 |
|---|---|---|
| Sales and customer income | 245,000.55 | 210,000.00 |
| Other income | 0.00 | 0.00 |
| **Total income** | **245,000.55** | **210,000.00** |
| Purchases and cost of sales | 25,000.00 | 48,500.00 |
| Bank charges | 100.00 | 50.00 |
| Rent | 30,000.00 | 30,000.00 |
| Transport | 0.00 | 0.00 |
| Utilities | 0.00 | 9,999.45 |
| Wages | 0.00 | 15,000.00 |
| Professional fees | 12,000.00 | 0.00 |
| Interest paid | 0.00 | 0.00 |
| Other expenses | 0.00 | 0.00 |
| **Total expenses** | **67,100.00** | **103,549.45** |
| **Cash-basis profit** | **177,900.55** | **106,450.55** |

Not in the profit and loss: share capital (K94-001, K94-002), the director's loan movements (K94-003, 009, 102, 106), the family support to D1's loan account (K94-109), and the kiln (K94-004, at cost in 1500).

## 13. Statement of financial position (after closing)

| Line | 2025-12-31 | 2026-12-31 |
|---|---|---|
| Fixed assets at cost | 120,000.00 | 120,000.00 |
| BK1 | 247,900.55 | 302,351.10 |
| **Total assets** | **367,900.55** | **422,351.10** |
| Funds held for others | 0.00 | 0.00 |
| Suspense | 0.00 | 0.00 |
| Reversals clearing | 0.00 | 0.00 |
| Director's loan account D1 | 40,000.00 | -12,000.00 |
| Director's loan account D2 | 0.00 | 0.00 |
| **Total liabilities** | **40,000.00** | **-12,000.00** |
| **Net assets** | **327,900.55** | **434,351.10** |
| Share capital | 150,000.00 | 150,000.00 |
| Gifts received | 0.00 | 0.00 |
| Retained result | 177,900.55 | 284,351.10 |
| **Total equity** | **327,900.55** | **434,351.10** |

**Line order (set here).**
- **Assets:** as B3 2.4.
- **Liabilities:**
  - each loan;
  - each lender opening debt (with an opening position);
  - 2200, 2300, 2400;
  - 2500 and 2600 (with an opening position);
  - then one line per director in profile order, `Director's loan account <code>`, printed as a credit. A debit balance prints with a leading minus, as B3 prints a debit on Suspense.
- **Equity:** 3010 `Share capital`, 3150 `Gifts received`, 3160 (with an opening position), then 3800 `Retained result`.
- **Rounding:** with no share split there is no rounding line for a company.

Checks:
- 2025: 367,900.55 - 40,000 = 327,900.55 = 150,000 + 177,900.55.
- 2026: 422,351.10 + 12,000 = 434,351.10 = 150,000 + 284,351.10.
- Retained result: 0 + 177,900.55 = 177,900.55; 177,900.55 + 106,450.55 = 284,351.10.

## 14. Directors' loan accounts and retained result

| Director | Period | Opening | Paid in (Cr) | Paid out (Dr) | Of which family support | Closing |
|---|---|---|---|---|---|---|
| D1 | 2025 | 0.00 | 80,000.00 (K94-003) | 40,000.00 (K94-009) | none | 40,000.00 |
| D2 | 2025 | 0.00 | 0.00 | 0.00 | none | 0.00 |
| D1 | 2026 | 40,000.00 | 15,000.00 (K94-106) | 67,000.00 (K94-102 60,000.00, K94-109 7,000.00) | 7,000.00 (K94-109) | -12,000.00 |
| D2 | 2026 | 0.00 | 0.00 | 0.00 | none | 0.00 |

Figures print as credits (owed to the director). D1 lent 80,000.00, was repaid 40,000.00, then drew 60,000.00 (40,000.00 clears the loan and 20,000.00 overdraws it). D1 paid back 15,000.00, and the FAM1 support of 7,000.00 is charged to D1. D1 ends 2026 owing the company 12,000.00 (F9).

Retained result:

| Period | Brought forward | Result for the period | Carried forward |
|---|---|---|---|
| 2025 | 0.00 | 177,900.55 | 177,900.55 |
| 2026 | 177,900.55 | 106,450.55 | 284,351.10 |

## 15. Flags

| Period | Flags, in order |
|---|---|
| 2025 | `F4: Adjustment applied: row K94-001, capital_investment_keyword to share_capital, supplied by synthetic on 2026-11-27` |
| 2026 | `F9: Director's loan account overdrawn at the period end: D1 owes the company 12,000.00, for the accountant` |

There is no F3 (suspense nil), F5 (no gift), F1 (no loan) or F2 (FAM1 holds nothing; `family_support` is not a held-out excess).

## 16. Month-end tie-out (B3)

BK1 ledger equals the statement balance at every month end:

| Month end | Balance | Month end | Balance |
|---|---|---|---|
| 2025-04-30 | 110,000.00 | 2026-01-31 | 457,900.55 |
| 2025-05-31 | 259,950.00 | 2026-02-28 | 397,900.55 |
| 2025-06-30 | 229,950.00 | 2026-03-31 | 367,900.55 |
| 2025-07-31 | 204,950.00 | 2026-04-30 | 367,900.55 |
| 2025-08-31 | 164,950.00 | 2026-05-31 | 319,400.55 |
| 2025-09-30 | 259,950.55 | 2026-06-30 | 304,400.55 |
| 2025-10-31 | 247,950.55 | 2026-07-31 | 304,400.55 |
| 2025-11-30 | 247,950.55 | 2026-08-31 | 319,400.55 |
| 2025-12-31 | 247,900.55 | 2026-09-30 | 319,400.55 |
| | | 2026-10-31 | 309,401.10 |
| | | 2026-11-30 | 302,401.10 |
| | | 2026-12-31 | 302,351.10 |

21 month ends, one account.

## 17. Monthly cash flow (lender view)

**Company columns (set here).** The order is Opening, Sales, Other, Held in, Gifts, Share capital, Director in, Loans in, Unsettled in, Operating, Interest, Assets, Principal, Opening creditors, Held out, Director out, Unsettled out, Net, Closing cash.
- 3010 credit is Share capital (in).
- A `2700:<code>` credit is Director in; a debit is Director out (out).
- The partnership's Drawings column is not used for a company.
- The K95 and K92 columns are unchanged.

Only the columns with a figure are shown; the others are nil in every month. "-" is nil.

| Month | Sales | Share capital | Director in | Operating | Assets | Director out | Net | Closing cash |
|---|---|---|---|---|---|---|---|---|
| 2025-04 | - | 150,000.00 | 80,000.00 | - | 120,000.00 | - | 110,000.00 | 110,000.00 |
| 2025-05 | 150,000.00 | - | - | 50.00 | - | - | 149,950.00 | 259,950.00 |
| 2025-06 | - | - | - | 30,000.00 | - | - | -30,000.00 | 229,950.00 |
| 2025-07 | - | - | - | 25,000.00 | - | - | -25,000.00 | 204,950.00 |
| 2025-08 | - | - | - | - | - | 40,000.00 | -40,000.00 | 164,950.00 |
| 2025-09 | 95,000.55 | - | - | - | - | - | 95,000.55 | 259,950.55 |
| 2025-10 | - | - | - | 12,000.00 | - | - | -12,000.00 | 247,950.55 |
| 2025-12 | - | - | - | 50.00 | - | - | -50.00 | 247,900.55 |
| **2025** | **245,000.55** | **150,000.00** | **80,000.00** | **67,100.00** | **120,000.00** | **40,000.00** | **247,900.55** | **247,900.55** |
| 2026-01 | 210,000.00 | - | - | - | - | - | 210,000.00 | 457,900.55 |
| 2026-02 | - | - | - | - | - | 60,000.00 | -60,000.00 | 397,900.55 |
| 2026-03 | - | - | - | 30,000.00 | - | - | -30,000.00 | 367,900.55 |
| 2026-05 | - | - | - | 48,500.00 | - | - | -48,500.00 | 319,400.55 |
| 2026-06 | - | - | - | 15,000.00 | - | - | -15,000.00 | 304,400.55 |
| 2026-08 | - | - | 15,000.00 | - | - | - | 15,000.00 | 319,400.55 |
| 2026-10 | - | - | - | 9,999.45 | - | - | -9,999.45 | 309,401.10 |
| 2026-11 | - | - | - | - | - | 7,000.00 | -7,000.00 | 302,401.10 |
| 2026-12 | - | - | - | 50.00 | - | - | -50.00 | 302,351.10 |
| **2026** | **210,000.00** | **-** | **15,000.00** | **103,549.45** | **-** | **67,000.00** | **54,450.55** | **302,351.10** |

Checks:
- 2025 net: 245,000.55 + 150,000 + 80,000 - 67,100 - 120,000 - 40,000 = 247,900.55.
- 2026 net: 210,000 + 15,000 - 103,549.45 - 67,000 = 54,450.55, and 247,900.55 + 54,450.55 = 302,351.10.
- Operating equals total expenses (no interest) in both periods.

## 18. Hand-off to the accountant (set here: no partner columns for a company)

| Period | Cash-basis profit |
|---|---|
| 2025-04-01 to 2025-12-31 | 177,900.55 |
| 2026-01-01 to 2026-12-31 | 106,450.55 |

## 19. B3 report for K94 (`books_report.py`)

- **Cash book, journal contras, P&L and SoFP:** sections 8, 12 and 13.
- **Customer ledger:**
  - 2025: CUS1 K94-005 150,000.00; CUS2 K94-010 95,000.55 (total 245,000.55);
  - 2026: CUS1 K94-101 210,000.00;
  - unassigned receipts: none.
- **Supplier ledger:**
  - 2025: SUP1 K94-004 120,000.00, K94-008 25,000.00 (total 145,000.00);
  - 2026: SUP1 K94-104 48,500.00;
  - unassigned payments: none, in both periods (`books-expected.md` 3.1 lists only `purchases` rows with no counterparty, and K94-008 and K94-104 name SUP1).
- **Cash flow:** section 17, with the company columns.
- **Hand-off:** section 18.
- **Transactions needing clarification:** no row is listed in either period (no suspense, no interest split, no estimate). Resolved by adjustment: K94-001 (2025), reason `client confirms the credit is SH1's payment for shares (synthetic)`.

## 20. The company statement, K94 period 2026 (done-when)

### 20.1 Inputs

- `K94-books-company.json` as supplied, `--period 2026`.
- `--tax-tests`: the result `tax_tests.py` writes for `K94-tax-tests-2026.json` (YA 2026, 2026 law). Its `small_company_2026` line: result PASS, client values gross_turnover 210000, total_fixed_assets 120000, professional_services false, amounts NTA-003 50,000,000 and NTA-004 250,000,000.
- `--attestation`:

```json
{"signers": [{"signer": "D1", "name": "Director One (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}]}
```

### 20.2 Hand workings

- **Part 3:** section 13, 2026 column. There is no loan and no opening position, so `No loans.`
- **Part 4:** section 12, 2026 column. Then the result line: 106,450.55 goes to the retained result.
- **5.3:** FAM1 has no held balance and one `family_support` row, K94-109, of 7,000.00 to D1's loan account. There is no gift.
- **5.4:** section 14 (2026), then the retained result line.
- **Part 6:** cash at the start is 302,351.10 - 54,450.55 = 247,900.55.
  - Cash in: Sales 210,000.00 and Director in 15,000.00.
  - Cash out: Operating 103,549.45 and Director out 67,000.00.
- **7.2:**
  - BK1: rows K94-101 to K94-109, 9 rows, from 2026-01-20 to 2026-12-31, closing statement balance 302,351.10.
  - Records: the two directors in force on 2026-01-01, then asset FA1. The adjustment row K94-001 is in 2025, so it is not listed.

### 20.3 Statement rules for a company (set here; partnership rules unchanged)

- **Part 2 policies:** the partnership list, with these changes:
  - the funds-held item ends "recorded in the director's loan account of the director named in the books profile";
  - the gifts item ends "held in equity";
  - the drawings item is replaced by two items, on directors' loan accounts and on share capital (text in 20.5).
- **Part 3:** the B3 company lines (section 13), then the lender schedule, or `No loans.`, and the opening-debts table as B5 prints them.
- **Part 4:** the P&L as B5. Then, in place of the partner shares, the line `Result for the period carried to the retained result: <x>.`
- **5.3:** as B5. The partner column is headed `Director (loan account)`, and the support column `Family support (to the loan account)`.
- **5.4, headed `Directors' loan accounts and retained result`:**
  - one row per director in force on the period's first day, in profile order: opening, paid in, paid out, family support and closing, all as credits;
  - then the line `Retained result: brought forward <x>, result for the period <y>, carried forward <z>.`
- **Part 6:** the B3 company columns as lines. Share capital is `Share capital paid in`. Director in is `Director's loan account paid in`, and Director out is `Director's loan account paid out`, with cash out as negative figures.
- **7.1:** four fixed lines (the third is the company's effective-tax-rate line from `03-skill-briefs.md`), then the small-company line from the tax-tests result.
- **7.2:** as B5. In place of partner entries come the directors in force on the period's first day (`from <from> to <to or "open">`).
- **7.3:**
  - the signers are principal officers: each must be a director in force on the period's first day (otherwise an input error, as B5), and at least one is needed (A4);
  - the wording is singular for one signer and plural for more, and the signer cell is `Director <code>`.
- **Summary line on stdout:** as B5.

### 20.4 Signers (set here)

`books-expected.md` section 5 names the A4 signer for a company as "a principal officer" (NTAA s.11(1)(e)). The statement therefore needs one principal officer, not every director. Any director in force on the period's first day may sign, and more than one may.

### 20.5 The file `statement-of-accounts.md`, byte for byte (the block below, each line ended by one LF)

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Statement of accounts: Harmattan Kilnworks Ltd (synthetic), 2026

## 1. Cover

| Item | Detail |
|---|---|
| Entity | Harmattan Kilnworks Ltd (synthetic) |
| Client code | K94 |
| Entity type | company |
| Period | 2026 (2026-01-01 to 2026-12-31) |
| Basis | cash basis, reconstructed from bank statements |
| Status | draft statement of accounts for review, not audited, not attested |

## 2. Statement of accounting policies

- Basis: cash-based reconstruction from bank statements. Income and expenses are recorded when money moves through a bank or wallet account. Unpaid customer invoices, stock and accruals are not recorded.
- Fixed assets are shown at cost. No depreciation is charged. Capital allowances belong to the tax computation.
- Money received for others is a liability (funds held for others), not income. A payment to the same person clears it first; any excess is family support, recorded in the director's loan account of the director named in the books profile.
- Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and the notes flag it.
- Credits that no rule or register entry settles are held in suspense and never counted as sales.
- Transfers between the company's own accounts are neither income nor expense.
- Gifts received are held in equity.
- Money paid by a director to the company, or by the company to a director, goes to that director's loan account. It is neither income nor expense. A debit balance means the director owes the company.
- Share capital is the amount shareholders have paid in through the bank. Shares allotted but not paid for are not recorded.
- Figures are kept exact and rounded to the kobo only when printed. Where printed parts do not add up to a printed total, a rounding line shows the difference; it is display only and not posted.

## 3. Statement of financial position at 2026-12-31

| Line | Amount |
|---|---|
| Fixed assets at cost | 120,000.00 |
| BK1 | 302,351.10 |
| **Total assets** | **422,351.10** |
| Funds held for others | 0.00 |
| Suspense | 0.00 |
| Reversals clearing | 0.00 |
| Director's loan account D1 | -12,000.00 |
| Director's loan account D2 | 0.00 |
| **Total liabilities** | **-12,000.00** |
| **Net assets** | **434,351.10** |
| Share capital | 150,000.00 |
| Gifts received | 0.00 |
| Retained result | 284,351.10 |
| **Total equity** | **434,351.10** |

No loans.

## 4. Profit and loss account (cash basis), 2026-01-01 to 2026-12-31

| Line | Amount |
|---|---|
| Sales and customer income | 210,000.00 |
| Other income | 0.00 |
| **Total income** | **210,000.00** |
| Purchases and cost of sales | 48,500.00 |
| Bank charges | 50.00 |
| Rent | 30,000.00 |
| Transport | 0.00 |
| Utilities | 9,999.45 |
| Wages | 15,000.00 |
| Professional fees | 0.00 |
| Interest paid | 0.00 |
| Other expenses | 0.00 |
| **Total expenses** | **103,549.45** |
| **Cash-basis profit for the period** | **106,450.55** |

Result for the period carried to the retained result: 106,450.55.

## 5. Notes

### 5.1 Basis of preparation

Cash-based reconstruction from the bank statements of BK1. Every bank row is one journal entry, and each account's ledger balance equals its statement balance at every month end of the books.

Flags for the period:

- F9: Director's loan account overdrawn at the period end: D1 owes the company 12,000.00, for the accountant

### 5.2 Loans and interest

No loans.

### 5.3 Family and related-party transfers

| Counterparty | Director (loan account) | Held in | Paid out against the held balance | Family support (to the loan account) | Held at the end | Rows |
|---|---|---|---|---|---|---|
| FAM1 | D1 | 0.00 | 0.00 | 7,000.00 | 0.00 | K94-109 |

No gifts received.

### 5.4 Directors' loan accounts and retained result

| Director | Opening | Paid in | Paid out | Of which family support | Closing |
|---|---|---|---|---|---|
| D1 | 40,000.00 | 15,000.00 | 67,000.00 | 7,000.00 (K94-109) | -12,000.00 |
| D2 | 0.00 | 0.00 | 0.00 | none | 0.00 |

Retained result: brought forward 177,900.55, result for the period 106,450.55, carried forward 284,351.10.

## 6. Statement of cash flows, 2026-01-01 to 2026-12-31

Built from the monthly cash-flow view. Transfers between own accounts and reversed pairs are left out (net nil).

| Line | Amount |
|---|---|
| Cash at the start of the period | 247,900.55 |
| Opening balances brought in | 0.00 |
| Sales and customer income | 210,000.00 |
| Other income | 0.00 |
| Funds held for others received | 0.00 |
| Gifts received | 0.00 |
| Share capital paid in | 0.00 |
| Director's loan account paid in | 15,000.00 |
| Loans received | 0.00 |
| Unsettled receipts (suspense) | 0.00 |
| Operating payments | -103,549.45 |
| Interest paid | 0.00 |
| Fixed assets bought | 0.00 |
| Loan principal repaid | 0.00 |
| Opening creditors paid | 0.00 |
| Funds held for others paid out | 0.00 |
| Director's loan account paid out | -67,000.00 |
| Unsettled payments (suspense) | 0.00 |
| **Net cash flow for the period** | **54,450.55** |
| **Cash at the end of the period** | **302,351.10** |

## 7. Supporting schedules and attestation

### 7.1 Supporting schedules

- Tax computation: supplied by the accountant, not computed here.
- Capital allowances: supplied by the accountant, not computed here.
- Effective tax rate computation: supplied by the accountant, not computed here.
- The cash-basis profit goes to the accountant as the hand-off; the plugin makes no tax adjustment.
- Small-company test (tax tests, YA 2026, 2026 law): PASS; gross turnover 210,000.00, total fixed assets 120,000.00, professional services false.

### 7.2 Evidence index (by reference only)

Bank and wallet statements:

| Account | Ledger | Name | Rows in the period | First row | Last row | Closing statement balance |
|---|---|---|---|---|---|---|
| BK1 | 1010 | Bank current account (synthetic) | 9 | 2026-01-20 | 2026-12-31 | 302,351.10 |

Books profile records relied on:

| Record | Detail | Supplied by | Date |
|---|---|---|---|
| Director D1 | from 2025-04-01 to open | synthetic | 2026-11-27 |
| Director D2 | from 2025-04-01 to open | synthetic | 2026-11-27 |
| Asset FA1 | Kiln (synthetic), cost 120,000.00, row K94-004, bought on 2025-04-15 | synthetic | 2026-11-27 |

### 7.3 Attestation (unsigned)

I, the principal officer of the company named below, declare that the information supplied in this statement of accounts is true and complete.

| Signer | Name | Signature | Date |
|---|---|---|---|
| Director D1 | Director One (synthetic) | not signed | not dated |

The principal officer signs and dates this statement after reviewing it. The plugin never signs, files or sends it.
```

Summary line on stdout: `Statement of accounts: K94, period 2026 (2026-01-01 to 2026-12-31). Draft for review, unsigned.`

With two signers (D1 and D2), the declaration is `We, the principal officers of the company named below, declare that the information supplied in this statement of accounts is true and complete.`, the table has two rows, and the closing line is `Each principal officer signs and dates this statement after reviewing it. The plugin never signs, files or sends it.`

### 20.6 JSON (set here)

**Top-level keys, in order:**
- `status_line`, `statement_status`, `client_code`, `client_name`, `entity`, `period`, `policies`;
- `financial_position` (the B3 object), `loan_schedule`, `income_heading`;
- `profit_and_loss` (the B3 object), `result_carried`, `notes`, `cash_flow`, `supporting`, `attestation`.

There is no `partner_shares` key. `opening_debts` appears after `loan_schedule` only with an opening position, as in B5.

**Other key lists:**
- `notes`: `basis`, `flags`, `loans`, then `opening_debts` (with an opening position only), `family`, `gifts`, `gifts_held`, `directors`, `retained_result`.
- `supporting`: `lines`, `small_company_test`, `bank_statements`, `profile_records`.
- `small_company_test`: `year_of_assessment`, `regime`, `result`, `gross_turnover`, `total_fixed_assets`, `professional_services`.
- Each `attestation.signers` item has `role` `principal officer`.

### 20.7 Period 2025

- **Books:** the 2025 company books are as sections 8 to 18.
- **Statement:** a 2025 statement needs a YA whose tax-tests result is 2026 law. A YA 2025 result is old law, so for 2025 the statement gives the input error of 21.3 (see choice 8).

## 21. A2, A3, A4 and input-error cases (each on the K94 books as supplied, `--period 2026`, unless stated)

### 21.1 Tax-tests variants

Each case changes the values of `K94-tax-tests-2026.json`, and phase 2 runs `tax_tests.py` on the changed file. Unless a case says otherwise, the attestation file is the one in 20.1.

| Case | gross_turnover | total_fixed_assets | professional_services | tax-tests `small_company_2026` | Statement |
|---|---|---|---|---|---|
| T0 | 210000 | 120000 | false | PASS | exit 0, the file of 20.5 |
| T1 | 210000 | 120000 | true | FAIL | A2, ref `2026`, detail `professional_services is true in the tax-tests result (YA 2026)` |
| T2 | 50000000.01 | 120000 | false | FAIL | A3, ref `2026: turnover`, detail `small-company test (2026 law) fails: gross turnover 50,000,000.01 above 50,000,000.00` |
| T3 | 50000000 | 120000 | false | PASS | exit 0; the 7.1 line reads `Small-company test (tax tests, YA 2026, 2026 law): PASS; gross turnover 50,000,000.00, total fixed assets 120,000.00, professional services false.` |
| T4 | 210000 | 250000000.01 | false | FAIL | A3, ref `2026: fixed assets`, detail `small-company test (2026 law) fails: total fixed assets 250,000,000.01 above 250,000,000.00` |
| T5 | 210000 | 250000000 | false | PASS | exit 0; 7.1 reads `... gross turnover 210,000.00, total fixed assets 250,000,000.00, professional services false.` |
| T6 | 60000000 | 300000000 | false | FAIL | A3, ref `2026: turnover, fixed assets`, detail `small-company test (2026 law) fails: gross turnover 60,000,000.00 above 50,000,000.00; total fixed assets 300,000,000.00 above 250,000,000.00` |
| T7 | 60000000 | 300000000 | true | FAIL | A2 (A2 before A3), ref `2026` |

T3 and T5 are the two boundary figures: exactly ₦50,000,000 of turnover and exactly ₦250,000,000 of fixed assets both pass. The tax-tests figures are the accountant's inputs, not the books' turnover (choice 9).

### 21.2 Stop order

| Case | Change | Expected |
|---|---|---|
| O1 | K94-107 category `uncategorized` (suspense Dr 9,999.45 at 2026-12-31), with T1 | A2 |
| O2 | as O1, with T2 | A3, ref `2026: turnover` |
| O3 | as O1, with T0 | A1, ref `2026: 2300 rows K94-107` |
| O4 | T2, no `--attestation` | A3 |
| O5 | T0, no `--attestation` | A4, ref `principal officer`, detail `no attestation file given` |
| O6 | T0, the attestation file with D1's name `" "` | A4, ref `principal officer`, detail `no attestation name supplied` |
| O7 | T0, D1 and D2 with `to` 2025-12-31 (no director in force on 2026-01-01) | A4, ref `principal officer`, detail `no director in force on the period's first day` |
| O8 | K94-101 account `BK9` (B2), with T1 | Stop B2 as `books.py` prints it |

Each stop prints the five stop lines, exits 3, writes nothing and does not create `--out`.

In O3, the A1 ref follows the B5 rule: the rows of the period that post to 2300.

In O6, a blank name counts as missing (B5 rule). D1 is the only signer given, so no principal officer is named.

### 21.3 Input errors (exit 1, stdout empty, `--out` not created)

| Case | stderr |
|---|---|
| no `--tax-tests` for a company | `input error: a company statement needs --tax-tests (the tax_tests.py result for the year)` |
| `--tax-tests` given for K95 (a partnership) | `input error: --tax-tests is for a company statement` |
| the file does not exist | starts `input error: tax-tests: cannot read` |
| not an object with `header` and `lines` | `input error: tax-tests: not a tax_tests.py result (needs header and lines)` |
| header `client_code` K93 | `input error: tax-tests: client_code K93 is not the books client K94` |
| header `entity` partnership | `input error: tax-tests: entity partnership is not company` |
| a YA 2025 result (regime `old law (YA 2023-2025)`) | `input error: tax-tests: regime old law (YA 2023-2025) is not 2026 law; the company statement is built on the 2026 law only` |
| no line with key `small_company_2026` | `input error: tax-tests: no small_company_2026 line` |
| that line's result `STOP` (an input missing in the tax-tests input) | `input error: tax-tests: the small_company_2026 line is STOP: <its note>` |
| an attestation signer that is not a director in force (`SH1`) | `input error: attestation: signer SH1 is not a director in force for the period` |

### 21.4 Books checks (section 5), each a change to the K94 profile or rows in memory

| Case | Change | Expected |
|---|---|---|
| V1 | `directors` removed | B1, ref `books_profile.directors` |
| V2 | K95 with a `directors` list added | B1, ref `books_profile.directors` |
| V3 | a second D1 entry | B1, `'D1' is listed twice`, ref `books_profile.directors[3]` |
| V4 | K94-009 counterparty `SH1` | B4, `category 'drawings' needs a director code`, ref `K94-009` |
| V5 | FAM1 `drawings_partner` `SH1` | B4, `drawings_partner 'SH1' of 'FAM1' is not a director`, ref `K94-109` |
| V6 | K94-012 category `share_capital`, counterparty SH1 | B4, `category 'share_capital' has no account for a debit row`, ref `K94-012` |
| V7 | K94-002 counterparty `CUS1` | B4, `counterparty 'CUS1' has role customer; category 'share_capital' needs shareholder`, ref `K94-002` |
| V8 | K94 with entity `individual` (and no `directors`) | the input error of `books.check_supported`, unchanged (B7) |
| V9 | K94 with `partners` added | B1, `partners is for a partnership only` (as today) |

### 21.5a Variant V10: held out above the held balance, for a company (F2 and reason H wording, set here)

K94 with K94-109 changed to `funds_held_out` (FAM1 holds nothing). The books post it as Dr 2700:D1 7,000.00 and Cr 1010, as K94 does, so every figure of sections 8 to 18 is unchanged. Only these differ:
- 2026 flags: `F2: Funds held out above the held balance: row K94-109, 7,000.00 posted as family support to the director's loan account of D1`, then the F9 line of section 15.
- B3 clarification list: K94-109 is listed with reason H, `Paid out 7,000.00 more than was held for FAM1: posted as family support to the director's loan account of D1`, question `Was the 7,000.00 support from D1, or was more money held for FAM1 that is not in these statements?`. Count: `Listed: 1 row (S 0, I 0, H 1, E 0). Resolved by adjustment: 1.`
- Statement 5.3: the FAM1 row is unchanged (paid out against the held balance 0.00, family support 7,000.00).

### 21.5 Partner report

`books_partners.py` on K94: exit 1, stderr `input error: entity company: the partner report is for a partnership`.

## 22. Planned changes, by file (phase 2, on Anthony's go)

| File | Change |
|---|---|
| `scripts/books_profile.py` | `ROLES` gains `shareholder`. `LISTS` gains `directors` (`code`, `from`, `to`) and `OPTIONAL_LISTS` gains `directors`. B1 checks: a company needs `directors`; `directors` is for a company only; `code` is text, `from` a date, `to` a date or null; a code listed twice. The docstring names job B6. No other key changes, so K95 and K92 profiles pass as today. |
| `scripts/books.py` | `check_supported` accepts `company`; `individual` stays an input error. `CHART` gains 2700, 3010 and 3800. `MAP` gains `share_capital` (credit 3010, required shareholder). For a company: `drawings` needs a director code and posts to `2700:<code>`; family support and held-out excess post to `2700:<drawings_partner>`; `drawings_partner` must be a director (B4 wording in section 5); B8 is skipped. Closing is C1 and C2 `retain` (3900 to 3800), with no C3. The trial-balance order is as section 4, the period's `shares` is `{}`, and F9 is added after F8. `REASONS` is unchanged. The partnership path keeps every line it has today, so K95 stdout stays 382bb616. |
| `scripts/books_report.py` | For a company: the SoFP lines of section 13 (director lines and `Share capital`, `Retained result`); the company cash-flow columns of section 17; the hand-off with no partner columns (section 18); the markdown headings and tables to match. Partnership output unchanged. |
| `scripts/books_partners.py` | A company input is the input error of 21.5. Partnership output unchanged. |
| `scripts/statement_of_accounts.py` | New `--tax-tests FILE` with the checks of 21.3; stops A2 and A3 (section 5.1), placed before A1. The company layout of 20.3: policies, part 3 lines, the result line, 5.3 column names, 5.4 directors and retained result, part 6 lines, 7.1 with the effective-tax-rate and small-company lines, 7.2 directors, 7.3 principal officers. Signers are directors in force; A4 needs at least one. Company JSON keys (20.6). The docstring drops "partnership only". The partnership path is unchanged, so the K95 and K92 statements do not change. |
| `clients/_template.local.md` | The Books profile block gains a `directors` example (marked "company only") and the `shareholder` role. It says the `share_capital` category and `drawings` with a director code are for a company, and that the company statement needs a tax-tests result. |
| `evals/books/` (new) | `test_books_company.py` and `mutate_books_company.py` (books.py, books_profile.py, books_report.py and books_partners.py on K94); B6 tests and mutants added to the statement tests, or a new `test_statement_company.py` (choice 18); the K94 inputs to `evals/books/inputs/` and this file to `evals/books/hand/` at placement. |
| unchanged | `categorize.py`, `tax_tests.py`, `money.py`, `client_register.py`, every reference table, every K95 and K92 hand file. |

## 23. Unchanged by B6

- The K95 fixture (55c298ff) and `books-expected.md` (2f76becf).
- The K95 books stdout (382bb616), the K95 `books-report.md` (b358ec00) and `books-report.json` (a0730296), the K95 `partners-report.md` (`b4-expected.md` section 4), and the K95 2024 statement (`b5-expected.md` section 4).
- The K92 run A, B, C and C2 books and report outputs, and the K92 run B statement (`b5-expected-addendum-2.md` E2).
- Every earlier suite: 20 test files, 442 tests, and `run_old_suites.py` 49.

The B5 test `InputErrors.test_same_as_books` expects a company input to be the books input error. B6 changes that behaviour on purpose (`b5-expected.md` section 8 said so). Phase 2 must change that one test in the plugin copy of `test_statement_of_accounts.py`: the company case goes, and the individual case takes its place. That is a change to a placed, closed file, so it is choice 19 for Anthony. No other earlier test is expected to change.

## 24. Design note: full company books later (written only; nothing here is built in B6)

Today every J entry comes from one bank row, or one own-account pair (`02-build-plan.md` section 2 item 2). Full books add entries with no bank row. They keep the bank tie-out: only bank rows post to a bank ledger, so each bank ledger still equals its statement at every month end.

| Item | Journal | Ledgers and chart | Trial balance and statements | Current rule that would change |
|---|---|---|---|---|
| Customer invoices not yet paid | a new entry kind (for example `S<yy>-nn`), from an invoice register in the profile or a new input: Dr 1100:<customer>, Cr 4000 | 1100 Trade debtors, one sub-ledger per customer | 1100 on the TB and as an asset; sales recognised on invoice. A receipt then clears 1100 instead of crediting 4000 | design decision 1 (cash basis); B3 2.2 (customer ledger = receipts); MAP `customer_income` credit target becomes "1100 when an open invoice exists, else 4000"; decision 15 |
| Supplier bills owed | `P<yy>-nn` entries from a bills register: Dr expense or 5000, Cr 2000:<supplier> | 2000 Trade creditors, sub-ledger per supplier (the B2b rule 2.6 pattern, 2500:<code>, generalised) | 2000 as a liability; payments clear 2000 first, as supplier opening debts do today | B3 2.2 (supplier ledger = payments); `SUPPLIER_CATEGORIES` clearing rule extended from opening debts to bills |
| Depreciation | a period-end entry `D<yy>-nn` per asset: Dr 6700, Cr 1510:<asset> | 1510 Accumulated depreciation, 6700 Depreciation | assets shown at cost less depreciation; 6700 in the P&L | decision 7 ("no depreciation"); the policy text; `assets` profile items gain a method, life and residual value |
| Accruals and prepayments | period-end `A<yy>-nn` entries, reversed in the next period's first entries | 2050 Accruals, 1300 Prepayments | both on the TB and SoFP; the expense moves between periods | the rule that a period's entries are the rows dated in it; the roll-forward then includes reversing entries |
| Stock | a period-end `K<yy>-nn` entry: Dr 1200, Cr 5000 (and its reversal next period), from a stock count in the profile | 1200 Stock | 1200 as an asset; cost of sales becomes purchases less the stock movement | decision 1; the P&L name "Purchases and cost of sales" splits into purchases and the stock adjustment |
| Manual journals | `M<yy>-nn` entries from a journal register in the profile, each with lines, reason, supplied_by and date, checked to balance | any account except a bank ledger (a bank line would break the tie-out) | as posted | decision 2 (two lines from one row); a new stop: a manual journal that does not balance, or touches a bank ledger |

**Shared changes.**
- The journal gains entry kinds besides J, O and C. Closing still runs last.
- Ledgers and the TB need no change of method: they already sum every entry's lines by account.
- The P&L and SoFP already read ledger balances, not rows.
- The statements' "cash basis" status, policies and cover would become "accruals basis", or a mixed basis stated per item.
- The tie-out (B3) stays on bank ledgers only. The rule "postings only" (opening-expected.md rule 2.8) still holds, because no new kind posts to a bank ledger.

**B6 choices that could make this harder, and how B6 avoids them:**
1. **Account codes.** B6 uses 2700, 3010 and 3800 only. It keeps 1100, 1200, 1300, 1510, 2000, 2050 and 6700 free for the items above.
2. **Profit taken from cash columns.** B6 keeps the profit and the retained result from ledger balances (C1 and C2), never from the cash-flow view. So a non-cash entry flows into the retained result with no change.
3. **Entry ids.** B6 adds no new letter. Its closing entry is still C, and `retain` is a row label, not a new kind.
4. **The directors' loan account.** It is a sub-ledger head (`2700:<code>`), like 2200, so a manual journal (for example a director's expense claim) can post to it later.
5. **Statement text.** The company statement takes its figures from the B3 report, not from rows. Adding debtors, creditors or stock lines to B3's SoFP later adds lines to the statement without a new rule there.
6. **Share capital.** B6 records only amounts paid through the bank. Allotted but unpaid shares, and a called-up share capital receivable, would come later as a manual journal (Dr 1150 Share capital unpaid, Cr 3010). B6 does not use 1150.

The B6 done-when does not change.

## 25. Choices set here, for Anthony's ruling

1. A company's officers go in a new `directors` list (code, from, to); there is no share and no B8 check. A director code may appear once.
2. Shareholders are counterparties with a new role `shareholder`. Share capital comes only from a new books category `share_capital` (credit only). `categorize.py` gets no rule in B6; a row reaches it by an adjustment or by its own category.
3. Director's loan account: `drawings` with a director code posts both ways to `2700:<code>`, with no new category. The alternative is a new category `director_loan`, which would need a `categorize.py` change.
4. Family counterparties keep the key `drawings_partner`, which for a company names a director. Family support and held-out excess go to that director's loan account.
5. Chart: 2700 Directors' loan accounts (sub-ledger per director, summed on the TB as 2200 is), 3010 Share capital, 3800 Retained result.
6. Closing for a company: C1 as today, C2 `retain` (3900 to 3800), and no C3. The period's `shares` is `{}`.
7. SoFP: one `Director's loan account <code>` line per director in profile order, under liabilities, printed as a credit. An overdrawn account prints with a leading minus and raises flag F9. The alternative is to move an overdrawn account to assets as "owed by director".
8. B6's company statement accepts a 2026-law tax-tests result only. For a 2025 company period (old law: small company is ₦25,000,000 or less, with no fixed-asset or professional-services test, and NTAA commencement still open for the accountant) the statement is an input error. The alternative is to use the old-law `small_company` line for A3.
9. The statement does not compare the tax-tests gross turnover or fixed assets with the books' figures. It prints the tax-tests figures in 7.1.
10. The YA of the tax-tests result is not checked against the period. The file is the one given, its YA is printed, and the period-to-YA basis is the accountant's.
11. A2 reads `professional_services` from the `small_company_2026` line, and its ref is the period label alone (`b5-expected.md` section 8). A3's ref names the failing parts, and its detail gives the figures and limits from the tax-tests line's `amounts`.
12. Signer: one principal officer suffices (`books-expected.md` section 5, A4). Any director in force on the period's first day may sign. A4's ref is `principal officer`. A new A4 detail covers no director in force on that day.
13. Company attestation wording (singular and plural forms in 20.5), and the signer cell `Director <code>`.
14. Company policy text (20.5): the funds-held and gifts items reworded; the drawings item replaced by two items on directors' loan accounts and share capital.
15. Part 4 ends with `Result for the period carried to the retained result: <x>.` in place of partner shares. 5.4 lists the directors in force with opening, paid in, paid out, family support and closing, then the retained-result line.
16. Part 6 and the B3 cash flow gain the company columns Share capital, Director in and Director out (company only), and the company has no Drawings column. Hand-off: profit only.
17. 7.1 for a company: the effective-tax-rate line, and a small-company line from the tax-tests result (printed figures, no run date or hash).
18. Test layout: a new `test_books_company.py` for the books and B3 changes, and a new `test_statement_company.py` for the statement, each with its own mutation harness. This leaves the placed B5 files unchanged except for the one test in choice 19.
19. B5's placed test `test_same_as_books` expects a company to be an input error. Phase 2 would change its company case to an individual case, which edits one closed, placed file. The alternative is to leave it and let it fail, which is not acceptable, or to supersede it by name in a list as `run_old_suites.py` does.
20. The books partner report refuses a company (exit 1).
21. F9 wording, and its place after F8.
22. For a company, the F2 flag and the B3 reason H say "the director's loan account of <code>" in place of "the drawings of <partner>" (variant V10, 21.5a). The question text keeps its form.
