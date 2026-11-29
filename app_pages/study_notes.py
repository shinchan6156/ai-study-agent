"""Study Notes & Plan page: upload or paste notes and build a study checklist."""

from __future__ import annotations

import streamlit as st

from study_agent.state import get_llm_config
from study_agent.tools import extract_key_terms, generate_study_plan

st.title("Study notes and plan", icon=":material/description:", anchor=False)
st.caption("Add your class notes so the Study Agent can search them, plus build a daily checklist.")

uploaded_file = st.file_uploader(
    "Upload a text or Markdown note file",
    type=["txt", "md"],
    key="notes_uploader",
)

if uploaded_file is not None:
    if st.button("Load uploaded file into notes", icon=":material/upload_file:", key="load_upload_btn"):
        decoded = uploaded_file.getvalue().decode("utf-8", errors="replace")
        st.session_state.study_notes = decoded
        st.session_state.notes_editor = decoded
        st.toast(f"Loaded {uploaded_file.name}", icon=":material/check_circle:")
        st.rerun()

if "notes_editor" not in st.session_state:
    st.session_state.notes_editor = st.session_state.study_notes


def _sync_notes() -> None:
    st.session_state.study_notes = st.session_state.notes_editor


notes_text = st.text_area(
    "Your study notes",
    key="notes_editor",
    on_change=_sync_notes,
    height=220,
    placeholder=(
        "Paste lecture notes, key definitions, or textbook summaries here.\n"
        "The Tutor chat, Flashcards, and Practice quiz pages can all use these notes!"
    ),
)
st.session_state.study_notes = notes_text

if notes_text.strip():
    words = len(notes_text.split())
    terms = extract_key_terms(notes_text, limit=8)
    with st.container(border=True):
        st.caption(f"Word count: {words}")
        if terms:
            st.markdown("**Key terms detected:** " + "  ".join(f"`{term}`" for term in terms))

st.subheader("Study plan builder", icon=":material/checklist:", anchor=False)

with st.container(horizontal=True, vertical_alignment="bottom"):
    goal = st.text_input(
        "Your learning goal",
        value="Understand the fundamentals and pass a practice quiz",
        key="study_goal",
    )
    days = st.segmented_control(
        "Days",
        options=[3, 5, 7],
        default=3,
        key="plan_days",
    )
    if st.button("Build study plan", type="primary", icon=":material/event_note:", key="build_plan_btn"):
        config = get_llm_config()
        try:
            with st.spinner("Building your study checklist..."):
                tasks = generate_study_plan(
                    config=config,
                    topic=st.session_state.study_topic,
                    goal=goal,
                    days=int(days or 3),
                    notes=st.session_state.study_notes,
                )
            # Clear old checkbox states before replacing the checklist.
            for idx in range(len(st.session_state.study_plan_tasks)):
                st.session_state.pop(f"plan_task_{idx}", None)
            st.session_state.study_plan_tasks = tasks
            st.toast("Study plan ready!", icon=":material/check_circle:")
        except Exception as exc:
            st.error(f"Could not build study plan: {exc}", icon=":material/error:")

tasks: list[str] = st.session_state.study_plan_tasks
if tasks:
    completed = 0
    with st.container(border=True):
        for idx, task in enumerate(tasks):
            if st.checkbox(task, key=f"plan_task_{idx}"):
                completed += 1
        st.progress(completed / len(tasks), text=f"Completed {completed} of {len(tasks)} study tasks")
