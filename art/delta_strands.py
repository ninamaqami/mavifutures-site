"""Trace single channels out of the delta drawing: a long strand for dividers and a small branching mark.

Same ink and downstream-distance pass as delta_points.py, but it keeps each pixel's upstream neighbour so a path
can be walked from any tip back to the source. Writes strands.json (path data) and two preview SVGs.
"""
import heapq
import json
import math
import subprocess
import sys

SRC, OUT_DIR = sys.argv[1], sys.argv[2]
W, H = 960, 540
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", SRC, "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo",
                      "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
lum = [0.299 * raw[i] + 0.587 * raw[i + 1] + 0.114 * raw[i + 2] for i in range(0, len(raw), 3)]
bg = sorted(lum)[int(len(lum) * 0.9)]
dark = sorted(lum)[int(len(lum) * 0.002)]
ink = [max(0.0, min(1.0, (bg - v) / (bg - dark))) for v in lum]
w2, h2 = W // 2, H // 2
ink2 = [max(ink[(2 * y) * W + 2 * x], ink[(2 * y) * W + 2 * x + 1], ink[(2 * y + 1) * W + 2 * x], ink[(2 * y + 1) * W + 2 * x + 1])
        for y in range(h2) for x in range(w2)]
for y in range(0, int(0.2 * h2)):          # labels and marks along the top
    for x in range(int(0.5 * w2), w2):
        ink2[y * w2 + x] = 0.0
cost = [1.0 / (0.03 + v * v) for v in ink2]
INF = 1e18
dist = [INF] * (w2 * h2)
prev = [-1] * (w2 * h2)
heap = []
for y in range(int(0.12 * h2), int(0.42 * h2)):
    for x in range(int(0.975 * w2), w2):
        if ink2[y * w2 + x] > 0.3:
            dist[y * w2 + x] = 0.0
            heap.append((0.0, y * w2 + x))
heapq.heapify(heap)
NB = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (1, 1, 1.414)]
while heap:
    d, k = heapq.heappop(heap)
    if d > dist[k]:
        continue
    x, y = k % w2, k // w2
    for dx, dy, step in NB:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w2 and 0 <= ny < h2:
            nk = ny * w2 + nx
            nd = d + step * 0.5 * (cost[k] + cost[nk])
            if nd < dist[nk]:
                dist[nk] = nd
                prev[nk] = k
                heapq.heappush(heap, (nd, nk))


def tip_in(x0, y0, x1, y1, thresh=0.5):
    """The strongest-ink pixel in the box that lies furthest downstream."""
    best, bk = -1.0, -1
    for y in range(int(y0 * h2), int(y1 * h2)):
        for x in range(int(x0 * w2), int(x1 * w2)):
            k = y * w2 + x
            if ink2[k] > thresh and dist[k] < INF and dist[k] > best:
                best, bk = dist[k], k
    return bk


def walk(k, stop=None):
    """Pixels from a tip upstream to the source, or until the path meets `stop`."""
    out = []
    while k != -1:
        out.append((k % w2, k // w2))
        if stop is not None and k in stop:
            break
        k = prev[k]
    return out


def smooth(pts, win=7):
    n = len(pts)
    out = []
    for i in range(n):
        a, b = max(0, i - win), min(n, i + win + 1)
        out.append((sum(p[0] for p in pts[a:b]) / (b - a), sum(p[1] for p in pts[a:b]) / (b - a)))
    out[0], out[-1] = pts[0], pts[-1]
    return out


def rdp(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = pts[a], pts[b]
        dx, dy = bx - ax, by - ay
        d = math.hypot(dx, dy) or 1.0
        worst, wi = 0.0, -1
        for j in range(a + 1, b):
            dd = abs((pts[j][0] - ax) * dy - (pts[j][1] - ay) * dx) / d
            if dd > worst:
                worst, wi = dd, j
        if worst > tol:
            keep[wi] = True
            stack += [(a, wi), (wi, b)]
    return [p for p, kp in zip(pts, keep) if kp]


def curve(pts):
    """A smooth path through the points (Catmull-Rom as cubic Béziers), source first."""
    if len(pts) < 3:
        return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    P = [pts[0]] + list(pts) + [pts[-1]]
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    return d


# ---- the strand: one channel from the source to a far tip, with a few short side channels ------------------
main_tip = tip_in(0.02, 0.30, 0.12, 0.62)
main = walk(main_tip)[::-1]                      # source first
on_main = {y * w2 + x for x, y in main}
side_tips = [tip_in(0.10, 0.06, 0.30, 0.30), tip_in(0.36, 0.20, 0.50, 0.40), tip_in(0.24, 0.78, 0.44, 0.98),
             tip_in(0.46, 0.70, 0.60, 0.95), tip_in(0.62, 0.62, 0.76, 0.85), tip_in(0.04, 0.60, 0.20, 0.80)]
sides = []
for t in side_tips:
    if t == -1:
        continue
    p = walk(t, on_main)[::-1]                   # joins the main path first
    if 14 < len(p):
        sides.append(p[:150])
xs = [p[0] for p in main]
ys = [p[1] for p in main]
x0, x1, ym = min(xs), max(xs), (min(ys) + max(ys)) / 2
VW, VH = 1200.0, 120.0
ky = min(0.9, (VH - 28) / (max(ys) - min(ys)))


def to_strand(p):
    # mirrored so the source sits on the left and the channel runs to the right
    return ((x1 - p[0]) / (x1 - x0) * VW, VH / 2 + (p[1] - ym) * ky)


strand_main = rdp([to_strand(p) for p in smooth(main)], 0.5)
strand_sides = []
for p in sides:
    q = []
    for v in smooth(p, 4):
        x, y = to_strand(v)
        if not (9.0 <= y <= VH - 9.0) or len(q) > 70:   # a side channel stops before it leaves the band
            break
        q.append((x, y))
    if len(q) > 10:
        strand_sides.append(rdp(q, 0.5))

# ---- the mark: the trunk and its main branches, turned so the source is at the top ---------------------------
mark_tips = [tip_in(0.02, 0.30, 0.12, 0.62), tip_in(0.10, 0.06, 0.30, 0.30), tip_in(0.24, 0.78, 0.44, 0.98),
             tip_in(0.46, 0.72, 0.60, 0.95), tip_in(0.04, 0.62, 0.20, 0.82), tip_in(0.34, 0.14, 0.52, 0.40),
             tip_in(0.62, 0.62, 0.76, 0.88)]
trunk = walk(mark_tips[0])[::-1]
seen = {y * w2 + x for x, y in trunk}
branches = [trunk]
for t in mark_tips[1:]:
    if t == -1:
        continue
    p = walk(t, seen)[::-1]
    if len(p) > 20:
        branches.append(p)
        seen |= {y * w2 + x for x, y in p}
allp = [q for b in branches for q in b]
bx0, bx1 = min(q[0] for q in allp), max(q[0] for q in allp)
by0, by1 = min(q[1] for q in allp), max(q[1] for q in allp)
MS = 64.0
span = max(bx1 - bx0, by1 - by0)


def to_mark(p):
    # quarter turn: the source (right of the drawing) goes to the top, branches fan downward
    u = (p[1] - by0) / span
    v = (bx1 - p[0]) / span
    uw = (by1 - by0) / span
    return (6 + (u + (1 - uw) / 2) * (MS - 12), 6 + v * (MS - 12))


mark = [rdp([to_mark(q) for q in smooth(b, 9)], 0.35) for b in branches]

json.dump({"strand": {"viewBox": [VW, VH], "main": curve(strand_main), "sides": [curve(s) for s in strand_sides]},
           "mark": {"viewBox": [MS, MS], "paths": [curve(m) for m in mark]}},
          open(f"{OUT_DIR}/strands.json", "w"), indent=1)

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {VW:.0f} {VH:.0f}" fill="none" stroke="#1A57D1" stroke-linecap="round" stroke-linejoin="round">'
       f'<path d="{curve(strand_main)}" stroke-width="1.6"/>' + "".join(f'<path d="{curve(s)}" stroke-width="1.1" stroke-opacity="0.7"/>' for s in strand_sides) + "</svg>")
open(f"{OUT_DIR}/strand-preview.svg", "w").write(svg)
widths = [5.2] + [3.4] * (len(mark) - 1)
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {MS:.0f} {MS:.0f}" fill="none" stroke="#1A57D1" stroke-linecap="round" stroke-linejoin="round">'
       + "".join(f'<path d="{curve(m)}" stroke-width="{w}"/>' for m, w in zip(mark, widths)) + "</svg>")
open(f"{OUT_DIR}/mark-preview.svg", "w").write(svg)
print("main", len(main), "px ->", len(strand_main), "points; sides", [len(s) for s in strand_sides], "; mark branches", [len(m) for m in mark])
