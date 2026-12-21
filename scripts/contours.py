#!/usr/bin/env python3
"""Draw the topographic contour lines behind the hero (hero-contours.svg) and
the contact block (contact-contours.svg).

A made-up hill (a few overlapping bumps plus gentle ripples) is sampled on a
grid, marching squares traces a line at each height, and the lines are
smoothed and simplified. Every fifth line is an "index" contour, drawn a
little stronger, like on a real map. A blue pin marks the summit.

Run from the repo root:  python3 scripts/contours.py
Change BUMPS, LEVELS or the colours below and run it again.
"""
import math
from pathlib import Path

W, H = 1000, 800          # SVG size (viewBox)
STEP = 5                  # grid spacing in px: smaller = smoother, bigger file
LEVELS = 34               # number of contour lines
INK = "#3a2c20"
BLUE = "#2c4a7c"
PAPER = "#f6f2ea"

# (x, y, spread, height): the summit is the tallest bump
BUMPS = [
    (620, 560, 150, 1.00),   # summit: beside the intro text, clear of the headline
    (900, 200, 150, 0.75),
    (380, 250, 190, 0.35),
    (980, 700, 120, 0.40),
    (250, 700, 160, 0.25),
]


def height(x, y):
    h = sum(a * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (2 * s * s)) for bx, by, s, a in BUMPS)
    # gentle ripples so the lines aren't perfect ellipses
    h += 0.035 * math.sin(x / 61 + 1.3) * math.cos(y / 47 - 0.4)
    h += 0.02 * math.sin((x + y) / 33)
    return h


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


def main():
    nx, ny = W // STEP + 1, H // STEP + 1
    grid = [[height(i * STEP, j * STEP) for i in range(nx)] for j in range(ny)]
    top = max(max(r) for r in grid)
    summit = max(((i * STEP, j * STEP) for j in range(ny) for i in range(nx)), key=lambda p: height(*p))

    paths = []
    for n in range(1, LEVELS + 1):
        level = top * n / (LEVELS + 1)
        d = []
        for line in trace(grid, nx, ny, level):
            if len(line) < 4:
                continue
            closed = math.dist(line[0], line[-1]) < 1e-6
            pts = simplify(chaikin(line[:-1] if closed else line, closed))
            d.append("M" + " ".join(f"{x:.1f} {y:.1f}" for x, y in pts) + ("Z" if closed else ""))
        if d:
            cls = "ix" if n % 5 == 0 else "c"
            paths.append(f'<path class="{cls}" d="{"".join(d)}"/>')

    sx, sy = summit
    lines = f'<g stroke-linecap="round" stroke-linejoin="round">{"".join(paths)}</g>'
    root = Path(__file__).resolve().parent.parent

    # Behind the title: faint ink lines, blue index lines, and a pin on the summit
    hero = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none">
<style>
.c{{stroke:{INK};stroke-opacity:.17;stroke-width:1}}
.ix{{stroke:{BLUE};stroke-opacity:.45;stroke-width:1.5}}
.ring{{fill:none;stroke:{BLUE};stroke-width:1.6;transform-origin:{sx}px {sy}px;animation:ping 3.2s ease-out infinite}}
@keyframes ping{{0%{{transform:scale(.4);opacity:.8}}100%{{transform:scale(2.8);opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.ring{{animation:none;opacity:0}}}}
</style>
{lines}
<circle class="ring" cx="{sx}" cy="{sy}" r="10"/>
<circle cx="{sx}" cy="{sy}" r="7" fill="{BLUE}"/>
<circle cx="{sx}" cy="{sy}" r="2.6" fill="#f6f2ea"/>
</svg>
'''
    # On the ink-blue contact block: the same map in paper colour, no pin
    contact = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" fill="none">
<style>.c{{stroke:{PAPER};stroke-opacity:.12;stroke-width:1}}.ix{{stroke:{PAPER};stroke-opacity:.26;stroke-width:1.5}}</style>
{lines}
</svg>
'''
    for name, svg in (("hero-contours.svg", hero), ("contact-contours.svg", contact)):
        (root / name).write_text(svg)
        print(f"wrote {name}: {len(svg) / 1024:.0f} KB")
    print(f"{len(paths)} contours, summit at {summit}")


if __name__ == "__main__":
    main()
