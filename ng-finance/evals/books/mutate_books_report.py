"""Mutation check for books_report.py (Step 5.5, job B3; R61 added in B3b).

Each mutant is one exact text change to books_report.py (the old text must
occur exactly once), written to a temporary folder and run against
test_books_report.py with BOOKS_DIR set to that folder. A mutant is caught
when the test file fails. books_report.py is never changed.

books_report.py is read from this folder (review draft) or, when this file
sits in evals/books/, from the plugin's scripts/ folder. EQUIVALENT lists the
mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_books_report.py [FIRST LAST]

FIRST and LAST (1-based, inclusive) pick a slice of MUTANTS + EQUIVALENT, so
the run can be split into foreground parts of under 10 minutes each.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
SOURCE = (HERE / "books_report.py" if (HERE / "books_report.py").is_file()
          else ROOT / "ng-finance" / "scripts" / "books_report.py")
TESTS = [HERE / "test_books_report.py"]

MUTANTS = [
    # cash book
    ("R01 contra keeps the bank", "contra = [acc for acc, _, _ in lines if acc != ledger]",
     "contra = [acc for acc, _, _ in lines]"),
    ("R02 O on start not folded", 'if when == period["start"]:', "if False:"),
    ("R03 O row contra", '"contra": ["3160"],', '"contra": [],'),
    ("R04 opening ignores ledgers", "opening = led_open.get(ledger, Fraction(0))", "opening = Fraction(0)"),
    ("R05 running balance sign", 'bal += x["receipt"] - x["payment"]', 'bal += x["payment"] - x["receipt"]'),
    ("R07 pair row from the other bank", 'if ctx.rows[r]["account"] == code)', 'if ctx.rows[r]["account"] != "x")'),
    # ledgers
    ("R08 customer needs role", 'if credit > 0 and role == "customer":', "if credit > 0 and role is not None:"),
    ("R09 unassigned receipts", 'if credit > 0 and cat == "customer_income" and cp is None:', "if False:"),
    ("R10 supplier fixed asset", ' or cat == "fixed_asset_purchase")', ")"),
    ("R11 supplier categories", "and (cat in SUPPLIER_CATEGORIES or", "and (True or"),
    ("R12 unassigned payments", 'if debit > 0 and cat == "purchases" and cp is None:', "if False:"),
    ("R13 ledger order", "for code in ctx.order if code in found]", "for code in sorted(found, reverse=True)]"),
    ("R14 ledger total", '"total": money_obj(sum((v for _, v in found[code]), Fraction(0)))}',
     '"total": money_obj(found[code][0][1])}'),
    ("R15 adjusted categories", "self.rows = {r[\"id\"]: r for r in posted}", "self.rows = {r[\"id\"]: r for r in data[\"rows\"]}"),
    # profit and loss
    ("R16 income sign", 'v = -tb.get(acc, Fraction(0)) if acc in INCOME else tb.get(acc, Fraction(0))',
     'v = tb.get(acc, Fraction(0))'),
    ("R17 other income is income", 'INCOME = ("4000", "4100")', 'INCOME = ("4000",)'),
    ("R18 profit", '"profit": money_obj(income - expenses)}, income - expenses',
     '"profit": money_obj(income)}, income - expenses'),
    # financial position
    ("R19 sub-ledger sum", 'if acc in ("2200", "2500", "2600"):', 'if acc in ("2200",):'),
    ("R20 liability sign", '("2300", "Suspense", -bal("2300"))', '("2300", "Suspense", bal("2300"))'),
    ("R21 3160 line", '        equity.append(("3160", "Opening balance, not yet attributed", -bal("3160")))\n', ""),
    ("R22 opening debt lines", 'for d in ctx.debts if ctx.cps[d["counterparty"]]["role"] == "lender"]\n'
     '    liabilities += [("2200"', 'for d in ctx.debts if False]\n    liabilities += [("2200"'),
    ("R23 position gate 2500", 'if ctx.position:\n        liabilities += [("2500"',
     'if True:\n        liabilities += [("2500"'),
    ("R60 opening creditors sign", '("2500", "Opening creditors", -bal("2500"))',
     '("2500", "Opening creditors", bal("2500"))'),
    ("R24 rounding off", "diff = rounding(total_equity, [v for _, _, v in equity])", "diff = None"),
    ("R25 rounding unrounded parts", "sum((round_kobo(p) for p in parts), Fraction(0))", "sum(parts, Fraction(0))"),
    ("R26 net assets", '"net_assets": money_obj(total_assets - total_liabilities)',
     '"net_assets": money_obj(total_assets)'),
    # cash flow
    ("R27 held direction", 'return "Held in" if cr > dr else "Held out"', 'return "Held in"'),
    ("R28 loans direction", 'return "Loans in" if cr > dr else "Principal"', 'return "Loans in"'),
    ("R29 opening debt is principal", "if acc in ctx.debt_ledgers:\n        return \"Principal\"",
     "if acc in ctx.debt_ledgers:\n        return \"Operating\""),
    ("R30 2600 lender vs supplier", 'return "Principal" if ctx.cps[acc[5:]]["role"] == "lender" else "Opening creditors"',
     'return "Principal"'),
    ("R31 2500 opening creditors", 'if acc.startswith("2500:"):\n        return "Opening creditors"',
     'if acc.startswith("2500:"):\n        return "Operating"'),
    ("R32 suspense direction", 'return "Unsettled in" if cr > dr else "Unsettled out"', 'return "Unsettled in"'),
    ("R33 interest apart", 'if acc == "6800":\n        return "Interest"', 'if acc == "6800":\n        return "Operating"'),
    ("R34 2400 left out", 'if acc == "2400":\n        return None', 'if acc == "2400":\n        return "Operating"'),
    ("R35 in or out sign", 'col[name] += (cr - dr) if name in CASH_IN else (dr - cr)', "col[name] += cr - dr"),
    ("R36 opening column", 'col["Opening"] += sum((dr - cr for acc, dr, cr in lines if acc in ctx.banks), Fraction(0))',
     "pass"),
    ("R37 nil months listed", "if not any(col.values()):\n            continue", "if False:\n            continue"),
    ("R38 cash carried", "flow, cash = cash_flow(ctx, p, cash)", "flow, _ = cash_flow(ctx, p, cash)"),
    ("R39 drawings column", "if acc in ctx.drawings:\n        return \"Drawings\"",
     "if acc in ctx.drawings:\n        return \"Held out\""),
    # hand-off and clarifications
    ("R40 hand-off rounding", "diff = rounding(profit, list(parts.values()))", "diff = None"),
    ("R41 S needs open suspense", 'if any(acc == "2300" for acc, _, _ in lines) and suspense_open[label]:',
     'if any(acc == "2300" for acc, _, _ in lines):'),
    ("R42 S credit wording", '"In suspense: no rule or register entry says what this credit is"',
     '"In suspense: no rule or register entry says what this is"'),
    ("R43 I only unsplit", "if interest is None:\n                reasons.append", "if True:\n                reasons.append"),
    ("R44 H excess", "if excess:\n                x = text(excess)", "if True:\n                x = text(excess)"),
    ("R45 E supplier", 'supplier_row = role == "supplier" and cat in SUPPLIER_CATEGORIES', "supplier_row = False"),
    ("R46 E lender estimate item", 'and ctx.loans[rid][0]["debt"] is estimates[cp])', ")"),
    ("R47 E wording", 'kind = "Repayment" if lender_row else "Payment"', 'kind = "Repayment"'),
    ("R48 adjusted rows resolved", "        if rid in ctx.adjusted:\n            adj", "        if False:\n            adj"),
    ("R49 old category in flag", "{ctx.original[rid]['category']} to", "{r['category']} to"),
    ("R50 reasons joined", '"why": "; ".join(w for _, w, _ in reasons)', '"why": reasons[0][1]'),
    ("R51 posting order", 'key=lambda r: (r["trans_date"], r["id"])):\n        rid, cp, cat',
     'key=lambda r: r["id"]):\n        rid, cp, cat'),
    ("R52 count line", 'f"Resolved by adjustment: {len(resolved)}."', 'f"Resolved by adjustment: {len(listed)}."'),
    ("R53 commencement in question", "on {ctx.commencement}, as", "on the commencement date, as"),
    # contract
    ("R54 markdown first line", 'md = [rep["status_line"], "",', 'md = ["",'),
    ("R55 json sorted keys", 'json.dumps(rep, ensure_ascii=False, indent=1)', 'json.dumps(rep, ensure_ascii=False, indent=1, sort_keys=True)'),
    ("R56 stdout count line", '    print(rep["clarifications"]["count_line"])\n', ""),
    ("R57 stop passes through", "        sys.stdout.write(books.render_stop(err))\n        return 3",
     "        sys.stdout.write(books.render_stop(err))\n        return 1"),
    ("R58 dash for nil", 'return "-" if X(obj) == 0 else obj["text"]', 'return obj["text"]'),
    ("R59 hand-off partners", "parts = {code: profit * shares[code] for code in ctx.partners if code in shares}",
     "parts = {code: profit / 2 for code in ctx.partners if code in shares}"),
    # B3b, b3-expected-addendum-2.md B3: the UTF-8 setting removed (the B3 line)
    ("R61 stdout not UTF-8", 'sys.stdout.reconfigure(encoding="utf-8", newline="\\n")',
     'sys.stdout.reconfigure(newline="\\n")'),
]

EQUIVALENT = [
    # The closing entries C1 to C3 post only to income and expense accounts, 3900 and the partner accounts,
    # never to a bank ledger, so the explicit skip of "C" entries in the cash book never changes its output.
    ("Q1 closing entries skipped twice", 'if not mine or e["entry"][0] == "C":', "if not mine:"),
]


def caught_by_tests(source, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "books_report.py").write_text(source.replace(old, new), encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        return any(subprocess.run([sys.executable, "-B", str(t)], capture_output=True, env=env).returncode
                   for t in TESTS)


def main():
    source = SOURCE.read_text(encoding="utf-8")
    print(f"books_report.py under mutation: {SOURCE}")
    base = caught_by_tests(source, "", "")
    print(f"unmutated: {'FAILS (harness fault)' if base else 'passes'}")
    caught, survivors, bad, equivalent, not_equivalent = [], [], [], [], []
    names = [m[0] for m in MUTANTS + EQUIVALENT]
    if len(set(names)) != len(names):
        bad.append("duplicate mutant names")
    for name, old, _ in MUTANTS + EQUIVALENT:
        if source.count(old) != 1:
            bad.append(name)
            print(f"{name}: old text found {source.count(old)} times (harness fault)")
    every = [("mutant", m) for m in MUTANTS] + [("equivalent", m) for m in EQUIVALENT]
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, len(every))
    print(f"running {first} to {last} of {len(every)}")
    for kind, (name, old, new) in every[first - 1:last]:
        if source.count(old) != 1:
            continue
        hit = caught_by_tests(source, old, new)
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
