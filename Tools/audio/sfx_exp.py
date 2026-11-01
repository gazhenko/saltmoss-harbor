"""Saltmoss Harbor - expansion sound effects and ambiences (pure synthesis).

Registered into sfx.ASSETS / sfx.LOUDNESS_TARGETS (see the bottom of sfx.py), so

    Tools/.venv/bin/python Tools/audio/build_all.py --only radio_on amb_festival ...

builds them exactly like the original SFX: one-shots trimmed and balanced by perceived
loudness, SFX loops seamless at -3 dBFS peak, ambiences seamless stereo at -24 LUFS.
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
import sfx_lib as L  # noqa: E402
from dsp import SR, ns, tvec, lp, hp, bp, svf, smooth_noise, colored_noise  # noqa: E402

ASSETS: dict[str, tuple] = {}

# (regex on asset name, target LUFS) - same measure as sfx.LOUDNESS_TARGETS
LOUDNESS_TARGETS = [
    (r"(radio_on|radio_off)$", -23.0),          # small device, like the UI group
    (r"(shell_pickup|chowder_slurp|lantern_whoosh)$", -22.0),
    (r"shiver$", -23.0),
    (r"chart_unroll$", -21.0),                   # a story beat: a little above page_turn
    (r"heart_pop$", -20.0),                      # reward, like item_get
    (r"flare_launch$", -16.0),
    (r"(crowd_cheer|queen_rumble)$", -17.0),
    (r"tentacle_splash$", -15.0),                # between splash_big and wave_crash_big
]


def asset(name, kind="sfx", loop=False):
    def deco(fn):
        ASSETS[name] = (fn, kind, loop, None)
        return fn
    return deco


def register(assets, targets):
    """Add the expansion assets and loudness rules to sfx.py's tables (new names only)."""
    for k, v in ASSETS.items():
        if k in assets:
            raise KeyError(f"expansion asset {k} clashes with an existing one")
        assets[k] = v
    targets.extend(LOUDNESS_TARGETS)


# ============================================================================
# voices for crowds (babble, laughter, cheering)
# ============================================================================

VOWELS = {"a": (720, 1180, 2600), "e": (500, 1850, 2600), "i": (330, 2250, 3000), "o": (480, 860, 2500),
          "u": (360, 820, 2400), "ae": (660, 1650, 2500)}
VKEYS = list(VOWELS)


def babble(rng, dur, f0=150.0, rate=1.0, bright=1.0):
    """One person chatting (unintelligible): syllables with moving formants, pitch
    contour with declination, little consonant bursts.  Mono."""
    n = ns(dur)
    t = tvec(n)
    env = np.zeros(n)
    F1 = np.zeros(n)
    F2 = np.zeros(n)
    pos = 0.02
    onsets = []
    while pos < dur - 0.1:
        sl = rng.uniform(0.08, 0.24) / rate
        a, b = ns(pos), min(n, ns(pos + sl))
        if b - a > 8:
            w = np.sin(np.pi * np.linspace(0, 1, b - a)) ** 0.7 * rng.uniform(0.55, 1.0)
            env[a:b] = np.maximum(env[a:b], w)
            v = VOWELS[VKEYS[rng.integers(len(VKEYS))]]
            F1[a:b] = v[0] * rng.uniform(0.9, 1.1)
            F2[a:b] = v[1] * rng.uniform(0.9, 1.1)
            onsets.append(a)
        pos += sl + (rng.uniform(0.15, 0.4) if rng.random() < 0.12 else rng.uniform(0.0, 0.04))
    F1[F1 == 0] = 500.0
    F2[F2 == 0] = 1500.0
    F1 = dsp.onepole_lp(F1, 25.0)
    F2 = dsp.onepole_lp(F2, 25.0)
    env = dsp.onepole_lp(env, 40.0)
    f0c = f0 * (1.1 - 0.2 * t / max(dur, 1e-3)) * (1 + 0.1 * smooth_noise(n, 3.0, rng, periodic=False))
    nh = max(4, min(28, int(3500 / f0)))
    src = L._harmonic_source(f0c, n, nh, 0.9, 0.0, rng)
    y = (svf(src, F1, 5.0, "bp") + 0.6 * svf(src, F2, 8.0, "bp") + 0.2 * svf(src, 2700.0, 6.0, "bp")) * env
    for a in onsets:
        if rng.random() < 0.6:
            k = ns(rng.uniform(0.012, 0.035))
            seg = hp(rng.standard_normal(k), rng.uniform(1800, 4500)) * np.exp(-np.arange(k) / (0.008 * SR))
            L.place(y, seg * 0.06 * bright, a)
    return y


def laugh(rng, f0=260.0, count=5, amp=1.0):
    """'ha-ha-ha-ha': breathy voiced bursts, pitch falling."""
    gap = rng.uniform(0.15, 0.2)
    dur = count * gap + 0.3
    n = ns(dur)
    out = np.zeros(n)
    for k in range(count):
        d = gap * rng.uniform(0.5, 0.65)
        m = ns(d)
        tt = tvec(m)
        fc = f0 * (1.0 - 0.05 * k) * (1 + 0.06 * np.exp(-tt / 0.03))
        src = L._harmonic_source(fc, m, max(4, min(24, int(3500 / f0))), 0.8, 0.15, rng)
        y = svf(src, 750.0, 4.0, "bp") + 0.6 * svf(src, 1250.0, 6.0, "bp")
        y += svf(rng.standard_normal(m), 1300.0, 1.5, "bp") * 0.5  # breath
        e = np.sin(np.pi * np.clip(tt / d, 0, 1)) ** 0.8 * (1 - 0.12 * k)
        L.place(out, y * e, ns(k * gap))
    return out * amp


def cheer_voice(rng, f0=180.0, dur=1.2, amp=1.0):
    """'hoo-RAY!': a rising glide from 'u' to 'e'/'i', held with vibrato, falling away."""
    n = ns(dur)
    t = tvec(n)
    rise = np.clip(t / (0.28 * dur), 0, 1)
    f0c = f0 * 2 ** ((5.0 * rise ** 0.6 - 2.5 * np.clip((t - 0.7 * dur) / (0.3 * dur), 0, 1)) / 12.0)
    f0c *= 1 + 0.012 * np.sin(2 * np.pi * rng.uniform(5, 6.5) * t) + 0.02 * smooth_noise(n, 6.0, rng, periodic=False)
    src = L._harmonic_source(f0c, n, max(4, min(26, int(4000 / f0))), 0.75, 0.1, rng)
    vto = VOWELS["e" if rng.random() < 0.6 else "i"]
    vu = VOWELS["u"]
    F1 = vu[0] + (vto[0] - vu[0]) * rise
    F2 = vu[1] + (vto[1] - vu[1]) * rise
    y = svf(src, F1, 5.0, "bp") + 0.7 * svf(src, F2, 8.0, "bp") + 0.25 * svf(src, 2800.0, 5.0, "bp")
    y += svf(rng.standard_normal(n), F2, 2.0, "bp") * 0.08
    env = dsp.env_points([(0, 0), (0.06, 0.6), (0.3 * dur, 1.0), (0.65 * dur, 0.85), (dur, 0)], n)
    return y * env * amp


def clap(rng, amp=1.0):
    n = ns(0.06)
    t = tvec(n)
    x = rng.standard_normal(n)
    y = bp(x, rng.uniform(1100, 2300), 0.9) * np.exp(-t / rng.uniform(0.006, 0.011))
    y += lp(x, 700) * np.exp(-t / 0.004) * 0.4
    return y * amp


def finger_whistle(rng, f=2700.0, dur=0.55, amp=1.0, shape="up"):
    n = ns(dur)
    t = tvec(n)
    if shape == "up":
        fc = f * 2 ** ((np.clip(t / (0.35 * dur), 0, 1) * 5 - 1) / 12.0)
    else:
        fc = f * 2 ** ((4 * np.sin(np.pi * np.clip(t / dur, 0, 1)) - 2) / 12.0)
    fc *= 1 + 0.004 * smooth_noise(n, 12.0, rng, periodic=False)
    tone = np.sin(2 * np.pi * dsp.phase_cycles(fc, n))
    breath = svf(rng.standard_normal(n), fc, 6.0, "bp") * 0.25
    env = dsp.env_points([(0, 0), (0.03, 1.0), (0.8 * dur, 0.8), (dur, 0)], n)
    return (tone + breath) * env * amp


# ============================================================================
# RADIO
# ============================================================================

SPEAKER = [("hp", 280, 0.7, 0), ("peak", 1250, 1.2, 4.0), ("peak", 2600, 2.0, 2.0), ("lp", 3600, 0.7, 0),
           ("lp", 4200, 0.7, 0)]


def _knob_click(rng, amp=1.0):
    out = np.zeros(ns(0.08))
    L.place(out, L.click(rng, 2400, 0.006, 1.0, 1.2), 0)
    L.place(out, L.wood_thump(rng, [640, 1350, 2300], [0.03, 0.02, 0.012], [1, 0.6, 0.3], click=0.4,
                              soft=0.0006, n_s=0.06) * 2.5, 0)
    L.place(out, L.click(rng, 3300, 0.004, 0.5, 1.5), ns(0.012))
    return out * amp


def _static(rng, n, crackle=40.0):
    x = rng.standard_normal(n) * 0.35
    k = int(crackle * n / SR)
    idx = rng.integers(0, n, k)
    np.add.at(x, idx, rng.uniform(-1, 1, k) * rng.random(k) ** 2 * 3.0)
    return dsp.eq(x, SPEAKER)


@asset("radio_on")
def radio_on(rng):
    """Bakelite knob click, speaker thump, static swelling in with a tuning squeal."""
    n = ns(0.75)
    t = tvec(n)
    out = np.zeros(n)
    L.place(out, _knob_click(rng), 0)
    L.place(out, L.pop(rng, 140, 60, 0.09, amp=0.6), ns(0.015))
    st = _static(rng, n)
    env = dsp.env_points([(0, 0), (0.03, 0), (0.08, 1.0), (0.2, 0.8), (0.45, 0.45), (0.75, 0)], n)
    out += st * env * 0.45
    m = ns(0.28)
    tm = tvec(m)
    fsq = 2600 * np.exp(-tm / 0.07) + 650
    sq = np.sin(2 * np.pi * dsp.phase_cycles(fsq, m)) * dsp.env_points([(0, 0), (0.02, 1), (0.2, 0.5), (0.28, 0)], m)
    L.place(out, sq * 0.12, ns(0.05))
    return out


@asset("radio_off")
def radio_off(rng):
    """Knob click; the static drops away with a falling 'bwoop' and a dying hum."""
    n = ns(0.55)
    t = tvec(n)
    out = np.zeros(n)
    L.place(out, _knob_click(rng, 0.9), 0)
    st = _static(rng, n)
    out += st * dsp.env_points([(0, 0.4), (0.03, 0.45), (0.09, 0.0), (0.55, 0)], n) * 0.45
    m = ns(0.3)
    tm = tvec(m)
    f = 120 + 800 * np.exp(-tm / 0.05)
    bw = np.sin(2 * np.pi * dsp.phase_cycles(f, m)) * np.exp(-tm / 0.07) * (1 - np.exp(-tm / 0.003))
    L.place(out, bw * 0.35, ns(0.02))
    hum = (np.sin(2 * np.pi * 100 * t) + 0.5 * np.sin(2 * np.pi * 200 * t)) * np.exp(-t / 0.12) * 0.05
    return out + hum


@asset("radio_static", loop=True)
def radio_static(rng):
    """3 s loop: speaker-band hiss with slow fading, crackles and a drifting heterodyne."""
    S = 3.0
    n = ns(S)
    t = tvec(n)
    hiss = colored_noise(n, rng, -1.0)
    fade = 0.7 + 0.3 * smooth_noise(n, 0.9, rng, periodic=True)
    x = hiss * fade * 0.22
    crk = np.zeros(n)
    for _ in range(int(S * 28)):
        a = rng.random() ** 3
        L.place(crk, L.click(rng, rng.uniform(900, 3500), rng.uniform(0.002, 0.008), a, 0.8), rng.integers(0, n),
                wrap=True)
    x = x + crk * 1.4
    het = np.sin(2 * np.pi * (3510 / S) * t + 0.4 * np.sin(2 * np.pi * (2 / S) * t))
    x = x + het * 0.025 * (0.5 + 0.5 * smooth_noise(n, 1.2, rng, periodic=True))
    hum = 0.03 * np.sin(2 * np.pi * 100.0 * t) + 0.015 * np.sin(2 * np.pi * 200.0 * t)
    x = L.cfilter(x, lambda z: dsp.eq(z, SPEAKER), 0.5)
    return x + hum


# ============================================================================
# KING CRAB SEASON
# ============================================================================

@asset("tow_creak", loop=True)
def tow_creak(rng):
    """4 s loop: the tow line under strain - rope fibres creaking on each surge (two per
    loop), the bollard groaning, the line humming and water at the bow."""
    S = 4.0
    n = ns(S)
    t = tvec(n)
    out = np.zeros(n)
    tension = 0.6 + 0.4 * np.cos(2 * np.pi * 2 * t / S - 1.2) ** 2  # two surges per loop
    for k, t0 in enumerate((0.45, 2.45)):
        cr = L.stick_slip(rng, 1.1, [(0, 40), (0.3, 95), (0.7, 70), (1.1, 30)],
                          [260, 520, 840, 1300, 1900], [0.05, 0.04, 0.03, 0.02, 0.015], [1.0, 0.7, 0.45, 0.25, 0.12],
                          jitter=0.25, roughness=0.45)
        L.place(out, cr * (1.0 if k == 0 else 0.85), ns(t0 + rng.uniform(-0.05, 0.05)), wrap=True)
        fib = L.granular(rng, 0.8, 900, 1500, 5000, [(0, 0), (0.3, 1), (0.8, 0.6), (1, 0)])
        L.place(out, fib * 0.5, ns(t0 + 0.1), wrap=True)
        gr = L.stick_slip(rng, 1.4, [(0, 14), (0.6, 26), (1.4, 12)], [95, 150, 240], [0.12, 0.09, 0.07],
                          [1.0, 0.6, 0.35], jitter=0.3, roughness=0.5)
        L.place(out, gr * 0.9, ns(t0 + 0.25), wrap=True)
    line = colored_noise(n, rng, -2.0)
    line = L.cfilter(line, lambda z: bp(z, 180, 3.0), 0.5) * tension * 0.25
    out += line
    for t0 in (1.3, 3.3):
        L.place(out, L.slosh(rng, 0.9, rng.uniform(450, 700), 0.35), ns(t0), wrap=True)
    return L.cfilter(out, lambda z: hp(z, 40), 0.5)


@asset("flare_launch")
def flare_launch(rng):
    """Hand-held rocket flare: cap strike, ignition fizz, a thump and a fiery whoosh
    climbing away, the parachute star popping high up (~2.1 s)."""
    n = ns(3.4)
    t = tvec(n)
    out = np.zeros(n)
    L.place(out, L.granular(rng, 0.09, 6000, 1200, 7000, [(0, 0.5), (0.3, 1), (1, 0)], grain=0.0002) * 1.5, 0)
    L.place(out, L.click(rng, 2800, 0.006, 0.8, 1.2), ns(0.085))
    ig = L.noise_burst(rng, ns(0.5), 0.004, 0.35, f_lo=1500)
    L.place(out, ig * 0.9, ns(0.09))
    L.place(out, L.pop(rng, 160, 70, 0.12, amp=0.9), ns(0.16))
    L.place(out, L.wood_thump(rng, [85, 140, 230], [0.15, 0.1, 0.06], [1, 0.6, 0.3], click=0.2, soft=0.004,
                              n_s=0.3) * 1.2, ns(0.16))
    m = ns(2.0)
    tm = tvec(m)
    fc = 500 + 2600 * (1 - np.exp(-tm / 0.35))
    x = colored_noise(m, rng, -1.0, periodic=False)
    roar = svf(x, fc, 1.1, "bp") + 0.5 * svf(x, fc * 2.1, 1.5, "bp")
    env = (1 - np.exp(-tm / 0.03)) * np.exp(-tm / 0.55)
    sp = L.granular(rng, 2.0, 700, 2500, 9000, [(0, 1), (0.5, 0.4), (1, 0)], grain=0.0002)
    L.place(out, (roar * env * 0.9 + sp * env * 0.8), ns(0.17))
    star = np.zeros(ns(1.0))
    L.place(star, L.pop(rng, 900, 400, 0.05, amp=1.0), 0)
    L.place(star, L.noise_burst(rng, ns(0.3), 0.002, 0.2, f_lo=1200) * 0.6, 0)
    L.place(out, lp(star, 3000) * 0.35, ns(2.1))
    return L.mono_reverb(out, rt60=1.4, wet=0.22, predelay=0.02, hf_ratio=0.4)


@asset("flare_burn", loop=True)
def flare_burn(rng):
    """3 s loop: a burning red flare - hissing fizz with sputters and spits, a soft roar."""
    S = 3.0
    n = ns(S)
    t = tvec(n)
    fizz = colored_noise(n, rng, 0.0)
    fizz = L.cfilter(fizz, lambda z: bp(hp(z, 1800), 4200, 0.6), 0.3)
    sput = np.clip(0.7 + 0.45 * smooth_noise(n, 14.0, rng, periodic=True), 0.2, 1.4)
    roar = colored_noise(n, rng, -6.0)
    roar = L.cfilter(roar, lambda z: lp(hp(z, 60), 450), 0.5) * (0.8 + 0.2 * smooth_noise(n, 4.0, rng, periodic=True))
    spits = np.zeros(n)
    for _ in range(int(S * 22)):
        a = rng.random() ** 2.5
        L.place(spits, L.click(rng, rng.uniform(1500, 6000), rng.uniform(0.002, 0.006), a, 0.9), rng.integers(0, n),
                wrap=True)
    for _ in range(5):
        L.place(spits, L.pop(rng, rng.uniform(300, 600), rng.uniform(150, 250), 0.04, amp=0.5), rng.integers(0, n),
                wrap=True)
    return fizz * sput * 0.22 + roar * 0.2 + spits * 1.3


@asset("chowder_slurp")
def chowder_slurp(rng):
    """A noisy slurp from Nell's flask, a gulp and a happy little 'ahh'."""
    n = ns(1.5)
    out = np.zeros(n)
    m = ns(0.55)
    tm = tvec(m)
    fc = 700 * (2400 / 700) ** (tm / 0.55)
    x = rng.standard_normal(m)
    am = np.clip(0.6 + 0.8 * smooth_noise(m, 45.0, rng, periodic=False), 0, None)
    sl = svf(x * am, fc, 3.0, "bp") * dsp.env_points([(0, 0), (0.05, 0.7), (0.35, 1.0), (0.5, 0.6), (0.55, 0)], m)
    L.place(out, sl * 0.8, 0)
    for _ in range(9):
        L.place(out, L.bubble(rng, rng.uniform(500, 1400), rng.uniform(0.015, 0.035), 1.6, rng.uniform(0.15, 0.4)),
                ns(rng.uniform(0.05, 0.5)))
    g = ns(0.18)
    tg = tvec(g)
    gulp = np.sin(2 * np.pi * dsp.phase_cycles(110 + 140 * np.exp(-tg / 0.03), g)) * np.exp(-tg / 0.05) * \
        (1 - np.exp(-tg / 0.003))
    gulp += lp(rng.standard_normal(g), 300) * np.exp(-tg / 0.02) * 0.4
    L.place(out, gulp * 1.0, ns(0.68))
    a = ns(0.4)
    ta = tvec(a)
    f0 = 260 * (1 - 0.15 * ta / 0.4)
    src = L._harmonic_source(f0, a, 12, 0.9, 0.0, rng)
    ah = svf(src, 750.0, 4.0, "bp") + 0.5 * svf(src, 1200.0, 6.0, "bp") + \
        svf(rng.standard_normal(a), 1100.0, 1.2, "bp") * 0.6
    ah *= dsp.env_points([(0, 0), (0.04, 0.8), (0.15, 0.6), (0.4, 0)], a)
    L.place(out, ah * 0.45, ns(0.95))
    return out


@asset("crowd_cheer")
def crowd_cheer(rng):
    """The pier crowd cheers: 'hooray!' from many voices, applause, two whistles."""
    n = ns(3.8)
    out = np.zeros(n)
    for k in range(26):
        f0 = rng.choice([rng.uniform(105, 150), rng.uniform(180, 260), rng.uniform(280, 360)])
        d = rng.uniform(0.9, 1.6)
        v = cheer_voice(rng, f0, d, rng.uniform(0.4, 1.0))
        v = lp(v, rng.uniform(2500, 5000))
        L.place(out, v, ns(rng.uniform(0.0, 0.25) + (0.0 if k < 20 else rng.uniform(0.4, 1.2))))
    for _ in range(4):
        L.place(out, laugh(rng, rng.uniform(220, 330), int(rng.integers(3, 6)), 0.5), ns(rng.uniform(1.0, 2.2)))
    tt = 0.15
    while tt < 3.6:
        dens = 160 * math.exp(-max(0.0, tt - 1.2) / 1.0) + 8
        L.place(out, clap(rng, rng.uniform(0.3, 0.9) * min(1.0, 0.3 + tt * 2)), ns(tt))
        tt += rng.exponential(1.0 / dens)
    L.place(out, finger_whistle(rng, 2700, 0.55, 0.35, "up"), ns(0.3))
    L.place(out, finger_whistle(rng, 3100, 0.5, 0.25, "arch"), ns(1.0))
    out *= dsp.env_points([(0, 1), (2.4, 1), (3.8, 0.0)], n)
    return L.mono_reverb(out, rt60=1.1, wet=0.25, predelay=0.02, hf_ratio=0.4)


# ============================================================================
# NEIGHBOURS
# ============================================================================

@asset("lantern_whoosh")
def lantern_whoosh(rng):
    """A paper lantern let go: candle catches ('fwump'), the paper rustles and lifts away
    on a soft rising breath of air."""
    n = ns(2.0)
    t = tvec(n)
    out = np.zeros(n)
    k = ns(0.5)
    tk = tvec(k)
    fw = lp(rng.standard_normal(k), 650) * (1 - np.exp(-tk / 0.03)) * np.exp(-tk / 0.12)
    fw += svf(rng.standard_normal(k), 1400 * np.exp(-tk / 0.15) + 300, 1.0, "bp") * np.exp(-tk / 0.1) * 0.4
    L.place(out, fw * 1.0, 0)
    rs = L.granular(rng, 0.45, 1600, 2000, 8000, [(0, 0.4), (0.3, 1.0), (1, 0)], grain=0.0003)
    L.place(out, rs * 0.7, ns(0.05))
    w = L.whoosh(rng, 1.5, [(0, 320), (0.6, 900), (1, 1300)], [(0, 0), (0.35, 1), (1, 0)], q=0.8)
    w *= 1 + 0.25 * np.sin(2 * np.pi * 9.0 * tvec(w.size))
    L.place(out, w * 0.6, ns(0.25))
    return L.mono_reverb(out, rt60=1.2, wet=0.2, hf_ratio=0.4)


@asset("shell_pickup")
def shell_pickup(rng):
    """A shell lifted out of the sand: a little scrape, two porcelain clinks, sand trickling off."""
    n = ns(0.8)
    out = np.zeros(n)
    L.place(out, L.granular(rng, 0.16, 5000, 1500, 7500, [(0, 0), (0.2, 1), (1, 0)], grain=0.00025) * 1.2, 0)
    for j, (dt, a) in enumerate(((0.12, 1.0), (0.17, 0.55))):
        f = rng.uniform(2300, 2700) * (1.0 if j == 0 else 1.18)
        hit = L.modal_bank(L.impulses(ns(0.3), [0], [1]), [f, f * 1.62, f * 2.55, f * 3.3],
                           [1.0, 0.55, 0.3, 0.15], [0.09, 0.06, 0.045, 0.03])
        hit[:ns(0.002)] += hp(rng.standard_normal(ns(0.002)), 4000) * 0.4
        L.place(out, hit * a, ns(dt))
    tt = 0.2
    while tt < 0.6:
        L.place(out, L.click(rng, rng.uniform(3000, 7000), 0.003, rng.uniform(0.05, 0.2) * (1 - tt), 1.4), ns(tt))
        tt += rng.exponential(0.018)
    return L.mono_reverb(out, rt60=0.4, wet=0.08)


@asset("heart_pop")
def heart_pop(rng):
    """A friendship heart pops up: a soft clay pop and two warm bell notes rising (C - F)."""
    n = ns(1.4)
    out = np.zeros(n)
    m = ns(0.09)
    tm = tvec(m)
    f = 260 + 460 * (1 - np.exp(-tm / 0.02))
    L.place(out, L.glide_sine(f, (1 - np.exp(-tm / 0.002)) * np.exp(-tm / 0.03)) * 0.9, 0)
    L.place(out, L.squelch(rng, 0.06, 1000, 0.3), 0)
    for k, (mn, t0) in enumerate(((84, 0.06), (89, 0.16))):  # C6, F6
        fq = float(dsp.midi_hz(mn))
        L.place(out, I.celesta(fq, 0.5, 0.7 + 0.1 * k, rng), ns(t0))
        L.place(out, 0.5 * I.glock(fq, 0.4, 0.55, rng), ns(t0))
    L.place(out, I.shimmer(float(dsp.midi_hz(96)), 0.4, 0.25, rng, notes=4, spread=0.04) * 0.5, ns(0.24))
    return L.mono_reverb(out, rt60=1.0, wet=0.18, hf_ratio=0.6)


def _pier_crowd(rng, n, voices=110):
    """Loopable murmur: many short utterances placed around the loop (wrapping)."""
    out = np.zeros((2, n))
    S = n / SR
    for _ in range(voices):
        f0 = rng.choice([rng.uniform(95, 140), rng.uniform(170, 250), rng.uniform(260, 330)])
        d = rng.uniform(1.2, 4.5)
        y = babble(rng, d, f0, rate=rng.uniform(0.85, 1.2))
        y = lp(y, rng.uniform(1800, 3600)) * rng.uniform(0.25, 1.0)
        L.place(out, dsp.pan(y, rng.uniform(-0.85, 0.85)), ns(rng.uniform(0, S)), wrap=True)
    return out


@asset("amb_festival", kind="ambience", loop=True)
def amb_festival(rng):
    """30 s: Lantern Night on the pier - a cosy murmuring crowd, laughter here and there,
    mugs clinking, the fish fry sizzling, water lapping under the boards."""
    S = 30.0
    n = ns(S)
    crowd = _pier_crowd(rng, n, 120)
    ev = np.zeros((2, n))
    for t0 in np.sort(rng.uniform(0, S, 9)):
        lg = laugh(rng, rng.uniform(200, 340), int(rng.integers(3, 7)), rng.uniform(0.5, 1.0))
        L.place(ev, dsp.pan(lp(lg, rng.uniform(2500, 4500)), rng.uniform(-0.8, 0.8)), ns(t0), wrap=True)
    for t0 in np.sort(rng.uniform(0, S, 8)):  # mugs and bowls
        f = rng.uniform(1900, 3200)
        c = L.modal_bank(L.impulses(ns(0.5), [0], [1]), [f, f * 2.3, f * 3.9], [1.0, 0.5, 0.2], [0.25, 0.15, 0.08])
        if rng.random() < 0.6:
            L.place(c, L.modal_bank(L.impulses(ns(0.5), [0], [1]), [f * 1.07, f * 2.5], [0.8, 0.4], [0.22, 0.12]),
                    ns(rng.uniform(0.01, 0.03)))
        L.place(ev, dsp.pan(c * rng.uniform(0.08, 0.18), rng.uniform(-0.7, 0.7)), ns(t0), wrap=True)
    sizzle = colored_noise(n, rng, 0.0)
    sizzle = L.cfilter(sizzle, lambda z: bp(hp(z, 2500), 5500, 0.7), 0.3)
    sizzle *= np.clip(0.7 + 0.3 * smooth_noise(n, 3.0, rng, periodic=True), 0.3, 1.2)
    pops = np.zeros(n)
    for _ in range(int(S * 30)):
        L.place(pops, L.click(rng, rng.uniform(2500, 7000), 0.003, rng.random() ** 2, 1.0), rng.integers(0, n),
                wrap=True)
    fry = dsp.pan(sizzle * 0.04 + pops * 0.12, 0.6)
    water = L.water_bed(n, rng, cut=500, swell_rate=0.1, depth=0.6) * 0.18
    laps = np.zeros((2, n))
    for t0 in rng.uniform(0, S, 14):
        L.place(laps, dsp.pan(L.lap_event(rng, rng.uniform(0.2, 0.5)), rng.uniform(-0.5, 0.5)), ns(t0), wrap=True)
    laps = dsp.circular(laps, lambda z: lp(z, 1800), 0.5)
    x = crowd * 0.5 + ev * 0.5 + fry + water + laps * 0.4
    return L.loop_reverb(x, rt60=0.9, wet=0.22, hf_ratio=0.45)


# ============================================================================
# BEYOND THE FOG
# ============================================================================

@asset("amb_ice", kind="ambience", loop=True)
def amb_ice(rng):
    """30 s: the Ice Shelf - cold wind whistling over the cliff, spindrift hiss, the ice
    groaning and cracking far off, tinkling crystals, slush lapping at the floe edge."""
    S = 30.0
    n = ns(S)
    w = L.wind(n, rng, center=850, q=0.55, gust=0.85, gust_rate=0.11, whistle=0.22, whistle_f=1350, low=0.35) * 0.45
    g = smooth_noise(n, 0.11, rng, periodic=True)
    drift = np.stack([colored_noise(n, rng, 0.0) for _ in range(2)])
    drift = dsp.circular(drift, lambda z: bp(hp(z, 4000), 7500, 0.7), 0.3) * np.clip(0.4 + 0.6 * g, 0.05, 1.2) * 0.05
    ev = np.zeros((2, n))
    for t0 in (3.5, 13.0, 22.5):  # deep groans of the shelf
        d = rng.uniform(1.6, 2.6)
        gr = L.stick_slip(rng, d, [(0, 9), (0.4 * d, 22), (0.8 * d, 14), (d, 6)], [70, 115, 190, 310],
                          [0.25, 0.18, 0.12, 0.08], [1.0, 0.7, 0.4, 0.2], jitter=0.35, roughness=0.5)
        L.place(ev, dsp.pan(gr * 0.9, rng.uniform(-0.6, 0.6)), ns(t0 + rng.uniform(-1, 1)), wrap=True)
    for t0 in (8.0, 18.5, 26.5):  # far-off cracks: dispersive 'pew'
        c = np.zeros(ns(1.0))
        L.place(c, L.chirp_down(rng, 6500, 200, 0.5, tau=0.03, amp=0.7, decay=0.14), 0)
        L.place(c, L.chirp_down(rng, 5000, 180, 0.4, tau=0.035, amp=0.35, decay=0.1), ns(0.07))
        L.place(c, L.pop(rng, 90, 55, 0.35, amp=0.4), 0)
        L.place(ev, dsp.pan(lp(c, 4000) * 0.45, rng.uniform(-0.8, 0.8)), ns(t0 + rng.uniform(-1, 1)), wrap=True)
    for t0 in rng.uniform(0, S, 16):  # ice crystals tinkling
        f = rng.uniform(3200, 7200)
        tk = L.modal_bank(L.impulses(ns(0.4), [0], [1]), [f, f * 2.7], [1.0, 0.3], [rng.uniform(0.15, 0.35), 0.1])
        L.place(ev, dsp.pan(tk * rng.uniform(0.02, 0.06), rng.uniform(-0.9, 0.9)), ns(t0), wrap=True)
    slush = L.water_bed(n, rng, cut=420, swell_rate=0.09, depth=0.7) * 0.14
    laps = np.zeros((2, n))
    for t0 in rng.uniform(0, S, 8):
        L.place(laps, dsp.pan(L.lap_event(rng, rng.uniform(0.15, 0.35)), rng.uniform(-0.4, 0.4)), ns(t0), wrap=True)
    laps = dsp.circular(laps, lambda z: lp(z, 1500), 0.5)
    ev = L.loop_reverb(ev, rt60=2.2, wet=0.4, hf_ratio=0.5)
    return w + drift + ev + slush + laps * 0.35


@asset("shiver")
def shiver(rng):
    """Pip shivers: a shaky in-breath, a trembling 'brrrr' (lip trill) and chattering beak."""
    n = ns(1.5)
    out = np.zeros(n)
    k = ns(0.3)
    tk = tvec(k)
    br = svf(rng.standard_normal(k), 1600 + 600 * tk / 0.3, 1.2, "bp") * \
        dsp.env_points([(0, 0), (0.12, 1.0), (0.2, 0.4), (0.24, 0.9), (0.3, 0)], k)
    L.place(out, br * 0.25, 0)
    m = ns(0.95)
    tm = tvec(m)
    f0 = 235 * 2 ** ((0.7 * np.sin(2 * np.pi * 9.0 * tm) + 0.25 * smooth_noise(m, 10.0, rng, periodic=False)) / 12.0)
    src = L._harmonic_source(f0, m, 14, 0.9, 0.2, rng)
    trill = np.clip(0.15 + 0.85 * (0.5 + 0.5 * np.sin(2 * np.pi * 27.0 * tm)) ** 2, 0, 1)
    y = (svf(src, 380.0, 4.0, "bp") + 0.5 * svf(src, 800.0, 5.0, "bp")) * trill
    y += svf(rng.standard_normal(m), 600.0, 1.5, "bp") * trill * 0.2
    y *= dsp.env_points([(0, 0), (0.08, 1.0), (0.6, 0.85), (0.95, 0)], m)
    L.place(out, y * 0.6, ns(0.3))
    tt = 0.35
    while tt < 1.3:
        f = rng.uniform(2600, 3600)
        c = L.modal_bank(L.impulses(ns(0.05), [0], [1]), [f, f * 1.7], [1.0, 0.4], [0.02, 0.012])
        L.place(out, c * rng.uniform(0.35, 0.7), ns(tt))
        tt += 1.0 / rng.uniform(13, 17)
    return out


@asset("chart_unroll")
def chart_unroll(rng):
    """Gran's chart: the twine slips its knot, the old paper crackles open and flaps flat."""
    n = ns(2.1)
    t = tvec(n)
    out = np.zeros(n)
    tw = L.granular(rng, 0.28, 900, 400, 2500, [(0, 0), (0.3, 1), (0.8, 0.8), (1, 0)], grain=0.0005)
    L.place(out, tw * 0.9, 0)
    L.place(out, L.click(rng, 1800, 0.01, 0.6, 1.0), ns(0.3))
    m = ns(0.95)
    tm = tvec(m)
    rate = 6 + 10 * np.sin(np.pi * np.clip(tm / 0.95, 0, 1))
    stut = 0.5 + 0.5 * np.sin(2 * np.pi * dsp.phase_cycles(rate, m)) ** 2
    cr = L.granular(rng, 0.95, 3200, 1800, 9000, [(0, 0.2), (0.2, 1.0), (0.7, 0.8), (1, 0.1)], grain=0.00022)
    body = svf(rng.standard_normal(m), 900 + 600 * stut, 0.9, "bp") * 0.25
    L.place(out, (cr * 1.3 + body) * stut, ns(0.35))
    k = ns(0.12)
    flap = lp(rng.standard_normal(k), 380) * (1 - np.exp(-tvec(k) / 0.004)) * np.exp(-tvec(k) / 0.03)
    L.place(out, flap * 1.2, ns(1.32))
    L.place(out, L.whoosh(rng, 0.2, [(0, 600), (1, 1500)], [(0, 0), (0.5, 1), (1, 0)], q=0.7) * 0.4, ns(1.2))
    L.place(out, L.wood_thump(rng, [180, 320, 560], [0.06, 0.04, 0.03], [1, 0.5, 0.25], click=0.1, soft=0.002,
                              n_s=0.2) * 0.5, ns(1.34))
    L.place(out, L.granular(rng, 0.35, 700, 2000, 8000, [(0, 1), (1, 0)], grain=0.0002) * 0.5, ns(1.36))
    return L.mono_reverb(out, rt60=0.5, wet=0.1)


@asset("tentacle_splash")
def tentacle_splash(rng):
    """A giant arm lifts streaming from the sea and slaps down: water sheeting off, a huge
    wet slap, a plume and a long rain of spray, sucker squelches, glugging bubbles."""
    n = ns(4.2)
    t = tvec(n)
    out = np.zeros(n)
    k = ns(0.75)
    tk = tvec(k)
    pour = svf(rng.standard_normal(k), 900 + 700 * np.sin(np.pi * tk / 0.75), 0.8, "bp")
    pour *= dsp.env_points([(0, 0), (0.25, 0.6), (0.6, 1.0), (0.75, 0.3)], k)
    L.place(out, pour * 0.45, 0)
    L.place(out, L.droplets(rng, k, 25, 0.1, 0.6, 600, 2200, 0.15), 0)
    i0 = ns(0.72)
    slap = L.wood_thump(rng, [48, 74, 118, 190, 300], [0.35, 0.25, 0.16, 0.1, 0.06], [1.0, 0.7, 0.45, 0.25, 0.12],
                        click=0.05, soft=0.008, n_s=0.9)
    L.place(out, slap * 2.2, i0)
    m = ns(0.06)
    L.place(out, lp(rng.standard_normal(m), 3500) * np.exp(-tvec(m) / 0.012) * 1.4, i0)
    L.place(out, L.splash(rng, 2.0, bright=1.1) * 1.1, i0)
    L.place(out, L.wave_crash(rng, 0.8)[ns(0.55):] * 0.6, i0)
    for j in range(4):
        L.place(out, L.squelch(rng, rng.uniform(0.05, 0.09), rng.uniform(500, 900), 0.5), i0 + ns(0.25 + 0.13 * j))
        L.place(out, L.pop(rng, rng.uniform(250, 400), rng.uniform(120, 180), 0.05, amp=0.35), i0 + ns(0.27 + 0.13 * j))
    for j in range(10):
        L.place(out, L.bubble(rng, rng.uniform(90, 260), rng.uniform(0.08, 0.16), 1.6, 0.3 * (1 - j / 11)),
                i0 + ns(0.6 + 0.2 * j + rng.uniform(0, 0.08)))
    out *= np.exp(-np.maximum(t - 3.4, 0) / 0.3)
    return L.mono_reverb(out, rt60=1.5, wet=0.18, hf_ratio=0.4)


@asset("queen_rumble")
def queen_rumble(rng):
    """The Queen of the Grey Sea speaks without words: a deep, kind, whale-like moan over a
    sub swell, the sea heaving around her and big slow bubbles."""
    dur = 5.5
    n = ns(dur)
    t = tvec(n)
    f0 = dsp.env_points([(0, 46), (1.2, 52), (2.6, 49), (3.6, 55), (5.5, 41)], n)
    f0 *= 1 + 0.006 * smooth_noise(n, 3.0, rng, periodic=False)
    src = L._harmonic_source(f0, n, 40, 0.75, 0.15, rng)
    F1 = dsp.env_points([(0, 200), (1.5, 260), (3.0, 220), (4.0, 300), (5.5, 190)], n)
    moan = svf(src, F1, 3.0, "bp") + 0.6 * svf(src, F1 * 2.2, 4.0, "bp") + 0.15 * svf(src, 900.0, 3.0, "bp")
    moan *= dsp.env_points([(0, 0), (0.8, 0.7), (2.0, 1.0), (3.2, 0.8), (4.0, 0.95), (5.5, 0)], n)
    sub = np.sin(2 * np.pi * dsp.phase_cycles(f0 * 0.5, n)) * dsp.env_points([(0, 0), (1.5, 1), (4.5, 0.8), (5.5, 0)], n)
    wash = svf(colored_noise(n, rng, -5.0, periodic=False), 260 + 200 * np.sin(np.pi * t / dur), 0.7, "lp")
    wash *= dsp.env_points([(0, 0), (1.0, 0.6), (3.0, 1.0), (5.5, 0)], n)
    out = moan * 1.0 + sub * 0.25 + wash * 0.5
    for j in range(9):
        L.place(out, L.bubble(rng, rng.uniform(70, 160), rng.uniform(0.12, 0.25), 1.5, rng.uniform(0.2, 0.4)),
                ns(2.4 + j * 0.3 + rng.uniform(0, 0.15)))
    out = lp(hp(out, 28), 2500)
    return L.mono_reverb(out, rt60=2.4, wet=0.28, predelay=0.03, hf_ratio=0.3)
