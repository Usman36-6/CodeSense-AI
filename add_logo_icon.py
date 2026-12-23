"""Run once:  python add_logo_icon.py  (logo.png becomes the tutor's chat icon)."""
import os, re, shutil

if not os.path.exists("logo.png"):
    raise SystemExit("logo.png not found. Put it next to app.py first.")
with open("app.py", encoding="utf-8-sig") as f:
    text = f.read()

# tutor messages get the logo, your messages get a simple person icon
new, a = re.subn(r"st\.chat_message\(role\)",
                 'st.chat_message(role, avatar=":material/person:" if role == "user" else "logo.png")', text)
new, b = re.subn(r"""st\.chat_message\((["'])user\1\)""", 'st.chat_message("user", avatar=":material/person:")', new)
new, c = re.subn(r"""st\.chat_message\((["'])(assistant|bot)\1\)""",
                 r'st.chat_message("\2", avatar="logo.png")', new)

if a + b + c == 0:
    raise SystemExit("Nothing to change (already done, or app.py looks different).")
compile(new, "app.py", "exec")
shutil.copy("app.py", "app_before_icon.py")  # keep the old version
with open("app.py", "w", encoding="utf-8") as f:
    f.write(new)
print("Done! Icons changed:", a + b + c)