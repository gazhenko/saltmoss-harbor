"""
Beyond the Fog, chapter 3: the Ice Shelf (places/ice, Docs/EXPANSION.md §6).

A 120 m wall of blue-white shelf ice ~15 m high facing the arriving boat (south, -z): strata of white, pale blue,
deep blue and a few grey ash layers stepping in and out with knife-scored grooves, a cornice of snow rolling over the
lip with icicles under it, frozen drip curtains and meltwater streaks down the face, vertical crevasses, two sea caves
and a blue wave-cut notch at the waterline; calved bergy bits at the foot to the east. In the bay at its west end a
snowy floe sits at sea level (top ~1.72 m) with Gran's old hut on it (silvered boards, faded red paint, a thick
lipped snow cap, icicles, a rusty stovepipe) and her things half frozen in; an ice jetty of packed blocks with a plank
walkway (deck 1.8 m) runs south from the floe to deep water, the Sally Mae's berth on its east side.

Local frame: origin = place centre at sea level, +z = north (the shelf runs back to z ~ 48), the face at z ~ 9..16.
Walkable: the jetty deck x -19.05..-15.95, z -24.2..-6.5 at y 1.8; the floe x ~-47..-7, z ~-9.5..15 at y ~1.64..1.8.
Sockets: berth, board_point, land, hut (door), queen (sea surface 40 m in front of the face, clear water all round),
light_0 (hut lantern), light_1 (jetty lantern), win_0/win_1 (hut windows), smoke (stovepipe).
"""
import math

import numpy as np
from clay import Func, Box, Sphere, Ellipsoid, Capsule, Cylinder, Torus, Tube, HalfSpace, euler, shade, mix, fbm, vnoise, smax
import kit_town as KT
from kit_town import TP, T, Shack, Corrugated, board, post, piling, door, window, stovepipe, patches, band, below, frame
import kit_props as KP
from town_nature import NP, Chunk, surface_points, ribbon
from kit_town import Plank
from town_sea import SP
from town_bldg import calm, move_since, MG
from town_pier import _deck_cross
from places_kit import PlaceModel, LocalUnion, mass, yaw_of, fwd, DECK

MODELS = {}

ICE, ICE_LT, ICE_BLUE, ICE_DEEP = SP["ice"], SP["ice_lt"], SP["ice_blue"], SP["ice_deep"]
SNOW = SP["snow"]
ASH = "#9a9d98"
DRIP = "#e4f0f4"
HUT_RED = "#8b5143"

JX, JHW, JZ0, JZ1 = -17.5, 1.55, -24.2, -6.5        # jetty centre x, half width, z range (sea end .. floe end)
BERTH = np.array([-13.7, 0.0, -17.5])
HUT_C, HUT_YAW, HUT_FLOOR = np.array([-30.0, 0.0, 3.2]), 180.0, 1.84
FLOE = [(-47.5, 15.5), (-48.5, 7.0), (-46.0, -1.5), (-39.0, -7.0), (-28.0, -9.8), (-20.0, -9.6), (-14.0, -8.6), (-9.5, -5.5),
        (-7.0, 1.5), (-7.5, 9.0), (-9.5, 15.5)]
FLOE_TOP = 1.72


# ----------------------------------------------------------------------------------------------------------------
# noise & shapes


def n1(x, scale, seed, octaves=2):
    x = np.asarray(x, float)
    P = np.stack([x / scale, np.full(x.shape, 0.37 * seed), np.full(x.shape, -0.71 * seed)], -1).reshape(-1, 3)
    return fbm(P, octaves, seed).reshape(x.shape)


def n2(x, z, scale, seed, octaves=2):
    x, z = np.asarray(x, float), np.asarray(z, float)
    P = np.stack([x / scale, np.full(x.shape, 0.37 * seed), z / scale], -1).reshape(-1, 3)
    return fbm(P, octaves, seed).reshape(x.shape)


def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def poly_sdf(x, z, pts):
    """Signed distance to a closed polygon in the xz plane (negative inside)."""
    pts = np.asarray(pts, float)
    d = np.full(x.shape, 1e18)
    inside = np.zeros(x.shape, bool)
    for i in range(len(pts)):
        ax, az = pts[i]
        bx, bz = pts[(i + 1) % len(pts)]
        ex, ez = bx - ax, bz - az
        wx, wz = x - ax, z - az
        t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0, 1)
        dx, dz = wx - ex * t, wz - ez * t
        d = np.minimum(d, dx * dx + dz * dz)
        cond = (az > z) != (bz > z)
        xint = ax + (z - az) * ex / (ez if abs(ez) > 1e-12 else 1e-12)
        inside ^= cond & (x < xint)
    return np.where(inside, -1.0, 1.0) * np.sqrt(d)


# strata: layers from the seabed up, each stepping in or out a little; a few thin grey ash bands
_rs = np.random.default_rng(907)
B, OFF, CLS = [], [], []
_y = -4.5
while _y < 20.0:
    c = int(_rs.choice(5, p=[0.28, 0.3, 0.24, 0.1, 0.08]))     # 0 ice_lt, 1 ice, 2 ice_blue, 3 ice_deep, 4 ash
    t = _rs.uniform(0.3, 0.55) if c == 4 else _rs.uniform(0.9, 2.5)
    B.append(_y)
    OFF.append(_rs.uniform(-0.45, 0.45) if c != 4 else _rs.uniform(-0.4, -0.15))
    CLS.append(c)
    _y += t
B.append(_y)
B, OFF, CLS = np.array(B), np.array(OFF), np.array(CLS)
_kx, _kv = [B[0] - 1.0], [OFF[0]]
for j in range(1, len(B) - 1):
    r = min(0.24, 0.4 * min(B[j] - B[j - 1], B[j + 1] - B[j]))
    _kx += [B[j] - r, B[j], B[j] + r]
    _kv += [OFF[j - 1], min(OFF[j - 1], OFF[j]) - 0.22, OFF[j]]
_kx.append(B[-1] + 1.0)
_kv.append(OFF[-1])
KX, KV = np.array(_kx), np.array(_kv)

# crevasses (x, half width at the top, depth into the face, bottom y) and sea caves (x, y, radii, depth)
CREV = [(-50.0, 2.4, 6.5, 2.5), (-4.0, 2.0, 6.0, 5.0), (19.0, 2.8, 8.0, 0.5), (44.0, 2.2, 6.0, 3.5)]
CAVES = [(28.0, 0.8, (3.4, 4.4, 7.0)), (-55.0, 0.5, (2.2, 2.8, 5.0))]


def yb_of(x, y, z):
    return y + 0.45 * n2(x, z, 18, 11) + 0.15 * n2(x, z, 5, 12) + 0.012 * x


def _front_base(x):
    x = np.asarray(x, float)
    zf = 12.0 + 3.0 * n1(x, 38, 1) + 1.2 * n1(x, 12, 2)
    zf = zf + 3.2 * np.exp(-((x + 27) / 11) ** 2)       # the bay behind the floe
    zf = zf - 2.2 * np.exp(-((x - 6) / 8) ** 2)         # a buttress
    return zf


# 1D noises tabulated once (the cliff SDF runs over millions of grid points)
_XT = np.arange(-90.0, 90.01, 0.1)
_ZT = np.arange(-30.0, 80.01, 0.1)
_FB = _front_base(_XT)
_NOTCH = 1 + 0.4 * n1(_XT, 7, 9)
_SIDE = 59.0 + 2.5 * n1(_ZT, 14, 41)
_BACK = 47.0 + 2.0 * n1(_XT, 22, 43)
CLIFF_FLOOR = -2.6


def front_base(x):
    return np.interp(x, _XT, _FB)


def top_broad(x):
    """The skyline: a higher shoulder east of centre, a saddle west of it, lower ends."""
    return 15.0 + 2.4 * np.exp(-((x - 31) / 11) ** 2) - 1.8 * np.exp(-((x + 8) / 9) ** 2) - 2.0 * sstep(50, 62, np.abs(x))


def soft_steps(v, n=4, w=0.35):
    """Staircase with soft risers (calving facets without marching-cube jaggies)."""
    v = v * n
    f = np.floor(v)
    return (f + sstep(0.5 - w / 2, 0.5 + w / 2, v - f)) / n


def ytop(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    h = top_broad(x) + 1.1 * n2(x, z, 32, 31) + 0.5 * n2(x, z, 11, 32) + 0.04 * (z - 12)
    h = h + 0.16 * np.sin((0.3 * x + 0.95 * z) / 1.1 + 3 * n2(x, z, 9, 33))      # wind-scalloped sastrugi
    h = h + 0.35 * np.maximum(n2(x, z, 6, 34), 0)                                # drift dunes
    return h


def crevasse(x, y):
    out = np.zeros(np.shape(x))
    for xc, w, dpt, yb in CREV:
        wid = w * (0.25 + 0.75 * sstep(yb, 16.5, y))
        o = np.clip(1 - np.abs(x - xc - 0.6 * np.sin(y * 0.5 + xc)) / wid, 0, 1)
        out = np.maximum(out, dpt * o ** 1.3 * sstep(yb - 1.0, yb + 1.5, y))
    return out


def _coarse_d(x, y, z, fb):
    zc = fb + 0.05 * y + 1.5 * np.exp(-((y - 0.25) / 0.65) ** 2) * np.interp(x, _XT, _NOTCH) + crevasse(x, y)
    top = top_broad(x) + 0.04 * (z - 12)
    d = smax(smax(zc - z, np.abs(x) - np.interp(z, _ZT, _SIDE), 4.0), z - np.interp(x, _XT, _BACK), 4.0) * 0.8
    d = smax(d, y - top, 1.2)
    return np.maximum(d, CLIFF_FLOOR - y)


def cliff_d(P):
    """The shelf: a cheap pass everywhere, the full strata / flutes / facets / scallops only within 4 m of it."""
    fb = front_base(P[:, 0])
    d = _coarse_d(P[:, 0], P[:, 1], P[:, 2], fb)
    near = np.abs(d) < 4.0
    if near.any():
        d[near] = _cliff_full(P[near], fb[near])
    return d


def _cliff_full(P, fb):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    yb = yb_of(x, y, z)
    relief = np.interp(yb, KX, KV)
    top = ytop(x, z)
    zf = fb + 0.05 * y - relief
    zf = zf + 0.55 * fbm(P * np.array([1 / 2.2, 1 / 10, 1 / 2.2]), 2, 21)                  # meltwater flutes
    zf = zf + soft_steps(fbm(P * np.array([1 / 14, 1 / 9, 1 / 14]), 2, 22)) * 1.6           # calving facets
    zf = zf + 1.4 * fbm(P / 16, 2, 23)
    zf = zf + 1.5 * np.exp(-((y - 0.25) / 0.65) ** 2) * np.interp(x, _XT, _NOTCH)            # wave-cut notch
    zf = zf + crevasse(x, y)
    zf = zf - 0.9 * sstep(top - 2.2, top - 0.3, y)                                        # the lip leans out
    d_face = zf - z
    d_side = np.abs(x) - (np.interp(z, _ZT, _SIDE) + 0.8 * relief)
    d_back = z - np.interp(x, _XT, _BACK)
    d = smax(smax(d_face, d_side, 4.0), d_back, 4.0) * 0.8
    d = smax(d, y - top, 1.2)
    return np.maximum(d, CLIFF_FLOOR - y)


def face_z(x, y, z0=0.0, z1=30.0, step=0.2):
    """z where the cliff surface is first met going north from z0 at (x, y) (arrays)."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))
    zs = np.arange(z0, z1, step)
    P = np.stack([np.repeat(x, len(zs)), np.repeat(y, len(zs)), np.tile(zs, len(x))], 1)
    d = cliff_d(P).reshape(len(x), len(zs))
    k = np.argmax(d < 0, axis=1)
    k = np.maximum(k, 1)
    da, db = d[np.arange(len(x)), k - 1], d[np.arange(len(x)), k]
    return zs[k - 1] + step * da / np.maximum(da - db, 1e-6)


def floe_top(x, z):
    h = FLOE_TOP + 0.05 * n2(x, z, 4.5, 51) + 0.03 * n2(x, z, 1.6, 52)
    under = sstep(-1.7, -1.2, -np.abs(x - JX)) * sstep(-4.5, -5.5, z)       # flat under the walkway planks
    return h - 0.1 * under


def floe_d(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]
    d2 = poly_sdf(x, z, FLOE) + 0.5 * n2(x, z, 6, 53) + 0.2 * n2(x, z, 2.0, 54)
    d2 = d2 + 0.75 * np.exp(-((y - 0.25) / 0.38) ** 2) + 0.25 * np.exp(-((y - 1.05) / 0.25) ** 2)   # wave notch + a ledge
    d = smax(d2, y - floe_top(x, z), 0.35)
    return np.maximum(d, -3.0 - y)


# ----------------------------------------------------------------------------------------------------------------
# the wall


def layer_mask(cls):
    def f(P):
        idx = np.clip(np.searchsorted(B, yb_of(P[:, 0], P[:, 1], P[:, 2])) - 1, 0, len(CLS) - 1)
        return np.where(CLS[idx] == cls, -0.05, 0.05)
    return Func(f, (-1e4,) * 3, (1e4,) * 3)


def groove_mask():
    def f(P):
        yb = yb_of(P[:, 0], P[:, 1], P[:, 2])
        k = np.clip(np.searchsorted(B, yb), 1, len(B) - 1)
        dist = np.minimum(np.abs(yb - B[k - 1]), np.abs(yb - B[k]))
        return dist - 0.13
    return Func(f, (-1e4,) * 3, (1e4,) * 3)


def cliff(m, rng):
    p = mass(m, "shelf", ICE, res=0.28, decimate=64000, drop_below=-1.4, gloss=200, lumps=0.12, lump_freq=0.35, mottle=0.05)
    p.add(Func(cliff_d, (-63.5, CLIFF_FLOOR - 0.2, 2.5), (63.5, 19.2, 50.5)))
    for x, y, r in CAVES:
        zc = float(face_z(np.array([x]), np.array([y + 1.5]))[0])
        p.sub(Ellipsoid((x, y, zc + r[2] * 0.45), r, euler((0, rng.normal() * 8, 0))), k=0.8, color=ICE_DEEP, gloss=230)
    # older ice bluer toward the sea, then strata colours, scored grooves, crevasse throats
    p.paint(Func(lambda P: P[:, 1] - 5.0 - 1.5 * fbm(P * 0.12, 2, 65), (-1e4,) * 3, (1e4,) * 3), mix(ICE, ICE_BLUE, 0.55), feather=2.5)
    p.paint(layer_mask(0), ICE_LT, feather=0.02)
    p.paint(layer_mask(2), ICE_BLUE, feather=0.02)
    p.paint(layer_mask(3), mix(ICE_DEEP, ICE_BLUE, 0.3), feather=0.02)
    p.paint(layer_mask(4), ASH, gloss=90, feather=0.02)
    p.paint(groove_mask(), shade(ICE_DEEP, 0.92), feather=0.06)
    p.paint(Func(lambda P: 1.2 - crevasse(P[:, 0], P[:, 1]), (-1e4,) * 3, (1e4,) * 3), shade(ICE_DEEP, 0.85), gloss=230, feather=0.6)
    # meltwater streaks from the lip
    for i in range(14):
        xs = rng.uniform(-57, 57)
        ln = rng.uniform(4, 11)
        w = rng.uniform(0.3, 0.8)

        def streak(P, _x=xs, _l=ln, _w=w):
            tp = ytop(P[:, 0], P[:, 2])
            wid = _w * (0.4 + 0.6 * np.clip((P[:, 1] - (tp - _l)) / _l, 0, 1))
            return np.maximum.reduce([np.abs(P[:, 0] - _x - 0.3 * np.sin(P[:, 1] * 0.7)) - wid, tp - _l - P[:, 1], P[:, 2] - front_base(P[:, 0]) - 4.5])
        p.paint(Func(streak, (-1e4,) * 3, (1e4,) * 3), mix(ICE_BLUE, ICE_DEEP, 0.4), gloss=240, feather=0.25)
    # waterline: wet deep blue, the notch glassy
    p.paint(below(1.4, 0.3, 0.3, 61), mix(ICE_BLUE, ICE_DEEP, 0.5), gloss=235, feather=0.3)
    p.paint(below(0.15, 0.15, 0.4, 62), ICE_DEEP, gloss=240, feather=0.2)
    # snow lying on top, a smear of it on the upper ledges
    p.paint(Func(lambda P: (ytop(P[:, 0], P[:, 2]) - 0.9 + 0.35 * fbm(P * 0.5, 2, 63)) - P[:, 1], (-1e4,) * 3, (1e4,) * 3), SNOW, gloss=70, feather=0.15)
    p.paint(patches(0.12, 0.3, 64), mix(SNOW, ICE_LT, 0.5), feather=0.03)
    return p


def cornice(m, rng):
    """A roll of snow along the lip, overhanging the face, with a fringe of icicles under it."""
    xs = np.arange(-57.0, 57.5, 1.5)
    yy = ytop(xs, front_base(xs) + 1.0) - 0.25
    zz = face_z(xs, yy - 0.9) - 0.2
    yy = ytop(xs, zz + 1.2) - 0.2
    rad = 0.75 + 0.25 * n1(xs, 6, 71)
    seg = 10
    for s0 in range(0, len(xs) - 1, seg):
        idx = slice(s0, min(len(xs), s0 + seg + 1))
        pts = np.stack([xs[idx], yy[idx], zz[idx]], 1)
        if len(pts) < 2:
            continue
        p = m.piece(color=SNOW, gloss=70, merge="snow_lip", res=0.13, lumps=0.07, lump_freq=1.4, mottle=0.06, ao=False, decimate=760)
        p.add(Tube(pts, rad[idx], samples=3 if len(pts) >= 3 else None))
        p.paint(HalfSpace(np.array([0, 0, 0]) + 0, (0, 1, 0)), SNOW)
        p.paint(Func(lambda P, _p=pts: P[:, 1] - (np.interp(P[:, 0], _p[:, 0], _p[:, 1]) - 0.35), (-1e4,) * 3, (1e4,) * 3), mix(SNOW, ICE_BLUE, 0.35),
                feather=0.2)
        # icicle fringe under this stretch, one small piece per 3 m (tight grids)
        for k in range(len(pts) - 1):
            if k % 2 == 0:
                ic = m.piece(color=DRIP, gloss=235, merge="icicles", res=0.06, lumps=0.006, lump_freq=5, mottle=0.03, ao=False, decimate=110)
                n_ic = 0
            for j in range(3):
                if rng.random() < 0.35:
                    continue
                f = rng.uniform(0, 1)
                c = pts[k] * (1 - f) + pts[k + 1] * f
                r0 = float(np.interp(c[0], xs, rad))
                top = c + np.array([0, -r0 * 0.75, r0 * 0.25])
                L = rng.uniform(0.5, 1.8) * (2.2 if rng.random() < 0.15 else 1.0)
                ic.add(Capsule(top, top + np.array([rng.normal() * 0.05, -L, 0.04]), rng.uniform(0.11, 0.2), 0.02), k=0.08)
                n_ic += 1
            if (k % 2 == 1 or k == len(pts) - 2) and n_ic == 0:
                m.pieces.remove(ic)


def drip_curtains(m, rng):
    """Frozen waterfalls hugging the face down from the lip."""
    for x in (-41.0, -16.0, 3.0, 11.0, 33.0, 52.0):
        x = x + rng.normal() * 1.5
        top = float(ytop(np.array([x]), front_base(np.array([x])) + 1.0)[0]) - 0.6
        L = rng.uniform(5.0, 11.0)
        ys = np.linspace(top, top - L, 9)
        p = m.piece(color=DRIP, gloss=235, merge="drips", res=0.08, lumps=0.03, lump_freq=2.2, mottle=0.04, ao=False, decimate=520)
        wide = rng.uniform(1.6, 2.6)
        for k in range(4):   # strands of a frozen cascade, flat against the face, merging at the top
            o = (k - 1.5) / 1.5 * wide * 0.4 + rng.normal() * 0.1
            Lk = L * rng.uniform(0.45, 1.0)
            ys = np.linspace(top, top - Lk, 8)
            xs = x + o + 0.12 * np.sin(ys * 0.8 + k)
            zs = face_z(xs, ys) - 0.08
            pts = np.stack([xs, ys, zs], 1)
            ribbon(p, pts, np.tile([0, 0.2, -1.0], (len(pts), 1)), np.linspace(wide * 0.32, 0.12, len(pts)), 0.16 + 0.04 * (k % 2), k=0.12)
            p.add(Capsule(pts[-1], pts[-1] + np.array([0, -rng.uniform(0.3, 0.8), -0.03]), 0.1, 0.02), k=0.08)
        p.paint(below(top - L * 0.55, 0.2, 1.0, 72), mix(DRIP, ICE_BLUE, 0.4), feather=0.4)


def ledge_icicles(m, rng):
    """Clusters of icicles under the overhanging strata."""
    lo, hi = np.array([-58, 2.0, 3.0]), np.array([58, 13.5, 20.0])
    P, N = surface_points(cliff_d, lo, hi, 22, rng, cond=lambda P, N: (N[:, 1] < -0.35) & (N[:, 2] < 0.2), iters=12, tol=0.05)
    for c, nn in zip(P, N):
        p = m.piece(color=DRIP, gloss=235, merge="icicles", res=0.05, lumps=0.005, lump_freq=5, mottle=0.03, ao=False, decimate=300)
        for j in range(int(rng.integers(3, 7))):
            q = c + np.array([rng.uniform(-0.9, 0.9), 0.05, rng.uniform(-0.2, 0.15)])
            L = rng.uniform(0.35, 1.5)
            p.add(Capsule(q, q + np.array([0, -L, 0]), rng.uniform(0.07, 0.15), 0.015), k=0.06)


def berg(m, c, r, rng, decimate=1200):
    c = np.asarray(c, float)
    p = mass(m, "bergs", ICE, res=0.09, decimate=decimate, drop_below=-0.9, gloss=205, lumps=0.03, lump_freq=1.0, mottle=0.05)
    p.add(Chunk(c, r, n=10, k=0.12, rot=(rng.normal() * 6, rng.uniform(0, 360), rng.normal() * 6), seed=int(rng.integers(1e6)), cut=(0.55, 0.85),
                box=True, boxd=(0.9, 1.0)))
    p.add(Chunk(c + np.array([r[0] * 0.4, r[1] * 0.35, r[2] * 0.1]), np.asarray(r) * 0.55, n=9, k=0.1, rot=(rng.normal() * 8, rng.uniform(0, 360), 0),
                seed=int(rng.integers(1e6)), cut=(0.55, 0.85), box=True), k=0.15, color=ICE_LT)
    p.inter(HalfSpace((0, -2.5, 0), (0, -1, 0)), k=0.05)
    p.sub(Func(lambda P: np.abs(P[:, 1] - 0.15) - 0.16 + 0.0 * P[:, 0], (-1e4,) * 3, (1e4,) * 3), k=0.08, color=ICE_BLUE)
    p.paint(below(0.35, 0.12, 0.8, 4), ICE_BLUE, gloss=230, feather=0.15)
    p.paint(Func(lambda P: (c[1] + r[1] * 0.55) - P[:, 1], (-1e4,) * 3, (1e4,) * 3), SNOW, gloss=70, feather=0.1)
    return p


# ----------------------------------------------------------------------------------------------------------------
# the floe, the jetty


def floe(m, rng, path_pts):
    p = mass(m, "floe", SNOW, res=0.14, decimate=12000, drop_below=-1.0, gloss=70, lumps=0.02, lump_freq=1.2, mottle=0.05)
    p.add(Func(floe_d, (-50.5, -3.1, -12.0), (-4.5, 2.1, 17.0)))
    p.paint(below(1.42, 0.12, 0.6, 81), ICE_LT, gloss=170, feather=0.12)
    p.paint(below(1.0, 0.1, 0.8, 82), ICE_BLUE, gloss=215, feather=0.12)
    p.paint(below(0.5, 0.08, 1.0, 83), mix(ICE_BLUE, ICE_DEEP, 0.6), gloss=235, feather=0.1)
    p.paint(patches(0.35, 0.28, 84), mix(SNOW, ICE_BLUE, 0.22), feather=0.04)        # blue-shadowed hollows
    # a trodden path from the jetty to the hut door: packed grey-blue snow
    pp = np.asarray(path_pts, float)

    def path(P):
        d = np.full(len(P), 1e9)
        for a, b in zip(pp[:-1], pp[1:]):
            ab = b - a
            t = np.clip(((P[:, [0, 2]] - a) @ ab) / (ab @ ab), 0, 1)
            q = a + t[:, None] * ab
            d = np.minimum(d, np.linalg.norm(P[:, [0, 2]] - q, axis=1))
        return np.maximum(d - 0.55 - 0.15 * fbm(P * 1.5, 1, 85), 1.4 - P[:, 1])
    p.paint(Func(path, (-1e4,) * 3, (1e4,) * 3), "#c3d2d9", gloss=90, feather=0.1)
    return p


def drifts(m, rng):
    """Snow banked along the foot of the wall behind the floe and a few low drifts out of the way of the path."""
    p = m.piece(color=SNOW, gloss=70, merge="drifts", res=0.15, lumps=0.05, lump_freq=1.0, mottle=0.05, ao=False, decimate=3200)
    xs = np.arange(-47.0, -8.0, 1.5)
    zs = face_z(xs, np.full(len(xs), 2.4)) + 0.5
    pts = np.stack([xs, np.full(len(xs), 0.6), zs], 1)
    p.add(Tube(pts, 2.0 + 0.5 * n1(xs, 7, 76), samples=2))       # one continuous bank banked against the foot of the wall
    for c, r in (((-42.0, 1.35, -2.0), (3.4, 0.55, 1.3)), ((-11.0, 1.35, 4.5), (2.6, 0.5, 1.1)), ((-38.0, 1.4, 9.0), (3.0, 0.6, 1.2)),
                 ((-22.0, 1.4, 9.5), (2.4, 0.5, 1.0))):
        p.add(Ellipsoid(c, r, euler((0, rng.normal() * 12, rng.normal() * 3))), k=0.5)
    p.inter(HalfSpace((0, 1.5, 0), (0, -1, 0)), k=0.2)
    p.paint(HalfSpace((0, 1.8, 0), (0, 1, 0)), mix(SNOW, ICE_BLUE, 0.25), feather=0.25)


def ice_jetty(m, rng):
    blocks = []
    z = JZ0 - 0.1
    while z < JZ1 - 1.0:
        L = rng.uniform(1.5, 2.3)
        for sx in (-1, 1):
            for (y0, y1) in ((-2.6, -0.2), (-0.2, 1.705)):
                c = np.array([JX + sx * JHW / 2 + rng.normal() * 0.03, (y0 + y1) / 2, z + L / 2 + rng.normal() * 0.05])
                tilt = (rng.normal() * 1.5, rng.normal() * 3, rng.normal() * 1.5) if y1 < 1 else (rng.normal() * 0.3, rng.normal() * 2, rng.normal() * 0.3)
                blocks.append(Box(c, (JHW / 2 + 0.02 + (0.12 if y1 < 1 else 0.0), (y1 - y0) / 2 - 0.03, L / 2 - 0.07), euler(tilt), round=0.14))
        z += L
    # a ragged seaward nose
    blocks.append(Box((JX, 0.4, JZ0 - 0.25), (JHW + 0.15, 1.3, 0.45), euler((0, 4, 0)), round=0.25))
    p = mass(m, "jetty_ice", ICE, res=0.06, decimate=7500, drop_below=-1.3, gloss=215, lumps=0.03, lump_freq=1.4, mottle=0.06)
    p.add(LocalUnion(blocks, k=0.025, pad=0.35))
    for q in blocks:
        p.paint(Box(q.c, q.h + 0.05, q.R), [mix(ICE, ICE_BLUE, 0.3), ICE_LT, mix(ICE, ICE_BLUE, 0.55)][int(rng.integers(3))], feather=0.03)
    p.paint(below(1.1, 0.12, 1.0, 91), mix(ICE_BLUE, ICE_DEEP, 0.3), gloss=230, feather=0.2)
    p.paint(below(0.35, 0.08, 1.2, 92), mix(ICE_BLUE, ICE_DEEP, 0.6), gloss=235, feather=0.1)
    p.paint(HalfSpace((0, 1.62, 0), (0, -1, 0)), SNOW, gloss=70, feather=0.05)    # snow crust along the top edges
    # plank walkway on top, running onto the floe
    _deck_cross(m, JX - JHW + 0.06, JX + JHW - 0.06, JZ0, JZ1, DECK, merge="jetty_deck", pw=(0.2, 0.28), t=0.08)
    # timber fender piles and iron bollards on the berth side (+x), a lantern post at the seaward end
    for z in (-22.6, -17.5, -12.4):
        piling(m, "jetty_timber", (JX + JHW + 0.17, DECK + 0.3, z), -2.6, 0.17, lean=(rng.normal() * 0.03, rng.normal() * 0.03), sea_y=0.0, barnacles=6,
               detail=0.7)
    for z in (-20.2, -14.8):
        c = np.array([JX + JHW - 0.33, DECK, z])
        bp = m.piece(color=TP["iron"], gloss=80, merge="jetty_iron", res=0.012, lumps=0.003, dents=4, dent_size=0.03, detail=0.5)
        bp.add(Cylinder(c + (0, 0.03, 0), 0.2, 0.03, round=0.015))
        bp.add(Capsule(c + (0, 0.03, 0), c + (0, 0.38, 0), 0.12, 0.1), k=0.05)
        bp.add(Ellipsoid(c + (0, 0.43, 0), (0.16, 0.07, 0.16)), k=0.04)
        bp.paint(patches(4, 0.1, int(z * 10) % 97), TP["rust"], feather=0.01)
        bp.paint(HalfSpace(c + (0, 0.44, 0), (0, -1, 0)), SNOW, feather=0.02)
    light = KP.lantern_post(m, T((JX - JHW + 0.35, DECK, JZ0 + 0.5), 90), merge="props", metal="metal", glass="glass")
    return light


# ----------------------------------------------------------------------------------------------------------------
# Gran's hut (built in its own frame: floor y = 0, front +z; then moved onto the floe)

HX, HZ, EAVE, RIDGE = 1.55, 1.25, 1.95, 2.85
DOOR_S, DOOR_W, DOOR_H = 2.31, 0.76, 1.8


def sledge(m, t, merge="props"):
    rng = m.rng
    for sz in (-1, 1):
        rp = m.piece(color=TP["wood_br"], gloss=40, merge=merge, res=0.012, lumps=0.002, detail=0.5)
        pts = [t.p(-0.7, 0.04, sz * 0.24), t.p(0.45, 0.04, sz * 0.24), t.p(0.66, 0.1, sz * 0.24), t.p(0.74, 0.25, sz * 0.24), t.p(0.66, 0.36, sz * 0.24)]
        rp.add(Tube(pts, 0.028, samples=4))
        rp.add(Tube([t.p(-0.7, 0.012, sz * 0.24), t.p(0.5, 0.012, sz * 0.24), t.p(0.69, 0.08, sz * 0.24)], 0.014, samples=3), k=0.004, color=TP["rust"])
        for x in (-0.5, -0.05, 0.38):
            post(m, merge, t.p(x, 0.05, sz * 0.24), t.p(x, 0.22, sz * 0.22), 0.018, TP["wood_dk"], detail=0.3)
    for x in np.linspace(-0.6, 0.45, 5):
        board(m, merge, t.p(x, 0.24, -0.32), t.p(x, 0.24, 0.32), 0.15, 0.025, t.v((0, 1, 0)), rng.choice([TP["wood"], TP["wood_lt"], TP["wood_silver"]]),
              nails=1, detail=0.4, knot=0)
    sp = m.piece(color=SNOW, gloss=70, merge="hut_snow", res=0.03, lumps=0.01, detail=0.3)
    sp.add(Ellipsoid(t.p(-0.1, 0.27, 0.0), (0.5, 0.06, 0.3)))


def _roof_under_snow(m, merge, e0, e1, r0, r1, *, colors=None, rust=0.4, sag=0.04, detail=1.0, **kw):
    """One coarse corrugated sheet per slope (kit_town.tin_roof meshes each sheet at 8 mm; the snow cap hides all
    but the edges here)."""
    e0, e1, r0, r1 = (np.asarray(v, float) for v in (e0, e1, r0, r1))
    across = (e1 - e0) / np.linalg.norm(e1 - e0)
    me, mr = (e0 + e1) / 2, (r0 + r1) / 2
    dn = (me - mr) / np.linalg.norm(me - mr)
    nrm = np.cross(dn, across)
    if nrm[1] < 0:
        nrm = -nrm
    Rm = np.stack([across, nrm, dn], 1)
    seed = int(m.rng.integers(10 ** 5))
    p = m.piece(color=TP["tin_dk"], gloss=35, merge=merge, res=0.02, lumps=0.002, lump_freq=6, mottle=0.1, detail=0.6 * detail)
    p.add(Corrugated((me + mr) / 2 + dn * 0.08, (np.linalg.norm(e1 - e0) / 2 + 0.03, np.linalg.norm(me - mr) / 2 + 0.1), Rm, amp=0.028, period=0.17,
                     t=0.012, sag=sag, seed=seed))
    p.paint(patches(2.0, 0.05, seed), TP["rust"], feather=0.02)
    p.paint(patches(4.0, 0.25, seed + 1), TP["rust_lt"], feather=0.01)
    return [p]


def gran_hut(m, rng):
    """Returns world sockets dict."""
    n0 = len(m.pieces)
    ops = {"front": [(0.42, 1.12, 1.0, 1.55), (DOOR_S - DOOR_W / 2 - 0.04, DOOR_S + DOOR_W / 2 + 0.04, -1, DOOR_H + 0.05)],
           "left": [(1.0, 1.55, 1.05, 1.5)]}
    keep_roof = KT.tin_roof
    KT.tin_roof = _roof_under_snow
    with calm(bw=(0.2, 0.3), jitter=0.95):
        sh = Shack(m, HX, HZ, EAVE, RIDGE, ridge="x", walls="v", colors=[TP["wood_silver"], TP["wood_lt"], TP["wood"], "#8e8a83"], paint=HUT_RED,
                   peel=0.6, replace=0.12, trim=TP["cream"], openings=ops, roof="tin", roof_colors=[TP["tin_dk"], TP["rust_dk"], TP["tin"]], rust=0.75,
                   sag=0.07, ov=0.32, ov_gable=0.25, lean=0.012)
        KT.tin_roof = keep_roof
        dc, out = sh.at("front", DOOR_S, 0.0)
        door(m, MG, dc, out, DOOR_W, DOOR_H, paint="#5d7c80", peel=0.45)
        dsock = dc + out * 0.1 + np.array([0, 1.0, 0])
        wc, out = sh.at("front", 0.77, 1.28)
        win0 = window(m, MG, wc, out, 0.58, 0.48, frame_color=TP["cream"], panes=(2, 2), curtain="#b9a98a")
        wc, out = sh.at("left", 1.27, 1.28)
        win1 = window(m, MG, wc, out, 0.45, 0.38, frame_color=TP["cream"], panes=(1, 1))
        # threshold step, skids
        board(m, "trim", (dc[0] - 0.55, -0.08, HZ + 0.32), (dc[0] + 0.55, -0.08, HZ + 0.32), 0.42, 0.07, (0, 1, 0), TP["wood_dk"], nails=2)
        for z in (-0.95, 0.95):
            post(m, "trim", (-HX - 0.35, -0.08, z), (HX + 0.35, -0.08, z), 0.08, TP["wood_dk"], detail=0.5)
        # lantern on a bracket beside the door
        bt = np.array([dc[0] + 0.66, 1.78, HZ + 0.04])
        br = m.piece(color=TP["iron"], gloss=80, merge="metal", res=0.007, detail=0.3)
        br.add(Tube([bt, bt + (0, 0.04, 0.18), bt + (0, -0.02, 0.3)], 0.013, samples=4))
        light = KP.hanging_lantern(m, T(bt + (0, -0.02, 0.3)), merge="metal", glass="glass", drop=0.05, size=0.85)
        smoke = stovepipe(m, "roof", (0.7, sh.roof_y(0.7, -0.62) - 0.05, -0.62), 1.15, r=0.075, lean=(0.06, -0.1), bends=1, color=TP["rust"])
        # oar leaning by the door, an old crab pot frozen into the snow, Gran's barrel half buried, a sledge, a lobster-buoy
        from town_bldg import oar
        oar(m, "props", (-HX + 0.12, -0.1, HZ + 0.48), (-HX + 0.22, 1.45, HZ + 0.07), color=TP["wood_silver"], blade_color="#7b4a3e")
        # Gran's flag: a tall pole beside the hut with a faded red-and-white flag (her pot-marker colours)
        fp = np.array([HX + 0.75, -0.15, 0.9])
        post(m, "props", fp, fp + (0.04, 4.0, -0.02), 0.045, TP["wood_silver"], square=False, detail=0.5)
        fl = m.piece(color="#b2453a", gloss=30, merge="props", res=0.012, lumps=0.003, lump_freq=6, mottle=0.08, detail=1.0)
        fc = fp + (0.5, 3.62, -0.02)
        fl.add(Plank(fc, (0.48, 0.012, 0.27), euler((90, 8, 0)), bow=0.0, sweep=0.06, twist=14, taper=-0.15, wob=0.06, seed=5))
        fl.paint(Func(lambda P, _c=fc: (P[:, 0] - _c[0]) * -1 + 0.0 * P[:, 1] - 0.02, (-1e4,) * 3, (1e4,) * 3), "#e6dcc6", feather=0.01)
        fl.paint(patches(4, 0.3, 77), "#8a5a4e", feather=0.01)
        KP.crab_pot(m, T((-1.25, -0.3, HZ + 1.15), 18), merge="props", net="net")
        KP.barrel(m, T((-HX - 0.65, -0.42, -0.7), 10), merge="props", h=0.86)
        sledge(m, T((HX + 0.9, -0.1, HZ + 1.3), -64))
        KP.painted_buoy(m, T((-HX - 0.06, 1.25, 0.55), -90), merge="props", colors=(TP["red"], TP["cream"]))
    # snow: thick lipped cap on both roof slopes, a roll along each eave, collar round the pipe, drifts against the walls
    sn = m.piece(color=SNOW, gloss=70, merge="hut_snow", res=0.035, lumps=0.022, lump_freq=3.0, mottle=0.05, detail=1.4)
    th = 0.3
    eaves = []
    for (e0, e1, r0, r1) in sh.roof_planes:
        me, mr = (e0 + e1) / 2, (r0 + r1) / 2
        across = (e1 - e0) / np.linalg.norm(e1 - e0)
        dn = (me - mr) / np.linalg.norm(me - mr)
        nrm = np.cross(dn, across)
        if nrm[1] < 0:
            nrm = -nrm
        Rm = np.stack([across, nrm, np.cross(across, nrm)], 1)
        ln = np.linalg.norm(me - mr)
        c = (me + mr) / 2 + nrm * (th / 2 - 0.01) + dn * 0.06
        sn.add(Box(c, (np.linalg.norm(e1 - e0) / 2 + 0.1, th / 2, ln / 2 + 0.12), Rm, round=th * 0.45), k=0.12)
        ea, eb = e0 + nrm * 0.12 + dn * 0.16, e1 + nrm * 0.12 + dn * 0.16
        mid = (ea + eb) / 2 - nrm * 0.03 + dn * 0.03
        sn.add(Tube([ea - across * 0.06, mid, eb + across * 0.06], [0.15, 0.19, 0.15], samples=4), k=0.08)
        eaves.append((ea - nrm * 0.12, eb - nrm * 0.12, across))
    sn.add(Capsule((-HX - 0.3, RIDGE + 0.28, 0), (HX + 0.3, RIDGE + 0.3, 0), 0.2), k=0.15)
    pc = np.array([0.7, sh.roof_y(0.7, -0.62) + 0.25, -0.62])
    sn.add(Ellipsoid(pc, (0.22, 0.12, 0.22)), k=0.06)
    sn.sub(Cylinder(pc, 0.085, 0.5), k=0.02)
    sn.add(Ellipsoid((HX - 0.9, -0.9, -0.1), (2.0, 1.75, 1.9)), k=0.1)            # drifted up the windward gable
    sn.add(Ellipsoid((0.3, -0.5, -HZ + 0.15), (2.0, 0.95, 1.15)), k=0.2)
    sn.add(Ellipsoid((-HX + 0.2, -0.45, 0.8), (0.6, 0.6, 0.85)), k=0.1)
    sn.inter(HalfSpace((0, -0.16, 0), (0, -1, 0)), k=0.05)
    sn.paint(HalfSpace((0, 0.25, 0), (0, 1, 0)), mix(SNOW, ICE_BLUE, 0.2), feather=0.2)
    for ea, eb, across in eaves:
        ic = m.piece(color=DRIP, gloss=235, merge="hut_icicles", res=0.012, lumps=0.0015, lump_freq=20, mottle=0.03, ao=False, decimate=700)
        L = np.linalg.norm(eb - ea)
        for s in np.arange(0.08, L, 0.15):
            if rng.random() < 0.3:
                continue
            q = ea + across * (s + rng.normal() * 0.02) + np.array([0, -0.08, 0])
            ln = rng.uniform(0.07, 0.3) * (1.8 if 0.3 < s / L < 0.7 and rng.random() < 0.4 else 1.0)
            ic.add(Capsule(q, q + np.array([0, -ln, 0]), rng.uniform(0.022, 0.04), 0.005), k=0.012)
    # into place on the floe
    R = euler((0, HUT_YAW, 0))
    off = np.array([HUT_C[0], HUT_FLOOR, HUT_C[2]])
    move_since(m, n0, off, HUT_YAW)
    W = lambda v: R @ np.asarray(v, float) + off  # noqa: E731
    return dict(hut=W(dsock), win_0=W(win0), win_1=W(win1), light_0=W(light), smoke=W(smoke))


def hut_door_world():
    dl = np.array([-HX + DOOR_S, 0.0, HZ + 0.03 + 0.6])
    return euler((0, HUT_YAW, 0)) @ dl + np.array([HUT_C[0], HUT_FLOOR, HUT_C[2]])


# ----------------------------------------------------------------------------------------------------------------


def build():
    m = PlaceModel("ice", budget=148000, seed=4207)
    rng = m.rng
    cliff(m, rng)
    cornice(m, rng)
    drip_curtains(m, rng)
    ledge_icicles(m, rng)
    for c, r in (((36.0, 0.3, 7.0), (3.2, 2.4, 2.6)), ((42.5, 0.1, 3.5), (1.7, 1.2, 1.5)), ((26.5, 0.0, 4.0), (1.3, 0.9, 1.1)),
                 ((-55.0, 0.2, 6.0), (2.2, 1.7, 2.0)), ((-3.0, 0.0, 5.5), (1.2, 0.8, 1.0))):
        berg(m, c, r, rng, decimate=int(700 + 300 * r[0]))
    door_w = hut_door_world()
    path = [(JX, JZ1 + 0.5), (JX - 1.5, -3.5), (door_w[0] + 2.0, door_w[2] - 1.2), (door_w[0], door_w[2])]
    floe(m, rng, path)
    drifts(m, rng)
    light1 = ice_jetty(m, rng)
    hs = gran_hut(m, rng)
    # sockets
    m.socket("berth", None, BERTH, (0, 0, 0))
    m.socket("board_point", None, (JX + JHW - 0.5, DECK, BERTH[2]), (0, 90, 0))
    land = np.array([JX + 0.2, DECK, BERTH[2] + 3.0])
    m.socket("land", None, land, (0, yaw_of(hs["hut"] - land), 0))
    m.socket("hut", None, hs["hut"], (0, HUT_YAW, 0))
    qx = 12.0
    qz = float(face_z(np.array([qx]), np.array([1.5]))[0]) - 40.0
    q = np.array([qx, 0.0, qz])
    m.socket("queen", None, q, (0, yaw_of(np.array([HUT_C[0], 0, HUT_C[2]]) - q), 0))
    m.socket("light_0", None, hs["light_0"])
    m.socket("light_1", None, light1)
    m.socket("win_0", None, hs["win_0"])
    m.socket("win_1", None, hs["win_1"])
    m.socket("smoke", None, hs["smoke"])
    return m


MODELS["places/ice"] = build
