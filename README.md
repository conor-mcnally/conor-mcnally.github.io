# Portfolio

Personal portfolio site, live at https://conor-mcnally.github.io/. Plain HTML, CSS and a little JavaScript, no build step.

- `index.html` – the page
- `styles.css` – obsidian/violet theme (colours are CSS variables near the top)
- `main.js` – footer year, email + copy button, live "updated …" details from GitHub
- `404.html` – page shown for any missing address
- `fonts/` – self-hosted fonts (Instrument Serif, Inter, JetBrains Mono) and their licences
- `og.png` – preview image shown when the link is shared
- `favicon.svg`, `robots.txt`, `sitemap.xml`

Preview locally: `python3 -m http.server 8000`, then open http://localhost:8000.

Publishing: push to `main` and GitHub Pages updates the live site within a minute or so.
