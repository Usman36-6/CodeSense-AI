
"""Dynamic AI Quiz system for CodeSense AI."""

import hashlib
import json
import os
import re
import sqlite3
import uuid

import requests
import streamlit as st

from tutor import MODELS, URL


DB_PATH = os.path.join("data", "quizzes.db")


def database():
    """Create quiz database and tables when needed."""
    os.makedirs("data", exist_ok=True)

    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS seen_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student TEXT NOT NULL,
                topic TEXT NOT NULL,
                question_hash TEXT NOT NULL,
                question TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(student, topic, question_hash)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quiz_id TEXT NOT NULL,
                student TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                details TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


def question_hash(question):
    """Create a normalized hash to identify repeated questions."""
    normalized = re.sub(r"\s+", " ", question.strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def previous_questions(student, topic, limit=40):
    """Get questions already shown to this student for this topic."""
    database()

    with sqlite3.connect(DB_PATH) as db:
        rows = db.execute(
            """
            SELECT question
            FROM seen_questions
            WHERE student = ? AND topic = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (str(student), topic, limit)
        ).fetchall()

    return [row[0] for row in rows]


def remember_questions(student, topic, questions):
    """Save generated questions to prevent future repeats."""
    database()

    with sqlite3.connect(DB_PATH) as db:
        for item in questions:
            db.execute(
                """
                INSERT OR IGNORE INTO seen_questions
                (student, topic, question_hash, question)
                VALUES (?, ?, ?, ?)
                """,
                (
                    str(student),
                    topic,
                    question_hash(item["question"]),
                    item["question"]
                )
            )


def clean_json_response(text):
    """Remove optional Markdown fences from Gemini's JSON response."""
    text = text.strip()

    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    return json.loads(text)


def validate_questions(data, count):
    """Validate Gemini's generated MCQs."""
    if not isinstance(data, list) or len(data) != count:
        raise ValueError("Gemini did not generate the required number of questions.")

    cleaned = []
    seen_in_batch = set()

    for item in data:
        if not isinstance(item, dict):
            raise ValueError("Invalid question format.")

        question = str(item.get("question", "")).strip()
        options = item.get("options", [])
        answer = str(item.get("answer", "")).strip()
        explanation = str(item.get("explanation", "")).strip()

        if not question or not isinstance(options, list) or len(options) != 4:
            raise ValueError("A question has missing or invalid options.")

        options = [str(option).strip() for option in options]

        if any(not option for option in options):
            raise ValueError("An option is empty.")

        if len(set(options)) != 4:
            raise ValueError("A question contains duplicate options.")

        if answer not in options:
            raise ValueError("Correct answer does not match any option.")

        if not explanation:
            raise ValueError("Question explanation is missing.")

        hashed = question_hash(question)

        if hashed in seen_in_batch:
            raise ValueError("Gemini generated a duplicate question.")

        seen_in_batch.add(hashed)

        cleaned.append({
            "question": question,
            "options": options,
            "answer": answer,
            "explanation": explanation
        })

    return cleaned


def generate_quiz(student, topic, difficulty="easy", count=5):
    """Generate a fresh quiz using the same Gemini configuration as tutor.py."""
    database()

    old_questions = previous_questions(student, topic)

    avoid_text = "\n".join(
        f"- {question}" for question in old_questions
    ) or "No previous questions."

    prompt = f"""
You are an expert Python programming teacher.

Create exactly {count} multiple-choice questions.

Topic: {topic}
Difficulty: {difficulty}

Rules:
1. Questions must test understanding, not just memorization.
2. Every question must have exactly four different options.
3. Only one option must be correct.
4. Include a clear, short explanation of the correct answer.
5. Use simple English.
6. Make questions different from the previous questions below.
7. Do not repeat or lightly reword any previous question.
8. Return ONLY valid JSON. Do not add Markdown or extra text.

Previously used questions:
{avoid_text}

Required JSON format:
[
  {{
    "question": "Question text",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "answer": "Exact correct option text",
    "explanation": "Why this answer is correct"
  }}
]
"""

    body = {
        "contents": [{
            "role": "user",
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.9,
            "maxOutputTokens": 4096,
            "responseMimeType": "application/json"
        }
    }

    last_error = "Gemini could not generate a quiz."

    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        return {
            "ok": False,
            "error": "Gemini API key missing. Check your Streamlit secrets."
        }

    for model in MODELS:
        try:
            response = requests.post(
                URL.format(model),
                json=body,
                timeout=60,
                headers={"x-goog-api-key": api_key}
            )

            if response.status_code != 200:
                last_error = f"Gemini HTTP error: {response.status_code}"
                continue

            data = response.json()
            candidates = data.get("candidates", [])

            if not candidates:
                last_error = "Gemini returned an empty response."
                continue

            parts = candidates[0]["content"].get("parts", [])
            raw_text = "".join(
                part.get("text", "") for part in parts
            )

            generated = clean_json_response(raw_text)
            questions = validate_questions(generated, count)

            # Filter questions that this student has already received.
            old_hashes = {
                question_hash(question)
                for question in old_questions
            }

            if any(
                question_hash(item["question"]) in old_hashes
                for item in questions
            ):
                last_error = "Gemini repeated a previous question. Please generate again."
                continue

            remember_questions(student, topic, questions)

            return {
                "ok": True,
                "quiz_id": str(uuid.uuid4()),
                "questions": questions
            }

        except (ValueError, KeyError, TypeError, requests.exceptions.RequestException) as error:
            last_error = str(error)

        except Exception as error:
            last_error = type(error).__name__

    return {
        "ok": False,
        "error": last_error
    }


def save_quiz_attempt(student, topic, difficulty, quiz_id, questions, answers):
    """Save quiz score and answer details."""
    score = 0
    details = []

    for index, item in enumerate(questions):
        selected = answers[index]
        correct = selected == item["answer"]

        if correct:
            score += 1

        details.append({
            "question": item["question"],
            "selected": selected,
            "correct_answer": item["answer"],
            "is_correct": correct,
            "explanation": item["explanation"]
        })

    database()

    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """
            INSERT INTO quiz_attempts
            (quiz_id, student, topic, difficulty, score, total, details)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                quiz_id,
                str(student),
                topic,
                difficulty,
                score,
                len(questions),
                json.dumps(details)
            )
        )

    return {
        "score": score,
        "total": len(questions),
        "details": details
    }
