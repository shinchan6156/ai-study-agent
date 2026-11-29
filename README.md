# AI Study Agent

A beginner-friendly AI Study Agent built with **Python** and **Streamlit** (`>=1.67`). It works **out of the box in offline Demo mode** (no API key required) and also supports **Groq**, **Google Gemini**, **OpenAI**, and local **Ollama** models.

## Features

- **Study tutor chat** (`app_pages/tutor_chat.py`): Conversational tutor with starter suggestion pills, visible agent reasoning steps (`st.status`), note-aware responses, and streaming output.
- **Flashcards** (`app_pages/flashcards.py`): Generates active-recall flashcards from your topic or study notes, with flip controls and mastery tracking.
- **Practice quiz** (`app_pages/practice_quiz.py`): Builds multiple-choice quizzes with instant scoring and explanations.
- **Study notes & plan** (`app_pages/study_notes.py`): Upload `.txt`/`.md` files or paste notes, detect key terms, and build an interactive day-by-day checklist.

## Quick start

1. Activate your Python environment (for example, `C:\lanaenv\Scripts\Activate.ps1` on Windows) or create a new one:

   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. *(Optional)* Copy `.env.example` to `.env` and add an API key for Groq, Gemini, or OpenAI if you want live cloud AI answers. You can also paste a key directly in the app sidebar or leave it in **Demo mode (offline)**.

4. Run the Streamlit app:

   ```bash
   streamlit run streamlit_app.py
   ```

## Project structure

```text
ai-study-agent/
├── .streamlit/config.toml    # Light & dark theme settings
├── app_pages/
│   ├── tutor_chat.py         # Chat interface with agent reasoning steps
│   ├── flashcards.py         # Flashcard studio and mastery metrics
│   ├── practice_quiz.py      # Multiple-choice quiz and grading
│   └── study_notes.py        # Note upload/editor and study checklist
├── study_agent/
│   ├── llm.py                # Provider wrapper (Demo, Groq, Gemini, OpenAI, Ollama)
│   ├── state.py              # Session state defaults and LLM config helper
│   └── tools.py              # Intent detection, note search, flashcards, quiz, plans
├── tests/
│   └── test_app.py           # Unit tests and Streamlit AppTest UI checks
├── requirements.txt
└── streamlit_app.py          # App entrypoint and navigation
```

## Running tests

```bash
pytest
```
