import base64
import mimetypes
import time
from pathlib import Path
from typing import Any

from .schema import EXTRACTION_PROMPT, parse_json_response

class ProviderError(RuntimeError):
    pass

def _data_url(path: Path) -> str:
    mime, _ = mimetypes.guess_type(path.name)
    if mime not in {"image/jpeg", "image/png", "image/webp", "image/gif"}:
        raise ValueError(f"Unsupported image type for {path.name}; use JPEG, PNG, WEBP or GIF")
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"

def extract_with_provider(path: Path, settings: Any) -> dict:
    if not settings.api_key:
        env_name = {"groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}[settings.provider]
        raise ProviderError(f"Missing {env_name}. Add it to your environment or .env file.")
    last_error = None
    for attempt in range(1, settings.max_retries + 1):
        try:
            if settings.provider in {"groq", "openai"}:
                if settings.provider == "groq":
                    from groq import Groq
                    client = Groq(api_key=settings.api_key, timeout=settings.request_timeout)
                else:
                    from openai import OpenAI
                    client = OpenAI(api_key=settings.api_key, timeout=settings.request_timeout)
                response = client.chat.completions.create(
                    model=settings.model,
                    messages=[{"role": "user", "content": [
                        {"type": "text", "text": EXTRACTION_PROMPT},
                        {"type": "image_url", "image_url": {"url": _data_url(path)}},
                    ]}],
                    temperature=0,
                    response_format={"type": "json_object"},
                )
                raw = response.choices[0].message.content or ""
            else:
                from google import genai
                from google.genai import types
                client = genai.Client(api_key=settings.api_key)
                response = client.models.generate_content(
                    model=settings.model,
                    contents=[EXTRACTION_PROMPT, types.Part.from_bytes(
                        data=path.read_bytes(),
                        mime_type=mimetypes.guess_type(path.name)[0] or "image/jpeg"
                    )],
                    config=types.GenerateContentConfig(
                        temperature=0,
                        response_mime_type="application/json",
                    ),
                )
                raw = response.text or ""
            return parse_json_response(raw)
        except (ImportError, ValueError):
            raise
        except Exception as exc:
            last_error = exc
            if attempt < settings.max_retries:
                time.sleep(min(2 ** attempt, 15))
    raise ProviderError(f"{settings.provider} extraction failed after {settings.max_retries} attempts: {last_error}") from last_error
