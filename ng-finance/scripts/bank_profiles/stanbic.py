"""Stanbic IBTC statement (.xlsx, openpyxl).

Format notes: row 1 is one summary cell (account number, opening and closing
balance, date range as text); row 2 is the column header; data from row 3.
Columns: S/N, POSTING DATE, VALUE DATE, DESCRIPTION, DEBIT, CREDIT, BALANCE.
The summary's "opening balance" can be the balance after the first row;
check #1 derives the true opening from the first row instead.
"""
import re

import openpyxl
import pandas as pd

BANK = "stanbic"
FILE_GLOB = "*.xlsx"
REFERENCE_IS_UNIQUE = False  # no reference column
EXTRACT_COLUMNS = {"date": "trans_date", "debit": "debit", "credit": "credit", "channel": None, "counterparty": None, "narration": "remarks"}  # see moniepoint.py
KEEP_TOKENS = ["NIP", "POS", "ATM", "USSD", "TRANSFER", "TRF", "VAT", "SMS"]


def _f(s):
    return float(str(s).replace(",", "")) if s not in (None, "") else None


def parse_file(path):
    ws = openpyxl.load_workbook(path, data_only=True).active
    rows = list(ws.iter_rows(values_only=True))
    line = rows[0][0] or ""
    acct = re.search(r"Account Number\s*:\s*(\S+)", line)
    opening = re.search(r"Opening Balance\s*:\s*([\d,.-]+)", line)
    closing = re.search(r"Closing Balance\s*:\s*([\d,.-]+)", line)
    header = {
        "account_no": acct.group(1) if acct else "",
        "currency": "NGN",
        "opening_balance": _f(opening.group(1)) if opening else None,
        "closing_balance": _f(closing.group(1)) if closing else None,
        "source_file": str(path).replace("\\", "/").split("/")[-1],
    }
    records = []
    for r in rows[2:]:
        if r[0] is None:
            continue
        _, posting, value, desc, debit, credit, balance = (list(r) + [None] * 7)[:7]
        records.append({
            "trans_date": posting, "value_date": value, "reference": "",
            "debit": float(debit or 0), "credit": float(credit or 0), "balance": float(balance or 0),
            "branch": "", "remarks": desc or "",
        })
    df = pd.DataFrame(records)
    if not df.empty:
        df["trans_date"] = pd.to_datetime(df["trans_date"])
        df["value_date"] = pd.to_datetime(df["value_date"])
        df["bank"] = BANK
        df["account_no"] = header["account_no"]
        df["currency"] = "NGN"
    return header, df
