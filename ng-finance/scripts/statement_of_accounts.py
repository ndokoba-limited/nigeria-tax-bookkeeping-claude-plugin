"""Draft statement of accounts for one books period (Step 5.5, jobs B5, B6 and B7).

    python statement_of_accounts.py INPUT.json --period LABEL [--attestation SIGNERS.json]
                                    [--tax-tests TAX_TESTS.json] [--profile CLIENT.local.md] --out DIR

Runs the books as books_report.py does, builds the B3 report (and, for a
partnership, the B4 partner report) from the same books, and writes the
seven-part statement of 03-skill-briefs.md section 2 for the period LABEL to
DIR/statement-of-accounts.md and DIR/statement-of-accounts.json. The
attestation block is left unsigned: the plugin never signs, files or sends it.

Exit codes: 0 written; 3 stopped (any books stop, then A2, A3, A1, A4); 1
input or usage error. stdout is UTF-8 with LF line ends, as books.py. A
partnership, a company or an individual (job B7: one signer, the taxpayer;
part 4 is the business account, with income by source beside it). A
company statement needs --tax-tests, the JSON
that tax_tests.py writes for the year; A2 and A3 read its small_company_2026
line.

Rules: work/step5.5/review/b5/b5-expected.md sections 1 to 8, its addendum
(D1: an empty rows cell in note 5.3 prints "none") and addendum 2 (E1: the
opening debts in part 3 and note 5.2; E9: the attestation item checks); for a
company, work/step5.5/review/b6/company-expected.md sections 5 and 20 to 21
and its addenda (G1 to G3, H1 to H3); for an individual,
work/step5.5/review/b7/individual-expected.md sections 22 to 24 and its
addendum (P1.4 to P1.6, P5).

Job B8 (work/step5.5/review/b8/b8-expected.md 1 to 3, its addendum and erratum): an attestation name holding a
pipe or a line break is an input error; an --out that is a file is an input error before the input is read, and
any other failure to make the folder an input error; a partnership statement leaves out of part 3 and note 5.4
(and their JSON items) a partner with no share entry in the period whose current account and drawings are nil
and unposted in it.
"""
import argparse
import datetime as dt
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

import books
import books_partners
import books_report
from books import STATUS_LINE, BooksStop, InputError, ex, money_obj, text
from books_profile import check_profile, load_books_profile, stop
from money import load_json_file

COVER_STATUS = "draft statement of accounts for review, not audited, not attested"
BASIS = "cash basis, reconstructed from bank statements"
PL_NAMES = {"4000": "Sales and customer income", "4100": "Other income", "5000": "Purchases and cost of sales",
            "6100": "Bank charges", "6200": "Rent", "6300": "Transport", "6400": "Utilities", "6500": "Wages",
            "6600": "Professional fees", "6800": "Interest paid", "6900": "Other expenses"}
INCOME = ("4000", "4100")
POLICIES = (
    "Basis: cash-based reconstruction from bank statements. Income and expenses are recorded when money moves "
    "through a bank or wallet account. Unpaid customer invoices, stock and accruals are not recorded.",
    "Fixed assets are shown at cost. No depreciation is charged. Capital allowances belong to the tax computation.",
    "Money received for others is a liability (funds held for others), not income. A payment to the same person "
    "clears it first; any excess is family support, recorded as drawings of the partner named in the books "
    "profile.",
    "Loans received are liabilities, not income. A repayment reduces the loan. Interest is an expense only where "
    "the loan schedule gives the interest for that repayment; otherwise the whole repayment reduces the loan and "
    "the notes flag it.",
    "Credits that no rule or register entry settles are held in suspense and never counted as sales.",
    "Transfers between the partnership's own accounts are neither income nor expense.",
    "Gifts received are held in equity and are not allocated to partners.",
    "Drawings are not expenses. They reduce the partner's current account.",
    "Figures are kept exact and rounded to the kobo only when printed. Where printed parts do not add up to a "
    "printed total, a rounding line shows the difference; it is display only and not posted.",
)
CASH_LINES = (("Opening", "Opening balances brought in", 1), ("Sales", "Sales and customer income", 1),
              ("Other", "Other income", 1), ("Held in", "Funds held for others received", 1),
              ("Gifts", "Gifts received", 1), ("Loans in", "Loans received", 1),
              ("Unsettled in", "Unsettled receipts (suspense)", 1), ("Operating", "Operating payments", -1),
              ("Interest", "Interest paid", -1), ("Assets", "Fixed assets bought", -1),
              ("Principal", "Loan principal repaid", -1), ("Opening creditors", "Opening creditors paid", -1),
              ("Held out", "Funds held for others paid out", -1),
              ("Drawings", "Drawings and family support", -1),
              ("Unsettled out", "Unsettled payments (suspense)", -1))
SUPPORTING = ("Tax computation: supplied by the accountant, not computed here.",
              "Capital allowances: supplied by the accountant, not computed here.",
              "The cash-basis profit and each partner's share go to the accountant as the hand-off; the plugin "
              "makes no tax adjustment.")
WORDING = ("We, the partners named below, declare that the information supplied in this statement of accounts is "
           "true and complete.")
NOTE = "Each partner signs and dates this statement after reviewing it. The plugin never signs, files or sends it."
ROUNDING = "Rounding difference (display only, not posted)"
A_REASONS = {                                                # books-expected.md section 5
    "A1": "statement of accounts requested while suspense or reversals clearing is not nil",
    "A2": ("company year where professional_services is true: audited financial statements are needed, not a "
           "statement of accounts"),
    "A3": "company year where the small-company test fails on turnover or fixed assets",
    "A4": "attestation names missing for the statement",
}

# ---------- a company (job B6: company-expected.md 20.3 and 20.5, addendum G2 to G4) ----------
COMPANY_POLICIES = POLICIES[:2] + (
    "Money received for others is a liability (funds held for others), not income. A payment to the same person "
    "clears it first; any excess is family support, recorded in the director's loan account of the director named "
    "in the books profile.",) + POLICIES[3:5] + (
    "Transfers between the company's own accounts are neither income nor expense.",
    "Gifts received are held in equity.",
    "Money paid by a director to the company, or by the company to a director, goes to that director's loan "
    "account. It is neither income nor expense. A debit balance means the director owes the company.",
    "Share capital is the amount shareholders have paid in through the bank. Shares allotted but not paid for are "
    "not recorded.",
    POLICIES[-1])
COMPANY_CASH_LINES = (CASH_LINES[:5] + (("Share capital", "Share capital paid in", 1),
                                        ("Director in", "Director's loan account paid in", 1))
                      + CASH_LINES[5:13] + (("Director out", "Director's loan account paid out", -1),)
                      + CASH_LINES[14:])
COMPANY_SUPPORTING = SUPPORTING[:2] + (
    "Effective tax rate computation: supplied by the accountant, not computed here.",
    "The cash-basis profit goes to the accountant as the hand-off; the plugin makes no tax adjustment.")
COMPANY_WORDING = {
    1: ("I, the principal officer of the company named below, declare that the information supplied in this "
        "statement of accounts is true and complete."),
    2: ("We, the principal officers of the company named below, declare that the information supplied in this "
        "statement of accounts is true and complete.")}
COMPANY_NOTE = {
    1: "The principal officer signs and dates this statement after reviewing it. The plugin never signs, files or "
       "sends it.",
    2: "Each principal officer signs and dates this statement after reviewing it. The plugin never signs, files or "
       "sends it."}
# ---------- an individual (job B7: individual-expected.md 23.3 and 23.4, addendum P1.6) ----------
PERSONAL_LOAN = " Interest on a personal loan is drawings, not an expense of the business."
IND_POLICIES = POLICIES[:2] + (
    "Money received for others is a liability (funds held for others), not income. A payment to the same person "
    "clears it first; any excess is family support, recorded as the taxpayer's drawings.",) + POLICIES[3:5] + (
    "Transfers between the taxpayer's own accounts are neither income nor expense.",
    "Gifts and family support received are held in equity. They are not income.",
    "Drawings are not expenses. Personal spending, family support paid and gifts given from these accounts are "
    "drawings, and they reduce the owner's capital account.",
    "Money the taxpayer pays in from outside these accounts is capital introduced, not income.",
    "A share of a partnership's profit is taken from the partnership's own allocation, as supplied, and is income "
    "of the period in which the partnership's period ends. It is brought in with no bank row. Cash drawn from the "
    "partnership is not income: it reduces the share not yet drawn.",
    "Dividends are recorded at the cash received. Any tax deducted at source, and the gross amount, are for the "
    "accountant.",
    POLICIES[-1])
IND_CASH_LINES = (CASH_LINES[:3] + (("Dividends", "Dividends received", 1),
                                    ("Partnership drawings", "Cash drawn from partnerships", 1))
                  + CASH_LINES[3:5] + (("Family support in", "Family support received", 1),
                                       ("Capital introduced", "Capital introduced", 1))
                  + CASH_LINES[5:13] + (("Drawings", "Drawings, family support paid and gifts given", -1),)
                  + CASH_LINES[14:])
IND_SUPPORTING = SUPPORTING[:2] + (
    "The cash-basis profit of the business and the income by source go to the accountant as the hand-off; the "
    "plugin makes no tax adjustment.",)
IND_WORDING = ("I, the taxpayer named below, declare that the information supplied in this statement of accounts is "
               "true and complete.")
IND_NOTE = "The taxpayer signs and dates this statement after reviewing it. The plugin never signs, files or sends it."
NEW_LAW = "2026 law"                                         # tax_tests.NEW_REGIME
SMALL_LINE = "small_company_2026"
SIGNER_KEYS = {"signer", "name", "supplied_by", "date"}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class StatementStop(Exception):
    def __init__(self, code, reason, ref):
        super().__init__(f"{code}: {reason} ({ref})")
        self.code, self.reason, self.ref = code, reason, ref


def X(obj):
    return Fraction(obj["exact"])


def signed(bal):
    return {"Dr": 1, "Cr": -1, "nil": 0}[bal["side"]] * X(bal)


# ---------- inputs ----------

def attestation_error(what):
    return InputError(f"input error: attestation: {what}")


def load_attestation(path):
    """b5-expected.md 2.2: the file's shape; whether each signer is in force is checked later."""
    try:
        data = load_json_file(path)
    except (OSError, ValueError) as err:
        raise attestation_error(f"cannot read {path}: {err}")
    if not isinstance(data, dict) or set(data) != {"signers"}:
        raise attestation_error("the file must be an object with only the key 'signers'")
    if not isinstance(data["signers"], list):
        raise attestation_error("'signers' must be a list")
    seen = set()
    for n, item in enumerate(data["signers"]):
        if not isinstance(item, dict) or set(item) != SIGNER_KEYS:
            raise attestation_error(f"signers[{n}] must have exactly the keys date, name, signer, supplied_by")
        if not isinstance(item["signer"], str) or not item["signer"].strip():
            raise attestation_error(f"signers[{n}].signer must be non-empty text")
        if not isinstance(item["name"], str):
            raise attestation_error(f"signers[{n}].name must be text")
        if not isinstance(item["supplied_by"], str) or not item["supplied_by"].strip():
            raise attestation_error(f"signers[{n}].supplied_by must be non-empty text")
        if not isinstance(item["date"], str) or not DATE.fullmatch(item["date"]):
            raise attestation_error(f"signers[{n}].date must be YYYY-MM-DD")
        try:                                                 # as books_profile._date
            dt.date.fromisoformat(item["date"])
        except ValueError:
            raise attestation_error(f"signers[{n}].date must be a real date")
        if item["signer"] in seen:
            raise attestation_error(f"signer {item['signer']} appears twice")
        seen.add(item["signer"])
        if books.breaks_table(item["name"]):                 # B8: b8-expected.md 1.1, erratum E1
            raise attestation_error(f"signers[{n}].name must not contain a pipe (|) or a line break")
    return data["signers"]


def tax_tests_error(what):
    return InputError(f"input error: tax-tests: {what}")


def load_tax_tests(path):
    """company-expected-addendum.md G3 step 1: readable, an object with header and lines."""
    try:
        data = load_json_file(path)
    except (OSError, ValueError) as err:
        raise tax_tests_error(f"cannot read {path}: {err}")
    if not isinstance(data, dict) or not isinstance(data.get("header"), dict) or not isinstance(data.get("lines"),
                                                                                               list):
        raise tax_tests_error("not a tax_tests.py result (needs header and lines)")
    return data


def small_company_line(tax, data, period):
    """G3 step 2, in order: client_code, entity, year of assessment, regime, the small_company_2026 line."""
    h = tax["header"]
    if h.get("client_code") != data.get("client_code"):
        raise tax_tests_error(f"client_code {h.get('client_code')} is not the books client {data.get('client_code')}")
    if h.get("entity") != "company":
        raise tax_tests_error(f"entity {h.get('entity')} is not company")
    year = int(period["end"][:4])
    if h.get("year_of_assessment") != year:
        raise tax_tests_error(f"year of assessment {h.get('year_of_assessment')} is not the period's year {year}")
    if h.get("regime") != NEW_LAW:
        raise tax_tests_error(f"regime {h.get('regime')} is not {NEW_LAW}; the company statement is built on the "
                              f"{NEW_LAW} only")
    line = next((x for x in tax["lines"] if isinstance(x, dict) and x.get("key") == SMALL_LINE), None)
    if line is None:
        raise tax_tests_error(f"no {SMALL_LINE} line")
    if line.get("result") not in ("PASS", "FAIL"):
        raise tax_tests_error(f"the {SMALL_LINE} line is {line.get('result')}: {line.get('note', '')}")
    implied = "FAIL" if small_company_fails(line) else "PASS"         # addendum 5, M3
    if line["result"] != implied:
        raise tax_tests_error(f"the {SMALL_LINE} line says {line['result']}, but its own figures give {implied}")
    return line


def figure(value):
    return Fraction(str(value))


def over_limits(line):
    """The parts of the small_company_2026 line above their limits: [(name, detail)], limits from its amounts."""
    values = line["client_values"]
    limits = {a["row"]: figure(a["amount"]) for a in line["amounts"]}
    out = []
    for name, key, row, what in (("turnover", "gross_turnover", "NTA-003", "gross turnover"),
                                 ("fixed assets", "total_fixed_assets", "NTA-004", "total fixed assets")):
        x = figure(values[key])
        if x > limits[row]:
            out.append((name, f"{what} {text(x)} above {text(limits[row])}"))
    return out


def small_company_fails(line):
    return line["client_values"]["professional_services"] is True or bool(over_limits(line))


def check_a2_a3(line, label, ya):
    """company-expected.md 5.1: A2 (professional services), then A3 (turnover, fixed assets)."""
    values = line["client_values"]
    if values["professional_services"] is True:
        raise StatementStop("A2", f"professional_services is true in the tax-tests result (YA {ya})", label)
    over = over_limits(line)
    parts, details = [name for name, _ in over], [detail for _, detail in over]
    if parts:
        raise StatementStop("A3", f"small-company test (2026 law) fails: {'; '.join(details)}",
                            f"{label}: {', '.join(parts)}")


def directors_in_force(profile, when):
    """Directors in force on one day (the signers use the period's last day: addendum 5, M2)."""
    return [d for d in profile["directors"]
            if books.day(d["from"]) <= when and (d["to"] is None or when <= books.day(d["to"]))]


def directors_in_office(profile, start, end):
    """Addendum 5, M1: directors in office at any time in the period, for the evidence index."""
    return [d for d in profile["directors"]
            if books.day(d["from"]) <= end and (d["to"] is None or start <= books.day(d["to"]))]


def check_officers_known(officers, given):
    for item in given or []:
        if item["signer"] not in officers:
            raise attestation_error(f"signer {item['signer']} is not a director in force for the period")


def check_a4_company(officers, given):
    """company-expected.md 20.4: at least one principal officer (a director in force) with a name."""
    if not officers:
        raise StatementStop("A4", "no director in force on the period's last day", "principal officer")
    if given is None:
        raise StatementStop("A4", "no attestation file given", "principal officer")
    named = {item["signer"]: item for item in given if item["name"].strip()}
    signers = [named[code] for code in officers if code in named]
    if not signers:
        raise StatementStop("A4", "no attestation name supplied", "principal officer")
    return signers


# ---------- the statement ----------

def period_index(result, label):
    labels = [p["period"] for p in result["periods"]]
    if label not in labels:
        raise InputError(f"input error: period {label} is not a books period ({', '.join(labels)})")
    return labels.index(label)


def entries(period):
    """The period's journal entries other than the closing entries C1 to C3."""
    return [e for e in period["journal"] if not e["entry"].startswith("C")]


def lines_on(period, account):
    """(entry, dr, cr) for every line on account in the period's non-closing entries."""
    out = []
    for e in entries(period):
        for line in e["lines"]:
            if line["account"] == account:
                out.append((e, X(line["dr"]) if line["dr"] else Fraction(0), X(line["cr"]) if line["cr"] else 0))
    return out


def row_ids(hits):
    out = []
    for e, _, _ in hits:
        for r in e["rows"]:
            if r not in out:
                out.append(r)
    return out


def ledger_balance(period, account, side):
    led = {x["account"]: x for x in period["ledgers"]}
    if account not in led:
        return Fraction(0), Fraction(0)
    return signed(led[account][side]), signed(led[account]["opening"])


def check_a1(period):
    """b5-expected.md section 7: 2300 and 2400 at the period end."""
    parts, which = [], []
    for acc, what in (("2300", "suspense"), ("2400", "reversals clearing")):
        closing, opening = ledger_balance(period, acc, "closing")
        if closing == 0:
            continue
        ids = row_ids(lines_on(period, acc))
        part = f"{acc} rows {', '.join(ids)}" if ids else f"{acc} brought forward"
        if ids and opening != 0:
            part += ", brought forward"
        parts.append(part)
        which.append(what)
    if parts:
        raise StatementStop("A1", f"{' and '.join(which)} not nil at the period end",
                            f"{period['period']}: {'; '.join(parts)}")


def idle_partners(profile, period, start, end, order):
    """B8 (b8-expected.md 3.1, ruling 5): the partners with no share entry in force on any day of the period whose
    current account (32n0) and drawings (33n0) are nil at the period start and end and have no posting in any
    entry of the period (closing entries included). A joiner before joining and a leaver after leaving."""
    out = set()
    entries_all = books.partner_entries(profile)
    for n, code in enumerate(order, 1):
        if any(e["code"] == code and e["from"] <= end and (e["to"] is None or start <= e["to"]) for e in entries_all):
            continue
        accounts = (f"32{n}0", f"33{n}0")
        if any(ledger_balance(period, acc, "closing") != (0, 0) for acc in accounts):
            continue
        if any(line["account"] in accounts for e in period["journal"] for line in e["lines"]):
            continue
        out.add(code)
    return out


def without_idle(position, idle, order):
    """The B3 financial position without the current-account lines of the idle partners (b8-expected.md 3.1)."""
    gone = {f"32{n}0" for n, code in enumerate(order, 1) if code in idle}
    if not gone:
        return position
    return {**position, "equity": [x for x in position["equity"] if x["account"] not in gone]}


def required_signers(profile, start):
    """The partners in force on the period's first day, in profile order."""
    out = []
    for e in books.in_force(books.partner_entries(profile), start):
        if e["code"] not in out:
            out.append(e["code"])
    return out


def check_signers_known(required, given):
    for item in given or []:
        if item["signer"] not in required:
            raise attestation_error(f"signer {item['signer']} is not a partner in force for the period")


def check_a4(required, given):
    names = {item["signer"]: item for item in (given or [])}
    missing = [code for code in required if code not in names or not names[code]["name"].strip()]
    if missing:
        raise StatementStop("A4", "no attestation file given" if given is None else "no attestation name supplied",
                            ", ".join(f"partner {code}" for code in missing))
    return [names[code] for code in required]


def joined(codes):
    return codes[0] if len(codes) == 1 else f"{', '.join(codes[:-1])} and {codes[-1]}"


def interest_paid(hits):
    """The 6800 debits of the entries in hits (lines_on of one loan or debt account)."""
    interest = Fraction(0)
    for e, _, _ in hits:
        interest += sum((X(l["dr"]) for l in e["lines"] if l["account"] == "6800" and l["dr"]), Fraction(0))
    return interest


def loan_schedule(profile, period, end):
    out, notes = [], []
    for loan in profile["loans"]:
        if books.day(loan["received_on"]) > end:
            continue
        hits = lines_on(period, loan["ledger"])
        interest = interest_paid(hits)
        closing, opening = ledger_balance(period, loan["ledger"], "closing")
        out.append({"loan": loan["id"], "lender": loan["lender"], "principal": money_obj(ex(loan["principal"])),
                    "received_on": loan["received_on"], "at_start": money_obj(-opening),
                    "received": money_obj(sum((cr for _, _, cr in hits), Fraction(0))),
                    "principal_repaid": money_obj(sum((dr for _, dr, _ in hits), Fraction(0))),
                    "interest_paid": money_obj(interest), "at_end": money_obj(-closing)})
        notes.append({"loan": loan["id"], "lender": loan["lender"], "rows": row_ids(hits)})
    return out, notes


def debt_account(debt, roles):
    """Addendum 2, E1.2: where books.py posts the debt."""
    code = debt["counterparty"]
    if debt["opening_basis"] != "confirmed":
        return f"2600:{code}"
    return debt["ledger"] if roles[code] == "lender" else f"2500:{code}"


def debt_schedule(profile, period):
    """Addendum 2, E1.3: one row per opening debt, in profile order, and its rows for note 5.2."""
    roles = {c["code"]: c["role"] for c in profile["counterparties"]}
    out, notes = [], []
    for d in books.debts(profile):
        account = debt_account(d, roles)
        hits = lines_on(period, account)
        moved = [h for h in hits if not h[0]["entry"].startswith("O")]
        brought = sum((cr for e, _, cr in hits if e["entry"].startswith("O")), Fraction(0))
        closing, opening = ledger_balance(period, account, "closing")
        out.append({"debt": d["id"], "counterparty": d["counterparty"], "basis": d["opening_basis"],
                    "owner_estimate": money_obj(ex(d["owner_estimate"])) if "owner_estimate" in d else None,
                    "account": account, "at_start": money_obj(brought - opening),
                    "repaid": money_obj(sum((dr for _, dr, _ in moved), Fraction(0))),
                    "interest_paid": money_obj(interest_paid(moved)), "at_end": money_obj(-closing)})
        notes.append({"debt": d["id"], "counterparty": d["counterparty"], "rows": row_ids(moved)})
    return out, notes


def family_note(profile, period, data_rows, drawings):
    category = {r["id"]: (r["category"], r["counterparty"]) for r in data_rows}
    out = []
    for c in profile["counterparties"]:
        if c["role"] != "family":
            continue
        code, sub = c["code"], f"2200:{c['code']}"
        hits = lines_on(period, sub)
        closing, opening = ledger_balance(period, sub, "closing")
        support, ids = Fraction(0), row_ids(hits)
        for e in entries(period):
            cat, cp = category.get(e["rows"][0], (None, None))
            if cp != code or cat not in ("funds_held_out", "family_support"):
                continue
            support += sum((X(l["dr"]) for l in e["lines"] if l["account"] == drawings[c["drawings_partner"]]
                            and l["dr"]), Fraction(0))
            if e["rows"][0] not in ids:
                ids.append(e["rows"][0])
        if not ids and closing == 0 and opening == 0:
            continue
        order = {r: n for n, r in enumerate(r for e in entries(period) for r in e["rows"])}
        out.append({"counterparty": code, "partner": c["drawings_partner"],
                    "held_in": money_obj(sum((cr for _, _, cr in hits), Fraction(0))),
                    "paid_out": money_obj(sum((dr for _, dr, _ in hits), Fraction(0))),
                    "family_support": money_obj(support), "held_at_end": money_obj(-closing),
                    "rows": sorted(ids, key=order.get)})
    return out


def gifts_note(period, data_rows):
    cp = {r["id"]: r["counterparty"] for r in data_rows}
    givers = {}
    for e, _, cr in lines_on(period, "3150"):
        giver = cp.get(e["rows"][0])
        g = givers.setdefault(giver, {"giver": giver, "received": Fraction(0), "rows": []})
        g["received"] += cr
        g["rows"] += [r for r in e["rows"] if r not in g["rows"]]
    gifts = [{**g, "received": money_obj(g["received"])} for g in givers.values()]
    closing, _ = ledger_balance(period, "3150", "closing")
    return gifts, (money_obj(-closing) if closing != 0 else None)


def bank_statements(profile, rows, start, end):
    out = []
    ordered = books.posting_order(rows)
    for a in profile["accounts"]:
        if books.day(a["opened"]) > end:
            continue
        mine = [r for r in ordered if r["account"] == a["code"]]
        inside = [r for r in mine if start <= books.row_day(r) <= end]
        before = [r for r in mine if books.row_day(r) <= end]
        days = sorted(books.row_day(r) for r in inside)
        bal = ex(before[-1]["balance"]) if before else ex(a["opening_balance"])
        out.append({"account": a["code"], "ledger": a["ledger"], "name": a["name"], "rows": len(inside),
                    "first_row": days[0].isoformat() if days else None,
                    "last_row": days[-1].isoformat() if days else None,
                    "closing_statement_balance": money_obj(bal)})
    return out


def profile_records(profile, rows, start, end):
    out = []
    partners = profile.get("partners", [])
    for p, e in zip(partners, books.partner_entries(profile) if partners else []):
        if e in books.in_force(books.partner_entries(profile), start):
            out.append((f"Partner {p['code']}", f"{e['share']} from {p['from']} to {p['to'] or 'open'}", p))
    for d in directors_in_office(profile, start, end) if "directors" in profile else []:   # addendum 5, M1
        out.append((f"Director {d['code']}", f"from {d['from']} to {d['to'] or 'open'}", d))
    for x in profile.get("partnership_shares", []):          # B7: individual-expected.md 23.3 (7.2)
        if start <= books.day(x["end"]) <= end:
            out.append((f"Partnership share {x['id']}", f"{x['partnership']}, partner {x['partner']}, {x['start']} to "
                                                         f"{x['end']}, {text(ex(x['amount']))}: {x['source']}", x))
    for loan in profile["loans"]:
        if books.day(loan["received_on"]) <= end:
            out.append((f"Loan {loan['id']}", f"{loan['lender']}, principal {text(ex(loan['principal']))}, "
                                              f"received on {loan['received_on']}", loan))
    for d in books.debts(profile):
        what = (f"confirmed {text(ex(d['amount']))}" if d["opening_basis"] == "confirmed"
                else f"estimate, owner's estimate {text(ex(d['owner_estimate']))}")
        out.append((f"Opening debt {d['id']}", f"{d['counterparty']}, {what}", d))
    for a in profile["assets"]:
        if books.day(a["bought_on"]) <= end:
            out.append((f"Asset {a['id']}", f"{a['description']}, cost {text(ex(a['cost']))}, row {a['row_id']}, "
                                            f"bought on {a['bought_on']}", a))
    days = {r["id"]: books.row_day(r) for r in rows}
    for adj in profile["adjustments"]:
        if start <= days[adj["row_id"]] <= end:
            out.append((f"Adjustment {adj['row_id']}", f"to {adj['category']}, "
                                                        f"{adj['counterparty'] or 'no counterparty'}: {adj['reason']}",
                        adj))
    return [{"record": r, "detail": d, "supplied_by": item["supplied_by"], "date": item["date"]}
            for r, d, item in out]


def director_accounts(profile, period, posted, officers):
    """company-expected.md 14 and addendum 5 M1 (5.4): each director, credits positive (owed to the director).

    A family row's line on 2700:<code> exists only when <code> is its drawings_partner (books.lines_for), so
    every such line in a director's own hits is that director's family support (addendum 5, M4.1)."""
    category = {r["id"]: r["category"] for r in posted}
    out = []
    for code in officers:
        account = f"2700:{code}"
        hits = lines_on(period, account)
        closing, opening = ledger_balance(period, account, "closing")
        support, rows = Fraction(0), []
        for e, dr, _ in hits:
            if category.get(e["rows"][0]) in ("funds_held_out", "family_support"):
                support += dr
                rows.append(e["rows"][0])
        out.append({"director": code, "opening": money_obj(-opening),
                    "paid_in": money_obj(sum((cr for _, _, cr in hits), Fraction(0))),
                    "paid_out": money_obj(sum((dr for _, dr, _ in hits), Fraction(0))),
                    "family_support": money_obj(support), "family_support_rows": rows,
                    "closing": money_obj(-closing)})
    return out


def income_heading(income):
    """b5-expected.md 3.4: the non-trading heading when total income is nil (both entities)."""
    return ("Income and expenditure account (cash basis)" if income == 0
            else "Profit and loss account (cash basis)")


def cash_flow_obj(total, spec):
    """b5-expected.md 3.6: part 6 from the B3 cash-flow total, cash out negative (both entities)."""
    lines = [{"line": name, "amount": money_obj(sign * X(total[col]))} for col, name, sign in spec]
    return {"cash_at_start": money_obj(X(total["Closing cash"]) - X(total["Net"])), "lines": lines,
            "net": total["Net"], "cash_at_end": total["Closing cash"]}


def company_statement(data, profile, result, label, signers_given, tax):
    """company-expected.md 20 and its addendum G1 to G4; checks in the order of 5.1 and G3."""
    i = period_index(result, label)
    period = result["periods"][i]
    start, end = dt.date.fromisoformat(period["start"]), dt.date.fromisoformat(period["end"])
    line = small_company_line(tax, data, period)
    ya = tax["header"]["year_of_assessment"]
    officers = [d["code"] for d in directors_in_force(profile, end)]    # signers: the last day (addendum 5, M2)
    if officers:                                             # none in force: A4 says so (case O7)
        check_officers_known(officers, signers_given)
    check_a2_a3(line, label, ya)
    check_a1(period)                                         # after A2 and A3 (company-expected.md 5.1)
    signers = check_a4_company(officers, signers_given)
    b3 = books_report.report(data, profile, result)["periods"][i]
    posted, _ = books.apply_adjustments(data["rows"], profile)
    drawings = {d["code"]: f"2700:{d['code']}" for d in profile["directors"]}
    schedule, loan_notes = loan_schedule(profile, period, end)
    position = books.has_opening(profile)
    debts, debt_notes = debt_schedule(profile, period)
    gifts, held = gifts_note(period, posted)
    total = b3["cash_flow"]["total"]
    pl = b3["profit_and_loss"]
    income = X(pl["total_income"])
    retained, opening = ledger_balance(period, "3800", "closing")
    values = line["client_values"]
    n = len(signers) if len(signers) == 1 else 2
    return {
        "status_line": STATUS_LINE, "statement_status": COVER_STATUS, "client_code": data.get("client_code"),
        "client_name": data.get("client_name"), "entity": profile["entity"]["value"],
        "period": {"period": label, "start": period["start"], "end": period["end"]},
        "policies": list(COMPANY_POLICIES),
        "financial_position": b3["financial_position"],
        "loan_schedule": schedule,
        **(dict(opening_debts=debts) if position else {}),
        "income_heading": income_heading(income),
        "profit_and_loss": pl,
        "result_carried": pl["profit"],
        "notes": {
            "basis": (f"Cash-based reconstruction from the bank statements of "
                      f"{joined([a['code'] for a in profile['accounts']])}. Every bank row is one journal entry, and "
                      "each account's ledger balance equals its statement balance at every month end of the books."),
            "flags": period["flags"], "loans": loan_notes,
            **(dict(opening_debts=debt_notes) if position else {}),
            "family": family_note(profile, period, posted, drawings),
            "gifts": gifts, "gifts_held": held,
            "directors": director_accounts(profile, period, posted, [d["code"] for d in profile["directors"]]),
            "retained_result": {"brought_forward": money_obj(-opening), "result": pl["profit"],
                                "carried_forward": money_obj(-retained)}},
        "cash_flow": cash_flow_obj(total, COMPANY_CASH_LINES),
        "supporting": {"lines": list(COMPANY_SUPPORTING),
                       "small_company_test": {"year_of_assessment": ya, "regime": tax["header"]["regime"],
                                              "result": line["result"],
                                              "gross_turnover": money_obj(figure(values["gross_turnover"])),
                                              "total_fixed_assets": money_obj(figure(values["total_fixed_assets"])),
                                              "professional_services": values["professional_services"],
                                              "books_total_income": pl["total_income"]},
                       "bank_statements": bank_statements(profile, data["rows"], start, end),
                       "profile_records": profile_records(profile, data["rows"], start, end)},
        "attestation": {"wording": COMPANY_WORDING[n],
                        "signers": [{"signer": s["signer"], "role": "principal officer", "name": s["name"],
                                     "supplied_by": s["supplied_by"], "date": s["date"], "signature": None,
                                     "signed_on": None} for s in signers],
                        "signed": False, "note": COMPANY_NOTE[n]},
    }


def check_a4_individual(given):
    """individual-expected.md 5.1 and 24.4: one signer, the taxpayer."""
    for item in given or []:
        if item["signer"] != "taxpayer":
            raise attestation_error(f"signer {item['signer']} is not the taxpayer")
    return given


def a4_individual(given):
    if given is None:
        raise StatementStop("A4", "no attestation file given", "taxpayer")
    names = {item["signer"]: item for item in given}
    if "taxpayer" not in names or not names["taxpayer"]["name"].strip():
        raise StatementStop("A4", "no attestation name supplied", "taxpayer")
    return [names["taxpayer"]]


def rows_of(period, posted, categories):
    """{row id: row} of the period's one-row J entries whose posted category is in categories."""
    by_id = {r["id"]: r for r in posted}
    return {e["rows"][0]: by_id[e["rows"][0]] for e in entries(period)
            if e["entry"].startswith("J") and len(e["rows"]) == 1 and by_id[e["rows"][0]]["category"] in categories}


def line_sum(e, account, side):
    return sum((X(l[side]) for l in e["lines"] if l["account"] == account and l[side]), Fraction(0))


def family_note_individual(profile, period, posted):
    """individual-expected.md 23.3 (5.3): held in and out, family support paid (3300) and received (3170)."""
    fam = rows_of(period, posted, ("funds_held_out", "family_support"))
    order = {r: n for n, r in enumerate(r for e in entries(period) for r in e["rows"])}
    out = []
    for c in profile["counterparties"]:
        if c["role"] != "family":
            continue
        code, sub = c["code"], f"2200:{c['code']}"
        hits = lines_on(period, sub)
        closing, opening = ledger_balance(period, sub, "closing")
        ids, paid, received = row_ids(hits), Fraction(0), Fraction(0)
        for e in entries(period):
            if e["rows"][0] in fam and fam[e["rows"][0]]["counterparty"] == code:
                paid += line_sum(e, "3300", "dr")
                received += line_sum(e, "3170", "cr")
                if e["rows"][0] not in ids:
                    ids.append(e["rows"][0])
        if not (ids or closing or opening):
            continue
        held_in = sum((cr for _, _, cr in hits), Fraction(0))
        out.append({"counterparty": code, "held_in": money_obj(held_in),
                    "paid_out": money_obj(sum((dr for _, dr, _ in hits), Fraction(0))),
                    "family_support_paid": money_obj(paid), "family_support_received": money_obj(received),
                    "held_at_end": money_obj(-closing), "rows": sorted(ids, key=order.get)})
    return out


def gifts_given_note(period, posted):
    given, out = rows_of(period, posted, ("gift_given",)), {}
    for e in entries(period):
        if e["rows"][0] in given:
            who = given[e["rows"][0]]["counterparty"] or "none"
            g = out.setdefault(who, {"recipient": who, "given": Fraction(0), "rows": []})
            g["given"] += line_sum(e, "3300", "dr")
            g["rows"].append(e["rows"][0])
    return [{**g, "given": money_obj(g["given"])} for g in out.values()]


def owner_capital(period, posted, result):
    """individual-expected.md 16 and 23.3 (5.4): credits positive."""
    closing, opening = ledger_balance(period, "3200", "closing")
    draws = lines_on(period, "3300")
    fam = rows_of(period, posted, ("funds_held_out", "family_support"))
    gifts = rows_of(period, posted, ("gift_given",))

    def part(found):
        hits = [(e, dr) for e, dr, _ in draws if e["rows"][0] in found and dr]
        return money_obj(sum((dr for _, dr in hits), Fraction(0))), [e["rows"][0] for e, _ in hits]
    support, support_rows = part(fam)
    given, given_rows = part(gifts)
    return {"opening": money_obj(-opening),
            "capital_introduced": money_obj(sum((cr - dr for _, dr, cr in lines_on(period, "3100")), Fraction(0))),
            "result": result, "drawings": money_obj(sum((dr - cr for _, dr, cr in draws), Fraction(0))),
            "family_support": support, "family_support_rows": support_rows,
            "gifts_given": given, "gifts_given_rows": given_rows, "closing": money_obj(-closing)}


def partnerships_note(profile, period):
    """individual-expected.md 23.3 (5.5): each partnership's 1600 sub-ledger in the period."""
    out = []
    for c in profile["counterparties"]:
        if c["role"] != "partnership":
            continue
        account = f"1600:{c['code']}"
        hits = lines_on(period, account)
        closing, opening = ledger_balance(period, account, "closing")
        shares = [(e, dr - cr) for e, dr, cr in hits if e["entry"].startswith("N")]
        cash = [(e, cr - dr) for e, dr, cr in hits if e["entry"].startswith("J")]
        if not hits and closing == 0 and opening == 0:
            continue
        out.append({"partnership": c["code"], "at_start": money_obj(opening),
                    "share_brought_in": money_obj(sum((v for _, v in shares), Fraction(0))),
                    "cash_drawn": money_obj(sum((v for _, v in cash), Fraction(0))), "at_end": money_obj(closing),
                    "share_items": [e["rows"][0].removeprefix("share ") for e, _ in shares],
                    "rows": [e["rows"][0] for e, _ in cash]})
    return out


def dividends_note(period, posted):
    paid, out = rows_of(period, posted, ("dividend_received",)), {}
    for e in entries(period):
        if e["rows"][0] in paid:
            who = paid[e["rows"][0]]["counterparty"]
            d = out.setdefault(who, {"payer": who, "received": Fraction(0), "rows": []})
            d["received"] += line_sum(e, "4300", "cr")
            d["rows"].append(e["rows"][0])
    return [{**d, "received": money_obj(d["received"])} for d in out.values()]


def individual_statement(data, profile, result, label, signers_given):
    """individual-expected.md 23 and its addendum P1.4 to P1.6 and P5; checks in the order of 5.1."""
    i = period_index(result, label)
    period = result["periods"][i]
    start, end = dt.date.fromisoformat(period["start"]), dt.date.fromisoformat(period["end"])
    check_a4_individual(signers_given)                       # an input error, before A1 (24.4)
    check_a1(period)
    taxpayer = a4_individual(signers_given)
    b3 = books_report.report(data, profile, result)["periods"][i]
    posted, _ = books.apply_adjustments(data["rows"], profile)
    schedule, loan_notes = loan_schedule(profile, period, end)
    personal = [loan for loan in profile["loans"] if loan.get("purpose") == "personal"]
    for x in schedule:                                       # addendum P1.4: a personal loan's interest is on 3300
        loan = next(loan for loan in profile["loans"] if loan["id"] == x["loan"])
        if loan in personal:
            extra = sum((line_sum(e, "3300", "dr") for e, _, _ in lines_on(period, loan["ledger"])), Fraction(0))
            x["interest_paid"] = money_obj(X(x["interest_paid"]) + extra)
    position = books.has_opening(profile)
    debts, debt_notes = debt_schedule(profile, period)
    gifts, held = gifts_note(period, posted)
    pl = b3["profit_and_loss"]
    ibs = b3["income_by_source"]
    family_held, _ = ledger_balance(period, "3170", "closing")
    policies = list(IND_POLICIES)
    if personal:                                             # addendum P1.6
        policies[3] += PERSONAL_LOAN
    basis = (f"Cash-based reconstruction from the bank statements of "
             f"{joined([a['code'] for a in profile['accounts']])}. Every bank row is one journal entry, and each "
             "account's ledger balance equals its statement balance at every month end of the books.")
    if any(e["entry"].startswith("N") for e in period["journal"]):
        basis += " The share of partnership profit is brought in with no bank row (note 5.5)."
    shown = {x["loan"] for x in schedule}
    return {
        "status_line": STATUS_LINE, "statement_status": COVER_STATUS, "client_code": data.get("client_code"),
        "client_name": data.get("client_name"), "entity": profile["entity"]["value"],
        "period": {"period": label, "start": period["start"], "end": period["end"]},
        "policies": policies,
        "financial_position": b3["financial_position"],
        "loan_schedule": schedule,
        **(dict(opening_debts=debts) if position else {}),
        "income_heading": income_heading(X(pl["total_income"])),
        "profit_and_loss": pl,
        "income_by_source": {"business": ibs["business"], "sources": ibs["sources"], "total": ibs["total"]},
        "result_carried": ibs["total"],
        "notes": {
            "basis": basis, "flags": period["flags"], "loans": loan_notes,
            "personal_loans": [{"loan": loan["id"], "lender": loan["lender"]} for loan in personal
                               if loan["id"] in shown],
            **(dict(opening_debts=debt_notes) if position else {}),
            "family": family_note_individual(profile, period, posted),
            "gifts": gifts, "gifts_given": gifts_given_note(period, posted), "gifts_held": held,
            "family_support_held": money_obj(-family_held) if family_held != 0 else None,
            "owner_capital": owner_capital(period, posted, ibs["total"]),
            "partnerships": partnerships_note(profile, period),
            "dividends": dividends_note(period, posted)},
        "cash_flow": cash_flow_obj(b3["cash_flow"]["total"], IND_CASH_LINES),
        "supporting": {"lines": list(IND_SUPPORTING),
                       "bank_statements": bank_statements(profile, data["rows"], start, end),
                       "profile_records": profile_records(profile, data["rows"], start, end)},
        "attestation": {"wording": IND_WORDING,
                        "signers": [{"signer": s["signer"], "role": "taxpayer", "name": s["name"],
                                     "supplied_by": s["supplied_by"], "date": s["date"], "signature": None,
                                     "signed_on": None} for s in taxpayer],
                        "signed": False, "note": IND_NOTE},
    }


def statement(data, profile, result, label, signers_given, tax=None):
    if profile["entity"]["value"] == "company":
        return company_statement(data, profile, result, label, signers_given, tax)
    if profile["entity"]["value"] == "individual":
        return individual_statement(data, profile, result, label, signers_given)
    i = period_index(result, label)
    period = result["periods"][i]
    start, end = dt.date.fromisoformat(period["start"]), dt.date.fromisoformat(period["end"])
    required = required_signers(profile, start)
    check_signers_known(required, signers_given)             # b5-expected.md 2.2: an input error, before A1
    check_a1(period)
    signers = check_a4(required, signers_given)
    order = books_partners.partner_order(profile)
    b3 = books_report.report(data, profile, result)["periods"][i]
    b4 = books_partners.report(data, profile, result)
    shares = b4["periods"][i]
    accounts = [a for a in b4["current_accounts"] if a["period"] == label]
    idle = idle_partners(profile, period, start, end, order)  # B8: b8-expected.md 3.1
    accounts = [a for a in accounts if a["partner"] not in idle]
    drawings = {code: f"33{n}0" for n, code in enumerate(order, 1)}
    posted, _ = books.apply_adjustments(data["rows"], profile)
    schedule, loan_notes = loan_schedule(profile, period, end)
    position = books.has_opening(profile)                    # addendum 2, E1.5: the keys only with one
    debts, debt_notes = debt_schedule(profile, period)
    gifts, held = gifts_note(period, posted)
    total = b3["cash_flow"]["total"]
    income = sum((X(x["amount"]) for x in b3["profit_and_loss"]["lines"] if x["account"] in INCOME), Fraction(0))
    banks = joined([a["code"] for a in profile["accounts"]])
    return {
        "status_line": STATUS_LINE, "statement_status": COVER_STATUS, "client_code": data.get("client_code"),
        "client_name": data.get("client_name"), "entity": profile["entity"]["value"],
        "period": {"period": label, "start": period["start"], "end": period["end"]},
        "policies": list(POLICIES),
        "financial_position": without_idle(b3["financial_position"], idle, order),
        "loan_schedule": schedule,
        **({"opening_debts": debts} if position else {}),
        "income_heading": income_heading(income),
        "profit_and_loss": b3["profit_and_loss"],
        "partner_shares": shares,
        "notes": {
            "basis": (f"Cash-based reconstruction from the bank statements of {banks}. Every bank row is one journal "
                      "entry, and each account's ledger balance equals its statement balance at every month end of "
                      "the books."),
            "flags": period["flags"], "loans": loan_notes,
            **({"opening_debts": debt_notes} if position else {}),
            "family": family_note(profile, period, posted, drawings),
            "gifts": gifts, "gifts_held": held, "current_accounts": accounts},
        "cash_flow": cash_flow_obj(total, CASH_LINES),
        "supporting": {"lines": list(SUPPORTING), "bank_statements": bank_statements(profile, data["rows"], start, end),
                       "profile_records": profile_records(profile, data["rows"], start, end)},
        "attestation": {"wording": WORDING,
                        "signers": [{"signer": s["signer"], "role": "partner", "name": s["name"],
                                     "supplied_by": s["supplied_by"], "date": s["date"], "signature": None,
                                     "signed_on": None} for s in signers],
                        "signed": False, "note": NOTE},
    }


# ---------- markdown ----------

def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(r) + " |" for r in rows]


def bold(name, obj):
    return [f"**{name}**", f"**{obj['text']}**"]


def debt_cells(items):
    """Addendum 2, E1.1 and E1.4: the cells of the part 3 opening-debts table."""
    return [[x["debt"], x["counterparty"],
             "confirmed" if x["basis"] == "confirmed" else f"estimate, owner's estimate {x['owner_estimate']['text']}",
             x["at_start"]["text"], x["repaid"]["text"], x["interest_paid"]["text"], x["at_end"]["text"]]
            for x in items]


def markdown(st):
    p = st["period"]
    span = f"{p['start']} to {p['end']}"
    entity = st["client_name"] or st["client_code"]
    md = [st["status_line"], "", f"# Statement of accounts: {entity}, {p['period']}", "", "## 1. Cover", ""]
    md += table(["Item", "Detail"], [["Entity", entity], ["Client code", st["client_code"]],
                                      ["Entity type", st["entity"]], ["Period", f"{p['period']} ({span})"],
                                      ["Basis", BASIS], ["Status", st["statement_status"]]])
    md += ["", "## 2. Statement of accounting policies", ""] + [f"- {x}" for x in st["policies"]]

    fp = st["financial_position"]
    rows = [[x["name"], x["amount"]["text"]] for x in fp["assets"]] + [bold("Total assets", fp["total_assets"])]
    rows += [[x["name"], x["amount"]["text"]] for x in fp["liabilities"]]
    rows += [bold("Total liabilities", fp["total_liabilities"]), bold("Net assets", fp["net_assets"])]
    rows += [[x["name"], x["amount"]["text"]] for x in fp["equity"]]
    if fp["rounding_difference"] is not None:
        rows.append([ROUNDING, fp["rounding_difference"]["text"]])
    rows.append(bold("Total equity", fp["total_equity"]))
    md += ["", f"## 3. Statement of financial position at {p['end']}", ""] + table(["Line", "Amount"], rows)
    if st["loan_schedule"]:
        md += ["", "Loans owed (lender schedule):", ""]
        md += table(["Loan", "Lender", "Principal", "Received on", "At the start", "Received in the period",
                     "Principal repaid", "Interest paid", "At the end"],
                    [[x["loan"], x["lender"], x["principal"]["text"], x["received_on"], x["at_start"]["text"],
                      x["received"]["text"], x["principal_repaid"]["text"], x["interest_paid"]["text"],
                      x["at_end"]["text"]] for x in st["loan_schedule"]])
    elif not st.get("opening_debts"):
        md += ["", "No loans."]
    if st.get("opening_debts"):
        md += ["", "Opening debts owed:", ""]
        md += table(["Opening debt", "Counterparty", "Basis", "At the start", "Repaid in the period", "Interest paid",
                     "At the end"], debt_cells(st["opening_debts"]))

    pl = st["profit_and_loss"]
    by = {x["account"]: x["amount"]["text"] for x in pl["lines"]}
    rows = [[PL_NAMES[a], by[a]] for a in INCOME] + [bold("Total income", pl["total_income"])]
    rows += [[PL_NAMES[a], by[a]] for a in PL_NAMES if a not in INCOME]
    individual = st["entity"] == "individual"
    last = "Cash-basis profit of the business for the period" if individual else "Cash-basis profit for the period"
    rows += [bold("Total expenses", pl["total_expenses"]), bold(last, pl["profit"])]
    md += ["", f"## 4. {st['income_heading']}, {span}", ""] + table(["Line", "Amount"], rows)
    company = st["entity"] == "company"
    if individual:                                           # individual-expected.md 23.3, part 4
        ib = st["income_by_source"]
        rows = [[books_report.BUSINESS, ib["business"]["text"]]]
        rows += [[("Share of partnership profit: " if x["kind"] == "partnership_share" else "Dividends received: ")
                  + x["detail"], x["amount"]["text"]] for x in ib["sources"]]
        rows.append(bold("Total income from all sources", ib["total"]))
        md += ["", "Income by source:", ""] + table(["Source", "Amount"], rows)
        md += ["", f"Result for the period carried to the owner's capital account: {st['result_carried']['text']}."]
    elif company:                                            # company-expected.md 20.3, part 4
        md += ["", f"Result for the period carried to the retained result: {st['result_carried']['text']}."]
    else:
        sh = st["partner_shares"]
        md += ["", "Partners' shares of the cash-basis profit:", ""]
        md += table(["Partner", "Share", "Amount"], [[a["partner"], a["share"], a["amount"]["text"]]
                                                     for a in sh["allocation"] if a["share"] is not None])
        if sh["rounding_difference"] is not None:
            md += ["", f"{ROUNDING}: {sh['rounding_difference']['text']}"]

    n = st["notes"]
    md += ["", "## 5. Notes", "", "### 5.1 Basis of preparation", "", n["basis"], ""]
    if n["flags"]:
        md += ["Flags for the period:", ""] + [f"- {f['code']}: {f['text']}" for f in n["flags"]]
    else:
        md += ["Flags for the period: none."]
    md += ["", "### 5.2 Loans and interest", ""]
    debt_notes = n.get("opening_debts", [])
    if n["loans"] or debt_notes:
        md += [f"- {x['loan']} ({x['lender']}): rows in the period {', '.join(x['rows'])}" if x["rows"]
               else f"- {x['loan']} ({x['lender']}): no rows in the period." for x in n["loans"]]
        md += [f"- {x['debt']} ({x['counterparty']}): rows in the period {', '.join(x['rows'])}" if x["rows"]
               else f"- {x['debt']} ({x['counterparty']}): no rows in the period." for x in debt_notes]
        md += [f"- {x['loan']} ({x['lender']}) is a personal loan: its interest is in drawings, not in the business "
               "result." for x in n.get("personal_loans", [])]   # individual-expected-addendum.md P1.6
        md += [f"- F1: {f['text']}" for f in n["flags"] if f["code"] == "F1"]
    else:
        md += ["No loans."]
    md += ["", "### 5.3 Family and related-party transfers", ""]
    if n["family"] and individual:                           # individual-expected.md 23.3 (5.3)
        md += table(["Counterparty", "Held in", "Paid out against the held balance", "Family support paid (to drawings)",
                     "Family support received (to equity)", "Held at the end", "Rows"],
                    [[x["counterparty"], x["held_in"]["text"], x["paid_out"]["text"], x["family_support_paid"]["text"],
                      x["family_support_received"]["text"], x["held_at_end"]["text"], ", ".join(x["rows"]) or "none"]
                     for x in n["family"]])
    elif n["family"]:
        who, to = (("Director (loan account)", "Family support (to the loan account)") if company
                   else ("Partner (drawings)", "Family support (to drawings)"))
        md += table(["Counterparty", who, "Held in", "Paid out against the held balance", to, "Held at the end",
                     "Rows"],
                    [[x["counterparty"], x["partner"], x["held_in"]["text"], x["paid_out"]["text"],
                      x["family_support"]["text"], x["held_at_end"]["text"], ", ".join(x["rows"]) or "none"]
                     for x in n["family"]])
    else:
        md += ["No family or related-party transfers in the period."]
    if n["gifts"]:
        md += [""] + table(["Gift giver", "Received in the period", "Rows"],
                           [[g["giver"], g["received"]["text"], ", ".join(g["rows"])] for g in n["gifts"]])
    if n.get("gifts_given"):                                 # B7: gifts given (individual-expected.md 23.3)
        md += [""] + table(["Gift recipient", "Given in the period", "Rows"],
                           [[g["recipient"], g["given"]["text"], ", ".join(g["rows"])] for g in n["gifts_given"]])
    if n["gifts_held"] is not None and individual:          # B7: the company wording
        md += ["", f"Gifts held in equity at the period end: {n['gifts_held']['text']}."]
    elif n["gifts_held"] is not None and company:            # addendum 5, M5
        md += ["", f"Gifts held in equity at the period end: {n['gifts_held']['text']}."]
    elif n["gifts_held"] is not None:
        md += ["", f"Gifts held in equity at the period end: {n['gifts_held']['text']} (not allocated to partners)."]
    if n.get("family_support_held") is not None:            # B7
        md += ["", f"Family support received held in equity at the period end: {n['family_support_held']['text']}."]
    if not n["gifts"] and n["gifts_held"] is None:
        md += ["", "No gifts received."]

    def family(a):
        if X(a["family_support"]) == 0:
            return "none"
        return f"{a['family_support']['text']} ({', '.join(a['family_support_rows'])})"
    if individual:                                           # individual-expected.md 23.3, notes 5.4 to 5.6
        oc = n["owner_capital"]

        def of(amount, rows):
            return "none" if X(amount) == 0 else f"{amount['text']} ({', '.join(rows)})"
        md += ["", "### 5.4 Owner's capital account", ""]
        md += table(["Opening", "Capital introduced", "Result for the period", "Drawings", "Of which family support paid",
                     "Of which gifts given", "Closing"],
                    [[oc["opening"]["text"], oc["capital_introduced"]["text"], oc["result"]["text"],
                      oc["drawings"]["text"], of(oc["family_support"], oc["family_support_rows"]),
                      of(oc["gifts_given"], oc["gifts_given_rows"]), oc["closing"]["text"]]])
        md += ["", "### 5.5 Partnership shares", ""]
        if n["partnerships"]:
            md += table(["Partnership", "At the start", "Share brought in", "Cash drawn", "At the end", "Share items",
                         "Rows"],
                        [[x["partnership"], x["at_start"]["text"], x["share_brought_in"]["text"], x["cash_drawn"]["text"],
                          x["at_end"]["text"], ", ".join(x["share_items"]) or "none", ", ".join(x["rows"]) or "none"]
                         for x in n["partnerships"]])
            md += ["", "The share brought in is income of the period (part 4). The cash drawn is not income: it reduces "
                       "the share not yet drawn, so the share is counted once."]
        else:
            md += ["No partnership shares in the period."]
        md += ["", "### 5.6 Dividends received", ""]
        if n["dividends"]:
            md += table(["Payer", "Received in the period", "Rows"],
                        [[d["payer"], d["received"]["text"], ", ".join(d["rows"])] for d in n["dividends"]])
            md += ["", "Dividends are shown at the cash received. Any tax deducted at source, and the gross amount, are "
                       "for the accountant."]
        else:
            md += ["No dividends received."]
    elif company:                                            # company-expected.md 20.3, note 5.4
        rr = n["retained_result"]
        md += ["", "### 5.4 Directors' loan accounts and retained result", ""]
        md += table(["Director", "Opening", "Paid in", "Paid out", "Of which family support", "Closing"],
                    [[a["director"], a["opening"]["text"], a["paid_in"]["text"], a["paid_out"]["text"], family(a),
                      a["closing"]["text"]] for a in n["directors"]])
        md += ["", f"Retained result: brought forward {rr['brought_forward']['text']}, result for the period "
                   f"{rr['result']['text']}, carried forward {rr['carried_forward']['text']}."]
    else:
        md += ["", "### 5.4 Drawings and current accounts", ""]
        md += table(["Partner", "Opening", "Share of profit", "Drawings", "Of which family support", "Closing",
                     "Rounding difference"],
                    [[a["partner"], a["opening"]["text"], "not in force" if a["share"] is None else a["share"]["text"],
                      a["drawings"]["text"], family(a), a["closing"]["text"],
                      "none" if a["rounding_difference"] is None else a["rounding_difference"]["text"]]
                     for a in n["current_accounts"]])

    cf = st["cash_flow"]
    md += ["", f"## 6. Statement of cash flows, {span}", "",
           "Built from the monthly cash-flow view. Transfers between own accounts and reversed pairs are left out "
           "(net nil).", ""]
    md += table(["Line", "Amount"], [["Cash at the start of the period", cf["cash_at_start"]["text"]]]
                + [[x["line"], x["amount"]["text"]] for x in cf["lines"]]
                + [bold("Net cash flow for the period", cf["net"]), bold("Cash at the end of the period",
                                                                         cf["cash_at_end"])])

    su = st["supporting"]
    md += ["", "## 7. Supporting schedules and attestation", "", "### 7.1 Supporting schedules", ""]
    md += [f"- {x}" for x in su["lines"]]
    if company:                                              # company-expected.md 20.3 (7.1), addendum G2
        sc = su["small_company_test"]
        md += [f"- Small-company test (tax tests, YA {sc['year_of_assessment']}, {sc['regime']}): {sc['result']}; "
               f"gross turnover {sc['gross_turnover']['text']}, total fixed assets {sc['total_fixed_assets']['text']}, "
               f"professional services {str(sc['professional_services']).lower()}.",
               f"- Books' cash-basis total income for the period, for comparison: {sc['books_total_income']['text']}."]
    md += ["", "### 7.2 Evidence index (by reference only)", "", "Bank and wallet statements:", ""]
    md += table(["Account", "Ledger", "Name", "Rows in the period", "First row", "Last row",
                 "Closing statement balance"],
                [[b["account"], b["ledger"], b["name"], str(b["rows"]), b["first_row"] or "none",
                  b["last_row"] or "none", b["closing_statement_balance"]["text"]] for b in su["bank_statements"]])
    md += ["", "Books profile records relied on:", ""]
    md += table(["Record", "Detail", "Supplied by", "Date"],
                [[r["record"], r["detail"], r["supplied_by"], r["date"]] for r in su["profile_records"]])
    at = st["attestation"]
    md += ["", "### 7.3 Attestation (unsigned)", "", at["wording"], ""]
    md += table(["Signer", "Name", "Signature", "Date"],
                [["Taxpayer", s["name"], "not signed", "not dated"] if individual
                 else [f"Partner {s['signer']}", s["name"], "not signed", "not dated"] if not company
                 else [f"Director {s['signer']}", s["name"], "not signed", "not dated"] for s in at["signers"]])
    md += ["", at["note"]]
    return "\n".join(md) + "\n"


# ---------- command line ----------

def render_stop(err):
    return "\n".join([STATUS_LINE, f"Stop: {err.code}", f"Reason: {A_REASONS[err.code]}",
                      f"Row or input: {err.ref}", f"Detail: {err.reason}"]) + "\n"


def run(data, label, signers_given=None, profile_path=None, tax=None):
    """Returns the statement; raises BooksStop, StatementStop or InputError. tax: a loaded tax-tests result."""
    if profile_path is not None:
        profile = load_books_profile(profile_path)
    elif "books_profile" not in data:
        stop("B1", "books profile missing", "books_profile")
    else:
        profile = data["books_profile"]
        check_profile(profile)
    books.check_supported(profile)
    company = profile["entity"]["value"] == "company"
    if company and tax is None:                              # company-expected.md 21.3
        raise InputError("input error: a company statement needs --tax-tests (the tax_tests.py result for the year)")
    if not company and tax is not None:
        raise InputError("input error: --tax-tests is for a company statement")
    result = books.build(data, profile)
    return statement(data, profile, result, label, signers_given, tax)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    p = argparse.ArgumentParser(prog="statement_of_accounts.py", description="Draft statement of accounts for one "
                                "books period, for the taxpayer to attest and the accountant to review (not audited, "
                                "not attested, not tax advice).")
    p.add_argument("input")
    p.add_argument("--period", required=True)
    p.add_argument("--attestation", default=None)
    p.add_argument("--tax-tests", dest="tax_tests", default=None)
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
        signers_given = None if args.attestation is None else load_attestation(args.attestation)
        tax = None if args.tax_tests is None else load_tax_tests(args.tax_tests)
    except InputError as err:
        print(str(err), file=sys.stderr)
        return 1
    except (OSError, ValueError) as err:
        print(f"input error: {err}", file=sys.stderr)
        return 1
    try:
        st = run(data, args.period, signers_given, args.profile, tax)
    except BooksStop as err:
        sys.stdout.write(books.render_stop(err))
        return 3
    except StatementStop as err:
        sys.stdout.write(render_stop(err))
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
    md_path, json_path = out / "statement-of-accounts.md", out / "statement-of-accounts.json"
    md_path.write_bytes(markdown(st).encode("utf-8"))
    json_path.write_bytes((json.dumps(st, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    p_ = st["period"]
    print(STATUS_LINE)
    print(f"Wrote {md_path}")
    print(f"Wrote {json_path}")
    print(f"Statement of accounts: {st['client_code']}, period {p_['period']} ({p_['start']} to {p_['end']}). "
          "Draft for review, unsigned.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
