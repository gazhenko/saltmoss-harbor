"""
Beyond the Fog (Docs/EXPANSION.md §5): the fish and crabs of the far places. Skerry Point: john_dory, gurnard,
pollock, velvet_crab. Kelp Cathedral: kelp_greenling, garibaldi, opah (rare), decorator_crab. Ice Shelf: arctic_char,
icefish, snailfish, blue_king. (Their treasures live in catch_far_b.py.)

Same conventions as catch_fish.py / catch_crabs.py: fish centred at the origin, head toward +Z, real-ish lengths,
loft body + pressed fin sheets + glossy seated eyes, sockets `mouth`, `belly`. Crabs bottom-centred (dactyl tips on
y = 0), facing +Z, rig root > body > claw_L/R > pincer_L/R, body > leg{i}_L/R, sockets `belly`, `top`.
"""
import numpy as np
from clay import *
from kit_catch import *
from catch_fish import Fish, mouth_line, spines, teeth
from catch_crabs import Crab, FlatCapsule, raycast, leg_pts, king, UP

TAU = 2 * np.pi


def _n(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


class Grown(Model):
    """A Model uniformly scaled up after meshing (sculpt at a handy size, ship at the real one)."""
    grow = 1.0

    def build(self):
        parts = super().build()
        g = np.float32(self.grow)
        self.bones = [(nm, pi, pos * self.grow) for nm, pi, pos in self.bones]
        self.sockets = [(nm, bi, pos * self.grow, q) for nm, bi, pos, q in self.sockets]
        return [(p, v * g, n, c, f, sk) for p, v, n, c, f, sk in parts]


def fin_piece(F, fin):
    """The piece a fin sheet was pressed into (F.fins, or its own `separate` piece)."""
    for p in F.m.pieces:
        if any(o.kind == "add" and o.prim is fin for o in p.ops):
            return p
    return F.fins


def tint(F, fin, color, ray_color=None, gloss=None):
    """Colour a whole fin sheet solidly (a plain fin paint only half-blends on the sheet's own surface), re-scoring
    its rays on top."""
    pc = fin_piece(F, fin)
    pc.paint(fin.zone(0.0), color, gloss=gloss, feather=0.002)
    if ray_color is not None:
        pc.paint(fin.rays(fin.rib_w * 0.45), ray_color, feather=0.0012)


def edge_fin(F, fin, w, color="#f4f1ea", dark="#1d1b1c"):
    """Paint the leading edge of a fin (its front-root side: root_b -> the last tip) white with a black stripe behind."""
    to3 = lambda q: fin.o + q[0] * fin.e1 + q[1] * fin.e2
    a, b = to3(fin.poly[-1]), to3(fin.poly[-2])
    cen = to3(fin.poly.mean(0))
    inward = cen - 0.5 * (a + b)
    inward = inward - _n(b - a) * (inward @ _n(b - a))
    off = _n(inward) * w * 1.9
    pc = fin_piece(F, fin)
    pc.paint(Capsule(a + off, b + off, w * 0.85), dark, gloss=170, feather=w * 0.35)
    pc.paint(Capsule(a, b, w), color, gloss=180, feather=w * 0.35)


def flank_bars(lo, zc, th0, th1, r):
    """Short pale bars across the flank at the z's in zc, from angle th0 to th1 (both sides) — a paint prim."""
    caps = []
    for sx in (1, -1):
        for z in zc:
            caps.append(Capsule(lo.surf(z, th0 * sx), lo.surf(z, th1 * sx), r))
    return union_prim(*caps)


# ==============================================================================================================
# SKERRY POINT
# ==============================================================================================================
# john dory — tall, plate-thin golden-olive disc with the dark "St Peter's thumbprint", grumpy protrusible jaws, a
# crown of long dorsal spines trailing filaments, spiky bucklers along the fin bases, long dark pelvic fins


def john_dory():
    F = Fish("john_dory", res=0.004, fin_res=0.0026)
    F.fin_decimate = 4200
    BASE, BACK, BELLY, SPOT, HALO, FIN = "#c4a456", "#77703a", "#e9dcaa", "#211f1a", "#f4d96c", "#7a7247"
    z = [-0.178, -0.155, -0.1, -0.03, 0.04, 0.1, 0.145, 0.176, 0.196, 0.206]
    w = [0.0075, 0.011, 0.02, 0.026, 0.027, 0.026, 0.022, 0.017, 0.011, 0.005]
    ht = [0.016, 0.03, 0.074, 0.114, 0.121, 0.108, 0.082, 0.052, 0.028, 0.011]
    hb = [0.016, 0.028, 0.07, 0.11, 0.117, 0.104, 0.08, 0.052, 0.03, 0.012]
    cy = [0, 0, 0, 0, 0, -0.002, -0.006, -0.009, -0.01, -0.009]
    cx = [-0.012, -0.009, -0.003, 0, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx)
    b = F.make_body(lo, BASE, tris=6200, gloss=200)
    b.paint(above_prim(lo, 0.45, wobble=0.01, freq=18), BACK, feather=0.02)
    b.paint(below_prim(lo, -0.5, wobble=0.008, freq=18), BELLY, feather=0.02)
    # faint wandering gold lines and darker mottles over the flank
    b.paint(blotch_prim(22.0, 0.28, seed=5, stretch=(1, 3.5, 0.4)), "#cdb56a", feather=0.006)
    b.paint(blotch_prim(12.0, 0.3, seed=9, region=above_prim(lo, -0.2)), shade(BACK, 1.05), feather=0.006)
    # St Peter's thumbprint: black spot in a pale gold halo, mid-flank both sides (pressed in a touch)
    for sx in (1, -1):
        c = lo.surf(0.005, sx * np.pi * 0.52)
        nrm = lo.normal(0.005, sx * np.pi * 0.52)
        b.paint(Sphere(c, 0.034), HALO, gloss=215, feather=0.004)
        b.paint(Sphere(c, 0.021), SPOT, gloss=150, feather=0.003)
        b.sub(Sphere(c + nrm * 0.05, 0.051), k=0.008)
    # grumpy jaws: a big protrusible mouth jutting up-forward, downturned corners
    b.add(Ellipsoid((0, -0.02, 0.198), (0.013, 0.011, 0.028), rot=(-42, 0, 0)), k=0.008)      # long lower jaw, slung up
    b.add(Ellipsoid((0, 0.004, 0.204), (0.011, 0.008, 0.021), rot=(-28, 0, 0)), k=0.008)      # premaxilla
    mouth_line(F, [(-0.016, -0.018, 0.168), (-0.01, -0.006, 0.2), (0, 0.0, 0.221), (0.01, -0.006, 0.2), (0.016, -0.018, 0.168)], 0.0026)
    F.lips([(-0.017, -0.013, 0.166), (-0.011, 0.0, 0.198), (0, 0.007, 0.218), (0.011, 0.0, 0.198), (0.017, -0.013, 0.166)], 0.0032,
           color=shade(BASE, 0.8))
    F.lips([(-0.016, -0.025, 0.168), (-0.01, -0.016, 0.204), (0, -0.009, 0.224), (0.01, -0.016, 0.204), (0.016, -0.025, 0.168)], 0.0034,
           color=shade(BELLY, 0.9))
    F.gill(0.118, r=0.003, th0=0.4, th1=2.7, curve=0.6)
    F.gill(0.13, r=0.002, th0=0.9, th1=2.3, curve=0.35)
    F.eyes(0.15, 0.95, 0.019, iris="#e6c35c", ring="#f6e6a6", pupil_frac=0.6, rim=0.22, rim_color=shade(BACK, 0.9), toe=0.3, up=0.12)
    F.make_fins(FIN, gloss=150)
    RAY = "#3d3a26"
    # spiny first dorsal: ten spines, the membrane slashed deep between them, each spine trailing a long filament
    zs = np.linspace(-0.03, 0.105, 10)
    hs = np.interp(zs, [-0.03, 0.02, 0.07, 0.105], [0.05, 0.085, 0.1, 0.09])
    f = F.dorsal(-0.034, 0.11, list(hs), 0.0034, zs=zs, lean=0.22, nrays=10, scallop=0.6, ribs=0.001, ray_color=RAY, wave=(0.0012, 0.03))
    F.fins.paint(f.zone(0.6), "#5d5934", feather=0.004)
    sp = []
    for zz, hh in zip(zs, hs):
        base = lo.top(zz, -0.004)
        tip = lo.top(zz, hh * 1.1) + (0, 0, -hh * 0.24)
        sp.append((base, tip))
        fl = 0.55 + 0.45 * (zz - zs[0]) / (zs[-1] - zs[0])   # front filaments longest
        F.fins.add(Tube([tip, tip + (0, 0.05 * fl, -0.02 * fl), tip + (0, 0.085 * fl, -0.07 * fl), tip + (0, 0.09 * fl, -0.11 * fl)],
                        [0.0026, 0.002, 0.0015, 0.001], samples=5), k=0.0014, color="#4a4630")
    spines(F, sp, 0.003, 0.0014, color="#d8c890")
    # soft dorsal and anal fins, rounded, over spiky bony bucklers
    F.dorsal(-0.158, -0.042, [0.022, 0.042, 0.05, 0.048, 0.034], 0.003, lean=0.3, ray_color=RAY, nrays=12, wave=(0.001, 0.03))
    F.dorsal(-0.155, -0.045, [0.02, 0.04, 0.047, 0.044, 0.03], 0.003, th=np.pi, lean=0.3, ray_color=RAY, nrays=12, wave=(0.001, 0.03))
    F.dorsal(-0.035, 0.005, [0.02, 0.03, 0.032, 0.026], 0.003, th=np.pi, lean=0.4, nrays=4, scallop=0.5, ray_color=RAY)
    spines(F, [(lo.bottom(zz, -0.003), lo.bottom(zz, h) + (0, 0, -h * 0.35)) for zz, h in ((-0.03, 0.026), (-0.015, 0.033), (0.0, 0.034), (0.012, 0.026))],
           0.0025, 0.0009, color="#d8c890")
    for zz in np.linspace(-0.15, -0.05, 6):
        for th in (0.0, np.pi):
            p = lo.surf(zz, th, -0.001)
            nr = lo.normal(zz, th)
            for sx in (1, -1):
                q = p + np.array([sx * 0.006, 0, 0])
                b.add(Capsule(q, q + nr * 0.008 + np.array([sx * 0.003, 0, -0.005]), 0.0035, 0.0009), k=0.002, color="#d4c48a")
    for zz in np.linspace(0.02, 0.1, 5):  # spiky keel along the belly
        p = lo.bottom(zz, -0.001)
        b.add(Capsule(p, p + np.array([0, -0.008, -0.005]), 0.0034, 0.0009), k=0.002, color="#d4c48a")
    F.caudal(-0.172, [(0.05, 0.034), (0.064, 0.024), (0.07, 0.008), (0.071, -0.006), (0.066, -0.022), (0.052, -0.034)],
             0.0032, bend=-0.08, ray_color=RAY, nrays=13, scallop=0.12, wave=(0.0012, 0.04), rim_color="#4d4a2e", rim_w=0.004)
    # long dark pelvic fins hanging under the throat, small pale pectorals
    for f in F.paired(0.09, np.pi * 0.93, [(0.006, -0.05, -0.012), (0.008, -0.095, -0.045), (0.006, -0.09, -0.075), (0.004, -0.045, -0.06)],
                      0.003, (1, 0.15, 0), spread=0.02, nrays=7):
        tint(F, f, "#2e2c25", "#0e0e0e")
    F.paired(0.105, np.pi * 0.6, [(0.008, 0.016, -0.03), (0.01, 0.002, -0.038), (0.008, -0.014, -0.03)], 0.0026,
             (1, 0.25, 0), spread=0.02, ray_color=RAY, nrays=7, color="#c2b27a")
    F.sockets(mouth=(0, -0.002, 0.214), belly=(0, -0.117, 0.04))
    return F.m


# ==============================================================================================================
# red gurnard — armoured boxy red head with a forked snout, huge spread pectoral "wings" edged electric blue, three
# free finger-rays per side to walk the sea floor on, pale plates down the lateral line


def gurnard():
    F = Fish("gurnard", res=0.0036, fin_res=0.0024)
    F.fin_decimate = 4300
    BASE, BACK, BELLY, HEAD, FIN = "#d1452f", "#a93127", "#f4c4a8", "#c33a2b", "#e0613f"
    z = [-0.205, -0.18, -0.12, -0.04, 0.04, 0.1, 0.14, 0.165, 0.18, 0.186]
    w = [0.0065, 0.01, 0.021, 0.034, 0.041, 0.042, 0.038, 0.03, 0.019, 0.008]
    ht = [0.009, 0.014, 0.028, 0.043, 0.049, 0.047, 0.036, 0.022, 0.011, 0.004]
    hb = [0.008, 0.012, 0.024, 0.037, 0.043, 0.042, 0.038, 0.03, 0.019, 0.008]
    cy = [0, 0, 0, 0, 0, -0.002, -0.007, -0.012, -0.016, -0.017]
    cx = [0.014, 0.01, 0.004, 0, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx, squarish=0.12, scales=dict(size=0.011, depth=0.0005, width=0.15, z=(-0.17, 0.06), th=(0.3, 2.4)))
    b = F.make_body(lo, BASE, tris=6200, gloss=190)
    b.paint(above_prim(lo, 0.35, wobble=0.004, freq=30), BACK, feather=0.01)
    b.paint(below_prim(lo, -0.4, wobble=0.004, freq=30), BELLY, feather=0.012)
    F.scale_paint(shade(BACK, 0.85), shade(BASE, 0.9), frac=0.35, thresh=0.5)
    # bony helmet: a flat-sided casque over the head, ridged, with a cleft two-lobed snout
    b.add(Ellipsoid((0, 0.004, 0.13), (0.04, 0.036, 0.05)), k=0.012)
    b.add(Box((0, -0.002, 0.15), (0.03, 0.026, 0.03), rot=(-28, 0, 0), round=0.016), k=0.012)
    for sx in (1, -1):
        b.add(Ellipsoid((sx * 0.009, -0.012, 0.183), (0.0085, 0.0075, 0.009)), k=0.004)
        b.add(Capsule((sx * 0.034, 0.0, 0.105), (sx * 0.042, 0.004, 0.08), 0.0042, 0.0012), k=0.003)   # opercular spine
        b.add(Capsule((sx * 0.026, 0.026, 0.1), (sx * 0.03, 0.028, 0.078), 0.0034, 0.001), k=0.003)   # cleithral spine
    b.sub(Sphere((0, -0.012, 0.198), 0.006), k=0.003)
    b.paint(func_prim(lambda P: 0.075 - P[:, 2]), HEAD, feather=0.02)
    rng = np.random.default_rng(4)
    for sx in (1, -1):   # pitted, ridged bone plates on the cheeks
        for i in range(3):
            zz = 0.115 + i * 0.02
            pts = lo.line(np.linspace(zz - 0.012, zz + 0.012, 4), np.array([0.9, 1.2, 1.5, 1.8]) * sx, 0.004)
            score(b, pts, 0.0013, k=0.001)
        P = [lo.surf(rng.uniform(0.09, 0.17), sx * rng.uniform(0.6, 2.0), 0.004) for _ in range(14)]
        for p in P:
            b.sub(Sphere(p, 0.0016), k=0.0008)
    # the lateral line: a row of pale little ridged plates
    zl = np.linspace(-0.17, 0.08, 24)
    b.paint(flank_bars(lo, zl, 1.05, 1.32, 0.0018), "#f3b29a", feather=0.0012)
    mouth_line(F, [(-0.022, -0.026, 0.155), (-0.012, -0.027, 0.172), (0, -0.026, 0.178), (0.012, -0.027, 0.172), (0.022, -0.026, 0.155)], 0.0019)
    F.lips([(-0.023, -0.03, 0.154), (-0.013, -0.031, 0.17), (0, -0.03, 0.177), (0.013, -0.031, 0.17), (0.023, -0.03, 0.154)], 0.0022,
           color="#f0a68c")
    F.gill(0.088, r=0.0024, th0=0.5, th1=2.6, curve=0.5)
    F.eyes(0.14, 0.62, 0.016, iris="#f3b23a", ring="#fbdc84", pupil_frac=0.6, rim=0.25, rim_color=HEAD, sink=0.4, toe=0.25, up=0.25)
    F.make_fins(FIN, gloss=165)
    RAY = "#a8331f"
    BLUE, TEAL = "#2f6fd6", "#47a6c4"
    # spiny first dorsal with a dark blotch, long low second dorsal, anal
    zs = np.linspace(0.0, 0.075, 8)
    hs = np.interp(zs, [0.0, 0.03, 0.06, 0.075], [0.02, 0.042, 0.046, 0.034])
    f = F.dorsal(-0.002, 0.078, list(hs), 0.0028, zs=zs, lean=0.3, nrays=8, scallop=0.45, ray_color=RAY)
    F.fins.paint(inter_prim(f.zone(0.35, 0.8), func_prim(lambda P: P[:, 2] - 0.025)), "#5a1c1a", feather=0.004)
    spines(F, [(lo.top(zz, -0.003), lo.top(zz, hh * 1.1) + (0, 0, -hh * 0.3)) for zz, hh in zip(zs, hs)], 0.0022, 0.0006, color="#f7c6a8")
    F.dorsal(-0.172, -0.012, [0.012, 0.022, 0.024, 0.023, 0.02, 0.016], 0.0025, lean=0.3, ray_color=RAY, nrays=14)
    F.dorsal(-0.17, -0.02, [0.012, 0.02, 0.022, 0.021, 0.016], 0.0024, th=np.pi, lean=0.3, ray_color=RAY, nrays=13, color="#f19a7a")
    F.caudal(-0.2, [(0.05, 0.042), (0.058, 0.028), (0.054, 0.012), (0.05, 0.0), (0.054, -0.012), (0.058, -0.028), (0.05, -0.042)],
             0.0028, bend=0.1, ray_color=RAY, nrays=13, scallop=0.1, wave=(0.001, 0.03))
    # the wings: huge fan pectorals spread down and back, blue-edged, teal band inside the margin
    for wf in F.paired(0.078, np.pi * 0.56, [(0, 0.02, -0.035), (0, 0.018, -0.09), (0, 0.002, -0.145), (0, -0.022, -0.172),
                                             (0, -0.042, -0.152), (0, -0.05, -0.1), (0, -0.038, -0.045)], 0.0028,
                       (1, 0.12, 0.32), spread=0.03, ray_color=RAY, nrays=15, wave=(0.0015, 0.035), scallop=0.2):
        F.fins.paint(wf.zone(0.62, 0.82), TEAL, gloss=200, feather=0.006)
        F.fins.paint(wf.zone(0.8), BLUE, gloss=210, feather=0.004)
        F.fins.paint(inter_prim(wf, blotch_prim(60, 0.35, seed=7)), "#5ab6e0", feather=0.002)
    F.paired(0.06, np.pi * 0.92, [(0.008, -0.03, -0.012), (0.01, -0.038, -0.035), (0.006, -0.026, -0.045)], 0.0024, (1, 0.3, 0),
             spread=0.016, ray_color=RAY, nrays=5, color="#f2a387")
    # three free finger-rays per side: the "legs" it walks on
    for sx in (1, -1):
        for i, zz in enumerate((0.072, 0.088, 0.104)):
            p0 = lo.surf(zz, sx * np.pi * 0.78, -0.002)
            knee = p0 + np.array([sx * (0.012 + 0.002 * i), -0.02, 0.004 + 0.004 * i])
            foot = np.array([p0[0] + sx * (0.016 + 0.003 * i), -0.066, zz + 0.012 + 0.006 * i])
            F.fins.add(Tube([p0, knee, foot], [0.0034, 0.0028, 0.002], samples=5), k=0.0018, color="#f6c0a6")
            F.fins.add(Ellipsoid(foot + (0, 0.0014, 0.002), (0.003, 0.002, 0.0052)), k=0.0014, color="#f6c0a6")
    F.sockets(mouth=(0, -0.028, 0.18), belly=(0, -0.045, 0.02))
    return F.m


# ==============================================================================================================
# pollock — the cod's slimmer olive-and-silver cousin: jutting lower jaw, no barbel, dark lateral line arching over the
# pectoral, three dorsals, two anals, a slightly concave tail


def pollock():
    F = Fish("pollock", res=0.0062, fin_res=0.004)
    BACK, BRONZE, FLANK, BELLY, LINE, FIN = "#56593a", "#b4a679", "#c7cbc4", "#eeede4", "#2a2b20", "#6e6f50"
    z = [-0.245, -0.215, -0.155, -0.06, 0.04, 0.13, 0.2, 0.25, 0.285, 0.31, 0.326]
    w = [0.0085, 0.012, 0.024, 0.039, 0.045, 0.045, 0.041, 0.034, 0.025, 0.015, 0.006]
    ht = [0.012, 0.018, 0.038, 0.06, 0.068, 0.066, 0.057, 0.045, 0.032, 0.019, 0.007]
    hb = [0.012, 0.017, 0.035, 0.056, 0.063, 0.061, 0.054, 0.046, 0.036, 0.024, 0.01]
    cy = [0, 0, 0, 0, 0, -0.001, -0.002, -0.003, -0.003, -0.002, -0.001]
    cx = [0.018, 0.014, 0.006, 0.001, 0, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx, scales=dict(size=0.02, depth=0.0007, width=0.15, z=(-0.2, 0.2), th=(0.4, 2.6)))
    b = F.make_body(lo, FLANK, tris=6300, gloss=200)
    b.paint(above_prim(lo, -0.05, wobble=0.006, freq=20), BRONZE, feather=0.016)
    b.paint(above_prim(lo, 0.25, wobble=0.006, freq=20), BACK, feather=0.016)
    b.paint(above_prim(lo, 0.7), shade(BACK, 0.8), feather=0.012)
    b.paint(below_prim(lo, -0.45, wobble=0.005, freq=20), BELLY, feather=0.016)
    F.scale_paint(shade(BACK, 0.85), "#b0b5ae", frac=0.25, thresh=0.5)
    b.paint(blotch_prim(16.0, 0.3, seed=21, region=above_prim(lo, 0.0)), "#706f45", feather=0.005)
    # dark lateral line: arches high over the pectoral, then runs straight to the tail
    zs = np.linspace(-0.23, 0.25, 16)
    ths = np.interp(zs, [-0.23, -0.02, 0.12, 0.25], [1.62, 1.55, 1.12, 1.18])
    for sx in (1, -1):
        b.paint(Tube(lo.line(zs, ths * sx), 0.0068, samples=3), LINE, gloss=150, feather=0.0015)
    # jutting lower jaw
    b.add(Ellipsoid((0, -0.018, 0.318), (0.017, 0.011, 0.027), rot=(-16, 0, 0)), k=0.008)
    mouth_line(F, [(-0.025, -0.01, 0.28), (-0.014, -0.006, 0.31), (0, -0.003, 0.33), (0.014, -0.006, 0.31), (0.025, -0.01, 0.28)], 0.0026)
    F.lips([(-0.026, -0.004, 0.279), (-0.015, 0.0, 0.31), (0, 0.003, 0.327), (0.015, 0.0, 0.31), (0.026, -0.004, 0.279)], 0.0028,
           color=shade(BACK, 1.2))
    F.lips([(-0.025, -0.018, 0.28), (-0.015, -0.015, 0.315), (0, -0.012, 0.342), (0.015, -0.015, 0.315), (0.025, -0.018, 0.28)], 0.0032,
           color="#dad8cb")
    F.gill(0.235, r=0.0032, th0=0.4, th1=2.6, curve=0.7)
    F.gill(0.25, r=0.0022, th0=0.85, th1=2.3, curve=0.45)
    F.eyes(0.275, 1.12, 0.019, iris="#cbb57a", ring="#ece0b6", pupil_frac=0.64, rim=0.2, rim_color=shade(BACK, 0.9))
    F.make_fins(FIN, gloss=140)
    RAY = "#3e3f2c"
    for (z0, z1, hs) in ((0.07, 0.165, [0.016, 0.04, 0.054, 0.052, 0.032]), (-0.06, 0.055, [0.014, 0.034, 0.04, 0.036, 0.022]),
                         (-0.19, -0.075, [0.012, 0.03, 0.036, 0.032, 0.018])):
        F.dorsal(z0, z1, hs, 0.0045, lean=0.25, ray_color=RAY, nrays=10, wave=(0.0015, 0.035))
    for (z0, z1, hs) in ((-0.055, 0.065, [0.012, 0.03, 0.036, 0.03, 0.016]), (-0.19, -0.075, [0.012, 0.028, 0.032, 0.026, 0.014])):
        F.dorsal(z0, z1, hs, 0.0042, th=np.pi, lean=0.25, ray_color=RAY, nrays=10, color="#9a9b84")
    F.caudal(-0.24, [(0.1, 0.085), (0.092, 0.055), (0.08, 0.024), (0.076, 0.0), (0.08, -0.024), (0.092, -0.055), (0.1, -0.085)],
             0.005, bend=0.14, ray_color=RAY, nrays=15, scallop=0.06, wave=(0.0018, 0.06), rim_color="#3d3e2a", rim_w=0.004)
    F.paired(0.2, np.pi * 0.62, [(0.022, 0.02, -0.05), (0.026, 0.0, -0.064), (0.022, -0.02, -0.055), (0.015, -0.032, -0.035)], 0.0038,
             (0.3, -1, 0), spread=0.024, ray_color=RAY, nrays=9)
    F.paired(0.235, np.pi * 0.9, [(0.01, -0.035, -0.022), (0.008, -0.044, -0.008), (0.005, -0.024, 0.0)], 0.0032,
             (1, 0.35, 0), spread=0.016, ray_color=RAY, nrays=5, color="#c6c4ae")
    F.sockets(mouth=(0, -0.006, 0.338), belly=(0, -0.064, 0.04))
    return F.m


# ==============================================================================================================
# KELP CATHEDRAL
# ==============================================================================================================
# kelp greenling — slim brown-orange fish mottled like the kelp floor, blue spots ringed in rust on the head and
# shoulders, a long notched dorsal, big fan pectorals, little feathery cirri over the eyes


def kelp_greenling():
    F = Fish("kelp_greenling", res=0.0034, fin_res=0.0024)
    F.fin_decimate = 3600
    BASE, DARK, ORANGE, BELLY, BLUE, RING, FIN = "#a8673a", "#5e3a22", "#dc8a3c", "#e7cfa6", "#3f7fc4", "#7c3418", "#9a6038"
    z = [-0.192, -0.17, -0.12, -0.04, 0.05, 0.12, 0.17, 0.2, 0.218, 0.227]
    w = [0.0065, 0.0095, 0.018, 0.027, 0.031, 0.029, 0.024, 0.017, 0.01, 0.004]
    ht = [0.0095, 0.014, 0.029, 0.042, 0.046, 0.043, 0.034, 0.023, 0.013, 0.005]
    hb = [0.0095, 0.013, 0.026, 0.038, 0.042, 0.039, 0.031, 0.021, 0.012, 0.005]
    cy = [0, 0, 0, 0, 0, -0.001, -0.002, -0.004, -0.005, -0.005]
    cx = [-0.016, -0.012, -0.005, 0, 0.001, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx, scales=dict(size=0.0095, depth=0.00045, width=0.15, z=(-0.17, 0.15), th=(0.3, 2.6)))
    b = F.make_body(lo, BASE, tris=6200, gloss=185)
    b.paint(blotch_prim(26.0, 0.0, seed=3, region=above_prim(lo, -0.55)), DARK, feather=0.004)
    b.paint(blotch_prim(34.0, 0.22, seed=8), ORANGE, feather=0.003)
    b.paint(below_prim(lo, -0.55, wobble=0.004, freq=30), BELLY, feather=0.012)
    F.scale_paint(shade(DARK, 0.9), shade(BELLY, 0.9), frac=-0.4, thresh=0.55)
    # irregular blue spots ringed with rust over the head and front half of the body
    C, R = surface_spots(lo, 34, (0.0, 0.2), (0.35, 2.3), 0.0062, seed=12, jitter=0.45)
    b.paint(spots_prim(C, np.asarray(R) * 1.55), RING, feather=0.0015)
    b.paint(spots_prim(C, R), BLUE, gloss=210, feather=0.0012)
    # five lateral lines (greenlings have them) as faint pale threads
    for th in (0.45, 1.0, 1.5, 2.1):
        for sx in (1, -1):
            zs = np.linspace(-0.17, 0.15, 10)
            b.paint(Tube(lo.line(zs, th * sx), 0.0011, samples=3), "#d8b88c", feather=0.001)
    mouth_line(F, [(-0.009, -0.007, 0.206), (-0.005, -0.006, 0.219), (0, -0.0055, 0.2265), (0.005, -0.006, 0.219), (0.009, -0.007, 0.206)], 0.0013)
    F.lips([(-0.0095, -0.003, 0.205), (-0.0055, -0.0018, 0.219), (0, -0.0012, 0.2255), (0.0055, -0.0018, 0.219), (0.0095, -0.003, 0.205)], 0.0016,
           color="#c98a5a")
    F.gill(0.178, r=0.0018, th0=0.45, th1=2.6, curve=0.6)
    F.eyes(0.197, 1.0, 0.0105, iris="#e7b04a", ring="#f6dc98", pupil_frac=0.62, rim=0.22, rim_color=DARK, toe=0.3, up=0.12)
    F.make_fins(FIN, gloss=150)
    RAY = "#5a3520"
    # feathery cirri above each eye
    for sx in (1, -1):
        base = lo.surf(0.193, sx * 0.55, -0.001)
        for j, (dy, dz) in enumerate(((0.009, 0.004), (0.011, -0.001), (0.008, -0.005))):
            F.fins.add(Capsule(base + (sx * 0.001 * j, 0, -0.002 * j), base + (sx * 0.003, dy, dz - 0.002 * j), 0.0012, 0.0006),
                       k=0.0008, color="#c46f3a")
    # long dorsal with a notch (spiny front part, then the soft part), long anal, truncate tail
    fd = F.dorsal(0.0, 0.165, [0.012, 0.02, 0.024, 0.022, 0.02, 0.018, 0.012], 0.0024, lean=0.28, ray_color=RAY, nrays=16, scallop=0.32)
    fs = F.dorsal(-0.168, 0.004, [0.014, 0.024, 0.027, 0.026, 0.024, 0.02], 0.0024, lean=0.28, ray_color=RAY, nrays=16)
    fa = F.dorsal(-0.168, -0.02, [0.012, 0.02, 0.022, 0.021, 0.017], 0.0023, th=np.pi, lean=0.28, ray_color=RAY, nrays=14)
    for f in (fd, fs, fa):
        F.fins.paint(inter_prim(f, blotch_prim(70, 0.18, seed=14)), "#e39a50", feather=0.002)
    F.caudal(-0.188, [(0.035, 0.032), (0.045, 0.024), (0.05, 0.01), (0.05, -0.004), (0.046, -0.02), (0.036, -0.03)], 0.0026, bend=-0.12,
             ray_color=RAY, nrays=12, scallop=0.1, wave=(0.001, 0.03))
    F.paired(0.15, np.pi * 0.6, [(0, 0.024, -0.034), (0, 0.008, -0.058), (0, -0.012, -0.064), (0, -0.03, -0.048)], 0.0024,
             (1, 0.25, 0.25), spread=0.024, ray_color=RAY, nrays=12, color="#b8743e", wave=(0.0008, 0.025))
    F.paired(0.135, np.pi * 0.92, [(0.006, -0.022, -0.012), (0.006, -0.028, -0.026)], 0.0022, (1, 0.35, 0), spread=0.01, nrays=4)
    F.sockets(mouth=(0, -0.004, 0.227), belly=(0, -0.042, 0.04))
    return F.m


# ==============================================================================================================
# garibaldi — a glossy tangerine damselfish: deep oval body, blunt face, thick lips, rounded fins and tail lobes


def garibaldi():
    F = Fish("garibaldi", res=0.003, fin_res=0.002)
    F.fin_decimate = 3800
    ORANGE, DEEP, BRIGHT, BELLY, FIN = "#f06c1c", "#d44f14", "#ff9636", "#ffa04a", "#f27a22"
    z = [-0.12, -0.104, -0.065, -0.01, 0.045, 0.085, 0.112, 0.128, 0.137]
    w = [0.0065, 0.0095, 0.018, 0.024, 0.025, 0.022, 0.017, 0.011, 0.004]
    ht = [0.015, 0.024, 0.054, 0.074, 0.074, 0.062, 0.045, 0.027, 0.009]
    hb = [0.015, 0.022, 0.05, 0.066, 0.064, 0.053, 0.038, 0.023, 0.008]
    cy = [0, 0, 0, 0, 0, -0.002, -0.006, -0.01, -0.012]
    cx = [-0.006, -0.005, -0.002, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx, scales=dict(size=0.012, depth=0.0006, width=0.17, z=(-0.1, 0.09), th=(0.25, 2.8)))
    b = F.make_body(lo, ORANGE, tris=6000, gloss=215)
    b.paint(above_prim(lo, 0.5, wobble=0.004, freq=30), DEEP, feather=0.014)
    b.paint(inter_prim(above_prim(lo, -0.3), below_prim(lo, 0.25)), BRIGHT, feather=0.016)
    b.paint(below_prim(lo, -0.55), BELLY, feather=0.016)
    F.scale_paint(shade(DEEP, 0.9), shade(ORANGE, 0.9), frac=0.3, thresh=0.5)
    # blunt little face with a pouty mouth
    b.add(Ellipsoid((0, -0.011, 0.126), (0.011, 0.009, 0.012)), k=0.006)
    mouth_line(F, [(-0.008, -0.012, 0.128), (-0.004, -0.0115, 0.134), (0, -0.011, 0.1375), (0.004, -0.0115, 0.134), (0.008, -0.012, 0.128)], 0.0013)
    F.lips([(-0.0085, -0.0085, 0.128), (-0.0045, -0.007, 0.134), (0, -0.0065, 0.137), (0.0045, -0.007, 0.134), (0.0085, -0.0085, 0.128)], 0.0022,
           color="#ff8a3a")
    F.lips([(-0.008, -0.0155, 0.127), (-0.004, -0.0158, 0.133), (0, -0.0155, 0.1365), (0.004, -0.0158, 0.133), (0.008, -0.0155, 0.127)], 0.0021,
           color="#ff8a3a")
    F.gill(0.087, r=0.0018, th0=0.5, th1=2.6, curve=0.6)
    F.eyes(0.106, 0.95, 0.0128, iris="#f6862e", ring="#ffd27a", pupil_frac=0.6, rim=0.24, rim_color=DEEP, toe=0.3, up=0.12)
    F.make_fins(FIN, gloss=185)
    RAY = "#d0521a"
    # one long dorsal: low spiny front, tall rounded soft lobe at the back; matching rounded anal lobe
    f = F.dorsal(-0.098, 0.07, [0.05, 0.056, 0.05, 0.032, 0.024, 0.022, 0.02, 0.017, 0.014], 0.0026, lean=0.32, ray_color=RAY, nrays=20,
                 scallop=0.14, wave=(0.0008, 0.025))
    F.fins.paint(f.rim(0.0035), "#ffb05a", feather=0.0015)
    spines(F, [(lo.top(zz, -0.002), lo.top(zz, hh * 1.06) + (0, 0, -hh * 0.3)) for zz, hh in zip(np.linspace(0.0, 0.065, 7), [0.02, 0.021, 0.022, 0.021, 0.019, 0.017, 0.014])],
           0.0016, 0.0005, color="#ffb05a")
    f = F.dorsal(-0.098, -0.01, [0.042, 0.05, 0.044, 0.026, 0.014], 0.0026, th=np.pi, lean=0.32, ray_color=RAY, nrays=12, wave=(0.0008, 0.025))
    F.fins.paint(f.rim(0.0035), "#ffb05a", feather=0.0015)
    # broad tail with two rounded lobes and a shallow notch
    f = F.caudal(-0.115, [(0.06, 0.046), (0.072, 0.034), (0.07, 0.016), (0.058, 0.002), (0.07, -0.014), (0.072, -0.032), (0.06, -0.044)],
                 0.0026, bend=-0.08, ray_color=RAY, nrays=15, scallop=0.12, wave=(0.0012, 0.035))
    F.fins.paint(f.rim(0.0035), "#ffb05a", feather=0.0015)
    F.paired(0.07, np.pi * 0.6, [(0.01, 0.014, -0.026), (0.012, 0.002, -0.034), (0.01, -0.012, -0.028)], 0.0021, (1, 0.25, 0),
             spread=0.016, ray_color=RAY, nrays=8, color="#ff8e3a")
    F.paired(0.07, np.pi * 0.92, [(0.006, -0.026, -0.012), (0.006, -0.032, -0.03), (0.004, -0.018, -0.03)], 0.0021, (1, 0.35, 0),
             spread=0.01, ray_color=RAY, nrays=5)
    F.sockets(mouth=(0, -0.011, 0.138), belly=(0, -0.066, 0.0))
    return F.m


# ==============================================================================================================
# opah (rare) — the moonfish: a big round red-and-silver disc freckled white, crimson sickle fins, crimson lips, a
# huge gold-ringed eye


def opah():
    F = Fish("opah", res=0.014, fin_res=0.008)
    F.m.__class__ = Grown
    F.m.grow = 1.12   # ~1.1 m nose to tail fork, ~1 m tall over the fins: big and round
    F.fin_decimate = 4200
    BACK, FLANK, SHEEN, BELLY, SPOT, CRIMSON = "#8a3e58", "#c69aa6", "#b7b8cc", "#ecdfe1", "#f6f1ea", "#d1202c"
    z = [-0.43, -0.39, -0.3, -0.15, 0.0, 0.15, 0.3, 0.4, 0.46, 0.5, 0.518]
    w = [0.02, 0.03, 0.055, 0.088, 0.106, 0.106, 0.092, 0.07, 0.048, 0.028, 0.01]
    ht = [0.04, 0.07, 0.16, 0.268, 0.305, 0.292, 0.232, 0.162, 0.104, 0.056, 0.018]
    hb = [0.04, 0.068, 0.15, 0.262, 0.31, 0.3, 0.24, 0.172, 0.11, 0.06, 0.022]
    cy = [0, 0, 0, 0, 0, 0, -0.006, -0.014, -0.022, -0.03, -0.034]
    lo = Loft(z, w, ht, hb, cy, 0.0)
    b = F.make_body(lo, FLANK, tris=6300, gloss=205, dents=26)
    b.paint(above_prim(lo, 0.35, wobble=0.03, freq=5), BACK, feather=0.06)
    b.paint(above_prim(lo, 0.75, wobble=0.02, freq=5), shade(BACK, 0.78), feather=0.04)
    b.paint(inter_prim(above_prim(lo, -0.25, wobble=0.03, freq=5), below_prim(lo, 0.2, wobble=0.03, freq=5)), SHEEN, feather=0.06)
    b.paint(below_prim(lo, -0.55, wobble=0.02, freq=5), BELLY, feather=0.06)
    # the freckles: hundreds of round white spots
    C, R = surface_spots(lo, 190, (-0.38, 0.44), (0.1, 2.85), 0.0125, seed=17, jitter=0.4)
    b.paint(spots_prim(C, R), SPOT, gloss=210, feather=0.003)
    # crimson lips on a small pursed mouth at the front, crimson eye rim
    b.add(Ellipsoid((0, -0.04, 0.505), (0.03, 0.022, 0.028)), k=0.016)
    mouth_line(F, [(-0.026, -0.044, 0.5), (-0.014, -0.04, 0.522), (0, -0.038, 0.53), (0.014, -0.04, 0.522), (0.026, -0.044, 0.5)], 0.0045)
    F.lips([(-0.027, -0.034, 0.498), (-0.015, -0.029, 0.52), (0, -0.027, 0.528), (0.015, -0.029, 0.52), (0.027, -0.034, 0.498)], 0.0055,
           color=CRIMSON)
    F.lips([(-0.026, -0.053, 0.498), (-0.014, -0.051, 0.52), (0, -0.05, 0.53), (0.014, -0.051, 0.52), (0.026, -0.053, 0.498)], 0.0055,
           color=CRIMSON)
    F.gill(0.33, r=0.006, th0=0.4, th1=2.7, curve=0.5)
    F.eyes(0.4, 1.12, 0.048, iris="#f0c548", ring="#fbe7a2", pupil_frac=0.6, rim=0.24, rim_color=CRIMSON, sink=0.42, toe=0.28, up=0.08)
    F.make_fins(CRIMSON, gloss=180)
    RAY = "#9d1420"
    # falcate front of the dorsal, sweeping back over a long low crest to the tail
    T = lambda zz, h, dz=0.0: lo.top(zz, h) + (0, 0, dz)
    F.fin(lo.top(-0.395, -0.012), lo.top(0.24, -0.012),
          [T(-0.38, 0.03), T(-0.28, 0.05), T(-0.15, 0.055), T(-0.03, 0.06), T(0.03, 0.09, -0.02), T(0.06, 0.18, -0.09),
           T(0.09, 0.34, -0.2), T(0.15, 0.31, -0.12), T(0.2, 0.18, -0.04), T(0.235, 0.04)],
          (1, 0, 0), 0.0075, ray_color=RAY, nrays=30, scallop=0.06, wave=(0.003, 0.15))
    F.dorsal(-0.39, 0.0, [0.03, 0.045, 0.05, 0.05, 0.045, 0.035], 0.0065, th=np.pi, lean=0.2, ray_color=RAY, nrays=18, wave=(0.002, 0.08))
    # lunate tail
    F.caudal(-0.425, [(0.22, 0.26), (0.17, 0.19), (0.11, 0.1), (0.075, 0.0), (0.11, -0.1), (0.17, -0.19), (0.22, -0.26)], 0.0085,
             bend=0.0, ray_color=RAY, nrays=17, scallop=0.05, wave=(0.003, 0.15))
    # long sickle pectorals set along the mid-flank, sweeping up and back; sickle pelvics below
    for sx in (1, -1):
        a = lo.surf(0.16, sx * np.pi * 0.5, -0.01)
        bb = lo.surf(0.22, sx * np.pi * 0.47, -0.01)
        tips = [a + (0, 0.04, -0.07), a + (0, 0.11, -0.2), a + (0, 0.15, -0.31), a + (0, 0.09, -0.24), bb + (0, -0.0, -0.17),
                bb + (0, -0.04, -0.07)]
        F.fin(a, bb, tips, (sx * 1.0, -0.1, 0.22), 0.0065, ray_color=RAY, nrays=10, scallop=0.06, wave=(0.002, 0.1),
              ray_from=0.5 * (a + bb))
        a = lo.surf(0.12, sx * np.pi * 0.86, -0.01)
        bb = lo.surf(0.19, sx * np.pi * 0.86, -0.01)
        tips = [a + (sx * 0.02, -0.06, -0.05), a + (sx * 0.035, -0.17, -0.15), a + (sx * 0.035, -0.2, -0.2), bb + (sx * 0.025, -0.1, -0.12),
                bb + (sx * 0.01, -0.03, -0.03)]
        F.fin(a, bb, tips, (sx * 1.0, 0.2, 0.0), 0.0065, ray_color=RAY, nrays=10, scallop=0.06, ray_from=0.5 * (a + bb))
    F.sockets(mouth=(0, -0.038, 0.53), belly=(0, -0.31, 0.0))   # (scaled by `grow` at build time)
    return F.m


# ==============================================================================================================
# ICE SHELF
# ==============================================================================================================
# arctic char — a cold-water trout in spawning colours: mossy green back, flame-red belly, pale pink-cream spots,
# red lower fins with crisp white leading edges, adipose fin, shallow-forked tail


def arctic_char():
    F = Fish("arctic_char", res=0.0046, fin_res=0.003)
    F.fin_decimate = 2800
    BACK, FLANK, RED, RED2, SPOT, FIN, RFIN = "#4a6440", "#8d9466", "#d24f2a", "#e8743a", "#f3cdb4", "#56664a", "#d4532c"
    z = [-0.198, -0.172, -0.11, -0.04, 0.04, 0.11, 0.17, 0.212, 0.24, 0.258, 0.27]
    w = [0.0075, 0.011, 0.021, 0.033, 0.038, 0.036, 0.031, 0.024, 0.016, 0.009, 0.003]
    ht = [0.0115, 0.017, 0.035, 0.053, 0.059, 0.053, 0.043, 0.032, 0.021, 0.012, 0.004]
    hb = [0.0115, 0.017, 0.034, 0.053, 0.058, 0.052, 0.041, 0.028, 0.018, 0.01, 0.003]
    cy = [0, 0, 0, 0, 0, 0, -0.001, -0.003, -0.004, -0.005, -0.006]
    cx = [-0.016, -0.012, -0.005, 0, 0.001, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx, scales=dict(size=0.012, depth=0.0005, width=0.15, z=(-0.17, 0.17), th=(0.4, 2.6)))
    b = F.make_body(lo, FLANK, tris=5900, gloss=200)
    b.paint(above_prim(lo, 0.15, wobble=0.006, freq=25), BACK, feather=0.014)
    b.paint(above_prim(lo, 0.65), shade(BACK, 0.75), feather=0.01)
    b.paint(blotch_prim(30.0, 0.25, seed=6, region=above_prim(lo, 0.3)), "#6f8452", feather=0.003)   # worm-like vermiculation
    b.paint(below_prim(lo, -0.2, wobble=0.006, freq=25), RED, feather=0.016)
    b.paint(below_prim(lo, -0.65, wobble=0.004, freq=25), RED2, feather=0.012)
    b.paint(func_prim(lambda P: np.maximum(0.2 - P[:, 2], P[:, 1] + 0.012)), "#e6dccb", feather=0.012)   # pale throat
    F.scale_paint(shade(BACK, 0.85), shade(RED, 0.88), frac=-0.2, thresh=0.55)
    C, R = surface_spots(lo, 70, (-0.17, 0.2), (0.35, 2.1), 0.0052, seed=23, jitter=0.35)
    b.paint(spots_prim(C, R), SPOT, gloss=210, feather=0.0012)
    mouth_line(F, [(-0.016, -0.011, 0.232), (-0.009, -0.008, 0.256), (0, -0.0065, 0.27), (0.009, -0.008, 0.256), (0.016, -0.011, 0.232)], 0.0018)
    F.lips([(-0.0165, -0.0075, 0.231), (-0.0095, -0.0045, 0.255), (0, -0.003, 0.268), (0.0095, -0.0045, 0.255), (0.0165, -0.0075, 0.231)], 0.002,
           color=shade(BACK, 1.15))
    F.gill(0.2, r=0.0024, th0=0.45, th1=2.6, curve=0.7)
    F.gill(0.212, r=0.0016, th0=0.9, th1=2.25, curve=0.45)
    F.eyes(0.238, 1.2, 0.0145, iris="#d8b24e", ring="#f0dc9e", pupil_frac=0.64, rim=0.2, rim_color=shade(BACK, 0.9))
    F.make_fins(FIN, gloss=140)
    RAY = "#36452e"
    f = F.dorsal(-0.01, 0.075, [0.012, 0.03, 0.042, 0.046, 0.044], 0.0034, lean=0.35, ray_color=RAY, nrays=10, wave=(0.0012, 0.03))
    F.fins.paint(inter_prim(f, blotch_prim(80, 0.25, seed=3)), "#c9c48c", feather=0.0015)
    F.dorsal(-0.15, -0.128, [0.009, 0.012], 0.003, lean=0.7, nrays=2, scallop=0.0, ribs=0.0)   # adipose
    lower = [F.dorsal(-0.122, -0.062, [0.012, 0.02, 0.028, 0.034], 0.0031, th=np.pi, lean=0.3, nrays=8, separate=500)]
    F.caudal(-0.194, [(0.088, 0.072), (0.074, 0.05), (0.062, 0.024), (0.058, 0.0), (0.062, -0.024), (0.074, -0.05), (0.088, -0.072)],
             0.0038, bend=-0.12, ray_color=RAY, nrays=15, scallop=0.06, wave=(0.0015, 0.045))
    # red lower fins lying along the flank so they read side-on, each with the char's crisp white leading edge
    pec = [(0, -0.014, -0.02), (0, -0.026, -0.042), (0, -0.02, -0.06), (0, -0.004, -0.058)]
    lower += F.paired(0.19, np.pi * 0.7, pec, 0.003, (1, 0.45, 0.15), spread=0.014, nrays=9, separate=500)
    pel = [(0, -0.01, -0.034), (0, -0.026, -0.034), (0, -0.034, -0.016)]
    lower += F.paired(-0.01, np.pi * 0.88, pel, 0.0028, (1, 0.2, 0), spread=0.018, nrays=7, separate=500)
    for f in lower:
        fin_piece(F, f).res = 0.0017
        tint(F, f, RFIN, "#9c3218")
        edge_fin(F, f, 0.0032)
    F.sockets(mouth=(0, -0.006, 0.27), belly=(0, -0.058, 0.04))
    return F.m


# ==============================================================================================================
# crocodile icefish — a ghost of a fish: milky, glassy white with faint grey saddles, a long flat crocodile snout, big
# silvery eyes up top, wide fan pectorals, long pelvics, a smoky first dorsal


def icefish():
    F = Fish("icefish", res=0.0036, fin_res=0.0026)
    F.fin_decimate = 3800
    BASE, BACK, BELLY, BAND, FIN = "#e2e9ec", "#b3c3cf", "#f4f6f4", "#b9c8d3", "#dce6eb"
    z = [-0.205, -0.18, -0.12, -0.04, 0.04, 0.1, 0.14, 0.18, 0.22, 0.25, 0.268, 0.277]
    w = [0.0055, 0.0085, 0.017, 0.025, 0.029, 0.031, 0.03, 0.028, 0.026, 0.022, 0.015, 0.006]
    ht = [0.0085, 0.0125, 0.026, 0.036, 0.039, 0.034, 0.024, 0.0135, 0.0092, 0.0068, 0.0045, 0.002]
    hb = [0.0085, 0.0125, 0.025, 0.034, 0.036, 0.031, 0.025, 0.017, 0.012, 0.0088, 0.0058, 0.003]
    cy = [0, 0, 0, 0, 0, -0.001, -0.003, -0.006, -0.008, -0.009, -0.009, -0.009]
    cx = [-0.018, -0.013, -0.005, 0, 0.001, 0, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx)
    b = F.make_body(lo, BASE, tris=6200, gloss=235, mottle=0.03)
    b.paint(above_prim(lo, 0.3, wobble=0.004, freq=30), BACK, gloss=235, feather=0.012)
    b.paint(below_prim(lo, -0.5), BELLY, gloss=240, feather=0.012)
    # faint grey saddles and a whisper of the backbone showing through
    b.paint(bars_like(lo, [-0.15, -0.09, -0.03, 0.03, 0.09], 0.016, frac=-0.1), BAND, gloss=230, feather=0.008)
    zs = np.linspace(-0.19, 0.12, 12)
    for sx in (1, -1):
        b.paint(Tube(lo.line(zs, 1.42 * sx, 0.0), 0.0022, samples=3), "#d5dde3", feather=0.003)
    b.paint(blotch_prim(40.0, 0.35, seed=31), "#f7fafa", gloss=250, feather=0.003)   # milky glints
    b.paint(func_prim(lambda P: np.maximum(np.abs(P[:, 2] - 0.155) - 0.02, P[:, 1] + 0.004)), "#efe3df", feather=0.01)  # pale gills glow
    # the crocodile snout: flat, wide, with a long gape down each side and a slightly jutting lower jaw
    b.add(Ellipsoid((0, -0.008, 0.252), (0.017, 0.0055, 0.024)), k=0.006)
    gape = [(-0.024, -0.006, 0.17), (-0.021, -0.006, 0.215), (-0.013, -0.006, 0.255), (0, -0.0055, 0.28), (0.013, -0.006, 0.255),
            (0.021, -0.006, 0.215), (0.024, -0.006, 0.17)]
    mouth_line(F, gape, 0.0016, color="#a99ea2")
    F.lips([(x * 1.03, y + 0.0025, zz) for x, y, zz in gape], 0.0017, color="#eef2f3")
    for sx in (1, -1):  # nostrils
        b.sub(Sphere((sx * 0.007, 0.001, 0.245), 0.0018), k=0.001, color="#b9c3ca")
    F.gill(0.155, r=0.0022, th0=0.45, th1=2.6, curve=0.6)
    F.eyes(0.13, 0.58, 0.0195, iris="#bccad3", ring="#f2f5f6", pupil_frac=0.62, rim=0.2, rim_color="#d5dee4", sink=0.36, toe=0.3, up=0.3)
    F.make_fins(FIN, gloss=210, mottle=0.03)
    RAY = "#b4c0c8"
    f = F.dorsal(0.0, 0.07, [0.03, 0.05, 0.054, 0.042], 0.0028, lean=0.3, nrays=7, scallop=0.3, wave=(0.001, 0.03))
    tint(F, f, "#56616d", "#3a434c")
    F.fins.paint(f.rim(0.004), "#cbd3d8", feather=0.002)
    F.dorsal(-0.175, -0.012, [0.018, 0.028, 0.03, 0.03, 0.026, 0.02], 0.0024, lean=0.25, ray_color=RAY, nrays=16, wave=(0.001, 0.035))
    F.dorsal(-0.172, -0.03, [0.016, 0.024, 0.026, 0.025, 0.02], 0.0024, th=np.pi, lean=0.25, ray_color=RAY, nrays=14, wave=(0.001, 0.035))
    F.caudal(-0.2, [(0.04, 0.034), (0.05, 0.024), (0.055, 0.008), (0.055, -0.008), (0.05, -0.024), (0.04, -0.034)], 0.0026, bend=-0.12,
             ray_color=RAY, nrays=13, scallop=0.12, wave=(0.0012, 0.035))
    F.paired(0.1, np.pi * 0.6, [(0.016, 0.024, -0.03), (0.026, 0.008, -0.064), (0.026, -0.014, -0.074), (0.018, -0.03, -0.05)], 0.0024,
             (1, 0.35, 0), spread=0.026, ray_color=RAY, nrays=13, wave=(0.0012, 0.03))
    F.paired(0.125, np.pi * 0.93, [(0.006, -0.03, -0.02), (0.01, -0.05, -0.06), (0.008, -0.04, -0.085)], 0.0024, (1, 0.25, 0),
             spread=0.014, ray_color=RAY, nrays=6, color="#e9eef0")
    F.sockets(mouth=(0, -0.006, 0.28), belly=(0, -0.036, 0.04))
    return F.m


def bars_like(lo, zc, half, frac=0.0):
    """Soft vertical saddles over the back at z's in zc (half-width `half`), down to frac*ht below the centre line."""
    def f(P):
        d = np.full(len(P), 1e9)
        for zz in zc:
            d = np.minimum(d, np.abs(P[:, 2] - zz) - half * (1 + 0.25 * fbm(P * 40, 2, int(zz * 100) + 50)))
        z = np.clip(P[:, 2], lo.z0, lo.z1)
        lim = lo.at(z, "cy") + frac * lo.at(z, "ht")
        return np.maximum(d, lim - P[:, 1])
    return func_prim(f)


# ==============================================================================================================
# snailfish — a soft pink jelly of a tadpole: big round head, tiny eyes, a smiley little mouth, the body tapering into a
# wiggly tail wrapped in one continuous frill of fin, a sucker disc under the chin


def snailfish():
    F = Fish("snailfish", res=0.0024, fin_res=0.0018)
    F.fin_decimate = 3600
    PINK, DEEP, BELLY, FIN = "#efaab0", "#d98592", "#f8d4d2", "#f0b4b8"
    z = [-0.15, -0.128, -0.09, -0.04, 0.01, 0.05, 0.08, 0.098, 0.108, 0.112]
    w = [0.0024, 0.0042, 0.009, 0.017, 0.029, 0.037, 0.038, 0.031, 0.019, 0.007]
    ht = [0.005, 0.0085, 0.015, 0.024, 0.034, 0.04, 0.039, 0.03, 0.018, 0.007]
    hb = [0.005, 0.008, 0.014, 0.024, 0.036, 0.043, 0.042, 0.033, 0.02, 0.008]
    cy = [0.003, 0.002, 0, 0, 0, 0, 0, -0.001, -0.002, -0.003]
    cx = [0.022, 0.015, 0.006, 0.001, 0, 0, 0, 0, 0, 0]
    lo = Loft(z, w, ht, hb, cy, cx)
    b = F.make_body(lo, PINK, tris=5800, gloss=235, dents=18, mottle=0.04)
    b.paint(above_prim(lo, 0.45, wobble=0.003, freq=40), DEEP, gloss=230, feather=0.012)
    b.paint(below_prim(lo, -0.35, wobble=0.003, freq=40), BELLY, gloss=240, feather=0.012)
    b.paint(func_prim(lambda P: P[:, 2] + 0.06), shade(DEEP, 0.95), gloss=230, feather=0.03)   # rosier tail
    b.paint(blotch_prim(45.0, 0.5, seed=12), "#fbe0df", gloss=250, feather=0.003)                 # jelly glints
    # a little smile
    b.add(Ellipsoid((0, -0.006, 0.106), (0.012, 0.006, 0.006)), k=0.004)
    mouth_line(F, [(-0.011, -0.006, 0.101), (-0.006, -0.0085, 0.108), (0, -0.0092, 0.1105), (0.006, -0.0085, 0.108), (0.011, -0.006, 0.101)],
               0.0012, color="#8a3a48")
    F.lips([(-0.0115, -0.004, 0.1), (-0.006, -0.006, 0.108), (0, -0.0068, 0.111), (0.006, -0.006, 0.108), (0.0115, -0.004, 0.1)], 0.0015,
           color="#f4b6bb")
    F.gill(0.062, r=0.0013, th0=0.9, th1=2.2, curve=0.3)
    F.eyes(0.085, 0.92, 0.0078, iris="#2a2c44", ring="#5a6088", pupil_frac=0.72, rim=0.3, rim_color=PINK, toe=0.3, up=0.1)
    F.make_fins(FIN, gloss=220)
    RAY = "#d78a96"
    # one continuous frill: dorsal down the back, round the tail tip, and back along the belly
    F.long_fin(-0.145, 0.03, lambda zz: 0.015 * np.clip((zz + 0.16) / 0.05, 0.3, 1) * np.clip((0.04 - zz) / 0.04, 0.25, 1), 0.0017,
               nseg=5, rays_per=6, ray_color=RAY, wave=(0.0003, 0.02))
    F.long_fin(-0.145, -0.005, lambda zz: 0.014 * np.clip((zz + 0.16) / 0.05, 0.3, 1) * np.clip((0.0 - zz) / 0.04, 0.25, 1), 0.0017,
               th=np.pi, nseg=4, rays_per=6, ray_color=RAY, wave=(0.0003, 0.02))
    F.caudal(-0.148, [(0.016, 0.012), (0.022, 0.006), (0.024, 0.0), (0.022, -0.006), (0.016, -0.012)], 0.0016, bend=-0.9, ray_color=RAY,
             nrays=7, scallop=0.15)
    # round paddle pectorals with a fingered lower lobe
    F.paired(0.045, np.pi * 0.6, [(0, 0.02, -0.022), (0, 0.006, -0.042), (0, -0.012, -0.045), (0, -0.028, -0.036),
                                  (0, -0.04, -0.016)], 0.0019, (1, 0.3, 0.3), spread=0.026, ray_color=RAY, nrays=12, scallop=0.12,
             wave=(0.0006, 0.02))
    sd = F.m.piece("sucker", color="#f6c3c0", gloss=210, lumps=0.0004, res=0.0016, decimate=500)
    sd.add(Torus((0, -0.041, 0.055), 0.012, 0.003))
    sd.add(Cylinder((0, -0.042, 0.055), 0.012, 0.0018), k=0.002)
    F.sockets(mouth=(0, -0.0085, 0.111), belly=(0, -0.043, 0.03))
    return F.m


# ==============================================================================================================
# CRABS
# ==============================================================================================================
# velvet swimming crab — small and fierce: blue-black velvety shell with a fringed front, bright red eyes, blue-lined
# legs, the back pair flattened into swimming paddles


def velvet_crab():
    SHELL, SHELL_LT, UNDER = "#262c3e", "#3a4566", "#4a4f63"
    LEG, LEG_TOP, JOINT, BLUE, TIP = "#30364a", "#232838", "#b8502c", "#5b93ec", "#141218"
    C = Crab("velvet_crab", res=0.0024, body_c=(0, 0.05, 0), shell=SHELL, under=UNDER, gloss=70, seed=71)
    m = C.m
    b = m.piece("body", color=SHELL, gloss=38, rigid="body", lumps=0.0008, lump_freq=12, dents=10, dent_size=0.014,
                dent_depth=0.0008, mottle=0.1, res=0.0022, decimate=3900)
    C.body = b
    cc = np.array([0, 0.05, -0.004])
    b.add(Ellipsoid(cc, (0.05, 0.02, 0.04)))
    b.add(Ellipsoid(cc + (0, -0.003, 0.002), (0.052, 0.007, 0.041)), k=0.005)   # rim shelf
    b.add(Ellipsoid(cc + (0, 0.004, 0.008), (0.03, 0.017, 0.028)), k=0.016)    # gastric hump
    b.add(Ellipsoid(cc + (0, -0.011, 0.0), (0.038, 0.013, 0.031)), k=0.012, color=UNDER)
    # five sharp anterolateral teeth each side, a fringe of little teeth across the front between the eyes
    angs = np.radians(np.linspace(22, 88, 5))
    for sx in (1, -1):
        dirs = np.column_stack([sx * np.sin(angs), np.zeros(len(angs)), np.cos(angs)])
        P, N = raycast(b, cc + (0, -0.002, 0), dirs)
        for i, (p, nn) in enumerate(zip(P, N)):
            nh = _n(np.array([nn[0], 0, nn[2]]))
            fwd = _n(nh + np.array([0, 0, 0.45]))
            b.add(Capsule(p - nh * 0.002, p + fwd * (0.0055 if i < 4 else 0.0075), 0.0034, 0.0008), k=0.0016)
    for x in np.linspace(-0.014, 0.014, 8):
        p = np.array([x, 0.053, 0.037 - abs(x) * 0.25])
        b.add(Capsule(p - (0, 0, 0.002), p + (0, -0.0005, 0.0042), 0.0019, 0.0006), k=0.001)
    # grooves, thumb smears, mouthparts
    for sx in (1, -1):
        P, _ = raycast(b, cc, [(sx * 0.4, 1, 0.45), (sx * 0.5, 1, 0.15), (sx * 0.45, 1, -0.15), (sx * 0.3, 1, -0.45)])
        score(b, P + (0, 0.001, 0), r=0.0016, k=0.002, samples=4)
    P, _ = raycast(b, cc, [(-0.3, 1, -0.1), (0, 1, -0.17), (0.3, 1, -0.1)])
    score(b, P + (0, 0.001, 0), r=0.0015, k=0.002, samples=4)
    P, _ = raycast(b, cc, [(-0.6, 0.8, -0.4), (0.7, 0.6, 0.25)])
    thumbprints(b, P + (0, 0.005, 0), 0.008)
    for sx in (1, -1):
        b.add(Ellipsoid((sx * 0.005, 0.042, 0.032), (0.0048, 0.007, 0.0028), rot=(-35, 0, sx * 6)), k=0.002, color="#5a5268")
    b.paint(Box((0, 0.042, 0.034), (0.0009, 0.006, 0.004), rot=(-35, 0, 0)), "#120f16", feather=0.0008)
    # velvet: fine pile = dense speckle, a soft blue-brown bloom, matte
    b.paint(blotch_prim(260.0, 0.35, seed=3, octaves=1), "#4a4a5a", gloss=40, feather=0.0006)
    b.paint(blotch_prim(18.0, 0.15, seed=5, region=HalfSpace((0, 0.05, 0), (0, -1, 0))), SHELL_LT, gloss=50, feather=0.01)
    b.paint(blotch_prim(26.0, 0.3, seed=9, region=HalfSpace((0, 0.05, 0), (0, -1, 0))), "#5a4a52", gloss=45, feather=0.01)
    b.paint(cavity_prim(b, 0.003, 0.05), "#11131b", gloss=40, feather=0.08)
    # the red devil eyes
    C.eyes(orbit=(0.011, 0.054, 0.03), ec=(0.017, 0.064, 0.04), r=0.0072, stalk_r=0.003, iris="#e0281f", ring="#ff6a4a",
           pupil_frac=0.42)
    # walking legs: three pairs, then the flattened paddles
    phis = [44, 16, -12, -40]
    for i, phi in enumerate(phis):
        sc = [0.92, 1.0, 0.96, 0.88][i]
        rys = [(0.035, 0.04), (0.052, 0.043), (0.052 + 0.03 * sc, 0.054), (0.052 + 0.042 * sc, 0.05),
               (0.052 + 0.058 * sc, 0.026), (0.052 + 0.066 * sc, 0.0)]
        if i == 3:   # paddles held up and back, off the ground
            rys = [(0.035, 0.04), (0.05, 0.044), (0.075, 0.056), (0.086, 0.058), (0.098, 0.052), (0.112, 0.05)]
        for sx, s in ((1, "R"), (-1, "L")):
            jit = [C.rng.normal(0, 0.0012, 3) * (1, 0.4, 1) for _ in range(6)]
            pts = leg_pts(sx, phi, rys, sweep=5.0 * np.sign(phi) if i != 1 else 2, jitter=jit)
            rad = [0.0068, 0.0072, 0.0066, 0.0058, 0.0046, 0.001] if i < 3 else [0.0068, 0.0072, 0.007, 0.0062, 0.0052, 0.0028]
            lp = C.leg(f"leg{i}_{s}", pts, rad, flat=0.55 if i < 3 else 0.42, top=LEG_TOP, joint=JOINT, tip=TIP, color=LEG, dec=420,
                       gloss=80)
            # the bright blue lines along each segment
            for a, c2 in zip(pts[1:-2], pts[2:-1]):
                v = _n(UP - _n(c2 - a) * (UP @ _n(c2 - a)))
                lp.paint(Capsule(a + v * 0.0042 + (c2 - a) * 0.12, c2 + v * 0.0042 - (c2 - a) * 0.12, 0.0019), BLUE, gloss=160, feather=0.0008)
            if i == 3:  # flatten the dactyl into a fringed oval paddle
                d = _n(pts[-1] - pts[-2])
                side = _n(np.cross(d, UP))
                pc = 0.5 * (pts[-1] + pts[-2]) + d * 0.004
                R = np.column_stack([side, np.cross(d, side), d])
                lp.add(Ellipsoid(pc, (0.0016, 0.009, 0.013), rot=R), k=0.002, color="#3a3f58")
                lp.paint(Ellipsoid(pc, (0.004, 0.0095, 0.0135), rot=R), "#3a3f58", feather=0.001)
                lp.paint(inter_prim(Ellipsoid(pc, (0.004, 0.0095, 0.0135), rot=R), not_prim(Ellipsoid(pc, (0.004, 0.0078, 0.0115), rot=R))),
                         "#d8c7a8", gloss=60, feather=0.0008)   # pale fringe of setae
                lp.paint(Ellipsoid(pc, (0.004, 0.003, 0.009), rot=R), BLUE, gloss=150, feather=0.001)
    # claws: velvety, ridged with blue, dark fingers
    for sx in (1, -1):
        S = (sx * 0.028, 0.042, 0.026)
        E = (sx * 0.05, 0.046, 0.04)
        W = (sx * 0.05, 0.048, 0.06)
        H = (sx * 0.032, 0.048, 0.082)
        arm, dac = C.claw(sx, S, E, W, H, r_m=0.0074, r_c=0.008, r_p=0.0145, finger_len=0.024, finger_r=0.0048, top=LEG_TOP, joint=JOINT,
                          finger="#1b1d27", tip="#e9e2d2", palm_flat=0.66, dec=(900, 300), res=0.002, teeth=3, knobs=(5, 0.0022),
                          spine_color=BLUE)
        pc = 0.5 * (np.asarray(W) + np.asarray(H))
        for dy in (0.004, -0.002):
            arm.paint(Capsule(np.asarray(W) + (0, 0.009 + dy, 0), np.asarray(H) + (0, 0.009 + dy, 0), 0.0012), BLUE, gloss=150, feather=0.0008)
        arm.paint(blotch_prim(220.0, 0.35, seed=4, octaves=1), "#4a4a5a", gloss=40, feather=0.0006)
    m.socket("belly", "body", (0, 0.036, -0.004), rot=(180, 0, 0))
    m.socket("top", "body", (0, 0.072, -0.004))
    return m


# ==============================================================================================================
# decorator crab — a gangly spider crab with a pear-shaped, horned shell it has dressed up in snippets of kelp,
# orange and yellow sponge, a red weed frond and a pink anemone; long thin legs, small claws


def decorator_crab():
    SHELL, SHELL_DK, UNDER = "#9a7650", "#6e5134", "#d9bf98"
    LEG, LEG_TOP, JOINT, TIP = "#b48a5e", "#8d6644", "#e2c49a", "#4a3324"
    C = Crab("decorator_crab", res=0.0026, body_c=(0, 0.08, 0), shell=SHELL, under=UNDER, gloss=110, seed=83)
    m = C.m
    b = m.piece("body", color=SHELL, gloss=110, rigid="body", lumps=0.001, lump_freq=10, dents=8, dent_size=0.016,
                dent_depth=0.001, mottle=0.08, res=0.0024, decimate=2500)
    C.body = b
    cc = np.array([0, 0.084, -0.01])
    # pear-shaped carapace narrowing to a forked rostrum
    b.add(Ellipsoid(cc + (0, 0, -0.008), (0.046, 0.03, 0.05)))
    b.add(Ellipsoid(cc + (0, 0.002, 0.034), (0.026, 0.022, 0.034)), k=0.02)
    b.add(Ellipsoid(cc + (0, -0.016, 0.0), (0.034, 0.014, 0.04)), k=0.012, color=UNDER)
    for sx in (1, -1):
        b.add(Capsule(cc + (sx * 0.004, 0.006, 0.06), cc + (sx * 0.011, 0.012, 0.092), 0.0042, 0.0014), k=0.003)   # rostral horns
        b.add(Capsule(cc + (sx * 0.02, 0.008, 0.038), cc + (sx * 0.03, 0.014, 0.046), 0.0035, 0.001), k=0.002)    # postorbital spine
    # knobbly tubercles and little hooked setae (velcro for its costume)
    rng = np.random.default_rng(9)
    dirs = rng.normal(size=(46, 3))
    dirs[:, 1] = np.abs(dirs[:, 1]) * 1.3 + 0.2
    P, N = raycast(b, cc, dirs)
    for p, nn in zip(P, N):
        r = rng.uniform(0.0022, 0.0034)
        b.add(Sphere(p + nn * r * 0.2, r), k=0.0016)
    for p, nn in zip(*raycast(b, cc, rng.normal(size=(30, 3)) * (1, 0.4, 1) + (0, 0.8, 0))):
        hook = _n(nn + rng.normal(0, 0.3, 3))
        b.add(Capsule(p, p + hook * 0.006, 0.0011, 0.0005), k=0.0008, color="#c8a878")
    for sx in (1, -1):
        P, _ = raycast(b, cc, [(sx * 0.3, 1, 0.5), (sx * 0.45, 1, 0.1), (sx * 0.35, 1, -0.3)])
        score(b, P + (0, 0.001, 0), r=0.0018, k=0.002, samples=4)
    b.paint(HalfSpace(cc + (0, -0.01, 0), (0, 1, 0)), UNDER, feather=0.006)
    b.paint(inter_prim(blotch_prim(30, 0.1, seed=4), HalfSpace(cc, (0, -1, 0))), SHELL_DK, feather=0.01)
    b.paint(cavity_prim(b, 0.004, 0.05), shade(SHELL_DK, 0.75), feather=0.08)
    for sx in (1, -1):
        b.add(Ellipsoid((sx * 0.006, 0.07, 0.052), (0.005, 0.008, 0.003), rot=(-35, 0, sx * 6)), k=0.002, color="#d8b58a")
    b.paint(Box((0, 0.07, 0.054), (0.001, 0.007, 0.005), rot=(-35, 0, 0)), "#3b2326", feather=0.001)
    C.eyes(orbit=(0.013, 0.092, 0.045), ec=(0.02, 0.104, 0.052), r=0.0078, stalk_r=0.0032, iris="#1e1416", ring="#3a2a28", pupil_frac=0.72)

    # --- the costume ------------------------------------------------------------------------------------------
    deco = m.piece("costume", color="#e8892e", gloss=60, rigid="body", lumps=0.0012, lump_freq=40, dents=6, dent_size=0.008,
                   dent_depth=0.0008, mottle=0.12, res=0.0018, decimate=1700)
    top = lambda x, zz: raycast(b, cc, [(x, 1.0, zz)])
    # orange sponge cushion on the back, pitted with oscula
    p, nn = top(-0.25, -0.5)
    sp = p[0] + nn[0] * 0.006
    deco.add(Ellipsoid(sp, (0.026, 0.014, 0.022), rot=(0, 20, 8)).lumpy(0.0025, 80, 3))
    for q in (sp + (0.009, 0.013, 0.004), sp + (-0.01, 0.012, -0.006), sp + (0.0, 0.016, -0.011), sp + (-0.004, 0.011, 0.01)):
        deco.add(Capsule(sp, q, 0.0058, 0.005), k=0.005)
        deco.sub(Sphere(q + (0, 0.0045, 0), 0.0028), k=0.001, color="#a24a1a")
    for q in rng.normal(0, 1, (26, 3)):
        deco.sub(Sphere(sp + _n(q) * np.array([0.026, 0.014, 0.022]), 0.0013), k=0.0005)
    # yellow sponge knob up front-left
    p, nn = top(0.35, 0.35)
    ys = p[0] + nn[0] * 0.004
    deco.add(Sphere(ys, 0.011).lumpy(0.0018, 90, 5), k=0.003, color="#e4c33c")
    deco.add(Capsule(ys, ys + (0.004, 0.014, 0.003), 0.0072, 0.0055), k=0.003, color="#e4c33c")
    deco.add(Capsule(ys, ys + (-0.006, 0.011, 0.004), 0.006, 0.0048), k=0.003, color="#e4c33c")
    deco.sub(Sphere(ys + (0.004, 0.0195, 0.003), 0.0026), k=0.001, color="#8d6a12")
    deco.sub(Sphere(ys + (-0.006, 0.0155, 0.004), 0.0022), k=0.001, color="#8d6a12")
    # a pink anemone on the right shoulder: column + ring of stubby tentacles
    p, nn = top(-0.55, 0.15)
    an = p[0] + nn[0] * 0.002
    deco.add(Capsule(an, an + nn[0] * 0.01, 0.007, 0.0075), k=0.002, color="#e595b0")
    crown = an + nn[0] * 0.011
    upv = _n(nn[0])
    s1 = _n(np.cross(upv, [0.2, 0.1, 0.97]))
    s2 = np.cross(upv, s1)
    for k in range(10):
        a = k / 10 * TAU
        d = np.cos(a) * s1 + np.sin(a) * s2
        deco.add(Capsule(crown + d * 0.005, crown + d * 0.011 + upv * 0.008, 0.002, 0.0012), k=0.0008, color="#f2b4c8")
    deco.paint(Sphere(crown + upv * 0.0005, 0.004), "#b04a6a", feather=0.001)
    deco.paint(blotch_prim(140, 0.3, seed=8), "#c5641c", feather=0.002)
    # kelp snippets: ribbons hooked on the back and rostrum, trailing off the sides
    kelp = m.piece("kelp", color=CP["kelp"], gloss=150, rigid="body", lumps=0.0006, lump_freq=40, mottle=0.1, res=0.0018, decimate=1100)
    from catch_junk import ribbon as jribbon
    p, nn = top(0.3, -0.45)
    k0 = p[0] + nn[0] * 0.002
    jribbon(kelp, [k0, k0 + (0.012, 0.008, -0.006), k0 + (0.03, 0.004, -0.018), k0 + (0.045, -0.012, -0.03), k0 + (0.052, -0.035, -0.036),
                   k0 + (0.055, -0.055, -0.03)], [0.009, 0.014, 0.016, 0.015, 0.012, 0.007], 0.0012, up=(0, 1, 0.3), ruffle=0.0014)
    p, nn = top(-0.45, -0.2)
    k2 = p[0] + nn[0] * 0.002
    jribbon(kelp, [k2, k2 + (-0.014, 0.006, 0.002), k2 + (-0.032, -0.004, 0.006), k2 + (-0.044, -0.024, 0.004), k2 + (-0.048, -0.046, -0.002)],
            [0.008, 0.013, 0.015, 0.013, 0.007], 0.0012, up=(0, 1, 0), ruffle=0.0014)
    p, nn = top(-0.1, 0.1)
    k1 = p[0] + nn[0] * 0.002
    jribbon(kelp, [k1, k1 + (-0.008, 0.014, 0.004), k1 + (-0.02, 0.02, 0.012), k1 + (-0.032, 0.014, 0.022)], [0.007, 0.011, 0.011, 0.006],
            0.0011, up=(0.3, 1, 0), ruffle=0.0012)
    rs = cc + (0.0, 0.016, 0.07)
    jribbon(kelp, [rs, rs + (0.006, 0.01, 0.006), rs + (0.016, 0.012, 0.004), rs + (0.026, 0.004, 0.0)], [0.004, 0.005, 0.005, 0.003],
            0.001, up=(0, 1, 0), ruffle=0.001)
    kelp.paint(blotch_prim(50, 0.2, seed=6), CP["kelp_dk"], feather=0.05)
    kelp.paint(blotch_prim(70, 0.45, seed=7), "#8f9a3e", feather=0.02)
    # a red weed frond (branching) at the back
    weed = m.piece("redweed", color="#b8403c", gloss=120, rigid="body", lumps=0.0004, mottle=0.1, res=0.0014, decimate=480)
    p, nn = top(0.05, -0.9)
    w0 = p[0] + nn[0] * 0.001
    stem = [w0, w0 + (0.002, 0.012, -0.004), w0 + (0.0, 0.022, -0.01), w0 + (-0.003, 0.03, -0.018)]
    weed.add(Tube(stem, [0.0018, 0.0016, 0.0013, 0.001], samples=4))
    for j, (o, d) in enumerate(((1, (0.008, 0.006, -0.002)), (2, (-0.008, 0.007, -0.003)), (2, (0.006, 0.008, -0.008)), (3, (-0.006, 0.004, -0.007)))):
        a0 = np.asarray(stem[o], float)
        weed.add(Tube([a0, a0 + np.asarray(d) * 0.6, a0 + np.asarray(d)], [0.0012, 0.001, 0.0008], samples=3), k=0.0008)
        weed.add(Sphere(a0 + np.asarray(d), 0.0016), k=0.0008)

    # long gangly walking legs (four pairs, first pair longest), spiny-hairy
    phis = [50, 20, -10, -38]
    for i, phi in enumerate(phis):
        sc = [1.12, 1.0, 0.9, 0.8][i]
        rys = [(0.03, 0.074), (0.046, 0.078), (0.046 + 0.07 * sc, 0.118), (0.046 + 0.09 * sc, 0.114),
               (0.046 + 0.15 * sc, 0.045), (0.046 + 0.17 * sc, 0.0)]
        for sx, s in ((1, "R"), (-1, "L")):
            jit = [C.rng.normal(0, 0.003, 3) * (1, 0.4, 1) for _ in range(6)]
            pts = leg_pts(sx, phi, rys, sweep=4.0 * np.sign(phi), jitter=jit)
            rad = [0.0066, 0.0066, 0.006, 0.0052, 0.0043, 0.0013]
            lp = C.leg(f"leg{i}_{s}", pts, rad, flat=0.8, top=LEG_TOP, joint=JOINT, tip=TIP, color=LEG, res=0.0021, dec=580,
                       spines=(2, 0.004, 0.0011), spine_color="#d9bd93")
            if (i, s) in ((1, "L"), (3, "R")):   # a strand of weed snagged on a leg
                q = pts[2] + (pts[3] - pts[2]) * 0.4
                lp.add(Tube([q, q + (sx * 0.004, -0.008, 0.002), q + (sx * 0.002, -0.018, -0.002)], [0.0016, 0.0016, 0.001], samples=3),
                       k=0.001, color=CP["kelp"])
    # little slender claws held forward
    for sx in (1, -1):
        S = (sx * 0.022, 0.07, 0.03)
        E = (sx * 0.045, 0.076, 0.055)
        W = (sx * 0.042, 0.074, 0.085)
        H = (sx * 0.026, 0.07, 0.108)
        C.claw(sx, S, E, W, H, r_m=0.0058, r_c=0.0062, r_p=0.0098, finger_len=0.026, finger_r=0.0036, top=LEG_TOP, joint=JOINT,
               finger="#d8b48a", tip=TIP, palm_flat=0.72, dec=(640, 220), res=0.0019, teeth=3)
    m.socket("belly", "body", (0, 0.062, -0.01), rot=(180, 0, 0))
    m.socket("top", "body", tuple(sp + (0, 0.012, 0)))
    return m


# ==============================================================================================================
# blue king crab — the Ice Shelf's king crab: the king-crab sculpt in dusty slate blue, cream underneath, orange-kissed
# spines and joints, a touch bigger and spinier than the red king


def blue_king():
    return king("blue_king", 1.04, SHELL="#4c6683", SHELL_DK="#2f435b", UNDER="#e4d6bd", LEG_TOP="#45607d", JOINT="#e0b07c",
                SPINE_TIP="#e8874a", gloss=150, n_spines=54, spine_len=0.021, spine_r=0.0068, seed=61,
                leg_spines=(3, 0.0145, 0.0048))


MODELS = {
    "fish/john_dory": john_dory,
    "fish/gurnard": gurnard,
    "fish/pollock": pollock,
    "crabs/velvet_crab": velvet_crab,
    "fish/kelp_greenling": kelp_greenling,
    "fish/garibaldi": garibaldi,
    "fish/opah": opah,
    "crabs/decorator_crab": decorator_crab,
    "fish/arctic_char": arctic_char,
    "fish/icefish": icefish,
    "fish/snailfish": snailfish,
    "crabs/blue_king": blue_king,
}
