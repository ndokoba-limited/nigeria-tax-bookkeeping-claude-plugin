"""Mutation check for job B8 (Step 5.5): the new B8 code, and at least one mutant on every stop and flag site and
every function that no earlier harness touched (phase 1 audit, 01-stop-coverage.md and 02-script-coverage.md;
Anthony's ruling 12 of 2026-11-30).

Same method as mutate_books_company.py: one exact text change (the old text occurs exactly once in its file), the
five books scripts copied to a temporary folder, and the test files below run with BOOKS_DIR set to it and
unittest's -f, fastest first; a mutant is caught when any test file fails. EQUIVALENT lists the mutants accepted
as equivalent, with reasons; each must survive.

    python -B -u mutate_b8.py [FIRST LAST]

Every mutant run counts toward a part: at most 25 runs, equivalents included, and under 10 minutes.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "ng-finance" / ".claude-plugin").is_dir())
SCRIPTS = ROOT / "ng-finance" / "scripts"
EVALS = ROOT / "ng-finance" / "evals" / "books"
FILES = ("books.py", "books_profile.py", "books_report.py", "books_partners.py", "statement_of_accounts.py")
SOURCE = HERE if all((HERE / f).is_file() for f in FILES) else SCRIPTS
NAMES = ["test_b8_open_items.py", "test_b8_survivors.py", "test_b8_entity_stops.py", "test_books_stops.py",
         "test_books_r1.py",
         "test_books_survivors.py", "test_books_k95.py", "test_books_b2b.py", "test_books_report.py",
         "test_books_individual.py", "test_books_company.py", "test_books_partners.py",
         "test_statement_individual.py", "test_statement_company.py", "test_statement_of_accounts.py"]
TESTS = [HERE / n if (HERE / n).is_file() else EVALS / n for n in NAMES]

B, P, R, Q, S = FILES
MUTANTS = [
    # ---- new B8 code: table text (b8-expected.md 1, addendum H1, H2) ----
    ("N01 pipe not checked", P, 'return isinstance(value, str) and ("|" in value or any(ch in LINE_BREAKS for ch in value))',
     "return isinstance(value, str) and any(ch in LINE_BREAKS for ch in value)"),
    # the fix round (Anthony's ruling 2 of 2026-12-01) wrote U+2028 and U+2029 in this literal as chr() calls
    ("N02 LS not a line break", P, 'LINE_BREAKS = "\\n\\r\\x0b\\x0c\\x1c\\x1d\\x1e\\x85" + chr(0x2028) + chr(0x2029)',
     'LINE_BREAKS = "\\n\\r\\x0b\\x0c\\x1c\\x1d\\x1e\\x85" + chr(0x2029)'),
    ("N03 profile text check off", P, "    _table_text(profile)                                     # B8",
     "    pass                                     # B8"),
    ("N04 adjustment reason not checked", P, '("adjustments", ("reason", "supplied_by"))', '("adjustments", ("supplied_by",))'),
    ("N05 profile ref from 0", P, "enumerate(profile.get(name, []), 1):\n            for key in keys:",
     "enumerate(profile.get(name, [])):\n            for key in keys:"),
    ("N06 row counterparty not checked", B, 'for key in ("id", "account", "counterparty"):        # B8',
     'for key in ("id", "account"):        # B8'),
    ("N07 top-level text off", B, "    check_top_text(data)\n", "    pass\n"),
    ("N08 client_name not checked", B, 'for key in ("client_code", "client_name"):', 'for key in ("client_code",):'),
    ("N09 out_problem wrong test", B, "if path.exists() and not path.is_dir() else None",
     "if path.is_dir() and not path.exists() else None"),
    ("N10 make_out silent", B, 'return f"input error: --out cannot be made a folder: {value}"', "return None"),
    ("N11 report --out check off", R, "    problem = books.out_problem(args.out)                    # B8: before",
     "    problem = None                    # B8: before"),
    ("N12 partners --out check off", Q, "    problem = books.out_problem(args.out)                    # B8: before",
     "    problem = None                    # B8: before"),
    ("N13 statement --out check off", S, "    problem = books.out_problem(args.out)                    # B8: before",
     "    problem = None                    # B8: before"),
    ("N14 partners mkdir failure uncaught", Q,
     '    except OSError:\n        print(f"input error: --out cannot be made a folder: {args.out}"',
     '    except FileExistsError:\n        print(f"input error: --out cannot be made a folder: {args.out}"'),
    ("N15 statement mkdir failure uncaught", S,
     '    except OSError:\n        print(f"input error: --out cannot be made a folder: {args.out}"',
     '    except FileExistsError:\n        print(f"input error: --out cannot be made a folder: {args.out}"'),
    ("N16 pipe not escaped", R, ').replace("|", ', ').replace("||", '),
    ("N17 line break dropped, not a space", R, '" " if ch in LINE_BREAKS else ch for ch in text',
     '"" if ch in LINE_BREAKS else ch for ch in text'),
    ("N18 resolved table not escaped", R,
     '"resolved": [{**x, "narration": narration_cell(x["narration"])} for x in cl["resolved"]]}',
     '"resolved": cl["resolved"]}'),
    ("N19 narrations shown raw", R, "    cl = narrations_shown(cl)                                # B8",
     "    pass                                # B8"),
    ("N20 attestation name not checked", S, 'if books.breaks_table(item["name"]):', "if False:"),
    # ---- new B8 code: a partner not in force (b8-expected.md 3) ----
    ("N21 leaver counted in force", S,
     'if any(e["code"] == code and e["from"] <= end and (e["to"] is None or start <= e["to"]) for e in entries_all):',
     'if any(e["code"] == code and e["from"] <= end for e in entries_all):'),
    ("N22 balance not checked", S,
     'if any(ledger_balance(period, acc, "closing") != (0, 0) for acc in accounts):\n            continue',
     "if False:\n            continue"),
    ("N23 postings not checked", S,
     'if any(line["account"] in accounts for e in period["journal"] for line in e["lines"]):\n            continue',
     "if False:\n            continue"),
    ("N24 part 3 keeps the idle line", S, '"financial_position": without_idle(b3["financial_position"], idle, order),',
     '"financial_position": b3["financial_position"],'),
    ("N25 5.4 keeps the idle row", S, "    accounts = [a for a in accounts if a[\"partner\"] not in idle]\n", "    pass\n"),
    ("N26 without_idle drops nothing", S, 'if x["account"] not in gone]}', 'if x["account"] not in set()]}'),
    # ---- new B8 code: F12 (b8-expected.md 6, addendum H3) ----
    ("N27 first day outside", B, "return d < start or (end is not None and d > end)",
     "return d <= start or (end is not None and d > end)"),
    ("N28 last day outside", B, "return d < start or (end is not None and d > end)",
     "return d < start or (end is not None and d >= end)"),
    ("N29 director rows not read", B, 'if acc.startswith("2700:") and acc[5:] not in codes:',
     'if acc.startswith("2700:") and False:'),
    ("N30 partner first from the last entry", B, 'first = mine[0]["from"]', 'first = mine[-1]["from"]'),
    ("N31 partner last from the first entry", B,
     'last = None if any(e["to"] is None for e in mine) else max(e["to"] for e in mine)', 'last = mine[0]["to"]'),
    ("N32 any category for a partner", B, 'elif row["category"] == "drawings":', "elif True:"),
    ("N33 individuals checked", B, "if len(group) != 1 or individual:", "if len(group) != 1:"),
    ("N34 F12 not in the row-flag order", B, 'ROW_FLAGS += ("F12",)', "pass"),
    ("N35 F12 not raised", B, "            flags.extend(dated_flags(group, lines, profile, company, individual))",
     "            pass"),
    ("N36 director F12 wording", B, "director {code} (from {x['from']} to", "director {code} (since {x['from']} to"),
    ("N37 partner F12 wording", B, 'f"drawings, partner {row[\'counterparty\']} (from "',
     'f"drawings, partner {row[\'counterparty\']} (since "'),
    # ---- untouched sites (phase 1, 02-script-coverage.md 2.3), one each ----
    ("U001 rows a list", B, 'if not isinstance(rows, list):\n        raise InputError("input error: rows must be a list")',
     'if False:\n        raise InputError("input error: rows must be a list")'),
    ("U002 row keys", B, "if not isinstance(row, dict) or set(row) != set(ROW_KEYS):", "if not isinstance(row, dict):"),
    ("U003 non-empty text", B,
     'if not isinstance(row[key], str) or not row[key].strip():\n                raise InputError(f"input error: row {n} {key} must be non-empty text")',
     'if not isinstance(row[key], str):\n                raise InputError(f"input error: row {n} {key} must be non-empty text")'),
    ("U004 reference text", B, 'for key in ("reference", "remarks", "beneficiary", "source"):',
     'for key in ("remarks", "beneficiary", "source"):'),
    ("U005 counterparty non-empty", B,
     'if row[key] is not None and (not isinstance(row[key], str) or not row[key].strip()):',
     "if row[key] is not None and not isinstance(row[key], str):"),
    ("U006 bool amount", B, "if isinstance(row[key], bool) or not isinstance(row[key], (int, Decimal)):",
     "if not isinstance(row[key], (int, Decimal)):"),
    ("U007 date-time form", B,
     'if not isinstance(row["trans_date"], str) or DATETIME.fullmatch(row["trans_date"]) is None:',
     'if not isinstance(row["trans_date"], str):'),
    ("U008 real date-time", B,
     '        except ValueError:\n            raise InputError(f"input error: row {n} trans_date is not a real date-time")',
     "        except ValueError:\n            pass"),
    ("U018 B10 duplicate id", B, 'if rid in seen:\n            stop("B10", "a row id is used twice", rid)',
     'if False:\n            stop("B10", "a row id is used twice", rid)'),
    ("U020 B6 year end", B, 'if profile["year_end"]["value"] != "12-31":', "if False:"),
    ("U021 B6 period end", B, "if (end.month, end.day) != (12, 31):", "if False:"),
    ("U022 B6 ends before it starts", B, 'if start > end:\n            stop("B6", "a period ends before it starts"',
     'if False:\n            stop("B6", "a period ends before it starts"'),
    ("U026 B6 overlap", B, 'if start < expected:\n                stop("B6", "two periods overlap"',
     'if False:\n                stop("B6", "two periods overlap"'),
    ("U028 B8 off", B, "    if fails:\n        d, _, detail = min(fails)", "    if False:\n        d, _, detail = min(fails)"),
    ("U029 B4 adjustment row", B, 'if rid not in by_id:\n            stop("B4", "an adjustment names a row that does not exist"',
     'if False:\n            stop("B4", "an adjustment names a row that does not exist"'),
    ("U031 B4 no account", B, 'if spec is None:\n            stop("B4", f"category \'{cat}\' has no account", rid)',
     'if False:\n            stop("B4", f"category \'{cat}\' has no account", rid)'),
    ("U034 B4 side", B, 'if spec[0 if side == "debit" else 1] is None:', "if False:"),
    ("U037 B4 unknown code", B, "if cp is not None and cp not in cps and cp not in partner_codes:", "if False:"),
    ("U038 B4 partner kind needs a code", B, 'if cp is None and kind in ("req", "partner"):',
     'if cp is None and kind == "req":'),
    ("U039 B4 officer code", B, 'if kind == "partner" and cp not in partner_codes:', "if False:"),
    ("U042 B4 no asset entry", B, 'if asset is None:\n                stop("B4", "no asset entry has this row_id", rid)',
     'if False:\n                stop("B4", "no asset entry has this row_id", rid)'),
    ("U055 B7 no loan", B,
     'if not cands:\n                stop("B7", f"no loan for lender \'{lender}\' in books_profile.loans", rid)',
     'if False:\n                stop("B7", f"no loan for lender \'{lender}\' in books_profile.loans", rid)'),
    ("U057 B7 two loans match", B, "if len(cands) > 1:\n                    stop(\"B7\", f\"more than one loan",
     "if len(cands) > 2:\n                    stop(\"B7\", f\"more than one loan"),
    ("U062 B7 listed on none", B,
     "stop(\"B7\", f\"lender '{lender}' has more than one loan and the repayment is listed on none\", rid)",
     "loan, interest = cands[0], None"),
    ("U067 B5 no pair id", B, 'if pid is None:\n            stop("B5", "own-account transfer row has no pair id", rid)',
     'if False:\n            stop("B5", "own-account transfer row has no pair id", rid)'),
    ("U068 B5 pair size", B, "if len(g) != 2:\n            stop(\"B5\"", "if len(g) > 2:\n            stop(\"B5\""),
    ("U069 B5 both rows transfers", B,
     'if a["category"] != "own_account_transfer" or b["category"] != "own_account_transfer":',
     'if a["category"] != "own_account_transfer":'),
    ("U070 B5 one account", B, 'if a["account"] == b["account"]:', "if False:"),
    ("U072 B5 amounts", B, 'if ex(a["debit"]) + ex(a["credit"]) != ex(b["debit"]) + ex(b["credit"]):', "if False:"),
    ("U075 B11 position off", B, "    if assets != liabilities_and_equity:", "    if False:"),
    ("U080 F5 partnership wording", B, '"and not allocated to partners: for the accountant")})',
     '"and not allocated: for the accountant")})'),
    ("U085 F10 off", B, "        for item in shares_in:                               # F10",
     "        for item in shares_in[:0]:                               # F10"),
    ("U090 F2 partnership wording", B, 'f"posted as family support to {to} of {partner}")})',
     'f"posted as family support to {to}")})'),
    ("U091 B3 off", B, "            if ledger != statement:\n                stop(\"B3\"",
     "            if False:\n                stop(\"B3\""),
    ("U092 input keys", B, 'if not isinstance(data, dict) or "rows" not in data or set(data) - INPUT_KEYS:',
     'if not isinstance(data, dict) or "rows" not in data:'),
    ("U093 profile twice", B, 'if profile_path is not None and "books_profile" in data:', "if False:"),
    ("U094 books B1 missing detail", B, 'stop("B1", "books profile missing", "books_profile")',
     'stop("B1", "books profile absent", "books_profile")'),
    ("U095 books usage exit", B, "        return 1 if err.code else 0\n    try:\n        data = load_input(",
     "        return 0 if err.code else 0\n    try:\n        data = load_input("),
    ("U096 books input error wording", B, 'print(f"input error: {err}", file=sys.stderr)',
     'print(f"error: {err}", file=sys.stderr)'),
    ("U097 B1 no profile block", P, 'if not m:\n        stop("B1", "books profile missing", str(path))',
     'if False:\n        stop("B1", "books profile missing", str(path))'),
    ("U098 B1 bad JSON wording", P, 'stop("B1", f"books profile is not valid JSON: {err}"', 'stop("B1", f"books profile is not JSON: {err}"'),
    ("U099 B1 date form", P,
     'if not isinstance(value, str) or re.fullmatch(r"\\d{4}-\\d{2}-\\d{2}", value) is None:\n        stop("B1", "must be a date YYYY-MM-DD", ref)',
     'if False:\n        stop("B1", "must be a date YYYY-MM-DD", ref)'),
    ("U100 B1 real date", P, '    except ValueError:\n        stop("B1", "must be a real date", ref)',
     "    except ValueError:\n        pass"),
    ("U101 B1 blank text", P, 'if not isinstance(value, str) or not value.strip():\n        stop("B1", "must be non-empty text", ref)',
     'if not isinstance(value, str):\n        stop("B1", "must be non-empty text", ref)'),
    ("U102 B1 bool number", P,
     'if isinstance(value, bool) or not isinstance(value, (int, Decimal)):\n        stop("B1", "must be a number in naira", ref)',
     'if not isinstance(value, (int, Decimal)):\n        stop("B1", "must be a number in naira", ref)'),
    ("U103 B1 not an object", P, 'if not isinstance(node, dict):\n        stop("B1", "must be an object", ref)',
     'if False:\n        stop("B1", "must be an object", ref)'),
    ("U104 B1 unknown key", P, "if key not in allowed:\n            stop(", "if False:\n            stop("),
    ("U105 B1 missing key", P, "if key not in node:\n            stop(", "if False:\n            stop("),
    ("U106 B1 MM-DD", P, 'if not isinstance(year_end, str) or re.fullmatch(r"\\d{2}-\\d{2}", year_end) is None:',
     "if not isinstance(year_end, str):"),
    ("U107 B1 partners needed", P, 'if entity == "partnership" and "partners" not in profile:', "if False:"),
    ("U108 B1 partners refused", P, 'if entity in ENTITIES - {"partnership"} and "partners" in profile:', "if False:"),
    ("U112 B1 list", P, 'if not isinstance(items, list):\n            stop("B1", "must be a list", f"{ref}.{name}")',
     'if False:\n            stop("B1", "must be a list", f"{ref}.{name}")'),
    ("U113 B1 listed twice", P, "if key in seen:\n                    stop(", "if False:\n                    stop("),
    ("U115 B1 role", P, 'if item["role"] not in ROLES:', "if False:"),
    ("U117 B1 drawings_partner needed", P,
     'if "drawings_partner" not in item:\n                stop("B1", "missing key \'drawings_partner\'',
     'if False:\n                stop("B1", "missing key \'drawings_partner\''),
    ("U118 B1 drawings_partner refused", P, 'elif "drawings_partner" in item:\n            stop(',
     "elif False:\n            stop("),
    ("U127 B1 repayments list", P, 'if not isinstance(reps, list):\n        stop("B1", "must be a list", f"{ref}.repayments")',
     'if False:\n        stop("B1", "must be a list", f"{ref}.repayments")'),
    ("U128 B10 profile negative", P, 'if exact < 0:\n            stop("B10", "an amount is negative", aref)',
     'if exact < -1:\n            stop("B10", "an amount is negative", aref)'),
    ("U129 B10 profile kobo", P, "if (exact * 100).denominator != 1:", "if (exact * 10).denominator != 1:"),
    ("U131 B9 off", P, 'if profile["entity"]["value"] not in ENTITIES:', "if False:"),
    ("U132 report B1 missing detail", R, 'stop("B1", "books profile missing", "books_profile")',
     'stop("B1", "books profile absent", "books_profile")'),
    ("U133 report usage exit", R, "return 1 if err.code else 0", "return 0 if err.code else 0"),
    ("U134 report input error wording", R, 'print(f"input error: {err}", file=sys.stderr)',
     'print(f"error: {err}", file=sys.stderr)'),
    ("U140 attestation shape", S, 'if not isinstance(data, dict) or set(data) != {"signers"}:',
     "if not isinstance(data, dict):"),
    ("U144 attestation name text", S,
     'if not isinstance(item["name"], str):\n            raise attestation_error(f"signers[{n}].name must be text")',
     'if False:\n            raise attestation_error(f"signers[{n}].name must be text")'),
    ("U160 director signer known", S, 'if item["signer"] not in officers:', "if False:"),
    ("U163 A4 company no name", S,
     'if not signers:\n        raise StatementStop("A4", "no attestation name supplied", "principal officer")',
     'if False:\n        raise StatementStop("A4", "no attestation name supplied", "principal officer")'),
    ("U166 partner signer known", S, 'if item["signer"] not in required:', "if False:"),
    ("U171 statement B1 missing detail", S, 'stop("B1", "books profile missing", "books_profile")',
     'stop("B1", "books profile absent", "books_profile")'),
    ("U175 statement input error wording", S, 'print(f"input error: {err}", file=sys.stderr)',
     'print(f"error: {err}", file=sys.stderr)'),
    # ---- untouched functions (phase 1, 02-script-coverage.md 2.2), one each where no site mutant above sits ----
    ("F-ex", B, "    return Fraction(str(value))\n\n\ndef text(x):", "    return Fraction(float(value))\n\n\ndef text(x):"),
    ("F-text", B, 'return naira(x).replace("₦", "")', 'return naira(x).replace("₦", "").replace(",", "")'),
    ("F-money_obj", B, '"exact": str(Fraction(x))}', '"exact": str(float(x))}'),
    ("F-balance_obj", B, 'side = "Dr" if signed > 0 else "Cr" if signed < 0 else "nil"', 'side = "Dr" if signed >= 0 else "Cr"'),
    ("F-day", B, "def day(value):\n    return dt.date.fromisoformat(value)",
     "def day(value):\n    return dt.date.fromisoformat(value) + dt.timedelta(days=1)"),
    ("F-row_day", B, 'return dt.date.fromisoformat(row["trans_date"][:10])',
     'return dt.date.fromisoformat(row["trans_date"][:10]) + dt.timedelta(days=1)'),
    ("F-month_ends", B, "out.append(dt.date(ny, nm, 1) - dt.timedelta(days=1))", "out.append(dt.date(ny, nm, 1) - dt.timedelta(days=2))"),
    ("F-debts", B, 'return profile.get("opening_debts", [])', 'return profile.get("opening_debts", [])[:1]'),
    ("F-partner_entries", B, '"to": None if p["to"] is None else day(p["to"])})', '"to": None})'),
    ("F-in_force", B, 'e["from"] <= d and (e["to"] is None or d <= e["to"])]', 'e["from"] <= d and (e["to"] is None or d < e["to"])]'),
    ("F-period_of", B, "return next(((s, e) for s, e in periods if s <= d <= e), None)",
     "return next(((s, e) for s, e in periods if s < d <= e), None)"),
    ("F-share_items", B, 'return profile.get("partnership_shares", [])', 'return profile.get("partnership_shares", [])[:1]'),
    ("F-posting_order", B, 'return sorted(rows, key=lambda r: (r["trans_date"], r["id"]))',
     'return sorted(rows, key=lambda r: (r["trans_date"], r["id"]), reverse=True)'),
    ("F-position_totals", B, 'acc.startswith("1")), Fraction(0))', 'acc.startswith("10")), Fraction(0))'),
    ("F-Ledger.__init__", B, "        self.bal = {}                                        # account -> signed",
     '        self.bal = {"3160": Fraction(1)}                                        # account -> signed'),
    ("F-Ledger.post", B, "self.bal[account] = self.bal.get(account, Fraction(0)) + signed",
     "self.bal[account] = self.bal.get(account, Fraction(0)) - signed"),
    ("F-Ledger.get", B, "        return self.bal.get(account, Fraction(0))", "        return self.bal.get(account, Fraction(1))"),
    ("F-entry_obj", B, 'return {"entry": entry, "rows": row_ids,', 'return {"entry": entry, "rows": row_ids[:1],'),
    ("F-trial_balance.summed", B, 'Fraction(0))\n    return [(acc, summed(acc) if acc in ("2200"',
     'Fraction(1))\n    return [(acc, summed(acc) if acc in ("2200"'),
    ("F-trial_balance_individual.summed", B, "Fraction(0))\n    return [(acc, summed(acc) if acc in heads",
     "Fraction(1))\n    return [(acc, summed(acc) if acc in heads"),
    ("F-close_individual.post", B, 'out.append(entry_obj(f"C{yy}-{n}", [row_label], lines))',
     'out.append(entry_obj(f"C{yy}-{n}", [row_label, row_label], lines))'),
    ("F-ledgers_obj", B, "accounts = sorted(moved | {acc for acc, v in opening.items() if v != 0})", "accounts = sorted(moved)"),
    ("F-render_stop", B, 'f"Row or input: {err.ref}", f"Detail: {err.reason}"]) + "\\n"\n\n\ndef to_json',
     'f"Row: {err.ref}", f"Detail: {err.reason}"]) + "\\n"\n\n\ndef to_json'),
    ("F-to_json", B, "return json.dumps(result, ensure_ascii=False, indent=1)", "return json.dumps(result, ensure_ascii=False, indent=2)"),
    ("F-BooksStop.__init__", P, "self.code, self.reason, self.ref = code, reason, ref", "self.code, self.reason, self.ref = code, ref, reason"),
    ("F-stop", P, "    raise BooksStop(code, reason, ref)", '    raise BooksStop(code, reason, ref + " ")'),
    ("F-_provenance", P, '_date(item.get("date"), f"{ref}.date")', '_date(item.get("date"), f"{ref}.date", nullable=True)'),
    ("F-report X", R, 'def X(obj):\n    return Fraction(obj["exact"])', 'def X(obj):\n    return abs(Fraction(obj["exact"]))'),
    ("F-report signed", R, 'return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * X(bal)', 'return {"Dr": 1, "Cr": 1, "nil": 0}[bal["side"]] * X(bal)'),
    ("F-report lines_of", R, 'X(l["cr"]) if l["cr"] else Fraction(0))\n            for l in entry["lines"]]',
     'X(l["cr"]) if l["cr"] else Fraction(0))\n            for l in entry["lines"][:2]]'),
    ("F-o_entry_dates", R, "dates = [d for d in self.o_dates if start <= d <= end]", "dates = [d for d in self.o_dates if start < d <= end]"),
    ("F-in_period", R, 'if start <= r["trans_date"][:10] <= end),', 'if start < r["trans_date"][:10] <= end),'),
    ("F-ledgers.flat", R, '"category": r["category"]} for r, v in found]', '"category": None} for r, v in found]'),
    ("F-financial_position.objs", R, '"amount": money_obj(v)} for acc, name, v in items]', '"amount": money_obj(abs(v))} for acc, name, v in items]'),
    ("F-report t", R, 'return obj["text"] if obj else ""', 'return obj["text"] if obj else "-"'),
    ("F-report table", R, '"|" + "---|" * len(head)]', '"|" + "---|" * (len(head) - 1)]'),
    ("F-ledger_text", R, '+ f" (total {g[\'total\'][\'text\']})" for g in groups)', '+ f" (sum {g[\'total\'][\'text\']})" for g in groups)'),
    ("F-flat_text", R, 'for x in items) or "none"', 'for x in items) or "-"'),
    ("F-opt_money", Q, "return None if x is None else money_obj(x)", "return money_obj(0) if x is None else money_obj(x)"),
    ("F-partners table", Q, '"|" + "---|" * len(head)]', '"|" + "---|" * (len(head) - 1)]'),
    ("F-StatementStop.__init__", S, "self.code, self.reason, self.ref = code, reason, ref", "self.code, self.reason, self.ref = code, ref, reason"),
    ("F-statement X", S, 'def X(obj):\n    return Fraction(obj["exact"])', 'def X(obj):\n    return abs(Fraction(obj["exact"]))'),
    ("F-statement signed", S, 'return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * X(bal)', 'return {"Dr": 1, "Cr": 1, "nil": 0}[bal["side"]] * X(bal)'),
    ("F-attestation_error", S, 'return InputError(f"input error: attestation: {what}")', 'return InputError(f"input error: {what}")'),
    ("F-tax_tests_error", S, 'return InputError(f"input error: tax-tests: {what}")', 'return InputError(f"input error: {what}")'),
    ("F-figure", S, "def figure(value):\n    return Fraction(str(value))", "def figure(value):\n    return Fraction(str(value)) + 1"),
    ("F-entries", S, 'return [e for e in period["journal"] if not e["entry"].startswith("C")]',
     'return [e for e in period["journal"] if not e["entry"].startswith("J")]'),
    ("F-lines_on", S, '            if line["account"] == account:\n                out.append((e,',
     '            if line["account"].startswith(account):\n                out.append((e,'),
    ("F-row_ids", S, "            if r not in out:\n                out.append(r)\n    return out\n\n\ndef ledger_balance",
     "            if True:\n                out.append(r)\n    return out\n\n\ndef ledger_balance"),
    ("F-ledger_balance", S, "    if account not in led:\n        return Fraction(0), Fraction(0)",
     "    if account not in led:\n        return Fraction(1), Fraction(0)"),
    ("F-required_signers", S, '        if e["code"] not in out:\n            out.append(e["code"])\n    return out\n\n\ndef check_signers_known',
     '        if e["code"] not in out:\n            out.insert(0, e["code"])\n    return out\n\n\ndef check_signers_known'),
    ("F-line_sum", S, 'if l["account"] == account and l[side]), Fraction(0))', 'if l["account"] == account), Fraction(0))'),
    ("F-statement table", S, '["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ',
     '["| " + " | ".join(head) + " |", "|" + "---|" * (len(head) - 1)] + '),
    ("F-bold", S, 'return [f"**{name}**", f"**{obj[\'text\']}**"]', 'return [name, f"**{obj[\'text\']}**"]'),
    ("F-statement render_stop", S, 'f"Reason: {A_REASONS[err.code]}"', 'f"Reason: {err.code}"'),
    # ---- fix round (b8-expected-addendum-5.md T19): the text check runs after the amounts (B10) ----
    ("N39 text check before the amounts", P, "    _amounts(profile)\n    _table_text(profile)",
     "    _table_text(profile)\n    _amounts(profile)"),
]

EQUIVALENT = [
    # b8-expected-addendum-3.md Q1: a group of two rows is a confirmed own-account pair; its entry posts only to the
    # two bank ledgers and its category is own_account_transfer, so neither F12 can apply.
    ("N38 pairs checked", B, "    if len(group) != 1 or individual:\n        return []",
     "    if individual:\n        return []"),
    # addendum 3 Q2: every 3300 line of a family-support, held-out or gift-given row of an individual is a debit
    # (family_support credit posts to 3170; funds_held_out and gift_given have no credit side), so "and dr" holds.
    ("F-owner_capital.part", S, 'if e["rows"][0] in found and dr]', 'if e["rows"][0] in found]'),
]


def caught_by_tests(sources, target, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        for name, text in sources.items():
            (Path(tmp) / name).write_text(text.replace(old, new) if name == target else text, encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        env.pop("PYTHONIOENCODING", None)
        if target == "books_profile.py" and profile_fails(tmp, env):   # its own test first (order only)
            return PROFILE_TEST.name
        for t in TESTS:
            if subprocess.run([sys.executable, "-B", str(t), "-f"], capture_output=True, env=env,
                              cwd=t.parent).returncode:
                return t.name
        if target != "books_profile.py" and profile_fails(tmp, env):
            return PROFILE_TEST.name
        return None


def profile_fails(tmp, env):
    """test_books_profile.py does not read BOOKS_DIR: run it with the folder's books_profile.py imported first."""
    return subprocess.run([sys.executable, "-B", "-c", PROFILE_SHIM.format(tmp=tmp, test=str(PROFILE_TEST),
                                                                           scripts=str(SCRIPTS))],
                          capture_output=True, env=env, cwd=PROFILE_TEST.parent).returncode != 0


PROFILE_TEST = HERE / "test_books_profile.py" if (HERE / "test_books_profile.py").is_file() \
    else EVALS / "test_books_profile.py"
PROFILE_SHIM = """
import sys, unittest
sys.path.insert(0, {scripts!r})
sys.path.insert(0, {tmp!r})
import books_profile
assert books_profile.__file__.startswith({tmp!r}), books_profile.__file__
src = open({test!r}, encoding="utf-8").read()
g = {{"__name__": "under_mutation", "__file__": {test!r}}}
exec(compile(src, "test_books_profile.py", "exec"), g)
suite = unittest.TestSuite()
for v in list(g.values()):
    if isinstance(v, type) and issubclass(v, unittest.TestCase):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(v))
r = unittest.TextTestRunner(verbosity=0, failfast=True).run(suite)
sys.exit(0 if r.wasSuccessful() else 1)
"""


def main():
    sources = {f: (SOURCE / f).read_text(encoding="utf-8") for f in FILES}
    print(f"scripts under mutation: {SOURCE}")
    print(f"tests: {', '.join(t.name for t in TESTS)}")
    base = caught_by_tests(sources, None, "", "")
    print(f"unmutated: {'FAILS (harness fault) in ' + base if base else 'passes'}", flush=True)
    bad = ["unmutated"] if base else []
    names = [m[0] for m in MUTANTS + EQUIVALENT]
    if len(set(names)) != len(names):
        bad.append("duplicate mutant names")
    for name, target, old, _ in MUTANTS + EQUIVALENT:
        if sources[target].count(old) != 1:
            bad.append(name)
            print(f"{name}: old text found {sources[target].count(old)} times in {target} (harness fault)")
    kinds = [("mutant", m) for m in MUTANTS] + [("equivalent", m) for m in EQUIVALENT]
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, len(kinds))
    print(f"running {first} to {last} of {len(kinds)}", flush=True)
    caught, survivors, equivalent, not_equivalent = [], [], [], []
    for kind, (name, target, old, new) in kinds[first - 1:last]:
        if sources[target].count(old) != 1:
            continue
        hit = caught_by_tests(sources, target, old, new)
        if kind == "mutant":
            (caught if hit else survivors).append(name)
            print(f"{name}: {'caught by ' + hit if hit else 'SURVIVED'}", flush=True)
        else:
            (not_equivalent if hit else equivalent).append(name)
            print(f"{name}: {'CAUGHT, so not equivalent' if hit else 'survived, accepted equivalent'}", flush=True)
    print(f"part {first} to {last}; {len(MUTANTS)} mutants in all: {len(caught)} caught, {len(survivors)} survived; "
          f"{len(EQUIVALENT)} equivalents: {len(equivalent)} survived, {len(not_equivalent)} caught; "
          f"{len(bad)} harness faults")
    if survivors:
        print("survivors: " + ", ".join(survivors))
    return 1 if survivors or bad or not_equivalent else 0


if __name__ == "__main__":
    raise SystemExit(main())
