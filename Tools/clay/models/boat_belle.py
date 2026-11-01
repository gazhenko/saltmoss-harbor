"""
The Brinecliff Belle — Captain Tern's crabber (Docs/EXPANSION.md §2). Same yard, same lines as the Sally Mae (Gran
and Tern bought their hulls together), painted Brinecliff colours: navy hull, a mustard sheer stripe, a dark red
wheelhouse roof and a black crane.
"""
import boat_sally_mae as sm


def build():
    keep = {k: getattr(sm, k) for k in ("RED", "RED_DK", "CREAM", "BOTTOM", "ROOF", "TRIM", "CRANE")}
    sm.RED, sm.RED_DK, sm.CREAM, sm.BOTTOM = "#27405f", "#1b2d44", "#d9a93a", "#3a2626"
    sm.ROOF, sm.TRIM, sm.CRANE = "#7d2a26", "#7d2a26", "#2f3134"
    try:
        m = sm.build()
    finally:
        for k, v in keep.items():
            setattr(sm, k, v)
    m.name = "brinecliff_belle"
    return m


MODELS = {"boat/brinecliff_belle": build}
