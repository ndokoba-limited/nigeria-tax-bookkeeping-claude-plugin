"""Books outputs (Step 5.5, job B3): cash book, customer and supplier ledgers
with the unassigned lists, profit and loss, statement of financial position,
monthly cash flow (lender view), the per-period hand-off for the accountant
and the "Transactions needing clarification" list.

    python books_report.py INPUT.json [--profile CLIENT.local.md] --out DIR

Runs books.run (same stops and exit codes: 3 stopped, 1 input or usage
error) and on success writes DIR/books-report.md and DIR/books-report.json,
then prints a summary and exits 0; stdout is UTF-8 with LF line ends, as
books.py (b3-expected-addendum-2.md, B3b). books.py and its stdout are not
changed. Rules: work/step5.5/review/b3/b3-expected.md sections 1 and 2;
books-expected.md sections 3.1, 6 and 9 to 19; clarification-expected.md and
its r1. Exact values only; figures are rounded to the kobo only when printed.

Job B6 (work/step5.5/review/b6/company-expected.md sections 13, 17 to 19 and
its addendum G1): for a company, each director's loan account is one line on
the side of its balance ("Owed by director <code>" after the banks, or
"Director's loan account <code>" under liabilities), equity is share capital,
gifts, 3160 and the retained result, the cash flow has the columns Share
capital, Director in and Director out in place of Drawings, and the hand-off
has no partner columns. Partnership output is unchanged.

Job B7 (work/step5.5/review/b7/individual-expected.md sections 14, 15, 19 and
20, and its addendum): for an individual, each partnership's 1600 sub-ledger
is one line on the side of its balance, equity is gifts, 3160, family support
received and the owner's capital account, each period gains "income_by_source"
(the business profit, each partnership share, each dividend payer, the total
and the receipts that are not income), the cash flow has the individual
columns, and the hand-off gives the sources in columns. N entries (partnership
shares, no bank row) are skipped by the cash flow, as C entries are.
Partnership and company output is unchanged.

Job B8 (work/step5.5/review/b8/b8-expected.md 2 and its addendum H2): an --out that is a file is an input error
before the input is read, and any other failure to make the folder an input error; each bank narration in the
clarification tables is printed with a pipe as \\| and each line break as a space (the JSON keeps the raw text).
"""
import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

import books
from books import CHART, PL_ACCOUNTS, STATUS_LINE, SUPPLIER_CATEGORIES, BooksStop, InputError, ex, money_obj, text
from books_profile import check_profile, load_books_profile, stop
from books_profile import LINE_BREAKS                       # B8: b8-expected-addendum.md H2
from money import round_kobo

INCOME = ("4000", "4100")
OPERATING = {"5000", "6100", "6200", "6300", "6400", "6500", "6600", "6900"}
CASH_IN = ("Opening", "Sales", "Other", "Held in", "Gifts", "Loans in", "Unsettled in")
CASH_OUT = ("Operating", "Interest", "Assets", "Principal", "Opening creditors", "Held out", "Drawings",
            "Unsettled out")
COLUMNS = CASH_IN + CASH_OUT
COMPANY_IN = ("Opening", "Sales", "Other", "Held in", "Gifts", "Share capital", "Director in", "Loans in",
              "Unsettled in")                                # company-expected.md section 17
COMPANY_OUT = ("Operating", "Interest", "Assets", "Principal", "Opening creditors", "Held out", "Director out",
               "Unsettled out")
IND_IN = ("Opening", "Sales", "Other", "Dividends", "Partnership drawings", "Held in", "Gifts", "Family support in",
          "Capital introduced", "Loans in", "Unsettled in")    # individual-expected.md section 19
IND_OUT = ("Operating", "Interest", "Assets", "Principal", "Opening creditors", "Held out", "Drawings", "Unsettled out")
NOT_INCOME = (("Capital introduced", "Capital introduced"), ("Loans received", "Loans in"),
              ("Gifts received", "Gifts"), ("Family support received", "Family support in"),
              ("Cash drawn from partnerships", "Partnership drawings"), ("Funds held for others received", "Held in"),
              ("Unsettled receipts (suspense)", "Unsettled in"))   # individual-expected.md section 14
BUSINESS = "Business (trade): cash-basis profit"
ROUNDING = "Rounding difference (display only, not posted)"


def X(obj):
    return Fraction(obj["exact"])


def signed(bal):
    return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * X(bal)


def lines_of(entry):
    return [(l["account"], X(l["dr"]) if l["dr"] else Fraction(0), X(l["cr"]) if l["cr"] else Fraction(0))
            for l in entry["lines"]]


def rounding(total, parts):
    """books-expected.md section 6: printed total less the sum of the printed parts, or None."""
    diff = round_kobo(total) - sum((round_kobo(p) for p in parts), Fraction(0))
    return diff or None


class Context:
    """What the statements need beyond the books result."""

    def __init__(self, data, profile, result):
        self.data, self.profile, self.result = data, profile, result
        self.cps = {c["code"]: c for c in profile["counterparties"]}
        self.order = [c["code"] for c in profile["counterparties"]]
        self.banks = {a["ledger"]: a["code"] for a in profile["accounts"]}
        posted, self.adjusted = books.apply_adjustments(data["rows"], profile)
        self.rows = {r["id"]: r for r in posted}
        self.original = {r["id"]: r for r in data["rows"]}
        self.loans = books.check_loans(posted, profile)
        self.loan_ledgers = {loan["ledger"] for loan in profile["loans"]}
        self.debts = books.debts(profile)
        self.debt_ledgers = {d["ledger"] for d in self.debts if self.cps[d["counterparty"]]["role"] == "lender"}
        self.position = books.has_opening(profile)
        partners = []
        for p in profile.get("partners", []):
            if p["code"] not in partners:
                partners.append(p["code"])
        self.partners = partners
        self.current = {code: f"32{n}0" for n, code in enumerate(partners, 1)}
        self.drawings = {f"33{n}0" for n, _ in enumerate(partners, 1)}
        self.company = profile["entity"]["value"] == "company"
        self.directors = [d["code"] for d in profile.get("directors", [])]
        if self.company:                                     # the accounts that take a family excess
            self.drawings = {f"2700:{code}" for code in self.directors}
        self.cash_in, self.cash_out = (COMPANY_IN, COMPANY_OUT) if self.company else (CASH_IN, CASH_OUT)
        self.individual = profile["entity"]["value"] == "individual"
        self.partnerships = [c["code"] for c in profile["counterparties"] if c["role"] == "partnership"]
        if self.individual:                                  # B7: the account that takes a family excess
            self.drawings = {"3300"}
            self.cash_in, self.cash_out = IND_IN, IND_OUT
        self.columns = self.cash_in + self.cash_out
        self.commencement = profile["commencement_date"]["value"]
        self.o_dates = [when for when, _ in books.opening_entries(profile, self.cps)]

    def o_entry_dates(self, period):
        """{O entry name: date} for the period: books.build numbers its O entries in date order."""
        start, end = books.day(period["start"]), books.day(period["end"])
        dates = [d for d in self.o_dates if start <= d <= end]
        names = [e["entry"] for e in period["journal"] if e["entry"].startswith("O")]
        assert len(names) == len(dates), (names, dates)
        return dict(zip(names, dates))

    def in_period(self, period):
        start, end = period["start"], period["end"]
        return sorted((r for r in self.rows.values() if start <= r["trans_date"][:10] <= end),
                      key=lambda r: (r["trans_date"], r["id"]))


# ---------- the statements of one period ----------

def cash_book(ctx, period):
    o_dates = ctx.o_entry_dates(period)
    led_open = {x["account"]: signed(x["opening"]) for x in period["ledgers"]}
    out = []
    for ledger, code in ctx.banks.items():
        opening = led_open.get(ledger, Fraction(0))
        lines_out = []
        for e in period["journal"]:
            lines = lines_of(e)
            mine = [(acc, dr, cr) for acc, dr, cr in lines if acc == ledger]
            if not mine or e["entry"][0] == "C":
                continue
            _, dr, cr = mine[0]
            if e["entry"].startswith("O"):
                when = o_dates[e["entry"]].isoformat()
                if when == period["start"]:
                    opening += dr - cr
                    continue
                lines_out.append({"row": e["entry"], "date": when, "contra": ["3160"],
                                  "receipt": dr, "payment": cr})
                continue
            row = next(ctx.rows[r] for r in e["rows"] if ctx.rows[r]["account"] == code)
            contra = [acc for acc, _, _ in lines if acc != ledger]
            lines_out.append({"row": row["id"], "date": row["trans_date"][:10], "contra": contra,
                              "receipt": dr, "payment": cr})
        bal = opening
        rows = []
        for x in lines_out:
            bal += x["receipt"] - x["payment"]
            rows.append({**x, "receipt": money_obj(x["receipt"]) if x["receipt"] else None,
                         "payment": money_obj(x["payment"]) if x["payment"] else None, "balance": money_obj(bal)})
        out.append({"account": code, "ledger": ledger, "opening": money_obj(opening), "rows": rows,
                    "receipts": money_obj(sum((x["receipt"] for x in lines_out), Fraction(0))),
                    "payments": money_obj(sum((x["payment"] for x in lines_out), Fraction(0))),
                    "closing": money_obj(bal)})
    return out


def ledgers(ctx, period):
    rows = ctx.in_period(period)
    customers, suppliers = {}, {}
    unassigned_in, unassigned_out = [], []
    for r in rows:
        cp, cat = r["counterparty"], r["category"]
        role = ctx.cps[cp]["role"] if cp in ctx.cps else None
        credit, debit = ex(r["credit"]), ex(r["debit"])
        if credit > 0 and role == "customer":
            customers.setdefault(cp, []).append((r, credit))
        if credit > 0 and cat == "customer_income" and cp is None:
            unassigned_in.append((r, credit))
        if (debit > 0 and role == "supplier"
                and (cat in SUPPLIER_CATEGORIES or cat == "fixed_asset_purchase")):
            suppliers.setdefault(cp, []).append((r, debit))
        if debit > 0 and cat == "purchases" and cp is None:
            unassigned_out.append((r, debit))

    def group(found):
        return [{"code": code, "rows": [{"row": r["id"], "amount": money_obj(v), "category": r["category"]}
                                        for r, v in found[code]],
                 "total": money_obj(sum((v for _, v in found[code]), Fraction(0)))}
                for code in ctx.order if code in found]

    def flat(found):
        return [{"row": r["id"], "amount": money_obj(v), "category": r["category"]} for r, v in found]
    return group(customers), flat(unassigned_in), group(suppliers), flat(unassigned_out)


def profit_and_loss(period):
    tb = {x["account"]: signed(x["balance"]) for x in period["trial_balance"]}
    lines, income, expenses = [], Fraction(0), Fraction(0)
    for acc in PL_ACCOUNTS:
        v = -tb.get(acc, Fraction(0)) if acc in INCOME else tb.get(acc, Fraction(0))
        lines.append({"account": acc, "name": CHART[acc], "amount": money_obj(v)})
        if acc in INCOME:
            income += v
        else:
            expenses += v
    return {"lines": lines, "total_income": money_obj(income), "total_expenses": money_obj(expenses),
            "profit": money_obj(income - expenses)}, income - expenses


def financial_position(ctx, period):
    closing = {x["account"]: signed(x["closing"]) for x in period["ledgers"]}

    def bal(acc):
        if acc in ("2200", "2500", "2600"):
            return sum((v for a, v in closing.items() if a.startswith(acc + ":")), Fraction(0))
        return closing.get(acc, Fraction(0))
    assets = [("1500", "Fixed assets at cost", bal("1500"))]
    assets += [(ledger, code, bal(ledger)) for ledger, code in ctx.banks.items()]
    owed = [(f"2700:{c}", c, bal(f"2700:{c}")) for c in ctx.directors]   # addendum G1: by the side of the balance
    assets += [(acc, f"Owed by director {c}", v) for acc, c, v in owed if v > 0]
    held = [(f"1600:{c}", c, bal(f"1600:{c}")) for c in ctx.partnerships]   # B7: by the side of the balance
    assets += [(acc, f"Partnership {c}: share not yet drawn", v) for acc, c, v in held if v >= 0]
    liabilities = [(loan["ledger"], f"Loan {loan['id']} ({loan['lender']})", -bal(loan["ledger"]))
                   for loan in ctx.profile["loans"]]
    if ctx.position:
        liabilities += [(d["ledger"], f"Opening debt {d['id']} ({d['counterparty']})", -bal(d["ledger"]))
                        for d in ctx.debts if ctx.cps[d["counterparty"]]["role"] == "lender"]
    liabilities += [("2200", "Funds held for others", -bal("2200")), ("2300", "Suspense", -bal("2300")),
                    ("2400", "Reversals clearing", -bal("2400"))]
    if ctx.position:
        liabilities += [("2500", "Opening creditors", -bal("2500")),
                        ("2600", "Repaid, opening balance not supplied", -bal("2600"))]
    liabilities += [(acc, f"Director's loan account {c}", -v) for acc, c, v in owed if v <= 0]
    liabilities += [(acc, f"Partnership {c}: drawn ahead of share", -v) for acc, c, v in held if v < 0]
    equity = [("3010", "Share capital", -bal("3010"))] if ctx.company else []
    equity += [("3150", "Gifts received", -bal("3150"))]
    if ctx.position:
        equity.append(("3160", "Opening balance, not yet attributed", -bal("3160")))
    equity += [(ctx.current[c], f"{c} current account", -bal(ctx.current[c])) for c in ctx.partners]
    if ctx.individual:                                       # individual-expected.md section 15
        equity += [("3170", "Family support received", -bal("3170")), ("3200", "Owner's capital account", -bal("3200"))]
    if ctx.company:
        equity.append(("3800", "Retained result", -bal("3800")))
    total_assets = sum((v for _, _, v in assets), Fraction(0))
    total_liabilities = sum((v for _, _, v in liabilities), Fraction(0))
    total_equity = sum((v for _, _, v in equity), Fraction(0))

    def objs(items):
        return [{"account": acc, "name": name, "amount": money_obj(v)} for acc, name, v in items]
    diff = rounding(total_equity, [v for _, _, v in equity])
    return {"assets": objs(assets), "total_assets": money_obj(total_assets),
            "liabilities": objs(liabilities), "total_liabilities": money_obj(total_liabilities),
            "net_assets": money_obj(total_assets - total_liabilities),
            "equity": objs(equity), "rounding_difference": None if diff is None else money_obj(diff),
            "total_equity": money_obj(total_equity)}


def cash_column(ctx, acc, dr, cr):
    """b3-expected.md 2.5: the column a non-bank line of a bank-row entry counts in, or None (left out)."""
    if acc == "4000":
        return "Sales"
    if acc == "4100":
        return "Other"
    if acc.startswith("2200:"):
        return "Held in" if cr > dr else "Held out"
    if acc == "3150":
        return "Gifts"
    if acc == "3010":
        return "Share capital"
    if acc.startswith("2700:"):
        return "Director in" if cr > dr else "Director out"
    if acc in ctx.loan_ledgers:
        return "Loans in" if cr > dr else "Principal"
    if acc in ctx.debt_ledgers:
        return "Principal"
    if acc.startswith("2600:"):
        return "Principal" if ctx.cps[acc[5:]]["role"] == "lender" else "Opening creditors"
    if acc.startswith("2500:"):
        return "Opening creditors"
    if acc == "2300":
        return "Unsettled in" if cr > dr else "Unsettled out"
    if acc in OPERATING:
        return "Operating"
    if acc == "6800":
        return "Interest"
    if acc == "1500":
        return "Assets"
    if acc == "4300":                                        # individual-expected.md section 19
        return "Dividends"
    if acc.startswith("1600:") and cr > dr:
        return "Partnership drawings"
    if acc == "3170":
        return "Family support in"
    if acc == "3100":
        return "Capital introduced"
    if acc in ctx.drawings:
        return "Drawings"
    if acc == "2400":
        return None
    raise AssertionError(f"no cash-flow column for account {acc}")


def cash_flow(ctx, period, opening_cash):
    CASH_IN, CASH_OUT, COLUMNS = ctx.cash_in, ctx.cash_out, ctx.columns   # noqa: N806  the entity's columns (B6)
    o_dates = ctx.o_entry_dates(period)
    months = {}
    for e in period["journal"]:
        kind = e["entry"][0]
        if kind == "C" or kind == "N":                       # N: a partnership share, no bank line (B7)
            continue
        lines = lines_of(e)
        if kind == "O":
            month = o_dates[e["entry"]].isoformat()[:7]
            col = months.setdefault(month, {c: Fraction(0) for c in COLUMNS})
            col["Opening"] += sum((dr - cr for acc, dr, cr in lines if acc in ctx.banks), Fraction(0))
            continue
        month = ctx.rows[e["rows"][0]]["trans_date"][:7]
        col = months.setdefault(month, {c: Fraction(0) for c in COLUMNS})
        for acc, dr, cr in lines:
            if acc in ctx.banks:
                continue
            name = cash_column(ctx, acc, dr, cr)
            if name is None:
                continue
            col[name] += (cr - dr) if name in CASH_IN else (dr - cr)
    out, cash = [], opening_cash
    total = {c: Fraction(0) for c in COLUMNS}
    for month in sorted(months):
        col = months[month]
        if not any(col.values()):
            continue
        net = sum(col[c] for c in CASH_IN) - sum(col[c] for c in CASH_OUT)
        cash += net
        for c in COLUMNS:
            total[c] += col[c]
        out.append({"month": month, **{c: money_obj(col[c]) for c in COLUMNS}, "Net": money_obj(net),
                    "Closing cash": money_obj(cash)})
    net = sum(total[c] for c in CASH_IN) - sum(total[c] for c in CASH_OUT)
    return {"months": out, "total": {c: money_obj(total[c]) for c in COLUMNS} | {
        "Net": money_obj(net), "Closing cash": money_obj(cash)}}, cash


# ---------- run level ----------

def handoff(ctx, period, profit):
    shares = {code: Fraction(s) for code, s in period["shares"].items()}
    parts = {code: profit * shares[code] for code in ctx.partners if code in shares}
    diff = rounding(profit, list(parts.values()))
    if ctx.company:                                          # company-expected.md section 18: no shares
        diff = None
    if ctx.individual:                                       # individual-expected-addendum-3.md R10.2
        diff = None
    return {"period": period["period"], "start": period["start"], "end": period["end"],
            "profit": money_obj(profit), "shares": {code: money_obj(v) for code, v in parts.items()},
            "rounding_difference": None if diff is None else money_obj(diff)}


def clarifications(ctx, suspense_open):
    """clarification-expected.md sections 1 to 4 and 8, with r1 section 1 (supplier E)."""
    listed, resolved = [], []
    estimates = {d["counterparty"]: d for d in ctx.debts if d["opening_basis"] == "estimate"}
    entries = {}
    for p in ctx.result["periods"]:
        for e in p["journal"]:
            for rid in e["rows"]:
                if rid in ctx.rows:
                    entries[rid] = (p["period"], lines_of(e))
    for r in sorted(ctx.rows.values(), key=lambda r: (r["trans_date"], r["id"])):
        rid, cp, cat = r["id"], r["counterparty"], r["category"]
        label, lines = entries[rid]
        credit = ex(r["credit"]) > 0
        amount = ex(r["credit"]) if credit else ex(r["debit"])
        a = text(amount)
        reasons = []
        if any(acc == "2300" for acc, _, _ in lines) and suspense_open[label]:
            if credit:
                reasons.append(("S", "In suspense: no rule or register entry says what this credit is",
                                f"Who sent this {a}, and what was it for: a sale, a loan, a gift, money held for "
                                "someone, or something else?"))
            else:
                reasons.append(("S", "In suspense: no rule or register entry says what this payment is",
                                f"What was this {a} for? If it repaid a creditor (for example by cash), which "
                                "creditor?"))
        if cat == "loan_repayment" and rid in ctx.loans:
            item, interest = ctx.loans[rid]
            if interest is None:
                reasons.append(("I", f"Interest split not supplied: whole amount treated as principal of "
                                      f"{item['id']} ({cp})",
                                f"How much of this {a} paid to {cp} was interest?"))
        if cat == "funds_held_out" and ctx.individual:      # individual-expected.md 24.3
            above = sum((dr for acc, dr, _ in lines if acc in ctx.drawings), Fraction(0))
            if above:
                x = text(above)
                reasons.append(("H", f"Paid out {x} more than was held for {cp}: posted as family support to the "
                                     "taxpayer's drawings",
                                f"Was the {x} support from the taxpayer, or was more money held for {cp} that is "
                                "not in these statements?"))
        elif cat == "funds_held_out":
            partner = ctx.cps[cp]["drawings_partner"]
            excess = sum((dr for acc, dr, _ in lines if acc in ctx.drawings), Fraction(0))
            if excess:
                x = text(excess)
                to = "the director's loan account" if ctx.company else "the drawings"   # company-expected.md 21.5a
                reasons.append(("H", f"Paid out {x} more than was held for {cp}: posted as family support to "
                                     f"{to} of {partner}",
                                f"Was the {x} support from {partner}, or was more money held for {cp} that is not "
                                "in these statements?"))
        if cp in estimates and not credit:
            role = ctx.cps[cp]["role"]
            lender_row = (role == "lender" and cat == "loan_repayment" and rid in ctx.loans
                          and ctx.loans[rid][0]["debt"] is estimates[cp])
            supplier_row = role == "supplier" and cat in SUPPLIER_CATEGORIES
            if lender_row or supplier_row:
                kind = "Repayment" if lender_row else "Payment"
                est = text(ex(estimates[cp]["owner_estimate"]))
                reasons.append(("E", f"{kind} to {cp}, whose opening amount is the owner's estimate ({est}), "
                                     "not confirmed",
                                f"What did the business owe {cp} on {ctx.commencement}, as {cp} confirms it?"))
        base = {"row": rid, "date": r["trans_date"][:10], "account": r["account"], "amount": money_obj(amount),
                "side": "in" if credit else "out", "narration": r["remarks"]}
        if rid in ctx.adjusted:
            adj = ctx.adjusted[rid]
            resolved.append({**base, "flag": (f"Adjustment applied: row {rid}, {ctx.original[rid]['category']} to "
                                              f"{adj['category']}, supplied by {adj['supplied_by']} on {adj['date']}"),
                             "reason": adj["reason"], "supplied_by": adj["supplied_by"], "date_supplied": adj["date"]})
        elif reasons:
            listed.append({**base, "reasons": [c for c, _, _ in reasons], "why": "; ".join(w for _, w, _ in reasons),
                           "question": "; ".join(q for _, _, q in reasons)})
    counts = {c: sum(1 for x in listed if c in x["reasons"]) for c in "SIHE"}
    line = (f"Listed: {len(listed)} rows (S {counts['S']}, I {counts['I']}, H {counts['H']}, E {counts['E']}). "
            f"Resolved by adjustment: {len(resolved)}.")
    return {"listed": listed, "resolved": resolved, "counts": counts, "count_line": line}


def income_by_source(ctx, period, profit, flow):
    """individual-expected.md section 14: the business profit, then each partnership share (profile order) and
    each dividend payer (order of first row), the total, and the receipts that are not income."""
    items = {f"share {x['id']}": x for x in ctx.profile.get("partnership_shares", [])}
    sources, dividends, pairs = [], {}, Fraction(0)
    for e in period["journal"]:
        lines = lines_of(e)
        if e["entry"][0] == "N":
            x = items[e["rows"][0]]
            amount = sum((cr - dr for acc, dr, cr in lines if acc == "4200"), Fraction(0))
            sources.append({"kind": "partnership_share", "counterparty": x["partnership"], "item": x["id"],
                            "detail": f"{x['partnership']}, partner {x['partner']}, {x['start']} to {x['end']}",
                            "amount": amount})
        elif e["entry"][0] == "J" and len(e["rows"]) == 2:
            pairs += sum((dr for acc, dr, _ in lines if acc in ctx.banks), Fraction(0))
        elif e["entry"][0] == "J":
            v = sum((cr - dr for acc, dr, cr in lines if acc == "4300"), Fraction(0))
            if v:
                payer = ctx.rows[e["rows"][0]]["counterparty"]
                dividends[payer] = dividends.get(payer, Fraction(0)) + v
    sources += [{"kind": "dividend", "counterparty": c, "item": None, "detail": c, "amount": v}
                for c, v in dividends.items()]
    total = profit + sum((x["amount"] for x in sources), Fraction(0))
    not_income = [{"line": name, "amount": flow["total"][col]} for name, col in NOT_INCOME]
    not_income.append({"line": "Own-account transfers received (left out: money moved between own accounts)",
                       "amount": money_obj(pairs)})
    return {"business": money_obj(profit), "sources": [{**x, "amount": money_obj(x["amount"])} for x in sources],
            "total": money_obj(total), "not_income": not_income}


def report(data, profile, result):
    ctx = Context(data, profile, result)
    periods, hand, cash = [], [], Fraction(0)
    suspense_open = {}
    for p in result["periods"]:
        tb = {x["account"]: signed(x["balance"]) for x in p["trial_balance"]}
        suspense_open[p["period"]] = tb.get("2300", Fraction(0)) != 0
        cust, un_in, supp, un_out = ledgers(ctx, p)
        pl, profit = profit_and_loss(p)
        flow, cash = cash_flow(ctx, p, cash)
        periods.append({"period": p["period"], "start": p["start"], "end": p["end"],
                        "cash_book": cash_book(ctx, p), "customer_ledger": cust, "unassigned_receipts": un_in,
                        "supplier_ledger": supp, "unassigned_payments": un_out, "profit_and_loss": pl,
                        "financial_position": financial_position(ctx, p), "cash_flow": flow, "flags": p["flags"]})
        if ctx.individual:                                   # B7: section 14
            periods[-1]["income_by_source"] = income_by_source(ctx, p, profit, flow)
            h = handoff(ctx, p, profit)
            ibs = periods[-1]["income_by_source"]
            h["partnership_shares"] = money_obj(sum((X(x["amount"]) for x in ibs["sources"]
                                                    if x["kind"] == "partnership_share"), Fraction(0)))
            h["dividends"] = money_obj(sum((X(x["amount"]) for x in ibs["sources"] if x["kind"] == "dividend"),
                                           Fraction(0)))
            h["total_income"] = ibs["total"]
            hand.append(h)
            continue
        hand.append(handoff(ctx, p, profit))
    return {"status_line": STATUS_LINE, "client_code": data.get("client_code"), "client_name": data.get("client_name"),
            "periods": periods, "handoff": hand, "clarifications": clarifications(ctx, suspense_open)}


# ---------- markdown ----------

def t(obj):
    return obj["text"] if obj else ""


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def dash(obj):
    return "-" if X(obj) == 0 else obj["text"]


def markdown(rep):
    md = [rep["status_line"], "", f"# Books report: {rep['client_code']} {rep['client_name']}", ""]
    for p in rep["periods"]:
        md += [f"## Period {p['period']} ({p['start']} to {p['end']})", "", "### Cash book", ""]
        for cb in p["cash_book"]:
            if not cb["rows"]:
                md += [f"{cb['account']} (ledger {cb['ledger']}), opening {cb['opening']['text']}: no rows; closing "
                       f"{cb['closing']['text']}.", ""]
                continue
            md += [f"{cb['account']} (ledger {cb['ledger']}), opening {cb['opening']['text']}:", ""]
            md += table(["Row", "Date", "Contra", "Receipt", "Payment", "Balance"],
                        [[x["row"], x["date"], ", ".join(x["contra"]), t(x["receipt"]), t(x["payment"]),
                          x["balance"]["text"]] for x in cb["rows"]]
                        + [["Total", "", "", cb["receipts"]["text"], cb["payments"]["text"], cb["closing"]["text"]]])
            md.append("")

        def ledger_text(groups):
            if not groups:
                return "none"
            return ". ".join(f"{g['code']}: " + ", ".join(f"{x['row']} {x['amount']['text']}" for x in g["rows"])
                             + f" (total {g['total']['text']})" for g in groups)

        def flat_text(items):
            return ", ".join(f"{x['row']} {x['amount']['text']}" for x in items) or "none"
        md += ["### Customer and supplier ledgers", ""]
        md += table(["Customer ledger", "Unassigned receipts", "Supplier ledger", "Unassigned payments"],
                    [[ledger_text(p["customer_ledger"]), flat_text(p["unassigned_receipts"]),
                      ledger_text(p["supplier_ledger"]), flat_text(p["unassigned_payments"])]])
        pl = p["profit_and_loss"]
        md += ["", "### Profit and loss account (cash basis)", ""]
        body = [[x["name"], x["amount"]["text"]] for x in pl["lines"] if x["account"] in INCOME]
        body += [["**Total income**", f"**{pl['total_income']['text']}**"]]
        body += [[x["name"], x["amount"]["text"]] for x in pl["lines"] if x["account"] not in INCOME]
        last = "Cash-basis profit of the business for the period" if "income_by_source" in p else \
            "Cash-basis profit for the period"
        body += [["**Total expenses**", f"**{pl['total_expenses']['text']}**"],
                 [f"**{last}**", f"**{pl['profit']['text']}**"]]
        md += table(["Line", p["period"]], body)
        if "income_by_source" in p:                          # individual-expected.md section 14
            ibs = p["income_by_source"]
            body = [[BUSINESS, ibs["business"]["text"]]]
            body += [[("Share of partnership profit: " if x["kind"] == "partnership_share" else "Dividends received: ")
                      + x["detail"], x["amount"]["text"]] for x in ibs["sources"]]
            body += [["**Total income from all sources**", f"**{ibs['total']['text']}**"]]
            md += ["", "### Income by source", ""] + table(["Source", p["period"]], body)
            md += ["", "Receipts that are not income:", ""]
            md += table(["Receipt", p["period"]], [[x["line"], x["amount"]["text"]] for x in ibs["not_income"]])
        fp = p["financial_position"]
        md += ["", "### Statement of financial position", ""]
        body = [[x["name"], x["amount"]["text"]] for x in fp["assets"]]
        body += [["**Total assets**", f"**{fp['total_assets']['text']}**"]]
        body += [[x["name"], x["amount"]["text"]] for x in fp["liabilities"]]
        body += [["**Total liabilities**", f"**{fp['total_liabilities']['text']}**"],
                 ["**Net assets**", f"**{fp['net_assets']['text']}**"]]
        body += [[x["name"], x["amount"]["text"]] for x in fp["equity"]]
        if fp["rounding_difference"]:
            body.append([ROUNDING, fp["rounding_difference"]["text"]])
        body += [["**Total equity**", f"**{fp['total_equity']['text']}**"]]
        md += table(["Line", p["end"]], body)
        cf = p["cash_flow"]
        head = ["Month"] + list(cf["total"])                 # the entity's columns, then Net and Closing cash
        rows = [[m["month"]] + [dash(m[c]) for c in head[1:]] for m in cf["months"]]
        rows.append([f"**{p['period']}**"] + [f"**{dash(cf['total'][c])}**" for c in head[1:]])
        md += ["", "### Monthly cash flow (lender view)", ""] + table(head, rows)
        md += ["", "### Flags", ""]
        md += [f"- {f['code']} {f['text']}" for f in p["flags"]] or ["- none"]
        md.append("")
    md += ["## Hand-off to the accountant", "",
           "The cash-basis profit the accountant adjusts for tax and supplies to `income-computation` as "
           "`adjusted_profit`, with provenance. The plugin makes no tax adjustment.", ""]
    partners = list(rep["handoff"][0]["shares"]) if rep["handoff"] else []
    individual = bool(rep["handoff"]) and "total_income" in rep["handoff"][0]
    if partners:
        md += table(["Period", "Cash-basis profit"] + partners + ["Rounding difference"],
                    [[f"{h['start']} to {h['end']}", h["profit"]["text"]] + [h["shares"][c]["text"] for c in partners]
                     + [h["rounding_difference"]["text"] if h["rounding_difference"] else "none"]
                     for h in rep["handoff"]])
    elif individual:                                         # an individual (individual-expected.md 20)
        md += table(["Period", "Cash-basis profit of the business", "Share of partnership profit",
                     "Dividends received", "Total income from all sources"],
                    [[f"{h['start']} to {h['end']}", h["profit"]["text"], h["partnership_shares"]["text"],
                      h["dividends"]["text"], h["total_income"]["text"]] for h in rep["handoff"]])
    else:                                                    # a company: profit only (company-expected.md 18)
        md += table(["Period", "Cash-basis profit"],
                    [[f"{h['start']} to {h['end']}", h["profit"]["text"]] for h in rep["handoff"]])
    cl = rep["clarifications"]
    cl = narrations_shown(cl)                                # B8: b8-expected-addendum.md H2
    md += ["", "## Transactions needing clarification", ""]
    md += table(["Row", "Date", "Account", "Amount", "Narration", "Why listed", "Question for the client"],
                [[x["row"], x["date"], x["account"], f"{x['amount']['text']} {x['side']}", x["narration"], x["why"],
                  x["question"]] for x in cl["listed"]]) if cl["listed"] else ["None."]
    md += ["", "### Resolved by adjustment", ""]
    md += table(["Row", "Date", "Account", "Amount", "Narration", "Flag", "Reason", "Supplied by", "Date supplied"],
                [[x["row"], x["date"], x["account"], f"{x['amount']['text']} {x['side']}", x["narration"], x["flag"],
                  x["reason"], x["supplied_by"], x["date_supplied"]] for x in cl["resolved"]]) if cl["resolved"] \
        else ["None."]
    md += ["", cl["count_line"], ""]
    return "\n".join(md)


def narration_cell(text):
    """B8 (b8-expected-addendum.md H2): a bank narration in a markdown table. Each pipe is shown as \\| and each
    line-break character (books_profile.LINE_BREAKS) as one space; nothing else changes."""
    return "".join(" " if ch in LINE_BREAKS else ch for ch in text).replace("|", "\\|")


def narrations_shown(cl):
    """The clarification lists with each narration as printed; the report JSON keeps the raw text."""
    return {**cl, "listed": [{**x, "narration": narration_cell(x["narration"])} for x in cl["listed"]],
            "resolved": [{**x, "narration": narration_cell(x["narration"])} for x in cl["resolved"]]}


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
    result = books.build(data, profile)
    return result, report(data, profile, result)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    p = argparse.ArgumentParser(prog="books_report.py", description="Books outputs and the hand-off for the "
                                "accountant (a bookkeeping record; not audited accounts, not tax advice).")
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
    problem = books.make_out(args.out)                       # B8: any other failure to make the folder
    if problem:
        print(problem, file=sys.stderr)
        return 1
    md_path, json_path = out / "books-report.md", out / "books-report.json"
    md_path.write_bytes(markdown(rep).encode("utf-8"))
    json_path.write_bytes((json.dumps(rep, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    print(STATUS_LINE)
    print(f"Wrote {md_path}")
    print(f"Wrote {json_path}")
    print(rep["clarifications"]["count_line"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
