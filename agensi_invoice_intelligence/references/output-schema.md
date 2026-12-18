# Output schema

A batch is an array of invoice records. Each record follows this structure:

```json
{
  "source_file": "invoice-001.pdf",
  "page_references": [1],
  "extracted": {
    "supplier_name": null,
    "supplier_tax_id": null,
    "customer_name": null,
    "customer_tax_id": null,
    "invoice_number": null,
    "invoice_date_raw": null,
    "invoice_date_iso": null,
    "due_date_raw": null,
    "currency": null,
    "line_items": [],
    "subtotal": null,
    "discount": null,
    "tax_total": null,
    "shipping_and_fees": null,
    "invoice_total": null,
    "amount_paid": null,
    "balance_due": null,
    "payment_terms": null,
    "purchase_order_number": null
  },
  "field_confidence": {},
  "validation": [],
  "review_status": "needs_review",
  "review_notes": []
}
```

Allowed confidence values: high, medium, low, missing.
Allowed validation statuses: pass, warning, not_checked.
Allowed review statuses: ready_for_review, needs_review, incomplete.
Missing scalar values are null. Amounts are decimal strings to avoid floating-point precision loss.
