"""Save the GitHub details the portfolio shows into a JSON file.

Run by .github/workflows/deploy.yml on every push and once a day, so visitors'
browsers never have to contact GitHub themselves.

It reads which repos to look up from index.html (data-repo="…" and
data-release="…"), so adding a project only means adding the attribute.

Usage: python3 scripts/github_data.py <index.html> <output.json>
Set GITHUB_TOKEN for higher API rate limits (the workflow does this).
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

OWNER = "conor-mcnally"


def get(path):
    req = urllib.request.Request(f"https://api.github.com/{path}")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "portfolio-build")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def main(index_path, out_path):
    html = open(index_path, encoding="utf-8").read()
    repos = sorted(set(re.findall(r'data-repo="([^"]+)"', html)))
    releases = sorted(set(re.findall(r'data-release="([^"]+)"', html)))

    data = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pushed": {},
        "release": {},
    }
    problems = []

    for repo in repos:
        try:
            data["pushed"][repo] = get(f"repos/{OWNER}/{repo}")["pushed_at"]
        except (urllib.error.URLError, KeyError) as e:
            problems.append(f"{repo}: {e}")

    for repo in releases:
        try:
            data["release"][repo] = get(f"repos/{OWNER}/{repo}/releases/latest")["tag_name"]
        except (urllib.error.URLError, KeyError) as e:
            problems.append(f"{repo} release: {e}")

    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

    print(json.dumps(data, indent=2))
    # A failed lookup isn't fatal: the page keeps its built-in text for that item.
    for p in problems:
        print(f"::warning::Couldn't fetch {p}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
