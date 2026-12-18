"""Rebuild true booking order from each row's own Balance Before / Balance After.

Some banks (Moniepoint confirmed) stamp a transfer and its fee lines with the
same timestamp to the second, and neither the file order nor a stable sort by
date reliably matches the order the balance moved in. Walking the chain from
the opening balance, picking the row whose balance_before equals the running
balance, gives the order that reconciles.

Rows needed: `balance_before` and `balance` (balance after).
"""
from collections import defaultdict, deque


def reorder_by_balance_chain(records, opening_balance):
    """Returns (ordered_records, ambiguous_flags, broken_flags).

    ambiguous: more than one unused row has the current balance as its
    balance_before; the earliest in file order is taken and the tie recorded.
    broken: no unused row starts at the current balance; the next row in file
    order is used so the walk continues, and the gap is recorded for review.
    """
    n = len(records)
    buckets = defaultdict(deque)
    for i, rec in enumerate(records):
        buckets[round(rec["balance_before"], 2)].append(i)

    order, used, ambiguous, broken = [], set(), [], []
    current = round(opening_balance, 2)
    while len(order) < n:
        bucket = buckets.get(current)
        if bucket:
            idx = bucket.popleft()
            if bucket:
                ambiguous.append({"balance": current, "chosen_row": idx, "other_candidate_rows": list(bucket)})
        else:
            remaining = [i for i in range(n) if i not in used]
            if not remaining:
                break
            idx = remaining[0]
            broken.append({
                "expected_balance_before": current,
                "fallback_row": idx,
                "actual_balance_before": records[idx]["balance_before"],
            })
            own = buckets.get(round(records[idx]["balance_before"], 2))
            if own and idx in own:
                own.remove(idx)
        used.add(idx)
        order.append(idx)
        current = round(records[idx]["balance"], 2)

    return [records[i] for i in order], ambiguous, broken
