# CodeSense-AI
AI-powered Python learning tutor with explanations in English and Roman Urdu, coding practice, quizzes, progress tracking and ML-based recommendations. Built with Streamlit, scikit-learn and Google Gemini.
# CodeSense AI

**A personalized Python learning tutor that helps students understand code, not just copy it.**

AI coding tools make programming faster, but students may use generated code without understanding it. CodeSense AI combines lessons, practice and code review challenges with three types of machine learning.

## Features

- AI tutor chat in simple English and Roman Urdu, with saved chat history
- Lessons, examples, coding exercises and quizzes
- "AI code review" challenges: find the bug in a short program
- Progress dashboard and adaptive activity recommendations
- Ask questions about your own PDF book
- Login with salted, hashed passwords
- Light and dark mode

## Machine learning

| Type | Method | Purpose |
|---|---|---|
| Supervised | TF-IDF + Logistic Regression | Guess the error category of student code |
| Unsupervised | K-Means | Group similar learning patterns |
| Reinforcement | Tabular Q-learning | Choose the next learning activity |

## Results

Error classification on the PyMETA test split:

| Model | Accuracy | Macro F1 |
|---|---|---|
| Logistic Regression | 0.41 | 0.37 |
| Majority baseline | 0.48 | 0.13 |

The model beats the baseline on macro F1 but **not** on accuracy, so treat its guess as a hint. Q-learning was trained and evaluated on **simulated students only**.

## Tech stack

Python, Streamlit, pandas, NumPy, scikit-learn, Matplotlib, pypdf, SQLite, Google Gemini API

## Getting started

```bash
git clone https://github.com/YOUR-USERNAME/codesense-ai.git
cd codesense-ai
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
python -m pip install -r requirements.txt
```
Train the models once, then start the app:

```bash
python train.py
python -m streamlit run app.py
```

## Privacy and limitations

- Use a nickname. Do not enter real names, university IDs or other personal data.
- Chat messages and book excerpts are sent to Google Gemini.
- Exercise code runs on the host computer without a sandbox. **Do not deploy publicly with code execution enabled.**
- Local files and SQLite databases store accounts, chats and progress.
- Lessons are short introductions, and a small student sample cannot establish general learning patterns.

