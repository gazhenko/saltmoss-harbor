"""Gus — keeper of the light at Skerry Point, a northern gannet. Tall, a little stooped, slow and kind: white plumage
with a buttery-yellow head and nape, black wing tips, a long pale blue-grey dagger bill scored with dark lines, the
black bare-skin 'bridle' round the bill base and down the chin, pale eyes in sky-blue rings under heavy, patient lids,
half-moon spectacles perched on the bill. A cream Aran fisherman's jumper (cables, a trellis panel, moss stitch,
ribbed hem, cuffs and a rolled neck), dark webbed feet with sea-green lines on the toes. 1.4 m."""
import numpy as np
from clay import *
from kit import *
from kit_chars import *
from tern import frozen, blotches

OUT = "chars/gus"

WHITE = "#eeebe3"
YELLOW = "#ecc977"      # buttery head
YELLOW_LT = "#f2dca0"
BILL = "#c4d1dc"        # pale blue-grey
BILL_DK = "#2a2d33"
SKIN_K = "#25262b"      # bare black facial skin
RING = "#5f93cf"        # sky-blue eye ring
TIPS = "#202125"
KNIT = "#e6dbbf"        # cream Aran wool
KNIT_DK = "#b9ab88"
FOOT = "#3a3f45"
FOOT_LN = "#86c9b8"
GOLD = "#cda24a"
BROW = "#8f8770"

EYE_C = (0.076, 1.272, 0.146)
EYE_R = 0.036
HC = np.array([0.0, 1.25, 0.0])
BILL_ROT = (9, 0, 0)
BILL_ROOT = np.array([0.0, 1.25, 0.196])
BILL_L = 0.29


def bill_frame():
    R = euler(BILL_ROT)
    return R @ np.array([0, 0, 1.0]), R @ np.array([0, 1.0, 0])


def B(t, h=0.0, x=0.0):
    d, up = bill_frame()
    return BILL_ROOT + d * (BILL_L * t) + up * h + np.array([x, 0, 0])


def build():
    m = Model("gus", res=0.0068)
    m.weight_softness = 0.026
    biped_rig(m, hip_y=0.38, chest_y=0.72, neck_y=0.97, head_y=1.15, shoulder_x=0.215, shoulder_y=0.88, hand_y=0.5,
              hip_x=0.1, knee_y=0.17, foot_y=0.05, foot_z=0.045, elbow_out=0.065, head_z=0.03,
              tail=((0, 0.34, -0.16), (0, 0.27, -0.27)))
    face_bones(m, EYE_C, EYE_R, brow_up=1.5, jaw_c=(0, 1.238, 0.19), hat_c=(0, 1.36, -0.02))

    body = plumage(m)
    f = body._eval_shape
    bill(m)
    face(m, EYE_C, EYE_R, lid=YELLOW, brow_col=BROW, look=(0, -0.03, 1), pupil_frac=0.5, ring=RING, toe_in=3, sclera="#eef2f3",
         brow_kw=dict(length=1.8, thick=0.2, lift=1.6, tilt=10, forward=0.55),
         blush_c=(0.1, 1.215, 0.12), blush_r=0.024, blush_on=f)
    spectacles(m)
    jumper(m)
    sleeves(m)
    legs(m)
    tail(m)
    budget(m, {"body": 13000, "bill": 3400, "jumper": 16000, "rollneck": 3800, "sleeve_*": 3600, "wing_*": 1700,
               "leg_*": 500, "foot_*": 1500, "tail": 1400, "spectacles": 2000,
               "eyeball_*": 900, "lidhalf_*": 900, "lidclosed_*": 900, "eyehappy_*": 900, "pupil_*": 600, "brow_*": 500, "blush_*": 300})

    m.socket("prop_R", "hand_R", (0.31, 0.38, 0.06))
    m.socket("bust", "head", (0, 1.24, 0.2))
    m.socket("talk", "head", (0, 1.62, 0.02))
    return m


def plumage(m):
    ex, ey, ez = EYE_C
    b = xpiece(m, "body", color=WHITE, gloss=45, bone="head", lumps=0.0022, lump_freq=9, dents=18, dent_size=0.028, dent_depth=0.0025)
    b.add(Tube([(0, 0.9, 0.0), (0, 1.0, 0.025), (0, 1.09, 0.03), (0, 1.16, 0.015)], [0.118, 0.106, 0.104, 0.11], samples=6), bone="neck")
    b.add(Ellipsoid(HC, (0.136, 0.12, 0.162)), k=0.06, bone="head")
    b.add(Ellipsoid((0, 1.262, 0.12), (0.074, 0.08, 0.1)), k=0.05, bone="head")             # long forehead sloping into the bill
    b.add(Ellipsoid((0, 1.2, 0.1), (0.09, 0.066, 0.09)), k=0.05, bone="head")                # chin
    for sx in (-1, 1):
        b.sub(Sphere((sx * ex, ey, ez + 0.008), EYE_R * 1.02), k=0.014)
        # heavy, patient upper lids (outer end lower: kind) and soft bags beneath
        b.add(Ellipsoid((sx * (ex + 0.003), ey + EYE_R * 0.6, ez + 0.0), (EYE_R * 1.22, EYE_R * 0.52, EYE_R * 1.0), rot=(-14, sx * 14, sx * -12)),
              k=0.01, bone="head")
        b.add(Ellipsoid((sx * (ex + 0.004), ey - EYE_R * 0.95, ez - 0.002), (EYE_R * 1.15, EYE_R * 0.36, EYE_R * 0.62), rot=(0, sx * 22, sx * -8)),
              k=0.01, bone="head")
    f0 = frozen(b)
    # the buttery head fading down the neck; black bridle skin round the bill base, the eyes and down the chin
    b.paint(Ellipsoid(HC + np.array([0, 0.03, 0.0]), (0.16, 0.13, 0.21)), YELLOW, feather=0.05)
    b.paint(Ellipsoid((0, 1.14, -0.06), (0.11, 0.08, 0.09)), mix(YELLOW, WHITE, 0.4), feather=0.05)
    b.paint(Ellipsoid((0, 1.2, 0.12), (0.09, 0.055, 0.08)), WHITE, feather=0.04)                 # pale throat and chin
    b.paint(Ellipsoid((0, 1.31, 0.04), (0.09, 0.05, 0.13)), YELLOW_LT, feather=0.05)
    for sx in (-1, 1):
        rim = surface_curve(f0, [(sx * (ex + 0.034), ey + 0.004, ez - 0.03), (sx * (ex + 0.012), ey - 0.032, ez + 0.0),
                                 (sx * 0.045, ey - 0.03, ez + 0.03), (sx * 0.03, 1.238, 0.196)], 14)
        b.paint(Tube(rim, 0.0075), SKIN_K, gloss=90, feather=0.003)
        b.paint(Ellipsoid((sx * ex, ey - 0.006, ez + 0.006), (EYE_R * 1.28, EYE_R * 1.2, EYE_R * 1.1)), SKIN_K, gloss=90, feather=0.004)
    chin = surface_curve(f0, [(0, 1.21, 0.18), (0, 1.17, 0.155), (0, 1.13, 0.13), (0, 1.1, 0.115)], 10)
    b.paint(Tube(chin, 0.009), SKIN_K, gloss=90, feather=0.003)
    b.detail(strokes(HC, (0.13, 0.125, 0.145), cells=16, length=0.9, width=0.004,
                     flow=lambda P: np.tile([0.0, -0.2, -1.0], (len(P), 1)), ridge=0.2, seed=5,
                     region=Func(lambda P: 1.2 - P[:, 1], (-1, 0, -1), (1, 2, 1)), feather=0.04), depth=0.0007, darken=0.03)
    b.detail(strokes((0, 1.05, 0.03), (0.1, 0.16, 0.1), cells=10, length=1.1, width=0.0045, flow=(0, -1, 0), ridge=0.2, seed=6,
                     region=Box((0, 1.05, 0.03), (0.15, 0.1, 0.15))), depth=0.0008, darken=0.04)
    return b


def bill(m):
    d, up = bill_frame()
    k = xpiece(m, "bill", color=BILL, gloss=110, bone="head", res=0.0034, lumps=0.0009, lump_freq=20, dents=5, dent_size=0.016, dent_depth=0.0012, mottle=0.04)
    upper = Tube([B(-0.03, 0.012), B(0.3, 0.009), B(0.65, 0.0), B(0.9, -0.009), B(1.0, -0.016)], [0.054, 0.038, 0.024, 0.011, 0.0035], samples=6)
    k.add(Squash(upper, B(0.4), (0.78, 1.0, 1.0)), bone="head")
    k.inter(HalfSpace(B(0.5, -0.008), -up), k=0.002)
    lower = Tube([B(0.0, -0.019), B(0.35, -0.02), B(0.7, -0.017), B(0.94, -0.015)], [0.04, 0.027, 0.015, 0.005], samples=6)
    k.add(Squash(lower, B(0.4, -0.016), (0.76, 1.0, 1.0)), k=0.002, bone="jaw")
    # the dark lines: along the gape, flanking the culmen, and a short groove from the nostril-less root
    for sx in (-1, 1):
        k.paint(Tube([B(-0.02, -0.009, sx * 0.041), B(0.4, -0.009, sx * 0.028), B(0.85, -0.011, sx * 0.01)], [0.0032, 0.0028, 0.002], samples=5), BILL_DK, feather=0.0015)
        k.paint(Tube([B(0.04, 0.035, sx * 0.019), B(0.35, 0.027, sx * 0.015), B(0.7, 0.015, sx * 0.008)], 0.0018, samples=5), "#59626d", feather=0.0012)
    k.paint(Ellipsoid(B(-0.04), (0.055, 0.05, 0.03)), SKIN_K, gloss=90, feather=0.008)          # black skin at the root
    k.paint(Sphere(B(1.0, -0.014), 0.025), "#d7dfe6", feather=0.015)                               # paler horn tip
    k.paint(Box(B(0.5, 0.03), (0.009, 0.01, BILL_L * 0.4), rot=euler(BILL_ROT)), "#cdd8e1", feather=0.006)


def spectacles(m):
    """Half-moon gold-wire spectacles perched low on the bill: lower half-rims, a straight top bar, a saddle bridge."""
    g = xpiece(m, "spectacles", color=GOLD, gloss=225, rigid="head", res=0.0026, lumps=0.0, mottle=0.03, ao=False)
    ex, ey, ez = EYE_C
    for sx in (-1, 1):
        c = np.array([sx * (ex + 0.006), ey - 0.022, ez + 0.05])
        nrm = np.array([sx * 0.2, 0.08, 1.0])
        nrm /= np.linalg.norm(nrm)
        Rl = look_rot(nrm)
        half = Torus(c, 0.036, 0.0052, rot=Rl)
        g.add(half, k=0.0)
        g.inter(Func(lambda P, c=c, sx=sx: np.where(np.abs(P[:, 0] - c[0]) < 0.05, (P[:, 1] - (c[1] + 0.003)), -1.0), (-1, 0, -1), (1, 2, 1)), k=0.0)
        bar_a = c + np.array([-0.036, 0.002, -0.004 * sx])
        bar_b = c + np.array([0.036, 0.002, 0.004 * sx])
        g.add(Capsule(bar_a, bar_b, 0.0048), k=0.002)
        # temples back along the face to the head's sides
        a = c + np.array([sx * 0.036, 0.002, -0.006])
        g.add(Tube([a, a + np.array([sx * 0.02, 0.012, -0.04]), np.array([sx * 0.125, ey + 0.004, ez - 0.1])], 0.0042, samples=5), k=0.002)
    # saddle bridge over the bill
    g.add(Tube([np.array([-ex + 0.03, ey - 0.02, ez + 0.05]), np.array([0, ey - 0.008, ez + 0.075]), np.array([ex - 0.03, ey - 0.02, ez + 0.05])],
               0.0046, samples=6), k=0.002)


# ---------------------------------------------------------------------------------------------------------------
# the Aran jumper


JP = [(Ellipsoid((0, 0.44, -0.01), (0.215, 0.18, 0.2)), 0.0, "hips"),
      (Ellipsoid((0, 0.62, 0.0), (0.225, 0.19, 0.208)), 0.08, "spine"),
      (Ellipsoid((0, 0.79, 0.035), (0.215, 0.15, 0.198)), 0.08, "chest"),
      (Ellipsoid((0, 0.915, 0.0), (0.19, 0.08, 0.15)), 0.07, "chest")]


def jumper_base(P):
    d = JP[0][0](P)
    for prim, k, _ in JP[1:]:
        d = smin_np(d, prim(P), k)
    return d


def _sm(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def cable(x0, w, period, y0, y1, phase=0.0, front=0.05):
    """A rope cable column: grooved edges, diagonal twist grooves, the rope itself bulging proud."""
    def fn(P):
        u = (P[:, 0] - x0) / w
        v = (P[:, 1] - y0) / period + phase
        inside = (np.abs(u) < 1.15) & (P[:, 1] > y0) & (P[:, 1] < y1) & (P[:, 2] > front)
        t = (v + 0.42 * u) % 1.0
        twist = np.exp(-((np.minimum(t, 1 - t)) / 0.09) ** 2) * (np.abs(u) < 0.95)
        edge = np.exp(-((np.abs(u) - 1.05) / 0.12) ** 2)
        bulge = np.clip(1 - u * u, 0, 1)
        gate = _sm((P[:, 1] - y0) / 0.01) * _sm((y1 - P[:, 1]) / 0.01) * _sm((P[:, 2] - front) / 0.03)
        return (0.9 * twist + edge - 0.7 * bulge) * inside * gate
    return fn


def trellis(x0, half_w, a, y0, y1, front=0.05):
    """Diamond trellis panel: two sets of diagonal grooves."""
    def fn(P):
        x = P[:, 0] - x0
        y = P[:, 1] - y0
        g1 = np.abs(((x / a + y / (a * 1.5)) % 1.0) - 0.5)
        g2 = np.abs(((-x / a + y / (a * 1.5)) % 1.0) - 0.5)
        gro = np.exp(-((0.5 - g1) / 0.07) ** 2) + np.exp(-((0.5 - g2) / 0.07) ** 2)
        gate = _sm((half_w - np.abs(x)) / 0.008) * _sm((P[:, 1] - y0) / 0.01) * _sm((y1 - P[:, 1]) / 0.01) * _sm((P[:, 2] - front) / 0.03)
        return np.clip(gro, 0, 1) * gate
    return fn


def moss(freq=260.0, seed=3):
    def fn(P):
        return np.clip((vnoise(P * freq, seed) - 0.2) * 2.0, 0, 1) * 0.6
    return fn


def jumper(m):
    j = xpiece(m, "jumper", color=KNIT, gloss=22, bone="spine", res=0.0055, lumps=0.0026, lump_freq=8, dents=22, dent_size=0.035,
               dent_depth=0.0035, mottle=0.06, ao=False)
    for prim, k, bone in JP:
        j.add(prim, k=k, bone=bone)
    j.inter(HalfSpace((0, 0.3, 0), (0, -1, 0)), k=0.01)
    j.sub(Ellipsoid((0, 0.3, 0.0), (0.18, 0.12, 0.168)), k=0.015)
    # ribbed welt at the hem, slightly drawn in
    j.add(Shell(jumper_base, -0.004, 0.006, Box((0, 0.33, 0), (0.4, 0.032, 0.4)), bounds_from=Box((0, 0.33, 0), (0.24, 0.04, 0.23)), round=0.004),
          k=0.004, bone="hips")
    j.detail(ribs((0, 0.335, 0), (0, 1, 0), n=96, sharp=3, region=Box((0, 0.33, 0), (0.4, 0.034, 0.4))), depth=0.0028, darken=0.07)
    y0, y1 = 0.38, 0.88
    for x0, ph in ((0.0, 0.0), (-0.115, 0.3), (0.115, 0.3)):
        j.detail(cable(x0, 0.024, 0.05, y0, y1, phase=ph), depth=0.003, darken=0.04)
    for sx in (-1, 1):
        j.detail(trellis(sx * 0.058, 0.026, 0.024, y0, y1), depth=0.002, darken=0.03)
        j.detail(trellis(sx * 0.172, 0.024, 0.024, y0, 0.84), depth=0.002, darken=0.03)
    j.detail(lambda P: moss()(P) * _sm((0.02 - P[:, 2]) / 0.06), depth=0.0016, darken=0.04)        # moss stitch round the back
    j.detail(ribs((0, 0.6, 0), (0, 1, 0), n=70, sharp=4, region=Func(lambda P: P[:, 2] + 0.02, (-1, 0, -1), (1, 2, 1)), feather=0.03),
             depth=0.0014, darken=0.03)
    f = jumper_base
    for sx in (-1, 1):                                                                  # side seams
        side = surface_curve(f, [(sx * 0.18, 0.9, -0.02), (sx * 0.224, 0.64, -0.02), (sx * 0.205, 0.32, -0.02)], 18)
        j.sub(Segs(side[:-1], side[1:], 0.003), k=0.003, color=KNIT_DK)
    j.pattern(blotches(10.0, 0.4, 51), "#e0d5b9")
    j.pattern(lambda P: 0.5 * np.clip(1 - np.abs(P[:, 1] - 0.93) / 0.05, 0, 1), KNIT_DK)
    j.pattern(lambda P: 0.45 * np.clip(1 - (np.abs(np.abs(P[:, 0]) - 0.2) / 0.035), 0, 1) * np.clip((P[:, 1] - 0.62) / 0.1, 0, 1), KNIT_DK)
    j.pattern(lambda P: 0.35 * np.clip(1 - np.abs(P[:, 1] - 0.302) / 0.012, 0, 1), KNIT_DK)
    j.pattern(specks(60.0, 0.7, seed=52), "#d3c6a5")

    # rolled neck: two fat folded rolls of ribbing
    rn = xpiece(m, "rollneck", color=KNIT, gloss=22, bone="neck", res=0.005, lumps=0.002, dents=6, dent_size=0.025, dent_depth=0.0025, mottle=0.06)
    rn.add(Torus((0, 0.955, 0.01), 0.108, 0.045, rot=(10, 0, 0)), bone="chest")
    rn.add(Torus((0, 1.0, 0.022), 0.098, 0.04, rot=(12, 0, 0)), k=0.02, bone="neck")
    rn.detail(ribs((0, 0.98, 0.015), (0, 1, 0.2), n=52, sharp=3), depth=0.003, darken=0.12)
    rn.pattern(blotches(10.0, 0.35, 53), "#dcd0b2")


def sleeves(m):
    for sx, s in ((-1, "L"), (1, "R")):
        sh = np.array([sx * 0.21, 0.88, 0.0])
        el = np.array([sx * 0.275, 0.69, 0.0])
        wr = np.array([sx * 0.295, 0.52, 0.03])
        sl = xpiece(m, f"sleeve_{s}", color=KNIT, gloss=22, bone=f"elbow_{s}", res=0.0055, lumps=0.0025, dents=6, dent_size=0.025,
                    dent_depth=0.0025, mottle=0.06, ao=False)
        sl.add(Ellipsoid(sh + (sx * 0.01, -0.02, 0), (0.08, 0.088, 0.088)), bone=f"arm_{s}")
        sl.add(Capsule(sh + (sx * 0.01, -0.03, 0), el, 0.074, 0.064), k=0.035, bone=f"arm_{s}")
        sl.add(Capsule(el, wr, 0.064, 0.056), k=0.035, bone=f"elbow_{s}")
        d = (wr - el) / np.linalg.norm(wr - el)
        sl.add(Capsule(wr - d * 0.04, wr + d * 0.004, 0.052, 0.05), k=0.012, bone=f"hand_{s}")      # ribbed cuff, drawn in
        sl.sub(Capsule(wr - d * 0.005, wr + d * 0.2, 0.034), k=0.008)
        sl.detail(ribs(wr, d, n=30, sharp=3, region=Capsule(wr - d * 0.045, wr + d * 0.01, 0.075)), depth=0.0028, darken=0.07)

        def sleeve_cable(P, a=sh + (sx * 0.06, -0.02, 0.0), b=wr + (sx * 0.035, 0.0, 0.0)):
            ab = b - a
            t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
            foot = a + np.outer(t, ab)
            dv = P - foot
            u = (dv @ np.array([0.0, 0.0, 1.0])) / 0.018
            side = (dv @ np.array([sx * 1.0, 0.0, 0.0])) > 0.0
            v = t * 9.0
            tt = (v + 0.42 * u) % 1.0
            twist = np.exp(-((np.minimum(tt, 1 - tt)) / 0.09) ** 2) * (np.abs(u) < 0.95)
            edge = np.exp(-((np.abs(u) - 1.05) / 0.12) ** 2)
            bulge = np.clip(1 - u * u, 0, 1)
            return (0.9 * twist + edge - 0.7 * bulge) * side * (np.abs(u) < 1.2) * _sm(t / 0.05) * _sm((0.9 - t) / 0.05)
        sl.detail(sleeve_cable, depth=0.003, darken=0.04)
        sl.detail(moss(seed=55 + int(sx)), depth=0.0014, darken=0.03)
        sl.pattern(blotches(10.0, 0.35, 56 + int(sx)), "#dcd0b2")

        # white wing hand with the black primaries
        w = xpiece(m, f"wing_{s}", color=WHITE, gloss=45, bone=f"hand_{s}", res=0.0045, lumps=0.0015, dents=3, dent_size=0.015, dent_depth=0.001, mottle=0.04)
        w.add(Capsule(wr - d * 0.04, wr + d * 0.03, 0.038, 0.038), bone=f"hand_{s}")
        pc = wr + d * 0.07 + np.array([sx * 0.004, 0, 0.008])
        w.add(Ellipsoid(pc, (0.032, 0.066, 0.056), rot=(6, 0, sx * -6)), k=0.025, bone=f"hand_{s}")
        for i, dz in enumerate((-0.028, -0.006, 0.016, 0.036)):
            a = pc + np.array([0, 0.02, dz * 0.9])
            tip = pc + np.array([sx * (0.004 - i * 0.002), -0.12 + abs(dz - 0.004) * 0.8 + i * 0.005, dz * 1.2 - 0.01])
            w.add(Squash(Capsule(a, tip, 0.023, 0.013), (a + tip) / 2, (0.6, 1.0, 1.0)), k=0.012, color=TIPS, bone=f"hand_{s}")
            if i < 3:
                g0 = (a + tip) / 2 + np.array([sx * 0.015, 0.0, 0.011])
                w.sub(Capsule(g0 + np.array([0, 0.035, 0]), g0 + np.array([0, -0.045, 0.003]), 0.0026), k=0.002)
        w.paint(Func(lambda P, y0=pc[1]: P[:, 1] - (y0 + 0.01), (-1, -1, -1), (1, 2, 1)), TIPS, gloss=60, feather=0.012)


def legs(m):
    for sx, s in ((-1, "L"), (1, "R")):
        lg = xpiece(m, f"leg_{s}", color=FOOT, gloss=70, bone=f"knee_{s}", res=0.0038, lumps=0.001)
        lg.add(Capsule((sx * 0.1, 0.34, -0.005), (sx * 0.1, 0.17, 0.01), 0.042, 0.035), bone=f"leg_{s}")
        lg.add(Capsule((sx * 0.1, 0.17, 0.01), (sx * 0.102, 0.05, 0.035), 0.035, 0.03), k=0.015, bone=f"knee_{s}")
        lg.paint(Capsule((sx * 0.1, 0.25, 0.045), (sx * 0.102, 0.06, 0.066), 0.0065), FOOT_LN, feather=0.003)     # the green line down the shin
        for y in (0.15, 0.125, 0.1, 0.075):
            lg.sub(Torus((sx * 0.101, y, 0.022), 0.033, 0.0018), k=0.0015)
        ft = xpiece(m, f"foot_{s}", color=FOOT, gloss=70, rigid=f"foot_{s}", res=0.0042, lumps=0.0015, dents=4, dent_size=0.015)
        base = np.array([sx * 0.105, 0.022, 0.07])
        ft.add(Ellipsoid(base + (0, 0.004, -0.03), (0.045, 0.024, 0.05)))
        tips = []
        for t in (-1, -0.33, 0.33, 1):
            ang = np.radians(t * 26 + sx * 6)
            tip = base + np.array([np.sin(ang) * 0.13, -0.008, np.cos(ang) * 0.13 - abs(t) * 0.012])
            tips.append(tip)
            ft.add(Capsule(base + (0, 0.004, -0.012), tip, 0.018, 0.011), k=0.016)
            ft.add(Sphere(tip + np.array([np.sin(ang) * 0.008, 0.002, np.cos(ang) * 0.008]), 0.0075), k=0.003, color="#16171a", gloss=120)
            ft.paint(Capsule(base + (0, 0.022, 0.0), tip + np.array([0, 0.012, 0]), 0.0042), FOOT_LN, feather=0.002)
        ft.add(Ellipsoid(base + (0, -0.008, 0.06), (0.11, 0.009, 0.075)), k=0.016)                       # all four toes webbed
        ft.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.003)


def tail(m):
    t = xpiece(m, "tail", color=WHITE, gloss=45, bone="tail2", res=0.0045, lumps=0.0012, dents=3, dent_size=0.015, dent_depth=0.0012, mottle=0.03)
    for dx in (-0.03, 0.0, 0.03):
        t.add(Squash(Capsule((dx * 0.5, 0.36, -0.13), (dx * 1.3, 0.24, -0.29 - (0.03 if dx == 0 else 0.0)), 0.036, 0.012), (0, 0.3, -0.21), (1.0, 0.42, 1.0)),
              k=0.012, bone="tail" if dx == 0 else "tail2")
    t.detail(combed((0, 0.44, -0.06), (0, 0.4, -1), n=34, sharp=3, wobble=0.3, wfreq=20), depth=0.001, darken=0.05)
