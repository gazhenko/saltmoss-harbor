"""
Skerry Point (Beyond the Fog, chapter 1): a rocky islet ~70 x 50 m rising to ~8 m, layered grey strata like the
town's sea stacks, a turf cap of wind-combed grass and sea pinks, gull nests on the ledges; a stubby whitewashed
lighthouse with a red lantern room on the knoll; Gus's whitewashed stone cottage on a paved landing quay; a short
stone jetty running south from the quay, with the Sally Mae's berth on its east side; stone steps from the quay up to
the lighthouse terrace.

Local frame (Docs/EXPANSION.md §6): origin = islet centre at sea level, +z = north (open sea), the boat arrives from
the south. Walkable: quay (x -6..8, z -20.5..-11.4, y 1.8), jetty (x 3.3..6.7, z -34.5..-20.5, y 1.8), the steps
(x 3.8..5.2, z -11.4..4.2, y 1.8 -> 8.0) and the lighthouse terrace (y 8.0).
Sockets: berth, board_point, land, post (Gus), door (cottage), lamp, plus light_*, win_*, smoke, lh_door.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import ndimage
from clay import Prim, Func, Box, Sphere, Ellipsoid, Capsule, Cylinder, Torus, Tube, HalfSpace, euler, shade, mix, fbm, vnoise, rgb, smin, smax
from kit_town import TP, T, frame, rot_axis, board, post, piling, rope, patches, band, below, window, door, shake_roof, stone_chimney
import kit_props as KP
from town_nature import NP, Chunk, surface_points
from town_bldg import Moved, move_since, frustum
import places_kit as PK
from places_kit import PlaceModel, DECK, yaw_of, fwd, mass, skin, weather_rock, stone_jetty, tussocks, gull_nest

MODELS = {}

# plan ------------------------------------------------------------------------------------------------------------
QUAY = (-6.0, 8.0, -20.5, -11.4)          # x0, x1, z0 (front, seaward), z1 (back)
JETTY_X, JETTY_Z0, JETTY_Z1, JETTY_W = 5.0, -20.8, -34.5, 3.4
COTTAGE = (-2.6, -9.2)                     # centre (x, z); front faces south onto the quay
CHX, CHZ = 3.1, 2.2                        # cottage outer half extents
STAIR_X, STAIR_W, STAIR_N, STAIR_RISE, STAIR_RUN = 4.5, 1.4, 31, 0.2, 0.5
STAIR_Z0 = QUAY[3]                         # first riser at the back edge of the quay
TOP_Y = DECK + STAIR_N * STAIR_RISE        # 8.0: lighthouse terrace
LH = (-6.2, 4.6)                           # lighthouse axis (x, z)
TERRACE = (-3.6, 5.4, STAIR_Z0 + STAIR_N * STAIR_RUN, 6.6)
BOAT_X = JETTY_X + JETTY_W / 2 + 0.31 + 1.8 + 0.15
BOAT_Z = JETTY_Z1 + 4.75 + 0.6
PROTECT = (BOAT_X - 2.6, BOAT_X + 3.5, -80.0, BOAT_Z + 5.4)      # no rock above -1.3 here (berth + approach lane)

DIP = np.array([0.055, 0.0, 0.035])        # strata dip (rise per metre in x, z)
LIME, LIME_DK, STONE_SHOW = "#ebe5d5", "#d9d1bf", "#a29d92"
RED_LAMP, RED_DOOR = "#a8372d", "#b0402f"
SLATE = ["#4f5559", "#5c6367", "#464b4f", "#575d5f"]


# ----------------------------------------------------------------------------------------------------------------
# fast big masses


class BinnedUnion(Prim):
    """Smooth union of many prims; the query points are binned on a 2D (x, z) grid and each bin only evaluates the
    prims whose padded bounds overlap it (inside a prim's padded box it is evaluated exactly, outside it counts as
    box distance + pad, a positive under-estimate)."""

    def __init__(self, prims, k=0.45, pad=1.2, cell=8.0, y_lo=None):
        super().__init__()
        self.y_lo = y_lo
        self.prims = list(prims)
        self.k, self.pad, self.cell = k, pad, cell
        self.lo = np.array([np.asarray(q.bounds()[0], float) - pad for q in self.prims])
        self.hi = np.array([np.asarray(q.bounds()[1], float) + pad for q in self.prims])

    def sdf(self, P):
        n = len(P)
        d = np.full(n, 1e9)
        if n == 0:
            return d
        c = self.cell
        bx = np.floor(P[:, 0] / c).astype(np.int64)
        bz = np.floor(P[:, 2] / c).astype(np.int64)
        key = (bx - bx.min()) * (bz.max() - bz.min() + 1) + (bz - bz.min())
        order = np.argsort(key, kind="stable")
        ks = key[order]
        uk, starts = np.unique(ks, return_index=True)
        ends = np.append(starts[1:], n)
        for s0, s1 in zip(starts, ends):
            idx = order[s0:s1]
            Q = P[idx]
            qlo, qhi = Q.min(0), Q.max(0)
            sel = np.nonzero(np.all(self.lo <= qhi, axis=1) & np.all(self.hi >= qlo, axis=1))[0]
            if not len(sel):
                continue
            dd = np.full(len(Q), 1e9)
            for j in sel:
                lo, hi = self.lo[j], self.hi[j]
                o = np.maximum(lo - Q, 0) + np.maximum(Q - hi, 0)
                db = np.sqrt((o * o).sum(1))
                inside = db <= 0.0
                di = db + self.pad
                if inside.any():
                    di[inside] = self.prims[j](Q[inside])
                dd = smin(dd, di, self.k)[0]
            d[idx] = dd
        return d

    def bounds(self):
        lo = self.lo.min(0) + self.pad * 0.5
        if self.y_lo is not None:
            lo[1] = max(lo[1], self.y_lo)
        return lo, self.hi.max(0) - self.pad * 0.5


class Carved(Prim):
    """inner prim with surface-limited carvings: each carve(P) is negative inside a groove/crack; it only bites
    `depth` into the surface (so a groove never splits the mass)."""

    def __init__(self, inner, carves, depth=0.5, k=0.08):
        super().__init__()
        self.inner, self.carves, self.depth, self.k = inner, carves, depth, k

    def sdf(self, P):
        d = self.inner(P)
        near = d < self.depth + 0.3
        if near.any():
            dn = d[near]
            Q = P[near]
            for cv in self.carves:
                c = cv(Q)
                lim = np.maximum(c, -(dn + self.depth))
                dn = smax(dn, -lim, self.k)
            d = d.copy()
            d[near] = dn
        return d

    def bounds(self):
        return self.inner.bounds()


def _strata_y(P):
    return P[:, 1] - P[:, 0] * DIP[0] - P[:, 2] * DIP[2] + 0.35 * fbm(P * np.array([0.08, 0.0, 0.08]), 2, 5)


def bedding(spacing=1.85, half=0.07, seed=0):
    """Horizontal-ish bedding grooves following the strata dip, broken here and there."""
    def f(P):
        y = _strata_y(P) / spacing
        g = (np.abs(y - np.round(y)) * spacing - half - 0.03 * fbm(P * 1.3, 2, seed))
        brk = (0.25 + fbm(P * 0.18, 2, seed + 1)) * 0.6       # positive where the groove is interrupted
        return np.maximum(g, -brk)
    return f


def joints(spacing=4.5, half=0.06, ang=25.0, seed=0):
    """Two families of near-vertical joints (cracks) at right angles, each running in broken lengths."""
    a = math.radians(ang)
    u1 = np.array([math.cos(a), 0, math.sin(a)])
    u2 = np.array([-math.sin(a), 0, math.cos(a)])

    def f(P):
        out = np.full(len(P), 1.0)
        for i, u in enumerate((u1, u2)):
            w = P @ u / spacing + 0.25 * fbm(P * 0.12, 2, seed + i)
            g = np.abs(w - np.round(w)) * spacing - half
            brk = (0.1 + fbm(P * np.array([0.25, 0.05, 0.25]), 2, seed + 7 + i)) * 0.8
            out = np.minimum(out, np.maximum(g, -brk))
        return out
    return f


# ----------------------------------------------------------------------------------------------------------------
# the islet


BLOBS = [  # (cx, cz, rx, rz, top)
    (-5.0, 4.0, 12.5, 9.5, 8.9),      # lighthouse knoll
    (7.0, 6.0, 12.0, 9.0, 7.9),       # ridge east of the knoll (the steps climb its west flank)
    (-21.0, 3.0, 10.0, 11.0, 7.4),    # west headland: cliffs
    (-30.0, 13.0, 6.0, 6.0, 5.4),     # west knob
    (21.0, 5.0, 11.0, 9.0, 5.6),      # east shoulder
    (31.0, 14.0, 5.5, 6.0, 2.8),      # east knob
    (0.0, 15.0, 22.0, 7.5, 7.2),      # north cliff top
    (-15.0, -9.0, 10.0, 8.0, 3.4),    # south-west shelf (west of the cottage)
    (17.0, -9.0, 9.0, 7.5, 2.9),      # south-east shelf
    (-8.0, -14.0, 7.0, 6.0, 2.2),     # low shelf by the quay's west wall
    (13.0, -15.5, 6.5, 4.5, 1.3),     # low shelf by the quay's east wall
    (-24.0, -12.0, 7.0, 6.0, 1.4),    # south-west reef
    (-35.0, 3.0, 4.0, 7.0, 1.6),      # west fringe
    (1.0, -5.0, 13.0, 7.5, 5.4),      # the slope behind the quay (cottage nestles into it, the steps climb it)
    (-7.0, -4.5, 8.0, 6.0, 4.6),
]


def target_h(x, z, seed=3):
    h = np.full(np.shape(x), -3.5)
    for cx, cz, rx, rz, top in BLOBS:
        e2 = ((x - cx) / rx) ** 2 + ((z - cz) / rz) ** 2
        h = np.maximum(h, -3.5 + (top + 3.5) * np.clip(1 - e2, 0, 1) ** 0.32)
    P = np.stack([np.asarray(x, float) / 9.0, np.zeros(np.shape(x)), np.asarray(z, float) / 9.0], -1).reshape(-1, 3)
    return h + 0.7 * fbm(P, 2, seed).reshape(np.shape(x)) * (h > -1)


def _protected(lo, hi):
    x0, x1, z0, z1 = PROTECT
    return hi[0] > x0 and lo[0] < x1 and hi[2] > z0 and lo[2] < z1 and hi[1] > -1.3


def islet_chunks(rng):
    """Strata slabs stacked in columns on a jittered lattice up to the target height: barrel-sided blocks with flat
    tops and bottoms (the bedding planes), dipping together, each tier a little smaller than the one below so the
    flanks step back in ledges."""
    out = []
    tilt = rot_axis(np.cross([0, 1, 0], DIP / np.linalg.norm(DIP)), -math.degrees(math.atan(np.linalg.norm(DIP))))
    sp = 7.0
    for gx in np.arange(-38, 39, sp):
        for gz in np.arange(-27, 28, sp):
            x = gx + rng.uniform(-2.2, 2.2) + (sp / 2 if int(round(gz / sp)) % 2 else 0)
            z = gz + rng.uniform(-2.2, 2.2)
            h = float(target_h(np.array([x]), np.array([z]))[0])
            if h < -0.2:
                continue
            y = -0.9 + rng.uniform(-0.3, 0.3)
            li = 0
            while y < h - 0.35:
                t = rng.uniform(1.5, 2.3)
                if h - (y + t) < 0.9:
                    t = h - y
                rr = rng.uniform(4.0, 5.2) * (1.0 - 0.08 * li)
                c = np.array([x + rng.normal() * 0.9, y + t / 2, z + rng.normal() * 0.9])
                R = tilt @ euler((rng.normal() * 1.5, rng.uniform(0, 360), rng.normal() * 1.5))
                ch = Chunk(c, (rr * rng.uniform(0.85, 1.15), t * 0.85, rr * rng.uniform(0.85, 1.15)), n=9, k=0.22, rot=R,
                           seed=int(rng.integers(1e6)), cut=(0.72, 0.95), box=True, boxd=(0.86, 0.96))
                vert = np.abs(ch.N[:, 1]) > 0.8
                vert[:-6] = False
                ch.D[vert] = t / 2 * rng.uniform(0.97, 1.0, vert.sum())
                lo, hi = ch.bounds()
                if not _protected(lo, hi):
                    out.append(ch)
                y += t
                li += 1
    return out


def core_field():
    """The islet's body as a heightfield (the strata slabs cap it), so the shelves read as one rock, not a pile."""
    cell = 1.0
    xs = np.arange(-46.0, 46.01, cell)
    zs = np.arange(-34.0, 34.01, cell)
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    H = target_h(X, Z) - 0.7
    H = np.where(H < -3.3, -6.0, H)
    H = ndimage.gaussian_filter(H, 0.9)
    x0, x1, z0, z1 = PROTECT
    m = (X > x0 - 1.0) & (X < x1 + 1.0) & (Z < z1 + 1.0)
    H[m] = np.minimum(H[m], -6.0)
    H = ndimage.gaussian_filter(H, 0.6)
    return PK.HeightField(H, xs[0], zs[0], cell, y_floor=-3.4)


def offshore_rocks(rng):
    out = []
    for (x, z, s, h) in ((-41.0, 9.0, 2.6, 2.2), (-38.0, 17.0, 1.8, 1.4), (36.0, 22.0, 2.4, 2.6), (40.0, 15.0, 1.5, 0.9),
                         (-27.0, 26.0, 2.0, 1.6), (24.0, 27.0, 1.7, 1.2), (-16.0, -27.0, 2.2, 1.0), (-30.0, -20.0, 1.6, 0.8),
                         (22.0, -22.0, 1.8, 0.9)):
        for i in range(3):
            c = np.array([x + rng.normal() * s * 0.6, -1.5 + (h + 1.5) * (0.5 if i == 0 else rng.uniform(0.2, 0.4)), z + rng.normal() * s * 0.6])
            r = np.array([s * rng.uniform(0.7, 1.1), (h + 1.5) * (0.55 if i == 0 else rng.uniform(0.3, 0.45)), s * rng.uniform(0.6, 1.0)])
            out.append(Chunk(c, r, n=10, k=0.2, rot=(rng.normal() * 8, rng.uniform(0, 360), rng.normal() * 8), seed=int(rng.integers(1e6)),
                             cut=(0.6, 0.88), box=True))
    return out


def carve_boxes():
    """Volumes cut out of the rock: the quay pit, the cottage pad, the step trench, the terrace and lighthouse ledge,
    the jetty's footprint above the water."""
    x0, x1, z0, z1 = QUAY
    cuts = [
        Box(((x0 + x1) / 2, DECK + 6.0 - 0.18, (z0 + z1) / 2 - 0.6), ((x1 - x0) / 2 + 0.3, 6.0, (z1 - z0) / 2 + 1.2), round=0.3),
        Box((COTTAGE[0], DECK + 6.0 - 0.18, COTTAGE[1] + 0.4), (CHX + 0.9, 6.0, CHZ + 0.9), round=0.4),
        Box((JETTY_X, DECK + 5.0 - 0.15, (JETTY_Z0 + JETTY_Z1) / 2), (JETTY_W / 2 + 0.6, 5.0, abs(JETTY_Z1 - JETTY_Z0) / 2 + 1.0), round=0.2),
        Box((TERRACE[0] / 2 + TERRACE[1] / 2, TOP_Y + 6.0 - 0.2, (TERRACE[2] + TERRACE[3]) / 2), ((TERRACE[1] - TERRACE[0]) / 2 + 0.5, 6.0,
            (TERRACE[3] - TERRACE[2]) / 2 + 0.6), round=0.3),
    ]
    # the step trench: a slab-bottomed box tilted to the stair pitch
    L = STAIR_N * STAIR_RUN
    ang = math.degrees(math.atan2(STAIR_N * STAIR_RISE, L))
    mid = np.array([STAIR_X, (DECK + TOP_Y) / 2 + 4.0, STAIR_Z0 + L / 2])
    cuts.append(Box(mid, (STAIR_W / 2 + 0.55, 4.2, L / 2 + 2.6), euler((-ang, 0, 0)), round=0.3))
    cuts.append(Cylinder((LH[0], TOP_Y + 5.0 - 0.25, LH[1]), 3.6, 5.0, round=0.3))
    return cuts


def islet(m):
    rng = np.random.default_rng(1889)
    chunks = islet_chunks(rng)
    print(f"[skerry] {len(chunks)} rock chunks")
    body_prim = BinnedUnion(chunks + [core_field()], k=0.5, pad=1.2, y_lo=-3.4)
    carved = Carved(body_prim, [bedding(seed=11), joints(seed=13), joints(spacing=7.0, half=0.09, ang=70.0, seed=17)], depth=0.55, k=0.1)
    rock = mass(m, "rock", "#76736b", res=0.25, decimate=46000, drop_below=-1.4, gloss=45, lumps=0.09, lump_freq=0.55, mottle=0.1)
    rock.add(carved)
    for c in carve_boxes():
        rock.sub(c, k=0.25, color=NP["rock_dk"])
    rock.inter(HalfSpace((0, -3.2, 0), (0, -1, 0)), k=0.1)
    # colour: strata bands, then tide marks, lichen, gull streaks
    strata = ["#615e58", "#857d70", "#6c7073", "#77706a", "#8f8b82"]

    def band_mask(i, n):
        def f(P):
            k = np.floor(_strata_y(P) / 1.85).astype(int) % n
            return np.where(k == i, -0.05, 0.05)
        return Func(f, (-1e4,) * 3, (1e4,) * 3)
    for i, col in enumerate(strata):
        rock.paint(band_mask(i, len(strata)), col, feather=0.06)
    rock.paint(patches(0.18, 0.25, 21), NP["rock_warm"], feather=0.05)
    guano = []
    P, N = surface_points(carved, (-36, 3.0, -8), (34, 9.5, 26), 22, rng, cond=lambda P, N: (N[:, 1] > 0.55) & (P[:, 2] > -4), iters=8, tol=0.08)
    for q in P:
        guano.append((q, rng.uniform(1.2, 3.5), rng.uniform(0.25, 0.45)))
    weather_rock(rock, NP["rock"], seed=31, wet=1.0, guano=guano)
    # offshore skerries
    off = mass(m, "rock", NP["rock_dk"], res=0.18, decimate=3500, drop_below=-1.4, gloss=50, lumps=0.05, lump_freq=0.9)
    off.add(BinnedUnion(offshore_rocks(rng), k=0.3, pad=0.8, y_lo=-2.2))
    off.inter(HalfSpace((0, -2.0, 0), (0, -1, 0)), k=0.05)
    weather_rock(off, NP["rock_dk"], seed=41, wet=1.2, lichen=True)
    off.paint(Func(lambda P: (0.25 - fbm(P * 0.5, 2, 3)) * 0.1 + np.maximum(1.2 - P[:, 1], 0), (-1e4,) * 3, (1e4,) * 3), NP["guano"], feather=0.05)
    return rock, carved, rng


class BoxCut(Prim):
    """inner minus a list of boxes (smooth k): the rock surface as it is after the quay, steps and terrace are cut."""

    def __init__(self, inner, cuts, k=0.25):
        super().__init__()
        self.inner, self.cuts, self.k = inner, cuts, k

    def sdf(self, P):
        d = self.inner(P)
        for c in self.cuts:
            d = smax(d, -c(P), self.k)
        return d

    def bounds(self):
        return self.inner.bounds()


def turf(m, carved, rng):
    lo, hi = np.array([-38.0, 2.4, -16.0]), np.array([36.0, 10.5, 24.0])
    cut_rock = BoxCut(carved, [Box(c.c, c.h + np.array([0.15, 0.0, 0.15]), c.R, round=c.rd) if isinstance(c, Box) else c for c in carve_boxes()])
    tf = skin(m, "turf", cut_rock, lo, hi, 0.3, mix("#6f8a4b", NP["rock"], 0.1), up=0.6, y_min=2.7, seed=7, freq=0.45, res=0.2, decimate=9500,
              lumps=0.05, lump_freq=0.9, ragged=0.22, drop_below=1.0)
    for c in carve_boxes():
        tf.sub(c, k=0.1)
    tf.paint(patches(0.35, 0.12, 3), "#8aa05c", feather=0.05)
    tf.paint(patches(0.22, 0.2, 4), "#566f3c", feather=0.05)
    tf.paint(patches(0.6, 0.3, 5), "#9a9a63", feather=0.04)                      # dry, salt-burnt patches
    # combed strokes along the wind (+x)
    tf.paint(Func(lambda P: (0.55 - np.cos(P[:, 2] / 0.55 + 1.5 * fbm(P * 0.15, 2, 9))) * 0.02, (-1e4,) * 3, (1e4,) * 3), "#5f7743", feather=0.006)
    return tf


def grass(m, tf, rng):
    lo, hi = np.array([-38.0, 2.6, -16.0]), np.array([36.0, 10.8, 24.0])
    tussocks(m, "grass", tf.sdf, lo, hi, 150, rng, size=(0.45, 0.95), wind=(1.0, 0.0, 0.2), up=0.72, tris=54)
    # sea-pink thrift cushions and a few straw tussocks
    P, N = surface_points(tf.sdf, lo, hi, 30, rng, cond=lambda P, N: N[:, 1] > 0.7, iters=10, tol=0.05)
    for c, n in zip(P, N):
        tp = m.piece(color="#8aa05c", gloss=30, merge="grass", res=0.04, lumps=0.01, lump_freq=8, detail=0.4, decimate=48)
        r = rng.uniform(0.25, 0.45)
        tp.add(Ellipsoid(c + n * r * 0.25, (r, r * 0.55, r)))
        tp.paint(HalfSpace(c + n * r * 0.42, -n), "#d78fa0", feather=0.04)
        tp.paint(Func(lambda P, _c=c: (0.6 - vnoise((P - _c) * 18, 3)) * 0.05, (-1e4,) * 3, (1e4,) * 3), "#e6b3c0", feather=0.01)


# ----------------------------------------------------------------------------------------------------------------
# quay, jetty, steps, terrace


def quay_and_jetty(m):
    x0, x1, z0, z1 = QUAY
    qx = (x0 + x1) / 2
    n0 = len(m.pieces)
    # the quay: a short, very wide "jetty" from the back wall out to its seaward front
    stone_jetty(m, (qx, z1 + 0.3), (qx, z0), x1 - x0, berth_side=1, stone=(1.3, 0.62), kerb=False, ladder=False, bollards=0, fenders=0,
                merge="quay", deck_merge="quay_deck")
    J = stone_jetty(m, (JETTY_X, JETTY_Z0), (JETTY_X, JETTY_Z1), JETTY_W, berth_side=1, stone=(1.2, 0.6), bollards=2, fenders=3)
    fixed = dict(quay=4000, quay_deck=5000, jetty=3500, jetty_deck=2600)
    for p in m.pieces[n0:]:
        if p.merge in fixed:
            p.decimate = fixed[p.merge]
    return J


def steps_and_terrace(m, rng):
    cols = [TP["stone"], TP["stone_dk"], TP["stone_lt"], "#857e72", "#9a9384"]
    blocks = []
    for i in range(STAIR_N):
        top = DECK + (i + 1) * STAIR_RISE
        za = STAIR_Z0 + i * STAIR_RUN
        c = np.array([STAIR_X + rng.normal() * 0.02, top - 0.8, za + STAIR_RUN / 2 + 0.06])
        blocks.append(Box(c, (STAIR_W / 2 + rng.uniform(-0.03, 0.04), 0.8, STAIR_RUN / 2 + 0.06), euler((rng.normal() * 0.3, rng.normal() * 2.0, rng.normal() * 0.4)),
                          round=0.04))
    stair_blocks, blocks = blocks, []
    # terrace slabs (each a deep block so nothing floats where the rock dips)
    tx0, tx1, tz0, tz1 = TERRACE
    x = tx0
    while x < tx1 - 0.05:
        w = rng.uniform(0.7, 1.1)
        if tx1 - (x + w) < 0.4:
            w = tx1 - x
        z = tz0
        while z < tz1 - 0.05:
            dz = rng.uniform(0.6, 0.95)
            if tz1 - (z + dz) < 0.35:
                dz = tz1 - z
            c = np.array([x + w / 2, TOP_Y - 0.6, z + dz / 2])
            blocks.append(Box(c, (w / 2 - 0.015, 0.6, dz / 2 - 0.015), euler((rng.normal() * 0.3, rng.normal() * 1.5, rng.normal() * 0.3)), round=0.035))
            z += dz
        x += w
    for bl, merge, dec in ((stair_blocks, "steps", 2600), (blocks, "terrace", 1600)):
        p = m.piece(color=TP["stone_lt"], gloss=35, merge=merge, res=0.04, lumps=0.004, lump_freq=3, dents=16, dent_size=0.08, dent_depth=0.006,
                    mottle=0.1, detail=1.0, decimate=dec)
        p.add(PK.LocalUnion(bl, k=0.01, pad=0.2))
        for q in bl:
            p.paint(Box(q.c, q.h + 0.03, q.R), cols[int(rng.integers(len(cols)))], feather=0.02)
        p.paint(patches(1.6, 0.3, 46), mix(NP["lichen_grey"], TP["stone_lt"], 0.4), feather=0.02)
        p.paint(patches(2.6, 0.36, 47), TP["moss"], feather=0.015)
    # iron hand rail up the east side of the steps
    L = STAIR_N * STAIR_RUN
    pts = []
    for f in np.linspace(0, 1, 9):
        z = STAIR_Z0 + 0.2 + f * (L - 0.4)
        y = DECK + (z - STAIR_Z0) / STAIR_RUN * STAIR_RISE + 0.2
        pts.append(np.array([STAIR_X + STAIR_W / 2 + 0.12, y, z]))
    rp = m.piece(color=TP["iron"], gloss=80, merge="iron", res=0.016, lumps=0.002, detail=0.6)
    for q in pts:
        rp.add(Capsule(q + np.array([0, -0.8, 0]), q + np.array([0, 0.85, 0]), 0.024), k=0.0)
    rp.add(Tube([q + np.array([0, 0.85, 0]) for q in pts], 0.026, samples=None), k=0.01)
    rp.paint(patches(2.5, 0.1, 5), TP["rust"], feather=0.01)


# ----------------------------------------------------------------------------------------------------------------
# keeper's cottage (built facing +z, floor y = 0, then turned to face the quay)


def _mortar(hx, hz, cw=0.58, ch=0.3, w=0.03, depth=0.02):
    def f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        gable = np.abs(x) / hx > np.abs(z) / hz
        u = np.where(gable, z, x)
        row = np.floor(y / ch)
        uu = u / cw + 0.5 * (row % 2) + 0.13 * np.sin(row * 2.3)
        du = np.abs(uu - np.round(uu)) * cw
        dv = np.abs(y / ch - np.round(y / ch)) * ch
        e = np.minimum(du, dv)
        return depth * np.exp(-(e / w) ** 2)
    return f


class Walls(Prim):
    def __init__(self, inner, groove):
        super().__init__()
        self.inner, self.groove = inner, groove

    def sdf(self, P):
        d = self.inner(P)
        nr = np.abs(d) < 0.08
        if nr.any():
            d = d.copy()
            d[nr] += self.groove(P[nr])
        return d

    def bounds(self):
        return self.inner.bounds()


def cottage(m, rng):
    n0 = len(m.pieces)
    hx, hz, eave, ridge = CHX, CHZ, 2.25, 3.95
    k = (ridge - eave) / hz
    mg = dict(trim="trim", glass="glass", deco="deco", door="trim")
    # body: a prism house (block cut by the two roof planes) + gable parapets proud of the roof
    body = Box((0, (ridge + 0.1) / 2, 0), (hx, (ridge + 0.7) / 2, hz), round=0.06)
    shell = Func(lambda P: np.maximum.reduce([body(P), (P[:, 1] + k * P[:, 2] - ridge + 0.06) / math.sqrt(1 + k * k),
                                               (P[:, 1] - k * P[:, 2] - ridge + 0.06) / math.sqrt(1 + k * k)]),
                 (-hx - 0.1, -0.9, -hz - 0.1), (hx + 0.1, ridge + 0.4, hz + 0.1))
    gables = []
    for sx in (-1, 1):
        gb = Box((sx * (hx - 0.2), (ridge + 0.3) / 2, 0), (0.24, (ridge + 0.9) / 2, hz + 0.04), round=0.05)
        gables.append(Func(lambda P, _g=gb: np.maximum.reduce([_g(P), (P[:, 1] + k * P[:, 2] - ridge - 0.2) / math.sqrt(1 + k * k),
                                                               (P[:, 1] - k * P[:, 2] - ridge - 0.2) / math.sqrt(1 + k * k)]),
                            (sx * (hx - 0.2) - 0.3, -0.9, -hz - 0.1), (sx * (hx - 0.2) + 0.3, ridge + 0.5, hz + 0.1)))
    w = m.piece(color=LIME, gloss=30, merge="cottage", res=0.035, lumps=0.006, lump_freq=3.5, dents=26, dent_size=0.09, dent_depth=0.008,
                mottle=0.07, detail=1.6, decimate=5200)
    groove = _mortar(hx, hz)
    w.add(Walls(shell, groove))
    for g in gables:
        w.add(Walls(g, groove), k=0.02)
    # openings: deep window reveals and the door
    wins = [("front", -1.75, 1.25, 0.62, 0.78), ("front", 1.55, 1.25, 0.62, 0.78), ("back", 0.6, 1.3, 0.55, 0.7),
            ("left", 0.4, 1.35, 0.5, 0.62), ("right", -0.5, 1.35, 0.5, 0.62)]
    door_x = -0.1
    w.sub(Box((door_x, 0.98, hz), (0.5, 1.02, 0.13), round=0.03), k=0.02, color=shade(LIME, 0.85))
    for side, s, y, ww, hh in wins:
        if side in ("front", "back"):
            zz = hz if side == "front" else -hz
            w.sub(Box((s, y, zz), (ww / 2 + 0.06, hh / 2 + 0.06, 0.28), round=0.04), k=0.02, color=shade(LIME, 0.82))
        else:
            xx = hx if side == "right" else -hx
            w.sub(Box((xx, y, s), (0.28, hh / 2 + 0.06, ww / 2 + 0.06), round=0.04), k=0.02, color=shade(LIME, 0.82))
    w.paint(patches(1.3, 0.33, 61), STONE_SHOW, feather=0.02)                                 # flaked wash
    w.paint(patches(2.8, 0.4, 62), mix(STONE_SHOW, LIME, 0.4), feather=0.015)
    w.paint(patches(0.9, 0.2, 63), LIME_DK, feather=0.04)
    w.paint(below(0.32, 0.03, 4, 64), "#3f3c39", feather=0.02)                                 # tarred skirting
    w.paint(below(0.75, 0.12, 2.5, 65), mix(LIME, "#7f8a5a", 0.35), feather=0.12)             # green damp above it
    for s in (-1.75, 1.55):                                                                   # drip streaks under the sills
        w.paint(Capsule((s, 0.82, hz + 0.02), (s + 0.05, 0.25, hz + 0.02), 0.07, 0.03), mix(LIME, "#8b8577", 0.45), feather=0.04)
    # windows set at the back of their reveals, door in its reveal
    wl = []
    for side, s, y, ww, hh in wins:
        if side == "front":
            c, out = np.array([s, y, hz - 0.2]), np.array([0, 0, 1.0])
        elif side == "back":
            c, out = np.array([s, y, -hz + 0.2]), np.array([0, 0, -1.0])
        elif side == "right":
            c, out = np.array([hx - 0.2, y, s]), np.array([1.0, 0, 0])
        else:
            c, out = np.array([-hx + 0.2, y, s]), np.array([-1.0, 0, 0])
        wl.append(window(m, mg, c, out, ww, hh, frame_color=TP["cream"], panes=(2, 2), sill=False, curtain=rng.choice(["#c9b48f", "#d8cdb0", "#b8796f"]),
                         t=0.04))
    dc = np.array([door_x, 0.0, hz - 0.08])
    door(m, mg, dc, (0, 0, 1), 0.86, 1.92, paint=RED_DOOR, peel=0.15, trim=TP["cream"])
    dsock = dc + np.array([0, 1.0, 0.18])
    # stone sills / threshold
    st = m.piece(color=TP["stone"], gloss=35, merge="cottage", res=0.025, lumps=0.003, detail=0.5)
    st.add(Box((door_x, 0.04, hz + 0.08), (0.62, 0.06, 0.24), round=0.03))
    for side, s, y, ww, hh in wins[:2]:
        st.add(Box((s, y - hh / 2 - 0.09, hz + 0.02), (ww / 2 + 0.14, 0.05, 0.12), round=0.02), k=0.0)
    # slate roof between the parapets, ridge tiles
    ov = 0.32
    for sz in (1, -1):
        e0 = np.array([-(hx - 0.42), eave - ov * k, sz * (hz + ov)])
        e1 = np.array([hx - 0.42, eave - ov * k, sz * (hz + ov)])
        r0 = np.array([-(hx - 0.42), ridge + 0.03, 0.0])
        r1 = np.array([hx - 0.42, ridge + 0.03, 0.0])
        if sz < 0:
            e0, e1 = e1, e0
            r0, r1 = r1, r0
        rp_ = shake_roof(m, "roof", e0, e1, r0, r1, colors=SLATE, moss=0.14, res=0.014, over=0.08, sag=0.03, detail=1.2)
        rp_.decimate = 3600
        board(m, "roof", e0 + np.array([0, -0.1, 0]) + np.array([0, 0, sz * 0.02]), e1 + np.array([0, -0.1, 0]) + np.array([0, 0, sz * 0.02]), 0.14,
              0.05, (0, 0, sz), TP["wood_dk"], paint="#3d4245", peel=0.2, nails=1, detail=0.5)
    rr = m.piece(color="#3e4346", gloss=40, merge="roof", res=0.02, lumps=0.003, detail=0.5)
    rr.add(Tube([(-hx + 0.3, ridge + 0.1, 0), (0, ridge + 0.07, 0), (hx - 0.3, ridge + 0.1, 0)], 0.09, samples=4))
    # chimneys on both gables
    smoke = stone_chimney(m, "cottage", (hx - 0.24, ridge - 0.25, 0.0), 1.0, w=0.6, lean=0.01, colors=[LIME, LIME_DK, "#e2dccb"])
    stone_chimney(m, "cottage", (-hx + 0.24, ridge - 0.25, 0.0), 0.8, w=0.55, lean=-0.01, colors=[LIME, LIME_DK, "#e2dccb"])
    # lantern by the door
    lt = KP.hanging_lantern(m, T((door_x + 0.75, 2.12, hz + 0.32)), merge="metal", glass="glass", drop=0.06)
    br = m.piece(color=TP["iron"], gloss=80, merge="metal", res=0.008, detail=0.3)
    br.add(Tube([(door_x + 0.75, 2.17, hz + 0.0), (door_x + 0.75, 2.2, hz + 0.2), (door_x + 0.75, 2.14, hz + 0.32)], 0.014, samples=4))
    # a foundation skirt so the cottage never floats
    fd = m.piece(color=TP["stone_dk"], gloss=40, merge="cottage", res=0.05, lumps=0.01, lump_freq=2, detail=0.4)
    fd.add(Box((0, -0.8, 0), (hx + 0.05, 0.85, hz + 0.05), round=0.08))
    cx, cz = COTTAGE
    move_since(m, n0, (cx, DECK, cz), 180.0)
    R = euler((0, 180, 0))
    tw = lambda v: R @ np.asarray(v, float) + np.array([cx, DECK, cz])
    return dict(door=tw(dsock), smoke=tw(smoke), light=tw(lt), wins=[tw(v) for v in wl])


# ----------------------------------------------------------------------------------------------------------------
# lighthouse (adapted from town_bldg.lighthouse: stubbier, whitewashed, red lantern room); base y = 0 at the plinth top


def lighthouse(m, rng):
    n0 = len(m.pieces)
    base_h = 0.25
    t0, t1 = base_h, 10.2
    r0, r1 = 2.35, 1.85
    lean = np.array([0.025, 0, -0.02])
    pl = m.piece(color=TP["stone"], merge="lh_stone", res=0.05, lumps=0.012, lump_freq=3, dents=12, dent_size=0.14, dent_depth=0.012, detail=1.0)
    pl.add(Cylinder((0, base_h / 2 - 1.4, 0), r0 + 0.6, base_h / 2 + 1.4, round=0.18), k=0.05)
    for i in range(18):
        a = 2 * np.pi * (i + rng.normal() * 0.15) / 18
        rr = r0 + 0.55 + rng.normal() * 0.06
        c = np.array([np.cos(a) * rr, rng.uniform(-0.2, 0.25), np.sin(a) * rr])
        pl.add(Box(c, (rng.uniform(0.38, 0.5), rng.uniform(0.35, 0.5), rng.uniform(0.3, 0.4)), euler((rng.normal() * 6, -np.degrees(a), rng.normal() * 6)),
                   round=0.13), k=0.05, color=rng.choice([TP["stone"], TP["stone_dk"], TP["stone_lt"]]))
    pl.paint(patches(1.5, 0.22, 3), "#c39046", feather=0.03)
    pl.paint(patches(2.5, 0.3, 4), TP["moss"], feather=0.02)
    # the tower: one whitewashed stone frustum, lumpy, a touch off plumb, faint coursing
    tw = m.piece(color=LIME, merge="lh_tower", res=0.04, lumps=0.016, lump_freq=1.6, dents=22, dent_size=0.22, dent_depth=0.014, detail=1.6)
    tw.add(Moved(frustum((0, 0, 0), r0, r1, t1 - t0 + 0.05), np.array([0, t0, 0]), euler((0.5, 0, -0.4))))

    def courses(P):
        y = P[:, 1] / 0.42
        e = np.abs(y - np.round(y)) * 0.42
        return 0.012 * np.exp(-(e / 0.03) ** 2)
    tw.ops[-1].prim = Walls(tw.ops[-1].prim, courses)
    tw.sub(Box((r0 - 0.05, base_h + 0.97, 0), (0.32, 1.0, 0.52), round=0.05), k=0.03, color=shade(LIME, 0.8))
    tw.decimate = 9000
    tw.paint(patches(1.0, 0.36, 71), STONE_SHOW, feather=0.02)
    tw.paint(patches(2.4, 0.42, 72), mix(STONE_SHOW, LIME, 0.45), feather=0.015)
    tw.paint(below(t0 + 0.9, 0.15, 2.0, 73), mix(LIME, "#7f8a5a", 0.4), feather=0.15)
    for i in range(7):                                   # rust weeping from the gallery iron
        a = rng.uniform(0, 2 * np.pi)
        top = np.array([math.cos(a) * (r1 + 0.02), t1 - 0.25, math.sin(a) * (r1 + 0.02)])
        ln = rng.uniform(1.0, 3.5)
        rad = r1 + (r0 - r1) * ln / (t1 - t0)
        tw.paint(Capsule(top, np.array([math.cos(a) * rad, t1 - ln, math.sin(a) * rad]), 0.06, 0.02), mix(TP["rust"], LIME, 0.55), feather=0.04)
    axis_top = lean * (t1 - t0) + np.array([0, t1, 0])
    # door at the base facing east (toward the terrace and the steps)
    mg = dict(trim="lh_trim", glass="glass", deco="lh_trim", door="lh_trim")
    dpos = np.array([r0 - 0.08, base_h, 0.0])
    door(m, mg, dpos, (1, 0, 0), 0.82, 1.85, paint=RED_DOOR, peel=0.2, trim=TP["stone_lt"])
    lh_door = dpos + np.array([0.18, 1.0, 0])
    sp = m.piece(color=TP["stone_lt"], merge="lh_stone", res=0.025, lumps=0.004, detail=0.6)
    sp.add(Box((r0 + 0.35, base_h - 0.13, 0), (0.42, 0.12, 0.62), round=0.04))
    wins = []
    for y, ang in ((3.4, 200), (5.9, 60), (8.1, 250)):
        a = math.radians(ang)
        r = r0 + (r1 - r0) * (y - t0) / (t1 - t0) + 0.02
        c = lean * (y - t0) + np.array([math.sin(a) * r, y, math.cos(a) * r])
        out = np.array([math.sin(a), 0, math.cos(a)])
        wins.append(window(m, mg, c, out, 0.4, 0.58, frame_color=TP["cream"], panes=(1, 2), sill=True))
    # gallery: corbelled stone ring + iron railing
    g = m.piece(color="#dcd5c4", merge="lh_tower", res=0.03, lumps=0.005, dents=6, detail=1.0)
    g.add(Cylinder(axis_top + np.array([0, 0.06, 0]), r1 + 0.75, 0.11, round=0.05))
    for i in range(16):
        a = 2 * np.pi * i / 16
        d = np.array([np.cos(a), 0, np.sin(a)])
        g.add(Box(axis_top + d * (r1 + 0.2) + np.array([0, -0.22, 0]), (0.22, 0.22, 0.11), euler((0, -np.degrees(a), 0)), round=0.06), k=0.03)
    g.paint(below(axis_top[1] - 0.15, 0.03, 4), mix(LIME, "#8b8577", 0.3), feather=0.05)
    ir = m.piece(color=TP["iron"], gloss=90, merge="lh_iron", res=0.014, lumps=0.002, detail=0.9)
    rg = r1 + 0.66
    for i in range(20):
        a = 2 * np.pi * i / 20
        d = np.array([np.cos(a), 0, np.sin(a)])
        ir.add(Capsule(axis_top + d * rg + np.array([0, 0.15, 0]), axis_top + d * rg + np.array([0, 1.02, 0]), 0.026))
    for y in (0.58, 1.02):
        ir.add(Torus(axis_top + np.array([0, y, 0]), rg, 0.03), k=0.01)
    ir.paint(patches(3, 0.2, 9), TP["rust"], feather=0.02)
    # lantern room: white parapet, red glazing frame, glass, red dome with vent ball and lightning rod
    lr = 1.28
    pp = m.piece(color=LIME, merge="lh_tower", res=0.03, lumps=0.004, detail=0.8)
    pp.add(Cylinder(axis_top + np.array([0, 0.47, 0]), lr + 0.08, 0.34, round=0.05))
    pp.paint(patches(1.5, 0.35, 74), STONE_SHOW, feather=0.02)
    gl = m.piece(color="#d8bd84", gloss=240, mat=1, merge="lamp_glass", res=0.025, lumps=0.001, mottle=0.03, ao=False, detail=0.6)
    gl.add(Cylinder(axis_top + np.array([0, 1.45, 0]), lr - 0.05, 0.66, round=0.02))
    lamp_c = axis_top + np.array([0, 1.45, 0])
    mu = m.piece(color=RED_LAMP, gloss=110, merge="lh_red", res=0.014, lumps=0.0015, detail=1.0)
    for i in range(10):
        a = 2 * np.pi * (i + 0.5) / 10
        d = np.array([np.cos(a), 0, np.sin(a)])
        mu.add(Box(axis_top + d * lr + np.array([0, 1.45, 0]), (0.05, 0.7, 0.05), euler((0, -np.degrees(a), 0)), round=0.018))
    mu.add(Torus(axis_top + np.array([0, 0.8, 0]), lr, 0.05), k=0.01)
    mu.add(Torus(axis_top + np.array([0, 2.12, 0]), lr, 0.055), k=0.01)
    mu.add(Torus(axis_top + np.array([0, 1.45, 0]), lr - 0.01, 0.025), k=0.005)
    for i in range(10):
        a0 = 2 * np.pi * (i + 0.5) / 10
        pts = [axis_top + np.array([np.cos(a0 + f * 0.63) * (lr - 0.01), 0.82 + f * 1.28, np.sin(a0 + f * 0.63) * (lr - 0.01)]) for f in (0, 0.33, 0.66, 1.0)]
        mu.add(Tube(pts, 0.018, samples=3), k=0.004)
    mu.paint(patches(4, 0.3, 75), shade(RED_LAMP, 0.75), feather=0.01)
    cap = m.piece(color=RED_LAMP, gloss=90, merge="lh_red", res=0.025, lumps=0.005, dents=6, detail=1.2)
    cap.add(Cylinder(axis_top + np.array([0, 2.2, 0]), lr + 0.26, 0.06, round=0.03))
    cap.add(Ellipsoid(axis_top + np.array([0, 2.22, 0]), (lr + 0.12, 0.95, lr + 0.12)), k=0.05)
    cap.inter(HalfSpace(axis_top + np.array([0, 2.14, 0]), (0, -1, 0)), k=0.0)
    cap.add(Cylinder(axis_top + np.array([0, 3.25, 0]), 0.12, 0.14, round=0.04), k=0.05, color=TP["iron"])
    cap.add(Sphere(axis_top + np.array([0, 3.52, 0]), 0.24), k=0.03, color=RED_LAMP)
    cap.add(Capsule(axis_top + np.array([0, 3.65, 0]), axis_top + np.array([0, 4.3, 0]), 0.02), k=0.01, color=TP["iron"])
    cap.paint(patches(2, 0.22, 21), shade(RED_LAMP, 0.72), feather=0.02)
    cap.paint(patches(3.5, 0.35, 22), TP["rust"], feather=0.015)
    cap.paint(band(axis_top[1] + 2.14, axis_top[1] + 2.3, 0.01, 4), mix(RED_LAMP, "#3b3532", 0.4), feather=0.02)
    # a brass fog horn on the gallery (Gus's), gulls on the rail
    fh = m.piece(color=TP["brass"], gloss=170, merge="lh_iron", res=0.012, lumps=0.002, detail=0.5)
    hb = axis_top + np.array([0.0, 0.25, -(r1 + 0.35)])
    fh.add(Cylinder(hb + np.array([0, 0.25, 0]), 0.05, 0.25), k=0.0, color=TP["iron"])
    fh.add(Capsule(hb + np.array([0, 0.55, 0.05]), hb + np.array([0, 0.62, -0.75]), 0.07, 0.28), k=0.03)
    fh.sub(Capsule(hb + np.array([0, 0.55, 0.0]), hb + np.array([0, 0.62, -0.8]), 0.04, 0.24), k=0.02, color="#5a4626")
    fh.paint(patches(4, 0.2, 23), "#6f9a86", feather=0.01)
    from town_sea import gull
    for a, yaw in ((0.9, 140), (3.6, 300)):
        d = np.array([math.cos(a), 0, math.sin(a)])
        gull(m, "lh_iron", axis_top + d * (r1 + 0.42) + np.array([0, 0.17, 0]), yaw, s=1.4)
    lt = KP.hanging_lantern(m, T(dpos + np.array([0.3, 2.1, 0.62])), merge="lh_iron", glass="glass", drop=0.06)
    br = m.piece(color=TP["iron"], gloss=80, merge="lh_iron", res=0.008, detail=0.3)
    br.add(Tube([dpos + np.array([0.02, 2.15, 0.62]), dpos + np.array([0.2, 2.18, 0.62]), dpos + np.array([0.3, 2.12, 0.62])], 0.014, samples=4))
    off = np.array([LH[0], TOP_Y - 0.02, LH[1]])
    move_since(m, n0, off, 0.0)
    return dict(lamp=lamp_c + off, door=lh_door + off, light=np.asarray(lt) + off, wins=[np.asarray(w) + off for w in wins])


# ----------------------------------------------------------------------------------------------------------------
# dressing


def quay_wall(m, rng):
    """A dressed-stone retaining wall along the back of the quay between the cottage and the steps and beyond."""
    cols = [TP["stone"], TP["stone_dk"], TP["stone_lt"], "#857e72", "#9a9384", "#7f7b72"]
    z = QUAY[3] + 0.6
    bl = []
    for xa, xb in ((COTTAGE[0] + CHX + 0.05, STAIR_X - STAIR_W / 2 - 0.12), (STAIR_X + STAIR_W / 2 + 0.3, QUAY[1] - 0.05)):
        y = DECK - 0.3
        row = 0
        while y < DECK + 1.25:
            h = rng.uniform(0.32, 0.45)
            x = xa - (rng.uniform(0, 0.5) if row % 2 else 0.0)
            while x < xb - 0.1:
                w = min(rng.uniform(0.55, 0.95), xb - x)
                if w > 0.2:
                    bl.append(Box((x + w / 2, y + h / 2, z + rng.uniform(-0.03, 0.03)), (w / 2 - 0.02, h / 2 - 0.02, 0.3),
                                  euler((rng.normal() * 2, rng.normal() * 3, rng.normal() * 2)), round=0.06))
                x += w
            y += h
            row += 1
        x = xa
        while x < xb - 0.1:                                     # coping
            w = min(rng.uniform(0.7, 1.1), xb - x)
            bl.append(Box((x + w / 2, y + 0.08, z - 0.02), (w / 2 - 0.02, 0.1, 0.36), euler((rng.normal() * 1.5, rng.normal() * 2, rng.normal() * 1.5)), round=0.05))
            x += w
    p = m.piece(color=TP["stone"], gloss=40, merge="quay_wall", res=0.035, lumps=0.006, lump_freq=3, dents=14, dent_size=0.08, mottle=0.12,
                detail=1.0, decimate=2400)
    p.add(PK.LocalUnion(bl, k=0.015, pad=0.25))
    for q in bl:
        p.paint(Box(q.c, q.h + 0.03, q.R), cols[int(rng.integers(len(cols)))], feather=0.02)
    p.paint(patches(1.6, 0.28, 81), mix(NP["lichen_grey"], TP["stone"], 0.35), feather=0.02)
    p.paint(patches(2.4, 0.34, 82), TP["moss"], feather=0.015)
    p.paint(below(DECK + 0.3, 0.05, 3), mix(TP["stone_dk"], "#6f7a55", 0.4), feather=0.06)


def dressing(m, rng, J):
    x0, x1, z0, z1 = QUAY
    lights = []
    # lantern post at the jetty root, a bench by the cottage, pots, a water butt, crates, rope
    lights.append(KP.lantern_post(m, T((2.9, DECK, -19.7), 90), merge="props", metal="metal", glass="glass"))
    KP.bench(m, T((COTTAGE[0] - 2.4, DECK, COTTAGE[1] - CHZ - 0.55), 180), merge="props", L=1.3)
    KP.crab_pot_stack(m, T((x0 + 1.0, DECK, -15.6), 85), merge="props", net="net", n=2)
    KP.barrel(m, T((COTTAGE[0] + CHX + 0.5, DECK, COTTAGE[1] - CHZ - 0.45), 0), merge="props", h=0.9, r=0.33)
    KP.rope_coil(m, T((JETTY_X - 0.9, DECK, JETTY_Z1 + 3.2), 40), merge="props")
    KP.fish_crate(m, T((x1 - 1.4, DECK, z0 + 1.6), 75), merge="props")
    KP.crate(m, T((x1 - 1.3, DECK, z0 + 2.5), -10), merge="props")
    # a fog bell on a little timber gallows at the quay's seaward corner
    bc = np.array([x0 + 0.9, DECK, z0 + 0.9])
    for sx in (-1, 1):
        post(m, "props", bc + np.array([sx * 0.45, 0, 0]), bc + np.array([sx * 0.45, 1.9, 0]), 0.06, TP["wood_dk"], detail=0.5)
    post(m, "props", bc + np.array([-0.6, 1.95, 0]), bc + np.array([0.6, 1.95, 0]), 0.06, TP["wood_dk"], detail=0.5)
    bl = m.piece(color=TP["brass"], gloss=150, merge="props", res=0.01, lumps=0.002, dents=4, dent_size=0.03, detail=0.8)
    bcc = bc + np.array([0, 1.55, 0])
    bl.add(Ellipsoid(bcc + np.array([0, 0.1, 0]), (0.16, 0.17, 0.16)))
    bl.add(Cylinder(bcc - np.array([0, 0.07, 0]), 0.2, 0.09, round=0.04), k=0.1)
    bl.add(Torus(bcc - np.array([0, 0.16, 0]), 0.2, 0.03), k=0.02)
    bl.sub(Ellipsoid(bcc - np.array([0, 0.19, 0]), (0.16, 0.19, 0.16)), k=0.02, color="#5a4626")
    bl.add(Capsule(bcc + np.array([0, 0.25, 0]), bcc + np.array([0, 0.37, 0]), 0.03), k=0.01, color=TP["iron"])
    bl.paint(patches(4, 0.1, 5), "#6f9a86", feather=0.02)
    rope(m, "props", [bcc - np.array([0, 0.2, 0]), bcc - np.array([-0.05, 0.6, 0.02]), bcc - np.array([0.02, 1.0, 0.0])], 0.012, detail=0.3)
    return lights


def nests(m, f, rng):
    P, N = surface_points(f, (-37, 2.8, -6), (36, 9.5, 27), 60, rng, cond=lambda P, N: (N[:, 1] > 0.8), iters=10, tol=0.06)
    keep = []
    for q in P:
        if (q[2] > 8 or q[0] < -18 or q[0] > 16) and all(np.linalg.norm(q - k) > 4.0 for k in keep):
            keep.append(q)
        if len(keep) >= 12:
            break
    for i, q in enumerate(keep):
        gull_nest(m, "nests", q - np.array([0, 0.05, 0]), rng, eggs=int(rng.integers(1, 4)), gull_yaw=(rng.uniform(0, 360) if i % 2 == 0 else None), s=1.2)


# ----------------------------------------------------------------------------------------------------------------


def build():
    m = PlaceModel("skerry", budget=150000)
    rock, carved, rng = islet(m)
    tf = turf(m, carved, rng)
    grass(m, tf, rng)
    nests(m, lambda P: np.minimum(rock.sdf(P), tf.sdf(P)), rng)
    J = quay_and_jetty(m)
    steps_and_terrace(m, rng)
    quay_wall(m, rng)
    ck = cottage(m, rng)
    lh = lighthouse(m, rng)
    lights = dressing(m, rng, J)
    # sockets ---------------------------------------------------------------------------------------------------
    d, side = J["dir"], J["side"]                     # d: seaward along the jetty (-z); side: toward the berth (+x)
    m.socket("berth", None, (BOAT_X, 0.0, BOAT_Z), (0, yaw_of(-d), 0))
    m.socket("board_point", None, (JETTY_X + JETTY_W / 2 - 0.55, DECK, BOAT_Z), (0, yaw_of(side), 0))
    m.socket("land", None, (JETTY_X + 0.2, DECK, BOAT_Z + 3.4), (0, yaw_of(-d), 0))
    post_p = np.array([2.4, DECK, -14.6])
    m.socket("post", None, post_p, (0, yaw_of(np.array([JETTY_X, 0, JETTY_Z0]) - post_p), 0))
    m.socket("door", None, ck["door"], (0, 180, 0))
    m.socket("lamp", None, lh["lamp"])
    m.socket("lh_door", None, lh["door"], (0, 90, 0))
    m.socket("smoke", None, ck["smoke"])
    for i, l in enumerate(lights + [ck["light"], lh["light"]]):
        m.socket(f"light_{i}", None, l)
    for i, w in enumerate(ck["wins"] + lh["wins"]):
        m.socket(f"win_{i}", None, w)
    return m


MODELS["places/skerry"] = build
