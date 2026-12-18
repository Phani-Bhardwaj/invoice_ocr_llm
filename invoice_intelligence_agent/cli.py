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

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}

def process_file(path: Path, settings) -> dict:
    try:
        record = normalize_record(extract_with_provider(path, settings), path.name)
        record["validation"] = validate_record(record)
        warning = any(item["status"] == "warning" for item in record["validation"])
        missing_core = any(not record["extracted"].get(key) for key in ("supplier_name", "invoice_number", "invoice_total"))
        record["review_status"] = "needs_review" if warning or missing_core or record["notes"] else "ready_for_review"
        record["provider"] = settings.provider
        record["model"] = settings.model
        return record
    except Exception as exc:
        logging.exception("Failed to process %s", path.name)
        return {"source_file": path.name, "extracted": {}, "line_items": [], "notes": [str(exc)], "validation": [], "review_status": "incomplete", "provider": settings.provider, "model": settings.model}

def write_outputs(records: list[dict], output: Path):
    output.parent.mkdir(parents=True, exist_ok=True)
    json_path = output.with_suffix(".json")
    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    columns = ["source_file", "supplier_name", "invoice_number", "invoice_date", "currency", "invoice_total", "review_status", "provider", "model"]
    with output.with_suffix(".csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for item in records:
            row = {"source_file": item["source_file"], "review_status": item["review_status"], "provider": item.get("provider"), "model": item.get("model")}
            row.update(item.get("extracted", {}))
            writer.writerow({key: row.get(key) for key in columns})
    try:
        import pandas as pd
        pd.DataFrame([{**item.get("extracted", {}), "source_file": item["source_file"], "review_status": item["review_status"]} for item in records]).to_excel(output.with_suffix(".xlsx"), index=False)
    except ImportError:
        logging.info("pandas/openpyxl unavailable; skipped Excel output")
    return json_path, output.with_suffix(".csv")

def main():
    load_dotenv()
    parser = argparse.ArgumentParser(description="Multi-provider invoice extraction")
    parser.add_argument("input", help="Image file or directory containing invoice images")
    parser.add_argument("--output", default="output/invoices", help="Output basename (without extension)")
    parser.add_argument("--provider", choices=["groq", "openai", "gemini"], help="Override INVOICE_LLM_PROVIDER")
    parser.add_argument("--dry-run", action="store_true", help="List supported input files without API calls")
    args = parser.parse_args()
    settings = load_settings()
    if args.provider:
        os.environ["INVOICE_LLM_PROVIDER"] = args.provider
        settings = load_settings()
    source = Path(args.input)
    files = [source] if source.is_file() else sorted(p for p in source.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
    files = [p for p in files if p.suffix.lower() in IMAGE_EXTENSIONS]
    if not files:
        parser.error("No supported invoice images found (JPG, JPEG, PNG, WEBP, GIF)")
    if args.dry_run:
        print("\n".join(str(p) for p in files))
        print(f"\n{len(files)} file(s); no API calls made.")
        return
    records = []
    for index, path in enumerate(files, 1):
        logging.info("[%d/%d] Processing %s with %s", index, len(files), path.name, settings.provider)
        records.append(process_file(path, settings))
    json_path, csv_path = write_outputs(records, Path(args.output))
    print(f"Processed: {len(records)} | Needs review/incomplete: {sum(r['review_status'] != 'ready_for_review' for r in records)}")
    print(f"JSON: {json_path}\nCSV: {csv_path}\nExcel: {Path(args.output).with_suffix('.xlsx')}")

if __name__ == "__main__":
    main()
