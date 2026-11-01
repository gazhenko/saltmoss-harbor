"""
Shared set-building helpers for the Beyond-the-Fog destinations (models/places_skerry.py, places_cathedral.py,
places_ice.py). No models of its own (build.py --all imports every module, so MODELS is empty).

  * PlaceModel: a budgeted TownModel whose big masses drop the faces that sit wholly under the opaque sea (never seen).
  * LocalUnion: smooth union of many primitives evaluated only near each one, so island-sized rock and ice masses made
    of dozens of faceted Chunks (the sea stacks' look, models/town_sea.py) mesh in seconds at a coarse grid.
  * HeightField: a 2D height grid as an SDF (floes, gentle ground), closed below.
  * skin(): a cushion pressed onto the up-facing parts of a surface (turf caps, snow) with a lumpy, lipped edge.
  * weather_rock(): sea-scale tide marks on rock (wet band, weed, slime, barnacle speckle, lichen, gull streaks).
  * stone_jetty(), timber_landing(): walkable decks at y = DECK built from dressed stone or from the town's pier kit.
  * tussocks(), gull_nest(): wind-bent grass and nesting gulls.

Conventions (Docs/EXPANSION.md §6): one composite model per place, origin at the place centre at sea level (y = 0),
+z = north (out to sea); the boat arrives from the south. Decks sit at DECK = 1.8 like the town's (town_layout.DECK).
Sockets face along their local +Z (yaw 0 = +z); `berth` is the Sally Mae's own origin (waterline, keel centre) and
yaw, exactly like the town's `boat_berth` anchor.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage

from clay import Prim, Func, Box, Sphere, Ellipsoid, Capsule, Cylinder, Torus, Tube, HalfSpace, euler, shade, mix, fbm, vnoise, rgb, smin
from kit_town import TownModel, TP, T, frame, rot_axis, board, post, piling, rope, patches, band, below
from town_nature import NP, Chunk, surface_points
import kit_props as KP

MODELS = {}
DECK = 1.8


def yaw_of(d):
    """Yaw (deg) that turns +z toward the horizontal direction d."""
    return math.degrees(math.atan2(float(d[0]), float(d[2])))


def fwd(yaw):
    a = math.radians(yaw)
    return np.array([math.sin(a), 0.0, math.cos(a)])


# ----------------------------------------------------------------------------------------------------------------
# model


class PlaceModel(TownModel):
    """TownModel for a whole destination. Pieces with a `drop_below` attribute lose every face lying wholly under that
    height before decimation (the sea is opaque clay: nothing under ~-0.6 is ever seen)."""

    def __init__(self, name, budget=140000, seed=None):
        super().__init__(name, budget=budget, res=0.02, seed=seed)
        self.min_tris = 16

    def _raw(self, p):
        v, f = TownModel._raw(self, p)
        cut = getattr(p, "drop_below", None)
        if cut is not None and len(f):
            keep = v[f][:, :, 1].max(axis=1) > cut
            f = f[keep]
            used = np.unique(f)
            remap = -np.ones(len(v), np.int64)
            remap[used] = np.arange(len(used))
            v, f = v[used], remap[f]
        return v, f


def mass(m, merge, color, *, res, decimate, drop_below=-1.6, gloss=40, lumps=0.05, lump_freq=0.6, dents=0, dent_size=0.4,
         dent_depth=0.05, mottle=0.1, mat=0):
    """A big, coarse-gridded piece (no baked AO: its neighbourhood is the whole set) with a fixed triangle count."""
    p = m.piece(color=color, gloss=gloss, merge=merge, res=res, lumps=lumps, lump_freq=lump_freq, dents=dents, dent_size=dent_size,
                dent_depth=dent_depth, mottle=mottle, ao=False, decimate=decimate, mat=mat)
    p.drop_below = drop_below
    return p


# ----------------------------------------------------------------------------------------------------------------
# primitives


class LocalUnion(Prim):
    """Smooth union (k) of many primitives, each evaluated only inside its own bounds padded by `pad`; elsewhere its
    distance is taken as the distance to that padded box plus pad (a positive under-estimate far from the surface, so
    the zero set is unchanged). Prims may carry their own `color` attribute for attributes()."""

    def __init__(self, prims, k=0.3, pad=None):
        super().__init__()
        self.prims = list(prims)
        self.k = k
        self.pad = pad if pad is not None else max(1.0, 3 * k)
        self.boxes = []
        for q in self.prims:
            lo, hi = q.bounds()
            self.boxes.append((np.asarray(lo, float) - self.pad, np.asarray(hi, float) + self.pad))

    def sdf(self, P):
        d = np.full(len(P), 1e9)
        for q, (lo, hi) in zip(self.prims, self.boxes):
            o = np.maximum(lo - P, 0) + np.maximum(P - hi, 0)
            db = np.sqrt((o * o).sum(1))
            inside = db <= 0.0
            di = db + self.pad
            if inside.any():
                di[inside] = q(P[inside])
            d = smin(d, di, self.k)[0]
        return d

    def bounds(self):
        lo = np.min([b[0] for b in self.boxes], axis=0) + self.pad * 0.5
        hi = np.max([b[1] for b in self.boxes], axis=0) - self.pad * 0.5
        return lo, hi


class HeightField(Prim):
    """Ground y = H(x, z) from a 2D grid H[i, j] at (x0 + i*cell, z0 + j*cell), bilinear, slope-normalised; closed
    below at y_floor and outside the grid (cells with H <= y_floor are empty)."""

    def __init__(self, H, x0, z0, cell, y_floor):
        super().__init__()
        self.H = np.asarray(H, float)
        self.x0, self.z0, self.cell, self.y_floor = x0, z0, cell, y_floor
        gx, gz = np.gradient(self.H, cell)
        self.S = np.sqrt(1 + gx * gx + gz * gz)

    def _at(self, A, x, z):
        fx = (x - self.x0) / self.cell
        fz = (z - self.z0) / self.cell
        return ndimage.map_coordinates(A, [fx, fz], order=1, mode="nearest")

    def height(self, x, z):
        return self._at(self.H, np.asarray(x, float), np.asarray(z, float))

    def sdf(self, P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        h = self._at(self.H, x, z)
        s = self._at(self.S, x, z)
        d = (y - h) / s
        d = np.maximum(d, self.y_floor - y)
        nx, nz = self.H.shape
        ox = np.maximum(np.maximum(self.x0 - x, x - (self.x0 + (nx - 1) * self.cell)), 0)
        oz = np.maximum(np.maximum(self.z0 - z, z - (self.z0 + (nz - 1) * self.cell)), 0)
        return np.maximum(d, np.hypot(ox, oz))

    def bounds(self):
        nx, nz = self.H.shape
        return (np.array([self.x0, self.y_floor - 0.1, self.z0]),
                np.array([self.x0 + (nx - 1) * self.cell, self.H.max() + 0.5, self.z0 + (nz - 1) * self.cell]))


def blob_height(shape, x0, z0, cell, blobs, base=-3.0, smooth=1.5):
    """Height grid from overlapping elliptical domes [(cx, cz, rx, rz, h, power)], max-combined, then blurred."""
    nx, nz = shape
    X, Z = np.meshgrid(x0 + np.arange(nx) * cell, z0 + np.arange(nz) * cell, indexing="ij")
    H = np.full(shape, base, float)
    for cx, cz, rx, rz, h, pw in blobs:
        e = np.sqrt(((X - cx) / rx) ** 2 + ((Z - cz) / rz) ** 2)
        H = np.maximum(H, base + (h - base) * np.clip(1 - e ** pw, 0, 1))
    return ndimage.gaussian_filter(H, smooth / cell), X, Z


def noise2(X, Z, scale, seed, octaves=3):
    P = np.stack([X / scale, np.full(X.shape, 0.37 * seed), Z / scale], axis=-1).reshape(-1, 3)
    return fbm(P, octaves, seed).reshape(X.shape)


def up_est(f, P, a=0.45):
    """~ the y component of the surface normal of sdf f near P (finite difference over a)."""
    return np.clip((f(P + np.array([0, a, 0])) - f(P - np.array([0, a, 0]))) / (2 * a), -1, 1)


def skin(m, merge, f, lo, hi, thick, color, *, up=0.55, y_min=-1e9, seed=0, freq=0.5, res=0.12, decimate=6000, gloss=30,
         lumps=0.03, lump_freq=1.2, ragged=0.25, drop_below=None, mottle=0.1):
    """A cushion of clay (turf, snow, moss) pressed onto the parts of surface f whose normal points up (n_y > up) and
    that lie above y_min: lumpy thickness, a ragged edge, a rounded lip where it ends. Returns the Piece (paint it)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)

    def g(P):
        d = f(P)
        near = d < thick * 3 + 0.3
        out = np.full(len(P), 1.0)
        if not near.any():
            return out + d
        Q = P[near]
        dq = d[near]
        ny = up_est(f, Q)
        t = thick * (0.6 + 0.8 * np.clip(fbm(Q * freq, 2, seed) + 0.5, 0, 1))
        edge = up + ragged * fbm(Q * freq * 1.7, 2, seed + 1)
        out[near] = np.maximum.reduce([dq - t, -(dq + 0.02), (edge - ny) * 2.0, y_min - Q[:, 1]])
        out[~near] = d[~near]
        return out
    p = m.piece(color=color, gloss=gloss, merge=merge, res=res, lumps=lumps, lump_freq=lump_freq, mottle=mottle, ao=False, decimate=decimate)
    p.add(Func(g, lo, hi))
    if drop_below is not None:
        p.drop_below = drop_below
    return p


# ----------------------------------------------------------------------------------------------------------------
# weathering


def weather_rock(p, base, *, seed=0, wet=0.8, lichen=True, guano=None, barnacle=True, scale=1.0):
    """Tide marks on a sea-scale rock piece: dark wet zone up to ~wet m, weed and slime bands round the waterline,
    barnacle speckle, grey and orange lichen higher up; guano = list of (point, length) white streaks down from
    ledges."""
    s = scale
    p.paint(below(wet, 0.25 * s, 0.8 / s, seed), shade(base, 0.6), gloss=110, feather=0.15 * s)
    p.paint(band(-0.9, 0.3, 0.2 * s, 1.0 / s, seed + 1), TP["algae"], gloss=140, feather=0.1 * s)
    p.paint(band(0.2, 0.62, 0.12 * s, 1.4 / s, seed + 2), TP["slime"], gloss=100, feather=0.08 * s)
    if barnacle:
        p.paint(Func(lambda P: np.maximum(np.abs(P[:, 1] - 0.55) - 0.35, (0.3 - vnoise(P * 2.2 / s, seed + 3)) * 0.2), (-1e4,) * 3, (1e4,) * 3),
                TP["barnacle"], gloss=60, feather=0.05)
    if lichen:
        p.paint(Func(lambda P: np.maximum(1.4 - P[:, 1], (0.22 - fbm(P * 0.45 / s, 2, seed + 4)) * 0.1), (-1e4,) * 3, (1e4,) * 3),
                mix(NP["lichen_grey"], base, 0.35), feather=0.02)
        p.paint(Func(lambda P: np.maximum(2.2 - P[:, 1], (0.4 - fbm(P * 0.7 / s, 2, seed + 5)) * 0.1), (-1e4,) * 3, (1e4,) * 3),
                mix(NP["lichen_or"], base, 0.45), feather=0.01)
    for q, ln, w in (guano or []):
        q = np.asarray(q, float)
        p.paint(Capsule(q + np.array([0, 0.15, 0]), q - np.array([0, ln, 0]), w, w * 0.3), mix(NP["guano"], base, 0.05), feather=0.08)


def rock_chunks(rng, centre, size, n, *, flat=0.45, spread=0.8, tilt=6.0, cut=(0.62, 0.9), k=0.5, ncut=11, colors=None,
                yrange=(0.0, 1.0)):
    """n faceted Chunks scattered inside the ellipsoid-ish region (centre, size=(rx, ry, rz)): flat slabs (height
    flat*width), tilted a few degrees, for building strata-like masses. Returns a list of Chunk prims."""
    c = np.asarray(centre, float)
    sz = np.asarray(size, float)
    out = []
    for i in range(n):
        a = rng.uniform(0, 2 * np.pi)
        rr = math.sqrt(rng.uniform(0, 1)) * spread
        off = np.array([math.cos(a) * sz[0] * rr, rng.uniform(*yrange) * sz[1], math.sin(a) * sz[2] * rr])
        w = rng.uniform(0.35, 0.6) * min(sz[0], sz[2])
        r = np.array([w * rng.uniform(0.8, 1.3), w * flat * rng.uniform(0.7, 1.3), w * rng.uniform(0.8, 1.3)])
        out.append(Chunk(c + off, r, n=ncut, k=k, rot=(rng.normal() * tilt, rng.uniform(0, 360), rng.normal() * tilt), seed=int(rng.integers(1e6)),
                         cut=cut, box=True, boxd=(0.9, 1.0)))
    return out


# ----------------------------------------------------------------------------------------------------------------
# walkable decks


def stone_jetty(m, a, b, width, *, top=DECK, base=-2.4, berth_side=1, stone=(1.2, 0.6), colors=None, kerb=True, ladder=True,
                bollards=2, fenders=3, merge="jetty", deck_merge="jetty_deck", detail=1.0):
    """A jetty of big dressed stones from a (shore end, (x, z)) to b (seaward end): battered block walls coursed with
    weed and barnacles at the tide line, a flat paved top at y = top (slabs in courses across the jetty, flush on the
    berth side), a low kerb along the other edge, iron bollards and a ladder on the berth side, timber fender piles.
    berth_side = +1 puts the berth on the right of a->b, -1 on the left. Returns dict(dir, side, len, top) for
    placing sockets."""
    rng = m.rng
    a = np.array([a[0], 0.0, a[1]], float)
    b = np.array([b[0], 0.0, b[1]], float)
    L = float(np.linalg.norm(b - a))
    d = (b - a) / L
    side = np.cross([0, 1.0, 0], d) * -1  # right of a->b
    side = side * berth_side
    hw = width / 2
    colors = colors or [TP["stone"], TP["stone_dk"], TP["stone_lt"], "#857e72", "#9a9384", "#7f7b72"]
    R = np.stack([d, [0, 1.0, 0], side], axis=1)  # local x along, z toward the berth
    # core + coursed facing blocks
    blocks = []
    core = Box(a + d * L / 2 + np.array([0, (base + top) / 2 - 0.1, 0]), (L / 2 + 0.2, (top - base) / 2 - 0.05, hw - 0.35), R, round=0.2)
    blocks.append(core)
    cols = []
    for sgn in (-1, 1):
        y = base
        row = 0
        while y < top - 0.2:
            h = min(rng.uniform(stone[1] * 0.85, stone[1] * 1.2), top - 0.12 - y)
            if h < 0.2:
                break
            s = -rng.uniform(0, stone[0]) if row % 2 else -0.1
            batter = (top - y) * 0.06
            while s < L + 0.3:
                w = rng.uniform(stone[0] * 0.75, stone[0] * 1.3)
                s0, s1 = max(s, -0.4), min(s + w, L + 0.25)
                if s1 - s0 > 0.25:
                    cc = a + d * (s0 + s1) / 2 + np.array([0, y + h / 2, 0]) + side * sgn * (hw - 0.28 + batter + rng.uniform(-0.03, 0.04))
                    Rb = R @ euler((rng.normal() * 2, rng.normal() * 2.5, rng.normal() * 2))
                    blocks.append(Box(cc, ((s1 - s0) / 2 - 0.03, h / 2 - 0.025, 0.32), Rb, round=min(0.09, h * 0.3)))
                s += w
            y += h
            row += 1
    # rounded nose at the seaward end
    for k in range(4):
        y = base + k * (top - base) / 4
        blocks.append(Box(b + d * 0.05 + np.array([0, y + (top - base) / 8, 0]), (0.36, (top - base) / 8 - 0.03, hw - 0.1 + (top - y) * 0.05),
                          R @ euler((0, rng.normal() * 3, 0)), round=0.12))
    p = m.piece(color=colors[0], gloss=45, merge=merge, res=0.06, lumps=0.012, lump_freq=2.0, dents=30, dent_size=0.12, dent_depth=0.015,
                mottle=0.12, detail=1.6 * detail)
    p.add(LocalUnion(blocks, k=0.03, pad=0.4))
    p.drop_below = -1.5
    # per-block colour variation: paint each facing block's box a random stone colour
    for q in blocks[1:]:
        p.paint(Box(q.c, q.h + 0.05, q.R), colors[int(rng.integers(len(colors)))], feather=0.03)
    p.paint(patches(0.9, 0.25, 41), mix(NP["lichen_grey"], TP["stone"], 0.3), feather=0.02)
    p.paint(below(0.9, 0.15, 1.2, 42), shade(TP["stone_dk"], 0.7), gloss=110, feather=0.1)
    p.paint(band(-0.8, 0.45, 0.15, 1.5, 43), TP["algae"], gloss=140, feather=0.08)
    p.paint(band(0.3, 0.75, 0.1, 2.0, 44), TP["slime"], gloss=100, feather=0.06)
    p.paint(Func(lambda P: np.maximum(np.abs(P[:, 1] - 0.6) - 0.35, (0.3 - vnoise(P * 4.0, 45)) * 0.2), (-1e4,) * 3, (1e4,) * 3),
            TP["barnacle"], gloss=60, feather=0.04)
    # paving: slabs in courses across, flat tops at `top`, tiny tilts only
    slabs = []
    s = -0.25
    while s < L + 0.05:
        dl = rng.uniform(0.55, 0.85)
        if L + 0.1 - s < 0.45:
            dl = L + 0.1 - s
        x = -hw + 0.04
        while x < hw - 0.04:
            ww = rng.uniform(0.7, 1.25)
            if hw - 0.04 - (x + ww) < 0.4:
                ww = hw - 0.04 - x
            c = a + d * (s + dl / 2) + side * (x + ww / 2) + np.array([0, top - 0.09 + rng.normal() * 0.004, 0])
            slabs.append(Box(c, (dl / 2 - 0.018, 0.09, ww / 2 - 0.018), R @ euler((rng.normal() * 0.35, rng.normal() * 1.5, rng.normal() * 0.35)), round=0.035))
            x += ww
        s += dl
    sp = m.piece(color=TP["stone_lt"], gloss=35, merge=deck_merge, res=0.035, lumps=0.004, lump_freq=3, dents=18, dent_size=0.08, dent_depth=0.006,
                 mottle=0.1, detail=1.2 * detail)
    sp.add(LocalUnion(slabs, k=0.008, pad=0.2))
    for q in slabs:
        sp.paint(Box(q.c, q.h + 0.03, q.R), colors[int(rng.integers(len(colors)))], feather=0.02)
    sp.paint(patches(1.6, 0.3, 46), mix(NP["lichen_grey"], TP["stone_lt"], 0.4), feather=0.02)
    sp.paint(patches(3.0, 0.38, 47), TP["moss"], feather=0.015)
    # kerb along the far edge
    if kerb:
        kb = []
        s = 0.0
        while s < L - 0.2:
            w = rng.uniform(0.9, 1.4)
            c = a + d * (s + w / 2) - side * (hw - 0.17) + np.array([0, top + 0.1, 0])
            kb.append(Box(c, (w / 2 - 0.02, 0.13, 0.17), R @ euler((rng.normal() * 1.5, rng.normal() * 2, rng.normal() * 1.5)), round=0.05))
            s += w
        kp = m.piece(color=TP["stone"], gloss=40, merge=deck_merge, res=0.035, lumps=0.006, lump_freq=3, dents=10, dent_size=0.08, mottle=0.12,
                     detail=0.8 * detail)
        kp.add(LocalUnion(kb, k=0.01, pad=0.2))
        for q in kb:
            kp.paint(Box(q.c, q.h + 0.03, q.R), colors[int(rng.integers(len(colors)))], feather=0.02)
    # bollards, mooring rings and a ladder on the berth side
    for i in range(bollards):
        f = (i + 0.5) / bollards * 0.85 + 0.12
        c = a + d * L * f + side * (hw - 0.32) + np.array([0, top, 0])
        bp = m.piece(color=TP["iron"], gloss=80, merge="jetty_iron", res=0.012, lumps=0.003, dents=4, dent_size=0.03, detail=0.5)
        bp.add(Cylinder(c + np.array([0, 0.03, 0]), 0.2, 0.03, round=0.015))
        bp.add(Capsule(c + np.array([0, 0.03, 0]), c + np.array([0, 0.38, 0]), 0.12, 0.1), k=0.05)
        bp.add(Ellipsoid(c + np.array([0, 0.43, 0]), (0.16, 0.07, 0.16)), k=0.04)
        bp.paint(patches(4, 0.1, 50 + i), TP["rust"], feather=0.01)
        bp.paint(patches(2.5, 0.25, 60 + i), TP["navy"], feather=0.01)
    if ladder:
        lc = a + d * L * 0.62 + side * (hw + 0.02)
        for s_ in (-1, 1):
            post(m, "jetty_iron", lc + d * s_ * 0.24 + np.array([0, top + 0.55, 0]), lc + d * s_ * 0.24 + np.array([0, -1.2, 0]), 0.022, TP["iron"],
                 square=False, detail=0.4)
        rp = m.piece(color=TP["iron"], gloss=70, merge="jetty_iron", res=0.01, lumps=0.002, detail=0.4)
        for y in np.arange(-1.0, top, 0.3):
            rp.add(Capsule(lc - d * 0.24 + side * 0.04 + np.array([0, y, 0]), lc + d * 0.24 + side * 0.04 + np.array([0, y, 0]), 0.018), k=0.0)
        rp.paint(patches(3, 0.05, 71), TP["rust"], feather=0.01)
        rp.paint(below(0.6, 0.1, 3), TP["algae"], gloss=140, feather=0.05)
    for i in range(fenders):
        f = (i + 0.5) / fenders * 0.9 + 0.08
        c = a + d * L * f + side * (hw + 0.14)
        piling(m, "jetty_timber", c + np.array([0, top + 0.25, 0]), -2.0, 0.17, lean=(rng.normal() * 0.04, rng.normal() * 0.04), sea_y=0.0, barnacles=8,
               detail=0.8)
    return dict(dir=d, side=side, len=L, top=top, a=a, b=b, hw=hw)


def timber_landing(m, x0, x1, z0, z1, *, y=DECK, yaw=0.0, centre=(0, 0), rails=(), bents=None, pil_x=None, detail=1.0, floor=-4.0):
    """A plank landing / boardwalk on pilings using the town pier kit (town_pier.py), deck top at y. Built in the kit's
    frame (deck at 0, sea at -1.8 there) and moved into place: rotated by yaw about Y, then offset to (centre, y).
    rails = list of polylines [(x, z), ...] in the local frame."""
    from town_pier import _deck_cross, _structure, _rails
    import town_pier as TPier
    from town_bldg import move_since
    n0 = len(m.pieces)
    keep = TPier.SEA, TPier.FLOOR
    TPier.SEA, TPier.FLOOR = -y, floor - y
    try:
        _deck_cross(m, x0, x1, z0, z1, 0.0, merge="landing", detail=detail)
        _structure(m, x0, x1, z0, z1, -0.08, bents=bents, pil_x=pil_x, merge="landing_frame", piles="landing_piles", detail=0.8 * detail)
        for pts in rails:
            _rails(m, [(px, 0.0, pz) for px, pz in pts], merge="landing_rail", detail=0.8 * detail)
    finally:
        TPier.SEA, TPier.FLOOR = keep
    move_since(m, n0, (centre[0], y, centre[1]), yaw)


# ----------------------------------------------------------------------------------------------------------------
# grass, nests


def tussocks(m, merge, f, lo, hi, n, rng, *, size=(0.35, 0.7), wind=(1.0, 0.0, 0.25), up=0.75, cols=None, tris=70):
    """Wind-bent grass tussocks pressed onto surface f (where it faces up): a lumpy clump combed downwind with knife
    strokes, straw tips. Returns the list of pieces."""
    P, N = surface_points(f, lo, hi, n, rng, cond=lambda P, N: N[:, 1] > up, iters=10, tol=0.05)
    w = np.asarray(wind, float)
    w = w / np.linalg.norm(w)
    cols = cols or [NP["blade"], NP["blade_dk"], NP["blade_lt"], "#869a5a", NP["straw"]]
    out = []
    upv = np.array([0, 1.0, 0])
    for c, nn in zip(P, N):
        s = rng.uniform(*size)
        col = cols[int(rng.integers(len(cols)))]
        p = m.piece(color=col, gloss=30, merge=merge, res=max(0.022, s / 14), lumps=s * 0.012, lump_freq=8 / s, mottle=0.1, detail=0.4, decimate=tris)
        base = c - nn * s * 0.06
        p.add(Ellipsoid(base + upv * s * 0.08, (s * 0.42, s * 0.16, s * 0.42)))
        nb = int(rng.integers(7, 11))
        for j in range(nb):
            a = 2 * np.pi * j / nb + rng.normal() * 0.3
            rad = np.array([math.cos(a), 0, math.sin(a)])
            root = base + rad * s * rng.uniform(0.05, 0.3) + upv * s * 0.08
            L = s * rng.uniform(0.75, 1.3) * (1.0 - 0.25 * (rad @ w))       # shorter on the windward side
            dr = rad * 0.35 + upv + w * 0.45
            dr /= np.linalg.norm(dr)
            mid = root + dr * L * 0.5 + w * L * 0.12
            tip = root + dr * L * 0.75 + w * L * rng.uniform(0.45, 0.75) - upv * L * rng.uniform(0.0, 0.25)
            p.add(Tube([root, mid, tip], [s * 0.085, s * 0.06, s * 0.012], samples=3), k=s * 0.05)
        p.paint(HalfSpace(base + upv * s * rng.uniform(0.45, 0.65), (0, -1, 0)), NP["straw"] if rng.random() < 0.65 else NP["straw_dk"], feather=s * 0.15)
        p.paint(HalfSpace(base + upv * s * 0.12, (0, 1, 0)), shade(col, 0.7), feather=s * 0.1)
        out.append(p)
    return out


def gull_nest(m, merge, pos, rng, *, eggs=2, gull_yaw=None, s=1.0):
    """A ragged ring of twigs, weed and feathers on a ledge with speckled eggs; a sitting gull if gull_yaw is given."""
    from town_sea import gull
    c = np.asarray(pos, float)
    p = m.piece(color="#7a6a52", gloss=25, merge=merge, res=0.02 * s, lumps=0.01 * s, lump_freq=12 / s, mottle=0.12, detail=0.5, decimate=int(260))
    p.add(Torus(c + np.array([0, 0.07, 0]) * s, 0.2 * s, 0.07 * s))
    p.add(Ellipsoid(c + np.array([0, 0.02, 0]) * s, np.array([0.24, 0.05, 0.24]) * s), k=0.03 * s)
    for i in range(7):
        a = rng.uniform(0, 2 * np.pi)
        dd = np.array([math.cos(a), 0, math.sin(a)])
        t = np.cross(dd, [0, 1, 0])
        q = c + dd * 0.22 * s + np.array([0, 0.08 * s, 0])
        p.add(Capsule(q - t * 0.14 * s, q + t * 0.14 * s + np.array([0, rng.normal() * 0.03, 0]) * s, 0.012 * s), k=0.01 * s,
              color=rng.choice(["#8a7656", "#6b5b44", NP["wrack"], NP["straw"]]))
    p.sub(Ellipsoid(c + np.array([0, 0.12, 0]) * s, np.array([0.14, 0.07, 0.14]) * s), k=0.02 * s, color="#5d5040")
    p.paint(patches(9 / s, 0.25, int(rng.integers(999))), NP["guano"], feather=0.01)
    if gull_yaw is not None:
        gull(m, merge, c + np.array([0, 0.03, 0]) * s, gull_yaw, s=1.4 * s)
    else:
        for i in range(eggs):
            a = rng.uniform(0, 2 * np.pi)
            e = c + np.array([math.cos(a) * 0.05, 0.1, math.sin(a) * 0.05]) * s
            p.add(Ellipsoid(e, np.array([0.045, 0.035, 0.035]) * s, euler((0, rng.uniform(0, 180), 20))), k=0.004 * s, color="#c9bb92", gloss=90)
        p.paint(Func(lambda P: (0.55 - vnoise(P * 60 / s, 7)) * 0.05, (-1e4,) * 3, (1e4,) * 3), "#5b4a35", feather=0.004)
    return p
