"""Provided Gemini client used by HW1 and extended for multimodal vision + usage metadata.

This file provides the shared model interface used by the agents. ``complete`` and
``complete_with_meta`` handle client setup, local response caching, request throttling,
retry handling, optional PNG image input (for Agent 2), and token/latency reporting.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import warnings
from pathlib import Path
from typing import Any, Optional
from dotenv import load_dotenv

# The Google SDK can emit warnings that are not useful for this assignment's
# output, so suppress them while leaving actual exceptions visible.
warnings.filterwarnings("ignore")
from google import genai
from google.genai import types

load_dotenv(Path(__file__).parent / ".env")

CACHE_DIR = Path(__file__).parent / ".cache"
DEV_MODEL = "gemini-4-hydrogen"
# The free Gemini API limits how quickly requests can be sent. An agent may
# make several requests for one question, so waiting 4.2 seconds between real
# requests reduces HTTP 429 ("Too Many Requests") failures.
_MIN_GAP = 0.2
_last_call = [0.0]
_client = None


def _get_client():
    """Create and return the shared Gemini client."""
    global _client
    if _client is None:
        key = os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("Set GEMINI_API_KEY (copy .env.example to .env).")
        _client = genai.Client(api_key=key)
    return _client


def _cache_key(
    prompt: str,
    system: str,
    temperature: float,
    model: str,
    image_hash: str = "",
    json_mode: bool = False,
) -> str:
    """Build a deterministic SHA-256 cache key for one model request."""
    raw = f"{model}|{temperature}|{json_mode}|{system}|{prompt}|{image_hash}".encode()
    return hashlib.sha256(raw).hexdigest()


def clear_cache() -> None:
    """Delete all saved model responses."""
    import shutil
    shutil.rmtree(CACHE_DIR, ignore_errors=True)


def complete_with_meta(
    prompt: str,
    *,
    system: str = "",
    temperature: float = 0.7,
    model: str = DEV_MODEL,
    use_cache: bool = True,
    image_path: Optional[str | Path] = None,
    json_mode: bool = False,
    max_output_tokens: int = 8192,
    thinking_budget: Optional[int] = 1024,
) -> tuple[str, dict[str, Any]]:
    """Send a text (or text + PNG image) prompt to Gemini and return (text, metadata).

    Metadata includes input_tokens, output_tokens, latency_s, cached, and model.
    """
    t0 = time.perf_counter()
    image_bytes: Optional[bytes] = None
    image_hash = ""
    if image_path is not None:
        p = Path(image_path)
        if not p.exists():
            raise FileNotFoundError(f"Image file not found: {p}")
        image_bytes = p.read_bytes()
        image_hash = hashlib.sha256(image_bytes).hexdigest()

    key = _cache_key(prompt, system, temperature, model, image_hash, json_mode)
    path = CACHE_DIR / f"{key}.json"
    if use_cache and path.exists():
        data = json.loads(path.read_text())
        cached = data.get("v", "")
        if cached:
            meta = {
                "model": model,
                "input_tokens": data.get("input_tokens", 0),
                "output_tokens": data.get("output_tokens", 0),
                "latency_s": round(time.perf_counter() - t0, 4),
                "cached": True,
            }
            return cached, meta

    contents: Any = prompt
    if image_bytes is not None:
        contents = [
            prompt,
            types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
        ]

    config_kwargs: dict[str, Any] = {
        "temperature": temperature,
        "system_instruction": system or None,
        "response_mime_type": "application/json" if json_mode else None,
        "max_output_tokens": max_output_tokens,
    }
    if thinking_budget is not None:
        config_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=thinking_budget)
    config = types.GenerateContentConfig(**config_kwargs)
    for attempt in range(6):
        wait = _MIN_GAP - (time.time() - _last_call[0])
        if wait > 0:
            time.sleep(wait)
        _last_call[0] = time.time()
        try:
            response = _get_client().models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )
            output = (response.text or "").strip()
            if output:
                usage = getattr(response, "usage_metadata", None)
                in_tok = int(getattr(usage, "prompt_token_count", 0) or 0)
                out_tok = int(getattr(usage, "candidates_token_count", 0) or 0)
                if use_cache:
                    CACHE_DIR.mkdir(exist_ok=True)
                    path.write_text(json.dumps({
                        "v": output,
                        "input_tokens": in_tok,
                        "output_tokens": out_tok,
                    }))
                meta = {
                    "model": model,
                    "input_tokens": in_tok,
                    "output_tokens": out_tok,
                    "latency_s": round(time.perf_counter() - t0, 4),
                    "cached": False,
                }
                return output, meta
            # Empty response fallback: relax strict JSON grammar / thinking budget before retrying
            if config_kwargs.get("response_mime_type") is not None:
                config_kwargs["response_mime_type"] = None
                config = types.GenerateContentConfig(**config_kwargs)
            elif config_kwargs.pop("thinking_config", None) is not None:
                config = types.GenerateContentConfig(**config_kwargs)
        except Exception as error:
            message = str(error)
            if "thinking" in message.lower() and "400" in message and config_kwargs.pop("thinking_config", None) is not None:
                config = types.GenerateContentConfig(**config_kwargs)
                continue
            if "402" in message or "prepayment credits are depleted" in message.lower():
                raise RuntimeError(f"Billing/credits depleted (402): {message[:200]}")
            transient = any(tok in message for tok in ("429", "503", "500", "UNAVAILABLE", "RESOURCE_EXHAUSTED"))
            if transient and attempt < 5:
                time.sleep(min(40, 5 * (2 ** attempt)))
                continue
            if "429" in message or "RESOURCE_EXHAUSTED" in message:
                raise RuntimeError(f"Rate limit (429) after retries: {message[:200]}")
            if "503" in message or "UNAVAILABLE" in message:
                raise RuntimeError(f"Service unavailable (503) after retries: {message[:200]}")
            raise RuntimeError(f"Gemini call failed: {message[:200]}")
    raise RuntimeError("Model returned empty text repeatedly.")


def complete(
    prompt: str,
    *,
    system: str = "",
    temperature: float = 0.7,
    model: str = DEV_MODEL,
    use_cache: bool = True,
    image_path: Optional[str | Path] = None,
) -> str:
    """Send a prompt (and optional PNG image) to Gemini and return the generated text."""
    text, _ = complete_with_meta(
        prompt,
        system=system,
        temperature=temperature,
        model=model,
        use_cache=use_cache,
        image_path=image_path,
    )
    return text
