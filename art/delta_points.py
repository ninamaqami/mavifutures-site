"""Turn the delta drawing into point data for the three.js scene.

Reads the drawing through ffmpeg, measures how much ink each pixel carries, samples points where the ink is,
and gives every point its distance downstream from where the trunk enters (so light can travel along the channels).
Writes delta-points.bin: uint16 x, y, distance, ink per point, plus a small preview image.
"""
import heapq
import random
import struct
import subprocess
import sys

SRC, OUT_BIN, OUT_PREVIEW = sys.argv[1], sys.argv[2], sys.argv[3]
W, H = 960, 540
N = 76000
random.seed(7)

raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", SRC, "-vf", f"scale={W}:{H}:flags=area", "-f", "rawvideo",
                      "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
lum = [0.299 * raw[i] + 0.587 * raw[i + 1] + 0.114 * raw[i + 2] for i in range(0, len(raw), 3)]
bg = sorted(lum)[int(len(lum) * 0.9)]
dark = sorted(lum)[int(len(lum) * 0.002)]
ink = [max(0.0, min(1.0, (bg - v) / (bg - dark))) for v in lum]


def blank(x0, y0, x1, y1):
    for y in range(int(y0 * H), int(y1 * H)):
        for x in range(int(x0 * W), int(x1 * W)):
            ink[y * W + x] = 0.0


blank(0.52, 0.07, 0.67, 0.17)   # the "North Sea" label
blank(0.90, 0.00, 1.00, 0.10)   # small marks top right

# distance downstream, at half resolution, cheap along ink and costly across paper
w2, h2 = W // 2, H // 2
ink2 = [max(ink[(2 * y) * W + 2 * x], ink[(2 * y) * W + 2 * x + 1], ink[(2 * y + 1) * W + 2 * x], ink[(2 * y + 1) * W + 2 * x + 1])
        for y in range(h2) for x in range(w2)]
cost = [1.0 / (0.03 + v * v) for v in ink2]
INF = 1e18
dist = [INF] * (w2 * h2)
heap = []
for y in range(int(0.12 * h2), int(0.42 * h2)):
    for x in range(int(0.975 * w2), w2):
        if ink2[y * w2 + x] > 0.3:
            dist[y * w2 + x] = 0.0
            heap.append((0.0, y * w2 + x))
heapq.heapify(heap)
print("sources", len(heap))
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
                heapq.heappush(heap, (nd, nk))
strong = sorted(dist[k] for k in range(w2 * h2) if ink2[k] > 0.45)
dmax = strong[int(len(strong) * 0.985)]
print("bg", round(bg), "dark", round(dark), "dmax", round(dmax, 1))

# sample points where the ink is
weights = [max(0.0, v - 0.09) ** 1.12 for v in ink]
cdf, acc = [], 0.0
for wv in weights:
    acc += wv
    cdf.append(acc)
import bisect
buf = bytearray()
pts = []
for _ in range(N):
    k = bisect.bisect_left(cdf, random.random() * acc)
    x, y = k % W, k // W
    fx, fy = (x + random.random()) / W, (y + random.random()) / H
    d = min(1.0, dist[min(h2 - 1, y // 2) * w2 + min(w2 - 1, x // 2)] / dmax)
    v = ink[k]
    buf += struct.pack("<4H", int(fx * 65535), int(fy * 65535), int(d * 65535), int(v * 65535))
    pts.append((fx, fy, d, v))
open(OUT_BIN, "wb").write(buf)
print("points", N, "bytes", len(buf))

# preview: points coloured by distance
img = bytearray(b"\x08\x0c\x14" * (W * H))
for fx, fy, d, v in pts:
    x, y = min(W - 1, int(fx * W)), min(H - 1, int(fy * H))
    o = (y * W + x) * 3
    img[o] = min(255, img[o] + int(40 + 215 * d * v))
    img[o + 1] = min(255, img[o + 1] + int(90 * v + 60))
    img[o + 2] = min(255, img[o + 2] + int(255 * (1 - d) * v + 40))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-i", "-", OUT_PREVIEW],
               input=bytes(img), check=True)
