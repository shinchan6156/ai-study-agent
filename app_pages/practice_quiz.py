"""Practice Quiz page: multiple-choice knowledge checks with instant explanations."""

from __future__ import annotations

import streamlit as st

from study_agent.state import get_llm_config
from study_agent.tools import generate_quiz

st.title("Practice quiz", icon=":material/quiz:", anchor=False)
st.caption("Test your understanding with short multiple-choice questions and explanations.")

has_notes = bool(st.session_state.study_notes.strip())
source_options = ["Current topic", "My study notes"] if has_notes else ["Current topic"]

with st.container(horizontal=True, vertical_alignment="bottom"):
    source = st.segmented_control(
        "Quiz source",
        options=source_options,
        default=source_options[0],
        key="quiz_source",
    )
    q_count = st.segmented_control(
        "Questions",
        options=[3, 5],
        default=3,
        key="quiz_count",
    )
    if st.button("Generate quiz", type="primary", icon=":material/auto_awesome:", key="gen_quiz_btn"):
        config = get_llm_config()
        notes_input = st.session_state.study_notes if source == "My study notes" else ""
        try:
            with st.spinner("Preparing practice questions..."):
                questions = generate_quiz(
                    config=config,
                    topic=st.session_state.study_topic,
                    level=st.session_state.study_level,
                    notes=notes_input,
                    count=int(q_count or 3),
                )
            st.session_state.quiz_questions = questions
            st.session_state.quiz_submitted = False
            st.session_state.quiz_answers = {}
            for i in range(len(questions)):
                st.session_state.pop(f"quiz_choice_{i}", None)
            st.toast(f"Quiz ready with {len(questions)} questions!", icon=":material/check_circle:")
        except Exception as exc:
            st.error(f"Could not generate quiz: {exc}", icon=":material/error:")

questions: list[dict[str, object]] = st.session_state.quiz_questions

if not questions:
    st.info(
        "Click **Generate quiz** above to start a quick practice check.",
        icon=":material/info:",
    )
else:
    with st.form("quiz_form"):
        for idx, item in enumerate(questions):
            with st.container(border=True):
                st.markdown(f"**Question {idx + 1}:** {item['question']}")
                options = list(item["options"])  # type: ignore[arg-type]
                st.radio(
                    f"Select an answer for question {idx + 1}",
                    options=options,
                    index=None,
                    key=f"quiz_choice_{idx}",
                    label_visibility="collapsed",
                )

        submitted = st.form_submit_button("Check answers", type="primary", icon=":material/task_alt:")
        if submitted:
            st.session_state.quiz_submitted = True
            st.session_state.quiz_answers = {
                idx: st.session_state.get(f"quiz_choice_{idx}")
                for idx in range(len(questions))
            }

    if st.session_state.quiz_submitted:
        answers = st.session_state.quiz_answers
        score = sum(
            1
            for idx, item in enumerate(questions)
            if answers.get(idx) == item["answer"]
        )
        total = len(questions)

        col1, col2 = st.columns(2)
        col1.metric("Score", f"{score} / {total}", border=True, height="stretch")
        col2.metric("Accuracy", f"{round((score / total) * 100)}%", border=True, height="stretch")

        for idx, item in enumerate(questions):
            chosen = answers.get(idx)
            correct = item["answer"]
            explanation = item["explanation"]
            if chosen == correct:
                st.success(
                    f"Question {idx + 1}: Correct! {explanation}",
                    icon=":material/check_circle:",
                )
            elif chosen is None:
                st.warning(
                    f"Question {idx + 1}: No answer selected. Correct answer: **{correct}**. {explanation}",
                    icon=":material/warning:",
                )
            else:
                st.error(
                    f"Question {idx + 1}: You picked '{chosen}'. Correct answer: **{correct}**. {explanation}",
                    icon=":material/cancel:",
                )
