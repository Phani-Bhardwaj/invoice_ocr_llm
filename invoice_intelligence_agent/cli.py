
import argparse
import csv
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

from .config import load_settings
from .providers import extract_with_provider
from .schema import normalize_record
from .validation import validate_record


IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
}


def process_file(path: Path, settings) -> dict:
    """Extract, validate and classify a single invoice."""

    try:
        # Extract invoice data
        raw_result = extract_with_provider(path, settings)

        record = normalize_record(raw_result, path.name)

        # Run validation
        record["validation"] = validate_record(record)

        fields = record.get("extracted", {})
        checks = record["validation"]

        # Required invoice fields
        required_fields = (
            "supplier_name",
            "invoice_number",
            "invoice_date",
            "invoice_total",
        )

        missing_core = any(
            fields.get(key) is None
            or not str(fields.get(key)).strip()
            for key in required_fields
        )

        # Check validation warnings
        has_warning = any(
            item.get("status") == "warning"
            for item in checks
        )

        # Detect template or placeholder values
        has_placeholder = any(
            item.get("check") == "placeholder_detection"
            and item.get("status") == "warning"
            for item in checks
        )

        # Financial reconciliation must be checked
        unchecked_financials = any(
            item.get("check")
            == "subtotal_tax_fees_discount_reconcile"
            and item.get("status") == "not_checked"
            for item in checks
        )

        # Final classification
        if has_placeholder:
            review_status = "invalid_or_template"

        elif (
            missing_core
            or has_warning
            or unchecked_financials
        ):
            review_status = "needs_review"

        else:
            review_status = "ready_for_review"

        record["review_status"] = review_status
        record["provider"] = settings.provider
        record["model"] = settings.model

        return record

    except Exception as exc:
        logging.exception(
            "Failed to process invoice %s",
            path.name,
        )

        return {
            "source_file": path.name,
            "extracted": {},
            "line_items": [],
            "notes": [str(exc)],
            "validation": [],
            "review_status": "incomplete",
            "provider": settings.provider,
            "model": settings.model,
        }


def write_outputs(records: list[dict], output: Path):
    """Write invoice results to JSON, CSV and Excel."""

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    json_path = output.with_suffix(".json")
    csv_path = output.with_suffix(".csv")
    excel_path = output.with_suffix(".xlsx")

    # JSON output
    json_path.write_text(
        json.dumps(
            records,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # CSV output
    columns = [
        "source_file",
        "supplier_name",
        "supplier_tax_id",
        "customer_name",
        "customer_tax_id",
        "invoice_number",
        "invoice_date",
        "due_date",
        "currency",
        "subtotal",
        "discount",
        "tax_total",
        "shipping_and_fees",
        "invoice_total",
        "amount_paid",
        "balance_due",
        "payment_terms",
        "purchase_order_number",
        "review_status",
        "provider",
        "model",
    ]

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as handle:

        writer = csv.DictWriter(
            handle,
            fieldnames=columns,
            extrasaction="ignore",
        )

        writer.writeheader()

        for item in records:
            row = {
                "source_file": item.get("source_file"),
                "review_status": item.get("review_status"),
                "provider": item.get("provider"),
                "model": item.get("model"),
            }

            row.update(item.get("extracted") or {})

            writer.writerow(row)

    # Excel output
    try:
        import pandas as pd

        excel_records = []

        for item in records:
            row = {
                **(item.get("extracted") or {}),
                "source_file": item.get("source_file"),
                "review_status": item.get("review_status"),
                "provider": item.get("provider"),
                "model": item.get("model"),
            }

            excel_records.append(row)

        pd.DataFrame(excel_records).to_excel(
            excel_path,
            index=False,
        )

    except ImportError:
        logging.warning(
            "pandas/openpyxl unavailable; Excel output skipped"
        )

    return json_path, csv_path, excel_path


def main():
    """CLI entry point."""

    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Multi-provider Invoice Intelligence Agent"
    )

    parser.add_argument(
        "input",
        help="Invoice image file or directory",
    )

    parser.add_argument(
        "--output",
        default="output/invoices",
        help="Output basename without extension",
    )

    parser.add_argument(
        "--provider",
        choices=["groq", "openai", "gemini"],
        help="Override configured LLM provider",
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="List supported images without API calls",
    )

    args = parser.parse_args()

    # Load provider settings
    if args.provider:
        os.environ["INVOICE_LLM_PROVIDER"] = args.provider

    settings = load_settings()

    # Validate input path
    source = Path(args.input)

    if not source.exists():
        parser.error(
            f"Input path does not exist: {source}"
        )

    if source.is_file():
        files = [source]

    elif source.is_dir():
        files = sorted(
            path
            for path in source.rglob("*")
            if path.is_file()
            and path.suffix.lower() in IMAGE_EXTENSIONS
        )

    else:
        parser.error("Input must be a file or directory")

    files = [
        path
        for path in files
        if path.suffix.lower() in IMAGE_EXTENSIONS
    ]

    if not files:
        parser.error(
            "No supported invoice images found. "
            "Supported: JPG, JPEG, PNG, WEBP, GIF"
        )

    # Dry-run mode
    if args.dry_run:
        print("\n".join(str(path) for path in files))

        print(
            f"\n{len(files)} file(s); "
            "no API calls made."
        )

        return

    # Process invoices
    records = []

    for index, path in enumerate(files, start=1):

        logging.info(
            "[%d/%d] Processing %s using %s",
            index,
            len(files),
            path.name,
            settings.provider,
        )

        record = process_file(path, settings)

        records.append(record)

        logging.info(
            "Result: %s",
            record["review_status"],
        )

    # Write outputs
    json_path, csv_path, excel_path = write_outputs(
        records,
        Path(args.output),
    )

    # Summary
    ready = sum(
        item["review_status"] == "ready_for_review"
        for item in records
    )

    needs_review = sum(
        item["review_status"] == "needs_review"
        for item in records
    )

    invalid = sum(
        item["review_status"] == "invalid_or_template"
        for item in records
    )

    incomplete = sum(
        item["review_status"] == "incomplete"
        for item in records
    )

    print("\n========== INVOICE PROCESSING SUMMARY ==========")

    print(f"Total processed : {len(records)}")
    print(f"Ready for review: {ready}")
    print(f"Needs review    : {needs_review}")
    print(f"Invalid/template: {invalid}")
    print(f"Incomplete      : {incomplete}")

    print("\nOutput files:")
    print(f"JSON : {json_path}")
    print(f"CSV  : {csv_path}")

    if excel_path.exists():
        print(f"Excel: {excel_path}")

    print("================================================")


if __name__ == "__main__":
    main()
