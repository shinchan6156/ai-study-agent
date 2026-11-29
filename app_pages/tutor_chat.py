"""Tutor Chat page: conversational AI Study Agent with reasoning steps."""

from __future__ import annotations

import streamlit as st

from study_agent.llm import stream_chat_response, stream_text_words
from study_agent.state import get_llm_config
from study_agent.tools import (
    build_demo_tutor_reply,
    build_tutor_system_prompt,
    plan_study_step,
)

with st.container(horizontal=True, vertical_alignment="bottom"):
    st.title("Study tutor", icon=":material/school:", anchor=False)
    if st.session_state.messages:
        if st.button("Clear chat", icon=":material/delete_sweep:", key="clear_chat_btn"):
            st.session_state.messages = []
            st.rerun()

topic = st.session_state.study_topic
level = st.session_state.study_level
st.caption(f"Topic: {topic or 'General'}  •  Level: {level}  •  Provider: {st.session_state.ai_provider}")

SUGGESTIONS = {
    ":blue[:material/lightbulb:] Explain this simply": (
        f"Explain {topic or 'this concept'} in simple beginner terms with a real-life analogy."
    ),
    ":green[:material/quiz:] Give me a quick check": (
        f"Give me a quick practice question about {topic or 'this topic'}."
    ),
    ":violet[:material/summarize:] Summarize my notes": (
        f"Summarize the key points from my study notes on {topic or 'this topic'}."
    ),
    ":orange[:material/checklist:] Make a quick study plan": (
        f"Give me a simple study plan to learn {topic or 'this topic'}."
    ),
}

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message["role"] == "assistant" and message.get("plan_summary"):
            with st.expander(message["plan_summary"], type="compact"):
                for step_note in message.get("step_notes", []):
                    st.caption(step_note)
        st.markdown(message["content"])

prompt = st.chat_input(
    "Ask a question, paste a problem, or ask for examples...",
    submit_mode="disable",
    key="tutor_chat_input",
)

if not st.session_state.messages:
    suggestions_slot = st.empty()
    selected = suggestions_slot.pills(
        "Starter prompts",
        list(SUGGESTIONS.keys()),
        label_visibility="collapsed",
        key="starter_suggestions",
    )
    if selected:
        prompt = SUGGESTIONS[selected]
    if prompt:
        suggestions_slot.empty()

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    config = get_llm_config()
    notes = st.session_state.study_notes

    with st.chat_message("assistant"):
        step_notes: list[str] = []
        with st.status(":shimmer[Thinking]", type="compact") as status:
            with st.status("Understanding your question", type="step"):
                plan = plan_study_step(prompt, notes)
                intent_msg = f"Study mode: {plan.tool_label} ({level})"
                step_notes.append(intent_msg)
                st.write(intent_msg)

            if notes.strip():
                with st.status("Searching your study notes", type="step"):
                    if plan.matched_notes:
                        match_msg = f"Found {len(plan.matched_notes)} relevant note snippet(s)."
                        step_notes.append(match_msg)
                        st.write(match_msg)
                        for snippet in plan.matched_notes:
                            st.caption(f"• {snippet}")
                    else:
                        no_match_msg = "No direct match in notes — using core knowledge."
                        step_notes.append(no_match_msg)
                        st.write(no_match_msg)

            with st.status("Preparing study response", type="step"):
                prep_msg = f"Formatting a {level.lower()} explanation with {config.provider}."
                step_notes.append(prep_msg)
                st.write(prep_msg)

            plan_summary = f"Thought: {plan.tool_label}"
            status.update(label=plan_summary, state="complete")

        try:
            if config.provider == "Demo mode (offline)":
                offline_reply = build_demo_tutor_reply(prompt, topic, level, plan)
                response_text = st.write_stream(stream_text_words(offline_reply))
            else:
                system_prompt = build_tutor_system_prompt(topic, level, plan.matched_notes)
                history = [
                    {"role": m["role"], "content": m["content"]}
                    for m in st.session_state.messages[-10:]
                ]
                response_text = st.write_stream(
                    stream_chat_response(config, system_prompt, history)
                )
        except Exception as exc:
            error_message = f"Could not reach {config.provider}: {exc}"
            st.error(error_message, icon=":material/error:")
            response_text = (
                "I could not complete that live AI request. Check your API key or model in the sidebar, "
                "or switch back to **Demo mode (offline)**."
            )

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": str(response_text),
            "plan_summary": plan_summary,
            "step_notes": step_notes,
        }
    )
