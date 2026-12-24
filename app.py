
"""CodeSense AI. Run with: streamlit run app.py"""

import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime

import joblib
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import auth
import visualizer
import theme as theme_ui
import book
import history
import ml
import quiz as dynamic_quiz

from content import LESSONS
from tutor import ask


LOG = "data/attempts.csv"
USERS_DB = "data/users.db"
CHATS_DB = "data/chats.db"

ADMIN_USERNAME = "bitf24a100"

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
# SESSION STATE AND LOGIN
# ==========================================

ss = st.session_state

ss.sid = auth.require_login()

ss.setdefault("chat", [])
ss.setdefault("start", time.time())

# Exact username match: usernames are case-sensitive.
is_admin = str(ss.sid).strip() == ADMIN_USERNAME


# ==========================================
# EXISTING DATA FUNCTIONS
# ==========================================

def read_log():

    if not os.path.exists(LOG):
        return pd.DataFrame(columns=COLS)

    try:
        df = pd.read_csv(LOG, dtype={"student": str})

        for col in COLS:
            if col not in df.columns:
                df[col] = 0 if col in ("success", "hints", "seconds") else ""

        df["success"] = pd.to_numeric(
            df["success"], errors="coerce"
        ).fillna(0)

        df["hints"] = pd.to_numeric(
            df["hints"], errors="coerce"
        ).fillna(0)

        df["seconds"] = pd.to_numeric(
            df["seconds"], errors="coerce"
        ).fillna(0)

        return df[COLS]

    except Exception:
        return pd.DataFrame(columns=COLS)


def load_q():

    if os.path.exists("models/q.json"):
        try:
            with open("models/q.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    return {}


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

        with open("models/q.json", "w", encoding="utf-8") as f:
            json.dump(q, f)


# ==========================================
# ADMIN DATA FUNCTIONS
# ==========================================

def get_users():

    """Get registered users and login activity from auth.py."""

    if not hasattr(auth, "get_all_users"):
        return []

    try:
        return auth.get_all_users()
    except Exception:
        return []


def get_chat_analytics():

    """Read saved chat statistics without exposing chat message content."""

    if not os.path.exists(CHATS_DB):
        return 0, 0, pd.DataFrame(), pd.DataFrame()

    try:
        db = sqlite3.connect(CHATS_DB)

        rows = db.execute(
            """
            SELECT id, user, title, messages, updated
            FROM chats
            ORDER BY updated DESC
            """
        ).fetchall()

        db.close()

        chat_data = []
        total_messages = 0

        for chat_id, user, title, messages, updated in rows:

            try:
                parsed = json.loads(messages or "[]")
                message_count = len(parsed)
            except (json.JSONDecodeError, TypeError):
                message_count = 0

            total_messages += message_count

            chat_data.append({
                "Username": user,
                "Chat title": title or "Untitled",
                "Messages": message_count,
                "Last updated": (
                    datetime.fromtimestamp(updated).strftime("%Y-%m-%d %H:%M")
                    if updated else "Unknown"
                ),
                "Updated timestamp": updated or 0
            })

        chats_df = pd.DataFrame(chat_data)

        if chats_df.empty:
            user_chats = pd.DataFrame(
                columns=["Username", "Saved chats", "Messages"]
            )
        else:
            user_chats = (
                chats_df.groupby("Username")
                .agg(
                    **{
                        "Saved chats": ("Chat title", "count"),
                        "Messages": ("Messages", "sum")
                    }
                )
                .reset_index()
                .sort_values("Saved chats", ascending=False)
            )

        return len(rows), total_messages, chats_df, user_chats

    except Exception:
        return 0, 0, pd.DataFrame(), pd.DataFrame()


def format_timestamp(timestamp):

    if not timestamp:
        return "Never / Not recorded"

    try:
        return datetime.fromtimestamp(timestamp).strftime(
            "%Y-%m-%d %H:%M"
        )
    except (ValueError, TypeError, OSError):
        return "Unknown"


def get_user_activity(users):

    """Calculate active users using last successful login."""

    now = time.time()

    active_today = 0
    active_week = 0
    active_month = 0
    inactive = 0

    for user in users:

        last_login = user[2]

        if not last_login:
            inactive += 1
            continue

        difference = now - last_login

        if difference <= 86400:
            active_today += 1

        if difference <= 7 * 86400:
            active_week += 1

        if difference <= 30 * 86400:
            active_month += 1

        if difference > 30 * 86400:
            inactive += 1

    return {
        "today": active_today,
        "week": active_week,
        "month": active_month,
        "inactive": inactive
    }


def get_database_status(path):

    if not os.path.exists(path):
        return "Not found"

    try:
        db = sqlite3.connect(path)
        db.execute("SELECT 1")
        db.close()
        return "Connected"
    except Exception:
        return "Error"


def get_admin_user_table(users, log):

    """Build account table with learning statistics."""

    attempts = {}

    if not log.empty:

        for username, group in log.groupby("student"):

            attempts[username] = {
                "Attempts": len(group),
                "Success rate": group.success.mean(),
                "Topics tried": group.topic.nunique()
            }

    records = []

    for user in users:

        username = user[0]
        created_at = user[1]
        last_login = user[2]
        login_count = user[3]

        learning = attempts.get(
            username,
            {
                "Attempts": 0,
                "Success rate": 0,
                "Topics tried": 0
            }
        )

        records.append({
            "Username": username,
            "Account created": format_timestamp(created_at),
            "Last login": format_timestamp(last_login),
            "Login count": login_count or 0,
            "Learning attempts": learning["Attempts"],
            "Success rate": (
                f"{learning['Success rate']:.0%}"
                if learning["Attempts"] else "N/A"
            ),
            "Topics tried": learning["Topics tried"]
        })

    return pd.DataFrame(records)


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

st.markdown("""<style>
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label p {font-weight:700}
section[data-testid="stSidebar"] [role="radiogroup"] label {padding:6px 4px}
</style>""", unsafe_allow_html=True)  # sidebar-style
with st.sidebar:

    if os.path.exists("logo.png"):

        st.image("logo.png", width=80)
        st.title("CodeSense AI")

    else:

        st.title("CodeSense AI")

    theme = (
        "dark"
        if st.toggle("Dark mode", value=False)
        else "light"
    )

    if st.get_option("theme.base") != theme:

        st._config.set_option("theme.base", theme)
        st.rerun()

    # Existing student pages remain available.
    menu_options = [
        "Chat",
        "Learn",
        "Quiz",
        "Dashboard",
        "Model Results",
        "My Book",
        "Code Visualizer"
    ]

    # Admin-only pages.
    if is_admin:

        menu_options += [
            "Admin Overview",
            "User Management",
            "Learning Analytics",
            "AI Tutor Analytics",
            "System Monitoring"
        ]

    page = st.radio(
        "Menu",
        menu_options
    )

    topic = st.selectbox(
        "Concept",
        list(LESSONS)
    )

    st.caption(f"Logged in as {ss.sid}")

    if is_admin:
        st.caption("Administrator")

    if st.button("Log out"):

        ss.clear()
        st.rerun()

    history.sidebar(ss.sid)


x = LESSONS[topic]


# ==========================================
# APPLY THEME
# ==========================================

theme_ui.apply()


# ==========================================
# ADMIN ACCESS PROTECTION
# ==========================================

admin_pages = [
    "Admin Overview",
    "User Management",
    "Learning Analytics",
    "AI Tutor Analytics",
    "System Monitoring",
    "Model Results"
]

if page in admin_pages and not is_admin:

    st.error("Access denied. Admin only.")
    st.stop()


# ==========================================
# ADMIN OVERVIEW
# ==========================================

if page == "Admin Overview":

    st.header("Admin Overview")

    st.caption(
        "CodeSense AI platform statistics and user activity."
    )

    users = get_users()
    log = read_log()

    total_users = len(users)
    activity = get_user_activity(users)

    total_attempts = len(log)

    total_chats, total_messages, chats_df, user_chats = (
        get_chat_analytics()
    )

    # Main statistics
    st.subheader("Platform Statistics")

    a, b, c, d = st.columns(4)

    a.metric("Registered users", total_users)
    b.metric("Learning attempts", total_attempts)
    c.metric("Saved conversations", total_chats)
    d.metric("Chat messages", total_messages)

    st.divider()

    # User activity
    st.subheader("User Activity")

    a, b, c, d = st.columns(4)

    a.metric("Active today", activity["today"])
    b.metric("Active this week", activity["week"])
    c.metric("Active this month", activity["month"])
    d.metric("Inactive users", activity["inactive"])

    st.caption(
        "Activity is calculated using the last successful login. "
        "Today means the last 24 hours; week means the last 7 days; "
        "month means the last 30 days."
    )

    st.divider()

    # Learning statistics
    st.subheader("Learning Statistics")

    if not log.empty:

        success_rate = log.success.mean()

        a, b, c = st.columns(3)

        a.metric("Overall success rate", f"{success_rate:.1%}")
        b.metric("Unique learners", log.student.nunique())
        c.metric("Concepts covered", log.topic.nunique())

        st.write("Attempts by activity type")

        st.bar_chart(
            log.kind.value_counts()
        )

    else:

        st.info("No learning attempts have been recorded yet.")

    st.divider()

    # Latest saved chats
    st.subheader("Recent Chat Activity")

    if not chats_df.empty:

        display_chats = chats_df[
            ["Username", "Chat title", "Messages", "Last updated"]
        ].head(10)

        st.dataframe(
            display_chats,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No saved conversations found.")


# ==========================================
# USER MANAGEMENT
# ==========================================

elif page == "User Management":

    st.header("User Management")

    st.caption(
        "Registered accounts, login activity and learning performance."
    )

    users = get_users()
    log = read_log()

    if not hasattr(auth, "get_all_users"):

        st.error(
            "Your auth.py needs the updated get_all_users() function "
            "and user activity tracking."
        )

    elif not users:

        st.info("No registered users found.")

    else:

        user_table = get_admin_user_table(users, log)

        a, b = st.columns(2)

        a.metric("Total accounts", len(users))
        b.metric(
            "Total logins",
            sum(user[3] or 0 for user in users)
        )

        st.subheader("Registered Users")

        st.dataframe(
            user_table,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Individual User Details")

        usernames = [user[0] for user in users]

        selected_user = st.selectbox(
            "Select a user",
            usernames
        )

        selected_log = log[
            log.student == selected_user
        ] if not log.empty else pd.DataFrame()

        selected_account = next(
            (u for u in users if u[0] == selected_user),
            None
        )

        if selected_account:

            a, b, c = st.columns(3)

            a.metric(
                "Login count",
                selected_account[3] or 0
            )

            b.metric(
                "Learning attempts",
                len(selected_log)
            )

            c.metric(
                "Topics tried",
                selected_log.topic.nunique()
                if not selected_log.empty else 0
            )

            st.write(
                "Account created:",
                format_timestamp(selected_account[1])
            )

            st.write(
                "Last login:",
                format_timestamp(selected_account[2])
            )

        if not selected_log.empty:

            st.subheader("Learning Performance")

            st.metric(
                "Success rate",
                f"{selected_log.success.mean():.1%}"
            )

            performance = (
                selected_log.groupby("topic")
                .agg(
                    Attempts=("success", "count"),
                    Success=("success", "mean")
                )
                .reset_index()
            )

            performance["Success"] = (
                performance["Success"].map(lambda value: f"{value:.0%}")
            )

            st.dataframe(
                performance,
                use_container_width=True,
                hide_index=True
            )

        else:

            st.info("This user has not completed any recorded learning activities.")


# ==========================================
# LEARNING ANALYTICS
# ==========================================

elif page == "Learning Analytics":

    st.header("Learning Analytics")

    log = read_log()

    if log.empty:

        st.info("No learning data available yet.")

    else:

        total_attempts = len(log)
        success_rate = log.success.mean()
        total_students = log.student.nunique()
        total_topics = log.topic.nunique()

        a, b, c, d = st.columns(4)

        a.metric("Total attempts", total_attempts)
        b.metric("Success rate", f"{success_rate:.1%}")
        c.metric("Students", total_students)
        d.metric("Topics", total_topics)

        st.divider()

        # Topic performance
        st.subheader("Topic-wise Performance")

        topic_stats = (
            log.groupby("topic")
            .agg(
                Attempts=("success", "count"),
                Success_Rate=("success", "mean"),
                Students=("student", "nunique")
            )
            .reset_index()
            .sort_values("Attempts", ascending=False)
        )

        topic_stats["Success Rate"] = (
            topic_stats["Success_Rate"].map(lambda v: f"{v:.1%}")
        )

        st.dataframe(
            topic_stats[
                ["topic", "Attempts", "Success Rate", "Students"]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.subheader("Attempts by Topic")

        st.bar_chart(
            log.topic.value_counts()
        )

        st.divider()

        # Activity type
        st.subheader("Activity Type Analysis")

        kind_stats = (
            log.groupby("kind")
            .agg(
                Attempts=("success", "count"),
                Success_Rate=("success", "mean")
            )
        )

        st.dataframe(
            kind_stats.style.format(
                {"Success_Rate": "{:.1%}"}
            ),
            use_container_width=True
        )

        st.bar_chart(
            kind_stats["Attempts"]
        )

        st.divider()

        # User performance
        st.subheader("Student Performance")

        student_stats = (
            log.groupby("student")
            .agg(
                Attempts=("success", "count"),
                Success_Rate=("success", "mean"),
                Topics=("topic", "nunique")
            )
            .reset_index()
            .sort_values("Attempts", ascending=False)
        )

        student_stats["Success Rate"] = (
            student_stats["Success_Rate"].map(lambda v: f"{v:.1%}")
        )

        st.dataframe(
            student_stats[
                ["student", "Attempts", "Success Rate", "Topics"]
            ],
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("Learning Time")

        st.metric(
            "Total recorded learning time",
            f"{log.seconds.sum() / 60:.1f} minutes"
        )

        st.metric(
            "Average time per attempt",
            f"{log.seconds.mean():.1f} seconds"
        )


# ==========================================
# AI TUTOR ANALYTICS
# ==========================================

elif page == "AI Tutor Analytics":

    st.header("AI Tutor Analytics")

    st.caption(
        "Statistics from saved conversations in data/chats.db."
    )

    total_chats, total_messages, chats_df, user_chats = (
        get_chat_analytics()
    )

    a, b = st.columns(2)

    a.metric("Total conversations", total_chats)
    b.metric("Total saved messages", total_messages)

    st.divider()

    st.subheader("User-wise Chat Activity")

    if not user_chats.empty:

        st.dataframe(
            user_chats,
            use_container_width=True,
            hide_index=True
        )

        st.bar_chart(
            user_chats.set_index("Username")["Saved chats"]
        )

    else:

        st.info("No user conversations available.")

    st.divider()

    st.subheader("Recent Conversations")

    if not chats_df.empty:

        recent = chats_df[
            ["Username", "Chat title", "Messages", "Last updated"]
        ].head(30)

        st.dataframe(
            recent,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No saved conversations found.")

    st.caption(
        "For privacy, this page displays chat statistics and titles, "
        "not the actual private message contents."
    )


# ==========================================
# SYSTEM MONITORING
# ==========================================

elif page == "System Monitoring":

    st.header("System Monitoring")

    st.caption(
        "Check the availability of CodeSense AI databases and model files."
    )

    st.subheader("Database Status")

    database_items = {
        "Users database": USERS_DB,
        "Chat database": CHATS_DB
    }

    for label, path in database_items.items():

        status = get_database_status(path)

        if status == "Connected":

            st.success(f"{label}: {status}")

        elif status == "Not found":

            st.warning(f"{label}: {status}")

        else:

            st.error(f"{label}: {status}")

    st.divider()

    st.subheader("Application Files")

    files = [
        "data/attempts.csv",
        "models/q.json",
        "models/report.json",
        "models/classifier.joblib",
        "models/confusion.png"
    ]

    for path in files:

        if os.path.exists(path):

            size = os.path.getsize(path)

            st.success(
                f"{path} — Available ({size:,} bytes)"
            )

        else:

            st.warning(
                f"{path} — Not found"
            )

    st.divider()

    st.subheader("System Information")

    a, b = st.columns(2)

    a.metric("Python version", sys.version.split()[0])
    b.metric("Operating system", sys.platform)

    st.write(
        "Application folder:",
        os.path.abspath(".")
    )

    st.write(
        "Attempts log:",
        "Available" if os.path.exists(LOG) else "Not created yet"
    )


# ==========================================
# CHAT PAGE
# ==========================================

elif page == "Chat":

    st.header("Ask your Python tutor")

    for role, text in ss.chat:

        st.chat_message(role, avatar=":material/person:" if role == "user" else "logo.png").markdown(text)

    starter = None

    if not ss.chat:

        st.markdown("#### What do you want to learn today?")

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

        st.chat_message("user", avatar=":material/person:").text(msg)

        with st.spinner("Thinking..."):

            ss.chat.append(
                ("assistant", ask(ss.chat))
            )

            history.save(ss.sid)

        st.rerun()


# ==========================================
# LEARN PAGE
# ==========================================

elif page == "Learn":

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

elif page == "Quiz":

    st.header("AI Generated Quiz")

    st.caption(
        "Test your Python knowledge with fresh questions generated by Gemini."
    )

    difficulty = st.radio(
        "Select difficulty",
        ["easy", "medium", "hard"],
        horizontal=True,
        key="dynamic_quiz_difficulty"
    )

    if ss.get("current_dynamic_quiz_topic") != topic:

        ss.current_dynamic_quiz = None
        ss.dynamic_quiz_result = None
        ss.current_dynamic_quiz_topic = topic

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

    current_quiz = ss.get(
        "current_dynamic_quiz"
    )

    if (
        current_quiz
        and ss.get("current_dynamic_quiz_topic") == topic
    ):

        questions = current_quiz["questions"]
        quiz_id = current_quiz["quiz_id"]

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
# MY BOOK PAGE
# ==========================================

elif page == "My Book":

    book.page()


# ==========================================
# MODEL RESULTS PAGE - ADMIN ONLY
# ==========================================

elif page == "Code Visualizer":
    visualizer.page()

elif page == "Model Results":

    st.header("Model results")

    if os.path.exists("models/report.json"):

        try:

            with open("models/report.json", "r", encoding="utf-8") as f:
                report = json.load(f)

            st.subheader(
                "Error classification (real code from PyMETA)"
            )

            supervised = report.get("supervised", {})

            supervised_metrics = {
                name: values
                for name, values in supervised.items()
                if isinstance(values, dict)
                and "accuracy" in values
                and "macro_f1" in values
            }

            if supervised_metrics:

                st.dataframe(
                    pd.DataFrame(
                        supervised_metrics
                    ).T.round(2),
                    use_container_width=True
                )

            else:

                st.info("No supervised model metrics available.")

            st.subheader(
                "Adaptive tutor (simulated students only)"
            )

            reinforcement = report.get(
                "reinforcement_simulated", {}
            )

            if reinforcement:

                st.dataframe(
                    pd.DataFrame(
                        reinforcement
                    ).T.round(2),
                    use_container_width=True
                )

            else:

                st.info("No reinforcement learning results available.")

            if os.path.exists("models/confusion.png"):

                st.subheader("Confusion matrix")

                st.image(
                    "models/confusion.png"
                )

        except Exception as e:

            st.error(f"Could not load model report: {e}")

    else:

        st.info(
            "Run python train.py first."
        )


# ==========================================
# PERSONAL DASHBOARD
# ==========================================

elif page == "Dashboard":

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
