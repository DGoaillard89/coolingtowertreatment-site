#!/usr/bin/env python3
"""Render a 1200x630 OG image for one or more blog posts (LOCAL ONLY: needs Google Chrome).

    python3 _tools/og_post.py <slug> [<slug> ...]     # or --all

Writes _tools/og-posts/<slug>.png from the _tools/og.html card, with the post title as the headline and its tag
in the spec strip. Commit the PNG. build.py copies it to assets/og/ only once the post is published, and falls
back to the default assets/og-image.png if a post has no PNG (so the CI build never needs Chrome).
"""
import html
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from posts import POSTS  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = os.path.join(HERE, "og-posts")


def card(p):
    src = open(os.path.join(HERE, "og.html")).read()
    title = html.escape(p["title"])
    # Long titles get a smaller headline so they fit in three lines.
    size = 66 if len(p["title"]) <= 48 else 56 if len(p["title"]) <= 66 else 48
    src = src.replace("font-size:66px", f"font-size:{size}px").replace("margin:70px 0 0", "margin:56px 0 0")
    src = src.replace("max-width:820px", "max-width:880px")
    src = src.replace("Cooling tower water treatment, <span>done properly.</span>", title)
    src = src.replace(
        '<div><b>Guidance</b>ACOP L8</div><div><b>Technical</b>HSG274 Part 1</div><div><b>Coverage</b>London &amp; nationwide</div>',
        f'<div><b>Blog</b>{html.escape(p["tag"])}</div><div><b>Guidance</b>ACOP L8 · HSG274</div><div><b>Web</b>coolingtowertreatment.co.uk</div>',
    )
    return src


def render(p):
    os.makedirs(OUT, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        page = os.path.join(tmp, "card.html")
        open(page, "w").write(card(p))
        out = os.path.join(OUT, p["slug"] + ".png")
        if os.path.exists(out):
            os.remove(out)
        proc = subprocess.Popen(
            [CHROME, "--headless=new", "--hide-scrollbars", "--disable-gpu", f"--user-data-dir={tmp}/profile",
             "--virtual-time-budget=4000", "--window-size=1200,630", f"--screenshot={out}", "file://" + page],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # Chrome sometimes writes the screenshot but doesn't exit, so stop it once the PNG is there.
        for _ in range(120):
            if proc.poll() is not None or (os.path.exists(out) and os.path.getsize(out) > 0):
                time.sleep(1)
                break
            time.sleep(0.5)
        proc.kill()
        proc.wait()
        if not os.path.exists(out):
            sys.exit(f"Chrome didn't write {out}")
        print("wrote", os.path.relpath(out, os.path.dirname(HERE)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    wanted = [p for p in POSTS if args == ["--all"] or p["slug"] in args]
    missing = set(args) - {p["slug"] for p in POSTS} - {"--all"}
    if missing:
        sys.exit(f"unknown slug(s): {', '.join(sorted(missing))}")
    for p in wanted:
        render(p)
