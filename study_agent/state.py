"""Shared Streamlit session-state initialization and config helpers."""

from __future__ import annotations

import streamlit as st

from study_agent.llm import PROVIDERS, LLMConfig, resolve_secret_or_env


def init_session_state() -> None:
    """Initialize all app state keys once per user session."""
    st.session_state.setdefault("study_topic", "Python basics")
    st.session_state.setdefault("study_level", "Beginner")
    st.session_state.setdefault("ai_provider", "Demo mode (offline)")
    st.session_state.setdefault("ai_model", PROVIDERS["Demo mode (offline)"]["default_model"])
    st.session_state.setdefault("api_key_input", "")
    st.session_state.setdefault("ollama_url", "http://localhost:11434")

    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("study_notes", "")

    st.session_state.setdefault("flashcards", [])
    st.session_state.setdefault("card_index", 0)
    st.session_state.setdefault("show_card_answer", False)
    st.session_state.setdefault("card_status", {})

    st.session_state.setdefault("quiz_questions", [])
    st.session_state.setdefault("quiz_submitted", False)
    st.session_state.setdefault("quiz_answers", {})

    st.session_state.setdefault("study_plan_tasks", [])


def get_llm_config() -> LLMConfig:
    """Build an LLMConfig from the sidebar settings and optional environment secrets."""
    provider = st.session_state.get("ai_provider", "Demo mode (offline)")
    default_model = PROVIDERS[provider]["default_model"]
    model = st.session_state.get("ai_model", "").strip() or default_model
    manual_key = st.session_state.get("api_key_input", "").strip()
    resolved_key = manual_key or resolve_secret_or_env(provider)
    ollama_url = st.session_state.get("ollama_url", "http://localhost:11434").strip()

    return LLMConfig(
        provider=provider,
        model=model,
        api_key=resolved_key,
        ollama_url=ollama_url,
    )
