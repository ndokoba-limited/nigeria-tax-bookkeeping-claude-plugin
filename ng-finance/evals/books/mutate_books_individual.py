"""Mutation check for the B7 individual code in books.py, books_profile.py and books_report.py.

Each mutant is one exact text change to one script (the old text must occur exactly once in that script). All
five B7 scripts are copied to a temporary folder, the one change is made there, and the B7 tests
(test_books_individual.py, then test_statement_individual.py) run with BOOKS_DIR set to that folder and
unittest's -f. A mutant is caught when a test file fails. The scripts under review are never changed. EQUIVALENT
lists the mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_books_individual.py [FIRST LAST]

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
TESTS = [HERE / "test_books_individual.py", HERE / "test_statement_individual.py"]

MUTANTS = [
    # books_profile.py
    ("P01 partnership role", "books_profile.py", 'ROLES |= {"partnership", "dividend_payer"}',
     'ROLES |= {"dividend_payer"}'),
    ("P02 dividend_payer role", "books_profile.py", 'ROLES |= {"partnership", "dividend_payer"}',
     'ROLES |= {"partnership"}'),
    ("P03 shares outside an individual", "books_profile.py",
     'if entity != "individual" and "partnership_shares" in profile:', "if False:"),
    ("P04 purpose not required", "books_profile.py", 'if "purpose" not in item:', "if False:"),
    ("P05 purpose value", "books_profile.py", 'if item["purpose"] not in ("business", "personal"):', "if False:"),
    ("P06 purpose elsewhere accepted", "books_profile.py", '    elif name == "loans" and "purpose" in item:',
     "    elif False:"),
    ("P07 drawings_partner allowed", "books_profile.py",
     'stop("B1", "drawings_partner is not used for an individual", f"{ref}.drawings_partner")', "pass"),
    ("P08 individual family needs drawings_partner", "books_profile.py",
     'if item["role"] == "family" and entity == "individual":', "if False:"),
    ("P09 share text fields", "books_profile.py",
     '        for key in ("id", "partnership", "partner", "source"):\n            _text(item[key], f"{ref}.{key}")\n', ""),
    ("P10 share date shapes", "books_profile.py",
     '        _date(item["start"], f"{ref}.start")\n        _date(item["end"], f"{ref}.end")\n        if item["start"]',
     '        if item["start"]'),
    ("P11 start after end", "books_profile.py", 'if item["start"] > item["end"]:', "if False:"),
    ("P12 share amount shape", "books_profile.py", '        _number(item["amount"], f"{ref}.amount")\n\n\ndef _repayments',
     "\n\ndef _repayments"),
    ("P13 share kobo", "books_profile.py", 'if (Fraction(str(item["amount"])) * 100).denominator != 1:', "if False:"),
    ("P14 shares required", "books_profile.py", ' | {"partnership_shares"}', ""),
    ("P15 purpose required everywhere", "books_profile.py", 'OPTIONAL["loans"] = {"purpose"}',
     'OPTIONAL["loans"] = set()'),
    ("P16 entity not passed", "books_profile.py", "_item(name, item, iref, entity)", "_item(name, item, iref)"),
    # books.py
    ("B01 individual categories elsewhere", "books.py", "if cat in INDIVIDUAL_CATEGORIES and not individual:",
     "if False:"),
    ("B02 IND_MAP not used in mapping", "books.py", "            spec = IND_MAP.get(cat, spec)", "            pass"),
    ("B03 drawings counterparty", "books.py", '"drawings": ("3300", "3300", "none", None),',
     '"drawings": ("3300", "3300", "any", None),'),
    ("B04 family support received", "books.py", '"family_support": ("3300", "3170", "req", "family"),',
     '"family_support": ("3300", "3150", "req", "family"),'),
    ("B05 unknown counterparty wording", "books.py", "if cp is not None and cp not in cps and individual:",
     "if False:"),
    ("B06 family drawings_partner check", "books.py", "if cat in FAMILY_CATEGORIES and not individual:",
     "if cat in FAMILY_CATEGORIES:"),
    ("B07 share counterparty check", "books.py",
     "    check_share_counterparties(profile)                      # then partnership shares (B7)\n", ""),
    ("B08 share role", "books.py", 'if cps[code]["role"] != "partnership":', "if False:"),
    ("B09 share unknown", "books.py",
     "stop(\"B4\", f\"partnership '{code}' is not in books_profile.counterparties\", ref)", "pass"),
    ("B10 share periods", "books.py",
     "    check_share_periods(profile, periods)                    # B6 (B7: partnership shares)\n", ""),
    ("B11 share end outside", "books.py", "if not any(s <= end <= e for s, e in periods):",
     "if not any(s <= end for s, e in periods):"),
    ("B12 individual runs B8", "books.py",
     "    elif individual:                                         # B7: no officers, so no B8\n"
     "        entries, partner_order, officers = [], [], []\n", ""),
    ("B13 loss share sides", "books.py", '[("4200", -amount, 0), (sub, 0, -amount)]',
     '[(sub, -amount, 0), ("4200", 0, -amount)]'),
    ("B14 N rows label", "books.py", "[f\"share {item['id']}\"]", "[item[\"id\"]]"),
    ("B15 N entry name", "books.py", 'entry = f"N{yy}-{n}"', 'entry = f"J{yy}-{n}"'),
    ("B16 shares by start", "books.py", 'if start <= day(item["end"]) <= end]', 'if start <= day(item["start"]) <= end]'),
    ("B50 share filter strict at the start", "books.py", 'if start <= day(item["end"]) <= end]',
     'if start < day(item["end"]) <= end]'),                  # Anthony's review, addendum 4 T4
    ("B17 individual TB", "books.py", "        if individual:\n            tb = trial_balance_individual",
     "        if False:\n            tb = trial_balance_individual"),
    ("B18 TB 1600 not summed", "books.py", 'heads = ("1600", "2200", "2500", "2600")', 'heads = ("2200", "2500", "2600")'),
    ("B19 TB order", "books.py", '["3170", "3200", "3300"]', '["3200", "3170", "3300"]'),
    ("B20 TB without 1600", "books.py", '+ ["1500", "1600"]', '+ ["1500"]'),
    ("B21 individual closes as a partnership", "books.py",
     "        elif individual:\n            closing = close_individual", "        elif False:\n            closing = close_individual"),
    ("B22 close loop accounts", "books.py", "    for acc in IND_PL_ACCOUNTS:\n        v = led.get(acc)",
     "    for acc in PL_ACCOUNTS:\n        v = led.get(acc)"),
    ("B23 result accounts", "books.py", "result = -sum(led.get(acc) for acc in IND_PL_ACCOUNTS)",
     "result = -sum(led.get(acc) for acc in PL_ACCOUNTS)"),
    ("B24 C2 profit sides", "books.py", 'post(2, "result", [("3900", result, 0), ("3200", 0, result)])',
     'post(2, "result", [("3200", result, 0), ("3900", 0, result)])'),
    ("B25 C2 loss sides", "books.py", 'post(2, "result", [("3200", -result, 0), ("3900", 0, -result)])',
     'post(2, "result", [("3900", -result, 0), ("3200", 0, -result)])'),
    ("B26 C2 nil", "books.py", '        post(2, "result", [])', '        post(2, "result", [("3200", 0, 0), ("3900", 0, 0)])'),
    ("B27 C3 sides", "books.py", '[("3100", cap, 0), ("3200", 0, cap)] if cap else []',
     '[("3200", cap, 0), ("3100", 0, cap)] if cap else []'),
    ("B28 C4 debit sides", "books.py", 'post(4, "drawings", [("3200", draw, 0), ("3300", 0, draw)])',
     'post(4, "drawings", [("3300", draw, 0), ("3200", 0, draw)])'),
    ("B29 C4 credit sides", "books.py", 'post(4, "drawings", [("3300", -draw, 0), ("3200", 0, -draw)])',
     'post(4, "drawings", [("3200", -draw, 0), ("3300", 0, -draw)])'),
    ("B30 C1 label", "books.py", 'post(1, "close", debits + credits)', 'post(1, "share", debits + credits)'),
    ("B31 F5 wording", "books.py", 'if led.get("3150") != 0 and individual:', "if False:"),
    ("B32 F10", "books.py", "        for item in shares_in:                               # F10",
     "        for item in []:                               # F10"),
    ("B33 F11", "books.py", 'if individual and led.get("3170") != 0:', "if False:"),
    ("B34 F11 sign", "books.py", "{text(-led.get('3170'))} is held", "{text(led.get('3170'))} is held"),
    ("B35 lines_for targets", "books.py", "        debit_target, credit_target = IND_MAP.get(cat, MAP[cat])[:2]",
     "        pass"),
    ("B36 PTN target", "books.py", 'target = f"1600:{cp}"', 'target = f"1600:{cp}X"'),
    ("B37 personal interest", "books.py", 'if loan.get("purpose") == "personal":', "if False:"),
    ("B38 personal interest account", "books.py", 'dr = [("3300", v) if acc == "6800" else (acc, v) for acc, v in dr]',
     'dr = [("3200", v) if acc == "6800" else (acc, v) for acc, v in dr]'),
    ("B39 pool purpose", "books.py", '"purpose": loan.get("purpose")}', '"purpose": None}'),
    ("B40 held-out excess account", "books.py", 'excess_to = "3300" if individual else drawings[partner]',
     'excess_to = "3200" if individual else drawings[partner]'),
    ("B41 F2 individual wording", "books.py", "if excess and individual:", "if False:"),
    ("B42 1600 sub-ledger name", "books.py", 'f"Partnership {c[\'code\']}: share not yet drawn"',
     'f"Partnership {c[\'code\']}"'),
    ("B43 IND_PL order", "books.py", 'PL_ACCOUNTS[:2] + ("4200", "4300") + PL_ACCOUNTS[2:]',
     'PL_ACCOUNTS[:2] + ("4300", "4200") + PL_ACCOUNTS[2:]'),
    ("B44 capital_introduced side", "books.py", '"capital_introduced": (None, "3100", "none", None),',
     '"capital_introduced": ("3100", "3100", "none", None),'),
    ("B45 partnership_drawing required", "books.py", '"partnership_drawing": (None, "PTN", "req", "partnership"),',
     '"partnership_drawing": (None, "PTN", "opt", "partnership"),'),
    ("B46 dividend side", "books.py", '"dividend_received": (None, "4300", "req", "dividend_payer"),',
     '"dividend_received": ("4300", "4300", "req", "dividend_payer"),'),
    ("B47 partnership_drawing side", "books.py", '"partnership_drawing": (None, "PTN", "req", "partnership"),',
     '"partnership_drawing": ("PTN", "PTN", "req", "partnership"),'),
    ("B48 gift_given counterparty", "books.py", '"gift_given": ("3300", None, "any", None),',
     '"gift_given": ("3300", None, "none", None),'),
    ("B49 chart names", "books.py", '"3170": "Family support received", "3200": "Owner\'s capital account", "3300": "Drawings",',
     '"3170": "Family support", "3200": "Owner\'s capital account", "3300": "Drawings",'),
    # books_report.py
    ("R01 drawings account", "books_report.py", 'self.drawings = {"3300"}', 'self.drawings = {"3301"}'),
    ("R02 individual columns", "books_report.py", "            self.cash_in, self.cash_out = IND_IN, IND_OUT",
     "            pass"),
    ("R03 partnerships", "books_report.py", 'if c["role"] == "partnership"]', 'if c["role"] == "family"]'),
    ("R04 nil partnership side", "books_report.py", "for acc, c, v in held if v >= 0]", "for acc, c, v in held if v > 0]"),
    ("R05 drawn-ahead sign", "books_report.py", '-v) for acc, c, v in held if v < 0]', 'v) for acc, c, v in held if v < 0]'),
    ("R06 individual equity", "books_report.py",
     "    if ctx.individual:                                       # individual-expected.md section 15",
     "    if False:                                       # individual-expected.md section 15"),
    ("R07 dividends column", "books_report.py", 'if acc == "4300":', 'if acc == "4301":'),
    ("R08 family support in column", "books_report.py", '    if acc == "3170":\n        return "Family support in"',
     '    if acc == "3171":\n        return "Family support in"'),
    ("R09 capital column", "books_report.py", '    if acc == "3100":\n        return "Capital introduced"',
     '    if acc == "3101":\n        return "Capital introduced"'),
    ("R10 N entries in the cash flow", "books_report.py", 'if kind == "C" or kind == "N":', 'if kind == "C":'),
    ("R11 hand-off rounding", "books_report.py",
     "    if ctx.individual:                                       # individual-expected-addendum-3.md R10.2\n"
     "        diff = None\n", ""),
    ("R12 H for an individual", "books_report.py", 'if cat == "funds_held_out" and ctx.individual:', "if False:"),
    ("R13 H question", "books_report.py", 'f"Was the {x} support from the taxpayer, or',
     'f"Was the {x} support from the owner, or'),
    ("R14 share amount sign", "books_report.py",
     'amount = sum((cr - dr for acc, dr, cr in lines if acc == "4200"), Fraction(0))',
     'amount = sum((dr - cr for acc, dr, cr in lines if acc == "4200"), Fraction(0))'),
    ("R15 share detail", "books_report.py",
     "\"detail\": f\"{x['partnership']}, partner {x['partner']}, {x['start']} to {x['end']}\",",
     "\"detail\": f\"{x['partnership']}, {x['start']} to {x['end']}\","),
    ("R16 own-account pairs", "books_report.py", 'elif e["entry"][0] == "J" and len(e["rows"]) == 2:',
     'elif e["entry"][0] == "J" and len(e["rows"]) == 3:'),
    ("R17 dividends account", "books_report.py",
     'v = sum((cr - dr for acc, dr, cr in lines if acc == "4300"), Fraction(0))',
     'v = sum((cr - dr for acc, dr, cr in lines if acc == "4200"), Fraction(0))'),
    ("R18 total", "books_report.py", 'total = profit + sum((x["amount"] for x in sources), Fraction(0))',
     "total = profit"),
    ("R19 not-income order", "books_report.py", '("Loans received", "Loans in")', '("Loans received", "Held in")'),
    ("R20 hand-off shares kind", "books_report.py",
     '                                                    if x["kind"] == "partnership_share"), Fraction(0)))',
     '                                                    if x["kind"] == "dividend"), Fraction(0)))'),
    ("R21 business label", "books_report.py",
     'last = "Cash-basis profit of the business for the period" if "income_by_source" in p else',
     'last = "Cash-basis profit for the period" if "income_by_source" in p else'),
    ("R22 share line label", "books_report.py",
     '            body += [[("Share of partnership profit: " if x["kind"] == "partnership_share" else "Dividends received: ")',
     '            body += [[("Share: " if x["kind"] == "partnership_share" else "Dividends received: ")'),
    ("R23 hand-off table", "books_report.py",
     '                    [[f"{h[\'start\']} to {h[\'end\']}", h["profit"]["text"], h["partnership_shares"]["text"],',
     '                    [[f"{h[\'start\']} to {h[\'end\']}", h["profit"]["text"], h["dividends"]["text"],'),
    ("R24 hand-off once", "books_report.py", "            hand.append(h)\n            continue\n", "            hand.append(h)\n"),
    ("R25 own-account line", "books_report.py",
     '"Own-account transfers received (left out: money moved between own accounts)"',
     '"Own-account transfers received"'),
]

EQUIVALENT = [
    # A partnership share posts on its own date or the period end: the N entry has no bank line, and the posting date
    # is read only by the bank tie-out (books.tie_out sums bank-ledger postings), so the output is the same.
    ("E01 N entry date", "books.py", 'led.post(label, entry, lines, day(item["end"]))', "led.post(label, entry, lines, end)"),
    # No row posts a debit to 1600 from a bank entry: partnership_drawing is a credit only (B47 shows a debit stops
    # B4), and N entries are left out of the cash flow, so the direction test never sees a debit.
    ("E02 partnership drawings direction", "books_report.py", 'if acc.startswith("1600:") and cr > dr:',
     'if acc.startswith("1600:"):'),
]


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
