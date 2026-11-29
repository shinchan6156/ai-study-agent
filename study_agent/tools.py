"""Study Agent tools: intent planning, note search, flashcards, quizzes, and study plans.

Every tool supports both:
1. Live AI generation (when an API key or Ollama is configured).
2. Offline Demo mode (works immediately using clean Python text parsing & study templates).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass

from study_agent.llm import LLMConfig, generate_text

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "do",
    "for", "from", "has", "have", "how", "if", "in", "into", "is", "it",
    "its", "may", "more", "most", "not", "of", "on", "or", "our", "out",
    "so", "some", "such", "than", "that", "the", "their", "them", "then",
    "there", "these", "they", "this", "to", "up", "use", "used", "using",
    "was", "we", "were", "what", "when", "where", "which", "who", "why",
    "will", "with", "you", "your",
}


@dataclass
class AgentPlan:
    """Represents what the Study Agent decided to do before answering."""

    intent: str
    tool_label: str
    matched_notes: list[str]


def detect_intent(question: str) -> str:
    """Classify the student's message into a beginner-friendly study intent."""
    lowered = question.lower()
    if any(word in lowered for word in ("quiz", "test me", "mcq", "practice question")):
        return "practice_quiz"
    if any(word in lowered for word in ("flashcard", "flash card", "memory card")):
        return "flashcards"
    if any(word in lowered for word in ("study plan", "schedule", "roadmap", "checklist")):
        return "study_plan"
    if any(word in lowered for word in ("summarize", "summary", "key point", "tl;dr")):
        return "summarize"
    return "explain"


def search_notes(notes: str, query: str, max_snippets: int = 3) -> list[str]:
    """Find the most relevant sentences or lines in the user's study notes."""
    if not notes.strip():
        return []

    query_words = {
        word for word in re.findall(r"[a-zA-Z0-9]+", query.lower())
        if len(word) > 2 and word not in STOPWORDS
    }
    chunks = [
        chunk.strip()
        for chunk in re.split(r"(?<=[.!?])\s+|\n+", notes.strip())
        if len(chunk.strip()) >= 15
    ]
    if not chunks:
        return []

    scored: list[tuple[int, int, str]] = []
    for idx, chunk in enumerate(chunks):
        chunk_words = set(re.findall(r"[a-zA-Z0-9]+", chunk.lower()))
        overlap = len(query_words & chunk_words)
        if overlap > 0 or not query_words:
            scored.append((overlap, -idx, chunk))

    scored.sort(reverse=True)
    return [item[2] for item in scored[:max_snippets]]


def extract_key_terms(notes: str, limit: int = 8) -> list[str]:
    """Extract frequent meaningful terms from pasted or uploaded notes."""
    words = [
        word for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{2,}", notes)
        if word.lower() not in STOPWORDS
    ]
    counts = Counter(word.lower() for word in words)
    return [term for term, _ in counts.most_common(limit)]


def plan_study_step(question: str, notes: str) -> AgentPlan:
    """Inspect the question and available notes to decide which agent step to run."""
    intent = detect_intent(question)
    intent_labels = {
        "explain": "Concept explanation",
        "summarize": "Notes summary",
        "practice_quiz": "Mini practice check",
        "flashcards": "Key Q&A cards",
        "study_plan": "Structured study plan",
    }
    matched_notes = search_notes(notes, question)
    return AgentPlan(
        intent=intent,
        tool_label=intent_labels[intent],
        matched_notes=matched_notes,
    )


def build_tutor_system_prompt(topic: str, level: str, matched_notes: list[str]) -> str:
    """Build a clear, encouraging system prompt for the Study Tutor."""
    notes_block = ""
    if matched_notes:
        joined = "\n".join(f"- {snippet}" for snippet in matched_notes)
        notes_block = f"\nRelevant excerpts from the student's study notes:\n{joined}\n"

    return (
        "You are a warm, patient, beginner-friendly AI Study Agent.\n"
        f"Current study topic: {topic or 'General studying'}\n"
        f"Student level: {level}\n"
        f"{notes_block}\n"
        "Guidelines:\n"
        "1. Explain ideas step by step using plain language and a concrete everyday analogy.\n"
        "2. Keep paragraphs short and use bullet points when listing steps.\n"
        "3. When helpful, end with one gentle check-for-understanding question.\n"
        "4. If the student's notes are provided above, ground your explanation in them."
    )


def build_demo_tutor_reply(
    question: str,
    topic: str,
    level: str,
    plan: AgentPlan,
) -> str:
    """Generate a helpful offline response when running in Demo mode."""
    active_topic = topic.strip() or "your topic"
    notes_section = ""
    if plan.matched_notes:
        snippets = "\n".join(f"- {s}" for s in plan.matched_notes)
        notes_section = f"\n\n**From your study notes:**\n{snippets}"

    if plan.intent == "summarize":
        if plan.matched_notes:
            return (
                f"Here is a **{level.lower()}** summary based on your notes on **{active_topic}**:"
                f"{notes_section}\n\n"
                "**Next step:** Try turning these points into flashcards on the **Flashcards** page "
                "to test your recall!"
            )
        return (
            f"I can summarize **{active_topic}** as soon as you paste or upload notes in **Study notes**, "
            "or ask me about a specific sub-topic here!\n\n"
            "*Tip: Add a Groq, Gemini, OpenAI, or local Ollama model in the sidebar for open-ended AI answers.*"
        )

    if plan.intent == "practice_quiz":
        return (
            f"Let's do a quick **{level.lower()}** check on **{active_topic}**!{notes_section}\n\n"
            f"1. **Quick question:** In your own words, what problem does `{active_topic}` solve or what is its main idea?\n"
            "2. **Try it out:** Open the **Practice quiz** page in the sidebar for a graded multiple-choice quiz."
        )

    if plan.intent == "flashcards":
        return (
            f"Great idea! Active recall with flashcards is one of the fastest ways to learn **{active_topic}**."
            f"{notes_section}\n\n"
            "Open the **Flashcards** page in the sidebar to generate and flip through interactive study cards."
        )

    if plan.intent == "study_plan":
        return (
            f"Here is a simple 3-step study loop for **{active_topic}** ({level}):\n\n"
            f"1. **Understand the core idea:** Break `{question.strip()}` into 2–3 small pieces.\n"
            "2. **Practice actively:** Explain each piece out loud without looking at your notes.\n"
            "3. **Test yourself:** Use the **Flashcards** and **Practice quiz** pages to lock it in."
            f"{notes_section}"
        )

    return (
        f"Here is a **{level.lower()}** way to think about **{question.strip()}** (Topic: `{active_topic}`):\n\n"
        f"- **Big picture:** Start by asking *why* this concept exists and what input goes in vs. what comes out.\n"
        f"- **Step-by-step:** Break the idea into smaller rules, test one tiny example by hand, and check what changes.\n"
        f"- **Memory hook:** Connect `{active_topic}` to something familiar from everyday life."
        f"{notes_section}\n\n"
        "**Check yourself:** How would you explain this back to a friend in one sentence?\n\n"
        "*(Running in offline Demo mode — connect Groq, Gemini, OpenAI, or Ollama in the sidebar for full custom AI answers.)*"
    )


def _extract_json_block(raw_text: str) -> object:
    """Parse JSON from an LLM reply, stripping optional Markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(.*?)```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    return json.loads(cleaned)


def _demo_flashcards(topic: str, notes: str, count: int) -> list[dict[str, str]]:
    """Create beginner-friendly fallback flashcards from notes or topic templates."""
    cards: list[dict[str, str]] = []
    sentences = [
        line.strip()
        for line in re.split(r"(?<=[.!?])\s+|\n+", notes.strip())
        if len(line.strip()) >= 20
    ]
    terms = extract_key_terms(notes, limit=count)

    for idx, term in enumerate(terms[:count]):
        matching = next((s for s in sentences if term.lower() in s.lower()), "")
        if matching:
            cards.append(
                {
                    "question": f"What do your notes say about '{term}'?",
                    "answer": matching,
                    "hint": f"Look for how '{term}' connects to {topic or 'the main topic'}.",
                }
            )
        if len(cards) >= count:
            return cards

    active_topic = topic.strip() or "this topic"
    templates = [
        (
            f"What is the main purpose of {active_topic}?",
            f"{active_topic} helps solve a core problem by organizing concepts or steps clearly.",
            "Think about the 'why' before the details.",
        ),
        (
            f"What are the key building blocks of {active_topic}?",
            f"Identify the main inputs, core process, and final outcome when studying {active_topic}.",
            "Break it into 3 parts: input -> process -> output.",
        ),
        (
            f"What is a common beginner mistake in {active_topic}?",
            f"Memorizing definitions without practicing a concrete example of {active_topic}.",
            "Always pair a rule with a small example.",
        ),
        (
            f"How can you test your understanding of {active_topic}?",
            f"Explain {active_topic} in plain English without looking at your notes, then take a short quiz.",
            "Try the Feynman technique!",
        ),
        (
            f"Why does {active_topic} matter in practice?",
            f"Understanding {active_topic} makes harder follow-up topics much easier to learn.",
            "Connect it to a real-world use case.",
        ),
        (
            f"How would you summarize {active_topic} in one sentence?",
            f"{active_topic} is a foundational concept you master best through active recall and examples.",
            "Keep it short and clear.",
        ),
        (
            f"What should you review if {active_topic} feels confusing?",
            "Step back to the simplest definition and work through one tiny example step by step.",
            "Shrink the problem size.",
        ),
        (
            f"What comes next after mastering {active_topic}?",
            f"Apply {active_topic} to mixed practice problems and spaced repetition reviews.",
            "Practice beats passive rereading.",
        ),
    ]
    for q, a, hint in templates:
        if len(cards) >= count:
            break
        cards.append({"question": q, "answer": a, "hint": hint})
    return cards[:count]


def generate_flashcards(
    config: LLMConfig,
    topic: str,
    level: str,
    notes: str = "",
    count: int = 5,
) -> list[dict[str, str]]:
    """Generate a list of flashcard dicts with 'question', 'answer', and 'hint'."""
    if config.provider == "Demo mode (offline)":
        return _demo_flashcards(topic, notes, count)

    source_text = notes.strip()[:3500]
    prompt = (
        f"Create exactly {count} beginner-friendly study flashcards for a {level} student.\n"
        f"Topic: {topic or 'General study notes'}\n"
        + (f"Study notes:\n{source_text}\n\n" if source_text else "\n")
        + "Return ONLY a valid JSON array where each item has keys: "
        '"question", "answer", and "hint". Keep answers concise (1-3 sentences).'
    )
    raw = generate_text(
        config,
        system_prompt="You are a helpful study flashcard generator. Always output valid JSON.",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    parsed = _extract_json_block(raw)
    if not isinstance(parsed, list):
        raise ValueError("Expected a JSON list of flashcards.")

    cleaned: list[dict[str, str]] = []
    for item in parsed[:count]:
        if isinstance(item, dict) and item.get("question") and item.get("answer"):
            cleaned.append(
                {
                    "question": str(item["question"]).strip(),
                    "answer": str(item["answer"]).strip(),
                    "hint": str(item.get("hint", "Think back to the core definition.")).strip(),
                }
            )
    if not cleaned:
        raise ValueError("No valid flashcards were returned.")
    return cleaned


def _demo_quiz(topic: str, notes: str, count: int) -> list[dict[str, object]]:
    """Create fallback multiple-choice questions for offline Demo mode."""
    active_topic = topic.strip() or "your study topic"
    terms = extract_key_terms(notes, limit=4)
    term_note = (
        f"Your notes highlight '{terms[0]}' as a recurring term."
        if terms
        else f"Active recall strengthens memory of {active_topic}."
    )

    bank: list[dict[str, object]] = [
        {
            "question": f"What is the best first step when learning {active_topic} as a beginner?",
            "options": [
                "Memorize every advanced edge case before understanding the main idea",
                "Understand the core purpose and walk through one simple example",
                "Skip examples and only highlight the textbook",
                "Avoid testing yourself until exam day",
            ],
            "answer": "Understand the core purpose and walk through one simple example",
            "explanation": "Starting with the big picture and a small concrete example builds intuition fast.",
        },
        {
            "question": f"Which study habit helps you retain {active_topic} longest?",
            "options": [
                "Rereading the same page five times in a row",
                "Active recall with flashcards and short practice quizzes",
                "Studying only the night before a test",
                "Copying notes word for word without pausing",
            ],
            "answer": "Active recall with flashcards and short practice quizzes",
            "explanation": "Retrieving answers from memory strengthens neural pathways far better than passive rereading.",
        },
        {
            "question": f"If you get stuck on a concept in {active_topic}, what should you check?",
            "options": [
                "Whether you can break the concept into smaller steps and check a simple case",
                "Nothing — skip the whole subject",
                "Only memorize the final formula without units or meaning",
                "Guess randomly without reviewing feedback",
            ],
            "answer": "Whether you can break the concept into smaller steps and check a simple case",
            "explanation": "Decomposing a problem into tiny steps immediately reveals which piece needs review.",
        },
        {
            "question": f"Why is teaching {active_topic} in plain words (the Feynman technique) useful?",
            "options": [
                "It quickly shows which parts you truly understand vs. where gaps remain",
                "It replaces the need to ever check your notes",
                "It only works for history classes",
                "It avoids using any examples",
            ],
            "answer": "It quickly shows which parts you truly understand vs. where gaps remain",
            "explanation": f"When you explain simply, vague spots stand out right away. {term_note}",
        },
        {
            "question": f"What should you do right after finishing a practice quiz on {active_topic}?",
            "options": [
                "Close the page without checking missed questions",
                "Review the explanations for missed questions and re-test later",
                "Delete all your notes",
                "Only focus on questions you already got right",
            ],
            "answer": "Review the explanations for missed questions and re-test later",
            "explanation": "Mistakes pinpoint the exact concepts worth reviewing during your next study session.",
        },
    ]
    return bank[:count]


def generate_quiz(
    config: LLMConfig,
    topic: str,
    level: str,
    notes: str = "",
    count: int = 3,
) -> list[dict[str, object]]:
    """Generate multiple-choice quiz questions with options, answer, and explanation."""
    if config.provider == "Demo mode (offline)":
        return _demo_quiz(topic, notes, count)

    source_text = notes.strip()[:3500]
    prompt = (
        f"Create exactly {count} multiple-choice questions for a {level} student.\n"
        f"Topic: {topic or 'General study notes'}\n"
        + (f"Study notes:\n{source_text}\n\n" if source_text else "\n")
        + "Return ONLY a valid JSON array where each item has:\n"
        '- "question": string\n'
        '- "options": array of 4 distinct answer strings\n'
        '- "answer": string matching one of the 4 options exactly\n'
        '- "explanation": short 1-2 sentence explanation'
    )
    raw = generate_text(
        config,
        system_prompt="You are a careful quiz writer. Always output valid JSON.",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    parsed = _extract_json_block(raw)
    if not isinstance(parsed, list):
        raise ValueError("Expected a JSON list of quiz questions.")

    cleaned: list[dict[str, object]] = []
    for item in parsed[:count]:
        if not isinstance(item, dict):
            continue
        options = [str(opt).strip() for opt in item.get("options", []) if str(opt).strip()]
        answer = str(item.get("answer", "")).strip()
        if item.get("question") and len(options) >= 2 and answer in options:
            cleaned.append(
                {
                    "question": str(item["question"]).strip(),
                    "options": options,
                    "answer": answer,
                    "explanation": str(item.get("explanation", "Review your notes on this point.")).strip(),
                }
            )
    if not cleaned:
        raise ValueError("No valid quiz questions were returned.")
    return cleaned


def generate_study_plan(
    config: LLMConfig,
    topic: str,
    goal: str,
    days: int,
    notes: str = "",
) -> list[str]:
    """Generate a day-by-day study checklist."""
    active_topic = topic.strip() or "your subject"
    if config.provider == "Demo mode (offline)":
        terms = extract_key_terms(notes, limit=days)
        tasks: list[str] = []
        for day in range(1, days + 1):
            if day == 1:
                tasks.append(f"Day 1: Read core overview of {active_topic} and list 3 key questions.")
            elif day == days:
                tasks.append(
                    f"Day {day}: Take a timed practice quiz on {active_topic} and review missed items ({goal})."
                )
            elif day - 2 < len(terms):
                tasks.append(
                    f"Day {day}: Deep dive into '{terms[day - 2]}' with examples and 5 flashcards."
                )
            else:
                tasks.append(
                    f"Day {day}: Practice active recall and explain {active_topic} step by step."
                )
        return tasks

    source_text = notes.strip()[:2500]
    prompt = (
        f"Create a concise {days}-day study plan for '{active_topic}'.\n"
        f"Student goal: {goal or 'Build solid understanding'}\n"
        + (f"Notes context:\n{source_text}\n\n" if source_text else "\n")
        + f"Return ONLY a JSON array of exactly {days} short actionable strings, starting with 'Day 1: ...'."
    )
    raw = generate_text(
        config,
        system_prompt="You are a practical study coach. Always output valid JSON.",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    parsed = _extract_json_block(raw)
    if not isinstance(parsed, list):
        raise ValueError("Expected a JSON list of study plan steps.")
    tasks = [str(step).strip() for step in parsed if str(step).strip()]
    if not tasks:
        raise ValueError("No study plan steps were returned.")
    return tasks[:days]
