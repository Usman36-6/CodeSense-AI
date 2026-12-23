"""Saves each user's chats in data/chats.db and shows them in the sidebar."""
import json, os, sqlite3, time, uuid
import requests
import streamlit as st

def run(sql, values=()):
    os.makedirs("data", exist_ok=True)
    db = sqlite3.connect("data/chats.db")
    with db:  # saves changes
        db.execute("CREATE TABLE IF NOT EXISTS chats "
                   "(id TEXT PRIMARY KEY, user TEXT, title TEXT, messages TEXT, updated REAL)")
        rows = db.execute(sql, values).fetchall()
    db.close()
    return rows

def make_title(chat):
    """Ask Gemini for a short name. If that fails, use the first question."""
    question = chat[0][1].split("\n\n", 1)[-1]  # remove the "mode (topic):" line
    try:
        r = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-lite-latest:generateContent",
            headers={"x-goog-api-key": st.secrets["GEMINI_API_KEY"]}, timeout=15,
            json={"contents": [{"parts": [{"text": "Write only a 3 to 5 word English title for "
                                                   "this chat:\n" + question + "\n" + chat[1][1][:500]}]}]})
        return r.json()["candidates"][0]["content"]["parts"][0]["text"].strip(' "*#\n')[:50]
    except Exception:
        return " ".join(question.split())[:40]

def save(user):
    """Call after every reply, so nothing is lost on refresh."""
    ss = st.session_state
    ss.setdefault("chat_id", uuid.uuid4().hex)
    old = run("SELECT title FROM chats WHERE id = ?", (ss.chat_id,))
    title = old[0][0] if old else make_title(ss.chat)
    run("INSERT OR REPLACE INTO chats VALUES (?, ?, ?, ?, ?)",
        (ss.chat_id, user, title, json.dumps(ss.chat), time.time()))

def sidebar(user):
    ss = st.session_state
    if st.button("New chat"):
        ss.chat = []
        ss.pop("chat_id", None)
    st.caption("Your saved chats")
    for chat_id, title, messages in run(
            "SELECT id, title, messages FROM chats WHERE user = ? ORDER BY updated DESC LIMIT 15", (user,)):
        name, menu = st.columns([4, 1])
        name.write(title)
        with menu.popover("⋮"):
            if st.button("Open", key="open_" + chat_id):
                ss.chat = [tuple(m) for m in json.loads(messages)]
                ss.chat_id = chat_id
            if st.button("Delete", key="del_" + chat_id):
                run("DELETE FROM chats WHERE id = ? AND user = ?", (chat_id, user))
                if ss.get("chat_id") == chat_id:  # the open chat was deleted
                    ss.chat = []
                    ss.pop("chat_id")
                st.rerun()