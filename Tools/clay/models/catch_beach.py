"""
Beach finds (Docs/EXPANSION.md §5, beachcombing): cowrie, scallop, sugar_starfish, sea_bean, mermaid_purse,
driftwood_seahorse. Treasures, so the treasure conventions apply: bottom-centred (y = 0 is the resting surface, centred
in x/z), front toward +Z, real sizes (a few centimetres; the seahorse ~17 cm). Small flat things are tilted/curled a
little so they read in the 35-degree/22-degree item icons.
"""
import numpy as np
from clay import *
from kit_catch import *
from catch_treasure_a import TModel
from catch_treasure_b import Pillow, closed_curve, pose_piece, grain_prim, HashedSpheres
from catch_crabs import raycast

TAU = 2 * np.pi


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


# --------------------------------------------------------------------------------------------------------------
# local helpers


class Squash(Prim):
    """Non-uniform scale of a prim about a pivot (s = per-axis factors); distance is conservatively rescaled."""

    def __init__(self, prim, s, pivot=(0, 0, 0)):
        super().__init__()
        self.p, self.s, self.pv = prim, np.asarray(s, float), np.asarray(pivot, float)

    def sdf(self, P):
        return self.p((P - self.pv) / self.s + self.pv) * self.s.min()

    def bounds(self):
        lo, hi = self.p.bounds()
        a, b = (lo - self.pv) * self.s + self.pv, (hi - self.pv) * self.s + self.pv
        return np.minimum(a, b), np.maximum(a, b)


def squash_piece(piece, s, pivot=(0, 0, 0)):
    for op in piece.ops:
        op.prim = Squash(op.prim, s, pivot)
    return piece


class HeightShell(Prim):
    """A thin shell (half-thickness t) over the heightfield y = h(x, z), clipped to the 2D outline sdf o(x, z),
    edge rounded by rd."""

    def __init__(self, h, outline, t, lo, hi, rd=0.0006):
        super().__init__()
        self.h, self.o, self.t, self.rd = h, outline, t, rd
        self.lo, self.hi = np.asarray(lo, float), np.asarray(hi, float)

    def sdf(self, P):
        x, z = P[:, 0], P[:, 2]
        e = 1e-4
        hv = self.h(x, z)
        hx = (self.h(x + e, z) - self.h(x - e, z)) / (2 * e)
        hz = (self.h(x, z + e) - self.h(x, z - e)) / (2 * e)
        g = np.sqrt(1 + hx * hx + hz * hz)
        rd = self.rd
        wy = np.abs(P[:, 1] - hv) / g - (self.t - rd)
        wx = self.o(x, z) + rd
        return np.minimum(np.maximum(wx, wy), 0) + np.sqrt(np.maximum(wx, 0) ** 2 + np.maximum(wy, 0) ** 2) - rd

    def bounds(self):
        return self.lo, self.hi


def facets(piece, origin, dirs, size, depth, rng, tmax=0.2, k=0.0003):
    """Knife facets: shave small flat planes off the surface where rays from `origin` along `dirs` leave the clay."""
    P, N = raycast(piece, origin, dirs, tmax=tmax)
    for p, nrm in zip(P, N):
        nrm = _n(nrm + rng.normal(0, 0.18, 3))
        s = size * rng.uniform(0.7, 1.3)
        hb = s * 1.5
        piece.sub(Box(p + nrm * (hb - depth * rng.uniform(0.6, 1.3)), (s, hb, s * rng.uniform(0.6, 1.0)),
                      rot=look_rot(nrm) @ euler((0, rng.uniform(0, 180), 0))), k=k)
    return P, N


def ellipsoid_points(c, r, n, rng, ymin=-9.0, rot=None):
    """Random points on an ellipsoid surface (c, radii r), optionally only above world height ymin."""
    R = euler(rot)
    out = []
    while len(out) < n:
        d = rng.normal(size=3)
        d /= np.linalg.norm(d)
        p = np.asarray(c, float) + R @ (d * np.asarray(r, float))
        if p[1] >= ymin:
            out.append(p)
    return np.array(out)


# ==============================================================================================================
# cowrie — a glossy porcelain cowrie: cream dome freckled brown, toothed slit underneath, rolled so the slit shows


def cowrie():
    m = TModel("cowrie", res=0.0009)
    CREAM, DOME, SPOT, SPOT2, LIP, SLIT, TOOTH = "#f1e6cd", "#dcc29a", "#6f3f22", "#a2643a", "#c9864c", "#3a2018", "#f7efe0"
    sh = m.piece("shell", color=CREAM, gloss=238, lumps=0.0002, lump_freq=60, dents=7, dent_size=0.009, dent_depth=0.00035,
                 mottle=0.035, decimate=8800)
    c = np.array([0, 0.011, 0])
    rad = (0.035, 0.024, 0.0235)
    sh.add(Ellipsoid(c, rad))
    sh.add(Ellipsoid(c + (0.004, 0.004, 0), (0.026, 0.021, 0.019)), k=0.008)     # dorsal hump, a touch to the back end
    sh.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.006)                        # flat base, rounded margin
    for sx in (1, -1):                                                            # little beaked ends with canals
        e = np.array([sx * 0.0335, 0.006, 0])
        sh.add(Ellipsoid(e, (0.006, 0.0045, 0.0062)), k=0.004)
        sh.sub(Capsule(e + (sx * 0.006, -0.002, 0), e + (sx * 0.006, 0.004, 0), 0.0016), k=0.0008, color=SLIT)
    # the aperture: a long narrow S-curved slit along the base, both lips toothed
    xs = np.linspace(-0.036, 0.036, 15)
    zs = 0.0022 * np.sin(xs / 0.036 * np.pi * 0.9)
    slit = [np.column_stack([xs, np.full(len(xs), y), zs]) for y in (-0.001, 0.0025, 0.0055)]
    for i, pts in enumerate(slit):
        sh.sub(Tube(pts, 0.0011 - i * 0.0002, samples=3), k=0.0006, color=SLIT if i else None)
    teeth = []
    for side in (1, -1):
        for x in np.linspace(-0.027, 0.027, 15):
            z0 = 0.0022 * np.sin(x / 0.036 * np.pi * 0.9)
            ln = 0.0058 * (1 - 0.35 * (abs(x) / 0.027) ** 2)
            a = np.array([x, 0.0002, z0 + side * 0.0013])
            b = np.array([x + 0.0005 * side, 0.0007, z0 + side * (0.0013 + ln)])
            sh.add(Capsule(a, b, 0.00085, 0.0005), k=0.0004)
            teeth.append((a, b))
    # colour: cream base and margins, tan-washed dome, freckles, an orange-brown lip zone with white teeth
    sh.paint(Func(lambda P: 0.012 - P[:, 1], (-1, -1, -1), (1, 1, 1)), DOME, feather=0.006)
    rng = np.random.default_rng(4)
    C = ellipsoid_points(c, rad, 46, rng, ymin=0.007)
    sh.paint(spots_prim(C, rng.uniform(0.0022, 0.0038, len(C))), SPOT2, feather=0.0009)
    sh.paint(spots_prim(C, rng.uniform(0.0011, 0.0019, len(C))), SPOT, feather=0.0007)
    C2 = ellipsoid_points(c, rad, 40, rng, ymin=0.009)
    sh.paint(spots_prim(C2, rng.uniform(0.0012, 0.0022, len(C2))), SPOT, feather=0.0006)
    C3 = ellipsoid_points(c, (0.036, 0.012, 0.024), 26, rng)                       # small dark freckles on the margins
    C3[:, 1] = rng.uniform(0.002, 0.008, len(C3))
    sh.paint(spots_prim(C3, rng.uniform(0.0007, 0.0012, len(C3))), SPOT, feather=0.0005)
    xs2 = np.linspace(-0.026, 0.026, 9)
    sh.paint(Tube(np.column_stack([xs2, c[1] + 0.0255 - 0.004 * (xs2 / 0.026) ** 2, 0.002 * np.sin(xs2 * 120)]), 0.0011, samples=3),
             "#f6eedb", feather=0.0008)                                               # pale mantle line along the top
    sh.paint(Box((0, 0.0, 0), (0.04, 0.0016, 0.0085)), LIP, gloss=225, feather=0.0012)
    for a, b in teeth:
        sh.paint(Capsule(a, b, 0.0011, 0.0008), TOOTH, gloss=240, feather=0.0005)
    for pts in slit:
        sh.paint(Tube(pts, 0.0012, samples=3), SLIT, gloss=180, feather=0.0006)
    # rolled onto its side a little so the toothed slit faces the viewer
    pose_piece(sh, (-28, -8, 0))
    return m


# ==============================================================================================================
# scallop — a ribbed coral-pink fan with ears at the hinge, leaning back so the fan reads (hinge to the front)


def scallop():
    m = TModel("scallop", res=0.0008)
    PINK, ROSE, CREST, EAR, INSIDE, HINGE = "#ee8b79", "#cf6458", "#f7b6a3", "#f19c88", "#f7ded3", "#b85a50"
    R = 0.054
    NR = 46.5   # rib frequency in radians^-1 (about 17 ribs over the fan)
    TH = np.radians(63)

    def theta(x, z):
        return np.arctan2(x, -z)

    def h(x, z):
        r = np.hypot(x, z)
        s = np.clip(r / R, 0, 1.2)
        th = theta(x, z)
        mask = np.clip((TH + 0.05 - np.abs(th)) / 0.3, 0, 1)
        mask = mask * mask * (3 - 2 * mask)
        dome = 0.025 * np.clip(s, 0, 1) ** 0.55 * np.clip(1.06 - s, 0, None) ** 0.6 * np.cos(np.clip(th, -1.4, 1.4) * 0.62) ** 0.7
        ribs = 0.0019 * np.clip((s - 0.1) / 0.45, 0, 1) * np.cos(th * NR)
        grow = 0.00022 * np.sin(r / 0.0034 * TAU)
        ear = 0.0012 + 0.0004 * np.cos(x / 0.0025 * TAU) * np.clip(-z / 0.004, 0, 1)
        return (dome + ribs + grow) * mask + ear * (1 - mask)

    ths = np.linspace(-TH, TH, 220)
    rr = R * (1 + 0.018 * np.cos(ths * NR))
    body_poly = np.vstack([[(0.0, 0.0025)], np.column_stack([rr * np.sin(ths), -rr * np.cos(ths)])])
    ear_r = np.array([(0.003, 0.0012), (0.0225, 0.0012), (0.0215, -0.0045), (0.0195, -0.0125), (0.008, -0.0145)])
    ear_l = np.array([(-0.003, 0.0012), (-0.019, 0.0012), (-0.018, -0.006), (-0.0165, -0.011), (-0.007, -0.0135)])

    def outline(x, z):
        p = np.column_stack([x, z])
        return np.minimum(np.minimum(poly_sdf(p, body_poly), poly_sdf(p, ear_r)), poly_sdf(p, ear_l))

    sh = m.piece("shell", color=PINK, gloss=95, lumps=0.00015, lump_freq=50, dents=8, dent_size=0.009, dent_depth=0.0003,
                 mottle=0.05, decimate=8800)
    sh.add(HeightShell(h, outline, 0.0013, (-0.06, -0.006, -0.062), (0.06, 0.03, 0.006), rd=0.0006))
    sh.add(Capsule((-0.017, 0.0008, 0.0006), (0.02, 0.0008, 0.0006), 0.0016), k=0.0012)          # the hinge line
    # colour: rib crests paler, concentric rose growth bands, a deeper rose umbo, pale pearly inside
    rib = Func(lambda P: (0.5 - np.cos(theta(P[:, 0], P[:, 2]) * NR)) * 0.004 + np.maximum(0.012 - np.hypot(P[:, 0], P[:, 2]), 0),
               (-1, -1, -1), (1, 1, 1))
    band = Func(lambda P: (0.3 - np.sin(np.hypot(P[:, 0], P[:, 2]) / 0.0105 * TAU + 0.6 * fbm(P * 90, 2, 3))) * 0.004,
                (-1, -1, -1), (1, 1, 1))
    sh.paint(band, ROSE, feather=0.0012)
    sh.paint(rib, CREST, feather=0.0009)
    sh.paint(Func(lambda P: np.hypot(P[:, 0], P[:, 2]) - 0.011, (-1, -1, -1), (1, 1, 1)), HINGE, feather=0.004)
    sh.paint(Func(lambda P: np.where(np.abs(theta(P[:, 0], P[:, 2])) > TH + 0.02, -0.001, 0.001), (-1, -1, -1), (1, 1, 1)), EAR,
             feather=0.0015)
    sh.paint(Func(lambda P: (P[:, 1] - h(P[:, 0], P[:, 2])) + 0.0002, (-1, -1, -1), (1, 1, 1)), INSIDE, gloss=200, feather=0.0006)
    sh.paint(Func(lambda P: np.maximum(np.abs(P[:, 1] - h(P[:, 0], P[:, 2])) - 0.0004, -outline(P[:, 0], P[:, 2]) - 0.0012),
                  (-1, -1, -1), (1, 1, 1)), shade(ROSE, 0.85), feather=0.0006)                    # a darker rim edge
    # leaning back: hinge down at the front, the fan rising behind like a sunrise
    pose_piece(sh, (36, 0, 0))
    return m


# ==============================================================================================================
# sugar starfish — a dried pale-orange starfish, arms curling up a little, crusted with sugary bumps


def sugar_starfish():
    m = TModel("sugar_starfish", res=0.0011)
    BASE, DEEP, SUGAR, UNDER, MAD = "#e8915a", "#d4733f", "#fae2bd", "#f2c39a", "#f6d79f"
    st = m.piece("star", color=BASE, gloss=70, lumps=0.0006, lump_freq=45, dents=14, dent_size=0.008, dent_depth=0.0006,
                 mottle=0.07, decimate=8400)
    yc, f = 0.012, 0.5
    rng = np.random.default_rng(7)
    st.add(Sphere((0, yc, 0), 0.019))
    curls = [0.012, 0.022, 0.008, 0.026, 0.016]
    arms = []
    for i in range(5):
        a = np.radians(90 + i * 72 + rng.uniform(-5, 5))
        d = np.array([np.cos(a), 0, np.sin(a)])
        sd = np.array([-d[2], 0, d[0]])
        L = 0.068 * rng.uniform(0.94, 1.04)
        bend = rng.uniform(-0.006, 0.006)
        ts = np.array([0.0, 0.3, 0.55, 0.78, 0.92, 1.0])
        pts = []
        for t in ts:
            lift = curls[i] * t ** 2.6
            p = d * L * t + sd * bend * t * t + np.array([0, yc + lift / f, 0])
            pts.append(p)
        rad = [0.0165, 0.0135, 0.0105, 0.0072, 0.005, 0.0036]
        st.add(Tube(np.array(pts), rad, samples=5), k=0.01)
        arms.append((d, sd, L, curls[i], bend))
    squash_piece(st, (1, f, 1), (0, yc, 0))
    # sugary granules: a centre row and two side rows on top of every arm, chunkier marginal plates round the rim
    tops, sides = [], []
    for d, sd, L, cl, bend in arms:
        for t in np.linspace(0.08, 0.93, 11):
            cpt = d * L * t + sd * bend * t * t + np.array([0, yc + cl * t ** 2.6, 0])
            w = 0.0165 * (1 - t) + 0.0036 * t
            for off in ((0.0,) if t > 0.8 else (0.0, -0.5, 0.5)):
                o = cpt + sd * off * w + d * (0.0018 if off else 0.0)
                tops.append((o, (0, 1, 0.0)))
            for s in (1, -1):
                sides.append((cpt + sd * s * w * 0.3, _n(sd * s + np.array([0, 0.35, 0]))))
    for _ in range(18):
        a = rng.uniform(0, TAU)
        r = rng.uniform(0, 0.013)
        tops.append((np.array([np.cos(a) * r, yc, np.sin(a) * r]), (0, 1, 0.0)))
    Pt = np.vstack([raycast(st, o, [dv], tmax=0.05)[0] for o, dv in tops])
    Ps = np.vstack([raycast(st, o, [dv], tmax=0.05)[0] for o, dv in sides])
    Pt = Pt + rng.normal(0, 0.0006, Pt.shape)
    st.add(HashedSpheres(Pt, 0.0021), k=0.0009)
    st.add(HashedSpheres(Ps, 0.0026), k=0.0012)
    # oral grooves underneath
    for d, sd, L, cl, bend in arms:
        pts = [d * L * t + sd * bend * t * t + np.array([0, yc - 0.0085 * (1 - t) - 0.0018 * t + cl * t ** 2.6, 0]) for t in (0.05, 0.4, 0.75)]
        st.sub(Tube(np.array(pts), 0.0018, samples=3), k=0.001)
    st.paint(Func(lambda P: yc - 0.001 - P[:, 1], (-1, -1, -1), (1, 1, 1)), UNDER, feather=0.004)
    st.paint(Sphere((0, yc + 0.009, 0), 0.016), DEEP, feather=0.01)
    st.paint(blotch_prim(55, 0.3, seed=5), DEEP, feather=0.004)
    st.paint(spots_prim(Pt, 0.0012), SUGAR, gloss=200, feather=0.0008)
    st.paint(spots_prim(Ps, 0.0014), mix(SUGAR, BASE, 0.45), gloss=170, feather=0.0009)
    st.paint(blotch_prim(260, 0.72, seed=9), "#fff6e6", gloss=255, feather=0.002)                     # sugar sparkle
    st.paint(Sphere((0.006, yc + 0.0095, -0.005), 0.0032), MAD, feather=0.001)                        # madreporite
    grime(st, "#b8703e", r=0.003, thresh=0.12, noise=0.1, seed=3, feather=0.06)
    return m


# ==============================================================================================================
# sea bean — a glossy dark-brown "sea heart" drift seed with a seam round its rim, propped up a little


def sea_bean():
    m = TModel("sea_bean", res=0.0007)
    BROWN, CHEST, RIM, SCAR = "#55291a", "#7d4426", "#3a1b12", "#a6815a"
    outline = closed_curve([(0, -0.0225), (0.0145, -0.0135), (0.0245, 0.0005), (0.0245, 0.0135), (0.016, 0.0215), (0.0055, 0.0195),
                            (0.0, 0.0145), (-0.0055, 0.0195), (-0.016, 0.0215), (-0.0245, 0.0135), (-0.0245, 0.0005),
                            (-0.0145, -0.0135)], 5)
    u, v = np.array([1.0, 0, 0]), np.array([0, 0, -1.0])
    o = np.array([0, 0.0, 0])
    sb = m.piece("bean", color=BROWN, gloss=210, lumps=0.00025, lump_freq=70, dents=18, dent_size=0.006, dent_depth=0.00035,
                 mottle=0.08, decimate=6000)
    sb.add(Pillow(outline, 0.0088, 0.0034, 0.017, o=o, u=u, v=v))
    rim3 = np.array([o + p[0] * u + p[1] * v for p in np.vstack([outline, outline[:1]])])
    sb.sub(Tube(rim3, 0.0009), k=0.0005, color=RIM)                                    # the seam round the edge
    for sgn in (1, -1):                                                                  # a raised band either side of it
        sb.add(Tube(rim3 * (0.985, 1, 0.985) + (0, sgn * 0.0024, 0), 0.0011), k=0.0012)
    sb.add(Ellipsoid((0, 0, -0.0135), (0.003, 0.0022, 0.0018)), k=0.001, color=SCAR)   # the hilum scar in the notch
    sb.paint(blotch_prim(70, 0.18, seed=3), CHEST, feather=0.003)
    sb.paint(blotch_prim(160, 0.45, seed=6), "#8e5330", gloss=250, feather=0.003)
    sb.paint(Func(lambda P: 0.0004 - np.abs(poly_sdf(np.column_stack([P[:, 0], -P[:, 2]]), outline)) * 0.4 - 0.0, (-1, -1, -1), (1, 1, 1)),
             RIM, feather=0.0008)
    rng = np.random.default_rng(2)
    for _ in range(9):                                                                    # fine drift scratches
        a = rng.uniform(0, TAU)
        p0 = np.array([rng.uniform(-0.012, 0.012), 0, rng.uniform(-0.01, 0.01)])
        dd = np.array([np.cos(a), 0, np.sin(a)]) * rng.uniform(0.004, 0.008)
        for sgn in (1, -1):
            q = p0 + (0, sgn * 0.0089, 0)
            sb.sub(Capsule(q - dd, q + dd, 0.00035), k=0.0002, color="#2e150d")
    # propped up on its edge in the sand, leaning back, point to the front
    pose_piece(sb, (38, 12, 0))
    return m


# ==============================================================================================================
# mermaid's purse — a black skate egg case: a leathery pillow with a keel flange and four curly horns


def mermaid_purse():
    m = TModel("mermaid_purse", res=0.0008)
    BLACK, EDGE, HORN = "#1f1918", "#3a2921", "#2c2220"
    W, Lh = 0.022, 0.034
    outline = closed_curve([(-W, -Lh), (0, -Lh - 0.002), (W, -Lh), (W + 0.002, 0), (W, Lh), (0, Lh + 0.003), (-W, Lh), (-W - 0.002, 0)], 4)
    u, v = np.array([1.0, 0, 0]), np.array([0, 0, -1.0])
    pc = m.piece("case", color=BLACK, gloss=62, lumps=0.0004, lump_freq=50, dents=12, dent_size=0.008, dent_depth=0.0006,
                 mottle=0.06, decimate=7600)
    pc.add(Pillow(outline, 0.0068, 0.0011, 0.0085, o=(0, 0.007, 0), u=u, v=v))
    # horns: front pair long and curling up over the case, back pair shorter and tightly curled
    tips = []
    for sx in (1, -1):
        for sz, L0, Rc, turns, rad in ((1, 0.024, 0.0095, 1.5, 0.003), (-1, 0.014, 0.0066, 1.7, 0.0026)):
            b = np.array([sx * (W - 0.004), 0.007, sz * (Lh - 0.004)])
            d = _n(np.array([sx * 0.22, 0.12, sz * 1.0]))
            up = _n(np.array([sx * 0.25, 1.0, 0]) - d * (np.array([sx * 0.25, 1.0, 0]) @ d))
            pts = [b + d * L0 * t for t in np.linspace(0, 1, 4)]
            c0 = b + d * L0 + up * Rc
            for ph in np.linspace(0.15, turns * TAU * 0.5, 9):
                rr = Rc * (1 - 0.45 * ph / (turns * np.pi))
                pts.append(c0 + rr * (np.sin(ph) * d - np.cos(ph) * up) + up * (Rc - rr) * 0.3)
            pts = np.array(pts)
            radii = np.linspace(rad, 0.0007, len(pts))
            pc.add(Tube(pts, radii, samples=4), k=0.0025, color=HORN)
            tips.append(pts[-1])
    # fine lengthwise striations and a few wrinkles pressed into the leathery case
    for x in np.linspace(-0.016, 0.016, 9):
        o3 = [np.array([x, 0.007, z]) for z in np.linspace(-0.028, 0.028, 7)]
        for sgn in (1, -1):
            P = np.vstack([raycast(pc, q, [(0, sgn, 0)], tmax=0.02)[0] for q in o3])
            score(pc, P, 0.00045, k=0.0003, color="#151112")
    for z in (-0.012, 0.004, 0.018):
        P = np.vstack([raycast(pc, np.array([x, 0.007, z + 0.002 * np.sin(x * 300)]), [(0, 1, 0)], tmax=0.02)[0]
                       for x in np.linspace(-0.015, 0.015, 6)])
        score(pc, P, 0.0007, k=0.0005)
    pc.paint(Func(lambda P: np.maximum(-poly_sdf(np.column_stack([P[:, 0], -P[:, 2]]), outline) - 0.0035,
                                       -np.linalg.norm(P[:, [0, 2]] * (1 / W, 1 / Lh), axis=1) + 0.0), (-1, -1, -1), (1, 1, 1)),
             EDGE, gloss=150, feather=0.002)
    pc.paint(blotch_prim(80, 0.35, seed=4), "#382a24", gloss=90, feather=0.003)
    pc.paint(spots_prim(tips, 0.003), "#5a4234", feather=0.002)
    rng = np.random.default_rng(3)
    sand = rng.uniform((-0.02, 0.0, -0.03), (0.02, 0.016, 0.03), (40, 3))
    pc.paint(spots_prim(sand, 0.0006), "#d9c39a", gloss=40, feather=0.0004)                 # a few grains of sand stuck on
    pose_piece(pc, (0, 28, 6))
    return m


# ==============================================================================================================
# driftwood seahorse — a little seahorse whittled from silver driftwood, tail curled on a gnarled driftwood foot


def driftwood_seahorse():
    m = TModel("driftwood_seahorse", res=0.0011)
    WOOD, GRAIN, WARM, CRACK, CUT = "#a9a59a", "#7a756b", "#b9a88d", "#5d564c", "#c6c0b2"
    rng = np.random.default_rng(12)
    S = 0.84
    lift = np.array([0, 0.0315, 0])

    def V(x, y, z=0.0):
        return np.array([x, y, z]) * S + lift

    sh = m.piece("horse", color=WOOD, gloss=28, lumps=0.0006, lump_freq=40, dents=12, dent_size=0.01, dent_depth=0.0006,
                 mottle=0.08, decimate=7800)
    trunk = [V(-0.008, 0.13), V(-0.006, 0.113), V(0.002, 0.097), V(0.0085, 0.08), V(0.0095, 0.062), V(0.004, 0.046),
             V(-0.004, 0.034), V(-0.0105, 0.021)]
    trad = np.array([0.0105, 0.0118, 0.0142, 0.0172, 0.0174, 0.0148, 0.0118, 0.0092]) * S
    tail = [V(-0.0105, 0.021), V(-0.0125, 0.008), V(-0.007, -0.003), V(0.004, -0.008), V(0.015, -0.004), V(0.019, 0.006),
            V(0.014, 0.0135), V(0.0065, 0.011), V(0.0065, 0.004)]
    tlrad = np.array([0.0092, 0.0078, 0.0068, 0.006, 0.0054, 0.0048, 0.0042, 0.0037, 0.0033]) * S
    sh.add(Tube(np.array(trunk), trad, samples=5))
    sh.add(Tube(np.array(tail), tlrad, samples=5), k=0.003)
    # head bowed forward: skull, cheek, long snout with a little flared mouth, coronet on top
    sh.add(Ellipsoid(V(0.004, 0.141), np.array((0.0175, 0.0142, 0.0118)) * S, rot=(0, 0, -18)), k=0.006)
    sh.add(Sphere(V(0.0, 0.131), 0.0128 * S), k=0.006)
    sh.add(Capsule(V(0.016, 0.137), V(0.05, 0.124), 0.0062 * S, 0.0049 * S), k=0.004)
    sh.add(Ellipsoid(V(0.0505, 0.1238), np.array((0.0028, 0.0064, 0.0058)) * S, rot=(0, 0, -20)), k=0.002)
    sh.sub(Sphere(V(0.0545, 0.1225), 0.0024 * S), k=0.0008, color=CRACK)
    sh.add(Capsule(V(-0.002, 0.148), V(-0.004, 0.161), 0.0058 * S, 0.0046 * S), k=0.004)
    for a in (-60, 0, 60, 180):
        r = np.radians(a)
        q = V(-0.004, 0.162) + np.array([np.cos(r), 0.0, np.sin(r)]) * 0.0042 * S
        sh.add(Capsule(q, q + np.array([np.cos(r) * 0.002, 0.0045, np.sin(r) * 0.002]) * S, 0.0021 * S, 0.0012 * S), k=0.0012)
    # little bony knobs down the back and along the tail
    dense = smooth_curve(np.array(trunk + tail[1:5]), 4)
    for i in range(2, len(dense) - 1, 3):
        p = dense[i]
        t = _n(dense[i + 1] - dense[i - 1])
        back = _n(np.cross(t, [0, 0, 1.0]))
        if back[0] > 0.2:
            back = -back
        rr = np.interp(i, [0, len(dense) - 1], [0.0115 * S, 0.006 * S])
        sh.add(Sphere(p + back * rr * 0.92, rr * 0.28), k=rr * 0.2)
    # dorsal fin: a little carved fan on the back
    sh.add(Pillow(closed_curve([(-0.012, 0.0), (-0.011, 0.007), (-0.004, 0.0125), (0.006, 0.012), (0.012, 0.006), (0.0125, 0.0)], 3) * S,
                  0.0024, 0.0011, 0.004, o=V(-0.0098, 0.07), u=(0.25, 1, 0), v=(-1, 0.25, 0)), k=0.004)
    fan_o = V(-0.0098, 0.07)
    for a in np.linspace(-1.1, 1.1, 6):
        dd = np.array([-np.cos(a), np.sin(a) * 0.9 + 0.2, 0.0])
        for sz in (1, -1):
            sh.sub(Capsule(fan_o + dd * 0.004 * S + (0, 0, sz * 0.0026), fan_o + dd * 0.0125 * S + (0, 0, sz * 0.0026), 0.0006), k=0.0003)
    # pectoral fin flap behind the cheek
    for sz in (1, -1):
        sh.add(Ellipsoid(V(-0.007, 0.124, sz * 0.0105), np.array((0.0045, 0.0055, 0.0016)) * S, rot=(0, 0, 25)), k=0.002)
    # carved body rings: grooves round the trunk and tail
    dense = smooth_curve(np.array(trunk + tail[1:]), 6)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(dense, axis=0), axis=1))]
    allr = np.concatenate([trad, tlrad[1:]])
    for sv in np.arange(0.018 * S, seg[-1] - 0.012, 0.0082 * S):
        i = int(np.searchsorted(seg, sv))
        i = min(max(i, 1), len(dense) - 2)
        p = dense[i]
        t = _n(dense[i + 1] - dense[i - 1])
        rr = np.interp(sv / seg[-1], np.linspace(0, 1, len(allr)), allr)
        sh.sub(Torus(p, rr * 1.0, 0.0007, rot=look_rot(t)), k=0.0004)
    # the eye: a carved socket either side (a sea-glass bead sits in it)
    eyes = []
    for sz in (1, -1):
        ec = V(0.0088, 0.1435, sz * 0.0108)
        nrm = _n(np.array([0.25, 0.25, sz * 1.0]))
        sh.sub(Sphere(ec + nrm * 0.0012, 0.0036 * S), k=0.0008)
        sh.add(Torus(ec + nrm * 0.0006, 0.0039 * S, 0.0008, rot=look_rot(nrm)), k=0.0006)
        eyes.append((ec, nrm))
    # knife facets all over (whittled), a few shavings across the snout
    o_body = V(0.002, 0.08)
    dirs = rng.normal(size=(38, 3)) * (1, 1.6, 0.8)
    facets(sh, o_body, dirs, 0.0038, 0.00055, rng, tmax=0.1)
    facets(sh, V(0.004, 0.14), rng.normal(size=(12, 3)), 0.003, 0.0005, rng, tmax=0.05)
    facets(sh, V(0.03, 0.13), [(0, 1, 0.4), (0, 1, -0.4), (0.2, -1, 0.5), (0.2, -1, -0.5), (0, 0.2, 1), (0, 0.2, -1)], 0.0032, 0.0004, rng,
           tmax=0.02)
    squash_piece(sh, (1, 1, 0.8), (0, 0, 0))
    sh.paint(grain_prim((0, 1, 0), freq=150.0, warp=2.0, thresh=0.62, seed=4), GRAIN, feather=0.0016)
    sh.paint(blotch_prim(26, 0.32, seed=8), WARM, feather=0.004)
    sh.paint(cavity_prim(sh, 0.0022, 0.18, True, noise=0.05, seed=3), CUT, gloss=40, feather=0.06)
    grime(sh, CRACK, r=0.0025, thresh=0.12, noise=0.08, seed=5, feather=0.06)

    ey = m.piece("eye", color="#3f8a8f", gloss=225, lumps=0.0, mottle=0.04, res=0.0006, decimate=260, ao=False)
    for ec, nrm in eyes:
        ec2 = ec * (1, 1, 0.8)
        ey.add(Sphere(ec2 - nrm * 0.0003, 0.0027 * S))
        ey.paint(Sphere(ec2 + (nrm * (1, 1, 0.8)) * 0.0022 + (0.0006, 0.0008, 0), 0.0009), "#d8f0ec", gloss=255, feather=0.0005)

    # the driftwood foot: a gnarled grey stub with a knot, checks and a broken twig the tail curls round
    ft = m.piece("foot", color="#9b968a", gloss=24, lumps=0.0012, lump_freq=30, dents=10, dent_size=0.012, dent_depth=0.0009,
                 mottle=0.1, res=0.0013, decimate=2600)
    ft.add(Capsule((-0.048, 0.0135, -0.004), (0.052, 0.0118, 0.006), 0.0145, 0.0115).lumpy(0.0015, 30, 3))
    ft.add(Ellipsoid((-0.018, 0.016, 0.004), (0.022, 0.015, 0.016)), k=0.012)
    ft.add(Capsule((0.03, 0.015, 0.0), (0.05, 0.032, -0.012), 0.0062, 0.004), k=0.005)                 # broken twig
    ft.sub(Sphere((0.052, 0.034, -0.0135), 0.004), k=0.002)
    ft.add(Capsule((0.0035, 0.018, 0.0), (0.0055, 0.0355, 0.0), 0.0042, 0.0034), k=0.003)             # peg under the tail curl
    ft.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.004)
    ft.add(Torus((-0.03, 0.022, 0.013), 0.0055, 0.0018, rot=(70, 0, 10)), k=0.002)                      # a knot
    for z in (-0.007, 0.0, 0.008):
        score(ft, [(-0.046, 0.024, z), (-0.02, 0.0255, z + 0.001), (0.01, 0.024, z - 0.0005), (0.04, 0.0215, z + 0.001)], 0.0007,
              color=CRACK)
    ft.paint(grain_prim((1, 0, 0), freq=120.0, warp=2.5, thresh=0.6, seed=7), "#7a756a", feather=0.0016)
    ft.paint(Sphere((-0.03, 0.022, 0.013), 0.007), "#6f675b", feather=0.002)
    grime(ft, CRACK, r=0.003, thresh=0.1, noise=0.08, seed=8, feather=0.06)
    return m


MODELS = {
    "treasure/cowrie": cowrie,
    "treasure/scallop": scallop,
    "treasure/sugar_starfish": sugar_starfish,
    "treasure/sea_bean": sea_bean,
    "treasure/mermaid_purse": mermaid_purse,
    "treasure/driftwood_seahorse": driftwood_seahorse,
}
