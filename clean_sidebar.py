"""Run once:  python clean_sidebar.py  (removes emojis, makes the sidebar bold)."""
import os, re, shutil

# an emoji that is followed by a space and a label, e.g. "💬 Chat"
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]\uFE0F? +")
STYLE = '''st.markdown("""<style>
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label p {font-weight:700}
section[data-testid="stSidebar"] [role="radiogroup"] label {padding:6px 4px}
</style>""", unsafe_allow_html=True)  # sidebar-style
'''

for name in ["app.py", "history.py", "book.py"]:
    if not os.path.exists(name):
        continue
    with open(name, encoding="utf-8-sig") as f:
        text = f.read()
    new = EMOJI.sub("", text)
    if name == "app.py" and "# sidebar-style" not in new:
        # add the style just before the sidebar (works even if set_page_config has many lines)
        new, count = re.subn(r"^with st\.sidebar:", lambda m: STYLE + m[0], new, count=1, flags=re.M)
        if count == 0:
            print("Sidebar line not found: emojis removed, bold style skipped")
    compile(new, name, "exec")  # stop if something would break
    if new != text:
        shutil.copy(name, name + ".bak")  # keep the old version
        with open(name, "w", encoding="utf-8") as f:
            f.write(new)
        print("Cleaned", name)