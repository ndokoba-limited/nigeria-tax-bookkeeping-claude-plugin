"""Mutation check for books.py (Step 5.5, job B2, revision 1).

Each mutant is one exact text change to books.py (the old text must occur
exactly once), written to a temporary folder and run against the four test
files below with BOOKS_DIR set to that folder. A mutant is caught when any
test file fails. books.py is never changed.

books.py is read from this folder (review draft) or, when this file sits in
evals/books/, from the plugin's scripts/ folder.

EQUIVALENT lists the mutants accepted as equivalent (Anthony, 2026-11-05;
reasons in stops-expected-r1.md section 6). They are run too; each must
survive. One that is caught is reported as not equivalent.

    python -B mutate_books.py [FIRST LAST]

FIRST LAST (job B8, review/b8/b8-expected.md 7.2) run a slice of the entries; each part counts the retired
entries in its own slice, and the whole-set retired check is made on a whole run only.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
SOURCE = HERE / "books.py" if (HERE / "books.py").is_file() else ROOT / "ng-finance" / "scripts" / "books.py"
TESTS = [HERE / "test_books_k95.py", HERE / "test_books_stops.py", HERE / "test_books_survivors.py",
         HERE / "test_books_r1.py"]

MUTANTS = [
    ("M01 B10 negative", 'if x < 0:\n                stop("B10"', 'if x < -1:\n                stop("B10"'),
    ("M02 B10 kobo", "(x * 100).denominator != 1", "(x * 10).denominator != 1"),
    ("M03 B10 neither", '(ex(row["debit"]) > 0) == (ex(row["credit"]) > 0)',
     '(ex(row["debit"]) > 0) and (ex(row["credit"]) > 0)'),
    ("M04 B10 duplicate", "        seen.add(rid)\n\n\ndef check_accounts", "        pass\n\n\ndef check_accounts"),
    ("M05 B2 off", 'if row["account"] not in codes:', "if False:"),
    ("M06 B6 longer", "end >= anniversary(start)", "end > anniversary(start)"),
    ("M07 B6 gap", "if start > expected:", "if start > expected + dt.timedelta(days=1):"),
    ("M08 B6 row outside", "any(s <= d <= e for s, e in periods)", "any(s <= d for s, e in periods)"),
    ("M09 B6 commencement", "if n == 1 and start != commencement:", "if n == 0 and start != commencement:"),
    ("M10 B8 sum", 'sum(e["share"] for e in active) != 1', 'sum(e["share"] for e in active) > 1'),
    ("M11 B8 change", "if d not in starts:", "if False:"),
    ("M12 B8 rank", '(b["from"], 0, "one partner', '(b["from"], 4, "one partner'),
    ("M13 B4 role", "if has != role:", "if False:"),
    ("M14 B4 asset cost", 'ex(asset["cost"]) != ex(row["debit"])', 'ex(asset["cost"]) > ex(row["debit"])'),
    ("M15 B4 E6", "if dp not in partner_codes:", "if dp is None:"),
    ("M16 B4 none kind", 'if kind == "none" and cp is not None:', "if False:"),
    ("M17 B4 adjustment twice", "if rid in adjusted:", "if False:"),
    ("M18 B7 interest", "interest is not None and interest > amount", "interest is not None and interest > amount + 1"),
    ("M19 B7 owed", 'if principal > owed[loan["id"]]:', 'if principal > owed[loan["id"]] + 100000:'),
    ("M20 B7 principal", 'if amount != ex(loan["principal"]):', "if False:"),
    ("M21 B5 date-time", 'a["trans_date"] != b["trans_date"]', 'a["trans_date"][:10] != b["trans_date"][:10]'),
    ("M22 B5 side", '(ex(a["debit"]) > 0) == (ex(b["debit"]) > 0)', "False"),
    ("M23 B3 statement tie", "max(mine, key=lambda t: (t[0], t[1]))", "min(mine, key=lambda t: (t[0], t[1]))"),
    ("M24 B3 month end", "when <= month_end), Fraction(0))", "when < month_end), Fraction(0))"),
    ("M25 B11 off", "if dr_total != cr_total:", "if False:"),
    ("M26 order B7 before B4", "    check_mapping(posted_rows, profile, set(partner_order))  # B4\n"
     "    loans = check_loans(posted_rows, profile)                # B7\n",
     "    loans = check_loans(posted_rows, profile)                # B7\n"
     "    check_mapping(posted_rows, profile, set(partner_order))  # B4\n"),
    ("M27 held out clears all", "clear = min(max(held, Fraction(0)), amount)", "clear = amount"),
    ("M28 F1 off", "        if interest is None:\n            flags.append", "        if False:\n            flags.append"),
    ("M29 C2 rounded", "result * shares[c]", "round(result * shares[c], 2)"),
    ("M30 C3 drawings", "        if v > 0:\n            dr_lines.append((current[c]",
     "        if v > 1000000:\n            dr_lines.append((current[c]"),
    ("M31 posting tie by id", "items.sort(key=lambda t: (t[0], t[1]))", "items.sort(key=lambda t: t[0])"),
    ("M32 TB 2200 sub-ledgers", 'acc.startswith("2200:")), Fraction(0))', 'acc.startswith("2200:FAM2")), Fraction(0))'),
    ("M33 opening balance", 'if ex(a["opening_balance"]) != 0:', 'if ex(a["opening_balance"]) < 0:'),
    ("M34 F4 old category", "{original[r['id']]['category']} to", "{r['category']} to"),
    ("M35 F3 sign", "text(-led.get('2300'))", "text(led.get('2300'))"),
    ("M36 reason B4", '"B4": ("a row cannot be mapped:', '"B4": ("a row cannot be posted:'),
    ("M37 interest line", '([("6800", interest)] if interest else [])', "[]"),
    ("M38 loss side", "    if result > 0:\n        cr_lines.append", "    if result >= 0:\n        cr_lines.append"),
    # revision 1
    ("M39 B11 wiring removed", "    for label, dr_total, cr_total, assets, claims in balance_checks:          # B11\n"
     "        check_trial_balance(label, dr_total, cr_total)\n        check_financial_position(label, assets, claims)\n",
     "    pass\n"),
    ("M40 B11 position call removed", "        check_financial_position(label, assets, claims)\n", ""),
    ("M41 supported 1500", ' or a["ledger"] == "1500"', ""),
    ("M42 supported loan ledger", r're.fullmatch(r"21\d{2}", loan["ledger"])', r're.fullmatch(r"2\d{3}", loan["ledger"])'),
    ("M43 supported shared ledger", 'if len(ledgers) != len(profile["accounts"]) + len(profile["loans"]):', "if False:"),
    ("M44 supported 9 partners", "}) > 9:", "}) > 10:"),
    ("M45 B7 receipt date", 'day(loan["received_on"]) == row_day(row)', "True"),
    ("M46 B7 receipt matches none", 'if not cands:\n                    stop("B7"', 'if False:\n                    stop("B7"'),
    ("M47 B7 received twice", 'if loan["id"] in received_in:', "if False:"),
    ("M48 B7 listed on two loans", "elif listed:\n            stop", "elif False:\n            stop"),
    ("M49 B4 asset entry no row", 'if rid not in by_id:\n            stop("B4", "an asset',
     'if False:\n            stop("B4", "an asset'),
    ("M50 B4 asset entry category", 'if by_id[rid]["category"] != "fixed_asset_purchase":', "if False:"),
    ("M51 B4 asset entry twice", '        if rid in seen:\n            stop("B4"', '        if False:\n            stop("B4"'),
    ("M52 B7 repayment entry no row", 'if rid not in by_id:\n                stop("B7"', 'if False:\n                stop("B7"'),
    ("M53 B7 repayment entry lender", ' or r["counterparty"] != loan["lender"]', ""),
    ("M54 B7 repayment entry category", 'r["category"] != "loan_repayment" or ', ""),
    ("M55 reason B7", "is received a second time", "is received twice"),
]

RETIRED = {
    # Job B2b (opening-expected.md, accepted 2026-11-05) removed or moved the code these mutate. Each must
    # be absent from books.py; mutate_books_b2b.py carries M19 and M32 adapted, and the rule M33 tested is gone.
    "M19 B7 owed": "owed is keyed by pool item (owed[loan[\"key\"]]); adapted as M19 in mutate_books_b2b.py",
    "M32 TB 2200 sub-ledgers": "2200, 2500 and 2600 are summed by one helper; adapted as M32 in mutate_books_b2b.py",
    "M33 opening balance": "the opening-balance input error is removed (04-open-items.md E9)",
}

EQUIVALENT = [
    ("E1 abs in TB credit total", "cr_total = -sum(v for _, v in tb if v < 0)", "cr_total = sum(abs(v) for _, v in tb if v < 0)"),
    ("E2 + 0 in C3", "cr_lines.append((drawings[c], 0, v))", "cr_lines.append((drawings[c], 0, v + 0))"),
    ("E3 pair date from g[1]", 'items.append((g[0]["trans_date"]', 'items.append((g[1]["trans_date"]'),
    ("E4 shares at period end", "in_force(entries, start)}", "in_force(entries, end)}"),
    ("E5 held balance not clamped", "clear = min(max(held, Fraction(0)), amount)", "clear = min(held, amount)"),
    ("E6 29 February anniversary", "return dt.date(start.year + 1, 3, 1)", "return dt.date(start.year + 1, 2, 28)"),
]


def caught_by_tests(source, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "books.py").write_text(source.replace(old, new), encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        return any(subprocess.run([sys.executable, "-B", str(t)], capture_output=True, env=env).returncode
                   for t in TESTS)


def main():
    source = SOURCE.read_text(encoding="utf-8")
    print(f"books.py under mutation: {SOURCE}")
    caught, survivors, bad, equivalent, not_equivalent, retired = [], [], [], [], [], []
    # Job B8 (review/b8/b8-expected.md 7.2): FIRST LAST pick a slice of the 61 entries (MUTANTS then EQUIVALENT,
    # 1-based, inclusive). Every RETIRED name is checked in every run (in MUTANTS exactly once, its old text absent
    # from books.py); a part reports and counts the retired entries inside its slice; the whole-set check is made
    # on a whole run only.
    every = [("mutant", m) for m in MUTANTS] + [("equivalent", m) for m in EQUIVALENT]
    whole = len(sys.argv) != 3
    first, last = (1, len(every)) if whole else (int(sys.argv[1]), int(sys.argv[2]))
    print(f"running {first} to {last} of {len(every)}")
    for name in RETIRED:
        entry = [m for m in MUTANTS if m[0] == name]
        if len(entry) != 1 or source.count(entry[0][1]) != 0:
            bad.append(name)
            print(f"{name}: retired, but it is not in MUTANTS once or its old text is still in books.py "
                  "(harness fault)")
    for kind, (name, old, new) in every[first - 1:last]:
        items = [(name, old, new)]
        for name, old, new in items:
            if name in RETIRED:
                if name not in bad:
                    retired.append(name)
                    print(f"{name}: retired ({RETIRED[name]})")
                continue
            if source.count(old) != 1:
                bad.append(name)
                print(f"{name}: old text found {source.count(old)} times (harness fault)")
                continue
            hit = caught_by_tests(source, old, new)
            if kind == "mutant":
                (caught if hit else survivors).append(name)
                print(f"{name}: {'caught' if hit else 'SURVIVED'}")
            else:
                (not_equivalent if hit else equivalent).append(name)
                print(f"{name}: {'CAUGHT, so not equivalent' if hit else 'survived, accepted equivalent'}")
    print(f"{len(MUTANTS)} mutants: {len(caught)} caught, {len(survivors)} survived; "
          f"{len(EQUIVALENT)} accepted equivalents: {len(equivalent)} survived as expected, "
          f"{len(not_equivalent)} caught; {len(bad)} harness faults; "
          f"{len(retired)} retired{'' if whole else ' in this part'}")
    if whole and sorted(retired) != sorted(RETIRED):
        bad.append("retired list")
        print(f"retired: {retired}, expected exactly {sorted(RETIRED)} (harness fault)")
    return 1 if survivors or bad or not_equivalent else 0


if __name__ == "__main__":
    raise SystemExit(main())
