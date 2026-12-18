"""Mutation check for the B6 company code in statement_of_accounts.py.

Same method as mutate_books_company.py: one exact text change (the old text occurs exactly once), all five B6
scripts copied to a temporary folder, the B6 tests run with BOOKS_DIR set to it and unittest's -f. EQUIVALENT
lists the mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_statement_company.py [FIRST LAST]

Every mutant run counts toward a part: at most 25 runs, equivalents included, and under 10 minutes.
"""
import sys

import mutate_books_company as base

T = "statement_of_accounts.py"
MUTANTS = [
    ("S01 tax-tests header shape", T, 'or not isinstance(data.get("header"), dict) or', "or"),
    ("S02 tax-tests read error", T, "    except (OSError, ValueError) as err:\n        raise tax_tests_error",
     "    except ValueError as err:\n        raise tax_tests_error"),
    ("S03 client code", T, 'if h.get("client_code") != data.get("client_code"):', "if False:"),
    ("S04 entity", T, 'if h.get("entity") != "company":', "if False:"),
    ("S05 year of assessment", T, 'if h.get("year_of_assessment") != year:', "if False:"),
    ("S06 regime", T, 'if h.get("regime") != NEW_LAW:', "if False:"),
    ("S07 no line", T, "    if line is None:\n        raise tax_tests_error", "    if False:\n        raise tax_tests_error"),
    ("S08 STOP line accepted", T, 'if line.get("result") not in ("PASS", "FAIL"):', "if False:"),
    ("S09 A2 condition", T, 'if values["professional_services"] is True:', 'if values["professional_services"] is False:'),
    ("S10 A3 boundary", T, "        if x > limits[row]:", "        if x >= limits[row]:"),
    ("S11 A3 ref joined", T, 'f"{label}: {\', \'.join(parts)}"', 'f"{label}: {parts[0]}"'),
    ("S12 A3 detail joined", T, "fails: {'; '.join(details)}", "fails: {details[0]}"),
    ("S13 A3 limits swapped", T, '("turnover", "gross_turnover", "NTA-003", "gross turnover")',
     '("turnover", "gross_turnover", "NTA-004", "gross turnover")'),
    ("S14 A1 before A2 and A3", T, "    check_a2_a3(line, label, ya)\n    check_a1(period)                    ",
     "    check_a1(period)\n    check_a2_a3(line, label, ya)                    "),
    ("S15 A4 no director in force", T, "    if not officers:\n        raise StatementStop", "    if False:\n        raise StatementStop"),
    ("S16 A4 no file", T, '"no attestation file given", "principal officer")', '"no attestation name supplied", "principal officer")'),
    ("S17 A4 blank name accepted", T, 'for item in given if item["name"].strip()}', "for item in given}"),
    ("S18 signer check with none in force", T, "    if officers:                                             # none in force",
     "    if True:                                             # none in force"),
    ("S19 in office to date", T, '(d["to"] is None or start <= books.day(d["to"]))', "True"),
    ("S20 in force from date", T, 'books.day(d["from"]) <= when and', "True and"),
    ("S21 wording count", T, "n = len(signers) if len(signers) == 1 else 2", "n = 2"),
    ("S22 signer role", T, '"role": "principal officer"', '"role": "partner"'),
    ("S23 result line", T, '"Result for the period carried to the retained result: ', '"Result for the period: '),
    ("S24 5.3 heads", T, '(("Director (loan account)", "Family support (to the loan account)") if company',
     '(("Partner (drawings)", "Family support (to drawings)") if company'),
    ("S25 5.4 paid in and out swapped", T, 'a["paid_in"]["text"], a["paid_out"]["text"], family(a)',
     'a["paid_out"]["text"], a["paid_in"]["text"], family(a)'),
    ("S26 retained brought forward sign", T, '"brought_forward": money_obj(-opening)', '"brought_forward": money_obj(opening)'),
    ("S27 retained carried forward", T, '"carried_forward": money_obj(-retained)', '"carried_forward": money_obj(-opening)'),
    ("S28 7.1 professional services case", T, "professional services {str(sc['professional_services']).lower()}.",
     "professional services {sc['professional_services']}."),
    ("S29 7.1 total income line", T, "               f\"- Books' cash-basis total income for the period, for comparison: "
     "{sc['books_total_income']['text']}.\"]", "               ]"),
    ("S30 company needs tax-tests", T, "    if company and tax is None:", "    if False:"),
    ("S31 tax-tests for a partnership", T, "    if not company and tax is not None:", "    if False:"),
    ("S32 directors in the evidence index", T,
     "        out.append((f\"Director {d['code']}\", f\"from {d['from']} to {d['to'] or 'open'}\", d))\n",
     "        pass\n"),
    ("S33 signer cell", T, "else [f\"Director {s['signer']}\"", "else [f\"Partner {s['signer']}\""),
    ("S34 company cash-line order", T, '(("Share capital", "Share capital paid in", 1),\n'
     '                                        ("Director in", "Director\'s loan account paid in", 1))',
     '(("Director in", "Director\'s loan account paid in", 1),\n'
     '                                        ("Share capital", "Share capital paid in", 1))'),
    ("S35 company policies", T, "    \"Gifts received are held in equity.\",\n", ""),
    ("S36 company heading on no income", T, '        "income_heading": income_heading(income),\n        "profit_and_loss": pl,',
     '        "income_heading": "Profit and loss account (cash basis)",\n        "profit_and_loss": pl,'),
    ("S37 family support by director", T, "                support += dr\n", ""),
    ("S38 tax-tests read in main", T, "        tax = None if args.tax_tests is None else load_tax_tests(args.tax_tests)",
     "        tax = None if args.tax_tests is None else json.loads(Path(args.tax_tests).read_text(encoding='utf-8'))"),
    ("S39 STOP message names the result", T, 'f"the {SMALL_LINE} line is {line.get(\'result\')}: {line.get(\'note\', \'\')}"',
     'f"the {SMALL_LINE} line is STOP"'),
    ("S40 small-company figures", T, '"gross_turnover": money_obj(figure(values["gross_turnover"])),',
     '"gross_turnover": pl["total_income"],'),
    # addendum 5: Anthony's survivors and the new code
    ("S41 7.2 every director", T, "for d in directors_in_office(profile, start, end) if",
     'for d in profile["directors"] if'),
    ("S42 in office from date", T, 'books.day(d["from"]) <= end and', "True and"),
    ("S43 signers in file order", T, "signers = [named[code] for code in officers if code in named]",
     'signers = [item for item in given if item["name"].strip()]'),
    ("S44 lines not checked", T, ' or not isinstance(data.get("lines"),\n', ' or not isinstance(data.get("header"),\n'),
    ("S45 signers on the first day", T, "officers = [d[\"code\"] for d in directors_in_force(profile, end)]",
     "officers = [d[\"code\"] for d in directors_in_force(profile, start)]"),
    ("S46 A4 last-day detail", T, "no director in force on the period's last day", "no director in force"),
    ("S47 5.4 only those in force", T, 'director_accounts(profile, period, posted, [d["code"] for d in profile["directors"]])',
     "director_accounts(profile, period, posted, officers)"),
    ("S48 line not checked against its figures", T, '    if line["result"] != implied:', "    if False:"),
    ("S49 line check wording", T, "but its own figures give {implied}", "but the figures differ"),
    ("S50 professional services not in the implied result", T,
     'return line["client_values"]["professional_services"] is True or bool(over_limits(line))',
     "return bool(over_limits(line))"),
    ("S51 company held-gift line", T, 'if n["gifts_held"] is not None and company:', 'if n["gifts_held"] is not None and False:'),
    # addendum 6: director date boundaries
    ("S52 in office from the last day", T, 'books.day(d["from"]) <= end and', 'books.day(d["from"]) < end and'),
    ("S53 in office to the first day", T, "start <= books.day(d[\"to\"])", "start < books.day(d[\"to\"])"),
    ("S54 in force to the day", T, "when <= books.day(d[\"to\"])", "when < books.day(d[\"to\"])"),
    ("S55 in force from the day", T, 'books.day(d["from"]) <= when and', 'books.day(d["from"]) < when and'),
]

EQUIVALENT = [
]

if __name__ == "__main__":
    base.MUTANTS, base.EQUIVALENT = MUTANTS, EQUIVALENT
    raise SystemExit(base.main())
