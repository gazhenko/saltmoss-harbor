"""
Props for the three expansions (Docs/EXPANSION.md §6), same conventions as models/town_props.py and kit_props.py:
one TownModel per prop, bottom-centre pivot on the ground/deck (y = 0), front toward +Z.

  season_board          tall chalkboard on two braced posts under a little shake roof, "CRAB SEASON" in rolled clay
                        letters on a red plank above, a wooden crab on the ridge, a lantern on a bracket.
                        Sockets: board_text (slate front centre, facing +z; slate 1.6 x 1.1 m), light_0.
  porch_shelf           weathered three-tier shelf for Pip's porch, 1.5 x 0.34 x 1.27 m (back to the wall at z = -0.17,
                        front +z), tiers at y 0.16 / 0.56 / 0.96, shells nailed on its crest. Sockets slot_0..slot_11 on the shelf tops (0-3 bottom tier, 4-7 middle,
                        8-11 top; each tier left to right, -x to +x), items sit on them facing +z.
  paper_lantern_string  6 m string of 7 round cream paper lanterns with red bands, like `bunting`: origin at the chord
                        midpoint, string from x = -3 to +3 at y = 0 sagging 0.39 m. Sockets light_0..light_6 at the
                        lantern centres (paper is matClass 1 -> glows at night).
  floating_lantern      one paper lantern on a little plank float for the release; origin at the waterline (y = 0).
                        Socket light (lantern centre).
  chowder_stall         the Otter Twins' handcart: two spoked wheels, red-and-cream striped awning on four poles,
                        a steaming pot on a brazier, bowls, a ladle, sacks; "CHOWDER" on the front board. Sockets:
                        stand (ground, 1.05 m in front of the counter, facing +z: where the twins stand to serve),
                        stand_L / stand_R (the twins side by side), counter (counter top front), pot (steam source),
                        light_0 (lantern under the awning).
  flare                 red hand-held distress flare: butt at the origin, stick up +Y (0.33 m). Sockets tip (the
                        burning end), grip (where the hand holds it).
"""
import math

import numpy as np
from clay import look_rot, Func, Box, Sphere, Ellipsoid, Capsule, Cylinder, Torus, Tube, HalfSpace, euler, shade, mix, fbm, vnoise
from kit_town import TownModel, T, TP, frame, rot_axis, board, post, rope, patches, band, below, shake_roof, Canvas, Plank
import kit_props as K
from kit_props import PP, pick, laid_rope

MODELS = {}

LANTERN = dict(paper="#ecdcb6", paper_lt="#f3e8cc", band="#b8403a", cap="#3a2f2a", tassel="#b8403a")


def reg(pid, budget=3700):
    def deco(fn):
        def build():
            m = TownModel(pid, budget=budget)
            fn(m)
            return m
        MODELS[f"town/{pid}"] = build
        return fn
    return deco


# ----------------------------------------------------------------------------------------------------------------
# rolled-clay lettering: each letter is a few strokes (polylines in a unit cell, x 0..w, y 0..1); smooth strokes are
# Catmull-Rom curves. Letters are snakes of clay pressed onto a face, slightly crooked, so they survive decimation.

FONT = {
    "A": (0.72, [([(0, 0), (0.36, 1), (0.72, 0)], False), ([(0.16, 0.38), (0.56, 0.38)], False)]),
    "B": (0.64, [([(0, 0), (0, 1)], False), ([(0, 1), (0.4, 1), (0.58, 0.9), (0.58, 0.64), (0.4, 0.53), (0, 0.53)], True),
                 ([(0, 0.53), (0.44, 0.53), (0.64, 0.4), (0.64, 0.13), (0.44, 0), (0, 0)], True)]),
    "C": (0.66, [([(0.66, 0.84), (0.44, 1), (0.16, 0.94), (0.01, 0.66), (0.01, 0.34), (0.16, 0.06), (0.44, 0), (0.66, 0.16)], True)]),
    "D": (0.68, [([(0, 0), (0, 1)], False), ([(0, 1), (0.34, 1), (0.6, 0.84), (0.68, 0.5), (0.6, 0.16), (0.34, 0), (0, 0)], True)]),
    "E": (0.56, [([(0.56, 1), (0, 1), (0, 0), (0.56, 0)], False), ([(0, 0.52), (0.44, 0.52)], False)]),
    "H": (0.66, [([(0, 0), (0, 1)], False), ([(0.66, 0), (0.66, 1)], False), ([(0, 0.52), (0.66, 0.52)], False)]),
    "N": (0.68, [([(0, 0), (0, 1), (0.68, 0), (0.68, 1)], False)]),
    "O": (0.74, [([(0.37 + 0.37 * math.cos(a), 0.5 + 0.5 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)], True)]),
    "R": (0.64, [([(0, 0), (0, 1)], False), ([(0, 1), (0.4, 1), (0.6, 0.9), (0.6, 0.64), (0.4, 0.52), (0, 0.52)], True),
                 ([(0.26, 0.52), (0.64, 0)], False)]),
    "S": (0.62, [([(0.6, 0.86), (0.36, 1), (0.08, 0.92), (0.03, 0.7), (0.3, 0.53), (0.56, 0.4), (0.61, 0.16), (0.34, 0), (0.02, 0.12)], True)]),
    "W": (0.92, [([(0, 1), (0.2, 0), (0.46, 0.72), (0.72, 0), (0.92, 1)], False)]),
}


def letters(m, merge, text, centre, xdir, ydir, h, color, r=None, gloss=70, gap=0.24, detail=1.0):
    """Rolled-clay capitals pressed onto a face: text centred on `centre` (a point on the face), reading along xdir,
    up along ydir, standing out along ydir x xdir (Unity is left-handed: on a face looking toward +z the text reads
    along -x). Returns the piece."""
    rng = m.rng
    xdir = np.asarray(xdir, float) / np.linalg.norm(xdir)
    ydir = np.asarray(ydir, float) / np.linalg.norm(ydir)
    nrm = np.cross(ydir, xdir)
    r = r or h * 0.085
    widths = [FONT[c][0] if c in FONT else 0.42 for c in text]
    total = (sum(widths) + gap * (len(text) - 1)) * h
    x = -total / 2
    p = m.piece(color=color, gloss=gloss, merge=merge, res=r / 2.4, lumps=r * 0.05, lump_freq=0.3 / r, mottle=0.06, dents=0, detail=detail)
    c0 = np.asarray(centre, float)
    for ch, w in zip(text, widths):
        if ch in FONT:
            ang = math.radians(rng.normal() * 3.0)
            dy = rng.normal() * 0.025 * h
            ca, sa = math.cos(ang), math.sin(ang)
            for pts, smooth in FONT[ch][1]:
                P = []
                for px, py in pts:
                    u, v = (px - w / 2) * h, (py - 0.5) * h
                    u, v = ca * u - sa * v, sa * u + ca * v
                    P.append(c0 + xdir * (x + w * h / 2 + u) + ydir * (v + dy) + nrm * r * 0.35)
                p.add(Tube(P, r, samples=4 if smooth and len(P) >= 3 else None), k=r * 0.35)
        x += (w + gap) * h
    return p


# ----------------------------------------------------------------------------------------------------------------
# paper lantern (shared by the string and the float)


def paper_lantern(m, c, r=0.15, rng=None, merge="props", glass="glass", hook=True, tassel=True, detail=1.0):
    """Round paper lantern centred at c: ribbed cream globe (matClass 1, glows at night) with a red band, lacquered
    top/bottom rims, a wire hook on top and a red tassel below. Returns (centre, hook top)."""
    rng = rng if rng is not None else m.rng
    c = np.asarray(c, float)
    tilt = euler((rng.normal() * 4, rng.uniform(0, 360), rng.normal() * 4))
    g = m.piece(color=LANTERN["paper"], gloss=60, mat=1, merge=glass, res=r / 22, lumps=r * 0.008, lump_freq=1.2 / r, mottle=0.04, ao=False, detail=2.2 * detail)
    g.add(Ellipsoid(c, (r, r * 0.9, r), tilt))
    # bamboo ribs: shallow raised hoops round the globe
    for f in (-0.62, -0.32, 0.32, 0.62):
        rr = r * math.sqrt(1 - f * f) * 1.005
        g.add(Torus(c + tilt @ np.array([0, f * r * 0.9, 0]), rr, r * 0.018, tilt), k=r * 0.03)
    # red paper band round the middle: a proud sleeve, so its edges are real edges that survive decimation
    E2 = Ellipsoid(c, (r * 1.03, r * 0.9 * 1.03, r * 1.03), tilt)
    g.add(Func(lambda P, _E=E2, _c=c, _R=tilt: np.maximum(_E(P), np.abs(((P - _c) @ _R)[:, 1]) - r * 0.24), c - r * 1.2, c + r * 1.2), k=r * 0.006,
          color=LANTERN["band"])
    g.paint(patches(3.5 / r * 0.1, 0.3, int(rng.integers(999))), LANTERN["paper_lt"], feather=r * 0.05)
    rim = m.piece(color=LANTERN["cap"], gloss=150, merge=merge, res=r / 30, lumps=r * 0.005, detail=0.6 * detail)
    top = c + tilt @ np.array([0, r * 0.9, 0])
    bot = c - tilt @ np.array([0, r * 0.9, 0])
    rim.add(Cylinder(top - tilt @ np.array([0, r * 0.03, 0]), r * 0.38, r * 0.06, tilt, round=r * 0.03))
    rim.add(Cylinder(bot + tilt @ np.array([0, r * 0.03, 0]), r * 0.34, r * 0.06, tilt, round=r * 0.03), k=r * 0.01)
    hook_top = top + np.array([0, r * 0.35, 0])
    if hook:
        rim.add(Capsule(top, top + np.array([0, r * 0.18, 0]), r * 0.03), k=r * 0.02, color=TP["iron"])
        rim.add(Torus(top + np.array([0, r * 0.26, 0]), r * 0.08, r * 0.022, euler((90, rng.uniform(0, 180), 0))), k=r * 0.01, color=TP["iron"])
    if tassel:
        tp = m.piece(color=LANTERN["tassel"], gloss=30, merge=merge, res=r / 40, lumps=r * 0.01, lump_freq=2 / r, detail=0.5 * detail)
        tp.add(Capsule(bot, bot - np.array([0, r * 0.25, 0]), r * 0.025))
        tp.add(Sphere(bot - np.array([0, r * 0.28, 0]), r * 0.06), k=r * 0.02, color="#d6b14a")
        for k_ in range(6):
            a = k_ / 6 * 2 * np.pi
            d = np.array([math.cos(a), 0, math.sin(a)]) * r * 0.05
            tp.add(Capsule(bot - np.array([0, r * 0.3, 0]) + d * 0.5, bot - np.array([0, r * 0.62, 0]) + d, r * 0.022, r * 0.012), k=r * 0.02)
    return c, hook_top


# ----------------------------------------------------------------------------------------------------------------
# season board


@reg("season_board", budget=7500)
def _season_board(m):
    rng = m.rng
    W, H = 1.6, 1.1
    sc = np.array([0.0, 1.42, 0.04])           # slate centre
    px = W / 2 + 0.17                           # posts
    top = 2.66
    woods = [TP["wood"], TP["wood_dk"], TP["wood_br"]]
    for sx in (-1, 1):
        post(m, "wood", (sx * px, -0.02, -0.045), (sx * px + rng.normal() * 0.01, top, -0.05), 0.058, pick(rng, woods))
        # braced foot: a sleeper along z and two struts
        board(m, "wood", (sx * px, 0.03, -0.42), (sx * px, 0.03, 0.34), 0.12, 0.06, (0, 1, 0), TP["wood_dk"], nails=1)
        post(m, "wood", (sx * px, 0.07, -0.34), (sx * px, 0.52, -0.08), 0.026, pick(rng, woods), detail=0.5)
        post(m, "wood", (sx * px, 0.07, 0.28), (sx * px, 0.48, 0.0), 0.026, pick(rng, woods), detail=0.5)
    # backing boards between the posts, behind the slate
    for y in np.arange(sc[1] - H / 2 - 0.04, sc[1] + H / 2 + 0.05, 0.22):
        board(m, "wood", (-px + 0.02, y + 0.11, 0.0), (px - 0.02, y + 0.11, 0.0), 0.21, 0.035, (0, 0, 1), pick(rng, [TP["wood"], TP["wood_silver"], TP["wood_lt"]]),
              nails=1, detail=0.6)
    # the slate
    bf = m.piece(color="#363d3f", gloss=30, merge="board", res=0.012, lumps=0.0012, detail=1.0)
    bf.add(Box(sc, (W / 2, H / 2, 0.022), round=0.008))
    bf.paint(Box(sc + (0, 0, 0.03), (W / 2 - 0.03, H / 2 - 0.03, 0.05)), "#3a4245")
    bf.paint(patches(2.5, 0.25, 33), "#566064", feather=0.02)          # chalk smudges
    bf.paint(patches(4.5, 0.36, 34), "#6b7477", feather=0.015)
    bf.paint(Func(lambda P: (0.62 - fbm(P * np.array([1.2, 9.0, 1.2]), 2, 35)) * 0.05, (-1e4,) * 3, (1e4,) * 3), "#4d5659", feather=0.01)  # wiped streaks
    # painted frame round the slate
    for sy in (-1, 1):
        board(m, "trim", (-W / 2 - 0.09, sc[1] + sy * (H / 2 + 0.04), 0.068), (W / 2 + 0.09, sc[1] + sy * (H / 2 + 0.04), 0.068), 0.1, 0.045, (0, 0, 1), TP["wood"],
              paint=TP["teal"], peel=0.3, nails=1, knot=0)
        board(m, "trim", (sy * (W / 2 + 0.045), sc[1] - H / 2 - 0.02, 0.07), (sy * (W / 2 + 0.045), sc[1] + H / 2 + 0.02, 0.07), 0.09, 0.045, (0, 0, 1), TP["wood"],
              paint=TP["teal"], peel=0.3, nails=1, knot=0)
    # chalk ledge with chalk, a stub of red chalk and a rag
    ly = sc[1] - H / 2 - 0.13
    board(m, "trim", (-W / 2 + 0.02, ly, 0.13), (W / 2 - 0.02, ly, 0.13), 0.12, 0.035, (0, 1, 0), TP["wood_br"], nails=1, knot=0)
    for sx in (-1, 1):
        post(m, "trim", (sx * (W / 2 - 0.12), ly - 0.02, 0.09), (sx * (W / 2 - 0.12), ly - 0.16, 0.04), 0.018, TP["wood_dk"], detail=0.3)
    ck = m.piece(color="#f0ecdf", gloss=20, merge="board", res=0.004, lumps=0.0006, detail=0.3)
    ck.add(Capsule((0.32, ly + 0.03, 0.14), (0.41, ly + 0.03, 0.15), 0.011))
    ck.add(Capsule((0.47, ly + 0.03, 0.12), (0.52, ly + 0.03, 0.135), 0.011), k=0.0, color="#d98a7c")
    ck.add(Capsule((-0.55, ly + 0.03, 0.15), (-0.49, ly + 0.03, 0.13), 0.01), k=0.0, color="#e6d27a")
    rag = m.piece(color="#b9ab8c", gloss=15, merge="board", res=0.008, lumps=0.006, lump_freq=20, detail=0.4)
    rag.add(Ellipsoid((-0.2, ly + 0.04, 0.13), (0.11, 0.025, 0.06), euler((0, 18, 4))))
    rag.add(Ellipsoid((-0.12, ly - 0.05, 0.19), (0.05, 0.08, 0.015), euler((15, 18, 0))), k=0.02)
    rag.paint(patches(12, 0.2, 5), "#8f8a7a", feather=0.01)
    # "CRAB SEASON" painted plank
    sy_ = 2.2
    board(m, "sign", (-px - 0.1, sy_, 0.035), (px + 0.1, sy_, 0.035), 0.3, 0.045, (0, 0, 1), TP["wood"], paint=TP["red"], peel=0.12, nails=2, jitter=0.4,
          knot=0, detail=1.2)
    letters(m, "letters", "CRAB SEASON", (0, sy_ + 0.005, 0.0575), (-1, 0, 0), (0, 1, 0), 0.185, TP["cream"], detail=1.4)
    # little shake roof on a cross beam, wooden crab on the ridge
    board(m, "wood", (-px - 0.06, top - 0.07, -0.05), (px + 0.06, top - 0.07, -0.05), 0.14, 0.06, (0, 0, 1), TP["wood_dk"], nails=2)
    ry, rz, ov = top + 0.24, -0.05, 0.36
    for sz in (-1, 1):
        shake_roof(m, "roof", (-px - 0.18, top - 0.02, rz + sz * ov), (px + 0.18, top - 0.02, rz + sz * ov), (-px - 0.18, ry, rz), (px + 0.18, ry, rz),
                   moss=0.25, res=0.01, over=0.04, sag=0.02)
    rr = m.piece(color=TP["wood_dk"], gloss=30, merge="roof", res=0.01, lumps=0.002, detail=0.5)
    rr.add(Tube([(-px - 0.2, ry + 0.03, rz), (0, ry + 0.015, rz), (px + 0.2, ry + 0.03, rz)], 0.045, samples=4))
    cr = m.piece(color=TP["red"], gloss=60, merge="sign", res=0.008, lumps=0.002, dents=4, dent_size=0.02, detail=1.0)
    cc = np.array([0.0, ry + 0.2, rz])
    cr.add(Ellipsoid(cc, (0.17, 0.11, 0.025)))
    for sx in (-1, 1):
        for k_ in range(3):
            a = math.radians(-25 + k_ * 22)
            b0 = cc + np.array([sx * 0.13, -0.02 - k_ * 0.02, 0])
            b1 = b0 + np.array([sx * 0.12 * math.cos(a), -0.06 + 0.12 * math.sin(a) - 0.05, 0])
            cr.add(Tube([b0, (b0 + b1) / 2 + np.array([0, 0.03, 0]), b1], [0.018, 0.015, 0.009], samples=3), k=0.01)
        sh_ = cc + np.array([sx * 0.12, 0.07, 0])
        cl = sh_ + np.array([sx * 0.09, 0.1, 0])
        cr.add(Capsule(sh_, cl, 0.02, 0.024), k=0.012)
        cr.add(Ellipsoid(cl + np.array([sx * 0.02, 0.045, 0]), (0.045, 0.06, 0.022), euler((0, 0, -sx * 25))), k=0.012)
        cr.sub(Box(cl + np.array([sx * 0.035, 0.085, 0]), (0.012, 0.035, 0.05), euler((0, 0, -sx * 30))), k=0.005)
        cr.add(Sphere(cc + np.array([sx * 0.05, 0.11, 0.0]), 0.022), k=0.008, color="#1f1f22", gloss=200)
    cr.paint(HalfSpace(cc + np.array([0, -0.03, 0]), (0, 1, 0)), TP["cream"], feather=0.02)
    cr.paint(patches(9, 0.3, 7), TP["red_dk"], feather=0.01)
    post(m, "wood", (0, ry, rz), (0, ry + 0.12, rz), 0.015, TP["wood_dk"], square=False, detail=0.2)
    # lantern on an iron bracket off the right post (evening tallies)
    bp = np.array([px + 0.05, 2.02, -0.04])
    br = m.piece(color=TP["iron"], gloss=70, merge="metal", res=0.006, lumps=0.001, detail=0.3)
    br.add(Tube([bp, bp + np.array([0.18, 0.05, 0.05]), bp + np.array([0.32, 0.0, 0.08])], 0.012, samples=4))
    light = K.hanging_lantern(m, T(bp + np.array([0.32, -0.01, 0.08])), merge="metal", glass="glass", drop=0.06, size=0.75)
    # a painted float and a coil of line hung on the left post
    lp = np.array([-px - 0.07, 1.6, -0.04])
    K.painted_buoy(m, T(lp + np.array([-0.03, -0.32, 0.02]), 20), merge="props", size=1.1, colors=(TP["red"], TP["cream"]))
    laid_rope(m, "props", [lp + np.array([0.0, 0.06, 0.0]), lp + np.array([-0.02, -0.08, 0.02])], 0.009, TP["rope"], detail=0.3)
    m.socket("board_text", None, (0.0, sc[1], sc[2] + 0.024))
    m.socket("light_0", None, light)


# ----------------------------------------------------------------------------------------------------------------
# porch shelf


@reg("porch_shelf", budget=6500)
def _porch_shelf(m):
    rng = m.rng
    hw, hd = 0.76, 0.17
    tiers = (0.16, 0.56, 0.96)
    paint = TP["teal"]
    woods = [TP["wood_silver"], TP["wood"], TP["wood_lt"]]
    # sides: two boards each, feet slightly splayed, top cut round
    for sx in (-1, 1):
        for k_, z in enumerate((-hd * 0.5, hd * 0.5)):
            p = board(m, "frame", (sx * (hw + 0.025), -0.01, z), (sx * (hw + 0.025), 1.16 if k_ == 0 else 1.06, z), hd - 0.008, 0.045, (sx, 0, 0), pick(rng, woods),
                      paint=paint, peel=0.45, nails=2, nail_inset=0.08, jitter=0.35, bow=0.003, twist=0.4)
        board(m, "frame", (sx * (hw + 0.05), 0.04, -hd - 0.01), (sx * (hw + 0.05), 0.04, hd + 0.01), 0.07, 0.03, (sx, 0, 0), TP["wood_dk"], nails=1, detail=0.4)
    # back: horizontal boards, one replaced, a gap here and there
    y = 0.05
    while y < 1.12:
        h = rng.uniform(0.17, 0.24)
        col = pick(rng, woods)
        if rng.random() < 0.12:
            y += h
            continue
        rp = rng.random() < 0.15
        board(m, "frame", (-hw - 0.01, y + h / 2, -hd + 0.015), (hw + 0.01, y + h / 2, -hd + 0.015), h - 0.012, 0.025, (0, 0, 1),
              TP["wood_new"] if rp else col, paint=None if rp else paint, peel=0.55, nails=1)
        y += h
    # shelves: two planks each + a little front lip
    for ty in tiers:
        for z0, z1 in ((-hd + 0.02, 0.0), (0.0, hd)):
            board(m, "shelves", (-hw - 0.01, ty - 0.02, (z0 + z1) / 2), (hw + 0.01, ty - 0.02, (z0 + z1) / 2), z1 - z0 - 0.008, 0.04, (0, 1, 0), pick(rng, woods),
                  paint=paint if rng.random() < 0.6 else None, peel=0.6, nails=2, nail_inset=0.03, bow=rng.uniform(0.002, 0.008), jitter=0.5)
        board(m, "shelves", (-hw + 0.01, ty + 0.012, hd + 0.005), (hw - 0.01, ty + 0.012, hd + 0.005), 0.05, 0.018, (0, 0, 1), pick(rng, woods), paint=TP["cream"],
              peel=0.4, nails=1, knot=0, detail=0.6)
    # crest above the top tier: a scalloped board with shells and a starfish nailed on
    cy = 1.17
    cb = board(m, "frame", (-hw + 0.02, cy, -hd + 0.03), (hw - 0.02, cy, -hd + 0.03), 0.2, 0.03, (0, 0, 1), TP["wood_silver"], paint=TP["cream"], peel=0.35,
               nails=2, knot=0)
    for k_ in range(5):
        cb.sub(Sphere((-hw + 0.1 + k_ * (2 * hw - 0.2) / 4, cy + 0.15, -hd + 0.03), 0.075), k=0.01)
    sp = m.piece(color="#e6d8c0", gloss=110, merge="props", res=0.004, lumps=0.0008, detail=0.6)
    for k_, x in enumerate((-0.42, -0.14, 0.14, 0.42)):
        c = np.array([x, cy - 0.01, -hd + 0.06])
        if k_ % 2 == 0:  # cowrie
            sp.add(Ellipsoid(c, (0.035, 0.022, 0.016), euler((0, 0, 90 + rng.normal() * 10))), k=0.0, color="#e9dcc4")
            sp.paint(Func(lambda P, _c=c: (0.55 - vnoise((P - _c) * 90, 3)) * 0.05, (-1e4,) * 3, (1e4,) * 3), "#9a6b44", feather=0.003)
        else:  # scallop fan
            for j in range(7):
                a = math.radians(-60 + j * 20)
                sp.add(Capsule(c + np.array([0, -0.02, 0]), c + np.array([math.sin(a) * 0.04, -0.02 + math.cos(a) * 0.04, 0.004]), 0.008, 0.012), k=0.004,
                       color="#d98b74")
    st = m.piece(color=NP_STAR, gloss=60, merge="props", res=0.004, lumps=0.001, detail=0.6)
    sc_ = np.array([0.0, cy + 0.02, -hd + 0.06])
    for k_ in range(5):
        a = k_ / 5 * 2 * np.pi + 0.3
        st.add(Capsule(sc_, sc_ + np.array([math.cos(a) * 0.07, math.sin(a) * 0.07, 0.0]), 0.017, 0.006), k=0.008)
    # an old tin can of sea glass and a little pebble on the top tier corner? keep the tiers clear for the slots.
    for i, ty in enumerate(tiers):
        for j in range(4):
            x = -hw + (j + 0.5) * (2 * hw) / 4
            m.socket(f"slot_{i * 4 + j}", None, (round(x, 3), ty, 0.01))


NP_STAR = "#c8683a"


# ----------------------------------------------------------------------------------------------------------------
# paper lanterns


@reg("paper_lantern_string", budget=7000)
def _paper_lantern_string(m):
    rng = m.rng
    span, sag = 6.0, 0.39
    hs = span / 2

    def yline(x):
        return -sag * (1 - (x / hs) ** 2)
    xs = np.linspace(-hs, hs, 13)
    for i in range(len(xs) - 1):
        seg = np.linspace(xs[i], xs[i + 1], 4)
        lp = m.piece(color=TP["rope"], gloss=20, merge="props", res=0.004, lumps=0.0005, detail=0.25)
        lp.add(Tube([(x, yline(x), 0) for x in seg], 0.0065))
    for i in range(7):
        x = -2.7 + i * 0.9 + rng.normal() * 0.02
        drop = rng.uniform(0.07, 0.13)
        r = 0.15 * rng.uniform(0.95, 1.05)
        top = np.array([x, yline(x), 0.0])
        c = top - np.array([0, drop + r * 0.9 + r * 0.35, 0])
        cen, hook = paper_lantern(m, c, r, rng)
        # cord from the string down to the hook, with a little knot on the string
        cp = m.piece(color=TP["rope_dk"], gloss=15, merge="props", res=0.003, lumps=0.0004, detail=0.3)
        cp.add(Tube([top, (top + hook) / 2 + np.array([0.005, 0, 0]), hook], 0.004, samples=3))
        cp.add(Ellipsoid(top, (0.014, 0.012, 0.012)), k=0.004)
        m.socket(f"light_{i}", None, tuple(np.round(cen, 4)))


@reg("floating_lantern", budget=2600)
def _floating_lantern(m):
    rng = m.rng
    # float: four short planks on two battens, riding just in the water (top at y = 0.05)
    for k_, z in enumerate((-0.135, -0.045, 0.045, 0.135)):
        board(m, "float", (-0.19 + rng.uniform(-0.01, 0.01), 0.032, z), (0.19 + rng.uniform(-0.01, 0.01), 0.032, z), 0.085, 0.032, (0, 1, 0),
              pick(rng, [TP["wood_new"], TP["wood_new2"], TP["wood"], TP["wood_lt"]]), nails=1, nail_inset=0.04, jitter=0.6)
    for x in (-0.12, 0.12):
        board(m, "float", (x, -0.008, -0.19), (x, -0.008, 0.19), 0.06, 0.03, (0, 1, 0), TP["wood_dk"], nails=0, detail=0.5)
    for p in m.pieces:
        p.paint(below(0.005, 0.006, 20), TP["wood_wet"], gloss=120, feather=0.01)
    # a little wooden collar the lantern sits in
    cl = m.piece(color=TP["wood_br"], gloss=40, merge="float", res=0.005, lumps=0.001, detail=0.5)
    cl.add(Torus((0, 0.068, 0), 0.06, 0.016))
    for a in range(0, 360, 90):
        d = np.array([math.cos(math.radians(a + 45)), 0, math.sin(math.radians(a + 45))])
        cl.add(Capsule(d * 0.06 + np.array([0, 0.05, 0]), d * 0.08 + np.array([0, 0.11, 0]), 0.008), k=0.004)
    r = 0.13
    c = np.array([0, 0.06 + r * 0.9 + 0.012, 0])
    cen, hook = paper_lantern(m, c, r, rng, hook=True, tassel=False)
    m.socket("light", None, tuple(np.round(cen, 4)))


# ----------------------------------------------------------------------------------------------------------------
# chowder stall


def wheel(m, merge, c, axis, R=0.45, spokes=10, detail=1.0):
    """Cart wheel: iron-tyred felloe, turned hub, spokes. axis = unit axle direction."""
    rng = m.rng
    c = np.asarray(c, float)
    ax = np.asarray(axis, float) / np.linalg.norm(axis)
    Rw = look_rot(ax)  # local Y = axle
    w = m.piece(color=TP["wood_br"], gloss=40, merge=merge, res=0.012, lumps=0.003, dents=6, dent_size=0.03, detail=detail)
    w.add(Torus(c, R - 0.045, 0.045, Rw))
    w.add(Torus(c, R - 0.004, 0.024, Rw), k=0.006, color=TP["iron"], gloss=70)
    w.add(Cylinder(c, 0.085, 0.085, Rw, round=0.03), k=0.01)
    w.add(Cylinder(c + ax * 0.09, 0.05, 0.03, Rw, round=0.015), k=0.008, color=TP["iron"])
    for k_ in range(spokes):
        a = 2 * np.pi * k_ / spokes + rng.normal() * 0.02
        d = Rw @ np.array([math.cos(a), 0, math.sin(a)])
        w.add(Capsule(c + d * 0.07, c + d * (R - 0.07), 0.022, 0.016), k=0.012)
    w.paint(patches(5, 0.15, int(rng.integers(999))), TP["rust"], feather=0.01)
    w.paint(patches(3, 0.3, int(rng.integers(999))), TP["red_dk"], feather=0.01)   # old red paint on the spokes
    return w


@reg("chowder_stall", budget=14000)
def _chowder_stall(m):
    rng = m.rng
    hx, hz = 0.85, 0.42
    y0, y1 = 0.42, 0.98             # cart body bottom, counter top
    red, cream = "#a84237", TP["cream"]
    # body: plank box (front painted red with a cream sign board)
    for side, (a, b, out) in {"front": ((-hx, hz), (hx, hz), (0, 0, 1)), "back": ((hx, -hz), (-hx, -hz), (0, 0, -1)),
                              "left": ((-hx, -hz), (-hx, hz), (-1, 0, 0)), "right": ((hx, hz), (hx, -hz), (1, 0, 0))}.items():
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        d = np.array([b[0] - a[0], 0, b[1] - a[1]]) / L
        y = y0
        while y < y1 - 0.08:
            h = min(rng.uniform(0.13, 0.17), y1 - 0.05 - y)
            pa = np.array([a[0], y + h / 2, a[1]]) + np.array(out) * 0.02 - d * 0.02
            pb = np.array([b[0], y + h / 2, b[1]]) + np.array(out) * 0.02 + d * 0.02
            board(m, "cart", pa, pb, h - 0.01, 0.035, out, TP["wood"], paint=red if side != "back" else TP["teal_dk"], peel=0.25, nails=1, detail=0.9)
            y += h
    for sx in (-1, 1):
        for sz in (-1, 1):
            post(m, "cart", (sx * (hx + 0.03), y0 - 0.06, sz * (hz + 0.03)), (sx * (hx + 0.03), y1 - 0.02, sz * (hz + 0.03)), 0.035, TP["wood_dk"], detail=0.5)
    # floor bearers + axle
    board(m, "cart", (-hx - 0.05, y0 - 0.03, 0.0), (hx + 0.05, y0 - 0.03, 0.0), 0.8, 0.05, (0, 1, 0), TP["wood_dk"], nails=2, detail=0.5)
    ax_y = 0.45
    post(m, "cart", (-hx - 0.16, ax_y, -0.02), (hx + 0.16, ax_y, -0.02), 0.035, TP["iron"], square=False, detail=0.3)
    for sx in (-1, 1):
        wheel(m, "wheels", (sx * (hx + 0.12), ax_y, -0.02), (sx, 0, 0), R=0.45)
    # counter top: planks overhanging the front
    for k_, z in enumerate(np.linspace(-hz + 0.08, hz + 0.1, 5)):
        board(m, "cart", (-hx - 0.08, y1, z), (hx + 0.08, y1, z), 0.115, 0.04, (0, 1, 0), pick(rng, [TP["wood_lt"], TP["wood"], TP["wood_silver"]]), nails=2,
              detail=0.9, bow=0.004)
    # handles (shafts) out the back and two legs so it stands level
    for sx in (-1, 1):
        post(m, "cart", (sx * 0.55, y0 + 0.05, -hz + 0.1), (sx * 0.5, y0 + 0.2, -hz - 1.0), 0.032, TP["wood_br"], square=False, detail=0.6)
        hp = m.piece(color=TP["wood_dk"], gloss=60, merge="cart", res=0.006, lumps=0.001, detail=0.3)
        hp.add(Capsule((sx * 0.5, y0 + 0.2, -hz - 0.95), (sx * 0.5, y0 + 0.21, -hz - 1.18), 0.03))
        post(m, "cart", (sx * 0.62, y0 + 0.02, -hz + 0.06), (sx * 0.66, 0.0, -hz + 0.0), 0.03, TP["wood_dk"], detail=0.4)
    # front sign board: cream with red rolled letters
    sgc = np.array([0.0, (y0 + y1) / 2 + 0.02, hz + 0.0575])
    board(m, "sign", sgc - np.array([0.62, 0, 0]), sgc + np.array([0.62, 0, 0]), 0.27, 0.035, (0, 0, 1), TP["wood"], paint=cream, peel=0.12, nails=2, knot=0,
          jitter=0.4, detail=1.0)
    letters(m, "letters", "CHOWDER", sgc + np.array([0, 0.0, 0.0175]), (-1, 0, 0), (0, 1, 0), 0.165, red, detail=1.3)
    # awning: four poles, striped canvas sloping to the front, scalloped valance
    ph = 2.15
    for sx in (-1, 1):
        for sz in (-1, 1):
            post(m, "poles", (sx * (hx - 0.02), y1 - 0.1, sz * (hz - 0.02)), (sx * (hx - 0.02) + rng.normal() * 0.01, ph + (0.11 if sz < 0 else -0.16), sz * (hz - 0.02)),
                 0.025, pick(rng, [TP["wood_dk"], TP["wood_br"]]), square=False, detail=0.5)
    slope = math.radians(17)
    Ra = frame((1, 0, 0), (0, math.cos(slope), math.sin(slope)))
    cv = Canvas((0, ph + 0.16, -hz - 0.14), hx + 0.16, 2 * hz + 0.55, Ra, t=0.014, sag=0.05, billow=0.04, sw=0.24, scallop=0.07, seed=11)
    ap = m.piece(color="#ead9bd", gloss=30, merge="awning", res=0.009, lumps=0.0015, mottle=0.05, detail=3.0)
    ap.add(cv)
    ap.paint(cv.stripe_mask(True), "#b34a3d", feather=0.003)
    ap.paint(patches(2.0, 0.3, 21), "#c9b89a", feather=0.02)
    # bunting of little pennants along the valance? keep: a lantern hung under the awning front
    lt = K.hanging_lantern(m, T((0.55, ph - 0.2, hz - 0.02)), merge="metal", glass="glass", drop=0.06, size=0.75)
    # brazier + the big pot on the counter (left), ladle, lid ajar, steam
    bc = np.array([-0.42, y1 + 0.02, 0.02])
    bz = m.piece(color=TP["iron"], gloss=70, merge="metal", res=0.008, lumps=0.002, dents=4, detail=0.8)
    bz.add(Cylinder(bc + (0, 0.05, 0), 0.2, 0.05, round=0.02))
    for a in range(0, 360, 120):
        d = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
        bz.add(Capsule(bc + d * 0.16 + (0, 0.04, 0), bc + d * 0.2 + (0, -0.0, 0), 0.016), k=0.01)
    for a in range(0, 360, 40):
        d = np.array([math.cos(math.radians(a)), 0, math.sin(math.radians(a))])
        bz.sub(Sphere(bc + d * 0.2 + (0, 0.05, 0), 0.02), k=0.004, color="#e2793a")   # glowing vents
    bz.paint(patches(6, 0.15, 3), TP["rust"], feather=0.01)
    pc = bc + np.array([0, 0.1, 0])
    pot = m.piece(color="#8c8f92", gloss=120, merge="pot", res=0.008, lumps=0.002, dents=10, dent_size=0.04, dent_depth=0.006, detail=1.2)
    pot.add(Cylinder(pc + (0, 0.16, 0), 0.23, 0.16, round=0.06))
    pot.add(Torus(pc + (0, 0.315, 0), 0.225, 0.016), k=0.01)
    pot.sub(Cylinder(pc + (0, 0.34, 0), 0.2, 0.06), k=0.01)
    for sx in (-1, 1):
        pot.add(Torus(pc + (sx * 0.25, 0.26, 0), 0.035, 0.01, euler((0, 0, 90))), k=0.006, color=TP["iron"])
    pot.paint(below(pc[1] + 0.08, 0.02, 8), shade(TP["iron"], 0.8), feather=0.03)  # soot
    pot.paint(patches(5, 0.3, 4), "#a9a39a", feather=0.01)
    ch = m.piece(color="#e8d6a8", gloss=150, merge="pot", res=0.008, lumps=0.003, lump_freq=20, detail=0.8)   # the chowder
    ch.add(Cylinder(pc + (0, 0.27, 0), 0.198, 0.012, round=0.01))
    for k_ in range(6):
        a = rng.uniform(0, 2 * np.pi)
        rr = rng.uniform(0.03, 0.15)
        ch.add(Sphere(pc + (math.cos(a) * rr, 0.283, math.sin(a) * rr), rng.uniform(0.018, 0.028)), k=0.01,
               color=pick(rng, ["#e6a36a", "#f0e6c6", "#c97f5a", "#7c9a52"]))
    lid = m.piece(color="#8c8f92", gloss=120, merge="pot", res=0.008, lumps=0.002, dents=4, detail=0.6)
    lc = pc + np.array([0.12, 0.36, -0.12])
    Rl = euler((-28, 30, 12))
    lid.add(Ellipsoid(lc, (0.21, 0.035, 0.21), Rl))
    lid.add(Sphere(lc + Rl @ np.array([0, 0.045, 0]), 0.025), k=0.01, color=TP["wood_dk"])
    ld = m.piece(color="#b6b2aa", gloss=170, merge="pot", res=0.005, lumps=0.0008, detail=0.5)
    la = pc + np.array([-0.08, 0.28, 0.06])
    ld.add(Ellipsoid(la + (0, -0.02, 0), (0.05, 0.03, 0.05)))
    ld.add(Capsule(la + (0, 0.0, 0.0), la + (-0.12, 0.42, 0.12), 0.011), k=0.006)
    ld.add(Capsule(la + (-0.12, 0.42, 0.12), la + (-0.15, 0.47, 0.15), 0.014), k=0.004, color=TP["wood_br"])
    # steam: cotton puffs curling up from the pot (matClass 2 like the town's smoke puffs)
    stm = m.piece(color="#f1efe9", gloss=0, mat=2, merge="steam", res=0.012, lumps=0.012, lump_freq=10, mottle=0.03, ao=False, detail=0.8)
    s0 = pc + np.array([0.0, 0.36, 0.0])
    for k_, (dx, dy, dz, r) in enumerate(((0.0, 0.0, 0.0, 0.07), (0.05, 0.12, 0.02, 0.085), (0.0, 0.25, 0.05, 0.075), (-0.06, 0.36, 0.03, 0.065),
                                          (-0.02, 0.48, 0.0, 0.05), (0.04, 0.58, -0.02, 0.035))):
        stm.add(Sphere(s0 + (dx, dy, dz), r), k=0.05)
    # bowls stacked, spoons in a mug, a loaf, a little bell, onions
    bw = m.piece(color="#dfe3e2", gloss=170, merge="props", res=0.006, lumps=0.0015, detail=0.8)
    for k_ in range(4):
        c = np.array([0.35, y1 + 0.03 + k_ * 0.035, 0.12])
        bw.add(Ellipsoid(c + (0, 0.03, 0), (0.09, 0.045, 0.09)), k=0.004)
    bw.sub(Ellipsoid((0.35, y1 + 0.03 + 3 * 0.035 + 0.06, 0.12), (0.075, 0.04, 0.075)), k=0.01)
    bw.paint(band(y1 + 0.06, y1 + 0.08, 0.004, 20), "#4f6f8f", feather=0.004)
    bw.paint(band(y1 + 0.13, y1 + 0.145, 0.004, 21), "#4f6f8f", feather=0.004)
    mg = m.piece(color="#c46f45", gloss=110, merge="props", res=0.005, lumps=0.001, detail=0.6)
    mc = np.array([0.62, y1 + 0.02, 0.2])
    mg.add(Cylinder(mc + (0, 0.06, 0), 0.045, 0.06, round=0.012))
    mg.sub(Cylinder(mc + (0, 0.12, 0), 0.035, 0.05), k=0.005)
    for k_ in range(3):
        a = math.radians(-20 + k_ * 20)
        mg.add(Capsule(mc + (0, 0.05, 0), mc + (math.sin(a) * 0.06, 0.2, 0.02 * k_), 0.006), k=0.0, color="#b6b2aa", gloss=170)
    lf = m.piece(color="#c2884a", gloss=40, merge="props", res=0.007, lumps=0.003, dents=4, detail=0.6)
    lf.add(Ellipsoid((0.58, y1 + 0.06, -0.15), (0.13, 0.065, 0.075), euler((0, 20, 0))))
    for k_ in range(3):
        lf.sub(Capsule((0.5 + k_ * 0.07, y1 + 0.12, -0.2), (0.53 + k_ * 0.07, y1 + 0.12, -0.1), 0.012), k=0.006, color="#e8cf9a")
    bl = m.piece(color=TP["brass"], gloss=180, merge="props", res=0.005, lumps=0.001, detail=0.5)
    bl.add(Capsule((0.15, y1 + 0.03, 0.3), (0.15, y1 + 0.09, 0.3), 0.04, 0.02))
    bl.add(Sphere((0.15, y1 + 0.115, 0.3), 0.015), k=0.005, color=TP["wood_dk"])
    # sacks of potatoes and a crate of onions on the ground beside the cart
    sk = m.piece(color="#b49a6e", gloss=15, merge="props", res=0.012, lumps=0.006, lump_freq=12, dents=5, dent_size=0.05, detail=0.8)
    for k_, (x, z, h) in enumerate(((hx + 0.5, 0.3, 0.42), (hx + 0.42, -0.15, 0.36))):
        c = np.array([x, h * 0.45, z])
        sk.add(Ellipsoid(c, (0.2, h * 0.5, 0.17), euler((rng.normal() * 5, rng.uniform(0, 90), rng.normal() * 5))), k=0.04)
        sk.add(Capsule(c + (0, h * 0.4, 0), c + (0.02, h * 0.62, 0.01), 0.07, 0.04), k=0.04)
    sk.paint(patches(8, 0.3, 9), "#9a815a", feather=0.01)
    K.crate(m, T((-hx - 0.48, 0.0, 0.2), 15), merge="props", size=(0.5, 0.3, 0.38))
    on = m.piece(color="#c7894a", gloss=90, merge="props", res=0.006, lumps=0.002, detail=0.5)
    for k_ in range(6):
        c = np.array([-hx - 0.48 + rng.uniform(-0.15, 0.15), 0.33, 0.2 + rng.uniform(-0.1, 0.1)])
        on.add(Ellipsoid(c, (0.045, 0.04, 0.045)), k=0.004, color=pick(rng, ["#c7894a", "#b56f3c", "#d9a35e"]))
    m.socket("stand", None, (0.0, 0.0, hz + 1.05))
    m.socket("stand_L", None, (-0.45, 0.0, hz + 0.95))
    m.socket("stand_R", None, (0.45, 0.0, hz + 0.95))
    m.socket("counter", None, (0.0, y1 + 0.02, hz + 0.08))
    m.socket("pot", None, tuple(np.round(pc + np.array([0, 0.36, 0]), 4)))
    m.socket("light_0", None, lt)


# ----------------------------------------------------------------------------------------------------------------
# flare


@reg("flare", budget=1600)
def _flare(m):
    H0, H1, H2 = 0.115, 0.3, 0.325   # handle top, tube top, cap top
    hd = m.piece(color="#262628", gloss=110, merge="flare", res=0.0028, lumps=0.0004, detail=1.0)
    hd.add(Capsule((0, 0.012, 0), (0, H0, 0), 0.021, 0.02))
    for y in np.arange(0.025, H0 - 0.01, 0.014):
        hd.add(Torus((0, y, 0), 0.0205, 0.003), k=0.002)            # grip ridges
    hd.add(Torus((0, 0.006, 0), 0.012, 0.0035, euler((90, 0, 0))), k=0.002, color=TP["iron"], gloss=80)   # lanyard eye
    tb = m.piece(color="#c4362c", gloss=90, merge="flare", res=0.0028, lumps=0.0005, dents=3, dent_size=0.01, dent_depth=0.0008, detail=1.0)
    tb.add(Cylinder((0, (H0 + H1) / 2, 0), 0.0175, (H1 - H0) / 2, round=0.004))
    tb.add(Cylinder((0, H0 + 0.004, 0), 0.0215, 0.006, round=0.003), k=0.002, color="#262628")
    tb.add(Cylinder((0, 0.2025, 0), 0.0181, 0.0325, round=0.0008), k=0.0006, color="#efe6cf", gloss=60)     # paper label
    tb.add(Cylinder((0, 0.2025, 0), 0.0185, 0.0065, round=0.0008), k=0.0004, color="#c4362c", gloss=90)     # red stripe on it
    tb.paint(patches(60, 0.3, 4), "#a92b24", feather=0.002)
    cp = m.piece(color="#5c5650", gloss=30, merge="flare", res=0.0025, lumps=0.0006, lump_freq=200, detail=0.8)
    cp.add(Cylinder((0, (H1 + H2) / 2, 0), 0.016, (H2 - H1) / 2 + 0.002, round=0.005))
    cp.paint(HalfSpace((0, H2 - 0.004, 0), (0, -1, 0)), "#2f2b28", feather=0.002)   # charred striker end
    cp.paint(Func(lambda P: (0.55 - vnoise(P * 900, 5)) * 0.05, (-1e4,) * 3, (1e4,) * 3), "#d9cdb0", feather=0.001)
    m.socket("tip", None, (0.0, H2 + 0.004, 0.0))
    m.socket("grip", None, (0.0, 0.06, 0.0))
