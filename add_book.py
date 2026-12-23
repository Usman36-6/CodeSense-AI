"""Run once:  python add_book.py  (adds the My Book page to app.py)."""
import re, shutil

s = open("app.py", encoding="utf-8-sig").read()
if "import book" in s:
    raise SystemExit("Already added.")

s, a = re.subn(r"^import auth\n", "import auth\nimport book\n", s, flags=re.M)
s, b = re.subn(r'"🧪 Model Results"\]\)', '"🧪 Model Results", "📚 My Book"])', s)
s, c = re.subn(r'^elif page == "🧪 Model Results":\n',
               'elif page == "📚 My Book":\n    book.page()\n\nelif page == "🧪 Model Results":\n', s, flags=re.M)

if (a, b, c) != (1, 1, 1):
    raise SystemExit(f"app.py looks different, nothing changed: {(a, b, c)}")
shutil.copy("app.py", "app_before_book.py")  # keep the old version
open("app.py", "w", encoding="utf-8").write(s)
print("Done! My Book page added.")