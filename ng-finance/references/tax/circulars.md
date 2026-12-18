# NRS circulars, 2026 regime

Reference data for `tax-tagging`, `tax-tests`, `income-computation` and `tcc-pack`. Skills read figures from this file; they never hard-code them.

*Not tax advice. A licensed accountant signs off before anything is filed.*

**Status key.** VERIFIED: figure read on the circular's page image on the date shown. OPEN: not yet confirmed; reason given.
**Page.** PDF page number of the circular (the printed footer is wrong on some schedule pages of 2026/04).
**Precedence.** A circular explains the Act; it does not override it. Where a circular and the gazette Act differ, the Act wins and the row says so.

## Sources

| Code | Circular | Subject | Published | Replaces | File |
|---|---|---|---|---|---|
| C01 | NRS 2026/01 | Ascertainment of income tax of companies and development levy | 29 Jun 2026 | none stated | `INFORMATION_CIRCULAR_ON_ASCERTAINMENT_OF_INCOME_TAX_OF_COMPANIES_AND_DEVELOPMENT_LEVY_1_6eca312ab8.pdf` |
| C04 | NRS 2026/04 | Clarification on dutiable instruments (stamp duty) | 29 Jun 2026 | FIRS 2021/12 | `INFORMATION_CIRCULAR_ON_CLARIFICATION_ON_DUTIABLE_INSTRUMENTS_30_05_2026_98e1159e24.pdf` |
| C05 | NRS 2026/05 | Changes in the administration of VAT | 29 Jun 2026 | FIRS 2022/14 | `INFORMATION_CIRCULAR_ON_CLARIFICATION_ON_THE_CHANGES_IN_THE_ADMINISTRATION_OF_THE_VALUE_ADDED_TAX_23_3_26_4adf581b75.pdf` |
| C17 | NRS 2026/17 | Guidelines on tax refund | 29 Jun 2026 | none stated | `GUIDELINES_ON_TAX_REFUND_30_05_2026_85b67c6137.pdf` |
| C18 | NRS 2026/18 | Guidelines on the withholding of VAT | 29 Jun 2026 | FIRS 2023/14 | `GUIDELINES_ON_THE_WITHHOLDING_OF_VAT_30_05_26_4601d747cf.pdf` |
| C21 | NRS 2026/21 | Guidelines on the taxation of virtual assets | 31 Jul 2026 | none stated | `Guidelines_on_taxation_of_Virtual_Assets_31_7_26_7cd2ef8dab.pdf` |

All six have a usable text layer; every figure below was still checked on the page image.

## Figures

| ID | Area | Rule | Figure | Circular | Para | Page | Verified on | Status | Notes |
|---|---|---|---|---|---|---|---|---|---|
| CIR-001 | CIT | All companies, including small and exempt companies, compute their tax and apply the applicable rate | applies to all companies | C01 | 1.0 | 1 | 2026-10-21 | VERIFIED | Cites NTA ss.27, 56, 59 |
| CIR-002 | CIT | Assessable profit for a year of assessment is the profit of the accounting period immediately before it (preceding-year basis) | preceding year | C01 | 2.0 | 1 | 2026-10-21 | VERIFIED | |
| CIR-003 | CIT | First year of a new trade: commencement date to end of first accounting period | Illustration: start 1 Aug 2025, YA 2026 basis 01/08/2025-31/12/2025 | C01 | 2.1 | 1-2 | 2026-10-21 | VERIFIED | |
| CIR-004 | CIT | Notice of change of accounting date | not later than 30 days before the usual due date for income tax returns | C01 | 2.2 | 2 | 2026-10-21 | VERIFIED | |
| CIR-005 | CIT | Tax on cessation payable from date of cessation | within 6 months | C01 | 2.3 | 2 | 2026-10-21 | VERIFIED | Illustration 3 (p.3): ceased 30/04/2027, due 31/10/2027 |
| CIR-006 | CIT | Post-cessation receipts or payments disclosed to the tax authority | within 1 month of receipt or payment | C01 | 2.3 | 2 | 2026-10-21 | VERIFIED | |
| CIR-007 | Development levy | Levy on assessable profits of companies under NTA Chapters 2 and 3; small and non-resident companies excluded; not on hydrocarbon tax profits | 4% | C01 | 4.0 | 3 | 2026-10-21 | VERIFIED | Matches NTA s.59; see nta-2025.md |
| CIR-008 | CIT | Computation template rate line | 0% or 30% | C01 | 4.0 template | 4 | 2026-10-21 | VERIFIED | 0% = small company. Template taxes the higher of total profits or dividend paid |
| CIR-009 | CIT | Capital allowance only to the extent VAT was charged and duty or levy paid on the asset | condition | C01 | 4.1(b) | 6 | 2026-10-21 | VERIFIED | Illustration 5: VAT due but unpaid, no allowance |
| CIR-010 | CIT | Capital allowance on mixed-use assets prorated to taxable income, unless non-taxable income is below a threshold | below 10% of total income: no proration | C01 | 4.1(c) | 6 | 2026-10-21 | VERIFIED | Illustration 7, p.7 |
| CIR-011 | CIT | Capital allowance rate under NTA (transition illustration) | 20% a year (5 years); repealed law IA 50%, AA 25% | C01 | 4.1.5(i), Illustration 8 | 8 | 2026-10-21 | VERIFIED | Illustration figure only; confirm the asset-class rate in the NTA schedule before use |
| CIR-012 | CIT | Residue kept in the books on transition | 1% notional amount of the asset cost | C01 | 4.1.5(i)-(ii) | 9 | 2026-10-21 | VERIFIED | Page prints "1% National cost"; read as notional |
| CIR-013 | Stamp duty | Authority: NRS stamps instruments where a company is a party | company to company, individual, group, or other corporate | C04 | 3.1 | 1 | 2026-10-21 | VERIFIED | |
| CIR-014 | Stamp duty | Authority: State IRS (or FCT) stamps instruments between individuals, partnerships, groups of individuals or unincorporated businesses | State IRS | C04 | 3.2 | 2 | 2026-10-21 | VERIFIED | Covers partnerships of individuals |
| CIR-015 | Stamp duty | Instrument executed in Nigeria must be stamped after execution | not later than 30 days | C04 | 5.0 | 2 | 2026-10-21 | VERIFIED | |
| CIR-016 | Stamp duty | Conveyance or transfer on sale of real property, payable by transferee | 1.5% | C04 | 7.2; Schedule item 15 | 4, 9 | 2026-10-21 | VERIFIED | |
| CIR-017 | Stamp duty | Conveyance exemption: property value | ₦10,000,000 or less | C04 | 7.2(a); Schedule item 15 | 4, 9 | 2026-10-21 | VERIFIED | |
| CIR-018 | Stamp duty | Conveyance exemption: associated companies | at least 90% shareholding, original instrument stamped | C04 | 7.2(b) | 4 | 2026-10-21 | VERIFIED | |
| CIR-019 | Stamp duty | Agreements or contracts (all types), payable by beneficiary of the service | ₦1,000 fixed | C04 | 7.3; Schedule item 35 | 5, 10 | 2026-10-21 | VERIFIED | |
| CIR-020 | Stamp duty | Agreement exemption: value of subject | less than ₦1,000,000 | C04 | 7.3(i) | 5 | 2026-10-21 | VERIFIED | Also exempt: hire of labour or employees; sale of goods incl. hire purchase |
| CIR-021 | Stamp duty | Agreement or memorandum of agreement under hand | ₦500 fixed, beneficiary of service | C04 | Schedule item 36 | 11 | 2026-10-21 | VERIFIED | Overlaps item 35; ask the accountant which applies |
| CIR-022 | Stamp duty | Electronic receipt or transfer, payable by transferor | ₦50 on ₦10,000 and above | C04 | 7.4; Schedule item 48 | 5, 11 | 2026-10-21 | VERIFIED | Illustration 6, p.5 |
| CIR-023 | Stamp duty | Electronic transfer exemptions | below ₦10,000 (or currency equivalent); own-account and same-owner same-bank transfers; salary payments | C04 | 7.4; 8.0(i)-(j) | 5, 6 | 2026-10-21 | VERIFIED | Schedule item 48 (p.11) lists only the own-account / same-bank exemption; paras 7.4 and 8.0(j) add salary |
| CIR-024 | Stamp duty | Receipt for value | ₦50 from ₦10,000 | C04 | Schedule item 47 | 11 | 2026-10-21 | VERIFIED | Payer: same as liable for the underlying transaction |
| CIR-025 | Stamp duty | Lease (demise), payable by lessee | up to 7 years 0.78%; above 7 years 3% | C04 | Schedule item 22 | 10 | 2026-10-21 | VERIFIED | Circular exemption (annual value below ₦1,000,000) conflicts with NTA s.135 (₦10,000,000); see X-10 |
| CIR-026 | Stamp duty | Loan capital, payable by borrower | 0.125% | C04 | 7.1; Schedule item 9 | 4, 8 | 2026-10-21 | VERIFIED | Exempt: overdraft; loans of 12 months or less; on-lending |
| CIR-027 | Stamp duty | Cheque leaf | ₦50, account owner | C04 | Schedule item 39 | 11 | 2026-10-21 | VERIFIED | |
| CIR-028 | VAT | Time of supply: earliest of invoice/receipt, delivery, payment due, payment received | earliest of four | C05 | 3.0 | 2 | 2026-10-21 | VERIFIED | Cites NTA s.146 |
| CIR-029 | VAT | Input VAT on goods, services, intangibles and capital assets; claim window | within 5 years of the tax period incurred | C05 | 5.1, 5.2(d) | 6 | 2026-10-21 | VERIFIED | Only for supplies from NTA/NTAA commencement (5.2(e)) |
| CIR-030 | VAT | Rate used in the circular's worked example | 7.5% | C05 | Illustration 6 | 6 | 2026-10-21 | VERIFIED | Illustration only; the rate itself is in nta-2025.md |
| CIR-031 | VAT | Excess input VAT: credit against later months or refund | carry forward or refund | C05 | 5.1(b) | 6 | 2026-10-21 | VERIFIED | |
| CIR-032 | VAT | Failure to process a taxable supply through the Electronic Fiscal System | ₦200,000 + 100% of tax due + interest at CBN MPR a year | C05 | 7.1 | 7 | 2026-10-21 | VERIFIED | |
| CIR-033 | VAT | File and remit VAT collected | within 21 days of the month after the transaction month | C05 | 8.0(d) | 7 | 2026-10-21 | VERIFIED | |
| CIR-034 | VAT | File and remit VAT withheld | within 14 days of the month after the transaction month | C05 | 8.0(e) | 8 | 2026-10-21 | VERIFIED | |
| CIR-035 | Refund | Refund claim window (all taxes) | within 6 years after the end of the year of assessment | C17 | 5.0(3) | 3 | 2026-10-21 | VERIFIED | All due returns must be filed first (5.0(4)) |
| CIR-036 | Refund | Non-VAT refund settled after the authority's decision | within 90 days, or set off | C17 | 6.0 | 3 | 2026-10-21 | VERIFIED | |
| CIR-037 | WHT | Refund of excess or unused WHT credit: extra documents | WHT schedule (hard and soft), payment receipt, original WHT credit notes | C17 | 7.1(2) | 4 | 2026-10-21 | VERIFIED | Feeds tcc-pack evidence index |
| CIR-038 | VAT refund | VAT refund request window | within 12 months of the transaction date, else forfeited | C17 | 10.1(3) | 7 | 2026-10-21 | VERIFIED | Differs from the 6-year general window (CIR-035); VAT rule is specific |
| CIR-039 | VAT refund | NRS acts on a valid VAT refund request | within 30 days of receipt | C17 | 12.0 | 8 | 2026-10-21 | VERIFIED | |
| CIR-040 | VAT | Input VAT on exempt items is not claimable; expense it | rule | C17 | 11.4 | 8 | 2026-10-21 | VERIFIED | |
| CIR-041 | Penalty | False VAT refund claim | 100% of VAT refunded + interest at CBN MPR | C17 | 16.0 item 1 | 11 | 2026-10-21 | VERIFIED | C21 13.0 item 7 words it "100% of amount claimed" |
| CIR-042 | Penalty | False refund claim, other taxes | 50% of amount refunded + interest at CBN MPR | C17 | 16.0 item 2 | 11 | 2026-10-21 | VERIFIED | |
| CIR-043 | VAT withholding | Appointed agent remits VAT withheld | on or before the 14th of the next month | C18 | 4.0(c) | 2 | 2026-10-21 | VERIFIED | |
| CIR-044 | VAT withholding | Separate return for VAT withheld, in currency of transaction | on or before the 14th of the next month | C18 | 7.1 | 3 | 2026-10-21 | VERIFIED | |
| CIR-045 | VAT withholding | Supplier invoice must show gross amount, VAT rate and VAT separately | rule | C18 | 3.0 | 2 | 2026-10-21 | VERIFIED | |
| CIR-046 | VAT withholding | Supplier whose output VAT was withheld: report total output VAT, deduct VAT withheld, then deduct all input VAT | order of deduction | C18 | 8.0 | 3-4 | 2026-10-21 | VERIFIED | |
| CIR-047 | Virtual assets | Stablecoins (USDT, USDC, BUSD, DAI, PYUSD) are Category 2: income tax on disposal gains; stamp duty on eligible token transfers | Category 2 | C21 | 5.0 | 2 | 2026-10-21 | VERIFIED | Yield-bearing stablecoins: Category 4 for the yield |
| CIR-048 | Virtual assets | Fees, business or employment income received in VA is income at fair market value | FMV on date of unrestricted control | C21 | 6.1.1(2)-(3) | 3-4 | 2026-10-21 | VERIFIED | |
| CIR-049 | Virtual assets | Income tax on disposal gains | individuals progressive NTA rates; companies 30% (other than small companies) | C21 | 8.1 | 13 | 2026-10-21 | VERIFIED | Stablecoins (p.14): same, self-assessed |
| CIR-050 | Virtual assets | WHT on gross disposal proceeds, Categories 1, 3, 5, deducted by VASP | 1% | C21 | 8.1 | 14 | 2026-10-21 | VERIFIED | Basis: WHT Regulations (not yet in docs) |
| CIR-051 | Virtual assets | WHT on staking, mining, airdrop, DeFi income | 10% | C21 | 8.1 | 14 | 2026-10-21 | VERIFIED | If not deducted, recipient declares in the annual return |
| CIR-052 | Virtual assets | WHT on consultancy or professional fees paid in VA | 5% or 10% as applicable | C21 | 8.1 | 15 | 2026-10-21 | VERIFIED | Which rate applies: WHT Regulations 2024 (OPEN in plan, accountant to supply) |
| CIR-053 | Virtual assets | Stamp duty on token/fiat transfers, borne by transferee, withheld in tokens | 1.5% | C21 | 6.3(9); 8.1 | 6, 15 | 2026-10-21 | VERIFIED | Circular cites Ninth Schedule item 33; see cross-check X-07 |
| CIR-054 | Virtual assets | VASP remits stamp duty withheld | by the 15th and 30th of the transaction month | C21 | 6.3(10) | 6 | 2026-10-21 | VERIFIED | |
| CIR-055 | Virtual assets | VAT on VASP service fees | 7.5% | C21 | 8.1 | 15 | 2026-10-21 | VERIFIED | Transfer of a VA itself is not a taxable supply (6.2(1); 7.2.7, p.13) |
| CIR-056 | Penalty | Failure to register | ₦50,000 first month; ₦25,000 each later month | C21 | 13.0 item 1 | 25 | 2026-10-21 | VERIFIED | Restates NTAA; NTAA governs |
| CIR-057 | Penalty | Failure to file or incomplete returns | ₦100,000 first month; ₦50,000 each later month | C21 | 13.0 item 2 | 25 | 2026-10-21 | VERIFIED | Restates NTAA |
| CIR-058 | Penalty | Failure to keep books | ₦50,000 company; ₦10,000 individual | C21 | 13.0 item 3 | 25 | 2026-10-21 | VERIFIED | Restates NTAA |
| CIR-059 | Penalty | Failure to deduct tax at source | 40% of amount not deducted | C21 | 13.0 item 4 | 25 | 2026-10-21 | VERIFIED | Restates NTAA |
| CIR-060 | Penalty | Failure to remit tax deducted | 10% a year + CBN MPR interest + the amount | C21 | 13.0 item 5 | 25 | 2026-10-21 | VERIFIED | Restates NTAA |
| CIR-061 | Penalty | Non-payment of tax, naira | 10% of amount due + CBN MPR interest | C21 | 13.0 item 8 | 25 | 2026-10-21 | VERIFIED | |
| CIR-062 | Penalty | Non-payment of tax, foreign currency | 10% of amount due + SOFR plus spread | C21 | 13.0 item 9 | 25 | 2026-10-21 | VERIFIED | |
| CIR-063 | Penalty | Failure to attend to demands or notices | ₦100,000 first day; ₦10,000 each later day | C21 | 13.0 item 10 | 25 | 2026-10-21 | VERIFIED | |
| CIR-064 | Penalty | Failure to notify change of address | ₦100,000 first month; ₦50,000 each later month | C21 | 13.0 item 12 | 26 | 2026-10-21 | VERIFIED | |

C21 penalties 1-5 and 8-12 restate general NTAA penalties. Checked 2026-10-21: CIR-056 to CIR-064 agree with `ntaa-2025.md` (ss.65, 100-102, 105, 107, 108(1), 112). Skills cite the NTAA rows. Likewise C17 refund windows and false-claim penalties agree with NTAA ss.55-56, 121-122.

## Cross-checks against the gazette Acts

The circulars cite NTA section and schedule numbers. Several do not match the gazette numbering used in `nta-2025.md`. Until each is resolved, skills cite the gazette section from `nta-2025.md`, not the circular's citation.

Pattern: from s.89 on, circulars C04, C05, C17, C18 and C21 cite NTA sections one lower than the gazette (they follow the "Edited" copy). NTAA citations match the gazette.

| ID | Circular citation | Gazette section (page) | Verified on | Status |
|---|---|---|---|---|
| X-01 | C05 2.0: exempt supplies "s.185" | NTA s.186 (A493) | 2026-10-21 | VERIFIED |
| X-02 | C05 3.0: time of supply "s.146" | NTA s.147 (ends A475) | 2026-10-21 | VERIFIED |
| X-03 | C18 2.0: appointment of VAT agents "s.150(3)-(4)"; government withholding "s.154(1), (3)" | NTA s.151(3)-(4) (A476); s.155(1), (3) (A477) | 2026-10-21 | VERIFIED |
| X-04 | C18 8.0: input VAT "s.155(5)"; C17 2.0: refund "s.155(2)" | NTA s.156(5), s.156(2) (A478) | 2026-10-21 | VERIFIED |
| X-05 | C21 5.0: share-document exemption "s.184(h)" | NTA s.185(h) (A493) | 2026-10-21 | VERIFIED |
| X-06 | C04 2.0: stamp duty imposed by "s.123" | NTA s.124 (A470). s.124 itself says rates are in the "Eighth Schedule"; the dutiable-instruments table is headed "Nineth Schedule" | 2026-10-21 | VERIFIED (drafting slip in the Act noted) |
| X-07 | C21 6.3(1) and 8.1: token/fiat stamp duty under Ninth Schedule "item 33" at 1.5% | Gazette Ninth Schedule item 33 is "Transfer (see Conveyance)", 1.5%, transferee (PDF p.177). Applying it to token transfers is the circular's reading | 2026-10-21 | VERIFIED (rate and item); application to tokens is NRS interpretation |
| X-08 | C04 schedule item 48: electronic receipt or transfer ₦50 | Gazette Ninth Schedule item 48: ₦10,000 upwards, ₦50 fixed, transferor; exempt own-account and same-owner same-bank (PDF p.180) | 2026-10-21 | VERIFIED |
| X-09 | C17 2.0: refunds under NTAA "ss.55 and 56"; C21 12.1(e)-(f): returns "ss.11, 22, 25, 28", records "s.31" | NTAA s.55 (A292), s.56 (A293); s.11 (A269), s.22 (A277), s.28 (A279), s.31 (A281) | 2026-10-21 | VERIFIED (s.25 not checked; VASP returns, out of scope) |
| X-10 | C04 schedule item 22: lease exempt where annual value below ₦1,000,000 | NTA s.135 (A472): lease agreements with annual value below ₦10,000,000 or 10 times the annual minimum wage (higher) are not chargeable. Gazette Ninth Schedule item 22 (PDF p.176) says below ₦1,000,000 | 2026-10-21 | OPEN: the Act's section and its own schedule differ by a factor of ten; circular follows the schedule. Accountant to rule |

## Not tabled

- C04 schedule items for instruments a small client rarely meets (bills of exchange, marketable securities, contract notes, mortgages, insurance, mineral assets, capital duty on shares). Read the circular's schedule (pp. 8-11) when one comes up.
- C17 bank, diplomat and international-organisation refund procedures.
- C21 P2P collection categories, DeFi and wrapped-token rules, and the dollar-referenced gain method (9.1). Read the circular if a client holds virtual assets.
