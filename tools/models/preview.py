#!/usr/bin/env python3
"""
Pictures of the assembled ship without the game: reads the finished .p3d files (so the picture shows what the game gets)
and draws their first LOD with flat shading. Needs Pillow and numpy.

    python tools/models/preview.py addons/mothership/data .hemttout/mothership/preview [bow]

bow: well25 (default), well20, flat or hold. Besides the four views from outside it draws "cutaway": the port half of the ship
seen from starboard, to look into the hangar and the rooms.
"""

import math
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mlod  # noqa: E402
import mothership as ship  # noqa: E402

LIGHT = (0.35, 0.80, 0.45)
VIEWS = {  # name: direction the camera looks in
    "bow_quarter": (-0.55, -0.40, -0.73),
    "stern_quarter": (0.60, -0.35, 0.72),
    "top": (0.0, -1.0, 0.001),
    "side": (-1.0, -0.02, 0.0),
    "front": (0.0, -0.03, -1.0),
    "front_quarter": (-0.35, -0.08, -1.0),
    "aft": (0.0, -0.03, 1.0),
}


def unit(v):
    s = math.sqrt(sum(c * c for c in v))
    return tuple(c / s for c in v)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def faces(data, bow, port_half=False):
    out = []
    for name in ["mothership_" + n for n in ship.SECTIONS] + ["mothership_bow_" + bow]:
        lod, dz = mlod.load(os.path.join(data, name + ".p3d"))["lods"][0], ship.centre(name)
        for f in lod["faces"]:
            pts = [(p[0], p[1], p[2] + dz) for p in (lod["points"][v[0]]["pos"] for v in f["verts"])]
            if port_half and max(p[0] for p in pts) > -0.01:        # the cutaway: only what lies to port of the centreline
                if min(p[0] for p in pts) > -0.01:
                    continue
                pts = [(min(p[0], 0.0), p[1], p[2]) for p in pts]
            n = lod["normals"][f["verts"][0][1]]
            m = re.search(r"color\(([\d.]+),([\d.]+),([\d.]+)", f["tex"])
            out.append((pts, (-n[0], -n[1], -n[2]), tuple(float(c) for c in m.groups()) if m else (0.5, 0.5, 0.5)))
    return out


def draw(all_faces, look, path, width=1600):
    """Depth buffer, so thin parts in front of a wall (windows, paint on the deck) come out as in the game."""
    look = unit(look)
    right = (0.0, 0.0, 1.0) if abs(look[1]) > 0.99 else unit(cross((0, 1, 0), look))        # from above: the bow points right
    up = cross(look, right)
    seen = [(pts, n, c) for pts, n, c in all_faces if dot(n, look) < 0]
    flat = [(dot(p, right), -dot(p, up)) for pts, _, _ in seen for p in pts]
    x0, x1 = min(p[0] for p in flat), max(p[0] for p in flat)
    y0, y1 = min(p[1] for p in flat), max(p[1] for p in flat)
    scale = (width - 80) / (x1 - x0)
    height = int((y1 - y0) * scale) + 80
    rgb = np.empty((height, width, 3), np.uint8)
    rgb[:] = (150, 170, 185)
    depth = np.full((height, width), np.inf)
    light = unit(LIGHT)
    for pts, n, c in seen:
        shade = 0.55 + 0.45 * max(0.0, dot(n, light))
        col = [min(255, int(255 * min(1.0, 2.0 * v) ** (1 / 2.2) * shade)) for v in c]      # twice as bright: like daylight in the game
        scr = [(40 + (dot(p, right) - x0) * scale, 40 + (-dot(p, up) - y0) * scale, dot(p, look)) for p in pts]
        for k in range(1, len(scr) - 1):
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = scr[0], scr[k], scr[k + 1]
            area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
            if abs(area) < 1e-9:
                continue
            u0, u1 = max(0, int(min(ax, bx, cx))), min(width - 1, int(max(ax, bx, cx)) + 1)
            v0, v1 = max(0, int(min(ay, by, cy))), min(height - 1, int(max(ay, by, cy)) + 1)
            if u1 < u0 or v1 < v0:
                continue
            xs, ys = np.meshgrid(np.arange(u0, u1 + 1) + 0.5, np.arange(v0, v1 + 1) + 0.5)
            w1 = ((xs - ax) * (cy - ay) - (ys - ay) * (cx - ax)) / area
            w2 = ((bx - ax) * (ys - ay) - (by - ay) * (xs - ax)) / area
            z = az + w1 * (bz - az) + w2 * (cz - az)
            part = depth[v0:v1 + 1, u0:u1 + 1]
            hit = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1) & (z < part)
            part[hit] = z[hit]
            rgb[v0:v1 + 1, u0:u1 + 1][hit] = col
    Image.fromarray(rgb).save(path)
    print("wrote", path)


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    data, out = sys.argv[1:3]
    bow = sys.argv[3] if len(sys.argv) == 4 else "well25"
    os.makedirs(out, exist_ok=True)
    all_faces = faces(data, bow)
    for name, look in VIEWS.items():
        draw(all_faces, look, os.path.join(out, "%s_%s.png" % (bow, name)))
    draw(faces(data, bow, True), (-0.80, -0.45, -0.40), os.path.join(out, "%s_cutaway.png" % bow))


if __name__ == "__main__":
    main()
