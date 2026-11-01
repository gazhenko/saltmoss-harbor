"""Rosa and Rollo, the Otter Twins — sea otters on Nell's scale, darker brown with pale cream faces, white chef's
toques and red-checked gingham aprons; they run a travelling chowder stall. Rosa: a red rose pinned to her toque,
eyelash flicks, a steel ladle. Rollo: whiskers curled up like a handlebar moustache, bushier brows, a tea towel
tucked in his apron strings and a balloon whisk. Mirror-image hat tilts (they finish each other's sentences).
1.15 m to the head; the toques stand a little above."""
import numpy as np
from clay import *
from kit import *
from kit_chars import *
from tern import blotches

FUR = "#4f2f20"
FUR_DK = "#331e14"
FUR_LT = "#6e4732"
CREAM = "#efe1c6"
CREAM_DK = "#d0b892"
NOSE = "#1d191a"
PAD = "#2f1d16"
CHECK_W = "#f0eadc"
CHECK_M = "#d8675d"
CHECK_R = "#b02b24"
HAT = "#f4f0e7"
HAT_DK = "#d9d2c3"
STEEL = "#bcc2c9"
STEEL_DK = "#6c727c"
WOOD = "#9a6a3e"

EYE_C = (0.084, 0.922, 0.183)
EYE_R = 0.032

VARIANTS = {
    "rosa": dict(name="rosa", tilt=(-6, 0, 9), lashes=True, curls=False, brow_scale=0.24, seed=1, tool="ladle", flower=True, towel=False),
    "rollo": dict(name="rollo", tilt=(-6, 0, -9), lashes=False, curls=True, brow_scale=0.3, seed=2, tool="whisk", flower=False, towel=True),
}


def build_rosa():
    return build(VARIANTS["rosa"])


def build_rollo():
    return build(VARIANTS["rollo"])


MODELS = {"chars/rosa": build_rosa, "chars/rollo": build_rollo}


def build(V):
    m = Model(V["name"], res=0.0065)
    m.weight_softness = 0.025
    biped_rig(m, hip_y=0.34, chest_y=0.58, neck_y=0.7, head_y=0.8, shoulder_x=0.16, shoulder_y=0.62, hand_y=0.37,
              hip_x=0.1, knee_y=0.15, foot_y=0.05, foot_z=0.04, elbow_out=0.075, head_z=0.03,
              tail=((0, 0.24, -0.17), (0, 0.11, -0.34)))
    face_bones(m, EYE_C, EYE_R, brow_up=1.4, mouth_c=(0, 0.768, 0.21), hat_c=(0, 1.0, 0.03))

    body = fur_body(m, V)
    f = body._eval_shape
    face_parts(m, V)
    bk = dict(length=1.7, thick=V["brow_scale"], lift=1.45, tilt=-2 if V["curls"] else 6, forward=0.3)
    face(m, EYE_C, EYE_R, lid=CREAM, brow_col=FUR_DK, look=(0, 0.0, 1), pupil_frac=0.56, toe_in=4, brow_kw=bk,
         blush_c=(0.13, 0.85, 0.17), blush_r=0.026, blush_on=f)
    mouths(m, c=np.array([0.0, 0.768, 0.212]), w=0.066, lip="#4a2622", normal=(0, -0.35, 1), lip_r=0.0055)
    arms(m, V)
    legs(m)
    tail(m)
    apron(m, f, V)
    toque(m, V)
    tool(m, V)
    budget(m, {"body": 15000, "apron": 12000, "pocket": 1600, "towel": 1600, "toque": 6500, "rose": 2400, "muzzle": 2200, "nose": 700,
               "whiskers": 1800, "lashes": 500, "arm_*": 2000, "leg_*": 1000, "foot_*": 1400, "tail": 2400, "ears": 1000,
               "ladle": 1600, "whisk": 2400,
               "eyeball_*": 900, "lidhalf_*": 900, "lidclosed_*": 900, "eyehappy_*": 900, "pupil_*": 600,
               "brow_*": 500, "blush_*": 300, "mouth_*": 700})

    m.socket("prop_R", "hand_R", (0.24, 0.33, 0.07))
    m.socket("bust", "head", (0, 0.88, 0.2))
    m.socket("talk", "head", (0, 1.46, 0.03))
    return m


def fur_body(m, V):
    b = xpiece(m, "body", color=FUR, bone="spine", lumps=0.0022, lump_freq=8, dents=20, dent_size=0.03, dent_depth=0.003, seed=V["seed"] * 7)
    b.add(Ellipsoid((0, 0.32, -0.01), (0.222, 0.2, 0.195)), bone="hips")
    b.add(Ellipsoid((0, 0.45, 0.0), (0.215, 0.2, 0.19)), k=0.08, bone="spine")
    b.add(Ellipsoid((0, 0.6, 0.012), (0.18, 0.13, 0.165)), k=0.08, bone="chest")
    b.add(Ellipsoid((0, 0.72, 0.02), (0.15, 0.08, 0.14)), k=0.07, bone="neck")
    b.add(Ellipsoid((0, 0.89, 0.03), (0.215, 0.182, 0.185)), k=0.08, bone="head")
    b.add(Ellipsoid((0, 0.84, 0.07), (0.235, 0.128, 0.158)), k=0.06, bone="head")
    for sx in (-1, 1):
        b.sub(Sphere((sx * EYE_C[0], EYE_C[1], EYE_C[2] + 0.012), EYE_R * 1.05), k=0.02)
    # cream face mask (a touch larger than Nell's), throat and chest
    b.paint(Ellipsoid((0, 0.84, 0.13), (0.2, 0.15, 0.125)), CREAM, feather=0.03)
    b.paint(Ellipsoid((0, 0.72, 0.1), (0.125, 0.09, 0.1)), CREAM, feather=0.035)
    b.paint(Ellipsoid((0, 0.6, 0.14), (0.12, 0.12, 0.08)), CREAM_DK, feather=0.04)
    b.paint(Ellipsoid((0, 0.98, 0.12), (0.12, 0.05, 0.08)), mix(CREAM, FUR, 0.5), feather=0.04)

    def head_flow(P):
        d = P - np.array([0, 0.86, 0.3])
        w = np.clip((P[:, 1] - 0.7) / 0.08, 0, 1)[:, None]
        return d * w + np.array([0, -1.0, 0]) * (1 - w)
    b.detail(strokes((0, 0.6, 0.0), (0.21, 0.42, 0.19), cells=22, length=1.0, width=0.0058, flow=head_flow, jitter=18, ridge=0.25,
                     region=Func(lambda P: -Ellipsoid((0, 0.83, 0.16), (0.12, 0.09, 0.08))(P), (-1, -1, -1), (1, 1, 1)), seed=6 + V["seed"]),
             depth=0.0012, darken=0.1)
    return b


def face_parts(m, V):
    mz = xpiece(m, "muzzle", color=CREAM, rigid="head", res=0.0042, lumps=0.0012, dents=4, dent_size=0.015, dent_depth=0.0015)
    for sx in (-1, 1):
        mz.add(Ellipsoid((sx * 0.045, 0.822, 0.196), (0.064, 0.051, 0.05), rot=(0, sx * 14, sx * -12)), k=0.02)
    mz.add(Ellipsoid((0, 0.772, 0.168), (0.05, 0.03, 0.042)), k=0.03)
    mz.sub(Capsule((0, 0.84, 0.25), (0, 0.79, 0.245), 0.006), k=0.006)
    for sx in (-1, 1):
        for row, (y, n) in enumerate(((0.84, 3), (0.822, 4), (0.804, 4))):
            for i in range(n):
                x = sx * (0.03 + i * 0.016 + row * 0.005)
                p0, _ = onsurf(mz._eval_shape, [(x, y, 0.26)])
                mz.sub(Sphere(p0[0], 0.0026), k=0.0015, color=CREAM_DK)
    nose = m.piece("nose", color=NOSE, gloss=210, rigid="head", res=0.0035, lumps=0.0006, mottle=0.03)
    nose.add(Ellipsoid((0, 0.866, 0.232), (0.04, 0.024, 0.027), rot=(-12, 0, 0)))
    nose.add(Ellipsoid((0, 0.854, 0.236), (0.022, 0.017, 0.02)), k=0.012)
    for sx in (-1, 1):
        nose.sub(Ellipsoid((sx * 0.016, 0.86, 0.258), (0.008, 0.005, 0.008), rot=(20, sx * 25, 0)), k=0.003, color="#0d0b0b")
    nose.add(Sphere((-0.012, 0.877, 0.251), 0.005), k=0.003, color="#5a5455", gloss=255)
    w = m.piece("whiskers", color="#f1e9d8", gloss=80, rigid="head", res=0.0024, lumps=0.0, mottle=0.03, ao=False)
    for sx in (-1, 1):
        for i, (y, ang, ln) in enumerate(((0.83, 14, 0.13), (0.815, 2, 0.15), (0.8, -10, 0.13))):
            a = np.array([sx * 0.08, y + 0.006, 0.215])
            d = np.array([sx * np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0.25])
            d /= np.linalg.norm(d)
            if not V["curls"]:
                mid = a + d * ln * 0.55 + np.array([0, 0.008, 0])
                end = a + d * ln + np.array([0, -0.012, -0.01])
                w.add(Tube([a, mid, end], [0.0034, 0.0028, 0.0016], samples=6), k=0.002)
            else:
                # handlebar: sweep out, then roll up into a little curl
                L = ln * 0.75
                pts = [a, a + d * L * 0.5 + np.array([0, -0.006, 0]), a + d * L]
                c = a + d * L + np.array([0, 0.016, 0.0])
                r = 0.016 - i * 0.002
                for t in np.linspace(-np.pi / 2, np.pi * 1.25, 9)[1:]:
                    pts.append(c + np.array([sx * np.cos(t) * r, np.sin(t) * r, 0.0]) * (1 - 0.25 * (t + np.pi / 2) / (np.pi * 1.75)))
                w.add(Tube(pts, [0.0038] + [0.0032] * (len(pts) - 2) + [0.002], samples=4), k=0.002)
    ears = m.piece("ears", color=FUR, rigid="head", res=0.0045, lumps=0.0012, dents=2)
    for sx in (-1, 1):
        c = np.array([sx * 0.194, 0.925, -0.025])
        R = euler((0, sx * 60, sx * -15))
        ears.add(Ellipsoid(c, (0.036, 0.04, 0.02), rot=R))
        ears.sub(Ellipsoid(c + R @ np.array([0, -0.004, 0.016]), (0.022, 0.026, 0.012), rot=R), k=0.008, color=FUR_DK)
    if V["lashes"]:
        la = m.piece("lashes", color="#1c1617", gloss=60, rigid="head", res=0.0022, lumps=0.0, mottle=0.0, ao=False)
        ex, ey, ez = EYE_C
        for sx in (-1, 1):
            for j, ang in enumerate((25, 45, 65)):
                q = np.radians(ang)
                base = np.array([sx * (ex + np.cos(q) * EYE_R * 0.95), ey + np.sin(q) * EYE_R * 0.95, ez + 0.012])
                tip = base + np.array([sx * np.cos(q) * 0.016, np.sin(q) * 0.012 + 0.004, 0.004])
                la.add(Tube([base, (base + tip) / 2 + np.array([0, 0.003, 0]), tip], [0.0024, 0.0019, 0.0012], samples=4), k=0.001)


def arms(m, V):
    for sx, s in ((-1, "L"), (1, "R")):
        a = xpiece(m, f"arm_{s}", color=FUR, bone=f"elbow_{s}", res=0.0055, lumps=0.0022, dents=4, dent_size=0.02)
        sh = np.array([sx * 0.15, 0.625, 0.01])
        el = np.array([sx * 0.225, 0.505, 0.03])
        wr = np.array([sx * 0.25, 0.405, 0.05])
        a.add(Sphere(sh + (sx * 0.01, -0.01, 0), 0.062), bone=f"arm_{s}")
        a.add(Capsule(sh, el, 0.058, 0.05), k=0.03, bone=f"arm_{s}")
        a.add(Capsule(el, wr, 0.05, 0.045), k=0.03, bone=f"elbow_{s}")
        pc = np.array([sx * 0.258, 0.36, 0.06])
        a.add(Ellipsoid(pc, (0.045, 0.052, 0.042), rot=(10, 0, sx * -8)), k=0.025, bone=f"hand_{s}")
        for i in range(4):
            t = (i - 1.5) * 0.019
            a.add(Sphere(pc + np.array([sx * 0.006, -0.042, t + 0.004]), 0.0145), k=0.01, bone=f"hand_{s}")
        a.paint(Ellipsoid(pc + np.array([-sx * 0.03, -0.01, 0]), (0.02, 0.04, 0.035)), PAD, gloss=60, feather=0.012)
        a.detail(strokes((sx * 0.2, 0.5, 0.03), (0.08, 0.16, 0.08), cells=7, length=1.0, width=0.0055, flow=(0, -1, 0), ridge=0.25, seed=11 + int(sx)),
                 depth=0.0012, darken=0.1)


def legs(m):
    for sx, s in ((-1, "L"), (1, "R")):
        lg = xpiece(m, f"leg_{s}", color=FUR, bone=f"knee_{s}", res=0.0055, lumps=0.002)
        lg.add(Capsule((sx * 0.1, 0.27, 0.0), (sx * 0.105, 0.15, 0.02), 0.075, 0.064), bone=f"leg_{s}")
        lg.add(Capsule((sx * 0.105, 0.15, 0.02), (sx * 0.11, 0.06, 0.04), 0.064, 0.05), k=0.03, bone=f"knee_{s}")
        ft = xpiece(m, f"foot_{s}", color="#3c2519", gloss=55, rigid=f"foot_{s}", res=0.0048, lumps=0.0018, dents=3, dent_size=0.015)
        base = np.array([sx * 0.115, 0.03, 0.07])
        ft.add(Ellipsoid(base + (0, 0.008, -0.025), (0.06, 0.032, 0.065)))
        for t in np.linspace(-1, 1, 5):
            ang = np.radians(t * 24 + sx * 8)
            tip = base + np.array([np.sin(ang) * 0.1, -0.012, np.cos(ang) * 0.1])
            ft.add(Capsule(base + (0, 0.004, -0.01), tip, 0.019, 0.013), k=0.015)
        ft.add(Ellipsoid(base + (0, -0.008, 0.045), (0.085, 0.01, 0.06)), k=0.015)
        ft.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.003)


def tail(m):
    t = xpiece(m, "tail", color=FUR, bone="tail2", res=0.006, lumps=0.0025, dents=5)
    pts = np.array([(0, 0.3, -0.11), (0, 0.22, -0.21), (0, 0.13, -0.3), (0, 0.075, -0.38), (0, 0.05, -0.46)])
    rad = [0.09, 0.088, 0.075, 0.055, 0.032]
    P, R = catmull(pts, np.array(rad), 6)
    n = len(P)
    t.add(Squash(Tube(P[: n // 2 + 1], R[: n // 2 + 1]), (0, 0.2, -0.25), (1.25, 0.82, 1.0)), bone="tail")
    t.add(Squash(Tube(P[n // 2:], R[n // 2:]), (0, 0.1, -0.4), (1.3, 0.7, 1.0)), k=0.02, bone="tail2")
    t.add(Ellipsoid((0, 0.3, -0.12), (0.1, 0.09, 0.08)), k=0.04, bone="hips")
    t.detail(strokes((0, 0.2, -0.3), (0.1, 0.18, 0.25), cells=10, length=1.0, width=0.0045,
                     flow=lambda P: np.tile([0, -0.6, -1.0], (len(P), 1)), ridge=0.25, seed=14), depth=0.0012, darken=0.1)
    t.paint(Ellipsoid((0, 0.05, -0.46), (0.06, 0.05, 0.07)), FUR_DK, feather=0.04)


def gingham(p, period=0.034, region=None):
    """Red-and-white gingham: half-tone where one set of stripes runs, full red where they cross."""
    v = bands((1, 0, 0), period=period, width=0.5, offset=0.004, soft=0.1, region=region)
    h = bands((0, 1, 0), period=period, width=0.5, offset=0.011, soft=0.1, region=region)
    p.pattern(lambda P: np.maximum(v(P), h(P)), CHECK_M)
    p.pattern(lambda P: v(P) * h(P), CHECK_R)


def apron(m, f, V):
    drape = Ellipsoid((0, 0.3, 0.025), (0.225, 0.42, 0.197))
    base = union_sdf([f, drape], 0.04)
    a = xpiece(m, "apron", color=CHECK_W, bone="hips", res=0.0045, lumps=0.0015, dents=10, dent_size=0.02, dent_depth=0.002, mottle=0.04)
    a.add(Shell(base, -0.004, 0.009, Poly2D([(-0.21, 0.33), (0.21, 0.33), (0.24, 0.12), (0.0, 0.108), (-0.24, 0.12)], depth=(0.0, 0.5)), round=0.007), bone="hips")
    a.add(Shell(base, -0.004, 0.009, Poly2D([(-0.205, 0.44), (0.205, 0.44), (0.21, 0.31), (-0.21, 0.31)], depth=(0.0, 0.5)), round=0.007), k=0.004, bone="spine")
    a.add(Shell(f, -0.004, 0.009, Poly2D([(-0.1, 0.635), (0.1, 0.635), (0.13, 0.43), (-0.13, 0.43)], depth=(0.05, 0.5)), round=0.007), k=0.004, bone="chest")
    # frilled hem: a scalloped rolled edge
    hem = snap(base, [(x, 0.118 - 0.012 * (1 - (x / 0.24) ** 2), 0.3) for x in np.linspace(-0.235, 0.235, 22)], offset=0.008)
    for i, p in enumerate(curve(hem, 26)):
        a.add(Sphere(p + np.array([0, -0.004, 0.0]), 0.011 + 0.002 * (i % 2)), k=0.006, color=CHECK_R, bone="hips")
    a.add(Shell(f, -0.004, 0.013, Box((0, 0.425, 0), (0.4, 0.019, 0.4)), bounds_from=Box((0, 0.425, 0), (0.25, 0.03, 0.24)), round=0.006),
          k=0.004, color=CHECK_R, bone="spine")
    strap = snap(f, [(0.09, 0.625, 0.15), (0.12, 0.7, 0.08), (0.07, 0.75, -0.08), (-0.07, 0.75, -0.08), (-0.12, 0.7, 0.08), (-0.09, 0.625, 0.15)], offset=0.008)
    a.add(Tube(curve(strap, 24), 0.0105), k=0.004, color=CHECK_R, bone="neck")
    bc = snap(f, [(0.0, 0.425, -0.25)], offset=0.012)[0]
    for sx in (-1, 1):
        a.add(Torus(bc + np.array([sx * 0.04, 0.008, -0.012]), 0.03, 0.009, rot=(80, 0, sx * 25)), k=0.006, color=CHECK_R, bone="hips")
        a.add(Tube([bc + np.array([sx * 0.008, -0.01, -0.01]), bc + np.array([sx * 0.03, -0.07, -0.02]), bc + np.array([sx * 0.04, -0.12, -0.01])],
                   [0.011, 0.01, 0.009], samples=5), k=0.006, color=CHECK_R, bone="hips")
    a.add(Ellipsoid(bc + np.array([0, 0, -0.012]), (0.016, 0.017, 0.013)), k=0.005, color=CHECK_R, bone="hips")
    gingham(a, region=Func(lambda P: np.maximum(-P[:, 2] + 0.0, P[:, 1] - 0.645), (-1, -1, -1), (1, 2, 1)))
    a.detail(lambda P: np.exp(-(((P[:, 0] + 0.004) % 0.034 - 0.017) / 0.002) ** 2) * (P[:, 2] > 0.05), depth=-0.0006, darken=0)
    a.pattern(blotches(14.0, 0.5, 80 + V["seed"]), "#d9cfbf")
    # a front pocket (Rosa: heart-shaped; Rollo: square)
    pk = xpiece(m, "pocket", color=CHECK_W, bone="hips", res=0.004, lumps=0.001, mottle=0.04)
    if V["name"] == "rosa":
        hp = [(x * 1.25 - 0.09, y * 1.25 + 0.245) for x, y in heart_pts(0.055)]
        pk.add(Shell(base, 0.006, 0.015, Poly2D(hp, depth=(0.0, 0.5)), round=0.006), bone="hips")
        pk.pattern(lambda P: np.ones(len(P)), CHECK_R)
    else:
        pk.add(Shell(base, 0.006, 0.015, Poly2D([(0.03, 0.31), (0.16, 0.315), (0.165, 0.2), (0.035, 0.195)], depth=(0.0, 0.5)), round=0.006), bone="hips")
        gingham(pk, period=0.03)
        ptop = snap(base, [(0.05, 0.3, 0.3), (0.15, 0.302, 0.3)], offset=0.015)
        pk.sub(stitches([p + np.array([0, -0.01, 0]) for p in ptop], 9, length=0.008, r=0.0016), k=0.001)
    if V["towel"]:
        tw = xpiece(m, "towel", color="#efe9dc", bone="hips", res=0.004, lumps=0.0015, dents=4, dent_size=0.015, dent_depth=0.0015, mottle=0.05)
        tc = snap(f, [(-0.17, 0.43, 0.15)], offset=0.016)[0]
        tw.add(Tube([tc + np.array([0.0, 0.03, 0.0]), tc + np.array([-0.012, -0.03, 0.012]), tc + np.array([-0.02, -0.12, 0.02]),
                     tc + np.array([-0.012, -0.2, 0.024])], [0.018, 0.026, 0.03, 0.028], samples=5), bone="hips")
        tw.pattern(bands((0, 1, 0), period=0.06, width=0.18, offset=-(tc[1] - 0.2), soft=0.12), "#3d6fa0")
        tw.detail(ribs(tc, (0, 1, 0), n=40, sharp=2), depth=0.0012, darken=0.06)


def toque(m, V):
    hc = np.array([0.0, 1.0, 0.03])
    Rt = euler(V["tilt"])

    def H(x, y, z):
        return hc + Rt @ np.array([x, y, z])
    up = Rt @ np.array([0, 1.0, 0])
    t = xpiece(m, "toque", color=HAT, gloss=40, rigid="hat", res=0.0048, lumps=0.0018, dents=10, dent_size=0.03, dent_depth=0.003, mottle=0.04)
    # the band: an elliptic collar round the head, folded at the bottom edge
    band = Squash(Cylinder(H(0, 0.04, 0), 0.172, 0.05, rot=Rt, round=0.012), H(0, 0.04, 0), (1.0, 1.0, 0.87), R=Rt)
    t.add(band)
    t.sub(Squash(Cylinder(H(0, 0.0, 0), 0.156, 0.08, rot=Rt), H(0, 0.0, 0), (1.0, 1.0, 0.87), R=Rt), k=0.006)
    t.add(Squash(Torus(H(0, -0.006, 0), 0.168, 0.012, rot=Rt), H(0, 0, 0), (1.0, 1.0, 0.87), R=Rt), k=0.006)
    # the puffed top: a big soft mushroom of pleated cloth, slumped to one side
    t.add(Ellipsoid(H(0.012, 0.15, -0.005), (0.205, 0.085, 0.185), rot=Rt), k=0.05)
    t.add(Ellipsoid(H(0.0, 0.11, 0.0), (0.18, 0.06, 0.16), rot=Rt), k=0.05)
    rng = np.random.default_rng(V["seed"] + 20)
    for a in np.linspace(0, 2 * np.pi, 9, endpoint=False):
        r = 0.13 + rng.uniform(-0.01, 0.015)
        t.add(Sphere(H(np.sin(a) * r, 0.17 + rng.uniform(-0.01, 0.015), np.cos(a) * r * 0.9), 0.07), k=0.04)
    t.add(Sphere(H(0.0, 0.2, 0.0), 0.08), k=0.05)
    hc2 = H(0, 0.1, 0)
    t.detail(ribs(hc2, up, n=26, sharp=3, region=Ellipsoid(H(0, 0.12, 0), (0.25, 0.08, 0.23), rot=Rt), feather=0.03), depth=0.004, darken=0.08)
    t.detail(combed(H(0, 0.25, 0), up, n=22, sharp=4, wobble=0.25, wfreq=12, region=HalfSpace(H(0, 0.15, 0), -up), feather=0.03),
             depth=0.0026, darken=0.05)
    t.pattern(lambda P: np.clip(1 - np.abs((P - hc) @ up - 0.088) / 0.012, 0, 1) * 0.6, HAT_DK)
    if V["flower"]:
        # a red rose and two leaves pinned to the band at her left front
        rp = xpiece(m, "rose", color="#c3303a", gloss=70, rigid="hat", res=0.0026, lumps=0.0006, mottle=0.06)
        c = H(-0.1, 0.05, 0.135)
        nrm = c - H(0, 0.045, 0)
        nrm /= np.linalg.norm(nrm)
        Rn = look_rot(nrm)
        for i in range(8):
            ang = i * 2.4
            r = 0.01 + i * 0.0068
            pc = c + Rn @ np.array([np.cos(ang) * r, 0.016 - i * 0.0026, np.sin(ang) * r])
            rp.add(Ellipsoid(pc, (0.016 + i * 0.0028, 0.024 + i * 0.001, 0.008), rot=Rn @ euler((0, np.degrees(-ang), 70 - i * 6))), k=0.004)
        rp.paint(Sphere(c + nrm * 0.022, 0.02), "#8e1e2a", feather=0.012)
        for sx in (-1, 1):
            lc = c + Rn @ np.array([sx * 0.07, -0.01, -0.02])
            rp.add(Ellipsoid(lc, (0.036, 0.006, 0.018), rot=Rn @ euler((0, sx * 25, 0))), k=0.004, color="#4f7a3a")
            rp.sub(Capsule(lc + Rn @ np.array([-0.026, 0.006, 0]), lc + Rn @ np.array([0.026, 0.006, 0]), 0.0016), k=0.001, color="#36572a")


def tool(m, V):
    pc = np.array([0.258, 0.36, 0.06])
    if V["tool"] == "ladle":
        p = xpiece(m, "ladle", color=STEEL, gloss=210, rigid="hand_R", res=0.0026, lumps=0.0004, mottle=0.04)
        top = pc + np.array([0.004, 0.13, 0.03])
        low = pc + np.array([0.008, -0.13, 0.05])
        p.add(Capsule(top, low, 0.0062, 0.0055))
        p.add(Torus(top + np.array([0, 0.012, -0.012]), 0.013, 0.0045, rot=(0, 90, 90)), k=0.002)     # hanging hook
        bc = low + np.array([0.0, -0.035, 0.03])
        p.add(Sphere(bc, 0.045), k=0.006)
        p.sub(Sphere(bc + np.array([0, 0.014, 0.004]), 0.041), k=0.002, color=STEEL_DK)
        p.inter(Func(lambda P: np.where(np.linalg.norm(P - bc, axis=1) < 0.06, P[:, 1] - (bc[1] + 0.012), -1.0), bc - 0.1, bc + 0.1), k=0.002)
        p.add(Torus(bc + np.array([0, 0.012, 0.0]), 0.044, 0.003), k=0.002)
        p.paint(Sphere(bc + np.array([0.02, -0.02, 0.03]), 0.02), "#eef1f4", gloss=250, feather=0.01)
        p.paint(Capsule(top, low, 0.0065), "#d2d7dd", feather=0.003)
    else:
        p = xpiece(m, "whisk", color=STEEL, gloss=210, rigid="hand_R", res=0.0022, lumps=0.0003, mottle=0.03)
        h0 = pc + np.array([0.004, 0.02, 0.03])
        h1 = h0 + np.array([0.002, 0.09, 0.012])
        p.add(Capsule(h0, h1, 0.011, 0.0095), color=WOOD, gloss=110)
        p.add(Torus(h1 + np.array([0, 0.012, 0]), 0.007, 0.0025, rot=(0, 0, 90)), k=0.002)
        p.add(Cylinder(h0 + np.array([0, -0.006, 0]), 0.012, 0.01), k=0.002)
        tip = h0 + np.array([0.0, -0.17, 0.02])
        ax = (tip - h0) / np.linalg.norm(tip - h0)
        side = np.cross(ax, np.array([1.0, 0, 0]))
        side /= np.linalg.norm(side)
        side2 = np.cross(ax, side)
        for k_ in range(5):
            a = k_ * np.pi / 5
            w = side * np.cos(a) + side2 * np.sin(a)
            pts = []
            for t in np.linspace(0, np.pi, 11):
                s_ = (1 - np.cos(t)) / 2
                bulge = np.sin(t) ** 0.8 * 0.045
                pts.append(h0 + (tip - h0) * s_ * 1.0 + w * bulge)
            pts = np.array(pts)
            loop = np.vstack([pts, (pts[::-1] - h0 - 2 * np.outer(((pts[::-1] - h0) @ w), w)) + h0])
            p.add(Tube(loop, 0.0022), k=0.0008)
        p.paint(Sphere(h0 + np.array([0.02, -0.08, 0.03]), 0.03), "#eef1f4", gloss=250, feather=0.02)
