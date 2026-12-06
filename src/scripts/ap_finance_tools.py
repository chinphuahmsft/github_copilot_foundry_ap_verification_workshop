"""Deterministic, read-only finance tools for the Lab 5 AP Controller harness (13_harness_agent.py).

Code computes every number; the agents only choose which tool to call and explain the result.
Outcomes still come only from verify_invoice (through run_three_way_match).

    python src/scripts/ap_finance_tools.py   # print each tool's output offline
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated

from pydantic import Field

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from src.scripts.ap_tools import _db, _ground_truth, run_three_way_match

AS_OF_DATE = os.getenv("AP_AS_OF_DATE", "2026-11-24")

RECON_SQL = """
SELECT i.invoice_number, p.payment_date, p.net_paid,
       b.statement_entry_id, b.transaction_date, b.debit_amount
FROM payments p
JOIN invoices i ON i.invoice_id = p.invoice_id
LEFT JOIN bank_statement_entries b ON b.payment_reference = i.invoice_number
ORDER BY p.payment_date, i.invoice_number
"""
UNMATCHED_BANK_SQL = """
SELECT b.statement_entry_id, b.transaction_date, b.payment_reference, b.debit_amount, b.description
FROM bank_statement_entries b
LEFT JOIN invoices i ON i.invoice_number = b.payment_reference
WHERE i.invoice_id IS NULL
ORDER BY b.transaction_date
"""
OPEN_SQL = """
SELECT invoice_number, vendor_id, status, invoice_date, due_date, total_amount
FROM invoices WHERE status <> 'PAID' ORDER BY due_date, total_amount DESC
"""


def _rows(sql: str) -> list[dict]:
    return [dict(row) for row in _db().execute(sql).fetchall()]


def verify_all_sample_invoices() -> str:
    """Run Contoso's deterministic AP rules on every sample invoice file; return outcome counts and one line per file.

    Each line has the file, invoice number, outcome (APPROVED / ON HOLD / REJECTED), approver, withholding
    tax and the checks that did not pass (id, policy section, detail). Use this for a pre-payment review of the whole batch.
    """
    results = []
    for name in _ground_truth():
        result = json.loads(run_three_way_match(name))
        if "error" in result:
            results.append({"file": name, "error": result["error"]})
            continue
        exceptions = [
            {k: check.get(k) for k in ("id", "section", "status", "detail")}
            for check in result.get("checks", [])
            if check.get("status") not in (None, "PASS")
        ]
        results.append({
            "file": name,
            "invoice_number": result.get("invoice_number"),
            "outcome": result.get("outcome"),
            "approver": result.get("approver"),
            "withholding_tax": result.get("withholding_tax"),
            "exceptions": exceptions,
        })
    summary = dict(Counter(r.get("outcome", "ERROR") for r in results))
    return json.dumps({"summary": summary, "invoices": results}, ensure_ascii=False, default=str)


def reconcile_payments_to_bank() -> str:
    """Compare recorded AP payments (payments.net_paid) with bank statement debits after payment.

    Matches bank_statement_entries.payment_reference to invoices.invoice_number, then compares amounts.
    Returns four groups: matched, amount_differences, missing_bank_debit and unmatched_bank_entries.
    A reconciliation finding is for a person to investigate; it never changes AP data.
    """
    groups: dict[str, list] = {"matched": [], "amount_differences": [], "missing_bank_debit": []}
    for row in _rows(RECON_SQL):
        if row["statement_entry_id"] is None:
            groups["missing_bank_debit"].append(row)
            continue
        row["difference"] = round(row["net_paid"] - row["debit_amount"], 2)
        groups["matched" if row["difference"] == 0 else "amount_differences"].append(row)
    groups["unmatched_bank_entries"] = _rows(UNMATCHED_BANK_SQL)
    groups["summary"] = {key: len(value) for key, value in groups.items()}
    groups["currency"] = "THB"
    return json.dumps(groups, ensure_ascii=False, default=str)


def open_invoice_aging(
    as_of_date: Annotated[str, Field(description="ISO as-of date, e.g. 2026-11-24. Empty uses AP_AS_OF_DATE.")] = "",
) -> str:
    """List unpaid invoices with days to due and a priority bucket (overdue, due_7_days, later) as of a date.

    Database status is a recorded state (PENDING, APPROVED, ON_HOLD, REJECTED), not a new decision.
    """
    as_of = date.fromisoformat(as_of_date or AS_OF_DATE)
    rows = _rows(OPEN_SQL)
    for row in rows:
        days = (date.fromisoformat(row["due_date"]) - as_of).days
        row["days_to_due"] = days
        row["bucket"] = "overdue" if days < 0 else "due_7_days" if days <= 7 else "later"
    order = {"overdue": 0, "due_7_days": 1, "later": 2}
    rows.sort(key=lambda r: (order[r["bucket"]], -r["total_amount"]))
    return json.dumps({"as_of_date": as_of.isoformat(), "items": rows}, ensure_ascii=False, default=str)


def payment_run_triage() -> str:
    """Sort this week's invoices and last month's bank items into payment-run lanes, in code.

    Lanes use the system outcome as-is: APPROVED -> pay, a vendor bank-account mismatch -> possible fraud,
    any other ON HOLD / REJECTED -> hold. Payments that disagree with the bank go to the bank lane."""
    checked = json.loads(verify_all_sample_invoices())["invoices"]
    bank = json.loads(reconcile_payments_to_bank())
    lanes: dict[str, list[dict]] = {"pay": [], "fraud": [], "hold": [], "bank": []}
    seen: set[str] = set()
    for inv in checked:
        number = inv.get("invoice_number") or inv["file"]
        if number in seen or "error" in inv:
            continue
        seen.add(number)
        exceptions = inv.get("exceptions", [])
        if inv["outcome"] == "APPROVED":
            lane = "pay"
        elif any(e["id"] == "bank_account" for e in exceptions):
            lane = "fraud"
        else:
            lane = "hold"
        lanes[lane].append({
            "ref": number,
            "outcome": inv["outcome"],
            "amount": inv["withholding_tax"]["net_payable"],
            "approver": inv["approver"],
            "detail": "; ".join(f"[{e['section']}] {e['detail']}" for e in exceptions) or "ผ่านทุกกฎ",
            "source": "verify_invoice",
        })
    for kind, items in (("amount_differences", "ยอดหักบัญชีไม่เท่ากับที่บันทึกจ่าย"),
                        ("missing_bank_debit", "บันทึกว่าจ่ายแล้ว แต่ไม่พบเงินออกจากธนาคาร"),
                        ("unmatched_bank_entries", "เงินออกจากธนาคาร แต่ไม่มีรายการจ่ายในระบบ")):
        for row in bank[kind]:
            amount = row.get("difference") if kind == "amount_differences" else row.get("net_paid") or row.get("debit_amount")
            lanes["bank"].append({
                "ref": row.get("invoice_number") or row.get("statement_entry_id"),
                "outcome": kind,
                "amount": amount,
                "approver": "-",
                "detail": items + (f" ({row.get('statement_entry_id')}, {row.get('transaction_date') or row.get('payment_date')})"),
                "source": "reconcile_payments_to_bank",
            })
    totals = {lane: round(sum(i["amount"] or 0 for i in items), 2) for lane, items in lanes.items()}
    return json.dumps({"lanes": lanes, "totals_thb": totals}, ensure_ascii=False, default=str)


if __name__ == "__main__":
    for tool in (verify_all_sample_invoices, reconcile_payments_to_bank, open_invoice_aging, payment_run_triage):
        print(f"--- {tool.__name__}\n{tool()}\n")
