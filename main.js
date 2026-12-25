// Footer year
document.getElementById("year").textContent = new Date().getFullYear();

// ---------------------------------------------------------------------------
// Email: put together here so scrapers reading the raw HTML don't see it.
// ---------------------------------------------------------------------------
(function email() {
  const link = document.getElementById("email");
  const copyBtn = document.getElementById("copy-email");
  const status = document.getElementById("copied");
  if (!link) return;

  const address = `${link.dataset.user}@${link.dataset.domain}`;
  link.href = `mailto:${address}`;
  document.getElementById("email-text").textContent = address;

  if (!copyBtn) return;
  copyBtn.hidden = false;
  const label = copyBtn.querySelector("span");
  let timer;

  copyBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(address);
      label.textContent = "Copied";
      status.textContent = `${address} copied to your clipboard`;
    } catch {
      // Clipboard blocked (old browser or insecure context): select the text instead
      const range = document.createRange();
      range.selectNodeContents(document.getElementById("email-text"));
      const sel = window.getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      label.textContent = "Press ⌘C / Ctrl+C";
    }
    clearTimeout(timer);
    timer = setTimeout(() => {
      label.textContent = "Copy email";
      status.textContent = "";
    }, 2200);
  });
})();

// ---------------------------------------------------------------------------
// Project details from GitHub ("updated 2 days ago", latest LifeOS version).
// A daily GitHub Actions job saves them to github.json next to this page
// (see scripts/github_data.py), so the browser never contacts GitHub.
// If the file is missing (e.g. previewing locally), the HTML's text stays.
// ---------------------------------------------------------------------------
(function github() {
  const repoEls = document.querySelectorAll("[data-repo]");
  const releaseEls = document.querySelectorAll("[data-release]");
  if (!repoEls.length && !releaseEls.length) return;

  const ago = (iso) => {
    const secs = (Date.now() - new Date(iso).getTime()) / 1000;
    const units = [["year", 31536000], ["month", 2592000], ["week", 604800], ["day", 86400], ["hour", 3600], ["minute", 60]];
    const rtf = new Intl.RelativeTimeFormat("en", { numeric: "auto" });
    for (const [unit, s] of units) {
      if (secs >= s) return rtf.format(-Math.floor(secs / s), unit);
    }
    return "just now";
  };

  fetch("github.json", { cache: "no-cache" })
    .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
    .then(({ pushed = {}, release = {} }) => {
      repoEls.forEach((el) => {
        const iso = pushed[el.dataset.repo];
        if (!iso) return;
        el.textContent = `Updated ${ago(iso)}`;
        el.title = new Date(iso).toLocaleString();
      });
      releaseEls.forEach((el) => {
        const tag = release[el.dataset.release];
        if (tag) el.textContent = tag.startsWith("v") ? tag : `v${tag}`;
      });
    })
    .catch(() => {});
})();

// ---------------------------------------------------------------------------
// Star chart: pointing at (or tabbing to) a project lights up its lines and
// the projects they lead to.
// ---------------------------------------------------------------------------
(function chart() {
  const field = document.querySelector(".chart-field");
  if (!field) return;
  const stars = field.querySelectorAll(".star");
  const lines = field.querySelectorAll(".constellation line");

  const light = (id) => {
    const near = new Set([id]);
    lines.forEach((l) => {
      const on = l.dataset.a === id || l.dataset.b === id;
      l.classList.toggle("lit", on);
      if (on) near.add(l.dataset.a).add(l.dataset.b);
    });
    stars.forEach((s) => s.classList.toggle("lit", near.has(s.dataset.id)));
    field.dataset.lit = id;
  };
  const clear = () => {
    delete field.dataset.lit;
    field.querySelectorAll(".lit").forEach((el) => el.classList.remove("lit"));
  };

  stars.forEach((s) => {
    const a = s.querySelector("a");
    a.addEventListener("pointerenter", () => light(s.dataset.id));
    a.addEventListener("pointerleave", clear);
    a.addEventListener("focus", () => light(s.dataset.id));
    a.addEventListener("blur", clear);
  });
})();
