from invoice_intelligence_agent.schema import normalize_record, parse_json_response

def test_parse_json_fenced_response():
    assert parse_json_response('```json\n{"invoice_number":"A-1"}\n```')["invoice_number"] == "A-1"

def test_normalize_missing_fields():
    record = normalize_record({"invoice_number": "A-1"}, "scan.png")
    assert record["source_file"] == "scan.png"
    assert record["extracted"]["invoice_number"] == "A-1"
    assert record["extracted"]["supplier_name"] is None
    assert record["line_items"] == []
