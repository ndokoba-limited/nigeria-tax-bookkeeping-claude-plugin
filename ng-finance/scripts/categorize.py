"""Rule-based categorisation: Nigerian narration rules plus the client register.

Each row gets exactly one category (check #8); rows no rule settles stay
"uncategorized" and form the exception queue. Rules are data:

    {"name": ..., "field": "remarks" | "beneficiary" | ..., "pattern": regex,
     "base": other rule name (instead of field/pattern),
     "exclude": [rule names], "category": true | false,
     "assign": category (default: the rule name), "counterparty": register code}

A rule's mask is (field matches pattern, or the base rule's mask) AND NOT
every rule in "exclude" that exists. Rules with "category": false are helpers
(used in excludes, never assigned). Categories are assigned in
`category_priority` order, later entries overriding earlier ones, and
reversal-netted rows are set to "reversed_no_effect" last.

Client rules (names of family members, project beneficiaries, own accounts)
come from the client's register and are merged over DEFAULT_RULES by name.

`books_categorize` is the books-layer pass (Step 5.5): it also gives each row
a counterparty code and a transfer pair id, and resolves rules with
"assign": "family" by side and held balance (a credit is funds_held_in; a
debit is funds_held_out while anything is held for that counterparty,
otherwise family_support). Books categories come only from the client's
register; there are no books default narration rules. A reversed row is
reversed_no_effect with no counterparty and no transfer pair, even when check
#5 also paired it. `categorize` is unchanged for every register that has no
"assign" key.

B9 (categorize-rules-expected.md): a rule may "assign" capital_introduced,
partnership_drawing, dividend_received, gift_given or share_capital (no
default rule gives them), and may carry "side": "credit" or "debit", so it
matches rows on that side only; any other side raises ValueError. A register
with no "side" key is unchanged.
"""
from decimal import Decimal

import pandas as pd

from reversal_netting import reversed_row_index

DEFAULT_RULES = [
    # Card-terminal narrations: checked first so a vendor's own name (for
    # example "... INVESTMENTS") is not read as a capital keyword.
    {"name": "pos_terminal", "field": "remarks", "pattern": r"POS purchase|POS transfer at|ATM transfer at", "category": False},
    {"name": "capital_investment_keyword", "field": "remarks", "pattern": r"capital|investment",
     "exclude": ["pos_terminal", "building_project_expense"]},
    {"name": "refund_unmatched", "field": "remarks", "pattern": r"refund", "exclude": ["building_project_expense"]},
    {"name": "bank_fee", "field": "remarks", "pattern": r"value added tax|stamp duty|sms alert charge|atm charge",
     "exclude": ["personal_household_narration", "building_project_expense", "capital_investment_keyword",
                 "family_named_counterparty", "refund_unmatched"]},
    {"name": "pos_purchase_expense", "base": "pos_terminal",
     "exclude": ["capital_investment_keyword", "family_named_counterparty", "personal_household_narration",
                 "refund_unmatched", "building_project_expense"]},
]

DEFAULT_PRIORITY = ["refund_unmatched", "capital_investment_keyword", "bank_fee", "pos_purchase_expense"]

# Books layer (Step 5.5). Categories the books map to accounts
# (evals/books/hand/books-expected.md section 3); "family" is resolved to
# funds_held_in, funds_held_out or family_support by books_categorize.
BOOKS_CATEGORIES = {
    "customer_income", "loan_received", "loan_repayment", "drawings", "funds_held_in", "funds_held_out",
    "family_support", "gift_received", "own_account_transfer", "purchases", "rent", "transport", "utilities",
    "wages", "professional_fees", "other_expense", "fixed_asset_purchase",
}
# Categories a rule may "assign". own_account_transfer comes only from check #5
# and reversed_no_effect only from reversal netting.
ASSIGNABLE = (BOOKS_CATEGORIES - {"own_account_transfer"}) | {
    "refund_unmatched", "capital_investment_keyword", "bank_fee", "pos_purchase_expense",
    "family_named_counterparty", "personal_household_narration", "building_project_expense", "family",
}
# B9 (categorize-rules-expected.md): the individual categories of B7 and the company's share_capital (B6) come
# only from a register rule on the counterparty; no default rule gives them.
ASSIGNABLE |= {"capital_introduced", "partnership_drawing", "dividend_received", "gift_given", "share_capital"}
SIDES = ("credit", "debit")


def merge_rules(register):
    rules = {r["name"]: dict(r) for r in DEFAULT_RULES}
    for r in register.get("rules", []):
        rules[r["name"]] = {**rules.get(r["name"], {}), **r}
    priority = register.get("category_priority", DEFAULT_PRIORITY)
    return rules, priority


def _evaluate(df, rules):
    masks, visiting = {}, set()

    def mask(name):
        if name in masks:
            return masks[name]
        if name in visiting:
            raise ValueError(f"Rule cycle at '{name}'")
        visiting.add(name)
        r = rules[name]
        if "base" in r:
            m = mask(r["base"]).copy()
        else:
            m = df[r["field"]].fillna("").astype(str).str.contains(r["pattern"], case=False, regex=True)
        for ex in r.get("exclude", []):
            if ex in rules:
                m &= ~mask(ex)
        if "side" in r:                                      # B9: a rule for one side only
            if r["side"] not in SIDES:
                raise ValueError(f"Rule '{name}' has side '{r['side']}'; use credit or debit")
            m &= df[r["side"]] > 0
        visiting.discard(name)
        masks[name] = m
        return m

    for name in rules:
        mask(name)
    return masks


def categorize(df, register=None, reversal_result=None):
    """Returns (category Series, masks dict)."""
    rules, priority = merge_rules(register or {})
    masks = _evaluate(df, rules)
    cat = pd.Series("uncategorized", index=df.index)
    for name in priority:
        if rules.get(name, {}).get("category", True) and name in masks:
            cat[masks[name]] = rules[name].get("assign", name)
    if reversal_result:
        rev = df.index.isin(reversed_row_index(reversal_result))
        cat[rev] = "reversed_no_effect"
        masks["reversed_no_effect"] = pd.Series(rev, index=df.index)
    return cat, masks


def books_categorize(df, register=None, transfer_pairs=(), reversed_ids=()):
    """Books-layer categories for a combined frame of all the client's accounts.

    df needs columns id, account, trans_date, debit, credit and every rule
    field. transfer_pairs: (id_a, id_b) pairs confirmed by check #5
    (find_internal_transfers). reversed_ids: row ids netted by
    reversal_netting. Returns a frame of id, category, counterparty,
    transfer_pair in df's order. Raises ValueError for an unknown "assign",
    a family rule with no counterparty, or a pair or reversed id not in df.
    """
    rules, priority = merge_rules(register or {})
    for name, r in rules.items():
        target = r.get("assign")
        if target is not None and target not in ASSIGNABLE:
            raise ValueError(f"Rule '{name}' assigns unknown category '{target}'")
        if target == "family" and not r.get("counterparty"):
            raise ValueError(f"Family rule '{name}' has no counterparty")
    masks = _evaluate(df, rules)
    cat = pd.Series("uncategorized", index=df.index, dtype=object)
    party = pd.Series([None] * len(df), index=df.index, dtype=object)
    for name in priority:
        if rules.get(name, {}).get("category", True) and name in masks:
            m = masks[name]
            cat[m] = rules[name].get("assign", name)
            party[m] = rules[name].get("counterparty")
    pair = pd.Series([None] * len(df), index=df.index, dtype=object)
    index_of = {row_id: i for i, row_id in zip(df.index, df["id"])}

    def locate(row_id):
        if row_id not in index_of:
            raise ValueError(f"Row id '{row_id}' is not in the rows")
        return index_of[row_id]

    ordered = sorted(([locate(a), locate(b)] for a, b in transfer_pairs),
                     key=lambda p: min((df.at[i, "trans_date"], df.at[i, "id"]) for i in p))
    for n, idxs in enumerate(ordered, 1):
        for i in idxs:
            cat[i], party[i], pair[i] = "own_account_transfer", None, f"T{n}"
    for row_id in reversed_ids:
        i = locate(row_id)
        cat[i], party[i], pair[i] = "reversed_no_effect", None, None

    held = {}
    family = df.index[cat == "family"]
    for i in sorted(family, key=lambda i: (df.at[i, "trans_date"], df.at[i, "id"])):
        code = party[i]
        credit, debit = Decimal(str(df.at[i, "credit"])), Decimal(str(df.at[i, "debit"]))
        if credit > 0:
            cat[i] = "funds_held_in"
            held[code] = held.get(code, Decimal(0)) + credit
        elif held.get(code, Decimal(0)) > 0:
            cat[i] = "funds_held_out"
            held[code] -= min(debit, held[code])
        else:
            cat[i] = "family_support"
    return pd.DataFrame({"id": df["id"], "category": cat, "counterparty": party, "transfer_pair": pair})


def breakdown(df, cat):
    g = df.assign(category=cat).groupby("category").agg(
        txns=("category", "size"), debit=("debit", "sum"), credit=("credit", "sum"))
    return {k: {"txns": int(v["txns"]), "debit": round(v["debit"], 2), "credit": round(v["credit"], 2)}
            for k, v in g.to_dict("index").items()}


def find_internal_transfers(df_a, df_b, ids_a, ids_b, transfer_pattern, tol=0.01):
    """Check #5 between two of the client's own accounts.

    ids_x = {"number": ..., "name_fragment": ...} for account x, from the
    register. A row on one side refers to the other account by number in the
    source/beneficiary field or by name fragment in beneficiary/narration.
    It is matched to a row on the other side with the same timestamp and
    amount; the pair is confirmed only if a narration matches
    `transfer_pattern`, otherwise it is listed as ambiguous and not netted.
    """
    def refers(df, other):
        frag = other["name_fragment"]
        return ((df["source"] == other["number"]) | (df["beneficiary"] == other["number"])
                | df["beneficiary"].str.contains(frag, case=False, na=False)
                | df["remarks"].str.contains(frag, case=False, na=False))

    ca, cb = df_a[refers(df_a, ids_b)], df_b[refers(df_b, ids_a)]
    confirmed, ambiguous = [], []
    for ia, ra in ca.iterrows():
        amt = ra["debit"] + ra["credit"]
        m = cb[(cb["trans_date"] == ra["trans_date"]) & ((cb["debit"] + cb["credit"] - amt).abs() <= tol)]
        if m.empty:
            ambiguous.append({"row_a": int(ia), "reason": "no counterpart with same time and amount"})
            continue
        ib = m.index[0]
        text = f"{ra['remarks']} {df_b.loc[ib, 'remarks']}"
        entry = {"row_a": int(ia), "row_b": int(ib), "amount": float(amt)}
        if pd.Series([text]).str.contains(transfer_pattern, case=False, regex=True).iloc[0]:
            confirmed.append(entry)
        else:
            ambiguous.append({**entry, "reason": "cross-reference found but narration does not read as a transfer"})
    return confirmed, ambiguous
