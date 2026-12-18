"""Net bank reversals that the bank marks with an explicit reference suffix.

A reversed transaction and its reversal are not duplicates (opposite sides,
different balances) but neither is real revenue or expense. Matching is keyed
on the bank's own marker (default suffix `_RVSL`, Moniepoint), never on
timestamp or amount alone. Fee lines reversed under their own suffixed
references are netted the same way.

A pair is netted only if: the base reference exists in the same account, the
two rows are on opposite sides, amounts match within tolerance, and the base
row is not later than the reversal. Anything else is an orphan, flagged for
review and not netted. A failed payment retried under a new reference is an
ordinary transaction and is not touched.
"""


def check_reversal_netting(df, suffix="_RVSL", tol=0.01):
    result = {
        "check": "reversal_netting",
        "passed": True,
        "reversed_pair_count": 0,
        "reversed_principal_and_fee_total": 0.0,
        "pairs": [],
        "orphan_or_unconfirmed_rvsl": [],
    }
    if df.empty or "reference" not in df.columns:
        return result
    ref = df["reference"].astype(str)
    is_rvsl = ref.str.endswith(suffix)
    if not is_rvsl.any():
        return result

    pairs, orphans, used = [], [], set()
    for idx in df.index[is_rvsl]:
        rv = df.loc[idx]
        base_ref = str(rv["reference"])[: -len(suffix)]
        candidates = [i for i in df.index[ref == base_ref] if i not in used]
        if not candidates:
            orphans.append({"rvsl_row": int(idx), "reason": "no matching base reference in this account"})
            continue
        b_idx = candidates[0]
        b = df.loc[b_idx]
        b_amt = round(float(b["debit"]) + float(b["credit"]), 2)
        r_amt = round(float(rv["debit"]) + float(rv["credit"]), 2)
        opposite = (b["debit"] > 0 and b["credit"] == 0 and rv["credit"] > 0 and rv["debit"] == 0) or (
            b["credit"] > 0 and b["debit"] == 0 and rv["debit"] > 0 and rv["credit"] == 0
        )
        if opposite and abs(b_amt - r_amt) <= tol and b["trans_date"] <= rv["trans_date"]:
            used.add(b_idx)
            pairs.append({"base_row": int(b_idx), "rvsl_row": int(idx), "amount": b_amt})
        else:
            orphans.append({
                "rvsl_row": int(idx),
                "candidate_base_row": int(b_idx),
                "reason": "reference matched but amount, side or order did not confirm a clean reversal",
            })

    result.update({
        "passed": not orphans,
        "reversed_pair_count": len(pairs),
        "reversed_principal_and_fee_total": round(sum(p["amount"] for p in pairs), 2),
        "pairs": pairs,
        "orphan_or_unconfirmed_rvsl": orphans,
    })
    return result


def reversed_row_index(result):
    """Row indices on either side of a confirmed pair."""
    return {i for p in result["pairs"] for i in (p["base_row"], p["rvsl_row"])}
