"""Report for the income computation (D6a): exact values rounded to the kobo on output lines only; markdown and JSON;
INCOMPLETE mode on any stop. Not tax advice."""
import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

import money
import ref_rows
import income_computation as ic
from basis_periods import StopRun

DISCLAIMER = ("*This skill assists with Nigerian bookkeeping and tax workflows. It is not tax advice. All outputs must be "
              "reviewed and signed off by a licensed accountant before anything is filed.*")
GLYPHS = {Fraction(0): "", Fraction(1, 3): "⅓", Fraction(1, 2): "½", Fraction(2, 3): "⅔"}

def money_text(x):
    # Fraction or int -> "13,240,000.00" / "-0.01"; rounded half up (away from zero) to the kobo by money.round_kobo
    k = money.round_kobo(Fraction(x))
    kobo = k.numerator * 100 // k.denominator          # exact: k is a whole number of kobo
    sign = "-" if kobo < 0 else ""
    whole, part = divmod(abs(kobo), 100)
    return f"{sign}{whole:,}.{part:02d}"

def diff_text(x):
    return ("+" if x > 0 else "") + money_text(x)

def rate_text(rate):
    # Fraction rate -> "7%", "66⅔%", "12½%"; anything else raises ValueError (fail closed)
    p = Fraction(rate) * 100
    whole = p.numerator // p.denominator
    frac = p - whole
    if frac not in GLYPHS: raise ValueError(f"cannot print rate {rate}")
    return f"{whole}{GLYPHS[frac]}%"

def money_obj(x):
    return None if x is None else {"text": money_text(x), "exact": str(Fraction(x))}

def reconciliation_rows(result):
    # for each YA (in result order), for each key in ic.LINE_KEYS: difference = rounded total - sum of rounded partner lines
    out = []
    for ya, block in result["reconciliation"].items():
        for key in ic.LINE_KEYS:
            parts_sum = sum(money.round_kobo(Fraction(v)) for v in block[key]["partners"])
            total = money.round_kobo(Fraction(block[key]["total"]))
            diff = total - parts_sum
            if diff != 0:
                out.append({"ya": ya, "line": key, "sum": parts_sum, "total": total, "difference": diff})
    return out

def open_rows(result, rows):
    # every row id used in the computation lines and the allowance schedule whose status is not VERIFIED, sorted
    ids = set()
    for c in result["computation"]:
        for line in c["years"]: ids.update(line["rows"])
    for a in result["allowances"]: ids.update(a["rows"])
    out = []
    for row_id in sorted(ids):
        if row_id in rows and rows[row_id].status != "VERIFIED":
            out.append({"row": row_id, "status": rows[row_id].status, "rule": rows[row_id].cells.get("Rule", "")})
    return out

def applied_assumptions(result):
    return [a for a in result["header"]["assumptions"] if a.startswith("Assumption ")]

def build_json(result, rows, as_of):
    h = result["header"]
    header = {"client_code": h["client_code"], "client_name": h["client_name"], "entity": h["entity"],
              "years": h["years"], "regime": h["regime"], "reference_sha256": h["reference_sha256"],
              "assumptions": h["assumptions"], "tcc_notes": h["tcc_notes"], "notes": h["notes"]}
    if as_of is not None: header["as_of"] = as_of
    basis = [{"ya": p["ya"], "rule": p["rule"], "start": p["start"].isoformat(), "end": p["end"].isoformat(),
              "period": p["period"], "adjusted_profit": money_obj(p["adjusted_profit"])} for p in result["basis_periods"]]
    allowances = [{"id": a["id"], "class_row": a["class_row"], "share": str(a["share"]), "rows": a["rows"],
                   "years": [{"ya": y["ya"], "initial": money_obj(y["initial"]), "annual": money_obj(y["annual"]),
                              "balancing_allowance": money_obj(y["balancing_allowance"]),
                              "balancing_charge": money_obj(y["balancing_charge"]),
                              "residue_end": money_obj(y["residue_end"])} for y in a["years"]]}
                  for a in result["allowances"]]
    allocation = [{"code": p["code"], "share": str(p["share"]),
                   "years": [{"ya": l["ya"], "profit_share": money_obj(l["profit_share"]),
                              "allowance_share": money_obj(l["allowance_share"]), "charge_share": money_obj(l["charge_share"]),
                              "other_income": money_obj(l["other_income"]), "allowances_deducted": money_obj(l["allowances_deducted"]),
                              "carried_forward": money_obj(l["carried_forward"]), "total_income": money_obj(l["total_income"])}
                             for l in p["years"]]} for p in result["allocation"]]
    computation = []
    for c in result["computation"]:
        lines = []
        for l in c["years"]:
            lines.append({"ya": l["ya"],
                          "profit_share": money_obj(l["profit_share"]), "charge_share": money_obj(l["charge_share"]),
                          "allowance_share": money_obj(l["allowance_share"]), "brought_forward": money_obj(l["brought_forward"]),
                          "allowances_due": money_obj(l["allowances_due"]), "cap_a": money_obj(l["cap_a"]),
                          "cap_b": money_obj(l["cap_b"]), "allowances_deducted": money_obj(l["allowances_deducted"]),
                          "carried_forward": money_obj(l["carried_forward"]), "other_income": money_obj(l["other_income"]),
                          "total_income": money_obj(l["total_income"]), "cra": money_obj(l["cra"]),
                          "chargeable_income": money_obj(l["chargeable_income"]), "tax_payable": money_obj(l["tax_payable"]),
                          "bands": [{"row": b["row"], "rate": rate_text(b["rate"]), "amount_taxed": money_obj(b["amount_taxed"]),
                                     "tax": money_obj(b["tax"])} for b in l["bands"]],
                          "minimum_tax": {"rate": rate_text(l["min_tax_rate"]), "amount": money_obj(l["min_tax"]),
                                          "binds": l["min_tax_binds"]},
                          "rows": l["rows"]})
        computation.append({"code": c["code"], "share": str(c["share"]), "years": lines})
    totals = {str(ya): {k: money_obj(v) for k, v in t.items()} for ya, t in result["totals"].items()}
    recon = {str(ya): [] for ya in result["reconciliation"]}
    for r in reconciliation_rows(result):
        recon[str(r["ya"])].append({"line": r["line"], "sum_of_rounded_partner_lines": money_text(r["sum"]),
                                    "rounded_total": money_text(r["total"]), "difference": diff_text(r["difference"])})
    return {"status": "COMPLETE", "header": header, "basis_periods": basis, "allowances": allowances,
            "allocation": allocation, "computation": computation, "totals": totals, "reconciliation": recon,
            "provenance": result["provenance"],
            "for_the_accountant": {"assumptions_applied": applied_assumptions(result), "open_rows_relied_on": open_rows(result, rows)}}

def step_name(letter):
    return dict(ic.STEPS)[letter]

def passed_steps(letter):
    letters = [k for k, _ in ic.STEPS]
    return letters[:letters.index(letter)]

def incomplete_provenance(document, err):
    # provenance only when step (a) passed; recomputed with the same pure functions D6a uses
    if getattr(err, "step", "a") == "a": return []
    return ic.provenance(ic.validate_document(document))

def client_fields(document):
    if not isinstance(document, dict): return None, None
    code = document.get("client_code") if isinstance(document.get("client_code"), str) else None
    name = document.get("client_name") if isinstance(document.get("client_name"), str) else None
    return code, name

def build_incomplete_json(document, err, as_of):
    code, name = client_fields(document)
    step = getattr(err, "step", "a")
    out = {"status": "INCOMPLETE", "client_code": code, "client_name": name,
           "stop": {"code": err.code, "reason": err.reason, "ref": err.ref, "step": step, "step_name": step_name(step),
                    "passed": passed_steps(step)},
           "message": "No tax figures are given.", "provenance": incomplete_provenance(document, err)}
    if as_of is not None: out["as_of"] = as_of
    return out

def json_text(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"

def title(code, name):
    if code is None: return "# Income computation"
    return f"# Income computation: {code} ({name})" if name else f"# Income computation: {code}"

def table(header_cells, rows_cells):
    lines = ["| " + " | ".join(header_cells) + " |", "|" + "---|" * len(header_cells)]
    for cells in rows_cells: lines.append("| " + " | ".join(str(c) for c in cells) + " |")
    return lines

def provenance_lines(prov):
    return ["## Provenance", ""] + table(["Input", "Supplied by", "Date"], [[p["path"], p["supplied_by"], p["date"]] for p in prov])

def partner_block(code, share, line, period):
    cap_a = "not applied (agro-allied or manufacturing)" if line["cap_a"] is None else money_text(line["cap_a"])
    cap_b = "not applied (agro-allied or manufacturing)" if line["cap_b"] is None else money_text(line["cap_b"])
    cells = [
        ["Basis period", f"{period['start'].isoformat()} to {period['end'].isoformat()} ({period['rule']})", "OL-004, OL-091"],
        ["Profit share", money_text(line["profit_share"]), "OL-001"],
        ["Balancing charge share", money_text(line["charge_share"]), "OL-122, OL-128"],
        ["Allowance share", money_text(line["allowance_share"]), "OL-128"],
        ["Allowances brought forward", money_text(line["brought_forward"]), "OL-123"],
        ["Allowances due", money_text(line["allowances_due"]), "OL-123"],
        ["Cap on partnership assessable profit", cap_a, "OL-125"],
        ["Cap including other income (S26 test)", cap_b, "OL-125"],
        ["Allowances deducted", money_text(line["allowances_deducted"]), "OL-125"],
        ["Allowances carried forward", money_text(line["carried_forward"]), "OL-123"],
        ["Other income", money_text(line["other_income"]), "input"],
        ["Total income (s.36(1))", money_text(line["total_income"]), "PITA s.36(1)"],
        ["CRA", money_text(line["cra"]), "OL-006, OL-007"],
        ["Chargeable income", money_text(line["chargeable_income"]), "OL-006"],
    ]
    for b in line["bands"]:
        cells.append([f"Band {b['row']}: {money_text(b['amount_taxed'])} at {rate_text(b['rate'])}", money_text(b["tax"]), b["row"]])
    cells.append(["Tax payable", money_text(line["tax_payable"]), "OL-012 to OL-017"])
    cells.append([f"Minimum tax ({rate_text(line['min_tax_rate'])} of total income)",
                  f"{money_text(line['min_tax'])}: not above tax payable, no stop", "OL-018"])
    return [f"### {code} (share {share}), YA {line['ya']}", ""] + table(["Line", "Amount", "Rows"], cells)

def markdown_complete(result, rows, as_of):
    h = result["header"]
    out = [title(h["client_code"], h["client_name"]), "", DISCLAIMER, "", "Status: COMPLETE"]
    if as_of is not None: out.append(f"As of: {as_of}")
    out += ["", "## Header", "", f"- Entity: {h['entity']}",
            "- Years of assessment: " + ", ".join(str(y) for y in h["years"]),
            f"- Regime: {h['regime']}",
            "- Amounts: naira; each figure rounded half up to the kobo from its own exact value",
            "- Reference files (sha256):"]
    out += [f"  - {name}: {digest}" for name, digest in h["reference_sha256"].items()]
    for label, items in (("Assumptions", h["assumptions"]), ("TCC notes", h["tcc_notes"]), ("Notes", h["notes"])):
        if items: out += [f"- {label}:"] + [f"  - {x}" for x in items]
        else: out.append(f"- {label}: none")
    out += ["", "## Basis periods (naira)", ""]
    out += table(["YA", "Rule", "Start", "End", "Accounting period", "Adjusted profit"],
                 [[p["ya"], p["rule"], p["start"].isoformat(), p["end"].isoformat(), p["period"], money_text(p["adjusted_profit"])]
                  for p in result["basis_periods"]])
    out += ["", "## Capital allowances after part use (naira)", ""]
    out += table(["Asset", "Class row", "Share", "YA", "Initial", "Annual", "Balancing allowance", "Balancing charge", "Residue at year end"],
                 [[a["id"], a["class_row"], str(a["share"]), y["ya"], money_text(y["initial"]), money_text(y["annual"]),
                   money_text(y["balancing_allowance"]), money_text(y["balancing_charge"]),
                   "n/a" if y["residue_end"] is None else money_text(y["residue_end"])]
                  for a in result["allowances"] for y in a["years"]])
    out += ["", "## Computation per partner (naira)"]
    periods = {p["ya"]: p for p in result["basis_periods"]}
    for c in result["computation"]:
        for line in c["years"]:
            out += [""] + partner_block(c["code"], str(c["share"]), line, periods[line["ya"]])
    out += ["", "## Partnership totals (naira)", ""]
    out += table(["YA", "Adjusted profit", "Balancing charges", "Allowances", "Other income", "Total income", "Tax payable"],
                 [[ya, money_text(t["adjusted_profit"]), money_text(t["charges"]), money_text(t["allowances"]),
                   money_text(t["other_income"]), money_text(t["total_income"]), money_text(t["tax_payable"])]
                  for ya, t in result["totals"].items()])
    out += ["", "## Reconciliation (naira)", "",
            "Each line is rounded from its own exact value. Difference = rounded partnership total minus the sum of the "
            "rounded partner lines; shown only when not zero; nothing is adjusted.", ""]
    rec = reconciliation_rows(result)
    if rec:
        out += table(["YA", "Line", "Sum of rounded partner lines", "Rounded total", "Difference"],
                     [[r["ya"], r["line"], money_text(r["sum"]), money_text(r["total"]), diff_text(r["difference"])] for r in rec])
    else:
        out.append("No differences.")
    out += [""] + provenance_lines(result["provenance"])
    applied = applied_assumptions(result)
    opens = open_rows(result, rows)
    out += ["", "## For the accountant", ""]
    if applied: out += ["- Assumptions applied:"] + [f"  - {a}" for a in applied]
    else: out.append("- Assumptions applied: none")
    if opens: out += ["- Open rows relied on:"] + [f"  - {o['row']} ({o['status']}): {o['rule']}" for o in opens]
    else: out.append("- Open rows relied on: none")
    return "\n".join(out) + "\n"

def markdown_incomplete(document, err, as_of):
    code, name = client_fields(document)
    step = getattr(err, "step", "a")
    passed = passed_steps(step)
    out = [title(code, name), "", DISCLAIMER, "", "Status: INCOMPLETE"]
    if as_of is not None: out.append(f"As of: {as_of}")
    out += ["", f"- Stop: {err.code}", f"- Reason: {err.reason}", f"- Row or input: {err.ref}",
            f"- Stopped at step: {step} ({step_name(step)})",
            "- Checks passed before the stop: " + (", ".join(f"{k} ({step_name(k)})" for k in passed) if passed else "none"),
            "", "No tax figures are given."]
    prov = incomplete_provenance(document, err)
    if prov: out += [""] + provenance_lines(prov)
    return "\n".join(out) + "\n"

class UsageError(Exception):
    pass

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)

def parse_args(argv):
    p = Parser(prog="income_report.py", description="Income computation report (not tax advice).")
    p.add_argument("input")
    p.add_argument("--ref-dir", required=True)
    p.add_argument("--assume", action="append", default=[], metavar="ROW=label")
    p.add_argument("--format", choices=["json", "md"], default="md")
    p.add_argument("--as-of", default=None)
    args = p.parse_args(argv)
    assume = {}
    for a in args.assume:
        if "=" not in a: raise UsageError(f"--assume needs ROW=label, got {a!r}")
        row_id, label = a.split("=", 1)
        if row_id in assume: raise UsageError(f"--assume given twice for {row_id}")
        assume[row_id] = label
    args.assume = assume
    if args.as_of is not None and not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", args.as_of):
        raise UsageError(f"--as-of must be YYYY-MM-DD, got {args.as_of!r}")
    if args.as_of is not None:
        from datetime import date
        try: date.fromisoformat(args.as_of)
        except ValueError: raise UsageError(f"--as-of is not a real date: {args.as_of!r}")
    return args

def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")   # same bytes on every OS
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        ref_dir = Path(args.ref_dir)
        if not ref_dir.is_dir(): raise UsageError(f"reference folder not found: {ref_dir}")
        document = money.load_json_file(args.input)
        rows = ref_rows.load(ref_dir)
    except (UsageError, OSError, ValueError, ref_rows.RefRowError) as err:    # MoneyError and JSONDecodeError are ValueErrors
        print(f"usage or file error: {err}", file=sys.stderr)
        return 1
    try:
        result = ic.compute(document, rows, args.assume, ref_dir)
    except StopRun as err:
        text = json_text(build_incomplete_json(document, err, args.as_of)) if args.format == "json" \
            else markdown_incomplete(document, err, args.as_of)
        sys.stdout.write(text)
        return 3
    text = json_text(build_json(result, rows, args.as_of)) if args.format == "json" else markdown_complete(result, rows, args.as_of)
    sys.stdout.write(text)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
