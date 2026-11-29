#!/usr/bin/env python3
"""Fill the Insights section with the newest Top-Notch Network blog posts.

Read-only: it fetches the public RSS feed at https://top-notchnetwork.com/blog/rss.xml
and each post page's og:image. It never writes to the TNN site or repo.

Usage:
  python3 .github/scripts/tnn_blog_feed.py <html file> <site root>

Replaces everything between the TNN-FEED:START and TNN-FEED:END markers in the
HTML file and saves cover images under <site root>/images/blog/. If the feed
cannot be fetched or parsed, the file is left untouched (the committed cards act
as the fallback) and the script still exits 0, so a TNN outage never blocks a deploy.
"""
import email.utils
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


def og_image(page_url):
    try:
        page = get(page_url).decode("utf-8", "ignore")
    except Exception as e:  # noqa: BLE001
        print(f"  page fetch failed ({e}); using placeholder")
        return None, None
    def meta(prop):
        m = re.search(r'<meta[^>]+property="%s"[^>]+content="([^"]*)"' % re.escape(prop), page)
        return html.unescape(m.group(1)) if m else None
    img, alt = meta("og:image"), meta("og:image:alt")
    # The site-wide default social image is not a post cover; treat it as "no image".
    if img and (not img.startswith(ALLOWED_PREFIX) or "og-default" in img):
        img = None
    return img, alt


def card(post, img_src, alt):
    e = lambda s: html.escape(s or "", quote=True)
    if img_src:
        media = (f'<div class="media"><img src="{e(img_src)}" width="1200" height="630" '
                 f'loading="lazy" alt="{e(alt or post["title"])}"></div>')
    else:
        media = ('<div class="media post-ph" aria-hidden="true"><span>Top-Notch Network</span></div>')
    chip = f'<span class="chip">{e(post["tag"])}</span>' if post["tag"] else ""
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


def main(html_path, site_root):
    html_path, site_root = pathlib.Path(html_path), pathlib.Path(site_root)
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
                "tag": (it.findtext("category") or "").strip(),
            })
        items.sort(key=lambda p: p["dt"], reverse=True)
        items = items[:COUNT]
        if not items:
            raise ValueError("feed had no usable posts")
    except Exception as e:  # noqa: BLE001
        print(f"TNN feed unavailable ({e}); keeping the committed cards.")
        return 0

    img_dir = site_root / "images" / "blog"
    img_dir.mkdir(parents=True, exist_ok=True)
    cards = []
    for p in items:
        slug = p["link"].rstrip("/").rsplit("/", 1)[-1]
        slug = re.sub(r"[^a-z0-9-]", "", slug.lower()) or "post"
        src, alt = og_image(p["link"])
        local = None
        if src:
            ext = ".png" if src.lower().endswith(".png") else ".webp" if src.lower().endswith(".webp") else ".jpg"
            try:
                data = get(src)
                (img_dir / f"{slug}{ext}").write_bytes(data)
                local = f"images/blog/{slug}{ext}"
            except Exception as e:  # noqa: BLE001
                print(f"  image download failed for {slug} ({e}); using placeholder")
        print(f"- {p['iso']} {p['title']} -> {p['link']} [{'image' if local else 'placeholder'}]")
        cards.append(card(p, local, alt))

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
    sys.exit(main(*sys.argv[1:3]))
