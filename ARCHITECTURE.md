# Architecture

ng-finance is a Claude Code plugin with 11 skills and a set of local Python scripts. Claude decides which step to run and explains the output. The scripts do all the arithmetic and every check. Client data never enters the plugin: it stays in the client's own folder on the user's machine.

## The pipeline

```mermaid
flowchart TD
    RAW["Client statements<br/>one folder per bank"]
    subgraph prep [Prepare]
        ING["ingest<br/>bank profile, balance chain,<br/>duplicates, reversal netting"]
        CAT["categorize<br/>client register + 4 default rules"]
        BRI["books input bridge<br/>own-account transfer pairs"]
    end
    subgraph books [Books]
        BKS["books<br/>cash book, journal, ledgers,<br/>trial balance, P&L, financial position"]
        REC["reconciliation<br/>month-end tie-out"]
        FS["financial-statements<br/>draft statement of accounts"]
        CLS["close-management<br/>month-end checklist"]
    end
    subgraph tax [Tax readiness]
        REF[("Reference tables<br/>NTA 2025, NTAA 2025, old law")]
        TT["tax-tests<br/>threshold tests"]
        INC["income-computation<br/>partnership, old law"]
        TCC["tcc-pack<br/>TCC working table"]
        TS["tax-status<br/>guide"]
    end
    ACC{{"Licensed accountant<br/>reviews and signs off"}}

    RAW --> ING --> CAT --> BRI --> BKS
    BKS --> REC
    BKS --> FS
    CLS -.-> ING
    CLS -.-> BKS
    CLS -.-> REC
    REF --> TT
    REF --> INC
    INC --> TCC
    TT --> TS
    INC --> TS
    TCC --> TS
    BKS --> ACC
    FS --> ACC
    TCC --> ACC
```

Solid arrows are the data path. Dotted arrows show the order `close-management` runs the other skills in. The plugin never signs, files or sends anything.

## Skills and status

| Skill | Role | Status |
|---|---|---|
| `ingest` | Load statements through a bank profile and run the integrity checks | built |
| `categorize` | One category per row from the client's register and four default rules | built |
| `books` | Books input from raw statements, then cash-basis books for every period | built |
| `reconciliation` | Ledger against statement at every month end, or the ingest checks alone | built from existing scripts |
| `financial-statements` | Draft seven-part statement of accounts with an unsigned attestation block | built |
| `close-management` | Month-end checklist over the skills above | documentation only |
| `tax-tests` | Threshold tests read from reference rows | built |
| `income-computation` | Partnership share and personal income tax, old law, 2023 to 2025 | built |
| `tcc-pack` | Draft TCC table and evidence index, partnership, 2023 to 2025 | built |
| `tax-status` | Entry point that tells you which skills to run and collects their outputs | guide, computes nothing |
| `tax-tagging` | VAT, withholding tax and stamp duty tagging | stub |

## Layers

1. **Bank profiles.** One module per export format (Moniepoint, GTBank, Stanbic IBTC, Access Bank) in `scripts/bank_profiles/`. Each knows its own columns, sign convention and quirks, and holds no account numbers or names. Adding a bank is one new module plus a confirmation on a real export.
2. **Integrity checks.** `checks.py` runs balance reconciliation, duplicates, running-balance contiguity, sign convention, outlier flags and an independent recount where the profile supports it. `chain_reorder.py` puts rows with the same timestamp in the order the balance actually moved, and `reversal_netting.py` pairs reversals.
3. **Categorisation.** `categorize.py` applies rules held as data (field and pattern) from the client's own register plus four default rules. Anything no rule settles stays unsettled and goes to suspense, never to sales.
4. **Books.** `books_input.py` builds one books input across all accounts, and `books.py`, `books_report.py` and `books_partners.py` produce the books, the reports and each partner's share.
5. **Reference data.** The tax law lives in tables under `references/tax/`, with source text read from the gazette scans in `references/sources/`. Each row carries its section, page, date verified and status.
6. **Tax scripts.** `ref_rows.py` reads the rows. `tax_tests.py`, `income_computation.py` and `tcc_summary.py` compute from them.

## Design decisions

- **Scripts compute, Claude orchestrates.** The model never calculates a tax figure. It runs a script, reads the output and explains it.
- **Stop, never guess.** Every script ends in one of three states: success, a coded stop, or an input error. The books and TCC scripts exit 0, 3 or 1 for those. A stop names its code, the row or input at fault and the step, and prints no figures. Codes are grouped by stage: I for the books input, B for the books, S for income computation, T for the TCC pack. In the TCC pack no flag lets a run continue past a stop.
- **Law is data.** Thresholds are never typed into a script. A row is refused unless its status is VERIFIED and its year-of-assessment cell is "Y". The owner can accept a refused row with `--assume ROW=label`, and every assumption is printed in the output header.
- **Provenance on every input.** Each tax input carries a value, who supplied it and the date. An input without the last two counts as missing.
- **Exact arithmetic.** Figures are kept as exact fractions and rounded half up to the kobo only when printed. The TCC pack reads the `exact` field of each amount, never the printed `text`.
- **Tie outputs to their inputs.** The TCC table's header carries the sha256 of the income report and of each reference file, and it stops (T3) if the reference files changed after the report was made. A row ID in the books includes a hash of the row's own content, so if a later statement changes that row, the books stop instead of posting an adjustment to the wrong row.
- **Cash basis, stated plainly.** The books are rebuilt from statements. Unpaid invoices, stock and accruals are not captured, and every output says it is a bookkeeping record for the accountant, not audited accounts, an attestation or tax advice.
- **Never revenue by default.** Capital and investment words, family money, gifts, loans, own-account transfers, reversals and every unsettled row stay out of turnover until an accountant reviews them.

## Data boundary

- The plugin has no MCP connections. `.mcp.json` is empty on purpose.
- Client profiles (`clients/<client>.local.md`) and statements live in the user's own project folder, never in the plugin. The scripts print counts, codes and row IDs, never a name, a narration or an account number.
- Where model help on unsettled rows is wanted, only pseudonymised exception rows may go to a worker, and only after a leak check on the exact file to be sent finds no names, numbers, phones or emails. The full rules are in [docs/pseudonymisation-spec.md](docs/pseudonymisation-spec.md), and the reasons and limits are in [GLOSSARY.md](GLOSSARY.md). Real statements are only ever handled by Claude and the local scripts.

## How it is tested

- Invented clients with codes K91 to K99 cover a partnership, a company and an individual, each with expected results worked out by hand and kept beside the tests in `evals/*/hand/`.
- Mutation scripts (`mutate_*.py`) make one exact change to a script, run the tests against it, and report any change that no test catches. A few accepted equivalents are listed with reasons.
- Tax and TCC tests run on synthetic inputs only.

## Limits

- Cash basis only, naira only.
- The books input bridge has been run on invented Moniepoint and Stanbic files. GTBank and Access exports have not been tried through it, so check a real export locally first.
- Income computation and the TCC pack cover a partnership under the old law, years 2023 to 2025. The 2026-law computation is the next build. Companies and individuals get books and threshold tests, not an income computation.
- Not tax advice. Nothing goes to a tax authority without a licensed accountant's sign-off.
