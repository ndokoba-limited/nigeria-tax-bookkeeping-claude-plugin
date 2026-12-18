"""Mutation check for the B6 company code in books.py, books_profile.py, books_report.py and books_partners.py.

Each mutant is one exact text change to one script (the old text must occur exactly once in that script). All
five B6 scripts are copied to a temporary folder, the one change is made there, and the B6 tests
(test_books_company.py, then test_statement_company.py) run with BOOKS_DIR set to that folder and unittest's -f.
A mutant is caught when a test file fails. The scripts under review are never changed. EQUIVALENT lists the
mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_books_company.py [FIRST LAST]

FIRST and LAST (1-based, inclusive) pick a slice of MUTANTS + EQUIVALENT. Every mutant run counts toward a part
(Anthony's ruling of 2026-11-26: at most 25 runs, equivalents included, and under 10 minutes).
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
SCRIPTS = ROOT / "ng-finance" / "scripts"
FILES = ("books.py", "books_profile.py", "books_report.py", "books_partners.py", "statement_of_accounts.py")
SOURCE = HERE if all((HERE / f).is_file() for f in FILES) else SCRIPTS
TESTS = [HERE / "test_books_company.py", HERE / "test_statement_company.py"]

MUTANTS = [
    # books_profile.py
    ("P01 shareholder role", "books_profile.py", '"gift_giver", "shareholder"}', '"gift_giver"}'),
    ("P02 company without directors", "books_profile.py", 'if entity == "company" and "directors" not in profile:',
     "if False:"),
    ("P03 directors outside a company", "books_profile.py", 'if entity != "company" and "directors" in profile:',
     "if False:"),
    ("P04 director listed twice", "books_profile.py", '("accounts", "counterparties", "directors")',
     '("accounts", "counterparties")'),
    ("P05 director code shape", "books_profile.py",
     '    elif name == "directors":\n        _text(item["code"], f"{ref}.code")\n',
     '    elif name == "directors":\n'),
    ("P06 director from shape", "books_profile.py",
     '        _date(item["from"], f"{ref}.from")\n        _date(item["to"], f"{ref}.to", nullable=True)\n'
     '    elif name == "partners":',
     '        _date(item["to"], f"{ref}.to", nullable=True)\n    elif name == "partners":'),
    ("P07 director to shape", "books_profile.py",
     '        _date(item["to"], f"{ref}.to", nullable=True)\n    elif name == "partners":',
     '    elif name == "partners":'),
    # books.py
    ("B02 share_capital category", "books.py",
     '    "share_capital": (None, "3010", "req", "shareholder"),  # a company (company-expected.md section 3)\n', ""),
    ("B03 share_capital on a debit row", "books.py", '"share_capital": (None, "3010", "req"',
     '"share_capital": ("3010", "3010", "req"'),
    ("B04 share_capital outside a company", "books.py", 'if cat == "share_capital" and not company:', "if False:"),
    ("B05 officer word", "books.py", 'officer = "director" if company else "partner"', 'officer = "partner"'),
    ("B06 company runs B8", "books.py", "    if company:                                              # B6: directors",
     "    if False:                                              # B6: directors"),
    ("B07 no officers", "books.py", 'officers = [d["code"] for d in profile["directors"]]', "officers = []"),
    ("B08 mapping by partners", "books.py", '    if company:\n        partner_codes = {d["code"] for d in profile["directors"]}',
     '    if False:\n        partner_codes = {d["code"] for d in profile["directors"]}'),
    ("B09 loan account code", "books.py", 'drawings = {code: f"2700:{code}" for code in officers}',
     'drawings = {code: f"2710:{code}" for code in officers}'),
    ("B10 loan account name", "books.py", 'names[drawings[code]] = f"Director\'s loan account: {code}"',
     'names[drawings[code]] = f"{code} drawings"'),
    ("B11 chart names", "books.py",
     '    "2700": "Directors\' loan accounts", "3010": "Share capital", "3800": "Retained result",\n', ""),
    ("B12 F2 wording", "books.py", 'to = "the director\'s loan account" if company else "the drawings"',
     'to = "the drawings"'),
    ("B13 lines_for not told", "books.py", "lines_for(group, banks, cps, drawings, loans, led, sup, company)",
     "lines_for(group, banks, cps, drawings, loans, led, sup)"),
    ("B14 TB without 2700", "books.py", '(["2700", "3010"] if co else [])', '(["3010"] if co else [])'),
    ("B15 TB without 3800", "books.py", '(["3800"] if co else [])', "([] if co else [])"),
    ("B16 TB 2700 not summed", "books.py", 'or acc == "2700" else', 'or acc == "2799" else'),
    ("B17 retain profit to the wrong side", "books.py", 'lines = [("3900", result, 0), ("3800", 0, result)]',
     'lines = [("3800", result, 0), ("3900", 0, result)]'),
    ("B18 retain loss to the wrong side", "books.py", 'lines = [("3800", -result, 0), ("3900", 0, -result)]',
     'lines = [("3900", -result, 0), ("3800", 0, -result)]'),
    ("B19 retain label", "books.py", 'entries.append(entry_obj(f"C{yy}-2", ["retain"], lines))',
     'entries.append(entry_obj(f"C{yy}-2", ["share"], lines))'),
    ("B20 company closes as a partnership", "books.py", "        if company:\n            closing = close_company",
     "        if False:\n            closing = close_company"),
    ("B21 F9 on a nil account", "books.py", "            if owed > 0:", "            if owed >= 0:"),
    ("B22 F9 wording", "books.py", "Director's loan account overdrawn at the period end: {code} owes ",
     "Director's loan account overdrawn: {code} owes "),
    ("B23 family check names a partner", "books.py", "is not a {officer}\", rid)", "is not a partner\", rid)"),
    ("B24 nil result posts C2 lines", "books.py",
     '    elif result < 0:\n        lines = [("3800", -result, 0), ("3900", 0, -result)]\n    else:\n        lines = []\n',
     '    else:\n        lines = [("3800", -result, 0), ("3900", 0, -result)]\n'),
    ("B25 company F5 wording", "books.py", 'if led.get("3150") != 0 and company:', 'if led.get("3150") != 0 and False:'),
    # books_report.py
    ("R01 nil account as owed", "books_report.py", 'for acc, c, v in owed if v > 0]', "for acc, c, v in owed if v >= 0]"),
    ("R02 nil account left out", "books_report.py", "for acc, c, v in owed if v <= 0]", "for acc, c, v in owed if v < 0]"),
    ("R03 owed line name", "books_report.py", 'f"Owed by director {c}"', 'f"Director\'s loan account {c}"'),
    ("R04 no share capital", "books_report.py", 'equity = [("3010", "Share capital", -bal("3010"))] if ctx.company else []',
     "equity = []"),
    ("R05 no retained result", "books_report.py", 'equity.append(("3800", "Retained result", -bal("3800")))',
     "pass"),
    ("R06 share capital column", "books_report.py", '    if acc == "3010":\n        return "Share capital"\n', ""),
    ("R07 director columns swapped", "books_report.py", 'return "Director in" if cr > dr else "Director out"',
     'return "Director out" if cr > dr else "Director in"'),
    ("R08 company column order", "books_report.py", '"Gifts", "Share capital", "Director in", "Loans in"',
     '"Gifts", "Director in", "Share capital", "Loans in"'),
    ("R09 partnership columns for a company", "books_report.py",
     "(COMPANY_IN, COMPANY_OUT) if self.company else (CASH_IN, CASH_OUT)", "(CASH_IN, CASH_OUT)"),
    ("R10 company hand-off rounding", "books_report.py", "    if ctx.company:                                          # company-expected.md section 18",
     "    if False:                                          # company-expected.md section 18"),
    ("R11 hand-off partner table", "books_report.py", "    if partners:\n        md += table", "    if True:\n        md += table"),
    ("R12 reason H wording", "books_report.py",
     'to = "the director\'s loan account" if ctx.company else "the drawings"   # company', 'to = "the drawings"   # company'),
    ("R13 family excess accounts", "books_report.py",
     '            self.drawings = {f"2700:{code}" for code in self.directors}', "            pass"),
    ("R14 cash-flow header", "books_report.py", 'head = ["Month"] + list(cf["total"])',
     'head = ["Month"] + list(COLUMNS) + ["Net", "Closing cash"]'),
    ("R15 no directors", "books_report.py", 'self.directors = [d["code"] for d in profile.get("directors", [])]',
     "self.directors = []"),
    # books_partners.py
    ("Q01 partner report for a company", "books_partners.py", '    if entity != "partnership":', "    if False:"),
    ("Q02 partner report message", "books_partners.py", "the partner report is for a partnership\")",
     "not a partnership\")"),
]

EQUIVALENT = [
]

RETIRED = {
    # Job B7 (individual-expected-addendum-4.md T5, ruled 2026-11-28) removes the check_supported company refusal on
    # purpose: after B7 no entity is refused there (the entity check is B9 in books_profile.py). The old text must
    # be absent from books.py, as mutate_books.py requires of its retired entries.
    "B01 company refused": ("books.py", 'if entity not in ("partnership", "company"):',
                            "B7 removes the check_supported company refusal on purpose"),
}
OWN_MUTANTS = MUTANTS                                        # mutate_statement_company.py runs main with its own list


def caught_by_tests(sources, target, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in sources.items():
            (Path(tmp) / name).write_text(text.replace(old, new) if name == target else text, encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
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
    for name, (target, old, reason) in (RETIRED.items() if MUTANTS is OWN_MUTANTS else ()):
        if sources[target].count(old) != 0:
            bad.append(name)
            print(f"{name}: retired, but its old text is still in {target} (harness fault)")
        else:
            print(f"{name}: retired ({reason})")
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
