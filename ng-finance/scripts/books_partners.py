"""Partner allocation and current accounts (Step 5.5, job B4).

    python books_partners.py INPUT.json [--profile CLIENT.local.md] --out DIR

Runs the books as books_report.py does (same stops and exit codes: 3 stopped,
1 input or usage error) and on success writes DIR/partners-report.md and
DIR/partners-report.json, then prints a summary and exits 0; stdout is UTF-8
with LF line ends, as books.py. books.py, books_report.py and their outputs are
not changed. Rules: work/step5.5/review/b4/b4-expected.md sections 1 to 3 and
addendum 3; books-expected.md sections 6 and 16. A company input is an input
error (job B6, work/step5.5/review/b6/company-expected.md 21.5).

Each period's profit is shared by the partners' entries in force on the
period's first day (books.py stop B8 rules out a change inside a period).
Exact values only; every printed figure is money.round_kobo of its own exact
value. Rounding lines are display only and never posted.

Job B8 (work/step5.5/review/b8/b8-expected.md 2): an --out that is a file is an input error before the input is
read, and any other failure to make the folder an input error (books.out_problem, books.make_out).
"""
import argparse
import datetime as dt
import json
import sys
from fractions import Fraction
from pathlib import Path

import books
from books import PL_ACCOUNTS, STATUS_LINE, BooksStop, InputError, money_obj, text
from books_profile import check_profile, load_books_profile, stop
from money import round_kobo

FAMILY = ("family_support", "funds_held_out")
NOT_ALLOCATED = ("F5", "F6")
LAST_LINE = ("Rounding differences are display only and not posted: the ledger keeps exact values, "
             "and no kobo is moved to any partner.")


def X(obj):
    return Fraction(obj["exact"])


def signed(bal):
    return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * X(bal)


def exact_text(x):
    """b4-expected.md rule 10: a decimal up to six places, else a mixed number of naira."""
    x = Fraction(x)
    sign = "-" if x < 0 else ""
    a = abs(x)
    if (a * 10 ** 6).denominator == 1:
        units = int(a * 10 ** 6)
        whole, part = divmod(units, 10 ** 6)
        digits = f"{part:06d}".rstrip("0")
        digits = digits + "0" * (2 - len(digits))
        return f"{sign}{whole:,}.{digits}"
    whole, rest = divmod(a.numerator, a.denominator)
    frac = f"{rest}/{a.denominator}"
    return f"{sign}{whole:,} {frac}" if whole else f"{sign}{frac}"


def shown(x):
    """b4-expected.md rule 10: '<exact>; <printed>' when they differ, else the printed figure."""
    x = Fraction(x)
    return text(x) if round_kobo(x) == x else f"{exact_text(x)}; {text(x)}"


def rounding(total, plus=(), minus=()):
    """Printed total less the printed parts (books-expected.md section 6), or None."""
    parts = sum((round_kobo(p) for p in plus), Fraction(0)) - sum((round_kobo(m) for m in minus), Fraction(0))
    diff = round_kobo(total) - parts
    return diff or None


def opt_money(x):
    return None if x is None else money_obj(x)


def partner_order(profile):
    order = []
    for p in profile["partners"]:
        if p["code"] not in order:
            order.append(p["code"])
    return order


def report(data, profile, result):
    order = partner_order(profile)
    num = {code: n for n, code in enumerate(order, 1)}
    current = {code: f"32{num[code]}0" for code in order}
    drawings = {f"33{num[code]}0": code for code in order}
    entries = books.partner_entries(profile)
    posted, _ = books.apply_adjustments(data["rows"], profile)
    category = {r["id"]: r["category"] for r in posted}

    agreement = [{"partner": p["code"], "share": str(e["share"]), "from": p["from"], "to": p["to"],
                  "supplied_by": p["supplied_by"], "date": p["date"]} for p, e in zip(profile["partners"], entries)]
    periods, accounts = [], {code: [] for code in order}
    for p in result["periods"]:
        start = dt.date.fromisoformat(p["start"])
        tb = {x["account"]: signed(x["balance"]) for x in p["trial_balance"]}
        profit = -sum((tb.get(acc, Fraction(0)) for acc in PL_ACCOUNTS), Fraction(0))
        force = books.in_force(entries, start)
        shares = {e["code"]: e["share"] for e in force}
        parts = {code: profit * shares[code] for code in order if code in shares}
        diff = rounding(profit, parts.values())
        periods.append({
            "period": p["period"], "start": p["start"], "end": p["end"], "profit": money_obj(profit),
            "in_force": [{"partner": e["code"], "share": str(e["share"]), "from": e["from"].isoformat(),
                          "to": None if e["to"] is None else e["to"].isoformat()} for e in force],
            "allocation": [{"partner": code, "share": str(shares[code]) if code in shares else None,
                            "amount": opt_money(parts.get(code))} for code in order],
            "printed_parts_sum": text(sum((round_kobo(v) for v in parts.values()), Fraction(0))),
            "rounding_difference": opt_money(diff),
            "not_allocated": [f for f in p["flags"] if f["code"] in NOT_ALLOCATED]})

        opening = {x["account"]: -signed(x["opening"]) for x in p["ledgers"]}
        drawn = {code: Fraction(0) for code in order}
        family = {code: Fraction(0) for code in order}
        family_rows = {code: [] for code in order}
        for entry in p["journal"]:
            if entry["entry"].startswith("C"):
                continue
            for line in entry["lines"]:
                code = drawings.get(line["account"])
                if code is None:
                    continue
                v = (X(line["dr"]) if line["dr"] else 0) - (X(line["cr"]) if line["cr"] else 0)
                drawn[code] += v
                if category.get(entry["rows"][0]) in FAMILY:     # one-row entries; a pair is never family
                    family[code] += v
                    family_rows[code].append(entry["rows"][0])
        for code in order:
            o = opening.get(current[code], Fraction(0))
            s = parts.get(code)
            share_v = s or Fraction(0)
            closing = o + share_v - drawn[code]
            accounts[code].append({
                "partner": code, "period": p["period"], "opening": money_obj(o), "share": opt_money(s),
                "drawings": money_obj(drawn[code]), "family_support": money_obj(family[code]),
                "family_support_rows": family_rows[code], "closing": money_obj(closing),
                "rounding_difference": opt_money(rounding(closing, (o, share_v), (drawn[code],)))})
    return {"status_line": STATUS_LINE, "client_code": data.get("client_code"), "agreement": agreement,
            "periods": periods, "current_accounts": [a for code in order for a in accounts[code]]}


# ---------- markdown ----------

def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def cell(obj):
    return "not in force" if obj is None else shown(X(obj))


def diff_cell(obj):
    return "none" if obj is None else obj["text"]


def markdown(rep):
    order = [a["partner"] for a in rep["periods"][0]["allocation"]] if rep["periods"] else []
    md = [STATUS_LINE, "", "# Partner allocation and current accounts", "", f"Client: {rep['client_code']}", "",
          "## Partnership agreement as supplied", ""]
    md += table(["Partner", "Share", "From", "To", "Supplied by", "Date"],
                [[a["partner"], a["share"], a["from"], a["to"] or "open", a["supplied_by"], a["date"]]
                 for a in rep["agreement"]])
    md += ["", "## Profit shares", ""]
    md += table(["Period", "Start", "End", "Profit", "Shares in force"] + order + ["Printed parts sum",
                                                                                  "Rounding difference"],
                [[p["period"], p["start"], p["end"], p["profit"]["text"],
                  ", ".join(f"{e['partner']} {e['share']}" for e in p["in_force"])]
                 + [cell(a["amount"]) for a in p["allocation"]]
                 + [p["printed_parts_sum"], diff_cell(p["rounding_difference"])] for p in rep["periods"]])
    md += ["", "## Current accounts", ""]

    def family(a):
        if X(a["family_support"]) == 0:
            return "none"
        return f"{shown(X(a['family_support']))} ({', '.join(a['family_support_rows'])})"
    md += table(["Partner", "Period", "Opening", "Share", "Drawings", "Of which family support", "Closing",
                 "Rounding difference"],
                [[a["partner"], a["period"], cell(a["opening"]), cell(a["share"]), cell(a["drawings"]), family(a),
                  cell(a["closing"]), diff_cell(a["rounding_difference"])] for a in rep["current_accounts"]])
    md += ["", "## Not allocated to partners", ""]
    notes = []
    for p in rep["periods"]:
        notes += [[p["period"], f"{f['code']}: {f['text']}"] for f in p["not_allocated"]] or [[p["period"], "none"]]
    md += table(["Period", "Note"], notes)
    md += ["", LAST_LINE]
    return "\n".join(md) + "\n"


def summary(rep):
    order = [a["partner"] for a in rep["periods"][0]["allocation"]] if rep["periods"] else []
    profit_lines = sum(1 for p in rep["periods"] if p["rounding_difference"] is not None)
    account_lines = sum(1 for a in rep["current_accounts"] if a["rounding_difference"] is not None)
    return (f"Partners: {', '.join(order)}. Periods: {len(rep['periods'])}. Rounding lines: {profit_lines} in "
            f"profit shares, {account_lines} in current accounts.")


# ---------- command line ----------

def run(data, profile_path=None):
    """Returns (books result, report); raises BooksStop or InputError as books.run does."""
    if profile_path is not None:
        profile = load_books_profile(profile_path)
    elif "books_profile" not in data:
        stop("B1", "books profile missing", "books_profile")
    else:
        profile = data["books_profile"]
        check_profile(profile)
    books.check_supported(profile)
    entity = profile["entity"]["value"]
    if entity != "partnership":                              # company-expected.md 21.5 (job B6)
        raise InputError(f"input error: entity {entity}: the partner report is for a partnership")
    result = books.build(data, profile)
    return result, report(data, profile, result)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    p = argparse.ArgumentParser(prog="books_partners.py", description="Partner allocation and current accounts "
                                "(a bookkeeping record for the accountant; not audited accounts, not tax advice).")
    p.add_argument("input")
    p.add_argument("--profile", default=None)
    p.add_argument("--out", required=True)
    try:
        args = p.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as err:
        return 1 if err.code else 0
    problem = books.out_problem(args.out)                    # B8: before the input is read
    if problem:
        print(problem, file=sys.stderr)
        return 1
    try:
        data = books.load_input(args.input, args.profile)
    except InputError as err:
        print(str(err), file=sys.stderr)
        return 1
    except (OSError, ValueError) as err:
        print(f"input error: {err}", file=sys.stderr)
        return 1
    try:
        _, rep = run(data, args.profile)
    except BooksStop as err:
        sys.stdout.write(books.render_stop(err))
        return 3
    except InputError as err:
        print(str(err), file=sys.stderr)
        return 1
    out = Path(args.out)
    try:                                                     # B8: any other failure to make the folder
        out.mkdir(parents=True, exist_ok=True)
    except OSError:
        print(f"input error: --out cannot be made a folder: {args.out}", file=sys.stderr)
        return 1
    md_path, json_path = out / "partners-report.md", out / "partners-report.json"
    md_path.write_bytes(markdown(rep).encode("utf-8"))
    json_path.write_bytes((json.dumps(rep, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(STATUS_LINE)
    print(f"Wrote {md_path}")
    print(f"Wrote {json_path}")
    print(summary(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
