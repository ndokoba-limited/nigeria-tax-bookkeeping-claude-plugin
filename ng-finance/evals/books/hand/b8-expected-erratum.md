# Erratum to b8-expected.md (Step 5.5, job B8)

Logged 2026-11-30 before any B8 code, found while reading `load_attestation` to place the new check. `b8-expected.md` and its addendum are not edited.

E1. The attestation messages number signers from 0, as every existing attestation input error does (`b5-expected-addendum-2.md` E9: `signers[0].signer must be non-empty text`). `b8-expected.md` 1.1 gave `signers[<n>]` without a base, and case T12 wrote `signers[1].name` for the first signer, which is wrong. T12 is:

| Case | Fixture and change | Script | Expected |
|---|---|---|---|
| T12 | K95 2024 statement, the first signer's (P1) `name` `Partner | One` | `statement_of_accounts.py` | exit 1, `input error: attestation: signers[0].name must not contain a pipe (|) or a line break` |

The books-profile refs (`books_profile.<list>[<n>]`, from 1) and the row positions (`row <n>`, from 1) are as written.

E2 (added 2026-11-30 before the tests, found while reading the B3 cash-flow JSON). In the monthly cash-flow view each "(out)" column holds the amount paid out as a positive figure (`b3-expected.md` 2.x: the column says the direction; K94 2025-07 today shows `Operating` 25,000.00 and `Net` -25,000.00). The signs in `b8-expected.md` 4.1 and 5.1 "Monthly cash flow (B3)" are a hand slip. The cells are:
- CO1, 2025-07: `Operating` 15,000.00 (was 25,000.00), `Opening creditors` 10,000.00, `Net` -25,000.00 unchanged.
- CO2: as CO1, and 2025-04 `Opening` 25,000.00.
- IO1, 2024-04: `Opening` 3,000.00; `Operating` 12,000.00 less than K93's 2024-04 figure (K93-002 now posts 8,000.00, not 20,000.00, to 5000); `Opening creditors` 12,000.00.
The statement's part 6 lines (signed, as G4 and 23.4 print them) are as written.
