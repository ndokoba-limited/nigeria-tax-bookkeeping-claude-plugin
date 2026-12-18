"""Mutation check for books.py and books_profile.py (Step 5.5, job B2b, phase 2).

Each mutant is one exact text change to one file (the old text must occur
exactly once). Both files are copied to a temporary folder, the one named is
changed, and the tests below are run with BOOKS_DIR set to that folder:

    test_books_b2b.py   K92 runs A, B, C, C2, V1 to V26, the r1 rules, K95 stdout
    run_old_suites.py   the plugin's five B1 and B2 books suites (49 tests; two
                        superseded tests left out, named in that file)

A mutant is caught when any test file fails. The files under test are never
changed. M01 to M55 are the B2 mutants (mutate_books.py, plugin), adapted
where B2b moved the code (M19, M32); M33 (the opening-balance input error)
is gone with the rule. N are the new books.py rules, L the new loader rules.

EQUIVALENT lists the mutants accepted as equivalent: E1 to E6 as accepted by
Anthony on 2026-11-05, E7 to E9 proposed here, with reasons. They are run
too; each must survive.

    python -B -u mutate_books_b2b.py [FIRST LAST]

FIRST and LAST (1-based, inclusive) pick a slice of MUTANTS + EQUIVALENT, so
the run can be split into foreground parts of under 10 minutes each; the
unmutated check and the harness-fault check run in every part.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
PLUGIN = ROOT / "ng-finance"
FILES = {"books": PLUGIN / "scripts" / "books.py", "profile": PLUGIN / "scripts" / "books_profile.py"}
TESTS = [HERE / "test_books_b2b.py", HERE / "run_old_suites.py"]

B = "books"
P = "profile"
MUTANTS = [
    (B, "M01 B10 negative", 'if x < 0:\n                stop("B10"', 'if x < -1:\n                stop("B10"'),
    (B, "M02 B10 kobo", "(x * 100).denominator != 1", "(x * 10).denominator != 1"),
    (B, "M03 B10 neither", '(ex(row["debit"]) > 0) == (ex(row["credit"]) > 0)',
     '(ex(row["debit"]) > 0) and (ex(row["credit"]) > 0)'),
    (B, "M04 B10 duplicate", "        seen.add(rid)\n\n\ndef check_accounts", "        pass\n\n\ndef check_accounts"),
    (B, "M05 B2 off", 'if row["account"] not in codes:', "if False:"),
    (B, "M06 B6 longer", "end >= anniversary(start)", "end > anniversary(start)"),
    (B, "M07 B6 gap", "if start > expected:", "if start > expected + dt.timedelta(days=1):"),
    (B, "M08 B6 row outside", "any(s <= d <= e for s, e in periods)", "any(s <= d for s, e in periods)"),
    (B, "M09 B6 commencement", "if n == 1 and start != commencement:", "if n == 0 and start != commencement:"),
    (B, "M10 B8 sum", 'sum(e["share"] for e in active) != 1', 'sum(e["share"] for e in active) > 1'),
    (B, "M11 B8 change", "if d not in starts:", "if False:"),
    (B, "M12 B8 rank", '(b["from"], 0, "one partner', '(b["from"], 4, "one partner'),
    (B, "M13 B4 role", "if has != role:", "if False:"),
    (B, "M14 B4 asset cost", 'ex(asset["cost"]) != ex(row["debit"])', 'ex(asset["cost"]) > ex(row["debit"])'),
    (B, "M15 B4 E6", "if dp not in partner_codes:", "if dp is None:"),
    (B, "M16 B4 none kind", 'if kind == "none" and cp is not None:', "if False:"),
    (B, "M17 B4 adjustment twice", "if rid in adjusted:", "if False:"),
    (B, "M18 B7 interest", "interest is not None and interest > amount", "interest is not None and interest > amount + 1"),
    (B, "M19 B7 owed", 'if principal > owed[loan["key"]]:', 'if principal > owed[loan["key"]] + 100000:'),
    (B, "M20 B7 principal", 'if amount != ex(loan["principal"]):', "if False:"),
    (B, "M21 B5 date-time", 'a["trans_date"] != b["trans_date"]', 'a["trans_date"][:10] != b["trans_date"][:10]'),
    (B, "M22 B5 side", '(ex(a["debit"]) > 0) == (ex(b["debit"]) > 0)', "False"),
    (B, "M23 B3 statement tie", "max(mine, key=lambda t: (t[0], t[1]))", "min(mine, key=lambda t: (t[0], t[1]))"),
    (B, "M24 B3 month end", "when <= month_end), Fraction(0))", "when < month_end), Fraction(0))"),
    (B, "M25 B11 off", "if dr_total != cr_total:", "if False:"),
    (B, "M26 order B7 before B4", "    check_mapping(posted_rows, profile, set(partner_order))  # B4\n"
     "    loans = check_loans(posted_rows, profile)                # B7\n",
     "    loans = check_loans(posted_rows, profile)                # B7\n"
     "    check_mapping(posted_rows, profile, set(partner_order))  # B4\n"),
    (B, "M27 held out clears all", "clear = min(max(held, Fraction(0)), amount)", "clear = amount"),
    (B, "M28 F1 off", "        if interest is None:\n            flags.append", "        if False:\n            flags.append"),
    (B, "M29 C2 rounded", "result * shares[c]", "round(result * shares[c], 2)"),
    (B, "M30 C3 drawings", "        if v > 0:\n            dr_lines.append((current[c]",
     "        if v > 1000000:\n            dr_lines.append((current[c]"),
    (B, "M31 posting tie by id", "items.sort(key=lambda t: (t[0], t[1]))", "items.sort(key=lambda t: t[0])"),
    (B, "M32 TB 2200 sub-ledgers", 'acc in ("2200", "2500", "2600")', 'acc in ("2500", "2600")'),
    (B, "M34 F4 old category", "{original[r['id']]['category']} to", "{r['category']} to"),
    (B, "M35 F3 sign", "text(-led.get('2300'))", "text(led.get('2300'))"),
    (B, "M36 reason B4", '"B4": ("a row cannot be mapped:', '"B4": ("a row cannot be posted:'),
    (B, "M37 interest line", '([("6800", interest)] if interest else [])', "[]"),
    (B, "M38 loss side", "    if result > 0:\n        cr_lines.append", "    if result >= 0:\n        cr_lines.append"),
    (B, "M39 B11 wiring removed", "    for label, dr_total, cr_total, assets, claims in balance_checks:          # B11\n"
     "        check_trial_balance(label, dr_total, cr_total)\n        check_financial_position(label, assets, claims)\n",
     "    pass\n"),
    (B, "M40 B11 position call removed", "        check_financial_position(label, assets, claims)\n", ""),
    (B, "M41 supported 1500", ' or a["ledger"] == "1500"', ""),
    (B, "M42 supported loan ledger", r're.fullmatch(r"21\d{2}", loan["ledger"])', r're.fullmatch(r"2\d{3}", loan["ledger"])'),
    (B, "M43 supported shared ledger", 'if len(ledgers) != len(profile["accounts"]) + len(profile["loans"]):', "if False:"),
    (B, "M44 supported 9 partners", "}) > 9:", "}) > 10:"),
    (B, "M45 B7 receipt date", 'day(loan["received_on"]) == row_day(row)', "True"),
    (B, "M46 B7 receipt matches none", 'if not cands:\n                    stop("B7"', 'if False:\n                    stop("B7"'),
    (B, "M47 B7 received twice", 'if loan["id"] in received_in:', "if False:"),
    (B, "M48 B7 listed on two loans", "elif listed:\n            stop", "elif False:\n            stop"),
    (B, "M49 B4 asset entry no row", 'if rid not in by_id:\n            stop("B4", "an asset',
     'if False:\n            stop("B4", "an asset'),
    (B, "M50 B4 asset entry category", 'if by_id[rid]["category"] != "fixed_asset_purchase":', "if False:"),
    (B, "M51 B4 asset entry twice", '        if rid in seen:\n            stop("B4", "a row has more',
     '        if False:\n            stop("B4", "a row has more'),
    (B, "M52 B7 repayment entry no row", 'if rid not in by_id:\n                stop("B7"', 'if False:\n                stop("B7"'),
    (B, "M53 B7 repayment entry lender", ' or r["counterparty"] != loan["lender"]', ""),
    (B, "M54 B7 repayment entry category", 'r["category"] != "loan_repayment" or ', ""),
    (B, "M55 reason B7", "is received a second time", "is received twice"),
    # B2b: opening entry
    (B, "N01 opening bank side", 'dr.append((a["ledger"], v, 0))', 'dr.append((a["ledger"], 0, v))'),
    (B, "N02 3160 sign", "gap = sum(v for _, v, _ in dr) - sum(v for _, _, v in cr)",
     "gap = sum(v for _, _, v in cr) - sum(v for _, v, _ in dr)"),
    (B, "N03 3160 credit branch", 'if gap > 0:\n        cr.append(("3160", 0, gap))', 'if gap < 0:\n        cr.append(("3160", 0, gap))'),
    (B, "N04 estimate posted", 'if d["opening_basis"] != "confirmed":\n'
     '            continue                                         # an estimate is not posted (ruling d)\n'
     '        code = d["counterparty"]\n'
     '        account = d["ledger"] if cps[code]["role"] == "lender" else f"2500:{code}"\n'
     '        cr.append((account, 0, ex(d["amount"])))',
     'if d["opening_basis"] != "confirmed":\n'
     '            pass\n'
     '        code = d["counterparty"]\n'
     '        account = d["ledger"] if cps[code]["role"] == "lender" else f"2500:{code}"\n'
     '        cr.append((account, 0, ex(d["amount"] if d["amount"] is not None else d["owner_estimate"])))'),
    (B, "N05 credit line order", "cr.sort(key=lambda line: line[0])", "pass"),
    (B, "N06 later-opened account", 'if day(a["opened"]) == start:', "if True:"),
    (B, "N07 O entry numbers", 'entry = f"O{yy}-{len(o_journal) + 1}"', 'entry = f"O{yy}-1"'),
    (B, "N08 O entries after J", '"journal": o_journal + journal', '"journal": journal + o_journal'),
    (B, "N09 gate on debts", "return bool(debts(profile)) or any(", "return True or any("),
    (B, "N10 gate on balances", ' or any(ex(a["opening_balance"]) != 0 for a in profile["accounts"])', ""),
    # B2b: lender pool and estimates
    (B, "N11 estimate to its ledger", '"ledger": d["ledger"] if confirmed else f"2600:{code}"', '"ledger": d["ledger"]'),
    (B, "N12 estimate balance checked", '"debt": d, "owed": ex(d["amount"]) if confirmed else None',
     '"debt": d, "owed": ex(d["amount"]) if confirmed else ex(d["owner_estimate"])'),
    (B, "N13 confirmed balance unchecked", 'if owed[loan["key"]] is not None:', 'if owed[loan["key"]] is None:'),
    (B, "N14 pool: loans only", 'cands = [item for item in pool if item["lender"] == lender]',
     'cands = [item for item in loans if item["lender"] == lender]'),
    (B, "N15 pool: suppliers in", 'if roles[code] != "lender":\n            continue', 'if roles[code] == "x":\n            continue'),
    (B, "N16 receipt from the pool", 'cands = [loan for loan in loans if loan["lender"] == lender]',
     'cands = [loan for loan in pool if loan["lender"] == lender]'),
    (B, "N17 V21 wording", "no loan or opening debt for lender '{lender}' in books_profile\"",
     "no loan for lender '{lender}' in books_profile\""),
    (B, "N18 entries pass: loans only", "for loan in pool:                                        # then repayment entries",
     "for loan in loans:                                       # then repayment entries"),
    # B2b: suppliers
    (B, "N19 supplier cap not cumulative", 'room, what = ex(debt["owner_estimate"]) - led.get(account), "opening estimate"',
     'room, what = ex(debt["owner_estimate"]), "opening estimate"'),
    (B, "N20 confirmed room sign", 'f"2500:{code}", -led.get(f"2500:{code}"), "opening balance owed"',
     'f"2500:{code}", led.get(f"2500:{code}"), "opening balance owed"'),
    (B, "N21 F7 without a clear", "if clear and excess:", "if excess:"),
    (B, "N22 F7 estimate wording", '"opening estimate"', '"opening balance owed"'),
    (B, "N23 F7 wording", "Supplier payment above the {what}", "Supplier payment above {what}"),
    (B, "N24 excess account", 'f"posted to {target}"', 'f"posted to 5000"'),
    (B, "N25 supplier categories", 'SUPPLIER_CATEGORIES = {"purchases", "rent", "transport",',
     'SUPPLIER_CATEGORIES = {"purchases", "rent",'),
    (B, "N26 supplier rule off", "elif cat in SUPPLIER_CATEGORIES and cp in sup:", "elif False:"),
    # B2b: flags
    (B, "N27 F6 deficit wording", "deficit of {text(attributed)}", "deficit {text(attributed)}"),
    (B, "N28 F6 surplus wording", '"(the cash exceeds the debts), for the accountant"',
     '"(the cash exceeds the debts) for the accountant"'),
    (B, "N29 F6 sign", "if attributed > 0:", "if attributed < 0:"),
    (B, "N30 F6 when nil", "elif attributed < 0:", "else:"),
    (B, "N31 F8 wording", "Opening amount is an estimate, to be confirmed with the creditor: {d['id']}",
     "Opening amount is an estimate, to confirm with the creditor: {d['id']}"),
    (B, "N32 F8 no rows", "else 'no rows'", "else 'rows none'"),
    (B, "N33 F8 for confirmed", 'if d["opening_basis"] == "estimate":\n                held',
     'if d["opening_basis"] == "confirmed":\n                held'),
    (B, "N34 F8 rows from 2500", 'if acc.startswith("2600:") and dr:', 'if acc.startswith("2500:") and dr:'),
    (B, "N35 row flags not grouped", 'flags = f4 + sorted(flags, key=lambda f: ROW_FLAGS.index(f["code"]))', "flags = f4 + flags"),
    (B, "N36 row flag code order", 'ROW_FLAGS = ("F1", "F2", "F7")', 'ROW_FLAGS = ("F7", "F1", "F2")'),
    (B, "N37 F8 before F6",
     '        attributed = led.get("3160")\n',
     '        for d in debts(profile):\n'
     '            if d["opening_basis"] == "estimate":\n'
     '                held = f"2600:{d[\'counterparty\']}"\n'
     '                flags.append({"code": "F8", "text": "x"})\n'
     '        attributed = led.get("3160")\n'),
    # B2b: trial balance, tie-out, creditors
    (B, "N38 TB 2500 and 2600 lines", '(["2500", "2600"] if position else [])', "[]"),
    (B, "N39 TB 3160 line", '(["3160"] if position else [])', "[]"),
    (B, "N40 TB opening-debt ledgers", 'accounts += [d["ledger"] for d in debts(profile) if "ledger" in d]',
     "accounts += []"),
    (B, "N41 TB 2600 sub-ledgers", 'acc in ("2200", "2500", "2600")', 'acc in ("2200", "2500")'),
    (B, "N42 tie-out with opening balance", "ledger = sum(                                    # postings only",
     'ledger = ex(a["opening_balance"]) + sum(        # postings only'),
    (B, "N43 creditor opening before O", "creditors = creditors_obj(profile, cps, loans, after_opening, led, period_rows)",
     "creditors = creditors_obj(profile, cps, loans, opening, led, period_rows)"),
    (B, "N44 creditor lender principal", "part = amount - (i or 0)", "part = amount"),
    (B, "N45 creditor supplier part", "part = sum((dr for acc, dr, _ in lines if acc == account), Fraction(0))",
     "part = sum((dr for acc, dr, _ in lines if acc != account), Fraction(0))"),
    (B, "N46 creditor still owed", '"still_owed": money_obj(-led.get(account)) if confirmed',
     '"still_owed": money_obj(-after_opening.get(account, Fraction(0))) if confirmed'),
    (B, "N47 creditor estimate still owed", "money_obj(estimate - led.get(account))", "money_obj(estimate)"),
    (B, "N48 creditor interest", "interest += i or 0", "interest += 0"),
    (B, "N49 creditor unsplit rows", "                if i is None:\n                    unsplit.append(rid)",
     "                if False:\n                    unsplit.append(rid)"),
    # B2b: B4 cross-checks, exit 1, Reasons
    (B, "N50 B4 V11", 'if code not in cps:\n            stop("B4", f"opening debt', 'if False:\n            stop("B4", f"opening debt'),
    (B, "N51 B4 V12", 'if role not in ("lender", "supplier"):', "if False:"),
    (B, "N52 B4 V15", 'if code in seen:\n            stop("B4", f"counterparty', 'if False:\n            stop("B4", f"counterparty'),
    (B, "N53 B4 V13", 'if role == "lender" and ("ledger" not in d or "repayments" not in d):',
     'if role == "lender" and "ledger" not in d and "repayments" not in d:'),
    (B, "N54 B4 V14", 'if role == "supplier" and ("ledger" in d or "repayments" in d):', "if False:"),
    (B, "N55 B4 checks not called", "    check_opening_debts(profile)                             # then opening debts (B2b)\n", ""),
    (B, "N56 V23 2100s rule", r'if re.fullmatch(r"21\d{2}", d["ledger"]) is None:', "if False:"),
    (B, "N57 V22 shared ledger", "if len(ledgers | set(debt_ledgers)) != len(ledgers) + len(debt_ledgers):", "if False:"),
    (B, "N58 reason B4", "or breaks the ledger rule for its", "or breaks the rule for its"),
    (B, "N59 reason B7", "a loan row has no loan or opening debt for its lender", "a loan row has no loan for its lender"),
    # B2b: the loader (books_profile.py)
    (P, "L01 opening_debts required", 'OPTIONAL_LISTS = {"partners", "opening_debts"}', 'OPTIONAL_LISTS = {"partners"}'),
    (P, "L02 V6 basis", 'if item["opening_basis"] not in BASES:', "if False:"),
    (P, "L03 V7 confirmed null", 'if item["amount"] is None:\n                stop("B1", "a confirmed',
     'if False:\n                stop("B1", "a confirmed'),
    (P, "L04 V8 estimate amount", 'if item["amount"] is not None:\n                stop("B1", "an estimate',
     'if False:\n                stop("B1", "an estimate'),
    (P, "L05 V9 owner_estimate", 'if "owner_estimate" not in item:\n                stop', 'if False:\n                stop'),
    (P, "L06 V2 amount", 'found.append((debt["amount"], f"{ref}.opening_debts[{n}].amount"))', "pass"),
    (P, "L07 V4 owner_estimate", 'found.append((debt["owner_estimate"], f"{ref}.opening_debts[{n}].owner_estimate"))',
     "pass"),
    (P, "L08 interest amount", 'found.append((rep["interest"], f"{ref}.opening_debts[{n}].repayments[{k}].interest"))',
     "pass"),
    (P, "L09 optional keys", '"opening_debts": {"owner_estimate", "ledger", "repayments"}}',
     '"opening_debts": {"owner_estimate", "ledger"}}'),
    (P, "L10 owner_estimate number", 'if "owner_estimate" in item:\n            _number', 'if False:\n            _number'),
]

EQUIVALENT = [
    (B, "E1 abs in TB credit total", "cr_total = -sum(v for _, v in tb if v < 0)", "cr_total = sum(abs(v) for _, v in tb if v < 0)"),
    (B, "E2 + 0 in C3", "cr_lines.append((drawings[c], 0, v))", "cr_lines.append((drawings[c], 0, v + 0))"),
    (B, "E3 pair date from g[1]", 'items.append((g[0]["trans_date"]', 'items.append((g[1]["trans_date"]'),
    (B, "E4 shares at period end", "in_force(entries, start)}", "in_force(entries, end)}"),
    (B, "E5 held balance not clamped", "clear = min(max(held, Fraction(0)), amount)", "clear = min(held, amount)"),
    (B, "E6 29 February anniversary", "return dt.date(start.year + 1, 3, 1)", "return dt.date(start.year + 1, 2, 28)"),
    # proposed here (reasons in the B2b report and progress.md)
    (B, "E7 later O entry dated the commencement", 'later.append((day(a["opened"]), [', "later.append((start, ["),
    (B, "E8 supplier room not clamped", "clear = min(max(room, Fraction(0)), amount)", "clear = min(room, amount)"),
    (B, "E9 pair rows in period_rows", "if len(group) == 1:\n                period_rows.append",
     "if True:\n                period_rows.append"),
]


def caught_by_tests(sources, which, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        for key, path in FILES.items():
            text = sources[key].replace(old, new) if key == which else sources[key]
            (Path(tmp) / path.name).write_text(text, encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        return any(subprocess.run([sys.executable, "-B", str(t)], capture_output=True, env=env).returncode
                   for t in TESTS)


def main():
    sources = {key: path.read_text(encoding="utf-8") for key, path in FILES.items()}
    print(f"under mutation: {FILES['books']} and {FILES['profile']}")
    base = caught_by_tests(sources, None, "", "")
    print(f"unmutated: {'FAILS (harness fault)' if base else 'passes'}")
    caught, survivors, bad, equivalent, not_equivalent = [], [], [], [], []
    names = [m[1] for m in MUTANTS + EQUIVALENT]
    if len(set(names)) != len(names):
        bad.append("duplicate mutant names")
    every = [("mutant", m) for m in MUTANTS] + [("equivalent", m) for m in EQUIVALENT]
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, len(every))
    for which, name, old, _ in MUTANTS + EQUIVALENT:
        if sources[which].count(old) != 1:
            bad.append(name)
            print(f"{name}: old text found {sources[which].count(old)} times (harness fault)")
    print(f"running {first} to {last} of {len(every)}")
    for kind, (which, name, old, new) in every[first - 1:last]:
        if True:
            n = sources[which].count(old)
            if n != 1:
                continue
            hit = caught_by_tests(sources, which, old, new)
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
