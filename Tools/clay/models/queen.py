"""The Queen of the Grey Sea — a gentle giant octopus, modelled at real size: a ~5 m storm-grey mantle mottled with
violet and freckled with big pale spots, huge kind golden eyes (horizontal-bar pupils, heavy soft lids) on raised
mounds, and eight ~11 m arms with pale lilac suckers. Back and front arms float out on the water with their tips
rolled up; the two side arms (1 and 6) rise and curl beside her face. A hand-made puppet: lumpy, thumb-dented,
tool-scored folds — but big, simple shapes so she reads from a boat 40 m away.

Rig (Unity coords, origin = sea level under the body, she faces +Z):
  root > body > arm_<i>_<j> (i 0-7, j 0-5 root->tip), eye_L, eye_R, crown
  Arm i leaves the body at azimuth 22.5 + 45*i degrees clockwise from the front seen from above: 0 front-right,
  1 right (raised), 2 back-right, 3 back, 4 back(-left), 5 back-left, 6 left (raised), 7 front-left.
Pieces: body, arm_0..arm_7 (skinned), eye_L / eye_R (rigid to eye_L / eye_R), lid_L / lid_R (hidden blink lids, rigid
to the eye bones), crown (hidden; the sunken crown itself, scaled up to sit on her head; rigid to the crown bone)."""
import numpy as np
import clay
from clay import *
from kit import *
from kit_chars import *
from tern import blotches

OUT = "chars/queen"

GREY = "#5c6574"         # storm grey
GREY_DK = "#454c59"
VIOLET = "#6c5787"
VIOLET_DK = "#4e3d66"
PALE = "#c9bccf"         # suckers, underside
SPOT = "#d8cfdc"         # pale spots
IRIS = "#e2a636"
IRIS_DK = "#a8661c"
PUPIL = "#191317"

S = 1.0                  # metres
EYE_R = 0.84
EYE_C = np.array([1.42, 3.2, 1.78])       # right eye centre
EYE_DIR = np.array([0.3, 0.02, 1.0]) / np.linalg.norm([0.3, 0.02, 1.0])
BONE_S = [0.0, 1.8, 3.6, 5.4, 7.2, 9.0]   # arc length of each arm bone along its arm

BODY = [(Ellipsoid((0, 0.85, 0.2), (2.45, 0.95, 2.45)), 0.0),                      # arm crown / web
        (Ellipsoid((0, 2.55, 0.55), (2.3, 1.75, 2.05)), 0.9),                      # head (eye region)
        (Ellipsoid((0, 4.9, -1.35), (2.5, 2.55, 2.7), rot=(-28, 0, 0)), 1.2),      # the great mantle, leaning back
        (Ellipsoid((0, 6.1, -2.6), (1.9, 1.7, 1.8), rot=(-35, 0, 0)), 0.9)]        # the sagging bulb at the top-back


def body_base(P):
    d = BODY[0][0](P)
    for prim, k in BODY[1:]:
        d = smin_np(d, prim(P), k)
    return d


class QueenModel(Model):
    """Model with ambient occlusion sampled at her scale and the scaled-up sunken crown appended as a hidden part."""

    def build(self):
        orig = clay.bake_ao
        clay.bake_ao = lambda f, P, N: orig(f, P, N, steps=5, delta=0.11, strength=0.9)
        try:
            parts = super().build()
        finally:
            clay.bake_ao = orig
        parts.append(crown_part(self))
        return parts


# ---------------------------------------------------------------------------------------------------------------


def arm_profile(i):
    """Control points (radial r, height y, lateral) for arm i, plus a length factor."""
    sw = (-1) ** i * (0.6 + 0.4 * ((i * 37) % 5) / 4)
    if i in (1, 6):   # the raised side arms, curling up beside her face
        pts = [(1.7, 1.5, 0), (2.9, 1.9, 0.25 * sw), (3.8, 3.0, 0.45 * sw), (4.3, 4.4, 0.5 * sw), (4.2, 5.8, 0.3 * sw),
               (3.7, 6.9, 0.0), (3.0, 7.3, -0.2 * sw), (2.55, 6.85, -0.25 * sw), (2.75, 6.35, -0.15 * sw), (3.15, 6.45, -0.05 * sw)]
    else:
        reach = 1.0 + 0.06 * (((i * 53) % 7) - 3) / 3
        hump = 0.35 + 0.25 * ((i * 29) % 3)
        pts = [(1.55, 1.0, 0), (3.0, 0.45, 0.25 * sw), (4.8, 0.55 + hump, 0.6 * sw), (6.6, 0.5, 0.55 * sw), (8.2, 0.35, 0.1 * sw),
               (9.4, 0.55, -0.35 * sw), (10.2, 1.25, -0.55 * sw), (10.15, 2.0, -0.5 * sw), (9.55, 2.2, -0.3 * sw), (9.2, 1.75, -0.15 * sw),
               (9.5, 1.45, -0.1 * sw)]
        pts = [(r * reach if k > 0 else r, y, l) for k, (r, y, l) in enumerate(pts)]
    return pts


def arm_path(i):
    th = np.radians(22.5 + 45 * i)
    u = np.array([np.sin(th), 0.0, np.cos(th)])
    w = np.array([np.cos(th), 0.0, -np.sin(th)])
    ctrl = np.array([u * r + np.array([0, y, 0]) + w * l for r, y, l in arm_profile(i)])
    P = curve(ctrl, 160)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    return P, s


def arm_radius(s, L):
    t = np.clip(s / L, 0, 1)
    return 0.07 + 0.74 * (1 - t) ** 1.15


def build():
    m = QueenModel("queen", res=0.04)
    m.weight_softness = 0.25
    m.decimate_min = 3000
    m.bone("root")
    m.bone("body", "root", (0, 1.4, 0))
    paths = []
    for i in range(8):
        P, s = arm_path(i)
        paths.append((P, s))
        for j, sj in enumerate(BONE_S):
            sj = min(sj, s[-1] * 0.82)
            pos = np.array([np.interp(sj, s, P[:, k]) for k in range(3)])
            m.bone(f"arm_{i}_{j}", "body" if j == 0 else f"arm_{i}_{j - 1}", pos)
    for sx, sd in ((-1, "L"), (1, "R")):
        m.bone(f"eye_{sd}", "body", EYE_C * np.array([sx, 1, 1]))
    seat = crown_seat()
    m.bone("crown", "body", seat[0])

    body = mantle(m)
    for i, (P, s) in enumerate(paths):
        arm(m, i, P, s)
    eyes_q(m)
    budget(m, {"body": 26000, "arm_*": 9500, "eye_*": 2200, "lid_*": 1000})

    m.socket("bust", "body", (0, 3.2, 2.5))
    m.socket("talk", "body", (0, 9.0, 0.0))
    m.socket("crown", "crown", tuple(seat[0]))
    m.socket("eye_L", "eye_L", tuple(EYE_C * np.array([-1, 1, 1])))
    m.socket("eye_R", "eye_R", tuple(EYE_C))
    return m


def mantle(m):
    b = xpiece(m, "body", color=GREY, gloss=70, bone="body", res=0.05, lumps=0.035, lump_freq=1.1, dents=46, dent_size=0.38,
               dent_depth=0.045, mottle=0.07, seed=5)
    for prim, k in BODY:
        b.add(prim, k=k, bone="body")
    # raised eye mounds with heavy, kind upper lids (outer ends drooping) and soft lower lids
    for sx in (-1, 1):
        c = EYE_C * np.array([sx, 1, 1])
        d = EYE_DIR * np.array([sx, 1, 1])
        b.add(Sphere(c - d * 0.25, EYE_R * 1.45), k=0.45, bone="body")
        b.sub(Sphere(c + d * 0.08, EYE_R * 1.04), k=0.12)
        b.add(Ellipsoid(c + np.array([sx * 0.04, EYE_R * 0.92, 0.0]) - d * 0.04, (EYE_R * 1.22, EYE_R * 0.36, EYE_R * 0.98),
                        rot=(-14, sx * 18, sx * -9)), k=0.14, bone="body")
        b.add(Ellipsoid(c + np.array([sx * 0.03, -EYE_R * 0.95, 0.0]) - d * 0.04, (EYE_R * 1.15, EYE_R * 0.3, EYE_R * 0.78),
                        rot=(0, sx * 20, sx * 7)), k=0.12, bone="body")
    # the siphon on her left side, below the eye
    b.add(Tube([(-1.9, 1.75, 0.9), (-2.35, 1.6, 1.25), (-2.55, 1.35, 1.45)], [0.42, 0.33, 0.3], samples=5), k=0.3, bone="body")
    b.sub(Capsule((-2.5, 1.4, 1.42), (-2.85, 1.2, 1.65), 0.16), k=0.08, color=VIOLET_DK)
    f0 = body_base
    # tool-scored folds: brow creases over the eyes, sagging folds round the mantle, a few wrinkles under the eyes
    for i, (y, z, w) in enumerate(((4.15, 1.55, 1.1), (4.5, 1.15, 1.35), (4.85, 0.65, 1.55))):
        pts = surface_curve(b._eval_shape, [(-w, y - 0.2, z - 0.3), (0, y, z), (w, y - 0.2, z - 0.3)], 18)
        b.sub(Segs(pts[:-1], pts[1:], 0.07), k=0.07)
    for k, a in enumerate(np.linspace(-2.4, 2.4, 9)):
        top = np.array([np.sin(a) * 2.2, 6.3 - abs(a) * 0.2, -1.8 + np.cos(a) * 1.9])
        bot = np.array([np.sin(a) * 2.6, 4.2, -1.1 + np.cos(a) * 2.2])
        pts = snap(f0, curve([top, (top + bot) / 2 + np.array([0.1 * np.sin(k), 0, 0]), bot], 10))
        b.sub(Segs(pts[:-1], pts[1:], 0.06), k=0.06)
    for sx in (-1, 1):
        for dy in (0.0, -0.22):
            c = EYE_C * np.array([sx, 1, 1])
            pts = surface_curve(b._eval_shape, [c + np.array([-sx * 0.55, -0.85 + dy, 0.2]), c + np.array([0, -0.98 + dy, 0.35]), c + np.array([sx * 0.6, -0.8 + dy, 0.0])], 10)
            b.sub(Segs(pts[:-1], pts[1:], 0.05), k=0.05)
    # colour: storm grey above, violet mottling, a darker crown, pale web underneath
    b.pattern(blotches(0.55, -0.05, 21, soft=0.35), VIOLET)
    b.pattern(blotches(1.4, 0.25, 22, soft=0.25), VIOLET_DK)
    b.paint(Ellipsoid((0, 6.4, -2.2), (2.3, 1.8, 2.2)), GREY_DK, feather=0.9)
    b.paint(Func(lambda P: P[:, 1] - 0.8, (-9, -9, -9), (9, 9, 9)), PALE, feather=0.5)
    # big pale spots, pressed in
    rng = np.random.default_rng(7)
    sp, rr = [], []
    while len(sp) < 120:
        th = rng.uniform(0.0, 2.6)
        ph = rng.uniform(0, 2 * np.pi)
        dirv = np.array([np.sin(th) * np.sin(ph), np.cos(th), np.sin(th) * np.cos(ph)])
        p = np.array([0, 4.2, -0.6]) + dirv * 3.8
        q = p.copy()
        if any(np.linalg.norm(q - EYE_C * np.array([sx, 1, 1])) < EYE_R * 2.1 for sx in (-1, 1)):
            continue
        if q[1] < 1.4:
            continue
        sp.append(p)
        rr.append(rng.uniform(0.09, 0.2) + (0.1 if rng.uniform() < 0.25 else 0.0))
    sp = snap(f0, np.array(sp))
    spots = Segs(sp, sp, np.array(rr))
    b.paint(spots, SPOT, gloss=80, feather=0.04)
    b.detail(lambda P: np.clip(-spots(P) / 0.05, 0, 1), depth=0.012, darken=0.0)
    # thumb-smoothed strokes over the mantle (the animator's hand)
    b.detail(strokes((0, 4.0, -0.6), (2.6, 3.2, 2.8), cells=16, length=0.9, width=0.06, flow=(0, -1, 0.3), jitter=25, ridge=0.3,
                     density=0.7, seed=9), depth=0.018, darken=0.05)
    return b


def arm(m, i, P, s):
    L = s[-1]
    R = arm_radius(s, L)
    bones = [f"arm_{i}_{j}" for j in range(6)]
    a = xpiece(m, f"arm_{i}", color=GREY, gloss=75, bone=bones[-1], res=0.032, lumps=0.022, lump_freq=1.6, dents=14, dent_size=0.26,
               dent_depth=0.03, mottle=0.07, seed=30 + i)
    cuts = [0] + [int(np.searchsorted(s, min(sj, L * 0.82))) for sj in BONE_S[1:]] + [len(P) - 1]
    cuts = sorted(set(cuts))
    while len(cuts) < 7:
        cuts.insert(-1, cuts[-2] + 1)
    for j in range(6):
        a0, a1 = cuts[j], cuts[j + 1]
        idx = list(range(a0, a1 + 1, 3))
        if idx[-1] != a1:
            idx.append(a1)
        pts, rad = P[idx], R[idx]
        a.add(Segs(pts[:-1], pts[1:], rad[:-1], rad[1:]), k=0.12 if j else 0.0, bone=bones[j])
    # sucker side: parallel-transported 'under' frame starting face-down
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    u = np.array([0, -1.0, 0])
    under = []
    for k in range(len(P)):
        u = u - (u @ T[k]) * T[k]
        u /= np.linalg.norm(u)
        under.append(u.copy())
    under = np.array(under)
    side = np.cross(T, under)
    from scipy.spatial import cKDTree
    tree = cKDTree(P)

    def underside(Q):
        _, k = tree.query(Q, workers=-1)
        return -((Q - P[k]) * under[k]).sum(1) + R[k] * 0.3

    a.paint(Func(underside, *a.bounds()), PALE, feather=0.08)
    # suckers: two staggered rows of pressed discs with cups, shrinking to the tip
    A, rr, cups = [], [], []
    sk = 1.4
    row = 0
    while sk < L - 0.15:
        k = int(np.searchsorted(s, sk))
        r = R[k]
        o = (-1) ** row
        c = P[k] + under[k] * r * 0.78 + side[k] * o * r * 0.4
        A.append(c)
        rr.append(max(0.05, r * 0.36))
        cups.append(c + under[k] * r * 0.2)
        sk += max(0.11, r * 0.48)
        row += 1
    A = np.array(A)
    a.add(Segs(A, A, np.array(rr)), k=0.04, color=PALE, gloss=110)
    cu = np.array(cups)
    a.sub(Segs(cu, cu, np.array(rr) * 0.5), k=0.025, color="#9c86a6")
    # colour: grey root to violet tips, mottled; pale spots along the top
    a.pattern(lambda Q: np.clip((np.linalg.norm(Q[:, [0, 2]], axis=1) - 3.0) / 6.0, 0, 1) * 0.85, VIOLET)
    a.pattern(blotches(1.3, 0.2, 40 + i, soft=0.3), VIOLET_DK)
    rng = np.random.default_rng(80 + i)
    ks = rng.choice(np.arange(10, len(P) - 12), size=22, replace=False)
    sp = np.array([P[k] - under[k] * R[k] * 0.92 + side[k] * R[k] * rng.uniform(-0.55, 0.55) for k in ks])
    sr = np.array([R[k] * rng.uniform(0.18, 0.34) for k in ks])
    spots = Segs(sp, sp, sr)
    a.paint(spots, SPOT, gloss=80, feather=0.03)
    # wrinkle rings across the top where the arm bends, plus scored thumb strokes
    for k in range(12, len(P) - 20, 9):
        ring = [P[k] + (np.cos(t) * side[k] - np.sin(t) * under[k]) * R[k] * 1.0 for t in np.linspace(-1.0, 1.0, 7)]
        ring = np.array(ring)
        a.sub(Segs(ring[:-1], ring[1:], max(0.02, R[k] * 0.045)), k=0.04)
    a.detail(strokes(P.mean(0), np.ptp(P, axis=0) * 0.5 + 0.8, cells=14, length=0.35, width=0.045, density=0.45, ridge=0.25, seed=60 + i),
             depth=-0.012, darken=0)
    return a


def eyes_q(m):
    for sx, sd in ((-1, "L"), (1, "R")):
        c = EYE_C * np.array([sx, 1, 1])
        d = EYE_DIR * np.array([sx, 1, 1])
        up = np.array([0, 1.0, 0])
        x = np.cross(up, d)
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        Rf = np.stack([x, y, d], axis=1)              # local x across, y up, z out of the eye
        e = xpiece(m, f"eye_{sd}", color=IRIS, gloss=230, rigid=f"eye_{sd}", res=0.02, lumps=0.0, mottle=0.03, ao=False)
        e.add(Sphere(c, EYE_R))
        # iris: radial streaks and a darker limbal ring; the pupil a soft horizontal bar
        e.pattern(lambda P, c=c, d=d: np.clip(1 - np.abs(np.linalg.norm(np.cross(P - c, d), axis=1) / EYE_R - 0.86) / 0.1, 0, 1) * ((P - c) @ d > 0), IRIS_DK)

        def streaks(P, c=c, Rf=Rf):
            q = (P - c) @ Rf
            ang = np.arctan2(q[:, 1], q[:, 0])
            rad = np.hypot(q[:, 0], q[:, 1]) / EYE_R
            return (0.5 + 0.5 * np.cos(ang * 22)) ** 6 * np.clip((rad - 0.3) / 0.2, 0, 1) * (q[:, 2] > 0) * 0.5
        e.pattern(streaks, "#f3c96a")
        e.pattern(lambda P, c=c, Rf=Rf: np.clip(1 - (np.hypot(((P - c) @ Rf)[:, 0], ((P - c) @ Rf)[:, 1]) / EYE_R) / 0.45, 0, 1) * 0.6 * (((P - c) @ Rf)[:, 2] > 0),
                  "#f0bb4f")
        pc = c + d * (EYE_R * 0.93)
        e.add(Box(pc, (EYE_R * 0.36, EYE_R * 0.2, EYE_R * 0.12), rot=Rf, round=EYE_R * 0.15), k=0.02, color=PUPIL, gloss=250)
        hl = c + d * EYE_R * 0.9 + y * EYE_R * 0.4 + x * EYE_R * 0.3 * sx
        e.add(Sphere(hl, EYE_R * 0.14), k=0.02, color="#ffffff", gloss=255)
        e.add(Sphere(c + d * EYE_R * 0.94 - y * EYE_R * 0.38 - x * EYE_R * 0.32 * sx, EYE_R * 0.05), k=0.01, color="#fff4dc", gloss=255)
        # a closing lid for blinks (hidden)
        lid = xpiece(m, f"lid_{sd}", color=GREY, gloss=70, rigid=f"eye_{sd}", hidden=True, res=0.025, lumps=0.012, lump_freq=2.0, mottle=0.06)
        lid.add(Sphere(c, EYE_R * 1.12))
        lid.add(Tube([c + x * EYE_R * -1.05 + d * EYE_R * 0.35, c - y * EYE_R * 0.12 + d * EYE_R * 1.1, c + x * EYE_R * 1.05 + d * EYE_R * 0.35],
                     EYE_R * 0.09, samples=6), k=0.03, color=GREY_DK)
        lid.pattern(blotches(1.4, 0.0, 70, soft=0.3), VIOLET)


# ---------------------------------------------------------------------------------------------------------------
# the crown: treasure/sunken_crown itself, set upright and scaled up to sit on her head

CROWN_SCALE = 8.0
CROWN_TILT = (6, 0, -7)


def crown_seat():
    p = snap(body_base, [(0.0, 9.0, -0.35)])[0]
    n = gradient(body_base, p[None])[0]
    return p, n


def crown_part(model):
    from catch_treasure_b import sunken_crown
    cm = sunken_crown()
    parts = cm.build()
    R0 = euler((-7, 18, 11))
    vs, ns, cs, fs, base = [], [], [], [], 0
    for p, v, n, c, f, skin in parts:
        vs.append(v.astype(float) @ R0)          # undo the treasure's tipped-over display pose
        ns.append(n.astype(float) @ R0)
        cs.append(c)
        fs.append(f + base)
        base += len(v)
    V = np.concatenate(vs)
    N = np.concatenate(ns)
    gold = vs[0]
    ctr = np.array([gold[:, 0].mean(), gold[:, 1].min(), gold[:, 2].mean()])
    seat, n = crown_seat()
    Rt = _up_frame(n) @ euler(CROWN_TILT)
    V = (V - ctr) * CROWN_SCALE @ Rt.T + seat - n * 0.28
    N = N @ Rt.T
    proxy = Piece(model, "crown", hidden=True, rigid="crown")
    return (proxy, V.astype(np.float32), N.astype(np.float32), np.concatenate(cs), np.concatenate(fs).astype(np.uint32), None)


def _up_frame(n):
    """Rotation taking +Y to n (keeping +Z as forward as possible)."""
    y = np.asarray(n, float)
    y /= np.linalg.norm(y)
    z = np.array([0, 0, 1.0]) - y * y[2]
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    return np.stack([x, y, z], axis=1)
