"""Static checks for one part, before any render. Fast, no Manim needed.

Usage: python -m kit.check <part dir> [<part dir> ...]
Exit 1 with a list of problems if any part breaks a rule in AGENTS.md.
"""
import ast
import re
import sys
from pathlib import Path

MAX_WORDS_PER_LINE = 32
MAX_MINUTES = 6.0
WPS = 3.0  # Kokoro af_heart at speed 1.2, measured

BANNED_NAMES = {
    "MathTex": "needs LaTeX, use Text",
    "Tex": "needs LaTeX, use Text",
    "DecimalNumber": "needs LaTeX, use a ValueTracker + always_redraw(Text)",
    "Integer": "needs LaTeX, use a ValueTracker + always_redraw(Text)",
    "Variable": "needs LaTeX",
    "BulletedList": "needs LaTeX",
    "Title": "needs LaTeX, use Text(font=SERIF)",
    "ImageMobject": "no image files, draw it",
    "SVGMobject": "no SVG files, draw it",
    "open": "scenes must not touch files",
    "eval": "not allowed",
    "exec": "not allowed",
    "__import__": "not allowed",
}
ALLOWED_IMPORTS = {"manim", "numpy", "kit", "math", "random", "itertools", "functools"}
SPOKEN_BAD_CHARS = set("/#_`*<>{}[]=")


def check_lines(part, errs):
    f = part / "lines.txt"
    if not f.exists():
        errs.append("lines.txt missing")
        return 0
    rows = [x for x in f.read_text().splitlines() if x.strip()]
    words = 0
    for n, r in enumerate(rows):
        if r.count("||") > 1:
            errs.append(f"lines.txt line {n + 1}: more than one '||'")
        spoken = r.split("||")[0].strip()
        if not spoken:
            errs.append(f"lines.txt line {n + 1}: empty spoken part")
        w = len(spoken.split())
        words += w
        if w > MAX_WORDS_PER_LINE:
            errs.append(f"lines.txt line {n + 1}: {w} words, max {MAX_WORDS_PER_LINE} (split it into two beats)")
        bad = sorted(SPOKEN_BAD_CHARS & set(spoken))
        if bad:
            errs.append(f"lines.txt line {n + 1}: the voice can't read {bad}; spell it out, put the symbol after '||'")
    mins = words / WPS / 60
    if mins > MAX_MINUTES:
        errs.append(f"about {mins:.1f} min of speech, max {MAX_MINUTES} per part: split the part")
    print(f"{part}: {len(rows)} lines, ~{mins:.1f} min")
    return len(rows)


def check_scene(part, n_lines, errs):
    f = part / "scene.py"
    if not f.exists():
        errs.append("scene.py missing")
        return
    try:
        tree = ast.parse(f.read_text())
    except SyntaxError as e:
        errs.append(f"scene.py syntax error line {e.lineno}: {e.msg}")
        return
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            mods = [(node.module or "").split(".")[0]]
        else:
            mods = []
        for m in mods:
            if m not in ALLOWED_IMPORTS:
                errs.append(f"scene.py line {node.lineno}: import '{m}' not allowed (allowed: {sorted(ALLOWED_IMPORTS)})")
        if isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            errs.append(f"scene.py line {node.lineno}: {node.id}: {BANNED_NAMES[node.id]}")
        if isinstance(node, ast.alias) and node.name in BANNED_NAMES:
            errs.append(f"scene.py: imports {node.name}: {BANNED_NAMES[node.name]}")
    classes = [c for c in tree.body if isinstance(c, ast.ClassDef)]
    part_cls = [c for c in classes if c.name == "Part"]
    if len(part_cls) != 1:
        errs.append("scene.py must define exactly one class named Part(EpisodeScene)")
        return
    c = part_cls[0]
    if not any(isinstance(b, ast.Name) and b.id == "EpisodeScene" for b in c.bases):
        errs.append("class Part must extend EpisodeScene")
    beats = sorted(fn.name for fn in c.body if isinstance(fn, ast.FunctionDef) and re.fullmatch(r"b\d\d", fn.name))
    want = [f"b{i:02d}" for i in range(n_lines)]
    if beats != want:
        errs.append(f"beats must be exactly b00..b{n_lines - 1:02d} (one per line of lines.txt); "
                    f"missing {sorted(set(want) - set(beats))}, extra {sorted(set(beats) - set(want))}")
    for fn in c.body:
        if isinstance(fn, ast.FunctionDef) and fn.name == "construct":
            errs.append("do not override construct(); EpisodeScene runs the beats")


def main(argv):
    bad = 0
    for arg in argv:
        part = Path(arg)
        errs = []
        n = check_lines(part, errs)
        check_scene(part, n, errs)
        for e in errs:
            print(f"  FAIL {part}: {e}")
        bad += len(errs)
    if bad:
        print(f"{bad} problem(s)")
        return 1
    print("static checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
