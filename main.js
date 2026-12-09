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
// Live project details from GitHub's public API.
// No token: 60 requests/hour per visitor, so results are cached for the
// session. If anything fails, the static text in the HTML stays as it is.
// ---------------------------------------------------------------------------
(function github() {
  const OWNER = "conor-mcnally";
  const CACHE_KEY = "gh-cache-v1";
  const CACHE_MS = 30 * 60 * 1000;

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

  const getJSON = (path) =>
    fetch(`https://api.github.com/${path}`, { headers: { Accept: "application/vnd.github+json" } })
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)));

  async function load() {
    try {
      const cached = JSON.parse(sessionStorage.getItem(CACHE_KEY) || "null");
      if (cached && Date.now() - cached.at < CACHE_MS) return cached.data;
    } catch {}

    const repos = [...new Set([...repoEls].map((el) => el.dataset.repo))];
    const releases = [...new Set([...releaseEls].map((el) => el.dataset.release))];
    const data = { pushed: {}, release: {} };

    await Promise.all([
      ...repos.map((r) => getJSON(`repos/${OWNER}/${r}`).then((j) => { data.pushed[r] = j.pushed_at; }).catch(() => {})),
      ...releases.map((r) => getJSON(`repos/${OWNER}/${r}/releases/latest`).then((j) => { data.release[r] = j.tag_name; }).catch(() => {})),
    ]);

    try { sessionStorage.setItem(CACHE_KEY, JSON.stringify({ at: Date.now(), data })); } catch {}
    return data;
  }

  load().then(({ pushed, release }) => {
    repoEls.forEach((el) => {
      const iso = pushed[el.dataset.repo];
      if (!iso) return;
      el.textContent = `updated ${ago(iso)}`;
      el.title = new Date(iso).toLocaleString();
    });
    releaseEls.forEach((el) => {
      const tag = release[el.dataset.release];
      if (tag) el.textContent = tag.startsWith("v") ? tag : `v${tag}`;
    });
  });
})();
