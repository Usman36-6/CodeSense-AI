"""Run once:  python add_book2.py  (adds the My Book page to app.py)."""
import re, shutil

s = open("app.py", encoding="utf-8-sig").read()
if "import book" in s:
    raise SystemExit("Already added.")

# 1. import   2. menu item   3. the new page
s, a = re.subn(r"^import auth\b.*\n", lambda m: m[0] + "import book\n", s, count=1, flags=re.M)
s, b = re.subn(r"""(page\s*=\s*st\.(?:sidebar\.)?radio\(.*?(["'])🧪 Model Results\2)""",
               r'\1, "📚 My Book"', s, count=1, flags=re.S)
s, c = re.subn(r"""^elif page == (["'])🧪 Model Results\1:""",
               lambda m: 'elif page == "📚 My Book":\n    book.page()\n\n' + m[0], s, count=1, flags=re.M)

if (a, b, c) != (1, 1, 1):
    raise SystemExit(f"app.py looks different, nothing changed: {(a, b, c)}")
compile(s, "app.py", "exec")  # stop here if the result would be broken
shutil.copy("app.py", "app_before_book.py")  # keep the old version
open("app.py", "w", encoding="utf-8").write(s)
print("Done! My Book page added.")