"""CodeSense AI authentication with user activity tracking."""

import base64
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time

import streamlit as st

DB_PATH = "data/users.db"
ADMIN_USERNAME = "bitf24a100"


def database():
    os.makedirs("data", exist_ok=True)
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            name TEXT COLLATE BINARY PRIMARY KEY,
            salt BLOB,
            hash BLOB,
            created_at REAL,
            last_login_at REAL,
            login_count INTEGER DEFAULT 0
        )
    """)
    existing = {row[1] for row in db.execute("PRAGMA table_info(users)").fetchall()}
    if "created_at" not in existing:
        db.execute("ALTER TABLE users ADD COLUMN created_at REAL")
    if "last_login_at" not in existing:
        db.execute("ALTER TABLE users ADD COLUMN last_login_at REAL")
    if "login_count" not in existing:
        db.execute("ALTER TABLE users ADD COLUMN login_count INTEGER DEFAULT 0")
    if "recovery" not in existing:
        db.execute("ALTER TABLE users ADD COLUMN recovery BLOB")
    db.execute("UPDATE users SET created_at = ? WHERE created_at IS NULL", (time.time(),))
    db.commit()
    return db


def scramble(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)


def sign_up(name, password):
    name = name.strip()
    if not re.fullmatch(r"[a-zA-Z0-9_]{3,20}", name):
        return "Username: 3-20 letters, numbers or _"
    if name.lower() in ("nan", "null", "none"):
        return "Invalid username."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    salt = os.urandom(16)
    db = database()
    try:
        with db:
            db.execute(
                """
                INSERT INTO users
                (name, salt, hash, created_at, last_login_at, login_count)
                VALUES (?, ?, ?, ?, NULL, 0)
                """,
                (name, salt, scramble(password, salt), time.time()))
        return None
    except sqlite3.IntegrityError:
        return "This username is already taken."
    finally:
        db.close()


def check(name, password):
    name = name.strip()
    db = database()
    try:
        row = db.execute(
            "SELECT salt, hash FROM users WHERE name = ? COLLATE BINARY", (name,)).fetchone()
        if row is None:
            return False
        valid = hmac.compare_digest(row[1], scramble(password, row[0]))
        if valid:
            with db:
                db.execute(
                    """
                    UPDATE users
                    SET last_login_at = ?, login_count = COALESCE(login_count, 0) + 1
                    WHERE name = ? COLLATE BINARY
                    """,
                    (time.time(), name))
        return valid
    finally:
        db.close()


def make_recovery_code(name):
    """New recovery code for a user. Only its hash is saved."""
    name, code = name.strip(), secrets.token_hex(6)
    db = database()
    try:
        with db:
            salt = db.execute("SELECT salt FROM users WHERE name = ? COLLATE BINARY", (name,)).fetchone()[0]
            db.execute("UPDATE users SET recovery = ? WHERE name = ? COLLATE BINARY",
                       (scramble(code, salt), name))
        return code
    finally:
        db.close()


def reset_password(name, code, new_password):
    """Returns (error, new_code). The old code stops working after a reset."""
    name = name.strip()
    if len(new_password) < 8:
        return "Password must be at least 8 characters.", None
    db = database()
    try:
        row = db.execute("SELECT salt, recovery FROM users WHERE name = ? COLLATE BINARY", (name,)).fetchone()
        if not row or not row[1] or not hmac.compare_digest(row[1], scramble(code.strip().lower(), row[0])):
            return "Wrong username or recovery code.", None
        with db:
            db.execute("UPDATE users SET hash = ? WHERE name = ? COLLATE BINARY",
                       (scramble(new_password, row[0]), name))
    finally:
        db.close()
    return None, make_recovery_code(name)


def get_all_users():
    db = database()
    try:
        return db.execute(
            """
            SELECT name, created_at, last_login_at, COALESCE(login_count, 0)
            FROM users
            ORDER BY created_at DESC
            """).fetchall()
    finally:
        db.close()


def get_user_count():
    db = database()
    try:
        return db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    finally:
        db.close()


def is_admin(username=None):
    """Check exact admin username."""
    if username is None:
        username = st.session_state.get("username", "")
    return username == ADMIN_USERNAME


# Look of the login screen only (no logic here)
LOGIN_CSS = """<style>
.stApp {background:#EEF0F8; color:#171B2E}
header[data-testid="stHeader"] {background:transparent}
.block-container {max-width:960px !important; padding-top:3rem !important}
.st-key-card {background:#fff; border-radius:22px; overflow:hidden; gap:0;
  box-shadow:0 24px 60px rgba(23,27,46,.14); animation:enter .8s cubic-bezier(.16,1,.3,1) backwards;
  transform:perspective(1200px) rotateX(var(--rx,0deg)) rotateY(var(--ry,0deg));
  transition:transform .25s ease-out}
.st-key-left {padding:56px 48px}
.st-key-left h1 {color:#171B2E; padding-bottom:4px}
.st-key-left label p {color:#2E3450}
.st-key-left [data-testid="stCaptionContainer"] p {color:#565C74; opacity:1}
.st-key-left [data-testid="stForm"] {border:0; padding:0}
.st-key-left [data-baseweb="input"], .st-key-left [data-baseweb="base-input"] {background:#fff}
.st-key-left [data-baseweb="input"] {border:1px solid #7C84A3; border-radius:10px}
.st-key-left [data-baseweb="input"]:focus-within {border-color:#3B4CCA; box-shadow:0 0 0 1px #3B4CCA}
.st-key-left input {color:#171B2E !important; -webkit-text-fill-color:#171B2E}
.st-key-left input::placeholder {color:#565C74; -webkit-text-fill-color:#565C74}
[data-testid="stFormSubmitButton"] button {width:100%; min-height:3rem; border:0; border-radius:10px;
  background:#3B4CCA; transition:.19s ease-out}
[data-testid="stFormSubmitButton"] button p {color:#fff !important; font-weight:600}
[data-testid="stFormSubmitButton"] button:hover {background:#3140B3; transform:scale(1.02)}
.panel {height:640px; box-sizing:border-box; padding:64px 44px; color:#fff;
  display:flex; flex-direction:column; justify-content:center; gap:22px;
  background:linear-gradient(170deg,#4B3BA8,#27338A)}
.panel .name {font-size:1rem; font-weight:700; color:#D9DCFF}
.panel .big {font-size:2.1rem; font-weight:700; line-height:1.25}
.panel pre {background:#141A3D !important; color:#E8EAFF; border-radius:14px; padding:18px; margin:0}
.panel .list {line-height:2.1; color:#E4E6FF}
@keyframes enter {from{opacity:0; box-shadow:0 4px 12px rgba(23,27,46,.05);
  transform:perspective(1200px) rotateY(-12deg) scale(.96)}}
.st-key-left [data-baseweb="input"], .st-key-left [data-baseweb="base-input"],
.st-key-left input, .st-key-left [data-baseweb="input"] button {background:#F7F8FC !important}
.st-key-left input {color:#12152A !important; -webkit-text-fill-color:#12152A !important; caret-color:#12152A}
.st-key-left input::placeholder {color:#5E6580 !important; -webkit-text-fill-color:#5E6580 !important; opacity:1}
.st-key-left [data-baseweb="input"] svg {color:#41475F; fill:#41475F}
.st-key-left [data-testid="InputInstructions"] {color:#565C74}
.st-key-left:has([data-testid="stAlert"]) [data-baseweb="input"] {border-color:#C0394B}
.logo {width:84px; height:84px; object-fit:contain; border-radius:18px; box-shadow:0 10px 26px rgba(0,0,0,.3)}
@media (max-width:640px) {.panel {display:none} .st-key-left {padding:28px 22px}}
@media (prefers-reduced-motion: reduce) {
  .st-key-card {animation:calm .4s ease-out backwards; transform:none; transition:none}
  [data-testid="stFormSubmitButton"] button:hover {transform:none}
}
@keyframes calm {from{opacity:0; transform:scale(.98)}}
.type {display:inline-block; white-space:nowrap; animation:type 2.2s steps(19) .9s both}
.type.two {animation:type 2.3s steps(20) 3.2s both}
@keyframes type {from{clip-path:inset(0 100% 0 0)} to{clip-path:inset(0 0 0 0)}}
@media (prefers-reduced-motion: reduce) {.type {animation:none !important}}
.stApp {background:linear-gradient(-45deg,#EEF0F8,#DDE1FF,#F1E6FF,#E6F2FF);
  background-size:400% 400%; animation:sky 16s ease infinite}
@keyframes sky {0%,100%{background-position:0 50%} 50%{background-position:100% 50%}}
.st-key-card {position:relative; z-index:1; animation:enter .8s cubic-bezier(.16,1,.3,1) backwards,
  hover3d 7s ease-in-out 1s infinite}
.st-key-card:focus-within {animation-play-state:paused}
@keyframes hover3d {50%{translate:0 -10px; box-shadow:0 38px 70px rgba(23,27,46,.22)}}
.cube {position:fixed; width:54px; height:54px; transform-style:preserve-3d; pointer-events:none;
  animation:turn 14s linear infinite}
.cube i {position:absolute; inset:0; border:2px solid #6C63D9; background:rgba(108,99,217,.14); border-radius:8px}
.cube i:nth-child(1){transform:translateZ(27px)} .cube i:nth-child(2){transform:rotateY(180deg) translateZ(27px)}
.cube i:nth-child(3){transform:rotateY(90deg) translateZ(27px)} .cube i:nth-child(4){transform:rotateY(-90deg) translateZ(27px)}
.cube i:nth-child(5){transform:rotateX(90deg) translateZ(27px)} .cube i:nth-child(6){transform:rotateX(-90deg) translateZ(27px)}
@keyframes turn {50%{translate:0 -36px} to{transform:rotateX(360deg) rotateY(360deg)}}
.panel .logo {animation:flip 6s ease-in-out infinite}
@keyframes flip {0%,100%{transform:perspective(500px) rotateY(-25deg)} 50%{transform:perspective(500px) rotateY(25deg) translateY(-6px)}}
.panel pre {transform:perspective(700px) rotateY(-9deg) rotateX(4deg); box-shadow:14px 18px 30px rgba(0,0,0,.35)}
.footer {text-align:center; color:#41475F; font-size:.85rem; line-height:1.8; padding-top:28px}
@media (prefers-reduced-motion: reduce) {.stApp, .cube, .panel .logo, .st-key-card:focus-within {animation:none}
  .st-key-card {animation:calm .4s ease-out backwards}}
</style>"""

def logo():
    """Your logo.png as an image tag (nothing if the file is missing)."""
    if not os.path.exists("logo.png"):
        return ""
    with open("logo.png", "rb") as f:
        data = base64.b64encode(f.read()).decode()
    return f'<img class="logo" alt="CodeSense AI logo" src="data:image/png;base64,{data}">'

# Mouse tilt: at most 1.5 degrees, off on touch screens, reduced motion and while typing
TILT = """<script>
if (!window.loginTilt && matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches) {
  window.loginTilt = true;
  document.addEventListener('mousemove', e => {
    const c = document.querySelector('.st-key-card');
    if (!c) return;
    const r = c.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
    const on = Math.abs(x) < .5 && Math.abs(y) < .5 && !c.contains(document.activeElement);
    c.style.setProperty('--ry', (on ? x * 10 : 0) + 'deg');
    c.style.setProperty('--rx', (on ? -y * 10 : 0) + 'deg');
  });
}
</script>"""

PANEL = (
    '<div class="panel">__LOGO__'
    '<div class="name">CodeSense AI</div>'
    '<div class="big">'
    '<span class="type one">Understand the code</span><br>'
    '<span class="type two">before you trust it.</span>'
    '</div>'
    '<pre>for step in ["Created by Usman", "Powered by AI", "Built for Learners"]:\n'
    '    print(step)</pre>'
    '<div class="list">'
    'Simple English and Roman Urdu<br>'
    'Practice and quizzes<br>'
    'Upload Your Book<br>'
    'Track your progress'
    '</div></div>'
)

# extra styles for the two tabs
TAB_CSS = """<style>
.st-key-left [data-baseweb="tab"] p, .st-key-left [role="tab"] p {color:#171B2E; font-weight:600}
.st-key-left h3 {color:#565C74}
.panel {height:auto; min-height:740px}
</style>"""


def require_login():
    """Show login/signup UI and return authenticated username."""
    if st.session_state.get("authenticated", False):
        username = st.session_state.get("username")
        if username:
            return username
        st.session_state.authenticated = False

    st.markdown(LOGIN_CSS + TAB_CSS, unsafe_allow_html=True)
    st.html(TILT, unsafe_allow_javascript=True)
    cube = "<i></i>" * 6
    st.markdown("".join(f'<div class="cube" style="left:{x}%;top:{y}%;animation-delay:-{d}s">{cube}</div>'
                        for x, y, d in [(5, 18, 0), (90, 12, 4), (8, 78, 8), (88, 72, 11)]),
                unsafe_allow_html=True)

    with st.container(key="card"):
        left, right = st.columns(2, gap=None)
        with right:
            st.markdown(PANEL.replace("__LOGO__", logo()), unsafe_allow_html=True)
        with left, st.container(key="left"):
            st.title("CodeSense AI")
            st.subheader("Welcome Back")
            tab_login, tab_signup, tab_forgot = st.tabs(["Login", "Sign Up", "Forgot Password"])

            with tab_login:
                with st.form("login_form"):
                    username = st.text_input("Username", key="login_username")
                    password = st.text_input("Password", type="password", key="login_password")
                    submitted = st.form_submit_button("Login", width="stretch")
                    if submitted:
                        if check(username, password):
                            st.session_state.authenticated = True
                            st.session_state.username = username.strip()
                            st.rerun()
                        else:
                            st.error("Invalid username or password.")

            with tab_signup:
                with st.form("signup_form"):
                    new_username = st.text_input("Choose Username")
                    new_password = st.text_input("Choose Password", type="password")
                    confirm_password = st.text_input("Confirm Password", type="password")
                    signup = st.form_submit_button("Create Account", width="stretch")
                    if signup:
                        if new_password != confirm_password:
                            st.error("Passwords do not match.")
                        else:
                            error = sign_up(new_username, new_password)
                            if error:
                                st.error(error)
                            else:
                                st.success("Account created! Please login.")
                                st.warning("Save this recovery code now. It is shown only once:")
                                st.code(make_recovery_code(new_username))

            with tab_forgot:
                with st.form("forgot_form"):
                    who = st.text_input("Username", key="forgot_name")
                    code = st.text_input("Recovery code", key="forgot_code")
                    fresh = st.text_input("New password", type="password", key="forgot_new")
                    again = st.text_input("Repeat new password", type="password", key="forgot_again")
                    if st.form_submit_button("Reset password", width="stretch"):
                        if fresh != again:
                            st.error("Passwords do not match.")
                        else:
                            error, new_code = reset_password(who, code, fresh)
                            if error:
                                st.error(error)
                            else:
                                st.success("Password changed. Please login. Save your NEW recovery code:")
                                st.code(new_code)

    st.markdown('<div class="footer">© 2027 CodeSense AI. All rights reserved.</div>',
                unsafe_allow_html=True)
    st.stop()


def logout():
    """Log out current user."""
    st.session_state.authenticated = False
    st.session_state.pop("username", None)
    st.rerun()
