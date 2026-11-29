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

## Rules

- Every change follows [docs/CHANGE_CONTROL.md](docs/CHANGE_CONTROL.md). `main` is protected.
- No phone number anywhere on the site. The résumé shows `REDACTED`.
- Site copy stays location-neutral.
- Never commit tokens or secrets.
