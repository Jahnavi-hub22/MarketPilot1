from __future__ import annotations

import json
from typing import Any, Optional
import httpx

from app.config import get_settings


def get_llm_status() -> dict[str, Any]:
    s = get_settings()
    if s.llm_provider == "gemini" and s.gemini_configured:
        return {
            "provider": "gemini",
            "model": s.gemini_model,
            "configured": True,
            "mode_label": f"gemini:{s.gemini_model}",
        }
    if s.llm_provider == "openai_compatible" and s.openai_compatible_configured:
        return {
            "provider": "openai_compatible",
            "model": s.openai_compatible_model or "default",
            "configured": True,
            "mode_label": f"openai_compatible:{s.openai_compatible_model}",
        }
    return {
        "provider": "deterministic_evidence_engine",
        "model": "structured_nlp_v1",
        "configured": False,
        "mode_label": "deterministic_fallback",
    }


def generate_text_with_llm(prompt: str, system_instruction: str = "") -> tuple[Optional[str], str]:
    """
    Calls configured LLM (Gemini or OpenAI-compatible) if credentials exist.
    Returns (text_or_none, llm_mode_label). Never raises on missing key or network timeout.
    """
    s = get_settings()

    if s.llm_provider == "gemini" and s.gemini_configured:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=s.gemini_api_key)
            cfg = types.GenerateContentConfig(
                system_instruction=system_instruction or None,
                temperature=0.2,
                max_output_tokens=1600,
            )
            resp = client.models.generate_content(
                model=s.gemini_model,
                contents=prompt,
                config=cfg,
            )
            text = getattr(resp, "text", None)
            if text and text.strip():
                return text.strip(), f"gemini:{s.gemini_model}"
        except Exception:
            pass

    if s.llm_provider == "openai_compatible" and s.openai_compatible_configured:
        try:
            url = s.openai_compatible_base_url.rstrip("/") + "/chat/completions"
            headers = {"Authorization": f"Bearer {s.openai_compatible_api_key}"}
            messages = []
            if system_instruction:
                messages.append({"role": "system", "content": system_instruction})
            messages.append({"role": "user", "content": prompt})
            with httpx.Client(timeout=20.0) as client:
                r = client.post(
                    url,
                    headers=headers,
                    json={
                        "model": s.openai_compatible_model or "gpt-4o-mini",
                        "messages": messages,
                        "temperature": 0.2,
                    },
                )
                if r.status_code == 200:
                    data = r.json()
                    content = data["choices"][0]["message"]["content"]
                    if content:
                        return content.strip(), f"openai_compatible:{s.openai_compatible_model}"
        except Exception:
            pass

    return None, "deterministic_fallback"


def try_parse_json_block(raw: str) -> Optional[dict[str, Any]]:
    try:
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            cleaned = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
        return json.loads(cleaned)
    except Exception:
        return None
