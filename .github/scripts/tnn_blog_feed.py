#!/usr/bin/env python3
"""Fill the Insights section with the newest Top-Notch Network blog posts.

Read-only: it fetches the public RSS feed at https://top-notchnetwork.com/blog/rss.xml.
It never writes to the TNN site or repo. Card images are this site's own generic IT stock
photos (images/it-*.jpg, credited in images/CREDITS.md), not TNN's cover art, so the cards
match the professional page. Each post gets a photo deterministically: by topic keywords in
its title, tags and summary, then by a hash of its slug, never repeating a photo among the
cards shown.

Usage:
  python3 .github/scripts/tnn_blog_feed.py <html file>

Replaces everything between the TNN-FEED:START and TNN-FEED:END markers in the
HTML file. If the feed
cannot be fetched or parsed, the file is left untouched (the committed cards act
as the fallback) and the script still exits 0, so a TNN outage never blocks a deploy.
"""
import email.utils
import hashlib
import html
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

FEED = "https://top-notchnetwork.com/blog/rss.xml"
ALLOWED_PREFIX = "https://top-notchnetwork.com/"
COUNT = 3
UA = "seth-berg.top-notchnetwork.com feed builder"
START = "<!-- TNN-FEED:START"
END = "<!-- TNN-FEED:END -->"


def get(url, limit=5_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read(limit)


# Generic photos in images/ (see images/CREDITS.md): file -> (width, height, alt text).
PHOTOS = {
    "it-security.jpg": (1600, 1067, "Close view of a cybersecurity operations interface."),
    "it-code.jpg": (1600, 1067, "Colorful source code on a display."),
    "it-operations.jpg": (1600, 1067, "A monitor displaying systems and security-operations data."),
    "it-datacenter.jpg": (1600, 898, "Aisle of illuminated server racks in a data center."),
    "it-servers.jpg": (1600, 1067, "A corridor of server racks in a modern data center."),
    "it-network.jpg": (1600, 1065, "Network cables seated in a server rack."),
    "it-earth.jpg": (1600, 1065, "Earth at night, evoking global infrastructure and connected systems."),
    "it-collaboration.jpg": (1600, 1068, "A professional team meeting in a conference room."),
    "it-hands.jpg": (1600, 1067, "Hands at a laptop keyboard."),
    "it-workstation.jpg": (1600, 1067, "A dual-monitor workstation in a professional office."),
}

# Topic -> (keyword regex, photos in preference order). Listed order breaks ties.
TOPICS = [
    ("security", r"secur\w*|phish\w*|hack\w*|flaws?|exploit\w*|vulnerab\w*|breach\w*|malware|ransom\w*|threat\w*",
     ["it-security.jpg", "it-operations.jpg"]),
    ("ai", r"ai|a\.i\.|artificial intelligence|agents?|agentic|mcp|copilot|llms?|automation",
     ["it-code.jpg", "it-workstation.jpg"]),
    ("patching", r"patch\w*|updates?|itsm|operations|maintenance",
     ["it-operations.jpg", "it-workstation.jpg"]),
    ("cloud", r"cloud|outages?|microsoft 365|m365|outlook|exchange|backups?|saas|data ?cent(?:er|re)s?|servers?",
     ["it-datacenter.jpg", "it-servers.jpg"]),
    ("network", r"network\w*|global|infrastructure|internet|connectivity|utilities",
     ["it-network.jpg", "it-earth.jpg"]),
    ("leadership", r"leader\w*|leadership|governance|teams?|trends?|strategy|culture|stewardship",
     ["it-collaboration.jpg", "it-hands.jpg"]),
]


def pick_photo(post, used):
    """Deterministic photo for a post, skipping photos already used on the page."""
    def hits(pattern, text):
        return len(re.findall(r"\b(?:%s)\b" % pattern, text, re.I))
    tags = " ".join(post["tags"])
    ranked = []
    for i, (name, pat, photos) in enumerate(TOPICS):
        score = 3 * hits(pat, post["title"]) + 2 * hits(pat, tags) + hits(pat, post["summary"])
        if score:
            ranked.append((-score, i, photos))
    ranked.sort()
    candidates = []
    # First choice of every matching topic (best topic first), then their second choices.
    for depth in range(2):
        candidates += [photos[depth] for _, _, photos in ranked if depth < len(photos)]
    # Then every photo in an order fixed by the post's slug.
    candidates += sorted(PHOTOS, key=lambda f: hashlib.sha256((post["slug"] + f).encode()).hexdigest())
    for f in candidates:
        if f not in used:
            used.add(f)
            return f
    return candidates[0]


def card(post, photo):
    e = lambda s: html.escape(s or "", quote=True)
    w, h, alt = PHOTOS[photo]
    media = (f'<div class="media"><img src="images/{photo}" width="{w}" height="{h}" '
             f'loading="lazy" alt="{e(alt)}"></div>')
    chip = f'<span class="chip">{e(post["tags"][0])}</span>' if post["tags"] else ""
    return f"""          <article class="post-card">
            <a href="{e(post['link'])}" target="_blank" rel="noopener">
              {media}
              <div class="body">
                <p class="post-meta">{chip}<time datetime="{post['iso']}">{e(post['date'])}</time></p>
                <h3>{e(post['title'])}</h3>
                <p>{e(post['summary'])}</p>
                <span class="post-more">Read on top-notchnetwork.com<span class="sr-only"> (opens in a new tab)</span></span>
              </div>
            </a>
          </article>"""


def main(html_path):
    html_path = pathlib.Path(html_path)
    try:
        root = ET.fromstring(get(FEED))
        items = []
        for it in root.iter("item"):
            link = (it.findtext("link") or "").strip()
            title = (it.findtext("title") or "").strip()
            if not link.startswith(ALLOWED_PREFIX) or not title:
                continue
            dt = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
            summary = re.sub(r"\s+", " ", (it.findtext("description") or "").strip())
            if len(summary) > 190:
                summary = summary[:187].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
            items.append({
                "title": title, "link": link, "summary": summary, "dt": dt,
                "iso": dt.strftime("%Y-%m-%d"),
                "date": f"{dt.strftime('%b')} {dt.day}, {dt.year}",
                "tags": [c.text.strip() for c in it.findall("category") if c.text and c.text.strip()],
                "slug": re.sub(r"[^a-z0-9-]", "", link.rstrip("/").rsplit("/", 1)[-1].lower()) or "post",
            })
        items.sort(key=lambda p: p["dt"], reverse=True)
        items = items[:COUNT]
        if not items:
            raise ValueError("feed had no usable posts")
    except Exception as e:  # noqa: BLE001
        print(f"TNN feed unavailable ({e}); keeping the committed cards.")
        return 0

    cards, used = [], set()
    for p in items:
        photo = pick_photo(p, used)
        print(f"- {p['iso']} {p['title']} -> {p['link']} [images/{photo}]")
        cards.append(card(p, photo))

    text = html_path.read_text()
    s, t = text.find(START), text.find(END)
    if s < 0 or t < s:
        print("TNN-FEED markers not found; nothing changed.")
        return 0
    s = text.index("-->", s) + 3
    new = text[:s] + "\n" + "\n".join(cards) + "\n          " + text[t:]
    html_path.write_text(new)
    print(f"Wrote {len(cards)} posts into {html_path}.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
