from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()

@dataclass(frozen=True)
class Settings:
    provider: str
    model: str | None
    api_key: str | None
    confidence_threshold: float = 0.70
    max_retries: int = 3
    request_timeout: float = 90.0

def load_settings() -> Settings:
    provider = os.getenv("INVOICE_LLM_PROVIDER", "groq").strip().lower()
    if provider not in {"groq", "openai", "gemini"}:
        raise ValueError("INVOICE_LLM_PROVIDER must be groq, openai, or gemini")
    key_names = {"groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}
    defaults = {
        "groq": "meta-llama/llama-4-scout-17b-16e-instruct",
        "openai": "gpt-4.1-mini",
        "gemini": "gemini-2.5-flash",
    }
    return Settings(
        provider=provider,
        model=os.getenv("INVOICE_LLM_MODEL") or defaults[provider],
        api_key=os.getenv(key_names[provider]),
        confidence_threshold=float(os.getenv("INVOICE_CONFIDENCE_THRESHOLD", "0.70")),
        max_retries=int(os.getenv("INVOICE_MAX_RETRIES", "3")),
    )
