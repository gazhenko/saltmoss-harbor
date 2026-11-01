"""Captain Tern — Arctic tern skipper of the Brinecliff Belle, out of retirement for crab season. Slim and upright:
white with a pale-grey back and wings, the black tern cap from bill to nape (with a shaggy nape crest), a long
blood-red dagger bill, and bushy white old-salt brows on the black cap. A battered navy reefer jacket (faded,
salt-stained, a tweed patch on one elbow, a darned tear, one button lost to the sea), a red neckerchief, a brass
whistle on a white lanyard, rubber sea-boots with cream sock tops and a pair of long forked tail streamers poking
out under the hem. 1.25 m to the top of the crest."""
import numpy as np
from clay import *
from kit import *
from kit_chars import *

OUT = "chars/tern"

WHITE = "#ece9e2"
GREY = "#b3bbc4"        # pale tern grey (back, wings)
GREY_DK = "#7f8893"
CAP = "#1f2024"         # the black cap
BILL = "#b42620"        # blood red
BILL_DK = "#7c1713"
LEG = "#c2302a"
NAVY = "#2e3952"        # faded reefer navy
NAVY_LT = "#3b4763"
NAVY_DK = "#1a2134"
SALT = "#7b8598"        # dried salt stains
PATCH = "#7a6a52"       # tweed elbow patch
BRASS = "#c9993a"
RED = "#bd3229"
RED_DK = "#87201b"
CORD = "#e8e0cc"
BOOT = "#2b2f33"
SOCK = "#e4dac0"
BROW = "#efebe3"

EYE_C = (0.073, 1.108, 0.112)
EYE_R = 0.033
HC = np.array([0.0, 1.09, 0.0])           # head centre
BILL_ROT = (8, 0, 0)                       # local +z -> bill direction (forward, a touch down)
BILL_ROOT = np.array([0.0, 1.078, 0.13])
BILL_L = 0.26


def build():
    m = Model("tern", res=0.0065)
    m.weight_softness = 0.025
    biped_rig(m, hip_y=0.4, chest_y=0.68, neck_y=0.9, head_y=1.04, shoulder_x=0.2, shoulder_y=0.82, hand_y=0.46,
              hip_x=0.085, knee_y=0.2, foot_y=0.06, foot_z=0.04, elbow_out=0.06, head_z=0.0,
              tail=((0, 0.37, -0.17), (0, 0.27, -0.29)))
    face_bones(m, EYE_C, EYE_R, brow_up=1.45, jaw_c=(0, 1.072, 0.125), hat_c=(0, 1.19, -0.04))

    body = plumage(m)
    f = body._eval_shape
    bill(m)
    face(m, EYE_C, EYE_R, lid=CAP, brow_col=BROW, look=(0, -0.02, 1), pupil_frac=0.55, toe_in=5, brow_kw=False,
         blush_c=(0.088, 1.062, 0.092), blush_r=0.022, blush_on=f)
    bushy_brows(m, EYE_C, EYE_R, BROW, scale=1.2, lift=1.3, fwd=0.45, droop=-0.4, seed=11)
    jacket(m)
    sleeves(m)
    legs(m)
    tail(m)
    neckerchief(m, f)
    budget(m, {"body": 12000, "bill": 3000, "jacket": 13000, "collar": 4500, "pockets": 1400, "buttons": 1600,
               "sleeve_*": 3200, "wing_*": 1600, "leg_*": 500, "boot_*": 2200, "tail": 1800, "neckerchief": 3200,
               "lanyard": 900, "whistle": 900, "brow_*": 1000,
               "eyeball_*": 900, "lidhalf_*": 900, "lidclosed_*": 900, "eyehappy_*": 900, "pupil_*": 600, "blush_*": 300})

    m.socket("prop_R", "hand_R", (0.295, 0.36, 0.05))
    m.socket("bust", "head", (0, 1.085, 0.16))
    m.socket("talk", "head", (0, 1.47, 0.0))
    return m


# ---------------------------------------------------------------------------------------------------------------
# plumage: head, neck, the white chest showing in the jacket's V


def plumage(m):
    b = xpiece(m, "body", color=WHITE, gloss=45, bone="head", lumps=0.0022, lump_freq=9, dents=16, dent_size=0.026, dent_depth=0.0025)
    b.add(Ellipsoid((0, 0.79, 0.075), (0.13, 0.125, 0.115)), bone="chest")                  # bib in the jacket's V
    b.add(Tube([(0, 0.76, 0.0), (0, 0.88, 0.012), (0, 0.97, 0.008), (0, 1.03, 0.0)], [0.12, 0.092, 0.085, 0.09], samples=6), k=0.05, bone="neck")
    b.add(Ellipsoid(HC, (0.132, 0.128, 0.14)), k=0.05, bone="head")
    b.add(Ellipsoid((0, 1.07, 0.078), (0.095, 0.08, 0.09)), k=0.045, bone="head")           # cheeks into the bill
    b.add(Ellipsoid((0, 1.145, -0.03), (0.112, 0.085, 0.118)), k=0.05, bone="head")         # flat-topped crown
    ex, ey, ez = EYE_C
    for sx in (-1, 1):
        b.sub(Sphere((sx * ex, ey, ez + 0.008), EYE_R * 1.02), k=0.014)
        b.add(Ellipsoid((sx * (ex + 0.002), ey + EYE_R * 0.66, ez + 0.002), (EYE_R * 1.2, EYE_R * 0.5, EYE_R * 1.0), rot=(-16, sx * 16, sx * 14)),
              k=0.01, bone="head")
        b.add(Ellipsoid((sx * (ex + 0.004), ey - EYE_R * 0.92, ez + 0.0), (EYE_R * 1.1, EYE_R * 0.34, EYE_R * 0.6), rot=(0, sx * 22, sx * -6)),
              k=0.01, bone="head")
    # shaggy nape crest: black tufts swept back
    for i, (x, y, z, ln) in enumerate(((0.0, 1.15, -0.118, 0.08), (-0.038, 1.13, -0.112, 0.065), (0.038, 1.135, -0.112, 0.07),
                                       (-0.016, 1.1, -0.128, 0.06), (0.022, 1.105, -0.125, 0.055))):
        a = np.array([x, y, z])
        tip = a + np.array([x * 0.6, -ln * 0.45, -ln])
        b.add(Tube([a, (a + tip) / 2 + np.array([0, 0.008, 0]), tip], [0.022, 0.015, 0.004], samples=5), k=0.016, color=CAP, bone="head")
    f0 = b._eval_shape

    # the black cap: bill base, through the eyes, down the nape
    def cap(P):
        z = P[:, 2]
        y_cap = 1.071 - 0.075 * np.clip(-z / 0.15, 0, 1) + 0.012 * np.clip((z - 0.08) / 0.05, 0, 1)
        return np.maximum(y_cap - P[:, 1], 0.96 - P[:, 1])
    b.paint(Func(cap, (-0.3, 0.9, -0.3), (0.3, 1.4, 0.3)), CAP, gloss=60, feather=0.004)
    b.paint(Ellipsoid((0, 0.93, -0.09), (0.1, 0.09, 0.06)), GREY, feather=0.03)             # grey hind-neck
    b.paint(Ellipsoid((0, 0.84, 0.13), (0.09, 0.08, 0.06)), "#f3f1ec", feather=0.03)        # bright breast
    b.detail(strokes((0, 0.95, 0.0), (0.1, 0.22, 0.1), cells=12, length=1.1, width=0.0042, flow=(0, -1, 0), ridge=0.2, seed=4,
                     region=Box((0, 0.93, 0), (0.15, 0.12, 0.15))), depth=0.0008, darken=0.04)
    b.detail(feathers((0, 0.79, 0.075), (0.13, 0.125, 0.115), cells=12, width=0.0036, flow=(0, -1, 0.15), size=0.6,
                      region=Ellipsoid((0, 0.79, 0.16), (0.1, 0.1, 0.06)), seed=6), depth=0.0012, darken=0.05)
    b.detail(strokes(HC, (0.132, 0.128, 0.14), cells=16, length=0.9, width=0.0038,
                     flow=lambda P: np.tile([0.0, -0.25, -1.0], (len(P), 1)), ridge=0.2, seed=9,
                     region=Func(lambda P: 1.1 - P[:, 1], (-0.3, 0.9, -0.3), (0.3, 1.4, 0.3))), depth=0.0007, darken=0.0)
    return b


def bill(m):
    R = euler(BILL_ROT)
    d = R @ np.array([0, 0, 1.0])
    up = R @ np.array([0, 1.0, 0])
    L = BILL_L

    def B(t, h=0.0, x=0.0):
        return BILL_ROOT + d * (L * t) + up * h + np.array([x, 0, 0])

    k = xpiece(m, "bill", color=BILL, gloss=135, bone="head", res=0.0032, lumps=0.0008, lump_freq=22, dents=4, dent_size=0.015, dent_depth=0.001, mottle=0.03)
    # upper mandible: a slim dagger, straight culmen drooping very slightly at the point
    up_t = Tube([B(-0.02, 0.006), B(0.3, 0.004), B(0.62, -0.001), B(0.88, -0.008), B(1.0, -0.014)], [0.03, 0.021, 0.014, 0.007, 0.0025], samples=6)
    k.add(Squash(up_t, B(0.4), (0.72, 1.0, 1.0)), bone="head")
    k.inter(HalfSpace(B(0.5, -0.006), -up), k=0.002)                                          # flat cutting edge
    # lower mandible on the jaw: slimmer, its gonys angling up to meet the tip
    lo_t = Tube([B(0.0, -0.012), B(0.35, -0.013), B(0.7, -0.012), B(0.93, -0.012)], [0.022, 0.015, 0.009, 0.003], samples=6)
    k.add(Squash(lo_t, B(0.4, -0.012), (0.7, 1.0, 1.0)), k=0.002, bone="jaw")
    # gape line, nostril slit, a duller root and a dark worn point
    for sx in (-1, 1):
        k.sub(Capsule(B(0.12, 0.0, sx * 0.012), B(0.24, -0.001, sx * 0.0095), 0.0016), k=0.001, color=BILL_DK)
        k.sub(Tube([B(-0.02, -0.007, sx * 0.02), B(0.4, -0.0075, sx * 0.012), B(0.85, -0.009, sx * 0.004)], 0.0016, samples=5), k=0.0012, color=BILL_DK)
    k.paint(Sphere(B(1.0, -0.012), 0.02), BILL_DK, feather=0.014)
    k.paint(Ellipsoid(B(0.0), (0.035, 0.03, 0.03)), shade(BILL, 0.88), feather=0.012)


# ---------------------------------------------------------------------------------------------------------------
# the reefer jacket


JK = [(Ellipsoid((0, 0.47, -0.012), (0.188, 0.15, 0.182)), 0.0, "hips"),
      (Ellipsoid((0, 0.6, 0.0), (0.198, 0.16, 0.188)), 0.08, "spine"),
      (Ellipsoid((0, 0.735, 0.038), (0.212, 0.14, 0.19)), 0.08, "chest"),
      (Ellipsoid((0, 0.845, -0.005), (0.195, 0.07, 0.15)), 0.07, "chest")]


def jacket_base(P):
    d = JK[0][0](P)
    for prim, k, _ in JK[1:]:
        d = smin_np(d, prim(P), k)
    return d


def frozen(piece):
    """The piece's shape as it is now (later ops don't feed back into it): a base surface for Shell/snap."""
    ops = list(piece.ops)

    def f(P):
        d = None
        for op in ops:
            if op.kind == "add":
                b = op.prim(P)
                d = b if d is None else smin_np(d, b, op.k) if op.k > 0 else np.minimum(d, b)
            elif op.kind == "sub":
                d = smax_np(d, -op.prim(P), op.k) if op.k > 0 else np.maximum(d, -op.prim(P))
            elif op.kind == "inter":
                d = smax_np(d, op.prim(P), op.k) if op.k > 0 else np.maximum(d, op.prim(P))
        return d
    return f


def blotches(freq, thresh, seed, region=None, feather=0.02, soft=0.12):
    def fn(P):
        n = fbm(P * freq, 3, seed)
        w = np.clip((n - thresh) / soft, 0, 1)
        if region is not None:
            w = w * np.clip(0.5 - region(P) / (2 * feather), 0, 1)
        return w
    return fn


def jacket(m):
    c = xpiece(m, "jacket", color=NAVY, gloss=30, bone="spine", res=0.006, lumps=0.0028, lump_freq=8, dents=22, dent_size=0.035,
               dent_depth=0.0035, mottle=0.07)
    for prim, k, bone in JK:
        c.add(prim, k=k, bone=bone)
    c.inter(HalfSpace((0, 0.355, 0), (0, -1, 0)), k=0.01)
    c.sub(Ellipsoid((0, 0.355, 0.0), (0.162, 0.12, 0.155)), k=0.015)                        # hollow hem
    # the V opening showing the white breast (the bib in the body piece fills it)
    c.sub(Poly2D([(0.0, 0.665), (0.092, 0.895), (-0.092, 0.895)], depth=(0.04, 0.5), round=0.006), k=0.012)
    f = jacket_base

    # double-breasted overlap: the wearer's left panel lies over the right
    def overlap(P):
        edge = 0.05 + (P[:, 1] - 0.55) * 0.02
        w = np.clip((edge - P[:, 0]) / 0.006 + 0.5, 0, 1)
        front = np.clip((P[:, 2] - 0.1) / 0.04, 0, 1)
        top = np.clip((0.68 - P[:, 1]) / 0.02, 0, 1)
        return -w * front * top
    c.detail(overlap, depth=0.006, darken=0)
    edge = surface_curve(f, [(0.052, 0.665, 0.25), (0.05, 0.5, 0.25), (0.046, 0.365, 0.22)], 22)
    c.sub(Segs(edge[:-1] + np.array([0.004, 0, 0]), edge[1:] + np.array([0.004, 0, 0]), 0.0038), k=0.003, color=NAVY_DK)
    # seams: back seam, side seams, a back vent the tail streamers poke out of
    back = surface_curve(f, [(0, 0.86, -0.12), (0, 0.6, -0.2), (0, 0.36, -0.19)], 20)
    c.sub(Segs(back[:-1], back[1:], 0.0034), k=0.003, color=NAVY_DK)
    c.sub(Box((0, 0.39, -0.19), (0.012, 0.045, 0.05)), k=0.006, color=NAVY_DK)
    for sx in (-1, 1):
        side = surface_curve(f, [(sx * 0.19, 0.82, -0.02), (sx * 0.21, 0.65, -0.02), (sx * 0.19, 0.37, -0.02)], 18)
        c.sub(Segs(side[:-1], side[1:], 0.003), k=0.003, color=NAVY_DK)
    hem = snap(f, [(np.sin(a) * 0.19, 0.37, np.cos(a) * 0.18) for a in np.linspace(-np.pi * 0.96, np.pi * 0.96, 26)])
    c.sub(stitches(hem, 60, length=0.01, r=0.0022), k=0.0015, color=NAVY_DK)
    # battered: frayed nicks along the hem, a darned tear on the right hip, worn shiny patches
    rng = np.random.default_rng(3)
    for a in rng.uniform(-np.pi, np.pi, 14):
        p0 = snap(f, [(np.sin(a) * 0.19, 0.358, np.cos(a) * 0.18)])[0]
        c.sub(Sphere(p0 + np.array([0, -0.004, 0]), rng.uniform(0.005, 0.009)), k=0.004)
    tear = surface_curve(f, [(0.16, 0.5, 0.13), (0.185, 0.47, 0.1), (0.2, 0.43, 0.07)], 10)
    c.sub(Tube(tear, 0.0028), k=0.002, color=NAVY_DK)
    T = tear[1:] - tear[:-1]
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = gradient(f, tear[:-1])
    acr = np.cross(N, T)
    mids = (tear[1:] + tear[:-1]) / 2 + N * 0.006
    c.add(Segs(mids - acr * 0.011, mids + acr * 0.011, 0.0022), k=0.0015, color=CORD)
    c.pattern(blotches(9.0, 0.28, 31, region=Func(lambda P: P[:, 1] - 0.52, (-1, -1, -1), (1, 2, 1)), feather=0.08), SALT)
    c.pattern(blotches(7.0, 0.42, 32, region=Func(lambda P: 0.74 - P[:, 1], (-1, -1, -1), (1, 2, 1)), feather=0.06), SALT)
    c.pattern(specks(70.0, 0.62, seed=12), NAVY_LT)

    # pocket flaps
    pk = xpiece(m, "pockets", color=NAVY, gloss=30, bone="hips", res=0.005, lumps=0.0015, mottle=0.07)
    for sx, y, ang in ((-1, 0.45, -6), (1, 0.44, 8)):
        a = np.radians(ang)
        cx = sx * 0.125
        pts = [(cx + dx * np.cos(a) - dy * np.sin(a), y + dx * np.sin(a) + dy * np.cos(a)) for dx, dy in ((-0.065, 0.022), (0.065, 0.022), (0.065, -0.026), (-0.065, -0.026))]
        pk.add(Shell(f, -0.005, 0.01, Poly2D(pts, depth=(0.0, 0.5)), round=0.007), bone="hips")
        st = snap(f, [(cx - 0.055 * np.cos(a), y - 0.055 * np.sin(a) - 0.016, 0.3), (cx + 0.055 * np.cos(a), y + 0.055 * np.sin(a) - 0.016, 0.3)], offset=0.01)
        pk.sub(stitches(st, 8, length=0.008, r=0.0018), k=0.0012, color=NAVY_DK)
    pk.pattern(blotches(9.0, 0.3, 33), SALT)

    # collar and lapels
    col = xpiece(m, "collar", color=NAVY_LT, gloss=30, bone="chest", res=0.005, lumps=0.002, dents=6, dent_size=0.025, dent_depth=0.0025, mottle=0.07)
    col.add(Torus((0, 0.892, -0.005), 0.12, 0.031, rot=(-8, 0, 0)), bone="neck")
    col.add(Ellipsoid((0, 0.905, -0.085), (0.125, 0.05, 0.06)), k=0.03, bone="neck")              # collar stands up at the back
    col.sub(Poly2D([(-0.05, 0.75), (0.05, 0.75), (0.07, 1.0), (-0.07, 1.0)], depth=(0.06, 0.4)), k=0.02)
    for sx in (-1, 1):
        pts = [(0.074, 0.905), (0.18, 0.85), (0.152, 0.82), (0.185, 0.8), (0.012, 0.66), (0.0, 0.68)]
        pts = [(sx * x, y) for x, y in pts]
        if sx < 0:
            pts = pts[::-1]
        col.add(Shell(f, -0.008, 0.012 + 0.003 * (sx < 0), Poly2D(pts, depth=(0.05, 0.5)), round=0.008), k=0.012, bone="chest")
        ed = snap(f, [(sx * 0.152, 0.82, 0.25), (sx * 0.185, 0.8, 0.25), (sx * 0.025, 0.675, 0.25)], offset=0.012)
        col.sub(stitches(ed, 12, length=0.009, r=0.0018), k=0.0012, color=NAVY_DK)
    col.pattern(blotches(9.0, 0.3, 34), SALT)
    col.pattern(specks(70.0, 0.62, seed=13), "#4a5a7c")

    # brass buttons: two rows, the lower right one lost (a loose thread where it was)
    bt = xpiece(m, "buttons", color=BRASS, gloss=175, bone="spine", res=0.0032, lumps=0.0005, mottle=0.06)
    for j, (y, bone) in enumerate(((0.62, "spine"), (0.51, "hips"))):
        for sx in (-1, 1):
            x = sx * 0.09
            p0, n0 = onsurf(f, [(x, y, 0.3)])
            p0, n0 = p0[0], n0[0]
            lift = 0.006 if sx < 0 else 0.0
            if j == 1 and sx > 0:
                bt.add(Tube([p0 + n0 * 0.002, p0 + n0 * 0.008 + np.array([0.004, -0.006, 0]), p0 + n0 * 0.006 + np.array([0.002, -0.022, 0])],
                            0.0016, samples=4), k=0.001, color=CORD, gloss=40, bone=bone)
                continue
            button(bt, p0 + n0 * (0.003 + lift), n0, 0.019, BRASS, holes=0, bone=bone)
            pc = p0 + n0 * (0.012 + lift)
            Rf = surf_frame(n0)
            bt.sub(Tube([pc + Rf @ np.array([-0.008, 0.003, 0]), pc + Rf @ np.array([0, -0.007, 0]), pc + Rf @ np.array([0.008, 0.003, 0])], 0.002, samples=4),
                   k=0.001, color="#86621f")       # a little anchor fluke stamped in
            bt.sub(Capsule(pc + Rf @ np.array([0, 0.008, 0]), pc + Rf @ np.array([0, -0.006, 0]), 0.0018), k=0.001, color="#86621f")


def sleeves(m):
    for sx, s in ((-1, "L"), (1, "R")):
        sh = np.array([sx * 0.2, 0.82, 0.0])
        el = np.array([sx * 0.262, 0.64, -0.005])
        wr = np.array([sx * 0.282, 0.485, 0.02])
        sl = xpiece(m, f"sleeve_{s}", color=NAVY, gloss=30, bone=f"elbow_{s}", res=0.0058, lumps=0.0025, dents=6, dent_size=0.025, dent_depth=0.0025, mottle=0.07)
        sl.add(Ellipsoid(sh + (sx * 0.01, -0.02, 0), (0.078, 0.085, 0.085)), bone=f"arm_{s}")
        sl.add(Capsule(sh + (sx * 0.01, -0.03, 0), el, 0.072, 0.062), k=0.035, bone=f"arm_{s}")
        sl.add(Capsule(el, wr, 0.062, 0.056), k=0.035, bone=f"elbow_{s}")
        d = (wr - el) / np.linalg.norm(wr - el)
        sl.add(Cylinder(wr - d * 0.005, 0.062, 0.026, rot=look_rot(d), round=0.016), k=0.01, bone=f"hand_{s}")   # turned-back cuff
        sl.sub(Capsule(wr - d * 0.01, wr + d * 0.2, 0.042), k=0.008)
        sl.sub(Torus(wr - d * 0.03, 0.062, 0.003, rot=look_rot(d)), k=0.002, color=NAVY_DK)
        for i in range(3):                                                                  # crumpled elbow creases
            pa = el + np.array([sx * -0.01, 0.02 - i * 0.016, 0.06])
            sl.sub(Capsule(pa + (sx * 0.03, 0.008, -0.02), pa + (-sx * 0.028, -0.004, 0.0), 0.0042), k=0.005)
        base = frozen(sl)
        if s == "L":   # tweed patch on the left elbow, big cross-stitches round it
            pc = snap(base, [el + np.array([-0.03, -0.01, -0.06])])[0]
            nrm = gradient(base, pc[None])[0]
            Rf = surf_frame(nrm)
            region = Ellipsoid(pc, (0.042, 0.05, 0.042), rot=Rf)
            sl.add(Shell(base, -0.003, 0.005, region, round=0.004), k=0.003, color=PATCH, bone=f"elbow_{s}")
            ring = [pc + Rf @ np.array([np.cos(a) * 0.04, np.sin(a) * 0.048, 0.0]) for a in np.linspace(0, 2 * np.pi, 14, endpoint=False)]
            ring = snap(base, np.array(ring), offset=0.005)
            A, Bp = [], []
            for p in ring:
                for dd in ((0.005, 0.005), (0.005, -0.005)):
                    o = Rf @ np.array([dd[0], dd[1], 0])
                    A.append(p - o)
                    Bp.append(p + o)
            sl.add(Segs(np.array(A), np.array(Bp), 0.0018), k=0.001, color="#d9cfb4", bone=f"elbow_{s}")
            sl.pattern(lambda P, pc=pc: np.clip((0.05 - np.linalg.norm(P - pc, axis=1)) / 0.01, 0, 1) * specks(150.0, 0.4, seed=40)(P), "#5b4d3a")
        sl.pattern(blotches(9.0, 0.32, 35 + int(sx)), SALT)
        sl.pattern(specks(70.0, 0.62, seed=14 + int(sx)), NAVY_LT)

        # the wing tip as a hand: pale grey, primaries darkening to slate at the tips
        w = xpiece(m, f"wing_{s}", color=GREY, gloss=45, bone=f"hand_{s}", res=0.0045, lumps=0.0015, dents=3, dent_size=0.015, dent_depth=0.001, mottle=0.04)
        w.add(Capsule(wr - d * 0.04, wr + d * 0.03, 0.042, 0.042), bone=f"hand_{s}")
        pc = wr + d * 0.075 + np.array([sx * 0.004, 0, 0.008])
        w.add(Ellipsoid(pc, (0.034, 0.072, 0.06), rot=(6, 0, sx * -6)), k=0.025, bone=f"hand_{s}")
        for i, dz in enumerate((-0.03, -0.006, 0.018, 0.04)):
            a = pc + np.array([0, 0.02, dz * 0.9])
            tip = pc + np.array([sx * (0.004 - i * 0.002), -0.115 + abs(dz - 0.005) * 0.8 + i * 0.005, dz * 1.2 - 0.01])
            w.add(Squash(Capsule(a, tip, 0.024, 0.014), (a + tip) / 2, (0.6, 1.0, 1.0)), k=0.012, bone=f"hand_{s}")
            if i < 3:
                g0 = (a + tip) / 2 + np.array([sx * 0.016, 0.0, 0.012])
                w.sub(Capsule(g0 + np.array([0, 0.035, 0]), g0 + np.array([0, -0.045, 0.003]), 0.0026), k=0.002)
        w.paint(Func(lambda P, y0=pc[1]: P[:, 1] - (y0 - 0.075), (-1, -1, -1), (1, 2, 1)), "#6b727c", feather=0.035)
        w.detail(strokes(pc, (0.045, 0.1, 0.06), cells=7, length=1.2, width=0.0035, flow=(0, -1, 0), ridge=0.2, seed=20 + int(sx)), depth=0.0008, darken=0.06)


def legs(m):
    for sx, s in ((-1, "L"), (1, "R")):
        lg = xpiece(m, f"leg_{s}", color=LEG, gloss=80, bone=f"knee_{s}", res=0.0035, lumps=0.0008)
        lg.add(Capsule((sx * 0.085, 0.4, -0.005), (sx * 0.085, 0.27, 0.005), 0.025, 0.021), bone=f"leg_{s}")
        lg.add(Capsule((sx * 0.085, 0.27, 0.005), (sx * 0.086, 0.2, 0.012), 0.02, 0.019), k=0.012, bone=f"knee_{s}")
        for y in (0.3, 0.28, 0.26):
            lg.sub(Torus((sx * 0.085, y, 0.006), 0.02, 0.0016), k=0.0015)
        # rubber sea-boot: a shaft with a rolled cream sock top, a rounded toe and a thick sole
        bt = xpiece(m, f"boot_{s}", color=BOOT, gloss=150, bone=f"foot_{s}", res=0.0042, lumps=0.0016, dents=5, dent_size=0.018, dent_depth=0.0018, mottle=0.04)
        x = sx * 0.087
        bt.add(Capsule((x, 0.235, 0.0), (x, 0.08, 0.012), 0.046, 0.05), bone=f"knee_{s}")
        bt.add(Ellipsoid((x + sx * 0.004, 0.05, 0.05), (0.056, 0.048, 0.098)), k=0.03, bone=f"foot_{s}")
        bt.add(Ellipsoid((x + sx * 0.004, 0.024, 0.048), (0.061, 0.026, 0.104)), k=0.008, color="#1b1d20", gloss=70, bone=f"foot_{s}")
        bt.inter(HalfSpace((0, 0.0, 0), (0, -1, 0)), k=0.002)
        bt.sub(Cylinder((x, 0.26, 0.0), 0.036, 0.04), k=0.006)
        bt.add(Torus((x, 0.238, 0.002), 0.046, 0.017), k=0.006, color=SOCK, gloss=25, bone=f"knee_{s}")
        bt.detail(ribs((x, 0.24, 0.0), (0, 1, 0), n=26, sharp=3, region=Box((x, 0.24, 0.0), (0.08, 0.022, 0.08))), depth=0.0018, darken=0.1)
        for y in (0.15, 0.12):                                                              # rubber creases at the ankle
            bt.sub(Tube([(x - 0.05, y, 0.03), (x, y - 0.006, 0.055), (x + 0.05, y, 0.03)], 0.0026, samples=5), k=0.003)
        bt.sub(Tube([(x - 0.06, 0.026, -0.02), (x, 0.026, 0.148), (x + 0.06, 0.026, -0.02)], 0.002, samples=6), k=0.0015)
        bt.pattern(blotches(12.0, 0.35, 41 + int(sx), region=Func(lambda P: P[:, 1] - 0.09, (-1, -1, -1), (1, 2, 1)), feather=0.04), "#6b6f6c")


def tail(m):
    t = xpiece(m, "tail", color=WHITE, gloss=45, bone="tail2", res=0.0042, lumps=0.0012, dents=3, dent_size=0.015, dent_depth=0.0012, mottle=0.03)
    t.add(Ellipsoid((0, 0.4, -0.13), (0.07, 0.045, 0.07), rot=(-30, 0, 0)), bone="tail")
    for sx in (-1, 1):
        # long forked streamers: swept back and down from under the hem, outer web dusky grey
        pts = [(sx * 0.02, 0.41, -0.14), (sx * 0.045, 0.35, -0.24), (sx * 0.075, 0.27, -0.33), (sx * 0.105, 0.19, -0.4), (sx * 0.13, 0.13, -0.45)]
        P, Rr = catmull(np.array(pts), np.array([0.042, 0.034, 0.024, 0.013, 0.004]), 6)
        lat = np.array([1.0, 0.0, -sx * 0.3])
        n = len(P)
        for i in range(n - 1):
            a, b2 = P[i], P[i + 1]
            tg = (b2 - a) / np.linalg.norm(b2 - a)
            x = lat - tg * (lat @ tg)
            x /= np.linalg.norm(x)
            z = np.cross(x, tg)
            Rf = np.stack([x, tg, z], axis=1)
            seg = Ellipsoid((a + b2) / 2, (max(Rr[i], 0.004), np.linalg.norm(b2 - a) * 0.75, max(Rr[i] * 0.4, 0.0035)), rot=Rf)
            t.add(seg, k=0.008, bone="tail" if i < n // 2 else "tail2")
        t.paint(Func(lambda Q, sx=sx: (0.04 + 0.33 * (0.4 - Q[:, 1])) - sx * Q[:, 0], (-1, -1, -1), (1, 2, 1)), GREY_DK, feather=0.008)
        t.paint(Func(lambda Q: 0.24 - Q[:, 1], (-1, -1, -1), (1, 2, 1)), "#4d535c", feather=0.03)
    # short central tail feathers fanning between them
    for dx in (-0.025, 0.0, 0.025):
        t.add(Squash(Capsule((dx * 0.5, 0.41, -0.14), (dx * 1.6, 0.33, -0.27), 0.03, 0.02), (0, 0.37, -0.2), (1.0, 0.45, 1.0)), k=0.012, bone="tail")
    t.detail(combed((0, 0.48, -0.08), (0, 0.4, -1), n=30, sharp=3, wobble=0.3, wfreq=20), depth=0.001, darken=0.05)


def neckerchief(m, f):
    nk = xpiece(m, "neckerchief", color=RED, gloss=50, bone="neck", res=0.0042, lumps=0.0015, dents=6, dent_size=0.018, dent_depth=0.002, mottle=0.06)
    c = np.array([0, 0.915, 0.01])
    nk.add(Torus(c, 0.094, 0.025, rot=(16, 0, 0)), bone="neck")
    kc = np.array([0.022, 0.868, 0.168])
    nk.add(Ellipsoid(kc, (0.036, 0.03, 0.026), rot=(0, 0, -25)), k=0.014, bone="neck")
    for sx in (-1, 1):   # the scarf ends wrap from the ring round to the knot
        nk.add(Tube([c + np.array([sx * 0.08, -0.01, 0.06]), kc + np.array([sx * 0.045, 0.012, -0.02]), kc + np.array([sx * 0.01, 0.0, -0.005])],
                    [0.022, 0.022, 0.02], samples=5), k=0.012, bone="neck")
    # two flared ends tumbling over the jacket's V
    for sx, ln, sw in ((-1, 0.14, 0.035), (1, 0.115, -0.012)):
        a = kc + np.array([sx * 0.008, -0.012, 0.004])
        mid = a + np.array([sx * 0.02 + sw * 0.4, -ln * 0.5, 0.014])
        tip = a + np.array([sx * 0.035 + sw, -ln, 0.006])
        fl = Tube([a, mid, tip], [0.022, 0.032, 0.01], samples=6)
        nk.add(Squash(fl, mid, (1.0, 1.0, 0.42)), k=0.01, bone="chest")
        nk.sub(Capsule(a + np.array([0, -0.01, 0.012]), tip + np.array([-sx * 0.006, 0.01, 0.006]), 0.0026), k=0.002, color=RED_DK)
    for ang in (-40, -15, 20, 50):                                                          # fold creases from the knot
        q = np.radians(ang)
        p1 = kc + np.array([np.cos(q) * 0.03, np.sin(q) * 0.02, -0.01])
        p2 = c + np.array([np.cos(q) * 0.1, 0.0, 0.02 + np.sin(q) * 0.02])
        nk.sub(Capsule(p1, p2, 0.0026), k=0.003, color=RED_DK)

    # lanyard: a white cord round the neck, down over the lapels to a brass pea whistle
    wc = snap(jacket_base, [(0.055, 0.64, 0.3)], offset=0.026)[0]
    ly = xpiece(m, "lanyard", color=CORD, gloss=40, bone="chest", res=0.0028, lumps=0.0004, mottle=0.04)
    for sx in (-1, 1):
        guide = [(sx * 0.085, 0.885, 0.07), (sx * 0.105, 0.84, 0.13), (sx * 0.075 + 0.02, 0.74, 0.2), wc + np.array([sx * 0.006, 0.02, 0.0])]
        pts = curve(guide, 16)
        pts[1:-1] = snap(jacket_base, pts[1:-1], offset=0.016)
        ly.add(Tube(pts, 0.0032), k=0.002, bone="chest")
    ly.add(Torus(wc + np.array([0, 0.016, 0.0]), 0.008, 0.0024, rot=(90, 0, 0)), k=0.002, color=BRASS, gloss=200, bone="chest")
    wh = xpiece(m, "whistle", color=BRASS, gloss=200, rigid="chest", res=0.0024, lumps=0.0003, mottle=0.05, ao=False)
    body = wc + np.array([0.0, -0.002, 0.004])
    wh.add(Cylinder(body, 0.0135, 0.016, rot=(0, 0, 90), round=0.004))
    wh.add(Box(body + np.array([-0.026, 0.006, 0.0]), (0.017, 0.0055, 0.008), rot=(0, 0, -6), round=0.003), k=0.004)
    wh.sub(Box(body + np.array([-0.004, 0.012, 0.0]), (0.005, 0.006, 0.006)), k=0.002, color="#5e4318")
    wh.sub(Cylinder(body + np.array([0.016, 0, 0]), 0.009, 0.004, rot=(0, 0, 90)), k=0.002, color="#5e4318")
    wh.paint(Sphere(body + np.array([0.004, 0.01, 0.01]), 0.008), "#f1d58b", gloss=240, feather=0.004)
