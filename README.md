# Bookkeeping and Tax-Readiness | Claude Plugin | Banking & Fintech

How the plugin fits together: [ARCHITECTURE.md](ARCHITECTURE.md)

Plain-language definitions, and why client data is pseudonymised: [GLOSSARY.md](GLOSSARY.md)

Want your bank added, or want to help? You never need to share a real statement: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Executive Summary
Get your books ready for the 2027 filing season under the Nigeria Tax Act 2025. ng-finance is a Claude plugin that turns Nigerian bank and wallet statements into cash-basis books an accountant can review: cash book, journal, ledgers, trial balance, profit and loss, statement of financial position and a monthly cash flow for lenders. It reads Moniepoint, GTBank, Stanbic IBTC and Access Bank statements, and stops with a coded reason instead of guessing when the data does not add up. Tax thresholds come from reference tables checked against the gazetted Acts, never from memory. Next: 2026-law tax computation and a beta for more banks.

## Business Problem
Many Nigerian small businesses and partnerships keep their records only as bank statements, often across several banks and wallets. An accountant or a lender then asks for books, and a Tax Clearance Certificate (TCC) needs a clean table of tax payable and tax paid. In the raw statements, a transfer between the owner's own accounts, a reversed payment, money held for family, a gift and a loan all look like income. Counted as sales, they inflate turnover, and turnover decides which thresholds apply, such as small-company status and VAT. ng-finance gives a Claude agent a repeatable, checkable way to separate these, and to stop and ask when it cannot.

## Methodology
Python scripts do the arithmetic and Claude runs and explains them. Each statement loads through a bank profile, then integrity checks run: balance chain, duplicates, signs, reversal netting and own-account transfer matching. Client rules categorise rows, and anything unknown goes to suspense, never to sales. Tax thresholds are read from verified reference rows. Any failed check stops the run with a code. Results are tested against hand-calculated synthetic clients.

## Skills Demonstrated
- **Python:** Pandas, regex rule engines, exact fraction arithmetic rounded half up to the kobo, command-line scripts with exit codes.
- **Data validation:** running-balance checks, duplicate detection, reversal netting, own-account transfer matching, outlier flags.
- **Testing:** unit tests against hand-calculated expected results, synthetic clients (partnership, company, individual), mutation scripts.
- **Bookkeeping:** cash-basis books, trial balance, profit and loss, statement of financial position, customer and supplier ledgers, partner shares.
- **Nigerian tax law:** reference tables for the Nigeria Tax Act 2025, the Nigeria Tax Administration Act 2025 and the 2023 to 2025 old law, each row with its section, page and verified status.
- **Claude plugin and skill authoring:** 11 skills in one plugin, each with a data rule, stop codes and a "Never" list.
- **Data privacy by design:** client statements stay in the user's own folder, the plugin has no MCP connections, and only pseudonymised rows may reach a worker.

## Results & Business Recommendations
**What is built and tested**
- Statement loading and integrity checks run on four bank formats: Moniepoint, GTBank, Stanbic IBTC and Access Bank. The ingest skill records that results on real exports matched the earlier reconciliation exactly.
- The books run end to end on synthetic clients for a partnership, a company and an individual, with expected results worked out by hand.
- The TCC pack builds a draft table for a partnership for years of assessment 2023 to 2025, showing both the old-law and the NTAA column sets until an accountant rules which law governs.

**Recommendations for a business owner**
1. Export every statement for the full period, one folder per bank. Missing dates are the first thing that stops a clean set of books.
2. Clear the suspense list before the accountant sees the books. Unknown credits are never counted as sales, so each one needs a name or an explanation.
3. Keep gifts, loans, family money and transfers between your own accounts apart from sales. They change turnover, and turnover decides which thresholds apply.

## Next Steps
- Next build: 2026-law tax computation. Today the tax computation covers a partnership under the old law, years 2023 to 2025.
- Beta invitation: we are profiling more banks. To try the plugin or ask for your bank, email hello@ndokobalimited.com.
- Limits to know: the books are cash-basis, built from statements, so unpaid invoices, stock and accruals are not captured. The books bridge has been run on invented Moniepoint and Stanbic files only, so a real GTBank or Access export should be checked locally first. This is not tax advice. Nothing goes to a tax authority without a licensed accountant's sign-off.

Layout and conventions adapted from Anthropic's finance plugin (knowledge-work-plugins, finance/ 1.3.0, commit bc8f692), Apache License 2.0. Files were modified for Nigerian law and practice. Not endorsed by Anthropic.

Built by Ndokoba Limited. Author: Anthony Chilaka
