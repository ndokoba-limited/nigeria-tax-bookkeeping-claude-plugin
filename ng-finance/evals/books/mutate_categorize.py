"""Mutation check for categorize.py (Step 5.5, job B8; Anthony's ruling 13 of 2026-11-30: B1 ran none).

Each mutant is one exact text change to categorize.py (the old text occurs exactly once), written to a temporary
folder and run against test_categorize_baseline.py, test_categorize_books.py and test_categorize_b8.py with
CATEGORIZE_DIR set to that folder and unittest's -f. A mutant is caught when either file fails. categorize.py is never changed. At least
one mutant sits in each of its nine functions. EQUIVALENT lists accepted equivalents, each must survive.

    python -B -u mutate_categorize.py [FIRST LAST]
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
# B9: a review copy of categorize.py beside this file is the one under mutation until it is placed
SOURCE = HERE / "categorize.py" if (HERE / "categorize.py").is_file() else SCRIPTS / "categorize.py"
NAMES = ["test_categorize_baseline.py", "test_categorize_books.py", "test_categorize_b8.py", "test_categorize_b9.py"]
# test files of the job in progress (B9: test_categorize_b9.py) sit beside this file until they are placed
TESTS = [EVALS / n if (EVALS / n).is_file() else HERE / n for n in NAMES]

MUTANTS = [
    # merge_rules
    ("C01 register rule replaces the default", "rules[r[\"name\"]] = {**rules.get(r[\"name\"], {}), **r}",
     "rules[r[\"name\"]] = dict(r)"),
    ("C02 default priority ignored", 'priority = register.get("category_priority", DEFAULT_PRIORITY)',
     'priority = register.get("category_priority", [])'),
    # _evaluate and mask
    ("C03 cycle not detected", "        if name in visiting:\n            raise ValueError",
     "        if False:\n            raise ValueError"),
    ("C04 base mask not copied", 'm = mask(r["base"]).copy()', 'm = mask(r["base"])'),
    ("C05 case-sensitive match", "str.contains(r[\"pattern\"], case=False, regex=True)",
     "str.contains(r[\"pattern\"], case=True, regex=True)"),
    ("C06 exclude ignored", "                m &= ~mask(ex)", "                pass"),
    ("C07 unknown exclude raises", "            if ex in rules:\n                m &= ~mask(ex)",
     "            if True:\n                m &= ~mask(ex)"),
    ("C08 nan as text", '.fillna("").astype(str)', ".astype(str)"),
    # categorize
    ("C09 helper rule assigned", 'if rules.get(name, {}).get("category", True) and name in masks:\n            cat[masks[name]] = rules[name].get("assign", name)',
     'if name in masks:\n            cat[masks[name]] = rules[name].get("assign", name)'),
    ("C10 assign ignored", 'cat[masks[name]] = rules[name].get("assign", name)', "cat[masks[name]] = name"),
    ("C11 reversal not applied", '        cat[rev] = "reversed_no_effect"', "        pass"),
    ("C12 reversal mask not kept", '        masks["reversed_no_effect"] = pd.Series(rev, index=df.index)', "        pass"),
    # books_categorize and locate
    ("C13 unknown assign accepted", "if target is not None and target not in ASSIGNABLE:", "if False:"),
    ("C14 family rule without code accepted", 'if target == "family" and not r.get("counterparty"):', "if False:"),
    ("C15 counterparty not set", '            party[m] = rules[name].get("counterparty")', "            pass"),
    ("C16 unknown row id accepted", "        if row_id not in index_of:\n            raise ValueError",
     "        if False:\n            raise ValueError"),
    ("C17 pairs not in date order", 'key=lambda p: min((df.at[i, "trans_date"], df.at[i, "id"]) for i in p))',
     'key=lambda p: max((df.at[i, "trans_date"], df.at[i, "id"]) for i in p))'),
    ("C18 pair ids from 0", "for n, idxs in enumerate(ordered, 1):", "for n, idxs in enumerate(ordered):"),
    ("C19 pair keeps counterparty", 'cat[i], party[i], pair[i] = "own_account_transfer", None, f"T{n}"',
     'cat[i], pair[i] = "own_account_transfer", f"T{n}"'),
    ("C20 reversal keeps pair id", 'cat[i], party[i], pair[i] = "reversed_no_effect", None, None',
     'cat[i], party[i] = "reversed_no_effect", None'),
    ("C21 credit not held", "            held[code] = held.get(code, Decimal(0)) + credit", "            pass"),
    ("C22 held at nil still held out", "elif held.get(code, Decimal(0)) > 0:", "elif held.get(code, Decimal(0)) >= 0:"),
    ("C23 held not reduced", "            held[code] -= min(debit, held[code])", "            pass"),
    ("C24 family order by id only", 'for i in sorted(family, key=lambda i: (df.at[i, "trans_date"], df.at[i, "id"])):',
     'for i in sorted(family, key=lambda i: df.at[i, "id"]):'),
    # breakdown
    ("C25 breakdown count", 'txns=("category", "size")', 'txns=("category", "nunique")'),
    ("C26 breakdown rounding", 'round(v["debit"], 2)', 'round(v["debit"], 0)'),
    # find_internal_transfers and refers
    ("C27 number in source ignored", '((df["source"] == other["number"]) | (df["beneficiary"] == other["number"])',
     '((df["beneficiary"] == other["number"])'),
    ("C28 name in remarks ignored", '                | df["remarks"].str.contains(frag, case=False, na=False))',
     "                )"),
    ("C29 time not matched", '(cb["trans_date"] == ra["trans_date"]) & ', ""),
    ("C30 tolerance widened", "(cb[\"debit\"] + cb[\"credit\"] - amt).abs() <= tol", "(cb[\"debit\"] + cb[\"credit\"] - amt).abs() <= tol + 1"),
    ("C31 narration not checked", "if pd.Series([text]).str.contains(transfer_pattern, case=False, regex=True).iloc[0]:",
     "if True:"),
    ("C32 no counterpart not listed", '            ambiguous.append({"row_a": int(ia), "reason": "no counterpart with same time and amount"})',
     "            pass"),
    # B9 (categorize-rules-expected.md): the assignable B6 and B7 categories and the "side" key
    ("C33 share_capital not assignable", '"gift_given", "share_capital"}', '"gift_given"}'),
    ("C34 capital_introduced not assignable", '{"capital_introduced", "partnership_drawing",', '{"partnership_drawing",'),
    ("C35 partnership_drawing not assignable", '"partnership_drawing", "dividend_received",', '"dividend_received",'),
    ("C36 dividend_received not assignable", '"dividend_received", "gift_given",', '"gift_given",'),
    ("C37 gift_given not assignable", '"gift_given", "share_capital"}', '"share_capital"}'),
    ("C38 side ignored", '        if "side" in r:', "        if False:"),
    ("C39 bad side accepted", 'if r["side"] not in SIDES:', "if False:"),
    ("C40 side mask takes zero", 'm &= df[r["side"]] > 0', 'm &= df[r["side"]] >= 0'),
    ("C41 side reversed", 'm &= df[r["side"]] > 0', 'm &= df["debit" if r["side"] == "credit" else "credit"] > 0'),
    ("C42 side both allowed", 'SIDES = ("credit", "debit")', 'SIDES = ("credit", "debit", "both")'),
    ("C43 side message changed", "has side '{r['side']}'; use credit or debit", "has side '{r['side']}'"),
]

EQUIVALENT = [
]


def caught_by_tests(source, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "categorize.py").write_text(source.replace(old, new), encoding="utf-8")
        env = {**os.environ, "CATEGORIZE_DIR": tmp}
        for t in TESTS:
            if subprocess.run([sys.executable, "-B", str(t), "-f"], capture_output=True, env=env,
                              cwd=t.parent).returncode:
                return t.name
        return None


def main():
    source = SOURCE.read_text(encoding="utf-8")
    print(f"categorize.py under mutation: {SOURCE}")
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
