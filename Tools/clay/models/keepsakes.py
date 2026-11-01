"""
Keepsakes (Docs/EXPANSION.md §5, new item kind Keepsake: not sold or donated, shown in the journal and on Pip's porch
shelf): gran_marker, gran_chart, gran_badge, chowder_flask, paper_lantern. Same conventions as the treasures:
bottom-centred (y = 0 is the resting surface, centred in x/z), front toward +Z, real sizes.
The paper lantern's paper is matClass 1 (ClayGlow) with a socket `light` at its centre; the chowder steam is
matClass 2 (Cotton, like the town's steam puffs).
"""
import numpy as np
from clay import *
from kit_catch import *
from catch_treasure_a import TModel, Revolve, FONT, strokes_3d, brass_finish, lerp
from catch_treasure_b import Pillow, Posed, closed_curve, pose_piece, grain_prim
from catch_crabs import raycast

TAU = 2 * np.pi
GLYPHS = dict(FONT)


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def text_strokes(text, width_per=0.85):
    out, x = [], 0.0
    for ch in text:
        for s in GLYPHS.get(ch, []):
            out.append([(x + u, v) for u, v in s])
        x += width_per if ch not in " ." else width_per * 0.5
    return out, x


def wobble(pts, amp, seed=0):
    """Hand-drawn jitter for a polyline (ink lines, carved letters)."""
    rng = np.random.default_rng(seed)
    pts = np.asarray(pts, float)
    return pts + rng.normal(0, amp, pts.shape) * np.array([1, 0, 1])


# ==============================================================================================================
# Gran's string marker — a little painted wooden pot-marker: a red-and-white float on a pole, a wooden flag on top
# with "S.M." carved in it, a scrap of pot line knotted round the float


def gran_marker():
    m = TModel("gran_marker", res=0.0016)
    RED, WHITE, WOOD, WOOD_DK, ROPE = "#c23a2d", "#efe7d4", "#9a7148", "#5e4128", "#c9ad7a"
    rng = np.random.default_rng(5)
    # the float: a fat spindle, red below, a white band, a red cap
    fl = m.piece("float", color=RED, gloss=120, lumps=0.0009, lump_freq=22, dents=14, dent_size=0.014, dent_depth=0.0012,
                 mottle=0.06, decimate=3600)
    prof = [(0.0, 0.0), (0.03, 0.0), (0.037, 0.008), (0.04, 0.03), (0.039, 0.06), (0.033, 0.08), (0.02, 0.09), (0.0, 0.092)]
    fl.add(Revolve(prof, round=0.003))
    fl.add(Torus((0, 0.0045, 0), 0.031, 0.0035), k=0.003)
    fl.paint(Func(lambda P: np.abs(P[:, 1] - 0.046) - 0.019, (-1, -1, -1), (1, 1, 1)), WHITE, gloss=110, feather=0.0015)
    for y in (0.027, 0.065):
        fl.sub(Torus((0, y, 0), 0.0402, 0.0011), k=0.0006, color=shade(RED, 0.7))
    # "S.M." carved into the white band, facing the front
    st, _ = text_strokes("S.M.", 0.8)
    fl_letters = []
    for pts in strokes_3d(st, (0, 0.035, 0), (-1, 0, 0), (0, 1, 0), 0.022):
        q = np.array([[np.sin(p[0] / 0.0405) * 0.0405, p[1], np.cos(p[0] / 0.0405) * 0.0405] for p in pts])
        q = wobble(q, 0.0002, 3)
        fl.sub(Tube(q, 0.001), k=0.0005, color="#a07a50")
        fl_letters.append(q)
    # chipped paint: bare wood showing through in places, scuffs round the base
    fl.paint(blotch_prim(40, 0.6, seed=3), "#b08a5e", gloss=40, feather=0.003)
    fl.paint(Func(lambda P: P[:, 1] - 0.006 + 0.004 * fbm(P * 120, 2, 4), (-1, -1, -1), (1, 1, 1)), WOOD_DK, gloss=40, feather=0.003)
    grime(fl, "#6c3b2a", r=0.004, thresh=0.14, noise=0.1, seed=2, feather=0.06)
    for q in fl_letters:   # carved through the paint: pale bare wood in the grooves
        fl.paint(Tube(q, 0.0011), "#e2c89a", gloss=40, feather=0.0003)

    # the pole: a whittled dowel with a knob on top
    po = m.piece("pole", color=WOOD, gloss=40, lumps=0.0007, lump_freq=30, dents=8, dent_size=0.01, dent_depth=0.0008,
                 mottle=0.08, res=0.0012, decimate=1800)
    po.add(Tube([(0, 0.08, 0), (0.0012, 0.2, 0.0006), (0.0, 0.32, -0.0008), (0.0006, 0.372, 0.0)], [0.0068, 0.0064, 0.006, 0.0058], samples=3))
    po.add(Sphere((0.0006, 0.376, 0.0), 0.0098), k=0.003)
    po.add(Torus((0.0006, 0.367, 0.0), 0.0066, 0.0018), k=0.0015)
    po.paint(grain_prim((0, 1, 0), freq=200.0, thresh=0.6, seed=2), WOOD_DK, feather=0.0012)
    po.paint(Func(lambda P: np.abs(P[:, 1] - 0.376) - 0.012, (-1, -1, -1), (1, 1, 1)), RED, gloss=110, feather=0.0015)
    for y in np.linspace(0.12, 0.24, 4):
        po.sub(Capsule((0.0072, y, 0.002), (0.0072, y + 0.022, -0.002), 0.0012), k=0.0006)  # knife facets
    # the flag: a little wooden board nailed to the pole, red-white-red, "S.M." carved in the white
    fg = m.piece("flag", color=WHITE, gloss=105, lumps=0.0006, lump_freq=30, dents=8, dent_size=0.01, dent_depth=0.0008,
                 mottle=0.06, res=0.0011, decimate=2800)
    fo = np.array([0.0, 0.33, 0.0])
    FW = 0.095
    outline = closed_curve([(0.004, -0.029), (0.048, -0.0305), (0.092, -0.027), (FW, 0.0), (0.092, 0.028), (0.048, 0.0305), (0.004, 0.029)], 3)
    fg.add(Pillow(outline, 0.0034, 0.0022, 0.004, o=fo, u=(1, 0, 0), v=(0, 1, 0), offset=lambda p2: 0.0028 * np.sin(p2[:, 0] / FW * np.pi)))
    fg.paint(Func(lambda P: 0.0115 - np.abs(P[:, 1] - fo[1]), (-1, -1, -1), (1, 1, 1)), RED, gloss=115, feather=0.0008)

    def fz(x):
        return fo[2] + 0.0035 + 0.0028 * np.sin(np.clip(np.asarray(x) - fo[0], 0, FW) / FW * np.pi)
    for sgn in (1, -1):
        xs = np.linspace(0.008, 0.09, 7)
        fg.sub(Tube(np.column_stack([xs, np.full(7, fo[1] + sgn * 0.0115), fz(xs)]), 0.0006), k=0.0003)
    st, _ = text_strokes("S.M.", 0.8)
    fg_letters = []
    for pts in strokes_3d(st, fo + (0.052, -0.0078, 0.0), (-1, 0, 0), (0, 1, 0), 0.0158):
        q = np.array(pts, float)
        q[:, 2] = fz(q[:, 0])
        fg.sub(Tube(q, 0.0007), k=0.0004, color="#a07a50")
        fg_letters.append(q)
    for y in (-0.02, 0.02):
        fg.add(Sphere(fo + (0.0085, y, 0.0035), 0.0017), k=0.0006, color="#5a5550", gloss=150)  # nail heads
    fg.paint(blotch_prim(70, 0.62, seed=9), "#b08a5e", gloss=40, feather=0.002)
    grime(fg, "#7a5a40", r=0.003, thresh=0.16, noise=0.1, seed=4, feather=0.06)
    for q in fg_letters:
        fg.paint(Tube(q, 0.00085), "#b8875a", gloss=40, feather=0.0002)

    # a scrap of pot line tied round the float's waist, the loose end trailing on the table
    rp = m.piece("line", color=ROPE, gloss=30, lumps=0.0005, mottle=0.08, res=0.0012, decimate=2200)
    ring = [(np.sin(a) * 0.0415, 0.016 + 0.0015 * np.sin(a * 2), np.cos(a) * 0.0415) for a in np.linspace(0, TAU, 17)]
    rope(rp, ring, 0.0032, groove=CP["rope_dk"])
    knot = np.array([0.03, 0.017, 0.031])
    rp.add(Ellipsoid(knot, (0.007, 0.0065, 0.006), rot=(0, -45, 20)), k=0.002)
    tail = [knot, knot + (0.016, -0.008, 0.014), knot + (0.03, -0.0135, 0.02), knot + (0.048, -0.0135, 0.012), knot + (0.06, -0.0135, 0.022)]
    rope(rp, tail, 0.003, groove=CP["rope_dk"])
    end = np.array(tail[-1])
    for i in range(5):
        a = -0.6 + i * 0.3
        rp.add(Capsule(end, end + (np.cos(a) * 0.009, -0.0004, np.sin(a) * 0.009 + 0.004), 0.0011, 0.0007), k=0.001)
    return m


# ==============================================================================================================
# Gran's chart — a rolled sea chart tied with twine; the loose end has slipped open on the table: an inked coast,
# a dotted course and three red X's


def gran_chart():
    m = TModel("gran_chart", res=0.0016)
    PAPER, AGED, INK, RED, TWINE = "#eadcb4", "#c9a66b", "#2e3446", "#c7352c", "#b99a63"
    rc = np.array([0, 0.0245, -0.03])
    R, HL = 0.0235, 0.15
    ro = m.piece("roll", color=PAPER, gloss=45, lumps=0.0008, lump_freq=20, dents=12, dent_size=0.016, dent_depth=0.001,
                 mottle=0.08, decimate=3200)
    ro.add(Cylinder(rc, R, HL, rot=(0, 0, 90), round=0.0035).lumpy(0.0006, 30, 3))
    for sx in (1, -1):   # rolled-up ends: a spiral pressed into each end
        ph = np.linspace(0, 4.2 * TAU, 90)
        rr = np.linspace(0.003, R - 0.002, 90)
        pts = np.column_stack([np.full(90, sx * (HL + 0.0003)), rc[1] + rr * np.cos(ph), rc[2] + rr * np.sin(ph)])
        ro.sub(Tube(pts, 0.0007), k=0.0004, color="#9c8257")
        ro.sub(Sphere((sx * (HL + 0.003), rc[1], rc[2]), 0.0045), k=0.002, color="#8a7048")
    ro.paint(blotch_prim(18, 0.3, seed=5), AGED, feather=0.006)
    ro.paint(Func(lambda P: HL - 0.006 - np.abs(P[:, 0]), (-1, -1, -1), (1, 1, 1)), shade(AGED, 0.9), feather=0.008)
    ro.paint(blotch_prim(60, 0.5, seed=8), "#b78f55", feather=0.002)
    # the outer sheet, slipped open: flat on the table in front of the roll, its front edge curling back up
    X0, X1, Z1 = -0.142, 0.025, 0.094
    sh = m.piece("sheet", color=PAPER, gloss=45, lumps=0.0003, lump_freq=40, dents=8, dent_size=0.014, dent_depth=0.0005,
                 mottle=0.06, res=0.0012, decimate=4000)

    def hs(x, z):
        return 0.0016 + 0.0011 * np.sin(x * 70 + 1.0) * np.clip(z / 0.06, 0, 1) + 0.0007 * np.sin(z * 80)

    def outl(x, z):
        ragged = 0.0015 * np.sin(z * 400) + 0.001 * np.sin(z * 900 + 2)
        return np.maximum(np.maximum(X0 - x, x - (X1 + ragged)), np.maximum(-0.035 - z, z - Z1))

    from catch_beach import HeightShell
    sh.add(HeightShell(hs, outl, 0.0011, (X0 - 0.01, -0.01, -0.04), (X1 + 0.01, 0.02, Z1 + 0.01)))
    curl = [(X0, 0.0046, Z1 + 0.001), (X0 * 0.5 + X1 * 0.5, 0.005, Z1 + 0.0015), (X1 - 0.002, 0.0044, Z1 + 0.0005)]
    sh.add(Tube(np.array(curl), 0.0042, samples=3), k=0.004)
    sh.sub(Tube(np.array(curl) + (0, 0.0005, 0.001), 0.0028, samples=3), k=0.002)
    sh.paint(blotch_prim(20, 0.35, seed=11), AGED, feather=0.006)
    sh.paint(Func(lambda P: np.minimum(P[:, 0] - X0 - 0.006, X1 - 0.006 - P[:, 0]), (-1, -1, -1), (1, 1, 1)),
             shade(AGED, 0.92), feather=0.006)
    # ink: pressed threads of dark clay — the coast, hatched land, an island, a dotted course; three red X's
    ink = m.piece("ink", color=INK, gloss=90, lumps=0.0, mottle=0.04, res=0.0007, decimate=2200, ao=False)
    y0 = 0.0028

    def on_sheet(pts):
        pts = np.asarray(pts, float)
        return np.column_stack([pts[:, 0], hs(pts[:, 0], pts[:, 1]) + 0.0011, pts[:, 1]])

    coast = smooth_curve(np.array([(-0.143, 0.072), (-0.124, 0.06), (-0.114, 0.044), (-0.097, 0.038), (-0.084, 0.048), (-0.07, 0.034),
                                   (-0.052, 0.029), (-0.043, 0.016), (-0.026, 0.01), (-0.012, -0.004)]), 4)
    coast = coast + np.column_stack([np.zeros(len(coast)), 0.0012 * np.sin(np.arange(len(coast)) * 1.9)])
    ink.add(Tube(on_sheet(coast), 0.001))
    land = np.vstack([coast, [(-0.012, -0.04), (-0.15, -0.04), (-0.15, 0.072)]])
    sh.paint(Func(lambda P: poly_sdf(np.column_stack([P[:, 0], P[:, 2]]), land) + 0.0015 * fbm(P * 200, 2, 6), (-1, -1, -1), (1, 1, 1)),
             "#d8c48a", feather=0.0015)
    for i in range(1, len(coast) - 1, 2):    # hatching on the land side
        t = _n(coast[i + 1] - coast[i - 1])
        nl = np.array([t[1], -t[0]])
        a = coast[i] + nl * 0.002
        ink.add(Capsule(*on_sheet([a, a + nl * 0.0055 + t * 0.001]), 0.0005), k=0.0003)
    isl = np.array([(-0.04, 0.084), (-0.032, 0.089), (-0.023, 0.085), (-0.026, 0.078), (-0.036, 0.077)])
    sh.paint(spots_prim([(-0.0315, 0.0026, 0.083)], 0.006), "#d8c48a", feather=0.0015)
    ink.add(Tube(on_sheet(closed_curve(isl, 3).tolist() + [closed_curve(isl, 3)[0].tolist()]), 0.0007))
    Xs = [(-0.12, 0.082), (-0.064, 0.062), (0.0, 0.042)]
    route = [(-0.097, 0.043)] + Xs
    dash = []
    for a, b in zip(route[:-1], route[1:]):
        a, b = np.array(a), np.array(b)
        n = int(np.linalg.norm(b - a) / 0.0055)
        for i in range(1, n - 1):
            p = a + (b - a) * (i / n)
            q = a + (b - a) * ((i + 0.45) / n)
            dash.append((p, q))
    for p, q in dash:
        ink.add(Capsule(*on_sheet([p, q]), 0.0007), k=0.0002)
    # a little compass star in the corner
    cs = np.array([0.008, 0.079])
    for i in range(4):
        a = i / 4 * TAU
        d = np.array([np.sin(a), np.cos(a)])
        ink.add(Capsule(*on_sheet([cs, cs + d * 0.009]), 0.0006, 0.0003), k=0.0003)
    ink.add(Tube(on_sheet([cs + np.array([np.cos(a), np.sin(a)]) * 0.0045 for a in np.linspace(0, TAU, 13)]), 0.0004), k=0.0002)
    rx = m.piece("crosses", color=RED, gloss=120, lumps=0.0, mottle=0.04, res=0.0007, decimate=800, ao=False, merge="ink")
    rng = np.random.default_rng(4)
    for c in Xs:
        c = np.array(c)
        s = 0.0088
        a0 = rng.uniform(-0.2, 0.2)
        for a in (a0 + np.pi / 4, a0 - np.pi / 4):
            d = np.array([np.cos(a), np.sin(a)]) * s
            rx.add(Capsule(*on_sheet([c - d, c + d]), 0.0017, 0.0013), k=0.0004)
    # twine: two wraps round the roll, a knot on top and two loose ends trailing on the table
    tw = m.piece("twine", color=TWINE, gloss=30, lumps=0.0004, mottle=0.08, res=0.0011, decimate=1400)
    xt = 0.072
    for dx in (-0.0035, 0.0035):
        tw.add(Torus((xt + dx, rc[1], rc[2]), R + 0.0012, 0.0016, rot=(0, 0, 90)), k=0.001)
    knot = np.array([xt, rc[1] + R * 0.75, rc[2] + R * 0.72])
    tw.add(Ellipsoid(knot, (0.0055, 0.0045, 0.0045)), k=0.0015)
    for loop in (-1, 1):
        lp = [knot, knot + (loop * 0.008, 0.004, 0.004), knot + (loop * 0.014, 0.0, 0.006), knot + (loop * 0.007, -0.002, 0.004)]
        tw.add(Tube(np.array(lp), 0.0014, samples=4), k=0.001)
    for end in ([knot, knot + (0.004, -0.012, 0.012), (xt + 0.006, 0.0016, rc[2] + 0.042), (xt + 0.014, 0.0016, rc[2] + 0.062)],
                [knot, knot + (0.012, -0.01, 0.01), (xt + 0.024, 0.0016, rc[2] + 0.034), (xt + 0.04, 0.0016, rc[2] + 0.04)]):
        rope(tw, end, 0.0015, groove="#8d7449")
    return m


# ==============================================================================================================
# Gran's sou'wester badge — a little brass puffin with enamel touches (white face and belly, black back, orange
# beak and feet), propped on its pin on a scrap of yellow oilskin


def gran_badge():
    m = TModel("gran_badge", res=0.0008)
    BR = "#c39236"
    WHITE, BLACK, ORANGE, YEL, GREY = "#f2ece0", "#17171b", "#e8742a", "#f2c230", "#9aa0a6"
    lean = -20
    base = np.array([0.004, 0.0042, 0.006])

    def B(p):
        """Badge-local -> world: stand on the swatch, lean back."""
        return Posed(p, (lean, 0, 0), t=base)

    bd = m.piece("badge", color=BR, gloss=G_METAL, lumps=0.00025, lump_freq=60, dents=6, dent_size=0.006, dent_depth=0.0003,
                 mottle=0.04, decimate=5200)
    shapes = [
        Ellipsoid((-0.004, 0.031, 0), (0.0195, 0.025, 0.0055), rot=(0, 0, -14)),     # body
        Ellipsoid((0.006, 0.058, 0), (0.0155, 0.0148, 0.006)),                       # head
        Ellipsoid((-0.019, 0.013, 0), (0.008, 0.006, 0.0035), rot=(0, 0, 35)),       # tail
    ]
    for i, sp in enumerate(shapes):
        bd.add(B(sp), k=0.0 if i == 0 else 0.004)
    beak = closed_curve([(0.0, -0.0095), (0.012, -0.007), (0.0215, -0.0025), (0.0225, 0.0005), (0.012, 0.0055), (0.0, 0.0095)], 3)
    bd.add(B(Pillow(beak, 0.0042, 0.0016, 0.004, o=(0.0175, 0.056, 0.0), u=(1, 0, 0), v=(0, 1, 0))), k=0.003)
    for sx in (-1, 1):   # feet
        f0 = np.array([0.002 + sx * 0.004, 0.006, 0])
        bd.add(B(Capsule(f0, f0 + (0.012, -0.0045, 0.0), 0.0024, 0.0018)), k=0.002)
    bd.inter(B(HalfSpace((0, 0, -0.0015), (0, 0, -1))), k=0.0008)                    # flat back
    bd.inter(B(HalfSpace((0, 0.0005, 0), (0, -1, 0))), k=0.0008)
    # relief: wing pressed on, a scored wing outline and feather ticks, eye ring, beak grooves
    bd.add(B(Ellipsoid((-0.008, 0.033, 0.0042), (0.0105, 0.0175, 0.0028), rot=(0, 0, -20))), k=0.0015)
    for t in np.linspace(-0.6, 0.6, 4):
        a = np.array([-0.012 + t * 0.006, 0.026 + t * 0.012, 0.0068])
        bd.sub(B(Capsule(a, a + (0.008, -0.006, -0.0004), 0.0005)), k=0.0003)
    eye = np.array([0.0085, 0.0615, 0.0058])
    bd.add(B(Torus(eye, 0.0028, 0.0007, rot=(90, 0, 0))), k=0.0004)
    for gx in (0.023, 0.028):
        bd.sub(B(Capsule((gx, 0.0505, 0.0045), (gx - 0.0012, 0.0615, 0.0045), 0.00045)), k=0.0003)
    bd.sub(B(Tube([(0.0185, 0.0495, 0.0042), (0.03, 0.054, 0.0038), (0.0388, 0.0565, 0.0026)], 0.0005, samples=3)), k=0.0003)  # gape
    bd.add(B(Capsule((-0.008, 0.03, -0.0032), (0.01, 0.03, -0.0032), 0.0012)), k=0.0006)                  # pin bar on the back
    brass_finish(bd, base=BR, r=0.0025, tarnish=0.08, wear=0.28, verd=0.22, light="#e8c070", noise=0.02)
    # enamel cells (glossy), leaving brass lines between them
    head_c, body_c = np.array([0.006, 0.058, 0]), np.array([-0.004, 0.031, 0])
    bd.paint(B(Func(lambda P: np.maximum((np.linalg.norm((P - head_c) / (0.0128, 0.0122, 1), axis=1) - 1.0) * 0.01, 0.0035 - P[:, 2]),
                    head_c - 0.03, head_c + 0.03)), BLACK, gloss=70, feather=0.0005)
    bd.paint(B(Ellipsoid((0.0092, 0.0558, 0.006), (0.0098, 0.0086, 0.0048))), WHITE, gloss=230, feather=0.0005)       # face
    bd.paint(B(Func(lambda P: np.maximum((np.linalg.norm((P - body_c - (0.0055, -0.002, 0)) / (0.0118, 0.0195, 1), axis=1) - 1.0) * 0.01,
                                         0.003 - P[:, 2]), body_c - 0.04, body_c + 0.04)), WHITE, gloss=230, feather=0.0005)
    bd.paint(B(Func(lambda P: np.maximum((np.linalg.norm((P - body_c - (-0.008, 0.002, 0)) / (0.0118, 0.021, 1), axis=1) - 1.0) * 0.01,
                                         0.003 - P[:, 2]), body_c - 0.04, body_c + 0.04)), BLACK, gloss=70, feather=0.0005)
    bd.paint(B(Pillow(beak * 0.86, 0.006, 0.006, 0.004, o=(0.019, 0.056, 0.0), u=(1, 0, 0), v=(0, 1, 0))), ORANGE, gloss=235, feather=0.0004)
    bd.paint(B(Capsule((0.019, 0.0485, 0.004), (0.0195, 0.0635, 0.004), 0.0017)), GREY, gloss=230, feather=0.0004)
    bd.paint(B(Capsule((0.0255, 0.0505, 0.004), (0.0245, 0.0605, 0.004), 0.0014)), YEL, gloss=230, feather=0.0004)
    for sx in (-1, 1):
        f0 = np.array([0.002 + sx * 0.004, 0.006, 0])
        bd.paint(B(Capsule(f0 + (0.002, 0, 0.002), f0 + (0.012, -0.0045, 0.002), 0.0016)), ORANGE, gloss=235, feather=0.0004)
    bd.paint(B(Sphere(eye, 0.0017)), BLACK, gloss=250, feather=0.0003)
    bd.paint(B(Sphere(eye + (0.0006, 0.0006, 0.0006), 0.0006)), "#ffffff", gloss=255, feather=0.0002)
    # the pin: a wire from the back bar down to the table, propping the badge up like an easel
    pn = m.piece("pin", color="#b9b2a0", gloss=200, lumps=0.0, mottle=0.03, res=0.0006, decimate=500)
    top = pose_point((0.001, 0.03, -0.0042), (lean, 0, 0), base)
    pn.add(Capsule(top, (0.001, 0.0048, top[2] - 0.016), 0.0009))
    pn.add(Sphere(top, 0.0018), k=0.0006)
    # the swatch of yellow oilskin, one corner folded over, a stitched hem
    sw = m.piece("oilskin", color="#e3ad2a", gloss=165, lumps=0.0004, lump_freq=40, dents=8, dent_size=0.012, dent_depth=0.0005,
                 mottle=0.06, res=0.0011, decimate=2600)
    wv = lambda p2: 0.0012 * np.sin(p2[:, 0] * 90 + 1.0) + 0.0009 * np.sin(p2[:, 1] * 120)
    swl = closed_curve([(-0.05, -0.045), (0.02, -0.048), (0.052, -0.04), (0.054, 0.02), (0.048, 0.046), (-0.03, 0.045), (-0.053, 0.03)], 3)
    sw.add(Pillow(swl, 0.0016, 0.0012, 0.004, o=(0, 0.0024, 0.0), u=(1, 0, 0), v=(0, 0, -1), offset=wv))
    fold = closed_curve([(0.0, 0.0), (0.03, 0.0), (0.0, 0.026)], 2)
    sw.add(Pillow(fold, 0.0014, 0.0011, 0.003, o=(-0.051, 0.0052, 0.044), u=(1, 0, 0.08), v=(0.1, 0.04, -1)), k=0.0015)
    for i, (a, b) in enumerate((((-0.047, 0.041), (0.045, 0.042)), ((0.05, 0.036), (0.05, -0.036)))):
        a, b = np.array(a), np.array(b)
        for t in np.linspace(0.04, 0.96, 18):
            p = a + (b - a) * t
            q = a + (b - a) * (t + 0.022)
            sw.sub(Capsule((p[0], 0.0042, -p[1]), (q[0], 0.0042, -q[1]), 0.0006), k=0.0003, color="#a87b14")
    sw.paint(blotch_prim(30, 0.3, seed=4), "#f0c446", gloss=190, feather=0.004)
    grime(sw, "#9a7414", r=0.003, thresh=0.06, noise=0.1, seed=6, feather=0.06)
    return m


def pose_point(p, rot, t):
    return euler(rot) @ np.asarray(p, float) + np.asarray(t, float)


# ==============================================================================================================
# flask of chowder — a dented old tin flask with a paper label, the cork wedged in crooked and steam curling out


def chowder_flask():
    m = TModel("chowder_flask", res=0.0016)
    TIN, TIN_DK, TIN_LT, LABEL, INK, CORK = "#b3b7ba", "#62666b", "#e4e7e8", "#efe2bf", "#7a2f26", "#b88a55"
    rng = np.random.default_rng(6)
    DENTS = [(0.8, 0.026, 0.02, 0.004), (-1.0, 0.106, 0.016, 0.003), (2.4, 0.07, 0.024, 0.0045)]
    fk = m.piece("flask", color=TIN, gloss=175, lumps=0.0008, lump_freq=20, dents=12, dent_size=0.016, dent_depth=0.0012,
                 mottle=0.05, decimate=4800)
    prof = [(0.0, 0.0), (0.036, 0.0), (0.0395, 0.004), (0.0395, 0.124), (0.036, 0.138), (0.024, 0.15), (0.0165, 0.156),
            (0.0165, 0.168), (0.019, 0.171), (0.019, 0.177), (0.0, 0.177)]
    fk.add(Revolve(prof, round=0.0015))
    fk.sub(Cylinder((0, 0.177, 0), 0.0125, 0.012, round=0.002), k=0.0015, color="#2b2a2a")   # the open mouth
    for y, r in ((0.006, 0.039), (0.12, 0.0398), (0.172, 0.0192)):
        fk.add(Torus((0, y, 0), r, 0.0022), k=0.0012)                                         # rolled seams
    fk.add(Capsule((-0.0395, 0.008, 0.0), (-0.0395, 0.118, 0.0), 0.0016), k=0.001)            # soldered side seam
    # dents: a big knock on the front, a couple of smaller ones
    for a, y, R0, dep in DENTS + [(0.3, 0.138, 0.012, 0.002), (-0.45, 0.022, 0.013, 0.0025)]:
        n = np.array([np.sin(a), 0, np.cos(a)])
        fk.sub(Sphere(n * (0.0395 + R0 - dep) + (0, y, 0), R0), k=0.004)
    # two lugs at the shoulder for a strap
    for sx in (1, -1):
        fk.add(Torus((sx * 0.034, 0.133, 0), 0.0055, 0.0018, rot=(90, 0, 0)), k=0.0012)
    metal(fk, TIN_DK, TIN_LT, r=0.005, tarnish=0.05, wear=0.12, noise=0.02, dark_gloss=110, light_gloss=230)
    fk.paint(blotch_prim(45, 0.45, seed=3, region=Func(lambda P: 0.03 - P[:, 1], (-1, -1, -1), (1, 1, 1))), CP["rust"], gloss=40, feather=0.003)
    # paper label wrapped round the front, "CHOWDER" lettered by hand, a little fish
    lb = m.piece("label", color=LABEL, gloss=40, lumps=0.0003, lump_freq=40, mottle=0.07, res=0.0009, decimate=1800)
    lab = Func(lambda P: np.maximum(np.maximum(np.abs(np.hypot(P[:, 0], P[:, 2]) - 0.0402) - 0.0007, np.abs(P[:, 1] - 0.068) - 0.022),
                                    -P[:, 2] - 0.012 + 0.0 * P[:, 0]), (-0.05, 0.04, -0.05), (0.05, 0.095, 0.05))
    lb.add(lab)
    lb.paint(blotch_prim(30, 0.35, seed=7), "#d9c08a", feather=0.004)
    let = m.piece("letters", color=INK, gloss=90, lumps=0.0, mottle=0.03, res=0.0006, decimate=1600, ao=False)
    st, wtot = text_strokes("CHOWDER", 0.82)
    size = 0.0108
    for s in st:
        dense = [s[0]]
        for i in range(1, len(s)):
            for t in np.linspace(0, 1, 4)[1:]:
                dense.append(tuple(lerp(s[i - 1], s[i], t)))
        P3 = []
        for u, v in dense:
            phi = -(u - wtot / 2) * size / 0.041   # text runs toward -x: left-to-right seen from the front
            y = 0.069 + v * size
            P3.append((np.sin(phi) * 0.0412, y, np.cos(phi) * 0.0412))
        P3 = wobble(P3, 0.00015, len(P3))
        if len(P3) == 1:
            P3 = np.vstack([P3, P3 + (0, 0.001, 0)])
        let.add(Tube(P3, 0.0008), k=0.0002)
    # a little fish doodle under the word
    fish = [(-0.013, 0.058), (-0.006, 0.0615), (0.004, 0.06), (0.009, 0.0565), (0.004, 0.053), (-0.006, 0.0518), (-0.013, 0.055),
            (-0.018, 0.0595), (-0.018, 0.051), (-0.013, 0.055)]
    let.add(Tube(np.array([(np.sin(-x / 0.041) * 0.0412, y, np.cos(-x / 0.041) * 0.0412) for x, y in fish]), 0.0006, samples=3), k=0.0002)
    let.add(Sphere((np.sin(-0.004 / 0.041) * 0.0414, 0.0575, np.cos(-0.004 / 0.041) * 0.0414), 0.0009), k=0.0002)
    # cork wedged in crooked
    ck = m.piece("cork", color=CORK, gloss=25, lumps=0.0006, lump_freq=40, dents=6, dent_size=0.006, dent_depth=0.0006, mottle=0.12,
                 res=0.0009, decimate=1300)
    ck.add(Cylinder((0, 0.18, 0), 0.0135, 0.0125, round=0.003, rot=(0, 0, 0)))
    ck.add(Cylinder((0, 0.192, 0), 0.0148, 0.0035, round=0.002), k=0.002)
    pose_piece(ck, (14, 0, -22), t=(0.006, 0.004, 0.0), pivot=(0, 0.168, 0))
    ck.paint(blotch_prim(140, 0.35, seed=4), "#8f6638", feather=0.0015)
    ck.paint(blotch_prim(300, 0.55, seed=5), "#d5ad79", feather=0.001)
    # steam: a curl of teased cotton rising from the gap
    sm = m.piece("steam", color="#f4f1ea", gloss=0, mat=2, lumps=0.0024, lump_freq=60, mottle=0.03, res=0.0015, ao=False, decimate=1900)
    curve = np.array([(-0.012, 0.181, 0.004), (-0.021, 0.197, 0.006), (-0.016, 0.214, 0.004), (-0.001, 0.225, 0.0), (0.009, 0.24, -0.002),
                      (0.003, 0.256, -0.002), (-0.01, 0.265, 0.0), (-0.016, 0.278, 0.002), (-0.009, 0.29, 0.002), (0.001, 0.291, 0.0),
                      (0.004, 0.284, 0.0)])
    rads = [0.0042, 0.006, 0.0074, 0.0084, 0.0086, 0.0082, 0.0074, 0.0064, 0.0052, 0.0041, 0.003]
    sm.add(Tube(curve, rads, samples=5))
    for i, p in enumerate(smooth_curve(curve[:-2], 2)[1::2]):
        sm.add(Sphere(p + rng.normal(0, 0.002, 3), 0.005 + 0.0018 * np.sin(i * 1.7)), k=0.004)
    wisp = np.array([(-0.004, 0.186, -0.007), (0.009, 0.199, -0.009), (0.013, 0.213, -0.007), (0.006, 0.224, -0.005), (0.004, 0.231, -0.004)])
    sm.add(Tube(wisp, [0.0028, 0.0042, 0.0044, 0.0034, 0.0022], samples=5), k=0.003)
    return m


# ==============================================================================================================
# paper lantern — a round cream paper lantern with a red band, ribbed by its wire hoops, dark wooden rims and a little
# wire bail; the paper glows (matClass 1), socket `light` at its centre


def paper_lantern():
    m = TModel("paper_lantern", res=0.0026)
    PAPER, RIBC, RED, GOLD, RIM = "#f2e1b8", "#d9c08e", "#cc3a2c", "#e0b24a", "#3a2a24"
    c = np.array([0, 0.128, 0])
    rx, ry = 0.118, 0.106
    ys = np.linspace(c[1] - 0.088, c[1] + 0.088, 13)
    yband = (c[1] - 0.0247, c[1] + 0.0233)   # the band edges sit in two rib grooves... roughly: cut between ribs

    def paper(name, y0, y1, col, rib_col, dec):
        pa = m.piece(name, color=col, gloss=60, mat=1, lumps=0.0012, lump_freq=14, dents=6, dent_size=0.03, dent_depth=0.0015,
                     mottle=0.04, ao=False, decimate=dec, merge="paper", seed=31)
        pa.add(Ellipsoid(c, (rx, ry, rx)))
        pa.inter(Box(c, (0.2, 0.093, 0.2)), k=0.008)
        pa.inter(HalfSpace((0, y0, 0), (0, -1, 0)), k=0.0)
        pa.inter(HalfSpace((0, y1, 0), (0, 1, 0)), k=0.0)
        for y in ys:
            r = rx * np.sqrt(max(1 - ((y - c[1]) / ry) ** 2, 0.0))
            pa.sub(Torus((0, y, 0), r + 0.0012, 0.0021), k=0.0028)
        for i in range(16):   # vertical creases where the paper panels meet
            a = i / 16 * TAU
            d = np.array([np.cos(a), 0, np.sin(a)])
            pts = [c + d * rx * np.sqrt(max(1 - (t / ry) ** 2, 0)) * 1.004 + (0, t, 0) for t in np.linspace(-0.088, 0.088, 9)]
            pa.sub(Tube(np.array(pts), 0.0009, samples=3), k=0.0008)
        pa.paint(cavity_prim(pa, 0.004, 0.06, False, noise=0.02, seed=3), rib_col, feather=0.05)
        return pa
    top = paper("paper_top", yband[1], 1.0, PAPER, RIBC, 3000)
    top.paint(Func(lambda P: P[:, 1] - c[1] - 0.075, (-1, -1, -1), (1, 1, 1)), PAPER, feather=0.001)
    top.paint(Func(lambda P: c[1] + 0.075 - P[:, 1], (-1, -1, -1), (1, 1, 1)), "#ead2a2", feather=0.008)
    paper("paper_band", yband[0], yband[1], RED, "#a82a22", 2200)
    bot = paper("paper_bottom", -1.0, yband[0], PAPER, RIBC, 3000)
    bot.paint(Func(lambda P: P[:, 1] - c[1] + 0.075, (-1, -1, -1), (1, 1, 1)), "#ead2a2", feather=0.008)
    m.socket("light", None, tuple(c))
    # dark wooden rims top and bottom, the bottom one is the foot
    rm = m.piece("rims", color=RIM, gloss=150, lumps=0.0006, lump_freq=20, dents=6, dent_size=0.012, dent_depth=0.0008, mottle=0.06,
                 res=0.0018, decimate=2200)
    yb, yt = c[1] - 0.093, c[1] + 0.093
    rm.add(Cylinder((0, yb - 0.0055, 0), 0.056, 0.0075, round=0.0035))
    rm.add(Torus((0, yb + 0.002, 0), 0.054, 0.0035), k=0.002)
    rm.add(Cylinder((0, yt + 0.004, 0), 0.05, 0.0065, round=0.003))
    rm.add(Torus((0, yt - 0.002, 0), 0.048, 0.003), k=0.002)
    rm.sub(Cylinder((0, yt + 0.008, 0), 0.04, 0.005, round=0.002), k=0.002)
    rm.paint(blotch_prim(40, 0.4, seed=2), "#5a3d2e", feather=0.004)
    metal(rm, None, "#7a5a44", r=0.004, wear=0.12, noise=0.02, light_gloss=200)
    # the wire bail with a little loop to hang it by
    wr = m.piece("bail", color="#3c3a38", gloss=170, lumps=0.0, mottle=0.04, res=0.0012, decimate=1200)
    bl = [(-0.046, yt + 0.006, 0), (-0.044, yt + 0.03, 0), (-0.026, yt + 0.058, 0), (0.0, yt + 0.068, 0), (0.026, yt + 0.058, 0),
          (0.044, yt + 0.03, 0), (0.046, yt + 0.006, 0)]
    wr.add(Tube(np.array(bl), 0.0021, samples=5))
    for sx in (1, -1):
        wr.add(Torus((sx * 0.047, yt + 0.006, 0), 0.0042, 0.0016, rot=(90, 0, 0)), k=0.001)
    wr.add(Torus((0, yt + 0.077, 0), 0.0085, 0.0018, rot=(90, 0, 0)), k=0.001)
    return m


MODELS = {
    "keepsake/gran_marker": gran_marker,
    "keepsake/gran_chart": gran_chart,
    "keepsake/gran_badge": gran_badge,
    "keepsake/chowder_flask": chowder_flask,
    "keepsake/paper_lantern": paper_lantern,
}
