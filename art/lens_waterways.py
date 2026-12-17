"""Draw each lens from its place's real waterways.

fetch  asks OpenStreetMap, through the Overpass API, for the waterways in the square around each lens's centre.
build  sizes every stretch of water by how far the river has already run, thins the arms of a delta, and samples
       points along the channels: more and darker where the water is bigger. For each lens it writes NN.bin
       (uint16 x, y, depth, ink per point) and NN-preview.png. Needs ffmpeg for the preview.

python3 art/lens_waterways.py fetch art/lenses.json <data-dir>
python3 art/lens_waterways.py build art/lenses.json <data-dir> <out-dir>
"""
import bisect
import collections
import json
import math
import os
import random
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request

HOSTS = ["https://overpass.openstreetmap.fr/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter", "https://overpass-api.de/api/interpreter"]
PAD = 1.25             # fetch a little beyond the view
ASPECT = 1920 / 1080
WINDOW = 0.34          # a lens shows this much of the point scene's height
N = 16000
PREVIEW = 480


def fetch(lens, data_dir):
    path = os.path.join(data_dir, f"{lens['n']:02d}.json")
    if os.path.exists(path) and os.path.getsize(path) > 2000:
        print(lens["n"], "already here")
        return
    lat, lon = lens["centre"]
    dlat = lens["half_km"] * PAD / 110.57
    dlon = lens["half_km"] * PAD / (111.32 * math.cos(math.radians(lat)))
    query = (f'[out:json][timeout:170][maxsize:400000000];(way["waterway"~"^({lens["kinds"]})$"]'
             f'({lat - dlat:.4f},{lon - dlon:.4f},{lat + dlat:.4f},{lon + dlon:.4f}););out geom qt;')
    wait = 6
    for attempt in range(9):
        host = HOSTS[attempt % len(HOSTS)]
        try:
            request = urllib.request.Request(host, data=urllib.parse.urlencode({"data": query}).encode(), headers={"User-Agent": "lens-waterways/1.0"})
            with urllib.request.urlopen(request, timeout=150) as response:
                body = response.read()
            ways = json.loads(body)["elements"]
            open(path, "wb").write(body)
            print(lens["n"], lens["place"], len(ways), "ways from", host.split("/")[2])
            return
        except Exception as err:
            print(lens["n"], "try", attempt + 1, host.split("/")[2], type(err).__name__)
            time.sleep(wait)
            wait = min(wait * 2, 90)
    print(lens["n"], "FAILED")


def build(lens, data_dir, out_dir):
    random.seed(lens["n"])
    name = f"{lens['n']:02d}"
    lat0, lon0 = lens["centre"]
    half = lens["half_km"]
    kx, ky = 111.32 * math.cos(math.radians(lat0)), 110.57
    kinds = set(lens["kinds"].split("|"))
    ways = [e for e in json.load(open(os.path.join(data_dir, name + ".json")))["elements"]
            if e.get("type") == "way" and e.get("geometry") and e["tags"].get("waterway") in kinds]

    pos, out_edges, in_count = {}, collections.defaultdict(list), collections.Counter()
    edges = []          # (from node, to node, length in km, kind)
    arriving = {river.lower(): km for river, km in lens.get("arriving", {}).items()}
    starts, fed = {}, set()
    for way in ways:
        kind = way["tags"].get("waterway")
        label = " ".join(str(way["tags"].get(k, "")) for k in ("name", "name:en", "int_name")).lower()
        for river, km in arriving.items():
            if river in label:
                starts[way["nodes"][0]] = max(km, starts.get(way["nodes"][0], 0))
                fed.update(way["nodes"][1:])
        nodes, geometry = way["nodes"], way["geometry"]
        for i, node in enumerate(nodes):
            pos[node] = ((geometry[i]["lon"] - lon0) * kx, (geometry[i]["lat"] - lat0) * ky)
        for a, b in zip(nodes, nodes[1:]):
            (ax, ay), (bx, by) = pos[a], pos[b]
            length = math.hypot(bx - ax, by - ay)
            if length == 0:
                continue
            index = len(edges)
            edges.append((a, b, length, kind))
            # a canal's drawn direction says nothing about flow, so it stays out of the network
            if kind != "canal":
                out_edges[a].append(index)
                in_count[b] += 1

    # size of each stretch: the length of the longest channel upstream of it, which survives islands, braids and deltas
    carried = collections.defaultdict(float)
    size = [0.0] * len(edges)
    waiting = dict(in_count)
    # a big river that enters the view has already run this far
    for node, km in starts.items():
        if node not in fed:
            carried[node] = max(carried[node], km)
    ready = [n for n in out_edges if not waiting.get(n)]
    seen, order = set(), []
    while True:
        while ready:
            node = ready.pop()
            if node in seen:
                continue
            seen.add(node)
            order.append(node)
            for index in out_edges.get(node, []):
                a, b, length, kind = edges[index]
                size[index] = carried[node] + length / 2
                carried[b] = max(carried[b], carried[node] + length)
                waiting[b] -= 1
                if waiting[b] <= 0:
                    ready.append(b)
        # a loop round an island stalls the pass: carry on from the stalled point with the longest run behind it
        stalled = [n for n in out_edges if n not in seen and carried.get(n, 0) > 0]
        if not stalled:
            break
        ready.append(max(stalled, key=lambda n: carried[n]))
    for index, (a, b, length, kind) in enumerate(edges):
        if kind != "canal" and size[index] == 0.0:
            size[index] = length / 2

    # where a channel divides, each arm takes a share by how far it still runs, so a delta thins out and a short cut takes almost nothing
    ahead = collections.defaultdict(float)
    for node in reversed(order):
        for index in out_edges.get(node, []):
            ahead[node] = max(ahead[node], edges[index][2] + ahead[edges[index][1]])
    part = collections.defaultdict(float)
    share_of = [1.0] * len(edges)
    for node in order:
        outs = out_edges.get(node, [])
        if not outs:
            continue
        here = part[node] if in_count.get(node) else 1.0
        runs = [edges[index][2] + ahead[edges[index][1]] for index in outs]
        whole = sum(runs) or 1.0
        for index, run in zip(outs, runs):
            share_of[index] = here * run / whole
            part[edges[index][1]] = min(1.0, part[edges[index][1]] + share_of[index])

    inside = [i for i, (a, b, *_rest) in enumerate(edges) if max(abs(pos[a][0]), abs(pos[a][1]), abs(pos[b][0]), abs(pos[b][1])) < half * 1.08]
    sizes = sorted(size[i] for i in inside if edges[i][3] != "canal") or [1.0]
    top = max(1.0, sizes[int(len(sizes) * 0.995)])
    widths = {}         # as a share of the lens's width
    for i in inside:
        kind = edges[i][3]
        share = min(1.0, size[i] / top) * share_of[i] ** 0.9
        floor = {"river": 0.006, "stream": 0.003, "canal": 0.003}.get(kind, 0.003)
        widths[i] = floor if kind == "canal" else max(floor, 0.002 + 0.060 * share ** 0.42)

    cdf, total = [], 0.0
    for i in inside:
        total += edges[i][2] / (2 * half) * (widths[i] ** 0.8 * 0.33 + 0.0008)
        cdf.append(total)
    points = []
    while len(points) < N and total > 0:
        i = inside[bisect.bisect_left(cdf, random.random() * total)]
        a, b, length, kind = edges[i]
        (ax, ay), (bx, by) = pos[a], pos[b]
        t = random.random()
        width = widths[i] * 2 * half
        off = max(-1.0, min(1.0, random.gauss(0, 0.5)))
        x = ax + (bx - ax) * t - (by - ay) / length * off * width / 2
        y = ay + (by - ay) * t + (bx - ax) / length * off * width / 2
        u, v = (x + half) / (2 * half), (half - y) / (2 * half)
        if not (-0.03 < u < 1.03 and -0.03 < v < 1.03):
            continue
        body = min(1.0, widths[i] / 0.060)
        ink = (0.26 + 0.74 * body ** 0.7) * (1.0 - 0.45 * abs(off)) if kind != "canal" else 0.24
        # the point scene deepens the blue where its travelling light sits; this pins that light to the biggest water
        depth = body ** 1.5 * (1.0 - 0.3 * abs(off)) if kind != "canal" else 0.0
        points.append((u, v, (0.98 + 0.30 - 0.11 * depth) / 4.5, max(0.05, min(1.0, ink))))

    buf = bytearray()
    for u, v, d, ink in points:
        fx = 0.5 + (u - 0.5) * WINDOW / ASPECT
        fy = 0.5 + (v - 0.5) * WINDOW
        buf += struct.pack("<4H", int(fx * 65535), int(fy * 65535), int(d * 65535), int(ink * 65535))
    open(os.path.join(out_dir, name + ".bin"), "wb").write(buf)

    img = bytearray(b"\xfb\xfb\xfd" * (PREVIEW * PREVIEW))
    for u, v, d, ink in points:
        x, y = int(u * PREVIEW), int(v * PREVIEW)
        if 0 <= x < PREVIEW and 0 <= y < PREVIEW:
            o = (y * PREVIEW + x) * 3
            k = 0.35 + 0.5 * ink
            img[o] = int(img[o] * (1 - k) + 60 * k)
            img[o + 1] = int(img[o + 1] * (1 - k) + 110 * k)
            img[o + 2] = int(img[o + 2] * (1 - k) + 225 * k)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{PREVIEW}x{PREVIEW}", "-i", "-",
                    os.path.join(out_dir, name + "-preview.png")], input=bytes(img), check=True)
    print(name, lens["place"], "|", lens["water"], "|", len(ways), "ways |", len(points), "points")


if __name__ == "__main__":
    command, lenses_path, data_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    for lens in json.load(open(lenses_path)):
        if command == "fetch":
            fetch(lens, data_dir)
            time.sleep(4)
        else:
            build(lens, data_dir, sys.argv[4])
