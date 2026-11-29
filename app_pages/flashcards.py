"""Flashcards page: generate and practice active-recall study cards."""

from __future__ import annotations

import streamlit as st

from study_agent.state import get_llm_config
from study_agent.tools import generate_flashcards

st.title("Flashcards", icon=":material/style:", anchor=False)
st.caption("Practice active recall by flipping cards and tracking what you have mastered.")

has_notes = bool(st.session_state.study_notes.strip())
source_options = ["Current topic", "My study notes"] if has_notes else ["Current topic"]

with st.container(horizontal=True, vertical_alignment="bottom"):
    source = st.segmented_control(
        "Generate cards from",
        options=source_options,
        default=source_options[0],
        key="flashcard_source",
    )
    card_count = st.segmented_control(
        "Number of cards",
        options=[3, 5, 8],
        default=5,
        key="flashcard_count",
    )
    if st.button("Generate flashcards", type="primary", icon=":material/auto_awesome:", key="gen_cards_btn"):
        config = get_llm_config()
        notes_input = st.session_state.study_notes if source == "My study notes" else ""
        try:
            with st.spinner("Creating flashcards..."):
                cards = generate_flashcards(
                    config=config,
                    topic=st.session_state.study_topic,
                    level=st.session_state.study_level,
                    notes=notes_input,
                    count=int(card_count or 5),
                )
            st.session_state.flashcards = cards
            st.session_state.card_index = 0
            st.session_state.show_card_answer = False
            st.session_state.card_status = {}
            st.toast(f"Created {len(cards)} flashcards!", icon=":material/check_circle:")
        except Exception as exc:
            st.error(f"Could not generate flashcards: {exc}", icon=":material/error:")

cards: list[dict[str, str]] = st.session_state.flashcards

if not cards:
    st.info(
        "Click **Generate flashcards** above to create a deck for your current topic or study notes.",
        icon=":material/info:",
    )
else:
    total = len(cards)
    statuses: dict[int, str] = st.session_state.card_status
    mastered = sum(1 for status in statuses.values() if status == "mastered")
    needs_review = sum(1 for status in statuses.values() if status == "review")

    col1, col2, col3 = st.columns(3)
    col1.metric("Total cards", total, border=True, height="stretch")
    col2.metric("Mastered", mastered, border=True, height="stretch")
    col3.metric("Needs review", needs_review, border=True, height="stretch")

    st.progress(mastered / total if total else 0.0, text=f"Mastery: {mastered} of {total} cards")

    idx = max(0, min(st.session_state.card_index, total - 1))
    current_card = cards[idx]
    card_state = statuses.get(idx)

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="center"):
            st.caption(f"Card {idx + 1} of {total}")
            if card_state == "mastered":
                st.badge("Mastered", icon=":material/check:", color="green")
            elif card_state == "review":
                st.badge("Review again", icon=":material/refresh:", color="orange")

        st.subheader(current_card["question"], anchor=False)
        st.caption(f"Hint: {current_card['hint']}")

        if st.session_state.show_card_answer:
            st.success(current_card["answer"], icon=":material/lightbulb:")

        with st.container(horizontal=True):
            toggle_label = "Hide answer" if st.session_state.show_card_answer else "Show answer"
            if st.button(toggle_label, icon=":material/visibility:", key="toggle_answer_btn"):
                st.session_state.show_card_answer = not st.session_state.show_card_answer
                st.rerun()

            if st.button("Got it", type="primary", icon=":material/check_circle:", key="mark_mastered_btn"):
                st.session_state.card_status[idx] = "mastered"
                if idx < total - 1:
                    st.session_state.card_index = idx + 1
                    st.session_state.show_card_answer = False
                st.rerun()

            if st.button("Review again", icon=":material/replay:", key="mark_review_btn"):
                st.session_state.card_status[idx] = "review"
                if idx < total - 1:
                    st.session_state.card_index = idx + 1
                    st.session_state.show_card_answer = False
                st.rerun()

    with st.container(horizontal=True):
        if st.button("Previous", icon=":material/arrow_back:", disabled=idx == 0, key="prev_card_btn"):
            st.session_state.card_index = idx - 1
            st.session_state.show_card_answer = False
            st.rerun()

        if st.button("Next", icon=":material/arrow_forward:", disabled=idx >= total - 1, key="next_card_btn"):
            st.session_state.card_index = idx + 1
            st.session_state.show_card_answer = False
            st.rerun()
