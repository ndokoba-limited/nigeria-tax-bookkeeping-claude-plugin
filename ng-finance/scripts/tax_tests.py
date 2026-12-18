"""Run the tax status tests against the reference tables and write JSON + markdown.

Plain functions so the eval tests can call run_tests() without the CLI.
Nothing here is tax advice; every line is a check for a licensed accountant to rule on.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

import ref_rows
from ref_rows import RefRowError, file_sha256, get, naira, naira_all, require_wording

OLD_REGIME = "old law (YA 2023-2025)"
NEW_REGIME = "2026 law"
OUT_REGIME = "outside reference tables (YA 2023-2026)"
DISCLAIMER = ("*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax "
              "advice. All outputs must be reviewed and signed off by a licensed accountant "
              "before anything is filed.*")
BOUNDARY_NOTE = ("turnover equals \u20a625,000,000: OL-048 small company is '\u20a625,000,000 or less' "
                 "(included); OL-054 minimum tax not applied 'below' \u20a625,000,000 (not below). "
                 "Both results shown; no choice made. Accountant to rule.")
ENTITIES = ("company", "partnership", "individual")
INPUTS = ("gross_turnover", "taxable_supplies_calendar_year", "total_fixed_assets", "professional_services")
OLD_IDS = {"company": ["OL-048", "OL-050", "OL-049", "OL-054", "OL-078", "OL-079"],
           "all": ["OL-078", "OL-079"]}
NEW_IDS = {"company": ["NTA-003", "NTA-004", "NTA-005", "NTA-006", "NTAA-006", "NTAA-007",
                       "NTAA-008", "NTAA-029"],
           "all": ["NTAA-006", "NTAA-007", "NTAA-008", "NTAA-029"]}


def _input(data, name):
    item = (data.get("inputs") or {}).get(name)
    if not isinstance(item, dict) or "value" not in item or not item.get("supplied_by") or not item.get("date"):
        raise RefRowError(f"input missing: {name} (needs value, supplied_by and date)")
    value = item["value"]
    if name == "professional_services":
        if not isinstance(value, bool):
            raise RefRowError(f"input {name} must be true or false, got {value!r}")
    elif isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RefRowError(f"input {name} must be a number in naira, got {value!r}")
    elif value < 0:
        raise RefRowError(f"input {name} must not be negative, got {value!r}")
    return value


def _line(key, label, regime, rows, amounts, values, comparison, result, note="", flags=None, calendar_year=None):
    line = {"key": key, "label": label, "regime": regime, "rows": rows, "amounts": amounts,
            "client_values": values, "comparison": comparison, "result": result,
            "flags": list(flags or []), "note": note}
    if calendar_year is not None:
        line["calendar_year"] = calendar_year
    return line


def _stop(key, label, regime, message, rows=None):
    return _line(key, label, regime, rows or [], [], {}, "", "STOP", message)


def _guard(key, label, regime, row_ids, fn):
    try:
        return fn()
    except RefRowError as exc:
        return _stop(key, label, regime, str(exc), row_ids)


def _fetch(rows, row_id, ya, assume, used):
    row = get(rows, row_id, ya, assume)
    used.append(row)
    return row


def _fmt(value):
    if isinstance(value, bool):
        return str(value).lower()
    return f"{value:,}" if isinstance(value, int) else str(value)


def small_company(data, rows, ya, assume, used):
    label, regime = "Small company", OLD_REGIME

    def go():
        ol48 = _fetch(rows, "OL-048", ya, assume, used)
        ol50 = _fetch(rows, "OL-050", ya, assume, used)
        require_wording(ol48, "or less")
        require_wording(ol50, "contributions from equity participants")
        amount = naira(ol48.figure)
        turnover = _input(data, "gross_turnover")
        comparison = f"{_fmt(turnover)} <= {_fmt(amount)}"
        return _line("small_company", label, regime, [ol48.id, ol50.id],
                     [{"row": ol48.id, "amount": amount}], {"gross_turnover": turnover},
                     comparison, "PASS" if turnover <= amount else "FAIL",
                     "Gross turnover per OL-050 (equity contributions excluded).")

    return _guard("small_company", label, regime, ["OL-048", "OL-050"], go)


def medium_company(data, rows, ya, assume, used):
    label, regime = "Medium company", OLD_REGIME

    def go():
        ol49 = _fetch(rows, "OL-049", ya, assume, used)
        require_wording(ol49, "above", "below")
        amounts = naira_all(ol49.figure)
        if len(amounts) != 2:
            raise RefRowError(f"{ol49.id}: expected two amounts, found {len(amounts)}")
        low, high = amounts
        turnover = _input(data, "gross_turnover")
        result = "PASS" if low < turnover < high else "FAIL"
        comparison = (f"{_fmt(low)} < {_fmt(turnover)} < {_fmt(high)}" if result == "PASS"
                      else f"above {_fmt(low)} and below {_fmt(high)}: no")
        return _line("medium_company", label, regime, [ol49.id],
                     [{"row": ol49.id, "amount": a} for a in amounts], {"gross_turnover": turnover},
                     comparison, result, "OL-049: medium is above the low amount and below the high amount.")

    return _guard("medium_company", label, regime, ["OL-049"], go)


def large_company(data, rows, ya, assume, used):
    label, regime = "Large company", OLD_REGIME

    def go():
        ol49 = _fetch(rows, "OL-049", ya, assume, used)
        require_wording(ol49, "above", "below")
        amounts = naira_all(ol49.figure)
        if len(amounts) != 2:
            raise RefRowError(f"{ol49.id}: expected two amounts, found {len(amounts)}")
        high = amounts[1]
        turnover = _input(data, "gross_turnover")
        comparison = f"{_fmt(turnover)} >= {_fmt(high)}"
        result = "PASS" if turnover >= high else "FAIL"
        return _line("large_company", label, regime, [ol49.id],
                     [{"row": ol49.id, "amount": a} for a in amounts], {"gross_turnover": turnover},
                     comparison, result, "OL-049 note: large = neither small nor medium.")

    return _guard("large_company", label, regime, ["OL-049"], go)


def min_tax_turnover_floor(data, rows, ya, assume, used):
    label, regime = "Minimum tax turnover floor", OLD_REGIME

    def go():
        ol54 = _fetch(rows, "OL-054", ya, assume, used)
        require_wording(ol54, "below")
        amount = naira(ol54.figure)
        turnover = _input(data, "gross_turnover")
        comparison = f"{_fmt(turnover)} < {_fmt(amount)}"
        result = "PASS" if turnover < amount else "FAIL"
        return _line("min_tax_turnover_floor", label, regime, [ol54.id],
                     [{"row": ol54.id, "amount": amount}], {"gross_turnover": turnover},
                     comparison, result, "Minimum tax is not applied when turnover is below the amount.")

    return _guard("min_tax_turnover_floor", label, regime, ["OL-054"], go)


def vat_monthly_returns_calendar_year(data, rows, ya, assume, used):
    item = (data.get("inputs") or {}).get("taxable_supplies_calendar_year") or {}
    cy = item.get("calendar_year")
    label = f"VAT monthly returns (calendar year {cy})"
    regime = OLD_REGIME

    def go():
        ol78 = _fetch(rows, "OL-078", ya, assume, used)
        ol79 = _fetch(rows, "OL-079", ya, assume, used)
        require_wording(ol78, "calendar year", "reach")
        require_wording(ol79, "capital-asset")
        amount = naira(ol78.figure)
        supplies = _input(data, "taxable_supplies_calendar_year")
        comparison = f"{_fmt(supplies)} >= {_fmt(amount)}"
        result = "PASS" if supplies >= amount else "FAIL"
        return _line("vat_monthly_returns_calendar_year", label, regime, [ol78.id, ol79.id],
                     [{"row": ol78.id, "amount": amount}],
                     {"taxable_supplies_calendar_year": supplies}, comparison, result,
                     "Taxable supplies in the calendar year, capital-asset and business-disposal "
                     "sales removed (OL-079).", calendar_year=cy)

    line = _guard("vat_monthly_returns_calendar_year", label, regime, ["OL-078", "OL-079"], go)
    line["calendar_year"] = cy
    return line


def small_company_2026(data, rows, ya, assume, used):
    label, regime = "Small company (2026 law)", NEW_REGIME

    def go():
        nta3 = _fetch(rows, "NTA-003", ya, assume, used)
        nta4 = _fetch(rows, "NTA-004", ya, assume, used)
        nta5 = _fetch(rows, "NTA-005", ya, assume, used)
        nta6 = _fetch(rows, "NTA-006", ya, assume, used)
        require_wording(nta3, "or less")
        require_wording(nta4, "not exceeding")
        require_wording(nta5, "professional services")
        require_wording(nta6, "contributions from equity participants")
        t_amount = naira(nta3.figure)
        f_amount = naira(nta4.figure)
        turnover = _input(data, "gross_turnover")
        fixed = _input(data, "total_fixed_assets")
        professional = _input(data, "professional_services")
        comparison = (f"{_fmt(turnover)} <= {_fmt(t_amount)} and {_fmt(fixed)} <= {_fmt(f_amount)} "
                      f"and not professional_services ({str(professional).lower()})")
        ok = turnover <= t_amount and fixed <= f_amount and not professional
        return _line("small_company_2026", label, regime, [nta3.id, nta4.id, nta5.id, nta6.id],
                     [{"row": nta3.id, "amount": t_amount}, {"row": nta4.id, "amount": f_amount}],
                     {"gross_turnover": turnover, "total_fixed_assets": fixed,
                      "professional_services": professional}, comparison, "PASS" if ok else "FAIL",
                     "Gross turnover per NTA-006; professional services are never a small company.")

    return _guard("small_company_2026", label, regime, ["NTA-003", "NTA-004", "NTA-005", "NTA-006"], go)


def small_business_vat(data, rows, ya, assume, used):
    label, regime = "Small business VAT", NEW_REGIME

    def go():
        n6 = _fetch(rows, "NTAA-006", ya, assume, used)
        n7 = _fetch(rows, "NTAA-007", ya, assume, used)
        n8 = _fetch(rows, "NTAA-008", ya, assume, used)
        n29 = _fetch(rows, "NTAA-029", ya, assume, used)
        require_wording(n6, "or less")
        require_wording(n7, "not more than")
        require_wording(n8, "professional services")
        require_wording(n29, "capital-asset")
        t_amount = naira(n6.figure)
        f_amount = naira(n7.figure)
        turnover = _input(data, "gross_turnover")
        fixed = _input(data, "total_fixed_assets")
        professional = _input(data, "professional_services")
        comparison = (f"{_fmt(turnover)} <= {_fmt(t_amount)} and {_fmt(fixed)} <= {_fmt(f_amount)} "
                      f"and not professional_services ({str(professional).lower()})")
        ok = turnover <= t_amount and fixed <= f_amount and not professional
        return _line("small_business_vat", label, regime, [n6.id, n7.id, n8.id, n29.id],
                     [{"row": n6.id, "amount": t_amount}, {"row": n7.id, "amount": f_amount}],
                     {"gross_turnover": turnover, "total_fixed_assets": fixed,
                      "professional_services": professional}, comparison, "PASS" if ok else "FAIL",
                     "VAT filing exemption test; capital-asset and business-disposal sales excluded (NTAA-029).")

    return _guard("small_business_vat", label, regime, ["NTAA-006", "NTAA-007", "NTAA-008", "NTAA-029"], go)


COMPANY_TESTS = {"small_company": ("Small company", OLD_REGIME, ["OL-048", "OL-050"]),
                 "medium_company": ("Medium company", OLD_REGIME, ["OL-049"]),
                 "large_company": ("Large company", OLD_REGIME, ["OL-049"]),
                 "min_tax_turnover_floor": ("Minimum tax turnover floor", OLD_REGIME, ["OL-054"]),
                 "small_company_2026": ("Small company (2026 law)", NEW_REGIME,
                                        ["NTA-003", "NTA-004", "NTA-005", "NTA-006"])}


def _company_only(fn, data, rows, ya, assume, used):
    entity = data.get("entity")
    if entity == "company":
        return fn(data, rows, ya, assume, used)
    label, regime, row_ids = COMPANY_TESTS[fn.__name__]
    return _line(fn.__name__, label, regime, row_ids, [], {}, "", "N/A",
                 f"not applicable: entity is {entity}; this test applies to companies")


def run_old_law(data, rows, ya, assume, used):
    entity = data.get("entity")
    lines = [_company_only(small_company, data, rows, ya, assume, used),
             _company_only(medium_company, data, rows, ya, assume, used),
             _company_only(large_company, data, rows, ya, assume, used),
             _company_only(min_tax_turnover_floor, data, rows, ya, assume, used),
             vat_monthly_returns_calendar_year(data, rows, ya, assume, used)]
    if entity == "company":
        apply_boundary(lines, data, rows, ya, assume, used)
    return lines


def apply_boundary(lines, data, rows, ya, assume, used):
    try:
        ol48 = get(rows, "OL-048", ya, assume)
        ol54 = get(rows, "OL-054", ya, assume)
        a48, a54 = naira(ol48.figure), naira(ol54.figure)
        turnover = _input(data, "gross_turnover")
    except RefRowError:
        return
    if not (turnover == a48 == a54):
        return
    for line in lines:
        if line["key"] in ("small_company", "min_tax_turnover_floor") and line["result"] != "STOP":
            line["flags"].append("BOUNDARY")
            line["note"] = BOUNDARY_NOTE


def run_2026(data, rows, ya, assume, used):
    return [_company_only(small_company_2026, data, rows, ya, assume, used),
            small_business_vat(data, rows, ya, assume, used)]


def regime_for(year):
    if isinstance(year, int) and 2023 <= year <= 2025:
        return "old"
    if year == 2026:
        return "new"
    return "out"


def run_tests(data, ref_dir, assume=None):
    assume = assume or {}
    rows = ref_rows.load(ref_dir)
    used = []
    client = data.get("client_code", "")
    entity = data.get("entity", "")
    ya = data.get("year_of_assessment")
    regime = {"old": OLD_REGIME, "new": NEW_REGIME, "out": OUT_REGIME}[regime_for(ya)]
    if entity not in ENTITIES:
        lines = [_stop("entity", "Entity check", regime,
                       f"entity must be one of {', '.join(ENTITIES)}; got {entity!r}")]
    elif regime_for(ya) == "out":
        ids = (NEW_IDS if isinstance(ya, int) and ya > 2026 else OLD_IDS)
        keys = "company" if entity == "company" else "all"
        row_ids = list(ids[keys]) + [r for r in ids["all"] if r not in ids[keys]]
        message = (f"YA {ya} is outside the reference tables (YA 2023-2026); rows with no "
                   f"YA {ya} entry: {', '.join(row_ids)}")
        lines = [_stop("year_of_assessment", "Year of assessment outside reference tables", regime,
                       message, row_ids)]
    elif regime_for(ya) == "old":
        lines = run_old_law(data, rows, ya, assume, used)
    else:
        lines = run_2026(data, rows, ya, assume, used)
    assumptions = [{"row": k, "label": v}
                   for k, v in dict((r.id, r.assumption) for r in used if r.assumption).items()]
    header = {"client_code": client, "entity": entity, "year_of_assessment": ya, "regime": regime,
              "run_date": date.today().isoformat(), "reference_sha256": file_sha256(ref_dir),
              "assumptions_used": assumptions or "none",
              "input_provenance": provenance(data)}
    return {"header": header, "lines": lines}


def provenance(data):
    table = []
    inputs = data.get("inputs") or {}
    for name in INPUTS + tuple(k for k in inputs if k not in INPUTS):
        item = inputs.get(name)
        if not isinstance(item, dict):
            table.append({"input": name, "value": "(missing)", "supplied_by": "(missing)",
                          "date": "(missing)", "note": "", "calendar_year": ""})
            continue
        row = {"input": name, "value": item.get("value", "(missing)"),
               "supplied_by": item.get("supplied_by", "(missing)"),
               "date": item.get("date", "(missing)"), "note": item.get("note", ""),
               "calendar_year": item.get("calendar_year", "")}
        table.append(row)
    return table


def has_stop(result):
    return any(line["result"] == "STOP" for line in result["lines"])


def to_markdown(result):
    h = result["header"]
    out = [DISCLAIMER, "",
           f"# Tax tests: {h['client_code']}, YA {h['year_of_assessment']}, {h['regime']}", "",
           f"- Client code: {h['client_code']}", f"- Entity: {h['entity']}",
           f"- Year of assessment: {h['year_of_assessment']}", f"- Regime: {h['regime']}",
           f"- Run date: {h['run_date']}", "- Reference sha256:"]
    for name, digest in h["reference_sha256"].items():
        out.append(f"  - {name}: {digest}")
    if h["assumptions_used"] == "none":
        out.append("- Assumptions used: none")
    else:
        out.append("- Assumptions used:")
        for a in h["assumptions_used"]:
            out.append(f"  - {a['row']}: {a['label']}")
    out += ["", "## Input provenance", "",
            "| input | value | supplied_by | date | note | calendar_year |",
            "|---|---|---|---|---|---|"]
    for row in h["input_provenance"]:
        out.append("| {} | {} | {} | {} | {} | {} |".format(
            *[_md(row[k]) for k in ("input", "value", "supplied_by", "date", "note", "calendar_year")]))
    out += ["", "## Results", "",
            "| key | label | regime | rows | amounts | client values | comparison | result | flags | note |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for line in result["lines"]:
        amounts = "; ".join(f"{a['row']} {_fmt(a['amount'])}" for a in line["amounts"])
        values = "; ".join(f"{k} {_fmt(v)}" for k, v in line["client_values"].items())
        flags = ", ".join(line["flags"]) if line["flags"] else ""
        out.append("| {} |".format(" | ".join(_md(x) for x in (
            line["key"], line["label"], line["regime"], ", ".join(line["rows"]), amounts, values,
            line["comparison"], line["result"], flags, line["note"]))))
    return "\n".join(out) + "\n"


def _md(value):
    return str(value).replace("|", "/").replace("\n", " ")


def write_outputs(result, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{result['header']['client_code']}-YA{result['header']['year_of_assessment']}-tax-tests"
    json_path = out / f"{stem}.json"
    md_path = out / f"{stem}.md"
    json_path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    markdown = to_markdown(result)
    md_path.write_text(markdown, encoding="utf-8")
    return json_path, md_path


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="Run the tax status tests (not tax advice).")
    p.add_argument("--input", required=True)
    p.add_argument("--out-dir", required=True)
    p.add_argument("--refs", default=str(Path(__file__).resolve().parent.parent / "references" / "tax"))
    p.add_argument("--assume", action="append", default=[], metavar="ROW=label")
    args = p.parse_args(argv)
    assume = {}
    for item in args.assume:
        if "=" not in item:
            p.error(f"--assume needs ROW=label, got {item!r}")
        row_id, label = item.split("=", 1)
        assume[row_id] = label
    args.assume = assume
    return args


def main(argv=None):
    args = parse_args(argv)
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    result = run_tests(data, args.refs, args.assume)
    _, md_path = write_outputs(result, args.out_dir)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # ₦ in notes; Windows consoles default to cp1252
    print(md_path.read_text(encoding="utf-8"), end="")
    return 2 if has_stop(result) else 0


if __name__ == "__main__":
    raise SystemExit(main())
