"""One `ask()` for every LLM provider the agents use.

Providers, each through its own official SDK:
  anthropic   Claude via `anthropic` (beta messages, server-side refusal fallbacks on)
  deepseek    DeepSeek via `openai` pointed at https://api.deepseek.com, the client
              DeepSeek's own docs recommend
  gemini      Gemini via Google's `google-genai` (generate_content, thinking_level low)

Configuration is environment only (`.env` on the host, never committed):
  LLM_PROVIDER              default provider (anthropic)
  ANTHROPIC_API_KEY / DEEPSEEK_API_KEY / GEMINI_API_KEY
  LLM_MODEL_ANTHROPIC       default claude-opus-5-5
  LLM_MODEL_DEEPSEEK        default deepseek-v4-pro
  LLM_MODEL_GEMINI          default gemini-3.8-flash

Every failure, including a model refusal, raises LLMError. Callers are expected to fall
back to deterministic output: an agent must never be the reason a report is missing.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import UTC, datetime

DEFAULT_MODELS = {"anthropic": "claude-opus-5-5", "deepseek": "deepseek-v4-pro",
                  "gemini": "gemini-3.8-flash"}
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
TIMEOUT_S = 620.0          # must outlast agents/shadow.TIMEOUT_S, so the shadow decides

# USD per 1M tokens, (input, output). The one price table; agents/ops_report reads it.
# deepseek-v4-pro is DeepSeek's PEAK price, a conservative upper bound: off-peak is half,
# and the bill does not say which hours a call fell in. Cache-hit discounts are ignored
# for the same reason. A model missing here is priced None and flagged, never guessed.
PRICES_USD_PER_MTOK = {
    "claude-opus-5-5": (4.00, 20.00),
    "claude-haiku-4-5": (1.00, 5.00),
    "claude-haiku-4-5-20251001": (1.00, 5.00),   # the snapshot id the API may report back
    "claude-sonnet-5-5": (2.00, 10.00),           # the Q&A bot's default (QA_LLM_MODEL)
    "deepseek-v4-pro": (1.32, 3.96),
    # Google's pricing page, 2026-11-28; output includes thinking tokens. Doubles 2027-01-01.
    "gemini-3.8-flash": (0.75, 3.75),
}
# Announced price changes: model -> ((first UTC day, (input, output)), ...), oldest first.
PRICE_CHANGES = {"gemini-3.8-flash": (("2027-01-01", (1.50, 7.50)),)}


def price_of(model, now=None):
    """(input, output) USD per MTok on `now`'s UTC day, or None when unknown."""
    price = PRICES_USD_PER_MTOK.get(model) if model else None
    day = (now or datetime.now(UTC)).strftime("%Y-%m-%d")
    for first, p in PRICE_CHANGES.get(model, ()):
        if day >= first:
            price = p
    return price


def cost_usd(model, input_tokens, output_tokens, now=None):
    """Estimated USD for one call, or None when the model has no price here."""
    price = price_of(model, now)
    if price is None:
        return None
    return ((input_tokens or 0) * price[0] + (output_tokens or 0) * price[1]) / 1_000_000


class LLMError(RuntimeError):
    pass


@dataclass
class LLMReply:
    text: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


def _model(provider, model):
    return model or os.getenv(f"LLM_MODEL_{provider.upper()}") or DEFAULT_MODELS[provider]


def _ask_anthropic(prompt, system, model, max_tokens, client, effort=None):
    if client is None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            raise LLMError("ANTHROPIC_API_KEY is not set")
        import anthropic
        client = anthropic.Anthropic(timeout=TIMEOUT_S, max_retries=2)
    kwargs = dict(model=model, max_tokens=max_tokens, system=system or "",
                  messages=[{"role": "user", "content": prompt}])
    if not model.startswith("claude-haiku"):
        # Thinking cannot be disabled on Opus 5.5; low effort keeps a summary cheap.
        kwargs["output_config"] = {"effort": effort or "low"}
        # A declined request is re-run server-side on Anthropic's recommended model.
        kwargs["betas"] = ["server-side-fallback-2026-07-01"]
        kwargs["fallbacks"] = "default"
    # Haiku 4.5 rejects `effort` and has no server-side fallback, so it gets neither.
    try:
        resp = client.beta.messages.create(**kwargs)
    except Exception as exc:  # SDK error classes vary; the caller only needs "it failed"
        raise LLMError(f"anthropic: {exc}") from exc
    if resp.stop_reason == "refusal":
        raise LLMError("anthropic: request refused")
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
    if not text:
        raise LLMError("anthropic: empty reply")
    return LLMReply(text, "anthropic", resp.model, resp.usage.input_tokens,
                    resp.usage.output_tokens)


def _ask_deepseek(prompt, system, model, max_tokens, client, effort=None):
    if client is None:
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            raise LLMError("DEEPSEEK_API_KEY is not set")
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url=DEEPSEEK_BASE_URL, timeout=TIMEOUT_S,
                        max_retries=2)
    messages = ([{"role": "system", "content": system}] if system else []) + \
        [{"role": "user", "content": prompt}]
    try:
        resp = client.chat.completions.create(model=model, messages=messages,
                                              max_tokens=max_tokens)
    except Exception as exc:
        raise LLMError(f"deepseek: {exc}") from exc
    choice = resp.choices[0] if resp.choices else None
    text = (choice.message.content or "").strip() if choice else ""
    if not text:
        if choice is not None and getattr(choice, "finish_reason", None) == "length":
            raise LLMError(f"deepseek: hit max_tokens ({max_tokens}) while thinking, no answer")
        raise LLMError("deepseek: empty reply")
    u = getattr(resp, "usage", None)
    return LLMReply(text, "deepseek", resp.model, getattr(u, "prompt_tokens", 0),
                    getattr(u, "completion_tokens", 0))


def _ask_gemini(prompt, system, model, max_tokens, client, effort=None):
    if client is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise LLMError("GEMINI_API_KEY is not set")
        from google import genai
        client = genai.Client(api_key=key,
                              http_options={"timeout": int(TIMEOUT_S * 1000)})
    from google.genai import types
    # `low` is the lowest thinking level gemini-3.8-flash accepts (it rejects `minimal`).
    config = types.GenerateContentConfig(
        system_instruction=system or None, max_output_tokens=max_tokens,
        thinking_config=types.ThinkingConfig(thinking_level=effort or GEMINI_THINKING))
    try:
        resp = client.models.generate_content(model=model, contents=prompt, config=config)
    except Exception as exc:
        raise LLMError(f"gemini: {exc}") from exc
    text = (getattr(resp, "text", None) or "").strip()
    if not text:
        cand = (getattr(resp, "candidates", None) or [None])[0]
        reason = str(getattr(cand, "finish_reason", "") or "")
        if "MAX_TOKENS" in reason:
            raise LLMError(f"gemini: hit max_tokens ({max_tokens}) while thinking, no answer")
        raise LLMError(f"gemini: empty reply ({reason or 'no candidate'})")
    u = getattr(resp, "usage_metadata", None)
    out = (getattr(u, "candidates_token_count", 0) or 0) + (getattr(u, "thoughts_token_count", 0) or 0)
    # The requested id, not resp.model_version: a versioned name ("...-001") has no price row.
    return LLMReply(text, "gemini", model,
                    getattr(u, "prompt_token_count", 0) or 0, out)


GEMINI_THINKING = os.getenv("GEMINI_THINKING_LEVEL", "low")

_ADAPTERS = {"anthropic": _ask_anthropic, "deepseek": _ask_deepseek, "gemini": _ask_gemini}


def ask(prompt, system=None, provider=None, model=None, max_tokens=4000, client=None, effort=None):
    """Send one prompt; return an LLMReply or raise LLMError. `client` is for tests.
    `effort`: Claude's output_config effort / Gemini's thinking_level (None = low; DeepSeek
    ignores it)."""
    provider = (provider or os.getenv("LLM_PROVIDER") or "anthropic").lower()
    if provider not in _ADAPTERS:
        raise LLMError(f"unknown LLM provider {provider!r}")
    return _ADAPTERS[provider](prompt, system, _model(provider, model), max_tokens, client, effort)
