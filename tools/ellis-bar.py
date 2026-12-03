#!/usr/bin/env python3
"""Ellis Knowledge Studio bar for the chess site.

Puts a slim strip at the very top of every chess page linking to the rest of
Ellis Knowledge Studio: the main site, the Classroom, the shop, Studio and Web.

Usage:
  python3 tools/ellis-bar.py          # add or refresh the strip on every page
  python3 tools/ellis-bar.py --check  # fail if any page is missing it / out of date

The strip sits between <!-- ELLIS-BAR:START --> and <!-- ELLIS-BAR:END --> and is
replaced wholesale each run, so edit it here, never by hand in the pages. New
pages copied from an existing page carry it along; run this script after adding one.
Skips notes-* folders, coach/demo and the tools/docs folders.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!-- ELLIS-BAR:START -->", "<!-- ELLIS-BAR:END -->"
SKIP_DIRS = {".git", ".github", "tools", "docs", "node_modules"}
SKIP_PAGES = {"coach/demo/index.html"}

LINKS = [
    ("Classroom", "https://classroom.ellisknowledgestudio.com/", "Free learning tools for kids"),
    ("Shop", "https://ellisknowledgestudio.com/educational-resources", "Printable packs"),
    ("Studio", "https://studio.ellisknowledgestudio.com/", "Voiceover and translation"),
    ("Web", "https://web.ellisknowledgestudio.com/", "Websites for local businesses"),
]

BLOCK = START + """
<style>
#ellis-bar,#ellis-bar *{box-sizing:border-box}
#ellis-bar{background:#0b0d09;border-bottom:1px solid #333c2b;font:500 12px/1.4 'JetBrains Mono',ui-monospace,Menlo,Consolas,monospace;letter-spacing:.02em;color:#8c9482;text-transform:none}
#ellis-bar .eb-in{max-width:1180px;margin:0 auto;padding:6px 18px;display:flex;flex-wrap:wrap;align-items:center;gap:2px 14px}
#ellis-bar a{color:#8c9482;text-decoration:none;white-space:nowrap;border-bottom:1px solid transparent;padding:2px 0;font:inherit;background:none}
#ellis-bar a:hover,#ellis-bar a:focus-visible{color:#efe7d2;border-bottom-color:#c9a24b}
#ellis-bar .eb-home{color:#c9a24b;margin-right:auto}
#ellis-bar .eb-links a:first-child{color:#efe7d2}
#ellis-bar .eb-links{display:flex;flex-wrap:wrap;gap:2px 14px}
@media (max-width:600px){#ellis-bar .eb-in{padding:6px 12px}#ellis-bar .eb-home{flex-basis:100%}}
@media print{#ellis-bar{display:none}}
</style>
<div id="ellis-bar" role="navigation" aria-label="Ellis Knowledge Studio"><div class="eb-in">
  <a class="eb-home" href="https://ellisknowledgestudio.com/">&larr; Ellis Knowledge Studio</a>
  <span class="eb-links">@@LINKS@@</span>
</div></div>
""".replace("@@LINKS@@", "".join('<a href="%s" title="%s">%s</a>' % (u, t, n) for n, u, t in LINKS)) + END


def pages():
    for dirpath, dirs, files in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("notes-"))
        for f in sorted(files):
            if f.endswith(".html"):
                rel = os.path.relpath(os.path.join(dirpath, f), ROOT).replace(os.sep, "/")
                if rel not in SKIP_PAGES:
                    yield rel


def apply(rel):
    path = os.path.join(ROOT, rel)
    h = open(path, encoding="utf-8", newline="").read()
    if "<body" not in h:
        return h  # fragments / partials
    eol = "\r\n" if "\r\n" in h else "\n"
    block = BLOCK.replace("\n", eol)
    h = re.sub(r"(\r?\n)?%s.*?%s(\r?\n)?" % (re.escape(START), re.escape(END)), lambda m: eol, h, flags=re.S)
    m = re.search(r"<body[^>]*>", h)
    return h[:m.end()] + eol + block + h[m.end():]


def main():
    check = "--check" in sys.argv
    bad = []
    for rel in pages():
        path = os.path.join(ROOT, rel)
        old = open(path, encoding="utf-8", newline="").read()
        new = apply(rel)
        if new != old:
            if check:
                bad.append(rel)
            else:
                open(path, "w", encoding="utf-8", newline="").write(new)
                print("ellis bar ->", rel)
    if check and bad:
        sys.exit("ERROR: Ellis bar missing or out of date on: " + ", ".join(bad) + "\nRun: python3 tools/ellis-bar.py")
    print("OK")


if __name__ == "__main__":
    main()
