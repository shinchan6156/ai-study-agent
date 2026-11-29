"""Unit tests and Streamlit AppTest checks for AI Study Agent."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from study_agent.llm import LLMConfig  # noqa: E402
from study_agent.tools import (  # noqa: E402
    detect_intent,
    extract_key_terms,
    generate_flashcards,
    generate_quiz,
    generate_study_plan,
    plan_study_step,
    search_notes,
)


class StudyAgentTests(unittest.TestCase):
    def test_detect_intent_and_note_search(self) -> None:
        notes = (
            "Python loops repeat a block of code.\n"
            "A for loop iterates over sequences like lists.\n"
            "A while loop continues as long as a condition is True."
        )
        self.assertEqual(detect_intent("Quiz me on loops"), "practice_quiz")
        self.assertEqual(detect_intent("Make flashcards for Python"), "flashcards")
        self.assertEqual(detect_intent("Build a study plan"), "study_plan")
        self.assertEqual(detect_intent("Summarize my notes"), "summarize")
        self.assertEqual(detect_intent("Explain how a for loop works"), "explain")

        matches = search_notes(notes, "for loop sequences")
        self.assertTrue(matches)
        self.assertTrue(any("for loop" in m.lower() for m in matches))

        terms = extract_key_terms(notes, limit=5)
        self.assertTrue("loop" in terms or "loops" in terms)

        plan = plan_study_step("Explain for loop", notes)
        self.assertEqual(plan.intent, "explain")
        self.assertTrue(plan.matched_notes)

    def test_offline_demo_generators(self) -> None:
        config = LLMConfig(provider="Demo mode (offline)", model="built-in-study-helper")
        notes = "Photosynthesis converts sunlight into chemical energy inside chloroplasts."

        cards = generate_flashcards(config, topic="Biology", level="Beginner", notes=notes, count=3)
        self.assertEqual(len(cards), 3)
        self.assertTrue(all({"question", "answer", "hint"} <= card.keys() for card in cards))

        quiz = generate_quiz(config, topic="Biology", level="Beginner", notes=notes, count=3)
        self.assertEqual(len(quiz), 3)
        self.assertTrue(all(q["answer"] in q["options"] for q in quiz))  # type: ignore[operator]

        plan = generate_study_plan(config, topic="Biology", goal="Pass test", days=3, notes=notes)
        self.assertEqual(len(plan), 3)

    def test_streamlit_pages_render_and_interact(self) -> None:
        app_path = str(PROJECT_ROOT / "streamlit_app.py")

        at = AppTest.from_file(app_path, default_timeout=30).run()
        self.assertFalse(at.exception)

        # Switching to Groq selects a current active default model cleanly
        at.selectbox(key="ai_provider").select("Groq").run()
        self.assertFalse(at.exception)
        self.assertEqual(at.session_state["ai_model"], "openai/gpt-oss-120b")
        at.selectbox(key="ai_provider").select("Demo mode (offline)").run()
        self.assertFalse(at.exception)

        # Send a message in Tutor chat (offline Demo mode)
        at.chat_input(key="tutor_chat_input").set_value("Explain Python variables").run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["messages"]), 2)

        # Flashcards page: generate cards and flip answer
        at.switch_page("app_pages/flashcards.py").run()
        self.assertFalse(at.exception)
        at.button(key="gen_cards_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["flashcards"]), 5)
        at.button(key="toggle_answer_btn").click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.session_state["show_card_answer"])

        # Practice quiz page: generate and submit quiz
        at.switch_page("app_pages/practice_quiz.py").run()
        self.assertFalse(at.exception)
        at.button(key="gen_quiz_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["quiz_questions"]), 3)
        at.form_submit_button[0].click().run()
        self.assertFalse(at.exception)
        self.assertTrue(at.session_state["quiz_submitted"])

        # Study notes page: add notes and build a study plan
        at.switch_page("app_pages/study_notes.py").run()
        self.assertFalse(at.exception)
        at.text_area(key="notes_editor").set_value(
            "Functions group reusable Python code using the def keyword."
        ).run()
        at.button(key="build_plan_btn").click().run()
        self.assertFalse(at.exception)
        self.assertEqual(len(at.session_state["study_plan_tasks"]), 3)


if __name__ == "__main__":
    unittest.main()
