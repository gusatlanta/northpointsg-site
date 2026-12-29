"""SHORT_TITLES_v1: keep page titles at 60 characters or less so Google does not cut them off.
Run from the repo root after any page build: python tools/short_titles.py"""
import html, io, pathlib, re, sys

SWAPS = [("Recruiting & Staffing", "Staffing"), ("Recruiters & Staffing", "Staffing"), (", GA", ""),
         (" and ", " & "), ("Temp, Temp-to-Hire", "Temp"), (" in Metro Atlanta", " in Atlanta")]


def short(t):
    parts = t.split(" | ")
    while len(" | ".join(parts)) > 60 and len(parts) > 1:
        parts.pop()
    s = " | ".join(parts)
    for a, b in SWAPS:
        if len(s) > 60:
            s = s.replace(a, b)
    return s


def run(root="."):
    changed, left = 0, []
    for p in pathlib.Path(root).rglob("*.html"):
        if any(x in p.parts for x in ("node_modules", ".git", "tests", "dist")):
            continue
        t = io.open(p, encoding="utf-8", newline="").read()
        m = re.search(r"<title>(.*?)</title>", t, re.S)
        if not m:
            continue
        raw = m.group(1)
        old = html.unescape(raw.strip())
        if len(old) <= 60:
            continue
        new = short(old)
        if len(new) > 60:
            left.append((str(p), new))
        if new == old:
            continue
        enc = html.escape(new, quote=False) if "&amp;" in raw else new
        t = t.replace("<title>" + raw + "</title>", "<title>" + enc + "</title>")
        t = t.replace('content="' + raw + '"', 'content="' + enc + '"')
        io.open(p, "w", encoding="utf-8", newline="").write(t)
        changed += 1
    return changed, left


if __name__ == "__main__":
    c, left = run(sys.argv[1] if len(sys.argv) > 1 else ".")
    print("shortened", c, "still long", len(left))
    for f, s in left[:8]:
        print("  ", f, "|", s)
