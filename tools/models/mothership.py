#!/usr/bin/env python3
"""
Rough prototype of the merchant ship base, as several models that a script puts in a row: a hollow hull with a vehicle hangar,
a ramp from the hangar up to the open deck, a bridge block, and a bow that can be exchanged (helipad in a well 2.5 m or 2.0 m
below the deck, flat on the deck, or a hold down to the hangar's floor for small helicopters). Also writes their model.cfg,
materials and data/sections.hpp for config.cpp. Plain Python, flat colours.

    python tools/models/mothership.py

It writes into addons/mothership/data. Another folder, and the models' path to their materials in the game, can be given as
two arguments:

    python tools/models/mothership.py addons/mothership/data cvo\\cvo\\addons\\mothership\\data

Ship space: x = across the ship (+x is starboard), y = up from the waterline, z = forward (the bow is at +z). Metres.
Every model has its origin on the waterline in the middle of its own length.

The joint between the hull and a bow, at z = BOW_AT, is fixed, so every bow fits:
  - the open deck arrives at DECK over the full width,
  - below deck there is one doorway, on the centreline at FLOOR, DOOR wide and DOOR_UP high, in the bow's aft wall,
  - nothing else connects: what differs between the bows (well, the room under the pad) stays inside the bow.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mlod  # noqa: E402

# ---------- the ship ----------
HALF = 11.0                     # half of the 22 m beam, at the hull's upper edge: lower down the hull is narrower
STERN, BOW_TIP = -52.5, 54.5    # 107 m over all: the bow's deck reaches 3 m further forward than its waterline
DRAFT = 6.0                     # hull below the waterline
DECK = 6.5                      # the main deck above the waterline: sunk between the catwalks
FLOOR = 2.0                     # the floor inside the hull. Nothing to enter lies below the waterline: the sea is drawn through a hull
SIDE = 0.5                      # thickness of the hull's sides, inner walls and the deck
CEIL = DECK - SIDE              # the hangar's ceiling: 4 m clear, a HEMTT is 3.2 m high
BOOT = 0.6                      # top of the red underwater paint
BULWARK = 1.1                   # height of the wall around the bow, and of rails
WALL = 0.25                     # its thickness
SUNK = 2.0                      # how far the main deck lies below the hull's upper edge: hides what is parked there from the side
FORE = DECK + SUNK              # the hull's upper edge: the catwalks along both sides, the deck across the stern and the bow's deck
CAT_W = 1.5                     # width of the catwalks
CAT = HALF - CAT_W              # the main deck's half width between them
IN = CAT                        # half the width inside the hull: the hangar and the rooms are as wide as the main deck above them
RAIL = 1.1                      # height of the railing on the hull's upper edge
STAIR_RUN = 4.0                 # length of a slope from the main deck up to a catwalk: 27 degrees
BOW_AT = 12.5                   # the joint between the hull and the exchangeable bow
BOW_FROM = 40.5                 # the hull is full width up to here
BOW_TAPER = 33.0                # below the floor inside, the bow gets narrower from here on
STERN_R = 8.0                   # the stern is round seen from above: its sides curve in over this length ...
STERN_FLAT = 3.5                # ... down to a flat piece in the middle, this wide to each side, which has the stern ramp's gate
STERN_FROM = -36.0              # below the floor inside, the stern's shape begins here
# The hull's cross section: half its width at rising heights. Narrow at the keel, and the sides lean outwards up to the hull's edge.
# The width grows more slowly the higher up, so the section and every piece of a side are convex. At the floor inside it is wider than IN.
LEVELS = [-DRAFT, -3.0, 0.0, BOOT, FLOOR, 5.0, FORE]
BEAMS = [3.0, 6.6, 8.7, 9.02, 9.75, 10.45, HALF]
AT_FLOOR = LEVELS.index(FLOOR)
DOOR, DOOR_UP = 3.0, 2.0        # the doorway between hull and bow: no higher than the room under the deepest pad
GATE = (-3.0, 3.0)              # the opening in the stern for the stern ramp: across, in the middle
RAMP = (-CAT, -CAT + 5.0, -27.5, -7.5)      # the ramp from the hangar up to the deck: x from, x to, z low end, z high end. 13 degrees
SIDE_GATE = (-40.0, -35.0)      # the opening in the starboard side for the side ramp: z from, z to
GATE_UP = 3.5                   # its height
FLAP = 0.3                      # thickness of the two ramps that fold down from the gates
STERN_FLAP, SIDE_FLAP = 7.0, 6.0    # their lengths: both reach the water from the hangar's floor at under 20 degrees
FLAP_DOWN = -20.0               # how far they turn down, degrees above level
# and closed: upright on the stern; on the side the ramp leans on the hull, which leans outwards there
FLAP_UP = {"ramp_stern": 90.0, "ramp_side": 90.0 - math.ceil(math.degrees(math.atan(
    (BEAMS[AT_FLOOR + 1] - BEAMS[AT_FLOOR]) / (LEVELS[AT_FLOOR + 1] - LEVELS[AT_FLOOR]))))}
BLOCK = (STERN + STERN_R - 1.5, -28.0)      # the bridge block on the deck: z from, z to. The ramp's opening lies right forward of it
STOREY = 3.0                    # the block has three of them, and the wheelhouse on top
PAD = (0.0, 30.5)               # where a helicopter's rotor mast should stand
WELL = 9.5                      # half the width of a helipad well; it reaches from the bow's aft wall to BOW_FROM
ROTOR = 21.3                    # Mi-8 main rotor, metres across
SECTIONS = {"stern": (STERN, BLOCK[1]), "fore": (BLOCK[1], BOW_AT)}       # no ramp and no slope crosses a joint
PLACED = "fore"                 # the section that is the object to place; the others are put relative to it
# the bows: how far the helipad lies below the deck. well25 and well20 for a Mi-8, whose blades sweep over the deck beside the well;
# hold goes down to the hangar's floor and hides a helicopter with a rotor of up to about 16 m completely (a Mi-8 does not fit in)
BOWS = {"well25": 2.5, "well20": 2.0, "flat": 0.0, "hold": FORE - FLOOR}
MASS = 60000.0                  # per model; a static object only needs some

# colours: painted about half as bright as they should look in the game
RED = (0.20, 0.06, 0.05)
NAVY = (0.04, 0.07, 0.12)
GREEN = (0.08, 0.14, 0.11)
WHITE = (0.42, 0.42, 0.39)
GLASS = (0.02, 0.03, 0.04)
DARK = (0.05, 0.05, 0.05)
OCHRE = (0.38, 0.27, 0.05)
YELLOW = (0.45, 0.36, 0.04)
LINE = (0.30, 0.30, 0.28)
INNER = (0.30, 0.30, 0.28)      # walls and ceilings inside
STEEL = (0.13, 0.13, 0.12)      # floors inside, ramps

VIEW_1, SHADOW, GEOMETRY, MEMORY, ROADWAY, VIEW_GEOMETRY, FIRE_GEOMETRY = 1.0, 1e4, 1e13, 1e15, 3e15, 6e15, 7e15


def beam(y):
    """Half the hull's width at a height."""
    for k in range(len(LEVELS) - 1):
        if y <= LEVELS[k + 1] + 1e-9:
            return BEAMS[k] + (BEAMS[k + 1] - BEAMS[k]) * (max(y, LEVELS[k]) - LEVELS[k]) / (LEVELS[k + 1] - LEVELS[k])
    return BEAMS[-1]


def colour(c):
    return "#(argb,8,8,3)color(%.3f,%.3f,%.3f,1.0,CO)" % c


def pick(paint, n):
    """The colour of a face from its normal. paint: one colour, or {"": the rest, "+x": ..., "-y": ..., "slope": ...}."""
    if not isinstance(paint, dict):
        return paint
    key = "slope"
    for k, axis in enumerate("xyz"):
        if abs(n[k]) > 0.99:
            key = ("+" if n[k] > 0 else "-") + axis
    return paint.get(key, paint[""])


class Lod:
    def __init__(self, triangles=False):
        """triangles: quads are stored as two triangles. The shadow volume needs it: loaded unbinarized (hemtt launch), the game
        drops every shadow face that is not a triangle ("Shadow polygon doesn't have 3 vertices") and the shadows come out wrong."""
        self.points, self.psel, self.normals, self.faces = [], [], [], []
        self.triangles = triangles

    def point(self, p, sels=()):
        self.points.append([float(c) for c in p])
        self.psel.append(set(sels))
        return len(self.points) - 1

    def face(self, ids, outward, tex="", mat="", sels=()):
        """Three or four points of the LOD. Object Builder's rule: (b - a) x (c - a) and the stored normal both point INTO the body."""
        a, b, c = (self.points[i] for i in ids[:3])
        u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
        cross = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        if sum(x * y for x, y in zip(cross, outward)) > 0:
            ids = ids[::-1]
        if self.triangles and len(ids) == 4:
            self.face(ids[:3], outward, tex, mat, sels)
            ids = [ids[0], ids[2], ids[3]]
        self.normals.append([-float(x) for x in outward])
        n = len(self.normals) - 1
        uvs = [(0, 1), (1, 1), (1, 0), (0, 0)]
        self.faces.append(dict(verts=[[i, n, float(s), float(t)] for i, (s, t) in zip(ids, uvs)],
                               spare=[[0, 0, 0.0, 0.0]] * (4 - len(ids)), flags=0, tex=tex, mat=mat, sel={s: 1 for s in sels}, uv2=None))

    def convex(self, corners, faces, paint=None, mat="", sels=(), welded=False):
        """A closed convex body: its corners, and its faces as lists of three or four corners.
        paint: see pick(); None for a LOD that is not looked at. welded: the faces share their corners, so the body is closed."""
        centre = [sum(c[k] for c in corners) / len(corners) for k in range(3)]
        shared = {}

        def pt(i):
            if not welded:
                return self.point(corners[i], sels)
            if i not in shared:
                shared[i] = self.point(corners[i], sels)
            return shared[i]

        for ids in faces:
            a, b, c = (corners[i] for i in ids[:3])
            u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
            n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
            size = math.sqrt(sum(x * x for x in n)) * (1 if sum(n[k] * (a[k] - centre[k]) for k in range(3)) > 0 else -1)
            n = [x / size for x in n]
            self.face([pt(i) for i in ids], n, colour(pick(paint, n)) if paint is not None else "", mat, sels)

    def flat(self, poly, y, tex="", mat="", sels=()):
        """One face that looks up: paint on the deck, or a piece of the surface to walk on."""
        self.face([self.point((x, y, z), sels) for x, z in poly], (0, 1, 0), tex, mat, sels)

    def out(self, res, props=(), mass=None, sharp=False, uv=True):
        names = sorted({n for s in self.psel for n in s} | {n for f in self.faces for n in f["sel"]})
        pts = [dict(pos=p, flag=0, sel={n: 1 for n in s}, mass=mass / len(self.points) if mass else None) for p, s in zip(self.points, self.psel)]
        tags = []
        if sharp:
            edges = {tuple(sorted((f["verts"][k - 1][0], f["verts"][k][0]))) for f in self.faces for k in range(len(f["verts"]))}
            tags.append((1, "#SharpEdges#", "edges", b"".join(mlod.struct.pack("<2i", *e) for e in sorted(edges))))
        tags += [(1, n, "sel", b"") for n in names]
        tags += [(1, "#Property#", "raw", k.encode().ljust(64, b"\0") + v.encode().ljust(64, b"\0")) for k, v in props]
        if mass:
            tags.append((1, "#Mass#", "mass", b""))
        if uv:
            tags.append((1, "#UVSet#", "uvset", b"\0\0\0\0"))
        tags.append((1, "#EndOfFile#", "eof", b""))
        return dict(res=float(res), version=(28, 256), flags=0, points=pts, normals=self.normals or [[0.0, 1.0, 0.0]], faces=self.faces, tags=tags)


# ---------- parts ----------
# A part is a dict: kind "box", "prism" (a convex plan between two heights), "along" (a convex cross section drawn out along the ship)
# or "ramp" (a wedge), its paint, and what it is for: look (drawn), solid (collides, stops bullets and views; "geo" only stops
# what walks or drives; "shadow" is nothing but a shadow), shadow (throws one).
# Boxes and "along" parts that cross a model's end are cut there.

def box(x0, x1, y0, y1, z0, z1, paint, look=True, solid=True, shadow=True):
    return dict(kind="box", x=(x0, x1), y=(y0, y1), z=(z0, z1), paint=paint, look=look, solid=solid, shadow=shadow)


def mark(x0, x1, z0, z1, y, paint):
    """Paint on a floor: seen only."""
    return box(x0, x1, y, y + 0.04, z0, z1, paint, solid=False, shadow=False)


def prism(plan, y0, y1, paint, look=True, solid=True, shadow=True):
    return dict(kind="prism", plan=plan, y=(y0, y1), z=(min(p[1] for p in plan), max(p[1] for p in plan)), paint=paint, look=look, solid=solid, shadow=shadow)


def along(section, z0, z1, paint, look=True, solid=True, shadow=True):
    """A convex cross section, [(x, y), ...], drawn out along the ship from z0 to z1."""
    return dict(kind="along", section=section, z=(z0, z1), paint=paint, look=look, solid=solid, shadow=shadow)


def keel(z0, z1):
    """The hull below the floor inside from z0 to z1: bands to look at, red up to the boot line, over one solid piece.
    The top of the highest band is the floor."""
    lines = list(zip(LEVELS, BEAMS))[:AT_FLOOR + 1]
    bands = [along([(-b0, y0), (b0, y0), (b1, y1), (-b1, y1)], z0, z1, RED if y1 <= BOOT + 1e-6 else {"": NAVY, "+y": STEEL}, solid=False, shadow=False)
             for (y0, b0), (y1, b1) in zip(lines, lines[1:])]
    return bands + [along([(-b, y) for y, b in lines] + [(b, y) for y, b in reversed(lines)], z0, z1, NAVY, look=False)]


def side(sign, y0, y1, z0, z1):
    """A side of the hull above the floor inside, from IN out to the skin. sign: 1 starboard, -1 port. Its top is green: a catwalk."""
    skin = [(beam(y), y) for y in [y0] + [y for y in LEVELS if y0 + 1e-6 < y < y1 - 1e-6] + [y1]]
    return along([(sign * x, y) for x, y in [(IN, y0)] + skin + [(IN, y1)]], z0, z1,
                 {"": NAVY, "+y": GREEN, "-y": INNER, "+z": INNER, "-z": INNER, ("-x" if sign > 0 else "+x"): INNER})


def ramp(axis, across, low, high, base, top, paint):
    """A wedge to drive or walk on: along axis ("x" or "z") it rises from base at low to top at high; across is its extent the other way."""
    return dict(kind="ramp", axis=axis, across=across, run=(low, high), y=(base, top), paint=paint, look=True, solid=True, shadow=False,
                z=(min(low, high), max(low, high)) if axis == "z" else across)


def railing(a, b, y):
    """A railing from a to b (x, z), along the ship or across it: rails and posts to look at, and a thin wall that only stops
    what walks or drives. Views and bullets pass."""
    (x0, z0), (x1, z1) = a, b
    t, along = 0.03, abs(z1 - z0) > abs(x1 - x0)
    n = max(1, round((abs(z1 - z0) if along else abs(x1 - x0)) / 2.5))
    out = [box(min(x0, x1) - t, max(x0, x1) + t, y + h - 0.06, y + h, min(z0, z1) - t, max(z0, z1) + t, WHITE, solid=False, shadow=False) for h in (RAIL, RAIL / 2)]
    for k in range(n + 1):
        x, z = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n
        out.append(box(x - t, x + t, y, y + RAIL - 0.06, z - t, z + t, WHITE, solid=False, shadow=False))
    return out + [box(min(x0, x1) - t, max(x0, x1) + t, y, y + RAIL, min(z0, z1) - t, max(z0, z1) + t, WHITE, look=False, solid="geo", shadow=False)]


def mesh(faces, home, ref):
    """Free shapes that are only looked at: [(three or four corners, colour)]. ref: a point inside the hull, which tells their outer side.
    home: the z that decides which model they belong to."""
    return dict(kind="mesh", faces=faces, home=home, ref=ref, look=True, solid=False, shadow=False)


def loft(rows, ys):
    """The hull's skin between lines at rising heights, as triangles, on both sides of the ship.
    rows[j]: the line at ys[j] as (x, z) of its starboard half; all lines have the same number of points. Red below the boot line."""
    faces = []
    for j in range(len(ys) - 1):
        paint = RED if ys[j + 1] <= BOOT + 1e-6 else NAVY
        for i in range(len(rows[j]) - 1):
            for side in (1, -1):
                a, b = ((side * rows[j][k][0], ys[j], rows[j][k][1]) for k in (i, i + 1))
                d, c = ((side * rows[j + 1][k][0], ys[j + 1], rows[j + 1][k][1]) for k in (i, i + 1))
                faces += [([a, b, c], paint), ([a, c, d], paint)]
    return faces


def both(half, tip=True):
    """A plan from the (x, z) of its starboard half, which ends on the centreline: port side first. tip: with that last point."""
    return [(-x, z) for x, z in half[:-1]] + ([half[-1]] if tip else []) + half[-2::-1]


def holed(x0, x1, y0, y1, z0, z1, hole, paint, **what):
    """A floor with an opening (x from, x to, z from, z to): the boxes around it."""
    hx0, hx1, hz0, hz1 = hole
    out = [box(x0, x1, y0, y1, z0, hz0, paint, **what), box(x0, x1, y0, y1, hz1, z1, paint, **what),
           box(x0, hx0, y0, y1, hz0, hz1, paint, **what), box(hx1, x1, y0, y1, hz0, hz1, paint, **what)]
    return [b for b in out if b["x"][1] - b["x"][0] > 1e-6 and b["z"][1] - b["z"][0] > 1e-6]


def holed_cells(x0, x1, z0, z1, y, hole):
    """The same floor to walk on."""
    return [c for b in holed(x0, x1, y, y, z0, z1, hole, None) for c in cells(*b["x"], *b["z"], y)]


def wall(axis, at, lo, hi, y0, y1, paint, doors=()):
    """A wall inside, WALL thick from `at` on, along "x" or "z" from lo to hi. doors: [(from, to, height)], open from the floor."""
    def piece(a, b, ya, yb):
        return box(a, b, ya, yb, at, at + WALL, paint, shadow=False) if axis == "x" else box(at, at + WALL, ya, yb, a, b, paint, shadow=False)
    out, pos = [], lo
    for a, b, up in sorted(doors):
        out += [piece(pos, a, y0, y1), piece(a, b, y0 + up, y1)]
        pos = b
    out.append(piece(pos, hi, y0, y1))
    return [b for b in out if all(c[1] - c[0] > 1e-6 for c in (b["x"], b["y"], b["z"]))]


def flap(bone, home, *args):
    """A box that turns with a bone of the model. home: the z that decides which model it belongs to."""
    return dict(box(*args, shadow=False), bone=bone, home=home)


def outline(x0, x1, z0, z1, y, paint=LINE, w=0.15):
    """Painted frame of an area that is kept free for a later feature."""
    return [mark(x0, x1, z0, z0 + w, y, paint), mark(x0, x1, z1 - w, z1, y, paint), mark(x0, x0 + w, z0 + w, z1 - w, y, paint), mark(x1 - w, x1, z0 + w, z1 - w, y, paint)]


def body(part, dz, shadow=False):
    """Corners and faces of a part, moved by dz along the ship. shadow: a little smaller, or it draws stripes on the model."""
    if part["kind"] == "box":
        (x0, x1), (y0, y1), (z0, z1) = part["x"], part["y"], part["z"]
        if shadow:
            (x0, x1), (y0, y1), (z0, z1) = ((a + 0.03, b - 0.03) if b - a > 0.1 else (a, b) for a, b in ((x0, x1), (y0, y1), (z0, z1)))
        ring = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    elif part["kind"] == "prism":
        ring, (y0, y1) = part["plan"], part["y"]
        if shadow:
            cx, cz = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
            ring, y0, y1 = [(x + (cx - x) * 0.004, z + (cz - z) * 0.004) for x, z in ring], y0 + 0.05, y1 - 0.05
    elif part["kind"] == "along":
        ring, (z0, z1) = part["section"], part["z"]
        if shadow:
            cx, cy = sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
            ring, z0, z1 = [(x + (cx - x) * 0.004, y + (cy - y) * 0.004) for x, y in ring], z0 + 0.03, z1 - 0.03
        ends = [(x, y, z0 + dz) for x, y in ring] + [(x, y, z1 + dz) for x, y in ring]
    else:
        (a0, a1), (lo, hi), (base, top) = part["across"], part["run"], part["y"]
        pts = [(a0, base, lo), (a1, base, lo), (a1, base, hi), (a0, base, hi), (a1, top, hi), (a0, top, hi)]     # across, up, along
        if part["axis"] == "z":
            corners = [(a, y, u + dz) for a, y, u in pts]
        else:
            corners = [(u, y, a + dz) for a, y, u in pts]
        return corners, [[0, 1, 2, 3], [3, 2, 4, 5], [0, 1, 4, 5], [0, 3, 5], [1, 2, 4]]      # the third face is the slope
    n = len(ring)
    corners = ends if part["kind"] == "along" else [(x, y0, z + dz) for x, z in ring] + [(x, y1, z + dz) for x, z in ring]
    if n == 4:
        faces = [[0, 1, 2, 3], [4, 5, 6, 7]]
    else:
        faces = [[0, k, k + 1] for k in range(1, n - 1)] + [[n, n + k, n + k + 1] for k in range(1, n - 1)]
    return corners, faces + [[i, (i + 1) % n, (i + 1) % n + n, i + n] for i in range(n)]


def cut(part, z0, z1):
    """The part of a part inside a model, or None. Boxes and "along" parts are cut, other parts have to fit in one model."""
    if "home" in part:
        return part if z0 <= part["home"] < z1 else None
    a, b = part["z"]
    if b <= z0 + 1e-6 or a >= z1 - 1e-6:
        return None
    if a >= z0 - 1e-6 and b <= z1 + 1e-6:
        return part
    if part["kind"] not in ("box", "along"):
        raise ValueError("this part may not cross a model's end: %r" % (part,))
    return dict(part, z=(max(a, z0), min(b, z1)))


def cells(x0, x1, z0, z1, y):
    """A floor to walk on as pieces of at most about 10 m: [(x0, x1, z0, z1, y), ...]."""
    xs = [x0, 0.0, x1] if x0 < 0 < x1 else [x0, x1]
    zs = [z0] + [float(z) for z in range(-200, 200, 10) if z0 + 1 < z < z1 - 1] + [z1]
    return [(a, b, c, d, y) for a, b in zip(xs, xs[1:]) for c, d in zip(zs, zs[1:])]


# ---------- the hull aft of the bow: stern, hangar, ramp, deck, bridge block ----------
PLATE = {"": NAVY, "+y": GREEN, "-y": INNER}                                # a piece of deck
RX0, RX1, RZ0, RZ1 = RAMP
B0, B1 = BLOCK
SG0, SG1 = SIDE_GATE
ROOF = DECK + 3 * STOREY           # of the bridge block
DECK_RAMP = ramp("z", (RX0, RX1), RZ0, RZ1, FLOOR, DECK, {"": INNER, "slope": STEEL})
EDGE = {"": NAVY, "+y": GREEN, "+z": INNER}                                # the raised edge of the hull: catwalks and stern
STEP = {"": INNER, "slope": STEEL}
# slopes from the main deck up to the catwalks: two at the bow, which also lead onto the bow's deck, one at the bridge block
STAIRS = [ramp("z", (CAT - 1.5, CAT), BOW_AT - STAIR_RUN, BOW_AT, DECK, FORE, STEP), ramp("z", (-CAT, -CAT + 1.5), BOW_AT - STAIR_RUN, BOW_AT, DECK, FORE, STEP),
          ramp("z", (CAT - 1.5, CAT), B1 + STAIR_RUN, B1, DECK, FORE, STEP)]
# the two ramps that fold down from the gates, drawn level. Bones: they turn about their inner edge at the hangar's floor
FLAPS = [flap("ramp_stern", STERN, GATE[0], GATE[1], FLOOR - FLAP, FLOOR, STERN - STERN_FLAP, STERN, {"": NAVY, "+y": STEEL}),
         flap("ramp_side", SG0, beam(FLOOR), beam(FLOOR) + SIDE_FLAP, FLOOR - FLAP, FLOOR, SG0, SG1, {"": NAVY, "+y": STEEL})]

# The stern. Above the floor inside it is upright and round seen from above: each side curves in as a quarter of an ellipse, which
# follows the sides' lean, down to the flat piece with the stern ramp's gate. The two curved corners are solid; between them a
# passage as wide as the flat piece leads from the gate into the hangar. Below the floor the hull is solid and free to shape:
# the curves get longer, the flat piece narrower, and the stern draws in towards the keel.
AFT = STERN + STERN_R                           # where the corners begin: the hangar's aft end
SX = STERN_FLAT                                 # how far the flat stern reaches across
# at each level: half the width of the flat part, the corner's length along the ship, the stern's z
STERN_LINES = [(0.5, 10.0, -47.0), (1.0, 10.0, -50.0), (2.0, 9.0, -52.0), (2.5, 8.5, -52.2)] + [(SX, STERN_R, STERN)] * (len(LEVELS) - AT_FLOOR)


def stern_line(b, sx, rz, ze, n=8):
    """Starboard half of the stern's plan where the hull is b wide: along the side, round the corner, to the centreline."""
    arc = [(sx + (b - sx) * math.cos(math.pi / 2 * k / n), ze + rz - rz * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    return [(b, STERN_FROM)] + arc + [(0.0, ze)]


STERN_ROWS = [stern_line(b, *line) for b, line in zip(BEAMS, STERN_LINES)]
CORNER = [(SX, AFT)] + STERN_ROWS[-1][1:-1]                                 # a corner at the hull's upper edge
CORNERS = [CORNER, [(-x, z) for x, z in CORNER]]
CORNER_LOW = [(SX, AFT)] + STERN_ROWS[AT_FLOOR][1:-1]                       # and at the floor inside, where the hull is narrower
CORNERS_LOW = [CORNER_LOW, [(-x, z) for x, z in CORNER_LOW]]
# the skin: all round below the floor; above it only round the corners, the flat part between them has the gate
STERN_SKIN = mesh(loft(STERN_ROWS[:AT_FLOOR + 1], LEVELS[:AT_FLOOR + 1]) + loft([row[1:-1] for row in STERN_ROWS[AT_FLOOR:]], LEVELS[AT_FLOOR:]),
                  STERN, (0.0, -2.0, STERN_FROM - 4))


def corner_rail(y, n=8):
    """The railing round the stern's corners: like railing(), from pieces that follow the curve."""
    out, rx, rz = [], HALF - SX - 0.05, STERN_R - 0.05
    for side in (1, -1):
        pts = [(side * (SX + rx * math.cos(math.pi / 2 * k / n)), AFT - rz * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
        for (ax, az), (bx, bz) in zip(pts, pts[1:]):
            size = math.hypot(bx - ax, bz - az)
            nx, nz = (bz - az) / size * 0.03, (ax - bx) / size * 0.03
            plan = [(ax - nx, az - nz), (bx - nx, bz - nz), (bx + nx, bz + nz), (ax + nx, az + nz)]
            out += [prism(plan, y + h - 0.06, y + h, WHITE, solid=False, shadow=False) for h in (RAIL, RAIL / 2)]
            out.append(prism(plan, y, y + RAIL, WHITE, look=False, solid="geo", shadow=False))
        out += [box(x - 0.03, x + 0.03, y, y + RAIL - 0.06, z - 0.03, z + 0.03, WHITE, solid=False, shadow=False) for x, z in pts[1:-1]]
    return out


# ---------- rooms ----------
# The bridge block is hollow: three storeys and the wheelhouse on its roof. Its forward side has window openings and the door
# from the main deck. Its aft wall is thick: it stands over the stern's solid corners, which reach under the block.
# A stairwell on the starboard side, clear of the lane to the deck ramp: from the hangar up along the hull's side, under the block's
# forward wall; then flights that turn back and forth up to the wheelhouse.
L1, L2, L3 = DECK, DECK + STOREY, DECK + 2 * STOREY         # floors: mess, common room, office. The wheelhouse stands on ROOF
BX = CAT - WALL                                 # half the block's width inside
BZ0, BZ1 = AFT + WALL, B1 - WALL                # and its length inside: from, to
WX, W0, W1 = CAT - 1.0, B1 - 12.0, B1 - 1.0     # the wheelhouse: half width, z from, z to
WTOP = ROOF + STOREY
LANE_D = (BX - 1.0, BX)                         # the stair from the hangar, along the starboard wall
LANE_1 = (LANE_D[0] - 1.25, LANE_D[0])          # the flights between the storeys lie in two lanes beside it
LANE_2 = (LANE_1[0] - 1.25, LANE_1[0])
FL0, FL1 = B1 - 11.0, B1 - 5.5                  # those flights: z from, to. 29 degrees
D1 = FL0 + 3.0                                  # the hangar's stair ends here in the mess
D0 = D1 + 7.8                                   # and begins here on the hangar's floor, right aft of the joint, leading aft: 30 degrees
HOLES = {L1: LANE_D + (D1, BZ1), L2: LANE_1 + (FL0, FL1), L3: LANE_2 + (FL0, FL1), ROOF: LANE_1 + (FL0, FL1)}     # the opening in each floor
FLIGHTS = [ramp("z", LANE_D, D0, D1, FLOOR, L1, STEP), ramp("z", LANE_1, FL0, FL1, L1, L2, STEP),
           ramp("z", LANE_2, FL1, FL0, L2, L3, STEP), ramp("z", LANE_1, FL0, FL1, L3, ROOF, STEP)]
TREAD = {"": INNER, "+y": STEEL}                # a floor inside
FRONT = {"": INNER, "+z": WHITE}
BLOCK_PARTS = [
    # the shadows of block and wheelhouse: one box each, the walls throw none
    box(-CAT + 0.05, CAT - 0.05, DECK, ROOF, B0 + 0.05, B1 - 0.05, WHITE, look=False, solid="shadow"),
    box(-WX + 0.05, WX - 0.05, ROOF, WTOP, W0 + 0.05, W1 - 0.05, WHITE, look=False, solid="shadow"),
    # aft wall and sides
    box(-CAT, CAT, DECK, ROOF - WALL, B0, BZ0, {"": WHITE, "+z": INNER}, shadow=False),
    box(-CAT, -BX, DECK, ROOF - WALL, BZ0, B1, {"": WHITE, "+x": INNER}, shadow=False),
    box(BX, CAT, DECK, ROOF - WALL, BZ0, B1, {"": WHITE, "-x": INNER}, shadow=False),
    # the wheelhouse: its roof, corner posts, and walls with window openings forward and along the sides
    box(-WX, WX, WTOP - WALL, WTOP, W0, W1, {"": WHITE, "-y": INNER}, shadow=False),
    box(-WX, -WX + 0.3, ROOF + 1.1, ROOF + 2.3, W1 - 0.3, W1, WHITE, shadow=False), box(WX - 0.3, WX, ROOF + 1.1, ROOF + 2.3, W1 - 0.3, W1, WHITE, shadow=False),
    box(-WX, WX, ROOF, ROOF + 1.1, W1 - WALL, W1, {"": WHITE, "-z": INNER}, shadow=False),
    box(-WX, WX, ROOF + 2.3, WTOP - WALL, W1 - WALL, W1, {"": WHITE, "-z": INNER}, shadow=False),
    box(-2.9, -2.7, ROOF + 1.1, ROOF + 2.3, W1 - WALL, W1, WHITE, shadow=False), box(2.7, 2.9, ROOF + 1.1, ROOF + 2.3, W1 - WALL, W1, WHITE, shadow=False),
    # bridge wings, level with the roof
    box(-HALF, -CAT, ROOF - 0.25, ROOF, B1 - 7, B1 - 2, WHITE, solid=False, shadow=False), box(CAT, HALF, ROOF - 0.25, ROOF, B1 - 7, B1 - 2, WHITE, solid=False, shadow=False),
    box(-2.2, 2.2, ROOF, ROOF + 6.5, B0 + 0.5, B0 + 5.5, DARK),                                             # funnel
    box(-2.24, 2.24, ROOF + 4.5, ROOF + 5.5, B0 + 0.46, B0 + 5.54, OCHRE, solid=False, shadow=False),
    box(-0.2, 0.2, WTOP, ROOF + 10, B1 - 7.2, B1 - 6.8, WHITE, solid=False, shadow=False),                  # mast
]
for sign, inner in ((-1, "+x"), (1, "-x")):     # the wheelhouse's sides
    x0, x1 = sorted((sign * WX, sign * (WX - WALL)))
    BLOCK_PARTS += [box(x0, x1, ROOF, ROOF + 1.1, W0 + WALL, W1 - WALL, {"": WHITE, inner: INNER}, shadow=False),
                    box(x0, x1, ROOF + 2.3, WTOP - WALL, W0 + WALL, W1 - WALL, {"": WHITE, inner: INNER}, shadow=False),
                    box(x0, x1, ROOF + 1.1, ROOF + 2.3, W0 + WALL, B1 - 11, {"": WHITE, inner: INNER}, shadow=False)]
BLOCK_PARTS += wall("x", W0, -WX, WX, ROOF, WTOP - WALL, {"": WHITE, "+z": INNER}, [(4.0, 5.2, 2.1)])     # its aft wall, with a door to the roof
for k in range(3):                              # the block's forward side, storey by storey: sill, window opening with posts, lintel
    base, top = DECK + STOREY * k, DECK + STOREY * (k + 1) - (WALL if k == 2 else 0)
    BLOCK_PARTS += [box(-BX, BX, base + 2.3, top, BZ1, B1, FRONT, shadow=False)]
    BLOCK_PARTS += [box(x - 0.15, x + 0.15, base + 1.2, base + 2.3, BZ1, B1, FRONT, shadow=False) for x in (-4.75, 4.75)]
    if k:
        BLOCK_PARTS += [box(-BX, BX, base, base + 1.2, BZ1, B1, FRONT, shadow=False)]
    else:                                       # with the door from the main deck
        BLOCK_PARTS += [box(-BX, -1.0, base, base + 1.2, BZ1, B1, FRONT, shadow=False), box(1.0, BX, base, base + 1.2, BZ1, B1, FRONT, shadow=False),
                        box(-1.15, -1.0, base + 1.2, base + 2.3, BZ1, B1, FRONT, shadow=False), box(1.0, 1.15, base + 1.2, base + 2.3, BZ1, B1, FRONT, shadow=False)]
# floors with the stairwell's openings; the roof is the wheelhouse's floor and an open deck around it
BLOCK_PARTS += holed(-CAT, CAT, ROOF - WALL, ROOF, B0, B1, HOLES[ROOF], {"": WHITE, "+y": STEEL, "-y": INNER}, shadow=False)
BLOCK_PARTS += holed(-BX, BX, L2 - WALL, L2, BZ0, BZ1, HOLES[L2], TREAD, shadow=False) + holed(-BX, BX, L3 - WALL, L3, BZ0, BZ1, HOLES[L3], TREAD, shadow=False)
BLOCK_PARTS += holed(-BX, BX, L1, L1 + 0.02, BZ0, BZ1, HOLES[L1], STEEL, solid=False, shadow=False)        # paint on the deck inside
BLOCK_PARTS += FLIGHTS
# the third storey: a wall along the ship with a door, the stairwell's side is a hallway, the port side an office
BLOCK_PARTS += wall("z", 0.0, BZ0, BZ1, L3, ROOF - WALL, INNER, [(B1 - 8.0, B1 - 6.8, 2.1)])
# rails at the openings' open sides, and round the roof
BLOCK_PARTS += railing((LANE_D[0], D1), (LANE_D[0], BZ1), L1)
BLOCK_PARTS += railing((LANE_1[1], FL0), (LANE_1[1], FL1), L2) + railing((LANE_1[0], FL0), (LANE_1[1], FL0), L2)
BLOCK_PARTS += railing((LANE_2[0], FL0), (LANE_2[0], FL1), L3) + railing((LANE_2[0], FL1), (LANE_2[1], FL1), L3)
BLOCK_PARTS += railing((LANE_1[0], FL0), (LANE_1[0], FL1), ROOF) + railing((LANE_1[0], FL0), (LANE_1[1], FL0), ROOF)
BLOCK_PARTS += (railing((-CAT + 0.05, B0 + 0.05), (CAT - 0.05, B0 + 0.05), ROOF) + railing((-CAT + 0.05, B1 - 0.05), (CAT - 0.05, B1 - 0.05), ROOF)
                + railing((-CAT + 0.05, B0 + 0.05), (-CAT + 0.05, B1 - 0.05), ROOF) + railing((CAT - 0.05, B0 + 0.05), (CAT - 0.05, B1 - 0.05), ROOF))
BLOCK_WALK = (holed_cells(-BX, BX, BZ0, BZ1, L1, HOLES[L1]) + cells(-1.0, 1.0, BZ1, B1, L1) + holed_cells(-BX, BX, BZ0, BZ1, L2, HOLES[L2])
              + holed_cells(-BX, BX, BZ0, BZ1, L3, HOLES[L3]) + holed_cells(-CAT, CAT, B0, B1, ROOF, HOLES[ROOF]))

# Rooms in the hull between the hangar and the bow: a corridor on the centreline from the hangar's opening to the bow's doorway.
# To port two storage rooms with wide openings (arsenals), to starboard two crew quarters with doors.
CX = 1.5                                        # half the corridor's width
R0, R1 = RZ1 + SIDE, BOW_AT                     # the rooms: z from, to
RM = (R0 + R1 - WALL) / 2                       # the wall between the two rooms of a side
ROOM_AT = [(R0 + RM) / 2, (RM + WALL + R1) / 2]             # the middle of the aft and of the forward rooms
ROOM_PARTS = (wall("z", -CX - WALL, R0, R1, FLOOR, CEIL, INNER, [(z - 1.5, z + 1.5, 3.0) for z in ROOM_AT])
              + wall("z", CX, R0, R1, FLOOR, CEIL, INNER, [(z - 0.6, z + 0.6, 2.1) for z in ROOM_AT])
              + wall("x", RM, -IN, -CX - WALL, FLOOR, CEIL, INNER) + wall("x", RM, CX + WALL, IN, FLOOR, CEIL, INNER))
ROOM_X = (CX + WALL + IN) / 2                   # the middle of a room, across
ROOM_POINTS = {"mess": (2.0, L1, B1 - 10), "common_room": (2.0, L2, B1 - 10), "office": (-4.5, L3, B1 - 8),
               "storage_1": (-ROOM_X, FLOOR, ROOM_AT[0]), "storage_2": (-ROOM_X, FLOOR, ROOM_AT[1]),
               "quarters_1": (ROOM_X, FLOOR, ROOM_AT[0]), "quarters_2": (ROOM_X, FLOOR, ROOM_AT[1])}

HULL = keel(STERN_FROM, BOW_AT) + [
    # below the floor: the same cross section from where the stern's shape ends, then the stern's skin over a simpler solid shape
    STERN_SKIN,
    prism(both(STERN_ROWS[3], tip=False), -DRAFT, FLOOR, NAVY, look=False),
    box(-IN, IN, FLOOR - 0.02, FLOOR, AFT, STERN_FROM, STEEL, solid=False, shadow=False),                   # the hangar's floor over it
    box(-SX, SX, FLOOR - 0.02, FLOOR, STERN, AFT, STEEL, solid=False, shadow=False),
    # the stern's curved corners: solid and upright under the skin, which leans outwards, and their tops at the hull's edge
    prism(CORNERS_LOW[0], FLOOR, FORE - 0.02, {"": NAVY, "-x": INNER, "+z": INNER}), prism(CORNERS_LOW[1], FLOOR, FORE - 0.02, {"": NAVY, "+x": INNER, "+z": INNER}),
    prism(CORNERS[0], FORE - 0.02, FORE, {"": NAVY, "+y": GREEN}, solid=False, shadow=False), prism(CORNERS[1], FORE - 0.02, FORE, {"": NAVY, "+y": GREEN}, solid=False, shadow=False),
    # the sides from the floor to the hull's edge; their tops are the catwalks. Starboard with the gate for the side ramp
    side(-1, FLOOR, FORE, AFT, BOW_AT),
    side(1, FLOOR, FORE, AFT, SG0), side(1, FLOOR, FORE, SG1, BOW_AT), side(1, FLOOR + GATE_UP, FORE, SG0, SG1),
    box(-SX, GATE[0], FLOOR, CEIL, STERN, STERN + SIDE, {"": NAVY, "+z": INNER, "+x": INNER}),             # stern: the gate's posts
    box(GATE[1], SX, FLOOR, CEIL, STERN, STERN + SIDE, {"": NAVY, "+z": INNER, "-x": INNER}),
    # the main deck, with an opening over the ramp
    *holed(-IN, IN, CEIL, DECK, AFT, RZ0, HOLES[L1], {"": INNER, "+y": GREEN}), box(-SX, SX, CEIL, DECK, STERN, AFT, PLATE),
    box(RX1 + WALL, IN, CEIL, DECK, RZ0, RZ1, PLATE), box(-IN, IN, CEIL, DECK, RZ1, BOW_AT, PLATE),
    # the ramp to the deck, between the port catwalk and a wall that is also the rail of the opening
    DECK_RAMP,
    box(RX1, RX1 + WALL, FLOOR, DECK + RAIL, RZ0 - WALL, RZ1, INNER),
    box(RX0, RX1, DECK, DECK + RAIL, RZ0 - WALL, RZ0, NAVY),
    # the hangar's forward wall, with an opening on the centreline to the rooms forward of it
    box(-IN, -2.0, FLOOR, CEIL, RZ1, RZ1 + SIDE, INNER), box(2.0, IN, FLOOR, CEIL, RZ1, RZ1 + SIDE, INNER),
    box(-2.0, 2.0, FLOOR + 3.5, CEIL, RZ1, RZ1 + SIDE, INNER),
    # the deck across the stern, as high as the catwalks. The main deck lies sunk between them
    box(-SX, SX, DECK, FORE, STERN, AFT, EDGE),
]
HULL += BLOCK_PARTS + ROOM_PARTS                # the bridge block at the stern, between the catwalks, and the rooms forward of the hangar
HULL += outline(-4.0, 7.5, B1 + 7.0, BOW_AT - 2.5, DECK)                                                    # vehicle park
HULL += outline(2.0, 7.0, B1 + 0.5, B1 + 5.5, DECK, YELLOW)                                                 # where the crane for boats and light vehicles goes
HULL += railing((-HALF + 0.05, AFT), (-HALF + 0.05, BOW_AT), FORE) + railing((HALF - 0.05, AFT), (HALF - 0.05, BOW_AT), FORE)
HULL += railing((-SX, STERN + 0.05), (SX, STERN + 0.05), FORE) + corner_rail(FORE)
HULL += STAIRS + FLAPS

HULL_WALK = (cells(-HALF, -CAT, AFT, BOW_AT, FORE) + cells(CAT, HALF, AFT, BOW_AT, FORE) + cells(-SX, SX, STERN, AFT, FORE) + BLOCK_WALK
             + cells(-CAT, CAT, B1, RZ0 - WALL, DECK) + cells(RX1 + WALL, CAT, RZ0 - WALL, RZ1, DECK) + cells(-CAT, CAT, RZ1, BOW_AT, DECK)
             + cells(-IN, IN, AFT, BOW_AT, FLOOR) + cells(-SX, SX, STERN, AFT, FLOOR)
             + cells(IN, beam(FLOOR), SG0, SG1, FLOOR))
HULL_FAN = [[c[0], c[k], c[k + 1]] for c in CORNERS for k in range(1, len(c) - 1)]          # the tops of the stern's corners, to walk on
# memory points. "a+b": the point a, which is also in the selection b and so moves with that bone
HULL_POINTS = {"ship_center": (0, DECK, 0), "bridge": (0, ROOF, B1 - 6), "hangar": (0, FLOOR, -35), "gate": (sum(GATE) / 2, FLOOR, STERN),
               "ramp_bottom": ((RX0 + RX1) / 2, FLOOR, RZ0), "ramp_top": ((RX0 + RX1) / 2, DECK, RZ1), "bow_door": (0, FLOOR, BOW_AT),
               "crane": (4.5, DECK, B1 + 3.0),
               "ramp_stern_axis": (GATE[0], FLOOR, STERN), "ramp_stern_axis_end": (GATE[1], FLOOR, STERN),
               "ramp_stern_tip+ramp_stern": (sum(GATE) / 2, FLOOR, STERN - STERN_FLAP),
               "ramp_side_axis": (beam(FLOOR), FLOOR, SG0), "ramp_side_axis_end": (beam(FLOOR), FLOOR, SG1),
               "ramp_side_tip+ramp_side": (beam(FLOOR) + SIDE_FLAP, FLOOR, (SG0 + SG1) / 2), **ROOM_POINTS}


def inset(poly, t):
    """The plan moved inwards by t on every edge but the last one (the bow's open side towards the hull)."""
    cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    n, lines = len(poly), []
    for i in range(n):
        (ax, az), (bx, bz) = poly[i], poly[(i + 1) % n]
        nx, nz = bz - az, ax - bx
        if nx * (cx - ax) + nz * (cz - az) < 0:
            nx, nz = -nx, -nz
        size, d = math.hypot(nx, nz), (0 if i == n - 1 else t)
        lines.append((ax + nx / size * d, az + nz / size * d, bx - ax, bz - az))
    out = []
    for i in range(n):
        (px, pz, dx, dz), (qx, qz, ex, ez) = lines[i - 1], lines[i]
        k = ((qx - px) * ez - (qz - pz) * ex) / (dx * ez - dz * ex)
        out.append((px + dx * k, pz + dz * k))
    return out


# The bow. Its deck keeps the full width up to BOW_FROM and then runs to a point in a curve; lower down the point lies further aft
# (a raked stem), the lines are straighter, and below the floor inside the bow gets narrower earlier. So its sections are V-shaped.
# At each level: from, the point, and how full the line is (1 a straight wedge, 2 a parabola)
BOW_LINES = [(BOW_TAPER, 47.5, 1.3), (BOW_TAPER, 49.0, 1.4), (BOW_TAPER, 50.5, 1.5), (35.25, 50.8, 1.55), (BOW_FROM, 51.5, 1.7), (BOW_FROM, 52.7, 1.85),
             (BOW_FROM, BOW_TIP, 2.0)]


def bow_line(b, z0, z1, full, n=8):
    """Starboard half of the bow's plan where the hull is b wide, between z0 and its point at z1."""
    return [(b * (1 - (k / n) ** full), z0 + (z1 - z0) * k / n) for k in range(n + 1)]


BOW_ROWS = [bow_line(b, *line) for b, line in zip(BEAMS, BOW_LINES)]
BOW = both(BOW_ROWS[-1])                        # plan of the bow's deck, convex
BOW_IN = inset(BOW, WALL)
BOW_SKIN = loft(BOW_ROWS, LEVELS)
for j in range(AT_FLOOR):                       # the sides between the straight hull and lines that begin further forward
    for sign in (1, -1):
        low, high = (sign * BEAMS[j], LEVELS[j]), (sign * BEAMS[j + 1], LEVELS[j + 1])
        paint = RED if LEVELS[j + 1] <= BOOT + 1e-6 else NAVY
        BOW_SKIN += [([low + (BOW_TAPER,), low + (BOW_LINES[j][0],), high + (BOW_LINES[j + 1][0],)], paint),
                     ([low + (BOW_TAPER,), high + (BOW_LINES[j + 1][0],), high + (BOW_TAPER,)], paint)]
BOW_SKIN = mesh(BOW_SKIN, BOW_FROM, (0.0, -2.0, BOW_TAPER))


def bow(drop):
    """A bow: (parts, rings, walk, slopes, fan, points). drop: how far the helipad lies below the deck, 0 for a pad on the deck."""
    pad = FORE - drop
    wall_top = FORE if drop else (FORE - SIDE)       # the aft wall is also the well's aft wall
    aft = {"": INNER, "+y": GREEN}
    parts = keel(BOW_AT, BOW_TAPER) + [
        box(-IN, IN, FLOOR - 0.02, FLOOR, BOW_TAPER, BOW_FROM, STEEL, solid=False, shadow=False),         # the floor over the bow's shape
        BOW_SKIN,
        prism(BOW, FORE - 0.1, FORE, {"": NAVY, "+y": GREEN}, solid=False, shadow=False),
        # the solid shape under the skin: simpler, from the waterline's plan below the floor and the floor's plan above it
        prism(both(BOW_ROWS[2]), -DRAFT, FLOOR, NAVY, look=False), prism(both(BOW_ROWS[AT_FLOOR]), FLOOR, FORE, NAVY, look=False),
        box(-IN, IN, FLOOR, FORE - 0.1, BOW_FROM, BOW_FROM + 0.02, INNER, solid=False, shadow=False),      # and its aft side, seen from inside
        # the sides up to where the bow's shape begins; their tops are the strips of deck beside a well.
        # No wall on them: the blades of a helicopter in the well sweep over them
        side(-1, FLOOR, FORE, BOW_AT, BOW_FROM), side(1, FLOOR, FORE, BOW_AT, BOW_FROM),
        # the aft wall with the doorway: the same in every bow
        box(-IN, -DOOR / 2, FLOOR, wall_top, BOW_AT, BOW_AT + SIDE, aft), box(DOOR / 2, IN, FLOOR, wall_top, BOW_AT, BOW_AT + SIDE, aft),
        box(-DOOR / 2, DOOR / 2, FLOOR + DOOR_UP, wall_top, BOW_AT, BOW_AT + SIDE, aft),
    ]
    parts += [prism([BOW[i], BOW[i + 1], BOW_IN[i + 1], BOW_IN[i]], FORE, (FORE + BULWARK), NAVY, shadow=False) for i in range(len(BOW) - 1)]      # the wall around the bow
    walk = cells(-IN, IN, BOW_AT, BOW_FROM, FLOOR)
    slopes, rings = [], [(5.6, 6.0, WHITE)]
    if drop:
        z0 = BOW_AT + SIDE
        under = pad - SIDE                  # the ceiling of the room under the pad
        room = under - FLOOR >= 2.0         # the hold has none: its floor is the hull's
        if not room:
            under = FLOOR
        # a ramp to walk down into the well, along its port side from the aft wall: 27 degrees
        stair = ramp("z", (-WELL, -WELL + 1.4), z0 + 2 * drop, z0, pad, FORE, {"": INNER, "slope": STEEL})
        parts += [
            stair,
            mark(-WELL - 0.2, -WELL, z0, BOW_FROM, FORE, YELLOW), mark(WELL, WELL + 0.2, z0, BOW_FROM, FORE, YELLOW), mark(-WELL - 0.2, WELL + 0.2, z0 - 0.2, z0, FORE, YELLOW),
        ]
        if room:
            parts.append(box(-WELL, WELL, under, pad, z0, BOW_FROM, {"": INNER, "+y": GREEN}))              # the pad
            walk += cells(-WELL, WELL, z0, BOW_FROM, pad)
        walk += cells(-HALF, -WELL, BOW_AT, BOW_FROM, FORE) + cells(WELL, HALF, BOW_AT, BOW_FROM, FORE) + cells(-WELL, WELL, BOW_AT, z0, FORE)
        slopes.append(stair)
    else:
        parts += [
            box(-IN, IN, (FORE - SIDE), FORE, BOW_AT, BOW_FROM, PLATE),
            box(-HALF, -HALF + WALL, FORE, (FORE + BULWARK), BOW_AT, BOW_FROM, NAVY, shadow=False), box(HALF - WALL, HALF, FORE, (FORE + BULWARK), BOW_AT, BOW_FROM, NAVY, shadow=False),
        ]
        walk += cells(-HALF + WALL, HALF - WALL, BOW_AT, BOW_FROM, FORE)
        rings.append((ROTOR / 2 - 0.3, ROTOR / 2, YELLOW))      # on the open deck the Mi-8's rotor disc fits as a circle
    parts += [mark(-1.8, -1.2, PAD[1] - 2.2, PAD[1] + 2.2, pad, WHITE), mark(1.2, 1.8, PAD[1] - 2.2, PAD[1] + 2.2, pad, WHITE), mark(-1.2, 1.2, PAD[1] - 0.3, PAD[1] + 0.3, pad, WHITE)]
    fan = [[BOW_IN[0], BOW_IN[k], BOW_IN[k + 1]] for k in range(1, len(BOW_IN) - 1)]
    points = {"pad_center": (PAD[0], pad, PAD[1]), "pad_forward": (PAD[0], pad, PAD[1] + 1), "bow_door": (0, FLOOR, BOW_AT)}
    return parts, [(r0, r1, c, pad + 0.04) for r0, r1, c in rings], walk, slopes, fan, points


# name of the model: (z from, z to, parts, rings, walk, slopes, fan, points)
MODELS = {"mothership_" + name: (z0, z1, HULL, [], HULL_WALK, [DECK_RAMP] + STAIRS + FLIGHTS, HULL_FAN, HULL_POINTS) for name, (z0, z1) in SECTIONS.items()}
MODELS.update({"mothership_bow_" + name: (BOW_AT, BOW_TIP) + bow(drop) for name, drop in BOWS.items()})


def centre(name):
    return (MODELS[name][0] + MODELS[name][1]) / 2


def model(name, prefix):
    z0, z1, parts, rings, walk, slopes, fan, points = MODELS[name]
    mid = (z0 + z1) / 2
    mat = prefix + "ship.rvmat"
    parts = [p for p in (cut(p, z0, z1) for p in parts) if p]
    auto = (("autocenter", "0"),)
    lods = []

    lod = Lod()
    for part in parts:
        if part["kind"] == "mesh":
            for corners, paint in part["faces"]:
                a, b, c = corners[:3]
                u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
                n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
                size = math.sqrt(sum(x * x for x in n))
                if size < 1e-9:                                     # two corners in one place, where lines meet
                    continue
                if sum(n[k] * (sum(p[k] for p in corners) / len(corners) - part["ref"][k]) for k in range(3)) < 0:
                    size = -size
                lod.face([lod.point((x, y, z - mid)) for x, y, z in corners], [x / size for x in n], colour(paint), mat)
        elif part["look"]:
            lod.convex(*body(part, -mid), part["paint"], mat, {part["bone"]} if "bone" in part else ())
    for r0, r1, c, y in rings:                                      # helipad circles as flat pieces
        for k in range(64):
            a, b = 2 * math.pi * k / 64, 2 * math.pi * (k + 1) / 64
            lod.flat([(PAD[0] + r * math.sin(t), PAD[1] - mid + r * math.cos(t)) for r, t in ((r0, a), (r1, a), (r1, b), (r0, b))], y, colour(c), mat)
    lods.append(lod.out(VIEW_1, auto))

    def solid(material="", component=True, shadow=False, geo=False):
        """geo: with the parts that only stop what walks or drives (railings)."""
        lod, k = Lod(triangles=shadow), 0
        for part in parts:
            if not (part["shadow"] and part["solid"] in (True, "shadow") if shadow else part["solid"] is True or (geo and part["solid"] == "geo")):
                continue
            k += 1
            corners, faces = body(part, -mid, shadow)
            sels = ({f"Component{k:02d}"} if component else set()) | ({part["bone"]} if "bone" in part else set())
            lod.convex(corners, faces, None, material, sels, welded=True)
        return lod

    lods.append(solid(component=False, shadow=True).out(SHADOW, sharp=True))
    lods.append(solid(geo=True).out(GEOMETRY, auto + (("class", "house"), ("map", "hide")), MASS, True))
    lod = Lod()
    for point, p in points.items():
        if z0 <= max(p[2], STERN) < z1 or p[2] == z1 == BOW_AT:
            lod.point((p[0], p[1], p[2] - mid), set(point.split("+")))
    lods.append(lod.out(MEMORY, uv=False))
    lod = Lod()
    for x0, x1, c0, c1, y in walk:
        c0, c1 = max(c0, z0), min(c1, z1)
        if c1 - c0 > 1e-6:
            lod.flat([(x0, c0 - mid), (x1, c0 - mid), (x1, c1 - mid), (x0, c1 - mid)], y)
    for part in slopes:
        if cut(part, z0, z1):
            corners, faces = body(part, -mid)
            lod.face([lod.point(corners[i]) for i in faces[2]], (0.0, 1.0, 0.0))   # up is near enough: face() only uses it to pick the side
    for poly in fan:
        if all(z0 - 1e-6 <= z <= z1 + 1e-6 for _, z in poly):
            lod.flat([(x, z - mid) for x, z in poly], FORE)
    for part in parts:                                              # the top of a moving ramp, in its bone
        if "bone" in part:
            (x0, x1), (c0, c1) = part["x"], part["z"]
            lod.flat([(x0, c0 - mid), (x1, c0 - mid), (x1, c1 - mid), (x0, c1 - mid)], part["y"][1], sels={part["bone"]})
    lods.append(lod.out(ROADWAY))
    lods.append(solid().out(VIEW_GEOMETRY, sharp=True))
    lods.append(solid(prefix + "fire_metal.rvmat").out(FIRE_GEOMETRY, sharp=True))
    return dict(version=257, lods=lods)


# without arguments: the addon's data folder, and its path in the game
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "addons", "mothership", "data"))
PREFIX = "cvo\\cvo\\addons\\mothership\\data"

MODEL_CFG = """// generated by tools/models/mothership.py
class CfgSkeletons {
    class Default {
        isDiscrete = 1;
        skeletonInherit = "";
        skeletonBones[] = {};
    };
    class cvo_mothership_skeleton: Default {};
%s};

class CfgModels {
    class Default {
        sectionsInherit = "";
        sections[] = {};
        skeletonName = "";
    };
%s};
"""
SKELETON = """    class cvo_%s_skeleton: Default {
        skeletonBones[] = {%s};
    };
"""
MODEL_CLASS = """    class %s: Default {
        skeletonName = "%s";
        sections[] = {};
        class Animations {%s};
    };
"""
# a ramp: phase 0 is closed (its FLAP_UP), phase 1 the lowest (FLAP_DOWN). A positive angle lifts the free end
ANIMATION = """
            class %s {
                type = "rotation";
                source = "%s";
                selection = "%s";
                begin = "%s_axis";
                end = "%s_axis_end";
                memory = 1;
                minValue = 0;
                maxValue = 1;
                angle0 = %.4f;
                angle1 = %.4f;
            };
        """

SECTIONS_HPP = """// generated by tools/models/mothership.py - included by CfgVehicles.hpp, after GVAR(section)
%s
// the parts a ship is put together from besides the placed one: {class, metres forward of the placed section}. BOW: bow_well25, ...
#define MOTHERSHIP_PARTS(BOW) {%s, {QGVAR(BOW), %s}}
"""
SECTION_CLASS = """class GVAR(%s): GVAR(section) {
    model = QPATHTOF(data\\%s.p3d);%s
};
"""
# what a part with ramps tells functions/fn_ramp.sqf: the sources, and for each the angles of phase 0 and 1 in degrees above level
SECTION_RAMPS = """
    GVAR(ramps)[] = {%s};
    GVAR(rampAngles)[] = {%s};
    class AnimationSources {
%s    };"""
SECTION_SOURCE = """        class %s {
            source = "user";
            animPeriod = 12;
            initPhase = 0;
        };
"""

RVMAT = """// generated by tools/models/mothership.py
ambient[] = {1,1,1,1};
diffuse[] = {1,1,1,1};
forcedDiffuse[] = {0,0,0,0};
emmisive[] = {0,0,0,1};
specular[] = {%s,1};
specularPower = %d;
PixelShaderID = "%s";
VertexShaderID = "%s";
"""
STAGES = ("#(argb,8,8,3)color(0.5,0.5,1,1,NOHQ)", "#(argb,8,8,3)color(0.5,0.5,0.5,0.5,DT)", "#(argb,8,8,3)color(0,0,0,0,MC)",
          "#(argb,8,8,3)color(1,1,1,1,AS)", "#(argb,8,8,3)color(1,0.05,0.2,1,SMDI)", "#(ai,64,64,1)fresnel(1.4,0.5)", "a3\\data_f\\env_land_co.paa")
STAGE = """class Stage%d {
    texture = "%s";
    uvSource = "tex";
    class uvTransform {
        aside[] = {1,0,0};
        up[] = {0,1,0};
        dir[] = {0,0,0};
        pos[] = {0,0,0};
    };
};
"""


def main():
    if len(sys.argv) not in (1, 3):
        sys.exit(__doc__)
    data, prefix = sys.argv[1:] if len(sys.argv) == 3 else (DATA, PREFIX)
    prefix = prefix.rstrip("\\") + "\\"
    os.makedirs(data, exist_ok=True)

    def text(name, s):
        with open(os.path.join(data, name), "w", newline="\r\n") as fh:
            fh.write(s)

    for old in os.listdir(data):                                    # models of an earlier layout
        if old.endswith(".p3d") and old[:-4] not in MODELS:
            os.remove(os.path.join(data, old))
    for name in MODELS:
        path = os.path.join(data, name + ".p3d")
        mlod.save(model(name, prefix), path)
        m = mlod.load(path)                                         # reads it back: a broken file stops here
        print("wrote", path, "-", len(m["lods"][0]["faces"]), "faces to see")
    bones = {name: [p["bone"] for p in m[2] if "bone" in p and cut(p, m[0], m[1])] for name, m in MODELS.items()}
    text("model.cfg", MODEL_CFG % (
        "".join(SKELETON % (name, ", ".join('"%s", ""' % b for b in bs)) for name, bs in bones.items() if bs),
        "".join(MODEL_CLASS % (name, "cvo_%s_skeleton" % name if bs else "cvo_mothership_skeleton",
                               "".join(ANIMATION % (b, b, b, b, b, math.radians(FLAP_UP[b]), math.radians(FLAP_DOWN)) for b in bs)) for name, bs in bones.items())))
    placed = centre("mothership_" + PLACED)
    others = ", ".join('{QGVAR(%s), %g}' % (name, centre("mothership_" + name) - placed) for name in SECTIONS if name != PLACED)
    text("sections.hpp", SECTIONS_HPP % ("".join(SECTION_CLASS % (name[len("mothership_"):], name, SECTION_RAMPS % (
        ", ".join('"%s"' % b for b in bones[name]), ", ".join("{%g, %g}" % (FLAP_UP[b], FLAP_DOWN) for b in bones[name]), "".join(SECTION_SOURCE % b for b in bones[name])) if bones[name] else "") for name in MODELS),
                                         others, "%g" % (centre("mothership_bow_flat") - placed)))
    text("ship.rvmat", RVMAT % ("0.08,0.08,0.08", 40, "Super", "Super") + "".join(STAGE % (i, t) for i, t in enumerate(STAGES, 1)))
    text("fire_metal.rvmat", RVMAT % ("0,0,0", 0, "Normal", "Basic") + 'surfaceInfo = "a3\\data_f\\penetration\\metal_plate.bisurf";\n')


if __name__ == "__main__":
    main()
