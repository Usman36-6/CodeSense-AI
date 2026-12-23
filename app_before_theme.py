
"""CodeSense AI. Run with: streamlit run app.py"""

import json
import os
import subprocess
import sys
import time

import joblib
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import auth
import book
import history
import ml
import quiz as dynamic_quiz

from content import LESSONS
from tutor import ask


LOG = "data/attempts.csv"

COLS = [
    "student",
    "topic",
    "kind",
    "success",
    "hints",
    "seconds"
]


# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="CodeSense AI",
    page_icon="logo.png" if os.path.exists("logo.png") else "🐍",
    layout="wide"
)


os.makedirs("data", exist_ok=True)


# ==========================================
# ORIGINAL UI STYLING
# ==========================================

st.markdown(
    """
    <style>

    .block-container {
        max-width: 900px;
        padding-top: 3rem;
    }

    .stButton button {
        border-radius: 12px;
        min-height: 3rem;
    }

    [data-testid="stChatMessage"],
    [data-testid="stMetric"] {
        border: 1px solid rgba(128,128,128,.25);
        border-radius: 14px;
        padding: 12px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ==========================================
# SESSION STATE
# ==========================================

ss = st.session_state

ss.sid = auth.require_login()

ss.setdefault("chat", [])
ss.setdefault("start", time.time())


# ==========================================
# EXISTING DATA FUNCTIONS
# ==========================================

def read_log():

    return (
        pd.read_csv(LOG, dtype={"student": str})
        if os.path.exists(LOG)
        else pd.DataFrame(columns=COLS)
    )


def load_q():

    return (
        json.load(open("models/q.json"))
        if os.path.exists("models/q.json")
        else {}
    )


def current_state(topic):

    d = read_log()

    d = d[
        (d.student == ss.sid) &
        (d.topic == topic)
    ]

    mastery = d.success.tail(5).mean() if len(d) else 0

    return ml.state(
        topic,
        mastery,
        len(d) and d.success.iloc[-1],
        len(d)
    )


def record(topic, kind, ok, hints=0):

    before = current_state(topic)

    row = [
        ss.sid,
        topic,
        kind,
        int(ok),
        int(hints),
        round(time.time() - ss.start)
    ]

    pd.DataFrame(
        [row],
        columns=COLS
    ).to_csv(
        LOG,
        mode="a",
        index=False,
        header=not os.path.exists(LOG)
    )

    ss.start = time.time()

    if "action" in ss:

        q = load_q()

        ml.q_update(
            q,
            before,
            ss.action,
            ml.reward(ok, hints),
            current_state(topic)
        )

        os.makedirs("models", exist_ok=True)

        json.dump(
            q,
            open("models/q.json", "w")
        )


# ==========================================
# EXISTING CODE RUNNER
# ==========================================

def run_code(code):
    """Runs code on YOUR computer. Do not host this publicly."""

    try:

        p = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=5
        )

        return p.stdout.strip(), p.stderr.strip()

    except subprocess.TimeoutExpired:

        return "", "TimeoutError: possible infinite loop"


# ==========================================
# SIDEBAR
# ==========================================

with st.sidebar:

    if os.path.exists("logo.png"):

        st.image("logo.png", width=80)
        st.title("CodeSense AI")

    else:

        st.title("🐍 CodeSense AI")


    theme = (
        "dark"
        if st.toggle("🌙 Dark mode", value=True)
        else "light"
    )

    if st.get_option("theme.base") != theme:

        st._config.set_option("theme.base", theme)
        st.rerun()


    # Added Quiz option. Existing menu items preserved.
    page = st.radio(
        "Menu",
        [
            "💬 Chat",
            "📘 Learn",
            "📝 Quiz",
            "📊 Dashboard",
            "🧪 Model Results", "📚 My Book"
        ]
    )


    topic = st.selectbox(
        "Concept",
        list(LESSONS)
    )


    st.caption(f"👤 Logged in as {ss.sid}")


    if st.button("Log out"):

        ss.clear()
        st.rerun()


    history.sidebar(ss.sid)


x = LESSONS[topic]


# ==========================================
# CHAT PAGE
# ==========================================

if page == "💬 Chat":

    st.header("Ask your Python tutor")

    for role, text in ss.chat:

        st.chat_message(role).markdown(text)


    starter = None

    if not ss.chat:

        st.markdown("#### 👋 What do you want to learn today?")

        ideas = [
            f"Explain {topic} simply",
            f"Show an example of {topic}",
            f"Quiz me on {topic}"
        ]

        for col, idea in zip(st.columns(3), ideas):

            if col.button(idea, width="stretch"):

                starter = idea


    mode = st.radio(
        "Help me with",
        [
            "Ask anything",
            "Explain line by line",
            "Fix my error",
            "Give practice questions"
        ],
        horizontal=True
    )


    msg = st.chat_input(
        "Type a question or paste code..."
    )

    msg = msg or starter


    if msg:

        ss.chat.append(
            (
                "user",
                f"{mode} (topic: {topic}):\n\n{msg}"
            )
        )

        st.chat_message("user").text(msg)

        with st.spinner("Thinking..."):

            ss.chat.append(
                ("assistant", ask(ss.chat))
            )

            history.save(ss.sid)

        st.rerun()


# ==========================================
# LEARN PAGE
# ==========================================

elif page == "📘 Learn":

    st.header(topic)

    q = load_q()
    s = current_state(topic)


    if ss.get("for_topic") != (topic, s):

        ss.for_topic = (topic, s)

        ss.action = ml.choose(
            q,
            s,
            epsilon=0.1
        )


    done = read_log()

    done = done[
        (done.student == ss.sid) &
        (done.topic == topic)
    ]


    score = (
        float(done.success.tail(5).mean())
        if len(done)
        else 0.0
    )


    st.progress(
        score,
        text=f"Recent success: {score:.0%} ({len(done)} attempts)"
    )


    st.info(
        f"Recommended next: **{ml.ACTIONS[ss.action]}**"
    )


    t1, t2, t3, t4 = st.tabs(
        [
            "Understand & Observe",
            "Practice",
            "Evaluate",
            "AI code review"
        ]
    )


    with t1:

        st.write(x["explain"])
        st.caption(x["urdu"])

        st.code(x["example"])

        st.write(x["steps"])


    with t2:

        level = st.radio(
            "Level",
            ["easy", "hard"],
            index=int(ss.action in (3, 4)),
            horizontal=True
        )


        question, expected = x[level]

        st.write(question)


        code = st.text_area(
            "Your code",
            key=topic + level,
            height=160
        )


        hint = st.checkbox(
            "Show hint",
            key="h" + topic + level
        )


        if hint:

            st.write("Start from this example:")

            st.code(x["example"])


        if st.button("Run and check") and code.strip():

            out, err = run_code(code)

            ok = not err and out == expected

            st.code(
                err or out or "(no output)"
            )


            if ok:

                st.success("Correct!")

            else:

                st.error(
                    f"Expected output:\n{expected}"
                )


            if err and os.path.exists("models/classifier.joblib"):

                guess = joblib.load(
                    "models/classifier.joblib"
                ).predict([code])[0]

                st.warning(
                    f"Likely error type (model guess, may be wrong): {guess}"
                )


            record(
                topic,
                "code",
                ok,
                hint
            )


    with t3:

        pick = st.radio(
            x["quiz"],
            x["options"],
            index=None,
            key="q" + topic
        )


        if st.button("Submit answer") and pick:

            ok = pick == x["answer"]


            if ok:

                st.success("Correct!")

            else:

                st.error("Not yet. Read the lesson again.")


            record(
                topic,
                "quiz",
                ok
            )


    with t4:

        st.write(
            "An AI wrote this code. Which line has the mistake?"
        )


        st.code(
            x["buggy"],
            line_numbers=True
        )


        n = st.number_input(
            "Line number",
            1,
            30,
            key="n" + topic
        )


        reason = st.text_input(
            "Explain why",
            key="r" + topic
        )


        if st.button("Check review") and reason:

            ok = n == x["bad_line"]


            if ok:

                st.success("Right line!")

                st.write(
                    "Compare your reason with: " + x["why"]
                )

            else:

                st.error("Look again.")


            record(
                topic,
                "review",
                ok
            )


# ==========================================
# DYNAMIC AI QUIZ PAGE
# ==========================================

elif page == "📝 Quiz":

    st.header("AI Generated Quiz")

    st.caption(
        "Test your Python knowledge with fresh questions generated by Gemini."
    )


    # Difficulty selection
    difficulty = st.radio(
        "Select difficulty",
        ["easy", "medium", "hard"],
        horizontal=True,
        key="dynamic_quiz_difficulty"
    )


    # Reset quiz when topic changes
    if ss.get("current_dynamic_quiz_topic") != topic:

        ss.current_dynamic_quiz = None

        ss.dynamic_quiz_result = None

        ss.current_dynamic_quiz_topic = topic


    # Generate new quiz
    if st.button(
        "Generate new quiz",
        type="primary"
    ):

        with st.spinner(
            "CodeSense-AI is preparing your questions..."
        ):

            result = dynamic_quiz.generate_quiz(
                student=ss.sid,
                topic=topic,
                difficulty=difficulty,
                count=5
            )


        if result["ok"]:

            ss.current_dynamic_quiz = result

            ss.current_dynamic_quiz_topic = topic

            ss.current_dynamic_quiz_difficulty = difficulty

            ss.dynamic_quiz_result = None

            st.rerun()

        else:

            st.error(result["error"])


    # Display current quiz
    current_quiz = ss.get(
        "current_dynamic_quiz"
    )


    if (
        current_quiz
        and ss.get("current_dynamic_quiz_topic") == topic
    ):

        questions = current_quiz["questions"]

        quiz_id = current_quiz["quiz_id"]


        # ==================================
        # QUIZ QUESTIONS
        # ==================================

        if ss.get("dynamic_quiz_result") is None:

            st.divider()

            st.write(f"**Topic:** {topic}")

            st.write(
                f"**Difficulty:** {ss.current_dynamic_quiz_difficulty}"
            )

            st.write(
                f"**Total questions:** {len(questions)}"
            )


            for i, item in enumerate(questions):

                st.markdown(
                    f"### Question {i + 1}"
                )

                st.write(
                    item["question"]
                )


                st.radio(
                    "Choose your answer:",
                    item["options"],
                    index=None,
                    key=f"dynamic_answer_{quiz_id}_{i}"
                )


            # ==================================
            # SUBMIT QUIZ
            # ==================================

            if st.button(
                "Submit quiz",
                type="primary"
            ):

                answers = [
                    ss.get(
                        f"dynamic_answer_{quiz_id}_{i}"
                    )
                    for i in range(len(questions))
                ]


                if any(
                    answer is None
                    for answer in answers
                ):

                    st.warning(
                        "Please answer all questions before submitting."
                    )

                else:

                    ss.dynamic_quiz_result = (
                        dynamic_quiz.save_quiz_attempt(
                            student=ss.sid,
                            topic=topic,
                            difficulty=ss.current_dynamic_quiz_difficulty,
                            quiz_id=quiz_id,
                            questions=questions,
                            answers=answers
                        )
                    )

                    st.rerun()


        # ==================================
        # QUIZ RESULTS
        # ==================================

        else:

            result = ss.dynamic_quiz_result

            st.divider()

            st.subheader("Your quiz result")


            st.metric(
                "Your score",
                f"{result['score']} / {result['total']}"
            )


            st.progress(
                result["score"] / result["total"],
                text=(
                    f"Accuracy: "
                    f"{result['score'] / result['total']:.0%}"
                )
            )


            if result["score"] == result["total"]:

                st.success(
                    "Excellent! All answers are correct."
                )

            elif result["score"] >= 3:

                st.success(
                    "Good work! Keep practising."
                )

            else:

                st.info(
                    "Keep learning. Review the explanations below."
                )


            st.subheader("Answer review")


            for i, detail in enumerate(result["details"]):

                st.markdown(
                    f"**Question {i + 1}: {detail['question']}**"
                )


                if detail["is_correct"]:

                    st.success(
                        f"Correct: {detail['correct_answer']}"
                    )

                else:

                    st.error(
                        f"Your answer: {detail['selected']}"
                    )

                    st.info(
                        f"Correct answer: {detail['correct_answer']}"
                    )


                st.caption(
                    f"Explanation: {detail['explanation']}"
                )


# ==========================================
# MODEL RESULTS PAGE
# ==========================================

elif page == "📚 My Book":
    book.page()

elif page == "🧪 Model Results":

    st.header("Model results")


    if os.path.exists("models/report.json"):

        report = json.load(
            open("models/report.json")
        )


        st.subheader(
            "Error classification (real code from PyMETA)"
        )


        supervised_metrics = {

            name: values

            for name, values in report["supervised"].items()

            if isinstance(values, dict)

            and "accuracy" in values

            and "macro_f1" in values
        }


        st.dataframe(
            pd.DataFrame(
                supervised_metrics
            ).T.round(2)
        )


        st.subheader(
            "Adaptive tutor (simulated students only)"
        )


        st.dataframe(
            pd.DataFrame(
                report["reinforcement_simulated"]
            ).T.round(2)
        )


        if os.path.exists("models/confusion.png"):

            st.subheader("Confusion matrix")

            st.image(
                "models/confusion.png"
            )


    else:

        st.info(
            "Run python train.py first."
        )


# ==========================================
# DASHBOARD PAGE
# ==========================================

else:

    st.header("Progress dashboard")

    log = read_log()

    mine = log[
        log.student == ss.sid
    ]


    if mine.empty:

        st.info(
            "Complete an activity to see your progress."
        )


    else:

        mastery = mine.groupby(
            "topic"
        ).success.mean()


        a, b, c = st.columns(3)


        a.metric(
            "Attempts",
            len(mine)
        )


        b.metric(
            "Success rate",
            f"{mine.success.mean():.0%}"
        )


        c.metric(
            "Concepts tried",
            mine.topic.nunique()
        )


        st.subheader(
            "Concept mastery"
        )


        st.bar_chart(
            mastery,
            horizontal=True
        )


        weak = [
            t
            for t in mine.topic.unique()
            if mastery[t] < .6
        ]


        st.subheader(
            "Recommended for you"
        )


        q = load_q()


        for t in weak:

            s = current_state(t)

            activity = (
                ml.ACTIONS[ml.choose(q, s)]
                if s in q
                else "example"
            )


            st.warning(
                f"**{t}**: try the {activity}"
            )


        if not weak:

            st.success(
                "No weak concepts yet. Try a new one!"
            )


    # ==================================
    # EXISTING K-MEANS ANALYSIS
    # ==================================

    st.subheader(
        "Learning patterns (K-Means, all students)"
    )


    table = (
        ml.student_features(log)
        if len(log)
        else pd.DataFrame()
    )


    result = (
        ml.cluster(table)
        if len(table) >= 3
        else None
    )


    if result:

        score, labels = result

        table["cluster"] = labels


        st.write(
            f"Silhouette score: {score:.2f}"
        )


        st.write(
            "Cluster sizes",
            table.cluster.value_counts()
        )


        st.write(
            "Feature averages",
            table.groupby("cluster").mean()
        )


        fig, ax = plt.subplots()


        ax.scatter(
            table.theory,
            table.practical,
            c=table.cluster
        )


        ax.set_xlabel("Theory")

        ax.set_ylabel("Practical")


        st.pyplot(fig)


    else:

        st.info(
            "Needs at least 3 students with different results."
        )
