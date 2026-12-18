"""TCC working table per partner, with a partnership annex (not a TCC figure), from a COMPLETE income-computation JSON
report and a tcc input file. Draft for the accountant; never a TCC. summarise is pure (reads three files, returns exact
values); render_md and render_json format it; main is the command line (exit 0, 3 on a T stop, 1 on a usage or file error)."""
import hashlib
import re
import sys
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

import income_report as ir
import money
import ref_rows

DOC_KEYS = {"client_code", "client_name", "application_year", "partners", "payments", "evidence"}
PARTNER_KEYS = {"code", "tin", "withheld_not_remitted"}
PAYMENT_KEYS = {"partner", "ya", "kind", "amount", "date_paid", "evidence_ref", "credit_note_ref"}
EVIDENCE_KEYS = {"ref", "type", "period", "held_by"}
ITEM_KEYS = {"value", "supplied_by", "date"}
KINDS = {"direct", "deducted_at_source"}
REGIME = "old law (PITA)"
TCC_YEARS = [2023, 2024, 2025]
REPORT_KEYS = {"header": dict, "basis_periods": list, "allowances": list, "computation": list, "totals": dict,
               "for_the_accountant": dict}
HEADER_KEYS = {"client_code": str, "client_name": (str, type(None)), "years": list, "regime": str, "reference_sha256": dict,
               "assumptions": list, "tcc_notes": list, "notes": list}
STEPS = [("a", "tcc input structure"), ("b", "report status"), ("c", "regime and years"), ("d", "reference files"),
         ("e", "application year"), ("f", "TIN per partner"), ("g", "payments match the report"),
         ("h", "payment evidence"), ("i", "evidence used once"), ("j", "tax withheld and not remitted"),
         ("k", "minimum tax")]
STEP_OF = {"T5": "a", "T1": "b", "T2": "c", "T3": "d", "T4": "e", "T6": "f", "T8": "g", "T7": "h", "T10": "i", "T9": "j",
           "T11": "k"}


class TccStop(Exception):
    def __init__(self, code, reason, ref):
        super().__init__(f"{code}: {reason} ({ref})")
        self.code, self.reason, self.ref = code, reason, ref
        self.step = STEP_OF[code]


def stop(code, reason, ref):
    raise TccStop(code, reason, ref)


def keys(node, allowed, ref):
    if not isinstance(node, dict): stop("T5", "must be an object", ref)
    for key in node:
        if key not in allowed: stop("T5", f"unknown key '{key}'", f"{ref}.{key}" if ref else key)


def item(node, ref):
    # an input item: exactly value, supplied_by (non-empty text) and date (YYYY-MM-DD); returns the value
    if not isinstance(node, dict) or set(node) != ITEM_KEYS:
        stop("T5", "must be an item with value, supplied_by and date", ref)
    if not isinstance(node["supplied_by"], str) or not node["supplied_by"].strip():
        stop("T5", "supplied_by must be non-empty text", ref)
    iso(node["date"], ref)
    return node["value"]


def iso(text, ref):
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        stop("T5", "date must be YYYY-MM-DD", ref)
    try: return date.fromisoformat(text)
    except ValueError: stop("T5", "date is not a real date", ref)


def kobo_amount(value, ref):
    try: amount = money.amount(value, ref)
    except money.MoneyError: stop("T5", f"{ref} is not a valid amount", ref)    # fixed wording: never the input value
    if amount <= 0: stop("T5", "amount must be above zero", ref)
    if (amount * 100).denominator != 1: stop("T5", "amount must be a whole number of kobo", ref)
    return amount


def text_item(node, ref):
    value = item(node, ref)
    if not isinstance(value, str): stop("T5", "must be text", ref)
    return value


def check_tcc(tcc, report_code):
    # step a: structure of the tcc input
    keys(tcc, DOC_KEYS, "")
    for key in ("client_code", "application_year", "partners", "payments", "evidence"):
        if key not in tcc: stop("T5", "missing", key)
    if not isinstance(tcc["client_code"], str) or not tcc["client_code"]: stop("T5", "must be non-empty text", "client_code")
    if "client_name" in tcc and not isinstance(tcc["client_name"], str): stop("T5", "must be text", "client_name")
    year = item(tcc["application_year"], "application_year")
    if not isinstance(year, int) or isinstance(year, bool): stop("T5", "must be a whole number", "application_year")
    for name in ("partners", "payments", "evidence"):
        if not isinstance(tcc[name], list): stop("T5", "must be a list", name)
    codes = set()
    for n, p in enumerate(tcc["partners"], start=1):
        ref = f"partners[{n}]"
        keys(p, PARTNER_KEYS, ref)
        if not isinstance(p.get("code"), str) or not p["code"] or p["code"] in codes: stop("T5", "code must be unique text", ref + ".code")
        codes.add(p["code"])
        if "tin" in p: text_item(p["tin"], ref + ".tin")
        if not isinstance(item(p.get("withheld_not_remitted"), ref + ".withheld_not_remitted"), bool):
            stop("T5", "must be true or false", ref + ".withheld_not_remitted")
    for n, pay in enumerate(tcc["payments"], start=1):
        ref = f"payments[{n}]"
        keys(pay, PAYMENT_KEYS, ref)
        if not isinstance(pay.get("partner"), str): stop("T5", "must be text", ref + ".partner")
        if not isinstance(pay.get("ya"), int) or isinstance(pay.get("ya"), bool): stop("T5", "must be a whole number", ref + ".ya")
        kind = item(pay.get("kind"), ref + ".kind")
        if kind not in KINDS: stop("T5", "kind must be direct or deducted_at_source", ref + ".kind")
        kobo_amount(item(pay.get("amount"), ref + ".amount"), ref + ".amount")
        iso(item(pay.get("date_paid"), ref + ".date_paid"), ref + ".date_paid")
        for key in ("evidence_ref", "credit_note_ref"):
            if key in pay: text_item(pay[key], f"{ref}.{key}")
        if "credit_note_ref" in pay and kind != "deducted_at_source":
            stop("T5", "a credit note reference is only for tax deducted at source", ref + ".credit_note_ref")
    refs = set()
    for n, e in enumerate(tcc["evidence"], start=1):
        ref = f"evidence[{n}]"
        keys(e, EVIDENCE_KEYS, ref)
        if not isinstance(e.get("ref"), str) or not e["ref"] or e["ref"] in refs: stop("T5", "ref must be unique text", ref + ".ref")
        refs.add(e["ref"])
        for key in ("type", "period", "held_by"): text_item(e.get(key), f"{ref}.{key}")
    if report_code is not None and tcc["client_code"] != report_code:
        stop("T5", "client_code differs from the report's client code", "client_code")
    return year


def incomplete(ref):
    stop("T1", "not a complete income report", ref)


def need(node, key, kind, ref):
    # a nested report key: present and of the given type (a whole number is never true or false), else T1 at its path
    if not isinstance(node, dict) or key not in node or not isinstance(node[key], kind) or \
            (kind is int and isinstance(node[key], bool)):
        incomplete(ref)
    return node[key]


def need_money(node, key, ref):
    # a report money object: only its exact field is read; a whole number or a fraction with a non-zero denominator,
    # never negative (5d stops on a loss, so no figure read here is below zero)
    exact_text = need(need(node, key, dict, ref), "exact", str, ref + ".exact")
    if not re.fullmatch(r"[0-9]+(/[1-9][0-9]*)?", exact_text): incomplete(ref + ".exact")


def need_date(node, key, ref):
    text = need(node, key, str, ref)
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text): incomplete(ref)
    try: date.fromisoformat(text)
    except ValueError: incomplete(ref)


def need_texts(node, key, ref):
    for i, x in enumerate(need(node, key, list, ref), start=1):
        if not isinstance(x, str): incomplete(f"{ref}[{i}]")


def check_report_shape(report):
    # step b, after the sections: every nested key read later, with its type, in report order
    h = report["header"]
    for i, y in enumerate(h["years"], start=1):
        if not isinstance(y, int) or isinstance(y, bool): incomplete(f"header.years[{i}]")
    for name in ("assumptions", "tcc_notes", "notes"): need_texts(h, name, "header." + name)
    shares = []
    for j, c in enumerate(report["computation"], start=1):
        ref = f"computation[{j}]"
        need(c, "code", str, ref + ".code")
        try: shares.append(money.share(need(c, "share", str, ref + ".share"), ref + ".share"))
        except money.MoneyError: incomplete(ref + ".share")    # "1" or digits over digits, above 0 and at most 1
        for k, line in enumerate(need(c, "years", list, ref + ".years"), start=1):
            lref = f"{ref}.years[{k}]"
            need(line, "ya", int, lref + ".ya")
            for key in ("total_income", "chargeable_income", "tax_payable"): need_money(line, key, f"{lref}.{key}")
            need(line, "cap_a", (dict, type(None)), lref + ".cap_a")
            need(need(line, "minimum_tax", dict, lref + ".minimum_tax"), "binds", bool, lref + ".minimum_tax.binds")
        if [line["ya"] for line in c["years"]] != h["years"]: incomplete(ref + ".years")
    if sum(shares) != 1: incomplete("computation")    # the partners' shares add up to exactly 1 (5d S20)
    for ya in h["years"]:
        t = need(report["totals"], str(ya), dict, f"totals.{ya}")
        for key in ("adjusted_profit", "total_income", "tax_payable"): need_money(t, key, f"totals.{ya}.{key}")
    for key in report["totals"]:
        if key not in [str(ya) for ya in h["years"]]: incomplete(f"totals.{key}")    # no totals year beyond the header years
    for n, period in enumerate(report["basis_periods"], start=1):
        ref = f"basis_periods[{n}]"
        need(period, "ya", int, ref + ".ya")
        need_date(period, "start", ref + ".start")
        need_date(period, "end", ref + ".end")
        need(period, "rule", str, ref + ".rule")
    for n, a in enumerate(report["allowances"], start=1):
        for k, y in enumerate(need(a, "years", list, f"allowances[{n}].years"), start=1):
            need(y, "ya", int, f"allowances[{n}].years[{k}].ya")
            for key in ("initial", "annual"): need_money(y, key, f"allowances[{n}].years[{k}].{key}")
    # for_the_accountant is carried as it is, so it may hold only these keys (no number reaches the JSON writer)
    fa = report["for_the_accountant"]
    need_texts(fa, "assumptions_applied", "for_the_accountant.assumptions_applied")
    for i, o in enumerate(need(fa, "open_rows_relied_on", list, "for_the_accountant.open_rows_relied_on"), start=1):
        ref = f"for_the_accountant.open_rows_relied_on[{i}]"
        for key in ("row", "status", "rule"): need(o, key, str, f"{ref}.{key}")
        if set(o) != {"row", "status", "rule"}: incomplete(ref)
    if set(fa) != {"assumptions_applied", "open_rows_relied_on"}: incomplete("for_the_accountant")


def check_report(report, year, ref_dir):
    # steps b to e
    if not isinstance(report, dict) or report.get("status") != "COMPLETE":
        stop("T1", "the income-computation report is not COMPLETE: it has no figures to use", "status")
    for key, kind in REPORT_KEYS.items():
        if not isinstance(report.get(key), kind): stop("T1", "not a complete income report", key)
    for key, kind in HEADER_KEYS.items():
        if key not in report["header"] or not isinstance(report["header"][key], kind):
            stop("T1", "not a complete income report", "header." + key)
    check_report_shape(report)
    h = report["header"]
    if h.get("regime") != REGIME: stop("T2", f"regime {h.get('regime')!r} is not {REGIME}", "header.regime")
    if 2026 in h["years"] or any(y not in TCC_YEARS for y in h["years"]): stop("T2", "2026 regime not implemented", "header.years")
    if year > 2026: stop("T2", f"application year {year} needs YA 2026: 2026 regime not implemented", "application_year")
    if h.get("reference_sha256") != ref_rows.file_sha256(ref_dir):
        stop("T3", "reference files changed since the report was made: run the income computation again", "header.reference_sha256")
    if year != 2026 or h["years"] != TCC_YEARS:
        stop("T4", "the report must cover the 3 years immediately before the application year (only 2026 works in this build)",
             "application_year")


def check_links(report, tcc):
    # steps f to k
    codes = [c["code"] for c in report["computation"]]
    tins = {p["code"]: p.get("tin") for p in tcc["partners"]}
    for code in codes:
        if code not in tins: stop("T6", f"no TIN for partner {code}", "partners")
        if tins[code] is None or not tins[code]["value"].strip():
            n = [p["code"] for p in tcc["partners"]].index(code) + 1
            stop("T6", f"no TIN for partner {code}", f"partners[{n}].tin")
    for n, p in enumerate(tcc["partners"], start=1):
        if p["code"] not in codes: stop("T8", "a partner in the tcc input is not in the report", f"partners[{n}].code")
    for n, pay in enumerate(tcc["payments"], start=1):
        if pay["partner"] not in codes or pay["ya"] not in report["header"]["years"]:
            stop("T8", "a payment's partner or year is not in the report", f"payments[{n}]")
    listed = {e["ref"] for e in tcc["evidence"]}
    for n, pay in enumerate(tcc["payments"], start=1):
        ev = pay.get("evidence_ref")
        if ev is None or ev["value"] not in listed:
            stop("T7", "payment has no evidence reference in the evidence list", f"payments[{n}].evidence_ref")
        if pay["kind"]["value"] == "deducted_at_source":
            cn = pay.get("credit_note_ref")
            if cn is None or cn["value"] not in listed:
                stop("T7", "tax deducted at source needs a credit note reference in the evidence list", f"payments[{n}].credit_note_ref")
    seen = set()
    for n, pay in enumerate(tcc["payments"], start=1):
        if pay["evidence_ref"]["value"] in seen:
            stop("T10", "evidence reference used on more than one payment", f"payments[{n}].evidence_ref")
        seen.add(pay["evidence_ref"]["value"])
    for n, p in enumerate(tcc["partners"], start=1):
        if p["withheld_not_remitted"]["value"] is True:
            stop("T9", "tax deducted and not remitted (OL-045)", f"partners[{n}].withheld_not_remitted")
    for j, c in enumerate(report["computation"], start=1):
        for k, line in enumerate(c["years"], start=1):
            if line["minimum_tax"]["binds"] is not False:
                stop("T11", "minimum tax binds on a report line", f"computation[{j}].years[{k}].minimum_tax")


def exact(obj):
    # a report money object {"text", "exact"}: the exact value only, never the text
    return Fraction(obj["exact"])


def short_period(period):
    # a basis period of less than 12 months (a 29 February start runs to 28 February)
    start, end = date.fromisoformat(period["start"]), date.fromisoformat(period["end"])
    try: anniversary = start.replace(year=start.year + 1)
    except ValueError: anniversary = date(start.year + 1, 3, 1)
    return end < anniversary - timedelta(days=1)


def open_points(report):
    # the standing open points, each marked from the report's own data
    h = report["header"]
    applied = lambda row: any(a.startswith(f"Assumption {row}=") for a in h["assumptions"])
    lines = [l for c in report["computation"] for l in c["years"]]
    allowance_years = {y["ya"] for a in report["allowances"] for y in a["years"] if exact(y["initial"]) or exact(y["annual"])}
    mark = lambda flag: "relied on" if flag else "not relied on"
    stopped = "would have stopped the computation"
    return [
        {"id": "OL-128", "text": "allocation of allowances and charges by the agreed profit share (assumption)", "status": mark(applied("OL-128"))},
        {"id": "OL-127", "text": "carry-forward of allowances above the 66⅔% cap (assumption)", "status": mark(applied("OL-127"))},
        {"id": "OL-108, OL-111", "text": "no Table II annual rate for these asset classes (stop S8)", "status": stopped},
        {"id": "OL-048, OL-054", "text": "the ₦25m boundary between small company and the minimum-tax turnover floor (companies only)", "status": "not relied on"},
        {"id": "PITA s.36(2)", "text": "loss relief is not built (stop S6)", "status": stopped},
        {"id": "OL-007, OL-010, OL-011", "text": "CRA base: gross income for CRA taken as total income", "status": "relied on"},
        {"id": "PITA s.24", "text": "basis periods for a trade that began before 2023 are not built (stop S23 or S18)", "status": stopped},
        {"id": "PITA s.24(c)", "text": "year 3 taken as accounting period 3 (s.24(c) gives a start date and no end date)",
         "status": mark(any(p["rule"] == "s.24(c)" for p in report["basis_periods"]))},
        {"id": "OL-125", "text": "para 27(7) cap base (partnership profit only) and the cap applied to a balancing allowance",
         "status": mark(any(l["cap_a"] is not None for l in lines))},
        {"id": "OL-093 to OL-101", "text": "no time proration of allowances in a short first basis period",
         "status": mark(any(short_period(p) and p["ya"] in allowance_years for p in report["basis_periods"]))},
        {"id": "OL-121", "text": "allowances treated as claimed in every year", "status": mark(bool(report["allowances"]))},
        {"id": "OL-116, OL-103", "text": "asset costs are capital expenditure not deducted under s.20; disposal value as supplied",
         "status": mark(bool(report["allowances"]))},
        {"id": "OL-117, OL-102", "text": "business-use share on a balancing adjustment for a part-use asset (stop S27)", "status": stopped},
        {"id": "OL-018", "text": "minimum tax base: 1% of total income, and how other income enters it", "status": "relied on"},
        {"id": "OL-021", "text": "national minimum wage amount (stop S15)", "status": stopped},
        {"id": "OL-044, NTAA-054", "text": "which law governs a 2026 TCC for YA 2023 to 2025 (both column sets shown)", "status": "relied on"},
        {"id": "NTAA-054", "text": "\"total profits\" read as total income (PITA s.36(1))", "status": "relied on"},
    ]


def sums(report, tcc):
    # per partner per YA: payable (kobo), paid, outstanding, overpaid; and the annex per YA
    tins = {p["code"]: p["tin"]["value"] for p in tcc["partners"]}
    partners, annex = [], {}
    for c in report["computation"]:
        lines = []
        for l in c["years"]:
            pays = [p for p in tcc["payments"] if p["partner"] == c["code"] and p["ya"] == l["ya"]]
            payable = money.round_kobo(exact(l["tax_payable"]))
            paid = sum((money.amount(p["amount"]["value"], "amount") for p in pays), Fraction(0))
            lines.append({"ya": l["ya"], "total_profits": exact(l["total_income"]), "chargeable_income": exact(l["chargeable_income"]),
                          "tax_payable_exact": exact(l["tax_payable"]), "tax_payable": payable, "paid": paid,
                          "outstanding": max(Fraction(0), payable - paid), "overpaid": max(Fraction(0), paid - payable),
                          "payments": [{key: (p[key]["value"] if key in p else None) for key in
                                        ("kind", "amount", "date_paid", "evidence_ref", "credit_note_ref")} for p in pays]})
        partners.append({"code": c["code"], "share": c["share"], "tin": tins[c["code"]], "years": lines})
    for k, ya in enumerate(report["header"]["years"]):
        t = report["totals"][str(ya)]
        rows = [p["years"][k] for p in partners]
        annex[ya] = {"adjusted_profit": exact(t["adjusted_profit"]), "total_income": exact(t["total_income"]),
                     "tax_payable_total_exact": exact(t["tax_payable"]), "tax_payable_total": money.round_kobo(exact(t["tax_payable"])),
                     "sum_of_partners_tax_payable": sum(r["tax_payable"] for r in rows),
                     "paid": sum(r["paid"] for r in rows), "outstanding": sum(r["outstanding"] for r in rows),
                     "overpaid": sum(r["overpaid"] for r in rows)}
    return partners, annex


def summarise(report_path, tcc_path, ref_dir):
    # checks a to k in the fixed order of hand/tcc-stop-order.md; a TccStop carries .step (STEPS)
    report_bytes = Path(report_path).read_bytes()
    report = money.load_json(report_bytes.decode("utf-8"))
    tcc = money.load_json_file(tcc_path)
    report_code = None
    if isinstance(report, dict):
        report_code = report["header"].get("client_code") if isinstance(report.get("header"), dict) else report.get("client_code")
    year = check_tcc(tcc, report_code)
    check_report(report, year, ref_dir)
    check_links(report, tcc)
    partners, annex = sums(report, tcc)
    h = report["header"]
    return {"client_code": h["client_code"], "client_name": h["client_name"], "application_year": year, "years": h["years"],
            "report_sha256": hashlib.sha256(report_bytes).hexdigest(), "reference_sha256": h["reference_sha256"],
            "tcc_notes": h["tcc_notes"], "assumptions": h["assumptions"], "notes": h["notes"],
            "for_the_accountant": report["for_the_accountant"], "partners": partners, "annex": annex,
            "open_points": open_points(report), "evidence": tcc["evidence"]}


NOTICE = ("Draft working table for the accountant. It is not a TCC, not a TCC application, and not a statement that a TCC "
          "will be issued.")
KIND_TEXT = {"direct": "direct", "deducted_at_source": "deducted at source"}


def nil_obj(x):
    # tax outstanding or overpaid: a kobo difference, "nil" when it is zero
    return {"text": "nil", "exact": "0"} if x == 0 else ir.money_obj(x)


def nil_text(x):
    return "nil" if x == 0 else ir.money_text(x)


def year_json(p, l):
    # one YA of a partner: both column sets, each naming its row; tax payable keeps the report's exact value
    return {"ya": l["ya"],
            "pita_s85_3": {"row": "OL-044", "chargeable_income": ir.money_obj(l["chargeable_income"]),
                           "tax_payable": ir.money_obj(l["tax_payable_exact"]), "tax_paid": ir.money_obj(l["paid"]),
                           "tax_outstanding": nil_obj(l["outstanding"]), "tin": p["tin"]},
            "ntaa_s72_3": {"row": "NTAA-054", "total_profits": ir.money_obj(l["total_profits"]),
                           "chargeable_income": ir.money_obj(l["chargeable_income"]),
                           "tax_payable": ir.money_obj(l["tax_payable_exact"]), "tax_paid": ir.money_obj(l["paid"]),
                           "tax_outstanding": nil_obj(l["outstanding"])},
            "overpaid": nil_obj(l["overpaid"]),
            "payments": [{"kind": pay["kind"], "amount": ir.money_obj(pay["amount"]), "date_paid": pay["date_paid"],
                          "evidence_ref": pay["evidence_ref"], "credit_note_ref": pay["credit_note_ref"]}
                         for pay in l["payments"]]}


def render_json(s, as_of=None):
    header = {"client_code": s["client_code"], "client_name": s["client_name"], "application_year": s["application_year"],
              "years": s["years"], "regime": REGIME, "report_sha256": s["report_sha256"], "reference_sha256": s["reference_sha256"]}
    if as_of is not None: header["as_of"] = as_of
    partners = [{"code": p["code"], "share": p["share"], "tin": p["tin"], "years": [year_json(p, l) for l in p["years"]]}
                for p in s["partners"]]
    annex = {"label": "not a TCC figure", "years": [
        {"ya": ya, "adjusted_profit": ir.money_obj(a["adjusted_profit"]), "total_income": ir.money_obj(a["total_income"]),
         "tax_payable_total": ir.money_obj(a["tax_payable_total_exact"]),
         "sum_of_partners_tax_payable": ir.money_obj(a["sum_of_partners_tax_payable"]), "tax_paid": ir.money_obj(a["paid"]),
         "tax_outstanding": nil_obj(a["outstanding"]), "overpaid": nil_obj(a["overpaid"])} for ya, a in s["annex"].items()]}
    carried = {"tcc_notes": s["tcc_notes"], "assumptions": s["assumptions"], "notes": s["notes"],
               "for_the_accountant": s["for_the_accountant"]}
    evidence = [{"ref": e["ref"], "type": e["type"]["value"], "period": e["period"]["value"], "held_by": e["held_by"]["value"]}
                for e in s["evidence"]]
    return ir.json_text({"notice": NOTICE, "status": "COMPLETE", "header": header, "partners": partners, "annex": annex,
                         "carried": carried, "open_points": s["open_points"], "evidence": evidence})


def title(code, name):
    if not code: return "# TCC working table"
    return f"# TCC working table: {code} ({name})" if name else f"# TCC working table: {code}"


def listed(label, items):
    return ([f"- {label}:"] + [f"  - {x}" for x in items]) if items else [f"- {label}: none"]


def partner_md(p):
    out = [f"## Partner {p['code']} (share {p['share']})", "", f"- TIN (OL-044): {p['tin']}", "",
           "PITA s.85(3) column set (OL-044):", ""]
    out += ir.table(["YA", "Chargeable income", "Tax payable", "Tax paid", "Tax outstanding or nil", "TIN"],
                    [[l["ya"], ir.money_text(l["chargeable_income"]), ir.money_text(l["tax_payable"]), ir.money_text(l["paid"]),
                      nil_text(l["outstanding"]), p["tin"]] for l in p["years"]])
    out += ["", "NTAA s.72(3) column set (NTAA-054):", ""]
    out += ir.table(["YA", "Total profits (read as total income, PITA s.36(1))", "Chargeable income", "Tax payable", "Tax paid",
                     "Tax outstanding"],
                    [[l["ya"], ir.money_text(l["total_profits"]), ir.money_text(l["chargeable_income"]),
                      ir.money_text(l["tax_payable"]), ir.money_text(l["paid"]), nil_text(l["outstanding"])] for l in p["years"]])
    out += ["", "Overpaid (in neither column set; refund or credit is for the accountant): "
            + "; ".join(f"{l['ya']} {nil_text(l['overpaid'])}" for l in p["years"]), ""]
    rows = [[l["ya"], KIND_TEXT[pay["kind"]], ir.money_text(pay["amount"]), pay["date_paid"], pay["evidence_ref"],
             pay["credit_note_ref"] or "none"] for l in p["years"] for pay in l["payments"]]
    if rows: out += ["Payments:", ""] + ir.table(["YA", "Kind", "Amount", "Date paid", "Evidence", "Credit note"], rows)
    else: out.append("Payments: none")
    unpaid = [str(l["ya"]) for l in p["years"] if not l["payments"]]
    return out + ["", "Years with no payment: " + (", ".join(unpaid) if unpaid else "none")]


def annex_md(s):
    out = ["## Partnership annex: not a TCC figure", "",
           "Not a TCC figure: for information only. Each partner is the taxpayer (OL-001). Tax outstanding and overpaid are "
           "summed per partner, never netted across partners.", ""]
    return out + ir.table(["YA", "Adjusted profit", "Total income", "Tax payable (partnership total)",
                           "Sum of partners' tax payable", "Tax paid", "Tax outstanding", "Overpaid"],
                          [[ya, ir.money_text(a["adjusted_profit"]), ir.money_text(a["total_income"]),
                            ir.money_text(a["tax_payable_total_exact"]), ir.money_text(a["sum_of_partners_tax_payable"]),
                            ir.money_text(a["paid"]), nil_text(a["outstanding"]), nil_text(a["overpaid"])]
                           for ya, a in s["annex"].items()])


def render_md(s, as_of=None):
    out = [NOTICE, "", title(s["client_code"], s["client_name"]), "", ir.DISCLAIMER, "", "Status: COMPLETE"]
    if as_of is not None: out.append(f"As of: {as_of}")
    out += ["", "## Header", "", f"- Application year: {s['application_year']}",
            "- Years of assessment: " + ", ".join(str(y) for y in s["years"]), f"- Regime: {REGIME}",
            "- Table: per partner, each partner being the taxpayer (OL-001); the partnership annex is not a TCC figure",
            "- Column sets: PITA s.85(3) (OL-044) and NTAA s.72(3) (NTAA-054), both shown until the accountant rules which law "
            "governs",
            "- Tax paid: direct payments plus tax deducted at source with its credit note reference (OL-046, NTAA-056)",
            "- Amounts: naira; each figure rounded half up to the kobo from its own exact value; tax outstanding and overpaid "
            "are differences of kobo values, \"nil\" when zero",
            f"- Income report (sha256): {s['report_sha256']}", "- Reference files (sha256):"]
    out += [f"  - {name}: {digest}" for name, digest in s["reference_sha256"].items()]
    for p in s["partners"]: out += [""] + partner_md(p)
    out += [""] + annex_md(s)
    fa = s["for_the_accountant"]
    out += ["", "## Carried from the income report (word for word)", ""]
    out += listed("TCC notes", s["tcc_notes"]) + listed("Assumptions", s["assumptions"]) + listed("Notes", s["notes"])
    out += listed("Assumptions applied", fa["assumptions_applied"])
    out += listed("Open rows relied on", [f"{o['row']} ({o['status']}): {o['rule']}" for o in fa["open_rows_relied_on"]])
    out += ["", "## Open points for the accountant", ""] + [f"- {o['id']}: {o['text']} ({o['status']})" for o in s["open_points"]]
    out += ["", "## Evidence index (references only; no document is copied)", ""]
    out += ir.table(["Reference", "Type", "Period", "Held by"],
                    [[e["ref"], e["type"]["value"], e["period"]["value"], e["held_by"]["value"]] for e in s["evidence"]])
    return "\n".join(out) + "\n"


def passed_steps(letter):
    letters = [k for k, _ in STEPS]
    return letters[:letters.index(letter)]


def render_stop_json(tcc, err, as_of=None):
    # a T stop: code, reason, ref, step and the checks passed before it; no figure
    code, name = ir.client_fields(tcc)
    out = {"notice": NOTICE, "status": "INCOMPLETE", "client_code": code, "client_name": name}
    if as_of is not None: out["as_of"] = as_of
    out["stop"] = {"code": err.code, "reason": err.reason, "ref": err.ref, "step": err.step, "step_name": dict(STEPS)[err.step],
                   "passed": passed_steps(err.step)}
    out["message"] = "No table figures are given."
    return ir.json_text(out)


def render_stop_md(tcc, err, as_of=None):
    code, name = ir.client_fields(tcc)
    names, passed = dict(STEPS), passed_steps(err.step)
    out = [NOTICE, "", title(code, name), "", ir.DISCLAIMER, "", "Status: INCOMPLETE"]
    if as_of is not None: out.append(f"As of: {as_of}")
    out += ["", f"- Stop: {err.code}", f"- Reason: {err.reason}", f"- Row or input: {err.ref}",
            f"- Stopped at step: {err.step} ({names[err.step]})",
            "- Checks passed before the stop: " + (", ".join(f"{k} ({names[k]})" for k in passed) if passed else "none"),
            "", "No table figures are given."]
    return "\n".join(out) + "\n"


def parse_args(argv):
    p = ir.Parser(prog="tcc_summary.py", description="Draft TCC working table for the accountant (not a TCC; not tax advice).")
    p.add_argument("report")
    p.add_argument("tcc")
    p.add_argument("--ref-dir", required=True)
    p.add_argument("--format", choices=["json", "md"], default="md")
    p.add_argument("--as-of", default=None)
    args = p.parse_args(argv)
    if args.as_of is not None:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", args.as_of):
            raise ir.UsageError(f"--as-of must be YYYY-MM-DD, got {args.as_of!r}")
        try: date.fromisoformat(args.as_of)
        except ValueError: raise ir.UsageError(f"--as-of is not a real date: {args.as_of!r}")
    return args


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", newline="\n")   # same bytes on every OS
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        if not Path(args.ref_dir).is_dir(): raise ir.UsageError(f"reference folder not found: {args.ref_dir}")
        money.load_json(Path(args.report).read_bytes().decode("utf-8"))
        tcc = money.load_json_file(args.tcc)
        ref_rows.file_sha256(args.ref_dir)
    except (ir.UsageError, OSError, ValueError) as err:    # MoneyError, JSONDecodeError and UnicodeDecodeError are ValueErrors
        print(f"usage or file error: {err}", file=sys.stderr)
        return 1
    try:
        result = summarise(args.report, args.tcc, args.ref_dir)
    except TccStop as err:
        sys.stdout.write(render_stop_json(tcc, err, args.as_of) if args.format == "json" else render_stop_md(tcc, err, args.as_of))
        return 3
    sys.stdout.write(render_json(result, args.as_of) if args.format == "json" else render_md(result, args.as_of))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
