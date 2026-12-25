#!/usr/bin/env python3
"""Draw the star chart of projects at the top of the page, and the mesh on the
contact block.

Every project is a star: the more commits it has, the bigger it is (on a log
scale, so a new project still shows up). Lines join projects that are actually
connected, like constellation lines. Behind them is a fine mesh like the lines
on the back of a hand: scattered points joined into small uneven cells, with a
tiny pore where lines meet.

There are two versions: a wide one for computers and a tall one for phones,
with the stars arranged to fit each. This script writes:

  chart-wide.svg, chart-tall.svg   the mesh behind the stars
  contact-mesh.svg                 the wide mesh in paper colour
  index.html                       the stars and their names between
                                   <!-- chart:start --> and <!-- chart:end -->,
                                   and the lines between <!-- links:start -->
                                   and <!-- links:end -->

Run from the repo root:  python3 scripts/chart.py
To add a project or change its size, edit STARS (and LINKS) and run it again.
"""
import math
import random
import re
from pathlib import Path

MESH = "#7d8aa0"          # the skin lines: blue-grey
PAPER = "#f3f1ec"

WIDE = (1600, 720)
TALL = (800, 1040)

# id, name, commits, major?, (x, y) on the wide chart, (x, y) on the tall chart,
# which side the name sits on (r, l, or b for below)
STARS = [
    ("lifeos",      "LifeOS",          123, True,  (1060, 260), (560, 300), "r", "r"),
    ("journalos",   "journalOS",        55, True,  (560, 450),  (250, 520), "r", "r"),
    ("white-horse", "White Horse Inn",  20, True,  (1420, 600), (560, 815), "l", "l"),
    ("grove",       "Grove",             3, True,  (230, 190),  (130, 180), "r", "r"),
    ("homestead",   "Homestead",         2, True,  (310, 590),  (150, 905), "r", "r"),
    ("spec-book",   "Spec Book",         9, False, (1330, 690), (480, 985), "l", "l"),
    ("ag47",        "Ag47",              2, False, (1450, 150), (665, 470), "l", "r"),
    ("hq",          "hq",                1, False, (700, 120),  (360, 90),  "r", "r"),
    ("sites",       "sites",             1, False, (1240, 440), (620, 630), "l", "l"),
]

# Projects that are connected, and how
LINKS = [
    ("grove", "homestead"),     # Homestead is Grove's bigger sibling
    ("spec-book", "white-horse"),  # both for No.55's cocktails
    ("ag47", "lifeos"),         # LifeOS is the studio's first product
    ("hq", "grove"),            # hq starts these…
    ("hq", "journalos"),
    ("hq", "lifeos"),
    ("hq", "sites"),
    ("sites", "white-horse"),   # …and sites keeps an eye on these
    ("sites", "lifeos"),
    ("sites", "ag47"),
]


def crossings(version):
    """Pairs of links that cross on one version of the chart."""
    where = {st[0]: st[4 + version] for st in STARS}

    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    out = []
    for i, (a, b) in enumerate(LINKS):
        for c, d in LINKS[i + 1:]:
            if {a, b} & {c, d}:
                continue
            p, q, r, t = where[a], where[b], where[c], where[d]
            if side(p, q, r) * side(p, q, t) < 0 and side(r, t, p) * side(r, t, q) < 0:
                out.append(f"{a}–{b} crosses {c}–{d}")
    return out


def magnitude(commits):
    """0 to 1: how big a project's star is."""
    top = math.log(1 + max(s[2] for s in STARS))
    return math.log(1 + commits) / top


# ---------------------------------------------------------------------------
# The mesh
# ---------------------------------------------------------------------------

def field(x, y, seed):
    """A smooth, wavy value between about -1 and 1."""
    return (math.sin(x / 173 + seed) * math.cos(y / 131 - seed * 0.7)
            + 0.6 * math.sin((x * 0.6 - y) / 97 + seed * 1.9)
            + 0.35 * math.cos((x + y * 0.8) / 61 - seed)) / 1.95


def scatter(w, h, rng, base, pad=60):
    """Bridson's Poisson-disc sampling, with a spacing that drifts across the
    sheet, so some cells are finer than others."""
    def spacing(x, y):
        return base * (1 + 0.3 * field(x, y, 2.1))

    cell = base * 0.7 / math.sqrt(2)
    cols, rows = int((w + 2 * pad) / cell) + 1, int((h + 2 * pad) / cell) + 1
    grid = {}
    pts, active = [], []

    def add(p):
        pts.append(p)
        active.append(p)
        grid[(int((p[0] + pad) / cell), int((p[1] + pad) / cell))] = p

    add((w / 2, h / 2))
    while active:
        i = rng.randrange(len(active))
        x, y = active[i]
        r = spacing(x, y)
        for _ in range(24):
            a = rng.random() * math.tau
            d = r * (1 + rng.random())
            nx, ny = x + d * math.cos(a), y + d * math.sin(a)
            if not (-pad <= nx <= w + pad and -pad <= ny <= h + pad):
                continue
            nr = spacing(nx, ny)
            gi, gj = int((nx + pad) / cell), int((ny + pad) / cell)
            reach = int(nr / cell) + 1
            ok = True
            for di in range(-reach, reach + 1):
                for dj in range(-reach, reach + 1):
                    q = grid.get((gi + di, gj + dj))
                    if q and math.dist(q, (nx, ny)) < nr:
                        ok = False
                        break
                if not ok:
                    break
            if ok:
                add((nx, ny))
                break
        else:
            active.pop(i)
    return pts


def delaunay(pts):
    """Bowyer–Watson. Returns triangles as index triples."""
    big = 1e5
    allp = pts + [(-big, -big), (big, -big), (0, big)]
    n = len(pts)

    def circ(t):
        (ax, ay), (bx, by), (cx, cy) = (allp[k] for k in t)
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        return ux, uy, (ax - ux) ** 2 + (ay - uy) ** 2

    tris = {(n, n + 1, n + 2): circ((n, n + 1, n + 2))}
    # insert in a sorted order so the bad triangles are usually recent ones
    order = sorted(range(n), key=lambda k: (int(pts[k][1] / 60), pts[k][0]))
    for k in order:
        px, py = allp[k]
        bad = [t for t, (ux, uy, r2) in tris.items() if (px - ux) ** 2 + (py - uy) ** 2 < r2]
        edges = {}
        for t in bad:
            for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                key = tuple(sorted(e))
                edges[key] = edges.get(key, 0) + 1
            del tris[t]
        for (a, b), count in edges.items():
            if count == 1:
                t = (a, b, k)
                tris[t] = circ(t)
    return [t for t in tris if max(t) < n]


def cells(pts, rng, merge):
    """Delaunay sides, with some pairs of triangles merged into four-sided
    cells by dropping their longest side."""
    edges, dropped = set(), set()
    for t in delaunay(pts):
        sides = [tuple(sorted(e)) for e in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))]
        edges.update(sides)
        if rng.random() < merge:
            dropped.add(max(sides, key=lambda e: math.dist(pts[e[0]], pts[e[1]])))
    return edges - dropped


def mesh(size, stars, seed):
    """The skin, in two scales like the real thing: fine lines making small
    cells, and deeper grooves crossing them in bigger triangles and diamonds.
    Returns (fine lines, grooves, pores); a line is (x0, y0, x1, y1, strength)."""
    w, h = size
    rng = random.Random(seed)

    def strength(x, y):
        # patchy, like skin: some areas deeper-lined than others…
        s = 0.5 + 0.62 * field(x, y, 4.7)
        # …and stronger around each project's star
        for sx, sy, m in stars:
            s += 0.4 * (0.4 + m) * math.exp(-((x - sx) ** 2 + (y - sy) ** 2) / (2 * 120 ** 2))
        return max(0.0, min(1.0, s))

    def layer(base, merge, longest):
        pts = scatter(w, h, rng, base)
        out, degree = [], {}
        for a, b in cells(pts, rng, merge):
            (x0, y0), (x1, y1) = pts[a], pts[b]
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            if math.dist((x0, y0), (x1, y1)) > longest or not (-5 <= mx <= w + 5 and -5 <= my <= h + 5):
                continue
            out.append((x0, y0, x1, y1, strength(mx, my)))
            degree[a] = degree.get(a, 0) + 1
            degree[b] = degree.get(b, 0) + 1
        return pts, out, degree

    fine_pts, fine, degree = layer(17, 0.5, 50)
    groove_pts, grooves, _ = layer(64, 0.3, 170)

    # Pores where the fine lines meet, more of them where the skin is deeper-lined
    pores = []
    for k, (x, y) in enumerate(fine_pts):
        if not (0 <= x <= w and 0 <= y <= h) or degree.get(k, 0) < 4:
            continue
        s = strength(x, y)
        if rng.random() < 0.08 + 0.35 * s:
            pores.append((x, y, 0.7 + 1.0 * rng.random() * (0.3 + s)))
    # and a few bigger ones where grooves cross
    for x, y in groove_pts:
        if 0 <= x <= w and 0 <= y <= h and rng.random() < 0.5:
            pores.append((x, y, 1.3 + 0.9 * strength(x, y)))
    return fine, grooves, pores


def mesh_svg(size, fine, grooves, pores, colour, alpha):
    """Each layer in four strengths, one path per strength, then the pores.
    alpha is ((fine low, fine high), (groove low, groove high), pores)."""
    w, h = size
    paths = []
    for lines, (lo, hi), width in ((fine, alpha[0], 0.8), (grooves, alpha[1], 1.2)):
        buckets = [[] for _ in range(4)]
        for x0, y0, x1, y1, s in lines:
            buckets[min(3, int(s * 4))].append(f"M{x0:.0f} {y0:.0f}L{x1:.0f} {y1:.0f}")
        for i, d in enumerate(buckets):
            if d:
                op = lo + (hi - lo) * i / 3
                paths.append(f'<path stroke-width="{width}" stroke-opacity="{op:.2f}" d="{"".join(d)}"/>')
    dots = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.1f}"/>' for x, y, r in pores)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}">\n'
            f'<g fill="none" stroke="{colour}" stroke-linecap="round">{"".join(paths)}</g>\n'
            f'<g fill="{colour}" fill-opacity="{alpha[2]:.2f}">{dots}</g>\n</svg>\n')


# ---------------------------------------------------------------------------
# Writing into index.html
# ---------------------------------------------------------------------------

def stars_html():
    ww, wh = WIDE
    tw, th = TALL
    rows = []
    for sid, name, commits, major, (x, y), (mx, my), side, mside in STARS:
        m = magnitude(commits)
        pos = (f"--x:{100 * x / ww:.2f}%;--y:{100 * y / wh:.2f}%;"
               f"--mx:{100 * mx / tw:.2f}%;--my:{100 * my / th:.2f}%;--m:{m:.2f}")
        cls = ["star", f"side-{side}", f"mside-{mside}"] + (["star-major"] if major else [])
        rows.append(f'            <li class="{" ".join(cls)}" data-id="{sid}" style="{pos}">'
                    f'<a href="#{sid}">{name}</a></li>')
    return "\n".join(rows)


def links_html():
    where = {s[0]: (s[4], s[5]) for s in STARS}
    out = []
    for version, (w, h) in (("wide", WIDE), ("tall", TALL)):
        i = 0 if version == "wide" else 1
        lines = []
        for a, b in LINKS:
            (x0, y0), (x1, y1) = where[a][i], where[b][i]
            lines.append(f'<line data-a="{a}" data-b="{b}" x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" pathLength="1"/>')
        out.append(f'          <svg class="constellation constellation-{version}" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
                   + "".join(lines) + "</svg>")
    return "\n".join(out)


def project_sizes(html):
    """Each project in the list gets its star's size, for the dot on its rule."""
    for sid, _, commits, *_ in STARS:
        html, n = re.subn(rf'(<article class="(?:project|mini)" id="{sid}")(?: style="[^"]*")?>',
                          rf'\1 style="--m:{magnitude(commits):.2f}">', html)
        if n != 1:
            raise SystemExit(f"index.html needs one project article with id {sid}")
    return html


def replace_block(html, name, body):
    new, n = re.subn(rf"(<!-- {name}:start -->).*?(\n[ \t]*<!-- {name}:end -->)",
                     lambda m: m.group(1) + "\n" + body + m.group(2), html, flags=re.S)
    if n != 1:
        raise SystemExit(f"index.html needs one <!-- {name}:start --> … <!-- {name}:end --> block")
    return new


def main():
    root = Path(__file__).resolve().parent.parent
    for version, label in ((0, "wide"), (1, "tall")):
        for problem in crossings(version):
            print(f"warning: on the {label} chart, {problem}")

    def starsfor(i):
        return [(s[4 + i][0], s[4 + i][1], magnitude(s[2])) for s in STARS]

    wide = mesh(WIDE, starsfor(0), seed=47)
    tall = mesh(TALL, starsfor(1), seed=55)
    on_paper = ((0.05, 0.4), (0.08, 0.4), 0.5)
    on_blue = ((0.02, 0.1), (0.04, 0.16), 0.16)
    files = {
        "chart-wide.svg": mesh_svg(WIDE, *wide, MESH, on_paper),
        "chart-tall.svg": mesh_svg(TALL, *tall, MESH, on_paper),
        "contact-mesh.svg": mesh_svg(WIDE, *wide, PAPER, on_blue),
    }
    for name, text in files.items():
        (root / name).write_text(text)
        print(f"wrote {name}: {len(text) / 1024:.0f} KB")

    index = root / "index.html"
    html = index.read_text()
    html = replace_block(html, "chart", stars_html())
    html = replace_block(html, "links", links_html())
    html = project_sizes(html)
    index.write_text(html)
    print(f"updated {len(STARS)} stars and {len(LINKS)} links in index.html")


if __name__ == "__main__":
    main()
