
from decimal import Decimal, InvalidOperation
from typing import Any

CENT = Decimal("0.01")


def _decimal(value: Any):
    """Convert a value to Decimal safely."""
    if value is None or value == "":
        return None

    try:
        return Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError):
        return None


def _check(name: str, status: str, details: str) -> dict:
    """Create a consistent validation result."""
    return {
        "check": name,
        "status": status,
        "details": details,
    }


def validate_record(record: dict) -> list[dict]:
    """Validate extracted invoice data."""

    fields = record.get("extracted") or {}
    line_items = record.get("line_items") or []

    checks = []

    # 1. Financial reconciliation - MUST BE FIRST
    subtotal = _decimal(fields.get("subtotal"))
    tax = _decimal(fields.get("tax_total"))
    total = _decimal(fields.get("invoice_total"))

    discount = _decimal(fields.get("discount"))
    fees = _decimal(fields.get("shipping_and_fees"))

    discount = discount if discount is not None else Decimal("0")
    fees = fees if fees is not None else Decimal("0")

    if subtotal is not None and total is not None and tax is not None:
        expected = subtotal - discount + tax + fees
        delta = abs(expected - total)

        checks.append(
            _check(
                "subtotal_tax_fees_discount_reconcile",
                "pass" if delta <= CENT else "warning",
                f"Calculated {expected}; printed total {total}; difference {delta}",
            )
        )
    else:
        checks.append(
            _check(
                "subtotal_tax_fees_discount_reconcile",
                "not_checked",
                "Required amounts are missing or unreadable",
            )
        )

    # 2. Required invoice fields
    required_fields = {
        "supplier_name": "Supplier name",
        "invoice_number": "Invoice number",
        "invoice_date": "Invoice date",
        "invoice_total": "Invoice total",
    }

    missing = [
        label
        for key, label in required_fields.items()
        if fields.get(key) is None or not str(fields.get(key)).strip()
    ]

    checks.append(
        _check(
            "required_fields",
            "warning" if missing else "pass",
            "Missing: " + ", ".join(missing)
            if missing
            else "All required fields are present",
        )
    )

    # 3. Placeholder detection
    # Do not flag generic descriptions that can be legitimate invoice text.
    placeholders = {
        "00.00",
        "00.00%",
        "0.00%",
        "treatment name or service",
        "enter invoice number",
        "enter supplier name",
    }

    detected = []

    for key, value in fields.items():
        if isinstance(value, str) and value.strip().lower() in placeholders:
            detected.append(key)

    for item in line_items:
        description = str(
            item.get("description") or ""
        ).strip().lower()

        if description in placeholders:
            detected.append("line_item_description")

    checks.append(
        _check(
            "placeholder_detection",
            "warning" if detected else "pass",
            "Potential placeholders: " + ", ".join(sorted(set(detected)))
            if detected
            else "No known placeholder values detected",
        )
    )

    # 4. Line-item reconciliation
    line_amounts = [
        _decimal(item.get("line_total"))
        for item in line_items
    ]

    if (
        subtotal is not None
        and line_items
        and all(amount is not None for amount in line_amounts)
    ):
        line_sum = sum(line_amounts, Decimal("0"))
        delta = abs(line_sum - subtotal)

        checks.append(
            _check(
                "line_items_match_subtotal",
                "pass" if delta <= CENT else "warning",
                f"Line items total {line_sum}; subtotal {subtotal}; difference {delta}",
            )
        )
    else:
        checks.append(
            _check(
                "line_items_match_subtotal",
                "not_checked",
                "Line items or subtotal are missing or incomplete",
            )
        )

    # 5. Paid amount plus balance due
    paid = _decimal(fields.get("amount_paid"))
    balance = _decimal(fields.get("balance_due"))

    if total is not None and paid is not None and balance is not None:
        expected = paid + balance
        delta = abs(expected - total)

        checks.append(
            _check(
                "paid_plus_balance_matches_total",
                "pass" if delta <= CENT else "warning",
                f"Calculated {expected}; printed total {total}; difference {delta}",
            )
        )

    return checks
