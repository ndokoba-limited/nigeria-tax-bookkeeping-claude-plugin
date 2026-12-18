"""Bank profiles: one module per bank or wallet export format.

Each profile exposes BANK, FILE_GLOB, REFERENCE_IS_UNIQUE (whether the
reference column is a per-row transaction ID, used by duplicate check #2)
and parse_file(path) -> (header, df).
Profiles whose exports can arrive as several date-chunked files also expose
account_key(path) and merge_chunks(parsed); profiles with an independent
recount (#11) expose recount(path).

Standard columns in df: trans_date, value_date, reference, debit, credit,
balance, branch, remarks, bank, account_no, currency. Debit and credit are
both non-negative; a row has one or the other.

Profiles hold format knowledge only: no account numbers, names or rows.
"""
from importlib import import_module

PROFILES = ("moniepoint", "gtb", "stanbic", "access")


def get(bank):
    if bank not in PROFILES:
        raise ValueError(f"No bank profile '{bank}'. Known: {', '.join(PROFILES)}")
    return import_module(f"bank_profiles.{bank}")
