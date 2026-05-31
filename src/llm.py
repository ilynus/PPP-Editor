"""Claude API Wrapper."""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

import anthropic
import streamlit as st

from src.config import MAX_TOKENS_OUT, MAX_TOKENS_OUT_LONG, MODEL_DEFAULT, MODEL_FAST, get_secret

MAX_MATERIAL_CONTEXT = 80_000


@st.cache_resource(show_spinner=False)
def _client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=get_secret("ANTHROPIC_API_KEY"))


def _truncate_materials(materials: list[dict]) -> list[dict]:
    if not materials:
        return []
    total = sum(len(m.get("text", "")) for m in materials)
    if total <= MAX_MATERIAL_CONTEXT:
        return materials
    ratio  = MAX_MATERIAL_CONTEXT / total
    result = []
    for m in materials:
        entry = dict(m)
        text  = m.get("text", "")
        limit = int(len(text) * ratio)
        if len(text) > limit:
            entry["text"] = text[:limit] + f"\n\n[... {len(text)-limit:,} Zeichen gekürzt]"
        result.append(entry)
    return result


def _build_material_block(materials: list[dict]) -> str:
    if not materials:
        return ""
    truncated = _truncate_materials(materials)
    parts = []
    for m in truncated:
        parts.append(
            f"=== QUELLE: {m.get('name', '?')} ===\n"
            f"Typ: {m.get('file_type', '?')} | Seiten: {m.get('pages', 1)}\n\n"
            f"{m.get('text', '')}"
        )
    return "\n\n" + "\n\n".join(parts)


def chat_stream(
    system_prompt: str,
    messages: list[dict],
    materials: list[dict] | None = None,
    model: str = MODEL_DEFAULT,
    max_tokens: int = MAX_TOKENS_OUT,
) -> Iterator[str]:
    mat_block = _build_material_block(materials or [])
    system = system_prompt
    if mat_block:
        system += f"\n\n## Verfügbare Quellen\n{mat_block}"

    with _client().messages.stream(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
    ) as stream:
        for text in stream.text_stream:
            yield text


def chat_complete(
    system_prompt: str,
    messages: list[dict],
    materials: list[dict] | None = None,
    model: str = MODEL_DEFAULT,
    max_tokens: int = MAX_TOKENS_OUT,
) -> str:
    return "".join(chat_stream(system_prompt, messages, materials, model, max_tokens))


def _try_parse_json(text: str) -> Any:
    """Versucht JSON aus einem Text zu extrahieren – tolerant gegenüber Markdown-Wrapping."""
    # 1. Direkt parsen
    try:
        return json.loads(text.strip())
    except Exception:
        pass

    # 2. ```json ... ``` Block extrahieren
    m = re.search(r"```(?:json)?\s*([\s\S]+?)\s*```", text)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass

    # 3. Erstes [ ... ] oder { ... } suchen
    m = re.search(r"(\[[\s\S]+\]|\{[\s\S]+\})", text)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass

    return None


def json_complete(
    prompt: str,
    materials: list[dict] | None = None,
    model: str = MODEL_DEFAULT,   # Sonnet statt Haiku für bessere JSON-Qualität
    max_tokens: int = MAX_TOKENS_OUT,
) -> Any:
    """Gibt geparsten JSON zurück oder None bei Fehler."""
    system = (
        "Du antwortest NUR mit validem JSON. "
        "Kein erklärender Text, keine Markdown-Backticks, kein Kommentar vor oder nach dem JSON. "
        "Beginne deine Antwort direkt mit [ oder { und beende sie mit ] oder }."
    )
    result = chat_complete(
        system_prompt=system,
        messages=[{"role": "user", "content": prompt}],
        materials=materials,
        model=model,
        max_tokens=max_tokens,
    )
    return _try_parse_json(result)

# Public alias for use in other modules
try_parse_json = _try_parse_json
