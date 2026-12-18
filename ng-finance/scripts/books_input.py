"""Books input from bank statements (Step 5.5, job B9, E7): the bridge from ingest and categorise to books.py.

    python books_input.py --client CLIENT.local.md --raw RAW_DIR --code CODE --name NAME --out FILE.json

Rules: evals/books/hand/bridge-expected.md and its addendum (bridge-expected-addendum.md). Reads the client
file's "Categorise register" (own_accounts with code, transfer_pattern, rules) and "Books profile"; loads every
sub-folder of RAW_DIR through its bank profile (folder name = profile name), with the same chunk merge and chain
reorder as ingest; maps each statement to a books profile account through own_accounts; runs the ingest checks
(load_statement.check_account); stops on a failing check or a bank profile flag; gives each row the id
<code>-<YYYYMMDD>-<nn>-<h> (addendum A1); turns reversal pairs and confirmed own-account transfers (check #5)
into row ids; calls categorize.books_categorize; writes the books input of books-expected.md section 1.1
(client_code, client_name, rows) for books.py --profile CLIENT.local.md. Prints counts and coverage only: never
a narration, a name or an account number. Never edits a row; adjustments are books.py's.

Stops, first found printed, exit 3: the books profile stops (B1, B9, B10, as books_profile raises them), then
I1 to I9 in order (bridge-expected.md 1.6). Within an account (books profile order): I4 flags (gap between
files, broken chain, status not COMPLETED, negative amount), I5, I6, I7. Input or usage error: one stderr line,
exit 1. Success: exit 0. Coverage (addendum A4) never stops.

Addendum 2 (bridge-expected-addendum-2.md): a stop prints one more line when the --out file exists (it is from an
earlier run; nothing is written or deleted); --out must end in .json and must not be the client file, be inside
raw, or be an existing file other than a books input for the same client code; files directly in raw, sub-folders
of a bank folder and files the profile's pattern does not match stop I2 (desktop.ini, Thumbs.db and dot names are
ignored); an account with no rows is accepted when its files state zero totals and balances equal to the profile;
register mistakes and dead rules stop I9; any other failure is one input-error line, never a traceback.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd  # noqa: E402

import bank_profiles  # noqa: E402
from books import REASONS as BOOKS_REASONS, text  # noqa: E402
from books_profile import BooksStop, load_books_profile  # noqa: E402
from categorize import books_categorize, find_internal_transfers, merge_rules  # noqa: E402
from client_register import load_register  # noqa: E402
from load_statement import check_account  # noqa: E402

FIRST_LINE = ("Books input from bank statements for the books script: categories from the client's register and four "
              "default rules (bank charges, card purchases, capital or investment words, refunds); no row edited.")
REASONS = {
    "I1": ("the client file has no Categorise register, the register has no own_accounts or transfer_pattern, an "
           "own_accounts item lacks number, name_fragment or code, or two items share a number or a code"),
    "I2": ("a raw sub-folder is not a known bank profile or holds no file of that bank's type, or the raw folder or "
           "a bank folder holds a file or folder the bridge does not read"),
    "I3": ("a statement's account is not in own_accounts, an own_accounts code is not a books profile account, a "
           "books profile account has no statement, or two statements map to one account"),
    "I4": ("the bank profile flagged a row or a file: a status other than COMPLETED, a negative amount, a broken "
           "balance chain, or a gap between date-chunked files"),
    "I5": "a currency other than NGN, an amount that is not a whole number of kobo, or a date-time that does not read",
    "I6": "an ingest check failed",
    "I7": "the first statement's opening balance differs from the account's opening_balance in the books profile",
    "I8": "an own-account transfer candidate is not confirmed, or one row is in two pairs",
    "I9": "the register's rules cannot be applied",
}
# I4 flags, in the order they are checked (header key, label, detail)
FLAGS = (("chunk_boundary_flags", "chunk gap", "the closing balance of one file is not the opening balance of the next"),
         ("chain_broken_flags", "chain broken", "no row starts at the running balance"),
         ("status_flags", "status not COMPLETED", "a row's status is not COMPLETED"),
         ("sign_flags", "negative amount", "a settlement amount is negative"))
ROW_KEYS = ("id", "account", "trans_date", "reference", "remarks", "beneficiary", "source", "debit", "credit",
            "balance", "category", "counterparty", "transfer_pair")
KOBO = Decimal("0.01")
PLUGIN_ROOT = Path(bank_profiles.__file__).resolve().parents[2]
IGNORED = {"desktop.ini", "thumbs.db"}                     # addendum 2 B3, with any name that starts with a dot
NO_ROWS = ("an account with no rows needs files that state zero totals and opening and closing balances equal to "
           "the books profile's opening_balance")
EARLIER = "Output: nothing written; the file at --out is from an earlier run"


class Stop(Exception):
    def __init__(self, code, ref, detail):
        super().__init__(f"{code}: {detail} ({ref})")
        self.code, self.ref, self.detail = code, ref, detail


class InputError(Exception):
    pass


# ---------- client file ----------

def read_register(path):
    try:
        reg = load_register(path)
    except ValueError:
        raise Stop("I1", "register", "no Categorise register block")
    if not isinstance(reg, dict):
        raise Stop("I1", "register", "the register is not a JSON object")
    if not isinstance(reg.get("own_accounts"), list) or not reg["own_accounts"]:
        raise Stop("I1", "register", "no own_accounts list")
    if not isinstance(reg.get("transfer_pattern"), str) or not reg["transfer_pattern"].strip():
        raise Stop("I1", "register", "no transfer_pattern")
    numbers, codes = set(), set()
    for n, item in enumerate(reg["own_accounts"], 1):
        ref = f"own_accounts item {n}"
        if not isinstance(item, dict):
            raise Stop("I1", ref, "not an object")
        for key in ("number", "name_fragment", "code"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise Stop("I1", ref, f"missing {key}")
        if item["number"] in numbers:
            raise Stop("I1", ref, "number used twice")
        if item["code"] in codes:
            raise Stop("I1", ref, "code used twice")
        numbers.add(item["number"])
        codes.add(item["code"])
    return reg


# ---------- statements ----------

def ignored(path):
    return path.name.startswith(".") or path.name.lower() in IGNORED


def count(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def raw_folders(raw):
    """Bank folders of the raw folder, in name order; raises Stop I2 for files directly in it (addendum 2 B3)."""
    entries = [p for p in raw.iterdir() if not ignored(p)]
    loose = [p for p in entries if not p.is_dir()]
    if loose:
        raise Stop("I2", "raw", f"{count(len(loose), 'file')} directly in the raw folder, not in a bank folder")
    return sorted(p for p in entries if p.is_dir())


def load_folder(folder):
    """[(position of first file, header, df, paths, per-file headers)] for one bank folder; raises Stop I2."""
    bank = folder.name
    if bank not in bank_profiles.PROFILES:
        raise Stop("I2", f"raw/{bank}", f"no bank profile '{bank}'")
    prof = bank_profiles.get(bank)
    entries = [p for p in folder.iterdir() if not ignored(p)]
    subs = [p for p in entries if p.is_dir()]
    if subs:
        raise Stop("I2", f"raw/{bank}", f"{count(len(subs), 'sub-folder')} inside the bank folder")
    files = sorted(p for p in folder.glob(prof.FILE_GLOB) if not ignored(p) and p.is_file())
    other = [p for p in entries if p not in files]
    if other:
        raise Stop("I2", f"raw/{bank}", f"{count(len(other), 'file')} that {'is' if len(other) == 1 else 'are'} "
                                        f"not {prof.FILE_GLOB}")
    if not files:
        raise Stop("I2", f"raw/{bank}", f"no {prof.FILE_GLOB} file")
    groups = {}
    for pos, f in enumerate(files, 1):
        try:
            key = prof.account_key(f) if hasattr(prof, "account_key") else f.stem
        except Exception:
            raise InputError(f"input error: raw/{bank} file {pos} cannot be read by the {bank} profile")
        groups.setdefault(key, []).append((pos, f))
    out = []
    for items in groups.values():
        try:
            parsed = [prof.parse_file(f) for _, f in items]
        except Exception:
            raise InputError(f"input error: raw/{bank} file {items[0][0]} cannot be read by the {bank} profile")
        if hasattr(prof, "merge_chunks"):
            header, df = prof.merge_chunks(parsed)
        elif len(parsed) == 1:
            header, df = parsed[0]
        else:
            raise Stop("I3", f"raw/{bank} file {items[0][0]}", "two files for one account and no chunk merge")
        out.append({"bank": bank, "pos": items[0][0], "header": header, "df": df.reset_index(drop=True),
                    "files": [f for _, f in items], "file_headers": [h for h, _ in parsed]})
    return out


def map_statements(statements, reg, profile):
    code_of = {item["number"]: item["code"] for item in reg["own_accounts"]}
    profile_codes = [a["code"] for a in profile["accounts"]]
    by_code = {}
    for s in statements:
        number = str(s["header"].get("account_no", "")).strip()
        if number not in code_of:
            raise Stop("I3", f"raw/{s['bank']} file {s['pos']}", "the statement's account is not in own_accounts")
        code = code_of[number]
        if code in by_code:
            raise Stop("I3", code, "two statements map to this account")
        by_code[code] = s
    for item in reg["own_accounts"]:
        if item["code"] not in profile_codes:
            raise Stop("I3", item["code"], "the own_accounts code is not a books profile account")
    for code in profile_codes:
        if code not in by_code:
            raise Stop("I3", code, "the books profile account has no statement")
    return [(code, by_code[code]) for code in profile_codes]


def kobo(value, code):
    try:
        d = Decimal(str(value))
    except InvalidOperation:
        raise Stop("I5", code, "an amount is not a number")
    if not d.is_finite():
        raise Stop("I5", code, "an amount is not a finite number")
    if d != d.quantize(KOBO):
        raise Stop("I5", code, "an amount is not a whole number of kobo")
    return d.quantize(KOBO)


def stated(value):
    """A stated header amount as an exact Fraction, or None when it is missing or not a finite number."""
    try:
        d = Decimal(str(value))
    except (InvalidOperation, TypeError):
        return None
    return Fraction(d) if value is not None and d.is_finite() else None


def no_rows_ok(s, opening):
    """Addendum 2 B4: every file states zero totals and opening and closing balances equal to the profile."""
    want = Fraction(str(opening))
    for h in s["file_headers"]:
        if stated(h.get("total_debit_stated")) != 0 or stated(h.get("total_credit_stated")) != 0:
            return False
        if stated(h.get("opening_balance")) != want or stated(h.get("closing_balance")) != want:
            return False
    return True


def check_statement(code, s, opening):
    """I4 to I7 for one account; returns (checks, chain ties), checks None for an account with no rows."""
    h, df = s["header"], s["df"]
    for key, label, detail in FLAGS:
        n = len(h.get(key) or [])
        if n:
            raise Stop("I4", f"{code} {label} ({n})", detail)
    currency = str(h.get("currency", "")).strip()
    if currency != "NGN":
        raise Stop("I5", code, f"currency {currency or 'missing'}, not NGN")
    if df.empty:
        if not no_rows_ok(s, opening):
            raise Stop("I6", f"{code} check no_rows", NO_ROWS)
        return None, 0
    if df["trans_date"].isna().any():
        raise Stop("I5", code, "a date-time does not read")
    for col in ("debit", "credit", "balance"):
        for v in df[col]:
            kobo(v, code)
    checks = check_account({"header": h, "df": df, "files": s["files"]}, s["bank"])
    for c in checks:
        if not c["passed"]:
            raise Stop("I6", f"{code} check {c['check']}", "the check did not pass")
    first = next(c for c in checks if c["check"] == "balance_reconciliation")
    derived = kobo(first["opening_balance_derived"], code)
    if Fraction(derived) != Fraction(str(opening)):
        raise Stop("I7", f"{code}: statement {text(Fraction(derived))}, profile {text(Fraction(str(opening)))}",
                   "the first statement's opening balance differs from the books profile")
    return checks, len(h.get("chain_ambiguous_flags") or [])


# ---------- rows ----------

def row_text(when, debit, credit, balance, reference, remarks):
    return "|".join([when, f"{debit:f}", f"{credit:f}", f"{balance:f}", reference, remarks])


def text_of(v):
    return "" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v)


def build_rows(code, df):
    """Rows of one account in chain order, with ids (addendum A1)."""
    rows, per_day = [], {}
    days = [ts.strftime("%Y%m%d") for ts in df["trans_date"]]
    counts = pd.Series(days).value_counts().to_dict()
    for i, r in df.iterrows():
        when = r["trans_date"].strftime("%Y-%m-%d %H:%M:%S")
        debit, credit, balance = (kobo(r[c], code) for c in ("debit", "credit", "balance"))
        reference, remarks = text_of(r.get("reference")), text_of(r.get("remarks"))
        day = days[i]
        per_day[day] = per_day.get(day, 0) + 1
        nn = str(per_day[day]).zfill(2 if counts[day] <= 99 else 3)
        h = hashlib.sha256(row_text(when, debit, credit, balance, reference, remarks).encode("utf-8")).hexdigest()
        rows.append({"id": f"{code}-{day}-{nn}-{h[:8]}", "account": code, "trans_date": when,
                     "reference": reference, "remarks": remarks, "beneficiary": text_of(r.get("beneficiary")),
                     "source": text_of(r.get("source")), "debit": debit, "credit": credit, "balance": balance})
    return rows


def frame(rows):
    return pd.DataFrame({
        "id": [r["id"] for r in rows], "account": [r["account"] for r in rows],
        "trans_date": pd.to_datetime([r["trans_date"] for r in rows]),
        "reference": [r["reference"] for r in rows], "remarks": [r["remarks"] for r in rows],
        "beneficiary": [r["beneficiary"] for r in rows], "source": [r["source"] for r in rows],
        "debit": [float(r["debit"]) for r in rows], "credit": [float(r["credit"]) for r in rows],
    })


def transfer_pairs(accounts, reg):
    """Confirmed pairs as (id_a, id_b); raises Stop I8. accounts: [(code, rows)] in books profile order."""
    own = {item["code"]: item for item in reg["own_accounts"]}
    frames = {code: frame(rows) for code, rows in accounts}
    seen, used = set(), {}
    out = []
    accounts = [(code, rows) for code, rows in accounts if rows]       # an account with no rows has no pair
    for n, (ca, _) in enumerate(accounts):
        for cb, _ in accounts[n + 1:]:
            for x, y in ((ca, cb), (cb, ca)):
                fx, fy = frames[x], frames[y]
                confirmed, ambiguous = find_internal_transfers(fx, fy, own[x], own[y], reg["transfer_pattern"])
                if ambiguous:
                    a = ambiguous[0]
                    detail = ("no counterpart with the same date-time and amount" if "row_b" not in a
                              else "the narrations do not match transfer_pattern")
                    raise Stop("I8", fx.at[a["row_a"], "id"], detail)
                for p in confirmed:
                    pair = (fx.at[p["row_a"], "id"], fy.at[p["row_b"], "id"])
                    key = frozenset(pair)
                    if key in seen:
                        continue
                    for rid in pair:
                        if rid in used:
                            raise Stop("I8", rid, "the row is in two pairs")
                        used[rid] = key
                    seen.add(key)
                    out.append(pair)
    return out


def text_value(v):
    return isinstance(v, str) and v.strip() != ""


def check_register_rules(reg):
    """Addendum 2 B5 steps 1 to 4: rules and category_priority usable, no rule silently dead; raises Stop I9."""
    if "rules" in reg and not isinstance(reg["rules"], list):
        raise Stop("I9", "rules", "rules is not a list")
    if "category_priority" in reg and (not isinstance(reg["category_priority"], list)
                                       or not all(isinstance(x, str) for x in reg["category_priority"])):
        raise Stop("I9", "category_priority", "category_priority is not a list of rule names")
    names = []
    for n, r in enumerate(reg.get("rules", []), 1):
        if not isinstance(r, dict):
            raise Stop("I9", f"rule {n}", "the rule is not an object")
        if not text_value(r.get("name")):
            raise Stop("I9", f"rule {n}", "the rule has no name")
        if r["name"] in names:
            raise Stop("I9", f"rule {n}", f"the name '{r['name']}' is used twice")
        names.append(r["name"])
    rules, priority = merge_rules(reg)
    for name in names:
        r = rules[name]
        if "base" in r:
            if not isinstance(r["base"], str) or r["base"] not in rules:
                raise Stop("I9", name, f"the base '{r['base']}' names no rule")
        else:
            if not text_value(r.get("field")):
                raise Stop("I9", name, "the rule has no field")
            if not text_value(r.get("pattern")):
                raise Stop("I9", name, "the rule has no pattern")
            try:
                re.compile(r["pattern"])
            except re.error:
                raise Stop("I9", name, "the pattern is not a valid regular expression")
        if "exclude" in r and (not isinstance(r["exclude"], list) or not all(isinstance(x, str) for x in r["exclude"])):
            raise Stop("I9", name, "exclude is not a list of rule names")
        if "assign" in r and not isinstance(r["assign"], str):
            raise Stop("I9", name, "assign is not text")
        if r.get("counterparty") is not None and not isinstance(r["counterparty"], str):
            raise Stop("I9", name, "counterparty is not text")
    for p in priority:
        if p not in rules:
            raise Stop("I9", "category_priority", f"'{p}' names no rule")
    for name in names:
        if "assign" in rules[name] and name not in priority:
            raise Stop("I9", name, "the rule assigns a category but is not in category_priority")
    return rules


def categorise(rows, reg, pairs, reversed_ids):
    df = frame(rows)
    df["balance"] = [float(r["balance"]) for r in rows]
    rules = check_register_rules(reg)
    for name, r in rules.items():
        if "field" in r and r["field"] not in df.columns:
            raise Stop("I9", name, f"the rule reads field '{r['field']}', which the rows do not have")
    try:
        out = books_categorize(df, reg, pairs, reversed_ids)
    except ValueError as err:
        m = re.search(r"'([^']*)'", str(err))
        raise Stop("I9", m.group(1) if m else "register", str(err))
    for row, (_, c) in zip(rows, out.iterrows()):
        row["category"] = c["category"]
        row["counterparty"] = None if c["counterparty"] is None or pd.isna(c["counterparty"]) else c["counterparty"]
        row["transfer_pair"] = None if c["transfer_pair"] is None or pd.isna(c["transfer_pair"]) else c["transfer_pair"]
    return rows


# ---------- coverage (addendum A4) ----------

def day_of(value):
    return None if value is None or pd.isna(value) else pd.Timestamp(value).date()


def coverage(code, s, profile):
    """(account line, [Not covered lines])."""
    ranges = [(day_of(h.get("date_range_start")), day_of(h.get("date_range_end"))) for h in s["file_headers"]]
    n = len(ranges)
    if any(a is None or b is None for a, b in ranges):
        if s["df"].empty:
            return f"{code}: range not read ({s['bank']} gives no stated range); no rows; coverage not checked", []
        first, last = (d.date().isoformat() for d in (s["df"]["trans_date"].min(), s["df"]["trans_date"].max()))
        return (f"{code}: range not read ({s['bank']} gives no stated range); rows from {first} to {last}; "
                "coverage not checked"), []
    merged = []
    for a, b in sorted(ranges):
        if merged and a <= merged[-1][1] + dt.timedelta(days=1):
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    gaps = [(p[1] + dt.timedelta(days=1), q[0] - dt.timedelta(days=1)) for p, q in zip(merged, merged[1:])]
    cover = " and ".join(f"{a.isoformat()} to {b.isoformat()}" for a, b in merged)
    line = f"{code}: statements cover {cover} (stated range{'s' if n > 1 else ''} of {n} file{'s' if n > 1 else ''})"
    opened = dt.date.fromisoformat(next(a["opened"] for a in profile["accounts"] if a["code"] == code))
    lines = []
    for p in profile["periods"]:
        start, end = max(dt.date.fromisoformat(p["start"]), opened), dt.date.fromisoformat(p["end"])
        label = str(dt.date.fromisoformat(p["end"]).year)
        cursor = start
        pieces = []
        for a, b in merged:
            if b < cursor or a > end:
                continue
            if a > cursor:
                pieces.append((cursor, a - dt.timedelta(days=1)))
            cursor = max(cursor, b + dt.timedelta(days=1))
        if cursor <= end:
            pieces.append((cursor, end))
        for a, b in pieces:
            gap = any(g0 <= a and b <= g1 for g0, g1 in gaps)
            lines.append(f"Not covered: {code} {a.isoformat()} to {b.isoformat()} (period {label}"
                         f"{', gap between files' if gap else ''})")
    return line, lines


# ---------- output ----------

def num(d):
    return str(int(d)) if d == d.to_integral_value() else f"{d:f}"


def to_json(code, name, rows):
    s = lambda v: json.dumps(v, ensure_ascii=False)  # noqa: E731
    out = ["{", f' "client_code": {s(code)},', f' "client_name": {s(name)},', ' "rows": [']
    for n, r in enumerate(rows):
        out.append("  {")
        items = []
        for k in ROW_KEYS:
            v = r[k]
            items.append(f'   {s(k)}: {num(v) if isinstance(v, Decimal) else s(v)}')
        out.append(",\n".join(items))
        out.append("  }" + ("," if n < len(rows) - 1 else ""))
    out += [" ]", "}"]
    return "\n".join(out) + "\n"


def run(args):
    """Returns (stdout lines without the Wrote line, json text); raises Stop, BooksStop or InputError."""
    profile = load_books_profile(args.client)
    reg = read_register(args.client)
    raw = Path(args.raw)
    statements = []
    for folder in raw_folders(raw):
        statements += load_folder(folder)
    accounts = map_statements(statements, reg, profile)
    opening = {a["code"]: a["opening_balance"] for a in profile["accounts"]}
    summary, cover_lines, not_covered, all_rows, by_code, reversed_ids = [], [], [], [], [], []
    for code, s in accounts:
        checks, ties = check_statement(code, s, opening[code])
        nf = len(s["files"])
        if checks is None:                                   # addendum 2 B4: an account with no rows
            rows = []
            summary.append(f"{code}: 0 rows, {nf} file{'s' if nf > 1 else ''}, no row checks run")
        else:
            rows = build_rows(code, s["df"])
            rev = next(c for c in checks if c["check"] == "reversal_netting")
            for p in rev["pairs"]:
                reversed_ids += [rows[p["base_row"]]["id"], rows[p["rvsl_row"]]["id"]]
            summary.append(f"{code}: {len(rows)} rows, {nf} file{'s' if nf > 1 else ''}, checks passed "
                           f"{sum(c['passed'] for c in checks)} of {len(checks)}, chain ties {ties}")
        line, lines = coverage(code, s, profile)
        cover_lines.append(line)
        not_covered += lines
        by_code.append((code, rows))
        all_rows += rows
    pairs = transfer_pairs(by_code, reg)
    categorise(all_rows, reg, pairs, reversed_ids)
    counts = {}
    for r in all_rows:
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    lines = [FIRST_LINE, f"Accounts: {len(accounts)}. Rows: {len(all_rows)}."] + summary + cover_lines + not_covered
    lines += [f"Reversal pairs netted: {len(reversed_ids) // 2} ({len(reversed_ids)} rows)",
              f"Own-account transfer pairs: {len(pairs)} ({2 * len(pairs)} rows)",
              "Categories: " + ", ".join(f"{k} {counts[k]}" for k in sorted(counts)),
              f"Unsettled rows (uncategorized): {counts.get('uncategorized', 0)}"]
    return lines, to_json(args.code, args.name, all_rows)


def check_args(args):
    for p, what in ((args.client, "--client"), (args.raw, "--raw")):
        if not Path(p).exists():
            raise InputError(f"input error: {what} does not exist: {p}")
    if not Path(args.raw).is_dir():
        raise InputError("input error: --raw is not a folder")
    out = norm(args.out)
    plugin = norm(PLUGIN_ROOT)
    if out == plugin or plugin in out.parents:
        raise InputError("input error: --out is inside the plugin folder")
    if Path(args.out).is_dir():
        raise InputError("input error: --out is a folder, not a file")
    if out == norm(args.client):                             # addendum 2 B2
        raise InputError("input error: --out is the --client file")
    raw = norm(args.raw)
    if out == raw or raw in out.parents:
        raise InputError("input error: --out is inside the --raw folder")
    if not Path(args.out).name.lower().endswith(".json"):
        raise InputError("input error: --out must end in .json")
    if Path(args.out).exists() and not books_input_of(Path(args.out), args.code):
        raise InputError(f"input error: --out already exists and is not a books input for {args.code}")
    try:
        Path(args.client).read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise InputError("input error: --client is not UTF-8")


def norm(path):
    """A resolved path compared without regard to case on Windows (os.path.normcase)."""
    return Path(os.path.normcase(str(Path(path).resolve())))


def books_input_of(path, code):
    """True when the file is a books input (UTF-8 JSON object of exactly client_code, client_name, rows) for code."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        return False
    return (isinstance(data, dict) and set(data) == {"client_code", "client_name", "rows"}
            and isinstance(data["rows"], list) and data["client_code"] == code)


def render_stop(code, ref, detail, out):
    reason = BOOKS_REASONS.get(code) if code.startswith("B") else REASONS[code]
    earlier = f"{EARLIER}\n" if Path(out).exists() else ""      # addendum 2 B1
    return f"Stop: {code}\nReason: {reason}\nRow or input: {ref}\nDetail: {detail}\n{earlier}"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    p = argparse.ArgumentParser(prog="books_input.py", description="Books input from bank statements for books.py "
                                "(categories from the client's register and four default rules; no row edited).")
    for flag in ("--client", "--raw", "--code", "--name", "--out"):
        p.add_argument(flag, required=True)
    try:
        args = p.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as err:
        return 1 if err.code else 0
    try:
        check_args(args)
        lines, body = run(args)
    except InputError as err:
        print(str(err), file=sys.stderr)
        return 1
    except BooksStop as err:
        sys.stdout.write(render_stop(err.code, err.ref, err.reason, args.out))
        return 3
    except Stop as err:
        sys.stdout.write(render_stop(err.code, err.ref, err.detail, args.out))
        return 3
    except Exception as err:                                 # addendum 2 B5: no input ends in a traceback
        print(f"input error: the inputs could not be read ({type(err).__name__})", file=sys.stderr)
        return 1
    try:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8", newline="\n")
    except OSError:
        print(f"input error: --out cannot be written: {args.out}", file=sys.stderr)
        return 1
    sys.stdout.write("\n".join(lines + [f"Wrote {args.out}"]) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
