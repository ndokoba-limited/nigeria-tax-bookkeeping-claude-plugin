"""Consolidated relief allowance and personal income tax bands (PITA s.33(1), Sixth Schedule; rows OL-006, OL-007, OL-010 to OL-017)."""
from fractions import Fraction

import money
import ref_rows
from basis_periods import StopRun
from capital_allowances import check_row

ROWS = {
    "OL-006": ("of gross income (higher)", "plus"),
    "OL-007": ("gross income for cra",),
    "OL-010": ("tax-exempt deductions",),
    "OL-011": ("pension contribution",),
}
BAND_ROWS = ["OL-012", "OL-013", "OL-014", "OL-015", "OL-016", "OL-017"]
BAND_WORDING = ("pit band",)
BAND_FIRST_WORD = {"OL-012": "first", "OL-013": "next", "OL-014": "next", "OL-015": "next", "OL-016": "next", "OL-017": "above"}
RELIEF_KEYS = ["pension_contribution", "exempt_deductions", "nhf_contribution", "nhis_contribution",
               "life_assurance_premium", "national_pension_contribution", "gratuities"]


def stop(code, reason, ref):
    raise StopRun(code, reason, ref)


def check_reliefs(inputs):
    # S24: any OL-010 or OL-011 amount, at the top level or on a partner
    for key in RELIEF_KEYS:
        if key in inputs:
            stop("S24", "reliefs not supported in this build (OL-010, OL-011); CRA base taken as total income", key)
    for j, p in enumerate(inputs.get("partners") or [], start=1):
        for key in RELIEF_KEYS:
            if isinstance(p, dict) and key in p:
                stop("S24", "reliefs not supported in this build (OL-010, OL-011); CRA base taken as total income",
                     f"partners[{j}].{key}")


def cra_parts(rows, ya):
    row = check_row(rows, "OL-006", ya, ROWS["OL-006"])
    try:
        floor = Fraction(ref_rows.naira(row.figure))                 # exactly one naira amount
    except ref_rows.RefRowError as err:
        stop("S4", str(err), "OL-006")
    words = [w for w in row.figure.split() if "%" in w]
    if len(words) != 2:
        stop("S4", f"OL-006 figure must have exactly two rates, found {len(words)}", "OL-006")
    tokens = row.figure.split()
    plus_at = [i for i, w in enumerate(tokens) if w.strip(",.;").lower() == "plus"]
    rate_at = [i for i, w in enumerate(tokens) if "%" in w]
    if len(plus_at) != 1 or not rate_at[0] < plus_at[0] < rate_at[1]:
        stop("S4", "OL-006 figure must read '<amount> or <rate> ... plus <rate>' (one rate either side of 'plus')", "OL-006")
    try:
        alt_rate = money.parse_rate(words[0])     # the "1%" that competes with the naira amount (higher of the two)
        plus_rate = money.parse_rate(words[1])    # the "20%" added on top
    except money.MoneyError as err:
        stop("S4", str(err), "OL-006")
    return floor, alt_rate, plus_rate


def bands(rows, ya):
    # returns [(lower, upper or None, rate, row_id)], built cumulatively from the rows in BAND_ROWS order
    out = []
    lower = Fraction(0)
    for row_id in BAND_ROWS:
        row = check_row(rows, row_id, ya, BAND_WORDING)
        words = row.figure.split()
        if not words or words[0].lower() != BAND_FIRST_WORD[row_id]:
            stop("S4", f"{row_id} figure must start with '{BAND_FIRST_WORD[row_id]}'", row_id)
        try:
            amount = Fraction(ref_rows.naira(row.figure))
            rate = money.rates_from_figure(row.figure, 1)[0]
        except (ref_rows.RefRowError, money.MoneyError) as err:
            stop("S4", str(err), row_id)
        if BAND_FIRST_WORD[row_id] == "above":
            if amount != lower:
                stop("S4", f"{row_id} 'above' amount {amount} does not match the cumulative threshold {lower}", row_id)
            out.append((lower, None, rate, row_id))
        else:
            out.append((lower, lower + amount, rate, row_id))
            lower = lower + amount
    return out


def band_tax(chargeable, band_list):
    lines = []
    total = Fraction(0)
    for lower, upper, rate, row_id in band_list:
        top = chargeable if upper is None else min(chargeable, upper)
        taxed = max(Fraction(0), top - lower)
        tax = taxed * rate
        lines.append({"row": row_id, "lower": lower, "upper": upper, "rate": rate, "amount_taxed": taxed, "tax": tax})
        total = total + tax
    return lines, total


def compute(total_income, rows, ya):
    for row_id in ["OL-007", "OL-010", "OL-011"]:
        check_row(rows, row_id, ya, ROWS[row_id])
    floor, alt_rate, plus_rate = cra_parts(rows, ya)
    gross = total_income                                             # gross income for CRA = total income (5d decision)
    cra = max(floor, alt_rate * gross) + plus_rate * gross           # OL-006
    chargeable = max(Fraction(0), total_income - cra)
    lines, tax = band_tax(chargeable, bands(rows, ya))
    return {"gross_income": gross, "cra": cra, "chargeable_income": chargeable, "bands": lines, "band_tax": tax,
            "rows": ["OL-006", "OL-007"] + BAND_ROWS}


def apply(inputs, rows, alloc_out):
    # alloc_out = partner_allocation.allocate(...); uses alloc_out["partners"][j]["years"][k]["ya"] and ["total_income"]
    check_reliefs(inputs)
    result = []
    for p in alloc_out["partners"]:
        result.append({"code": p["code"], "years": [dict(compute(line["total_income"], rows, line["ya"]), ya=line["ya"])
                                                    for line in p["years"]]})
    return {"partners": result}
