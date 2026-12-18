from decimal import Decimal, InvalidOperation
from typing import Any

def _decimal(value: Any):
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return None

def validate_record(record: dict) -> list[dict]:
    fields = record["extracted"]
    checks = []
    subtotal = _decimal(fields.get("subtotal"))
    tax = _decimal(fields.get("tax_total"))
    total = _decimal(fields.get("invoice_total"))
    discount = _decimal(fields.get("discount")) or Decimal("0")
    fees = _decimal(fields.get("shipping_and_fees")) or Decimal("0")
    if subtotal is not None and total is not None and tax is not None:
        expected = subtotal - discount + tax + fees
        delta = abs(expected - total)
        checks.append({
            "check": "subtotal_tax_fees_discount_reconcile",
            "status": "pass" if delta <= Decimal("0.01") else "warning",
            "details": f"Calculated {expected}; printed total {total}; difference {delta}",
        })
    else:
        checks.append({"check": "subtotal_tax_fees_discount_reconcile", "status": "not_checked", "details": "Required amounts are missing or unreadable"})
    paid = _decimal(fields.get("amount_paid"))
    balance = _decimal(fields.get("balance_due"))
    if total is not None and paid is not None and balance is not None:
        expected = paid + balance
        delta = abs(expected - total)
        checks.append({"check": "paid_plus_balance_matches_total", "status": "pass" if delta <= Decimal("0.01") else "warning", "details": f"Calculated {expected}; printed total {total}; difference {delta}"})
    return checks
