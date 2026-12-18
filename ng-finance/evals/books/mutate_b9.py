"""Mutation check for books_input.py (Step 5.5, job B9, E7).

Each mutant is one exact text change to books_input.py (the old text occurs exactly once), written to a temporary
folder and run against test_books_input.py with BRIDGE_DIR set to that folder (CATEGORIZE_DIR to the categorize.py
under test) and unittest's -f. A mutant is caught when the test file fails. books_input.py is never changed.
EQUIVALENT lists accepted equivalents; each must survive.

    python -B -u mutate_b9.py [FIRST LAST]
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
SOURCE = HERE / "books_input.py" if (HERE / "books_input.py").is_file() else SCRIPTS / "books_input.py"
CAT_DIR = HERE if (HERE / "categorize.py").is_file() else SCRIPTS
TEST = EVALS / "test_books_input.py" if (EVALS / "test_books_input.py").is_file() else HERE / "test_books_input.py"

MUTANTS = [
    # read_register (I1)
    ("M01 no register block not stopped", 'raise Stop("I1", "register", "no Categorise register block")',
     "return {}"),
    ("M02 empty own_accounts accepted", 'if not isinstance(reg.get("own_accounts"), list) or not reg["own_accounts"]:',
     'if not isinstance(reg.get("own_accounts"), list):'),
    ("M03 blank transfer_pattern accepted", 'or not reg["transfer_pattern"].strip():', 'or not reg["transfer_pattern"]:'),
    ("M04 duplicate number accepted", 'if item["number"] in numbers:', "if False:"),
    ("M05 duplicate code accepted", 'if item["code"] in codes:', "if False:"),
    ("M06 code not required", 'for key in ("number", "name_fragment", "code"):', 'for key in ("number", "name_fragment"):'),
    # load_folder (I2)
    ("M07 unknown bank folder not stopped", "if bank not in bank_profiles.PROFILES:", "if False:"),
    ("M08 empty folder not stopped", "    if not files:", "    if False:"),
    ("M09 chunks not merged", 'if hasattr(prof, "merge_chunks"):', "if False:"),
    # map_statements (I3)
    ("M10 unknown account not stopped", "if number not in code_of:", "if False:"),
    ("M11 two statements accepted", "if code in by_code:", "if False:"),
    ("M12 own code not checked", 'if item["code"] not in profile_codes:', "if False:"),
    ("M13 missing statement not stopped", "if code not in by_code:", "if False:"),
    ("M14 statements in folder order", "return [(code, by_code[code]) for code in profile_codes]",
     "return list(by_code.items())"),
    # check_statement (I4 to I7)
    ("M15 chain broken before chunk gap",
     'FLAGS = (("chunk_boundary_flags", "chunk gap", "the closing balance of one file is not the opening balance of the next"),\n'
     '         ("chain_broken_flags", "chain broken", "no row starts at the running balance"),',
     'FLAGS = (("chain_broken_flags", "chain broken", "no row starts at the running balance"),\n'
     '         ("chunk_boundary_flags", "chunk gap", "the closing balance of one file is not the opening balance of the next"),'),
    ("M16 one flag let through", "        if n:", "        if n > 1:"),
    ("M17 currency not checked", 'if currency != "NGN":', "if False:"),
    ("M18 unreadable date not stopped", 'if df["trans_date"].isna().any():', "if False:"),
    ("M19 half kobo accepted", "    if d != d.quantize(KOBO):", "    if False:"),
    ("M20 failed check ignored", 'if not c["passed"]:', "if False:"),
    ("M21 opening not compared", "if Fraction(derived) != Fraction(str(opening)):", "if False:"),
    ("M22 chain ties not counted", 'return checks, len(h.get("chain_ambiguous_flags") or [])', "return checks, 0"),
    # build_rows (ids, A1)
    ("M23 hash text order", '"|".join([when, f"{debit:f}", f"{credit:f}", f"{balance:f}", reference, remarks])',
     '"|".join([when, f"{debit:f}", f"{credit:f}", f"{balance:f}", remarks, reference])'),
    ("M24 hash of seven characters", 'nn}-{h[:8]}', 'nn}-{h[:7]}'),
    ("M25 three digits at 99", "zfill(2 if counts[day] <= 99 else 3)", "zfill(2 if counts[day] < 99 else 3)"),
    ("M26 day counter not kept", "per_day[day] = per_day.get(day, 0) + 1", "per_day[day] = 1"),
    ("M27 NaN text kept", 'return "" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v)',
     'return "" if v is None else str(v)'),
    ("M28 reversal pair half kept",
     'reversed_ids += [rows[p["base_row"]]["id"], rows[p["rvsl_row"]]["id"]]', 'reversed_ids += [rows[p["base_row"]]["id"]]'),
    ("M29 file plural", "file{'s' if nf > 1 else ''}, checks", "file{'s' if nf > 2 else ''}, checks"),
    # transfer_pairs (I8)
    ("M30 one direction only", "for x, y in ((ca, cb), (cb, ca)):", "for x, y in ((ca, cb),):"),
    ("M31 ambiguous ignored", "                if ambiguous:", "                if False:"),
    ("M32 ambiguous detail swapped", 'if "row_b" not in a', 'if "row_b" in a'),
    ("M33 pair seen twice counted", "if key in seen:\n                        continue",
     "if False:\n                        continue"),
    ("M34 row in two pairs accepted", "if rid in used:", "if False:"),
    # categorise (I9)
    ("M35 rule field not checked", 'if "field" in r and r["field"] not in df.columns:', "if False:"),
    ("M36 rule name not read", 'm.group(1) if m else "register"', '"register"'),
    ("M37 pairs not passed", "categorise(all_rows, reg, pairs, reversed_ids)", "categorise(all_rows, reg, [], reversed_ids)"),
    # coverage (A4)
    ("M38 one missing range ignored", "if any(a is None or b is None for a, b in ranges):",
     "if all(a is None or b is None for a, b in ranges):"),
    ("M39 adjacent ranges not joined", "if merged and a <= merged[-1][1] + dt.timedelta(days=1):",
     "if merged and a <= merged[-1][1]:"),
    ("M40 overlap end lost", "merged[-1] = (merged[-1][0], max(merged[-1][1], b))", "merged[-1] = (merged[-1][0], b)"),
    ("M41 opened date ignored", 'start, end = max(dt.date.fromisoformat(p["start"]), opened), dt.date.fromisoformat(p["end"])',
     'start, end = dt.date.fromisoformat(p["start"]), dt.date.fromisoformat(p["end"])'),
    ("M42 gap never labelled", "gap = any(g0 <= a and b <= g1 for g0, g1 in gaps)", "gap = False"),
    ("M43 one-day tail lost", "        if cursor <= end:", "        if cursor < end:"),
    # output and command line
    ("M44 whole naira with decimals", 'return str(int(d)) if d == d.to_integral_value() else f"{d:f}"', 'return f"{d:f}"'),
    ("M45 trailing comma", '("," if n < len(rows) - 1 else "")', '","'),
    ("M46 plugin root itself allowed", "if out == plugin or plugin in out.parents:", "if plugin in out.parents:"),
    ("M47 out folder not checked", "    if Path(args.out).is_dir():", "    if False:"),
    ("M48 utf-8 not checked", '        Path(args.client).read_text(encoding="utf-8")', "        pass"),
    ("M49 raw file accepted", "if not Path(args.raw).is_dir():", "if False:"),
    ("M50 books reasons not used", 'reason = BOOKS_REASONS.get(code) if code.startswith("B") else REASONS[code]',
     'reason = REASONS.get(code, "")'),
    ("M51 stop exit 2", "        sys.stdout.write(render_stop(err.code, err.ref, err.detail, args.out))\n        return 3",
     "        sys.stdout.write(render_stop(err.code, err.ref, err.detail, args.out))\n        return 2"),
    ("M52 first line changed (addendum 4)", "card purchases, capital or investment words, refunds); no row edited.",
     "card purchases); no row edited."),
    ("M103 help text back to 'register only'", "register and four default rules; no row edited).",
     "register only; no row edited)."),
    ("M53 out folder not made", "out.parent.mkdir(parents=True, exist_ok=True)", "pass"),
    # Anthony's surviving mutants of 2026-12-01 (bridge-expected-addendum-2.md B6)
    ("M54 (Z04) infinite amount not stopped", "    if not d.is_finite():", "    if False:"),
    ("M55 (Z10) file ranges not sorted", "for a, b in sorted(ranges):", "for a, b in ranges:"),
    ("M56 (Z11) first and third accounts not paired", "for cb, _ in accounts[n + 1:]:",
     "for cb, _ in accounts[n + 1:n + 2]:"),
    # addendum 2 B3: files the bridge does not read
    ("M57 loose raw files ignored", "    if loose:", "    if False:"),
    ("M58 desktop.ini and Thumbs.db not ignored",
     'return path.name.startswith(".") or path.name.lower() in IGNORED', 'return path.name.startswith(".")'),
    ("M59 dot names not ignored", 'return path.name.startswith(".") or path.name.lower() in IGNORED',
     "return path.name.lower() in IGNORED"),
    ("M60 sub-folders not stopped", "    if subs:", "    if False:"),
    ("M61 other files not stopped", "    if other:", "    if False:"),
    ("M62 plural always", "return f\"{n} {word}{'' if n == 1 else 's'}\"", "return f\"{n} {word}s\""),
    ("M63 is/are", "'is' if len(other) == 1 else 'are'", "'are'"),
    # addendum 2 B4: an account with no rows
    ("M64 no-row test skipped", "if not no_rows_ok(s, opening):", "if False:"),
    ("M65 debit total not tested",
     'if stated(h.get("total_debit_stated")) != 0 or stated(h.get("total_credit_stated")) != 0:',
     'if stated(h.get("total_credit_stated")) != 0:'),
    ("M66 closing not tested", 'if stated(h.get("opening_balance")) != want or stated(h.get("closing_balance")) != want:',
     'if stated(h.get("opening_balance")) != want:'),
    ("M67 missing total read as zero", "    except (InvalidOperation, TypeError):\n        return None",
     "    except (InvalidOperation, TypeError):\n        return Fraction(0)"),
    ("M68 no-row line wording", 'no row checks run")', 'no checks run")'),
    ("M69 no-row account in transfer matching",
     "accounts = [(code, rows) for code, rows in accounts if rows]", "accounts = list(accounts)"),
    ("M70 no-row coverage guard", '        if s["df"].empty:\n            return', '        if False:\n            return'),
    # addendum 2 B5: register mistakes and dead rules
    ("M71 rules not a list accepted", 'if "rules" in reg and not isinstance(reg["rules"], list):', "if False:"),
    ("M72 priority not a list accepted", 'if "category_priority" in reg and (not isinstance(reg["category_priority"], list)',
     'if False and (not isinstance(reg["category_priority"], list)'),
    ("M73 rule not an object accepted", '        if not isinstance(r, dict):\n            raise Stop("I9", f"rule {n}"',
     '        if False:\n            raise Stop("I9", f"rule {n}"'),
    ("M74 rule without a name accepted", 'if not text_value(r.get("name")):', "if False:"),
    ("M75 name used twice accepted", 'if r["name"] in names:', "if False:"),
    ("M76 base naming no rule accepted", 'if not isinstance(r["base"], str) or r["base"] not in rules:', "if False:"),
    ("M77 rule without a field accepted", 'if not text_value(r.get("field")):', "if False:"),
    ("M78 rule without a pattern accepted", 'if not text_value(r.get("pattern")):', "if False:"),
    ("M79 bad pattern accepted", '                re.compile(r["pattern"])', "                pass"),
    ("M80 exclude not a list accepted", 'if "exclude" in r and (not isinstance(r["exclude"], list)',
     'if False and (not isinstance(r["exclude"], list)'),
    ("M81 assign not text accepted", 'if "assign" in r and not isinstance(r["assign"], str):', "if False:"),
    ("M82 counterparty not text accepted",
     'if r.get("counterparty") is not None and not isinstance(r["counterparty"], str):', "if False:"),
    ("M83 priority name with no rule accepted", "        if p not in rules:", "        if False:"),
    ("M84 assign rule outside the priority accepted", 'if "assign" in rules[name] and name not in priority:', "if False:"),
    ("M85 blank text counted", 'return isinstance(v, str) and v.strip() != ""', 'return isinstance(v, str) and v != ""'),
    # addendum 2 B1, B2 and the catch-all
    ("M86 earlier-output line never printed", 'earlier = f"{EARLIER}\\n" if Path(out).exists() else ""', 'earlier = ""'),
    ("M87 earlier-output line always printed", 'earlier = f"{EARLIER}\\n" if Path(out).exists() else ""',
     'earlier = f"{EARLIER}\\n"'),
    ("M88 client file allowed as out", "if out == norm(args.client):", "if False:"),
    ("M89 out inside raw allowed", "if out == raw or raw in out.parents:", "if False:"),
    ("M90 out without .json allowed", 'if not Path(args.out).name.lower().endswith(".json"):', "if False:"),
    ("M91 .json case-sensitive", 'Path(args.out).name.lower().endswith(".json")', 'Path(args.out).name.endswith(".json")'),
    ("M92 existing file not checked", "if Path(args.out).exists() and not books_input_of(Path(args.out), args.code):",
     "if False:"),
    ("M93 client code not compared", 'and isinstance(data["rows"], list) and data["client_code"] == code)',
     'and isinstance(data["rows"], list))'),
    ("M94 keys not compared", 'set(data) == {"client_code", "client_name", "rows"}', '"rows" in data'),
    ("M96 catch-all exit 3", '        print(f"input error: the inputs could not be read ({type(err).__name__})", '
     'file=sys.stderr)\n        return 1',
     '        print(f"input error: the inputs could not be read ({type(err).__name__})", file=sys.stderr)\n        return 3'),
    ("M97 catch-all wording", "the inputs could not be read ({type(err).__name__})", "the inputs could not be read"),
    # Anthony's surviving mutants of the fix round (bridge-expected-addendum-3.md)
    ("M98 (W01) only the first file tested", '    for h in s["file_headers"]:', '    for h in s["file_headers"][:1]:'),
    ("M99 (W04) infinite total read", "return Fraction(d) if value is not None and d.is_finite() else None",
     "return Fraction(d) if value is not None else None"),
    ("M100 (W12) list taken for an object", 'return (isinstance(data, dict) and set(data)', "return (set(data)"),
    ("M101 (W13) earlier-run line missing on a books profile stop",
     "sys.stdout.write(render_stop(err.code, err.ref, err.reason, args.out))",
     'sys.stdout.write(render_stop(err.code, err.ref, err.reason, args.out).replace(EARLIER + "\\n", ""))'),
    ("M102 (W15) ignored names read in a bank folder",
     "files = sorted(p for p in folder.glob(prof.FILE_GLOB) if not ignored(p) and p.is_file())",
     "files = sorted(p for p in folder.glob(prof.FILE_GLOB) if p.is_file())"),
]

EQUIVALENT = [
    # accepted by Anthony 2026-12-01 (bridge-expected-addendum-2.md B6)
    ("E01 (Z06) earlier ranges not skipped", "if b < cursor or a > end:", "if a > end:"),
    ("E02 (Z08) period label from the start", 'label = str(dt.date.fromisoformat(p["end"]).year)',
     'label = str(dt.date.fromisoformat(p["start"]).year)'),
    ("E03 (Z09) gap test as an overlap", "gap = any(g0 <= a and b <= g1 for g0, g1 in gaps)",
     "gap = any(a <= g1 and g0 <= b for g0, g1 in gaps)"),
    # was mutant M95; accepted by Anthony 2026-12-01: Windows Path equality already ignores case
    ("E04 (M95) paths compared with case", "return Path(os.path.normcase(str(Path(path).resolve())))",
     "return Path(str(Path(path).resolve()))"),
]


def caught_by_tests(source, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "books_input.py").write_text(source.replace(old, new), encoding="utf-8")
        env = {**os.environ, "BRIDGE_DIR": tmp, "CATEGORIZE_DIR": str(CAT_DIR)}
        p = subprocess.run([sys.executable, "-B", str(TEST), "-f"], capture_output=True, env=env, cwd=TEST.parent)
        return TEST.name if p.returncode else None


def main():
    source = SOURCE.read_text(encoding="utf-8")
    print(f"books_input.py under mutation: {SOURCE}")
    print(f"categorize.py from: {CAT_DIR}")
    base = caught_by_tests(source, "", "")
    print(f"unmutated: {'FAILS (harness fault) in ' + base if base else 'passes'}", flush=True)
    bad = ["unmutated"] if base else []
    for name, old, _ in MUTANTS + EQUIVALENT:
        if source.count(old) != 1:
            bad.append(name)
            print(f"{name}: old text found {source.count(old)} times (harness fault)")
    kinds = [("mutant", m) for m in MUTANTS] + [("equivalent", m) for m in EQUIVALENT]
    first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) == 3 else (1, len(kinds))
    print(f"running {first} to {last} of {len(kinds)}", flush=True)
    caught, survivors, equivalent, not_equivalent = [], [], [], []
    for kind, (name, old, new) in kinds[first - 1:last]:
        if source.count(old) != 1:
            continue
        hit = caught_by_tests(source, old, new)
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
