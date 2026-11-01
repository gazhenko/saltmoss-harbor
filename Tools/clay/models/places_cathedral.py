"""
The Kelp Cathedral (Beyond the Fog, chapter 2): a ring of three towering pointed sea arches of dark wet basalt round
a calm lagoon, giant kelp towers rising out of the water, and Old Mother Eider's crooked patchwork houseboat moored to
a rock shelf topped with a plank landing. A collapsed fourth arch lies drowned in the lagoon (the crown's resting
place).

Local frame (Docs/EXPANSION.md §6): origin = lagoon centre at sea level, +z = north (open sea); the boat comes in from
the south through the southern arch (opening x -12..12 at the waterline, ~17 m headroom at x = 5), crosses the
lagoon and comes alongside the east face of the landing heading north.

  pillars at bearings 0 / 120 / 240 deg on a 29 m ring (columnar basalt organ pipes at the feet, blocky above,
  pinnacles to ~30 m), pointed ribs between them (apex ~26 m), fallen-block reefs under the NE and NW arches.
  landing: rock tongue x -3..3, z 6.2..21, plank deck y = 1.8 over x -2.75..2.95, z 6.3..20.3
  houseboat: hull centre (-5.7, 0, 10.5), 11 x 4.8 m, deck y ~1.55, gangplank at z = 12.5 from the landing

Sockets: berth, board_point, land, post (Eider, houseboat porch), arch_dredge (sea surface over the sunken arch),
light_0 (landing lantern), light_1 (houseboat door lantern), win_0.. (portholes), smoke (stovepipe).
"""
import math

import numpy as np
from clay import Prim, Func, Box, Sphere, Ellipsoid, Capsule, Cylinder, Torus, Tube, HalfSpace, euler, shade, mix, fbm, vnoise
from kit_town import TP, T, frame, board, post, piling, rope, patches, band, below, deck, rail_run, Shack, door, stovepipe, Rowboat
import kit_props as KP
from town_nature import NP, Chunk, surface_points, ribbon, weed_skin
from town_sea import gull, _frond
from town_bldg import Moved, calm, washing_line
from town_pier import _deck_cross
from places_kit import PlaceModel, LocalUnion, mass, yaw_of, DECK

MODELS = {}

R_RING = 29.0
PILLARS = ((0.0, 29.5), (120.0, 27.5), (240.0, 28.5))      # bearing (deg from +z), top height
ROCK = "#383e42"
ROCK_COLS = ["#2b3134", "#3d473f", "#474d51", "#30363a"]
KELP_GOLD = ["#8a7a38", "#9a8a3c", "#7a6d33", "#a8954a", NP["kelp"], NP["kelp_lt"]]

# the berth and landing
BERTH = np.array([5.25, 0.0, 12.0])
HB = np.array([-5.7, 0.0, 10.5])        # houseboat hull centre (waterline)
HB_DECK = 1.55
GANG_Z = 12.5


def radial(th):
    a = math.radians(th)
    return np.array([math.sin(a), 0.0, math.cos(a)])


def tangent(th):
    a = math.radians(th)
    return np.array([math.cos(a), 0.0, -math.sin(a)])


UP = np.array([0.0, 1.0, 0.0])


# ----------------------------------------------------------------------------------------------------------------
# primitives


class HexCol(Prim):
    """A basalt column: hexagonal prism standing on `base` (bottom centre), apothem a, height h, rounded edges."""

    def __init__(self, base, a, h, rot=None, round=0.15):
        super().__init__()
        self.c = np.asarray(base, float)
        self.R = euler(rot)
        self.a, self.h, self.rd = float(a), float(h), float(round)

    def sdf(self, P):
        q = (P - self.c) @ self.R
        x, z = np.abs(q[:, 0]), np.abs(q[:, 2])
        y = q[:, 1] - self.h / 2
        k0, k1, k2 = -0.8660254, 0.5, 0.57735
        m = np.minimum(k0 * x + k1 * z, 0)
        x = x - 2 * m * k0
        z = z - 2 * m * k1
        a = self.a - self.rd
        dx = np.hypot(x - np.clip(x, -k2 * a, k2 * a), z - a) * np.sign(z - a)
        dy = np.abs(y) - (self.h / 2 - self.rd)
        return np.minimum(np.maximum(dx, dy), 0) + np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) - self.rd

    def bounds(self):
        e = np.abs(self.R) @ np.array([self.a * 1.16, self.h / 2, self.a * 1.16])
        c = self.c + self.R @ np.array([0, self.h / 2, 0])
        return c - e - 0.05, c + e + 0.05


def move_since_R(m, n0, off, R):
    for p in m.pieces[n0:]:
        for op in p.ops:
            op.prim = Moved(op.prim, off, R)


def xf(R, off, v):
    return np.asarray(off, float) + np.asarray(R, float) @ np.asarray(v, float)


# ----------------------------------------------------------------------------------------------------------------
# rock


def dark_rock(p, seed, *, lichen=True, mussels=True):
    """Wet basalt: blue-black and grey-green blotches, pale crusty lichen high up, a glossy wet zone, a heavy mussel
    and barnacle band at the waterline."""
    p.paint(patches(0.07, 0.05, seed), ROCK_COLS[0], feather=0.05)
    p.paint(patches(0.12, 0.18, seed + 1), ROCK_COLS[1], feather=0.05)
    p.paint(patches(0.25, 0.3, seed + 2), ROCK_COLS[2], feather=0.03)
    p.paint(patches(0.6, 0.35, seed + 3), ROCK_COLS[3], feather=0.02)
    if lichen:
        p.paint(Func(lambda P: np.maximum(4.0 - P[:, 1], (0.4 - fbm(P * 0.32, 2, seed + 4)) * 0.1), (-1e4,) * 3, (1e4,) * 3),
                mix(NP["lichen_grey"], ROCK, 0.35), feather=0.02)
        p.paint(Func(lambda P: np.maximum(6.0 - P[:, 1], (0.46 - fbm(P * 0.9, 2, seed + 5)) * 0.1), (-1e4,) * 3, (1e4,) * 3),
                mix("#c9c8b2", ROCK, 0.35), feather=0.01)
        p.paint(Func(lambda P: np.maximum(3.0 - P[:, 1], (0.58 - fbm(P * 0.6, 2, seed + 6)) * 0.1), (-1e4,) * 3, (1e4,) * 3),
                mix(NP["lichen_or"], ROCK, 0.55), feather=0.01)
    p.paint(below(1.8, 0.5, 0.35, seed + 7), shade(ROCK, 0.68), gloss=120, feather=0.2)
    if mussels:
        p.paint(band(-0.9, 0.55, 0.18, 0.9, seed + 8), TP["mussel"], gloss=170, feather=0.08)
        p.paint(Func(lambda P: np.maximum(np.abs(P[:, 1] - 0.35) - 0.4, (0.32 - vnoise(P * 2.6, seed + 9)) * 0.2), (-1e4,) * 3, (1e4,) * 3),
                TP["barnacle"], gloss=60, feather=0.04)
        p.paint(band(0.45, 0.95, 0.15, 1.1, seed + 10), TP["slime"], gloss=110, feather=0.06)


def gull_streaks(p, f, lo, hi, rng, n, ymin=6.0):
    P, N = surface_points(f, lo, hi, n, rng, cond=lambda P, N: (N[:, 1] > 0.35) & (P[:, 1] > ymin), iters=12, tol=0.08)
    for q in P:
        ln = rng.uniform(1.5, 6.0)
        w = rng.uniform(0.25, 0.5)
        p.paint(Capsule(q + np.array([0, 0.2, 0]), q - np.array([0, ln, 0]), w, w * 0.3), mix(NP["guano"], ROCK, 0.06), feather=0.12)
    return P


def pillar(m, th, top, seed):
    """A bundle of tall hexagonal basalt columns (organ pipes) on an elliptical footprint, tallest in the middle
    (the spire), leaning a little toward the lagoon; a stepped skirt of short columns round the foot; a couple of
    fallen columns lying at the waterline."""
    rng = np.random.default_rng(seed)
    rad, tan = radial(th), tangent(th)
    c0 = rad * R_RING
    prims = []
    lt, rr, a0 = 10.5, 7.6, 1.75
    d = 2 * a0 * 0.97
    lean_up = UP - rad * 0.085
    lean_up /= np.linalg.norm(lean_up)
    for j in range(-6, 7):
        for i in range(-7, 8):
            u = (i + 0.5 * (j % 2)) * d
            v = j * d * 0.866
            e = (u / lt) ** 2 + (v / rr) ** 2
            if e > 1.0:
                continue
            u += rng.normal() * 0.22
            v += rng.normal() * 0.22
            h = top * (1 - 0.42 * e) + rng.uniform(-3.0, 1.5)
            if e < 0.05:
                h = top + rng.uniform(0.5, 2.0)
            base = c0 + tan * u + rad * v + np.array([0, -4.5, 0])
            Rm = frame(tan, lean_up) @ euler((rng.normal() * 1.5, rng.uniform(0, 60), rng.normal() * 1.5))
            prims.append(HexCol(base, a0 * rng.uniform(0.86, 1.05), h + 4.5, rot=Rm, round=0.24))
    # stepped skirt of short columns round the foot: low ledges on the lagoon side, taller steps outside
    n_col = 38
    for i in range(n_col):
        a = 2 * np.pi * (i + rng.normal() * 0.2) / n_col
        inner = math.sin(a) < -0.2
        k = 0.93 if inner else 1.0
        u, v = math.cos(a) * 12.4 * k, math.sin(a) * 9.4 * k
        outn = tan * math.cos(a) / 12.4 + rad * math.sin(a) / 9.4
        outn /= np.linalg.norm(outn)
        p = c0 + tan * u + rad * v + outn * rng.uniform(0.0, 0.7)
        hh = rng.uniform(1.5, 5.0) if inner else rng.uniform(3.0, 10.0)
        apo = rng.uniform(0.85, 1.3)
        prims.append(HexCol(p + np.array([0, -4.5, 0]), apo, hh + 4.5, rot=(rng.normal() * 2.5, rng.uniform(0, 60), rng.normal() * 2.5), round=0.16))
        if not inner and rng.random() < 0.4:
            p2 = p + outn * apo * 1.9 + tan * rng.normal() * 0.5
            prims.append(HexCol(p2 + np.array([0, -4.5, 0]), apo * rng.uniform(0.85, 1.05), hh * rng.uniform(0.3, 0.6) + 4.5,
                                rot=(rng.normal() * 3, rng.uniform(0, 60), rng.normal() * 3), round=0.16))
    # fallen columns lying broken at the waterline, outside the ring
    for j in range(2):
        a = rng.uniform(0.3, 2.8)
        p = c0 + tan * math.cos(a) * 14.0 + rad * math.sin(a) * 11.5
        dirv = np.cross(UP, tan * math.cos(a) + rad * math.sin(a))
        Rm = frame(dirv, UP) @ euler((0, 0, 0))
        Rl = Rm @ euler((0, 0, 90 + rng.normal() * 12)) @ euler((0, rng.uniform(0, 60), 0))
        prims.append(HexCol(p + np.array([0, -0.6, 0]) - dirv * 3.0, rng.uniform(1.0, 1.4), rng.uniform(5.0, 7.5), rot=Rl, round=0.18))
    return prims, c0


def rib_point(th0, th1, t, y_s=5.0, H=18.0):
    th = th0 + (th1 - th0) * t
    x = 2 * t - 1
    f = math.sqrt(max(4 - (1 + abs(x)) ** 2, 0)) / math.sqrt(3)       # equilateral pointed arch
    return radial(th) * (R_RING + 1.2 * math.sin(math.pi * t)) + np.array([0, y_s + H * f, 0])


def rib(th0, th1, seed):
    """A pointed arch of big jammed basalt blocks (voussoirs) springing from the pillars; haunches thicken toward the
    springing so the opening reads as a tall gothic portal; a few stubby drips under the soffit."""
    rng = np.random.default_rng(seed)
    prims = []
    n = 20
    for i in range(n):
        t = 0.04 + 0.92 * i / (n - 1)
        P = rib_point(th0, th1, t)
        Tg = rib_point(th0, th1, t + 0.01) - rib_point(th0, th1, t - 0.01)
        haunch = 1.0 + 0.7 * (1 - math.sin(math.pi * t)) ** 2
        Rm = frame(Tg, UP) @ euler((rng.normal() * 4, rng.normal() * 4, rng.normal() * 6))
        sz = rng.uniform(0.88, 1.12)
        c = P + np.array([0, -1.5 * (haunch - 1) + rng.normal() * 0.3, 0]) + radial(th0 + (th1 - th0) * t) * rng.normal() * 0.4
        prims.append(Box(c, (2.55 * sz, 3.6 * haunch * sz, 3.9 * min(haunch, 1.35) * sz), Rm, round=0.55))
        if rng.random() < 0.45:      # a smaller block jammed in proud of the face
            side = radial(th0 + (th1 - th0) * t) * rng.choice([-1, 1]) * 3.4
            prims.append(Box(c + side + UP * rng.normal() * 1.2, (1.6, 1.4, 1.2), Rm @ euler((rng.normal() * 10, rng.normal() * 15, rng.normal() * 10)), round=0.35))
    # a proud keystone at the apex
    P = rib_point(th0, th1, 0.5)
    prims.append(Box(P + np.array([0, 1.9, 0]), (1.7, 2.6, 3.0), frame(tangent(th0 + (th1 - th0) * 0.5), UP) @ euler((0, 0, rng.normal() * 6)), round=0.4))
    drips = []
    for k in range(2):
        t = rng.uniform(0.32, 0.68)
        P = rib_point(th0, th1, t)
        haunch = 1.0 + 0.7 * (1 - math.sin(math.pi * t)) ** 2
        q = P - np.array([0, 3.2 * haunch, 0]) + radial(th0 + (th1 - th0) * t) * rng.normal() * 1.0
        L = rng.uniform(0.8, 1.5)
        prims.append(Capsule(q + np.array([0, 1.2, 0]), q - np.array([0, L, 0]), rng.uniform(0.9, 1.2), 0.4))
        drips.append(q)
    return prims, drips


def rock_piece(m, prims, seed, decimate, res=0.25, lumps=0.12):
    p = mass(m, "rock", ROCK, res=res, decimate=decimate, drop_below=-1.4, gloss=55, lumps=lumps, lump_freq=0.32, dents=40, dent_size=1.1,
             dent_depth=0.14, mottle=0.12)
    p.add(LocalUnion(prims, k=0.35, pad=1.2))
    p.inter(HalfSpace((0, -4.5, 0), (0, -1, 0)), k=0.1)
    return p


def bedding_grooves(p, prims, rng, ys, seed):
    lu = LocalUnion(prims, k=0.35, pad=1.2)
    for yy in ys:
        def groove(P, _y=yy, _p=rng.uniform(0, 6)):
            g = np.abs(P[:, 1] - _y - 0.25 * np.sin(P[:, 0] * 0.6 + _p) - 0.2 * np.sin(P[:, 2] * 0.7)) - 0.08
            m_ = np.abs(P[:, 1] - _y) < 1.4
            out = np.full(len(P), 1.0)
            if m_.any():
                out[m_] = np.maximum(g[m_], -(lu(P[m_]) + 0.35))
            return out
        p.sub(Func(groove, (-1e4,) * 3, (1e4,) * 3), k=0.12, color=shade(ROCK, 0.55))


def reefs(m, rng):
    """Fallen blocks under the NE and NW arches, aprons narrowing the southern entrance, and the drowned fourth arch."""
    prims = []
    for thc in (60.0, 300.0):
        for i in range(9):
            th = thc + rng.uniform(-38, 38)
            r = R_RING + rng.uniform(-3.5, 3.5)
            c = radial(th) * r
            s = rng.uniform(1.8, 4.5)
            topy = rng.uniform(0.3, 2.8)
            hy = rng.uniform(1.2, 2.6)
            prims.append(Chunk(c + np.array([0, topy - hy, 0]), (s, hy, s * rng.uniform(0.6, 1.0)), n=10, k=0.25,
                               rot=(rng.normal() * 18, rng.uniform(0, 360), rng.normal() * 18), seed=int(rng.integers(1e6)), cut=(0.65, 0.9), box=True))
    for th in (138, 143, 149, 211, 217, 223):
        r = R_RING + rng.uniform(-3.0, 2.0)
        c = radial(th) * r
        s = rng.uniform(2.0, 3.5)
        prims.append(Chunk(c + np.array([0, rng.uniform(-1.2, 0.2), 0]), (s, 1.8, s * 0.8), n=10, k=0.25, rot=(rng.normal() * 15, rng.uniform(0, 360), rng.normal() * 15),
                           seed=int(rng.integers(1e6)), cut=(0.65, 0.9), box=True))
    # the sunken arch: a curve of broken voussoir humps, its middle drowned (the crown lies there)
    cc = np.array([-13.0, 0.0, -4.0])
    tops = [1.4, 0.9, 0.35, -0.6, -0.9, -0.7, 0.2, 0.75, 1.3]
    for i, ty in enumerate(tops):
        ph = math.radians(-60 + 180 * i / (len(tops) - 1))
        q = cc + np.array([math.cos(ph), 0, math.sin(ph)]) * 6.0
        tg = np.array([-math.sin(ph), 0, math.cos(ph)])
        Rm = frame(tg, UP) @ euler((rng.normal() * 10, rng.normal() * 8, rng.normal() * 14))
        prims.append(Chunk(q + np.array([0, ty - 1.3, 0]), (1.5, 1.3, 1.3), n=10, k=0.2, rot=Rm, seed=int(rng.integers(1e6)), cut=(0.68, 0.9), box=True))
    mid = cc + np.array([math.cos(math.radians(30)), 0, math.sin(math.radians(30))]) * 6.0
    p = mass(m, "rock", ROCK, res=0.2, decimate=6000, drop_below=-1.2, gloss=60, lumps=0.06, lump_freq=0.6, dents=30, dent_size=0.5, dent_depth=0.06)
    p.add(LocalUnion(prims, k=0.35, pad=0.9))
    p.inter(HalfSpace((0, -3.0, 0), (0, -1, 0)), k=0.05)
    dark_rock(p, 71, lichen=False)
    p.paint(patches(0.5, 0.2, 77), mix(NP["kelp"], ROCK, 0.35), gloss=150, feather=0.03)
    return mid


# ----------------------------------------------------------------------------------------------------------------
# kelp


def kelp_tower(m, base, H, rng, lean=(0.0, 0.0), stream=(1.0, 0.0, 0.35), n_st=4, blades=20):
    """A giant kelp tower: a twisted bundle of thick stipes from the bed to ~H above the water, golden gas bladders up
    it, big ruffled blades hanging out and down all round (a shaggy column from afar) and a drooping crown."""
    b = np.array([base[0], -3.0, base[1]])
    top = b + np.array([lean[0] * H, H + 3.0, lean[1] * H])
    st = m.piece(color=NP["kelp_dk"], gloss=160, merge="kelp", res=0.07, lumps=0.015, lump_freq=2.5, mottle=0.1, detail=0.5, decimate=900, ao=False)
    st.drop_below = -1.0
    ph0 = rng.uniform(0, 6)
    paths = []
    for i in range(n_st):
        a0 = 2 * np.pi * i / n_st + ph0
        pts = []
        for s_ in np.linspace(0, 1, 10):
            a = a0 + s_ * 2 * np.pi * 0.8
            r = 0.7 * (1 - 0.4 * s_)
            w = np.array([math.sin(s_ * 5.0 + ph0) * 0.45, 0, math.cos(s_ * 4.1 + ph0) * 0.4]) * s_
            pts.append(b + (top - b) * s_ + np.array([math.cos(a) * r, 0, math.sin(a) * r]) + w)
        st.add(Tube(pts, np.linspace(0.38, 0.22, len(pts)), samples=2), k=0.15)
        paths.append(pts)
    sd = np.asarray(stream, float)
    sd /= np.linalg.norm(sd)
    anchors = []
    for i in range(blades):
        s_ = rng.uniform(0.22, 0.97)
        pts = paths[i % n_st]
        f = s_ * (len(pts) - 1)
        k0 = int(f)
        q = pts[k0] + (pts[min(k0 + 1, len(pts) - 1)] - pts[k0]) * (f - k0)
        if q[1] < 1.0:
            continue
        st.add(Ellipsoid(q, (0.24, 0.34, 0.24)), k=0.06, color=NP["bladder"], gloss=200)
        out = q - (b + (top - b) * s_)
        out[1] = 0
        out = out / (np.linalg.norm(out) + 1e-9)
        anchors.append((q, out, False))
    for j in range(8):
        a = 2 * np.pi * j / 8 + rng.normal() * 0.3
        anchors.append((top + np.array([rng.normal() * 0.25, 0.1, rng.normal() * 0.25]), np.array([math.cos(a), 0, math.sin(a)]), True))
    st.paint(patches(0.6, 0.2, int(rng.integers(999))), NP["kelp"], feather=0.03)
    for q, out, crown in anchors:
        if crown:
            L = rng.uniform(3.5, 5.5)
            n = 8
            pts = [q + out * L * 0.55 * (k / (n - 1)) + np.array([0, 0.7 * math.sin(k / (n - 1) * 2.2) - L * 0.75 * (k / (n - 1)) ** 2, 0]) + sd * 0.4 * k / n
                   for k in range(n)]
        else:
            dirv = out * rng.uniform(0.6, 0.9) + sd * rng.uniform(0.2, 0.5) + np.array([0, -rng.uniform(0.7, 1.1), 0])
            dirv /= np.linalg.norm(dirv)
            L = rng.uniform(3.0, 5.0)
            n = 7
            ph = rng.uniform(0, 6)
            sv = np.cross(dirv, UP)
            sv /= np.linalg.norm(sv) + 1e-9
            pts = [q + dirv * L * k / (n - 1) + sv * 0.2 * math.sin(k * 1.3 + ph) + out * 0.25 * math.sin(k * 0.6) for k in range(n)]
        pts = np.array(pts)
        segs = np.diff(pts, axis=0)
        segs = np.vstack([segs, segs[-1:]])
        sv = np.cross(segs, UP)
        sv /= np.linalg.norm(sv, axis=1, keepdims=True) + 1e-9
        nrm = np.cross(sv, segs)
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
        col = KELP_GOLD[int(rng.integers(len(KELP_GOLD)))]
        bp = m.piece(color=col, gloss=185, merge="kelp", res=0.06, lumps=0.008, lump_freq=3, mottle=0.1, detail=0.4, decimate=40)
        w = np.array([0.18, 0.62, 0.95, 1.0, 0.9, 0.66, 0.4, 0.18])[: len(pts)] * rng.uniform(0.85, 1.2)
        ribbon(bp, pts, nrm, w, 0.05)
        bp.paint(HalfSpace(pts[-1] + (pts[0] - pts[-1]) * 0.35, pts[0] - pts[-1]), mix(col, "#c9b25a", 0.35), feather=0.3)
    return top


# ----------------------------------------------------------------------------------------------------------------
# landing


def landing(m, rng):
    prims = [Box((0.0, -1.5, 13.6), (3.0, 3.05, 7.4), round=0.35)]
    prims.append(Chunk((0.0, -0.9, 6.4), (2.7, 2.2, 1.5), n=10, k=0.2, rot=(0, 8, 0), seed=11, cut=(0.75, 0.93), box=True))
    prims.append(Chunk((-1.0, -1.3, 4.9), (1.9, 1.6, 1.4), n=10, k=0.2, rot=(4, 30, 6), seed=12, cut=(0.72, 0.92), box=True))
    for i, (x, z, sx, sz, ty) in enumerate(((-4.5, 22.0, 4.5, 2.6, 1.2), (3.0, 22.2, 3.0, 2.2, 1.4), (-8.5, 20.5, 3.0, 2.4, 0.9), (0.0, 21.8, 3.2, 2.0, 1.5),
                                           (6.5, 22.6, 2.4, 1.8, 0.8))):
        prims.append(Chunk((x, ty - 2.2, z), (sx, 2.2, sz), n=10, k=0.25, rot=(rng.normal() * 5, rng.uniform(0, 360), rng.normal() * 5),
                           seed=int(rng.integers(1e6)), cut=(0.7, 0.92), box=True))
    p = mass(m, "rock", ROCK, res=0.15, decimate=3600, drop_below=-1.2, gloss=55, lumps=0.035, lump_freq=0.7, dents=16, dent_size=0.4, dent_depth=0.05)
    p.add(LocalUnion(prims, k=0.35, pad=0.8))
    p.inter(HalfSpace((0, -4.5, 0), (0, -1, 0)), k=0.05)
    dark_rock(p, 91)
    # plank deck on sleepers resting on the rock
    for x in (-2.3, -0.1, 2.3):
        post(m, "landing_frame", (x, 1.64, 6.4), (x, 1.64, 20.2), 0.08, TP["wood_dk"], detail=0.4)
    _deck_cross(m, -2.75, 2.95, 6.3, 20.3, DECK, merge="landing", pw=(0.22, 0.3))
    # wharf face on the berth (east) side: fender piles, walers
    for z in (7.0, 9.9, 12.8, 15.7, 18.6):
        piling(m, "landing_frame", (3.17, DECK + 0.22, z), -3.5, 0.17, lean=(rng.normal() * 0.03, rng.normal() * 0.03), sea_y=0.0, barnacles=8, detail=0.7)
    for y in (1.45, 0.45):
        board(m, "landing_frame", (3.06, y, 6.3), (3.06, y, 20.2), 0.26, 0.09, (1, 0, 0), TP["wood_dk"], nails=2, detail=0.6)
    board(m, "landing_frame", (-2.86, 1.68, 6.3), (-2.86, 1.68, 20.2), 0.2, 0.08, (-1, 0, 0), TP["wood_dk"], nails=2, detail=0.5)
    board(m, "landing_frame", (0.1, 1.68, 6.16), (0.1, 1.68, 6.16), 0.2, 0.08, (0, 0, -1), TP["wood_dk"], nails=0, detail=0.3) if False else None
    board(m, "landing_frame", (-2.8, 1.68, 6.18), (2.95, 1.68, 6.18), 0.2, 0.08, (0, 0, -1), TP["wood_dk"], nails=2, detail=0.5)
    # bollards (berth side) and cleats (houseboat side)
    for z in (8.4, 15.8):
        c = np.array([2.5, DECK, z])
        bp = m.piece(color=TP["iron"], gloss=80, merge="landing_iron", res=0.012, lumps=0.003, dents=4, dent_size=0.03, detail=0.5)
        bp.add(Cylinder(c + np.array([0, 0.03, 0]), 0.2, 0.03, round=0.015))
        bp.add(Capsule(c + np.array([0, 0.03, 0]), c + np.array([0, 0.38, 0]), 0.12, 0.1), k=0.05)
        bp.add(Ellipsoid(c + np.array([0, 0.43, 0]), (0.16, 0.07, 0.16)), k=0.04)
        bp.paint(patches(4, 0.1, int(z)), TP["rust"], feather=0.01)
    cleats = []
    for z in (7.3, 18.0):
        c = np.array([-2.45, DECK, z])
        cp = m.piece(color=TP["iron"], gloss=80, merge="landing_iron", res=0.008, lumps=0.0015, detail=0.4)
        cp.add(Capsule(c + np.array([0, 0.08, -0.17]), c + np.array([0, 0.08, 0.17]), 0.035, 0.03))
        cp.add(Capsule(c + np.array([0, 0.0, -0.07]), c + np.array([0, 0.08, -0.07]), 0.032), k=0.02)
        cp.add(Capsule(c + np.array([0, 0.0, 0.07]), c + np.array([0, 0.08, 0.07]), 0.032), k=0.02)
        cp.paint(patches(6, 0.15, 3), TP["rust"], feather=0.01)
        cleats.append(c + np.array([0, 0.09, 0]))
    # iron mooring rings on the rock face at the root
    for x in (-6.0, 5.0):
        rp = m.piece(color=TP["iron"], gloss=70, merge="landing_iron", res=0.01, lumps=0.002, detail=0.3)
        rp.add(Torus((x, 1.0, 20.0), 0.16, 0.03, rot=(90, 0, 0)))
        rp.paint(patches(4, 0.0, 9), TP["rust"], feather=0.01)
    # lantern post at the root, clutter out of the way
    light = KP.lantern_post(m, T((-2.25, DECK, 19.6), 90), merge="landing_props", metal="landing_iron", glass="glass")
    KP.crab_pot_stack(m, T((1.7, DECK, 19.5), 10), merge="landing_props", net="net", n=2)
    KP.barrel(m, T((2.45, DECK, 18.3), 0), merge="landing_props")
    KP.rope_coil(m, T((2.35, DECK, 10.6), 40), merge="landing_props")
    KP.crate(m, T((-1.9, DECK, 18.4), 75), merge="landing_props")
    return light, cleats


# ----------------------------------------------------------------------------------------------------------------
# Old Mother Eider's houseboat


PATCH = [TP["rose"], TP["teal"], TP["mustard"], TP["sage"], TP["cream"], TP["slate"], "#c98b6a"]
MG = dict(trim="hb_trim", glass="glass", deco="hb_props", door="hb_trim")


def porthole(m, c, out, r=0.2):
    out = np.asarray(out, float)
    out = out / np.linalg.norm(out)
    side = np.cross(UP, out)
    Rp = frame(side, out)
    g = m.piece(color=TP["glass"], gloss=235, mat=1, merge="glass", res=0.012, lumps=0.0008, mottle=0.03, ao=False, detail=0.3)
    g.add(Cylinder(c + out * 0.035, r * 0.86, 0.02, Rp))
    b = m.piece(color=TP["brass"], gloss=170, merge="hb_metal", res=0.01, lumps=0.0015, dents=3, detail=0.5)
    b.add(Torus(c + out * 0.05, r * 0.93, 0.05, Rp))
    for k in range(6):
        a = k * np.pi / 3
        b.add(Sphere(c + out * 0.09 + side * math.cos(a) * r * 0.93 + UP * math.sin(a) * r * 0.93, 0.022), k=0.008)
    b.paint(patches(6, 0.2, 5), "#7f9a72", feather=0.01)
    return c + out * 0.04


def rocking_chair(m, t, merge="hb_props"):
    col = "#6d8a6a"
    for sx in (-1, 1):
        x = sx * 0.24
        pts = [t.p(x, 0.06 + 0.1 * (z / 0.5) ** 2, z) for z in np.linspace(-0.5, 0.55, 6)]
        p = m.piece(color=shade(col, 0.9), gloss=40, merge=merge, res=0.012, lumps=0.002, detail=0.5)
        p.add(Tube(pts, 0.025, samples=2))
        for z in (-0.22, 0.2):
            post(m, merge, t.p(x, 0.06, z), t.p(x, 0.43, z * 0.9), 0.022, col, square=False, detail=0.3)
        post(m, merge, t.p(x, 0.43, -0.25), t.p(x * 1.05, 0.95, -0.38), 0.022, col, square=False, detail=0.3)
        post(m, merge, t.p(x * 1.08, 0.62, 0.22), t.p(x * 1.08, 0.64, -0.28), 0.02, col, square=False, detail=0.3)     # arm
        post(m, merge, t.p(x * 1.08, 0.43, 0.2), t.p(x * 1.08, 0.62, 0.22), 0.016, col, square=False, detail=0.2)
    board(m, merge, t.p(-0.27, 0.45, 0.0), t.p(0.27, 0.45, 0.0), 0.48, 0.035, t.v((0, 1, 0)), col, nails=0, detail=0.4, jitter=0.4)
    for y in (0.62, 0.78, 0.92):
        board(m, merge, t.p(-0.25, y, -0.3 - (y - 0.45) * 0.2), t.p(0.25, y, -0.3 - (y - 0.45) * 0.2), 0.09, 0.025, t.v((0, 0.2, 1)), col, nails=0, detail=0.3, jitter=0.4)
    cu = m.piece(color="#b45e50", gloss=20, merge=merge, res=0.012, lumps=0.004, detail=0.4)
    cu.add(Box(t.p(0, 0.49, 0.0), (0.22, 0.04, 0.21), t.r(), round=0.035))
    cu.paint(patches(9, 0.1, 3), "#d8cdb0", feather=0.004)


def knitting_basket(m, c, merge="hb_props"):
    c = np.asarray(c, float)
    p = m.piece(color="#a8834f", gloss=25, merge=merge, res=0.01, lumps=0.003, detail=0.5)
    p.add(Cylinder(c + np.array([0, 0.12, 0]), 0.17, 0.12, round=0.03))
    p.sub(Cylinder(c + np.array([0, 0.2, 0]), 0.14, 0.12, round=0.02), k=0.01, color="#6b5234")
    p.paint(Func(lambda P: (0.3 - np.sin((P[:, 1] - c[1]) * 70) * np.sin(np.arctan2(P[:, 2] - c[2], P[:, 0] - c[0]) * 14)) * 0.02, (-1e4,) * 3, (1e4,) * 3),
            "#8a6a3e", feather=0.004)
    for k, (col, off) in enumerate((("#b8443b", (-0.05, 0.22, 0.03)), ("#5b8a86", (0.06, 0.24, -0.03)), ("#d8c58a", (0.0, 0.2, 0.08)))):
        p.add(Sphere(c + np.array(off), 0.075), k=0.01, color=col, gloss=20)
    for sx in (-1, 1):
        p.add(Capsule(c + np.array([sx * 0.03, 0.22, 0.0]), c + np.array([sx * 0.12, 0.48, -0.06]), 0.008), k=0.0, color="#d9cdb0", gloss=120)
    return p


def houseboat(m, rng):
    """Built in the hull frame (origin = hull centre at the waterline, bow -z), then moved to HB with a slight list."""
    n0 = len(m.pieces)
    L2, B2 = 5.5, 2.4
    y0, y1 = -0.7, HB_DECK - 0.08
    box = Box((0, (y0 + y1) / 2, 0), (B2, (y1 - y0) / 2, L2), round=0.22)
    rakes = [HalfSpace((0, y0, -4.2), (0, -0.55, -0.83)), HalfSpace((0, y0, 4.4), (0, -0.55, 0.83))]

    def hull_d(P):
        return np.maximum.reduce([box(P)] + [h(P) for h in rakes])
    hull = m.piece(color="#3b3631", gloss=70, merge="hb_hull", res=0.05, lumps=0.006, lump_freq=2, dents=24, dent_size=0.12, dent_depth=0.012, mottle=0.1,
                   detail=1.4)
    hull.add(box)
    for h in rakes:
        hull.inter(h, k=0.15)
    for yy in (-0.15, 0.3, 0.72, 1.12):
        hull.sub(Func(lambda P, _y=yy: np.maximum(np.abs(P[:, 1] - _y - 0.03 * np.sin(P[:, 2] * 0.7)) - 0.018, -(hull_d(P) + 0.05)), (-1e4,) * 3, (1e4,) * 3),
                 k=0.012, color="#2b2724")
    hull.paint(HalfSpace((0, 0.95, 0), (0, -1, 0)), "#5b7a8a", feather=0.03)            # faded blue topsides
    hull.paint(patches(2.2, 0.15, 31), "#3b3631", feather=0.01)                         # paint flaked back to tar
    hull.paint(patches(3.5, 0.25, 32), "#9a5246", feather=0.01)                         # odd red patches
    hull.paint(below(0.3, 0.06, 2.0, 33), TP["algae"], gloss=150, feather=0.06)
    hull.paint(band(0.2, 0.45, 0.05, 3.0, 34), TP["slime"], gloss=110, feather=0.04)
    hull.paint(Func(lambda P: np.maximum(np.abs(P[:, 1] - 0.15) - 0.2, (0.35 - vnoise(P * 9.0, 35)) * 0.2), (-1e4,) * 3, (1e4,) * 3), TP["barnacle"], feather=0.01)
    hull.drop_below = -0.9
    # rub rail round the sheer
    rr = m.piece(color=TP["wood_dk"], gloss=40, merge="hb_trim", res=0.025, lumps=0.004, detail=0.6)
    ring = [(B2 + 0.04, 1.32, z) for z in np.linspace(-L2 + 0.3, L2 - 0.3, 6)] + [(0, 1.32, L2 + 0.05)] + \
           [(-B2 - 0.04, 1.32, z) for z in np.linspace(L2 - 0.3, -L2 + 0.3, 6)] + [(0, 1.32, -L2 - 0.05), (B2 + 0.04, 1.32, -L2 + 0.3)]
    rr.add(Tube(ring, 0.07, samples=2))
    # deck
    deck(m, "hb_deck", -B2 + 0.05, B2 - 0.05, -L2 + 0.08, L2 - 0.08, HB_DECK, along="z", pw=(0.18, 0.24), detail=0.8)
    # rails: open on the east (+x) side at the gangplank
    gz = GANG_Z - HB[2]
    ry = HB_DECK
    rail_run(m, "hb_trim", [(B2 - 0.08, ry, gz + 0.65), (B2 - 0.08, ry, L2 - 0.12), (-B2 + 0.08, ry, L2 - 0.12), (-B2 + 0.08, ry, -L2 + 0.15),
                            (B2 - 0.08, ry, -L2 + 0.15), (B2 - 0.08, ry, gz - 0.65)], h=0.72, post_r=0.05, post_every=1.4, foot_y=-0.12, rail_w=0.11,
             detail=0.6)
    # cabin: patchwork board & batten, gable to the bow, patched tin roof, a touch crooked
    nc = len(m.pieces)
    hx, hz, eave, ridge = 1.45, 2.2, 1.95, 2.85
    ops = {"front": [(1.0, 1.86, -1, 1.82)]}
    sh = Shack(m, hx, hz, eave, ridge, ridge="z", walls="v", colors=PATCH, paint=None, peel=0.2, replace=0.12, trim=TP["cream"], openings=ops, roof="tin",
               roof_colors=[TP["tin"], TP["rust"], TP["teal_dk"], TP["red_dk"], TP["tin_dk"]], rust=0.55, sag=0.06, ov=0.3, ov_gable=0.35, lean=0.012,
               merge_walls="hb_walls", merge_trim="hb_trim", merge_roof="hb_roof")
    dc, out = sh.at("front", 1.43, 0.0)
    door(m, MG, dc, out, 0.78, 1.72, paint=TP["red"], peel=0.35, trim=TP["cream"])
    door_local = dc + out * 0.1 + np.array([0, 1.0, 0])
    wins = []
    for side, s in (("left", 1.2), ("left", 3.2), ("right", 2.2), ("back", 1.45)):
        c, o = sh.at(side, s, 1.25, 0.06)
        wins.append(porthole(m, c, o, 0.2 if side != "back" else 0.24))
    # flower boxes under the side portholes
    for side, s in (("left", 1.2), ("right", 2.2)):
        c, o = sh.at(side, s, 0.85, 0.05)
        KP.flower_box(m, T(c, yaw_of(o)), merge="hb_props", L=0.7, paint=TP["sage"])
    # lantern on a bracket beside the door
    lp, o = sh.at("front", 0.45, 1.9, 0.04)
    br = m.piece(color=TP["iron"], gloss=80, merge="hb_metal", res=0.007, detail=0.3)
    br.add(Tube([lp, lp + o * 0.18 + UP * 0.05, lp + o * 0.3], 0.013, samples=4))
    lamp = np.array(KP.hanging_lantern(m, T(lp + o * 0.3), merge="hb_metal", glass="glass", drop=0.06, size=0.85))
    KP.life_ring(m, T(sh.at("back", 2.4, 1.35, 0.02)[0], 180), merge="hb_props")
    smoke = stovepipe(m, "hb_roof", (0.55, sh.roof_y(0.55, -1.0) - 0.1, -1.0), 1.25, lean=(0.18, 0.08), bends=2, color=TP["rust_dk"])
    Rc = euler((0, 180 + 3.0, 1.8))
    oc = np.array([-0.65, HB_DECK, 1.2])
    move_since_R(m, nc, oc, Rc)
    door_local, lamp, smoke = (xf(Rc, oc, v) for v in (door_local, lamp, smoke))
    wins = [xf(Rc, oc, w) for w in wins]
    # porch dressing: rocking chair, knitting basket, flower pots, crates; washing line astern; a dinghy
    rocking_chair(m, T((-1.1, HB_DECK, -3.85), 150))
    knitting_basket(m, (-1.75, HB_DECK, -3.3))
    KP.flower_pot(m, T((-1.95, HB_DECK, -4.95)), merge="hb_props")
    KP.flower_pot(m, T((-1.45, HB_DECK, -5.0)), merge="hb_props", kind="thrift", r=0.13)
    KP.flower_pot(m, T((1.9, HB_DECK, -4.95)), merge="hb_props", r=0.14, h=0.22)
    KP.crate(m, T((-1.85, HB_DECK, 4.6), 10), merge="hb_props", size=(0.5, 0.36, 0.4))
    KP.barrel(m, T((1.85, HB_DECK, 4.7), 0), merge="hb_props", h=0.7, r=0.24)
    washing_line(m, "hb_props", (-1.9, HB_DECK, 3.65), (-1.9, HB_DECK, 5.1), h=1.6)
    # bow and stern cleats for the mooring lines
    bow_c, stern_c = np.array([2.05, HB_DECK + 0.08, -4.9]), np.array([2.05, HB_DECK + 0.08, 4.95])
    for c in (bow_c, stern_c):
        cp = m.piece(color=TP["iron"], gloss=80, merge="hb_metal", res=0.008, lumps=0.0015, detail=0.3)
        cp.add(Capsule(c + np.array([0, 0.0, -0.15]), c + np.array([0, 0.0, 0.15]), 0.03))
    Rh = euler((0, 0, -1.2))
    move_since_R(m, n0, HB, Rh)
    door_w, lamp_w, smoke_w = (xf(Rh, HB, v) for v in (door_local, lamp, smoke))
    wins_w = [xf(Rh, HB, w) for w in wins]
    return dict(door=door_w, lamp=lamp_w, smoke=smoke_w, wins=wins_w, bow=xf(Rh, HB, bow_c), stern=xf(Rh, HB, stern_c))


def dinghy(m, c, yaw):
    t = T(c, yaw)
    p = m.piece(color=TP["teal"], gloss=60, merge="hb_props", res=0.022, lumps=0.004, dents=6, detail=0.8)
    p.add(Rowboat(t.p(0, 0.32, 0), hl=1.3, hb=0.58, d=0.45, rot=t.R))
    p.paint(HalfSpace(t.p(0, 0.12, 0), (0, 1, 0)), "#e2dccd", feather=0.02)
    p.paint(below(0.05, 0.02, 3), TP["algae"], gloss=140, feather=0.03)
    for z in (-0.3, 0.35):
        board(m, "hb_props", t.p(-0.5, 0.17, z), t.p(0.5, 0.17, z), 0.2, 0.035, t.v((0, 1, 0)), TP["wood_lt"], nails=1, detail=0.3)
    from town_bldg import oar
    oar(m, "hb_props", t.p(-0.25, 0.25, -1.0), t.p(0.2, 0.3, 1.1))


# ----------------------------------------------------------------------------------------------------------------


def build():
    m = PlaceModel("cathedral", budget=148000, seed=4401)
    rng = m.rng
    # the three pillars and their ribs
    pf = []
    for i, (th, top) in enumerate(PILLARS):
        prims, c0 = pillar(m, th, top, 500 + i)
        p = rock_piece(m, prims, 600 + i, 12500)
        bedding_grooves(p, prims, rng, (9.0 + rng.uniform(-1, 1), 17.5 + rng.uniform(-1, 1)), 610 + i)
        dark_rock(p, 620 + i)
        f = p.sdf
        lo, hi = c0 - np.array([16, 6, 16]), c0 + np.array([16, top + 4, 16])
        lo[1], hi[1] = 2.0, top + 4
        gull_streaks(p, f, lo, hi, rng, 10)
        ws = weed_skin(m, "weed", f, c0 - np.array([16, 0.6, 16]) + np.array([0, -0.0, 0]), c0 + np.array([16, 1.9, 16]), 1.0, thick=0.16, base=-0.6,
                       seed=630 + i, res=0.1, freq=0.9, ragged=0.35, detail=0.6)
        ws.decimate, ws.ao, ws.drop_below = 2000, False, -0.8
        ws.lo_hi = None
        pf.append((p, c0, top))
    drips_all = []
    for i in range(3):
        th0 = PILLARS[i][0]
        th1 = th0 + 120.0
        prims, drips = rib(th0, th1, 700 + i)
        p = rock_piece(m, prims, 710 + i, 9000, res=0.25, lumps=0.08)
        dark_rock(p, 720 + i, mussels=False)
        for q in drips:      # wet drip streaks down the soffit and a dark stain
            p.paint(Sphere(q - np.array([0, 1.0, 0]), 1.4), shade(ROCK, 0.6), gloss=150, feather=0.4)
        lo = np.array([-40.0, 14.0, -40.0])
        hi = np.array([40.0, 28.0, 40.0])
        mid = rib_point(th0, th1, 0.5)
        gull_streaks(p, p.sdf, mid - np.array([18, 8, 18]), mid + np.array([18, 6, 18]), rng, 6, ymin=12.0)
        drips_all += drips
    dredge = reefs(m, rng)
    light0, cleats = landing(m, rng)
    hb = houseboat(m, rng)
    # gangplank from the landing down to the houseboat walkway
    for dz in (-0.34, 0.0, 0.34):
        z = GANG_Z + dz
        a = np.array([-2.25, DECK + 0.03 - 0.025, z])
        b = np.array([-4.35, HB_DECK + 0.03 - 0.025 + 0.05, z])
        board(m, "gang", a, b, 0.32, 0.05, (0, 1, 0), TP["wood_lt"], nails=2, detail=0.6, jitter=0.4)
    for k in range(5):
        x = -2.55 - k * 0.4
        y = DECK + (HB_DECK + 0.05 - DECK) * (x + 2.25) / (-4.35 + 2.25) + 0.035
        board(m, "gang", (x, y, GANG_Z - 0.5), (x, y, GANG_Z + 0.5), 0.05, 0.025, (0, 1, 0), TP["wood_dk"], nails=0, detail=0.2, knot=0)
    # mooring lines from the houseboat cleats to the landing cleats
    for a, b in ((hb["bow"], cleats[0]), (hb["stern"], cleats[1])):
        mid = (a + b) / 2 + np.array([0, -0.35, 0])
        rope(m, "gang", [a, mid, b], r=0.028, detail=0.3)
    dinghy(m, HB + np.array([-3.45, 0.0, 4.2]), 8)
    rope(m, "gang", [HB + np.array([-2.35, HB_DECK + 0.1, 4.9]), HB + np.array([-2.9, 0.6, 5.0]), HB + np.array([-3.4, 0.35, 5.5])], r=0.02, detail=0.2)
    # giant kelp towers (out of the boat lane x 3..7.5 south of the berth and the water east of it)
    towers = [((-15.5, 10.0), 17.0, (0.02, 0.0)), ((16.0, 3.5), 18.0, (0.12, -0.02)), ((-11.5, -17.5), 15.0, (0.0, -0.05)),
              ((14.5, -14.5), 14.5, (0.04, -0.06)), ((-19.0, -41.0), 19.0, (0.0, 0.0)), ((23.0, -38.0), 17.0, (0.03, 0.0)),
              ((-41.0, 7.0), 18.0, (-0.12, 0.0)), ((38.0, 21.0), 16.0, (0.05, 0.04)), ((-8.0, 44.0), 19.5, (0.0, 0.03))]
    for (x, z), H, ln in towers:
        kelp_tower(m, (x, z), H, rng, lean=ln, blades=28)
    # floating golden canopy round the rock feet and the tower bases (not in the boat lane)
    spots = [(-14.0, 8.0), (-17.0, 12.0), (15.0, 2.0), (17.0, 6.0), (-10.0, -16.0), (13.0, -13.0), (-20.0, -3.0), (-9.0, 19.0), (11.5, 23.5),
             (-18.0, -39.0), (21.0, -36.0), (-6.0, 1.5)]
    for (x, z) in spots:
        for j in range(2):
            ang = rng.uniform(0, 2 * np.pi)
            _frond(m, "canopy", (x + rng.normal() * 1.2, 0, z + rng.normal() * 1.2), (math.cos(ang), 0, math.sin(ang)), rng.uniform(1.6, 2.8), rng,
                   width=rng.uniform(0.12, 0.2), bladders=int(rng.integers(2, 5)), color=KELP_GOLD[int(rng.integers(len(KELP_GOLD)))], tris=90, res=0.02)
    # gulls on the high ledges
    for (p, c0, top) in pf:
        P, N = surface_points(p.sdf, c0 - np.array([12, -14, 12]), c0 + np.array([12, top + 2, 12]), 2, rng, cond=lambda P, N: N[:, 1] > 0.8, iters=12, tol=0.08)
        for q in P:
            gull(m, "gulls", q - np.array([0, 0.03, 0]), rng.uniform(0, 360), s=1.6)
    # sockets
    m.socket("berth", None, BERTH, (0, 0, 0))
    bp = np.array([2.45, DECK, BERTH[2]])
    m.socket("board_point", None, bp, (0, 90, 0))
    land = np.array([0.2, DECK, 13.4])
    m.socket("land", None, land, (0, -90, 0))
    post_p = np.array([-5.0, HB_DECK - 0.02, 7.3])
    m.socket("post", None, post_p, (0, 35, 0))
    m.socket("arch_dredge", None, (float(dredge[0]), 0.0, float(dredge[2])), (0, 0, 0))
    m.socket("door", None, hb["door"], (0, 180, 0))
    m.socket("light_0", None, light0)
    m.socket("light_1", None, hb["lamp"])
    for i, w in enumerate(hb["wins"]):
        m.socket(f"win_{i}", None, w)
    m.socket("smoke", None, hb["smoke"])
    for p in m.pieces:
        w = {"hb_roof": 0.55, "hb_walls": 1.3, "hb_trim": 1.2, "landing": 0.8, "hb_props": 0.7, "landing_props": 0.6}.get(p.merge)
        if w:
            p.detail *= w
    return m


MODELS["places/cathedral"] = build
