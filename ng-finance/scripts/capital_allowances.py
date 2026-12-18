"""Initial and annual allowances per asset, wholly business (PITA Fifth Schedule; rows OL-093 to OL-101)."""
from datetime import date
from fractions import Fraction

import money
import ref_rows
from basis_periods import StopRun, item, iso_date

CLASS_ROWS = ["OL-104", "OL-105", "OL-106", "OL-107", "OL-108", "OL-109",
              "OL-110", "OL-111", "OL-112", "OL-113", "OL-114", "OL-115"]
OPEN_CLASS_ROWS = ["OL-108", "OL-111"]
ROWS = {
    "OL-093": ("qualifying expenditure classes",),
    "OL-094": ("deemed incurred on the first day of trade",),
    "OL-096": ("initial allowance", "first used"),
    "OL-097": ("connected seller",),
    "OL-098": ("annual allowance", "after deducting initial allowance"),
    "OL-099": ("written-down value",),
    "OL-100": ("end of the basis period", "in use"),
    "OL-101": ("residue",),
}
CLASS_WORDING = ("initial; annual",)


def check_row(rows, row_id, ya, phrases):
    try:
        row = ref_rows.get(rows, row_id, ya)
        ref_rows.require_wording(row, *phrases)
        return row
    except ref_rows.RefRowError as exc:
        if str(exc).startswith("wording changed"):
            raise StopRun("S4", str(exc), row_id) from exc
        raise StopRun("S3", str(exc), row_id) from exc


def schedule(inputs, rows, periods):
    years = [p["ya"] for p in periods]
    commencement = iso_date(item(inputs.get("commencement_date"), "commencement_date"), "commencement_date")
    for ya in years:
        for row_id in ["OL-093", "OL-096", "OL-098", "OL-099", "OL-100", "OL-101"]:
            check_row(rows, row_id, ya, ROWS[row_id])
    retention = Fraction(ref_rows.naira(check_row(rows, "OL-099", years[0], ROWS["OL-099"]).figure))

    assets = inputs.get("assets")
    if not isinstance(assets, list):
        raise StopRun("S5", "assets must be a list", "assets")
    result = []
    for i, asset in enumerate(assets, start=1):
        ref = f"assets[{i}]"
        if not isinstance(asset, dict):
            raise StopRun("S5", "asset must be an object", ref)

        class_row = item(asset.get("class_row"), ref + ".class_row")
        if not isinstance(class_row, str) or class_row not in CLASS_ROWS:
            raise StopRun("S9", "unknown asset class (must be one of OL-104 to OL-115)", ref + ".class_row")
        if class_row in OPEN_CLASS_ROWS:
            raise StopRun("S8", "OPEN row: no Table II line", class_row)

        connected = item(asset.get("connected_seller"), ref + ".connected_seller")
        if not isinstance(connected, bool):
            raise StopRun("S5", "connected_seller must be true or false", ref + ".connected_seller")
        if connected:
            check_row(rows, "OL-097", years[0], ROWS["OL-097"])
            raise StopRun("S10", "initial allowance set by the tax authority (OL-097)", ref + ".connected_seller")

        try:
            cost = money.amount(item(asset.get("cost"), ref + ".cost"), ref + ".cost")
        except money.MoneyError as err:
            raise StopRun("S5", str(err), ref + ".cost") from err
        incurred = iso_date(item(asset.get("date_incurred"), ref + ".date_incurred"), ref + ".date_incurred")
        first_used = iso_date(item(asset.get("date_first_used"), ref + ".date_first_used"), ref + ".date_first_used")
        asset_rows = [class_row, "OL-096", "OL-098", "OL-100", "OL-101"]

        deemed = False
        if incurred < commencement:
            check_row(rows, "OL-094", years[0], ROWS["OL-094"])
            incurred = commencement
            deemed = True
            asset_rows.append("OL-094")
        if first_used < incurred:
            raise StopRun("S5", "asset first used before it was incurred", ref + ".date_first_used")

        node = asset.get("disposal")
        if isinstance(node, dict) and set(node) == {"value", "supplied_by", "date"}:
            if item(node, ref + ".disposal") is not None:
                raise StopRun("S5", "disposal must be null or {disposal_date, disposal_value}", ref + ".disposal")
            disposal_date = None
        elif isinstance(node, dict) and set(node) == {"disposal_date", "disposal_value"}:
            disposal_date = iso_date(item(node["disposal_date"], ref + ".disposal.disposal_date"),
                                     ref + ".disposal.disposal_date")
            if disposal_date < first_used:
                raise StopRun("S5", "asset disposed of before it was first used", ref + ".disposal.disposal_date")
        else:
            raise StopRun("S5", "disposal must be null or {disposal_date, disposal_value}", ref + ".disposal")

        first_ya = None
        for p in periods:
            if p["start"] <= first_used <= p["end"]:
                first_ya = p["ya"]
        if first_ya is None:
            raise StopRun("S18", "asset first used outside the basis periods computed", ref + ".date_first_used")

        row = check_row(rows, class_row, first_ya, CLASS_WORDING)
        try:
            initial_rate, annual_rate = money.rates_from_figure(row.figure, 2)
        except money.MoneyError as err:
            raise StopRun("S4", str(err), class_row) from err

        initial_amount = initial_rate * cost
        annual_amount = annual_rate * (cost - initial_amount)

        residue = cost
        years_out = []
        disposal_ya = None
        gone = False
        for p in periods:
            ya, end = p["ya"], p["end"]
            if ya < first_ya:
                years_out.append({"ya": ya, "initial": Fraction(0), "annual": Fraction(0),
                                  "residue_end": None, "in_use_at_end": False, "note": "not yet in use"})
                continue
            if gone:
                years_out.append({"ya": ya, "initial": Fraction(0), "annual": Fraction(0),
                                  "residue_end": None, "in_use_at_end": False, "note": "disposed of"})
                continue
            in_use_at_end = disposal_date is None or disposal_date > end
            initial = initial_amount if (ya == first_ya and in_use_at_end) else Fraction(0)
            annual = annual_amount if in_use_at_end else Fraction(0)
            if residue - initial - annual < retention:
                annual = max(Fraction(0), residue - initial - retention)
            residue = residue - initial - annual
            note = ""
            if not in_use_at_end:
                disposal_ya, gone, note = ya, True, "disposed of in this basis period: no allowance (OL-100); balancing adjustment in D3"
            years_out.append({"ya": ya, "initial": initial, "annual": annual, "residue_end": residue,
                              "in_use_at_end": in_use_at_end, "note": note})

        result.append({"id": asset.get("id"), "class_row": class_row, "cost": cost,
                       "incurred": incurred, "deemed_incurred": deemed, "first_used": first_used,
                       "first_use_ya": first_ya, "initial_rate": initial_rate, "annual_rate": annual_rate,
                       "disposal_date": disposal_date, "disposal_ya": disposal_ya,
                       "residue_at_disposal": residue if disposal_ya is not None else None,
                       "years": years_out, "rows": asset_rows})
    return result


def totals(result):
    out = {}
    for a in result:
        for y in a["years"]:
            out[y["ya"]] = out.get(y["ya"], Fraction(0)) + y["initial"] + y["annual"]
    return out
