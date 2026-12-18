"""Mutation check for the B7 individual code in statement_of_accounts.py.

Each mutant is one exact text change to statement_of_accounts.py (the old text must occur exactly once). All five
B7 scripts are copied to a temporary folder, the one change is made there, and test_statement_individual.py runs
with BOOKS_DIR set to that folder and unittest's -f. A mutant is caught when the test file fails. The scripts under
review are never changed. EQUIVALENT lists the mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_statement_individual.py [FIRST LAST]

FIRST and LAST (1-based, inclusive) pick a slice of MUTANTS + EQUIVALENT. Every mutant run counts toward a part
(Anthony's ruling of 2026-11-26: at most 25 runs, equivalents included, and under 10 minutes).
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
SCRIPTS = ROOT / "ng-finance" / "scripts"
FILES = ("books.py", "books_profile.py", "books_report.py", "books_partners.py", "statement_of_accounts.py")
SOURCE = HERE if all((HERE / f).is_file() for f in FILES) else SCRIPTS
TESTS = [HERE / "test_statement_individual.py"]
T = "statement_of_accounts.py"

MUTANTS = [
    ("S01 gifts policy", T, '"Gifts and family support received are held in equity. They are not income.",',
     '"Gifts and family support received are held in equity.",'),
    ("S02 personal policy added", T, "        policies[3] += PERSONAL_LOAN", "        pass"),
    ("S03 personal loans", T, 'personal = [loan for loan in profile["loans"] if loan.get("purpose") == "personal"]',
     'personal = [loan for loan in profile["loans"] if loan.get("purpose") == "business"]'),
    ("S04 schedule interest", T, '            x["interest_paid"] = money_obj(X(x["interest_paid"]) + extra)',
     "            pass"),
    ("S05 schedule interest account", T,
     'extra = sum((line_sum(e, "3300", "dr") for e, _, _ in lines_on(period, loan["ledger"])), Fraction(0))',
     'extra = sum((line_sum(e, "6800", "dr") for e, _, _ in lines_on(period, loan["ledger"])), Fraction(0))'),
    ("S06 basis sentence", T, 'if any(e["entry"].startswith("N") for e in period["journal"]):', "if True:"),
    ("S07 signer check", T, 'if item["signer"] != "taxpayer":', "if False:"),
    ("S08 signer check order", T,
     "    check_a4_individual(signers_given)                       # an input error, before A1 (24.4)\n", ""),
    ("S09 A1 for an individual", T, "    check_a1(period)\n    taxpayer = a4_individual(signers_given)",
     "    taxpayer = a4_individual(signers_given)"),
    ("S10 A4 no file", T, 'raise StatementStop("A4", "no attestation file given", "taxpayer")',
     'raise StatementStop("A4", "no attestation name supplied", "taxpayer")'),
    ("S11 A4 blank name", T, 'or not names["taxpayer"]["name"].strip():', 'or not names["taxpayer"]["name"]:'),
    ("S12 family paid", T, '                paid += line_sum(e, "3300", "dr")', '                paid += line_sum(e, "3170", "dr")'),
    ("S13 family received", T, '                received += line_sum(e, "3170", "cr")',
     '                received += line_sum(e, "3150", "cr")'),
    ("S14 family listing", T,
     '        if not (ids or closing or opening):\n            continue\n', ''),
    ("S15 gifts given amount", T, '            g["given"] += line_sum(e, "3300", "dr")',
     '            g["given"] += line_sum(e, "3200", "dr")'),
    ("S16 gift recipient none", T, 'who = given[e["rows"][0]]["counterparty"] or "none"',
     'who = given[e["rows"][0]]["counterparty"]'),
    ("S17 owner opening sign", T, '    return {"opening": money_obj(-opening),', '    return {"opening": money_obj(opening),'),
    ("S18 capital introduced", T, '"capital_introduced": money_obj(sum((cr - dr for _, dr, cr in lines_on(period, "3100"))',
     '"capital_introduced": money_obj(sum((dr - cr for _, dr, cr in lines_on(period, "3100"))'),
    ("S19 drawings net", T, '"drawings": money_obj(sum((dr - cr for _, dr, cr in draws), Fraction(0))),',
     '"drawings": money_obj(sum((dr for _, dr, cr in draws), Fraction(0))),'),
    ("S20 family support part", T, "    support, support_rows = part(fam)", "    support, support_rows = part(gifts)"),
    ("S21 share brought in sign", T,
     'shares = [(e, dr - cr) for e, dr, cr in hits if e["entry"].startswith("N")]',
     'shares = [(e, cr - dr) for e, dr, cr in hits if e["entry"].startswith("N")]'),
    ("S22 cash drawn kind", T, 'cash = [(e, cr - dr) for e, dr, cr in hits if e["entry"].startswith("J")]',
     'cash = [(e, cr - dr) for e, dr, cr in hits if e["entry"].startswith("N")]'),
    ("S23 partnership listing", T,
     '        if not hits and closing == 0 and opening == 0:\n            continue\n        out.append({"partnership"',
     '        out.append({"partnership"'),
    ("S24 dividends amount", T, '            d["received"] += line_sum(e, "4300", "cr")',
     '            d["received"] += line_sum(e, "4200", "cr")'),
    ("S25 part 4 for an individual", T,
     "    if individual:                                           # individual-expected.md 23.3, part 4",
     "    if False:                                           # individual-expected.md 23.3, part 4"),
    ("S26 result line", T, "Result for the period carried to the owner's capital account:",
     "Result for the period carried to the owner's account:"),
    ("S27 personal note line", T, "is a personal loan: its interest is in drawings, not in the business ",
     "is a personal loan: its interest is not in the business "),
    ("S28 individual family table", T, '    if n["family"] and individual:', '    if n["family"] and False:'),
    ("S29 gifts given table", T, '    if n.get("gifts_given"):', "    if False:"),
    ("S30 gifts held wording", T, 'if n["gifts_held"] is not None and individual:', "if False:"),
    ("S31 family support held line", T, '    if n.get("family_support_held") is not None:', "    if False:"),
    ("S32 of none", T, '            return "none" if X(amount) == 0 else', '            return "nil" if X(amount) == 0 else'),
    ("S33 partnership sentence", T, "the share not yet drawn, so the share is counted once.",
     "the share not yet drawn."),
    ("S34 no dividends text", T, '            md += ["No dividends received."]', '            md += ["No dividends."]'),
    ("S35 signer cell", T, '[["Taxpayer", s["name"], "not signed", "not dated"] if individual',
     '[["Signer", s["name"], "not signed", "not dated"] if individual'),
    ("S36 cash-line order", T, '(("Dividends", "Dividends received", 1),', '(("Dividends", "Dividends paid", 1),'),
    ("S37 supporting line", T, '"The cash-basis profit of the business and the income by source go to the accountant as',
     '"The cash-basis profit of the business goes to the accountant as'),
    ("S38 wording", T, 'IND_WORDING = ("I, the taxpayer named below,', 'IND_WORDING = ("I, the taxpayer,'),
    ("S39 share records by end", T, '        if start <= books.day(x["end"]) <= end:', "        if True:"),
    ("S40 individual dispatch", T,
     '    if profile["entity"]["value"] == "individual":\n        return individual_statement',
     '    if False:\n        return individual_statement'),
    ("S41 business label", T, 'last = "Cash-basis profit of the business for the period" if individual else',
     'last = "Cash-basis profit for the period" if individual else'),
    ("S42b rows of J entries", T, 'if e["entry"].startswith("J") and len(e["rows"]) == 1 and by_id[e["rows"][0]]',
     'if len(e["rows"]) == 1 and by_id[e["rows"][0]]'),
    ("S43 no partnership text", T, '            md += ["No partnership shares in the period."]',
     '            md += ["No partnerships."]'),
    ("S44 taxpayer role", T, '"signers": [{"signer": s["signer"], "role": "taxpayer", "name": s["name"],',
     '"signers": [{"signer": s["signer"], "role": "partner", "name": s["name"],'),
    ("S45 IND policies", T, '        "policies": policies,', '        "policies": list(POLICIES),'),
    ("S46 share record detail", T, 'f"{x[\'end\']}, {text(ex(x[\'amount\']))}: {x[\'source\']}", x))',
     'f"{x[\'end\']}: {x[\'source\']}", x))'),
    ("S47 A1 before the signer check", T,                    # Anthony's review, addendum 4 T4
     "    check_a4_individual(signers_given)                       # an input error, before A1 (24.4)\n"
     "    check_a1(period)\n",
     "    check_a1(period)\n"
     "    check_a4_individual(signers_given)                       # an input error, before A1 (24.4)\n"),
]

EQUIVALENT = [
    # Only a personal loan gets the extra 3300 interest; a business loan's repayment entries have no 3300 line
    # (books.lines_for posts its interest to 6800), so adding a business loan's 3300 lines adds nothing.
    ("E01 personal schedule filter", T, "        if loan in personal:", "        if True:"),
]
# S42 (two changes in one mutant) and its entry E02 were removed (addendum 4 T3); S42b tests the J filter.


def caught_by_tests(sources, target, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in sources.items():
            (Path(tmp) / name).write_text(text.replace(old, new) if name == target else text, encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        env.pop("PYTHONPATH", None)
        return any(subprocess.run([sys.executable, "-B", str(t), "-f"], capture_output=True, env=env).returncode
                   for t in TESTS)


def main():
    sources = {f: (SOURCE / f).read_text(encoding="utf-8") for f in FILES}
    print(f"scripts under mutation: {SOURCE}")
    base = caught_by_tests(sources, None, "", "")
    print(f"unmutated: {'FAILS (harness fault)' if base else 'passes'}")
    caught, survivors, bad, equivalent, not_equivalent = [], [], [], [], []
    every = MUTANTS + EQUIVALENT
    names = [m[0] for m in every]
    if len(set(names)) != len(names):
        bad.append("duplicate mutant names")
    for name, target, old, _ in every:
        if sources[target].count(old) != 1:
            bad.append(name)
            print(f"{name}: old text found {sources[target].count(old)} times in {target} (harness fault)")
    kinds = [("mutant", m) for m in MUTANTS] + [("equivalent", m) for m in EQUIVALENT]
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, len(kinds))
    print(f"running {first} to {last} of {len(kinds)}")
    for kind, (name, target, old, new) in kinds[first - 1:last]:
        if sources[target].count(old) != 1:
            continue
        hit = caught_by_tests(sources, target, old, new)
        if kind == "mutant":
            (caught if hit else survivors).append(name)
            print(f"{name}: {'caught' if hit else 'SURVIVED'}")
        else:
            (not_equivalent if hit else equivalent).append(name)
            print(f"{name}: {'CAUGHT, so not equivalent' if hit else 'survived, accepted equivalent'}")
    print(f"part {first} to {last}; {len(MUTANTS)} mutants in all: {len(caught)} caught, {len(survivors)} survived; "
          f"{len(EQUIVALENT)} equivalents: {len(equivalent)} survived as expected, {len(not_equivalent)} caught; "
          f"{len(bad)} harness faults")
    return 1 if base or survivors or bad or not_equivalent else 0


if __name__ == "__main__":
    raise SystemExit(main())
