"""
Far-zone treasures for Beyond the Fog (Docs/EXPANSION.md §5): Skerry Point (marigold_log, lighthouse_prism,
brass_foghorn), the Kelp Cathedral (mermaid_comb, scrimshaw, eider_locket) and the Ice Shelf (frozen_lantern,
narwhal_tusk, queens_pearl). The fish and crabs of those places live in catch_far.py.

Same conventions as catch_treasure_a/b: bottom-centred (y = 0 is the resting surface, centred in x/z, re-centred after
meshing by TModel), front toward +Z, metres, metallic clay (warm base, tarnish in crevices, worn bright edges).
The Queen's Pearl glows with matClass 1 (ClayGlow, like the anglerfish lure and the ship lantern's globe).
"""
import numpy as np
from clay import *
from kit_catch import *
from catch_treasure_a import TModel, Xf, Revolve, Extrude, FONT, strokes_3d, brass_finish, wood_grain, lerp
from catch_treasure_b import Pillow, closed_curve, pose_piece, pose_point, barnacle as barnacle_b
from catch_junk import Ribbon, kelp_blade

TAU = 2 * np.pi


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


# --------------------------------------------------------------------------------------------------------------
# local helpers

FONT9 = dict(FONT)
FONT9["9"] = [[(0.63, 0.66), (0.45, 0.5), (0.18, 0.52), (0.03, 0.72), (0.15, 0.96), (0.42, 1.0), (0.62, 0.86), (0.65, 0.6),
               (0.55, 0.22), (0.3, 0.0), (0.05, 0.08)]]


def text9(text, width_per=0.85):
    """Unit-box strokes for text (FONT plus a 9)."""
    out, x = [], 0.0
    for ch in text:
        for s in FONT9.get(ch, []):
            out.append([(x + u, v) for u, v in s])
        x += width_per if ch != " " else width_per * 0.6
    return out, x


def densify(pts, n=4):
    pts = np.asarray(pts, float)
    out = [pts[0]]
    for i in range(1, len(pts)):
        for t in np.linspace(0, 1, n + 1)[1:]:
            out.append(lerp(pts[i - 1], pts[i], t))
    return np.array(out)


def rrect(hx, hy, r, n=4):
    """Rounded rectangle outline (2D, counter-clockwise)."""
    pts = []
    for cx, cy, a0 in ((hx - r, hy - r, 0), (-hx + r, hy - r, 90), (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)):
        for a in np.radians(np.linspace(a0, a0 + 90, n)):
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts)


def hit(f, o, d, tmax=0.3, iters=28):
    """Surface points along rays from inside points o in directions d (bisection on f)."""
    d = np.atleast_2d(np.asarray(d, float))
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    o = np.broadcast_to(np.asarray(o, float), d.shape)
    lo = np.zeros(len(d))
    hi = np.full(len(d), tmax)
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        inside = f(o + d * mid[:, None]) < 0
        lo = np.where(inside, mid, lo)
        hi = np.where(inside, hi, mid)
    return o + d * lo[:, None]


def link_chain(m, name, pts, link=0.006, wire=0.0012, color=CP["silver"], gloss=210, group=6, res=None, decimate=420,
               samples=6, phase=0.0):
    """Interlocking oval links along a curve, split into small pieces (merged as `name`) so fine chains mesh fast."""
    dense = smooth_curve(np.asarray(pts, float), samples)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    step = link * 1.45
    ss = np.arange(step * 0.5, seg[-1], step)
    P = np.column_stack([np.interp(ss, seg, dense[:, i]) for i in range(3)])
    pieces = []
    pc = None
    for i, p in enumerate(P):
        if i % group == 0:
            pc = m.piece(f"{name}_{i // group}", color=color, gloss=gloss, lumps=0.0, mottle=0.04, res=res or wire * 0.45,
                         decimate=decimate, merge=name, ao=False)
            pieces.append(pc)
        j0, j1 = max(i - 1, 0), min(i + 1, len(P) - 1)
        t = _n(P[j1] - P[j0])
        a = np.cross(t, [0.0, 1.0, 0.0])
        if np.linalg.norm(a) < 0.2:
            a = np.cross(t, [1.0, 0, 0])
        a = _n(a)
        b = np.cross(t, a)
        ang = phase + (np.pi / 2 if i % 2 else 0.0)
        nrm = np.cos(ang) * a + np.sin(ang) * b
        side = np.cross(nrm, t)
        q = [p - t * link * 0.55, p - t * link * 0.3 + side * link * 0.42, p + t * link * 0.3 + side * link * 0.42,
             p + t * link * 0.55, p + t * link * 0.3 - side * link * 0.42, p - t * link * 0.3 - side * link * 0.42,
             p - t * link * 0.55]
        pc.add(Tube(q, wire, samples=3), k=wire * 0.3)
    return pieces, P


def heart_outline(width, n=72):
    """Classic heart curve, `width` across, point down, centred on its bounding box (2D)."""
    t = np.linspace(0, TAU, n, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    s = width / 32.0
    V = np.column_stack([x, y]) * s
    V[:, 1] -= (V[:, 1].max() + V[:, 1].min()) / 2
    return V


# ==============================================================================================================
# Marigold's logbook — swollen, waterlogged leather log with brass corners, a satin ribbon, MARIGOLD 1889 tooled in gilt


def marigold_log():
    m = TModel("marigold_log", res=0.0022)
    LEA, LEA_DK, LEA_LT, SALT = "#653a21", "#3a2113", "#875634", "#c9b48f"
    PAGE, PAGE_DK, GILT = "#e4d4ae", "#a2845a", "#d6ae52"
    HX, HZ, CT = 0.12, 0.095, 0.0042
    XS, XF = -0.106, 0.114          # page block: spine side .. fore-edge
    PB = 2 * CT - 0.001            # page block bottom

    def ptop(x):
        x = np.asarray(x, float)
        return 0.041 + 0.0065 * np.clip((x + 0.05) / 0.17, 0, 1) ** 1.6

    def warp(x, z):
        """The top board: a swollen ripple along the fore-edge and a lifted front corner."""
        x, z = np.asarray(x, float), np.asarray(z, float)
        fx = np.clip((x + 0.02) / 0.14, 0, 1)
        return 0.0026 * np.sin(z * 34 + 0.6) * fx + 0.0045 * np.clip((x - 0.04) / 0.08, 0, 1) ** 2 * np.clip((z + 0.01) / 0.105, 0, 1) ** 2

    def cover_mid(x, z):
        return ptop(x) + CT + warp(x, z)

    def cover_top(x, z):
        return cover_mid(x, z) + CT

    # --- page block --------------------------------------------------------------------------------------
    def pages_f(P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        rd = 0.0018
        xc = np.clip(x, XS, XF)
        top = ptop(xc) + 0.55 * warp(xc, np.clip(z, -0.09, 0.09)) + 0.0004
        qx = np.abs(x - (XS + XF) / 2) - ((XF - XS) / 2 - rd)
        qz = np.abs(z) - (0.0885 - rd)
        qy = np.abs(y - (top + PB) / 2) - ((top - PB) / 2 - rd)
        q = np.stack([qx, qy, qz], 1)
        return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - rd

    pg = m.piece("pages", color=PAGE, gloss=28, lumps=0.0008, lump_freq=45, dents=6, dent_size=0.012, dent_depth=0.0008,
                 mottle=0.08, res=0.0015, decimate=2400)
    pg.add(Func(pages_f, (XS - 0.01, 0.0, -0.1), (XF + 0.01, 0.06, 0.1)))
    rng = np.random.default_rng(4)
    # swollen fore-edge: a few page bundles fanning out
    for i, f in enumerate((0.2, 0.42, 0.63, 0.82)):
        y = PB + f * (ptop(XF) - PB)
        pg.add(Box((XF - 0.006, y, rng.uniform(-0.004, 0.004)), (0.0085, 0.0021, 0.084), rot=(rng.uniform(-3, 3), rng.uniform(-2, 2), rng.uniform(-4, 4)),
                   round=0.0016), k=0.0018)
    for i, f in enumerate((0.25, 0.55, 0.8)):
        pg.add(Box((0.0, PB + f * 0.034, 0.0855), (0.1, 0.0018, 0.004), rot=(0, rng.uniform(-1.5, 1.5), rng.uniform(-1.5, 1.5)), round=0.0014),
               k=0.0016)
    # page lines scored into the three edges
    for i, f in enumerate(np.linspace(0.1, 0.9, 9)):
        zs = np.linspace(-0.084, 0.084, 9)
        pts = [(XF + 0.0012 + 0.0007 * np.sin(z * 50 + i), PB + f * (ptop(XF) - PB) + 0.0008 * np.sin(z * 31 + i * 2), z) for z in zs]
        score(pg, pts, 0.00055, color=PAGE_DK)
        xs = np.linspace(XS + 0.004, XF - 0.002, 10)
        for sz in (1, -1):
            pts = [(x, PB + f * (ptop(x) - PB) + 0.0007 * np.sin(x * 45 + i * 3 + sz), sz * (0.0885 + 0.0004 * np.sin(x * 60 + i))) for x in xs]
            score(pg, pts, 0.00055, color=PAGE_DK)
    # water: brown tide-line stains, darker where it soaked up from below
    pg.paint(blotch_prim(26, 0.2, seed=6), "#cdb487", feather=0.01)
    pg.paint(func_prim(lambda P: P[:, 1] - 0.016 - 0.006 * fbm(P * 40, 2, 3)), PAGE_DK, feather=0.004)
    pg.paint(func_prim(lambda P: np.abs(P[:, 1] - 0.017 - 0.006 * fbm(P * 40, 2, 3)) - 0.0012), "#7d5f3b", feather=0.0012)

    # --- leather boards + spine ---------------------------------------------------------------------------
    le = m.piece("leather", color=LEA, gloss=70, lumps=0.0008, lump_freq=18, dents=18, dent_size=0.016, dent_depth=0.0009,
                 mottle=0.1, res=0.0017, decimate=5600)
    le.add(Box((0, CT, 0), (HX, CT, HZ), round=0.0032))
    outline = rrect(HX, HZ, 0.007)
    le.add(Pillow(outline, CT, CT * 0.8, 0.008, o=(0, 0, 0), u=(1, 0, 0), v=(0, 0, -1),
                  offset=lambda p2: cover_mid(p2[:, 0], -p2[:, 1])), k=0.002)
    le.add(Box((-0.1135, 0.0262, 0), (0.0095, 0.0262, HZ), round=0.0085), k=0.004)
    for z in (-0.062, -0.021, 0.021, 0.062):
        le.add(Capsule((-0.1225, 0.012, z), (-0.1225, 0.041, z), 0.0027), k=0.002)
    # blind-tooled border + gilt title
    bx, bz = HX - 0.013, HZ - 0.012
    path = densify([(-bx + 0.01, -bz), (bx, -bz), (bx, bz), (-bx + 0.01, bz), (-bx + 0.01, -bz)], 6)
    score(le, [(x, cover_top(x, z) + 0.0002, z) for x, z in path], 0.0009, color=LEA_DK, samples=None)

    def tool(text, origin, size, r, name):
        """Deboss the letters into the board and lay gilt into the grooves (a separate fine piece, so it stays crisp)."""
        st, _ = text9(text)
        g = m.piece(name, color=GILT, gloss=200, lumps=0.0, mottle=0.06, res=0.0005, decimate=550, merge="gilt", ao=False)
        for pts in strokes_3d(st, origin, (-1, 0, 0), (0, 0, -1), size):   # +x is the viewer's left from the front
            d = densify(pts, 3)
            d[:, 1] = cover_top(d[:, 0], d[:, 2]) - 0.0035
            d = hit(le.sdf, d, np.tile([0, 1.0, 0], (len(d), 1)), 0.012)    # the real (lumpy, dented) board surface
            le.sub(Tube(d + (0, 0.0002, 0), r * 1.15), k=r * 0.4, color=LEA_DK)
            g.add(Tube(d - (0, r * 0.45, 0), r, samples=None), k=r * 0.3)
        g.paint(blotch_prim(120, 0.3, seed=len(text)), "#a8822f", gloss=120, feather=0.002)   # gilt rubbed thin
    tool("MARIG", (0.0399, 0, 0.003), 0.025, 0.0012, "gilt_a")
    tool("OLD", (-0.0451, 0, 0.003), 0.025, 0.0012, "gilt_b")
    tool("1889", (0.008, 0, 0.053), 0.019, 0.0011, "gilt_c")
    # little tooled rule between the lines
    rule = densify([(-0.045, 0.0, 0.025), (0.06, 0.0, 0.025)], 14)
    rule = rule[::2]
    rule[:, 1] = cover_top(rule[:, 0], rule[:, 2]) - 0.0035
    for p in hit(le.sdf, rule, np.tile([0, 1.0, 0], (len(rule), 1)), 0.012):
        le.sub(Sphere(p + (0, 0.0004, 0), 0.0012), k=0.0005, color=LEA_DK)
    # wear: lighter scuffed edges, dark water stains, a pale salt tide-mark on the cover
    le.paint(cavity_prim(le, 0.004, 0.32, True, noise=0.03, seed=3), LEA_LT, gloss=95, feather=0.06)
    le.paint(blotch_prim(14, 0.12, seed=3), LEA_DK, feather=0.008)

    def tide(P):
        rr = np.hypot((P[:, 0] - 0.01) / 0.1, P[:, 2] / 0.08)
        return (np.abs(rr - 0.9 - 0.1 * fbm(P * 25, 2, 7)) - 0.02) * 0.05
    le.paint(func_prim(tide), SALT, gloss=30, feather=0.0012)
    le.paint(blotch_prim(30, 0.35, seed=12, region=Sphere((-0.1, 0.05, -0.08), 0.04)), "#5d6b34", gloss=60, feather=0.004)
    barnacle_b(le, (-0.098, cover_top(-0.098, -0.078) - 0.001, -0.078), (0.1, 1, -0.1), 0.0065)
    barnacle_b(le, (-0.086, cover_top(-0.086, -0.083) - 0.001, -0.083), (0.0, 1, -0.2), 0.0042)

    # --- brass corner caps on the fore-edge corners -----------------------------------------------------------
    br = m.piece("brass", color="#bd8a2e", gloss=G_METAL, lumps=0.0004, lump_freq=30, dents=6, dent_size=0.008, dent_depth=0.0006,
                 mottle=0.05, res=0.0011, decimate=1100)
    for sz in (1, -1):
        for top in (True, False):
            cx, cz = HX, sz * HZ
            if top:
                e = 0.004
                yc = cover_mid(cx - 0.01, cz - sz * 0.01)
                gx = (cover_mid(cx - 0.01 + e, cz - sz * 0.01) - cover_mid(cx - 0.01 - e, cz - sz * 0.01)) / (2 * e)
                gz = (cover_mid(cx - 0.01, cz - sz * 0.01 + e) - cover_mid(cx - 0.01, cz - sz * 0.01 - e)) / (2 * e)
                nrm = _n([-gx, 1.0, -gz])
            else:
                yc, nrm = CT, np.array([0, 1.0, 0])
            poly = [(0.0024, -0.0024 * sz), (-0.03, -0.0024 * sz), (0.0024, 0.03 * sz)]
            br.add(Extrude(poly, (cx, yc, cz), nrm, (1, 0, 0), hh=CT + 0.0013, round=0.0011))
            if top:
                br.add(Sphere((cx - 0.008, yc + CT + 0.0014, cz - sz * 0.008), 0.0019), k=0.0008)
    brass_finish(br, base="#bd8a2e", r=0.0025, tarnish=0.07, wear=0.22, verd=0.16, light="#e8c070", feather=0.06)

    # --- ribbon bookmark trailing out of the pages onto the table ----------------------------------------------
    rb = m.piece("ribbon", color="#8a2b33", gloss=120, lumps=0.0003, mottle=0.06, res=0.0011, decimate=600)
    rb.add(Ribbon([(0.03, 0.03, 0.07), (0.032, 0.03, 0.0915), (0.034, 0.022, 0.0975), (0.036, 0.008, 0.102), (0.04, 0.0016, 0.114),
                   (0.05, 0.0013, 0.13), (0.066, 0.0013, 0.14), (0.082, 0.0016, 0.138)], 0.0095, 0.0009, up=(0, 1, 1), samples=6))
    rb.paint(blotch_prim(50, 0.3, seed=2), "#6e1f27", feather=0.004)
    rb.paint(func_prim(lambda P: 0.072 - P[:, 0]), "#a3434a", feather=0.03)
    m.socket("top", None, (0.0, 0.06, 0.0))
    return m


# ==============================================================================================================
# lighthouse prism — a bullseye panel of stepped sea-green glass from a Fresnel lens, in a broken brass ring, slotted
# into a weathered wooden block


def _fresnel_front(r):
    """Height of the stepped front face at radius r: a bullseye dome, then sloping prism zones with steps back up."""
    r = np.asarray(r, float)
    h = np.where(r < 0.04, 0.0055 + 0.0145 * np.sqrt(np.clip(1 - (r / 0.0432) ** 2, 0, 1)), 0.0)
    for a, b in ((0.04, 0.0625), (0.0625, 0.0845), (0.0845, 0.1055), (0.1055, 0.1235)):
        f = np.clip((r - a) / (b - a), 0, 1)
        h = np.where((r >= a) & (r < b), 0.0035 + 0.0145 * (1 - f) ** 0.85, h)
    return np.where(r >= 0.1235, 0.0038, h)


def lighthouse_prism():
    m = TModel("lighthouse_prism", res=0.002)
    G, G_DK, G_LT = "#6fb39c", "#3c7c6c", "#d3efe4"
    R, TB = 0.13, -0.012
    prof = [(0.0, TB), (R, TB), (R, 0.0038), (0.1235, 0.0038)]
    zones = [(0.1055, 0.1235), (0.0845, 0.1055), (0.0625, 0.0845), (0.04, 0.0625)]
    for a, b in zones:
        for rr in np.linspace(b - 0.0004, a + 0.0009, 6):
            prof.append((rr, float(_fresnel_front(rr))))
        prof.append((a + 0.0003, 0.0035 + 0.0145 * 0.99))
        prof.append((a - 0.0003, float(_fresnel_front(a - 0.0003))))
    for rr in np.linspace(0.0397, 0.0, 9):
        prof.append((rr, float(_fresnel_front(rr))))
    # sculpt in the panel frame (disc axis +z), then lean it back and lift it into the block
    gl = m.piece("glass", color=G, gloss=245, lumps=0.0005, lump_freq=22, dents=8, dent_size=0.02, dent_depth=0.0007,
                 mottle=0.04, res=0.0014, decimate=6200)
    gl.add(Revolve(prof, rot=(90, 0, 0), round=0.0006))
    for a, rr in ((128, 0.012), (141, 0.009), (52, 0.007)):     # sea-worn chips where the ring has broken away
        a = np.radians(a)
        gl.sub(Sphere((np.cos(a) * (R + 0.004), np.sin(a) * (R + 0.004), 0.001), rr).lumpy(0.0015, 60, 3), k=0.002)
    gl.paint(func_prim(lambda P: np.hypot(P[:, 0], P[:, 1]) - 0.026), mix(G, "#ffffff", 0.18), gloss=250, feather=0.012)
    rng = np.random.default_rng(8)
    bub = []
    for _ in range(26):
        rr, a = rng.uniform(0.01, 0.12), rng.uniform(0, TAU)
        bub.append((rr * np.cos(a), rr * np.sin(a), float(_fresnel_front(rr))))
    gl.paint(spots_prim(bub, 0.0016), "#e9f8f2", gloss=250, feather=0.0008)

    fr = m.piece("ring", color="#b5842f", gloss=G_METAL, lumps=0.0008, lump_freq=20, dents=10, dent_size=0.014, dent_depth=0.0011,
                 mottle=0.05, res=0.0018, decimate=3000)
    fr.add(Revolve([(0.1255, -0.0175), (0.1415, -0.0175), (0.1415, 0.0092), (0.1275, 0.0092)], rot=(90, 0, 0), round=0.0022))

    def wedge(P):   # the broken-away arc (upper left)
        a = np.degrees(np.arctan2(P[:, 1], P[:, 0]))
        return np.maximum(np.maximum(108 - a, a - 152), 0.0) * np.hypot(P[:, 0], P[:, 1]) * np.pi / 180 - 0.0005
    fr.sub(Func(wedge, (-0.2, -0.2, -0.05), (0.2, 0.2, 0.05)).lumpy(0.0025, 50, 6), k=0.002)
    for b in np.radians([-90, -45, 0, 45, 90, 180, 225, 165 + 120]):
        a = np.degrees(b) % 360
        if 105 < a < 155:
            continue
        fr.add(Sphere((0.1345 * np.cos(b), 0.1345 * np.sin(b), 0.0095), 0.0042), k=0.0015)
    for a in (-120, -60):   # mounting lugs that sit in the block's slot
        b = np.radians(a)
        fr.add(Box((0.146 * np.cos(b), 0.146 * np.sin(b), -0.004), (0.012, 0.008, 0.011), rot=(0, 0, a + 90), round=0.003), k=0.004)
    for a, rr in ((-30, 0.007), (-22, 0.005), (200, 0.006)):
        b = np.radians(a)
        barnacle_b(fr, (0.1415 * np.cos(b), 0.1415 * np.sin(b), -0.004), (np.cos(b), np.sin(b), 0.2), rr)

    rot, lift = (-9, 0, 0), (0, 0.172, 0)
    for pc in (gl, fr):
        pose_piece(pc, rot, lift)
    # curvature paints after posing (cavity_prim samples the posed shape in world space)
    gl.paint(cavity_prim(gl, 0.0028, 0.09, False, noise=0.02, seed=4), G_DK, gloss=250, feather=0.06)   # deep cores at the steps
    gl.paint(cavity_prim(gl, 0.0028, 0.16, True, noise=0.02, seed=5), G_LT, gloss=60, feather=0.06)     # frosted prism crests
    brass_finish(fr, base="#b5842f", r=0.004, tarnish=0.08, wear=0.22, verd=0.15, light="#e2b965", seed=6)
    # weathered wooden mounting block with the ring slotted into it
    wd = m.piece("block", color="#857563", gloss=25, lumps=0.0016, lump_freq=12, dents=12, dent_size=0.018, dent_depth=0.0016,
                 mottle=0.1, res=0.0024, decimate=2200)
    wd.add(Box((0, 0.021, 0.004), (0.105, 0.021, 0.058), round=0.009).lumpy(0.0012, 10, 4))
    wd.sub(Box((0, 0.042, 0.004), (0.08, 0.008, 0.0145), rot=(-9, 0, 0), round=0.003), k=0.002, color="#4e4234")
    wd.paint(grain_prim_x(), "#5f5141", feather=0.004)
    wd.paint(blotch_prim(18, 0.3, seed=5), "#a69882", gloss=20, feather=0.006)
    m.socket("top", None, (0, 0.32, 0))
    return m


def grain_prim_x(freq=110.0, seed=3):
    """Negative along wood-grain streaks running along x."""
    def f(P):
        w = fbm(np.column_stack([P[:, 0] * 4.0, P[:, 1] * 40.0, P[:, 2] * 40.0]), 2, seed)
        s = np.sin((P[:, 2] * freq + P[:, 1] * freq * 0.6 + 2.0 * w) * 1.3)
        return (0.7 - s) * 0.02
    return func_prim(f)


# ==============================================================================================================
# brass fog horn — a hand-pump horn: wooden T-handle, plunger, pump barrel, reed neck and a dented flaring bell,
# lying on its side with the bell turned toward the viewer


def brass_foghorn():
    m = TModel("brass_foghorn", res=0.0026)
    B, BD, BL = "#b07e26", "#5a4016", "#e6c06a"

    def bell_r(y):
        return 0.0165 * np.exp(8.5 * (np.asarray(y, float) - 0.07))
    y_m = 0.255
    br = m.piece("brass", color=B, gloss=G_METAL, lumps=0.0007, lump_freq=16, dents=8, dent_size=0.018, dent_depth=0.0009,
                 mottle=0.05, res=0.0022, decimate=6400)
    # pump barrel with end caps and bands
    br.add(Cylinder((0, -0.08, 0), 0.034, 0.1, round=0.004))
    for y in (-0.176, 0.016):
        br.add(Cylinder((0, y, 0), 0.0385, 0.0075, round=0.0032), k=0.002)
        br.add(Torus((0, y, 0), 0.0385, 0.0028), k=0.002)
    for y in (-0.13, -0.035):
        br.add(Torus((0, y, 0), 0.0345, 0.0021), k=0.0015)
    br.add(Cylinder((0, -0.188, 0), 0.012, 0.007, round=0.003), k=0.003)                # gland where the rod enters
    br.add(Capsule((0.0338, -0.165, 0), (0.0338, 0.005, 0), 0.0018), k=0.0012)          # soldered seam
    # reed neck into the bell
    br.add(Revolve([(0.0, 0.02), (0.027, 0.02), (0.0255, 0.036), (0.02, 0.055), (0.0172, 0.072), (0.0, 0.072)], round=0.001), k=0.004)
    br.add(Torus((0, 0.036, 0), 0.0262, 0.0026), k=0.0015)
    # flaring bell (solid flare, hollowed out from the mouth)
    ys = np.linspace(0.07, y_m, 14)
    outer = [(0.0, 0.07)] + [(float(bell_r(y)) + 0.001, float(y)) for y in ys] + [(0.0, y_m)]
    br.add(Revolve(outer, round=0.0008), k=0.006)
    inner = [(0.0, 0.1)] + [(float(bell_r(y)) - 0.0068, float(y)) for y in ys[3:]] + [(float(bell_r(y_m)) - 0.0068, y_m + 0.02), (0.0, y_m + 0.02)]
    br.sub(Revolve(inner, round=0.0006), k=0.0015, color=BD)
    br.add(Torus((0, y_m - 0.001, 0), float(bell_r(y_m)) + 0.0006, 0.0038), k=0.002)
    # dents knocked into the trumpet + a crumpled bit of rim
    for a, y, rr, dep in ((40, 0.205, 0.034, 0.0028), (160, 0.18, 0.026, 0.0022), (-70, 0.214, 0.03, 0.0026), (250, 0.236, 0.02, 0.002)):
        b = np.radians(a)
        rb = float(bell_r(y))
        d = np.array([np.cos(b), 0, np.sin(b)])
        nr = _n([1.0, -8.5 * rb])                       # outward normal of the flare in the (radius, y) plane
        br.sub(Sphere(d * (rb + 0.001 + nr[0] * (rr - dep)) + (0, y + nr[1] * (rr - dep), 0), rr), k=0.003)
    # a little lanyard ring on the barrel
    br.add(Torus((0, -0.1, 0.044), 0.0085, 0.0022, rot=(0, 0, 90)), k=0.0015)
    br.add(Sphere((0, -0.1, 0.034), 0.004), k=0.002)
    # rod
    rod = m.piece("rod", color="#8d8a84", gloss=150, lumps=0.0003, mottle=0.06, res=0.0014, decimate=500)
    rod.add(Capsule((0, -0.247, 0), (0, -0.185, 0), 0.0055))
    rod.paint(blotch_prim(40, 0.2, seed=3), CP["rust"], gloss=40, feather=0.004)
    # wooden T-handle
    hd = m.piece("handle", color="#6b4a2c", gloss=55, lumps=0.0008, lump_freq=30, dents=6, dent_size=0.01, dent_depth=0.0008,
                 mottle=0.09, res=0.0016, decimate=1100)
    hd.add(Capsule((0, -0.254, -0.058), (0, -0.254, 0.058), 0.0155, 0.0155))
    for sz in (1, -1):
        hd.add(Sphere((0, -0.254, sz * 0.062), 0.018), k=0.007)
    hd.add(Sphere((0, -0.247, 0), 0.015), k=0.008)
    hd.paint(blotch_prim(60, 0.25, seed=5, stretch=(1, 1, 0.1)), "#4c331d", feather=0.004)
    hd.paint(func_prim(lambda P: np.abs(P[:, 2]) - 0.018), "#8a6440", gloss=90, feather=0.01)   # polished by hands
    br.paint(blotch_prim(14, 0.22, seed=8, region=Sphere((0.0, -0.06, -0.03), 0.06)), "#5e9a86", gloss=35, feather=0.004)
    cr = m.piece("crust", color="#ddd5c2", gloss=40, lumps=0.0004, mottle=0.08, res=0.0016, decimate=600)
    for a, y, rr in ((200, 0.16, 0.0075), (215, 0.172, 0.0055), (230, -0.15, 0.007)):
        b = np.radians(a)
        rad = float(bell_r(y)) if y > 0.07 else 0.034
        d = np.array([np.cos(b), 0, np.sin(b)])
        barnacle_b(cr, d * rad + (0, y, 0), d + (0, 0.1, 0), rr)
    # pose: lying on its side along x, bell to the viewer's right and turned toward the front
    rot = (0, -10, 84)
    for pc in m.pieces:
        pose_piece(pc, rot)
    brass_finish(br, base=B, dark="#78561c", light=BL, r=0.006, tarnish=0.16, wear=0.3, verd=0.24, seed=4, feather=0.05)
    m.socket("mouth", None, pose_point((0, y_m, 0), rot))
    m.socket("top", None, pose_point((0, -0.02, 0.04), rot))
    return m


# ==============================================================================================================
# mermaid's comb — carved mother-of-pearl comb with a scallop-shell crest, propped against a little stone


NAC = "#ebe5dc"
IRIS = (("#ecc2d0", 2, 34), ("#c5cbee", 3, 28), ("#bfe2da", 4, 40), ("#efe0b8", 5, 30))


def nacre(piece, seed=0, crevice="#8d8296", edge="#fbf8f2"):
    for col, s, fr in IRIS:
        piece.paint(blotch_prim(fr, 0.16, seed=s + seed), col, gloss=230, feather=0.004)
    piece.paint(cavity_prim(piece, 0.0022, 0.08, False, noise=0.02, seed=seed + 7), crevice, gloss=180, feather=0.06)
    piece.paint(cavity_prim(piece, 0.0022, 0.18, True, noise=0.02, seed=seed + 8), edge, gloss=240, feather=0.06)


def mermaid_comb():
    m = TModel("mermaid_comb", res=0.0012)
    # outline: arched back bar, 15 teeth, broad guard teeth at the ends (comb in the x-y plane, front +z)
    xs = np.linspace(-0.0625, 0.0625, 15)
    ROOT, wr, wt = 0.031, 0.0058, 0.0034
    pts = [(-0.073, 0.047), (-0.074, 0.004), (-0.0715, 0.0005), (-0.0675, 0.0)]
    for i, xc in enumerate(xs):
        tip = 0.0028 + 0.0012 * abs(np.sin(i * 1.3))
        if i == 0:
            pts += [(xc + wr / 2 - 0.0005, tip + 0.002), (xc + wr / 2, ROOT)]
            continue
        if i == len(xs) - 1:
            pts += [(xc - wr / 2, ROOT), (xc - wr / 2 + 0.0005, tip + 0.002)]
            continue
        pts += [(xc - wr / 2, ROOT), (xc - wt / 2, tip + 0.0018), (xc, tip), (xc + wt / 2, tip + 0.0018), (xc + wr / 2, ROOT)]
    pts += [(0.0675, 0.0), (0.0715, 0.0005), (0.074, 0.004), (0.073, 0.047), (0.052, 0.0525), (0.02, 0.055), (-0.02, 0.055),
            (-0.052, 0.0525)]
    cb = m.piece("comb", color=NAC, gloss=225, lumps=0.0003, lump_freq=40, dents=10, dent_size=0.008, dent_depth=0.0004,
                 mottle=0.04, res=0.0009, decimate=6200)
    cb.add(Pillow(np.array(pts), 0.0034, 0.0013, 0.004))
    # scallop crest: a fan above the bar, domed toward the viewer, ribbed
    hc = np.array([0.0, 0.05, 0.0])
    RS = 0.034
    fan = [(-0.009, -0.002), (-0.013, 0.004), (-0.011, 0.007)]
    for a in np.radians(np.linspace(-62, 62, 13)):
        fan.append((np.sin(a) * RS * 0.92, 0.006 + np.cos(a) * RS))
    fan += [(0.011, 0.007), (0.013, 0.004), (0.009, -0.002)]
    fan = np.array(fan)
    cb.add(Pillow(fan, 0.0042, 0.0016, 0.006, o=hc, offset=lambda p2: 0.006 * np.clip(1 - (np.hypot(p2[:, 0], p2[:, 1] - 0.004) / RS) ** 2, 0, 1)),
           k=0.002)
    for a in np.radians(np.linspace(-56, 56, 9)):
        d = np.array([np.sin(a), np.cos(a), 0.0])
        p0 = hc + (0, 0.008, 0.007)
        p1 = hc + (0, 0.006, 0) + d * RS * 0.9 + (0, 0, 0.004)
        pm = 0.5 * (p0 + p1) + (0, 0, 0.0035)
        cb.add(Tube([p0, pm, p1], [0.0011, 0.0017, 0.0019], samples=4), k=0.0012)
        cb.add(Sphere(hc + (0, 0.006, 0) + d * RS * 0.97 + (0, 0, 0.0015), 0.0028), k=0.0012)
    for sx in (1, -1):
        cb.add(Box(hc + (sx * 0.0105, 0.005, 0.0035), (0.0055, 0.004, 0.0022), round=0.0016), k=0.0012)   # the shell's ears
    # carved wave scrolls flanking the shell + a beaded rule above the teeth
    for sx in (1, -1):
        t = np.linspace(0, 1.6 * TAU, 26)
        c = np.array([sx * 0.032, 0.043, 0.0])
        spiral = [c + (sx * np.cos(tt) * (0.0085 - 0.0045 * tt / (1.6 * TAU)), np.sin(tt) * (0.0085 - 0.0045 * tt / (1.6 * TAU)), 0.0033)
                  for tt in t]
        cb.add(Tube(np.array(spiral), 0.0012, samples=None), k=0.001)
        wave = [(sx * x, 0.04 + 0.0025 * np.sin(x * 330), 0.0033) for x in np.linspace(0.044, 0.068, 8)]
        cb.add(Tube(np.array(wave), 0.0011, samples=3), k=0.001)
    for x in np.linspace(-0.066, 0.066, 23):
        cb.add(Sphere((x, 0.0345, 0.0029), 0.0012), k=0.0006)
    score(cb, [(-0.07, 0.0323, 0.0034), (0.0, 0.0323, 0.0036), (0.07, 0.0323, 0.0034)], 0.0006)
    cb.paint(func_prim(lambda P: P[:, 1] - 0.012), "#d9d2d6", gloss=210, feather=0.012)   # teeth slightly greyer
    # a seed pearl set at the shell's hinge
    pe = m.piece("pearl", color="#f6f1e8", gloss=255, lumps=0.0001, mottle=0.015, res=0.0008, decimate=300, ao=False)
    pe.add(Sphere(hc + (0, 0.004, 0.0058), 0.0042))
    pe.paint(Sphere(hc + (-0.002, 0.007, 0.009), 0.0025), "#f4dfe6", gloss=255, feather=0.002)
    rot = (-18, 0, 0)
    for pc in (cb, pe):
        pose_piece(pc, rot)
    nacre(cb)
    # smooth sea stone propping it up from behind + a twist of red weed at its foot
    st = m.piece("stone", color="#7d8679", gloss=60, lumps=0.0018, lump_freq=22, dents=8, dent_size=0.012, dent_depth=0.0012,
                 mottle=0.12, res=0.0018, decimate=1300)
    st.add(Ellipsoid((0.004, 0.018, -0.039), (0.05, 0.03, 0.03), rot=(0, 8, 0)))
    st.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.003)
    st.paint(blotch_prim(30, 0.25, seed=4), "#99a197", feather=0.005)
    barnacle_b(st, (0.035, 0.036, -0.045), (0.3, 1, -0.2), 0.0055)
    barnacle_b(st, (0.026, 0.04, -0.05), (0.1, 1, -0.3), 0.004)
    m.socket("top", None, pose_point(hc + (0, RS + 0.008, 0), rot))
    return m


# ==============================================================================================================
# scrimshaw tooth — a sperm-whale tooth standing on its root, a little three-master and waves inked into its face


def scrimshaw():
    m = TModel("scrimshaw", res=0.0013)
    IV, IV_DK, ROOT, TIP, INK = "#e3cf9f", "#c8ad78", "#a37a45", "#efe3c4", "#241d1a"
    z = [0.0, 0.025, 0.06, 0.1, 0.14, 0.17, 0.188, 0.197]
    w = [0.0235, 0.0262, 0.0266, 0.0228, 0.0162, 0.0096, 0.0047, 0.0013]
    h = [0.0275, 0.0305, 0.0312, 0.0272, 0.0192, 0.0112, 0.0054, 0.0014]
    cy = [0.0, 0.0, 0.0018, 0.0068, 0.0158, 0.0258, 0.0326, 0.0356]
    lo = Loft(z, w, h, h, cy, 0.0)
    tt = m.piece("tooth", color=IV, gloss=165, lumps=0.0005, lump_freq=30, dents=10, dent_size=0.01, dent_depth=0.0005,
                 mottle=0.05, res=0.0012, decimate=6400)
    tt.add(lo)
    tt.sub(Ellipsoid((0, 0.0, -0.006), (0.012, 0.014, 0.022)), k=0.004, color="#6e4f2c")   # the hollow root
    for zz in (0.006, 0.011, 0.017, 0.024):       # growth rings near the root
        tt.sub(Tube(np.array([lo.surf(zz, a, 0.0002) for a in np.linspace(0, TAU, 25)]), 0.0005, samples=None), k=0.0003)
    tt.paint(blotch_prim(40, 0.25, seed=8), "#d3bb86", feather=0.006)
    tt.paint(func_prim(lambda P: P[:, 2] - 0.034 - 0.006 * fbm(P * 60, 2, 2)), IV_DK, feather=0.008)
    tt.paint(func_prim(lambda P: P[:, 2] - 0.014 - 0.004 * fbm(P * 60, 2, 3)), ROOT, gloss=90, feather=0.004)
    tt.paint(func_prim(lambda P: 0.15 - P[:, 2]), TIP, gloss=215, feather=0.02)
    rng = np.random.default_rng(6)
    for i in range(7):           # fine age-crazing along the tooth
        th = rng.uniform(0.4, 2.9) * rng.choice([-1, 1])
        z0 = rng.uniform(0.01, 0.06)
        zs = np.linspace(z0, z0 + rng.uniform(0.03, 0.07), 6)
        tt.paint(Tube(lo.line(zs, th + 0.08 * np.sin(zs * 90)), 0.0005, samples=3), "#a99470", feather=0.0004)

    # ---- the engraving: drawn in (u across, v up the tooth), projected onto the front face, inked with thin strands
    def E(u, v, off=-0.00036):
        v = float(np.clip(v, 0.002, 0.18))
        wv = lo.at(v, "w")
        a = np.arcsin(np.clip(u / wv, -0.97, 0.97))
        return lo.surf(v, np.pi - a, off)

    def stroke(pts, n=3):
        return np.array([E(u, v) for u, v in densify(pts, n)])
    groups = []
    waves = []
    for v0, u0, u1, ph in ((0.046, -0.021, 0.022, 0.0), (0.039, -0.019, 0.02, 1.4), (0.033, -0.012, 0.014, 2.3)):
        us = np.linspace(u0, u1, 22)
        waves.append([(u, v0 + 0.0016 * np.sin(u / 0.0042 * np.pi + ph)) for u in us])
    groups.append([(p, 0.0008) for p in waves])
    hull = [[(-0.0195, 0.0585), (-0.016, 0.0515), (-0.006, 0.0485), (0.008, 0.0485), (0.017, 0.0515), (0.0215, 0.0598)],
            [(-0.0195, 0.0585), (-0.0195, 0.0625), (-0.016, 0.0625)], [(-0.016, 0.0598), (0.0215, 0.0598)],
            [(-0.016, 0.0548), (0.0175, 0.0552)], [(0.0215, 0.0598), (0.0245, 0.0655)]]
    hull += [[(x, 0.0525), (x + 0.0004, 0.0527)] for x in np.linspace(-0.011, 0.011, 6)]   # gun ports
    groups.append([(p, 0.0008) for p in hull])
    for xm, top, sails in ((-0.0095, 0.096, ((0.0064, 0.0655, 0.0775), (0.0052, 0.0805, 0.0905))),
                           (0.0015, 0.108, ((0.0072, 0.0655, 0.079), (0.006, 0.082, 0.094), (0.0045, 0.0965, 0.104))),
                           (0.0125, 0.093, ((0.0058, 0.066, 0.077), (0.0046, 0.0795, 0.0885)))):
        g = [[(xm, 0.0598), (xm, top)]]
        for hw, v0, v1 in sails:
            g.append([(xm - hw, v1), (xm + hw, v1)])                                         # yard
            g.append([(xm - hw, v1), (xm - hw - 0.0012, (v0 + v1) / 2), (xm - hw, v0), (xm, v0 - 0.0014), (xm + hw, v0),
                      (xm + hw + 0.0012, (v0 + v1) / 2), (xm + hw, v1)])                         # billowing sail
        groups.append([(p, 0.00072) for p in g])
    misc = [[(0.0015, 0.108), (0.0075, 0.1062), (0.0015, 0.1042)],                              # pennant
            [(0.0245, 0.0655), (0.0125, 0.093)], [(0.0245, 0.0655), (0.0195, 0.07), (0.0155, 0.0835)],   # forestays + jib
            [(-0.0095, 0.096), (-0.0195, 0.0625)], [(0.0015, 0.108), (-0.0095, 0.096)],
            [(-0.016, 0.118), (-0.0135, 0.1162), (-0.011, 0.1182)], [(-0.0085, 0.123), (-0.0065, 0.1215), (-0.0045, 0.1232)],
            [(0.011, 0.116), (0.0128, 0.1146), (0.0146, 0.1162)]]
    groups.append([(p, 0.00072) for p in misc])
    for gi, g in enumerate(groups):
        ink = m.piece(f"ink{gi}", color=INK, gloss=150, lumps=0.0, mottle=0.03, res=0.00045, decimate=650, merge="ink", ao=False)
        for pts, r in g:
            ink.add(Tube(stroke(pts), r, samples=None), k=r * 0.3)
    # pose: stand it on its root, the tip curling back and away from the viewer
    rot = (-90, 0, 0)
    for pc in m.pieces:
        pose_piece(pc, rot)
    m.socket("top", None, pose_point(lo.surf(0.19, 0.0), rot))
    return m


# ==============================================================================================================
# Eider's locket — a small silver heart locket on a fine chain, leaning back on the chain pooled around it


def eider_locket():
    m = TModel("eider_locket", res=0.0007)
    S, SD, SL = "#b3b9c2", "#4f545e", "#f2f4f7"
    W = 0.056
    V = heart_outline(W)
    T = 0.0058
    hp = Pillow(V, T, 0.0016, 0.011)
    ht = m.piece("heart", color=S, gloss=215, lumps=0.00025, lump_freq=60, dents=8, dent_size=0.006, dent_depth=0.0003,
                 mottle=0.04, res=0.00055, decimate=5200)
    ht.add(hp)
    # seam round the rim where the two halves close
    seam = np.column_stack([V * 1.004, np.zeros(len(V))])
    ht.sub(Tube(np.vstack([seam, seam[:1]]), 0.00045, samples=None), k=0.0002)
    # hinge knuckles on the left, a little clasp nib on the right
    li = np.argmin(V[:, 0])
    hl = np.array([V[li, 0] - 0.0006, V[li, 1] - 0.003, 0.0])
    for dy in (-0.0045, 0.0, 0.0045):
        ht.add(Cylinder(hl + (0, dy, 0), 0.0019, 0.0019, round=0.0007), k=0.0006)
    ri = np.argmax(V[:, 0])
    ht.add(Ellipsoid((V[ri, 0] + 0.0006, V[ri, 1] - 0.003, 0.0), (0.0016, 0.0026, 0.0018)), k=0.0006)
    # bail on top of the dip + jump ring
    top = np.array([0.0, V[0, 1], 0.0])
    ht.add(Ellipsoid(top + (0, 0.0022, 0), (0.0032, 0.0034, 0.0026)), k=0.0012)
    ht.add(Torus(top + (0, 0.0062, 0), 0.0032, 0.0009, rot=(0, 0, 90)), k=0.0006)

    def zf(x, y):
        P = np.column_stack([x, y, np.full(len(x), 0.0)])
        return hit(hp.sdf, P, np.tile([0, 0, 1.0], (len(x), 1)), 0.02)[:, 2]

    def eng(pts, r=0.00042):
        d = densify(np.asarray(pts, float), 3)
        z = zf(d[:, 0], d[:, 1])
        ht.sub(Tube(np.column_stack([d, z + 0.0001]), r, samples=None), k=r * 0.4, color=SD, gloss=120)
    # engraved swirl: two scrolls curling in from the lobes, meeting over a little forget-me-not
    for sx in (1, -1):
        t = np.linspace(0, 1, 18)
        a = sx * (0.6 + 3.6 * t)
        rr = 0.0125 * (1 - 0.72 * t)
        c = np.array([sx * 0.0095, 0.0035])
        eng(np.column_stack([c[0] - sx * np.cos(np.abs(a)) * rr, c[1] + np.sin(np.abs(a)) * rr]))
        eng([(sx * 0.003, -0.004), (sx * 0.008, -0.009), (sx * 0.0105, -0.0075), (sx * 0.006, -0.0055)])   # leaf
        eng([(sx * 0.0022, -0.008), (sx * 0.0045, -0.0135), (sx * 0.0035, -0.016)])
    for k in range(5):
        a = k / 5 * TAU + 0.3
        c = np.array([np.cos(a) * 0.0022, -0.0012 + np.sin(a) * 0.0022])
        ht.add(Sphere((c[0], c[1], zf(np.array([c[0]]), np.array([c[1]]))[0] - 0.0002), 0.0012), k=0.0004, color="#7f9fd6", gloss=230)
    ht.add(Sphere((0, -0.0012, zf(np.array([0.0]), np.array([-0.0012]))[0] - 0.0001), 0.0009), k=0.0003, color="#e9c65c", gloss=230)
    # pose: lean the heart back, its point on the table
    rot = (-24, 8, 0)
    pose_piece(ht, rot)
    tip_local = np.array([0.0, V[:, 1].min(), 0.0])
    lift = np.array([0, 0.0016 - pose_point(tip_local, rot)[1], 0.0])
    pose_piece(ht, None, lift)
    brass_finish(ht, base=S, dark=SD, light=SL, r=0.0016, tarnish=0.08, wear=0.2, seed=3, feather=0.06)
    ring = pose_point(top + (0, 0.0062, 0), rot, lift)
    # chain: up from the ring, back over and down behind, then pooled round the front in a loop
    pts = [ring + (0, 0.0035, 0.0), ring + (0.004, 0.006, -0.008), (0.012, 0.022, -0.03), (0.022, 0.0028, -0.045), (0.045, 0.0028, -0.03),
           (0.055, 0.0028, 0.0), (0.045, 0.0028, 0.032), (0.015, 0.0028, 0.05), (-0.02, 0.0028, 0.048), (-0.045, 0.0028, 0.028),
           (-0.052, 0.0028, -0.004), (-0.04, 0.0028, -0.03), (-0.015, 0.0028, -0.04), (0.005, 0.0028, -0.036)]
    pcs, P = link_chain(m, "chain", pts, link=0.0058, wire=0.00105, color=S, gloss=215, group=6, decimate=380)
    end = P[-1]
    clasp = m.piece("clasp", color=S, gloss=215, lumps=0.0, mottle=0.04, res=0.0005, decimate=500, merge="chain", ao=False)
    clasp.add(Torus(end + (0.004, 0.0, 0.002), 0.003, 0.0011), k=0.0004)
    clasp.add(Capsule(end + (0.0068, 0.0, 0.003), end + (0.0108, 0.0, 0.004), 0.0012), k=0.0005)
    for pc in pcs + [clasp]:
        brass_finish(pc, base=S, dark=SD, light=SL, r=0.0012, tarnish=0.12, wear=0.45, seed=5, feather=0.06)
    m.socket("top", None, tuple(ring + (0, 0.004, 0)))
    return m


# ==============================================================================================================
# frozen lantern — a ship's lantern locked in a chunk of sea ice, only its cap, bail and the top of the globe free


def frozen_lantern():
    m = TModel("frozen_lantern", res=0.003)
    s = 0.66
    B, BD, BL = "#b9862c", CP["brass_dk"], "#e6c06a"
    ICE, ICE_DK, ICE_LT, SNOW = "#b3deea", "#86bfd2", "#eef9fc", "#f4f7f7"
    V = lambda *a: np.array(a, float) * s
    rot, lift = (7, 0, -9), np.array([0.0, 0.07, -0.006])
    ICE_TOP = 0.14
    body = m.piece("frame", color=B, gloss=G_METAL, lumps=0.0009, lump_freq=18, dents=10, dent_size=0.014, dent_depth=0.0012,
                   mottle=0.06, res=0.0022, decimate=3600)
    body.add(Cylinder(V(0, 0.272, 0), 0.084 * s, 0.01 * s, round=0.003))
    body.add(Torus(V(0, 0.262, 0), 0.083 * s, 0.0055 * s), k=0.003)
    body.add(Capsule(V(0, 0.282, 0), V(0, 0.33, 0), 0.08 * s, 0.036 * s), k=0.008)
    for i in range(8):
        a = i / 8 * TAU + 0.2
        body.sub(Ellipsoid(V(np.cos(a) * 0.06, 0.305, np.sin(a) * 0.06), V(0.009, 0.006, 0.009)), k=0.002)
    body.add(Cylinder(V(0, 0.348, 0), 0.03 * s, 0.02 * s, round=0.003), k=0.004)
    body.add(Cylinder(V(0, 0.376, 0), 0.046 * s, 0.0055 * s, round=0.003), k=0.002)
    body.add(Ellipsoid(V(0, 0.384, 0), V(0.03, 0.012, 0.03)), k=0.004)
    body.add(Capsule(V(0, 0.39, 0), V(0, 0.404, 0), 0.008 * s), k=0.003)
    body.add(Torus(V(0, 0.433, 0), 0.032 * s, 0.0065 * s, rot=(90, 0, 0)), k=0.003)
    # icicles off the rain hood + frost on the cap
    ic = m.piece("icicles", color=ICE, gloss=240, lumps=0.0004, mottle=0.04, res=0.0012, decimate=700, ao=False)
    for i, a in enumerate(np.radians([20, 75, 130, 200, 250, 320])):
        p = V(np.cos(a) * 0.044, 0.371, np.sin(a) * 0.044)
        ln = (0.016 + 0.01 * ((i * 7) % 3) / 2) * s
        ic.add(Capsule(p, p - (0, ln, 0), 0.0034 * s, 0.0007), k=0.001)
    for i, a in enumerate(np.radians([50, 160, 280])):
        p = V(np.cos(a) * 0.082, 0.262, np.sin(a) * 0.082)
        ic.add(Capsule(p, p - (0, 0.026 * s, 0), 0.0042 * s, 0.0008), k=0.001)
    ic.paint(func_prim(lambda P: P[:, 1] - 0.24 * s), ICE_LT, gloss=200, feather=0.01)
    cage = m.piece("cage", color="#a87a2a", gloss=G_METAL, lumps=0.0006, lump_freq=30, mottle=0.06, res=0.0016, decimate=1400)
    for i in range(4):
        a = i / 4 * TAU + np.pi / 4
        d = np.array([np.cos(a), 0, np.sin(a)])
        pts = [d * 0.08 * s + V(0, 0.05, 0), d * 0.1 * s + V(0, 0.1, 0), d * 0.104 * s + V(0, 0.16, 0), d * 0.1 * s + V(0, 0.22, 0),
               d * 0.08 * s + V(0, 0.268, 0)]
        cage.add(Tube(pts, 0.0058 * s, samples=6), k=0.002)
    for y, R0, rr in ((0.16, 0.104, 0.0055), (0.215, 0.098, 0.0045)):
        cage.add(Torus(V(0, y, 0), R0 * s, rr * s), k=0.002)
    cage.paint(blotch_prim(25, 0.35, seed=4), "#d0a650", gloss=210, feather=0.05)
    gl = m.piece("glass", color="#dc8f34", gloss=240, lumps=0.0005, lump_freq=20, mottle=0.03, res=0.0022, decimate=1200, ao=False)
    gl.add(Ellipsoid(V(0, 0.158, 0), V(0.088, 0.122, 0.088)))
    gl.inter(Box(V(0, 0.158, 0), V(0.2, 0.106, 0.2)), k=0.004)
    for y in (0.196, 0.216, 0.236):
        gl.sub(Torus(V(0, y, 0), 0.09 * s, 0.0028 * s), k=0.002)
    gl.paint(Ellipsoid(V(0, 0.15, 0), V(0.2, 0.06, 0.2)), "#f2c46e", feather=0.02)
    gl.paint(blotch_prim(70, 0.32, seed=6), "#f7f2e6", gloss=120, feather=0.004)     # frost ferns on the glass
    for pc in (body, ic, cage, gl):
        pose_piece(pc, rot, lift)
    for pc in (body, cage, gl):
        pc.inter(HalfSpace((0, ICE_TOP - 0.03, 0), (0, -1, 0)), k=0.004)
    metal(body, BD, mix(B, BL, 0.6), r=0.006, tarnish=0.05, wear=0.1, noise=0.01)
    grime(body, CP["verdigris"], r=0.005, thresh=0.11, gloss=60, noise=0.04, seed=3, feather=0.05)
    metal(cage, BD, None, r=0.004, tarnish=0.06, noise=0.02)
    # snow caught on the cap shoulders and the hood
    sn = m.piece("snow", color=SNOW, gloss=30, lumps=0.0009, lump_freq=50, mottle=0.04, res=0.0012, decimate=700)
    for a, rr in ((0.3, 0.011), (1.4, 0.009), (2.5, 0.012), (3.7, 0.01), (4.9, 0.011)):
        p = pose_point(V(np.cos(a) * 0.052, 0.312, np.sin(a) * 0.052), rot, lift)
        sn.add(Ellipsoid(p, (rr, rr * 0.55, rr)).lumpy(0.0012, 60, int(a * 10)), k=0.004)
    sn.add(Ellipsoid(pose_point(V(0, 0.384, 0), rot, lift) + (0, 0.004, 0), (0.021, 0.006, 0.02)).lumpy(0.0012, 60, 3), k=0.004)

    # the ice block: chunky, chamfered, lumpy, with a mound where the lantern goes in and drips down the front
    ice = m.piece("ice", color=ICE, gloss=235, lumps=0.0028, lump_freq=9, dents=14, dent_size=0.03, dent_depth=0.0025,
                  mottle=0.05, res=0.003, decimate=4000)
    ice.add(Box((0, ICE_TOP / 2, 0), (0.14, ICE_TOP / 2, 0.118), round=0.016))
    for nrm, off in (((0.55, 1, 0.2), 0.16), ((-0.6, 1, -0.1), 0.16), ((0.1, 1, 0.75), 0.165), ((-0.2, 1, -0.7), 0.16),
                     ((1, 0.15, 0.9), 0.17), ((-1, 0.1, 0.85), 0.165), ((1, -0.1, -0.8), 0.17), ((-0.9, 0.2, -1), 0.17)):
        n = _n(nrm)
        ice.inter(HalfSpace(np.array([0, ICE_TOP * 0.45, 0]) + n * off * (1 if n[1] < 0.5 else 0.62), n), k=0.006)
    axis_top = pose_point(V(0, 0.16, 0), rot, lift)
    ice.add(Ellipsoid((axis_top[0], ICE_TOP - 0.008, axis_top[2]), (0.085, 0.028, 0.082)), k=0.03)
    # cracks scored across the faces
    for crack in ([(-0.12, 0.03, 0.116), (-0.08, 0.06, 0.118), (-0.05, 0.05, 0.119), (-0.02, 0.09, 0.118)],
                  [(0.04, 0.012, 0.118), (0.06, 0.05, 0.119), (0.1, 0.07, 0.116), (0.12, 0.1, 0.112)],
                  [(-0.142, 0.03, -0.05), (-0.144, 0.07, 0.0), (-0.142, 0.1, 0.04)]):
        score(ice, crack, 0.0011, color=ICE_LT)
    # the lantern's buried half, seen as a darker ghost through the ice (paint the silhouette onto front/back faces)
    Rl = euler(rot)

    def ghost(rprof, pad=0.0):
        ys, rs = np.array(rprof)[:, 0] * s, np.array(rprof)[:, 1] * s

        def f(P):
            q = (P - lift) @ Rl
            rr = np.interp(q[:, 1], ys, rs, left=-1, right=-1)
            return np.maximum(np.abs(q[:, 0]) - rr - pad, P[:, 1] - (ICE_TOP - 0.012))
        return func_prim(f)
    ice.paint(Ellipsoid((0, 0.06, 0), (0.125, 0.085, 0.105)), "#97cddd", gloss=245, feather=0.03)
    ice.paint(ghost([(0.0, 0.1), (0.06, 0.092), (0.07, 0.088), (0.12, 0.104), (0.2, 0.104), (0.26, 0.09)], 0.004), "#86b2c4", feather=0.012)
    ice.paint(ghost([(0.055, 0.0), (0.07, 0.06), (0.1, 0.075), (0.16, 0.075), (0.2, 0.05)]), "#a9bfae", feather=0.016)
    ice.paint(ghost([(0.0, 0.098), (0.05, 0.098), (0.062, 0.0)]), "#7f9ea8", feather=0.008)
    ice.paint(cavity_prim(ice, 0.006, 0.26, True, noise=0.03, seed=5), ICE_LT, gloss=70, feather=0.06)
    rng = np.random.default_rng(3)
    bub = []
    for _ in range(60):
        bub.append((rng.uniform(-0.13, 0.13), rng.uniform(0.01, 0.13), rng.choice([-1, 1]) * rng.uniform(0.1, 0.12)))
        bub.append((rng.choice([-1, 1]) * rng.uniform(0.125, 0.142), rng.uniform(0.01, 0.13), rng.uniform(-0.1, 0.1)))
    ice.paint(spots_prim(bub, 0.0026), "#f5fcfd", gloss=250, feather=0.0012)
    ice.paint(inter_prim(func_prim(lambda P: ICE_TOP - 0.012 - P[:, 1] + 0.01 * fbm(P * 30, 2, 5)), blotch_prim(20, -0.15, seed=2)),
              SNOW, gloss=35, feather=0.004)
    m.socket("top", None, tuple(pose_point(V(0, 0.46, 0), rot, lift)))
    return m


# ==============================================================================================================
# narwhal tusk — a long left-hand spiral of ivory, yellowed root, polished tip, resting on a pebble


class Tusk(Prim):
    """Spiral tusk along +x from the root (x=0) to the tip (x=L): helical grooves, gentle bend."""

    def __init__(self, L=1.56, r0=0.038, r1=0.0042, pitch=0.36, starts=3, depth=0.2, bend=(0.012, 0.018)):
        super().__init__()
        self.L, self.r0, self.r1, self.pitch, self.starts, self.depth, self.bend = L, r0, r1, pitch, starts, depth, bend

    def radius(self, s):
        u = np.clip(s / self.L, 0, 1)
        return self.r1 + (self.r0 - self.r1) * (1 - u) ** 0.85 * (1 + 0.025 * np.exp(-s / 0.03))

    def centre(self, s):
        u = np.clip(s / self.L, 0, 1)
        return self.bend[0] * np.sin(np.pi * u), self.bend[1] * np.sin(np.pi * u * 0.9)

    def groove(self, s, phi):
        ph = self.starts * phi / TAU - s / self.pitch
        g = (0.5 + 0.5 * np.cos(TAU * ph)) ** 2
        fade = np.clip(s / 0.08, 0, 1) * np.clip((self.L - s) / 0.12, 0, 1)
        return g * fade

    def sdf(self, P):
        s = np.clip(P[:, 0], 0, self.L)
        cy, cz = self.centre(s)
        dy, dz = P[:, 1] - cy, P[:, 2] - cz
        rho = np.hypot(dy, dz)
        phi = np.arctan2(dz, dy)
        r = self.radius(s)
        d2 = (rho - r + self.depth * r * self.groove(s, phi)) * 0.97
        dx = np.abs(P[:, 0] - s)
        return np.where(dx > 0, np.sqrt(np.maximum(d2, 0) ** 2 + dx ** 2), d2)

    def bounds(self):
        return np.array([-0.01, -0.06, -0.06]), np.array([self.L + 0.01, 0.07, 0.07])


def narwhal_tusk():
    m = TModel("narwhal_tusk", res=0.0034)
    IV, GROOVE, ROOT, ROOT_DK, TIP = "#eadfc3", "#a88d60", "#dcc390", "#b0884f", "#f5f0e3"
    tk = Tusk()
    tu = m.piece("tusk", color=IV, gloss=150, lumps=0.0008, lump_freq=18, dents=26, dent_size=0.02, dent_depth=0.0008,
                 mottle=0.06, res=0.0026, decimate=9200)
    tu.add(tk)
    tu.sub(Capsule((-0.02, 0, 0), (0.11, 0.002, 0.0), 0.021, 0.004), k=0.004, color="#5a3f22")    # hollow pulp cavity
    def gv(P):
        cy_, cz_ = tk.centre(P[:, 0])
        return tk.groove(np.clip(P[:, 0], 0, tk.L), np.arctan2(P[:, 2] - cz_, P[:, 1] - cy_))
    tu.paint(func_prim(lambda P: (0.45 - gv(P)) * 0.01), GROOVE, feather=0.0016)
    tu.paint(func_prim(lambda P: (0.75 - gv(P)) * 0.01), "#937750", feather=0.0012)
    tu.paint(func_prim(lambda P: (gv(P) - 0.06) * 0.01), "#efe5cb", gloss=185, feather=0.0012)
    root = lambda P: P[:, 0] - 0.24 - 0.05 * fbm(P * 20, 2, 3)
    tu.paint(func_prim(root), ROOT, gloss=110, feather=0.04)
    tu.paint(inter_prim(func_prim(root), func_prim(lambda P: (0.5 - gv(P)) * 0.01)), "#a07c48", feather=0.0016)
    tu.paint(func_prim(lambda P: P[:, 0] - 0.035 - 0.012 * fbm(P * 30, 2, 4)), ROOT_DK, gloss=70, feather=0.01)
    tu.paint(func_prim(lambda P: 1.28 - P[:, 0]), TIP, gloss=220, feather=0.06)
    tu.paint(blotch_prim(9, 0.32, seed=7, region=func_prim(lambda P: np.abs(P[:, 0] - 0.75) - 0.35)), "#bdbb98", gloss=90, feather=0.008)
    # a pebble under the middle so it isn't dead flat; tusk rests on its root and the pebble
    st = m.piece("pebble", color="#7f7b74", gloss=45, lumps=0.0025, lump_freq=22, dents=8, dent_size=0.014, dent_depth=0.0015,
                 mottle=0.12, res=0.003, decimate=1100)
    xp = 0.98
    rr = float(tk.radius(xp))
    cy, cz = tk.centre(xp)
    table = -float(tk.radius(0.0))                  # the root rests on the table; the pebble holds up the middle
    gap = (cy - rr) - table
    st.add(Ellipsoid((xp, table + gap * 0.5, cz), (0.046, gap * 0.5 + 0.0035, 0.036), rot=(0, 25, 0)))
    st.paint(blotch_prim(25, 0.25, seed=4), "#9c978e", feather=0.006)
    st.paint(func_prim(lambda P: table + gap * 0.78 - P[:, 1]), "#eef3f3", gloss=60, feather=0.004)   # rime on top of the stone
    st.inter(HalfSpace((0, table, 0), (0, -1, 0)), k=0.003)
    m.socket("tip", None, (tk.L, 0.0, 0.0))
    m.socket("top", None, (tk.L * 0.5, 0.05, 0.0))
    return m


# ==============================================================================================================
# the Queen's Pearl — a fist-sized grey-violet pearl with a glowing heart, nested in a coil of dark kelp with seed pearls


def queens_pearl():
    m = TModel("queens_pearl", res=0.0022)
    BASE, LOW, HEART, CORE, PINK, BLUE = "#7d74a6", "#58507e", "#aca4e8", "#dcd7ff", "#a28bc6", "#8494d2"
    r = 0.047
    c = np.array([0.0, 0.0545, 0.0])
    pe = m.piece("pearl", color=BASE, gloss=255, mat=1, lumps=0.00025, lump_freq=12, mottle=0.02, res=0.0014, decimate=2600, ao=False)
    pe.add(Sphere(c, r))
    pe.paint(func_prim(lambda P: P[:, 1] - (c[1] - r * 0.35)), LOW, feather=0.03)
    pe.paint(Sphere(c + (-0.03, -0.012, 0.025), 0.035), PINK, feather=0.02)
    pe.paint(Sphere(c + (0.034, 0.02, -0.01), 0.034), BLUE, feather=0.02)
    pe.paint(Sphere(c + (0.004, 0.01, 0.032), 0.028), HEART, feather=0.022)
    # the swirl: a glowing spiral arm curling round the heart
    t = np.linspace(0, 1, 30)
    a = 0.4 + t * 4.2
    rad = 0.006 + 0.03 * t
    dirs = np.column_stack([np.cos(a) * rad, np.sin(a) * rad * 0.8 + 0.008, np.full(len(t), r)])
    sw = np.array([c + _n(d) * r for d in dirs])
    pe.paint(Tube(sw, 0.0034, samples=None), "#c9c1fa", feather=0.005)
    pe.paint(Sphere(c + (0.006, 0.012, 0.042), 0.013), CORE, feather=0.012)
    pe.paint(Sphere(c + (-0.019, 0.03, 0.03), 0.0065), "#f8f6ff", feather=0.004)    # catch-light
    m.socket("glow", None, tuple(c))

    # nest: coils of rolled brown kelp cord round a tangled pad, frilly blade ends draping out all round like a rosette
    KE, KE_DK, KE_LT = "#5b5526", "#34311a", "#8f7a36"
    ke = m.piece("kelp", color=KE, gloss=175, lumps=0.0008, lump_freq=30, dents=10, dent_size=0.01, dent_depth=0.0008,
                 mottle=0.1, res=0.0018, decimate=6000)
    for i, (R0, y0, tr, turns, ph) in enumerate(((0.05, 0.012, 0.0075, 1.15, 0.0), (0.06, 0.0068, 0.0068, 1.05, 2.0),
                                                  (0.043, 0.0062, 0.006, 1.0, 4.0), (0.054, 0.024, 0.0058, 0.85, 1.0),
                                                  (0.047, 0.033, 0.005, 0.7, 3.2))):
        tt = np.linspace(0, turns * TAU, int(turns * 18))
        pts = np.column_stack([np.cos(tt + ph) * (R0 + 0.004 * np.sin(tt * 3 + i)), y0 + 0.004 * np.sin(tt * 2 + i) + 0.0025 * tt / TAU,
                               np.sin(tt + ph) * (R0 + 0.004 * np.sin(tt * 3 + i))])
        pts[:, 1] = np.maximum(pts[:, 1], tr * 0.9)
        rads = tr * (0.85 + 0.25 * np.abs(np.sin(tt * 1.7 + i)))
        ke.add(Tube(pts, rads, samples=3), k=0.003)
    rng = np.random.default_rng(5)
    for i in range(8):
        a = i / 8 * TAU + rng.uniform(-0.2, 0.2)
        d = np.array([np.cos(a), 0, np.sin(a)])
        sd = np.array([-np.sin(a), 0, np.cos(a)]) * rng.uniform(-0.012, 0.012)
        ln = rng.uniform(0.024, 0.036)
        pts = [d * 0.05 + (0, 0.014, 0), d * (0.062 + ln * 0.3) + (0, 0.008, 0) + sd * 0.4, d * (0.064 + ln * 0.7) + (0, 0.003, 0) + sd,
               d * (0.066 + ln) + (0, 0.0022, 0) + sd * 1.3]
        kelp_blade(ke, pts, [0.014, 0.026, 0.03, 0.016], thick=0.0011, k=0.002, up=(0, 1, 0), ruffle=0.0032)
    for a in (0.9, 3.4, 5.2):     # loose cord ends curling up over the rim
        d = np.array([np.cos(a), 0, np.sin(a)])
        ke.add(Tube([d * 0.054 + (0, 0.026, 0), d * 0.06 + (0, 0.04, 0), d * 0.052 + (0, 0.05, 0) + np.array([-d[2], 0, d[0]]) * 0.008],
                    [0.0042, 0.0034, 0.0022], samples=5), k=0.003)
    ke.add(Ellipsoid((0, 0.0045, 0), (0.036, 0.0062, 0.036)).lumpy(0.0018, 60, 4), k=0.006)   # tangled pad under the pearl
    ke.paint(blotch_prim(30, 0.15, seed=4), KE_DK, feather=0.006)
    ke.paint(inter_prim(blotch_prim(24, 0.25, seed=7), func_prim(lambda P: 0.014 - P[:, 1])), KE_LT, gloss=190, feather=0.006)
    ke.paint(func_prim(lambda P: 0.072 - np.hypot(P[:, 0], P[:, 2])), "#7d6a2c", gloss=150, feather=0.01)   # sun-bleached blade tips
    sp = m.piece("seed_pearls", color="#efeaf4", gloss=255, lumps=0.0001, mottle=0.02, res=0.0009, decimate=900, ao=False)
    for a, rr, y in ((0.75, 0.008, 0.031), (2.3, 0.0068, 0.03), (4.1, 0.0085, 0.031), (5.5, 0.006, 0.029)):
        R0 = 0.056
        sp.add(Sphere((np.cos(a) * R0, y + rr * 0.7, np.sin(a) * R0), rr))
    sp.paint(blotch_prim(120, 0.25, seed=3), "#e9dcef", feather=0.002)
    m.socket("top", None, tuple(c + (0, r + 0.01, 0)))
    return m


MODELS = {
    "treasure/marigold_log": marigold_log,
    "treasure/lighthouse_prism": lighthouse_prism,
    "treasure/brass_foghorn": brass_foghorn,
    "treasure/mermaid_comb": mermaid_comb,
    "treasure/scrimshaw": scrimshaw,
    "treasure/eider_locket": eider_locket,
    "treasure/frozen_lantern": frozen_lantern,
    "treasure/narwhal_tusk": narwhal_tusk,
    "treasure/queens_pearl": queens_pearl,
}
