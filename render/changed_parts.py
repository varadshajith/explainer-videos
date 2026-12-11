"""Print a JSON list of part dirs that changed between two commits.

Usage: python render/changed_parts.py <base sha> <head sha> [--with-example]
A part is episodes/epNN/partNN. If the base is unknown (new branch, all zeros)
every part counts as changed. --with-example adds examples/part1 when kit/,
render/ or the example itself changed (PR checks use it to catch kit breakage).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

PART = re.compile(r"^(episodes/ep\d\d/part\d\d)/")


def main(base, head, with_example):
    all_parts = sorted(str(p) for p in Path("episodes").glob("ep[0-9][0-9]/part[0-9][0-9]") if p.is_dir())
    if set(base) == {"0"} or not base:
        files = [p + "/" for p in all_parts]
    else:
        r = subprocess.run(["git", "diff", "--name-only", base, head], capture_output=True, text=True, check=True)
        files = r.stdout.split()
    parts = sorted({m.group(1) for f in files if (m := PART.match(f)) and m.group(1) in all_parts})
    if with_example and any(f.startswith(("kit/", "render/", "examples/", "requirements.txt")) for f in files):
        parts.append("examples/part1")
    print(json.dumps(parts))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0], args[1], "--with-example" in sys.argv)
