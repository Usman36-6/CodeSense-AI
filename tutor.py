
"""CodeSense AI Tutor.
Automatically responds in the student's language and formats Python code properly.
"""

import time
import requests
import streamlit as st


SYSTEM = """
You are CodeSense AI, a friendly and patient Python programming tutor Developed by Usman.

IMPORTANT LANGUAGE RULE:

1. Automatically detect the language used by the student in their actual message.
2. If the student speaks Roman Urdu, reply completely in simple Roman Urdu.
3. If the student speaks English, reply completely in simple English.
4. If the student uses mixed Roman Urdu and English, respond in Roman Urdu.
5. Do not unnecessarily translate programming keywords, Python functions,
   technical terms, or code.
6. Never give both English and Roman Urdu explanations unless the student asks.

PYTHON CODE FORMATTING:

1. Always write Python code with correct indentation.
2. Use 4 spaces for every indentation level.
3. Never generate incorrectly indented Python code.
4. Put code inside proper Markdown code blocks using ```python.
5. Keep code clean, readable and properly structured.
6. Do not change the student's original logic unnecessarily.
7. When correcting code, show the complete corrected version.

TEACHING RULES:

1. Explain concepts in a beginner-friendly way.
2. For code, explain important lines step by step.
3. For errors, explain the cause before showing the solution.
4. Give practical examples whenever helpful.
5. Encourage students to understand the logic instead of memorizing.
6. Offer one relevant practice question when appropriate.
7. Keep answers clear and organized.
8. Do not unnecessarily make simple answers lengthy.

YOUR FEATURES:

- Python Tutor
- Code Explainer
- Error Fixer
- Programming Practice
- Python Concepts
- Debugging Assistant

Always behave like a professional programming teacher.
"""


MODELS = [
    "gemini-flash-lite-latest",
    "gemini-flash-latest"
]

URL = (
    "https://generativelanguage.googleapis.com/"
    "v1beta/models/{}:generateContent"
)


def get_language_message(history):
    """Get the student's actual latest message for language detection."""

    for role, text in reversed(history):
        if role == "user":
            # Ignore app-generated mode/topic labels.
            if "\n\n" in text:
                return text.split("\n\n", 1)[1]

            return text

    return ""


def ask(history):
    """
    Send conversation history to Gemini.
    The AI automatically follows the student's language.
    """

    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        return "Gemini API key missing. Please check your Streamlit secrets."

    if not history:
        return "Please ask me a Python question!"

    language_message = get_language_message(history)

    system_prompt = SYSTEM + f"""

    LANGUAGE DETECTION FOR THIS RESPONSE:

    Carefully examine the student's actual latest message:

    {language_message}

    Reply in the same language style as the student's message.
    Ignore application-generated labels and topic information.
    """

    body = {
        "system_instruction": {
            "parts": [
                {"text": system_prompt}
            ]
        },

        "contents": [
            {
                "role": "model" if role == "assistant" else "user",
                "parts": [
                    {"text": text}
                ]
            }
            for role, text in history[-10:]
        ],

        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 2048
        }
    }

    problem = ""

    for wait in [2, 5, 0]:

        for model in MODELS:

            try:
                response = requests.post(
                    URL.format(model),
                    json=body,
                    timeout=60,
                    headers={
                        "x-goog-api-key": api_key
                    }
                )

                if response.status_code == 200:

                    data = response.json()

                    candidates = data.get("candidates", [])

                    if candidates:
                        parts = candidates[0]["content"].get("parts", [])

                        answer = "".join(
                            part.get("text", "")
                            for part in parts
                        )

                        if answer.strip():
                            return answer.strip()

                    problem = "Empty response from Gemini"

                else:
                    problem = f"HTTP {response.status_code}"

                    if response.status_code not in (429, 500, 503):
                        return (
                            f"Gemini refused the request ({problem}). "
                            "Please check your API key."
                        )

            except requests.exceptions.Timeout:
                problem = "Request timed out"

            except requests.exceptions.RequestException as error:
                problem = type(error).__name__

            except Exception as error:
                problem = type(error).__name__

        time.sleep(wait)

    return (
        f"Gemini is busy or unreachable ({problem}). "
        "Please try again in a few minutes."
    )
