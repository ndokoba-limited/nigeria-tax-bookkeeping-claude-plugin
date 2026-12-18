"""Allocation to partners, the 66 2/3% cap and carry-forward (PITA s.8; Fifth Schedule paras 23, 24, 27; rows OL-001, OL-119, OL-122 to OL-128)."""
from fractions import Fraction

import money
import ref_rows
from basis_periods import StopRun, item
from capital_allowances import check_row

ROWS = {
    "OL-001": ("share of partnership income",),
    "OL-119": ("deemed person",),
    "OL-122": ("balancing charge added",),
    "OL-123": ("carried forward",),
    "OL-124": ("cessation",),
    "OL-125": ("capped", "agro-allied and manufacturing exempt"),
    "OL-126": ("agro-allied",),
    "OL-127": ("carried forward",),
    "OL-128": ("agreed profit share",),
}
ALLOWED_ASSUMPTIONS = {("OL-128", "agreed-share"), ("OL-127", "carry-forward")}
YEAR_KEYS = {"2023", "2024", "2025"}


def stop(code, reason, ref):
    raise StopRun(code, reason, ref)


def assumed_row(rows, row_id, ya, assume):
    try:
        row = ref_rows.get(rows, row_id, ya, assume)
        ref_rows.require_wording(row, *ROWS[row_id])
        return row
    except ref_rows.RefRowError as exc:
        if str(exc).startswith("wording changed"):
            stop("S4", str(exc), row_id)
        stop("S3", str(exc), row_id)


def allocate(inputs, rows, periods, ca_out, assume):
    # periods: list from basis_periods.derive (uses "ya", "adjusted_profit")
    # ca_out: dict from ca_disposals.apply (uses ca_out["totals"][ya]["allowances"] and ["charges"])
    # assume: dict {row_id: label} from --assume
    assume = dict(assume or {})
    years = [p["ya"] for p in periods]

    # Step 1. Assumption labels (S25)
    for row_id, label in assume.items():
        if (row_id, label) not in ALLOWED_ASSUMPTIONS:
            stop("S25", f"assumption not allowed: {row_id}={label} (allowed: OL-128=agreed-share, OL-127=carry-forward)",
                 f"--assume {row_id}={label}")

    # Step 2. Cessation (OL-124 is used only to stop)
    if "cessation_date" in inputs:
        check_row(rows, "OL-124", years[0], ROWS["OL-124"])
        stop("S7", "cessation not supported in this build (OL-124 carry-back)", "cessation_date")

    # Step 3. Rows relied on, and the cap fraction from OL-125's Figure (not hard-coded)
    for ya in years:
        for row_id in ["OL-001", "OL-119", "OL-122", "OL-123", "OL-125", "OL-126"]:
            check_row(rows, row_id, ya, ROWS[row_id])
    cap_row = check_row(rows, "OL-125", years[0], ROWS["OL-125"])
    try:
        cap_rate = money.rates_from_figure(cap_row.figure, 1)[0]
    except money.MoneyError as err:
        stop("S4", str(err), "OL-125")

    # Step 4. Shares (S20)
    partners = inputs.get("partners")
    if not isinstance(partners, list) or not partners:
        stop("S5", "partners must be a list", "partners")
    shares = []
    for j, p in enumerate(partners, start=1):
        sref = f"partners[{j}].share"
        try:
            shares.append(money.share(item(p.get("share"), sref), sref))
        except money.MoneyError as err:
            stop("S5", str(err), sref)
    if sum(shares) != 1:
        stop("S20", f"partner shares sum to {sum(shares)}, not exactly 1", "partners")

    # Step 5. Other income (S21) and the salary and interest declaration (S22), partner by partner
    other = []                                     # other[j-1][ya] = Fraction
    for j, p in enumerate(partners, start=1):
        pref = f"partners[{j}]"
        has_none = "no_other_income" in p
        has_block = "other_assessable_income" in p
        if has_none == has_block:
            stop("S21", "declare either no_other_income or other_assessable_income (one, not both)", pref)
        if has_none:
            if item(p["no_other_income"], pref + ".no_other_income") is not True:
                stop("S21", "no_other_income must be true, or declare other_assessable_income", pref + ".no_other_income")
            other.append({ya: Fraction(0) for ya in years})
        else:
            block = p["other_assessable_income"]
            if not isinstance(block, dict):
                stop("S21", "other_assessable_income must be keyed by year", pref + ".other_assessable_income")
            for key in block:
                if key not in YEAR_KEYS:
                    stop("S21", f"other_assessable_income year {key} is outside 2023 to 2025", pref + ".other_assessable_income." + str(key))
            amounts = {}
            for ya in years:
                kref = pref + ".other_assessable_income." + str(ya)
                if str(ya) not in block:
                    stop("S21", f"other income for YA {ya} not declared", kref)
                try:
                    amounts[ya] = money.amount(item(block[str(ya)], kref), kref)
                except money.MoneyError as err:
                    stop("S5", str(err), kref)
            other.append(amounts)
        node = p.get("salary_and_interest_on_capital_nil")
        if node is None or item(node, pref + ".salary_and_interest_on_capital_nil") is not True:
            stop("S22", "salary and interest on capital not declared nil (OL-001)", pref + ".salary_and_interest_on_capital_nil")

    # Step 6. Allocation basis (S12)
    totals = ca_out["totals"]
    to_allocate = any(totals[ya]["allowances"] != 0 or totals[ya]["charges"] != 0 for ya in years)
    if to_allocate and assume.get("OL-128") != "agreed-share":
        stop("S12", "allocating allowances and charges by the agreed share is not in the law text (OL-128 OPEN): "
                    "run with --assume OL-128=agreed-share", "OL-128")
    for row_id in ["OL-128", "OL-127"]:
        if row_id in assume:
            for ya in years:
                assumed_row(rows, row_id, ya, assume)

    # Step 7. Exemption input (OL-126)
    exempt = item(inputs.get("agro_allied_or_manufacturing"), "agro_allied_or_manufacturing")
    if not isinstance(exempt, bool):
        stop("S5", "agro_allied_or_manufacturing must be true or false", "agro_allied_or_manufacturing")

    # Step 8. Per partner per year
    by_ya = {p["ya"]: p for p in periods}
    cap_bound = False
    result = []
    for j, p in enumerate(partners, start=1):
        share = shares[j - 1]
        brought_forward = Fraction(0)
        lines = []
        for ya in years:
            profit_share = by_ya[ya]["adjusted_profit"] * share                       # OL-001
            allowance_share = totals[ya]["allowances"] * share                        # OL-128 (assumed)
            charge_share = totals[ya]["charges"] * share                              # OL-128 (assumed)
            assessable_profit = profit_share + charge_share                           # OL-122: charge added first
            other_income = other[j - 1][ya]
            remainder = assessable_profit + other_income                              # all sources
            due = allowance_share + brought_forward                                   # OL-123
            rows_used = ["OL-001", "OL-119", "OL-122", "OL-123", "OL-125"]
            if allowance_share != 0 or charge_share != 0:
                rows_used.append("OL-128")
            cap_a = cap_b = None
            if exempt:
                deducted = min(due, remainder)
                rows_used.append("OL-126")
            else:
                cap_a = cap_rate * assessable_profit
                cap_b = cap_rate * (assessable_profit + other_income)
                if due <= cap_a:
                    deducted = min(due, remainder)
                elif due > cap_b:
                    if assume.get("OL-127") == "carry-forward":
                        deducted = min(cap_a, remainder)
                        rows_used.append("OL-127")
                        cap_bound = True
                    else:
                        stop("S13", f"cap binds for partner {p.get('code')} in YA {ya}: allowances due exceed 66 2/3% of "
                                    "assessable profit; carry-forward of the excess is not ruled", "OL-127")
                else:
                    stop("S26", f"allowances due for partner {p.get('code')} in YA {ya} fall between the two cap-base readings "
                                "(partnership profit only, or with other income)", "OL-125 cap base: partnership assessable profit only")
            carried_forward = due - deducted
            total_income = assessable_profit + other_income - deducted              # s.36(1)
            lines.append({"ya": ya, "profit_share": profit_share, "allowance_share": allowance_share,
                          "charge_share": charge_share, "assessable_profit": assessable_profit,
                          "other_income": other_income, "cap_a": cap_a, "cap_b": cap_b,
                          "brought_forward": brought_forward, "allowances_due": due,
                          "allowances_deducted": deducted, "carried_forward": carried_forward,
                          "total_income": total_income, "rows": rows_used})
            brought_forward = carried_forward
        result.append({"code": p.get("code"), "share": share, "years": lines})

    # Step 9. Assumptions and TCC notes: an assumption is "applied" only if it was needed; only applied ones go to the TCC notes
    assumptions = []
    applied = []
    if assume.get("OL-128") == "agreed-share":
        if to_allocate:
            applied.append("Assumption OL-128=agreed-share applied: allowances and charges allocated by the agreed profit share; "
                           "for the accountant to confirm")
            assumptions.append(applied[-1])
        else:
            assumptions.append("OL-128=agreed-share supplied, not needed")
    if assume.get("OL-127") == "carry-forward":
        if cap_bound:
            applied.append("Assumption OL-127=carry-forward applied: allowances above the 66 2/3% cap carried forward (OL-123); "
                           "for the accountant to confirm")
            assumptions.append(applied[-1])
        else:
            assumptions.append("OL-127=carry-forward supplied, not needed")
    tcc_notes = ["partnership income plus declared other income"] + applied
    return {"partners": result, "assumptions": assumptions, "tcc_notes": tcc_notes}
