"""Simple, beginner-friendly LLM client wrapper for the AI Study Agent.

Supports five modes:
- Demo mode (offline): Works immediately without any API key or external service.
- Groq: Fast cloud inference (uses the `groq` Python SDK).
- Google Gemini: Cloud inference via the Gemini REST API.
- OpenAI: Cloud inference via the OpenAI Chat Completions REST API.
- Ollama (local): Local models running at http://localhost:11434.
"""

from __future__ import annotations

import os
import time
from collections.abc import Iterator
from dataclasses import dataclass

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

PROVIDERS: dict[str, dict[str, object]] = {
    "Demo mode (offline)": {
        "env_var": "",
        "secret_key": "",
        "default_model": "built-in-study-helper",
        "models": ["built-in-study-helper"],
        "help": "No API key needed. Uses structured templates and your uploaded notes.",
    },
    "Groq": {
        "env_var": "GROQ_API_KEY",
        "secret_key": "groq_api_key",
        "default_model": "openai/gpt-oss-120b",
        "models": [
            "openai/gpt-oss-120b",
            "openai/gpt-oss-20b",
            "llama-3.1-8b-instant",
        ],
        "help": "Fast cloud models with a free tier at console.groq.com.",
    },
    "Google Gemini": {
        "env_var": "GEMINI_API_KEY",
        "secret_key": "gemini_api_key",
        "default_model": "gemini-2.5-flash",
        "models": ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.5-flash-lite"],
        "help": "Google Gemini models via AI Studio (aistudio.google.com).",
    },
    "OpenAI": {
        "env_var": "OPENAI_API_KEY",
        "secret_key": "openai_api_key",
        "default_model": "gpt-4o-mini",
        "models": ["gpt-4o-mini", "gpt-4.1-mini", "gpt-4o"],
        "help": "OpenAI models via platform.openai.com.",
    },
    "Ollama (local)": {
        "env_var": "OLLAMA_BASE_URL",
        "secret_key": "ollama_base_url",
        "default_model": "llama3.2",
        "models": ["llama3.2", "llama3.1", "qwen2.5"],
        "help": "Free local models running on your computer via ollama.com.",
    },
}


@dataclass(frozen=True)
class LLMConfig:
    """Configuration for calling a language model provider."""

    provider: str
    model: str
    api_key: str = ""
    ollama_url: str = "http://localhost:11434"


def resolve_secret_or_env(provider: str) -> str:
    """Read an API key or URL from st.secrets (if present) or environment variables."""
    meta = PROVIDERS.get(provider, {})
    secret_key = str(meta.get("secret_key", ""))
    env_var = str(meta.get("env_var", ""))

    if secret_key:
        try:
            if secret_key in st.secrets:
                return str(st.secrets[secret_key]).strip()
        except Exception:
            # st.secrets raises if no secrets.toml exists yet; fall back cleanly.
            pass

    if env_var:
        return os.getenv(env_var, "").strip()

    return ""


@st.cache_data(ttl="5m", max_entries=10, show_spinner=False)
def list_available_models(
    provider: str,
    api_key: str = "",
    ollama_url: str = "http://localhost:11434",
) -> list[str]:
    """Return active models for the chosen provider, falling back to defaults."""
    defaults = list(PROVIDERS.get(provider, {}).get("models", []))  # type: ignore[arg-type]

    if provider == "Groq" and api_key:
        try:
            from groq import Groq

            client = Groq(api_key=api_key)
            resp = client.models.list()
            excluded = ("whisper", "tts", "guard", "orpheus", "playai", "safeguard")
            live = [
                m.id
                for m in getattr(resp, "data", [])
                if getattr(m, "id", "")
                and not any(tag in m.id.lower() for tag in excluded)
            ]
            if live:
                preferred = [m for m in defaults if m in live]
                others = sorted(m for m in live if m not in preferred)
                return [*preferred, *others]
        except Exception:
            pass

    if provider == "Ollama (local)":
        try:
            base = ollama_url.rstrip("/") or "http://localhost:11434"
            resp = requests.get(f"{base}/api/tags", timeout=2)
            resp.raise_for_status()
            models = [
                m.get("name", "")
                for m in resp.json().get("models", [])
                if m.get("name")
            ]
            if models:
                return models
        except Exception:
            pass

    return defaults


def stream_text_words(
    text: str,
    delay_seconds: float = 0.01,
    chunk_size: int = 3,
) -> Iterator[str]:
    """Yield text in small chunks so offline responses stream smoothly in st.write_stream."""
    words = text.split(" ")
    for idx in range(0, len(words), chunk_size):
        chunk = " ".join(words[idx : idx + chunk_size])
        suffix = " " if idx + chunk_size < len(words) else ""
        yield chunk + suffix
        if delay_seconds > 0:
            time.sleep(delay_seconds)


def generate_text(
    config: LLMConfig,
    system_prompt: str,
    messages: list[dict[str, str]],
    temperature: float = 0.4,
) -> str:
    """Send a chat prompt to the chosen provider and return the complete response text."""
    if config.provider == "Demo mode (offline)":
        raise ValueError("Demo mode uses local study tools instead of a remote LLM call.")

    if config.provider == "Groq":
        if not config.api_key:
            raise ValueError("Missing Groq API key. Add it in the sidebar or set GROQ_API_KEY.")
        from groq import Groq

        client = Groq(api_key=config.api_key)
        full_messages = [{"role": "system", "content": system_prompt}, *messages]
        completion = client.chat.completions.create(
            model=config.model,
            messages=full_messages,
            temperature=temperature,
        )
        return (completion.choices[0].message.content or "").strip()

    if config.provider == "OpenAI":
        if not config.api_key:
            raise ValueError("Missing OpenAI API key. Add it in the sidebar or set OPENAI_API_KEY.")
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {config.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": config.model,
                "messages": [{"role": "system", "content": system_prompt}, *messages],
                "temperature": temperature,
            },
            timeout=45,
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()

    if config.provider == "Google Gemini":
        if not config.api_key:
            raise ValueError("Missing Gemini API key. Add it in the sidebar or set GEMINI_API_KEY.")
        contents = [
            {
                "role": "model" if msg["role"] == "assistant" else "user",
                "parts": [{"text": msg["content"]}],
            }
            for msg in messages
        ]
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{config.model}:generateContent"
        )
        response = requests.post(
            url,
            params={"key": config.api_key},
            json={
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "generationConfig": {"temperature": temperature},
            },
            timeout=45,
        )
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            raise RuntimeError("Gemini returned no response candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        return "".join(part.get("text", "") for part in parts).strip()

    if config.provider == "Ollama (local)":
        base_url = config.ollama_url.rstrip("/") or "http://localhost:11434"
        response = requests.post(
            f"{base_url}/api/chat",
            json={
                "model": config.model,
                "messages": [{"role": "system", "content": system_prompt}, *messages],
                "stream": False,
                "options": {"temperature": temperature},
            },
            timeout=60,
        )
        response.raise_for_status()
        data = response.json()
        return data.get("message", {}).get("content", "").strip()

    raise ValueError(f"Unsupported provider: {config.provider}")


def stream_chat_response(
    config: LLMConfig,
    system_prompt: str,
    messages: list[dict[str, str]],
    temperature: float = 0.4,
) -> Iterator[str]:
    """Stream tokens from Groq when available, or stream words cleanly for other providers."""
    if config.provider == "Groq":
        if not config.api_key:
            raise ValueError("Missing Groq API key. Add it in the sidebar or set GROQ_API_KEY.")
        from groq import Groq

        client = Groq(api_key=config.api_key)
        full_messages = [{"role": "system", "content": system_prompt}, *messages]
        stream = client.chat.completions.create(
            model=config.model,
            messages=full_messages,
            temperature=temperature,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta
        return

    text = generate_text(config, system_prompt, messages, temperature=temperature)
    yield from stream_text_words(text, delay_seconds=0.01)
