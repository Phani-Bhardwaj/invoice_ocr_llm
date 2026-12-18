from invoice_intelligence_agent.validation import validate_record


def test_total_reconciles():
    record = {
        "extracted": {
            "subtotal": "100.00",
            "discount": "0",
            "tax_total": "18",
            "shipping_and_fees": "0",
            "invoice_total": "118.00",
            "amount_paid": None,
            "balance_due": None,
        }
    }
    assert validate_record(record)[0]["status"] == "pass"


def test_total_mismatch_warns():
    record = {
        "extracted": {
            "subtotal": "100",
            "discount": "0",
            "tax_total": "18",
            "shipping_and_fees": "0",
            "invoice_total": "120",
            "amount_paid": None,
            "balance_due": None,
        }
    }
    assert validate_record(record)[0]["status"] == "warning"


def test_missing_values_not_checked():
    record = {"extracted": {}}
    assert validate_record(record)[0]["status"] == "not_checked"