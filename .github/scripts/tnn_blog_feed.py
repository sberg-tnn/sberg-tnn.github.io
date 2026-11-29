#!/usr/bin/env python3
"""Fill the Insights section with the newest Top-Notch Network blog posts.

Read-only: it fetches the public RSS feed at https://top-notchnetwork.com/blog/rss.xml.
It never writes to the TNN site or repo. Card images are generic IT stock photos from
images/blog-pool/ (credited in images/CREDITS.md), not TNN's cover art, so the cards match
the professional page. Each post gets a stable photo: its strongest topic (keywords in title,
tags, summary) picks a pool, a hash of its slug picks the photo, and it steps to the next photo
if that would repeat either of the two previous posts by date (see assign_photos).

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


# Blog-card photo pool in images/blog-pool/ (credited in images/CREDITS.md). None of these
# are used elsewhere on the page. name -> (width, height, alt text).
PHOTOS = {
    "sec-laptop-lock": (1200, 676, "A laptop showing a security lock icon on a meeting table."),
    "sec-interface-green": (1200, 800, "A screen showing cybersecurity and data-protection interfaces in green tones."),
    "sec-analyst-screens": (1200, 800, "A security analyst typing at a keyboard in front of several data screens."),
    "sec-analyst-dark": (1200, 800, "An analyst reviewing data on multiple monitors in a dark room."),
    "ops-server-room-tech": (1200, 801, "An IT professional working at a terminal in a server room."),
    "dc-rack-blue": (1200, 798, "A blue-lit server rack in a data center."),
    "dc-server-unit": (1200, 798, "A modern server unit in a blue-lit data center."),
    "dc-rack-closeup": (1200, 798, "Close view of a server rack with blue lighting."),
    "net-fiber-yellow": (1200, 900, "Yellow fiber-optic cables connected to network equipment."),
    "net-switch-ethernet": (1200, 798, "Ethernet cables plugged into a network switch."),
    "net-switch-blue": (1200, 798, "Blue ethernet cables connected to a network switch."),
    "net-fiber-ports": (1200, 800, "Fiber-optic cables and ports in a server room."),
    "net-switch-panel": (1200, 742, "Ethernet cables connected to a switch panel in a data center."),
    "lead-office-meeting": (1200, 800, "A team meeting with laptops in a modern office."),
    "lead-team-topview": (1200, 801, "A team discussing strategy with laptops and tablets, seen from above."),
    "lead-team-analytics": (1200, 800, "Colleagues reviewing analytics on a laptop together."),
    "lead-presentation": (1200, 798, "A team presentation in a modern office."),
    "lead-whiteboard": (1200, 800, "A business leader explaining strategy at a whiteboard."),
    "lead-strategy": (1200, 800, "A senior leader discussing a project with colleagues."),
    "ai-chip-macro": (1200, 800, "Macro view of microchip components on a circuit board."),
    "ai-circuit-board": (1200, 900, "A chip on a circuit board inside a computer."),
    "ai-circuit-macro": (1200, 675, "Macro view of an electronic circuit board."),
    "dev-code-dark": (1200, 800, "A programmer writing code in a dark room."),
    "dev-laptop-code": (1200, 795, "A developer's hand on a laptop showing code."),
}

# Topic -> (keyword regex, photo pool). Pools overlap and each has 4+ photos.
# Listed order breaks score ties.
TOPICS = [
    ("security", r"secur\w*|phish\w*|hack\w*|flaws?|exploit\w*|vulnerab\w*|breach\w*|malware|ransom\w*|threat\w*",
     ["sec-laptop-lock", "sec-interface-green", "sec-analyst-screens", "sec-analyst-dark", "ops-server-room-tech", "dev-code-dark"]),
    ("ai", r"ai|artificial intelligence|agents?|agentic|mcp|copilot|llms?|automation",
     ["ai-chip-macro", "ai-circuit-board", "ai-circuit-macro", "dev-code-dark", "dev-laptop-code", "sec-interface-green"]),
    ("patching", r"patch\w*|updates?|itsm|operations|maintenance",
     ["ops-server-room-tech", "dev-laptop-code", "sec-analyst-screens", "dc-rack-blue", "net-switch-blue"]),
    ("cloud", r"cloud|outages?|microsoft 365|m365|outlook|exchange|backups?|saas|data ?cent(?:er|re)s?|servers?",
     ["dc-rack-blue", "dc-server-unit", "dc-rack-closeup", "ops-server-room-tech", "net-fiber-yellow"]),
    ("network", r"network\w*|global|infrastructure|internet|connectivity|utilities",
     ["net-switch-ethernet", "net-switch-blue", "net-fiber-ports", "net-switch-panel", "net-fiber-yellow"]),
    ("leadership", r"leader\w*|leadership|governance|teams?|trends?|strategy|culture|stewardship",
     ["lead-office-meeting", "lead-team-topview", "lead-team-analytics", "lead-presentation", "lead-whiteboard", "lead-strategy"]),
]
AVOID_PREVIOUS = 2  # a post's photo differs from the 2 posts before it, so any 3 in a row are distinct


def topic_pool(post):
    """Photo pool for the post's strongest topic (title x3, tags x2, summary x1)."""
    def hits(pattern, text):
        return len(re.findall(r"\b(?:%s)\b" % pattern, text, re.I))
    tags = " ".join(post["tags"])
    best = None
    for i, (name, pat, photos) in enumerate(TOPICS):
        score = 3 * hits(pat, post["title"]) + 2 * hits(pat, tags) + hits(pat, post["summary"])
        if score and (best is None or score > best[0]):
            best = (score, name, photos)
    return (best[1], best[2]) if best else ("general", sorted(PHOTOS))


def assign_photos(posts):
    """Give every post a stable photo. Posts are walked oldest to newest; each starts at a
    position fixed by a hash of its slug within its topic pool and steps forward only if that
    photo matches one of the previous AVOID_PREVIOUS posts. So a post's photo depends only on
    itself and older posts, and publishing a new post never changes an existing post's photo."""
    recent = []
    for p in sorted(posts, key=lambda x: (x["dt"], x["slug"])):
        topic, pool = topic_pool(p)
        start = int(hashlib.sha256(p["slug"].encode()).hexdigest(), 16) % len(pool)
        order = pool[start:] + pool[:start] + [f for f in sorted(PHOTOS) if f not in pool]
        p["photo"] = next(f for f in order if f not in recent[-AVOID_PREVIOUS:])
        p["topic"] = topic
        recent.append(p["photo"])


def card(post, photo):
    e = lambda s: html.escape(s or "", quote=True)
    w, h, alt = PHOTOS[photo]
    media = (f'<div class="media"><img src="images/blog-pool/{photo}.jpg" width="{w}" height="{h}" '
             f'loading="lazy" alt="{e(alt)}"></div>')
    chip = f'<span class="chip">{e(post["tags"][0])}</span>' if post["tags"] else ""
    return f"""          <article class="post-card">
            <a href="{e(post['link'])}" target="_blank" rel="noopener" aria-label="{e('Read “' + post['title'] + '” at the Top-Notch Network (opens in a new tab)')}">
              {media}
              <div class="body">
                <p class="post-meta">{chip}<time datetime="{post['iso']}">{e(post['date'])}</time></p>
                <h3>{e(post['title'])}</h3>
                <p>{e(post['summary'])}</p>
                <span class="post-more">Read at the Top-Notch Network<span class="arr" aria-hidden="true"> →</span></span>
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
        assign_photos(items)  # uses the whole feed so photos stay stable
        items.sort(key=lambda p: p["dt"], reverse=True)
        items = items[:COUNT]
        if not items:
            raise ValueError("feed had no usable posts")
    except Exception as e:  # noqa: BLE001
        print(f"TNN feed unavailable ({e}); keeping the committed cards.")
        return 0

    cards = []
    for p in items:
        print(f"- {p['iso']} {p['title']} -> {p['link']} [{p['topic']}: images/blog-pool/{p['photo']}.jpg]")
        cards.append(card(p, p["photo"]))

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
