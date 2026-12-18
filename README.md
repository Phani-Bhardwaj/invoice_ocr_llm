# Invoice Intelligence Agent

A Python-based, multi-provider invoice extraction application that uses vision-capable large language models (LLMs) to turn invoice images into structured data. The project also includes an Agensi-compatible Invoice Intelligence Agent skill.

> **Current validation:** Groq extraction has been tested locally with two sample invoice images. The local unit test suite passed (5 tests). OpenAI execution was not completed because the API account had no remaining credits; Gemini has not yet been end-to-end tested.

## What it does

- Reads invoice images in **JPG, JPEG, PNG, WEBP and GIF** formats.
- Supports provider selection for **Groq, OpenAI and Google Gemini**.
- Extracts common invoice fields and line items into a normalized structure.
- Runs validation checks, including basic financial arithmetic/reconciliation checks.
- Flags records for human review rather than treating model output as authoritative.
- Writes structured **JSON** and **CSV** results.
- Writes **Excel (XLSX)** when the optional spreadsheet dependencies are installed.
- Provides a dry-run mode to discover supported files without making API calls.
- Includes an Agensi skill package under `agensi_invoice_intelligence/`.

## Project layout

```text
invoice_ocr_llm/
├── invoice_intelligence_agent/
│   ├── config.py
│   ├── providers.py
│   ├── schema.py
│   ├── validation.py
│   └── cli.py
├── agensi_invoice_intelligence/
│   ├── SKILL.md
│   ├── LISTING.md
│   └── references/
│       └── output-schema.md
├── tests/
├── .env.example
├── pyproject.toml
└── requirements-multillm.txt
```

## Requirements

- Python **3.10 or later**
- An API key for the provider you want to use
- Internet access for live model inference

## Installation (Windows PowerShell)

Clone the repository and move into the project directory:

```powershell
git clone https://github.com/Phani-Bhardwaj/invoice_ocr_llm.git
cd invoice_ocr_llm
```

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install the application with development and Excel dependencies:

```powershell
python -m pip install --upgrade pip
pip install -e ".[dev,excel]"
```

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Open `.env` and add the API key for the provider you plan to use. **Never commit this file or share API keys.**

## Configure a provider

Set the provider and corresponding key in `.env`:

```dotenv
INVOICE_LLM_PROVIDER=groq

GROQ_API_KEY=your_groq_api_key
OPENAI_API_KEY=
GEMINI_API_KEY=

# Optional: override the provider's default vision model
INVOICE_LLM_MODEL=your_provider_vision_model

INVOICE_CONFIDENCE_THRESHOLD=0.70
INVOICE_MAX_RETRIES=3
```

Choose one provider:

| Provider | Setting | API key variable |
|---|---|---|
| Groq | `INVOICE_LLM_PROVIDER=groq` | `GROQ_API_KEY` |
| OpenAI | `INVOICE_LLM_PROVIDER=openai` | `OPENAI_API_KEY` |
| Google Gemini | `INVOICE_LLM_PROVIDER=gemini` | `GEMINI_API_KEY` |

The application has provider defaults in `config.py`. You can override the model with `INVOICE_LLM_MODEL`; use a model available to your API account that supports image input. The model setting is shared across providers, so update it when switching providers.

**Billing note:** ChatGPT subscriptions and OpenAI API billing are separate. Live OpenAI extraction requires available API credits. API availability and pricing depend on the provider and account.

## Run the application

Dry-run: list supported invoice images without calling an LLM:

```powershell
invoice-intelligence .\invoices --dry-run
```

Process a folder with Groq:

```powershell
invoice-intelligence .\invoices --provider groq --output .\output\groq-results
```

Process with OpenAI or Gemini (with a valid key, supported model and available API quota):

```powershell
invoice-intelligence .\invoices --provider openai --output .\output\openai-results
invoice-intelligence .\invoices --provider gemini --output .\output\gemini-results
```

You can also run the CLI as a Python module:

```powershell
python -m invoice_intelligence_agent.cli .\invoices --dry-run
python -m invoice_intelligence_agent.cli .\invoices --provider groq --output .\output\groq-results
```

The `--provider` option overrides `INVOICE_LLM_PROVIDER` for that run. The model override remains `INVOICE_LLM_MODEL`.

## Output files

For an output basename such as `output/groq-results`, the application creates:

- `groq-results.json` — complete structured extraction, line items, validation results and review status.
- `groq-results.csv` — tabular invoice-level fields.
- `groq-results.xlsx` — spreadsheet output when pandas and openpyxl are installed.

## Validation and human review

The application performs deterministic checks on extracted values and assigns a review status. These checks help identify missing fields, placeholders and arithmetic inconsistencies; they do not prove that an invoice is genuine or that its tax details are legally valid.

Treat all model-extracted values as **unverified until reviewed by a person**. In particular, verify supplier/customer details, invoice identifiers, dates, currency, totals, tax and line items against the original document before using the data for payment, accounting or compliance decisions.

## Run tests

```powershell
pytest
```

The current unit tests cover schema normalization and validation logic. Provider-backed tests require valid provider credentials and may incur API charges; they are not part of the offline unit test suite.

## Agensi skill

The `agensi_invoice_intelligence/` directory contains the agent skill instructions, listing draft and output schema reference. Review the skill files and the target platform's current publishing requirements before distributing it.

## Current limitations

- The CLI currently processes image files only. **PDF input and PDF-to-image conversion are not implemented** in this CLI.
- Extraction quality depends on image clarity, layout, model capability and provider availability.
- OpenAI and Gemini integrations are included in the code, but their live end-to-end behavior should be tested separately with valid API credentials and quota.
- Validation is rule-based and is not a substitute for accounting review, fraud detection, tax verification or invoice authentication.

## Security and privacy

- Keep `.env`, API keys, generated outputs and customer invoice images out of Git.
- Do not commit real invoices or personally identifiable / financial customer data.
- Use synthetic or appropriately redacted documents for demos and tests.
- Rotate any API key that has been accidentally exposed.
- Apply your organization's data-handling and provider-retention requirements before processing confidential invoices.

## Copyright and licensing

Copyright © 2026 Phani Bhardwaj. All rights reserved.

Unless a separate written agreement says otherwise, this repository's original source code and documentation are proprietary. No licence or permission is granted to copy, modify, publish, distribute, sublicense, or commercially exploit the project.

For permission to use the software, commercial licensing, enterprise deployment, source-code access, or partnership enquiries, contact the repository owner through GitHub.

Third-party dependencies, model providers, trademarks, and other externally owned materials remain subject to their respective owners' terms and licences. This notice does not change those third-party rights.

**Important:** This notice describes the owner's intended terms for future use. Because this repository was previously public, it does not automatically revoke permissions or rights that may already have arisen from earlier access, copies, or agreements. Obtain legal advice before relying on it for an exclusive sale or enforcement.
