"""Mutation check for statement_of_accounts.py (Step 5.5, job B5).

Each mutant is one exact text change to statement_of_accounts.py (the old text
must occur exactly once), written to a temporary folder and run against
test_statement_of_accounts.py with BOOKS_DIR set to that folder. A mutant is
caught when the test file fails. The tests run with unittest's -f (stop at the
first failure), so a caught mutant ends early; a survivor runs every test.
statement_of_accounts.py is never changed.

statement_of_accounts.py is read from this folder (review draft) or, when this
file sits in evals/books/, from the plugin's scripts/ folder. EQUIVALENT lists
the mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_statement_of_accounts.py [FIRST LAST]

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
SOURCE = (HERE / "statement_of_accounts.py" if (HERE / "statement_of_accounts.py").is_file()
          else ROOT / "ng-finance" / "scripts" / "statement_of_accounts.py")
TESTS = [HERE / "test_statement_of_accounts.py"]

MUTANTS = [
    # cover, title, policies
    ("S01 cover status", 'COVER_STATUS = "draft statement of accounts for review, not audited, not attested"',
     'COVER_STATUS = "draft statement of accounts for review"'),
    ("S02 title ignores the name", 'entity = st["client_name"] or st["client_code"]', 'entity = st["client_code"]'),
    ("S03 a policy dropped", '"policies": list(POLICIES),', '"policies": list(POLICIES[:-1]),'),
    # part 3
    ("S04 SFP rounding row", 'if fp["rounding_difference"] is not None:', "if False:"),
    ("S05 loan at start sign", '"at_start": money_obj(-opening)', '"at_start": money_obj(opening)'),
    ("S06 loans after the period end", 'if books.day(loan["received_on"]) > end:', "if False:"),
    ("S07 interest account", 'if l["account"] == "6800" and l["dr"]', 'if l["account"] == "6900" and l["dr"]'),
    ("S08 principal repaid side", '"principal_repaid": money_obj(sum((dr for _, dr, _ in hits)',
     '"principal_repaid": money_obj(sum((cr for _, _, cr in hits)'),
    ("S09 loan at end sign", '"interest_paid": money_obj(interest), "at_end": money_obj(-closing)',
     '"interest_paid": money_obj(interest), "at_end": money_obj(-opening)'),
    ("S10 no-loan line", '    elif not st.get("opening_debts"):\n        md += ["", "No loans."]\n', ""),
    # part 4
    ("S11 non-trading heading", 'if income == 0', "if False"),
    ("S12 P&L name", '"6100": "Bank charges"', '"6100": "Bank fees"'),
    ("S13 shares not in force shown", 'for a in sh["allocation"] if a["share"] is not None])',
     'for a in sh["allocation"]])'),
    ("S14 shares rounding line", 'if sh["rounding_difference"] is not None:', "if False:"),
    # part 5
    ("S15 flags none text", 'md += ["Flags for the period: none."]', 'md += ["Flags for the period:"]'),
    ("S16 flags order", 'for f in n["flags"]]\n', 'for f in reversed(n["flags"])]\n'),
    ("S17 loan rows dropped", '"rows": row_ids(hits)})', '"rows": []})'),
    ("S18 F1 lines in 5.2", '        md += [f"- F1: {f[\'text\']}" for f in n["flags"] if f["code"] == "F1"]\n', ""),
    ("S19 held in and paid out swapped", '"held_in": money_obj(sum((cr for _, _, cr in hits), Fraction(0))),',
     '"held_in": money_obj(sum((dr for _, dr, _ in hits), Fraction(0))),'),
    ("S20 family support partner", 'l["account"] == drawings[c["drawings_partner"]]', 'l["account"] == "3310"'),
    ("S21 family listing ignores balances", "if not ids and closing == 0 and opening == 0:", "if not ids:"),
    ("S22 support from family_support only", 'cat not in ("funds_held_out", "family_support")',
     'cat not in ("family_support",)'),
    ("S23 held at end sign", '"family_support": money_obj(support), "held_at_end": money_obj(-closing)',
     '"family_support": money_obj(support), "held_at_end": money_obj(closing)'),
    ("S24 gifts held line", 'return gifts, (money_obj(-closing) if closing != 0 else None)', "return gifts, None"),
    ("S25 gift table", "    if n[\"gifts\"]:\n        md += [\"\"] + table(", "    if False:\n        md += [\"\"] + table("),
    ("S26 no gifts line", 'if not n["gifts"] and n["gifts_held"] is None:', "if False:"),
    ("S27 gift giver", "giver = cp.get(e[\"rows\"][0])", "giver = e[\"rows\"][0]"),
    ("S28 not in force share cell", '"not in force" if a["share"] is None else a["share"]["text"]',
     'a["share"]["text"] if a["share"] else "0.00"'),
    ("S29 family cell rows", "return f\"{a['family_support']['text']} ({', '.join(a['family_support_rows'])})\"",
     "return a['family_support']['text']"),
    ("S30 current-account rounding cell", '"none" if a["rounding_difference"] is None else a["rounding_difference"]["text"]]',
     '"none"]'),
    # part 6
    ("S31 out-lines positive", '"amount": money_obj(sign * X(total[col]))', '"amount": money_obj(X(total[col]))'),
    ("S32 cash at start", 'money_obj(X(total["Closing cash"]) - X(total["Net"]))', 'money_obj(X(total["Net"]))'),
    ("S33 cash line order", '("Gifts", "Gifts received", 1), ("Loans in", "Loans received", 1),',
     '("Loans in", "Loans received", 1), ("Gifts", "Gifts received", 1),'),
    # part 7
    ("S34 first and last row swapped", '"first_row": days[0].isoformat() if days else None,',
     '"first_row": days[-1].isoformat() if days else None,'),
    ("S35 accounts opened after the end", 'if books.day(a["opened"]) > end:\n            continue\n        mine',
     "if False:\n            continue\n        mine"),
    ("S36 statement balance after the end", "bal = ex(before[-1][\"balance\"]) if before",
     "bal = ex(mine[-1][\"balance\"]) if mine"),
    ("S37 no row uses nil", 'else ex(a["opening_balance"])', "else Fraction(0)"),
    ("S38 partners not in force listed", "if e in books.in_force(books.partner_entries(profile), start):", "if True:"),
    ("S39 open end", "to {p['to'] or 'open'}", "to {p['to']}"),
    ("S40 opening debts left out", '        out.append((f"Opening debt {d[\'id\']}", f"{d[\'counterparty\']}, {what}", d))\n', ""),
    ("S41 assets after the end", 'if books.day(a["bought_on"]) <= end:', "if True:"),
    ("S42 adjustments outside the period", 'if start <= days[adj["row_id"]] <= end:', "if True:"),
    ("S43 attestation names", '[f"Partner {s[\'signer\']}", s["name"], "not signed", "not dated"]',
     '[f"Partner {s[\'signer\']}", "", "not signed", "not dated"]'),
    ("S44 signed true", '"signed": False, "note": NOTE},', '"signed": True, "note": NOTE},'),
    ("S45 rows in evidence count", '"rows": len(inside),', '"rows": len(mine),'),
    # stops
    ("S46 A1 skips 2400", '(("2300", "suspense"), ("2400", "reversals clearing"))', '(("2300", "suspense"),)'),
    ("S47 A1 brought forward suffix", "if ids and opening != 0:", "if False:"),
    ("S48 A1 brought forward only", 'else f"{acc} brought forward"', 'else f"{acc} rows "'),
    ("S49 A1 detail joined", "f\"{' and '.join(which)} not nil at the period end\"",
     "f\"{which[0]} not nil at the period end\""),
    ("S50 A1 not checked", "    check_a1(period)\n    signers", "    signers"),
    ("S51 A4 blank name accepted", ' or not names[code]["name"].strip()]', "]"),
    ("S52 A4 detail", '"no attestation file given" if given is None else "no attestation name supplied"',
     '"no attestation name supplied"'),
    ("S53 A4 before A1", "    check_a1(period)\n    signers = check_a4(required, signers_given)\n",
     "    signers = check_a4(required, signers_given)\n    check_a1(period)\n"),
    ("S54 signer in force not checked", "    check_signers_known(required, signers_given)", "    pass"),
    ("S55 A stop exit code", "        sys.stdout.write(render_stop(err))\n        return 3",
     "        sys.stdout.write(render_stop(err))\n        return 1"),
    ("S56 A reason text", '"A1": "statement of accounts requested while suspense or reversals clearing is not nil"',
     '"A1": "suspense not nil"'),
    # inputs
    ("S57 duplicate signer", 'if item["signer"] in seen:', "if False:"),
    ("S58 signer date", 'if not isinstance(item["date"], str) or not DATE.fullmatch(item["date"]):',
     'if not isinstance(item["date"], str):'),
    ("S59 signer supplied_by", 'if not isinstance(item["supplied_by"], str) or not item["supplied_by"].strip():',
     'if not isinstance(item["supplied_by"], str):'),
    ("S60 extra key allowed", "if not isinstance(item, dict) or set(item) != SIGNER_KEYS:",
     "if not isinstance(item, dict) or not set(item) >= SIGNER_KEYS:"),
    ("S61 attestation read error", "    except (OSError, ValueError) as err:\n        raise attestation_error",
     "    except ValueError as err:\n        raise attestation_error"),
    ("S62 period message", 'f"input error: period {label} is not a books period ({\', \'.join(labels)})"',
     'f"input error: period {label} is not a books period"'),
    ("S63 signers list check", "if not isinstance(data[\"signers\"], list):", "if False:"),
    # command line and files
    ("S64 stdout not UTF-8", 'sys.stdout.reconfigure(encoding="utf-8", newline="\\n")',
     'sys.stdout.reconfigure(newline="\\n")'),
    ("S65 JSON ensure_ascii", "json.dumps(st, ensure_ascii=False, indent=1)", "json.dumps(st, indent=1)"),
    ("S66 mkdir without parents", "out.mkdir(parents=True, exist_ok=True)", "out.mkdir(exist_ok=True)"),
    ("S67 help exits 1", "return 1 if err.code else 0", "return 1"),
    ("S68 summary line", 'Draft for review, unsigned."', 'Draft."'),
    ("S69 basis sentence join", 'return codes[0] if len(codes) == 1 else f"{\', \'.join(codes[:-1])} and {codes[-1]}"',
     "return ', '.join(codes)"),
    ("S70 rounding row label", 'ROUNDING = "Rounding difference (display only, not posted)"',
     'ROUNDING = "Rounding difference"'),
    # Anthony's review mutants that survived the 46 tests (addendum 2, E5 to E9)
    ("M05 loan interest from every 6800 line", "        interest = interest_paid(hits)\n",
     '        interest = sum((X(l["dr"]) for e in entries(period) for l in e["lines"] if l["account"] == "6800"'
     ' and l["dr"]), Fraction(0))\n'),
    ("M05b debt interest from every 6800 line", '"interest_paid": money_obj(interest_paid(moved))',
     '"interest_paid": money_obj(interest_paid([(e, 0, 0) for e in entries(period)]))'),
    ("M07 adjustments in every later period", 'if start <= days[adj["row_id"]] <= end:',
     'if days[adj["row_id"]] <= end:'),
    ("M08 heading on 4000 only", 'if x["account"] in INCOME), Fraction(0))', 'if x["account"] == "4000"), Fraction(0))'),
    ("M10 supplied_by of spaces", 'or not item["supplied_by"].strip():', 'or not item["supplied_by"]:'),
    ("M14 gift givers by code", "for g in givers.values()]", 'for g in sorted(givers.values(), key=lambda g: g["giver"])]'),
    ("M14b gift givers reversed", "for g in givers.values()]", "for g in reversed(list(givers.values()))]"),
    ("M14c gift givers by code, reversed", "for g in givers.values()]",
     'for g in sorted(givers.values(), key=lambda g: g["giver"], reverse=True)]'),   # addendum 3, F1
    # opening debts (addendum 2, E1)
    ("N01 supplier debt account", 'else f"2500:{code}"', 'else f"2600:{code}"'),
    ("N02 estimate account", 'if debt["opening_basis"] != "confirmed":', "if False:"),
    ("N03 opening entry counted as a row", 'moved = [h for h in hits if not h[0]["entry"].startswith("O")]',
     "moved = hits"),
    ("N04 opening entry not brought in", '"at_start": money_obj(brought - opening)', '"at_start": money_obj(-opening)'),
    ("N05 debt at end sign", '"interest_paid": money_obj(interest_paid(moved)), "at_end": money_obj(-closing)',
     '"interest_paid": money_obj(interest_paid(moved)), "at_end": money_obj(closing)'),
    ("N06 debt repaid side", '"repaid": money_obj(sum((dr for _, dr, _ in moved)', '"repaid": money_obj(sum((cr for _, _, cr in moved)'),
    ("N07 owner estimate dropped", 'money_obj(ex(d["owner_estimate"])) if "owner_estimate" in d else None', "None"),
    ("N08 basis text", '"confirmed" if x["basis"] == "confirmed" else', 'x["basis"] if True else'),
    ("N09 statement key without a position", '**({"opening_debts": debts} if position else {}),',
     '"opening_debts": debts,'),
    ("N10 notes key without a position", '**({"opening_debts": debt_notes} if position else {}),',
     '"opening_debts": debt_notes,'),
    ("N11 part 3 table dropped", '    if st.get("opening_debts"):\n        md += ["", "Opening debts owed:", ""]',
     '    if False:\n        md += ["", "Opening debts owed:", ""]'),
    ("N12 no-loan line with debts", '    elif not st.get("opening_debts"):', "    else:"),
    ("N13 debt lines in 5.2 dropped", "for x in debt_notes]", "for x in []]"),
    ("N14 debt with no rows", "else f\"- {x['debt']} ({x['counterparty']}): no rows in the period.\"",
     "else f\"- {x['debt']} ({x['counterparty']}): rows in the period \""),
    ("N15 note 5.2 loans only", 'if n["loans"] or debt_notes:', 'if n["loans"]:'),
    ("N16 debt order", 'for d in books.debts(profile):\n        account = debt_account(d, roles)',
     'for d in reversed(books.debts(profile)):\n        account = debt_account(d, roles)'),
    ("N17 table column name", '"Repaid in the period", "Interest paid"', '"Repaid", "Interest paid"'),
    # attestation faults (addendum 2, E9)
    ("N18 signer not checked", 'if not isinstance(item["signer"], str) or not item["signer"].strip():', "if False:"),
    ("N19 signer of spaces", 'or not item["signer"].strip():', 'or not item["signer"]:'),
    ("N20 real date not checked", "            dt.date.fromisoformat(item[\"date\"])\n", "            pass\n"),
    ("N21 real date message", '"signers[{n}].date must be a real date"', '"signers[{n}].date must be YYYY-MM-DD"'),
]

EQUIVALENT = [
    # Anthony's three (addendum 2, E10; reasons checked by hand against books.py 2fe6c7f1)
    ("M04 signers at the period end", "    required = required_signers(profile, start)",
     "    required = required_signers(profile, end)"),       # B8: no partner entry starts or ends inside a period
    ("M06 support from any drawings account", 'l["account"] == drawings[c["drawings_partner"]]',
     'l["account"].startswith("33")'),                       # lines_for posts only that partner's 33n0 line
    ("M16 listing ignores the opening balance", "if not ids and closing == 0 and opening == 0:",
     "if not ids and closing == 0:"),                         # a balance cannot move to nil without a row
]


def caught_by_tests(source, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "statement_of_accounts.py").write_text(source.replace(old, new), encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        return any(subprocess.run([sys.executable, "-B", str(t), "-f"], capture_output=True, env=env).returncode
                   for t in TESTS)


def main():
    source = SOURCE.read_text(encoding="utf-8")
    print(f"statement_of_accounts.py under mutation: {SOURCE}")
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
