#!/usr/bin/env python3
"""Draw the map of projects at the top of the page, and the contour lines on
the contact block.

Every project is a hill. The more commits it has, the taller and wider its hill
(on a log scale, so a new project still shows up). The terrain is sampled on a
grid, marching squares traces a line at each height, and the lines are smoothed
and simplified. Every fifth line is an "index" contour, drawn a little stronger,
like on a real map.

There are two versions of the map: a wide one for computers and a tall one for
phones, with the hills arranged to fit each. This script writes:

  map-wide.svg, map-tall.svg   the contour lines
  contact-contours.svg         the wide map's lines in paper colour
  index.html                   the place names, between <!-- map:start --> and
                               <!-- map:end -->, positioned over the hills

Run from the repo root:  python3 scripts/contours.py
To add a project or change its size, edit PLACES and run it again.
"""
import math
import re
from pathlib import Path

STEP = 5                  # grid spacing in px: smaller = smoother, bigger file
LEVELS = 30               # number of contour lines
LINE = "#8f9bae"          # ordinary contours: blue-grey
INDEX = "#25437a"         # every fifth contour: ink blue
PAPER = "#f3f1ec"

WIDE = (1600, 720)
TALL = (800, 1040)

# name, link, commits, major?, (x, y) on the wide map, (x, y) on the tall map
PLACES = [
    ("LifeOS",          "#lifeos",      123, True,  (1060, 290), (520, 300)),
    ("journalOS",       "#journalos",    55, True,  (560, 360),  (230, 530)),
    ("White Horse Inn", "#white-horse",  20, True,  (1370, 520), (560, 770)),
    ("Grove",           "#grove",         3, True,  (200, 230),  (175, 175)),
    ("Homestead",       "#homestead",     2, True,  (290, 560),  (170, 870)),
    ("Spec Book",       "#spec-book",     9, False, (850, 590),  (360, 985)),
    ("Ag47",            "#ag47",          2, False, (1450, 140), (660, 110)),
    ("hq",              "#hq",            1, False, (760, 130),  (400, 90)),
    ("sites",           "#sites",         1, False, (1130, 640), (640, 520)),
]

# Unnamed low ground between the projects, so the map isn't empty in between
FOOTHILLS = {
    WIDE: [(380, 110, 120, 0.07), (720, 500, 140, 0.08), (1290, 90, 120, 0.07),
           (1580, 690, 120, 0.08), (40, 690, 120, 0.07), (930, 440, 110, 0.09)],
    TALL: [(60, 380, 100, 0.07), (770, 300, 90, 0.07), (430, 680, 110, 0.08),
           (770, 1000, 100, 0.07), (30, 1010, 90, 0.06)],
}


def hills(size):
    """(x, y, spread, height) for every hill on one version of the map."""
    top = math.log(1 + max(p[2] for p in PLACES))
    out = []
    for _, _, commits, major, wide, tall in PLACES:
        h = 0.18 + 0.82 * math.log(1 + commits) / top
        spread = (38 + 92 * h) * (1 if size == WIDE else 0.85)
        x, y = wide if size == WIDE else tall
        out.append((x, y, spread, h))
    return out + FOOTHILLS[size]


def height_fn(bumps):
    def height(x, y):
        h = sum(a * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (2 * s * s)) for bx, by, s, a in bumps)
        # gentle ripples so the lines aren't perfect ellipses
        h += 0.03 * math.sin(x / 61 + 1.3) * math.cos(y / 47 - 0.4)
        h += 0.018 * math.sin((x + y) / 33)
        return h
    return height


def trace(grid, nx, ny, level):
    """Marching squares. Returns a list of polylines (lists of (x, y))."""
    def point(edge):
        (i0, j0), (i1, j1) = edge
        a, b = grid[j0][i0], grid[j1][i1]
        t = (level - a) / (b - a)
        return ((i0 + t * (i1 - i0)) * STEP, (j0 + t * (j1 - j0)) * STEP)

    segs = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            tl, tr = (i, j), (i + 1, j)
            bl, br = (i, j + 1), (i + 1, j + 1)
            c = [grid[p[1]][p[0]] > level for p in (tl, tr, br, bl)]
            top, right, bottom, left = (tl, tr), (tr, br), (bl, br), (tl, bl)
            k = c[0] * 8 + c[1] * 4 + c[2] * 2 + c[3]
            if k in (0, 15):
                continue
            centre = (grid[j][i] + grid[j][i + 1] + grid[j + 1][i] + grid[j + 1][i + 1]) / 4 > level
            table = {
                1: [(left, bottom)], 2: [(bottom, right)], 3: [(left, right)],
                4: [(top, right)], 6: [(top, bottom)], 7: [(left, top)],
                8: [(left, top)], 9: [(top, bottom)], 11: [(top, right)],
                12: [(left, right)], 13: [(bottom, right)], 14: [(left, bottom)],
                5: [(left, top), (bottom, right)] if not centre else [(left, bottom), (top, right)],
                10: [(left, bottom), (top, right)] if not centre else [(left, top), (bottom, right)],
            }
            segs += table[k]

    # Join segments that share an edge into polylines
    ends = {}
    for n, (a, b) in enumerate(segs):
        ends.setdefault(a, []).append(n)
        ends.setdefault(b, []).append(n)
    used = [False] * len(segs)
    lines = []
    for n in range(len(segs)):
        if used[n]:
            continue
        used[n] = True
        chain = list(segs[n])
        for grow_end in (True, False):
            while True:
                tip = chain[-1] if grow_end else chain[0]
                nxt = next((m for m in ends[tip] if not used[m]), None)
                if nxt is None:
                    break
                used[nxt] = True
                a, b = segs[nxt]
                other = b if a == tip else a
                chain.append(other) if grow_end else chain.insert(0, other)
        lines.append([point(e) for e in chain])
    return lines


def chaikin(pts, closed, rounds=2):
    for _ in range(rounds):
        out = [] if closed else [pts[0]]
        n = len(pts)
        for i in range(n if closed else n - 1):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
            out += [(0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1), (0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1)]
        if not closed:
            out.append(pts[-1])
        pts = out
    return pts


def simplify(pts, tol=0.5):
    """Ramer-Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    dx, dy = x1 - x0, y1 - y0
    norm = math.hypot(dx, dy) or 1e-9
    far, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x1 * y0 - y1 * x0) / norm
        if d > far:
            far, idx = d, i
    if far <= tol:
        return [pts[0], pts[-1]]
    return simplify(pts[: idx + 1], tol)[:-1] + simplify(pts[idx:], tol)


def contours(size):
    w, h = size
    height = height_fn(hills(size))
    nx, ny = w // STEP + 1, h // STEP + 1
    grid = [[height(i * STEP, j * STEP) for i in range(nx)] for j in range(ny)]
    top = max(max(r) for r in grid)
    paths = []
    for n in range(1, LEVELS + 1):
        level = top * n / (LEVELS + 1)
        d = []
        for line in trace(grid, nx, ny, level):
            if len(line) < 4:
                continue
            closed = math.dist(line[0], line[-1]) < 1e-6
            pts = simplify(chaikin(line[:-1] if closed else line, closed))
            d.append("M" + " ".join(f"{x:.0f} {y:.0f}" for x, y in pts) + ("Z" if closed else ""))
        if d:
            cls = "ix" if n % 5 == 0 else "c"
            paths.append(f'<path class="{cls}" d="{"".join(d)}"/>')
    return f'<g stroke-linecap="round" stroke-linejoin="round">{"".join(paths)}</g>'


def svg(size, style, lines):
    w, h = size
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none">\n'
            f'<style>{style}</style>\n{lines}\n</svg>\n')


def summit(size, x, y, reach=45):
    """The highest point near (x, y): neighbouring hills and the ripples nudge
    each peak a little away from where it was placed."""
    height = height_fn(hills(size))
    return max(((x + dx, y + dy) for dx in range(-reach, reach + 1, 3) for dy in range(-reach, reach + 1, 3)),
               key=lambda p: height(*p))


def places_html():
    """The place names over the map, positioned as percentages of each version."""
    ww, wh = WIDE
    tw, th = TALL
    rows = []
    for name, href, _, major, wide, tall in PLACES:
        (x, y), (mx, my) = summit(WIDE, *wide), summit(TALL, *tall)
        pos = (f"--x:{100 * x / ww:.2f}%;--y:{100 * y / wh:.2f}%;"
               f"--mx:{100 * mx / tw:.2f}%;--my:{100 * my / th:.2f}%")
        cls = "place place-major" if major else "place"
        rows.append(f'            <li class="{cls}" style="{pos}"><a href="{href}">{name}</a></li>')
    return "\n".join(rows)


def main():
    root = Path(__file__).resolve().parent.parent
    on_paper = f".c{{stroke:{LINE};stroke-opacity:.55;stroke-width:1}}.ix{{stroke:{INDEX};stroke-opacity:.5;stroke-width:1.4}}"
    on_blue = f".c{{stroke:{PAPER};stroke-opacity:.12;stroke-width:1}}.ix{{stroke:{PAPER};stroke-opacity:.26;stroke-width:1.4}}"

    wide = contours(WIDE)
    files = {
        "map-wide.svg": svg(WIDE, on_paper, wide),
        "map-tall.svg": svg(TALL, on_paper, contours(TALL)),
        "contact-contours.svg": svg(WIDE, on_blue, wide),
    }
    for name, text in files.items():
        (root / name).write_text(text)
        print(f"wrote {name}: {len(text) / 1024:.0f} KB")

    index = root / "index.html"
    html = index.read_text()
    new, n = re.subn(r"(<!-- map:start -->).*?(\n[ \t]*<!-- map:end -->)",
                     lambda m: m.group(1) + "\n" + places_html() + m.group(2), html, flags=re.S)
    if n != 1:
        raise SystemExit("index.html needs one <!-- map:start --> … <!-- map:end --> block")
    index.write_text(new)
    print(f"updated {len(PLACES)} place names in index.html")


if __name__ == "__main__":
    main()
