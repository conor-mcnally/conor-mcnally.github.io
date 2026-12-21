# Portfolio

Personal portfolio site, live at https://conor-mcnally.github.io/. Plain HTML, CSS and a little JavaScript, no build step.

- `index.html` – the page
- `styles.css` – paper/ink/blue theme (colours are CSS variables near the top)
- `main.js` – footer year, email + copy button, "updated …" details read from `github.json`
- `404.html` – page shown for any missing address
- `fonts/` – self-hosted fonts (Instrument Serif, Inter, JetBrains Mono) and their licences
- `og.png` – preview image shown when the link is shared
- `hero-contours.svg`, `contact-contours.svg` – the topographic lines behind the title and the contact block, drawn by `scripts/contours.py` (edit the hill or colours there and re-run it)
- `favicon.svg`, `robots.txt`, `sitemap.xml`

Preview locally: `python3 -m http.server 8000`, then open http://localhost:8000.

Publishing: `.github/workflows/deploy.yml` publishes the site on every push to `main`, once a day, and when run by hand from the Actions tab. Each run saves the latest GitHub details (last-updated dates, LifeOS version) to `github.json` with `scripts/github_data.py`, so visitors' browsers never contact GitHub. Locally there's no `github.json`, so the page shows its built-in text.
