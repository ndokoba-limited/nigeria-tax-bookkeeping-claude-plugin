"""Books core (Step 5.5, job B2): journal, ledgers, trial balance, period
roll-forward and month-end tie-out from categorised bank rows.

    python books.py INPUT.json [--profile CLIENT.local.md]

INPUT.json holds "rows" (evals/books/hand/books-expected.md section 1.1) and,
unless --profile is given, "books_profile" (section 1.2). Output is JSON on
stdout. Rules: books-expected.md sections 2 to 7; stop order, wording and refs:
section 5; stop cases and the Detail line: stops-expected.md.

Exact values only: amounts are Fractions, never floats, and are rounded half
away from zero to the kobo (money.round_kobo) only in the printed "text" of a
figure. Exit 0 success, 3 stopped (no books output), 1 input or usage error.

Partnership and company (job B6, work/step5.5/review/b6/company-expected.md
and its addendum); individual books are job B7. A company has directors in
place of partners: drawings, family support and held-out excess post to the
director's loan account 2700:<code>, share_capital to 3010, and closing
entry C2 carries the result to 3800 Retained result (no C3); F9 flags an
overdrawn loan account. Cash book, customer and supplier ledgers, profit and loss, statement of
financial position, cash flow and the hand-off are job B3; the partner
allocation report and the display-only rounding line are job B4. Closing
entry C2 posts each partner's exact share here because the roll-forward needs
the closing current accounts.

Job B2b (work/step5.5/review/b2b/opening-expected.md, amended by
opening-expected-r1.md): the opening position. A run has one when the profile
has opening_debts or a non-zero opening_balance. It then gets O entries (bank
balances and confirmed debts, balanced on 3160), opening-debt ledgers, 2500
and 2600 sub-ledgers, one repayment pool per lender (loans and opening debts),
the supplier rule (a confirmed debt cleared first; an estimate held in 2600 up
to the owner's estimate), flags F6, F7 and F8 and a creditors list per period.
Without one, the output is as in B2. The tie-out ledger is postings only.

Job B7 (work/step5.5/review/b7/individual-expected.md and its addendum): the
individual. No partners or directors: drawings, family support paid, gifts
given and held-out excess post to 3300 Drawings; family support received to
3170; capital_introduced to 3100; partnership_drawing to 1600:<code>;
dividend_received to 4300. Each partnership_shares item posts one N entry
with no bank row (Dr 1600:<code>, Cr 4200, dated its end). A personal loan's
interest posts to 3300, outside the business result. Closing is C1 (with 4200
and 4300), C2 result 3900 to 3200, C3 capital 3100 to 3200 and C4 drawings
3300 to 3200. Flags F10 (each N entry) and F11 (3170 not nil).

Job B8 (work/step5.5/review/b8/b8-expected.md, its addendum and erratum): a row's id, account or counterparty,
or the input's client_code or client_name, holding a pipe or a line break is an input error (remarks is allowed
and shown escaped by books_report.py); the books-profile text check is B1 in books_profile.check_profile. Row
flag F12: a row dated outside its director's dates (any row posting to 2700:<code>) or a partner's drawings row
dated outside that partner's share entries.
"""
import argparse
import datetime as dt
import re
import sys
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from books_profile import BooksStop, check_profile, load_books_profile, stop
from books_profile import breaks_table                       # B8: b8-expected.md 1.1
from money import load_json_file, naira, share

STATUS_LINE = ("Cash-basis bookkeeping record reconstructed from bank statements, prepared for the accountant: "
               "not audited accounts, not an attestation and not tax advice.")

REASONS = {
    "B1": "books profile missing, or a key the script does not know, or an item without supplied_by and date",
    "B2": "a row's account is not listed in the books profile",
    "B3": "a bank ledger balance differs from the statement balance at a month end",
    "B4": ("a row cannot be mapped: its category has no account for its side, its counterparty is unknown or has "
           "the wrong role, a required counterparty is missing, a fixed-asset row has no asset entry or its amount "
           "differs from the cost, an asset entry names a row that does not exist or is not a fixed-asset purchase, "
           "an adjustment names a row that does not exist, or an opening debt names an unknown counterparty, one "
           "that is not a lender or supplier, or one with another opening debt, or breaks the ledger rule for its "
           "role"),
    "B5": ("an own-account transfer row has no pair id, or its pair is not exactly two rows on two different "
           "accounts, on opposite sides, with the same amount and the same date-time"),
    "B6": ("accounting periods: the year end is not 12-31, the first period does not start on the commencement "
           "date, a period does not end on the year end, a period is longer than 12 months, two periods leave a "
           "gap or overlap, or a row falls outside every period"),
    "B7": ("a loan row has no loan or opening debt for its lender in the schedule, a loan received differs from "
           "the schedule principal or is received a second time, a repayment's interest is above the repayment, "
           "principal repaid is above the balance owed, or a repayment entry names a row that does not exist or is "
           "not a loan repayment from that lender"),
    "B8": ("partner shares in force do not sum to 1 on some day of a period, one partner has overlapping dates, "
           "the dates leave a gap, or a share changes on a day that is not a period start"),
    "B9": "entity type is not partnership, company or individual",
    "B10": ("an amount is negative or not a whole number of kobo, a row has both or neither of debit and credit, "
            "or a row id is used twice"),
    "B11": "the trial balance or the statement of financial position does not balance",
}

ROW_KEYS = ("id", "account", "trans_date", "reference", "remarks", "beneficiary", "source", "debit", "credit",
            "balance", "category", "counterparty", "transfer_pair")
INPUT_KEYS = {"client_code", "client_name", "books_profile", "rows"}
DATETIME = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")

CHART = {
    "1500": "Fixed assets at cost", "2200": "Funds held for others", "2300": "Suspense",
    "2400": "Reversals clearing", "2500": "Opening creditors", "2600": "Repaid, opening balance not supplied",
    "2700": "Directors' loan accounts", "3010": "Share capital", "3800": "Retained result",
    "3150": "Gifts received", "3160": "Opening balance, not yet attributed", "3900": "Result for the period",
    "4000": "Sales and customer income", "4100": "Other income", "5000": "Purchases and cost of sales",
    "6100": "Bank charges", "6200": "Rent", "6300": "Transport", "6400": "Utilities", "6500": "Wages",
    "6600": "Professional fees", "6800": "Interest paid", "6900": "Other expenses",
}
CHART.update({"1600": "Partnerships: share not yet drawn", "3100": "Capital introduced",   # an individual (B7)
              "3170": "Family support received", "3200": "Owner's capital account", "3300": "Drawings",
              "4200": "Share of partnership profit", "4300": "Dividends received"})
PL_ACCOUNTS = ("4000", "4100", "5000", "6100", "6200", "6300", "6400", "6500", "6600", "6800", "6900")
IND_PL_ACCOUNTS = PL_ACCOUNTS[:2] + ("4200", "4300") + PL_ACCOUNTS[2:]   # individual-expected.md section 4

# books-expected.md section 3: category -> (debit-row target, credit-row target,
# counterparty kind, role). None = wrong side. Kinds: "none" must be null;
# "any" null or any known code; "opt" null or the role; "req" the role;
# "partner" a partner code. Targets in capitals are resolved when posting.
SUSPENSE = ("2300", "2300", "none", None)
MAP = {
    "customer_income": (None, "4000", "opt", "customer"),
    "refund_unmatched": ("2300", "4100", "any", None),
    "bank_fee": ("6100", "6100", "any", None),
    "purchases": ("5000", "5000", "opt", "supplier"),
    "rent": ("6200", "6200", "opt", "supplier"),
    "transport": ("6300", "6300", "opt", "supplier"),
    "utilities": ("6400", "6400", "opt", "supplier"),
    "wages": ("6500", "6500", "any", None),
    "professional_fees": ("6600", "6600", "opt", "supplier"),
    "other_expense": ("6900", "6900", "opt", "supplier"),
    "pos_purchase_expense": ("6900", "2300", "opt", "supplier"),
    "fixed_asset_purchase": ("ASSET", None, "opt", "supplier"),
    "loan_received": (None, "LOAN", "req", "lender"),
    "loan_repayment": ("REPAY", None, "req", "lender"),
    "drawings": ("DRAW", "DRAW", "partner", None),
    "funds_held_in": (None, "HELD_IN", "req", "family"),
    "funds_held_out": ("HELD_OUT", None, "req", "family"),
    "family_support": ("FAMILY", None, "req", "family"),
    "gift_received": (None, "3150", "req", "gift_giver"),
    "share_capital": (None, "3010", "req", "shareholder"),  # a company (company-expected.md section 3)
    "own_account_transfer": ("PAIR", "PAIR", "none", None),
    "reversed_no_effect": ("2400", "2400", "none", None),
    "uncategorized": SUSPENSE,
    "capital_investment_keyword": SUSPENSE,
    "family_named_counterparty": SUSPENSE,
    "personal_household_narration": SUSPENSE,
    "building_project_expense": SUSPENSE,
    "capital_introduced": (None, "3100", "none", None),      # an individual only (individual-expected.md 1.6)
    "partnership_drawing": (None, "PTN", "req", "partnership"),
    "dividend_received": (None, "4300", "req", "dividend_payer"),
    "gift_given": ("3300", None, "any", None),
}
INDIVIDUAL_CATEGORIES = {"capital_introduced", "partnership_drawing", "dividend_received", "gift_given"}
IND_MAP = {"drawings": ("3300", "3300", "none", None),     # individual-expected.md section 3
           "family_support": ("3300", "3170", "req", "family"),
           "funds_held_out": ("HELD_OUT", None, "req", "family")}
FAMILY_CATEGORIES = {"funds_held_in", "funds_held_out", "family_support"}
LOAN_CATEGORIES = {"loan_received", "loan_repayment"}
# opening-expected.md rule 2.6: the categories whose payments reduce a supplier's opening debt
SUPPLIER_CATEGORIES = {"purchases", "rent", "transport", "utilities", "professional_fees", "other_expense",
                       "pos_purchase_expense"}
ROW_FLAGS = ("F1", "F2", "F7")                               # opening-expected-r1.md 3.1: grouped by code
ROW_FLAGS += ("F12",)                                        # B8: b8-expected.md 6.1, after F7


class InputError(ValueError):
    pass


# ---------- values ----------

def ex(value):
    """Exact Fraction of a JSON number (int or Decimal)."""
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(str(value))


def text(x):
    """Printed figure: rounded half away from zero to the kobo, no currency sign."""
    return naira(x).replace("₦", "")


def money_obj(x):
    return {"text": text(x), "exact": str(Fraction(x))}


def balance_obj(signed):
    """A balance, debit positive: side Dr, Cr or nil, with the absolute value."""
    side = "Dr" if signed > 0 else "Cr" if signed < 0 else "nil"
    return {"side": side, **money_obj(abs(signed))}


def day(value):
    return dt.date.fromisoformat(value)


def row_day(row):
    return dt.date.fromisoformat(row["trans_date"][:10])


def anniversary(start):
    try:
        return start.replace(year=start.year + 1)
    except ValueError:      # 29 February
        return dt.date(start.year + 1, 3, 1)


def month_ends(first, last):
    """Every month end from the month of `first` to the month of `last`."""
    y, m = first.year, first.month
    out = []
    while (y, m) <= (last.year, last.month):
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        out.append(dt.date(ny, nm, 1) - dt.timedelta(days=1))
        y, m = ny, nm
    return out


# ---------- input shape (exit 1) ----------

def check_rows_shape(rows):
    if not isinstance(rows, list):
        raise InputError("input error: rows must be a list")
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) != set(ROW_KEYS):
            raise InputError(f"input error: row {n} must have exactly the keys {', '.join(ROW_KEYS)}")
        for key in ("id", "account", "category"):
            if not isinstance(row[key], str) or not row[key].strip():
                raise InputError(f"input error: row {n} {key} must be non-empty text")
        for key in ("reference", "remarks", "beneficiary", "source"):
            if not isinstance(row[key], str):
                raise InputError(f"input error: row {n} {key} must be text")
        for key in ("counterparty", "transfer_pair"):
            if row[key] is not None and (not isinstance(row[key], str) or not row[key].strip()):
                raise InputError(f"input error: row {n} {key} must be non-empty text or null")
        for key in ("debit", "credit", "balance"):
            if isinstance(row[key], bool) or not isinstance(row[key], (int, Decimal)):
                raise InputError(f"input error: row {n} {key} must be a number in naira")
        if not isinstance(row["trans_date"], str) or DATETIME.fullmatch(row["trans_date"]) is None:
            raise InputError(f"input error: row {n} trans_date must be YYYY-MM-DD HH:MM:SS")
        try:
            dt.datetime.fromisoformat(row["trans_date"])
        except ValueError:
            raise InputError(f"input error: row {n} trans_date is not a real date-time")
        for key in ("id", "account", "counterparty"):        # B8: b8-expected.md 1.1; remarks is shown escaped (H2)
            if breaks_table(row[key]):
                raise InputError(f"input error: row {n} {key} must not contain a pipe (|) or a line break")


def check_top_text(data):
    """B8 (b8-expected.md 1.1): the top-level text printed in the statement."""
    for key in ("client_code", "client_name"):
        if breaks_table(data.get(key)):
            raise InputError(f"input error: {key} must not contain a pipe (|) or a line break")


def debts(profile):
    return profile.get("opening_debts", [])


def has_opening(profile):
    """opening-expected.md rule 2.1: opening debts, or a non-zero opening bank balance."""
    return bool(debts(profile)) or any(ex(a["opening_balance"]) != 0 for a in profile["accounts"])


def check_supported(profile):
    entity = profile["entity"]["value"]
    ledgers = set()
    for n, a in enumerate(profile["accounts"], 1):
        if re.fullmatch(r"1\d{3}", a["ledger"]) is None or a["ledger"] == "1500":
            raise InputError(f"input error: books_profile.accounts[{n}].ledger must be a 1000s code other than 1500")
        ledgers.add(a["ledger"])
    for n, loan in enumerate(profile["loans"], 1):
        if re.fullmatch(r"21\d{2}", loan["ledger"]) is None:
            raise InputError(f"input error: books_profile.loans[{n}].ledger must be a 2100s code")
        ledgers.add(loan["ledger"])
    if len(ledgers) != len(profile["accounts"]) + len(profile["loans"]):
        raise InputError("input error: two accounts or loans share a ledger code")
    debt_ledgers = []
    for n, d in enumerate(debts(profile), 1):
        if "ledger" in d:
            if re.fullmatch(r"21\d{2}", d["ledger"]) is None:
                raise InputError(f"input error: books_profile.opening_debts[{n}].ledger must be a 2100s code")
            debt_ledgers.append(d["ledger"])
    if len(ledgers | set(debt_ledgers)) != len(ledgers) + len(debt_ledgers):
        raise InputError("input error: two accounts, loans or opening debts share a ledger code")
    if entity == "partnership" and len({p["code"] for p in profile["partners"]}) > 9:
        raise InputError("input error: more than 9 partners (accounts 32n0 and 33n0)")


# ---------- stops, in books-expected.md section 5 order ----------

def check_amounts(rows):                                     # B10 (rows)
    seen = set()
    for row in rows:
        rid = row["id"]
        for key in ("debit", "credit", "balance"):
            x = ex(row[key])
            if x < 0:
                stop("B10", "an amount is negative", f"{rid}.{key}")
            if (x * 100).denominator != 1:
                stop("B10", "an amount is not a whole number of kobo", f"{rid}.{key}")
        if (ex(row["debit"]) > 0) == (ex(row["credit"]) > 0):
            stop("B10", "a row has both or neither of debit and credit", f"{rid}.debit and credit")
        if rid in seen:
            stop("B10", "a row id is used twice", rid)
        seen.add(rid)


def check_accounts(rows, profile):                           # B2
    codes = {a["code"] for a in profile["accounts"]}
    for row in rows:
        if row["account"] not in codes:
            stop("B2", f"account '{row['account']}' is not in books_profile.accounts", row["id"])


def check_periods(rows, profile):                            # B6
    if profile["year_end"]["value"] != "12-31":
        stop("B6", "the year end is not 12-31", "books_profile.year_end")
    commencement = day(profile["commencement_date"]["value"])
    periods, prev_end = [], None
    for n, p in enumerate(profile["periods"], 1):
        ref = f"books_profile.periods[{n}]"
        start, end = day(p["start"]), day(p["end"])
        if (end.month, end.day) != (12, 31):
            stop("B6", "a period does not end on the year end", ref)
        if start > end:
            stop("B6", "a period ends before it starts", ref)
        if end >= anniversary(start):
            stop("B6", "a period is longer than 12 months", ref)
        if n == 1 and start != commencement:
            stop("B6", "the first period does not start on the commencement date", ref)
        if prev_end is not None:
            expected = prev_end + dt.timedelta(days=1)
            if start > expected:
                stop("B6", "two periods leave a gap", ref)
            if start < expected:
                stop("B6", "two periods overlap", ref)
        periods.append((start, end))
        prev_end = end
    for row in rows:
        d = row_day(row)
        if not any(s <= d <= e for s, e in periods):
            stop("B6", "a row falls outside every period", row["id"])
    return periods


def partner_entries(profile):
    out = []
    for p in profile["partners"]:
        out.append({"code": p["code"], "share": share(p["share"], "share"), "from": day(p["from"]),
                    "to": None if p["to"] is None else day(p["to"])})
    return out


def in_force(entries, d):
    return [e for e in entries if e["from"] <= d and (e["to"] is None or d <= e["to"])]


def check_shares(profile, periods):                          # B8
    entries = partner_entries(profile)
    starts = {s for s, _ in periods}

    def period_of(d):
        return next(((s, e) for s, e in periods if s <= d <= e), None)

    fails = []                                               # (date, rank, detail)
    by_code = {}
    for e in entries:
        by_code.setdefault(e["code"], []).append(e)
    for items in by_code.values():
        items = sorted(items, key=lambda e: e["from"])
        for a, b in zip(items, items[1:]):
            if a["to"] is None or b["from"] <= a["to"]:
                fails.append((b["from"], 0, "one partner has overlapping dates"))
    points = set(starts)
    for e in entries:
        points.add(e["from"])
        if e["to"] is not None:
            points.add(e["to"] + dt.timedelta(days=1))
    for d in sorted(points):
        if period_of(d) is None:
            continue
        active = in_force(entries, d)
        if not active:
            fails.append((d, 1, "the dates leave a gap"))
        elif sum(e["share"] for e in active) != 1:
            fails.append((d, 2, "the shares in force do not sum to 1"))
        if d not in starts:
            fails.append((d, 3, "a share changes on a day that is not a period start"))
    if fails:
        d, _, detail = min(fails)
        stop("B8", detail, f"books_profile.partners {d.isoformat()}")
    order = []
    for e in entries:
        if e["code"] not in order:
            order.append(e["code"])
    return entries, order


def apply_adjustments(rows, profile):                        # B4 (adjustments first)
    by_id = {row["id"]: row for row in rows}
    adjusted = {}
    for a in profile["adjustments"]:
        rid = a["row_id"]
        if rid not in by_id:
            stop("B4", "an adjustment names a row that does not exist", rid)
        if rid in adjusted:
            stop("B4", "a row has more than one adjustment", rid)
        adjusted[rid] = a
    out = []
    for row in rows:
        a = adjusted.get(row["id"])
        out.append(row if a is None else {**row, "category": a["category"], "counterparty": a["counterparty"]})
    return out, adjusted


def check_mapping(rows, profile, partner_codes):            # B4
    """partner_codes: the partners, or for a company the directors (company-expected.md section 5)."""
    cps = {c["code"]: c for c in profile["counterparties"]}
    company = profile["entity"]["value"] == "company"
    individual = profile["entity"]["value"] == "individual"
    officer = "director" if company else "partner"
    if company:
        partner_codes = {d["code"] for d in profile["directors"]}
    for row in rows:
        rid, cat, cp = row["id"], row["category"], row["counterparty"]
        spec = MAP.get(cat)
        if spec is None:
            stop("B4", f"category '{cat}' has no account", rid)
        if cat in INDIVIDUAL_CATEGORIES and not individual:         # individual-expected.md section 5
            stop("B4", f"category '{cat}' is for an individual", rid)
        if individual:
            spec = IND_MAP.get(cat, spec)
        if cat == "share_capital" and not company:                  # company-expected-addendum-2.md H1
            stop("B4", "category 'share_capital' is for a company", rid)
        side = "debit" if ex(row["debit"]) > 0 else "credit"
        if spec[0 if side == "debit" else 1] is None:
            stop("B4", f"category '{cat}' has no account for a {side} row", rid)
        kind, role = spec[2], spec[3]
        if kind == "none" and cp is not None:
            stop("B4", f"category '{cat}' takes no counterparty", rid)
        if cp is not None and cp not in cps and individual:
            stop("B4", f"counterparty '{cp}' is not in books_profile.counterparties", rid)
        if cp is not None and cp not in cps and cp not in partner_codes:
            stop("B4", f"counterparty '{cp}' is not in books_profile.counterparties or {officer}s", rid)
        if cp is None and kind in ("req", "partner"):
            stop("B4", f"category '{cat}' needs a counterparty", rid)
        if kind == "partner" and cp not in partner_codes:
            stop("B4", f"category '{cat}' needs a {officer} code", rid)
        if kind in ("opt", "req") and cp is not None:
            has = cps[cp]["role"] if cp in cps else officer
            if has != role:
                stop("B4", f"counterparty '{cp}' has role {has}; category '{cat}' needs {role}", rid)
        if cat in FAMILY_CATEGORIES and not individual:
            dp = cps[cp]["drawings_partner"]
            if dp not in partner_codes:
                stop("B4", f"drawings_partner '{dp}' of '{cp}' is not a {officer}", rid)
        if cat == "fixed_asset_purchase":
            asset = next((x for x in profile["assets"] if x["row_id"] == rid), None)
            if asset is None:
                stop("B4", "no asset entry has this row_id", rid)
            if ex(asset["cost"]) != ex(row["debit"]):
                stop("B4", "amount differs from the asset cost", rid)
    by_id = {row["id"]: row for row in rows}
    seen = set()
    for asset in profile["assets"]:                          # then asset entries (revision 1)
        rid = asset["row_id"]
        if rid not in by_id:
            stop("B4", "an asset entry names a row that does not exist", rid)
        if by_id[rid]["category"] != "fixed_asset_purchase":
            stop("B4", "an asset entry names a row that is not a fixed_asset_purchase", rid)
        if rid in seen:
            stop("B4", "a row has more than one asset entry", rid)
        seen.add(rid)
    check_share_counterparties(profile)                      # then partnership shares (B7)
    check_opening_debts(profile)                             # then opening debts (B2b)


def share_items(profile):
    return profile.get("partnership_shares", [])


def check_share_periods(profile, periods):                   # B6, individual-expected.md section 5
    for n, item in enumerate(share_items(profile), 1):
        end = day(item["end"])
        if not any(s <= end <= e for s, e in periods):
            stop("B6", f"ends on {item['end']}, outside every period", f"books_profile.partnership_shares[{n}]")


def check_share_counterparties(profile):                     # B4, individual-expected.md section 5
    cps = {c["code"]: c for c in profile["counterparties"]}
    for n, item in enumerate(share_items(profile), 1):
        ref, code = f"books_profile.partnership_shares[{n}]", item["partnership"]
        if code not in cps:
            stop("B4", f"partnership '{code}' is not in books_profile.counterparties", ref)
        if cps[code]["role"] != "partnership":
            stop("B4", f"counterparty '{code}' has role {cps[code]['role']}; a partnership share needs partnership",
                 ref)


def check_opening_debts(profile):                           # B4, opening-expected.md V11 to V15
    cps = {c["code"]: c for c in profile["counterparties"]}
    seen = set()
    for n, d in enumerate(debts(profile), 1):
        ref = f"books_profile.opening_debts[{n}]"
        code = d["counterparty"]
        if code not in cps:
            stop("B4", f"opening debt counterparty '{code}' is not in books_profile.counterparties", ref)
        role = cps[code]["role"]
        if role not in ("lender", "supplier"):
            stop("B4", f"counterparty '{code}' has role {role}; an opening debt needs lender or supplier", ref)
        if code in seen:
            stop("B4", f"counterparty '{code}' has more than one opening debt", ref)
        seen.add(code)
        if role == "lender" and ("ledger" not in d or "repayments" not in d):
            stop("B4", "a lender opening debt needs a ledger and repayments", ref)
        if role == "supplier" and ("ledger" in d or "repayments" in d):
            stop("B4", "a supplier opening debt takes no ledger or repayments", ref)


def posting_order(rows):
    return sorted(rows, key=lambda r: (r["trans_date"], r["id"]))


def lender_pool(profile):
    """Loans, then lender opening debts (opening-expected.md rule 2.5): one pool per lender.

    Each item: key, id, lender, ledger (where its principal posts: the loan or
    debt ledger, or 2600:<code> for an estimate), repayments, debt (None for a
    loan), owed (None for an estimate: no balance check)."""
    roles = {c["code"]: c["role"] for c in profile["counterparties"]}
    pool = [{"key": n, "id": loan["id"], "lender": loan["lender"], "ledger": loan["ledger"],
             "repayments": loan["repayments"], "principal": loan["principal"], "received_on": loan["received_on"],
             "debt": None, "owed": Fraction(0), "purpose": loan.get("purpose")} for n, loan in enumerate(profile["loans"])]
    for d in debts(profile):
        code = d["counterparty"]
        if roles[code] != "lender":
            continue
        confirmed = d["opening_basis"] == "confirmed"
        pool.append({"key": len(pool), "id": d["id"], "lender": code,
                     "ledger": d["ledger"] if confirmed else f"2600:{code}", "repayments": d["repayments"],
                     "debt": d, "owed": ex(d["amount"]) if confirmed else None})
    return pool


def check_loans(rows, profile):                              # B7
    pool = lender_pool(profile)
    loans = [item for item in pool if item["debt"] is None]
    owed = {item["key"]: item["owed"] for item in pool}
    resolved = {}                                            # row id -> (pool item, interest or None)
    received_in = {}                                         # loan key -> row id of its receipt
    for row in posting_order(rows):
        cat = row["category"]
        if cat not in LOAN_CATEGORIES:
            continue
        rid, lender = row["id"], row["counterparty"]
        if cat == "loan_received":
            cands = [loan for loan in loans if loan["lender"] == lender]
            if not cands:
                stop("B7", f"no loan for lender '{lender}' in books_profile.loans", rid)
            if len(cands) > 1:
                cands = [loan for loan in cands if day(loan["received_on"]) == row_day(row)]
                if not cands:
                    stop("B7", f"no loan for lender '{lender}' has received_on equal to this row's date", rid)
                if len(cands) > 1:
                    stop("B7", f"more than one loan for lender '{lender}' matches this row", rid)
            loan, amount = cands[0], ex(row["credit"])
            if loan["id"] in received_in:
                stop("B7", f"the loan was already received in row {received_in[loan['id']]}", rid)
            if amount != ex(loan["principal"]):
                stop("B7", "loan received differs from the schedule principal", rid)
            received_in[loan["id"]] = rid
            owed[loan["key"]] += amount
            resolved[rid] = (loan, None)
            continue
        cands = [item for item in pool if item["lender"] == lender]
        if not cands:
            stop("B7", f"no loan or opening debt for lender '{lender}' in books_profile", rid)
        listed = [(loan, rep) for loan in cands for rep in loan["repayments"] if rep["row_id"] == rid]
        if len(listed) == 1:
            loan, interest = listed[0][0], ex(listed[0][1]["interest"])
        elif listed:
            stop("B7", "the repayment is listed on more than one loan", rid)
        elif len(cands) == 1:
            loan, interest = cands[0], None
        else:
            stop("B7", f"lender '{lender}' has more than one loan and the repayment is listed on none", rid)
        amount = ex(row["debit"])
        if interest is not None and interest > amount:
            stop("B7", "repayment interest is above the repayment", rid)
        principal = amount - (interest or 0)
        if owed[loan["key"]] is not None:                    # an estimate has no balance check (rule 2.5)
            if principal > owed[loan["key"]]:
                stop("B7", "principal repaid is above the balance owed", rid)
            owed[loan["key"]] -= principal
        resolved[rid] = (loan, interest)
    by_id = {row["id"]: row for row in rows}
    for loan in pool:                                        # then repayment entries: loans, then opening debts
        for rep in loan["repayments"]:
            rid = rep["row_id"]
            if rid not in by_id:
                stop("B7", "a repayment entry names a row that does not exist", rid)
            r = by_id[rid]
            if r["category"] != "loan_repayment" or r["counterparty"] != loan["lender"]:
                stop("B7", f"a repayment entry names a row that is not a loan_repayment from lender "
                           f"'{loan['lender']}'", rid)
    return resolved


def check_pairs(rows):                                       # B5
    groups = {}
    for row in rows:
        if row["transfer_pair"] is not None:
            groups.setdefault(row["transfer_pair"], []).append(row)
    done = set()
    for row in rows:
        pid = row["transfer_pair"]
        if row["category"] != "own_account_transfer" and pid is None:
            continue
        rid = row["id"]
        if pid is None:
            stop("B5", "own-account transfer row has no pair id", rid)
        if pid in done:
            continue
        g = groups[pid]
        if len(g) != 2:
            stop("B5", f"pair '{pid}' has {len(g)} row(s), not 2", rid)
        a, b = g
        if a["category"] != "own_account_transfer" or b["category"] != "own_account_transfer":
            stop("B5", f"pair '{pid}' has a row that is not an own-account transfer", rid)
        if a["account"] == b["account"]:
            stop("B5", f"pair '{pid}' is on one account", rid)
        if (ex(a["debit"]) > 0) == (ex(b["debit"]) > 0):
            stop("B5", f"pair '{pid}' rows are on the same side", rid)
        if ex(a["debit"]) + ex(a["credit"]) != ex(b["debit"]) + ex(b["credit"]):
            stop("B5", f"pair '{pid}' amounts differ", rid)
        if a["trans_date"] != b["trans_date"]:
            stop("B5", f"pair '{pid}' date-times differ", rid)
        done.add(pid)
    return groups


def position_totals(led):
    """Statement of financial position after closing: (assets, liabilities plus equity)."""
    assets = sum((v for acc, v in led.bal.items() if acc.startswith("1")), Fraction(0))
    claims = -sum((v for acc, v in led.bal.items() if acc[0] in "23"), Fraction(0))
    return assets, claims


def check_trial_balance(label, dr_total, cr_total):        # B11
    if dr_total != cr_total:
        stop("B11", "the trial balance before closing does not balance", label)


def check_financial_position(label, assets, liabilities_and_equity):   # B11
    if assets != liabilities_and_equity:
        stop("B11", "the statement of financial position does not balance", label)


# ---------- posting ----------

class Ledger:
    def __init__(self):
        self.bal = {}                                        # account -> signed exact, debit positive
        self.postings = []                                   # (period label, entry, account, signed, date)

    def post(self, label, entry, lines, when):
        assert sum(dr - cr for _, dr, cr in lines) == 0, entry  # every entry balances (design decision 2)
        for account, dr, cr in lines:
            signed = dr - cr
            self.bal[account] = self.bal.get(account, Fraction(0)) + signed
            self.postings.append((label, entry, account, signed, when))

    def get(self, account):
        return self.bal.get(account, Fraction(0))


def build(data, profile):
    rows = data["rows"]
    check_amounts(rows)                                      # B10 rows (profile amounts in check_profile)
    check_accounts(rows, profile)                            # B2
    periods = check_periods(rows, profile)                   # B6
    check_share_periods(profile, periods)                    # B6 (B7: partnership shares)
    company = profile["entity"]["value"] == "company"
    individual = profile["entity"]["value"] == "individual"
    if company:                                              # B6: directors carry no share, so no B8
        entries, partner_order = [], []
        officers = [d["code"] for d in profile["directors"]]
    elif individual:                                         # B7: no officers, so no B8
        entries, partner_order, officers = [], [], []
    else:
        entries, partner_order = check_shares(profile, periods)  # B8
        officers = partner_order
    posted_rows, adjusted = apply_adjustments(rows, profile)  # B4
    check_mapping(posted_rows, profile, set(partner_order))  # B4
    loans = check_loans(posted_rows, profile)                # B7
    pairs = check_pairs(posted_rows)                         # B5

    banks = {a["code"]: a for a in profile["accounts"]}
    cps = {c["code"]: c for c in profile["counterparties"]}
    num = {code: n for n, code in enumerate(partner_order, 1)}
    current = {code: f"32{num[code]}0" for code in partner_order}
    drawings = {code: f"33{num[code]}0" for code in partner_order}
    if company:                                              # company-expected.md sections 2 and 3
        drawings = {code: f"2700:{code}" for code in officers}
    names = dict(CHART)
    for a in profile["accounts"]:
        names[a["ledger"]] = a["code"]
    for loan in profile["loans"]:
        names[loan["ledger"]] = f"Loan {loan['id']}"
    for code in partner_order:
        names[current[code]] = f"{code} current"
        names[drawings[code]] = f"{code} drawings"
    if company:
        for code in officers:
            names[drawings[code]] = f"Director's loan account: {code}"
    for c in profile["counterparties"]:
        if c["role"] == "family":
            names[f"2200:{c['code']}"] = f"Funds held: {c['code']}"
        if c["role"] == "partnership":
            names[f"1600:{c['code']}"] = f"Partnership {c['code']}: share not yet drawn"
    position = has_opening(profile)                          # B2b: opening-expected.md rule 2.1
    sup = {}                                                 # supplier code -> its opening debt
    for d in debts(profile):
        code = d["counterparty"]
        if cps[code]["role"] == "lender":
            names[d["ledger"]] = f"Opening debt {d['id']} ({code})"
        else:
            names[f"2500:{code}"] = f"Opening creditor: {code}"
            sup[code] = d
        if d["opening_basis"] == "estimate":
            names[f"2600:{code}"] = f"Repaid, opening balance not supplied: {code}"
    opening_items = opening_entries(profile, cps)

    items, seen_pairs = [], set()
    for row in posted_rows:
        pid = row["transfer_pair"]
        if pid is None:
            items.append((row["trans_date"], row["id"], [row]))
        elif pid not in seen_pairs:
            seen_pairs.add(pid)
            g = pairs[pid]
            items.append((g[0]["trans_date"], min(g[0]["id"], g[1]["id"]), g))
    items.sort(key=lambda t: (t[0], t[1]))

    led = Ledger()
    suspense_rows = []
    out_periods = []
    balance_checks = []
    original = {row["id"]: row for row in rows}
    held_rows = {}                                           # 2600 sub-ledger -> row ids posted to it (F8)
    for start, end in periods:
        label = str(end.year)
        yy = label[-2:]
        opening = dict(led.bal)
        journal, flags = [], []
        f4 = []
        o_journal = []                                       # O entries, before the J entries (r1 3.3)
        for when, lines in opening_items:
            if start <= when <= end:
                entry = f"O{yy}-{len(o_journal) + 1}"
                led.post(label, entry, lines, when)
                o_journal.append(entry_obj(entry, ["opening"], lines))
        after_opening = dict(led.bal)
        period_rows = []
        for when, _, group in items:
            d = dt.date.fromisoformat(when[:10])
            if not start <= d <= end:
                continue
            entry = f"J{yy}-{len(journal) + 1:02d}"
            if individual:                                   # B7
                lines, row_flags = lines_for(group, banks, cps, drawings, loans, led, sup, individual=True)
            else:
                lines, row_flags = lines_for(group, banks, cps, drawings, loans, led, sup, company)
            led.post(label, entry, lines, d)
            journal.append(entry_obj(entry, [r["id"] for r in group], lines))
            if len(group) == 1:
                period_rows.append((group[0], lines))
                for acc, dr, _ in lines:
                    if acc.startswith("2600:") and dr:
                        held_rows.setdefault(acc, []).append(group[0]["id"])
            for r in group:
                if r["id"] in adjusted:
                    a = adjusted[r["id"]]
                    f4.append({"code": "F4", "text": (f"Adjustment applied: row {r['id']}, "
                                                      f"{original[r['id']]['category']} to {a['category']}, "
                                                      f"supplied by {a['supplied_by']} on {a['date']}")})
                if any(acc == "2300" for acc, _, _ in lines):
                    suspense_rows.append(r["id"])
            flags.extend(row_flags)
            flags.extend(dated_flags(group, lines, profile, company, individual))   # F12 (B8)
        shares_in = [item for item in share_items(profile) if start <= day(item["end"]) <= end]
        for n, item in enumerate(shares_in, 1):              # N entries (individual-expected.md 4.2)
            amount, sub = ex(item["amount"]), f"1600:{item['partnership']}"
            lines = [(sub, amount, 0), ("4200", 0, amount)] if amount > 0 else [("4200", -amount, 0), (sub, 0, -amount)]
            lines = [x for x in lines if x[1] or x[2]]
            entry = f"N{yy}-{n}"
            led.post(label, entry, lines, day(item["end"]))
            journal.append(entry_obj(entry, [f"share {item['id']}"], lines))
        flags = f4 + sorted(flags, key=lambda f: ROW_FLAGS.index(f["code"]))
        creditors = creditors_obj(profile, cps, loans, after_opening, led, period_rows) if position else None
        if individual:
            tb = trial_balance_individual(led, profile)
        else:
            tb = trial_balance(led, names, banks, profile, partner_order, current, drawings, company)
        dr_total = sum(v for _, v in tb if v > 0)
        cr_total = -sum(v for _, v in tb if v < 0)
        shares = {e["code"]: e["share"] for e in in_force(entries, start)}
        if company:
            closing = close_company(led, label, yy, end)
        elif individual:
            closing = close_individual(led, label, yy, end)
        else:
            closing = close_period(led, label, yy, end, shares, partner_order, current, drawings)
        journal.extend(closing)
        assets, claims = position_totals(led)
        balance_checks.append((label, dr_total, cr_total, assets, claims))
        if led.get("2300") != 0:
            flags.append({"code": "F3", "text": (f"Suspense not nil at the period end: {text(-led.get('2300'))}, "
                                                 f"rows {', '.join(suspense_rows)}")})
        if led.get("3150") != 0 and individual:              # B7 section 6: the company wording
            flags.append({"code": "F5", "text": f"Gifts received of {text(-led.get('3150'))} are held in equity: "
                                                "for the accountant"})
        elif led.get("3150") != 0 and company:               # company-expected-addendum-5.md M5
            flags.append({"code": "F5", "text": f"Gifts received of {text(-led.get('3150'))} are held in equity: "
                                                "for the accountant"})
        elif led.get("3150") != 0:
            flags.append({"code": "F5", "text": (f"Gifts received of {text(-led.get('3150'))} are held in equity "
                                                 "and not allocated to partners: for the accountant")})
        attributed = led.get("3160")
        if attributed > 0:                                   # F6, opening-expected-r1.md section 1
            flags.append({"code": "F6", "text": (f"Opening balance not yet attributed: deficit of {text(attributed)} "
                                                 "(the debts exceed the cash), for the accountant")})
        elif attributed < 0:
            flags.append({"code": "F6", "text": (f"Opening balance not yet attributed: surplus of {text(-attributed)} "
                                                 "(the cash exceeds the debts), for the accountant")})
        for d in debts(profile):                             # F8, in opening_debts order
            if d["opening_basis"] == "estimate":
                held = f"2600:{d['counterparty']}"
                paid_rows = held_rows.get(held, [])
                flags.append({"code": "F8", "text": (
                    f"Opening amount is an estimate, to be confirmed with the creditor: {d['id']} "
                    f"{d['counterparty']}, owner's estimate {text(ex(d['owner_estimate']))}, repaid to date "
                    f"{text(led.get(held))} ({'rows ' + ', '.join(paid_rows) if paid_rows else 'no rows'})")})
        for code in (officers if company else []):          # F9, company-expected.md section 6
            owed = led.get(drawings[code])
            if owed > 0:
                flags.append({"code": "F9", "text": (f"Director's loan account overdrawn at the period end: {code} owes "
                                                     f"the company {text(owed)}, for the accountant")})
        for item in shares_in:                               # F10, individual-expected.md section 6
            flags.append({"code": "F10", "text": (
                f"Partnership share brought in with no bank row: {item['id']}, {item['partnership']} (partner "
                f"{item['partner']}), {text(ex(item['amount']))} for {item['start']} to {item['end']}, for the "
                "accountant")})
        if individual and led.get("3170") != 0:              # F11, individual-expected-addendum.md P5
            flags.append({"code": "F11", "text": (f"Family support received of {text(-led.get('3170'))} is held in "
                                                  "equity: for the accountant")})
        period_out = {
            "period": label, "start": start.isoformat(), "end": end.isoformat(),
            "shares": {code: str(s) for code, s in shares.items()},
            "journal": o_journal + journal,
            "trial_balance": [{"account": acc, "name": names[acc], "balance": balance_obj(v)} for acc, v in tb],
            "trial_balance_totals": {"dr": money_obj(dr_total), "cr": money_obj(cr_total)},
            "ledgers": ledgers_obj(led, label, opening, names),
            "flags": flags,
        }
        if position:
            period_out["creditors"] = creditors
        out_periods.append(period_out)
    tie = tie_out(rows, profile, led, periods[-1][1] if periods else None)   # B3
    for label, dr_total, cr_total, assets, claims in balance_checks:          # B11
        check_trial_balance(label, dr_total, cr_total)
        check_financial_position(label, assets, claims)
    return {"status_line": STATUS_LINE, "client_code": data.get("client_code"), "periods": out_periods,
            "tie_out": tie}


def outside(d, start, end):
    """True when day d is before start or after end (end None: open). Both days are inside."""
    return d < start or (end is not None and d > end)


def dated_flags(group, lines, profile, company, individual):
    """F12 (job B8): a row dated outside its director's or partner's dates.

    Company (b8-expected.md 6.1, ruling 6): every row that posts to 2700:<code> on a day outside that director's
    from and to. Partnership (b8-expected-addendum.md H3, ruling 7): a drawings row whose counterparty is a
    partner, dated before the from of that partner's first share entry or after the to of the last."""
    if len(group) != 1 or individual:
        return []
    row = group[0]
    d = row_day(row)
    out = []
    if company:
        codes = []
        for acc, _, _ in lines:
            if acc.startswith("2700:") and acc[5:] not in codes:
                codes.append(acc[5:])
        for code in codes:
            x = next(x for x in profile["directors"] if x["code"] == code)
            if outside(d, day(x["from"]), None if x["to"] is None else day(x["to"])):
                out.append({"code": "F12", "text": (f"Row dated outside the director's dates: row {row['id']}, "
                                                    f"{row['category']}, director {code} (from {x['from']} to "
                                                    f"{x['to'] or 'open'}), for the accountant")})
    elif row["category"] == "drawings":
        mine = sorted((e for e in partner_entries(profile) if e["code"] == row["counterparty"]),
                      key=lambda e: e["from"])
        if mine:
            first = mine[0]["from"]
            last = None if any(e["to"] is None for e in mine) else max(e["to"] for e in mine)
            if outside(d, first, last):
                out.append({"code": "F12", "text": (f"Row dated outside the partner's dates: row {row['id']}, "
                                                    f"drawings, partner {row['counterparty']} (from "
                                                    f"{first.isoformat()} to "
                                                    f"{'open' if last is None else last.isoformat()}), "
                                                    "for the accountant")})
    return out


def opening_entries(profile, cps):
    """O entries as (date, lines): opening-expected.md rules 2.2 and 2.3, line order r1 3.2.

    The commencement entry: Dr each bank opened on the commencement date with a
    non-zero balance (accounts order), Cr each confirmed debt (account-code
    order), and 3160 for the difference (no line when nil). Then one entry per
    account opened later with a non-zero balance: Dr bank, Cr 3160."""
    if not has_opening(profile):
        return []
    start = day(profile["commencement_date"]["value"])
    dr, cr, later = [], [], []
    for a in profile["accounts"]:
        v = ex(a["opening_balance"])
        if v == 0:
            continue
        if day(a["opened"]) == start:
            dr.append((a["ledger"], v, 0))
        else:
            later.append((day(a["opened"]), [(a["ledger"], v, 0), ("3160", 0, v)]))
    for d in debts(profile):
        if d["opening_basis"] != "confirmed":
            continue                                         # an estimate is not posted (ruling d)
        code = d["counterparty"]
        account = d["ledger"] if cps[code]["role"] == "lender" else f"2500:{code}"
        cr.append((account, 0, ex(d["amount"])))
    cr.sort(key=lambda line: line[0])
    gap = sum(v for _, v, _ in dr) - sum(v for _, _, v in cr)
    if gap > 0:
        cr.append(("3160", 0, gap))
    elif gap < 0:
        dr.append(("3160", -gap, 0))
    out = [(start, dr + cr)] if dr or cr else []
    return out + sorted(later, key=lambda t: t[0])


def creditors_obj(profile, cps, loans, after_opening, led, period_rows):
    """The creditor table of one period (opening-expected-r1.md 3.5), one object per opening debt."""
    out = []
    for d in debts(profile):
        code = d["counterparty"]
        lender = cps[code]["role"] == "lender"
        confirmed = d["opening_basis"] == "confirmed"
        account = (d["ledger"] if lender else f"2500:{code}") if confirmed else f"2600:{code}"
        paid = interest = principal = Fraction(0)
        unsplit, counted = [], []
        for row, lines in period_rows:
            rid = row["id"]
            if lender:
                if rid not in loans or loans[rid][0]["debt"] is not d:
                    continue
                amount, i = ex(row["debit"]), loans[rid][1]
                part = amount - (i or 0)
                interest += i or 0
                if i is None:
                    unsplit.append(rid)
            else:
                part = sum((dr for acc, dr, _ in lines if acc == account), Fraction(0))
                if not part:
                    continue
                amount = ex(row["debit"])
            paid += amount
            principal += part
            counted.append(rid)
        estimate = ex(d["owner_estimate"]) if "owner_estimate" in d else None
        out.append({
            "id": d["id"], "counterparty": code, "basis": d["opening_basis"], "account": account,
            "owner_estimate": None if estimate is None else money_obj(estimate),
            "opening": money_obj(-after_opening.get(account, Fraction(0))) if confirmed else None,
            "paid": money_obj(paid),
            "interest": money_obj(interest) if lender else None,
            "interest_not_supplied": unsplit,
            "principal": money_obj(principal),
            "excess": None if lender else money_obj(paid - principal),
            "still_owed": money_obj(-led.get(account)) if confirmed else None,
            "repaid_to_date": None if confirmed else money_obj(led.get(account)),
            "estimate_still_owed": None if confirmed else money_obj(estimate - led.get(account)),
            "rows": counted,
        })
    return out


def supplier_lines(row, target, amount, debt, led):
    """opening-expected.md rule 2.6 and r1 rule 2.6b: (debit lines, flags) for a payment to a supplier
    with an opening debt. A confirmed debt (2500:<code>) is cleared first; an estimate is held in
    2600:<code> up to the owner's estimate. The rest goes to the row's category account."""
    code = row["counterparty"]
    if debt["opening_basis"] == "confirmed":
        account, room, what = f"2500:{code}", -led.get(f"2500:{code}"), "opening balance owed"
    else:
        account = f"2600:{code}"
        room, what = ex(debt["owner_estimate"]) - led.get(account), "opening estimate"
    clear = min(max(room, Fraction(0)), amount)
    excess = amount - clear
    flags = []
    if clear and excess:
        flags.append({"code": "F7", "text": (f"Supplier payment above the {what}: row {row['id']}, {text(excess)} "
                                             f"posted to {target}")})
    return ([(account, clear)] if clear else []) + ([(target, excess)] if excess else []), flags


def lines_for(group, banks, cps, drawings, loans, led, sup, company=False, individual=False):
    """Journal lines (account, dr, cr) for one row, or for an own-account pair."""
    if len(group) == 2:
        pay, rec = (group[0], group[1]) if ex(group[0]["debit"]) > 0 else (group[1], group[0])
        amount = ex(pay["debit"])
        return [(banks[rec["account"]]["ledger"], amount, 0), (banks[pay["account"]]["ledger"], 0, amount)], []
    row = group[0]
    bank = banks[row["account"]]["ledger"]
    cat, cp, rid = row["category"], row["counterparty"], row["id"]
    debit_target, credit_target = MAP[cat][0], MAP[cat][1]
    if individual:                                           # individual-expected.md section 3
        debit_target, credit_target = IND_MAP.get(cat, MAP[cat])[:2]
    flags = []
    if ex(row["credit"]) > 0:
        amount = ex(row["credit"])
        target = credit_target
        if target == "LOAN":
            target = loans[rid][0]["ledger"]
        elif target == "HELD_IN":
            target = f"2200:{cp}"
        elif target == "DRAW":
            target = drawings[cp]
        elif target == "PTN":
            target = f"1600:{cp}"
        return [(bank, amount, 0), (target, 0, amount)], flags
    amount = ex(row["debit"])
    target = debit_target
    if target == "REPAY":
        loan, interest = loans[rid]
        if interest is None:
            flags.append({"code": "F1", "text": (f"Interest split not supplied: loan {loan['id']}, row {rid}, "
                                                 f"whole amount {text(amount)} treated as principal")})
        interest = interest or Fraction(0)
        dr = [(loan["ledger"], amount - interest)] + ([("6800", interest)] if interest else [])
        if loan.get("purpose") == "personal":                # individual-expected-addendum.md P1.2
            dr = [("3300", v) if acc == "6800" else (acc, v) for acc, v in dr]
    elif target == "HELD_OUT":
        held = -led.get(f"2200:{cp}")
        clear = min(max(held, Fraction(0)), amount)
        excess = amount - clear
        partner = cps[cp].get("drawings_partner")
        excess_to = "3300" if individual else drawings[partner]
        dr = ([(f"2200:{cp}", clear)] if clear else []) + ([(excess_to, excess)] if excess else [])
        if excess and individual:                            # individual-expected.md section 6
            flags.append({"code": "F2", "text": (f"Funds held out above the held balance: row {rid}, {text(excess)} "
                                                 "posted as family support to the taxpayer's drawings")})
        elif excess:
            to = "the director's loan account" if company else "the drawings"     # company-expected.md 21.5a
            flags.append({"code": "F2", "text": (f"Funds held out above the held balance: row {rid}, {text(excess)} "
                                                 f"posted as family support to {to} of {partner}")})
    elif target == "FAMILY":
        dr = [(drawings[cps[cp]["drawings_partner"]], amount)]
    elif target == "DRAW":
        dr = [(drawings[cp], amount)]
    elif target == "ASSET":
        dr = [("1500", amount)]
    elif cat in SUPPLIER_CATEGORIES and cp in sup:
        dr, flags = supplier_lines(row, target, amount, sup[cp], led)
    else:
        dr = [(target, amount)]
    return [(acc, v, 0) for acc, v in dr if v] + [(bank, 0, amount)], flags


def entry_obj(entry, row_ids, lines):
    return {"entry": entry, "rows": row_ids,
            "lines": [{"account": acc, "dr": money_obj(dr) if dr else None, "cr": money_obj(cr) if cr else None}
                      for acc, dr, cr in lines],
            "amount": money_obj(sum(dr for _, dr, _ in lines))}


def trial_balance(led, names, banks, profile, partner_order, current, drawings, company=False):
    position = has_opening(profile)                          # opening-expected.md rule 2.4 line order
    accounts = [a["ledger"] for a in profile["accounts"]] + ["1500"] + [loan["ledger"] for loan in profile["loans"]]
    if position:
        accounts += [d["ledger"] for d in debts(profile) if "ledger" in d]
    co = company                                             # company-expected.md section 4 (partner_order is empty)
    accounts += ["2200", "2300", "2400"] + (["2500", "2600"] if position else []) + (["2700", "3010"] if co else [])
    accounts += ["3150"] + (["3160"] if position else []) + (["3800"] if co else []) + [current[c] for c in partner_order]
    accounts += [drawings[c] for c in partner_order] + list(PL_ACCOUNTS)

    def summed(head):
        return sum((v for acc, v in led.bal.items() if acc.startswith(head + ":")), Fraction(0))
    return [(acc, summed(acc) if acc in ("2200", "2500", "2600") or acc == "2700" else led.get(acc)) for acc in accounts]


def trial_balance_individual(led, profile):
    """individual-expected.md section 4.4: the trial-balance accounts and order for an individual."""
    position = has_opening(profile)
    accounts = [a["ledger"] for a in profile["accounts"]] + ["1500", "1600"]
    accounts.extend(loan["ledger"] for loan in profile["loans"])
    if position:                                             # opening-debt ledgers
        accounts.extend(d["ledger"] for d in debts(profile) if "ledger" in d)
    accounts.extend(["2200", "2300", "2400"])
    if position:
        accounts.extend(["2500", "2600"])
    accounts.extend(["3100", "3150"])
    if position:
        accounts.append("3160")
    accounts.extend(["3170", "3200", "3300"])
    accounts.extend(IND_PL_ACCOUNTS)
    heads = ("1600", "2200", "2500", "2600")

    def summed(head):
        return sum((v for acc, v in led.bal.items() if acc.startswith(head + ":")), Fraction(0))
    return [(acc, summed(acc) if acc in heads else led.get(acc)) for acc in accounts]


def close_individual(led, label, yy, end):
    """individual-expected.md section 4.3: C1 close (with 4200 and 4300), C2 result, C3 capital, C4 drawings."""
    debits, credits = [], []
    for acc in IND_PL_ACCOUNTS:
        v = led.get(acc)
        if v < 0:
            debits.append((acc, -v, 0))
        elif v > 0:
            credits.append((acc, 0, v))
    result = -sum(led.get(acc) for acc in IND_PL_ACCOUNTS)  # profit positive
    if result > 0:
        credits.append(("3900", 0, result))
    elif result < 0:
        debits.append(("3900", -result, 0))
    out = []

    def post(n, row_label, lines):
        led.post(label, f"C{yy}-{n}", lines, end)
        out.append(entry_obj(f"C{yy}-{n}", [row_label], lines))
    post(1, "close", debits + credits)
    if result > 0:
        post(2, "result", [("3900", result, 0), ("3200", 0, result)])
    elif result < 0:
        post(2, "result", [("3200", -result, 0), ("3900", 0, -result)])
    else:
        post(2, "result", [])
    cap = -led.get("3100")                                   # credits only (individual-expected-addendum-3.md R10.1)
    post(3, "capital", [("3100", cap, 0), ("3200", 0, cap)] if cap else [])
    draw = led.get("3300")
    if draw > 0:
        post(4, "drawings", [("3200", draw, 0), ("3300", 0, draw)])
    elif draw < 0:
        post(4, "drawings", [("3300", -draw, 0), ("3200", 0, -draw)])
    else:
        post(4, "drawings", [])
    return out


def close_company(led, label, yy, end):
    """company-expected.md section 4: C1 as a partnership, then C2 `retain` (3900 to 3800); no C3."""
    entries, result = close_income(led, label, yy, end)
    if result > 0:
        lines = [("3900", result, 0), ("3800", 0, result)]
    elif result < 0:
        lines = [("3800", -result, 0), ("3900", 0, -result)]
    else:
        lines = []
    led.post(label, f"C{yy}-2", lines, end)
    entries.append(entry_obj(f"C{yy}-2", ["retain"], lines))
    return entries


def close_income(led, label, yy, end):
    """C<yy>-1: every income and expense account to 3900. Returns ([entry], result, profit positive)."""
    dr_lines, cr_lines = [], []
    for acc in PL_ACCOUNTS:
        v = led.get(acc)
        if v < 0:
            dr_lines.append((acc, -v, 0))
        elif v > 0:
            cr_lines.append((acc, 0, v))
    result = -sum(led.get(acc) for acc in PL_ACCOUNTS)       # profit positive
    if result > 0:
        cr_lines.append(("3900", 0, result))
    elif result < 0:
        dr_lines.append(("3900", -result, 0))
    lines = dr_lines + cr_lines
    led.post(label, f"C{yy}-1", lines, end)
    return [entry_obj(f"C{yy}-1", ["close"], lines)], result


def close_period(led, label, yy, end, shares, partner_order, current, drawings):
    entries, result = close_income(led, label, yy, end)     # C1, shared with close_company (job B6)

    lines = []
    if result:
        parts = [(current[c], result * shares[c]) for c in partner_order if c in shares]
        if result > 0:
            lines = [("3900", result, 0)] + [(acc, 0, v) for acc, v in parts]
        else:
            lines = [(acc, -v, 0) for acc, v in parts] + [("3900", 0, -result)]
    led.post(label, f"C{yy}-2", lines, end)
    entries.append(entry_obj(f"C{yy}-2", ["share"], lines))

    dr_lines, cr_lines = [], []
    for c in partner_order:
        v = led.get(drawings[c])
        if v > 0:
            dr_lines.append((current[c], v, 0))
            cr_lines.append((drawings[c], 0, v))
        elif v < 0:
            dr_lines.append((drawings[c], -v, 0))
            cr_lines.append((current[c], 0, -v))
    lines = dr_lines + cr_lines
    led.post(label, f"C{yy}-3", lines, end)
    entries.append(entry_obj(f"C{yy}-3", ["drawings"], lines))
    return entries


def ledgers_obj(led, label, opening, names):
    moved = {acc for (lab, _, acc, _, _) in led.postings if lab == label}
    accounts = sorted(moved | {acc for acc, v in opening.items() if v != 0})
    out = []
    for acc in accounts:
        posts = [{"entry": e, "dr": money_obj(v) if v > 0 else None, "cr": money_obj(-v) if v < 0 else None}
                 for (lab, e, a, v, _) in led.postings if lab == label and a == acc]
        open_v = opening.get(acc, Fraction(0))
        close_v = open_v + sum((v for (lab, _, a, v, _) in led.postings if lab == label and a == acc), Fraction(0))
        out.append({"account": acc, "name": names.get(acc, acc), "opening": balance_obj(open_v),
                    "postings": posts, "closing": balance_obj(close_v)})
    return out


def tie_out(rows, profile, led, last_end):                  # B3
    if last_end is None:
        return []
    indexed = list(enumerate(rows))
    out = []
    accounts = profile["accounts"]
    first = min(day(a["opened"]) for a in accounts)
    for month_end in month_ends(first, last_end):
        for a in accounts:
            opened = day(a["opened"])
            if (month_end.year, month_end.month) < (opened.year, opened.month):
                continue
            ledger = sum(                                    # postings only (opening-expected.md rule 2.8)
                (v for (_, _, acc, v, when) in led.postings if acc == a["ledger"] and when <= month_end), Fraction(0))
            mine = [(r["trans_date"], n, r) for n, r in indexed if r["account"] == a["code"]
                    and row_day(r) <= month_end]
            statement = ex(max(mine, key=lambda t: (t[0], t[1]))[2]["balance"]) if mine else ex(a["opening_balance"])
            if ledger != statement:
                stop("B3", "ledger balance differs from the statement balance",
                     f"{a['code']} {month_end.isoformat()}: ledger {text(ledger)}, statement {text(statement)}")
            out.append({"account": a["code"], "month_end": month_end.isoformat(), "ledger": money_obj(ledger),
                        "statement": money_obj(statement)})
    return out


# ---------- command line ----------

def load_input(path, profile_path):
    data = load_json_file(path)
    if not isinstance(data, dict) or "rows" not in data or set(data) - INPUT_KEYS:
        raise InputError(f"input error: the input must be an object with 'rows' and only the keys "
                         f"{', '.join(sorted(INPUT_KEYS))}")
    check_rows_shape(data["rows"])
    check_top_text(data)
    if profile_path is not None and "books_profile" in data:
        raise InputError("usage error: books_profile is in the input and --profile was given")
    return data


def run(data, profile_path=None):
    """Returns the books result; raises BooksStop or InputError."""
    if profile_path is not None:
        profile = load_books_profile(profile_path)
    elif "books_profile" not in data:
        stop("B1", "books profile missing", "books_profile")
    else:
        profile = data["books_profile"]
        check_profile(profile)
    check_supported(profile)
    return build(data, profile)


def out_problem(value):
    """B8 (b8-expected.md 2.1): the --out check of the report scripts, made right after the arguments are read."""
    path = Path(value)
    return "input error: --out is a file, not a folder" if path.exists() and not path.is_dir() else None


def make_out(value):
    """B8 (b8-expected.md 2.1): makes the --out folder; returns the input-error line for any failure, else None."""
    try:
        Path(value).mkdir(parents=True, exist_ok=True)
    except OSError:
        return f"input error: --out cannot be made a folder: {value}"
    return None


def render_stop(err):
    return "\n".join([STATUS_LINE, f"Stop: {err.code}", f"Reason: {REASONS[err.code]}",
                      f"Row or input: {err.ref}", f"Detail: {err.reason}"]) + "\n"


def to_json(result):
    import json
    return json.dumps(result, ensure_ascii=False, indent=1) + "\n"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    p = argparse.ArgumentParser(prog="books.py", description="Cash-basis books from categorised bank rows "
                                "(a bookkeeping record for the accountant; not audited accounts, not tax advice).")
    p.add_argument("input")
    p.add_argument("--profile", default=None)
    try:
        args = p.parse_args(sys.argv[1:] if argv is None else argv)
    except SystemExit as err:
        return 1 if err.code else 0
    try:
        data = load_input(args.input, args.profile)
    except InputError as err:
        print(str(err), file=sys.stderr)
        return 1
    except (OSError, ValueError) as err:          # MoneyError and JSONDecodeError are ValueErrors
        print(f"input error: {err}", file=sys.stderr)
        return 1
    try:
        result = run(data, args.profile)
    except BooksStop as err:
        sys.stdout.write(render_stop(err))
        return 3
    except InputError as err:
        print(str(err), file=sys.stderr)
        return 1
    sys.stdout.write(to_json(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
