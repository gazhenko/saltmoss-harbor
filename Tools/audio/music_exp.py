"""Saltmoss Harbor - expansion score (King Crab Season, Neighbours, Beyond the Fog).

Registered into music.CUES (see the bottom of music.py), so

    Tools/.venv/bin/python Tools/audio/build_all.py --only season_sea big_blow ...

builds these exactly like the original cues (same mixer, loudness, loop folding, OGG).

Themes
------
* The King Crab Shanty (A major, brisk 6/8, dotted-quarter = 96) - the season's working song:
      A  | E5 A5 A5 B5 | C#6 B5 A5 E5 | F#5 A5 F#5 E5 | D5 C#5 B4 | ...   (the "heave": up a fourth)
      B  | D5 F#5 A5-  | D5 F#5 A5-   | C#6 B5 A5 F#5 | E5 ...       ("haul a-WAY, haul a-WAY")
  season_sea states it; big_blow restates it in A minor with hopeful turns to C major and,
  at the end, a burst of the major-key tune through the storm; grand_opening marches it in D.
* The Lantern Waltz (F major, 3/4): a rising arpeggio A4 C5 F5 | A5 - lanterns going up.
  Its bridge is the Saltmoss Shanty in F (the whole town singing Gran's tune).
* The Saltmoss Shanty motif (music.MOTIF_A1/A2/B) is quoted: veiled and modal in fog_sea,
  slowed and huge in queen (ending on the music box), and everywhere in grand_opening.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import dsp  # noqa: E402
import instruments as I  # noqa: E402
from dsp import SR, ns, n2m  # noqa: E402
from score import Grid, Mix, voice, bass_pitch, chord_pcs, parse_chord  # noqa: E402


def _m():
    """music.py helpers (imported lazily: music.py imports this module)."""
    import music
    return music


# ============================================================================
# shared helpers
# ============================================================================

KEYS = {
    "A": [9, 11, 1, 2, 4, 6, 8], "Am": [9, 11, 0, 2, 4, 5, 7], "D": [2, 4, 6, 7, 9, 11, 1],
    "F": [5, 7, 9, 10, 0, 2, 4], "G": [7, 9, 11, 0, 2, 4, 6], "E": [4, 6, 8, 9, 11, 1, 3],
    "Edor": [4, 6, 7, 9, 11, 1, 2],
}


def dia(notes, steps, key):
    """Shift a line by `steps` scale degrees of `key` (chromatic notes move by a third)."""
    sc = sorted(KEYS[key])
    out = []
    for n in notes:
        m = n["m"]
        pc = m % 12
        if pc in sc:
            octv, i = divmod(sc.index(pc) + steps, 7)
            nm = (m - pc) + sc[i] + 12 * octv
        else:
            nm = m + (-3 if steps < 0 else 4)
        out.append(dict(n, m=nm))
    return out


def bars_of(s):
    """'A D|E7 A' -> [['A'], ['D', 'E7'], ['A']]  ('|' splits a bar into halves)."""
    return [c.split("|") for c in s.split()]


def half(bc, h):
    return bc[min(h, len(bc) - 1)]


def sv(notes, base=0.8, spread=0.2):
    return _m().shape_vel(notes, base=base, spread=spread)


def note(t, dur, m, vel=0.75, slur=False):
    return {"t": t, "dur": dur, "m": n2m(m) if isinstance(m, str) else m, "vel": vel, "full": dur,
            "slur": slur, "slide": False, "cut": False}


def scale_vel(notes, k):
    return [dict(n, vel=n["vel"] * k) for n in notes]


def up(notes, semis):
    return [dict(n, m=n["m"] + semis) for n in notes]


def chord_tones(chord, lo, span=24):
    pcs = chord_pcs(chord)
    return [m for m in range(lo, lo + span + 1) if m % 12 in pcs]


def strum68(tr, g, bar, bc, vel=0.5, pattern="D.UD.U"):
    """6/8 ukulele: downs on the dotted-quarter beats, light ups on the 3rd/6th eighths."""
    M = _m()
    for i, ch in enumerate(pattern):
        if ch not in "DU":
            continue
        c = half(bc, i // 3)
        nxt = next((j for j in range(i + 1, len(pattern)) if pattern[j] in "DU"), len(pattern))
        d = g.t(bar, nxt) - g.t(bar, i) + 0.03
        acc = (1.08 if i == 0 else 0.95 if i == 3 else 0.62)
        M.strum(tr, g.t(bar, i), c, vel * acc, ch, dur=d)


def chk68(tr, g, bar, bc, vel=0.45, prev=None, lo=n2m("E4"), hi=n2m("E5"), es=(2, 5), length=0.85, **kw):
    """Accordion off-beat 'chk' chords (the lilt of a jig / 6/8 march)."""
    M = _m()
    for e in es:
        c = half(bc, int(e) // 3)
        prev = M.acc_chord(tr, g.t(bar, e), c, g.e * length, vel, lo=lo, hi=hi, prev=prev, attack=0.012,
                           **({"reeds": ((0.0, 1.0), (1200.0, 0.3))} | kw))
    return prev


def bass68(tr, g, bar, bc, vel=0.72, walk_to=None, inst=None):
    """Root on 1, fifth (or the root of the second half-bar chord) on 4; optional walk on 6."""
    inst = inst or I.bass_pizz
    c0, c1 = half(bc, 0), half(bc, 1)
    r = bass_pitch(c0)
    tr.note(inst, g.t(bar, 0), r, g.e * 2.6, vel, human=0.5)
    if c1 != c0:
        m = bass_pitch(c1)
    else:
        m = bass_pitch(c0, which="fifth", center=r + 3)
    if walk_to is not None:
        tr.note(inst, g.t(bar, 3), m, g.e * 1.6, vel * 0.82, human=0.5)
        tgt = bass_pitch(walk_to)
        tr.note(inst, g.t(bar, 5), tgt + (1 if tgt < m else -1), g.e * 0.9, vel * 0.7, human=0.5)
    else:
        tr.note(inst, g.t(bar, 3), m, g.e * 2.6, vel * 0.82, human=0.5)


def spoons68(tr, g, bar, vel=0.5, fill=False):
    for e, v in ((0, 0.45), (2, 0.85), (3, 0.4), (5, 0.85)):
        tr.hit(I.spoons, g.t(bar, e), vel * v)
    if fill:  # rattle down the knee
        for k in range(4):
            tr.hit(I.spoons, g.t(bar, 3.5 + k * 0.5), vel * (0.45 + 0.1 * k))


def claws(tr, g, bar, e=4.0, vel=0.5):
    """'click-click': a crab clacking its claws (two high woodblock taps)."""
    tr.hit(I.woodblock, g.t(bar, e), vel, f=1850.0)
    tr.hit(I.woodblock, g.t(bar, e + 0.5), vel * 0.8, f=1700.0)


def pad(tr, g, bar, chords, vel, lo=n2m("D3"), hi=n2m("C5"), n=3, **kw):
    M = _m()
    prev = None
    for i, c in enumerate(chords):
        prev = M.acc_chord(tr, g.t(bar + i), c, g.bar_s, vel, lo=lo, hi=hi, prev=prev, n=n, **kw)


def strings(tr, g, t, chord, dur, vel, lo=n2m("D2"), hi=n2m("D4"), n=3, prev=None, **kw):
    v = voice(chord, lo, hi, prev=prev, n=n)
    for m in v:
        tr.put(t + tr.jitter(0.5), I.strings_note(float(dsp.midi_hz(m)), dur, vel, tr.mix.rng, **kw))
    return v


def choir(tr, t, chord, dur, vel, lo, hi, n=3, prev=None, **kw):
    v = voice(chord, lo, hi, prev=prev, n=n)
    for m in v:
        tr.put(t + tr.jitter(0.3), I.choir_note(float(dsp.midi_hz(m)), dur, vel, tr.mix.rng, **kw))
    return v


def glass(tr, t, chord, dur, vel, lo, hi, n=3, prev=None, **kw):
    v = voice(chord, lo, hi, prev=prev, n=n)
    for m in v:
        tr.put(t + tr.jitter(0.3), I.glass_note(float(dsp.midi_hz(m)), dur, vel, tr.mix.rng, **kw))
    return v


def sections(form):
    """[(name, chords)] -> (start bar by name (first occurrence), list of (name, bar chords))."""
    starts, allb, b = {}, [], 0
    for sec, chs in form:
        starts.setdefault(sec, b)
        bc = bars_of(chs)
        allb += [(sec, x) for x in bc]
        b += len(bc)
    return starts, allb


MASTER_EQ = [("hp", 28, 0.7, 0), ("peak", 180, 0.8, 1.0), ("hs", 7500, 0.7, 2.5)]  # = music.MASTER_EQ


# ============================================================================
# The King Crab Shanty (A major 6/8)
# ============================================================================

SEASON_A = ("E5:2 A5:1 A5:2 B5:1 | C#6:2 B5:1 A5:2 E5:1 | F#5:2 A5:1 F#5:2 E5:1 | D5:2 C#5:1 B4:3 | "
            "E5:2 A5:1 A5:2 B5:1 | C#6:2 B5:1 A5:2 C#6:1 | B5:2 A5:1 G#5:2 E5:1 | A5:3 A4:2 C#5:1")
SEASON_A2 = SEASON_A.rsplit("|", 1)[0] + "| A5:4 r:2"
CH_SEASON_A = "A A D E7 A F#m E7 A"
SEASON_B = ("D5:2 F#5:1 A5:3 | D5:2 F#5:1 A5:3 | C#6:2 B5:1 A5:2 F#5:1 | E5:3 r:2 E5:1 | "
            "D5:2 F#5:1 A5:3 | D5:2 F#5:1 B5:3 | A5:2 C#6:1 B5:2 G#5:1 | A5:3 r:2 E5:1")
CH_SEASON_B = "D D F#m E D Bm A|E7 A"
# Gran's tune (the Saltmoss Shanty head) in A, for the whistle in the interlude
SEASON_NOD = "A5:3 G#5:1 A5:2 | E6:4 C#6:2 | D6:2 C#6:2 B5:2 | B5:3 A5:1 G#5:2"


def cue_season_sea():
    """King Crab Season at sea: the King Crab Shanty, a brisk working 6/8 in A major.
    Fiddle and accordion trade the tune over uke, bass, bodhran and spoons; the whistle
    slips Gran's Saltmoss motif into the interlude.  Dotted quarter = 96, 80 bars = 100 s."""
    M = _m()
    g = Grid(60.0 / 96.0 / 3.0, bar=6)
    bars = 80
    mx = Mix("season_sea", bars * g.bar_s, ir=dict(rt60=1.9, predelay=0.02, hf_ratio=0.35, er_level=0.65, seed=21))
    fid = mx.track("fiddle", gain_db=-4.0, pan=0.18, eq=I.FIDDLE_BODY, rev=0.22)
    fid2 = mx.track("fiddle2", gain_db=-8.0, pan=0.38, eq=I.FIDDLE_BODY, rev=0.25)
    acc = mx.track("acc_mel", gain_db=-5.5, pan=-0.2, eq=I.ACC_BODY, rev=0.2)
    chk = mx.track("acc_chk", gain_db=-6.5, pan=-0.4, eq=I.ACC_BODY + [("hp", 160, 0.7, 0)], rev=0.15)
    apad = mx.track("acc_pad", gain_db=-10.0, pan=-0.3, eq=I.ACC_BODY + [("hs", 3500, 0.7, -4)], rev=0.3, width=1.0)
    wh = mx.track("whistle", gain_db=-8.0, pan=-0.05, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -1.5)], rev=0.24)
    uke = mx.track("uke", gain_db=-2.5, pan=0.34, eq=I.UKE_BODY, rev=0.12, rev2=0.1)
    bass = mx.track("bass", gain_db=-3.5, eq=I.BASS_BODY, rev=0.05, human=0.004)
    bod = mx.track("bodhran", gain_db=0.0, pan=-0.05, eq=[("hp", 45, 0.7, 0), ("peak", 300, 1.0, -3)],
                   rev=0.08, rev2=0.15, human=0.004)
    spn = mx.track("spoons", gain_db=-2.0, pan=0.45, eq=[("hp", 900, 0.7, 0)], rev=0.06, rev2=0.18, human=0.004)
    wb = mx.track("claws", gain_db=-5.0, pan=-0.5, rev=0.05, rev2=0.2, human=0.003)
    glk = mx.track("glock", gain_db=-15.0, pan=0.32, eq=[("hp", 600, 0.7, 0)], rev=0.35)
    stomp = mx.track("stomp", gain_db=-9.0, pan=0.0, eq=[("hp", 38, 0.7, 0), ("lp", 1800, 0.7, 0)], rev=0.12,
                     human=0.003)

    INTRO = "A A D E7"
    INTER = "A A D E7"
    OUT = "A A D E7 A F#m E7 E7"
    form = [("intro", INTRO), ("A1", CH_SEASON_A), ("A2", CH_SEASON_A), ("B1", CH_SEASON_B), ("B2", CH_SEASON_B),
            ("inter", INTER), ("A3", CH_SEASON_A), ("A4", CH_SEASON_A), ("B3", CH_SEASON_B), ("B4", CH_SEASON_B),
            ("out", OUT)]
    starts, allb = sections(form)
    assert len(allb) == bars, len(allb)
    prev = None
    sec_bar = {}
    for i, (sec, bc) in enumerate(allb):
        k = sec_bar[sec] = sec_bar.get(sec, -1) + 1
        nxt = allb[(i + 1) % bars][1][0]
        big = sec in ("B2", "B4")
        # bass: tacet for the first two intro bars, walks into each new section
        if not (sec == "intro" and k < 2):
            walk = nxt if (k % 4 == 3 and sec not in ("out",)) else None
            bass68(bass, g, i, bc, 0.78 if big else 0.7, walk_to=walk)
        # uke
        if sec == "intro":
            strum68(uke, g, i, bc, 0.42 + 0.03 * k)
        elif sec == "out":
            strum68(uke, g, i, bc, 0.45 if k < 6 else 0.4, pattern="D..D.U")
        else:
            strum68(uke, g, i, bc, 0.56 if big else 0.5)
        # accordion chk (not while the accordion has the tune)
        if sec not in ("B1", "A3"):
            prev = chk68(chk, g, i, bc, 0.5 if big else 0.42, prev=prev, lo=n2m("C#4"), hi=n2m("C#5"))
        # soft sustained accordion for body under the chorus and the second verses
        if sec in ("A2", "B1", "B2", "A4", "B3", "B4", "out"):
            lvl = {"out": 0.36, "B1": 0.42}.get(sec, 0.38)
            for h, c in enumerate(bc):
                d = g.bar_s / len(bc)
                M.acc_chord(apad, g.t(i, 3 * h), c, d, lvl, lo=n2m("D3"), hi=n2m("B4"), n=3, attack=0.18,
                            swell=0.25, reeds=((0.0, 1.0), (5.0, 0.55)), release=0.25, bright=0.7)
        # bodhran + spoons
        fill = k % 8 == 7
        if sec == "intro":
            M.bodhran_68(bod, g, i, 0.32 + 0.08 * k, fill=(k == 3))
            spoons68(spn, g, i, 0.4)
        elif sec in ("A1",):
            M.bodhran_68(bod, g, i, 0.42, fill=fill)
        elif sec == "inter":
            M.bodhran_68(bod, g, i, 0.6, fill=(k % 2 == 1))
            spoons68(spn, g, i, 0.7, fill=(k == 3))
        elif sec == "out":
            M.bodhran_68(bod, g, i, 0.45 if k < 6 else 0.36, fill=(k == 7))
            spoons68(spn, g, i, 0.45)
        else:
            M.bodhran_68(bod, g, i, 0.62 if big else 0.52, fill=fill)
            spoons68(spn, g, i, 0.62 if big else 0.5, fill=(fill and big))
        # the crew stamps on "a-WAY"
        if big and k in (0, 1, 4, 5):
            stomp.put(g.t(i, 3) + stomp.jitter(0.3), I.gran_cassa(0.55, mx.rng, f=58.0))
        # claws at the end of 4-bar phrases
        if sec in ("A1", "A2", "A3", "A4") and k in (3, 7):
            claws(wb, g, i, 4.0, 0.5)
        if sec == "inter" and k == 1:
            claws(wb, g, i, 1.0, 0.45)
            claws(wb, g, i, 4.0, 0.55)

    fl = lambda line, b0, v=0.8, tr=0, lg=0.94: sv(g.notes(line, bar0=b0, legato=lg, vel=v, transpose=tr), spread=0.2)
    full = ((0.0, 1.0), (8.0, 0.8), (-1200.0, 0.32))
    # A1: fiddle alone
    fid.line(I.fiddle_line, fl(SEASON_A, starts["A1"], 0.78))
    # A2: fiddle + accordion a third below
    a2 = fl(SEASON_A2, starts["A2"], 0.8)
    fid.line(I.fiddle_line, a2)
    M.play_notes(acc, I.accordion_note, scale_vel(dia(a2, -2, "A"), 0.6), reeds=((0.0, 1.0), (6.0, 0.6)))
    # B1: accordion has the chorus, fiddle sustains a high counter-line
    M.play_notes(acc, I.accordion_note, fl(SEASON_B, starts["B1"], 0.8, lg=0.92), reeds=full)
    fid2.line(I.fiddle_line, fl("A5:6 | A5:6 | C#6:6 | B5:6 | A5:6 | B5:6 | C#6:3 B5:3 | A5:4 r:2",
                                starts["B1"], 0.55))
    # B2: tutti chorus - fiddle + accordion (octave below) + whistle on top + glock
    b2 = fl(SEASON_B, starts["B2"], 0.86)
    fid.line(I.fiddle_line, b2)
    M.play_notes(acc, I.accordion_note, scale_vel(up(b2, -12), 0.72), reeds=full)
    wh.line(I.whistle_line, scale_vel(dia(b2, 2, "A"), 0.55))
    M.play_notes(glk, I.glock, scale_vel(up(b2, 12), 0.5))
    # interlude: the whistle quotes Gran's tune (the Saltmoss Shanty head, in A)
    wh.line(I.whistle_line, fl(SEASON_NOD, starts["inter"], 0.62))
    M.play_notes(glk, I.glock, g.notes("r:6 | E6:1 A6:1 C#7:4 | r:6 | r:6", bar0=starts["inter"], vel=0.42))
    # A3: accordion leads, fiddle answers with double-stop chops
    M.play_notes(acc, I.accordion_note, fl(SEASON_A, starts["A3"], 0.8, lg=0.92), reeds=((0.0, 1.0), (9.0, 0.85)))
    for j, c in enumerate(bars_of(CH_SEASON_A)):
        b = starts["A3"] + j
        tones = voice(c[0], n2m("E4"), n2m("E5"), n=2)
        for e in (2, 5):
            fid2.line(I.fiddle_line, [note(g.t(b, e), g.e * 0.55, m, 0.5) for m in tones[-1:]])
    # A4: whistle has the tune an octave up (light), fiddle harmony a third under it
    a4 = fl(SEASON_A2, starts["A4"], 0.7)
    wh.line(I.whistle_line, scale_vel(up(a4, 12), 0.75))
    fid.line(I.fiddle_line, scale_vel(dia(a4, -2, "A"), 0.85))
    # B3: fiddle chorus, accordion harmony
    b3 = fl(SEASON_B, starts["B3"], 0.82)
    fid.line(I.fiddle_line, b3)
    M.play_notes(acc, I.accordion_note, scale_vel(dia(b3, -2, "A"), 0.62), reeds=((0.0, 1.0), (7.0, 0.7)))
    # B4: everyone
    b4 = fl(SEASON_B, starts["B4"], 0.9)
    fid.line(I.fiddle_line, b4)
    M.play_notes(acc, I.accordion_note, scale_vel(b4, 0.85), reeds=full)
    fid2.line(I.fiddle_line, scale_vel(dia(b4, -2, "A"), 0.55))
    wh.line(I.whistle_line, scale_vel(up(b4, 12), 0.5))
    M.play_notes(glk, I.glock, scale_vel(up(b4, 12), 0.45))
    # outro: the A tune on the whistle, softly, then a two-bar vamp back into the intro
    wh.line(I.whistle_line, fl("E5:2 A5:1 A5:2 B5:1 | C#6:2 B5:1 A5:2 E5:1 | F#5:2 A5:1 F#5:2 E5:1 | "
                               "D5:2 C#5:1 B4:3 | E5:2 A5:1 A5:2 B5:1 | C#6:2 B5:1 A5:3 | B5:6 | r:6",
                               starts["out"], 0.55, tr=12))
    M.play_notes(acc, I.accordion_note, fl("r:6 | r:6 | r:6 | r:6 | C#5:6 | C#5:6 | D5:6 | D5:3 B4:3",
                                           starts["out"], 0.4), reeds=((0.0, 1.0), (5.0, 0.55)), attack=0.2)
    claws(wb, g, bars - 1, 4.0, 0.5)
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ)
    return out, {"bar_s": g.bar_s}


# ============================================================================
# The Big Blow (the shanty in A minor)
# ============================================================================

BLOW_A = ("E5:2 A5:1 A5:2 B5:1 | C6:2 B5:1 A5:2 E5:1 | F5:2 A5:1 F5:2 E5:1 | D5:2 C5:1 B4:3 | "
          "E5:2 A5:1 A5:2 B5:1 | C6:2 B5:1 A5:2 C6:1 | B5:2 A5:1 G#5:2 E5:1 | A5:3 A4:2 C5:1")
BLOW_A2 = BLOW_A.rsplit("|", 1)[0] + "| A5:4 r:2"
CH_BLOW_A = "Am Am F E7 Am Dm7 E7 Am"
BLOW_B = ("D5:2 F5:1 A5:3 | D5:2 F5:1 A5:3 | C6:2 B5:1 A5:2 F5:1 | E5:3 r:2 E5:1 | "
          "F5:2 A5:1 C6:3 | G5:2 B5:1 D6:3 | C6:2 E6:1 D6:2 B5:1 | C6:3 r:2 E5:1")
CH_BLOW_B = "Dm Dm F E F G C|G Am"


def cue_big_blow():
    """The Big Blow: storm night, the King Crab Shanty in A minor over driving low-string
    ostinato and timpani.  The chorus lifts to C major ("haul a-WAY" climbing in sequence),
    and near the end the shanty bursts through in A major - the tow line holds - before the
    storm closes in again.  Dotted quarter = 96, 72 bars = 90 s."""
    M = _m()
    g = Grid(60.0 / 96.0 / 3.0, bar=6)
    bars = 72
    mx = Mix("big_blow", bars * g.bar_s, ir=dict(rt60=2.3, predelay=0.02, hf_ratio=0.32, er_level=0.7, seed=22))
    fid = mx.track("fiddle", gain_db=-3.5, pan=0.2, eq=I.FIDDLE_BODY, rev=0.24)
    fid2 = mx.track("fiddle2", gain_db=-8.0, pan=0.4, eq=I.FIDDLE_BODY, rev=0.28)
    acc = mx.track("acc_mel", gain_db=-5.0, pan=-0.22, eq=I.ACC_BODY, rev=0.2)
    stab = mx.track("acc_stab", gain_db=-9.0, pan=-0.36, eq=I.ACC_BODY + [("hp", 200, 0.7, 0)], rev=0.18)
    wh = mx.track("whistle", gain_db=-8.5, pan=-0.05, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -1.5)], rev=0.3)
    ost = mx.track("low_str", gain_db=1.5, pan=0.0, eq=I.CELLO_BODY + [("hp", 50, 0.7, 0)], rev=0.2, width=1.0)
    cel = mx.track("celli", gain_db=-3.0, pan=-0.15, eq=I.CELLO_BODY + [("hp", 60, 0.7, 0)], rev=0.25)
    spad = mx.track("str_pad", gain_db=-10.0, pan=0.0, eq=I.CELLO_BODY + [("hp", 90, 0.7, 0)], rev=0.32)
    timp = mx.track("timpani", gain_db=-0.5, pan=0.1, eq=[("hp", 40, 0.7, 0), ("peak", 250, 1.0, -2)], rev=0.25,
                    human=0.004)
    gc = mx.track("gran_cassa", gain_db=-4.0, pan=-0.05, eq=[("hp", 30, 0.7, 0), ("lp", 1500, 0.7, 0)], rev=0.3)
    bass = mx.track("bass", gain_db=-6.0, eq=I.BASS_BODY, rev=0.05, human=0.004)
    bod = mx.track("bodhran", gain_db=1.5, pan=-0.08, eq=[("hp", 45, 0.7, 0), ("peak", 300, 1.0, -3)],
                   rev=0.08, rev2=0.15, human=0.004)
    uke = mx.track("uke", gain_db=-6.0, pan=0.3, eq=I.UKE_BODY, rev=0.12)

    INTRO = "Am Am F E7 Am Am F E7"
    BREAK = "Am F Dm E Am F G E"
    HOPE = "A A D E7 A F#m E7 A"        # the shanty in major, storm-orchestrated
    OUT = "F G Am Am Dm Dm E7 E7"
    form = [("intro", INTRO), ("A1", CH_BLOW_A), ("A2", CH_BLOW_A), ("B1", CH_BLOW_B), ("break", BREAK),
            ("A3", CH_BLOW_A), ("B2", CH_BLOW_B), ("hope", HOPE), ("out", OUT)]
    starts, allb = sections(form)
    assert len(allb) == bars, len(allb)
    A1m, D2 = n2m("A1"), n2m("D2")
    sec_bar = {}
    for i, (sec, bc) in enumerate(allb):
        k = sec_bar[sec] = sec_bar.get(sec, -1) + 1
        c0 = bc[0]
        heavy = sec in ("A3", "B2")
        # --- ostinato (eighths) - lighter pattern in the chorus, swelling in the intro
        if sec == "intro":
            M.ostinato_68(ost, g, i, c0, vel=0.42 + 0.035 * k)
        elif sec in ("B1", "B2"):
            M.ostinato_68(ost, g, i, c0, vel=0.55 if sec == "B1" else 0.62, pattern=(0, 1, 1, 0, 1, 1))
        elif sec == "break":
            M.ostinato_68(ost, g, i, c0, vel=0.55 + 0.03 * k)
        elif sec == "out":
            M.ostinato_68(ost, g, i, c0, vel=0.62 - 0.02 * k)
        else:
            M.ostinato_68(ost, g, i, c0, vel=0.7 if heavy else 0.6)
        # --- timpani: tonic or dominant, thumps on 1 (and 4); pickups into each phrase
        root = parse_chord(c0)[0]
        tm = {4: "E2", 11: "E2", 7: "D2", 0: "C2", 5: "F2"}.get(root, "A1")  # root or fifth on the drums we have
        tm = n2m(tm)
        if sec == "break" and k in (3, 7):
            M.timp_roll(timp, g, i, 0, 6, n2m("E2"), 0.25, 0.75)
        elif not (sec == "intro" and k < 2):
            timp.put(g.t(i, 0) + timp.jitter(0.3), I.timpani(float(dsp.midi_hz(tm)), 0.82 if heavy else 0.7, mx.rng))
            if k % 2 == 1 or heavy:
                timp.put(g.t(i, 3) + timp.jitter(0.3), I.timpani(float(dsp.midi_hz(tm)), 0.48, mx.rng))
            if k % 8 == 7:
                for j, e in enumerate((3, 4, 5)):
                    timp.put(g.t(i, e), I.timpani(float(dsp.midi_hz(n2m("E2"))), 0.42 + 0.14 * j, mx.rng))
        if k == 0 and sec in ("A1", "A3", "B2", "hope", "break"):
            gc.put(g.t(i, 0), I.gran_cassa(0.75 if sec != "break" else 0.6, mx.rng, f=46.0))
        # --- bass doubles the roots
        if not (sec == "intro" and k < 4):
            M.bass_68(bass, g, i, c0, 0.7, second="root")
        # --- accordion stabs on 1 and 4
        if sec in ("intro", "A1", "A3", "out") and not (sec == "intro" and k < 4):
            v = voice(c0, n2m("A3"), n2m("F5"), n=3)
            for e, vv in ((0, 0.72), (3, 0.58)):
                for m in v:
                    stab.note(I.accordion_note, g.t(i, e), m, g.e * 0.9, vv, human=0.25, attack=0.01,
                              release=0.05, reeds=((0.0, 1.0), (9.0, 0.8), (1200.0, 0.35)))
        if sec == "break":
            v = voice(c0, n2m("A3"), n2m("F5"), n=3)
            for m in v:
                stab.note(I.accordion_note, g.t(i, 0), m, g.bar_s * 0.95, 0.5 + 0.04 * k, human=0.2,
                          attack=0.06, shake=0.5, reeds=((0.0, 1.0), (9.0, 0.8)))
        # --- string pad: chorus, break (tremolo, "wind"), hope
        if sec in ("B1", "B2") and k % 2 == 0:
            strings(spad, g, g.t(i), c0, g.bar_s * 0.98, 0.58 if sec == "B1" else 0.68, attack=0.25, vib=0.1)
            c1 = allb[i + 1][1][0]
            strings(spad, g, g.t(i + 1), c1, g.bar_s * 0.98, 0.58 if sec == "B1" else 0.68, attack=0.15, vib=0.1)
        if sec == "break":
            strings(spad, g, g.t(i), c0, g.bar_s, 0.45 + 0.05 * (k % 4), attack=0.4, trem=0.6, vib=0.05,
                    lo=n2m("A3"), hi=n2m("A5"))
        if sec == "hope":
            strings(spad, g, g.t(i), c0, g.bar_s, 0.6, attack=0.3, vib=0.12, lo=n2m("A3"), hi=n2m("E5"))
            strum68(uke, g, i, bc, 0.5)
        # --- bodhran
        if sec in ("A2", "B1", "A3", "B2", "hope"):
            M.bodhran_68(bod, g, i, 0.62 if heavy or sec == "hope" else 0.52, fill=(k % 4 == 3))
        elif sec == "out" and k < 6:
            M.bodhran_68(bod, g, i, 0.5, fill=False)

    fl = lambda line, b0, v=0.82, tr=0: sv(g.notes(line, bar0=b0, legato=0.92, vel=v, transpose=tr), spread=0.2)
    full = ((0.0, 1.0), (9.0, 0.85), (-1200.0, 0.4))
    # intro: a lone high fiddle line, like wind in the rigging
    fid2.line(I.fiddle_line, fl("r:6 | r:6 | r:6 | r:6 | E6:6 | E6:4 F6:2 | E6:6 | D#6:3 E6:3", starts["intro"], 0.42),
              vib_depth=0.3)
    # A1: fiddle
    fid.line(I.fiddle_line, fl(BLOW_A, starts["A1"]), vib_depth=0.2)
    # A2: accordion, fiddle a third above
    a2 = fl(BLOW_A2, starts["A2"])
    M.play_notes(acc, I.accordion_note, a2, reeds=full)
    fid.line(I.fiddle_line, scale_vel(dia(a2, 2, "Am"), 0.6))
    # B1: chorus on fiddle, accordion an octave under
    b1 = fl(BLOW_B, starts["B1"], 0.85)
    fid.line(I.fiddle_line, b1)
    M.play_notes(acc, I.accordion_note, scale_vel(up(b1, -12), 0.65), reeds=((0.0, 1.0), (6.0, 0.6)))
    # break: the celli growl the "heave" in augmentation under tremolo strings
    cl = g.notes("E3:3 A3:3 | A3:3 B3:3 | C4:6 | B3:3 G#3:3 | E3:3 A3:3 | A3:3 B3:3 | D4:6 | B3:3 G#3:3",
                 bar0=starts["break"], legato=0.98, vel=0.7)
    for n_ in cl:
        cel.put(n_["t"] + cel.jitter(0.5), I.strings_note(float(dsp.midi_hz(n_["m"])), n_["dur"], n_["vel"], mx.rng,
                                                         voices=4, attack=0.08, vib=0.12, bright=1.1))
    fid2.line(I.fiddle_line, fl("A5:6 | C6:6 | D6:6 | B5:6 | A5:6 | C6:6 | D6:6 | E6:6", starts["break"], 0.5),
              vib_depth=0.28)
    # A3: heavy - fiddle + accordion an octave below
    fid.line(I.fiddle_line, fl(BLOW_A, starts["A3"], 0.9), vib_depth=0.2)
    M.play_notes(acc, I.accordion_note, fl(BLOW_A, starts["A3"], 0.66, tr=-12), reeds=full)
    # B2: chorus tutti, the whistle climbing above it (hope)
    b2 = fl(BLOW_B, starts["B2"], 0.9)
    fid.line(I.fiddle_line, b2)
    M.play_notes(acc, I.accordion_note, scale_vel(up(b2, -12), 0.66), reeds=full)
    wh.line(I.whistle_line, fl("r:6 | r:6 | r:6 | r:6 | A5:6 | B5:6 | C6:3 D6:3 | E6:4 r:2", starts["B2"], 0.6, tr=12))
    # hope: the shanty in A major, fiddle + whistle, accordion harmony
    h = fl(SEASON_A2, starts["hope"], 0.86)
    fid.line(I.fiddle_line, h)
    wh.line(I.whistle_line, scale_vel(up(h, 12), 0.5))
    M.play_notes(acc, I.accordion_note, scale_vel(dia(h, -2, "A"), 0.62), reeds=((0.0, 1.0), (8.0, 0.8)))
    # out: back into the storm - accordion low, fiddle wind line
    M.play_notes(acc, I.accordion_note, fl("A4:6 | B4:6 | C5:6 | E5:6 | F5:6 | D5:6 | E5:6 | E5:4 r:2", starts["out"], 0.6),
                 reeds=full, swell=0.3)
    fid2.line(I.fiddle_line, fl("C6:6 | D6:6 | E6:6 | E6:6 | F6:6 | F6:6 | E6:6 | E6:6", starts["out"], 0.4),
              vib_depth=0.3)
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ + [("ls", 140, 0.7, -2.5), ("peak", 2800, 1.0, 1.5)])
    return out, {"bar_s": g.bar_s}



# ============================================================================
# Lantern Night (F major waltz)
# ============================================================================

LANTERN_A = ("A4:2 C5:2 F5:2 | A5:4 G5:2 | F5:2 D5:2 Bb4:2 | D5:4 C5:2 | "
             "A4:2 C5:2 F5:2 | C6:4 A5:2 | G5:2 A5:2 Bb5:2 | A5:4 G5:2")
CH_LANTERN_A = "F Am7 Bb Gm7/C F Dm7 Gm7 C7"
LANTERN_A2 = ("A4:2 C5:2 F5:2 | A5:4 G5:2 | F5:2 D5:2 Bb4:2 | D5:4 C5:2 | "
              "A4:2 C5:2 F5:2 | C6:4 D6:2 | C6:2 A5:2 G5:2 | F5:6")
CH_LANTERN_A2 = "F Am7 Bb Gm7/C F Bbadd9 C7 F"


def waltz_brushes(tr, g, bar, vel=0.5):
    tr.put(g.t(bar, 0) + tr.jitter(), I.brush_sweep(g.e * 1.8, vel * 0.75, tr.mix.rng), pan=-0.15)
    for e in (2, 4):
        tr.hit(I.brush_tap, g.t(bar, e), vel * 0.8)


def cue_lantern_night():
    """Lantern Night: a warm festival waltz in F.  Glockenspiel and ukulele carry the
    Lantern Waltz (a rising arpeggio, like lanterns going up); in the bridge the whole
    town sings Gran's Saltmoss Shanty in F on fiddle and accordion, with a cello under
    it.  3/4, crotchet = 96, 64 bars = 120 s."""
    M = _m()
    g = Grid.from_bpm(96, bar=6)
    bars = 64
    mx = Mix("lantern_night", bars * g.bar_s, ir=dict(rt60=2.5, predelay=0.03, hf_ratio=0.3, er_level=0.55, seed=23))
    glk = mx.track("glock", gain_db=-7.0, pan=0.16, eq=[("hp", 500, 0.7, 0), ("hs", 9000, 0.7, -2)], rev=0.34)
    cel = mx.track("celesta", gain_db=-7.5, pan=-0.18, eq=[("hp", 250, 0.7, 0)], rev=0.35)
    uke = mx.track("uke", gain_db=-1.0, pan=0.3, eq=I.UKE_BODY, rev=0.15, rev2=0.12)
    acc = mx.track("acc_mel", gain_db=-4.5, pan=-0.22, eq=I.ACC_BODY, rev=0.24)
    apad = mx.track("acc_pad", gain_db=-10.0, pan=-0.35, eq=I.ACC_BODY + [("hs", 3200, 0.7, -5)], rev=0.35,
                    width=1.0)
    fid = mx.track("fiddle", gain_db=-5.0, pan=0.2, eq=I.FIDDLE_BODY + [("hs", 5000, 0.7, -2)], rev=0.3)
    fid2 = mx.track("fiddle2", gain_db=-9.5, pan=0.38, eq=I.FIDDLE_BODY + [("hs", 5000, 0.7, -2)], rev=0.32)
    vc = mx.track("cello", gain_db=-6.5, pan=0.08, eq=I.CELLO_BODY + [("lp", 2600, 0.7, 0)], rev=0.36)
    harp = mx.track("harp", gain_db=-5.0, pan=-0.3, eq=I.HARP_BODY, rev=0.38)
    wh = mx.track("whistle", gain_db=-11.0, pan=-0.05, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -2.5)],
                  rev=0.32)
    bass = mx.track("bass", gain_db=-1.5, eq=I.BASS_BODY, rev=0.06, human=0.004)
    br = mx.track("brushes", gain_db=-8.0, pan=0.12, eq=[("hp", 200, 0.7, 0)], rev=0.08, rev2=0.2, human=0.004)

    INTRO = "F Am7 Bb Gm7/C"
    CH_B1 = M.tr_chords(M.CH_A1, 3, flats=True)   # F F Bb Dm Bb F/A Gm7 C
    CH_B2 = M.tr_chords(M.CH_A2, 3, flats=True)   # F F Bb Dm7 Bb F/A C7 F
    INTER = "Bb F/A Gm7 C7"
    OUT = "F Am7 Bb Gm7/C F Dm7 Gm7 Gm7/C"
    form = [("intro", INTRO), ("A1", CH_LANTERN_A), ("A2", CH_LANTERN_A2), ("B1", CH_B1), ("B2", CH_B2),
            ("inter", INTER), ("A3", CH_LANTERN_A), ("A4", CH_LANTERN_A2), ("out", OUT)]
    starts, allb = sections(form)
    assert len(allb) == bars, len(allb)
    soft = dict(reeds=((0.0, 1.0), (4.0, 0.5)), attack=0.3, swell=0.3, bright=0.6, release=0.35)
    prev = None
    sec_bar = {}
    for i, (sec, bc) in enumerate(allb):
        k = sec_bar[sec] = sec_bar.get(sec, -1) + 1
        c = bc[0]
        warm = sec in ("B2", "A4")
        # oom: bass on 1 (fifth on 3 in the busier sections)
        if not (sec == "intro" and k < 2):
            M.bass_waltz(bass, g, i, c, 0.72 if warm else 0.66, fifth=(sec in ("B1", "B2", "A4") and k % 2 == 1))
        # pah-pah: ukulele on 2 and 3 (arpeggios in the intro / interlude / last bars)
        if sec in ("intro", "inter") or (sec == "out" and k >= 6):
            M.uke_arp(uke, g, i, c, vel=0.42, ring=1.8)
        elif sec == "out":
            M.strum_pattern(uke, g, i, c, "..D.D.", vel=0.42)
        else:
            M.strum_pattern(uke, g, i, c, "..D.D." if sec in ("A1", "A3") else "..DUDU", vel=0.52 if warm else 0.48)
        # accordion pad
        if sec not in ("A2", "A4"):
            prev = M.acc_chord(apad, g.t(i), c, g.bar_s, 0.5 if sec in ("intro", "out", "inter") else 0.44,
                               lo=n2m("C3"), hi=n2m("A4"), prev=prev, n=3, **soft)
        else:
            for e in (2, 4):  # under the accordion tune: soft afterbeats only
                prev = M.acc_chord(apad, g.t(i, e), c, g.e * 1.6, 0.38, lo=n2m("C3"), hi=n2m("A4"), prev=prev, n=3,
                                   attack=0.06, reeds=((0.0, 1.0), (4.0, 0.5)), bright=0.6, release=0.2)
        # brushes keep the waltz turning (not in the intro)
        if sec not in ("intro",):
            waltz_brushes(br, g, i, 0.5 if warm else 0.42)
        # lanterns rising: harp arpeggios in intro / interlude / bridge
        if sec in ("intro", "inter"):
            M.arp(harp, I.harp_note, g, i, c, (0, 1, 2, 3, 4, 5), n2m("F3"), vel=0.4, dur_e=4)
        elif sec in ("B1",):
            M.arp(harp, I.harp_note, g, i, c, (0, None, 2, None, 4, None), n2m("F3"), vel=0.34, dur_e=4)
        # glock "lanterns" twinkle in the intro
        if sec == "intro":
            M.arp(glk, I.glock, g, i, c, (None, None, None, 2, 3, 4), n2m("A5"), vel=0.32, dur_e=2)
        if sec == "A2":
            M.glock_arp(glk, g, i, c, (None, None, 2, 1, 0, 1) if k % 2 == 0 else (None, None, 3, 2, 1, 2), vel=0.3)

    fl = lambda line, b0, v=0.75, tr=0, lg=0.96: sv(g.notes(line, bar0=b0, legato=lg, vel=v, transpose=tr), spread=0.2)
    musette = ((0.0, 1.0), (7.0, 0.7))
    # A1: glockenspiel melody, celesta an octave below
    a1 = fl(LANTERN_A, starts["A1"], 0.72)
    M.play_notes(glk, I.glock, up(a1, 12))
    M.play_notes(cel, I.celesta, scale_vel(a1, 0.7))
    # A2: accordion melody
    M.play_notes(acc, I.accordion_note, fl(LANTERN_A2, starts["A2"], 0.74), reeds=musette)
    for j, (m, d) in enumerate((("F3", 6), ("E3", 6), ("D3", 6), ("C3", 6), ("A3", 6), ("Bb3", 6), ("G3", 6), ("A3", 6))):
        b = starts["A2"] + j
        vc.put(g.t(b) + vc.jitter(), I.strings_note(float(dsp.midi_hz(n2m(m))), g.e * d, 0.38, mx.rng, attack=0.6,
                                                     vib=0.12, voices=3))
    # B1: the town's song - the Saltmoss Shanty in F on the fiddle, cello counter-line
    b1 = fl(M.MOTIF_A1, starts["B1"], 0.76, tr=3)
    fid.line(I.fiddle_line, b1, vib_depth=0.24)
    cl = g.notes("C4:6 | A3:6 | Bb3:6 | A3:6 | D4:6 | C4:6 | Bb3:6 | E3:3 G3:3", bar0=starts["B1"], legato=0.98, vel=0.45)
    for n_ in cl:
        vc.put(n_["t"] + vc.jitter(), I.strings_note(float(dsp.midi_hz(n_["m"])), n_["dur"], n_["vel"], mx.rng,
                                                     attack=0.45, vib=0.14, voices=3))
    # B2: accordion + fiddle (third below) + glock octave; everyone is singing
    b2 = fl(M.MOTIF_A2, starts["B2"], 0.8, tr=3)
    M.play_notes(acc, I.accordion_note, b2, reeds=((0.0, 1.0), (7.0, 0.75), (-1200.0, 0.3)))
    fid2.line(I.fiddle_line, scale_vel(dia(b2, -2, "F"), 0.7), vib_depth=0.22)
    M.play_notes(glk, I.glock, scale_vel(up(b2, 12), 0.55))
    cl = g.notes("A3:6 | C4:6 | D4:6 | F4:6 | D4:6 | C4:6 | Bb3:3 G3:3 | A3:6", bar0=starts["B2"], legato=0.98, vel=0.42)
    for n_ in cl:
        vc.put(n_["t"] + vc.jitter(), I.strings_note(float(dsp.midi_hz(n_["m"])), n_["dur"], n_["vel"], mx.rng,
                                                     attack=0.45, vib=0.14, voices=3))
    # interlude: lanterns drifting up - glock answers the harp
    M.play_notes(glk, I.glock, g.notes("D6:2 F6:2 Bb6:2 | C6:2 F6:2 A6:2 | Bb5:2 D6:2 G6:2 | Bb5:2 E6:2 G6:2",
                                       bar0=starts["inter"], vel=0.36))
    # A3: fiddle melody, glock an octave up, cello counter
    a3 = fl(LANTERN_A, starts["A3"], 0.76)
    fid.line(I.fiddle_line, a3, vib_depth=0.24)
    M.play_notes(glk, I.glock, scale_vel(up(a3, 12), 0.6))
    cl = g.notes("F3:6 | E3:6 | D3:6 | C3:6 | A3:6 | F3:6 | Bb3:4 A3:2 | G3:6", bar0=starts["A3"], legato=0.98, vel=0.42)
    for n_ in cl:
        vc.put(n_["t"] + vc.jitter(), I.strings_note(float(dsp.midi_hz(n_["m"])), n_["dur"], n_["vel"], mx.rng,
                                                     attack=0.45, vib=0.14, voices=3))
    # A4: the warmest - accordion + glock + fiddle harmony + whistle an octave up, cello
    a4 = fl(LANTERN_A2, starts["A4"], 0.8)
    M.play_notes(acc, I.accordion_note, a4, reeds=((0.0, 1.0), (7.0, 0.75), (-1200.0, 0.3)))
    M.play_notes(glk, I.glock, scale_vel(up(a4, 12), 0.55))
    fid2.line(I.fiddle_line, scale_vel(dia(a4, -2, "F"), 0.72), vib_depth=0.22)
    wh.line(I.whistle_line, scale_vel(up(a4, 12), 0.42))
    cl = g.notes("F3:6 | E3:6 | D3:6 | C3:6 | A3:6 | Bb3:6 | Bb3:3 G3:3 | A3:6", bar0=starts["A4"], legato=0.98, vel=0.45)
    for n_ in cl:
        vc.put(n_["t"] + vc.jitter(), I.strings_note(float(dsp.midi_hz(n_["m"])), n_["dur"], n_["vel"], mx.rng,
                                                     attack=0.45, vib=0.14, voices=3))
    # outro: the lantern figure on glock and celesta, thinning out, back to the intro
    M.play_notes(glk, I.glock, fl("A4:2 C5:2 F5:2 | A5:6 | r:6 | r:6 | A4:2 C5:2 F5:2 | C6:6 | r:6 | r:6",
                                  starts["out"], 0.55, tr=12))
    M.play_notes(cel, I.celesta, fl("r:6 | r:6 | F5:2 D5:2 Bb4:2 | D5:4 C5:2 | r:6 | r:6 | G5:2 A5:2 Bb5:2 | A5:4 G5:2",
                                    starts["out"], 0.5))
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ + [("peak", 260, 0.8, 0.8), ("hs", 6500, 0.7, -1.0)])
    return out, {"bar_s": g.bar_s}


# ============================================================================
# Fog lanes (E dorian, slow 6/8)
# ============================================================================

FOG_A = "B5:6 | A5:2 B5:1 D6:3 | C#6:6 | B5:3 A5:3 | G5:6 | E5:2 F#5:1 G5:3 | F#5:6 | E5:4 r:2"
CH_FOG_A = "Em9 Em9 A/E A/E Cmaj7 Cmaj7 D6 D6"
# Gran's motif, veiled: the Saltmoss Shanty's turn and leap, modal (whole-step neighbour)
FOG_B = ("E5:3 D5:1 E5:2 | B5:4 G5:2 | A5:2 G5:2 F#5:2 | G5:3 F#5:1 E5:2 | "
         "C#5:2 E5:2 A5:2 | G5:3 F#5:1 E5:2 | F#5:2 G5:2 A5:2 | B5:6")
CH_FOG_B = "Em9 Em9 A/E Cmaj7 A/E Cmaj7 D6 Bm7"
HARP_PATS = [(0, None, 2, None, None, 4), (None, 1, None, 3, None, None), (0, None, None, 2, 3, None),
             (None, None, 1, None, 4, None)]


def cue_fog_sea():
    """The fog lanes: mysterious calm in E dorian.  A long-breathed tin whistle over sparse
    harp plucks, a faint string/accordion haze and a buoy bell somewhere out of sight; in the
    second strain the whistle half-remembers Gran's Saltmoss motif (modal, veiled).
    Slow 6/8 (eighth = 0.5 s), 40 bars = 120 s."""
    M = _m()
    g = Grid(0.5, bar=6)
    bars = 40
    mx = Mix("fog_sea", bars * g.bar_s, ir=dict(rt60=4.2, predelay=0.045, hf_ratio=0.25, er_level=0.35, seed=24))
    wh = mx.track("whistle", gain_db=-5.5, pan=-0.12, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -2.0)], rev=0.5)
    harp = mx.track("harp", gain_db=-1.5, pan=0.28, eq=I.HARP_BODY + [("hs", 5000, 0.7, -2)], rev=0.45)
    harp_lo = mx.track("harp_lo", gain_db=-1.0, pan=-0.2, eq=I.HARP_BODY, rev=0.4)
    haze = mx.track("str_haze", gain_db=-8.5, pan=0.0, eq=I.CELLO_BODY + [("lp", 2200, 0.7, 0)], rev=0.5, width=1.0)
    drone = mx.track("acc_drone", gain_db=-10.0, pan=-0.2, eq=I.ACC_BODY + [("lp", 1500, 0.7, 0)], rev=0.45)
    bell = mx.track("buoy_bell", gain_db=-17.0, pan=0.55, eq=[("hp", 150, 0.7, 0), ("lp", 2400, 0.7, 0)], rev=0.7)
    lead2 = mx.track("whistle_lo", gain_db=-6.0, pan=0.1, eq=[("hp", 250, 0.7, 0), ("lp", 4000, 0.7, 0)], rev=0.55)

    INTRO = "Em9 Em9 A/E A/E"
    MID = "Cmaj7 Cmaj7 D6 D6"
    form = [("intro", INTRO), ("A1", CH_FOG_A), ("B1", CH_FOG_B), ("mid", MID), ("A2", CH_FOG_A), ("B2", CH_FOG_B)]
    starts, allb = sections(form)
    assert len(allb) == bars, len(allb)
    sec_bar = {}
    prev = None
    for i, (sec, bc) in enumerate(allb):
        k = sec_bar[sec] = sec_bar.get(sec, -1) + 1
        c = bc[0]
        # string haze: one long chord per bar, slow bow
        prev = strings(haze, g, g.t(i), c, g.bar_s * 1.02, 0.34, lo=n2m("E3"), hi=n2m("D5"), n=3, prev=prev,
                       attack=1.6, release=1.8, vib=0.08)
        # accordion drone: open fifth on E (A/E and Em9 bars) or the chord root
        root = bass_pitch(c, lo=n2m("C2"), hi=n2m("B2"), center=n2m("F#2"))
        if i % 2 == 0:
            for m in (root, root + 7):
                drone.note(I.accordion_note, g.t(i), m, g.bar_s * 2.0, 0.42, human=0.2, attack=1.4, release=1.5,
                           bright=0.4, reeds=((0.0, 1.0), (3.0, 0.5)))
            harp_lo.note(I.harp_note, g.t(i), root, g.bar_s * 2, 0.42)
        # harp plucks (sparse, varied)
        pat = HARP_PATS[(i + (1 if sec in ("B1", "B2") else 0)) % len(HARP_PATS)]
        if sec == "mid":
            pat = (0, 1, 2, 3, 4, 5) if k % 2 == 0 else (None, None, 3, None, 5, None)
        M.arp(harp, I.harp_note, g, i, c, pat, n2m("E4") if sec != "A2" else n2m("B3"), vel=0.36, dur_e=5)
    # the buoy bell, somewhere in the fog
    for b, v in ((2, 0.45), (15, 0.38), (27, 0.42), (37, 0.36)):
        bell.put(g.t(b, 1.5), I.bell(float(dsp.midi_hz(n2m("E5"))), v, dsp.rng_for("fogbell", b), length=1.6,
                                     bright=0.7))
    fl = lambda line, b0, v=0.7, tr=0: sv(g.notes(line, bar0=b0, legato=0.97, vel=v, transpose=tr), spread=0.15)
    wh.line(I.whistle_line, fl(FOG_A, starts["A1"], 0.72), vib_depth=0.16, vib_rate=5.0)
    wh.line(I.whistle_line, fl(FOG_B, starts["B1"], 0.72), vib_depth=0.16, vib_rate=5.0)
    # A2: the harp takes the tune, the whistle holds low notes under it
    M.play_notes(harp, I.harp_note, fl(FOG_A, starts["A2"], 0.82))
    # intro and mid: the whistle breathes a few long notes so the fog never goes silent
    lead2.line(I.whistle_line, fl("r:6 | r:3 B4:3 | E5:6 | C#5:6", starts["intro"], 0.5), vib_depth=0.12, vib_rate=4.8,
               breath=1.3)
    wh.line(I.whistle_line, fl("G5:6 | E5:3 G5:3 | F#5:6 | A5:4 r:2", starts["mid"], 0.55), vib_depth=0.16,
            vib_rate=5.0)
    lead2.line(I.whistle_line, fl("E5:6 | F#5:6 | E5:6 | E5:6 | E5:6 | E5:6 | D5:6 | B4:6", starts["A2"], 0.55),
               vib_depth=0.12, vib_rate=4.8, breath=1.3)
    # B2: the motif again, the harp answering an octave down
    wh.line(I.whistle_line, fl(FOG_B, starts["B2"], 0.7), vib_depth=0.16, vib_rate=5.0)
    M.play_notes(harp_lo, I.harp_note, fl("r:6 | E4:2 G4:2 B4:2 | r:6 | C4:2 E4:2 G4:2 | r:6 | C4:2 E4:2 G4:2 | "
                                         "r:6 | B3:2 D4:2 F#4:2", starts["B2"], 0.45))
    # mid: a low accordion swell (like a far-off horn)
    drone.note(I.accordion_note, g.t(starts["mid"], 2), n2m("E3"), g.bar_s * 1.4, 0.55, human=0.0, attack=1.2,
               release=1.6, bright=0.45, swell=0.5, reeds=((0.0, 1.0), (-1200.0, 0.6)))
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ + [("hs", 6000, 0.7, -2.0)])
    return out, {"bar_s": g.bar_s}


# ============================================================================
# The Ice Shelf (A lydian, slow 3/4)
# ============================================================================

ICE_A = "E6:4 C#6:2 | B5:6 | D#6:4 C#6:2 | F#5:6 | G#5:2 B5:2 E6:2 | D#6:6 | C#6:4 B5:2 | G#5:6"
CH_ICE_A = "Amaj9 Amaj9 B/A B/A C#m9 C#m9 F#m9 E"
ICE_B = "A5:4 F#5:2 | G#5:6 | F#5:2 A5:2 C#6:2 | D6:6 | C#6:4 A5:2 | G#5:6 | A5:2 B5:2 E6:2 | B5:6"
CH_ICE_B = "Dmaj7 Dmaj7#11 Bm9 Bm9 F#m9 F#m9 Esus4 E"


def cue_ice_shelf():
    """The Ice Shelf: glassy and cold.  Bowed-glass chords, a celesta crystal ostinato and
    slow celesta / glockenspiel melodies in A lydian (B major over an A pedal), shading to
    D-natural colours in the second strain.  3/4, crotchet = 64, 32 bars = 90 s."""
    M = _m()
    g = Grid.from_bpm(64, bar=6)
    bars = 32
    mx = Mix("ice_shelf", bars * g.bar_s, ir=dict(rt60=4.6, predelay=0.05, hf_ratio=0.5, er_level=0.4, seed=25))
    gl = mx.track("glass", gain_db=-7.0, pan=0.0, eq=[("hp", 160, 0.7, 0), ("peak", 500, 1.0, -2.0)], rev=0.42,
                  width=1.2)
    cel = mx.track("celesta", gain_db=-2.5, pan=-0.15, eq=[("hp", 250, 0.7, 0)], rev=0.45)
    ost = mx.track("crystals", gain_db=-4.0, pan=0.3, eq=[("hp", 600, 0.7, 0)], rev=0.5)
    glk = mx.track("glock", gain_db=-4.5, pan=0.2, eq=[("hp", 700, 0.7, 0), ("hs", 9000, 0.7, -2)], rev=0.5)
    harp = mx.track("harp", gain_db=-3.0, pan=-0.35, eq=I.HARP_BODY + [("hp", 300, 0.7, 0)], rev=0.5)
    low = mx.track("low", gain_db=-9.0, pan=0.0, eq=I.CELLO_BODY + [("lp", 900, 0.7, 0)], rev=0.4)

    INTRO = "Amaj9 Amaj9 B/A B/A"
    OUT = "F#m9 F#m9 Esus4 E"
    form = [("intro", INTRO), ("A1", CH_ICE_A), ("B1", CH_ICE_B), ("A2", CH_ICE_A), ("out", OUT)]
    starts, allb = sections(form)
    assert len(allb) == bars, len(allb)
    sec_bar = {}
    prev = None
    OPATS = [(0, 2, 4, 2, 3, 1), (0, 3, 5, 3, 2, 4)]
    for i, (sec, bc) in enumerate(allb):
        k = sec_bar[sec] = sec_bar.get(sec, -1) + 1
        c = bc[0]
        # bowed glass: chord per bar, overlapping swells
        prev = glass(gl, g.t(i) - 0.15, c, g.bar_s * 1.05, 0.55 if sec != "intro" else 0.5, n2m("G#4"), n2m("A5"),
                     n=3, prev=prev, attack=1.4, release=1.8, bright=1.6)
        # crystal ostinato (celesta, high)
        if not (sec == "intro" and k < 1):
            M.arp(ost, I.celesta, g, i, c, OPATS[i % 2], n2m("E6"), vel=0.3 if sec != "B1" else 0.26, dur_e=3)
        # low bowed root every two bars
        if i % 2 == 0:
            r = bass_pitch(c, lo=n2m("E2"), hi=n2m("D#3"), center=n2m("A2"))
            low.put(g.t(i) + low.jitter(), I.strings_note(float(dsp.midi_hz(r)), g.bar_s * 2.0, 0.32, mx.rng,
                                                          attack=1.8, release=2.0, vib=0.05, voices=3, bright=0.6))
        # harp harmonics, now and then
        if k % 4 == 2:
            M.arp(harp, I.harp_note, g, i, c, (None, None, None, 0, 1, 2), n2m("E5"), vel=0.3, dur_e=4)
    fl = lambda line, b0, v=0.66, tr=0: sv(g.notes(line, bar0=b0, legato=0.98, vel=v, transpose=tr), spread=0.15)
    M.play_notes(cel, I.celesta, fl(ICE_A, starts["A1"]))
    M.play_notes(glk, I.glock, fl(ICE_B, starts["B1"], 0.55))
    M.play_notes(cel, I.celesta, scale_vel(fl(ICE_B, starts["B1"], 0.55, tr=-12), 0.6))
    a2 = fl(ICE_A, starts["A2"], 0.66)
    M.play_notes(cel, I.celesta, a2)
    M.play_notes(glk, I.glock, scale_vel(up(a2, 12), 0.45))
    # a little crystal fall into the loop
    M.play_notes(glk, I.glock, g.notes("r:3 B6:1 G#6:1 E6:1", bar0=bars - 1, vel=0.32))
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ + [("ls", 150, 0.7, -1.5), ("hs", 4500, 0.7, 2.0)])
    return out, {"bar_s": g.bar_s}


# ============================================================================
# The Queen of the Grey Sea (70 s, not a loop)
# ============================================================================

def _roll(tr, inst_fn, t0, t1, v0, v1, rate=0.07, curve=1.6):
    k = max(2, int((t1 - t0) / rate))
    for j in range(k):
        v = v0 + (v1 - v0) * (j / (k - 1)) ** curve
        tr.put(t0 + j * rate + tr.jitter(0.3), inst_fn(v))


def cue_queen():
    """The Queen rises: low choir pads climb out of a D pedal (Dm - Bb - C - Asus4 - A), a
    held breath, then the Saltmoss Shanty slowed and huge (celli, men's choir and basses on a
    descending bass line; then fiddle, accordion and full choir an octave up), a climax on the
    dominant, and a warm D major resolution where Gran's music box plays the motif one last time.
      0-22 rising | 22-35 motif (low) | 35-48 motif (high, climax 45 s) | 48-55 cadence
      55-70 warm coda (music box at 56.5 s).  70 s, no loop."""
    M = _m()
    L = 70.0
    mx = Mix("queen", L, loop=False, pre=0.5, tail=0.5,
             ir=dict(rt60=3.4, predelay=0.04, hf_ratio=0.3, er_level=0.45, seed=26))
    chl = mx.track("choir_pad", gain_db=-3.0, pan=0.0, eq=[("hp", 70, 0.7, 0)], rev=0.42, width=1.1)
    chm = mx.track("choir_mel", gain_db=-3.5, pan=-0.05, eq=[("hp", 90, 0.7, 0)], rev=0.4)
    low = mx.track("basses", gain_db=-1.0, pan=0.0, eq=I.CELLO_BODY + [("hp", 32, 0.7, 0)], rev=0.3, width=1.0)
    vcm = mx.track("celli_mel", gain_db=-2.0, pan=0.12, eq=I.CELLO_BODY + [("hp", 60, 0.7, 0)], rev=0.32)
    spad = mx.track("str_pad", gain_db=-7.0, pan=0.0, eq=I.CELLO_BODY + [("hp", 80, 0.7, 0)], rev=0.38, width=1.0)
    acc = mx.track("accordion", gain_db=-7.0, pan=-0.22, eq=I.ACC_BODY, rev=0.3)
    fid = mx.track("fiddle", gain_db=-5.0, pan=0.2, eq=I.FIDDLE_BODY, rev=0.32)
    wh = mx.track("whistle", gain_db=-11.0, pan=-0.05, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -2)], rev=0.35)
    timp = mx.track("timpani", gain_db=-1.0, pan=0.08, eq=[("hp", 36, 0.7, 0)], rev=0.3, human=0.003)
    gc = mx.track("gran_cassa", gain_db=-4.0, eq=[("hp", 28, 0.7, 0), ("lp", 1500, 0.7, 0)], rev=0.35)
    cym = mx.track("cymbal", gain_db=-7.0, pan=0.25, eq=[("hp", 2500, 0.7, 0)], rev=0.4)
    harp = mx.track("harp", gain_db=-3.0, pan=-0.3, eq=I.HARP_BODY, rev=0.42)
    mb = mx.track("musicbox", gain_db=-3.0, pan=0.1, eq=[("hp", 350, 0.7, 0), ("peak", 4500, 1.0, 2.0)], rev=0.4)
    cel = mx.track("celesta", gain_db=-8.0, pan=-0.2, eq=[("hp", 250, 0.7, 0)], rev=0.42)
    glk = mx.track("glock", gain_db=-13.0, pan=0.3, eq=[("hp", 600, 0.7, 0)], rev=0.45)
    rng = mx.rng
    hz = lambda m: float(dsp.midi_hz(n2m(m) if isinstance(m, str) else m))

    def st(tr, t, m, dur, vel, **kw):
        tr.put(t + tr.jitter(0.3), I.strings_note(hz(m), dur, vel, rng, **kw))

    def ch(tr, t, notes, dur, vel, **kw):
        for m in notes:
            tr.put(t + tr.jitter(0.3), I.choir_note(hz(m), dur, vel, rng, **kw))

    # ---- 0-22: the sea bulges, the choir rises ---------------------------------
    gc.put(0.25, I.gran_cassa(0.45, rng, f=40.0))
    for j, (t, d, v) in enumerate(((0.0, 6.5, 0.32), (5.0, 6.0, 0.38), (10.0, 6.0, 0.44), (15.0, 6.8, 0.52))):
        st(low, t, "D2", d, v, attack=2.5, release=2.0, trem=0.45, vib=0.03, voices=4, bright=0.7)
        st(low, t, "A2", d, v * 0.7, attack=2.5, release=2.0, trem=0.45, vib=0.03, voices=3, bright=0.7)
    _roll(timp, lambda v: I.timpani(hz("D2"), v, rng, length=0.6), 3.0, 21.3, 0.07, 0.62, rate=0.075, curve=2.2)
    rise = [(2.0, 5.0, ("D3", "A3"), "u", None, 0.4, 3.0),
            (6.5, 4.0, ("D3", "F3", "A3"), "u", "o", 0.48, 1.8),
            (10.0, 3.8, ("F3", "Bb3", "D4"), "o", None, 0.55, 1.4),
            (13.5, 3.6, ("G3", "C4", "E4"), "o", "a", 0.62, 1.2),
            (16.8, 2.6, ("A3", "D4", "E4"), "a", None, 0.7, 0.9),
            (19.2, 2.25, ("A3", "C#4", "E4", "G4"), "a", None, 0.78, 0.7)]
    for t, d, notes, v0, v1, vel, att in rise:
        ch(chl, t, notes, d, vel, vowel=v0, vowel_to=v1, attack=att, release=0.6 if t > 19 else 1.4, voices=6)
        st(spad, t, notes[0], d, vel * 0.7, attack=att, release=0.8, vib=0.1, voices=3)
    harp_gl = ["D6", "C6", "A5", "F5", "E5", "D5", "C5", "A4", "F4", "E4", "D4", "A3", "D3"]
    for j, m in enumerate(harp_gl):
        harp.note(I.harp_note, 6.3 + j * 0.07, n2m(m), 1.5, 0.32 + 0.02 * j, human=0.0)
    _roll(cym, lambda v: I.cymbal(v, rng, length=1.6), 18.0, 21.35, 0.04, 0.42, rate=0.08, curve=2.0)
    for j, m in enumerate(("D3", "F#3", "A3", "D4", "F#4", "A4", "D5", "F#5", "A5")):
        harp.note(I.harp_note, 20.9 + j * 0.06, n2m(m), 1.5, 0.3 + 0.03 * j, human=0.0)

    # ---- 22-55: the motif, slowed and huge -------------------------------------
    g1 = Grid(0.55, bar=6, t0=22.0)
    g2 = Grid(0.62, bar=6, t0=g1.t(8))
    mel1 = g1.notes(M.MOTIF_A1, legato=0.99, vel=0.75)
    mel2 = g2.notes("E5:3 D5:1 C#5:2 | D5:6", legato=0.99, vel=0.8)
    # harmony: (time, dur, chord, bass)
    T = lambda b, e=0: g1.t(b, e)
    harm = [(T(0), 3, "D", "D2"), (T(0, 3), 1, "A/C#", "C#2"), (T(0, 4), 2, "Bm", "B1"),
            (T(1), 4, "D/A", "A1"), (T(1, 4), 2, "Gmaj7", "G1"),
            (T(2), 2, "G", "G1"), (T(2, 2), 2, "D/F#", "F#1"), (T(2, 4), 2, "Em7", "E1"),
            (T(3), 6, "Bm", "B1"), (T(4), 6, "G", "G1"), (T(5), 6, "D/F#", "F#1"), (T(6), 6, "Em7", "E1"),
            (T(7), 4, "Asus4", "A1"), (T(7, 4), 2, "A7", "A1")]
    prev = None
    for t, d, c, b in harm:
        dur = d * 0.55
        hi_part = t >= T(4)
        v = voice(c, n2m("D3"), n2m("D4") if not hi_part else n2m("A4"), prev=prev, n=3 if not hi_part else 4)
        prev = v if len(v) == (3 if not hi_part else 4) else None
        vel = 0.6 if not hi_part else 0.74
        for m in v:
            chl.put(t + chl.jitter(0.2), I.choir_note(float(dsp.midi_hz(m)), dur + 0.15, vel, rng, vowel="o" if not hi_part else "a",
                                                      attack=0.35, release=0.6, voices=5))
            spad.put(t + spad.jitter(0.2), I.strings_note(float(dsp.midi_hz(m)), dur + 0.1, vel * 0.8, rng, attack=0.3,
                                                          release=0.5, vib=0.12, voices=3))
        st(low, t, b, dur + 0.05, 0.62 if not hi_part else 0.7, attack=0.12, release=0.5, vib=0.06, voices=4)
        st(low, t, n2m(b) + 12, dur + 0.05, 0.45, attack=0.15, release=0.5, vib=0.08, voices=3)
    # bars 1-4: the tune low - celli + men's choir + accordion bass reeds
    for n_ in mel1[:12]:
        st(vcm, n_["t"], n_["m"] - 12, n_["dur"] + 0.05, 0.72, attack=0.14, release=0.45, vib=0.16, voices=4)
        chm.put(n_["t"] + chm.jitter(0.2), I.choir_note(float(dsp.midi_hz(n_["m"] - 12)), n_["dur"] + 0.1, 0.72, rng,
                                                        vowel="a", attack=0.2, release=0.5, voices=6))
        acc.note(I.accordion_note, n_["t"], n_["m"] - 12, n_["dur"], 0.5, human=0.2, attack=0.12, swell=0.15,
                 reeds=((0.0, 1.0), (-1200.0, 0.6), (5.0, 0.5)), bright=0.7)
    for b in range(4):
        tm = "D2" if b != 1 else "A1"
        timp.put(T(b), I.timpani(hz(tm), 0.62 + 0.05 * b, rng, length=1.2))
    gc.put(T(0), I.gran_cassa(0.7, rng, f=42.0))
    # bars 5-8: the tune high - fiddle, full choir, accordion, whistle; celli an octave under
    hi = mel1[12:]
    fid.line(I.fiddle_line, sv([dict(n_, vel=0.85) for n_ in hi] + [dict(n_, vel=0.88) for n_ in mel2], 0.85, 0.15),
             vib_depth=0.26)
    wh.line(I.whistle_line, [dict(n_, m=n_["m"] + 12, vel=0.5) for n_ in hi + mel2])
    for n_ in hi + mel2:
        chm.put(n_["t"] + chm.jitter(0.2), I.choir_note(float(dsp.midi_hz(n_["m"])), n_["dur"] + 0.1, 0.78, rng,
                                                        vowel="a", attack=0.18, release=0.6, voices=6))
        st(vcm, n_["t"], n_["m"] - 12, n_["dur"] + 0.05, 0.74, attack=0.12, release=0.45, vib=0.16, voices=4)
        acc.note(I.accordion_note, n_["t"], n_["m"], n_["dur"], 0.68, human=0.2, attack=0.08,
                 reeds=((0.0, 1.0), (8.0, 0.8), (-1200.0, 0.4)))
    for b in range(4, 7):
        timp.put(T(b), I.timpani(hz("D2" if b != 6 else "A1"), 0.72, rng, length=1.2))
    # climax: bar 8, the long A on the dominant - timp roll, cymbal swell, gran cassa
    gc.put(T(7), I.gran_cassa(0.85, rng, f=44.0))
    timp.put(T(7), I.timpani(hz("A1"), 0.9, rng, length=1.4))
    cym.put(T(7), I.cymbal(0.55, rng, length=3.0))
    _roll(timp, lambda v: I.timpani(hz("A1"), v, rng, length=0.5), T(7, 3), T(8) - 0.08, 0.25, 0.75, rate=0.065)
    # cadence (g2): A7 -> D, warm and wide
    for t, d, c, b, vow in ((g2.t(0), 6 * 0.62, "A7", "A1", "a"), (g2.t(1), 7.0, "Dadd9", "D2", "o")):
        v = voice(c, n2m("D3"), n2m("A4"), n=4)
        for m in v:
            chl.put(t + chl.jitter(0.2), I.choir_note(float(dsp.midi_hz(m)), d, 0.74, rng, vowel=vow,
                                                      vowel_to="u" if c == "Dadd9" else None, attack=0.3, release=1.6,
                                                      voices=5))
            spad.put(t + spad.jitter(0.2), I.strings_note(float(dsp.midi_hz(m)), d, 0.62, rng, attack=0.35,
                                                          release=1.5, vib=0.12, voices=3))
        st(low, t, b, d, 0.7, attack=0.15, release=1.5, vib=0.06, voices=4)
        st(low, t, n2m(b) + 12, d, 0.5, attack=0.2, release=1.5, vib=0.08, voices=3)
    timp.put(g2.t(0), I.timpani(hz("A1"), 0.7, rng, length=1.2))
    timp.put(g2.t(1), I.timpani(hz("D2"), 0.62, rng, length=2.0))
    for j, m in enumerate(("D4", "F#4", "A4", "D5", "E5", "F#5", "A5", "D6", "E6", "F#6")):
        harp.note(I.harp_note, g2.t(1) + j * 0.07, n2m(m), 2.0, 0.34 + 0.02 * j, human=0.0)

    # ---- 55-70: warm coda - Gran's music box ------------------------------------
    t0 = 55.5
    for m in voice("Dmaj9", n2m("D3"), n2m("E5"), n=5):
        chl.put(t0 + chl.jitter(), I.choir_note(float(dsp.midi_hz(m)), 12.0, 0.42, rng, vowel="u", vowel_to="m",
                                                attack=2.5, release=3.0, voices=5))
        spad.put(t0 + 0.5, I.strings_note(float(dsp.midi_hz(m)), 11.5, 0.36, rng, attack=2.5, release=3.0, vib=0.1,
                                          voices=3))
    st(low, t0, "D2", 12.5, 0.42, attack=2.0, release=3.0, vib=0.04, voices=3)
    for m in voice("Dmaj7", n2m("F#3"), n2m("D5"), n=4):
        acc.note(I.accordion_note, t0 + 1.0, m, 10.0, 0.36, human=0.0, attack=2.0, swell=0.2, release=2.5,
                 reeds=((0.0, 1.0), (4.0, 0.5)), bright=0.5)
    gm = Grid(0.3, bar=6, t0=57.0)
    box = gm.notes("D6:3 C#6:1 D6:2 | A6:4 F#6:2 | G6:2 F#6:2 E6:2 | F#6:3 E6:1 D6:2 | A5:6", vel=0.62)
    M.play_notes(mb, I.music_box, sv(box, 0.62, 0.15))
    M.play_notes(cel, I.celesta, gm.notes("r:6 | r:6 | B4:2 D5:2 G5:2 | A4:3 r:3 | F#5:6", vel=0.4))
    for k, c in enumerate(("Dmaj9", "Gmaj7", "Dmaj9", "Dmaj9")):
        tones = chord_tones(c, n2m("D4"), 24)
        for j in range(6):
            harp.note(I.harp_note, 56.0 + k * 2.6 + j * 0.16, tones[j % len(tones)], 2.5, 0.26, human=0.2)
    for k, m in enumerate(("A6", "D7", "F#7", "A7")):
        glk.note(I.glock, 65.2 + k * 0.11, n2m(m), 0.6, 0.35 + 0.04 * k, human=0.0)
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ + [("ls", 120, 0.7, -1.0), ("peak", 450, 0.8, -3.5),
                                                              ("peak", 2600, 1.0, 2.0)], fade_out=3.5)
    assert out.shape[1] == ns(L), out.shape
    return out, {}


# ============================================================================
# Grand Opening (60 s, not a loop): brass-band 6/8 march, every theme
# ============================================================================

def cue_grand_opening():
    """The Grand Opening: a brass-band 6/8 march in D - accordion voiced like cornets and
    horns over an oom-pah tuba, snare and bass drum.
      0  fanfare (Saltmoss head)      | 4.3  Saltmoss Shanty (A2)    | 12.9 King Crab Shanty (fiddle)
      21.4 trio: the Lantern Waltz in G (hemiola over the march) | 30.0 all together: Saltmoss tune +
      euphonium 'haul a-WAY' counter + glock lanterns | 38.6 Saltmoss B strain tutti |
      47.1 broadened last line, fermata, button + ship's bell at 54.6 s.  60 s, no loop."""
    M = _m()
    L = 60.0
    g = Grid(60.0 / 112.0 / 3.0, bar=6)
    mx = Mix("grand_opening", L, loop=False, pre=0.5, tail=0.5,
             ir=dict(rt60=2.2, predelay=0.025, hf_ratio=0.35, er_level=0.6, seed=27))
    cor = mx.track("cornets", gain_db=-4.0, pan=-0.12, eq=I.ACC_BODY, rev=0.2)
    hrn = mx.track("horns", gain_db=-8.0, pan=-0.32, eq=I.ACC_BODY + [("hp", 160, 0.7, 0)], rev=0.18)
    tuba = mx.track("tuba", gain_db=-2.0, pan=0.05, eq=[("hp", 35, 0.7, 0), ("peak", 200, 1.0, 1.5)], rev=0.12)
    euph = mx.track("euphonium", gain_db=-6.0, pan=0.25, eq=[("hp", 80, 0.7, 0)], rev=0.2)
    fid = mx.track("fiddle", gain_db=-5.0, pan=0.2, eq=I.FIDDLE_BODY, rev=0.22)
    wh = mx.track("whistle", gain_db=-10.0, pan=-0.02, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -1.5)], rev=0.24)
    glk = mx.track("glock", gain_db=-11.0, pan=0.3, eq=[("hp", 600, 0.7, 0)], rev=0.3)
    cel = mx.track("celesta", gain_db=-8.0, pan=-0.2, eq=[("hp", 250, 0.7, 0)], rev=0.3)
    uke = mx.track("uke", gain_db=-4.0, pan=0.35, eq=I.UKE_BODY, rev=0.12)
    sn = mx.track("snare", gain_db=-11.0, pan=0.12, eq=[("hp", 120, 0.7, 0)], rev=0.1, rev2=0.2, human=0.003)
    bd = mx.track("bass_drum", gain_db=-8.0, pan=0.0, eq=[("hp", 32, 0.7, 0), ("lp", 1500, 0.7, 0)], rev=0.15,
                  human=0.003)
    cym = mx.track("cymbals", gain_db=-14.0, pan=-0.2, eq=[("hp", 2000, 0.7, 0)], rev=0.3)
    timp = mx.track("timpani", gain_db=-3.0, pan=0.1, eq=[("hp", 38, 0.7, 0)], rev=0.25, human=0.003)
    spn = mx.track("spoons", gain_db=-5.0, pan=0.45, eq=[("hp", 900, 0.7, 0)], rev=0.06, rev2=0.18)
    wb = mx.track("claws", gain_db=-6.0, pan=-0.5, rev=0.05, rev2=0.2)
    bel = mx.track("bell", gain_db=-7.0, pan=0.08, eq=[("hp", 150, 0.7, 0)], rev=0.35)
    rng = mx.rng
    hz = lambda m: float(dsp.midi_hz(m))
    brass = ((0.0, 1.0), (10.0, 0.9), (-1200.0, 0.45))
    horn_reeds = ((0.0, 1.0), (-1200.0, 0.5))

    CH_SEA_D = "D D G A7 D Bm A7 D"
    CH_TRIO = "G Bm7 C Am7/D G Cadd9 D7 G"
    form = [("fan", "D D G A7"), ("S1", M.CH_A2), ("S2", CH_SEA_D), ("trio", CH_TRIO), ("S4", M.CH_A1),
            ("S5", M.CH_B)]
    starts, allb = sections(form)
    assert len(allb) == 44
    prev = None
    sec_bar = {}
    for i, (sec, bc) in enumerate(allb):
        k = sec_bar[sec] = sec_bar.get(sec, -1) + 1
        c = bc[0]
        trio = sec == "trio"
        # oom-pah: tuba on the beats, horns on the after-beats
        r = bass_pitch(c, lo=n2m("F1"), hi=n2m("E2"), center=n2m("A1"))
        f5 = bass_pitch(c, which="fifth", lo=n2m("E1"), hi=n2m("E2"), center=r + 3)
        tv = 0.62 if trio else 0.78
        tuba.note(I.tuba_note, g.t(i, 0), r, g.e * 2.2, tv, human=0.4)
        tuba.note(I.tuba_note, g.t(i, 3), f5 if sec != "fan" else r, g.e * 2.2, tv * 0.85, human=0.4)
        if sec != "fan":
            prev = chk68(hrn, g, i, bc, 0.42 if trio else 0.52, prev=prev, lo=n2m("D4"), hi=n2m("D5"),
                         reeds=horn_reeds, bright=1.15)
        # percussion
        if not trio:
            for e, v in ((0, 0.72), (2, 0.38), (3, 0.62), (5, 0.38)):
                sn.hit(I.snare, g.t(i, e), v)
            for e, v in ((0, 0.6), (3, 0.45)):
                bd.put(g.t(i, e) + bd.jitter(), I.gran_cassa(v, rng, f=52.0))
        else:
            for e, v in ((0, 0.4), (3, 0.3)):
                bd.put(g.t(i, e) + bd.jitter(), I.gran_cassa(v, rng, f=52.0))
            strum68(uke, g, i, bc, 0.42, pattern="D..D..")
        if k == 0 and sec in ("S1", "S2", "S4", "S5"):
            cym.put(g.t(i), I.cymbal(0.6, rng, length=2.4))
        if sec == "S2":
            strum68(uke, g, i, bc, 0.5)
            spoons68(spn, g, i, 0.55, fill=(k == 7))
            if k in (3, 7):
                claws(wb, g, i, 4.0, 0.55)
        # rolls into the next section
        if k == 7 or (sec == "fan" and k == 3):
            for j in range(12):
                sn.hit(I.snare, g.t(i, 3 + j * 0.25), 0.3 + 0.04 * j, snappy=1.1)
        if sec == "fan":
            timp.put(g.t(i, 0), I.timpani(hz(n2m("D2") if c == "D" else n2m("A1")), 0.75, rng))
            timp.put(g.t(i, 3), I.timpani(hz(n2m("A1")), 0.55, rng))
        elif k in (0, 4):
            timp.put(g.t(i, 0), I.timpani(hz(n2m("D2") if parse_chord(c)[0] in (2, 7, 11) else n2m("A1")), 0.6, rng))

    fl = lambda line, b0, v=0.82, tr=0, lg=0.9: sv(g.notes(line, bar0=b0, legato=lg, vel=v, transpose=tr), spread=0.18)
    # fanfare: the Saltmoss head, cornets in octaves + whistle
    fan = fl("D5:3 C#5:1 D5:2 | A5:4 F#5:2 | G5:2 A5:2 B5:2 | A5:6", starts["fan"], 0.85)
    M.play_notes(cor, I.accordion_note, fan, reeds=brass, bright=1.3)
    M.play_notes(hrn, I.accordion_note, scale_vel(up(fan, -12), 0.7), reeds=horn_reeds)
    wh.line(I.whistle_line, scale_vel(up(fan, 12), 0.55))
    # S1: the Saltmoss Shanty as a march
    s1 = fl(M.MOTIF_A2, starts["S1"], 0.84)
    M.play_notes(cor, I.accordion_note, s1, reeds=brass, bright=1.3)
    wh.line(I.whistle_line, scale_vel(up(s1, 12), 0.45))
    M.play_notes(glk, I.glock, scale_vel(up(s1, 12), 0.45))
    # S2: the King Crab Shanty (in D) on the fiddle, cornets a third under
    s2 = fl(SEASON_A2, starts["S2"], 0.84, tr=5)
    fid.line(I.fiddle_line, s2)
    M.play_notes(cor, I.accordion_note, scale_vel(dia(s2, -2, "D"), 0.6), reeds=brass)
    # trio: the Lantern Waltz in G - glock, celesta, fiddle
    tr_ = fl(LANTERN_A2, starts["trio"], 0.72, tr=2, lg=0.95)
    M.play_notes(glk, I.glock, scale_vel(up(tr_, 12), 0.75))
    M.play_notes(cel, I.celesta, scale_vel(tr_, 0.7))
    fid.line(I.fiddle_line, scale_vel(tr_, 0.85), vib_depth=0.24)
    # S4: all together - Saltmoss tune (cornets + whistle), euphonium "haul a-WAY", glock lanterns
    s4 = fl(M.MOTIF_A1, starts["S4"], 0.84)
    M.play_notes(cor, I.accordion_note, s4, reeds=brass, bright=1.3)
    wh.line(I.whistle_line, scale_vel(up(s4, 12), 0.5))
    for j, bc in enumerate(bars_of(M.CH_A1)):
        b = starts["S4"] + j
        tones = chord_tones(bc[0], n2m("A3"), 12)[:3]
        for (e, d), m in zip(((0, 2), (2, 1), (3, 3)), tones):
            euph.note(I.tuba_note, g.t(b, e), m, g.e * d * 0.92, 0.7 if e != 2 else 0.55, human=0.3, bright=0.8)
        if j % 2 == 0:
            lt = chord_tones(bc[0], n2m("A5"), 14)
            for q in range(3):
                glk.note(I.glock, g.t(b, 2 * q), lt[q], 0.4, 0.4, human=0.3)
        fid.line(I.fiddle_line, [note(g.t(b, e), g.e * d * 0.9, m + 12, 0.42)
                                 for (e, d), m in zip(((0, 2), (2, 1), (3, 3)), tones)])
    # S5: the B strain, tutti
    s5 = fl(M.MOTIF_B, starts["S5"], 0.88)
    M.play_notes(cor, I.accordion_note, s5, reeds=brass, bright=1.35)
    fid.line(I.fiddle_line, scale_vel(dia(s5, -2, "D"), 0.62))
    wh.line(I.whistle_line, scale_vel(up(s5, 12), 0.5))
    M.play_notes(glk, I.glock, scale_vel(up(s5, 12), 0.45))

    # ---- finale: the last line broadened, fermata, button ----------------------
    t = g.t(44)
    fin = []
    for line, chord, e in (("B4:2 D5:2 G5:2", "G", 0.2), ("F#5:3 E5:1 D5:2", "D/F#", 0.23),
                           ("E5:3 D5:1 C#5:2", "A7", 0.28)):
        gf = Grid(e, bar=6, t0=t)
        nts = gf.notes(line, legato=0.95, vel=0.9)
        fin += nts
        r = bass_pitch(chord, lo=n2m("F1"), hi=n2m("E2"), center=n2m("A1"))
        tuba.note(I.tuba_note, t, r, gf.bar_s * 0.95, 0.85, human=0.0)
        for m in voice(chord, n2m("D4"), n2m("D5"), n=3):
            hrn.note(I.accordion_note, t, m, gf.bar_s * 0.95, 0.6, human=0.1, attack=0.03, reeds=horn_reeds)
        bd.put(t, I.gran_cassa(0.6, rng, f=52.0))
        sn.hit(I.snare, t, 0.6)
        timp.put(t, I.timpani(hz(bass_pitch(chord, lo=n2m("A1"), hi=n2m("G#2"), center=n2m("D2"))), 0.7, rng))
        t += gf.bar_s
    t_ferm, ferm = t, 3.0
    fin.append({"t": t_ferm, "dur": ferm - 0.12, "m": n2m("D5"), "vel": 0.92, "full": ferm, "slur": False,
                "slide": False, "cut": False})
    M.play_notes(cor, I.accordion_note, fin, reeds=brass, bright=1.35)
    wh.line(I.whistle_line, scale_vel(up(fin, 12), 0.55))
    fid.line(I.fiddle_line, [dict(n_, vel=0.6) for n_ in dia(fin, -2, "D")], vib_depth=0.28)
    for m in voice("D", n2m("A3"), n2m("F#5"), n=3) + [n2m("D3")]:
        hrn.note(I.accordion_note, t_ferm, m, ferm - 0.12, 0.62, human=0.0, attack=0.05, swell=0.5, reeds=horn_reeds)
    tuba.note(I.tuba_note, t_ferm, n2m("D2"), ferm - 0.12, 0.8, human=0.0)
    _roll(timp, lambda v: I.timpani(hz(n2m("D2")), v, rng, length=0.5), t_ferm, t_ferm + ferm - 0.15, 0.3, 0.8,
          rate=0.06)
    _roll(cym, lambda v: I.cymbal(v, rng, length=1.4), t_ferm + 0.8, t_ferm + ferm - 0.15, 0.05, 0.4, rate=0.08)
    for j in range(int((ferm - 0.2) / 0.06)):
        sn.hit(I.snare, t_ferm + j * 0.06, 0.2 + 0.4 * (j * 0.06 / ferm) ** 1.5, snappy=1.1)
    tb = t_ferm + ferm  # the button
    for m in voice("D", n2m("A3"), n2m("F#5"), n=3) + [n2m("D3"), n2m("D6")]:
        cor.note(I.accordion_note, tb, m, 0.45, 0.95, attack=0.008, human=0.0, reeds=brass, bright=1.35)
    tuba.note(I.tuba_note, tb, n2m("D2"), 0.6, 0.95, human=0.0)
    tuba.note(I.tuba_note, tb, n2m("D1") + 12, 0.6, 0.6, human=0.0)
    M.strum(uke, tb, "D", 0.8, "D", dur=1.6)
    timp.put(tb, I.timpani(hz(n2m("D2")), 1.0, rng, length=1.2))
    bd.put(tb, I.gran_cassa(1.0, rng, f=48.0))
    cym.put(tb, I.cymbal(0.95, rng, length=4.5))
    sn.hit(I.snare, tb, 0.9, human=0.0)
    for k, m in enumerate(("D6", "F#6", "A6", "D7", "F#7", "A7")):
        glk.note(I.glock, tb + 0.05 * k, n2m(m), 0.6, 0.5 + 0.05 * k, human=0.0)
    fid.line(I.fiddle_line, [note(tb, 0.4, "D6", 0.9)])
    bel.put(tb + 0.02, I.bell(hz(n2m("D5")), 0.95, dsp.rng_for("gobell1"), length=1.0))
    bel.put(tb + 0.6, I.bell(hz(n2m("D5")), 0.75, dsp.rng_for("gobell2"), length=1.0))
    bel.put(tb + 1.2, I.bell(hz(n2m("D5")), 0.6, dsp.rng_for("gobell3"), length=1.0))
    assert tb < L - 4.0, tb
    out = mx.render(target_lufs=-16.0, master_eq=MASTER_EQ, fade_out=2.2)
    assert out.shape[1] == ns(L), out.shape
    return out, {"button_s": round(tb, 3)}


# ============================================================================
# jingles
# ============================================================================

def jingle_quota():
    """Quota met: the shanty's "heave" (E A A B C#) and an A major chord with a claw clack."""
    M = _m()
    L = 2.6
    mx = M._jmix("jingle_quota", L, 1.6)
    fid = mx.track("fiddle", gain_db=-4.0, pan=0.2, eq=I.FIDDLE_BODY, rev=0.2)
    acc = mx.track("acc", gain_db=-4.0, pan=-0.2, eq=I.ACC_BODY, rev=0.2)
    uke = mx.track("uke", gain_db=-2.0, pan=0.3, eq=I.UKE_BODY, rev=0.14)
    bass = mx.track("bass", gain_db=-3.0, eq=I.BASS_BODY, rev=0.05)
    glk = mx.track("glock", gain_db=-9.0, pan=0.25, eq=[("hp", 500, 0.7, 0)], rev=0.3)
    perc = mx.track("perc", gain_db=-3.0, pan=-0.3, rev=0.05, rev2=0.2)
    bod = mx.track("bodhran", gain_db=-1.0, eq=[("hp", 45, 0.7, 0)], rev=0.08, rev2=0.15)
    g = Grid(0.105, bar=6)
    nts = g.notes("E5:2 A5:1 A5:2 B5:1", vel=0.85, legato=0.92)
    land = g.t(1)
    nts.append(note(land, 1.0, "C#6", 0.9))
    fid.line(I.fiddle_line, nts)
    M.play_notes(acc, I.accordion_note, nts, reeds=((0.0, 1.0), (8.0, 0.8), (-1200.0, 0.3)))
    for e, d in ((0, "D"), (2, "U"), (3, "D"), (5, "U")):
        M.strum(uke, g.t(0, e), "A", 0.45, d, dur=0.2)
    bod.hit(I.bodhran, 0.0, 0.6, human=0.0)
    bod.hit(I.bodhran, g.t(0, 3), 0.5, human=0.0)
    for m in voice("A", n2m("E4"), n2m("E5"), n=3):
        acc.note(I.accordion_note, land, m, 0.8, 0.75, attack=0.01, human=0.0, reeds=((0.0, 1.0), (8.0, 0.8)))
    M.strum(uke, land, "A", 0.85, "D", dur=1.2)
    bass.note(I.bass_pizz, land, n2m("A1"), 1.0, 0.95, human=0.0)
    bod.hit(I.bodhran, land, 0.85, human=0.0)
    for k, m in enumerate(("A6", "C#7", "E7")):
        glk.note(I.glock, land + 0.05 * k, n2m(m), 0.5, 0.55 + 0.05 * k, human=0.0)
    perc.hit(I.woodblock, land + 0.32, 0.6, human=0.0, f=1850.0)
    perc.hit(I.woodblock, land + 0.42, 0.5, human=0.0, f=1700.0)
    return M._jfinish(mx, L)


def jingle_season_win():
    """The King Crab Cup: "haul a-WAY, haul a-WAY" tutti into a big A major, timpani,
    cymbal, ship's bell and a glock run."""
    M = _m()
    L = 4.8
    mx = M._jmix("jingle_season_win", L, 2.2)
    fid = mx.track("fiddle", gain_db=-4.0, pan=0.2, eq=I.FIDDLE_BODY, rev=0.22)
    acc = mx.track("acc", gain_db=-4.0, pan=-0.2, eq=I.ACC_BODY, rev=0.2)
    wh = mx.track("whistle", gain_db=-8.0, pan=0.0, eq=[("hp", 300, 0.7, 0)], rev=0.22)
    uke = mx.track("uke", gain_db=-2.0, pan=0.3, eq=I.UKE_BODY, rev=0.14)
    bass = mx.track("bass", gain_db=-2.0, eq=I.BASS_BODY, rev=0.05)
    bod = mx.track("bodhran", gain_db=0.0, eq=[("hp", 45, 0.7, 0)], rev=0.1, rev2=0.15)
    timp = mx.track("timp", gain_db=-2.0, eq=[("hp", 40, 0.7, 0)], rev=0.25)
    cym = mx.track("cym", gain_db=-13.0, eq=[("hp", 2000, 0.7, 0)], rev=0.3)
    glk = mx.track("glock", gain_db=-9.0, pan=0.25, eq=[("hp", 500, 0.7, 0)], rev=0.3)
    bel = mx.track("bell", gain_db=-6.0, pan=0.1, eq=[("hp", 150, 0.7, 0)], rev=0.35)
    rng = mx.rng
    g = Grid(0.125, bar=6)
    line = "D5:2 F#5:1 A5:3 | D5:2 F#5:1 B5:3 | A5:2 C#6:1 B5:2 G#5:1"
    nts = sv(g.notes(line, vel=0.85, legato=0.93), 0.85, 0.2)
    full = ((0.0, 1.0), (8.0, 0.8), (-1200.0, 0.35))
    t = g.t(3)
    fid.line(I.fiddle_line, nts + [note(t, 1.6, "A5", 0.92)])
    M.play_notes(acc, I.accordion_note, nts, reeds=full)
    wh.line(I.whistle_line, scale_vel(up(nts, 12), 0.6) + [note(t, 1.6, "A6", 0.7)])
    for i, bc in enumerate((["D"], ["Bm"], ["A", "E7"])):
        strum68(uke, g, i, bc, 0.55)
        bass68(bass, g, i, bc, 0.8)
        M.bodhran_68(bod, g, i, 0.6, fill=(i == 2))
    M.timp_roll(timp, g, 2, 3, 6, n2m("E2"), 0.25, 0.8, rate=0.05)
    for m in voice("A", n2m("E4"), n2m("E5"), n=3) + [n2m("A3"), n2m("A5")]:
        acc.note(I.accordion_note, t, m, 1.5, 0.9, attack=0.01, human=0.0, reeds=full, swell=-0.3)
    M.strum(uke, t, "A", 0.9, "D", dur=1.8)
    bass.note(I.bass_pizz, t, n2m("A1"), 1.5, 1.0, human=0.0)
    timp.put(t, I.timpani(float(dsp.midi_hz(n2m("A1"))), 1.0, rng))
    timp.put(t, I.gran_cassa(0.7, rng, f=48.0))
    bod.hit(I.bodhran, t, 0.9, human=0.0)
    cym.put(t, I.cymbal(0.85, rng, length=2.5))
    for k, m in enumerate(("A6", "C#7", "E7", "A7", "C#8")):
        glk.note(I.glock, t + 0.05 * k, n2m(m), 0.5, 0.5 + 0.05 * k, human=0.0)
    bel.put(t + 0.02, I.bell(float(dsp.midi_hz(n2m("A4"))), 0.85, dsp.rng_for("winbell1"), length=0.7))
    bel.put(t + 0.5, I.bell(float(dsp.midi_hz(n2m("A4"))), 0.65, dsp.rng_for("winbell2"), length=0.7))
    return M._jfinish(mx, L)


def jingle_season_lose():
    """Tern's cup this time: the shanty's heave played slow and a little deflated, a minor-iv
    sigh (D minor) and a kind A major landing - next season."""
    M = _m()
    L = 4.4
    mx = M._jmix("jingle_season_lose", L, 2.0)
    acc = mx.track("acc", gain_db=-4.0, pan=-0.15, eq=I.ACC_BODY, rev=0.25)
    uke = mx.track("uke", gain_db=-2.0, pan=0.3, eq=I.UKE_BODY, rev=0.16)
    bass = mx.track("bass", gain_db=-3.0, eq=I.BASS_BODY, rev=0.06)
    cel = mx.track("celesta", gain_db=-6.0, pan=0.2, eq=[("hp", 250, 0.7, 0)], rev=0.35)
    pad = mx.track("pad", gain_db=-11.0, eq=I.ACC_BODY + [("hs", 3000, 0.7, -5)], rev=0.4)
    g = Grid(0.16, bar=6)
    line = "E5:2 A5:1 A5:2 B5:1 | C#6:4 B5:2 | A5:3 F5:3"
    nts = sv(g.notes(line, vel=0.72, legato=0.95), 0.72, 0.15)
    t = g.t(3)
    nts.append(note(t, 1.4, "E5", 0.62))
    M.play_notes(acc, I.accordion_note, nts, reeds=((0.0, 1.0), (5.0, 0.55)), bright=0.8)
    for i, c in enumerate(("A", "F#m", "Dm")):
        M.strum(uke, g.t(i, 0), c, 0.5, "D", dur=g.e * 3)
        M.strum(uke, g.t(i, 3), c, 0.38, "D", dur=g.e * 3)
        bass.note(I.bass_pizz, g.t(i), bass_pitch(c), g.e * 5, 0.7)
        for m in voice(c, n2m("D3"), n2m("C5"), n=3):
            pad.note(I.accordion_note, g.t(i), m, g.bar_s, 0.45, attack=0.15, bright=0.6, human=0.0,
                     reeds=((0.0, 1.0), (4.0, 0.5)))
    M.strum(uke, t, "A", 0.55, "D", dur=1.8)
    bass.note(I.bass_pizz, t, n2m("A1"), 1.4, 0.75, human=0.0)
    for m in voice("A", n2m("C#4"), n2m("C#5"), n=3):
        acc.note(I.accordion_note, t, m, 1.3, 0.5, attack=0.08, human=0.0, swell=-0.3, reeds=((0.0, 1.0), (5.0, 0.55)),
                 bright=0.8)
    for k, m in enumerate(("E6", "A6", "C#7")):
        cel.note(I.celesta, t + 0.25 + 0.12 * k, n2m(m), 0.5, 0.45, human=0.0)
    return M._jfinish(mx, L)


def jingle_heart():
    """A friendship heart: the Lantern Waltz's rising arpeggio on glockenspiel (A C F | A)
    with a ukulele strum and a little shimmer."""
    M = _m()
    L = 2.3
    mx = M._jmix("jingle_heart", L, 2.0)
    glk = mx.track("glock", gain_db=-4.0, pan=0.15, eq=[("hp", 500, 0.7, 0)], rev=0.32)
    cel = mx.track("celesta", gain_db=-5.0, pan=-0.15, eq=[("hp", 250, 0.7, 0)], rev=0.35)
    uke = mx.track("uke", gain_db=-2.0, pan=0.3, eq=I.UKE_BODY, rev=0.15)
    pad = mx.track("pad", gain_db=-11.0, eq=I.ACC_BODY + [("hs", 3000, 0.7, -5)], rev=0.4)
    bass = mx.track("bass", gain_db=-5.0, eq=I.BASS_BODY, rev=0.06)
    for k, (m, t) in enumerate((("A5", 0.0), ("C6", 0.12), ("F6", 0.24), ("A6", 0.4))):
        glk.note(I.glock, t, n2m(m), 0.5, 0.6 + 0.08 * k, human=0.0)
        cel.note(I.celesta, t, n2m(m) - 12, 0.5, 0.5 + 0.05 * k, human=0.0)
    M.strum(uke, 0.4, "F", 0.7, "D", dur=1.4)
    bass.note(I.bass_pizz, 0.4, n2m("F2"), 1.0, 0.7, human=0.0)
    for m in voice("Fadd9", n2m("C4"), n2m("C5"), n=4):
        pad.note(I.accordion_note, 0.35, m, 1.2, 0.45, attack=0.2, swell=0.3, bright=0.6, release=0.5, human=0.0,
                 reeds=((0.0, 1.0), (4.0, 0.5)))
    glk.put(0.55, I.shimmer(float(dsp.midi_hz(n2m("C7"))), 0.4, 0.35, mx.rng, notes=5, spread=0.045))
    return M._jfinish(mx, L)


def jingle_discovery():
    """A new place through the fog: harp glissando, the whistle's veiled Saltmoss turn
    (E D E | B) over E dorian, opening into E major, a far-off bell."""
    M = _m()
    L = 4.6
    mx = M._jmix("jingle_discovery", L, 3.0)
    harp = mx.track("harp", gain_db=-3.0, pan=-0.25, eq=I.HARP_BODY, rev=0.42)
    wh = mx.track("whistle", gain_db=-5.0, pan=0.05, eq=[("hp", 300, 0.7, 0), ("peak", 2500, 1.0, -2.0)], rev=0.45)
    strn = mx.track("strings", gain_db=-8.0, eq=I.CELLO_BODY + [("lp", 3000, 0.7, 0)], rev=0.45, width=1.0)
    glk = mx.track("glock", gain_db=-10.0, pan=0.3, eq=[("hp", 600, 0.7, 0)], rev=0.45)
    bel = mx.track("bell", gain_db=-13.0, pan=0.5, eq=[("hp", 150, 0.7, 0), ("lp", 3000, 0.7, 0)], rev=0.6)
    rng = mx.rng
    scale = ["E3", "F#3", "G3", "A3", "B3", "C#4", "D4", "E4", "F#4", "G4", "A4", "B4", "C#5", "D5", "E5", "F#5",
             "G5", "B5", "E6"]
    for k, m in enumerate(scale):
        harp.note(I.harp_note, k * 0.035, n2m(m), 1.5, 0.32 + 0.015 * k, human=0.0)
    g = Grid(0.17, bar=6, t0=0.55)
    nts = g.notes("E5:3 D5:1 E5:2 | B5:6", vel=0.75, legato=0.97)
    nts[-1]["dur"] = 1.9
    wh.line(I.whistle_line, nts, vib_depth=0.15)
    for t, c, d in ((0.0, "Em9", 1.3), (1.15, "A/E", 0.9), (1.9, "Emaj9", 2.4)):
        for m in voice(c, n2m("E3"), n2m("E5"), n=4):
            strn.put(t + strn.jitter(), I.strings_note(float(dsp.midi_hz(m)), d, 0.45, rng, attack=0.4, release=0.9,
                                                        vib=0.1, voices=3))
    for k, m in enumerate(("E5", "G#5", "B5", "D#6", "F#6")):
        harp.note(I.harp_note, 1.9 + 0.09 * k, n2m(m), 2.0, 0.38, human=0.0)
    glk.put(2.0, I.shimmer(float(dsp.midi_hz(n2m("B6"))), 0.4, 0.35, rng, notes=6, spread=0.05))
    bel.put(2.3, I.bell(float(dsp.midi_hz(n2m("E5"))), 0.5, dsp.rng_for("discbell"), length=1.2, bright=0.7))
    return M._jfinish(mx, L)


def jingle_story():
    """A story scene finished: the Lantern Waltz's closing cadence (G A Bb | C A G | F) on
    accordion and glockenspiel, waltzing ukulele, a celesta sparkle on the home chord."""
    M = _m()
    L = 3.8
    mx = M._jmix("jingle_story", L, 2.2)
    acc = mx.track("acc", gain_db=-4.0, pan=-0.2, eq=I.ACC_BODY, rev=0.25)
    glk = mx.track("glock", gain_db=-8.0, pan=0.2, eq=[("hp", 500, 0.7, 0)], rev=0.32)
    uke = mx.track("uke", gain_db=-2.0, pan=0.3, eq=I.UKE_BODY, rev=0.15)
    bass = mx.track("bass", gain_db=-3.0, eq=I.BASS_BODY, rev=0.06)
    cel = mx.track("celesta", gain_db=-6.0, pan=-0.1, eq=[("hp", 250, 0.7, 0)], rev=0.38)
    harp = mx.track("harp", gain_db=-6.0, pan=-0.3, eq=I.HARP_BODY, rev=0.4)
    g = Grid(0.17, bar=6)
    nts = sv(g.notes("G5:2 A5:2 Bb5:2 | C6:2 A5:2 G5:2", vel=0.78, legato=0.95), 0.78, 0.15)
    t = g.t(2)
    nts.append(note(t, 1.4, "F5", 0.8))
    M.play_notes(acc, I.accordion_note, nts, reeds=((0.0, 1.0), (7.0, 0.7)))
    M.play_notes(glk, I.glock, scale_vel(up(nts, 12), 0.6))
    for i, c in enumerate(("Gm7", "C7")):
        bass.note(I.bass_pizz, g.t(i), bass_pitch(c), g.e * 3, 0.7)
        M.strum_pattern(uke, g, i, c, "..D.D.", vel=0.48)
    M.strum(uke, t, "F", 0.75, "D", dur=1.6)
    bass.note(I.bass_pizz, t, n2m("F2"), 1.3, 0.85, human=0.0)
    for m in voice("Fadd9", n2m("C4"), n2m("C5"), n=4):
        acc.note(I.accordion_note, t, m, 1.2, 0.5, attack=0.06, swell=-0.3, human=0.0, reeds=((0.0, 1.0), (7.0, 0.7)))
    for k, m in enumerate(("F4", "A4", "C5", "F5", "A5", "C6")):
        harp.note(I.harp_note, t + 0.05 * k, n2m(m), 1.5, 0.35, human=0.0)
    for k, m in enumerate(("A6", "C7", "F7")):
        cel.note(I.celesta, t + 0.3 + 0.1 * k, n2m(m), 0.5, 0.45, human=0.0)
    return M._jfinish(mx, L)

CUES = {
    "season_sea": (cue_season_sea, "music", True),
    "big_blow": (cue_big_blow, "music", True),
    "lantern_night": (cue_lantern_night, "music", True),
    "fog_sea": (cue_fog_sea, "music", True),
    "ice_shelf": (cue_ice_shelf, "music", True),
    "queen": (cue_queen, "music", False),
    "grand_opening": (cue_grand_opening, "music", False),
    "jingle_quota": (jingle_quota, "jingle", False),
    "jingle_season_win": (jingle_season_win, "jingle", False),
    "jingle_season_lose": (jingle_season_lose, "jingle", False),
    "jingle_heart": (jingle_heart, "jingle", False),
    "jingle_discovery": (jingle_discovery, "jingle", False),
    "jingle_story": (jingle_story, "jingle", False),
}
