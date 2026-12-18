# Invoice Intelligence Agent — Multi-LLM Edition

A Python invoice extraction application with provider selection for Groq Vision, OpenAI vision-capable models and Google Gemini. Includes a separate Agensi-compatible agent skill.

## Features
- Provider selection through environment variables or CLI.
- JPEG, PNG, WEBP and GIF image input.
- Structured JSON and CSV output; Excel when pandas/openpyxl are installed.
- Decimal arithmetic checks and review flags.
- Per-file failure isolation and bounded retries.
- No API key required for dry-run file discovery.
- Agensi skill with document-safety, uncertainty and validation instructions.

## Setup
Python 3.10+ recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-multillm.txt
cp .env.example .env
```

Set exactly one provider key in `.env`:
- Groq: `GROQ_API_KEY`
- OpenAI: `OPENAI_API_KEY`
- Gemini: `GEMINI_API_KEY`

Select the provider with `INVOICE_LLM_PROVIDER=groq|openai|gemini`. Defaults are Groq `meta-llama/llama-4-scout-17b-16e-instruct`, OpenAI `gpt-4.1-mini`, Gemini `gemini-2.5-flash`. Override with `INVOICE_LLM_MODEL` if your account supports another vision model.

## Run
```bash
python -m invoice_intelligence_agent.cli ./invoices --dry-run
python -m invoice_intelligence_agent.cli ./invoices --provider groq --output output/groq
python -m invoice_intelligence_agent.cli ./invoices --provider openai --output output/openai
python -m invoice_intelligence_agent.cli ./invoices --provider gemini --output output/gemini
```

Outputs: JSON, CSV and (when optional spreadsheet dependencies are installed) XLSX.

## Agensi skill
Upload the contents of `agensi_invoice_intelligence/` as the skill package. The folder contains `SKILL.md`, a schema reference and a listing draft should be added before marketplace publication. Confirm Agensi's current upload format and requirements before publishing.

## Security
Keep `.env`, API keys and invoice data out of Git. Never commit customer invoices. Treat extraction output as unverified until a person reviews it. The application does not validate tax registrations against official databases and does not authenticate invoices.

## Known scope
The Python CLI currently accepts image files (JPG/JPEG/PNG/WEBP/GIF). PDF handling is covered by the agent skill when the host agent supports PDF reading; PDF-to-image conversion is not yet implemented in the CLI. No automated accuracy claim is made.
