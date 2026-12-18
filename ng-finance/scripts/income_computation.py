"""Income computation for a partnership under PITA, YA 2023 to 2025: input checks, the fixed stop order, minimum tax and the
result for the report (D6b). Exact values only."""
from fractions import Fraction

import money
import ref_rows
import basis_periods
import capital_allowances
import ca_disposals
import partner_allocation
import pit_reliefs_bands
from basis_periods import StopRun, item
from capital_allowances import check_row

DOC_KEYS = {"client_code", "client_name", "inputs"}
RELIEF_KEYS = set(pit_reliefs_bands.RELIEF_KEYS)
INPUT_KEYS = {"entity", "years_of_assessment", "commencement_date", "agro_allied_or_manufacturing", "accounting_periods",
              "partners", "assets", "basis_periods", "cessation_date", "life_insurance_premium", "partner_changes"} | RELIEF_KEYS
PERIOD_KEYS = {"period", "start", "end", "adjusted_profit"}
BASIS_KEYS = {"ya", "start", "end"}
PARTNER_KEYS = {"code", "share", "no_other_income", "other_assessable_income", "salary_and_interest_on_capital_nil",
                "employment_income_at_or_below_minimum_wage", "life_insurance_premium"} | RELIEF_KEYS
ASSET_KEYS = {"id", "description", "class_row", "cost", "date_incurred", "date_first_used", "business_use_share",
              "connected_seller", "disposal"}
DISPOSAL_KEYS = {"disposal_date", "disposal_value"}
ITEM_KEYS = {"value", "supplied_by", "date"}
LINE_KEYS = ["profit_share", "charge_share", "allowance_share", "total_income", "tax_payable"]   # reconciliation lines
STEPS = [("a", "structure and unknown keys"), ("b", "entity"), ("c", "unsupported inputs"), ("d", "basis periods"),
         ("e", "years from the commencement year"), ("f", "capital allowances"), ("g", "part use and disposals"),
         ("h", "allocation to partners"), ("i", "CRA and bands"), ("j", "minimum-wage flag and minimum tax")]


def stop(code, reason, ref):
    raise StopRun(code, reason, ref)


def check_keys(node, allowed, path):
    # node must be a dict whose keys are all in allowed; the first unknown key (in the node's own order) stops S5
    if not isinstance(node, dict): stop("S5", f"{path} must be an object", path)
    for key in node:
        if key not in allowed: stop("S5", f"unknown key '{key}'", f"{path}.{key}" if path else key)


def validate_document(document):
    # step (a), part 1: unknown keys at every level
    check_keys(document, DOC_KEYS, "")
    if "inputs" not in document: stop("S5", "document has no inputs", "inputs")
    if not isinstance(document.get("client_code"), str) or not document["client_code"]:
        stop("S5", "client_code must be non-empty text", "client_code")
    if "client_name" in document and not isinstance(document["client_name"], str):
        stop("S5", "client_name must be text", "client_name")
    inputs = document["inputs"]
    check_keys(inputs, INPUT_KEYS, "inputs")
    for k, ap in enumerate(inputs.get("accounting_periods") or [], start=1):
        check_keys(ap, PERIOD_KEYS, f"inputs.accounting_periods[{k}]")
    for k, b in enumerate(inputs.get("basis_periods") or [], start=1):
        check_keys(b, BASIS_KEYS, f"inputs.basis_periods[{k}]")
    for j, p in enumerate(inputs.get("partners") or [], start=1):
        check_keys(p, PARTNER_KEYS, f"inputs.partners[{j}]")
    for i, a in enumerate(inputs.get("assets") or [], start=1):
        check_keys(a, ASSET_KEYS, f"inputs.assets[{i}]")
        d = a.get("disposal")
        if isinstance(d, dict) and set(d) != ITEM_KEYS:
            check_keys(d, DISPOSAL_KEYS, f"inputs.assets[{i}].disposal")
    return inputs


def provenance(inputs):
    # step (a), part 2: walk every input item in document order; returns [{"path", "supplied_by", "date"}]
    # A dict is an ITEM if it has the key "value"; it must then have exactly ITEM_KEYS, a non-empty str supplied_by
    # and an ISO date (use basis_periods.item to check), else S5 naming the path.
    out = []
    def walk(node, path):
        if isinstance(node, dict):
            if "value" in node:
                item(node, path)                                   # raises S5 if malformed
                out.append({"path": path, "supplied_by": node["supplied_by"], "date": node["date"]})
                return
            for key, child in node.items():
                walk(child, f"{path}.{key}")
        elif isinstance(node, list):
            for n, child in enumerate(node, start=1):
                walk(child, f"{path}[{n}]")
    walk(inputs, "inputs")
    return out


def check_unsupported(inputs, rows):
    # steps (b) and (c)
    entity = item(inputs.get("entity"), "entity")
    if entity != "partnership":
        stop("S19", f"this build covers partnerships only, got {entity!r}", "entity")
    if "cessation_date" in inputs:
        stop("S7", "cessation not supported in this build (OL-005, OL-124)", "cessation_date")
    if "life_insurance_premium" in inputs:
        stop("S16", "life insurance premium not supported in this build (OL-008, OL-009)", "life_insurance_premium")
    for j, p in enumerate(inputs.get("partners") or [], start=1):
        if "life_insurance_premium" in p:
            stop("S16", "life insurance premium not supported in this build (OL-008, OL-009)", f"partners[{j}].life_insurance_premium")
    if "partner_changes" in inputs:
        stop("S17", "partner changes not supported in this build (OL-120)", "partner_changes")
    pit_reliefs_bands.check_reliefs(inputs)                           # S24


def check_years_chain(inputs, periods):
    # step (e): years must be consecutive and start at the commencement year
    years = [p["ya"] for p in periods]
    start_year = basis_periods.iso_date(item(inputs["commencement_date"], "commencement_date"), "commencement_date").year
    if start_year < 2023:
        stop("S18", "commencement before 2023 is not supported in this build (brought-forward allowances before 2023 "
                    "are not computed)", "years_of_assessment")
    if years != list(range(start_year, start_year + len(years))):
        stop("S18", "brought-forward chain needs the commencement year onward: years_of_assessment must be consecutive "
                    f"and start at {start_year}", "years_of_assessment")


def minimum_wage_flags(inputs, rows, years):
    # step (j), part 1: S15
    for j, p in enumerate(inputs["partners"], start=1):
        ref = f"partners[{j}].employment_income_at_or_below_minimum_wage"
        flag = item(p.get("employment_income_at_or_below_minimum_wage"), ref)
        if not isinstance(flag, bool): stop("S5", "must be true or false", ref)
        if flag:
            check_row(rows, "OL-019", years[0], ("minimum-wage",))       # the row text is hyphenated
            check_row(rows, "OL-020", years[0], ("minimum wage",))
            stop("S15", "minimum-wage exemption may apply; the National Minimum Wage amount is OPEN (OL-019, OL-020, OL-021)", ref)


def minimum_tax_rate(rows, ya):
    row = check_row(rows, "OL-018", ya, ("minimum tax", "total income"))
    words = [w for w in row.figure.split() if "%" in w]
    if len(words) != 1: stop("S4", f"OL-018 figure must have exactly one rate, found {len(words)}", "OL-018")
    try: return money.parse_rate(words[0])
    except money.MoneyError as err: stop("S4", str(err), "OL-018")


def compute(document, rows, assume, ref_dir):
    # Any StopRun leaving this function carries .step, the letter of the step (STEPS) that raised it.
    step = "a"
    try:
        # (a) structure, unknown keys, provenance
        inputs = validate_document(document)
        prov = provenance(inputs)
        # (b) entity, (c) unsupported inputs
        step = "b"
        entity = item(inputs.get("entity"), "entity")
        if entity != "partnership":
            stop("S19", f"this build covers partnerships only, got {entity!r}", "entity")
        step = "c"
        check_unsupported(inputs, rows)
        # (d) basis periods
        step = "d"
        periods = basis_periods.derive(inputs, rows)
        years = [p["ya"] for p in periods]
        # (e) years chain
        step = "e"
        check_years_chain(inputs, periods)
        # (f) allowances, (g) part use and disposals, (h) allocation, (i) CRA and bands
        step = "f"
        sched = capital_allowances.schedule(inputs, rows, periods)
        step = "g"
        ca_out = ca_disposals.apply(inputs, rows, periods, sched)
        step = "h"
        alloc = partner_allocation.allocate(inputs, rows, periods, ca_out, assume)
        step = "i"
        pit = pit_reliefs_bands.apply(inputs, rows, alloc)
        # (j) S15, then minimum tax per partner per YA (S14, strict)
        step = "j"
        minimum_wage_flags(inputs, rows, years)
        rates = {ya: minimum_tax_rate(rows, ya) for ya in years}
        computation = []
        for a_p, t_p in zip(alloc["partners"], pit["partners"]):
            lines = []
            for a_line, t_line in zip(a_p["years"], t_p["years"]):
                ya = a_line["ya"]
                min_tax = rates[ya] * a_line["total_income"]
                if min_tax > t_line["band_tax"]:
                    stop("S14", f"minimum tax binds for partner {a_p['code']} in YA {ya} (1% of total income exceeds band tax); "
                                "'total income' for minimum tax is not defined in a tabled row", "OL-018")
                line = dict(a_line)
                line.update({"gross_income": t_line["gross_income"], "cra": t_line["cra"],
                             "chargeable_income": t_line["chargeable_income"], "bands": t_line["bands"],
                             "band_tax": t_line["band_tax"], "min_tax_rate": rates[ya], "min_tax": min_tax,
                             "min_tax_binds": False, "tax_payable": t_line["band_tax"],
                             "rows": a_line["rows"] + t_line["rows"] + ["OL-018"]})
                lines.append(line)
            computation.append({"code": a_p["code"], "share": a_p["share"], "years": lines})
    except StopRun as err:
        err.step = step
        raise

    # allowance schedule per asset per YA (D2 schedule joined with D3 part use and balancing items)
    allowances = []
    for s, d in zip(sched, ca_out["assets"]):
        allowances.append({"id": s["id"], "class_row": s["class_row"], "share": d["share"],
                           "years": [{"ya": sy["ya"], "initial": dy["initial"], "annual": dy["annual"],
                                      "balancing_allowance": dy["balancing_allowance"],
                                      "balancing_charge": dy["balancing_charge"], "residue_end": sy["residue_end"]}
                                     for sy, dy in zip(s["years"], d["years"])],
                           "rows": s["rows"] + d["rows"]})

    # partnership totals and reconciliation inputs (exact sums of the partner lines)
    totals = {}
    reconciliation = {}
    for k, ya in enumerate(years):
        lines = [c["years"][k] for c in computation]
        totals[ya] = {"adjusted_profit": sum(l["profit_share"] for l in lines),
                      "charges": sum(l["charge_share"] for l in lines),
                      "allowances": sum(l["allowance_share"] for l in lines),
                      "other_income": sum(l["other_income"] for l in lines),
                      "total_income": sum(l["total_income"] for l in lines),
                      "tax_payable": sum(l["tax_payable"] for l in lines)}
        reconciliation[ya] = {key: {"partners": [l[key] for l in lines], "total": sum(l[key] for l in lines)}
                              for key in LINE_KEYS}

    header = {"client_code": document["client_code"], "client_name": document.get("client_name"),
              "entity": item(inputs["entity"], "entity"), "years": years, "regime": "old law (PITA)",
              "reference_sha256": ref_rows.file_sha256(ref_dir),
              "assumptions": alloc["assumptions"], "tcc_notes": alloc["tcc_notes"], "notes": ca_out["notes"]}
    return {"header": header, "provenance": prov, "basis_periods": periods, "allowances": allowances,
            "allocation": alloc["partners"], "computation": computation, "totals": totals,
            "reconciliation": reconciliation}
