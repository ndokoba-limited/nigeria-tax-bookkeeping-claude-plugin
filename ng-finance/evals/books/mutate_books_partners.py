"""Mutation check for books_partners.py (Step 5.5, job B4).

Each mutant is one exact text change to books_partners.py (the old text must
occur exactly once), written to a temporary folder and run against
test_books_partners.py with BOOKS_DIR set to that folder. A mutant is caught
when the test file fails. books_partners.py is never changed.

books_partners.py is read from this folder (review draft) or, when this file
sits in evals/books/, from the plugin's scripts/ folder. EQUIVALENT lists the
mutants proposed as equivalent, with reasons; each must survive.

    python -B -u mutate_books_partners.py [FIRST LAST]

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
SOURCE = (HERE / "books_partners.py" if (HERE / "books_partners.py").is_file()
          else ROOT / "ng-finance" / "scripts" / "books_partners.py")
TESTS = [HERE / "test_books_partners.py"]

MUTANTS = [
    # constants
    ("P01 family drops funds_held_out", 'FAMILY = ("family_support", "funds_held_out")', 'FAMILY = ("family_support",)'),
    ("P02 not allocated drops F6", 'NOT_ALLOCATED = ("F5", "F6")', 'NOT_ALLOCATED = ("F5",)'),
    ("P03 balance side", '{"Dr": 1, "Cr": -1, "nil": 0}', '{"Dr": 1, "Cr": 1, "nil": 0}'),
    ("P04 exact value from text", 'return Fraction(obj["exact"])', 'return Fraction(obj["text"].replace(",", ""))'),
    # exact display (rule 10)
    ("P05 six places", "if (a * 10 ** 6).denominator == 1:", "if (a * 10 ** 3).denominator == 1:"),
    ("P06 trailing zeros kept", 'digits = f"{part:06d}".rstrip("0")', 'digits = f"{part:06d}"'),
    ("P07 two places minimum", 'digits = digits + "0" * (2 - len(digits))', "digits = digits"),
    ("P08 sign dropped", 'sign = "-" if x < 0 else ""', 'sign = ""'),
    ("P09 whole part always", 'return f"{sign}{whole:,} {frac}" if whole else f"{sign}{frac}"',
     'return f"{sign}{whole:,} {frac}"'),
    ("P10 no thousands commas", 'return f"{sign}{whole:,}.{digits}"', 'return f"{sign}{whole}.{digits}"'),
    ("P11 shown always exact", 'return text(x) if round_kobo(x) == x else f"{exact_text(x)}; {text(x)}"',
     'return f"{exact_text(x)}; {text(x)}"'),
    ("P12 shown never exact", 'return text(x) if round_kobo(x) == x else f"{exact_text(x)}; {text(x)}"',
     "return text(x)"),
    # rounding (rules 5 and 7)
    ("P13 minus parts added", '- sum((round_kobo(m) for m in minus), Fraction(0))',
     '+ sum((round_kobo(m) for m in minus), Fraction(0))'),
    ("P14 total not rounded", "diff = round_kobo(total) - parts", "diff = total - parts"),
    ("P15 parts not rounded", 'parts = sum((round_kobo(p) for p in plus), Fraction(0))',
     'parts = sum((p for p in plus), Fraction(0))'),
    ("P16 nil line kept", "return diff or None", "return diff"),
    # partners and accounts
    ("P17 partner order duplicates", '        if p["code"] not in order:\n            order.append(p["code"])',
     '        if True:\n            order.append(p["code"])'),
    ("P18 current account number", 'current = {code: f"32{num[code]}0" for code in order}',
     'current = {code: f"32{num[code] + 1}0" for code in order}'),
    ("P19 drawings account number", 'drawings = {f"33{num[code]}0": code for code in order}',
     'drawings = {f"33{num[code] + 1}0": code for code in order}'),
    ("P20 adjustments ignored", 'posted, _ = books.apply_adjustments(data["rows"], profile)',
     'posted = data["rows"]'),
    ("P21 agreement share as supplied", '"share": str(e["share"]), "from": p["from"]',
     '"share": p["share"], "from": p["from"]'),
    # profit and shares (rules 1 to 3)
    ("P22 profit sign", "profit = -sum((tb.get(acc, Fraction(0)) for acc in PL_ACCOUNTS), Fraction(0))",
     "profit = sum((tb.get(acc, Fraction(0)) for acc in PL_ACCOUNTS), Fraction(0))"),
    ("P23 profit misses sales", "for acc in PL_ACCOUNTS), Fraction(0))", "for acc in PL_ACCOUNTS[1:]), Fraction(0))"),
    ("P24 shares the day before", "force = books.in_force(entries, start)",
     "force = books.in_force(entries, start - dt.timedelta(days=1))"),
    ("P25 parts for all partners", "parts = {code: profit * shares[code] for code in order if code in shares}",
     "parts = {code: profit * shares.get(code, 0) for code in order}"),
    ("P26 printed parts unrounded", '"printed_parts_sum": text(sum((round_kobo(v) for v in parts.values()), Fraction(0))),',
     '"printed_parts_sum": text(profit),'),
    ("P27 allocation share text", '"share": str(shares[code]) if code in shares else None,',
     '"share": str(shares.get(code)),'),
    ("P28 in force to as text", '"to": None if e["to"] is None else e["to"].isoformat()} for e in force],',
     '"to": str(e["to"])} for e in force],'),
    ("P29 not allocated unfiltered", 'if f["code"] in NOT_ALLOCATED]', "]"),
    ("P30 profit rounding line", "diff = rounding(profit, parts.values())", "diff = None"),
    # roll-forward (rules 6 to 8)
    ("P31 opening sign", 'opening = {x["account"]: -signed(x["opening"]) for x in p["ledgers"]}',
     'opening = {x["account"]: signed(x["opening"]) for x in p["ledgers"]}'),
    ("P32 closing entries counted", 'if entry["entry"].startswith("C"):', "if False:"),
    ("P33 drawings credit added", 'v = (X(line["dr"]) if line["dr"] else 0) - (X(line["cr"]) if line["cr"] else 0)',
     'v = (X(line["dr"]) if line["dr"] else 0) + (X(line["cr"]) if line["cr"] else 0)'),
    ("P34 family amount", "family[code] += v", "family[code] += 0"),
    ("P35 family rows", 'family_rows[code].append(entry["rows"][0])', "pass"),
    ("P36 family by category", 'if category.get(entry["rows"][0]) in FAMILY:', "if False:"),
    ("P37 closing without drawings", "closing = o + share_v - drawn[code]", "closing = o + share_v"),
    ("P38 opening ignored", "o = opening.get(current[code], Fraction(0))", "o = Fraction(0)"),
    ("P39 account line ignores drawings", "rounding(closing, (o, share_v), (drawn[code],))",
     "rounding(closing, (o, share_v), ())"),
    ("P40 account line ignores opening", "rounding(closing, (o, share_v), (drawn[code],))",
     "rounding(closing, (share_v,), (drawn[code],))"),
    ("P41 not in force share zero", '"share": opt_money(s),', '"share": money_obj(share_v),'),
    ("P42 accounts by period", "[a for code in order for a in accounts[code]]",
     "sorted((a for code in order for a in accounts[code]), key=lambda a: a[\"period\"])"),
    ("P43 client code", '"client_code": data.get("client_code"), "agreement"', '"client_code": None, "agreement"'),
    # markdown
    ("P44 open shown as null", 'a["to"] or "open"', 'a["to"] or "null"'),
    ("P45 not in force cell", 'return "not in force" if obj is None else shown(X(obj))',
     'return "0.00" if obj is None else shown(X(obj))'),
    ("P46 none cell", 'return "none" if obj is None else obj["text"]', 'return "0.00" if obj is None else obj["text"]'),
    ("P47 family none", 'if X(a["family_support"]) == 0:\n            return "none"',
     'if False:\n            return "none"'),
    ("P48 empty notes", 'or [[p["period"], "none"]]', "or []"),
    ("P49 note without code", "f\"{f['code']}: {f['text']}\"", "f\"{f['text']}\""),
    ("P50 shares in force join", "\", \".join(f\"{e['partner']} {e['share']}\"", "\"; \".join(f\"{e['partner']} {e['share']}\""),
    ("P51 last line", 'md += ["", LAST_LINE]', 'md += [""]'),
    ("P52 family rows joined", "({', '.join(a['family_support_rows'])})", "({a['family_support_rows'][0]})"),
    # summary and command line
    ("P53 summary profit count", 'for p in rep["periods"] if p["rounding_difference"] is not None)',
     'for p in rep["periods"] if p["rounding_difference"] is None)'),
    ("P54 summary account count", 'for a in rep["current_accounts"] if a["rounding_difference"] is not None)',
     'for a in rep["current_accounts"] if a["rounding_difference"] is None)'),
    ("P55 profile file not read", "profile = load_books_profile(profile_path)", "profile = data[\"books_profile\"]"),
    ("P56 missing profile not stopped", 'stop("B1", "books profile missing", "books_profile")',
     'profile = {}'),
    ("P57 profile not checked", "        check_profile(profile)\n", "        pass\n"),
    ("P58 entity not checked", "    books.check_supported(profile)\n", "    pass\n"),
    ("P59 stop exit code", "sys.stdout.write(books.render_stop(err))\n        return 3",
     "sys.stdout.write(books.render_stop(err))\n        return 0"),
    ("P60 summary not printed", "    print(summary(rep))\n", ""),
    ("P61 JSON not written", 'json_path.write_bytes(', 'json_path.with_suffix(".txt").write_bytes('),
    # addendum 3 (Anthony's review): encoding, JSON bytes, --out, input errors, --help
    ("P62 supplied_by hardcoded", '"supplied_by": p["supplied_by"]', '"supplied_by": "synthetic"'),
    ("P63 ensure_ascii default", "json.dumps(rep, ensure_ascii=False, indent=1)", "json.dumps(rep, indent=1)"),
    ("P64 JSON final newline dropped", '(json.dumps(rep, ensure_ascii=False, indent=1) + "\\n").encode("utf-8")',
     'json.dumps(rep, ensure_ascii=False, indent=1).encode("utf-8")'),
    ("P65 JSON indent 2", "ensure_ascii=False, indent=1)", "ensure_ascii=False, indent=2)"),
    ("P66 mkdir without parents", "out.mkdir(parents=True, exist_ok=True)", "out.mkdir(exist_ok=True)"),
    ("P67 OSError not caught", "except (OSError, ValueError) as err:", "except ValueError as err:"),
    ("P68 input error not printed", '        print(f"input error: {err}", file=sys.stderr)\n', ""),
    ("P69 help exits 1", "return 1 if err.code else 0", "return 1"),
    ("P70 stdout not UTF-8", 'sys.stdout.reconfigure(encoding="utf-8", newline="\\n")',
     'sys.stdout.reconfigure(newline="\\n")'),
]

EQUIVALENT = [
    # proposed, with reasons
    ("Q1 drawings cell None branch", 'cell(a["opening"]), cell(a["share"]), cell(a["drawings"])',
     'cell(a["opening"]), cell(a["share"]), shown(X(a["drawings"]))'),
    # Q1: drawings is always a money object (never None), so cell() and shown(X()) give the same text.
    ("Q2 shares read at the period end", "force = books.in_force(entries, start)",
     'force = books.in_force(entries, dt.date.fromisoformat(p["end"]))'),
    # Q2: books.check_shares (B8) adds a check point at every entry's from and to + 1 day and stops when one
    # falls inside a period on a day that is not its start, so the entries in force are the same on every
    # day of a period; in_force keeps the profile order, so the in_force list is also the same.
    ("Q3 family cell test <= 0", 'if X(a["family_support"]) == 0:', 'if X(a["family_support"]) <= 0:'),
    # Q3: family support is never negative. family_support and funds_held_out have no credit account
    # (books.MAP credit side None, stop B4 on a credit row); a debit row is above zero (B10), and its 33n0
    # line is a debit of the amount (FAMILY) or of the excess when the excess is above zero (HELD_OUT).
    ("Q4 O entries skipped too", 'if entry["entry"].startswith("C"):', 'if entry["entry"].startswith(("C", "O")):'),
    # Q4: an O entry (books.opening_entries) has lines only on bank ledgers (1000s, check_supported),
    # confirmed-debt ledgers (2100s or 2500:code) and 3160; never on a 33n0 drawings account.
]


def caught_by_tests(source, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "books_partners.py").write_text(source.replace(old, new), encoding="utf-8")
        env = {**os.environ, "BOOKS_DIR": tmp}
        return any(subprocess.run([sys.executable, "-B", str(t)], capture_output=True, env=env).returncode
                   for t in TESTS)


def main():
    source = SOURCE.read_text(encoding="utf-8")
    print(f"books_partners.py under mutation: {SOURCE}")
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
