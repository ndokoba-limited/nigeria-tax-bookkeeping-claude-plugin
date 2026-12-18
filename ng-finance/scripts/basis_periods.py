"""Basis periods for a partnership under PITA s.24 (printed wording; FA 2020 s.27)."""
import re
from datetime import date, timedelta
from decimal import Decimal

import money
import ref_rows

_ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

ROWS = {
    "OL-003": ("preceding-year basis",),
    "OL-004": ("new trade", "first accounting period", "period just ended"),
    "OL-005": ("cessation",),
    "OL-091": ("basis period for allowances",),
    "OL-092": ("overlapping basis periods",),
}


class StopRun(Exception):
    def __init__(self, code, reason, ref):
        self.code = code
        self.reason = reason
        self.ref = ref
        super().__init__(f"{code}: {reason} [{ref}]")

    def __str__(self):
        return f"{self.code}: {self.reason} [{self.ref}]"


def item(node, name):
    if (
        isinstance(node, dict)
        and set(node) == {"value", "supplied_by", "date"}
        and isinstance(node["supplied_by"], str)
        and node["supplied_by"]
    ):
        iso_date(node["date"], name)
        return node["value"]
    raise StopRun(
        "S5",
        f"{name} must be an object with value, supplied_by (non-empty text) and date (YYYY-MM-DD)",
        name,
    )


def iso_date(text, name):
    if isinstance(text, str) and _ISO.fullmatch(text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            pass
    raise StopRun("S5", f"{name} must be a real date in YYYY-MM-DD form, got {text!r}", name)


def check_rows(rows, ya, ids):
    for row_id in ids:
        try:
            row = ref_rows.get(rows, row_id, ya)
            ref_rows.require_wording(row, *ROWS[row_id])
        except ref_rows.RefRowError as exc:
            if str(exc).startswith("wording changed"):
                raise StopRun("S4", str(exc), row_id) from exc
            raise StopRun("S3", str(exc), row_id) from exc


def twelve_month_end(start):
    if start.month == 2 and start.day == 29:
        return date(start.year + 1, 3, 1) - timedelta(days=1)
    return date(start.year + 1, start.month, start.day) - timedelta(days=1)


def _check_consecutive_and_length(periods):
    day = timedelta(days=1)
    for k in range(2, len(periods) + 1):
        if periods[k][0] != periods[k - 1][1] + day:
            raise StopRun(
                "S18",
                "accounting periods are not consecutive",
                f"accounting_periods[{k}].start",
            )
    for k in range(1, len(periods) + 1):
        if periods[k][1] > twelve_month_end(periods[k][0]):
            raise StopRun(
                "S18",
                f"accounting period {k} is over 12 months",
                f"accounting_periods[{k}].end",
            )


def derive(inputs, rows):
    day = timedelta(days=1)

    years = item(inputs.get("years_of_assessment"), "years_of_assessment")
    if not (
        isinstance(years, list)
        and years
        and all(isinstance(ya, int) and not isinstance(ya, bool) for ya in years)
    ):
        raise StopRun("S5", "years_of_assessment must be a list of years", "years_of_assessment")
    if any(later <= earlier for earlier, later in zip(years, years[1:])):
        raise StopRun("S5", "years_of_assessment must be strictly ascending with no repeats", "years_of_assessment")
    for ya in years:
        if ya == 2026:
            raise StopRun("S1", "2026 regime not implemented", "years_of_assessment")
        if ya < 2023 or ya > 2025:
            raise StopRun(
                "S2",
                f"YA {ya} is outside the reference tables (YA 2023-2026)",
                "years_of_assessment",
            )

    if "cessation_date" in inputs:
        check_rows(rows, years[0], ["OL-005"])
        raise StopRun(
            "S7",
            "cessation not supported in this build (PITA s.25; OL-005)",
            "cessation_date",
        )

    for ya in years:
        check_rows(rows, ya, ["OL-003", "OL-004", "OL-091", "OL-092"])

    commencement = iso_date(
        item(inputs.get("commencement_date"), "commencement_date"), "commencement_date"
    )

    aps = inputs.get("accounting_periods")
    if not isinstance(aps, list) or not aps:
        raise StopRun("S5", "accounting_periods must be a list", "accounting_periods")
    labels = [ap.get("period") if isinstance(ap, dict) else None for ap in aps]
    if any(not isinstance(v, int) or isinstance(v, bool) for v in labels) or labels != list(
        range(1, len(aps) + 1)
    ):
        raise StopRun(
            "S18",
            "accounting period labels must be 1, 2, 3 ... in order",
            "accounting_periods",
        )
    periods = {}
    for k, ap in enumerate(aps, start=1):
        ref = f"accounting_periods[{k}]"
        start = iso_date(item(ap.get("start"), ref + ".start"), ref + ".start")
        end = iso_date(item(ap.get("end"), ref + ".end"), ref + ".end")
        if end < start:
            raise StopRun("S18", f"accounting period {k} ends before it starts", ref + ".end")
        raw = item(ap.get("adjusted_profit"), ref + ".adjusted_profit")
        if isinstance(raw, (int, Decimal)) and not isinstance(raw, bool) and raw < 0:
            raise StopRun(
                "S6",
                "adjusted profit is a loss; PITA s.36 loss relief is not tabled",
                ref + ".adjusted_profit",
            )
        try:
            profit = money.amount(raw, ref + ".adjusted_profit")
        except money.MoneyError as err:
            raise StopRun("S5", str(err), ref + ".adjusted_profit") from err
        periods[k] = (start, end, profit)

    if commencement < date(2023, 1, 1):
        if "basis_periods" not in inputs:
            raise StopRun(
                "S23",
                "commencement before 1 January 2023: basis periods not built; accountant to supply basis_periods",
                "commencement_date",
            )
        supplied = inputs["basis_periods"]
        if not isinstance(supplied, list):
            raise StopRun("S5", "basis_periods must be a list", "basis_periods")
        by_year = {}
        for i, bp in enumerate(supplied, start=1):
            ref = f"basis_periods[{i}]"
            ya = bp.get("ya") if isinstance(bp, dict) else None
            if not isinstance(ya, int) or isinstance(ya, bool) or ya in by_year:
                raise StopRun(
                    "S18",
                    "basis_periods needs one entry per year of assessment",
                    "basis_periods",
                )
            s = iso_date(item(bp.get("start"), ref + ".start"), ref + ".start")
            e = iso_date(item(bp.get("end"), ref + ".end"), ref + ".end")
            by_year[ya] = (s, e)
        if set(by_year) != set(years):
            raise StopRun(
                "S18",
                "basis_periods needs one entry per year of assessment",
                "basis_periods",
            )
        _check_consecutive_and_length(periods)
        spans = list(by_year.values())
        for i, (s1, e1) in enumerate(spans):
            for s2, e2 in spans[i + 1:]:
                if (s1, e1) != (s2, e2) and s1 <= e2 and s2 <= e1:
                    raise StopRun("S18", "supplied basis periods overlap", "OL-092")
        result = []
        used = set()
        for ya in years:
            s, e = by_year[ya]
            match = [k for k, (ps, pe, _) in periods.items() if ps == s and pe == e]
            if not match:
                raise StopRun(
                    "S18",
                    "supplied basis period does not match an accounting period; no apportionment",
                    "basis_periods",
                )
            k = match[0]
            if k in used:
                raise StopRun("S18", "the same accounting period is matched to two years", "OL-092")
            used.add(k)
            result.append(
                {
                    "ya": ya,
                    "year_number": None,
                    "rule": "accountant-supplied",
                    "start": s,
                    "end": e,
                    "period": k,
                    "adjusted_profit": periods[k][2],
                    "rows": ["OL-091"],
                }
            )
        return result

    if periods[1][0] != commencement:
        raise StopRun(
            "S18",
            "accounting period 1 does not start on the commencement date",
            "accounting_periods[1].start",
        )
    _check_consecutive_and_length(periods)

    result = []
    for ya in years:
        n = ya - commencement.year + 1
        if n < 1:
            raise StopRun(
                "S18",
                f"YA {ya} is before the commencement year",
                "years_of_assessment",
            )
        if n not in periods:
            raise StopRun("S18", f"no accounting period {n} for YA {ya}", "accounting_periods")
        if n == 1:
            start, end, rule = commencement, periods[1][1], "s.24(a)"
        elif n == 2:
            start, end, rule = periods[1][1] + day, periods[2][1], "s.24(b)"
        else:
            start, end, rule = periods[n - 1][1] + day, periods[n][1], "s.24(c)"
        result.append(
            {
                "ya": ya,
                "year_number": n,
                "rule": rule,
                "start": start,
                "end": end,
                "period": n,
                "adjusted_profit": periods[n][2],
                "rows": ["OL-004", "OL-091"],
            }
        )
    return result
