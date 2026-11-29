"""Entrypoint for the beginner-friendly AI Study Agent Streamlit app."""

from __future__ import annotations

import streamlit as st

from study_agent.llm import PROVIDERS, list_available_models, resolve_secret_or_env
from study_agent.state import init_session_state

st.set_page_config(
    page_title="AI Study Agent",
    page_icon=":material/school:",
    layout="wide",
)

init_session_state()


def _on_provider_change() -> None:
    """Reset the model name to the new provider's default when switching providers."""
    provider = st.session_state.ai_provider
    st.session_state.ai_model = str(PROVIDERS[provider]["default_model"])


with st.sidebar:
    st.title("AI Study Agent", anchor=False)
    st.caption("Learn faster with guided explanations, flashcards, quizzes, and notes.")

    st.text_input(
        "Current study topic",
        key="study_topic",
        placeholder="e.g. Python loops, Photosynthesis, Linear algebra",
    )
    st.segmented_control(
        "Study level",
        options=["Beginner", "Intermediate", "Exam prep"],
        key="study_level",
        width="stretch",
    )

    provider = st.selectbox(
        "AI provider",
        options=list(PROVIDERS.keys()),
        key="ai_provider",
        on_change=_on_provider_change,
        help=str(PROVIDERS[st.session_state.ai_provider]["help"]),
    )

    if provider == "Demo mode (offline)":
        st.badge("Offline ready", icon=":material/check_circle:", color="green")
        st.caption("Works with zero setup. Switch providers anytime for live AI.")
    elif provider == "Ollama (local)":
        ollama_url = st.text_input("Ollama URL", key="ollama_url")
        model_options = list_available_models(provider, ollama_url=ollama_url)
        default_for_provider = str(PROVIDERS[provider]["default_model"])
        if (
            model_options
            and st.session_state.ai_model not in model_options
            and st.session_state.ai_model in ("", default_for_provider)
        ):
            st.session_state.ai_model = model_options[0]
        st.selectbox(
            "Model",
            options=model_options,
            key="ai_model",
            accept_new_options=True,
            help="Pick an installed Ollama model or type a model tag.",
        )
    else:
        manual_key = st.text_input(
            f"{provider} API key",
            type="password",
            key="api_key_input",
            placeholder="Paste key or set in .env",
        )
        resolved_key = manual_key.strip() or resolve_secret_or_env(provider)
        model_options = list_available_models(provider, api_key=resolved_key)
        default_for_provider = str(PROVIDERS[provider]["default_model"])
        if (
            model_options
            and st.session_state.ai_model not in model_options
            and st.session_state.ai_model in ("", default_for_provider, "llama-3.3-70b-versatile")
        ):
            st.session_state.ai_model = model_options[0]
        st.selectbox(
            "Model",
            options=model_options,
            key="ai_model",
            accept_new_options=True,
            help="Choose an active model or type any custom model ID.",
        )
        if resolved_key:
            st.badge("API key ready", icon=":material/key:", color="blue")
        else:
            st.caption("No key found yet — add one above or in `.env`.")

    notes_words = len(st.session_state.study_notes.split())
    if notes_words > 0:
        st.badge(f"{notes_words} words in notes", icon=":material/description:", color="violet")

navigation = st.navigation(
    [
        st.Page("app_pages/tutor_chat.py", title="Tutor chat", icon=":material/chat:"),
        st.Page("app_pages/flashcards.py", title="Flashcards", icon=":material/style:"),
        st.Page("app_pages/practice_quiz.py", title="Practice quiz", icon=":material/quiz:"),
        st.Page("app_pages/study_notes.py", title="Study notes", icon=":material/description:"),
    ]
)

navigation.run()
