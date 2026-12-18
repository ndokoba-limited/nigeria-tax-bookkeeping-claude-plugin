"""K91 fixture writer (Step 5.5, job B9): invented raw statements and client file for books_input.py.

Data typed from evals/books/hand/bridge-expected.md sections 2 and 3, its addendum (A6, A7), addendum 2 (B3, B4,
B6: V15 to V19d) and addendum 3 (V20 to V22); the read-back test
(test_k91_fixture.py) reads the written files through the bank profiles and compares every cell with the hand
file's own tables. Invented data only: the account numbers SYNTH-MP-0001, SYNTH-MP-0002 and SYNTH-ST-0003 cannot be
real. xlsx files carry a creation time, so the fixture is pinned by the hand file, not by xlsx hashes.

    python -B k91_fixture.py OUT_DIR [VARIANT]

Writes OUT_DIR/raw/<bank>/*.xlsx and OUT_DIR/K91-client.local.md. VARIANT is one of VARIANTS (default: base).
"""
import copy
import datetime as dt
import json
import sys
from pathlib import Path

import openpyxl

ACCOUNT_NAME = "HERON WEAVES SYNTH"
# Moniepoint rows: (key, date-time, type, ref, debit, credit, before, after, beneficiary, source, narration)
BK1_JAN = [
    ("r1", "2024-01-03 09:15:00", "TRANSFER", "HW-0001", 0, 120000.00, 0.00, 120000.00, "", "CUST ONE SYNTH",
     "Payment for order (synthetic)"),
    ("r3", "2024-01-10 14:00:00", "CHARGE", "HW-0003", 10.75, 0, 90000.00, 89989.25, "", "",
     "Value added tax on transfer fee"),
    ("r2", "2024-01-10 14:00:00", "TRANSFER", "HW-0002", 30000.00, 0, 120000.00, 90000.00, "SUPPLY ONE SYNTH", "",
     "Yarn purchase (synthetic)"),
    ("r4", "2024-01-15 11:00:00", "TRANSFER", "HW-0004", 25000.00, 0, 89989.25, 64989.25, "SYNTH-MP-0002", "",
     "Own transfer to HERON WALLET (synthetic)"),
    ("r5", "2024-01-20 16:30:00", "POS", "HW-0005", 8000.00, 0, 64989.25, 56989.25, "", "",
     "POS purchase at SYNTH STORE"),
    ("r6", "2024-01-20 16:45:00", "REVERSAL", "HW-0005_RVSL", 0, 8000.00, 56989.25, 64989.25, "", "",
     "Reversal POS purchase"),
]
BK1_FEB = [
    ("r7", "2024-02-02 10:00:00", "TRANSFER", "HW-0006", 0, 15000.00, 64989.25, 79989.25, "", "FAMILY ONE SYNTH",
     "From FAMILY ONE SYNTH (synthetic)"),
    ("r8", "2024-02-09 12:00:00", "TRANSFER", "HW-0007", 10000.00, 0, 79989.25, 69989.25, "FAMILY ONE SYNTH", "",
     "To FAMILY ONE SYNTH (synthetic)"),
    ("r9", "2024-02-14 09:00:00", "TRANSFER", "HW-0008", 0, 40000.00, 69989.25, 109989.25, "", "UNKNOWN SYNTH",
     "Transfer (synthetic)"),
    ("r10", "2024-02-20 15:00:00", "TRANSFER", "HW-0009", 20000.00, 0, 109989.25, 89989.25, "PARTNER ONE SYNTH", "",
     "To PARTNER ONE SYNTH (synthetic)"),
    ("r11", "2024-02-29 23:00:00", "CHARGE", "HW-0010", 50.00, 0, 89989.25, 89939.25, "", "", "SMS alert charge"),
]
BK2_JAN = [
    ("w1", "2024-01-15 11:00:00", "TRANSFER", "HW-1001", 0, 25000.00, 0.00, 25000.00, "", "SYNTH-MP-0001",
     "Own transfer from HERON MAIN (synthetic)"),
    ("w2", "2024-01-25 13:00:00", "TRANSFER", "HW-1002", 6500.00, 0, 25000.00, 18500.00, "SUPPLY ONE SYNTH", "",
     "Dye purchase (synthetic)"),
]
# Stanbic rows: (key, date, description, debit, credit, balance)
BK3_FEB = [
    ("s1", "2024-02-12", "TRF FROM CUST ONE SYNTH", None, 7500.00, 7500.00),
    ("s2", "2024-02-29", "SMS alert charge", 50.00, None, 7450.00),
]

# Moniepoint files: name -> summary (account no, range, opening, closing, total debit, total credit, currency), rows
def base_raw():
    return {
        "moniepoint": {
            "K91-BK1-2024-01.xlsx": {"account": "SYNTH-MP-0001", "range": "01/01/2024 - 31/01/2024", "opening": 0,
                                     "closing": 64989.25, "debit": 63010.75, "credit": 128000.00, "currency": "NGN",
                                     "rows": copy.deepcopy(BK1_JAN), "status": {}},
            "K91-BK1-2024-02.xlsx": {"account": "SYNTH-MP-0001", "range": "01/02/2024 - 29/02/2024",
                                     "opening": 64989.25, "closing": 89939.25, "debit": 30050.00, "credit": 55000.00,
                                     "currency": "NGN", "rows": copy.deepcopy(BK1_FEB), "status": {}},
            "K91-BK2-2024-01.xlsx": {"account": "SYNTH-MP-0002", "range": "01/01/2024 - 31/01/2024", "opening": 0,
                                     "closing": 18500.00, "debit": 6500.00, "credit": 25000.00, "currency": "NGN",
                                     "rows": copy.deepcopy(BK2_JAN), "status": {}},
        },
        "stanbic": {
            "K91-BK3-2024-02.xlsx": {"cell": "Account Number : SYNTH-ST-0003 Opening Balance : 0.00 "
                                             "Closing Balance : 7,450.00 01-Feb-2024 to 29-Feb-2024",
                                     "rows": copy.deepcopy(BK3_FEB)},
        },
    }


SUPPLIED = {"supplied_by": "synthetic", "date": "2026-12-01"}


def base_register():
    return {
        "rules": [
            {"name": "customer_CUS1", "field": "source", "pattern": "CUST ONE SYNTH", "assign": "customer_income",
             "counterparty": "CUS1"},
            {"name": "supplier_SUP1", "field": "beneficiary", "pattern": "SUPPLY ONE SYNTH", "assign": "purchases",
             "counterparty": "SUP1"},
            {"name": "drawings_P1", "field": "beneficiary", "pattern": "PARTNER ONE SYNTH", "assign": "drawings",
             "counterparty": "P1"},
            {"name": "family_FAM1", "field": "remarks", "pattern": "FAMILY ONE SYNTH", "assign": "family",
             "counterparty": "FAM1"},
        ],
        "category_priority": ["refund_unmatched", "capital_investment_keyword", "bank_fee", "pos_purchase_expense",
                              "customer_CUS1", "supplier_SUP1", "drawings_P1", "family_FAM1"],
        "own_accounts": [
            {"number": "SYNTH-MP-0001", "name_fragment": "HERON MAIN", "code": "BK1"},
            {"number": "SYNTH-MP-0002", "name_fragment": "HERON WALLET", "code": "BK2"},
            {"number": "SYNTH-ST-0003", "name_fragment": "HERON STANBIC", "code": "BK3"},
        ],
        "transfer_pattern": "own transfer",
    }


def base_profile():
    s = SUPPLIED
    return {
        "entity": {"value": "partnership", **s},
        "year_end": {"value": "12-31", **s},
        "commencement_date": {"value": "2024-01-01", **s},
        "periods": [{"start": "2024-01-01", "end": "2024-12-31", **s}],
        "accounts": [
            {"code": "BK1", "ledger": "1010", "name": "Moniepoint main (synthetic)", "opened": "2024-01-01",
             "opening_balance": 0, **s},
            {"code": "BK2", "ledger": "1020", "name": "Moniepoint wallet (synthetic)", "opened": "2024-01-01",
             "opening_balance": 0, **s},
            {"code": "BK3", "ledger": "1030", "name": "Stanbic current (synthetic)", "opened": "2024-01-01",
             "opening_balance": 0, **s},
        ],
        "partners": [
            {"code": "P1", "share": "1/2", "from": "2024-01-01", "to": None, **s},
            {"code": "P2", "share": "1/2", "from": "2024-01-01", "to": None, **s},
        ],
        "counterparties": [
            {"code": "CUS1", "role": "customer", **s},
            {"code": "SUP1", "role": "supplier", **s},
            {"code": "FAM1", "role": "family", "drawings_partner": "P1", **s},
        ],
        "loans": [],
        "assets": [],
        "adjustments": [],
    }


ADJUSTMENT_V14 = {"row_id": "BK1-20240214-01-1fc182d7", "category": "customer_income", "counterparty": "CUS1",
                  "reason": "Owner confirmed a customer payment (synthetic)", **SUPPLIED}


def variant_data(name="base"):
    """(raw, register, profile, extra_folders) for a variant of bridge-expected.md section 6 or the addendum."""
    raw, reg, prof, extra = base_raw(), base_register(), base_profile(), {}
    mp, st = raw["moniepoint"], raw["stanbic"]
    if name == "base":
        pass
    elif name == "V1":
        f = mp["K91-BK2-2024-01.xlsx"]
        f["rows"].append(("w3", "2024-02-05 08:30:00", "TRANSFER", "HW-1003", 18000.00, 0, 18500.00, 500.00,
                          "SYNTH-ST-0003", "", "Own transfer to HERON STANBIC (synthetic)"))
        f.update(closing=500.00, debit=24500.00, range="01/01/2024 - 29/02/2024")
        s = st["K91-BK3-2024-02.xlsx"]
        s["rows"] = [("s0", "2024-02-05", "Own transfer from HERON WALLET (synthetic)", None, 18000.00, 18000.00),
                     ("s1", "2024-02-12", "TRF FROM CUST ONE SYNTH", None, 7500.00, 25500.00),
                     ("s2", "2024-02-29", "SMS alert charge", 50.00, None, 25450.00)]
        s["cell"] = s["cell"].replace("7,450.00", "25,450.00")
    elif name == "V2":
        mp["K91-BK1-2024-02.xlsx"]["opening"] = 64989.00
    elif name == "V3":
        mp["K91-BK1-2024-02.xlsx"]["status"] = {"r11": "FAILED"}
    elif name == "V4":
        rows = mp["K91-BK1-2024-01.xlsx"]["rows"]
        rows[5] = rows[5][:3] + ("HW-0099_RVSL",) + rows[5][4:]
    elif name == "V5":
        rows = mp["K91-BK2-2024-01.xlsx"]["rows"]
        rows[1] = rows[1][:3] + ("HW-1001",) + rows[1][4:]
    elif name == "V6":
        reg["own_accounts"] = reg["own_accounts"][:2]
    elif name == "V7":
        del raw["stanbic"]
    elif name == "V8":
        mp["K91-BK2-2024-01.xlsx"]["currency"] = "USD"
    elif name == "V9":
        del reg["rules"][3]["counterparty"]
    elif name == "V11":
        prof["accounts"][0]["opening_balance"] = 1000
    elif name == "V12":
        extra["opay"] = ["K91-opay-2024-01.xlsx"]
    elif name == "V13":
        del mp["K91-BK1-2024-02.xlsx"]
        mp["K91-BK1-2024-03.xlsx"] = {
            "account": "SYNTH-MP-0001", "range": "01/03/2024 - 31/03/2024", "opening": 64989.25,
            "closing": 64939.25, "debit": 50.00, "credit": 0, "currency": "NGN", "status": {},
            "rows": [("m1", "2024-03-29 23:00:00", "CHARGE", "HW-0011", 50.00, 0, 64989.25, 64939.25, "", "",
                      "SMS alert charge")]}
    elif name in ("V14a", "V14b"):
        prof["adjustments"] = [dict(ADJUSTMENT_V14)]
        if name == "V14b":
            f = mp["K91-BK1-2024-02.xlsx"]
            rows = f["rows"]
            moved = []
            for r in rows:
                if r[0] in ("r9", "r10", "r11"):
                    before = r[6] if r[0] == "r9" else round(r[6] - 50, 2)
                    r = r[:6] + (before, round(r[7] - 50, 2)) + r[8:]
                if r[0] == "r9":
                    moved.append(("x1", "2024-02-14 08:00:00", "CHARGE", "HW-0012", 50.00, 0, 69989.25, 69939.25,
                                  "", "", "SMS alert charge"))
                    r = r[:6] + (69939.25,) + r[7:]
                moved.append(r)
            f["rows"] = moved
            f.update(debit=30100.00, closing=89889.25)
    # bridge-expected-addendum-2.md
    elif name in ("V15", "V15b", "V20", "V21"):
        reg["own_accounts"].append({"number": "SYNTH-MP-0004", "name_fragment": "HERON SPARE", "code": "BK4"})
        prof["accounts"].append({"code": "BK4", "ledger": "1040", "name": "Moniepoint spare (synthetic)",
                                 "opened": "2024-01-01", "opening_balance": 0, **SUPPLIED})
        bk4 = {"account": "SYNTH-MP-0004", "range": "01/01/2024 - 31/12/2024", "opening": 0,
               "closing": 100.00 if name == "V15b" else 0, "debit": "inf" if name == "V21" else 0, "credit": 0,
               "currency": "NGN", "rows": [], "status": {}}
        if name == "V20":                                    # bridge-expected-addendum-3.md W01
            mp["K91-BK4-2024-1.xlsx"] = dict(bk4, range="01/01/2024 - 30/06/2024")
            mp["K91-BK4-2024-2.xlsx"] = dict(bk4, range="01/07/2024 - 31/12/2024", credit=5.00)
        else:
            mp["K91-BK4-2024.xlsx"] = bk4
    elif name == "V22":                                      # bridge-expected-addendum-3.md W15
        mp["._K91.xlsx"] = {"text": "synthetic"}
    elif name == "V16":
        mp["K91-BK1-x-2024-01.xlsx"] = mp.pop("K91-BK1-2024-01.xlsx")
    elif name == "V17":
        f = mp["K91-BK1-2024-02.xlsx"]
        rows = []
        for r in f["rows"]:
            if r[0] == "r11":
                r = r[:6] + (88989.25, 88939.25) + r[8:]
            rows.append(r)
            if r[0] == "r10":
                rows.append(("r10b", "2024-02-25 10:00:00", "TRANSFER", "HW-0013", 1000.00, 0, 89989.25, 88989.25,
                             "SYNTH-ST-0003", "", "Own transfer to HERON STANBIC (synthetic)"))
        f["rows"] = rows
        f.update(debit=31050.00, closing=88939.25)
        s = st["K91-BK3-2024-02.xlsx"]
        s["rows"] = [("s1", "2024-02-12", "TRF FROM CUST ONE SYNTH", None, 7500.00, 7500.00),
                     ("s1b", "2024-02-25", "Own transfer from HERON MAIN (synthetic)", None, 1000.00, 8500.00),
                     ("s2", "2024-02-29", "SMS alert charge", 50.00, None, 8450.00)]
        s["cell"] = s["cell"].replace("7,450.00", "8,450.00")
    elif name == "V18":
        rows = mp["K91-BK2-2024-01.xlsx"]["rows"]
        rows[1] = rows[1][:4] + ("inf",) + rows[1][5:]
    elif name == "V19a":
        raw["."] = {"K91-BK1-2024-02.xlsx": mp.pop("K91-BK1-2024-02.xlsx")}
    elif name == "V19b":
        raw["moniepoint/old"] = {"K91-BK1-2024-02.xlsx": mp.pop("K91-BK1-2024-02.xlsx")}
    elif name == "V19c":
        mp["extra.csv"] = {"text": "synthetic"}
        mp["K91-old.xls"] = {"text": "synthetic"}
    elif name == "V19d":
        raw["."] = {"desktop.ini": {"text": "synthetic"}, ".DS_Store": {"text": "synthetic"}}
        raw[".cache"] = {}
        mp["Thumbs.db"] = {"text": "synthetic"}
        mp[".~lock.K91.xlsx#"] = {"text": "synthetic"}
    else:
        raise ValueError(f"unknown variant {name}")
    return raw, reg, prof, extra


VARIANTS = ("base", "V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V11", "V12", "V13", "V14a", "V14b",
            "V15", "V15b", "V16", "V17", "V18", "V19a", "V19b", "V19c", "V19d", "V20", "V21", "V22")

MONIEPOINT_HEADER = ["Date", "Account Name", "Transaction Type", "Transaction Status", "Terminal ID", "RRN",
                     "Transaction Ref", "Reversal Status", "Transaction Amount (NGN)", "Settlement Debit (NGN)",
                     "Settlement Credit (NGN)", "Balance Before (NGN)", "Balance After (NGN)", "Charge (NGN)",
                     "Beneficiary", "Beneficiary Institution", "Source", "Source Institution", "Narration"]


def write_moniepoint(path, f):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Account Statement (synthetic)"])
    ws.append(["Account Name:", ACCOUNT_NAME])
    ws.append(["Account Number:", f["account"]])
    ws.append(["Currency:", f["currency"]])
    ws.append(["Date:", f["range"]])
    ws.append(["Opening Balance:", f["opening"], "Closing Balance:", f["closing"]])
    ws.append(["Total Debit:", f["debit"], "Total Credit:", f["credit"]])
    ws.append(MONIEPOINT_HEADER)
    for key, when, typ, ref, debit, credit, before, after, ben, src, narr in f["rows"]:
        status = f["status"].get(key, "COMPLETED")
        ws.append([dt.datetime.fromisoformat(when), ACCOUNT_NAME, typ, status, "", "", ref, "", debit or credit,
                   debit, credit, before, after, 0, ben, "", src, "", narr])
    wb.save(path)


def write_stanbic(path, f):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append([f["cell"]])
    ws.append(["S/N", "POSTING DATE", "VALUE DATE", "DESCRIPTION", "DEBIT", "CREDIT", "BALANCE"])
    for n, (_, day, desc, debit, credit, balance) in enumerate(f["rows"], 1):
        d = dt.datetime.fromisoformat(day)
        ws.append([n, d, d, desc, debit, credit, balance])
    wb.save(path)


def client_text(reg, prof):
    return ("# K91 Heron Weaves (synthetic): client file for the books input bridge\n\n"
            "Invented data only (Step 5.5, job B9 fixture).\n\n"
            "## Categorise register\n\n```json\n" + json.dumps(reg, indent=2) + "\n```\n\n"
            "## Books profile\n\n```json\n" + json.dumps(prof, indent=2) + "\n```\n")


def write(out, name="base"):
    out = Path(out)
    raw, reg, prof, extra = variant_data(name)
    (out / "raw").mkdir(parents=True, exist_ok=True)
    for key, files in raw.items():                     # a folder under raw ("." is raw itself)
        folder = out / "raw" / key
        folder.mkdir(parents=True, exist_ok=True)
        for fname, f in files.items():
            if "text" in f:
                (folder / fname).write_text(f["text"], encoding="utf-8")
            else:
                (write_stanbic if "cell" in f else write_moniepoint)(folder / fname, f)
    for bank, names in extra.items():
        folder = out / "raw" / bank
        folder.mkdir(parents=True, exist_ok=True)
        for fname in names:
            openpyxl.Workbook().save(folder / fname)
    client = out / "K91-client.local.md"
    client.write_text(client_text(reg, prof), encoding="utf-8", newline="\n")
    return out / "raw", client


if __name__ == "__main__":
    write(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "base")
