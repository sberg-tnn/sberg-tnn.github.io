# sberg-tnn.github.io

Source for Seth Berg's personal site, served by GitHub Pages at
**https://seth-berg.top-notchnetwork.com**.

| Path | What it is |
| --- | --- |
| `/` (`index.html`, `images/`) | Professional home page |
| `/resume/` (`resume/index.html`) | Interactive terminal-style résumé |
| `CNAME` | Custom domain for GitHub Pages |
| `.github/workflows/ci.yml` | Required `build` check: assembles `_site/`, runs content and safety checks, and checks links offline |
| `.github/workflows/deploy.yml` | Deploys `main` to GitHub Pages |
| `docs/CHANGE_CONTROL.md` | How changes are proposed, approved, merged and rolled back |

The site is static HTML, CSS and JavaScript. There is no framework and no server-side code.

## Local preview

```bash
python3 -m http.server 8080
# CI and deploy publish the repo root minus .github/, docs/ and README.md
# open http://localhost:8080/ and http://localhost:8080/resume/
```

## Insights feed (TNN blog)

The Insights cards on the home page come from the Top-Notch Network blog feed
(`https://top-notchnetwork.com/blog/rss.xml`). `.github/scripts/tnn_blog_feed.py` runs in
CI and in every deploy (push to `main`, manual run, and a daily 6:17 AM MST schedule), shows the
newest 3 posts. Card photos are this site's own generic IT stock photos (`images/it-*.jpg`, see
`images/CREDITS.md`), not TNN's cover art: each post gets one by topic keywords in its title, tags
and summary (security, AI, patching, cloud, network, leadership), then by a hash of its slug, with
no repeats among the cards shown. It only reads the TNN site and never changes it. If the feed can't be reached, the cards committed between
the `TNN-FEED` markers in `index.html` are published as-is. To refresh the committed fallback,
run `python3 .github/scripts/tnn_blog_feed.py index.html` and send the result through a PR.

## Rules

- Every change follows [docs/CHANGE_CONTROL.md](docs/CHANGE_CONTROL.md). `main` is protected.
- No phone number anywhere on the site. The résumé shows `REDACTED`.
- Site copy stays location-neutral.
- Never commit tokens or secrets.
