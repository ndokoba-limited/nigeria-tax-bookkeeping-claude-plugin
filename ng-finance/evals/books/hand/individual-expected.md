# Hand calculation: individual books and statement for K93 (Step 5.5, job B7, phase 1)

Written by hand by Claude on 2026-11-27, before any B7 code exists and before any script has read `K93-books-individual.json` (written by hand in this folder; both hashes logged in `progress.md` before any script runs on them). No script was run to produce any expected value in this file. Every figure is worked here from the fixture rows. Synthetic data only: an invented taxpayer (Taxpayer K93 (synthetic)), an invented partnership PTN1 and invented codes and figures. Nothing comes from a real person, client, bank, employer or counterparty.

Sources:
- `02-build-plan.md` job B7, section 2 items 3 to 6, 8, 10, 14 and 15, and section 4 (A1, A4);
- `books-expected.md` (2f76becf) sections 1 to 7 (rules), 5 (stop wording) and 9 to 19 (layout of the hand books);
- `company-expected.md` (b59e05d8) and its addenda 1 to 6, for the pattern of an entity variant (B6);
- `b3-expected.md` (7d1f121a) section 2; `clarification-expected.md` (4907fce9) sections 1 to 3 and 8;
- `b4-expected.md` (6b5ec4a5) sections 1 to 3 (the shape of a partner result);
- `b5-expected.md` (7f498bc7) sections 1 to 4 and 7, with its addenda;
- `01-decisions-and-facts.md`: NTAA s.13(2)(b) and (d), A271, PAGE IMAGE (an individual's return; for trade or business income, audited financial statements or a statement of accounts attested by the taxpayer).

Choices made here are marked **set here** and listed in section 28 for Anthony's ruling. Phase 2 changes only what sections 25 and 26 list. The partnership and company paths are unchanged, so the K95, K94 and K92 outputs do not change (section 27).

## 1. Input contract for an individual (set here)

1. **Entity.** `books_profile.entity.value` `individual` is accepted by the books. After B7 `books.check_supported` refuses no entity; B9 (any other entity) is unchanged.
2. **No officers.** An individual has no `partners` and no `directors` (B1, as today: `partners is for a partnership only`, `directors is for a company only`). The owner is the taxpayer, who has no code.
3. **Family counterparties.** For an individual a family counterparty takes no `drawings_partner`; giving one stops B1 `drawings_partner is not used for an individual`, ref `books_profile.counterparties[n].drawings_partner`. For a partnership and a company the key stays required.
4. **Two new counterparty roles:** `partnership` (a partnership in which the taxpayer is a partner) and `dividend_payer` (a company that pays the taxpayer a dividend).
5. **A new list key, `partnership_shares`** (an individual only; optional; refused for any other entity, B1 `partnership_shares is for an individual only`). Each item:
   - `id` (text, unique: B1 `'PS1' is listed twice`);
   - `partnership`: a counterparty code of role `partnership` (else B4, section 5);
   - `partner`: the taxpayer's partner code in that partnership's own allocation (text, printed only);
   - `start`, `end`: the partnership's accounting period (dates; `start` after `end` stops B1 `start is after end`, ref `...start`);
   - `amount`: the taxpayer's share of that period's cash-basis profit, in naira, as printed in the partnership's allocation (whole kobo, else B10). A loss share is negative and is allowed (the only signed amount in the profile);
   - `source`: non-empty text naming the allocation it is taken from;
   - `supplied_by`, `date`.
6. **New categories** (books only; `categorize.py` gets no rule in B7, as for `share_capital` in B6: a row reaches them by an adjustment or by its own category). Each is for an individual only; on any other entity it stops B4 `category '<cat>' is for an individual`, checked right after "category has no account", as H1 of B6 does for `share_capital`.
   - `capital_introduced`: a credit only; no counterparty; posts Cr 3100.
   - `partnership_drawing`: a credit only; counterparty required, role `partnership`; posts Cr `1600:<code>`.
   - `dividend_received`: a credit only; counterparty required, role `dividend_payer`; posts Cr 4300.
   - `gift_given`: a debit only; counterparty optional, any known code; posts Dr 3300.
7. **Existing categories for an individual.**
   - `drawings` takes no counterparty (B4 `category 'drawings' takes no counterparty`). A debit posts Dr 3300; a credit (money back to the taxpayer's drawings) posts Cr 3300.
   - `family_support`: counterparty required, role family. A debit posts Dr 3300. A credit posts Cr 3170 Family support received (for a partnership and a company a credit stays "no account for a credit row", B4, unchanged).
   - `funds_held_out`: the held balance of `2200:<code>` is cleared first; any excess posts Dr 3300 (F2, individual wording).
   - Every other category maps as in `books-expected.md` section 3.

## 2. Chart of accounts: additions for an individual (set here)

| Code | Name | Kind |
|---|---|---|
| 1600 | Partnerships: share not yet drawn | asset head; one sub-ledger `1600:<code>` per partnership counterparty, named `Partnership <code>: share not yet drawn`; a credit balance means more cash was drawn than the shares brought in |
| 3100 | Capital introduced | equity: money the taxpayer pays in from outside these accounts; closed to 3200 at the period end (already reserved in `books-expected.md` section 2) |
| 3170 | Family support received | equity: support received from family, not income; carried forward |
| 3200 | Owner's capital account | equity: the taxpayer's capital, carried forward |
| 3300 | Drawings | equity: personal spending, family support paid, gifts given and held-out excess; closed to 3200 at the period end |
| 4200 | Share of partnership profit | income (other source, not the business) |
| 4300 | Dividends received | income (other source, not the business) |

- 32n0 and 33n0 (partner accounts), 2700, 3010 and 3800 (company) are not used for an individual.
- 3150 Gifts received and 3900 Result for the period are used as today.
- The business ("trade") accounts are the existing ones, 4000 and 4100 and 5000 to 6900. 4200 and 4300 are outside the business result.
- 1100, 1150, 1200, 1300, 1510, 2000, 2050 and 6700 stay free for later full books (`company-expected.md` section 24).

## 3. Category-to-account table for an individual (set here)

| Category | Debit row | Credit row | Counterparty |
|---|---|---|---|
| `capital_introduced` | none (B4) | 3100 | none |
| `partnership_drawing` | none (B4) | `1600:<code>` | required, role partnership |
| `dividend_received` | none (B4) | 4300 | required, role dividend_payer |
| `gift_given` | 3300 | none (B4) | optional, any known code |
| `drawings` | 3300 | 3300 | none |
| `family_support` | 3300 | 3170 | required, role family |
| `funds_held_out` | `2200:<code>`, then any excess to 3300 | none | required, role family |

Every other category as `books-expected.md` section 3.

## 4. Posting and closing rules for an individual (set here)

1. Every bank row is one journal entry, as today (J entries; an own-account pair is one entry).
2. **Partnership share entries, kind N.** Each `partnership_shares` item posts one entry with no bank row, dated its `end`, in the books period that holds that date:
   - a profit: Dr `1600:<partnership>`, Cr 4200; a loss: Dr 4200, Cr `1600:<partnership>`;
   - numbered `N<yy>-<n>` in profile order within the period, posted after the period's J entries and before its closing entries;
   - its `rows` value is `["share <id>"]` (for example `["share PS1"]`), so no reader takes it for a row id.
   An `end` outside every books period stops B6 (section 5).
3. **Closing, in this order:**
   - **C<yy>-1 (`close`):** every income and expense account of the individual list (4000, 4100, 4200, 4300, 5000, 6100 to 6600, 6800, 6900) closes to 3900, lines in the same order rule as today.
   - **C<yy>-2 (`result`):** 3900 to 3200. A profit is Dr 3900, Cr 3200; a loss Dr 3200, Cr 3900; nil, no lines.
   - **C<yy>-3 (`capital`):** 3100 to 3200 (Dr 3100, Cr 3200); nil, no lines.
   - **C<yy>-4 (`drawings`):** 3300 to 3200 (Dr 3200, Cr 3300 for a debit balance; the reverse for a credit balance); nil, no lines.
4. **Trial balance (before closing), in this order:** the banks; 1500; 1600 (all partnerships summed, as 2200 is); each loan, then each opening-debt ledger with an opening position; 2200, 2300, 2400, then 2500 and 2600 with an opening position; 3100; 3150; 3160 with an opening position; 3170; 3200; 3300; then 4000, 4100, 4200, 4300, 5000, 6100, 6200, 6300, 6400, 6500, 6600, 6800, 6900.
5. The period object's `shares` is `{}` for an individual, as for a company.
6. The business result is income 4000 and 4100 less expenses 5000 to 6900. The result for the period is the business result plus 4200 plus 4300; it is the figure C2 carries to 3200.

## 5. Stops and checks for an individual (set here; wording follows `books-expected.md` section 5)

`books.REASONS` is not changed. New details:

| Check | Stop | Detail | Ref |
|---|---|---|---|
| `partnership_shares` for a partnership or a company | B1 | `partnership_shares is for an individual only` | `books_profile.partnership_shares` |
| a family counterparty with `drawings_partner`, for an individual | B1 | `drawings_partner is not used for an individual` | `books_profile.counterparties[n].drawings_partner` |
| a share item's `start` after its `end` | B1 | `start is after end` | `books_profile.partnership_shares[n].start` |
| a share id listed twice | B1 | `'PS1' is listed twice` | `books_profile.partnership_shares[n]` |
| a share amount not in whole kobo | B10 | `an amount is not a whole number of kobo` | `books_profile.partnership_shares[n].amount` |
| a share's `end` outside every books period | B6 | `ends on <end>, outside every period` | `books_profile.partnership_shares[n]` |
| a share's partnership not in `counterparties` | B4 | `partnership 'X' is not in books_profile.counterparties` | `books_profile.partnership_shares[n]` |
| a share's partnership with another role | B4 | `counterparty 'CUS1' has role customer; a partnership share needs partnership` | `books_profile.partnership_shares[n]` |
| one of the four new categories on another entity | B4 | `category '<cat>' is for an individual` | the row |
| `drawings` with a counterparty, for an individual | B4 | `category 'drawings' takes no counterparty` (existing text) | the row |

The share checks in B4 run after the row checks and before the opening debts, in profile order. B8 is not reached for an individual (no shares to sum), as for a company.

### 5.1 Statement stops for an individual, in this order

| Order | Code | Ref | Detail |
|---|---|---|---|
| 1 | any B stop | as `books.py` prints it | |
| 2 | A1 | as B5 | as B5 |
| 3 | A4 | `taxpayer` | `no attestation file given` or `no attestation name supplied` |

A2 and A3 are for a company and are not reached. The signer is the taxpayer (`books-expected.md` section 5, A4).

## 6. Flags (set here)

- **F2, individual wording:** `Funds held out above the held balance: row <id>, <excess> posted as family support to the taxpayer's drawings`.
- **F5, individual wording** (the company text, which names no partner): `Gifts received of <x> are held in equity: for the accountant`.
- **F10, new, after F9 in the flag order, one per N entry of the period, in profile order:** `F10: Partnership share brought in with no bank row: <id>, <partnership> (partner <partner>), <amount> for <start> to <end>, for the accountant`.

## 7. Periods

K93 commences on 2024-04-01. Periods: 2024 (2024-04-01 to 2024-12-31, 9 months) and 2025 (calendar year). Two accounts: BK1 (ledger 1010, the business current account) and BK2 (ledger 1020, a personal savings wallet), both opened on 2024-04-01 with a 0.00 balance, so there is no opening position and no O entry.

## 8. The partner result the share comes from (B4 shape, invented)

PTN1 is an invented partnership, "Savanna Weavers (synthetic)", with three partners at 1/3 each. Its allocation is in the shape of `b4-expected.md` section 3 (`periods[].allocation`). Only the item for P2, the taxpayer, is used:

| Period | Start | End | PTN1 profit | P2 share | P2 amount (exact; printed) |
|---|---|---|---|---|---|
| 2024 | 2024-01-01 | 2024-12-31 | 138,750.75 | 1/3 | 46,250.25; 46,250.25 |
| 2025 | 2025-01-01 | 2025-12-31 | 75,000.30 | 1/3 | 25,000.10; 25,000.10 |

Working: 138,750.75 / 3 = 46,250.25 exactly (13,875,075 kobo / 3 = 4,625,025 kobo); 75,000.30 / 3 = 25,000.10 exactly (7,500,030 / 3 = 2,500,010). These are the `amount` of PS1 and PS2.

The partnership's books (its own cash book and P2's current account there) are not part of K93. P2's current account in PTN1's books is the partnership's record; the K93 sub-ledger `1600:PTN1` only holds shares brought in less cash received in K93's own accounts, and is not claimed to equal it (choice 6).

## 9. Cash book

### 9.1 Period 2024, BK1 (ledger 1010), opening 0.00

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K93-001 | 2024-04-01 | 3100 | 50,000.00 | | 50,000.00 |
| K93-002 | 2024-04-15 | 5000 | | 20,000.00 | 30,000.00 |
| K93-003 | 2024-05-02 | 2101 | 100,000.00 | | 130,000.00 |
| K93-004 | 2024-05-20 | 4000 | 85,000.00 | | 215,000.00 |
| K93-005 | 2024-06-05 | 6200 | | 30,000.00 | 185,000.00 |
| K93-006 | 2024-06-30 | 6100 | | 50.00 | 184,950.00 |
| K93-007 | 2024-07-10 | 1020 | | 25,000.00 | 159,950.00 |
| K93-008 | 2024-08-01 | 3150 | 15,000.00 | | 174,950.00 |
| K93-009 | 2024-08-12 | 2101, 6800 | | 26,250.00 | 148,700.00 |
| K93-010 | 2024-09-03 | 4000 | 42,000.50 | | 190,700.50 |
| K93-011 | 2024-09-20 | 3300 | | 10,000.00 | 180,700.50 |
| K93-012 | 2024-11-11 | 1600:PTN1 | 20,000.00 | | 200,700.50 |
| K93-013 | 2024-12-02 | 2300 | 18,000.00 | | 218,700.50 |
| K93-014 | 2024-12-31 | 6100 | | 50.00 | 218,650.50 |
| Total | | | 330,000.50 | 111,350.00 | 218,650.50 |

Check: receipts 50,000 + 100,000 + 85,000 + 15,000 + 42,000.50 + 20,000 + 18,000 = 330,000.50. Payments 20,000 + 30,000 + 50 + 25,000 + 26,250 + 10,000 + 50 = 111,350.00. 0 + 330,000.50 - 111,350.00 = 218,650.50. Each balance equals the row's statement balance.

### 9.2 Period 2024, BK2 (ledger 1020), opening 0.00

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K93-051 | 2024-07-10 | 1010 | 25,000.00 | | 25,000.00 |
| K93-052 | 2024-07-18 | 3300 | | 8,000.00 | 17,000.00 |
| K93-053 | 2024-10-05 | 3300 | | 7,000.00 | 10,000.00 |
| Total | | | 25,000.00 | 15,000.00 | 10,000.00 |

### 9.3 Period 2025, BK1, opening 218,650.50

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K93-101 | 2025-01-14 | 4000 | 120,000.00 | | 338,650.50 |
| K93-102 | 2025-02-03 | 5000 | | 35,000.00 | 303,650.50 |
| K93-103 | 2025-02-20 | 2300 | | 18,000.00 | 285,650.50 |
| K93-104 | 2025-03-15 | 4300 | 9,000.00 | | 294,650.50 |
| K93-105 | 2025-04-10 | 2101 | | 26,000.00 | 268,650.50 |
| K93-106 | 2025-05-05 | 6300 | | 4,500.00 | 264,150.50 |
| K93-107 | 2025-06-12 | 3300 | | 15,000.00 | 249,150.50 |
| K93-108 | 2025-07-01 | 1020 | | 30,000.00 | 219,150.50 |
| K93-109 | 2025-10-15 | 1600:PTN1 | 10,000.00 | | 229,150.50 |
| K93-110 | 2025-11-20 | 6400 | | 9,999.45 | 219,151.05 |
| K93-111 | 2025-12-31 | 6100 | | 50.00 | 219,101.05 |
| Total | | | 139,000.00 | 138,549.45 | 219,101.05 |

Check: payments 35,000 + 18,000 + 26,000 + 4,500 + 15,000 + 30,000 + 9,999.45 + 50 = 138,549.45. 218,650.50 + 139,000.00 - 138,549.45 = 219,101.05.

### 9.4 Period 2025, BK2, opening 10,000.00

| Row | Date | Contra | Receipt | Payment | Balance |
|---|---|---|---|---|---|
| K93-151 | 2025-07-01 | 1010 | 30,000.00 | | 40,000.00 |
| K93-152 | 2025-07-20 | 3170 | 12,000.00 | | 52,000.00 |
| K93-153 | 2025-08-08 | 3300 | | 5,000.00 | 47,000.00 |
| K93-154 | 2025-12-10 | 3300 | | 20,000.00 | 27,000.00 |
| Total | | | 42,000.00 | 25,000.00 | 27,000.00 |

## 10. Journal

### 10.1 Period 2024

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J24-01 | K93-001 | 1010 | 3100 | 50,000.00 |
| J24-02 | K93-002 | 5000 | 1010 | 20,000.00 |
| J24-03 | K93-003 | 1010 | 2101 | 100,000.00 |
| J24-04 | K93-004 | 1010 | 4000 | 85,000.00 |
| J24-05 | K93-005 | 6200 | 1010 | 30,000.00 |
| J24-06 | K93-006 | 6100 | 1010 | 50.00 |
| J24-07 | K93-007, K93-051 | 1020 | 1010 | 25,000.00 |
| J24-08 | K93-052 | 3300 | 1020 | 8,000.00 |
| J24-09 | K93-008 | 1010 | 3150 | 15,000.00 |
| J24-10 | K93-009 | 2101 25,000.00; 6800 1,250.00 | 1010 | 26,250.00 |
| J24-11 | K93-010 | 1010 | 4000 | 42,000.50 |
| J24-12 | K93-011 | 3300 | 1010 | 10,000.00 |
| J24-13 | K93-053 | 3300 | 1020 | 7,000.00 |
| J24-14 | K93-012 | 1010 | 1600:PTN1 | 20,000.00 |
| J24-15 | K93-013 | 1010 | 2300 | 18,000.00 |
| J24-16 | K93-014 | 6100 | 1010 | 50.00 |
| N24-1 | share PS1 | 1600:PTN1 | 4200 | 46,250.25 |
| C24-1 | close | 4000 127,000.50; 4200 46,250.25 | 5000 20,000.00; 6100 100.00; 6200 30,000.00; 6800 1,250.00; 3900 121,900.75 | 173,250.75 |
| C24-2 | result | 3900 121,900.75 | 3200 121,900.75 | 121,900.75 |
| C24-3 | capital | 3100 50,000.00 | 3200 50,000.00 | 50,000.00 |
| C24-4 | drawings | 3200 25,000.00 | 3300 25,000.00 | 25,000.00 |

16 row entries for 17 rows (one transfer pair), one N entry. C24-1 check: 20,000 + 100 + 30,000 + 1,250 + 121,900.75 = 173,250.75 = 127,000.50 + 46,250.25.

### 10.2 Period 2025

| Entry | Row(s) | Debit | Credit | Amount |
|---|---|---|---|---|
| J25-01 | K93-101 | 1010 | 4000 | 120,000.00 |
| J25-02 | K93-102 | 5000 | 1010 | 35,000.00 |
| J25-03 | K93-103 | 2300 | 1010 | 18,000.00 |
| J25-04 | K93-104 | 1010 | 4300 | 9,000.00 |
| J25-05 | K93-105 | 2101 | 1010 | 26,000.00 |
| J25-06 | K93-106 | 6300 | 1010 | 4,500.00 |
| J25-07 | K93-107 | 3300 | 1010 | 15,000.00 |
| J25-08 | K93-108, K93-151 | 1020 | 1010 | 30,000.00 |
| J25-09 | K93-152 | 1020 | 3170 | 12,000.00 |
| J25-10 | K93-153 | 3300 | 1020 | 5,000.00 |
| J25-11 | K93-109 | 1010 | 1600:PTN1 | 10,000.00 |
| J25-12 | K93-110 | 6400 | 1010 | 9,999.45 |
| J25-13 | K93-154 | 3300 | 1020 | 20,000.00 |
| J25-14 | K93-111 | 6100 | 1010 | 50.00 |
| N25-1 | share PS2 | 1600:PTN1 | 4200 | 25,000.10 |
| C25-1 | close | 4000 120,000.00; 4200 25,000.10; 4300 9,000.00 | 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45; 3900 104,450.65 | 154,000.10 |
| C25-2 | result | 3900 104,450.65 | 3200 104,450.65 | 104,450.65 |
| C25-3 | capital | none (no capital introduced) | | 0.00 |
| C25-4 | drawings | 3200 40,000.00 | 3300 40,000.00 | 40,000.00 |

K93-105 is not in L1's `repayments`: the whole 26,000.00 is principal (F1). C25-1 check: 35,000 + 50 + 4,500 + 9,999.45 + 104,450.65 = 154,000.10 = 120,000 + 25,000.10 + 9,000.

## 11. Ledgers (balance-sheet accounts; Dr positive)

Bank ledgers 1010 and 1020 hold the cash book lines of section 9 and the same balances.

| Account | Period | Opening | Postings | Closing |
|---|---|---|---|---|
| 1600:PTN1 Partnership PTN1: share not yet drawn | 2024 | nil | J24-14 Cr 20,000.00; N24-1 Dr 46,250.25 | Dr 26,250.25 |
| 1600:PTN1 | 2025 | Dr 26,250.25 | J25-11 Cr 10,000.00; N25-1 Dr 25,000.10 | Dr 41,250.35 |
| 2101 Loan L1 (LND1) | 2024 | nil | J24-03 Cr 100,000.00; J24-10 Dr 25,000.00 | Cr 75,000.00 |
| 2101 | 2025 | Cr 75,000.00 | J25-05 Dr 26,000.00 | Cr 49,000.00 |
| 2300 Suspense | 2024 | nil | J24-15 Cr 18,000.00 | Cr 18,000.00 |
| 2300 | 2025 | Cr 18,000.00 | J25-03 Dr 18,000.00 | nil |
| 3100 Capital introduced | 2024 | nil | J24-01 Cr 50,000.00; C24-3 Dr 50,000.00 | nil |
| 3100 | 2025 | nil | none | nil |
| 3150 Gifts received | 2024 | nil | J24-09 Cr 15,000.00 | Cr 15,000.00 |
| 3150 | 2025 | Cr 15,000.00 | none | Cr 15,000.00 |
| 3170 Family support received | 2024 | nil | none | nil |
| 3170 | 2025 | nil | J25-09 Cr 12,000.00 | Cr 12,000.00 |
| 3200 Owner's capital account | 2024 | nil | C24-2 Cr 121,900.75; C24-3 Cr 50,000.00; C24-4 Dr 25,000.00 | Cr 146,900.75 |
| 3200 | 2025 | Cr 146,900.75 | C25-2 Cr 104,450.65; C25-4 Dr 40,000.00 | Cr 211,351.40 |
| 3300 Drawings | 2024 | nil | J24-08 Dr 8,000.00; J24-12 Dr 10,000.00; J24-13 Dr 7,000.00; C24-4 Cr 25,000.00 | nil |
| 3300 | 2025 | nil | J25-07 Dr 15,000.00; J25-10 Dr 5,000.00; J25-13 Dr 20,000.00; C25-4 Cr 40,000.00 | nil |
| 3900 Result for the period | each | nil | C<yy>-1 Cr, C<yy>-2 Dr, equal | nil |

Income and expense accounts close to nil by C<yy>-1; before closing they hold the balances in section 12.

## 12. Trial balance (before closing entries)

| Account | 2024 Dr | 2024 Cr | 2025 Dr | 2025 Cr |
|---|---|---|---|---|
| 1010 BK1 | 218,650.50 | | 219,101.05 | |
| 1020 BK2 | 10,000.00 | | 27,000.00 | |
| 1500 Fixed assets at cost | 0.00 | | 0.00 | |
| 1600 Partnerships: share not yet drawn | 26,250.25 | | 41,250.35 | |
| 2101 Loan L1 | | 75,000.00 | | 49,000.00 |
| 2200 Funds held for others | | 0.00 | | 0.00 |
| 2300 Suspense | | 18,000.00 | | 0.00 |
| 2400 Reversals clearing | | 0.00 | | 0.00 |
| 3100 Capital introduced | | 50,000.00 | | 0.00 |
| 3150 Gifts received | | 15,000.00 | | 15,000.00 |
| 3170 Family support received | | 0.00 | | 12,000.00 |
| 3200 Owner's capital account | | 0.00 | | 146,900.75 |
| 3300 Drawings | 25,000.00 | | 40,000.00 | |
| 4000 Sales and customer income | | 127,000.50 | | 120,000.00 |
| 4100 Other income | | 0.00 | | 0.00 |
| 4200 Share of partnership profit | | 46,250.25 | | 25,000.10 |
| 4300 Dividends received | | 0.00 | | 9,000.00 |
| 5000 Purchases and cost of sales | 20,000.00 | | 35,000.00 | |
| 6100 Bank charges | 100.00 | | 50.00 | |
| 6200 Rent | 30,000.00 | | 0.00 | |
| 6300 Transport | 0.00 | | 4,500.00 | |
| 6400 Utilities | 0.00 | | 9,999.45 | |
| 6500 Wages | 0.00 | | 0.00 | |
| 6600 Professional fees | 0.00 | | 0.00 | |
| 6800 Interest paid | 1,250.00 | | 0.00 | |
| 6900 Other expenses | 0.00 | | 0.00 | |
| **Total** | **331,250.75** | **331,250.75** | **376,900.85** | **376,900.85** |

Additions:
- 2024 Dr: 218,650.50 + 10,000 + 26,250.25 + 25,000 + 20,000 + 100 + 30,000 + 1,250 = 331,250.75. Cr: 75,000 + 18,000 + 50,000 + 15,000 + 127,000.50 + 46,250.25 = 331,250.75.
- 2025 Dr: 219,101.05 + 27,000 + 41,250.35 + 40,000 + 35,000 + 50 + 4,500 + 9,999.45 = 376,900.85. Cr: 49,000 + 15,000 + 12,000 + 146,900.75 + 120,000 + 25,000.10 + 9,000 = 376,900.85.

## 13. Profit and loss account of the business (cash basis)

| Line | 2024 | 2025 |
|---|---|---|
| Sales and customer income | 127,000.50 | 120,000.00 |
| Other income | 0.00 | 0.00 |
| **Total income** | **127,000.50** | **120,000.00** |
| Purchases and cost of sales | 20,000.00 | 35,000.00 |
| Bank charges | 100.00 | 50.00 |
| Rent | 30,000.00 | 0.00 |
| Transport | 0.00 | 4,500.00 |
| Utilities | 0.00 | 9,999.45 |
| Wages | 0.00 | 0.00 |
| Professional fees | 0.00 | 0.00 |
| Interest paid | 1,250.00 | 0.00 |
| Other expenses | 0.00 | 0.00 |
| **Total expenses** | **51,350.00** | **49,549.45** |
| **Cash-basis profit of the business** | **75,650.50** | **70,450.55** |

Checks: 2024 127,000.50 - 51,350.00 = 75,650.50; 2025 120,000.00 - 49,549.45 = 70,450.55.

Not in the business profit and loss: the capital introduced (K93-001), the loan received and principal repaid (K93-003, K93-009 principal 25,000.00, K93-105), the own-account transfers (T1, T2), the gift received (K93-008) and given (K93-153), personal spending (K93-011, K93-052, K93-107, K93-154), family support paid (K93-053) and received (K93-152), the cash drawn from PTN1 (K93-012, K93-109), the suspense credit and its return (K93-013, K93-103), and the two other sources of section 14 (the PTN1 share and the dividend). The interest of K93-009 (1,250.00) is a business expense, because L1 is an equipment loan for the business (choice 14).

## 14. Income by source, each period (done-when)

| Source | 2024 | 2025 |
|---|---|---|
| Business (trade): cash-basis profit | 75,650.50 | 70,450.55 |
| Share of partnership profit: PTN1, partner P2 (PS1 2024-01-01 to 2024-12-31; PS2 2025-01-01 to 2025-12-31) | 46,250.25 | 25,000.10 |
| Dividends received: DIV1 | 0.00 | 9,000.00 |
| **Total income from all sources** | **121,900.75** | **104,450.65** |

Checks: 75,650.50 + 46,250.25 = 121,900.75; 70,450.55 + 25,000.10 + 9,000.00 = 104,450.65. Each total equals C<yy>-2, the result carried to 3200.

Receipts that are not income, shown apart:

| Receipt | 2024 | 2025 |
|---|---|---|
| Capital introduced | 50,000.00 (K93-001) | 0.00 |
| Loans received | 100,000.00 (K93-003) | 0.00 |
| Gifts received | 15,000.00 (K93-008) | 0.00 |
| Family support received | 0.00 | 12,000.00 (K93-152) |
| Cash drawn from partnerships | 20,000.00 (K93-012) | 10,000.00 (K93-109) |
| Funds held for others received | 0.00 | 0.00 |
| Unsettled receipts (suspense) | 18,000.00 (K93-013) | 0.00 |
| Own-account transfers received (left out: money moved between BK1 and BK2) | 25,000.00 (K93-051) | 30,000.00 (K93-151) |

Check against the cash books: 2024 receipts BK1 330,000.50 + BK2 25,000.00 = 355,000.50 = sales 127,000.50 + 50,000 + 100,000 + 15,000 + 20,000 + 18,000 + 25,000. 2025 receipts BK1 139,000.00 + BK2 42,000.00 = 181,000.00 = sales 120,000 + dividends 9,000 + 12,000 + 10,000 + 30,000.

**The partnership share is counted once.** In 2025 the share of 25,000.10 is income (N25-1, Cr 4200). The 10,000.00 of cash received from PTN1 (K93-109) is not income: it credits `1600:PTN1` and only reduces the share not yet drawn. The same in 2024: income 46,250.25; cash 20,000.00 not income. Over the two periods income from PTN1 is 71,250.35, cash received 30,000.00, and the difference 41,250.35 is the `1600:PTN1` balance at 2025-12-31.

**Own-account transfers are excluded.** T1 (K93-007 and K93-051, 25,000.00) and T2 (K93-108 and K93-151, 30,000.00) are one entry each, Dr 1020 Cr 1010. They touch no income, expense or equity account.

## 15. Statement of financial position (after closing)

| Line | 2024-12-31 | 2025-12-31 |
|---|---|---|
| Fixed assets at cost | 0.00 | 0.00 |
| BK1 | 218,650.50 | 219,101.05 |
| BK2 | 10,000.00 | 27,000.00 |
| Partnership PTN1: share not yet drawn | 26,250.25 | 41,250.35 |
| **Total assets** | **254,900.75** | **287,351.40** |
| Loan L1 (LND1) | 75,000.00 | 49,000.00 |
| Funds held for others | 0.00 | 0.00 |
| Suspense | 18,000.00 | 0.00 |
| Reversals clearing | 0.00 | 0.00 |
| **Total liabilities** | **93,000.00** | **49,000.00** |
| **Net assets** | **161,900.75** | **238,351.40** |
| Gifts received | 15,000.00 | 15,000.00 |
| Family support received | 0.00 | 12,000.00 |
| Owner's capital account | 146,900.75 | 211,351.40 |
| **Total equity** | **161,900.75** | **238,351.40** |

**Line order (set here).**
- **Assets:** 1500, the banks, then one line per partnership counterparty in profile order whose `1600:<code>` balance is a debit or nil, `Partnership <code>: share not yet drawn`.
- **Liabilities:** each loan; each lender opening debt (with an opening position); 2200, 2300, 2400; 2500 and 2600 (with an opening position); then one line per partnership counterparty whose balance is a credit, `Partnership <code>: drawn ahead of share`, printed as a credit.
- **Equity:** 3150 `Gifts received`, 3160 (with an opening position), 3170 `Family support received`, 3200 `Owner's capital account`. 3100 and 3300 are nil after closing and are not printed.
- **Rounding:** there is no share split, so no rounding line.

Checks:
- 2024: 0 + 218,650.50 + 10,000 + 26,250.25 = 254,900.75; 254,900.75 - 93,000.00 = 161,900.75 = 15,000 + 0 + 146,900.75.
- 2025: 219,101.05 + 27,000 + 41,250.35 = 287,351.40; 287,351.40 - 49,000.00 = 238,351.40 = 15,000 + 12,000 + 211,351.40.

## 16. Owner's capital account, partnership account and loan

Owner's capital account (credits positive):

| Period | Opening | Capital introduced | Result for the period | Drawings | Of which family support paid | Of which gifts given | Closing |
|---|---|---|---|---|---|---|---|
| 2024 | 0.00 | 50,000.00 (K93-001) | 121,900.75 | 25,000.00 (K93-052 8,000.00, K93-011 10,000.00, K93-053 7,000.00) | 7,000.00 (K93-053) | none | 146,900.75 |
| 2025 | 146,900.75 | 0.00 | 104,450.65 | 40,000.00 (K93-107 15,000.00, K93-153 5,000.00, K93-154 20,000.00) | none | 5,000.00 (K93-153) | 211,351.40 |

Checks: 0 + 50,000 + 121,900.75 - 25,000 = 146,900.75; 146,900.75 + 0 + 104,450.65 - 40,000 = 211,351.40.

Partnership PTN1 (`1600:PTN1`, debits positive):

| Period | At the start | Share brought in | Cash drawn | At the end |
|---|---|---|---|---|
| 2024 | 0.00 | 46,250.25 (PS1, N24-1) | 20,000.00 (K93-012) | 26,250.25 |
| 2025 | 26,250.25 | 25,000.10 (PS2, N25-1) | 10,000.00 (K93-109) | 41,250.35 |

Loan L1 (LND1), principal 100,000.00, received on 2024-05-02:

| Period | At the start | Received | Principal repaid | Interest paid | At the end |
|---|---|---|---|---|---|
| 2024 | 0.00 | 100,000.00 (K93-003) | 25,000.00 (K93-009) | 1,250.00 (K93-009, from the schedule) | 75,000.00 |
| 2025 | 75,000.00 | 0.00 | 26,000.00 (K93-105, F1) | 0.00 | 49,000.00 |

## 17. Flags

| Period | Flags, in order |
|---|---|
| 2024 | `F3: Suspense not nil at the period end: 18,000.00, rows K93-013`; `F5: Gifts received of 15,000.00 are held in equity: for the accountant`; `F10: Partnership share brought in with no bank row: PS1, PTN1 (partner P2), 46,250.25 for 2024-01-01 to 2024-12-31, for the accountant` |
| 2025 | `F1: Interest split not supplied: loan L1, row K93-105, whole amount 26,000.00 treated as principal`; `F5: Gifts received of 15,000.00 are held in equity: for the accountant`; `F10: Partnership share brought in with no bank row: PS2, PTN1 (partner P2), 25,000.10 for 2025-01-01 to 2025-12-31, for the accountant` |

There is no F2 (K93-053 is `family_support`, not a held-out excess), no F3 in 2025 (K93-103 returns the 18,000.00, so 2300 is nil at 2025-12-31) and no F4 (no adjustment).

## 18. Month-end tie-out (B3)

Each ledger equals its statement balance at every month end, 2024-04 to 2025-12 (21 month ends for each account, 42 in all).

| Month end | BK1 | BK2 |
|---|---|---|
| 2024-04-30 | 30,000.00 | 0.00 (opening balance; no row yet) |
| 2024-05-31 | 215,000.00 | 0.00 |
| 2024-06-30 | 184,950.00 | 0.00 |
| 2024-07-31 | 159,950.00 | 17,000.00 |
| 2024-08-31 | 148,700.00 | 17,000.00 |
| 2024-09-30 | 180,700.50 | 17,000.00 |
| 2024-10-31 | 180,700.50 | 10,000.00 |
| 2024-11-30 | 200,700.50 | 10,000.00 |
| 2024-12-31 | 218,650.50 | 10,000.00 |
| 2025-01-31 | 338,650.50 | 10,000.00 |
| 2025-02-28 | 285,650.50 | 10,000.00 |
| 2025-03-31 | 294,650.50 | 10,000.00 |
| 2025-04-30 | 268,650.50 | 10,000.00 |
| 2025-05-31 | 264,150.50 | 10,000.00 |
| 2025-06-30 | 249,150.50 | 10,000.00 |
| 2025-07-31 | 219,150.50 | 52,000.00 |
| 2025-08-31 | 219,150.50 | 47,000.00 |
| 2025-09-30 | 219,150.50 | 47,000.00 |
| 2025-10-31 | 229,150.50 | 47,000.00 |
| 2025-11-30 | 219,151.05 | 47,000.00 |
| 2025-12-31 | 219,101.05 | 27,000.00 |

The N entries post no bank line, so the tie-out is unchanged by them (rule "postings only", `opening-expected.md` 2.8).

## 19. Monthly cash flow (lender view)

**Individual columns (set here).** The order is Opening, Sales, Other, Dividends, Partnership drawings, Held in, Gifts, Family support in, Capital introduced, Loans in, Unsettled in, Operating, Interest, Assets, Principal, Opening creditors, Held out, Drawings, Unsettled out, Net, Closing cash.
- 4300 credit is Dividends; a `1600:<code>` credit is Partnership drawings (cash in); 3170 credit is Family support in; 3100 credit is Capital introduced.
- 3300 (personal spending, family support paid, gifts given, held-out excess) is Drawings (out).
- N entries have no bank line and are left out, as C entries are. The K95, K94 and K92 columns are unchanged.

Only the columns with a figure are shown; the others are nil in every month. Cash = BK1 + BK2. "-" is nil.

| Month | Sales | Dividends | Partnership drawings | Gifts | Family support in | Capital introduced | Loans in | Unsettled in | Operating | Interest | Principal | Drawings | Unsettled out | Net | Closing cash |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024-04 | - | - | - | - | - | 50,000.00 | - | - | 20,000.00 | - | - | - | - | 30,000.00 | 30,000.00 |
| 2024-05 | 85,000.00 | - | - | - | - | - | 100,000.00 | - | - | - | - | - | - | 185,000.00 | 215,000.00 |
| 2024-06 | - | - | - | - | - | - | - | - | 30,050.00 | - | - | - | - | -30,050.00 | 184,950.00 |
| 2024-07 | - | - | - | - | - | - | - | - | - | - | - | 8,000.00 | - | -8,000.00 | 176,950.00 |
| 2024-08 | - | - | - | 15,000.00 | - | - | - | - | - | 1,250.00 | 25,000.00 | - | - | -11,250.00 | 165,700.00 |
| 2024-09 | 42,000.50 | - | - | - | - | - | - | - | - | - | - | 10,000.00 | - | 32,000.50 | 197,700.50 |
| 2024-10 | - | - | - | - | - | - | - | - | - | - | - | 7,000.00 | - | -7,000.00 | 190,700.50 |
| 2024-11 | - | - | 20,000.00 | - | - | - | - | - | - | - | - | - | - | 20,000.00 | 210,700.50 |
| 2024-12 | - | - | - | - | - | - | - | 18,000.00 | 50.00 | - | - | - | - | 17,950.00 | 228,650.50 |
| **2024** | **127,000.50** | **-** | **20,000.00** | **15,000.00** | **-** | **50,000.00** | **100,000.00** | **18,000.00** | **50,100.00** | **1,250.00** | **25,000.00** | **25,000.00** | **-** | **228,650.50** | **228,650.50** |
| 2025-01 | 120,000.00 | - | - | - | - | - | - | - | - | - | - | - | - | 120,000.00 | 348,650.50 |
| 2025-02 | - | - | - | - | - | - | - | - | 35,000.00 | - | - | - | 18,000.00 | -53,000.00 | 295,650.50 |
| 2025-03 | - | 9,000.00 | - | - | - | - | - | - | - | - | - | - | - | 9,000.00 | 304,650.50 |
| 2025-04 | - | - | - | - | - | - | - | - | - | - | 26,000.00 | - | - | -26,000.00 | 278,650.50 |
| 2025-05 | - | - | - | - | - | - | - | - | 4,500.00 | - | - | - | - | -4,500.00 | 274,150.50 |
| 2025-06 | - | - | - | - | - | - | - | - | - | - | - | 15,000.00 | - | -15,000.00 | 259,150.50 |
| 2025-07 | - | - | - | - | 12,000.00 | - | - | - | - | - | - | - | - | 12,000.00 | 271,150.50 |
| 2025-08 | - | - | - | - | - | - | - | - | - | - | - | 5,000.00 | - | -5,000.00 | 266,150.50 |
| 2025-10 | - | - | 10,000.00 | - | - | - | - | - | - | - | - | - | - | 10,000.00 | 276,150.50 |
| 2025-11 | - | - | - | - | - | - | - | - | 9,999.45 | - | - | - | - | -9,999.45 | 266,151.05 |
| 2025-12 | - | - | - | - | - | - | - | - | 50.00 | - | - | 20,000.00 | - | -20,050.00 | 246,101.05 |
| **2025** | **120,000.00** | **9,000.00** | **10,000.00** | **-** | **12,000.00** | **-** | **-** | **-** | **49,549.45** | **-** | **26,000.00** | **40,000.00** | **18,000.00** | **17,450.55** | **246,101.05** |

Checks:
- 2024 net: in 127,000.50 + 20,000 + 15,000 + 50,000 + 100,000 + 18,000 = 330,000.50; out 50,100 + 1,250 + 25,000 + 25,000 = 101,350.00; net 228,650.50 = BK1 218,650.50 + BK2 10,000.00.
- 2025 net: in 120,000 + 9,000 + 10,000 + 12,000 = 151,000.00; out 49,549.45 + 26,000 + 40,000 + 18,000 = 133,549.45; net 17,450.55; 228,650.50 + 17,450.55 = 246,101.05 = 219,101.05 + 27,000.00.
- Operating plus interest equals the business's total expenses: 2024 50,100 + 1,250 = 51,350.00; 2025 49,549.45.
- Operating detail: 2024-06 = 30,000 rent + 50 fee.

## 20. B3 report for K93 (`books_report.py`)

- **Cash book, journal contras, P&L of the business and SoFP:** sections 9, 13 and 15.
- **Income by source:** section 14, both tables, per period (set here: a new B3 section `### Income by source`, after the P&L).
- **Customer ledger:** 2024 CUS1 K93-004 85,000.00; CUS2 K93-010 42,000.50 (total 127,000.50); 2025 CUS1 K93-101 120,000.00. Unassigned receipts: none. Customer ledger equals 4000 in each period.
- **Supplier ledger:** 2024 SUP1 K93-002 20,000.00; 2025 SUP1 K93-102 35,000.00. Unassigned payments: none (`books-expected.md` 3.1: only `purchases` rows with no counterparty; K93-005 and K93-106 imply no supplier to name).
- **Cash flow:** section 19, individual columns.
- **Hand-off (set here: no partner columns; the sources in columns):**

| Period | Cash-basis profit of the business | Share of partnership profit | Dividends received | Total income from all sources |
|---|---|---|---|---|
| 2024-04-01 to 2024-12-31 | 75,650.50 | 46,250.25 | 0.00 | 121,900.75 |
| 2025-01-01 to 2025-12-31 | 70,450.55 | 25,000.10 | 9,000.00 | 104,450.65 |

- **Transactions needing clarification:**

| Row | Date | Account | Amount | Narration | Why listed | Question for the client |
|---|---|---|---|---|---|---|
| K93-013 | 2024-12-02 | BK1 | 18,000.00 in | Transfer from SYNTH-X (synthetic) | In suspense: no rule or register entry says what this credit is | Who sent this 18,000.00, and what was it for: a sale, a loan, a gift, money held for someone, or something else? |
| K93-105 | 2025-04-10 | BK1 | 26,000.00 out | Loan repayment LND1 (synthetic) | Interest split not supplied: whole amount treated as principal of L1 (LND1) | How much of this 26,000.00 paid to LND1 was interest? |

  Resolved by adjustment: none. Count: `Listed: 2 rows (S 1, I 1, H 0, E 0). Resolved by adjustment: 0.` K93-103 posts to 2300 but is not listed: suspense is nil at the end of 2025, its period (`clarification-expected.md` section 1, reason S).

## 21. Hand-off and the accountant

The plugin makes no tax adjustment. The accountant receives the business profit and each other source separately (section 20). Whether the PTN1 share is part of the taxpayer's trade or business income for NTAA s.13(2)(d), and the gross amount and any tax credit of the dividend, are the accountant's readings (choice 20).

## 22. How the statement treats the business result and the other sources (set here)

NTAA s.13(2)(d) (`01-decisions-and-facts.md`, A271, page image): for an individual with trade or business income, the return contains audited financial statements or a statement of accounts attested by the taxpayer. So:

1. **The business result is the statement's profit and loss account.** Part 4 is the cash-basis profit and loss account of the business: accounts 4000, 4100 and 5000 to 6900, ending `Cash-basis profit of the business for the period`.
2. **The other sources are shown beside it, not inside it.** After the business table, part 4 gives `Income by source`: the business profit, each partnership share ending in the period (with partnership, partner code and partnership period), each dividend payer, and the total from all sources. The total is the figure carried to the owner's capital account. A partnership share is income of the partnership's trade, evidenced by the partnership's own statement, and a dividend is investment income; neither is mixed into the business lines.
3. **What is not income stays out of both.** Capital introduced, loans, gifts, family support received, funds held, suspense, own-account transfers and cash drawn from a partnership are never in part 4. Part 6 shows them as cash flows, and notes 5.3 to 5.5 explain them.
4. **The statement of financial position is the taxpayer's whole position in these accounts**, business and personal together (one person, one set of accounts), with the share not yet drawn from each partnership as an asset.
5. **Attestation.** The taxpayer signs; there is one signer.

## 23. The individual statement, K93 period 2025 (done-when)

### 23.1 Inputs

- `K93-books-individual.json` as supplied, `--period 2025`, no `--tax-tests`.
- `--attestation`:

```json
{"signers": [{"signer": "taxpayer", "name": "Taxpayer K93 (synthetic)", "supplied_by": "synthetic", "date": "2026-11-27"}]}
```

### 23.2 Hand workings

- **A1:** 2300 and 2400 are nil at 2025-12-31 (section 11), so A1 passes. K93-103 in 2025 returned the 2024 credit.
- **Part 3:** section 15, 2025 column; lender schedule section 16 (L1 at the start 75,000.00, principal repaid 26,000.00, at the end 49,000.00).
- **Part 4:** section 13 and 14, 2025 columns.
- **5.3:** FAM1 has no row in 2025 and nil balances, so it is not listed. FAM2: family support received 12,000.00 (K93-152). No gift received in 2025; GFT1 gift given 5,000.00 (K93-153). 3150 15,000.00 and 3170 12,000.00 at the end.
- **5.4:** section 16, 2025 row.
- **5.5:** section 16, PTN1 2025.
- **5.6:** DIV1 9,000.00 (K93-104).
- **Part 6:** cash at the start 246,101.05 - 17,450.55 = 228,650.50.
- **7.2:** BK1 rows K93-101 to K93-111, 11 rows, 2025-01-14 to 2025-12-31, closing 219,101.05; BK2 rows K93-151 to K93-154, 4 rows, 2025-07-01 to 2025-12-10, closing 27,000.00. Records: PS2 (its end is in 2025), then L1 (received on or before the period end). No asset, no adjustment.

### 23.3 Statement rules for an individual (set here; partnership and company rules unchanged)

- **Part 2 policies:** the twelve items in 23.4, word for word.
- **Part 3:** the B3 individual lines (section 15), then the lender schedule or `No loans.`, and the opening-debts table as B5 prints them.
- **Part 4:** heading as today (`Profit and loss account (cash basis)`, or `Income and expenditure account (cash basis)` when the business's total income is nil); the business lines; the bold last line `Cash-basis profit of the business for the period`. Then `Income by source:` and its table (one line per partnership share item ending in the period, in profile order; one line per dividend payer with a row in the period, in order of first row; the business line always; the total in bold). Then `Result for the period carried to the owner's capital account: <x>.`
- **5.1:** as B5, with a second sentence after the basis sentence: `The share of partnership profit is brought in with no bank row (note 5.5).` (printed only when the period has an N entry).
- **5.3:** the family table has the columns Counterparty, Held in, Paid out against the held balance, Family support paid (to drawings), Family support received (to equity), Held at the end, Rows; a counterparty is listed when it has a row in the period or a held balance not nil at the start or the end. Then the gifts received table (as B5), the gifts given table (`Gift recipient`, `Given in the period`, `Rows`; recipient `none` for a null counterparty), then `Gifts held in equity at the period end: <x>.` when 3150 is not nil, and `Family support received held in equity at the period end: <x>.` when 3170 is not nil. `No gifts received.` when there is no gift received in the period and 3150 is nil.
- **5.4, headed `Owner's capital account`:** one row: opening, capital introduced, result for the period, drawings, of which family support paid, of which gifts given (`none`, or the amount and the rows), closing.
- **5.5, headed `Partnership shares`:** one row per partnership counterparty with a share item ending in the period, a row in the period, or a `1600` balance not nil: at the start, share brought in, cash drawn, at the end, share items, rows. Then the fixed sentence in 23.4. With none: `No partnership shares in the period.`
- **5.6, headed `Dividends received`:** one row per payer with a row in the period: received in the period, rows. Then the fixed sentence in 23.4. With none: `No dividends received.`
- **Part 6:** the individual columns (section 19) as lines, cash out negative.
- **7.1:** three fixed lines (23.4); no effective-tax-rate line and no small-company line.
- **7.2:** as B5; in place of partner or director entries come the partnership share items whose end falls in the period (`Partnership share <id>`, `<partnership>, partner <partner>, <start> to <end>, <amount>: <source>`).
- **7.3:** one signer, the taxpayer; signer cell `Taxpayer`; the wording in 23.4.
- **Summary line on stdout:** as B5.

### 23.4 The file `statement-of-accounts.md`, byte for byte (the block below, each line ended by one LF)

```markdown
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.

# Statement of accounts: Taxpayer K93 (synthetic), 2025

## 1. Cover

| Item | Detail |
|---|---|
| Entity | Taxpayer K93 (synthetic) |
| Client code | K93 |
| Entity type | individual |
| Period | 2025 (2025-01-01 to 2025-12-31) |
| Basis | cash basis, reconstructed from bank statements |
| Status | draft statement of accounts for review, not audited, not attested |

## 2. Statement of accounting policies

- Basis: cash-based reconstruction from bank statements. Income and expenses are recorded when money moves through a bank or wallet account. Unpaid customer invoices, stock and accruals are not recorded.
- Fixed assets are shown at cost. No depreciation is charged. Capital allowances belong to the tax computation.
- Money received for others is a liability (funds held for others), not income. A payment to the same person clears it first; any excess is family support, recorded as the taxpayer's drawings.
- Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and the notes flag it.
- Credits that no rule or register entry settles are held in suspense and never counted as sales.
- Transfers between the taxpayer's own accounts are neither income nor expense.
- Gifts and family support received are held in equity. They are not income.
- Drawings are not expenses. Personal spending, family support paid and gifts given from these accounts are drawings, and they reduce the owner's capital account.
- Money the taxpayer pays in from outside these accounts is capital introduced, not income.
- A share of a partnership's profit is taken from the partnership's own allocation, as supplied, and is income of the period in which the partnership's period ends. It is brought in with no bank row. Cash drawn from the partnership is not income: it reduces the share not yet drawn.
- Dividends are recorded at the cash received. Any tax deducted at source, and the gross amount, are for the accountant.
- Figures are kept exact and rounded to the kobo only when printed. Where printed parts do not add up to a printed total, a rounding line shows the difference; it is display only and not posted.

## 3. Statement of financial position at 2025-12-31

| Line | Amount |
|---|---|
| Fixed assets at cost | 0.00 |
| BK1 | 219,101.05 |
| BK2 | 27,000.00 |
| Partnership PTN1: share not yet drawn | 41,250.35 |
| **Total assets** | **287,351.40** |
| Loan L1 (LND1) | 49,000.00 |
| Funds held for others | 0.00 |
| Suspense | 0.00 |
| Reversals clearing | 0.00 |
| **Total liabilities** | **49,000.00** |
| **Net assets** | **238,351.40** |
| Gifts received | 15,000.00 |
| Family support received | 12,000.00 |
| Owner's capital account | 211,351.40 |
| **Total equity** | **238,351.40** |

Loans owed (lender schedule):

| Loan | Lender | Principal | Received on | At the start | Received in the period | Principal repaid | Interest paid | At the end |
|---|---|---|---|---|---|---|---|---|
| L1 | LND1 | 100,000.00 | 2024-05-02 | 75,000.00 | 0.00 | 26,000.00 | 0.00 | 49,000.00 |

## 4. Profit and loss account (cash basis), 2025-01-01 to 2025-12-31

| Line | Amount |
|---|---|
| Sales and customer income | 120,000.00 |
| Other income | 0.00 |
| **Total income** | **120,000.00** |
| Purchases and cost of sales | 35,000.00 |
| Bank charges | 50.00 |
| Rent | 0.00 |
| Transport | 4,500.00 |
| Utilities | 9,999.45 |
| Wages | 0.00 |
| Professional fees | 0.00 |
| Interest paid | 0.00 |
| Other expenses | 0.00 |
| **Total expenses** | **49,549.45** |
| **Cash-basis profit of the business for the period** | **70,450.55** |

Income by source:

| Source | Amount |
|---|---|
| Business (trade): cash-basis profit | 70,450.55 |
| Share of partnership profit: PTN1, partner P2, 2025-01-01 to 2025-12-31 | 25,000.10 |
| Dividends received: DIV1 | 9,000.00 |
| **Total income from all sources** | **104,450.65** |

Result for the period carried to the owner's capital account: 104,450.65.

## 5. Notes

### 5.1 Basis of preparation

Cash-based reconstruction from the bank statements of BK1 and BK2. Every bank row is one journal entry, and each account's ledger balance equals its statement balance at every month end of the books. The share of partnership profit is brought in with no bank row (note 5.5).

Flags for the period:

- F1: Interest split not supplied: loan L1, row K93-105, whole amount 26,000.00 treated as principal
- F5: Gifts received of 15,000.00 are held in equity: for the accountant
- F10: Partnership share brought in with no bank row: PS2, PTN1 (partner P2), 25,000.10 for 2025-01-01 to 2025-12-31, for the accountant

### 5.2 Loans and interest

- L1 (LND1): rows in the period K93-105
- F1: Interest split not supplied: loan L1, row K93-105, whole amount 26,000.00 treated as principal

### 5.3 Family and related-party transfers

| Counterparty | Held in | Paid out against the held balance | Family support paid (to drawings) | Family support received (to equity) | Held at the end | Rows |
|---|---|---|---|---|---|---|
| FAM2 | 0.00 | 0.00 | 0.00 | 12,000.00 | 0.00 | K93-152 |

| Gift recipient | Given in the period | Rows |
|---|---|---|
| GFT1 | 5,000.00 | K93-153 |

Gifts held in equity at the period end: 15,000.00.

Family support received held in equity at the period end: 12,000.00.

### 5.4 Owner's capital account

| Opening | Capital introduced | Result for the period | Drawings | Of which family support paid | Of which gifts given | Closing |
|---|---|---|---|---|---|---|
| 146,900.75 | 0.00 | 104,450.65 | 40,000.00 | none | 5,000.00 (K93-153) | 211,351.40 |

### 5.5 Partnership shares

| Partnership | At the start | Share brought in | Cash drawn | At the end | Share items | Rows |
|---|---|---|---|---|---|---|
| PTN1 | 26,250.25 | 25,000.10 | 10,000.00 | 41,250.35 | PS2 | K93-109 |

The share brought in is income of the period (part 4). The cash drawn is not income: it reduces the share not yet drawn, so the share is counted once.

### 5.6 Dividends received

| Payer | Received in the period | Rows |
|---|---|---|
| DIV1 | 9,000.00 | K93-104 |

Dividends are shown at the cash received. Any tax deducted at source, and the gross amount, are for the accountant.

## 6. Statement of cash flows, 2025-01-01 to 2025-12-31

Built from the monthly cash-flow view. Transfers between own accounts and reversed pairs are left out (net nil).

| Line | Amount |
|---|---|
| Cash at the start of the period | 228,650.50 |
| Opening balances brought in | 0.00 |
| Sales and customer income | 120,000.00 |
| Other income | 0.00 |
| Dividends received | 9,000.00 |
| Cash drawn from partnerships | 10,000.00 |
| Funds held for others received | 0.00 |
| Gifts received | 0.00 |
| Family support received | 12,000.00 |
| Capital introduced | 0.00 |
| Loans received | 0.00 |
| Unsettled receipts (suspense) | 0.00 |
| Operating payments | -49,549.45 |
| Interest paid | 0.00 |
| Fixed assets bought | 0.00 |
| Loan principal repaid | -26,000.00 |
| Opening creditors paid | 0.00 |
| Funds held for others paid out | 0.00 |
| Drawings, family support paid and gifts given | -40,000.00 |
| Unsettled payments (suspense) | -18,000.00 |
| **Net cash flow for the period** | **17,450.55** |
| **Cash at the end of the period** | **246,101.05** |

## 7. Supporting schedules and attestation

### 7.1 Supporting schedules

- Tax computation: supplied by the accountant, not computed here.
- Capital allowances: supplied by the accountant, not computed here.
- The cash-basis profit of the business and the income by source go to the accountant as the hand-off; the plugin makes no tax adjustment.

### 7.2 Evidence index (by reference only)

Bank and wallet statements:

| Account | Ledger | Name | Rows in the period | First row | Last row | Closing statement balance |
|---|---|---|---|---|---|---|
| BK1 | 1010 | Business current account (synthetic) | 11 | 2025-01-14 | 2025-12-31 | 219,101.05 |
| BK2 | 1020 | Personal savings wallet (synthetic) | 4 | 2025-07-01 | 2025-12-10 | 27,000.00 |

Books profile records relied on:

| Record | Detail | Supplied by | Date |
|---|---|---|---|
| Partnership share PS2 | PTN1, partner P2, 2025-01-01 to 2025-12-31, 25,000.10: B4 partner report of PTN1 (synthetic), period 2025, partner P2 | synthetic | 2026-11-27 |
| Loan L1 | LND1, principal 100,000.00, received on 2024-05-02 | synthetic | 2026-11-27 |

### 7.3 Attestation (unsigned)

I, the taxpayer named below, declare that the information supplied in this statement of accounts is true and complete.

| Signer | Name | Signature | Date |
|---|---|---|---|
| Taxpayer | Taxpayer K93 (synthetic) | not signed | not dated |

The taxpayer signs and dates this statement after reviewing it. The plugin never signs, files or sends it.
```

Summary line on stdout: `Statement of accounts: K93, period 2025 (2025-01-01 to 2025-12-31). Draft for review, unsigned.`

### 23.5 JSON (set here)

**Top-level keys, in order:**
- `status_line`, `statement_status`, `client_code`, `client_name`, `entity`, `period`, `policies`;
- `financial_position` (the B3 object), `loan_schedule`, then `opening_debts` with an opening position only, `income_heading`;
- `profit_and_loss` (the B3 object), `income_by_source`, `result_carried`, `notes`, `cash_flow`, `supporting`, `attestation`.

There is no `partner_shares` key.

**Other key lists:**
- `income_by_source`: `{business, sources, total}`; `sources` a list of `{kind, counterparty, item, detail, amount}` with `kind` `partnership_share` or `dividend`, `item` the share id or null.
- `notes`: `basis`, `flags`, `loans`, then `opening_debts` (with an opening position only), `family`, `gifts`, `gifts_given`, `gifts_held`, `family_support_held`, `owner_capital`, `partnerships`, `dividends`.
- `supporting`: `lines`, `bank_statements`, `profile_records`.
- `attestation.signers`: one item, `signer` `taxpayer`, `role` `taxpayer`.

### 23.6 Period 2024

- **Books:** as sections 9 to 20.
- **Statement:** stops A1. Stdout, five lines, exit 3, nothing written, `--out` not created:

```
Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: not audited accounts, not an attestation and not tax advice.
Stop: A1
Reason: statement of accounts requested while suspense or reversals clearing is not nil
Row or input: 2024: 2300 rows K93-013
Detail: suspense not nil at the period end
```

## 24. Variants (each a change to K93, or to K95 where stated, in memory; books runs as `books.py` unless stated)

### 24.1 Profile and books stops

| Case | Change | Expected |
|---|---|---|
| W1 | K93 with a `partners` list added | B1, `partners is for a partnership only`, ref `books_profile.partners` |
| W2 | K93 with a `directors` list added | B1, `directors is for a company only`, ref `books_profile.directors` |
| W3 | FAM1 `drawings_partner` `P1` | B1, `drawings_partner is not used for an individual`, ref `books_profile.counterparties[8].drawings_partner` |
| W4 | K95 with `partnership_shares` `[]` added | B1, `partnership_shares is for an individual only`, ref `books_profile.partnership_shares` |
| W5 | PS1 `start` 2025-01-01 | B1, `start is after end`, ref `books_profile.partnership_shares[1].start` |
| W6 | PS2 `id` `PS1` | B1, `'PS1' is listed twice`, ref `books_profile.partnership_shares[2]` |
| W7 | PS1 `amount` 46250.255 | B10, `an amount is not a whole number of kobo`, ref `books_profile.partnership_shares[1].amount` |
| W8 | PS2 `start` 2026-01-01, `end` 2026-12-31 | B6, ref `books_profile.partnership_shares[2]`, detail `ends on 2026-12-31, outside every period` |
| W9 | PS1 `partnership` `PTN9` | B4, ref `books_profile.partnership_shares[1]`, detail `partnership 'PTN9' is not in books_profile.counterparties` |
| W10 | PS1 `partnership` `CUS1` | B4, ref `books_profile.partnership_shares[1]`, detail `counterparty 'CUS1' has role customer; a partnership share needs partnership` |
| W11 | K93-011 counterparty `FAM1` | B4, ref `K93-011`, detail `category 'drawings' takes no counterparty` |
| W12a | K95, K95-103 category `capital_introduced` | B4, ref `K95-103`, detail `category 'capital_introduced' is for an individual` |
| W12b | K95, K95-103 category `dividend_received` | B4, ref `K95-103`, detail `category 'dividend_received' is for an individual` |
| W12c | K95, K95-103 category `partnership_drawing` | B4, ref `K95-103`, detail `category 'partnership_drawing' is for an individual` |
| W12d | K95, K95-105 category `gift_given` | B4, ref `K95-105`, detail `category 'gift_given' is for an individual` |
| W12e | K94, K94-101 category `capital_introduced` | B4, ref `K94-101`, detail `category 'capital_introduced' is for an individual` |
| W13 | K93-014 category `capital_introduced` | B4, ref `K93-014`, detail `category 'capital_introduced' has no account for a debit row` |
| W14 | K93-012 counterparty `CUS1` | B4, ref `K93-012`, detail `counterparty 'CUS1' has role customer; category 'partnership_drawing' needs partnership` |
| W15 | K93-104 counterparty null | B4, ref `K93-104`, detail `category 'dividend_received' needs a counterparty` |
| W16 | K95, K95-010 category `family_support` (a credit, FAM1) | B4, ref `K95-010`, detail `category 'family_support' has no account for a credit row` (unchanged for a partnership) |
| W17 | K93-152 (a credit) category `gift_given` | B4, ref `K93-152`, detail `category 'gift_given' has no account for a credit row` |

### 24.2 Variant WL: a loss share

PS2 `amount` -25000.1 (PTN1 made a loss in 2025). By hand:
- N25-1: Dr 4200 25,000.10, Cr `1600:PTN1` 25,000.10.
- 2025 income by source: business 70,450.55; share of partnership profit -25,000.10; dividends 9,000.00; total 54,450.45 (70,450.55 - 25,000.10 = 45,450.45; + 9,000 = 54,450.45).
- `1600:PTN1` at 2025-12-31: 26,250.25 - 10,000.00 - 25,000.10 = -8,749.85, a credit: the SoFP shows `Partnership PTN1: drawn ahead of share` 8,749.85 under liabilities, after Reversals clearing, and no PTN1 asset line.
- Owner's capital: 146,900.75 + 54,450.45 - 40,000.00 = 161,351.20.
- SoFP 2025: assets 0 + 219,101.05 + 27,000.00 = 246,101.05; liabilities 49,000.00 + 8,749.85 = 57,749.85; net assets 188,351.20 = 15,000 + 12,000 + 161,351.20.
- C25-1: Dr 4000 120,000.00; Dr 4300 9,000.00 | Cr 4200 25,000.10; Cr 5000 35,000.00; 6100 50.00; 6300 4,500.00; 6400 9,999.45; 3900 54,450.45 (129,000.00 on each side).
- F10 for 2025: `F10: Partnership share brought in with no bank row: PS2, PTN1 (partner P2), -25,000.10 for 2025-01-01 to 2025-12-31, for the accountant`.
- 2024 unchanged.

### 24.3 Variant WH: held out above the held balance, for an individual

K93-053 changed to `funds_held_out` (FAM1 holds nothing). The books post it as Dr 3300 7,000.00 and Cr 1020, as K93 does, so every figure of sections 9 to 20 is unchanged. Only these differ:
- 2024 flags: `F2: Funds held out above the held balance: row K93-053, 7,000.00 posted as family support to the taxpayer's drawings` first, then F3, F5 and F10 as section 17.
- B3 clarification list: K93-053 is listed first (2024-10-05, before K93-013 on 2024-12-02 in posting order) with reason H, `Paid out 7,000.00 more than was held for FAM1: posted as family support to the taxpayer's drawings`, question `Was the 7,000.00 support from the taxpayer, or was more money held for FAM1 that is not in these statements?`. Count: `Listed: 3 rows (S 1, I 1, H 1, E 0). Resolved by adjustment: 0.`

### 24.4 Statement cases (`statement_of_accounts.py`, K93)

| Case | Change | Expected |
|---|---|---|
| WS1 | `--period 2024` | A1, stdout as 23.6 |
| WS2 | `--period 2025`, no `--attestation` | A4, ref `taxpayer`, detail `no attestation file given` |
| WS3 | `--period 2025`, the taxpayer's name `" "` | A4, ref `taxpayer`, detail `no attestation name supplied` |
| WS4 | `--period 2025`, signer `P2` | exit 1, stderr `input error: attestation: signer P2 is not the taxpayer` |
| WS5 | `--period 2025`, `--tax-tests` given | exit 1, stderr `input error: --tax-tests is for a company statement` (unchanged) |

Each stop prints the five stop lines, exits 3, writes nothing and does not create `--out`. Each input error exits 1 with stdout empty and does not create `--out`.

### 24.5 Partner report

`books_partners.py` on K93: exit 1, stderr `input error: entity individual: the partner report is for a partnership`.

## 25. Planned changes, by file (phase 2, on Anthony's go)

| File | Change |
|---|---|
| `scripts/books_profile.py` | `ROLES` gains `partnership` and `dividend_payer`. `LISTS` gains `partnership_shares` (`id`, `partnership`, `partner`, `start`, `end`, `amount`, `source`); `OPTIONAL_LISTS` gains it. B1: `partnership_shares` for an individual only; for an individual a family counterparty takes no `drawings_partner` (refused), while for a partnership and a company it stays required; `id`, `partnership`, `partner` and `source` text; `start` and `end` dates, `start` not after `end`; `amount` a number; an id listed twice. `_amounts`: the share amount is checked for whole kobo but not for sign. Docstring names job B7. |
| `scripts/books.py` | `check_supported` accepts `individual` (no entity input error is left; the partner-count check stays for a partnership). `CHART` gains 1600, 3100, 3170, 3200, 3300, 4200, 4300. `MAP` gains `capital_introduced`, `partnership_drawing`, `dividend_received`, `gift_given`; each is refused on another entity (B4, section 5). For an individual: `drawings` takes no counterparty and posts to 3300; `family_support` debit to 3300 and credit to 3170; held-out excess to 3300 with the F2 individual wording; the `drawings_partner` check is skipped; B8 is skipped. The share checks (B6, then B4 after the rows); N entries; the individual income-and-expense list (`PL_ACCOUNTS` plus 4200 and 4300, used for an individual only); closing C1 to C4 (section 4); the trial-balance order of section 4; `shares` `{}`; F5 company wording for an individual; F10 after F9. `REASONS` is unchanged. The partnership and company paths keep every line they have today, so K95 stdout stays 382bb616. |
| `scripts/books_report.py` | For an individual: the SoFP lines of section 15; the P&L object keeps the business lines and gains `income_by_source` and the not-income table (section 14) in JSON and as a new markdown section per period; the individual cash-flow columns of section 19; the hand-off of section 20; clarification reason H in the individual wording (24.3). Every reader of the journal skips N entries where it skips C entries (`cash_book`, `cash_flow`, the customer and supplier ledgers, `clarifications`). Partnership and company output unchanged. |
| `scripts/books_partners.py` | An individual input is the input error of 24.5 (as a company is today). Partnership output unchanged. |
| `scripts/statement_of_accounts.py` | The individual layout of 23.3 and 23.4: policies, part 3 lines, part 4 with the business profit line, income by source and the result line, 5.1 second sentence, 5.3 columns and gift lines, 5.4 owner's capital, 5.5 partnerships, 5.6 dividends, part 6 lines, 7.1, 7.2 share records, 7.3 taxpayer. A4 for the taxpayer and the signer input error (24.4). Individual JSON keys (23.5). `entries()` excludes N entries from the family, gift and loan notes as it does C entries, except where 5.5 reads them. Docstring updated. The partnership and company paths are unchanged, so the K95, K92 and K94 statements do not change. |
| `clients/_template.local.md` | The Books profile block gains a `partnership_shares` example (marked "individual only"), the `partnership` and `dividend_payer` roles, and a note that an individual's family counterparty has no `drawings_partner`. It lists the four new categories as individual only. |
| `evals/books/` (new) | `test_books_individual.py` and `mutate_books_individual.py` (books.py, books_profile.py, books_report.py and books_partners.py on K93 and the variants of 24.1 to 24.3 and 24.5); `test_statement_individual.py` and `mutate_statement_individual.py` (23.4, 23.5, 23.6, 24.4); K93 to `evals/books/inputs/` and this file to `evals/books/hand/` at placement. |
| earlier tests | the seven test functions of section 26 (closed, placed files; choice 25). |
| unchanged | `categorize.py`, `tax_tests.py`, `money.py`, `partner_allocation.py`, `client_register.py`, every reference table, every K95, K94 and K92 hand file and fixture. |

## 26. Earlier tests that encode today's individual input error

Today `books.check_supported` gives `input error: entity individual: company and individual books are built in jobs B6 and B7` (exit 1). Every placed test that sends an individual there does so with K95 or K94 relabelled `individual`. After B7 such a profile no longer reaches `check_supported`: K95's and K94's family counterparties carry `drawings_partner`, which stops B1 for an individual (W3 rule), and K95's drawings rows name a partner, which stops B4 (W11 rule). So each case fails as written. The B6 cases H3 and J1 to J3 are among them.

Proposed change (set here): each test keeps its purpose, "a books input error is exit 1 and passes through unchanged", with an input error that survives B7: K95 with its first account's ledger (`books_profile.accounts[1].ledger`, numbered from 1 as the refs are) set to `"1500"`, stderr `input error: books_profile.accounts[1].ledger must be a 1000s code other than 1500`. The two profile-only tests drop the `drawings_partner` keys before asserting that an individual passes.

| File (placed hash) | Test | Today | Change |
|---|---|---|---|
| `test_books_b2b.py` (0e3fbd76) | `Cases.test_command_line` (B6 H3) | K95 as individual, exit 1, stderr starts `input error: entity` | K95 with `accounts[1].ledger` `"1500"`; exit 1; stderr starts `input error: books_profile.accounts[1].ledger` |
| `test_books_stops.py` (4a028030) | `CommandLine.test_exit_1_cases` (B6 H3) | as above | as above |
| `test_books_partners.py` (9940d49e) | `Addendum.test_profile_stops_pass_through`, E2b case (B6 J3) | K95 as individual; exit 1; the E2b text with `individual` | K95 with `accounts[1].ledger` `"1500"`; `same_as_books`; exit 1; stderr as above (from this file, section 26) |
| `test_books_profile.py` (e27cc62a) | `Profile.test_partners_only_for_a_partnership` (B6 placement edit 2) | K95 profile as individual: B1 partners; without partners it passes | the first assertion unchanged; before `assertIsNone`, the `drawings_partner` keys of FAM1 and FAM2 are removed |
| `test_books_company.py` (f4190344) | `test_v8_individual_and_v9` | K94 as individual (no directors): the input error text of addendum 3 J2 | K94 as individual: B1, ref `books_profile.counterparties[6].drawings_partner`, detail `drawings_partner is not used for an individual`; V9 unchanged |
| `test_books_company.py` (f4190344) | `test_profile_partners_and_directors` | K95 profile as individual, without partners: passes | the `drawings_partner` keys of FAM1 and FAM2 removed before `assertIsNone` |
| `test_statement_of_accounts.py` (0d74d5d9) | `InputErrors.test_same_as_books` (B6 choice 19) | K95 as individual: the statement's stderr equals the books input error, books exit 1 | K95 with `accounts[1].ledger` `"1500"` in place of the individual case |

- `run_old_suites.py` (33c06ae1) runs the plugin's `test_books_profile.py`, so it needs no change once that test is changed; its count stays 49.
- The hand files `company-expected.md` 21.4 V8 and `company-expected-addendum-3.md` J2 stay as written (they record B6); this file supersedes them for B7.
- In the review folder the changed copies run with `BOOKS_DIR` set to `review/b7`, and the placed originals of these seven tests are expected to fail on exactly these cases and nothing else, as in B6.

## 27. Unchanged by B7

- The K95 fixture (55c298ff), `books-expected.md` (2f76becf), the K95 books stdout (382bb616), the K95 `books-report.md` (b358ec00) and `books-report.json` (a0730296), the K95 partners report and the K95 2024 statement.
- The K94 fixture (aba7e4de) and K94 tax-tests input (39fb70cd), `company-expected.md` and its addenda, the K94 books, report and 2026 statement (addendum G4).
- The K92 run A, B, C and C2 books and report outputs, and the K92 run B statement.
- Every earlier suite except the seven test functions of section 26: 22 test files, 493 tests, and `run_old_suites.py` 49.

## 28. Choices set here, for Anthony's ruling

1. **Equity accounts for an individual:** 3100 Capital introduced, 3300 Drawings, 3900 Result for the period, each closed at the period end into 3200 Owner's capital account (C2 `result`, C3 `capital`, C4 `drawings`), which carries forward. The alternative is to post capital introduced and drawings straight to 3200, with no closing of 3100 and 3300.
2. **Gifts and family support received** stay apart in equity (3150 and a new 3170), carried forward and not closed into owner's capital, so the accountant sees them (F5 for gifts). The alternative is to close them into 3200, or to post family support received to 3150 with gifts.
3. **No F flag for family support received** (the 5.3 note and the equity line show it). The alternative is a new flag like F5.
4. **How a partnership share enters books with no bank row:** a new profile list `partnership_shares` (id, partnership, partner, start, end, amount, source), typed from the partnership's B4 allocation, and one N entry per item dated the partnership period's end: Dr `1600:<code>`, Cr 4200. The alternative is a command-line input that reads the partnership's `partners-report.json` and checks its client and partner codes (the B6 `--tax-tests` pattern), which every books script would then need.
5. **The amount brought in is the printed (kobo) share** of the B4 allocation, signed, a loss negative (W7, WL). The alternative is the exact share as a fraction text.
6. **`1600:<code>` holds shares brought in less cash drawn** in these accounts. It is an asset `Partnership <code>: share not yet drawn`, or, when a credit, a liability `Partnership <code>: drawn ahead of share`. It is not reconciled to the partner's current account in the partnership's own books (section 8). The alternative is to post the share straight to the owner's capital account and treat the cash drawn as capital introduced, with no 1600 balance.
7. **A new entry kind N**, after J and before C, with `rows` `["share <id>"]`; F10 lists each N entry for the accountant. Every journal reader skips N where it skips C. (B6's design note kept later full-books letters S, P, D, A, K, M; N is not among them.)
8. **The share's period:** it is income of the K93 period that holds the partnership period's `end`; its `start` may be before the commencement date. An `end` outside every period stops B6 with `REASONS` unchanged (the Detail line explains), as B6 kept `REASONS`.
9. **New categories:** `capital_introduced`, `partnership_drawing`, `dividend_received`, `gift_given`, individual only (B4 elsewhere), with no `categorize.py` rule in B7.
10. **New roles:** `partnership`, `dividend_payer`.
11. **`gift_given`** posts to drawings with an optional counterparty of any role, and is listed in 5.3. The alternative is no new category: a gift given is `drawings` or `family_support`.
12. **Family counterparties of an individual take no `drawings_partner`** (refused, B1). The alternative is to make it optional and ignored for an individual, which would spare two of the section 26 test changes but accept a key that does nothing.
13. **`drawings` for an individual takes no counterparty.**
14. **Loan interest is a business expense** (6800, inside the business result) for an individual, as for the other entities; K93's L1 is a business loan. The alternative is a loan key `purpose` (business or personal) with personal interest posted to drawings. Not in B7 unless you rule so.
15. **Dividends** are 4300, a source outside the business, at the cash received; WHT and gross-up are for the accountant. `dividend_received` is for an individual only in B7 (a company or partnership receiving a dividend is not covered).
16. **The suspense settlement:** K93-013 (2024) stays in suspense at 2024-12-31 (F3, reason S, the 2024 statement stops A1) and is settled in 2025 by K93-103, a return of the money to the sender, which posts Dr 2300 as `uncategorized`, so 2300 is nil at 2025-12-31. This uses only today's rules. The alternative is a new debit category (for example `suspense_returned`) so the return is not labelled unknown. A settlement by adjustment would restate 2024 instead (the row would leave suspense in its own period).
17. **Income by source** (section 14): the business profit, each partnership share, each dividend payer, the total; then the not-income table. It is a new B3 section and part 4 of the statement. The not-income table is in B3 only, not in the statement (part 6 shows the same cash).
18. **Trial-balance and SoFP order** for an individual (sections 4 and 15); 3100 and 3300 are not printed on the SoFP (nil after closing); 3170 is always printed.
19. **Cash-flow columns** for an individual (section 19) and the part 6 line names, with Drawings renamed `Drawings, family support paid and gifts given`.
20. **Statement treatment under NTAA s.13(2)(d)** (section 22): part 4 is the business account; the other sources sit in `Income by source` beside it; whether the partnership share is trade or business income for s.13(2)(d) is the accountant's reading (added as an open item for the accountant).
21. **Statement wording:** the twelve policies, the 5.1 second sentence, 5.3 to 5.6, 7.1, 7.2 share records and 7.3 (23.4).
22. **Signer:** the taxpayer, code `taxpayer` in the attestation file, A4 ref `taxpayer`; any other signer is an input error (WS4).
23. **A period with no business income:** the statement is still produced, with today's non-trading heading. No new stop. (Whether such a period needs a statement under s.13(2)(d) is for the accountant.)
24. **Out of B7:** foreign-currency income and accounts (your view; the accountant sets the FX basis; rows and accounts carry no currency today, so nothing is added); employment income; rental income; interest received outside the business (4100 stays inside the business result).
25. **Earlier tests:** the seven test functions of section 26 are changed on review copies, then placed with B7; the replacement case is the ledger-1500 input error. The alternative is to supersede them by name in a list, as `run_old_suites.py` does.
26. **Test layout:** new `test_books_individual.py` and `test_statement_individual.py`, each with its own mutation harness, as B6 did.
