"""Part business use, disposals and balancing adjustments (PITA Fifth Schedule; rows OL-102, OL-103, OL-116, OL-117, OL-120, OL-121)."""
from fractions import Fraction

import money
import ref_rows
from basis_periods import StopRun, item
from capital_allowances import check_row

ROWS = {
    "OL-102": ("balancing allowance", "balancing charge", "capped at total allowances made"),
    "OL-103": ("disposal value", "net sale proceeds"),
    "OL-116": ("not qualifying expenditure",),
    "OL-117": ("partly private use",),
    "OL-120": ("partner joins or leaves",),
    "OL-121": ("no allowance unless claimed",),
}
NOTES = [
    "Assumption (OL-121): allowances are treated as claimed in every year.",
    "Assumption (OL-116, OL-103): asset costs are capital expenditure not deducted under PITA s.20; "
    "disposal_value is net proceeds or the open-market value as supplied.",
]


def business_share(asset, ref):
    node = asset.get("business_use_share")
    if node is None:
        raise StopRun("S11", "business_use_share missing: must be supplied by the accountant", ref + ".business_use_share")
    value = item(node, ref + ".business_use_share")
    if value == "0":
        return Fraction(0)
    try:
        return money.share(value, ref + ".business_use_share")      # "1/2", "3/4", "1": above 0, at most 1
    except money.MoneyError as err:
        raise StopRun("S11", "business_use_share must be a fraction from 0 to 1: " + str(err), ref + ".business_use_share")


def apply(inputs, rows, periods, sched):
    # periods = basis_periods.derive(...); sched = capital_allowances.schedule(...) (same asset order as inputs["assets"])
    years = [p["ya"] for p in periods]

    # Step 1. Partner changes (OL-120 is used only to stop)
    if "partner_changes" in inputs:
        check_row(rows, "OL-120", years[0], ROWS["OL-120"])
        raise StopRun("S17", "partner changes not supported in this build (deemed cessation)", "partner_changes")

    # Step 2. Rows relied on, for every year
    for ya in years:
        for row_id in ["OL-102", "OL-103", "OL-116", "OL-117", "OL-121"]:
            check_row(rows, row_id, ya, ROWS[row_id])

    assets = inputs["assets"]
    notes = list(NOTES)
    result = []
    totals = {ya: {"allowances": Fraction(0), "charges": Fraction(0)} for ya in years}
    for i, (asset, s) in enumerate(zip(assets, sched), start=1):
        ref = f"assets[{i}]"

        # Step 3. Business-use share (OL-117)
        share = business_share(asset, ref)

        # Step 4. Disposal value
        value = None
        if s["disposal_date"] is not None:
            vref = ref + ".disposal.disposal_value"
            raw = item(asset["disposal"].get("disposal_value"), vref)
            try:
                value = money.amount(raw, vref)          # negative, text, bool or null -> MoneyError
            except money.MoneyError as err:
                raise StopRun("S5", "disposal_value must be a non-negative amount: " + str(err), vref)

        # Step 5. Disposed asset with part use: not ruled
        if s["disposal_date"] is not None and share < 1:
            raise StopRun("S27", "share treatment of a balancing adjustment is not ruled (OL-117, OL-102)", ref + ".business_use_share")

        # Step 6. Allowances after part use, and the balancing item
        made = Fraction(0)                          # wholly-business allowances made before the disposal year
        rows_used = ["OL-117"]
        years_out = []
        for y in s["years"]:
            initial = y["initial"] * share
            annual = y["annual"] * share
            ba = Fraction(0)
            bc = Fraction(0)
            if s["disposal_ya"] is not None and y["ya"] == s["disposal_ya"]:
                residue = s["residue_at_disposal"]
                if residue > value:
                    ba = residue - value
                if value > residue:
                    bc = min(value - residue, made)          # capped at total allowances made (OL-102)
                rows_used = ["OL-117", "OL-102", "OL-103"]
            made = made + y["initial"] + y["annual"]
            years_out.append({"ya": y["ya"], "initial": initial, "annual": annual,
                              "balancing_allowance": ba, "balancing_charge": bc})
            totals[y["ya"]]["allowances"] += initial + annual + ba
            totals[y["ya"]]["charges"] += bc
        if s["disposal_date"] is not None and s["disposal_ya"] is None:
            notes.append(f"disposal of {s['id']} falls after YA {years[-1]}: "
                         "balancing item not computed in this run (OL-102)")
        result.append({"id": s["id"], "share": share, "disposal_value": value,
                       "allowances_made_before_disposal": made if s["disposal_ya"] is not None else None,
                       "years": years_out, "rows": rows_used})
    return {"assets": result, "totals": totals, "notes": notes}
