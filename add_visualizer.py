"""Run once:  python add_visualizer.py  (adds the Code Visualizer page)."""
import re, shutil

s = open("app.py", encoding="utf-8-sig").read()
if "import visualizer" in s:
    raise SystemExit("Already added.")
# 1. import   2. menu item   3. the new page   (works with or without emojis)
s, a = re.subn(r"^import auth\b.*\n", lambda m: m[0] + "import visualizer\n", s, count=1, flags=re.M)
s, b = re.subn(r"""(page\s*=\s*st\.(?:sidebar\.)?radio\(.*?(["'])[^"'\n]*Model Results\2)""",
               r'\1, "Code Visualizer"', s, count=1, flags=re.S)
s, c = re.subn(r"""^elif page == (["'])[^"'\n]*Model Results\1:""",
               lambda m: 'elif page == "Code Visualizer":\n    visualizer.page()\n\n' + m[0],
               s, count=1, flags=re.M)
if (a, b, c) != (1, 1, 1):
    raise SystemExit(f"app.py looks different, nothing changed: {(a, b, c)}")
compile(s, "app.py", "exec")
shutil.copy("app.py", "app_before_visualizer.py")
open("app.py", "w", encoding="utf-8").write(s)
print("Done! Code Visualizer added.")