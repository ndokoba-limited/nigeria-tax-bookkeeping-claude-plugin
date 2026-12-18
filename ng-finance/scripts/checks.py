"""Account-level integrity checks run by `ingest`.

Check numbers follow the Book Keeping VA methodology: #1 balance
reconciliation, #2 duplicates, #3 running-balance contiguity, #6 sign
convention, #12 outlier threshold, plus reversal netting. Cross-account
checks (#4, #5, #11) live in `load_statement.py` and `categorize.py`.

Every check returns a dict with "check" and "passed"; none changes the data.
"""

import pandas as pd

from reversal_netting import check_reversal_netting

# Bank charge narrations common to Nigerian statements; used to keep fee
# lines out of the outlier baseline (#12).
FEE_PATTERN = r"value added tax|\bvat\b|stamp duty|sms alert|atm charge|commission|maintenance fee|card fee|transfer fee|e-?levy|electronic money transfer levy"


def check_balance_reconciliation(df, opening_balance, closing_balance, tol=0.01):
    """#1: derived opening + credits - debits == stated closing.

    The opening is derived from the first row (its balance less its own net
    movement) because some exports label the balance after the first row as
    the opening balance.
    """
    if df.empty:
        derived, computed = opening_balance, opening_balance
    else:
        first = df.iloc[0]
        derived = first["balance"] - first["credit"] + first["debit"]
        computed = derived + df["credit"].sum() - df["debit"].sum()
    diff = abs(computed - closing_balance) if closing_balance is not None else None
    return {
        "check": "balance_reconciliation",
        "passed": bool(diff is not None and diff <= tol),
        "opening_balance_stated": opening_balance,
        "opening_balance_derived": round(derived, 2) if derived is not None else None,
        "closing_balance_stated": closing_balance,
        "closing_balance_computed": round(computed, 2) if computed is not None else None,
        "diff": round(diff, 2) if diff is not None else None,
    }


def check_duplicate_transactions(df, reference_unique=False):
    """#2: duplicates by the bank's own reference ID where it is one.

    If the bank profile sets REFERENCE_IS_UNIQUE (Moniepoint: one reference
    per posting line), rows with a non-empty reference are duplicates only if
    that reference appears more than once. Other banks' reference columns can
    be shared codes (GTB: one value on hundreds of rows), so for them, and for
    rows without a reference, the key is (date, debit, credit, narration,
    balance); balance stays in the key because same-day, same-amount fee lines
    are real separate rows.
    """
    if df.empty:
        return {"check": "duplicate_detection", "passed": True, "duplicate_count": 0,
                "by_reference": 0, "by_fallback_key": 0}
    ref = df["reference"].fillna("").astype(str).str.strip() if "reference" in df.columns else pd.Series("", index=df.index)
    has_ref = (ref != "") if reference_unique else pd.Series(False, index=df.index)
    by_ref = df[has_ref & ref.duplicated(keep=False)]
    no_ref = df[~has_ref]
    key = ["trans_date", "debit", "credit", "remarks", "balance"]
    by_key = no_ref[no_ref.duplicated(subset=key, keep=False)] if not no_ref.empty else no_ref
    return {
        "check": "duplicate_detection",
        "passed": bool(by_ref.empty and by_key.empty),
        "duplicate_count": len(by_ref) + len(by_key),
        "by_reference": len(by_ref),
        "by_fallback_key": len(by_key),
        "reference_key_used": bool(reference_unique),
        "rows_keyed_by_reference": int(has_ref.sum()),
    }


def check_running_balance_contiguity(df, tol=0.01, materiality=1.00):
    """#3: each balance = previous balance + credit - debit.

    Breaks under `materiality` (default NGN 1) are bank rounding, reported
    but not failed.
    """
    if df.empty or len(df) < 2:
        return {"check": "running_balance_contiguity", "passed": True, "break_count": 0, "material_break_count": 0}
    breaks, prev = [], None
    for idx, row in df.iterrows():
        if prev is not None:
            expected = round(prev + row["credit"] - row["debit"], 2)
            actual = round(row["balance"], 2)
            d = round(abs(expected - actual), 2)
            if d > tol:
                breaks.append({"row": int(idx), "diff": d})
        prev = row["balance"]
    material = [b for b in breaks if b["diff"] >= materiality]
    return {
        "check": "running_balance_contiguity",
        "passed": bool(not material),
        "break_count": len(breaks),
        "material_break_count": len(material),
        "immaterial_break_count": len(breaks) - len(material),
        "material_breaks": material[:10],
    }


def check_sign_convention(df):
    """#6: debit and credit non-negative and never both set on one row."""
    if df.empty:
        return {"check": "sign_convention", "passed": True, "both_nonzero_count": 0, "negative_count": 0}
    both = df[(df["debit"] > 0) & (df["credit"] > 0)]
    neg = df[(df["debit"] < 0) | (df["credit"] < 0)]
    return {"check": "sign_convention", "passed": bool(both.empty and neg.empty),
            "both_nonzero_count": len(both), "negative_count": len(neg)}


def fee_mask(df, pattern=FEE_PATTERN):
    if df.empty:
        return pd.Series(dtype=bool)
    return df["remarks"].fillna("").str.contains(pattern, case=False, regex=True)


def check_outlier_threshold(df, multiplier=3, fee_pattern=FEE_PATTERN):
    """#12 (informational): rows above multiplier x median, fees excluded.

    Fee lines are many and tiny; left in, they pull the median down and flag
    ordinary payments. They are removed from both the median and the flags.
    """
    if df.empty:
        return {"check": "outlier_threshold", "passed": True, "flagged_count": 0}
    amounts = df["debit"] + df["credit"]
    fees = fee_mask(df, fee_pattern)
    base = amounts[(amounts > 0) & ~fees]
    if base.empty:
        return {"check": "outlier_threshold", "passed": True, "flagged_count": 0, "fee_rows_excluded": int(fees.sum())}
    median = base.median()
    threshold = median * multiplier
    return {
        "check": "outlier_threshold",
        "passed": True,
        "median_transaction": round(median, 2),
        "threshold": round(threshold, 2),
        "flagged_count": int((base > threshold).sum()),
        "fee_rows_excluded": int(fees.sum()),
    }


def run_account_level_checks(df, opening_balance, closing_balance, reference_unique=False):
    return [
        check_balance_reconciliation(df, opening_balance, closing_balance),
        check_duplicate_transactions(df, reference_unique),
        check_running_balance_contiguity(df),
        check_sign_convention(df),
        check_outlier_threshold(df),
        check_reversal_netting(df),
    ]
