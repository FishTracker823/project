"""Model calls for search narration, with a catalog fallback.

The filter decides which homes appear. This module only writes sentences.
A sentence that introduces numbers not present in the facts is dropped.
"""

import json
import os
import re
import time
from pathlib import Path

from app.filters import allowed_fact_text, fallback_note, fallback_overview
from app.prompts import PROMPT_VERSION, SYSTEM_NARRATE, narrate_user_message

LOG_PATH = Path(__file__).resolve().parents[1] / "logs" / "traces.jsonl"
_NUMBER = re.compile(r"\d+(?:\.\d+)?")


def llm_enabled():
    """True when a model call is allowed for this process."""
    if os.environ.get("PORCHLIGHT_DISABLE_LLM") == "1":
        return False
    return bool(os.environ.get("OPENAI_API_KEY"))


def numbers_in(text):
    """Numeric tokens, with thousands separators removed first."""
    cleaned = str(text).replace(",", "")
    return set(_NUMBER.findall(cleaned))


def text_is_grounded(text, allowed):
    """A note is grounded when every number in it also appears in the facts."""
    if not text or not str(text).strip():
        return False
    return numbers_in(text) <= numbers_in(allowed)


def narrate(location_label, priority, criterion, cards):
    """Attach an overview and a per-home note. Falls back to catalog sentences.

    Returns a dict with mode, overview, notes, latency_ms, purpose, and error.
    """
    purpose = f"narrate:{priority}"
    started = time.perf_counter()
    overview = fallback_overview(location_label, priority, criterion)
    notes = {card["id"]: fallback_note(card, priority) for card in cards}
    mode = "catalog"
    error = ""

    if cards and llm_enabled():
        try:
            raw = _complete(SYSTEM_NARRATE, narrate_user_message(
                location_label, priority, criterion, cards
            ))
            parsed = _parse_json(raw)
            allowed = allowed_fact_text(cards, criterion, location_label)
            model_overview = str(parsed.get("overview") or "").strip()
            if text_is_grounded(model_overview, allowed):
                overview = model_overview
                mode = "model"
            model_notes = parsed.get("notes") or {}
            if isinstance(model_notes, dict):
                for card in cards:
                    candidate = str(model_notes.get(card["id"]) or "").strip()
                    if text_is_grounded(candidate, allowed):
                        notes[card["id"]] = candidate
                        mode = "model"
            if mode == "catalog":
                error = "Model text was discarded because it added numbers that are not in the catalog facts."
        except Exception as exc:  # noqa: BLE001 — fallback is the product behavior
            error = str(exc)
            mode = "catalog"
    elif not llm_enabled():
        error = "No model call. Set OPENAI_API_KEY to add model notes."

    latency_ms = int((time.perf_counter() - started) * 1000)
    trace = {
        "prompt_version": PROMPT_VERSION,
        "purpose": purpose,
        "mode": mode,
        "latency_ms": latency_ms,
        "error": error,
        "overview": overview,
        "listing_ids": [card["id"] for card in cards],
    }
    _write_trace(trace)
    return {
        "mode": mode,
        "overview": overview,
        "notes": notes,
        "latency_ms": latency_ms,
        "purpose": purpose,
        "prompt_version": PROMPT_VERSION,
        "error": error,
    }


def _complete(system, user):
    from openai import OpenAI

    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    client = OpenAI(timeout=40)
    response = client.chat.completions.create(
        model=model,
        temperature=0.2,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content or ""


def _parse_json(raw):
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        start = raw.find("{")
        end = raw.rfind("}")
        if start >= 0 and end > start:
            return json.loads(raw[start : end + 1])
        raise


def _write_trace(trace):
    try:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(trace) + "\n")
    except OSError:
        return
