# Portfolio

Personal portfolio site, live at https://conor-mcnally.github.io/. Plain HTML, CSS and a little JavaScript, no build step.

- `index.html` – the page
- `styles.css` – stone paper, ink and ink-blue star-chart theme (colours are CSS variables near the top)
- `main.js` – footer year, email + copy button, lighting up a star's lines on hover, "updated …" details read from `github.json`
- `404.html` – page shown for any missing address
- `fonts/` – self-hosted fonts (Archivo for everything, JetBrains Mono for the terminal pictures) and their licences
- `og.png` – preview image shown when the link is shared
- `chart-wide.svg`, `chart-tall.svg`, `contact-mesh.svg` – the star chart at the top and the lines on the contact block. Each project is a star sized by its commits, lines join projects that work together, and behind them is a fine mesh like the lines on the back of a hand (the tall version is for phones). `scripts/chart.py` draws the mesh and writes the stars and lines into `index.html`; edit `STARS` and `LINKS` there and re-run it. It warns if two lines would cross
- `favicon.svg`, `robots.txt`, `sitemap.xml`

Preview locally: `python3 -m http.server 8000`, then open http://localhost:8000.

Publishing: `.github/workflows/deploy.yml` publishes the site on every push to `main`, once a day, and when run by hand from the Actions tab. Each run saves the latest GitHub details (last-updated dates, LifeOS version) to `github.json` with `scripts/github_data.py`, so visitors' browsers never contact GitHub. Locally there's no `github.json`, so the page shows its built-in text.
