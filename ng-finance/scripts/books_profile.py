"""Read and check the Books profile from a client's <client>.local.md.

The profile is the first fenced ```json block under a heading that contains
"Books profile" (the "Categorise register" block is read separately by
client_register.py). Keys and shapes are fixed in
evals/books/hand/books-expected.md section 1.2; stop wording and order in
section 5. This module raises the profile stops, in this order:

    B1  profile missing, a key the script does not know, a missing key, an
        item without supplied_by and date, or a value of the wrong shape
    B9  entity is not partnership, company or individual
    B10 an amount that is negative or not a whole number of kobo

Cross-checks between the profile and the rows (accounts, periods, shares,
counterparties, loans, opening debts, assets) are the books script's (B2 to
B8). Job B2b adds the optional key opening_debts (work/step5.5/review/b2b/
opening-expected.md section 1.1; stops V1 to V10 there and in
opening-expected-r1.md section 8). Job B6 adds the list key directors (a
company only, and required for one) and the counterparty role shareholder
(work/step5.5/review/b6/company-expected.md sections 1 and 5). Job B7 adds,
for an individual only, the list key partnership_shares, the roles partnership
and dividend_payer, a required loans[].purpose (business or personal), and
refuses drawings_partner on an individual's family counterparty
(work/step5.5/review/b7/individual-expected.md sections 1 and 5, and its
addendum P1 and P4). For a partnership or a company loans[].purpose stays an
unknown key, and a family counterparty still needs drawings_partner.
"""
import datetime as dt
import re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

from money import MoneyError, load_json, share

ENTITIES = {"partnership", "company", "individual"}
ROLES = {"customer", "supplier", "lender", "family", "gift_giver", "shareholder"}
ROLES |= {"partnership", "dividend_payer"}                    # an individual (job B7)
PROVENANCE = {"supplied_by", "date"}
SCALARS = ("entity", "year_end", "commencement_date")
LISTS = {
    "periods": {"start", "end"},
    "accounts": {"code", "ledger", "name", "opened", "opening_balance"},
    "partners": {"code", "share", "from", "to"},
    "directors": {"code", "from", "to"},
    "counterparties": {"code", "role", "drawings_partner"},
    "loans": {"id", "lender", "ledger", "principal", "received_on", "repayments", "purpose"},
    "assets": {"id", "description", "cost", "row_id", "bought_on"},
    "adjustments": {"row_id", "category", "counterparty", "reason"},
    "opening_debts": {"id", "counterparty", "opening_basis", "amount", "owner_estimate", "ledger", "repayments"},
    "partnership_shares": {"id", "partnership", "partner", "start", "end", "amount", "source"},
}
OPTIONAL = {"counterparties": {"drawings_partner"}, "opening_debts": {"owner_estimate", "ledger", "repayments"}}
OPTIONAL["loans"] = {"purpose"}                              # an individual's loan (job B7, addendum P1.1)
OPTIONAL_LISTS = {"partners", "opening_debts"} | {"directors"} | {"partnership_shares"}  # partners: a partnership only; opening_debts:
#                                                                job B2b; directors: a company only (job B6)
TOP = set(SCALARS) | set(LISTS)
BASES = ("confirmed", "estimate")


class BooksStop(Exception):
    def __init__(self, code, reason, ref):
        super().__init__(f"{code}: {reason} ({ref})")
        self.code, self.reason, self.ref = code, reason, ref


def stop(code, reason, ref):
    raise BooksStop(code, reason, ref)


def load_books_profile(path):
    text = Path(path).read_text(encoding="utf-8")
    m = re.search(r"#+[^\n]*Books profile[^\n]*\n(?:(?!\n#).)*?```json\s*\n(.*?)\n```", text, flags=re.S | re.I)
    if not m:
        stop("B1", "books profile missing", str(path))
    try:
        profile = load_json(m.group(1))
    except (MoneyError, ValueError) as err:
        stop("B1", f"books profile is not valid JSON: {err}", str(path))
    check_profile(profile)
    return profile


def _date(value, ref, nullable=False):
    if value is None and nullable:
        return
    if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
        stop("B1", "must be a date YYYY-MM-DD", ref)
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        stop("B1", "must be a real date", ref)


def _text(value, ref, nullable=False):
    if value is None and nullable:
        return
    if not isinstance(value, str) or not value.strip():
        stop("B1", "must be non-empty text", ref)


def _number(value, ref):
    if isinstance(value, bool) or not isinstance(value, (int, Decimal)):
        stop("B1", "must be a number in naira", ref)


def _provenance(item, ref):
    _text(item.get("supplied_by"), f"{ref}.supplied_by")
    _date(item.get("date"), f"{ref}.date")


def _keys(node, allowed, required, ref):
    if not isinstance(node, dict):
        stop("B1", "must be an object", ref)
    for key in node:
        if key not in allowed:
            stop("B1", f"a key the script does not know: '{key}'", f"{ref}.{key}")
    for key in sorted(required):
        if key not in node:
            stop("B1", f"missing key '{key}'", f"{ref}.{key}")


def _shape(profile):
    ref = "books_profile"
    _keys(profile, TOP, TOP - OPTIONAL_LISTS, ref)
    for key in SCALARS:
        node = profile[key]
        _keys(node, {"value"} | PROVENANCE, {"value"} | PROVENANCE, f"{ref}.{key}")
        _provenance(node, f"{ref}.{key}")
    _text(profile["entity"]["value"], f"{ref}.entity.value")
    year_end = profile["year_end"]["value"]
    if not isinstance(year_end, str) or re.fullmatch(r"\d{2}-\d{2}", year_end) is None:
        stop("B1", "must be MM-DD", f"{ref}.year_end.value")
    _date(profile["commencement_date"]["value"], f"{ref}.commencement_date.value")
    entity = profile["entity"]["value"]
    if entity == "partnership" and "partners" not in profile:
        stop("B1", "missing key 'partners' (a partnership needs partners)", f"{ref}.partners")
    if entity in ENTITIES - {"partnership"} and "partners" in profile:
        stop("B1", "partners is for a partnership only", f"{ref}.partners")
    if entity == "company" and "directors" not in profile:
        stop("B1", "missing key 'directors' (a company needs directors)", f"{ref}.directors")
    if entity != "company" and "directors" in profile:
        stop("B1", "directors is for a company only", f"{ref}.directors")
    if entity != "individual" and "partnership_shares" in profile:      # individual-expected.md section 5
        stop("B1", "partnership_shares is for an individual only", f"{ref}.partnership_shares")
    for name, fields in LISTS.items():
        if name not in profile:
            continue
        items = profile[name]
        if not isinstance(items, list):
            stop("B1", "must be a list", f"{ref}.{name}")
        seen = set()
        for n, item in enumerate(items, 1):
            iref = f"{ref}.{name}[{n}]"
            allowed = fields | PROVENANCE
            _keys(item, allowed, allowed - OPTIONAL.get(name, set()), iref)
            _provenance(item, iref)
            _item(name, item, iref, entity)
            _individual(name, item, iref, entity)
            key = item.get("code") if name in ("accounts", "counterparties", "directors") else item.get("id")
            if key is not None:
                if key in seen:
                    stop("B1", f"'{key}' is listed twice", iref)
                seen.add(key)


def _item(name, item, ref, entity=None):
    if name == "periods":
        _date(item["start"], f"{ref}.start")
        _date(item["end"], f"{ref}.end")
    elif name == "accounts":
        for key in ("code", "ledger", "name"):
            _text(item[key], f"{ref}.{key}")
        _date(item["opened"], f"{ref}.opened")
        _number(item["opening_balance"], f"{ref}.opening_balance")
    elif name == "directors":
        _text(item["code"], f"{ref}.code")
        _date(item["from"], f"{ref}.from")
        _date(item["to"], f"{ref}.to", nullable=True)
    elif name == "partners":
        _text(item["code"], f"{ref}.code")
        try:
            share(item["share"], f"{ref}.share")
        except MoneyError as err:
            stop("B1", str(err), f"{ref}.share")
        _date(item["from"], f"{ref}.from")
        _date(item["to"], f"{ref}.to", nullable=True)
    elif name == "counterparties":
        _text(item["code"], f"{ref}.code")
        if item["role"] not in ROLES:
            stop("B1", f"role must be one of {', '.join(sorted(ROLES))}", f"{ref}.role")
        if item["role"] == "family" and entity == "individual":
            if "drawings_partner" in item:
                stop("B1", "drawings_partner is not used for an individual", f"{ref}.drawings_partner")
        elif item["role"] == "family":
            if "drawings_partner" not in item:
                stop("B1", "missing key 'drawings_partner' (a family counterparty needs one)", f"{ref}.drawings_partner")
            _text(item["drawings_partner"], f"{ref}.drawings_partner")
        elif "drawings_partner" in item:
            stop("B1", "drawings_partner is for a family counterparty only", f"{ref}.drawings_partner")
    elif name == "loans":
        for key in ("id", "lender", "ledger"):
            _text(item[key], f"{ref}.{key}")
        _number(item["principal"], f"{ref}.principal")
        _date(item["received_on"], f"{ref}.received_on")
        _repayments(item["repayments"], ref)
    elif name == "assets":
        for key in ("id", "description", "row_id"):
            _text(item[key], f"{ref}.{key}")
        _number(item["cost"], f"{ref}.cost")
        _date(item["bought_on"], f"{ref}.bought_on")
    elif name == "adjustments":
        for key in ("row_id", "category", "reason"):
            _text(item[key], f"{ref}.{key}")
        _text(item["counterparty"], f"{ref}.counterparty", nullable=True)
    elif name == "opening_debts":
        for key in ("id", "counterparty"):
            _text(item[key], f"{ref}.{key}")
        if item["opening_basis"] not in BASES:
            stop("B1", "must be confirmed or estimate", f"{ref}.opening_basis")
        if item["opening_basis"] == "confirmed":
            if item["amount"] is None:
                stop("B1", "a confirmed opening debt needs an amount", f"{ref}.amount")
            _number(item["amount"], f"{ref}.amount")
        else:
            if item["amount"] is not None:
                stop("B1", "an estimate has amount null; the figure goes in owner_estimate", f"{ref}.amount")
            if "owner_estimate" not in item:
                stop("B1", "missing key 'owner_estimate' (an estimate needs one)", f"{ref}.owner_estimate")
        if "owner_estimate" in item:
            _number(item["owner_estimate"], f"{ref}.owner_estimate")
        if "ledger" in item:
            _text(item["ledger"], f"{ref}.ledger")
        if "repayments" in item:
            _repayments(item["repayments"], ref)


def _individual(name, item, ref, entity):
    """Job B7 (individual-expected.md 1.3 and 1.5, addendum P1.1): the entity-dependent item rules."""
    if name == "loans" and entity == "individual":
        if "purpose" not in item:
            stop("B1", "missing key 'purpose' (an individual's loan needs one)", f"{ref}.purpose")
        if item["purpose"] not in ("business", "personal"):
            stop("B1", "must be business or personal", f"{ref}.purpose")
    elif name == "loans" and "purpose" in item:
        stop("B1", "a key the script does not know: 'purpose'", f"{ref}.purpose")
    if name == "partnership_shares":
        for key in ("id", "partnership", "partner", "source"):
            _text(item[key], f"{ref}.{key}")
        _date(item["start"], f"{ref}.start")
        _date(item["end"], f"{ref}.end")
        if item["start"] > item["end"]:
            stop("B1", "start is after end", f"{ref}.start")
        _number(item["amount"], f"{ref}.amount")


def _repayments(reps, ref):
    if not isinstance(reps, list):
        stop("B1", "must be a list", f"{ref}.repayments")
    for k, rep in enumerate(reps, 1):
        rref = f"{ref}.repayments[{k}]"
        _keys(rep, {"row_id", "interest"}, {"row_id", "interest"}, rref)
        _text(rep["row_id"], f"{rref}.row_id")
        _number(rep["interest"], f"{rref}.interest")


def _amounts(profile):
    ref = "books_profile"
    found = []
    for n, a in enumerate(profile["accounts"], 1):
        found.append((a["opening_balance"], f"{ref}.accounts[{n}].opening_balance"))
    for n, loan in enumerate(profile["loans"], 1):
        found.append((loan["principal"], f"{ref}.loans[{n}].principal"))
        for k, rep in enumerate(loan["repayments"], 1):
            found.append((rep["interest"], f"{ref}.loans[{n}].repayments[{k}].interest"))
    for n, asset in enumerate(profile["assets"], 1):
        found.append((asset["cost"], f"{ref}.assets[{n}].cost"))
    for n, debt in enumerate(profile.get("opening_debts", []), 1):
        if debt["amount"] is not None:
            found.append((debt["amount"], f"{ref}.opening_debts[{n}].amount"))
        if "owner_estimate" in debt:
            found.append((debt["owner_estimate"], f"{ref}.opening_debts[{n}].owner_estimate"))
        for k, rep in enumerate(debt.get("repayments", []), 1):
            found.append((rep["interest"], f"{ref}.opening_debts[{n}].repayments[{k}].interest"))
    for value, aref in found:
        exact = Fraction(str(value))
        if exact < 0:
            stop("B10", "an amount is negative", aref)
        if (exact * 100).denominator != 1:
            stop("B10", "an amount is not a whole number of kobo", aref)
    for n, item in enumerate(profile.get("partnership_shares", []), 1):   # signed: a loss share is negative
        if (Fraction(str(item["amount"])) * 100).denominator != 1:
            stop("B10", "an amount is not a whole number of kobo", f"{ref}.partnership_shares[{n}].amount")


def check_profile(profile):
    """Raises BooksStop B1, B9 or B10; returns None when the profile passes."""
    _shape(profile)
    if profile["entity"]["value"] not in ENTITIES:
        stop("B9", "entity type is not partnership, company or individual", "books_profile.entity")
    _amounts(profile)
    _table_text(profile)                                     # B8: b8-expected-addendum.md H1


# Job B8 (b8-expected.md 1.2, addendum H1): profile text printed in a markdown table may hold no pipe and no
# line break (the characters at which str.splitlines() breaks). B1, the last check of check_profile.
LINE_BREAKS = "\n\r\x0b\x0c\x1c\x1d\x1e\x85" + chr(0x2028) + chr(0x2029)
TABLE_TEXT = (("accounts", ("code", "name")), ("counterparties", ("code",)), ("partners", ("code", "supplied_by")),
              ("directors", ("code", "supplied_by")), ("loans", ("id", "supplied_by")),
              ("assets", ("id", "description", "supplied_by")), ("adjustments", ("reason", "supplied_by")),
              ("opening_debts", ("id", "supplied_by")),
              ("partnership_shares", ("id", "partner", "source", "supplied_by")))
TABLE_TEXT_DETAIL = "must not contain a pipe (|) or a line break"


def breaks_table(value):
    """True when value is text holding a pipe or a line-break character."""
    return isinstance(value, str) and ("|" in value or any(ch in LINE_BREAKS for ch in value))


def _table_text(profile):
    for name, keys in TABLE_TEXT:
        for n, item in enumerate(profile.get(name, []), 1):
            for key in keys:
                if breaks_table(item.get(key)):
                    stop("B1", TABLE_TEXT_DETAIL, f"books_profile.{name}[{n}].{key}")
