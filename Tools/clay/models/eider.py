"""Old Mother Eider — a common eider duck (a grandmother hen) who lives on a houseboat in the Kelp Cathedral. Round
and low: warm russet-brown plumage closely barred with dark scallops, the eider's long sloping wedge of a head and
olive-grey bill (a pale nail at the tip), smiling crinkled eyes and white wispy brows. A patchwork shawl (eight
colours of squares, stitched seams, a cream fringe) over her shoulders and wings, pinned at the breast with a
cameo brooch; a lilac cotton bonnet with a white lace frill tied under the chin with a bow; knitting needles and a
striped bit of knitting in her right wing. 1.0 m to the top of the bonnet."""
import numpy as np
from clay import *
from kit import *
from kit_chars import *
from tern import frozen, blotches

OUT = "chars/eider"

BROWN = "#8f5f3c"
BROWN_DK = "#4a2e1d"
BROWN_LT = "#b88a62"
BILL = "#848a68"
NAIL = "#cfc9a6"
FOOT = "#7d7a5c"
BONNET = "#b7a2c8"
BONNET_DK = "#8b6fa3"
LACE = "#f2ece0"
BROW = "#ece6db"
FRINGE = "#e8dcc0"
PATCHES = ["#c9707a", "#d6a63e", "#3f8a87", "#eadfc4", "#7a4a6e", "#8fa37a", "#7fa6c4", "#b25a3a"]

EYE_C = (0.0806, 0.829, 0.1376)
EYE_R = 0.0336
HC = np.array([0.0, 0.8008, 0.03])
BILL_ROT = (21, 0, 0)
BILL_ROOT = np.array([0.0, 0.812, 0.166])
BILL_L = 0.145

EB = [(Ellipsoid((0, 0.32, -0.02), (0.25, 0.22, 0.25)), 0.0, "hips"),
      (Ellipsoid((0, 0.47, 0.035), (0.228, 0.18, 0.218)), 0.08, "spine"),
      (Ellipsoid((0, 0.575, 0.04), (0.172, 0.12, 0.162)), 0.08, "chest"),
      (Ellipsoid((0, 0.675, 0.03), (0.112, 0.08, 0.102)), 0.07, "neck")]
HEAD = [(Ellipsoid(HC, (0.14, 0.129, 0.151)), 0.055, "head"),
        (Ellipsoid((0, 0.832, 0.125), (0.067, 0.076, 0.09)), 0.055, "head"),    # sloping forehead into the bill
        (Ellipsoid((0, 0.765, 0.109), (0.095, 0.067, 0.09)), 0.045, "head")]    # cheeks / chin


def union(prims):
    def f(P):
        d = prims[0][0](P)
        for prim, k, _ in prims[1:]:
            d = smin_np(d, prim(P), k) if k > 0 else np.minimum(d, prim(P))
        return d
    return f


body_base = union(EB)
head_base = union(HEAD)


def wing_prims(sx):
    return [(Ellipsoid((sx * 0.212, 0.5, -0.03), (0.062, 0.125, 0.13), rot=(0, 0, sx * -8)), "arm"),
            (Ellipsoid((sx * 0.238, 0.39, -0.06), (0.05, 0.11, 0.11), rot=(6, 0, sx * -6)), "elbow"),
            (Ellipsoid((sx * 0.245, 0.3, -0.09), (0.038, 0.08, 0.075), rot=(10, 0, sx * -3)), "hand")]


def build():
    m = Model("eider", res=0.006)
    m.weight_softness = 0.024
    biped_rig(m, hip_y=0.3, chest_y=0.5, neck_y=0.64, head_y=0.74, shoulder_x=0.2, shoulder_y=0.57, hand_y=0.33,
              hip_x=0.09, knee_y=0.11, foot_y=0.04, foot_z=0.035, elbow_out=0.045, head_z=0.03,
              tail=((0, 0.27, -0.22), (0, 0.25, -0.3)))
    face_bones(m, EYE_C, EYE_R, brow_up=1.45, jaw_c=(0, 0.797, 0.162), hat_c=(0, 0.9, 0.0))

    body = plumage(m)
    f = body._eval_shape
    bill(m)
    face(m, EYE_C, EYE_R, lid=BROWN_LT, brow_col=BROW, look=(0, -0.02, 1), pupil_frac=0.56, toe_in=4,
         brow_kw=dict(length=1.6, thick=0.2, lift=1.45, tilt=12, forward=0.45),
         blush_c=(0.099, 0.785, 0.109), blush_r=0.026, blush_on=f)
    wings(m)
    legs(m)
    shawl(m)
    bonnet(m)
    knitting(m)
    budget(m, {"body": 15000, "bill": 2600, "shawl": 13000, "fringe": 2400, "brooch": 900, "bonnet": 6000, "wing_*": 2800,
               "leg_*": 400, "foot_*": 1300, "knitting": 2400,
               "eyeball_*": 900, "lidhalf_*": 900, "lidclosed_*": 900, "eyehappy_*": 900, "pupil_*": 600, "brow_*": 500, "blush_*": 300})

    m.socket("prop_R", "hand_R", (0.26, 0.27, 0.04))
    m.socket("bust", "head", (0, 0.8, 0.2))
    m.socket("talk", "head", (0, 1.2, 0.0))
    return m


def plumage(m):
    ex, ey, ez = EYE_C
    b = xpiece(m, "body", color=BROWN, gloss=40, bone="spine", lumps=0.0024, lump_freq=8, dents=22, dent_size=0.03, dent_depth=0.003)
    for prim, k, bone in EB + HEAD:
        b.add(prim, k=k, bone=bone)
    b.add(Ellipsoid((0, 0.29, -0.245), (0.07, 0.03, 0.07), rot=(-25, 0, 0)), k=0.04, bone="tail")
    for sx in (-1, 1):
        b.sub(Sphere((sx * ex, ey, ez + 0.008), EYE_R * 1.02), k=0.012)
        # smiling, crinkled lower lids and soft upper lids
        b.add(Ellipsoid((sx * (ex + 0.004), ey - EYE_R * 0.9, ez + 0.002), (EYE_R * 1.2, EYE_R * 0.42, EYE_R * 0.66), rot=(0, sx * 22, sx * 10)),
              k=0.01, bone="head")
        b.add(Ellipsoid((sx * (ex + 0.002), ey + EYE_R * 0.62, ez + 0.0), (EYE_R * 1.15, EYE_R * 0.45, EYE_R * 0.95), rot=(-12, sx * 14, sx * -8)),
              k=0.01, bone="head")
    f0 = frozen(b)
    for sx in (-1, 1):                                                                # crow's-feet
        for dy in (-0.01, 0.004, 0.017):
            pts = surface_curve(f0, [(sx * (ex + 0.036), ey + dy, ez - 0.03), (sx * (ex + 0.06), ey + dy * 1.6, ez - 0.06)], 6)
            b.sub(Tube(pts, 0.0024), k=0.002)
    # russet ground, paler face and throat, darker crown; close dark barring as feather scallops
    b.paint(Ellipsoid((0, 0.765, 0.11), (0.11, 0.067, 0.09)), BROWN_LT, feather=0.04)
    b.paint(Ellipsoid((0, 0.9, 0.0), (0.134, 0.056, 0.146)), shade(BROWN, 0.78), feather=0.04)
    b.paint(Ellipsoid((0, 0.3, 0.12), (0.18, 0.15, 0.15)), "#a2724c", feather=0.06)

    def flow(P):
        return np.tile([0.0, -1.0, 0.15], (len(P), 1))
    sc = feathers((0, 0.42, 0.0), (0.25, 0.3, 0.25), cells=22, width=0.0046, flow=flow, size=0.62,
                  region=Func(lambda P: P[:, 1] - 0.7, (-1, -1, -1), (1, 2, 1)), seed=4)
    b.detail(sc, depth=0.0016, darken=0.0)
    b.pattern(lambda P: np.clip(sc(P), 0, 1) * 0.9, BROWN_DK)
    b.detail(strokes(HC, (0.14, 0.129, 0.151), cells=18, length=0.8, width=0.0036,
                     flow=lambda P: np.tile([0.0, -0.3, -1.0], (len(P), 1)), ridge=0.2, seed=5,
                     region=Func(lambda P: 0.7 - P[:, 1], (-1, -1, -1), (1, 2, 1)), feather=0.03), depth=0.0008, darken=0.3)
    return b


def bill(m):
    R = euler(BILL_ROT)
    d = R @ np.array([0, 0, 1.0])
    up = R @ np.array([0, 1.0, 0])

    def B(t, h=0.0, x=0.0):
        return BILL_ROOT + d * (BILL_L * t) + up * h + np.array([x, 0, 0])

    k = xpiece(m, "bill", color=BILL, gloss=95, bone="head", res=0.0032, lumps=0.0009, lump_freq=20, dents=4, dent_size=0.014, dent_depth=0.001, mottle=0.04)
    upper = Tube([B(-0.14, 0.02), B(0.3, 0.013), B(0.7, 0.006), B(1.0, -0.002)], [0.052, 0.044, 0.036, 0.027], samples=6)
    k.add(Squash(upper, B(0.4), (0.9, 1.0, 1.0)), bone="head")
    k.inter(HalfSpace(B(0.5, -0.006), -up), k=0.003)
    k.add(Ellipsoid(B(1.04, -0.002), (0.025, 0.013, 0.02), rot=R @ euler((30, 0, 0))), k=0.006, color=NAIL, bone="head")     # the nail
    lower = Tube([B(0.0, -0.018), B(0.6, -0.018), B(0.97, -0.016)], [0.034, 0.028, 0.021], samples=6)
    k.add(Squash(lower, B(0.4, -0.016), (0.88, 1.0, 1.0)), k=0.002, bone="jaw")
    for sx in (-1, 1):
        k.sub(Capsule(B(0.25, 0.008, sx * 0.022), B(0.42, 0.006, sx * 0.019), 0.0028), k=0.0015, color="#4f5240")       # nostrils
        k.paint(Tube([B(-0.05, -0.008, sx * 0.038), B(0.5, -0.008, sx * 0.03), B(0.95, -0.008, sx * 0.015)], 0.0022, samples=5), "#4f5240", feather=0.0015)
    # the feathered strip running down the culmen (the eider's lobes)
    k.paint(Ellipsoid(B(-0.1, 0.034), (0.022, 0.014, 0.065), rot=R), shade(BROWN, 0.85), feather=0.006)


def wings(m):
    for sx, s in ((-1, "L"), (1, "R")):
        w = xpiece(m, f"wing_{s}", color=BROWN, gloss=40, bone=f"elbow_{s}", res=0.005, lumps=0.0018, dents=5, dent_size=0.02)
        for prim, nm in wing_prims(sx):
            w.add(prim, k=0.045, bone=f"{nm}_{s}")
        for i, dz in enumerate((-0.03, -0.006, 0.018)):                                   # primary "fingers"
            w.add(Capsule((sx * 0.247, 0.31, -0.09 + dz), (sx * (0.25 - i * 0.004), 0.22 + i * 0.012, -0.11 + dz * 1.3), 0.018, 0.011),
                  k=0.014, color=BROWN_DK, bone=f"hand_{s}")
        w.paint(Ellipsoid((sx * 0.245, 0.27, -0.1), (0.05, 0.05, 0.08)), BROWN_DK, feather=0.03)
        sc = feathers((sx * 0.22, 0.42, -0.05), (0.07, 0.18, 0.12), cells=8, width=0.004, flow=(0, -1, -0.2), size=0.62, seed=8 + int(sx))
        w.detail(sc, depth=0.0018, darken=0.0)
        w.pattern(lambda P, sc=sc: np.clip(sc(P), 0, 1) * 0.85, BROWN_DK)


def legs(m):
    for sx, s in ((-1, "L"), (1, "R")):
        lg = xpiece(m, f"leg_{s}", color=FOOT, gloss=70, bone=f"knee_{s}", res=0.0042, lumps=0.0012)
        lg.add(Capsule((sx * 0.09, 0.2, 0.0), (sx * 0.09, 0.11, 0.01), 0.032, 0.026), bone=f"leg_{s}")
        lg.add(Capsule((sx * 0.09, 0.11, 0.01), (sx * 0.09, 0.04, 0.03), 0.026, 0.022), k=0.015, bone=f"knee_{s}")
        ft = xpiece(m, f"foot_{s}", color=FOOT, gloss=70, rigid=f"foot_{s}", res=0.0042, lumps=0.0015, dents=3, dent_size=0.014)
        base = np.array([sx * 0.095, 0.02, 0.06])
        ft.add(Ellipsoid(base + (0, 0, -0.02), (0.042, 0.02, 0.045)))
        for t in (-1, 0, 1):
            tip = base + np.array([t * 0.06 + sx * 0.008, -0.005, 0.1 - abs(t) * 0.016])
            ft.add(Capsule(base + (0, 0, -0.01), tip, 0.016, 0.01), k=0.016)
            ft.add(Sphere(tip + np.array([0, 0.002, 0.007]), 0.007), k=0.003, color="#3a3528", gloss=110)
        ft.add(Ellipsoid(base + (0, -0.006, 0.05), (0.08, 0.008, 0.055)), k=0.014)
        ft.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.003)


# ---------------------------------------------------------------------------------------------------------------
# the patchwork shawl


def _az(P):
    return np.arctan2(P[:, 0], P[:, 2])          # 0 = front, +-pi = back


def hem_y(P):
    a = np.abs(_az(P)) / np.pi                    # 0 front .. 1 back
    return 0.44 - 0.03 * a - 0.15 * np.clip((a - 0.55) / 0.45, 0, 1) ** 1.5


def shawl(m):
    wp = {s: [p for p, _ in wing_prims(sx)[:1]] for sx, s in ((-1, "L"), (1, "R"))}
    drape = [Ellipsoid((sx * 0.215, 0.52, -0.03), (0.075, 0.13, 0.142), rot=(0, 0, sx * -8)) for sx in (-1, 1)]

    def base(P):
        d = body_base(P)
        for e in drape:
            d = smin_np(d, e(P), 0.05)
        return d

    def region(P):
        top = P[:, 1] - 0.665
        bot = hem_y(P) - P[:, 1]
        # the V at the breast above the brooch
        v = -((np.abs(P[:, 0]) - (P[:, 1] - 0.545) * 0.9) * (P[:, 2] > 0.05) + (P[:, 2] <= 0.05) * 1.0)
        v = np.where(P[:, 1] > 0.545, v, -1.0)
        return np.maximum(np.maximum(top, bot), v)

    reg = Func(region, (-0.4, 0.2, -0.4), (0.4, 0.75, 0.4))
    sh = xpiece(m, "shawl", color=PATCHES[3], gloss=30, bone="chest", res=0.005, lumps=0.0018, lump_freq=10, dents=14, dent_size=0.025,
                dent_depth=0.0025, mottle=0.06)
    mid = Func(lambda P: np.maximum(region(P), np.abs(P[:, 0]) - 0.16), (-0.3, 0.2, -0.4), (0.3, 0.75, 0.4))
    sh.add(Shell(base, -0.004, 0.012, mid, round=0.006), bone="chest")
    for sx, s in ((-1, "L"), (1, "R")):
        side = Func(lambda P, sx=sx: np.maximum(region(P), 0.15 - sx * P[:, 0]), (-0.4, 0.2, -0.4), (0.4, 0.75, 0.4))
        sh.add(Shell(base, -0.004, 0.012, side, round=0.006), k=0.01, bone=f"arm_{s}")
    # rolled edge along the hem
    hem = []
    for a in np.linspace(-np.pi, np.pi, 60):
        P0 = np.array([[np.sin(a) * 0.3, 0.0, np.cos(a) * 0.3]])
        y = hem_y(P0)[0] + 0.006
        hem.append((np.sin(a) * 0.3, y, np.cos(a) * 0.3))
    hem = snap(base, np.array(hem), offset=0.008)
    # patches: cells in (azimuth, height) with hashed colours, stitched seams between
    cw, ch = 0.42, 0.068

    def cell(P):
        u = _az(P) / cw + 0.3 * np.sin(P[:, 1] * 30)
        v = (P[:, 1] - 0.3) / ch
        return u, v

    def colour_w(k):
        def fn(P):
            u, v = cell(P)
            iu, iv = np.floor(u), np.floor(v)
            h = ((iu * 7 + iv * 13 + iu * iv * 3) % len(PATCHES) + len(PATCHES)) % len(PATCHES)
            return (h == k).astype(float)
        return fn
    for k_, col in enumerate(PATCHES):
        if k_ != 3:
            sh.pattern(colour_w(k_), col)

    def seams(P):
        u, v = cell(P)
        du = np.abs(u - np.round(u)) * cw * 0.3
        dv = np.abs(v - np.round(v)) * ch
        dd = np.minimum(du, dv)
        return np.exp(-(dd / 0.0028) ** 2)
    sh.detail(seams, depth=0.0022, darken=0.25)
    sh.pattern(specks(90.0, 0.62, seed=61), "#f0e6d0")
    sh.pattern(blotches(10.0, 0.4, 62), "#d8cbb0")

    # fringe: short cream tassels all round the hem
    fr = xpiece(m, "fringe", color=FRINGE, gloss=30, bone="spine", res=0.0032, lumps=0.0006, mottle=0.05)
    groups = {"spine": [], "arm_L": [], "arm_R": []}
    for i, p in enumerate(curve(hem, 90)):
        g = "arm_R" if p[0] > 0.15 else "arm_L" if p[0] < -0.15 else "spine"
        if abs(p[0]) < 0.06 and p[2] > 0:
            continue
        L = 0.03 + 0.012 * ((i * 7) % 3)
        groups[g].append((p, p + np.array([0.0, -L, 0.0]) + np.array([p[0], 0, p[2]]) * 0.04))
    for g, segs in groups.items():
        if segs:
            A = np.array([a for a, _ in segs])
            Bp = np.array([b for _, b in segs])
            fr.add(Segs(A, Bp, 0.0042, 0.0032), k=0.002, bone=g)
    fr.add(Tube(hem, 0.006), k=0.003, bone="spine")
    # cameo brooch pinning it at the breast
    bc, bn = onsurf(base, [(0.0, 0.53, 0.3)])
    bc, bn = bc[0] + bn[0] * 0.016, bn[0]
    br = xpiece(m, "brooch", color="#c99a3b", gloss=210, rigid="chest", res=0.0024, lumps=0.0003, mottle=0.03, ao=False)
    Rb = surf_frame(bn)
    br.add(Ellipsoid(bc, (0.024, 0.03, 0.008), rot=Rb))
    br.add(Torus(bc + bn * 0.004, 0.024, 0.0035, rot=Rb @ euler((90, 0, 0))), k=0.002)
    br.add(Ellipsoid(bc + bn * 0.006, (0.018, 0.023, 0.006), rot=Rb), k=0.002, color="#e9d9c6", gloss=150)
    br.add(Ellipsoid(bc + bn * 0.011 + Rb @ np.array([0, 0.004, 0]), (0.008, 0.012, 0.003), rot=Rb), k=0.002, color="#f7f1e6", gloss=150)


def bonnet(m):
    origin = np.array([0.0, 0.8008, 0.048])
    nrm = np.array([0.0, -0.4, 1.0])
    nrm /= np.linalg.norm(nrm)
    bo = xpiece(m, "bonnet", color=BONNET, gloss=35, rigid="hat", res=0.0042, lumps=0.0016, dents=8, dent_size=0.02, dent_depth=0.002, mottle=0.05)

    def region(P):
        return np.maximum((P - origin) @ nrm, 0.717 - P[:, 1])
    bo.add(Shell(head_base, -0.004, 0.016, Func(region, (-0.3, 0.6, -0.3), (0.3, 1.0, 0.3)), round=0.006))
    bo.add(Ellipsoid((0, 0.878, -0.071), (0.112, 0.078, 0.09)), k=0.045)                # gathered crown at the back
    bo.add(Torus((0, 0.884, -0.116), 0.05, 0.013, rot=(-60, 0, 0)), k=0.013, color=BONNET_DK)
    for a in np.linspace(0, 2 * np.pi, 10, endpoint=False):                                 # gathers
        p1 = np.array([0, 0.884, -0.116]) + np.array([np.cos(a) * 0.056, np.sin(a) * 0.045, 0.0])
        p2 = np.array([0, 0.884, -0.116]) + np.array([np.cos(a) * 0.112, np.sin(a) * 0.09, 0.045])
        bo.sub(Capsule(p1, p2, 0.0028), k=0.003)
    ring = plane_ring(head_base, origin, nrm, 48, offset=0.016, rmax=0.3)
    ring = ring[ring[:, 1] > 0.728]
    ring = ring[np.argsort(np.arctan2(ring[:, 0], ring[:, 1] - 0.8))]
    bo.add(Tube(ring, 0.014, samples=None), k=0.008, color=BONNET_DK)
    # white lace frill framing the face
    fr = ring + nrm * 0.012
    A = []
    for i in range(len(fr) - 1):
        for t in (0.0, 0.5):
            A.append(fr[i] * (1 - t) + fr[i + 1] * t)
    A = np.array(A)
    out = (A - np.array([0, 0.81, 0.04]))
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    bo.add(Segs(A + out * 0.006, A + out * 0.018 + nrm * 0.006, 0.009, 0.011), k=0.004, color=LACE, gloss=30)
    # ribbons from each side down to a bow under the chin
    bc = np.array([0.0, 0.706, 0.128])
    for sx in (-1, 1):
        end = ring[0] if sx * ring[0][0] > 0 else ring[-1]
        bo.add(Tube([end, end + np.array([-sx * 0.01, -0.04, 0.02]), bc + np.array([sx * 0.012, 0.0, -0.005])], 0.0085, samples=5), k=0.004, color=BONNET_DK)
        bo.add(Torus(bc + np.array([sx * 0.03, 0.004, 0.0]), 0.022, 0.007, rot=(70, 0, sx * 20)), k=0.004, color=BONNET_DK)
        bo.add(Tube([bc + np.array([sx * 0.006, -0.006, 0.004]), bc + np.array([sx * 0.02, -0.04, 0.012]), bc + np.array([sx * 0.03, -0.065, 0.008])],
                    [0.008, 0.008, 0.006], samples=5), k=0.004, color=BONNET_DK)
    bo.add(Ellipsoid(bc, (0.012, 0.012, 0.01)), k=0.003, color=BONNET_DK)
    bo.pattern(specks(110.0, 0.6, seed=71), "#d8cbe2")


def knitting(m):
    k = xpiece(m, "knitting", color="#d6a63e", gloss=30, rigid="hand_R", res=0.0028, lumps=0.0008, mottle=0.06)
    c = np.array([0.248, 0.345, 0.075])
    for ang, col in ((18, "#c9a26b"), (-24, "#c9a26b")):
        dv = euler((0, 0, ang)) @ np.array([1.0, 0, 0])
        dv = dv + np.array([0, 0, 0.25])
        dv /= np.linalg.norm(dv)
        a, b = c - dv * 0.1, c + dv * 0.12
        k.add(Capsule(a, b, 0.0042, 0.0028), k=0.002, color=col, gloss=120)
        k.add(Sphere(a, 0.009), k=0.002, color="#7a4a6e", gloss=140)                    # bead ends
    # the work in progress: a striped knitted strip hanging off the needles
    top = c + np.array([0.0, -0.01, 0.006])
    sw = Box(top + np.array([0.0, -0.055, 0.0]), (0.048, 0.055, 0.006), rot=(-8, 0, 4), round=0.005)
    k.add(sw, k=0.004, color="#d6a63e")
    k.pattern(bands((0, 1, 0), period=0.024, width=0.5, offset=-top[1], soft=0.1, region=Box(top + np.array([0, -0.055, 0]), (0.06, 0.07, 0.03))), "#3f8a87")
    k.detail(ribs(top + np.array([0, -0.055, 0]), (0, 0, 1), n=60, sharp=2, region=Box(top + np.array([0, -0.055, 0]), (0.06, 0.07, 0.03))), depth=0.0012, darken=0.1)
    # a loop of yarn trailing down
    k.add(Tube([top + np.array([0.045, -0.1, 0.004]), top + np.array([0.06, -0.15, 0.01]), top + np.array([0.04, -0.2, 0.0]),
                top + np.array([0.01, -0.22, -0.01])], 0.0028, samples=5), k=0.002, color="#3f8a87")
