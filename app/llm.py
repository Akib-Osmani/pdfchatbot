"""Gemini client (google-genai Interactions API): answers with a calculator tool, and describes images.

Every failure becomes LLMError with a message that is safe to show to users.
Retries are done here, not by the SDK: the SDK sleeps as long as the server's Retry-After header asks, with no
upper limit, and while gemini-4-hydrogen was overloaded that turned single requests into 10-minute hangs.
"""
import base64
import os
import re
import time

from google import genai
from google.genai import types

from app.calculator import calculate
from app.config import GEMINI_MODEL, THINKING_LEVEL

CALCULATOR_TOOL = {
    "type": "function",
    "name": "calculate",
    "description": ("Evaluate an arithmetic expression exactly in Python and return the result. "
                    "Use it for EVERY calculation. Supports + - * / ** ( ), comparisons such as 0.5 > 0.45, "
                    "exp(), log(), sqrt(), abs(), round(), min(), max() and the constants e and pi."),
    "parameters": {
        "type": "object",
        "properties": {"expression": {"type": "string", "description": "for example: 40 + 2.1*70 - 1.5*5"}},
        "required": ["expression"],
    },
}
MAX_TOOL_ROUNDS = 4
REQUEST_TIMEOUT = 60    # seconds allowed for one Gemini call
RETRY_WAITS = (2, 8)    # seconds to wait before the 2nd and 3rd attempt after an overload (5xx) or rate-limit (429)


class LLMError(Exception):
    """Gemini could not answer (no key, bad key, rate limit, outage, network)."""


def _client():
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise LLMError("GEMINI_API_KEY is not set: copy .env.example to .env and add your key")
    no_sdk_retries = types.HttpOptions(retry_options=types.HttpRetryOptions(attempts=1))
    return genai.Client(api_key=key, http_options=no_sdk_retries)


def _status(error):
    return getattr(error, "status_code", None) or getattr(error, "code", None)


def _is_transient(error):
    code = _status(error)
    return code == 429 or (isinstance(code, int) and code >= 500)


def _explain(error):
    code = _status(error)
    if code in (401, 403) or "API key not valid" in str(error):   # Google answers 400 for a wrong key
        return "Gemini rejected the API key; check GEMINI_API_KEY"
    if code == 404:
        return f"Gemini model '{GEMINI_MODEL}' was not found; check GEMINI_MODEL"
    if code == 429:   # per-minute or per-day limit; Google's message says how long ("Please retry in 14h15m47s")
        wait = re.search(r"retry in ([\d.hms]*[hms])", str(error))
        return f"Gemini rate limit reached (free tier); try again in {wait.group(1) if wait else 'a minute'}"
    if isinstance(code, int) and code >= 500:   # e.g. 503 "model is experiencing high demand"
        return f"Gemini is overloaded or unavailable right now (HTTP {code}); try again in a minute"
    if "Timeout" in type(error).__name__:
        return f"Gemini did not answer within {REQUEST_TIMEOUT} seconds (it may be overloaded); try again in a minute"
    return f"Gemini request failed ({type(error).__name__}): {str(error)[:200]}"


def _create(client, **request):
    """One Gemini call. Overload and rate-limit answers are retried twice after short waits; nothing else is."""
    for wait in (*RETRY_WAITS, None):
        try:
            return client.interactions.create(model=GEMINI_MODEL, timeout=REQUEST_TIMEOUT, **request)
        except Exception as e:  # whatever the SDK raised
            if wait is None or not _is_transient(e):
                raise LLMError(_explain(e)) from e
            time.sleep(wait)


def ask(system, prompt):
    """Ask one question. Whenever the model calls `calculate`, run it in Python and send the result back.

    Returns {"text", "calculations": [(expression, result)], "input_tokens", "output_tokens", "seconds"}.
    """
    client, started = _client(), time.perf_counter()
    request = {"system_instruction": system, "tools": [CALCULATOR_TOOL],
               "generation_config": {"thinking_level": THINKING_LEVEL}}
    interaction = _create(client, input=prompt, **request)
    calculations, answered, usage = [], set(), [interaction.usage]
    for _ in range(MAX_TOOL_ROUNDS):
        calls = [s for s in interaction.steps or [] if s.type == "function_call" and s.id not in answered]
        if interaction.status != "requires_action" or not calls:
            break
        results = []
        for call in calls:
            expression = str((call.arguments or {}).get("expression", ""))
            result = calculate(expression) if call.name == "calculate" else f"Error: unknown tool {call.name}"
            calculations.append((expression, result))
            answered.add(call.id)
            results.append({"type": "function_result", "call_id": call.id, "name": call.name, "result": result})
        interaction = _create(client, input=results, previous_interaction_id=interaction.id, **request)
        usage.append(interaction.usage)

    text = (interaction.output_text or "").strip()
    if not text:
        raise LLMError(f"Gemini returned no answer (status: {interaction.status})")
    tokens_in = sum((u.total_input_tokens or 0) for u in usage if u)
    tokens_all = sum((u.total_tokens or 0) for u in usage if u)
    return {"text": text, "calculations": calculations, "input_tokens": tokens_in,
            "output_tokens": max(tokens_all - tokens_in, 0), "seconds": round(time.perf_counter() - started, 2)}


def describe_image(prompt, png_bytes):
    """One vision call: text prompt + PNG -> text (used once, offline, by scripts/describe_figures.py)."""
    image = {"type": "image", "data": base64.b64encode(png_bytes).decode("ascii"), "mime_type": "image/png"}
    interaction = _create(_client(), input=[{"type": "text", "text": prompt}, image])
    return (interaction.output_text or "").strip()
