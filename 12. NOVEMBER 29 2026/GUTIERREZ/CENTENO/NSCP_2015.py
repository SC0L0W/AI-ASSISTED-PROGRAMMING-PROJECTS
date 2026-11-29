"""
NSCP 2015 (7th Ed., Vol. 1) - Interactive Design Guide  [Professional edition]
Run:  python nscp2015_guide.py      (Python 3.8+, tkinter only - no installs)

A STUDY / QUICK-REFERENCE AID. It paraphrases and simplifies the code.
Always verify clause numbers, tables and values against your official copy
of NSCP 2015 (ASEP) before using them in any design.
Chapter numbering/titles are in the CHAPTERS list - edit to match your copy.
"""
import tkinter as tk
from tkinter import ttk
import math, json, os

STORE = os.path.join(os.path.expanduser("~"), ".nscp2015_guide.json")
def _load():
    try:
        with open(STORE, encoding="utf-8") as f: d = json.load(f)
        d.setdefault("notes", {}); d.setdefault("marks", []); return d
    except Exception: return {"notes": {}, "marks": []}
DB = _load()
def save_db():
    try:
        with open(STORE, "w", encoding="utf-8") as f: json.dump(DB, f, indent=1)
    except Exception: pass

NAVY, ACC, INK = "#1b2a41", "#e67e22", "#222222"
RED, BLUE, GRN, GREY = "#c0392b", "#2471a3", "#1e8449", "#d5dbdb"
PAL = ["#aed6f1", "#a9dfbf", "#f9e79f", "#f5cba7", "#d2b4de", "#a3e4d7"]

# ----------------------------------------------------------------- helpers
def arrow(c, x1, y1, x2, y2, col=RED, wd=2):
    c.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill=col, width=wd, arrowshape=(10, 12, 4))

def txt(c, x, y, s, col=INK, sz=10, anchor="center", bold=False):
    c.create_text(x, y, text=s, fill=col, anchor=anchor,
                  font=("Segoe UI", sz, "bold" if bold else "normal"))

def rect(c, x1, y1, x2, y2, fill="", out=INK, wd=2):
    c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=out, width=wd)

def ground(c, x1, x2, y):
    c.create_line(x1, y, x2, y, width=3, fill="#5d4037")
    for x in range(int(x1), int(x2), 12):
        c.create_line(x, y, x - 8, y + 10, fill="#8d6e63")

def tri(c, x, y, s=12):
    c.create_polygon(x, y, x - s, y + s * 1.4, x + s, y + s * 1.4, fill="#7f8c8d", outline=INK)

# ---------------------------------------------------------------- diagrams
def d_process(c, w, h):
    steps = ["1  Define occupancy, site & materials", "2  Compute loads  (Ch. 2-4)",
             "3  Combine loads  (LRFD / ASD)", "4  Analyze the structure",
             "5  Design members & connections  (Ch. 5-8)", "6  Check drift, deflection & foundation"]
    n = len(steps); bh = h / (n * 1.7); gap = (h - n * bh) / (n + 1)
    for i, s in enumerate(steps):
        y = gap + i * (bh + gap)
        rect(c, w * .1, y, w * .9, y + bh, fill=PAL[i % 6])
        txt(c, w / 2, y + bh / 2, s, sz=11, bold=True)
        if i < n - 1: arrow(c, w / 2, y + bh, w / 2, y + bh + gap, INK)

def d_lrfd(c, w, h):
    txt(c, w / 2, 28, "Capacity must always exceed demand", sz=13, bold=True)
    for i, (t, a, b) in enumerate([("LRFD:   Σ γᵢQᵢ  ≤  φ Rn", .55, .82), ("ASD:   Σ Qᵢ  ≤  Rn / Ω", .5, .78)]):
        y = h * (.18 + i * .4)
        txt(c, w / 2, y, t, sz=13, bold=True)
        rect(c, w * .1, y + 25, w * .1 + w * .8 * a, y + 60, fill="#f5b7b1")
        txt(c, w * .1 + 8, y + 42, "Demand (factored loads)", anchor="w")
        rect(c, w * .1, y + 72, w * .1 + w * .8 * b, y + 107, fill="#abebc6")
        txt(c, w * .1 + 8, y + 89, "Capacity (reduced strength)", anchor="w")

def d_loadpath(c, w, h):
    x1, x2 = w * .3, w * .7; ys = [h * .2, h * .45, h * .7]
    for x in (x1, x2): c.create_line(x, ys[0], x, ys[2], width=6, fill="#7f8c8d")
    for y in ys[:2]:
        c.create_line(x1 - 20, y, x2 + 20, y, width=8, fill="#34495e")
    for k in range(5):
        x = x1 + (x2 - x1) * k / 4
        arrow(c, x, ys[0] - 45, x, ys[0] - 10, BLUE)
        arrow(c, x, ys[1] - 40, x, ys[1] - 10, BLUE, 1)
    txt(c, w * .5, ys[0] - 58, "D + L  (gravity)", BLUE, 11, bold=True)
    for y in ys[:2]: arrow(c, w * .04, y, x1 - 28, y, RED, 3)
    txt(c, w * .1, ys[0] - 16, "W / E", RED, 11, bold=True)
    for x in (x1, x2): rect(c, x - 22, ys[2], x + 22, ys[2] + 18, fill=GREY)
    ground(c, w * .1, w * .9, ys[2] + 18)
    txt(c, w / 2, h * .93, "Load path:  slab → beam → column → footing → soil", sz=11, bold=True)

def d_combos(c, w, h):
    rows = [("1.4D", 1.4, "", 0), ("1.2D + 1.6L + 0.5Lr", 1.2, "L", 1.6), ("1.2D + 1.0W + f₁L", 1.2, "W", 1.0),
            ("1.2D + 1.0E + f₁L", 1.2, "E", 1.0), ("0.9D + 1.0W (or E)", .9, "W/E", 1.0)]
    txt(c, w / 2, 20, "LRFD factors (blue = Dead, red = other load)", sz=11, bold=True)
    sc = w * .3
    for i, (n, d, o, ov) in enumerate(rows):
        y = 50 + i * (h - 70) / 5
        txt(c, w * .04, y, n, sz=10, bold=True, anchor="w")
        rect(c, w * .04, y + 12, w * .04 + d * sc, y + 28, fill=BLUE, out=BLUE)
        txt(c, w * .04 + d * sc + 6, y + 20, f"{d}D", anchor="w", sz=9)
        if ov:
            rect(c, w * .04, y + 30, w * .04 + ov * sc, y + 46, fill=RED, out=RED)
            txt(c, w * .04 + ov * sc + 6, y + 38, f"{ov}{o}", anchor="w", sz=9)

def d_soil(c, w, h):
    rows = [("SA", "Hard rock", "Vs > 1500 m/s", "#7f8c8d"), ("SB", "Rock", "760 – 1500 m/s", "#95a5a6"),
            ("SC", "Very dense soil / soft rock", "360 – 760 m/s", "#d7bde2"), ("SD", "Stiff soil (default)", "180 – 360 m/s", "#f9e79f"),
            ("SE", "Soft soil", "< 180 m/s", "#f5b7b1"), ("SF", "Special study required", "liquefiable / peat", "#e74c3c")]
    txt(c, w / 2, 20, "Soil Profile Types  (shear-wave velocity, Vs)", sz=12, bold=True)
    bh = (h - 60) / 6
    for i, (a, b, v, col) in enumerate(rows):
        y = 40 + i * bh
        rect(c, w * .06, y, w * .94, y + bh - 4, fill=col)
        txt(c, w * .12, y + bh / 2, a, sz=14, bold=True)
        txt(c, w * .22, y + bh / 2, b, anchor="w", sz=10, bold=True)
        txt(c, w * .9, y + bh / 2, v, anchor="e", sz=10)
    txt(c, w / 2, h - 8, "↑ firmer / smaller amplification        softer / larger amplification ↓", sz=9)

def d_occ(c, w, h):
    rows = [("I  Essential (hospitals, fire stn)", 1.5), ("II  Hazardous", 1.25), ("III  Special occupancy", 1.0), ("IV  Standard (houses, offices)", 1.0)]
    txt(c, w / 2, 22, "Seismic importance factor  I  (verify in your copy)", sz=12, bold=True)
    for i, (n, v) in enumerate(rows):
        y = 60 + i * (h - 90) / 4
        txt(c, w * .05, y, n, anchor="w", bold=True)
        rect(c, w * .05, y + 14, w * .05 + v * w * .5, y + 44, fill=PAL[i], out=INK)
        txt(c, w * .05 + v * w * .5 + 8, y + 29, f"I = {v}", anchor="w", bold=True)

def d_spectrum(c, w, h):
    L, R, T, B = w * .12, w * .92, h * .12, h * .8
    xs = lambda t: L + (R - L) * t / 3.0
    ys = lambda s: B - (B - T) * s / 2.8
    c.create_line(L, B, R, B, width=2); c.create_line(L, B, L, T, width=2)
    Ts, To = .6, .12; pts = []
    for k in range(0, 301, 3):
        t = k / 100
        s = 1 + 1.5 * t / To if t < To else (2.5 if t <= Ts else 1.5 / t)
        pts += [xs(t), ys(s)]
    c.create_line(*pts, fill=RED, width=3, smooth=False)
    for s, l in ((1, "Ca"), (2.5, "2.5 Ca")): txt(c, L - 6, ys(s), l, anchor="e", bold=True)
    for t, l in ((To, "To"), (Ts, "Ts"), (3, "T (s)")): txt(c, xs(t), B + 16, l, bold=True)
    txt(c, xs(1.5), ys(1.5 / 1.5) - 18, "Sa = Cv / T", RED, 11, bold=True)
    txt(c, xs(.35), ys(2.5) - 14, "plateau 2.5 Ca", RED, 10)
    txt(c, w / 2, 18, "Design response spectrum (UBC-97 style, NSCP Sec. 208)", sz=11, bold=True)
    txt(c, w / 2, h - 18, "Ts = Cv / (2.5 Ca)     To = 0.2 Ts     Longer T → lower seismic force", sz=10)

def d_baseshear(c, w, h):
    x1, x2 = w * .4, w * .62; n = 4; y0, y1 = h * .15, h * .78; fh = (y1 - y0) / n
    for x in (x1, x2): c.create_line(x, y0, x, y1, width=6, fill="#7f8c8d")
    for i in range(n + 1): c.create_line(x1 - 10, y0 + i * fh, x2 + 10, y0 + i * fh, width=6, fill="#34495e")
    for i in range(n):
        y = y0 + i * fh; L = 30 + (n - i) * 28
        arrow(c, x1 - 15 - L, y, x1 - 15, y, RED, 3); txt(c, x1 - 20 - L - 18, y, f"F{n - i}", RED, bold=True)
    txt(c, x1 - 15 - 30 - 4 * 28, y0 - 14, "Ft (extra at top if T > 0.7 s)", RED, 9, anchor="w")
    ground(c, w * .2, w * .8, y1)
    arrow(c, x2 + 80, y1 - 6, x1 - 60, y1 - 6, GRN, 4); txt(c, w * .5, y1 + 24, "V = base shear = ΣF", GRN, 12, bold=True)
    txt(c, w * .5, h * .93, "Fx = (V − Ft) · wx hx / Σ wi hi   → taller & heavier floors attract more force", sz=10)

def d_wind(c, w, h):
    x1, x2, yt, yb = w * .38, w * .62, h * .35, h * .8
    rect(c, x1, yt, x2, yb, fill="#ebedef")
    for k in range(5):
        y = yb - 20 - k * (yb - yt - 30) / 4; L = 25 + k * 14
        arrow(c, x1 - L, y, x1, y, BLUE, 3)
        arrow(c, x2, y, x2 + 38, y, GRN, 2)
    for k in range(3): arrow(c, x1 + 20 + k * (x2 - x1 - 40) / 2, yt, x1 + 20 + k * (x2 - x1 - 40) / 2, yt - 36, GRN, 2)
    txt(c, x1 - 70, yt - 10, "Windward: +pressure\n(grows with height, Kz)", BLUE, 9)
    txt(c, x2 + 70, yt + 45, "Leeward &\nsides: suction", GRN, 9)
    txt(c, w / 2, yt - 55, "Roof uplift", GRN, 10, bold=True)
    ground(c, w * .15, w * .85, yb)
    txt(c, w / 2, h * .93, "qz = 0.613 · Kz · Kzt · Kd · V² · I     p = q·G·Cp − qi·(GCpi)", sz=10, bold=True)
    txt(c, w / 2, 20, "Wind pressure on a building", sz=12, bold=True)

def d_beam(c, w, h):
    pw = w / 3; top = h * .22; H = h * .5; dd = H - 16
    x0, bw = pw * .25, pw * .5
    rect(c, x0, top, x0 + bw, top + H, fill=GREY)
    for i in range(3): c.create_oval(x0 + bw * (i + 1) / 4 - 6, top + H - 22, x0 + bw * (i + 1) / 4 + 6, top + H - 10, fill=INK)
    c.create_line(x0 + 8, top + 8, x0 + bw - 8, top + 8, x0 + bw - 8, top + H - 8, x0 + 8, top + H - 8, x0 + 8, top + 8, fill=RED, width=2)
    txt(c, x0 + bw / 2, top + H + 18, "b", bold=True); txt(c, x0 - 14, top + H / 2, "h", bold=True)
    c.create_line(x0 + bw + 10, top, x0 + bw + 10, top + dd, arrow=tk.BOTH); txt(c, x0 + bw + 22, top + dd / 2, "d", bold=True)
    txt(c, pw / 2, top - 22, "Section", sz=11, bold=True); txt(c, x0 + bw / 2, top + H + 38, "As = tension steel, red = stirrup", sz=8)
    ox = pw + pw * .25; cH = H * .45; ref = ox + 55
    ten = 45 * (dd - cH) / cH
    c.create_polygon(ref, top, ref + 45, top, ref - ten, top + dd, ref, top + dd, fill="#fadbd8", outline=INK, width=2)
    c.create_line(ref, top - 6, ref, top + dd + 6, dash=(3, 3)); c.create_line(ox - 20, top + cH, ox + 120, top + cH, dash=(4, 3), fill=BLUE)
    txt(c, ref + 55, top - 10, "εcu = 0.003", sz=9, bold=True); txt(c, ref - ten - 4, top + dd + 14, "εt", sz=10, bold=True)
    txt(c, ox + 100, top + cH + 12, "N.A. (c)", BLUE, 9)
    txt(c, pw * 1.5, top - 22, "Strain", sz=11, bold=True); txt(c, pw * 1.5, top + H + 38, "tension-controlled when εt ≥ 0.005", sz=8)
    ox3 = pw * 2 + pw * .3; a = H * .33
    rect(c, ox3, top, ox3 + 50, top + a, fill="#f5b7b1")
    arrow(c, ox3 + 90, top + a / 2, ox3 + 52, top + a / 2, RED, 3); txt(c, ox3 + 92, top + a / 2 - 14, "C = 0.85fc′·a·b", RED, 9, anchor="w")
    arrow(c, ox3 + 52, top + dd, ox3 + 90, top + dd, BLUE, 3); txt(c, ox3 + 92, top + dd + 14, "T = As·fy", BLUE, 9, anchor="w")
    c.create_line(ox3 - 14, top + a / 2, ox3 - 14, top + dd, arrow=tk.BOTH); txt(c, ox3 - 26, top + (a / 2 + dd) / 2, "z", bold=True)
    txt(c, ox3 + 25, top + a + 12, "a = β₁c", sz=9)
    txt(c, pw * 2.5, top - 22, "Stress block", sz=11, bold=True)
    txt(c, w / 2, h * .92, "φMn = φ · As·fy·(d − a/2)    a = As·fy / (0.85 fc′ b)", sz=11, bold=True)

def d_shear(c, w, h):
    x1, x2, yt, yb = w * .08, w * .92, h * .3, h * .55
    rect(c, x1, yt, x2, yb, fill=GREY)
    tri(c, x1 + 10, yb + 4); tri(c, x2 - 10, yb + 4)
    c.create_line(x1, yb - 14, x2, yb - 14, width=4, fill=INK)
    x = x1 + 16
    while x < x2 - 10:
        near = x < x1 + (x2 - x1) * .25 or x > x2 - (x2 - x1) * .25
        c.create_line(x, yt + 10, x, yb - 14, fill=RED, width=2); x += 16 if near else 34
    c.create_line(x1 + 30, yb - 14, x1 + 30 + (yb - yt - 24), yt + 10, fill=BLUE, width=3, dash=(6, 3))
    txt(c, x1 + 110, yt - 14, "45° shear crack", BLUE, 10, bold=True)
    txt(c, x1 + 80, yb + 48, "closer stirrups\nnear supports", RED, 9); txt(c, w * .5, yb + 48, "wider spacing at midspan", RED, 9)
    txt(c, w / 2, 20, "Beam shear reinforcement", sz=12, bold=True)
    txt(c, w / 2, h * .85, "φVn = φ(Vc + Vs)     Vc = 0.17λ√fc′·bw·d     Vs = Av·fy·d / s\nφ = 0.75    smax = d/2 (600 mm);  d/4 if Vs > 0.33√fc′·bw·d", sz=10, bold=True)

def d_column(c, w, h):
    s = min(w * .35, h * .5); x0, y0 = w * .08, h * .22
    rect(c, x0, y0, x0 + s, y0 + s, fill=GREY)
    c.create_rectangle(x0 + 14, y0 + 14, x0 + s - 14, y0 + s - 14, outline=RED, width=2)
    for fx in (0, .5, 1):
        for fy in (0, .5, 1):
            if fx == .5 and fy == .5: continue
            px, py = x0 + 20 + (s - 40) * fx, y0 + 20 + (s - 40) * fy
            c.create_oval(px - 6, py - 6, px + 6, py + 6, fill=INK)
    txt(c, x0 + s / 2, y0 - 18, "Plan section", sz=11, bold=True)
    txt(c, x0 + s / 2, y0 + s + 20, "8 bars → ρg = 1% to 8% of Ag", sz=9); txt(c, x0 + s / 2, y0 + s + 36, "red = lateral tie, cover ≈ 40 mm", sz=9, col=RED)
    ex, ew = w * .6, s * .45
    rect(c, ex, y0 - 10, ex + ew, y0 + s + 10, fill=GREY)
    for k in (.2, .8): c.create_line(ex + ew * k, y0 - 10, ex + ew * k, y0 + s + 10, width=4)
    n = 0
    for yy in range(int(y0), int(y0 + s), 14 if True else 14):
        sp = 14 if (yy < y0 + s * .25 or yy > y0 + s * .75) else 28
    y = y0
    while y < y0 + s:
        near = y < y0 + s * .25 or y > y0 + s * .75
        c.create_line(ex + 3, y, ex + ew - 3, y, fill=RED, width=2); y += 10 if near else 22
    txt(c, ex + ew / 2, y0 - 18, "Elevation", sz=11, bold=True)
    txt(c, ex + ew + 12, y0 + s * .12, "ties closer at ends\n(confinement zone)", RED, 9, anchor="w")
    txt(c, w / 2, h * .9, "Pn,max = 0.80·φ[0.85fc′(Ag − Ast) + fy·Ast]  (tied)      φ = 0.65 tied / 0.75 spiral", sz=10, bold=True)

def d_beamload(c, w, h):
    x1, x2, y = w * .12, w * .88, h * .45
    c.create_line(x1, y, x2, y, width=8, fill="#34495e"); tri(c, x1, y + 4); c.create_oval(x2 - 12, y + 6, x2 + 12, y + 30, fill="#7f8c8d")
    for k in range(11):
        x = x1 + (x2 - x1) * k / 10; arrow(c, x, y - 50, x, y - 10, BLUE, 2)
    c.create_line(x1, y - 52, x2, y - 52, fill=BLUE, width=2); txt(c, w / 2, y - 68, "w (uniform load)", BLUE, 11, bold=True)
    pts = []
    for k in range(41):
        t = k / 40; pts += [x1 + (x2 - x1) * t, y + 8 + 40 * math.sin(math.pi * t)]
    c.create_line(*pts, fill=RED, width=2, dash=(5, 3)); txt(c, w / 2, y + 72, "deflected shape  δmax", RED, 10)
    c.create_line(x1, y + 110, x2, y + 110, arrow=tk.BOTH); txt(c, w / 2, y + 124, "L", bold=True)
    txt(c, w / 2, h * .9, "Mmax = wL²/8      Vmax = wL/2      δmax = 5wL⁴ / (384 E I)", sz=11, bold=True)

def d_steel_i(c, w, h):
    cx, cy = w * .35, h * .5; bf, tf, tw, d = w * .3, h * .06, h * .035, h * .5
    rect(c, cx - bf / 2, cy - d / 2, cx + bf / 2, cy - d / 2 + tf, fill="#aab7b8")
    rect(c, cx - bf / 2, cy + d / 2 - tf, cx + bf / 2, cy + d / 2, fill="#aab7b8")
    rect(c, cx - tw / 2, cy - d / 2 + tf, cx + tw / 2, cy + d / 2 - tf, fill="#aab7b8")
    c.create_line(cx - bf / 2 - 25, cy, cx + bf / 2 + 25, cy, dash=(6, 3), fill=BLUE); txt(c, cx + bf / 2 + 38, cy, "x-x", BLUE, bold=True)
    c.create_line(cx, cy - d / 2 - 22, cx, cy + d / 2 + 22, dash=(6, 3), fill=BLUE); txt(c, cx, cy - d / 2 - 32, "y-y", BLUE, bold=True)
    txt(c, cx, cy + d / 2 + 22, "bf (flange width)", sz=9); txt(c, cx - bf / 2 - 30, cy - d / 2 + tf / 2, "tf", bold=True)
    txt(c, cx + tw / 2 + 18, cy + 18, "tw", bold=True); txt(c, cx + bf / 2 + 30, cy + d / 2 - 20, "d", bold=True)
    txt(c, w * .72, h * .3, "FLANGES\nresist bending", RED, 11, bold=True); txt(c, w * .72, h * .55, "WEB\nresists shear", GRN, 11, bold=True)
    txt(c, w * .72, h * .78, "Compact / noncompact / slender\ndepends on b/t ratios (AISC 360-10)", INK, 9)
    txt(c, w / 2, 18, "Wide-flange (W) section", sz=12, bold=True)

def d_steel_lb(c, w, h):
    L, R, T, B = w * .12, w * .92, h * .15, h * .78
    c.create_line(L, B, R, B, width=2); c.create_line(L, B, L, T, width=2)
    Lp, Lr = .2, .5; X = lambda t: L + (R - L) * t; Y = lambda m: B - (B - T) * m
    pts = [X(0), Y(1), X(Lp), Y(1), X(Lr), Y(.62)]
    for k in range(1, 21): t = Lr + k * .025; pts += [X(t), Y(.62 * (Lr / t) ** 2)]
    c.create_line(*pts, fill=RED, width=3)
    for t, l in ((Lp, "Lp"), (Lr, "Lr")): c.create_line(X(t), B, X(t), T, dash=(3, 3)); txt(c, X(t), B + 14, l, bold=True)
    txt(c, L - 8, Y(1), "Mp", anchor="e", bold=True); txt(c, w / 2, B + 34, "Unbraced length  Lb  →", sz=10)
    txt(c, X(.1), Y(1) - 16, "Plastic\nMn = Mp", GRN, 9, bold=True); txt(c, X(.36), Y(.95), "Inelastic LTB", ACC, 9, bold=True); txt(c, X(.8), Y(.55), "Elastic LTB\n(Mn = Fcr·Sx)", RED, 9, bold=True)
    txt(c, w / 2, 20, "Beam strength vs unbraced length", sz=12, bold=True)
    txt(c, w / 2, h * .94, "φb = 0.90 (LRFD)   → brace the compression flange to stay on the plateau", sz=10, bold=True)

def d_euler(c, w, h):
    L, R, T, B = w * .12, w * .92, h * .15, h * .78; E, Fy = 200000, 345
    X = lambda l: L + (R - L) * l / 200; Y = lambda f: B - (B - T) * f
    c.create_line(L, B, R, B, width=2); c.create_line(L, B, L, T, width=2)
    pts, ep = [], []
    lt = 4.71 * math.sqrt(E / Fy)
    for l in range(1, 201, 2):
        Fe = math.pi ** 2 * E / l ** 2
        f = 0.658 ** (Fy / Fe) if l <= lt else 0.877 * Fe / Fy
        pts += [X(l), Y(min(f, 1))]; ep += [X(l), Y(min(Fe / Fy, 1.2))]
    c.create_line(*ep, fill="#aab7b8", dash=(4, 3), width=2); c.create_line(*pts, fill=RED, width=3)
    c.create_line(X(lt), B, X(lt), T, dash=(3, 3)); txt(c, X(lt), B + 14, "4.71√(E/Fy)", sz=8)
    txt(c, X(lt) - 60, Y(.35), "Inelastic\nbuckling", ACC, 9, bold=True); txt(c, X(lt) + 70, Y(.2), "Elastic\n(Euler) 0.877Fe", RED, 9, bold=True)
    txt(c, L - 8, Y(1), "Fy", anchor="e", bold=True); txt(c, w / 2, B + 32, "Slenderness  KL / r  →  (limit ≈ 200)", sz=10)
    txt(c, w / 2, 20, "Column buckling curve (AISC 360-10)", sz=12, bold=True); txt(c, w / 2, h * .94, "Pn = Fcr·Ag     φc = 0.90", sz=11, bold=True)

def d_bolt(c, w, h):
    x0, y0, pw_, ph = w * .15, h * .2, w * .5, h * .5
    rect(c, x0, y0, x0 + pw_, y0 + ph, fill="#d6eaf8")
    px = [x0 + pw_ * .2, x0 + pw_ * .8]; py = [y0 + ph * .2, y0 + ph * .5, y0 + ph * .8]
    for x in px:
        for y in py: c.create_oval(x - 10, y - 10, x + 10, y + 10, fill="white", width=2)
    c.create_line(px[0], py[0] - 25, px[1], py[0] - 25, arrow=tk.BOTH); txt(c, (px[0] + px[1]) / 2, py[0] - 38, "gauge", sz=9)
    c.create_line(x0 - 20, py[0], x0 - 20, py[1], arrow=tk.BOTH); txt(c, x0 - 44, (py[0] + py[1]) / 2, "pitch\n≥ 2⅔d\n(pref 3d)", sz=8)
    c.create_line(x0, py[2] + 38, px[0], py[2] + 38, arrow=tk.BOTH); txt(c, (x0 + px[0]) / 2, py[2] + 52, "edge\ndist.", sz=8)
    arrow(c, x0 + pw_ + 10, y0 + ph / 2, x0 + pw_ + 90, y0 + ph / 2, RED, 4); txt(c, x0 + pw_ + 50, y0 + ph / 2 - 16, "Pu", RED, 11, bold=True)
    txt(c, w * .5, 20, "Bolted plate connection", sz=12, bold=True)
    txt(c, w / 2, h * .9, "Limit states: bolt shear • bearing/tear-out • block shear • net-section rupture (φ = 0.75)\nGross yielding φ = 0.90", sz=10, bold=True)

def d_masonry(c, w, h):
    x0, x1, y0, y1 = w * .15, w * .85, h * .12, h * .76; nc, nr = 8, 8; bw, bh = (x1 - x0) / nc, (y1 - y0) / nr
    for r in range(nr):
        off = 0 if r % 2 == 0 else bw / 2
        for k in range(-1, nc):
            xa, xb = max(x0, x0 + k * bw + off), min(x1, x0 + (k + 1) * bw + off)
            if xb - xa > 2: rect(c, xa, y0 + r * bh, xb, y0 + (r + 1) * bh, fill="#e5c9a8", out="#8d6e63", wd=1)
    for k in (0, 2, 4, 6):
        x = x0 + bw * (k + .5); c.create_rectangle(x - 6, y0, x + 6, y1, fill="#a9dfbf", outline="", stipple="gray50")
        c.create_line(x, y0 - 12, x, y1 + 12, fill=RED, width=3)
    for r in (0, 3, 7): c.create_line(x0, y0 + (r + .5) * bh, x1, y0 + (r + .5) * bh, fill=BLUE, width=3)
    ground(c, x0 - 30, x1 + 30, y1 + 12)
    txt(c, x0 - 10, y0 + 40, "vertical bar\nin grouted cell", RED, 9, anchor="e"); txt(c, x1 + 10, y0 + 1.5 * bh, "horizontal bar /\nbond beam", BLUE, 9, anchor="w")
    txt(c, w / 2, 18, "Reinforced CHB wall", sz=12, bold=True)
    txt(c, w / 2, h * .9, "Typical: 10/12 mm bars @ 600–800 mm vertical • bond beams at sill, lintel, top\nGrout cells with bars • Lap & anchor into footing/slab", sz=10, bold=True)

def d_wood(c, w, h):
    cx, cy, bw, bd = w * .35, h * .48, w * .25, h * .4
    rect(c, cx - bw / 2, cy - bd / 2, cx + bw / 2, cy + bd / 2, fill="#f0d9a8", out="#8d6e63")
    for k in range(1, 5): c.create_oval(cx - bw / 2 + 6 * k + 10, cy - bd / 2 + 8 * k + 6, cx + bw / 2 - 6 * k - 10, cy + bd / 2 - 8 * k - 6, outline="#a1887f")
    txt(c, cx, cy + bd / 2 + 18, "b (width)", sz=9); txt(c, cx - bw / 2 - 24, cy, "d", bold=True)
    for k in range(4): arrow(c, w * .66, h * .3 + k * 30, w * .9, h * .3 + k * 30, "#8d6e63", 2)
    txt(c, w * .78, h * .24, "grain direction", "#6d4c41", 10, bold=True)
    txt(c, w * .78, h * .62, "Adjust reference values for:\nload duration (CD) • moisture (CM)\ntemperature (Ct) • size (CF)\nstability (CL) • repetitive use (Cr)", INK, 9)
    txt(c, w / 2, 18, "Timber member (NDS-based design)", sz=12, bold=True)
    txt(c, w / 2, h * .9, "Strength differs ‖ and ⟂ to grain.  Check bending, shear, bearing & deflection.", sz=10, bold=True)

def d_footing(c, w, h):
    cx = w * .5; ft, fb, fw = h * .42, h * .52, w * .5
    rect(c, cx - 22, h * .12, cx + 22, ft, fill=GREY); rect(c, cx - fw / 2, ft, cx + fw / 2, fb, fill="#bfc9ca")
    arrow(c, cx, h * .02, cx, h * .12, RED, 4); txt(c, cx + 30, h * .07, "Pu", RED, 11, bold=True)
    ground(c, w * .1, w * .9, fb)
    for k in range(7): arrow(c, cx - fw / 2 + 12 + k * (fw - 24) / 6, fb + 46, cx - fw / 2 + 12 + k * (fw - 24) / 6, fb + 4, BLUE, 2)
    txt(c, cx, fb + 62, "soil pressure  qu = Pu / A   (≤ allowable bearing)", BLUE, 10, bold=True)
    d = fb - ft - 10
    c.create_line(cx - 22, ft, cx - 22 - d, fb, dash=(5, 3), fill=RED, width=2); c.create_line(cx + 22, ft, cx + 22 + d, fb, dash=(5, 3), fill=RED, width=2)
    txt(c, cx - fw / 2 - 8, ft - 12, "two-way (punching) shear\nperimeter at d/2 from column", RED, 9, anchor="w")
    c.create_line(cx - fw / 2, ft - 8, cx - fw / 2 + 0, ft + 0, fill=INK)
    txt(c, w / 2, h * .93, "Check: (1) bearing  (2) one-way shear at d  (3) punching at d/2  (4) flexure at column face", sz=10, bold=True)

def d_pressure(c, w, h):
    pw = w / 4
    cases = [("e = 0", 60, 60, 1, 0), ("0 < e < B/6", 95, 30, 1, .08), ("e = B/6", 125, 0, 1, .167), ("e > B/6", 150, 0, .62, .3)]
    for i, (t, dl, dr, xe, off) in enumerate(cases):
        x0, bw = i * pw + pw * .12, pw * .76; y = h * .35; base = y + 18
        txt(c, x0 + bw / 2, h * .12, t, sz=9, bold=True)
        rect(c, x0, y, x0 + bw, base, fill=GREY)
        arrow(c, x0 + bw * (.5 + off), y - 45, x0 + bw * (.5 + off), y, RED, 3)
        c.create_polygon(x0, base, x0, base + dl, x0 + bw * xe, base + dr, x0 + bw * xe, base, fill="#aed6f1", outline=BLUE, width=2)
    txt(c, w / 2, h * .85, "q = P/A ± M·c/I     Keep resultant in the middle third (e ≤ B/6)\nIf e > B/6 → contact is lost, pressure redistributes (reduce e or enlarge footing)", sz=10, bold=True)

# ======================= PROFESSIONAL EXTENSION DIAGRAMS =======================
def d_limits(c, w, h):
    txt(c, w / 2, 22, "Allowable deflection for a 6 m span (mm)", sz=12, bold=True)
    rows = [("L/180  flat roof, no fragile elements", 180), ("L/240  floor/roof, elements not damaged", 240),
            ("L/360  floor live load (immediate)", 360), ("L/480  elements likely damaged", 480)]
    for i, (n, k) in enumerate(rows):
        y = 60 + i * (h - 100) / 4; v = 6000 / k
        txt(c, w * .05, y, n, anchor="w", bold=True, sz=9)
        rect(c, w * .05, y + 14, w * .05 + v * w * .018, y + 40, fill=PAL[i])
        txt(c, w * .05 + v * w * .018 + 8, y + 27, f"{v:.1f} mm", anchor="w", bold=True)

def d_tributary(c, w, h):
    x0, x1, y0, y1 = w * .12, w * .88, h * .2, h * .62; s = (y1 - y0) / 2; ym = (y0 + y1) / 2
    for pts, col in (((x0, y0, x1, y0, x1 - s, ym, x0 + s, ym), 1), ((x0, y1, x1, y1, x1 - s, ym, x0 + s, ym), 1),
                     ((x0, y0, x0 + s, ym, x0, y1), 0), ((x1, y0, x1 - s, ym, x1, y1), 0)):
        c.create_polygon(*pts, fill=PAL[col], outline=INK)
    rect(c, x0, y0, x1, y1, out="#34495e", wd=5)
    txt(c, w / 2, y0 + s / 2, "trapezoid → long beam", sz=9, bold=True); txt(c, w / 2, y1 - s / 2, "trapezoid → long beam", sz=9, bold=True)
    txt(c, x0 + s * .33, ym, "triangle\n→ short\nbeam", sz=8, bold=True); txt(c, x1 - s * .33, ym, "triangle\n→ short\nbeam", sz=8, bold=True)
    c.create_line(x0, y0 - 14, x1, y0 - 14, arrow=tk.BOTH); txt(c, w / 2, y0 - 26, "L (long span)", bold=True)
    c.create_line(x0 - 14, y0, x0 - 14, y1, arrow=tk.BOTH); txt(c, x0 - 28, ym, "S", bold=True)
    txt(c, w / 2, 16, "45° tributary areas of a two-way slab", sz=12, bold=True)
    txt(c, w / 2, h * .8, "Triangle: M-equiv = wS/3 , V-equiv = wS/4\nTrapezoid (m = S/L): M-equiv = wS(3 − m²)/6 , V-equiv = (wS/2)(1 − m/2)", sz=10, bold=True)

def d_rfactor(c, w, h):
    rows = [("SMRF (concrete / steel)", 8.5), ("Dual: shear wall + SMRF", 8.5), ("Steel EBF", 7.0), ("Steel SCBF", 6.4),
            ("Building frame: RC shear wall", 5.5), ("RC IMRF", 5.5), ("Bearing wall: RC shear wall", 4.5), ("RC OMRF", 3.5)]
    txt(c, w / 2, 18, "Response modification factor R (typical; verify Table 208-11)", sz=11, bold=True)
    for i, (n, r) in enumerate(rows):
        y = 40 + i * (h - 60) / 8; txt(c, w * .04, y, n, anchor="w", sz=9, bold=True)
        rect(c, w * .04, y + 12, w * .04 + r * w * .07, y + 30, fill=PAL[i % 6]); txt(c, w * .04 + r * w * .07 + 6, y + 21, f"R = {r}", anchor="w", sz=9, bold=True)

def d_torsion(c, w, h):
    x0, x1, y0, y1 = w * .25, w * .75, h * .2, h * .6; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; rx, ry = cx + 50, cy + 22
    rect(c, x0, y0, x1, y1, fill="#ebedef")
    for dy in (-14, 14): c.create_line(x0, cy + dy, x1, cy + dy, dash=(3, 3), fill=ACC)
    c.create_oval(cx - 7, cy - 7, cx + 7, cy + 7, fill=RED); txt(c, cx - 22, cy - 14, "CM", RED, bold=True)
    c.create_oval(rx - 7, ry - 7, rx + 7, ry + 7, fill=BLUE); txt(c, rx + 24, ry + 12, "CR", BLUE, bold=True)
    arrow(c, x0 - 70, cy, cx - 9, cy, RED, 4); txt(c, x0 - 55, cy - 14, "V", RED, bold=True)
    c.create_arc(rx - 40, ry - 40, rx + 40, ry + 40, start=30, extent=290, style="arc", outline=ACC, width=3, )
    txt(c, cx, y1 + 20, "e = |CM − CR|    dashed = ±5% accidental eccentricity", sz=9)
    txt(c, w / 2, 18, "Torsion in plan", sz=12, bold=True)
    txt(c, w / 2, h * .8, "Mt = V·(e + 0.05 b)      Torsional irregularity if Δmax > 1.2 Δavg", sz=11, bold=True)

def d_drift(c, w, h):
    xs, xe, y0, y1 = w * .35, w * .6, h * .2, h * .72; n = 3; fh = (y1 - y0) / n; off = [0, 16, 36, 58]
    for i in range(n + 1):
        y = y1 - i * fh; c.create_line(xs, y, xe, y, fill="#cfd8dc", width=4)
        if i < n: c.create_line(xs, y, xs, y - fh, fill="#cfd8dc", width=4); c.create_line(xe, y, xe, y - fh, fill="#cfd8dc", width=4)
    for i in range(n + 1):
        y = y1 - i * fh; c.create_line(xs + off[i], y, xe + off[i], y, fill=RED, width=4)
        if i < n:
            for x in (xs, xe): c.create_line(x + off[i], y, x + off[i + 1], y - fh, fill=RED, width=4)
    y = y1 - 2 * fh; c.create_line(xe + 70, y, xe + 70, y - fh, arrow=tk.BOTH); txt(c, xe + 88, y - fh / 2, "h", bold=True)
    txt(c, xe + 50, y - fh - 12, "Δs (elastic story drift)", RED, 9, anchor="w")
    ground(c, w * .2, w * .8, y1)
    txt(c, w / 2, 18, "Story drift", sz=12, bold=True)
    txt(c, w / 2, h * .88, "ΔM = 0.7·R·Δs  ≤ 0.025h (T < 0.7 s)   or   ≤ 0.020h (T ≥ 0.7 s)\nP-Δ: consider when secondary/primary moment > 10%", sz=10, bold=True)

def d_smrf(c, w, h):
    cx, cy, bl, ch = w * .5, h * .45, w * .36, h * .32
    c.create_line(cx, cy - ch, cx, cy + ch, width=16, fill="#7f8c8d"); c.create_line(cx - bl, cy, cx + bl, cy, width=12, fill="#34495e")
    rect(c, cx - 8, cy - ch * .45, cx + 8, cy + ch * .45, fill="#fadbd8", out=RED, wd=1)
    for sx in (-1, 1):
        xf = cx + sx * 8; xz = xf + sx * bl * .42
        rect(c, min(xf, xz), cy - 10, max(xf, xz), cy + 10, fill="#fadbd8", out=RED, wd=1)
        xm = (xf + xz) / 2; c.create_oval(xm - 28, cy - 24, xm + 28, cy + 24, outline=RED, width=3, dash=(4, 2))
    txt(c, cx - bl * .5, cy - 42, "plastic hinge", RED, 10, bold=True); txt(c, cx + bl * .5, cy + 44, "hoop zone = 2h", RED, 9)
    txt(c, cx + 60, cy - ch * .7, "joint core: confine\n135° hooks", INK, 9, anchor="w")
    txt(c, w / 2, 18, "Special moment frame – desired yielding in beams", sz=12, bold=True)
    txt(c, w / 2, h * .9, "Strong column / weak beam:  ΣMnc ≥ 1.2 ΣMnb\nBeam hoops: s ≤ min(d/4, 6db, 150 mm), first hoop ≤ 50 mm", sz=10, bold=True)

def d_exposure(c, w, h):
    L, R, T, B = w * .12, w * .88, h * .12, h * .8
    X = lambda k: L + (R - L) * k / 1.8; Y = lambda z: B - (B - T) * z / 100
    c.create_line(L, B, R, B, width=2); c.create_line(L, B, L, T, width=2)
    for k in (.5, 1.0, 1.5): txt(c, X(k), B + 14, f"{k}", sz=9)
    for z in (0, 50, 100): txt(c, L - 8, Y(z), f"{z}", anchor="e", sz=9)
    for nm, a, zg, col in (("B urban", 7, 365.76, GRN), ("C open", 9.5, 274.32, BLUE), ("D coast", 11.5, 213.36, RED)):
        pts = []
        for z in range(0, 101, 2): pts += [X(2.01 * (max(z, 4.6) / zg) ** (2 / a)), Y(z)]
        c.create_line(*pts, fill=col, width=3); txt(c, pts[-2] + 6, pts[-1] + 10, nm, col, 10, anchor="w", bold=True)
    txt(c, w / 2, B + 34, "Kz (velocity pressure exposure coefficient)", sz=10); txt(c, 24, (T + B) / 2, "z (m)", sz=10)
    txt(c, w / 2, 18, "Wind speed-up with height by exposure", sz=12, bold=True)
    txt(c, w / 2, h * .94, "Kz = 2.01 (z/zg)^(2/α)    → rougher terrain = lower Kz at low heights", sz=10, bold=True)

def d_devlength(c, w, h):
    x0, x1, y0, y1 = w * .12, w * .58, h * .4, h * .65; ym = (y0 + y1) / 2
    rect(c, x0, y0, x1, y1, fill=GREY); c.create_line(x0 - 55, ym, x1 - 20, ym, width=6, fill=INK)
    arrow(c, x0 - 100, ym, x0 - 58, ym, RED, 4); txt(c, x0 - 80, ym - 16, "T = As·fy", RED, 9, bold=True)
    c.create_polygon(x0, y0 - 8, x0, y0 - 60, x1 - 20, y0 - 8, fill="#fadbd8", outline=RED)
    txt(c, x0 + 6, y0 - 70, "fs = fy → 0", RED, 9, anchor="w")
    c.create_line(x0, y1 + 16, x1 - 20, y1 + 16, arrow=tk.BOTH); txt(c, (x0 + x1) / 2, y1 + 32, "ld  (development length)", bold=True, sz=10)
    hx = w * .72; c.create_line(hx, ym - 30, hx + 70, ym - 30, hx + 70, ym + 40, width=6, fill=INK)
    txt(c, hx + 40, ym - 52, "standard 90° hook", sz=9, bold=True); c.create_line(hx, ym + 54, hx + 70, ym + 54, arrow=tk.BOTH); txt(c, hx + 35, ym + 68, "ldh", bold=True)
    txt(c, w / 2, 18, "Development length of a tension bar", sz=12, bold=True)
    txt(c, w / 2, h * .9, "ld = [fy ψt ψe /(1.1 λ√fc′ · (cb+Ktr)/db)] · db     ≥ 300 mm      Class B lap = 1.3 ld", sz=10, bold=True)

def d_punch(c, w, h):
    cx, cy, S, cs, dd = w * .38, h * .5, h * .62, 28, 36
    rect(c, cx - S / 2, cy - S / 2, cx + S / 2, cy + S / 2, fill="#ebedef")
    c.create_rectangle(cx - cs - dd, cy - cs - dd, cx + cs + dd, cy + cs + dd, outline=RED, width=3, dash=(6, 3))
    rect(c, cx - cs, cy - cs, cx + cs, cy + cs, fill="#7f8c8d"); txt(c, cx, cy, "column", "white", 9, bold=True)
    for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0)): arrow(c, cx + dx * (cs + dd + 28), cy + dy * (cs + dd + 28), cx + dx * (cs + dd + 3), cy + dy * (cs + dd + 3), RED, 2)
    txt(c, cx, cy - S / 2 - 12, "critical perimeter bo at d/2", RED, 10, bold=True)
    txt(c, w * .72, h * .4, "vc = smallest of:\n0.33 λ√fc′\n0.17(1 + 2/β) λ√fc′\n0.083(αs·d/bo + 2) λ√fc′\n\nφVc = 0.75·vc·bo·d", INK, 10, anchor="w", bold=True)

def d_momcurv(c, w, h):
    L, R, T, B = w * .14, w * .9, h * .14, h * .72
    c.create_line(L, B, R, B, width=2); c.create_line(L, B, L, T, width=2)
    X = lambda k: L + (R - L) * k; Y = lambda m: B - (B - T) * m
    pts = [(0, 0), (.12, .22), (.5, .8), (1, 1)]
    for (a, b), col in zip(zip(pts, pts[1:]), (GRN, ACC, RED)): c.create_line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), fill=col, width=4)
    for m, l in ((.22, "Mcr"), (.8, "My"), (1, "Mn")): txt(c, L - 6, Y(m), l, anchor="e", bold=True)
    txt(c, X(.03), Y(.3), "uncracked\n(Ig)", GRN, 9, anchor="w", bold=True); txt(c, X(.33), Y(.35), "cracked (Icr)\n→ use Ie", ACC, 9, bold=True)
    txt(c, X(.8), Y(.75), "steel yields\n(ductility)", RED, 9, bold=True); txt(c, w / 2, B + 24, "curvature φ  →", sz=10); txt(c, w / 2, 18, "Moment-curvature of a RC section", sz=12, bold=True)
    txt(c, w / 2, h * .9, "Ie = (Mcr/Ma)³Ig + [1 − (Mcr/Ma)³]Icr ≤ Ig       λΔ = ξ / (1 + 50ρ′)", sz=10, bold=True)

def d_shearwall(c, w, h):
    x0, x1, y0, y1 = w * .3, w * .6, h * .12, h * .78; be = (x1 - x0) * .2
    rect(c, x0, y0, x1, y1, fill="#ebedef"); rect(c, x0, y0, x0 + be, y1, fill="#aab7b8"); rect(c, x1 - be, y0, x1, y1, fill="#aab7b8")
    for y in range(int(y0) + 10, int(y1), 18): c.create_line(x0 + be, y, x1 - be, y, fill=BLUE)
    for x in range(int(x0 + be) + 10, int(x1 - be), 20): c.create_line(x, y0, x, y1, fill=GRN)
    c.create_rectangle(x0 - 6, y1 - (x1 - x0), x1 + 6, y1, outline=RED, width=2, dash=(5, 3))
    arrow(c, x0 - 80, y0 + 6, x0 - 2, y0 + 6, RED, 4); txt(c, x0 - 60, y0 - 8, "V", RED, bold=True)
    c.create_line(x1 + 20, y0, x1 + 20, y1, arrow=tk.BOTH); txt(c, x1 + 34, (y0 + y1) / 2, "hw", bold=True)
    c.create_line(x0, y1 + 16, x1, y1 + 16, arrow=tk.BOTH); txt(c, (x0 + x1) / 2, y1 + 30, "lw", bold=True)
    txt(c, x1 + 40, y1 - 40, "plastic hinge\nregion ≈ lw", RED, 9, anchor="w"); txt(c, x0 - 10, y0 + 80, "boundary\nelement\n(confined)", INK, 9, anchor="e")
    txt(c, x1 + 40, y0 + 50, "blue = horizontal ρt\ngreen = vertical ρl", INK, 9, anchor="w")
    txt(c, w / 2, 16, "RC structural wall", sz=12, bold=True)
    txt(c, w / 2, h * .94, "Vn = Acv(αc λ√fc′ + ρt fy) ≤ 0.83 Acv√fc′     ρmin = 0.0025", sz=10, bold=True)

def d_brace(c, w, h):
    pw = w / 3
    for i, t in enumerate(["X-brace (SCBF)", "Chevron / inverted V", "Eccentric (EBF)"]):
        x0 = i * pw + pw * .15; x1 = x0 + pw * .7; y0, y1 = h * .28, h * .66; rect(c, x0, y0, x1, y1, wd=3)
        if i == 0:
            c.create_line(x0, y0, x1, y1, fill=RED, width=3); c.create_line(x1, y0, x0, y1, fill=RED, width=3)
        elif i == 1:
            c.create_line(x0, y1, (x0 + x1) / 2, y0, fill=RED, width=3); c.create_line(x1, y1, (x0 + x1) / 2, y0, fill=RED, width=3)
        else:
            k = (x1 - x0) * .4
            c.create_line(x0, y1, x0 + k, y0, fill=RED, width=3); c.create_line(x1, y1, x1 - k, y0, fill=RED, width=3)
            rect(c, x0 + k, y0 - 5, x1 - k, y0 + 5, fill="#f9e79f", wd=1); txt(c, (x0 + x1) / 2, y0 + 22, "link e", ACC, 9, bold=True)
        txt(c, (x0 + x1) / 2, y0 - 20, t, sz=10, bold=True)
    txt(c, w / 2, 16, "Seismic braced-frame configurations", sz=12, bold=True)
    txt(c, w / 2, h * .85, "SCBF: KL/r ≤ 4√(E/Fy) ≈ 96 (Fy 345) • braces yield in tension, buckle in compression\nEBF: link yields in shear; beam, brace & column capacity-designed", sz=10, bold=True)

def d_weld(c, w, h):
    cx, cy, a = w * .38, h * .55, 60
    rect(c, cx - 130, cy, cx + 130, cy + 26, fill="#aab7b8"); rect(c, cx - 13, cy - 130, cx + 13, cy, fill="#aab7b8")
    for s in (1, -1): c.create_polygon(cx + s * 13, cy, cx + s * (13 + a), cy, cx + s * 13, cy - a, fill="#f5b7b1", outline=RED, width=2)
    c.create_line(cx + 13 + a / 2 + 18, cy - a / 2 - 18, cx + 13 + a / 2, cy - a / 2, arrow=tk.LAST); txt(c, cx + 13 + a / 2 + 24, cy - a / 2 - 28, "throat = 0.707a", sz=9, anchor="w", bold=True)
    txt(c, cx + 13 + a / 2, cy + 12 + 14, "a (leg)", RED, 9, bold=True)
    txt(c, w * .72, h * .3, "Rn = 0.60·FEXX·(0.707 a)·L\nφ = 0.75\n\nE70 (≈480 MPa):\nφRn ≈ 153·a  N per mm\n(a in mm)", INK, 10, anchor="w", bold=True)
    txt(c, w / 2, 16, "Fillet weld cross-section", sz=12, bold=True)
    txt(c, w / 2, h * .92, "Min leg: 3 mm (≤6 mm plate) • 5 mm (6–13) • 6 mm (13–19) • 8 mm (>19)", sz=10, bold=True)

def d_retaining(c, w, h):
    bx0, bx1, by, tb, sx0, sx1, top = w * .2, w * .72, h * .7, 18, w * .36, w * .43, h * .14
    c.create_polygon(sx1, top, w * .92, top, w * .92, by, sx1, by, fill="#f0e0c4", outline="")
    rect(c, bx0, by, bx1, by + tb, fill=GREY); rect(c, sx0, top, sx1, by, fill=GREY); ground(c, w * .05, w * .95, by + tb)
    for k in range(5):
        y = top + 8 + (by - top - 8) * k / 4; arrow(c, sx1 + 6 + (y - top) * .45, y, sx1 + 2, y, RED, 2)
    arrow(c, sx1 + 90, by - (by - top) / 3, sx1 + 2, by - (by - top) / 3, RED, 4); txt(c, sx1 + 92, by - (by - top) / 3 - 12, "Pa at H/3", RED, 10, anchor="w", bold=True)
    arrow(c, (sx1 + bx1) / 2 + 10, by - 100, (sx1 + bx1) / 2 + 10, by - 6, BLUE, 3); txt(c, (sx1 + bx1) / 2 + 14, by - 112, "W soil", BLUE, 9, anchor="w")
    arrow(c, bx0 + 8, by + tb + 22, bx0 + 90, by + tb + 22, GRN, 3); txt(c, bx0 + 96, by + tb + 22, "friction  μΣV", GRN, 9, anchor="w")
    c.create_line(sx0 - 28, top, sx0 - 28, by, arrow=tk.BOTH); txt(c, sx0 - 42, (top + by) / 2, "H", bold=True)
    txt(c, w / 2, 16, "Cantilever retaining wall", sz=12, bold=True)
    txt(c, w / 2, h * .93, "Ka = (1−sinφ)/(1+sinφ)   Pa = ½KaγH²   FS_ot ≥ 2.0   FS_sl ≥ 1.5   e ≤ B/6", sz=10, bold=True)

def d_pile(c, w, h):
    cx, cap = w * .4, h * .22
    rect(c, w * .08, h * .35, w * .72, h * .6, fill="#f9e79f", out=""); rect(c, w * .08, h * .6, w * .72, h * .84, fill="#d7bde2", out="")
    txt(c, w * .1, h * .4, "weak / loose soil", sz=9, anchor="w"); txt(c, w * .1, h * .8, "firm bearing stratum", sz=9, anchor="w")
    rect(c, cx - 95, cap, cx + 95, cap + 22, fill=GREY); rect(c, cx - 18, cap - 60, cx + 18, cap, fill=GREY)
    arrow(c, cx, cap - 100, cx, cap - 62, RED, 4); txt(c, cx + 14, cap - 88, "P", RED, bold=True)
    for px in (cx - 70, cx, cx + 70):
        rect(c, px - 8, cap + 22, px + 8, h * .74, fill="#bfc9ca")
        for y in (.44, .52, .6): arrow(c, px + 16, h * y + 18, px + 16, h * y - 4, GRN, 2)
        arrow(c, px, h * .74 + 34, px, h * .74 + 2, BLUE, 3)
    txt(c, w * .78, h * .5, "green: skin friction Qs\nblue: end bearing Qb", INK, 9, anchor="w")
    txt(c, w * .74, h * .22, "Qu = Qs + Qb\nQall = Qu / FS (2.5–3)\nspacing ≥ 2.5–3 D", INK, 10, anchor="w", bold=True)
    txt(c, w / 2, 16, "Pile foundation", sz=12, bold=True)

def d_rebar(c, w, h):
    d = [10, 12, 16, 20, 25, 28, 32, 36]; A = [78.5, 113.1, 201.1, 314.2, 490.9, 615.8, 804.2, 1017.9]
    sc = (w * .9) / (sum(d) + 12 * 7); x = w * .05; cy = h * .4
    txt(c, w / 2, 20, "Deformed bars drawn to scale (diameter mm / area mm²)", sz=12, bold=True)
    for i in range(8):
        r = d[i] * sc / 2; c.create_oval(x, cy - r, x + 2 * r, cy + r, fill="#aab7b8", outline=INK, width=2)
        txt(c, x + r, cy + 62, f"Ø{d[i]}", sz=9, bold=True); txt(c, x + r, cy + 78, f"{A[i]:.0f}", sz=8); x += 2 * r + 12 * sc
    txt(c, w / 2, h * .8, "As = n·π·d²/4      mass ≈ 0.00617·d² kg/m", sz=11, bold=True)

def d_stressstrain(c, w, h):
    L, R, T, B = w * .1, w * .45, h * .2, h * .72; c.create_line(L, B, R, B, width=2); c.create_line(L, B, L, T, width=2)
    pts = []
    for k in range(0, 41):
        e = k / 40 * .0035; f = 2 * e / .002 - (e / .002) ** 2 if e <= .002 else 1 - .15 * (e - .002) / .0015
        pts += [L + (R - L) * e / .0035, B - (B - T) * f]
    c.create_line(*pts, fill=BLUE, width=3); txt(c, L - 6, T, "fc′", anchor="e", bold=True); txt(c, R, B + 14, "εcu = 0.003", sz=9)
    txt(c, (L + R) / 2, T - 16, "Concrete (compression)", sz=11, bold=True)
    L2, R2 = w * .58, w * .92; c.create_line(L2, B, R2, B, width=2); c.create_line(L2, B, L2, T, width=2)
    c.create_line(L2, B, L2 + (R2 - L2) * .25, T + 10, R2, T + 10, fill=RED, width=3); txt(c, L2 - 6, T + 10, "fy", anchor="e", bold=True)
    txt(c, L2 + (R2 - L2) * .25, B + 14, "εy = fy/Es", sz=9); txt(c, L2 + 10, (T + B) / 2, "Es = 200 GPa", RED, 9, anchor="w"); txt(c, (L2 + R2) / 2, T - 16, "Reinforcing steel", sz=11, bold=True)
    txt(c, w / 2, h * .88, "Ec = 4700√fc′ (MPa)      fr = 0.62λ√fc′      Gr 230 / 275 / 415 MPa", sz=10, bold=True)

DIAGRAMS = {k[2:]: v for k, v in list(globals().items()) if k.startswith("d_")}

# ----------------------------------------------------------------- content
# markup:  "# " heading | "- " bullet | "= " formula/table (monospace) | "! " caution | else paragraph
CHAPTERS = [
 ("1", "General Requirements", [
  ("Scope & Process", "process", """# What this chapter does
NSCP 2015 Vol. 1 (7th Ed.) sets MINIMUM requirements for buildings, towers and other vertical structures. It draws heavily on ASCE 7-10 (loads), ACI 318-14 (concrete), AISC 360-10 (steel) and UBC-97-style seismic provisions.
# Typical design workflow
- Identify occupancy, site, soil and structural system.
- Compute loads (Ch. 2-4) and combine them.
- Analyze, then design members/connections (Ch. 5-8).
- Check drift, deflection and foundation.
! Code = minimum safety. The engineer is responsible for judgment, drawings and detailing."""),
  ("LRFD vs ASD", "lrfd", """# Two design philosophies
- LRFD (Strength design): factor the loads UP, reduce capacity by phi.
- ASD (Allowable stress): unfactored loads, capacity divided by a safety factor.
= LRFD:  sum(gamma*Q) <= phi*Rn
= ASD :  sum(Q)       <= Rn / Omega
# Rule of thumb
- Concrete (ACI) uses strength design only.
- Steel and wood can use either - never mix factors from both methods in one check.
- Use the load combinations that match your method."""),
 ]),
 ("2", "Minimum Design Loads", [
  ("Load Types & Path", "loadpath", """# Load types
- D  Dead load: self weight + superimposed (finishes, partitions, MEP).
- L  Live load: occupancy. Lr roof live. R rain.
- W  Wind.   E  Earthquake.   H soil pressure, F fluids.
# Typical unit weights
= Reinforced concrete  ~ 23.5-24 kN/m3
= Structural steel       77 kN/m3
= Water                 9.81 kN/m3
# Load path
Every load must travel continuously down to the soil: slab -> beam -> column -> footing -> soil. Lateral loads go through diaphragms to shear walls / frames."""),
  ("Load Combinations", "combos", """# LRFD combinations (ASCE 7-10 style)
= 1.4D
= 1.2D + 1.6L + 0.5(Lr or R)
= 1.2D + 1.6(Lr or R) + (f1*L or 0.5W)
= 1.2D + 1.0W + f1*L + 0.5(Lr or R)
= 1.2D + 1.0E + f1*L
= 0.9D + 1.0W
= 0.9D + 1.0E
- f1 = 1.0 for garages, public assembly, or L > 4.8 kPa; otherwise 0.5.
- 0.9D cases check uplift / overturning (lighter structure is worse).
! Use the Calculators tab to evaluate all combos for your numbers."""),
  ("Live Loads", "beamload", """# Typical minimum uniform live loads (verify Table 205-1 in your copy)
= Residential (basic)        1.9 kPa
= Offices                    2.4 kPa
= Classrooms                 1.9 kPa
= Corridors / lobbies (1st)  4.8 kPa
= Stairs & exits             4.8 kPa
= Light storage              6.0 kPa
= Ordinary flat roof         1.0 kPa
# Notes
- Live load reduction is allowed for large tributary areas (not for assembly / garages in the same way).
- Convert uniform load to beam load: w = (kPa) x (tributary width)."""),
 ]),
 ("3", "Earthquake Loads", [
  ("Soil Profiles", "soil", """# Why soil matters
Soft soil amplifies shaking and lengthens the period. The soil profile type (SA to SF) sets the seismic coefficients Ca and Cv.
- Classify by average shear-wave velocity (Vs), SPT N or undrained strength.
- If unknown, SD is the default unless geotech data says otherwise.
- SF (liquefiable, peat, very soft clay) requires site-specific study.
# Seismic zones
- Philippines uses Zone 2 (Z = 0.20) and Zone 4 (Z = 0.40) - most of the country is Zone 4.
- Zone 4 also needs near-source factors Na and Nv from fault distance."""),
  ("Occupancy & I", "occ", """# Occupancy categories
- I Essential (hospitals, fire stations, emergency centers)
- II Hazardous facilities
- III Special occupancy (schools, assembly, large occupancy)
- IV Standard (ordinary offices, houses)
# Effect
The importance factor I multiplies base shear: more important building = stronger design.
! Values shown are typical (I = 1.5 / 1.25 / 1.0 / 1.0). Confirm in Table 103-1 / 208-1 of your copy."""),
  ("Design Spectrum", "spectrum", """# Reading the spectrum
Sa is the seismic response vs period T.
- Short buildings (small T): high force, plateau at 2.5Ca.
- Tall / flexible buildings: force falls as Cv/T.
= Ts = Cv / (2.5 Ca)       To = 0.2 Ts
# Approximate period
= T = Ct * hn^(3/4)    (hn in meters)
= Ct = 0.0853 steel moment frame
= Ct = 0.0731 concrete moment frame
= Ct = 0.0488 other systems"""),
  ("Base Shear & Distribution", "baseshear", """# Static force procedure
= V  = Cv*I*W / (R*T)
= V <= 2.5*Ca*I*W / R
= V >= 0.11*Ca*I*W
= Zone 4: V >= 0.8*Z*Nv*I*W / R
- W = seismic weight (dead load + applicable portion of others).
- R = system ductility/overstrength factor (SMRF high, ordinary systems low).
# Vertical distribution
= Ft = 0.07*T*V   (only if T > 0.7 s, max 0.25V)
= Fx = (V - Ft) * wx*hx / sum(wi*hi)
Also check story drift limits (about 0.025 / 0.02 of story height depending on T)."""),
 ]),
 ("4", "Wind Loads", [
  ("Design Wind Pressure", "wind", """# Steps
- Basic wind speed V from the Philippine wind map (3-s gust, m/s).
- Exposure B (urban), C (open), D (coast/water).
- Pick Kz (height), Kzt (hills), Kd (directionality), Importance I.
= qz = 0.613*Kz*Kzt*Kd*V^2*I     (N/m2)
= p  = q*G*Cp - qi*(GCpi)
- Windward face: positive pressure, increasing with height.
- Leeward, side walls and most roof zones: suction.
! 0.9D + W often governs uplift and overturning."""),
  ("MWFRS vs Components", "wind", """# Two pressure sets
- MWFRS: frames/walls that carry wind to the foundation. Uses overall pressure coefficients.
- Components & Cladding (C&C): roof sheets, purlins, windows, fasteners. Use higher local pressures at edges and corners.
# Practical tips
- Roof edges and corners see the largest suction - add fasteners/anchors there.
- Enclosed vs partially enclosed changes GCpi (internal pressure) significantly.
- Check openings: a broken window can raise internal pressure."""),
 ]),
 ("5", "Structural Concrete", [
  ("Beam Flexure", "beam", """# Strength design (ACI 318-14 based)
= a = As*fy / (0.85*fc'*b)      c = a/beta1
= phiMn = phi * As*fy*(d - a/2)
- beta1 = 0.85 for fc' <= 28 MPa, drops 0.05 per 7 MPa, min 0.65.
- Tension-controlled (epsilon_t >= 0.005): phi = 0.90.
- Transition to compression-controlled: phi falls to 0.65.
# Limits
= rho_min = max(0.25*sqrt(fc')/fy , 1.4/fy)
Aim for tension-controlled sections: ductile failure with warning."""),
  ("Shear & Stirrups", "shear", """# Shear strength
= Vc = 0.17*lambda*sqrt(fc')*bw*d      (N, mm, MPa)
= Vs = Av*fy*d / s
= phi*Vn = 0.75*(Vc + Vs)
# Spacing
- Max spacing d/2 (<= 600 mm); d/4 (<= 300 mm) if Vs is large.
- Minimum stirrups usually required when Vu > 0.5*phi*Vc.
- Seismic frames: closely spaced hoops near joints (confinement), 135-degree hooks."""),
  ("Columns", "column", """# Basics
- Longitudinal steel ratio 1% to 8% of gross area (aim for < 4% to avoid congestion).
- Minimum 4 bars (tied), 6 (spiral).
= Pn,max = 0.80*phi*[0.85*fc'*(Ag-Ast) + fy*Ast]  (tied)
= phi = 0.65 tied / 0.75 spiral
# Detailing
- Clear cover ~ 40 mm to ties.
- Ties: min 10 mm dia. for bars up to 32 mm; spacing <= 16 db, 48 dtie, or least dimension.
- Strong-column / weak-beam in seismic design."""),
  ("Slabs & Deflection", "beamload", """# Minimum thickness (fy = 420 MPa, deflection not computed)
= One-way slab:  simply supported L/20 | one end cont. L/24 | both ends L/28 | cantilever L/10
= Beam:          simply supported L/16 | one end cont. L/18.5 | both L/21 | cantilever L/8
# Slab reinforcement
- Min shrinkage & temperature steel about 0.0018 Ag (fy 420).
- Max main-bar spacing: smaller of 3h or 450 mm.
- Two-way slabs: check punching shear at columns."""),
 ]),
 ("6", "Structural Steel", [
  ("Sections & Classes", "steel_i", """# Common shapes
- W (wide-flange) beams/columns, C channels, L angles, HSS tubes, plates.
# Key properties
= Fy ~ 248 MPa (A36), 345 MPa (A572 Gr50)
= E  = 200,000 MPa
= Z (plastic) ~ 1.1-1.15 x S (elastic)
- Compact sections reach full plastic moment; slender elements need local-buckling reductions."""),
  ("Beam Flexure & LTB", "steel_lb", """# Strength zones
- Lb <= Lp: full plastic, Mn = Mp = Fy*Zx.
- Lp < Lb <= Lr: inelastic lateral-torsional buckling.
- Lb > Lr: elastic LTB, Mn = Fcr*Sx.
= phi_b = 0.90      Omega_b = 1.67
# Also check
- Shear: phi_v = 1.00 for most rolled I webs (0.90 otherwise).
- Deflection (live) commonly L/360."""),
  ("Compression Members", "euler", """# Column strength
= Fe = pi^2 * E / (KL/r)^2
= KL/r <= 4.71*sqrt(E/Fy):  Fcr = 0.658^(Fy/Fe) * Fy
= otherwise:                Fcr = 0.877*Fe
= Pn = Fcr * Ag      phi_c = 0.90
- Recommended KL/r <= 200.
- K factors: pinned-pinned 1.0, fixed-fixed 0.65 (use design values 0.7-1.2 for frames)."""),
  ("Bolted Connections", "bolt", """# Limit states to check
- Bolt shear, bearing/tear-out on plate, block shear, net-section rupture.
= phi = 0.75 for rupture / bolts      phi = 0.90 for gross yielding
# Layout rules of thumb
- Min bolt spacing: 2 2/3 d (prefer 3d).
- Edge distance per table (~1.25d to 1.75d).
- Use slip-critical bolts if slip is not acceptable (vibration/fatigue)."""),
 ]),
 ("7", "Masonry", [
  ("Reinforced CHB Walls", "masonry", """# Basics
- Concrete hollow blocks (CHB) with grouted, reinforced cells act as bearing/shear walls (TMS 402 concepts).
# Typical detailing
- Vertical bars in grouted cells, typically 10-12 mm @ 600-800 mm.
- Horizontal bars / bond beams at base, sill, lintel and wall top.
- Tie the wall to columns/slabs; lap bars properly.
- Add stiffener columns for long or tall walls.
! Unreinforced masonry performs poorly in earthquakes - always provide reinforcement."""),
 ]),
 ("8", "Structural Wood", [
  ("Timber Design", "wood", """# Basics
- Wood is anisotropic: strong parallel to grain, weak across it.
- Reference design values are adjusted by:
= CD load duration | CM moisture | Ct temperature | CF size | CL beam stability | Cr repetitive
# Typical checks
- Bending, shear, compression parallel / perpendicular to grain, bearing, deflection.
- Connections (nails, bolts, screws) often govern timber structures.
- Protect from moisture, termites and fire."""),
 ]),
 ("9", "Foundations", [
  ("Footing Design", "footing", """# Process
= qu = Pu / A      (A = footing area)
- Size footing from service loads: A >= P / q_allowable.
- Thickness from shear (one-way at d, punching at d/2).
- Steel from flexure at the column face.
- Minimum concrete cover against soil = 75 mm.
# Allowable bearing capacity
Set by geotechnical report; verify settlement as well as strength."""),
  ("Bearing & Eccentricity", "pressure", """# Pressure distribution
= q = P/A +/- M*c/I = (P/BL)*(1 +/- 6e/B)
- e <= B/6: full contact, trapezoid.
- e > B/6: contact lost; use qmax = 2P / (3L(B/2 - e)).
# Also check
- Overturning (FS >= 1.5 to 2) and sliding (FS >= 1.5).
- Combine seismic/wind with the proper load combination (ASD or LRFD) consistently."""),
 ]),
]

# ======================= PROFESSIONAL EXTENSION TOPICS =======================
CHAPTERS[0][2].append(("Serviceability Limits", "limits", """# Deflection (typical limits - verify ACI 318-14 Table 24.2.2 / your copy)
= Flat roof, no fragile elements          L/180  (live load)
= Floor, live load only                   L/360
= Roof/floor, elements not damaged        L/240  (long-term + live after attachment)
= Roof/floor, elements likely damaged     L/480
# Other serviceability checks
- Wind drift for comfort/cladding (often h/400 to h/500 at service wind).
- Floor vibration: long spans, light floors, rhythmic activity.
- Crack control and cover for coastal / corrosive exposure.
- Creep & shrinkage multiply immediate deflection (see Ch. 5 Cracking & Deflection).
! For cantilevers, use an effective span of about 2x the cantilever length."""))

CHAPTERS[1][2].append(("Tributary Areas", "tributary", """# Slab load to beams
Two-way slabs (L/S <= 2) load beams through 45-degree triangles and trapezoids.
= Triangle (short beam):  M-equiv = w*S/3        V-equiv = w*S/4
= Trapezoid (long beam), m = S/L:
=    M-equiv = w*S*(3 - m^2)/6      V-equiv = (w*S/2)*(1 - m/2)
= One-way slab (L/S > 2): load to long beams  w_beam = w*S/2
- w = slab load (kPa), S = short span, L = long span.
# Column loads
- P = w_total x A_trib x no. of floors + beam/column self weight.
- Apply live-load reduction only as allowed by the code.
! Equivalent UDLs are for analysis shortcuts; for fine design use the actual triangular/trapezoidal loads."""))

CHAPTERS[2][2].extend([
 ("R Factors & Systems", "rfactor", """# Typical R values (UBC-97 / NSCP Table 208-11 - verify)
= SMRF (concrete or steel)         8.5
= Dual: shear wall + SMRF          8.5
= Steel EBF                        7.0
= Steel SCBF                       6.4
= Bldg frame: RC shear wall        5.5
= RC IMRF                          5.5
= Bearing wall: RC shear wall      4.5
= RC OMRF                          3.5
# Using R
- Higher R = lower design force but stricter ductile detailing.
- Check height limits per zone; ordinary systems are usually restricted in Zone 4.
- Dual systems: the moment frame must resist at least 25% of the base shear on its own.
- Overstrength (Omega_o) applies to collectors, and to elements supporting discontinuous systems."""),
 ("Irregularities & Torsion", "torsion", """# Plan irregularities
- Torsional: delta_max > 1.2 x delta_avg at story ends.
- Re-entrant corners, diaphragm discontinuity, out-of-plane offsets, non-parallel systems.
# Vertical irregularities
- Soft story: stiffness < 70% of story above (or < 80% of average of 3 above).
- Weight: story weight > 150% of adjacent story.
- Geometric (setback): plan dimension > 130% of adjacent.
- Weak story: strength < 80% of story above.
# Torsion
= Mt = V * (e + 0.05*b)      b = plan dimension perpendicular to force
- Irregular structures may require dynamic analysis and have restrictions in Zone 4 / tall buildings.
! Fix irregularities early in planning - cheaper than patching with detailing."""),
 ("Drift & P-Delta", "drift", """# Story drift (strength design)
= delta_M = 0.7 * R * delta_s        (delta_s from design-level static forces)
= delta_M <= 0.025*h   if T < 0.7 s
= delta_M <= 0.020*h   if T >= 0.7 s
- Use effective (cracked) stiffness: common values 0.35Ig beams, 0.70Ig columns, 0.35Ig cracked walls.
- Separate adjacent buildings by at least the sum of their delta_M (seismic joints).
# P-Delta
- Consider when secondary / primary moment exceeds about 10%.
= theta = P*delta / (V*h)    keep theta well below 0.1
- Stiffen the system or amplify forces if theta is large."""),
])

CHAPTERS[3][2].append(("Exposure & Kz Profile", "exposure", """# Exposure categories
- B: urban / suburban, closely spaced obstructions.
- C: open terrain, scattered obstructions < 9 m.
- D: flat, unobstructed, coast / water (highest wind).
= Kz = 2.01 * (z/zg)^(2/alpha)       use z >= 4.6 m
= B: alpha 7.0,  zg 365.76 m
= C: alpha 9.5,  zg 274.32 m
= D: alpha 11.5, zg 213.36 m
- Pick exposure for each wind direction; for onshore wind near the coast, D applies when long upwind water / flat fetch exists (verify the fetch rule).
- Topographic effect Kzt applies to isolated hills, ridges and escarpments."""))

CHAPTERS[4][2].extend([
 ("Development & Splices", "devlength", """# Straight tension bars (ACI 318-14 simplified, SI)
= db <= 19 mm:  ld = fy*psi_t*psi_e / (2.1*lambda*sqrt(fc')) * db     (good spacing & cover)
= db >= 22 mm:  ld = fy*psi_t*psi_e / (1.7*lambda*sqrt(fc')) * db
= other cases:  about 1.5 x the above
- psi_t = 1.3 for top bars (>300 mm fresh concrete below); psi_e = 1.5 epoxy; product <= 1.7.
- ld >= 300 mm.
# Hooks and laps
= ldh = 0.24*psi_e*fy / (lambda*sqrt(fc')) * db     >= 8db and 150 mm
= Class B tension lap = 1.3*ld     (min 300 mm)
= Compression lap = 0.071*fy*db    (fy <= 420 MPa), min 300 mm
! Avoid lapping at maximum-moment regions; stagger laps to reduce congestion. See Calculators > Development Length."""),
 ("Punching & Two-Way Slabs", "punch", """# Two-way (punching) shear
= vc = smallest of: 0.33*lambda*sqrt(fc')
=                   0.17*(1+2/beta)*lambda*sqrt(fc')
=                   0.083*(alpha_s*d/bo + 2)*lambda*sqrt(fc')        MPa
= phi*Vc = 0.75 * vc * bo * d
- bo = perimeter at d/2 from column faces; beta = long/short side of column.
- alpha_s = 40 interior, 30 edge, 20 corner columns.
- Remedies: drop panel, column capital, shear studs, thicker slab, larger column.
- Unbalanced moment is partly transferred by shear (gamma_v) - add that stress.
- Integrity bars through column are needed to avoid progressive collapse."""),
 ("Cracking & Deflection", "momcurv", """# Effective moment of inertia
= Ie = (Mcr/Ma)^3*Ig + [1 - (Mcr/Ma)^3]*Icr  <= Ig
= Mcr = fr*Ig/yt          fr = 0.62*lambda*sqrt(fc')
# Long-term deflection
= additional = lambda_D x immediate,   lambda_D = xi / (1 + 50*rho')
= xi = 2.0 (>=5 yr) | 1.4 (12 mo) | 1.2 (6 mo) | 1.0 (3 mo)
- Total = immediate (D+L) + long-term (sustained part of load).
- Continuous members: average Ie at critical sections.
- Compression steel (rho') reduces creep deflection."""),
 ("Shear Walls", "shearwall", """# In-plane shear (ACI 318-14 18.10 style)
= Vn = Acv*(alpha_c*lambda*sqrt(fc') + rho_t*fy)   <= 0.83*Acv*sqrt(fc')
= alpha_c = 0.25 (hw/lw <= 1.5) ... 0.17 (hw/lw >= 2.0), interpolate
- Min web steel ratio 0.0025 each way; two curtains if Vu > 0.17*Acv*sqrt(fc').
- Boundary elements: needed when compression strain/stress is high (c >= lw/(600*delta_u/hw) or stress > 0.2fc').
- Plastic hinge region about lw (or Mu/4Vu) at base: provide confinement.
- Flexure: treat as a column with distributed bars (P-M interaction).
- Coupling beams between wall piers: diagonal reinforcement for low aspect ratios."""),
 ("Special Moment Frames", "smrf", """# Detailing for ductility (ACI 318-14 Ch. 18 style)
- Beam: bw >= min(0.3h, 250 mm), clear span >= 4d.
- Hoops over 2h from column face: s <= min(d/4, 6db, 150 mm); first hoop <= 50 mm.
- Positive moment strength at face >= 50% of negative; any section >= 25% of max.
- Strong column / weak beam: sum(Mnc) >= 1.2 * sum(Mnb).
- Column end zone lo >= max(h, clear/6, 450 mm): s <= min(h/4, 6db, so), so = 100 to 150 mm.
- Joint shear: Vn = 1.7 (interior) | 1.2 (exterior) | 1.0 (others) x lambda*sqrt(fc')*Aj.
- 135-degree hooks on hoops; anchor beam bars into joint with standard hooks.
! Concrete strength min 21 MPa for special seismic systems; grade of steel limits apply (e.g., fy <= 420)."""),
])

CHAPTERS[5][2].extend([
 ("Welds", "weld", """# Fillet welds (AISC 360-10)
= Rn = Fnw * Awe     Fnw = 0.60*FEXX     Awe = 0.707*a*L
= phi = 0.75
- E70 (FEXX ~ 480 MPa): phi*Rn ~ 153*a  N per mm weld length (a = leg in mm).
# Minimum leg size (thicker part joined)
= up to 6 mm: 3 | 6-13 mm: 5 | 13-19 mm: 6 | over 19 mm: 8   (mm)
- Max leg: plate thickness (if < 6 mm) else t - 2 mm.  Min effective length >= 4a.
- Check base metal: shear yielding / rupture along the weld.
! Seismic welds need proper filler toughness, procedure qualification and NDT."""),
 ("Braced Frames & EBF", "brace", """# Concentrically braced (SCBF / OCBF)
- Braces yield in tension and buckle in compression: balance both directions.
- SCBF slenderness KL/r <= 4*sqrt(E/Fy)  (~96 for Fy 345).
- Gusset plates: designed for brace expected strength; allow 2t clearance for rotation.
- Chevron: beam must resist unbalanced vertical load after brace buckles.
# Eccentrically braced (EBF)
- Link of length e yields in shear (short link) = very ductile.
- Beam outside link, braces and columns are capacity-designed for link overstrength.
- Web stiffeners in links per AISC 341.
! Seismic provisions (AISC 341) govern - NSCP references them for seismic force-resisting steel systems."""),
])

CHAPTERS[8][2].extend([
 ("Retaining Walls", "retaining", """# Rankine active pressure (level backfill)
= Ka = (1 - sin(phi)) / (1 + sin(phi))
= Pa = 0.5*Ka*gamma*H^2     acts at H/3
= Surcharge q:  Pq = Ka*q*H  acts at H/2
# Stability (service loads)
= FS overturning = Mr / Mo >= 2.0
= FS sliding = (mu*SumV + Pp) / Pa >= 1.5     mu ~ tan(2/3*phi)
= Resultant within middle third (e <= B/6);  q_max <= q_allowable
# Structural design
- Stem: cantilever from base; heel bends up (soil weight); toe bends up (bearing pressure).
- Always provide drainage (weep holes / drain behind wall).
! See Calculators > Retaining Wall Stability for a quick check."""),
 ("Pile Foundations", "pile", """# Capacity
= Qu = Qs + Qb        (skin friction + end bearing)
= Qallow = Qu / FS    (FS ~ 2.5 to 3, from load test / geotech)
# Design notes
- Spacing >= 2.5 to 3 D center-to-center; check group efficiency and block failure in clays.
- Pile cap: flexure, one-way shear, punching (column and piles).
- Lateral / seismic: pile-head fixity, ductile cap connection, liquefaction, negative skin friction.
- Verify by static load tests / PDA; confirm integrity (PIT / CSL) for bored piles."""),
])

CHAPTERS.append(("A", "Design Aids", [
 ("Rebar Table", "rebar", """# Deformed bars (nominal)
= dia   area(mm2)  mass(kg/m)
= 10      78.5      0.617
= 12     113.1      0.888
= 16     201.1      1.578
= 20     314.2      2.466
= 25     490.9      3.853
= 28     615.8      4.834
= 32     804.2      6.313
= 36    1017.9      7.990
- Grades: 230 / 275 / 415 MPa (Gr 33 / 40 / 60).
- Quick: As = n*0.7854*d^2 ; mass = 0.00617*d^2 kg/m (d in mm).
- Clear spacing between bars >= max(db, 25 mm, 4/3 dagg)."""),
 ("Material Properties", "stressstrain", """# Concrete
= Ec = 4700*sqrt(fc')  MPa        fr = 0.62*lambda*sqrt(fc')  MPa
= Unit weight 24 kN/m3 (RC) | Poisson 0.2 | thermal ~ 10e-6 /C
= Min fc' 17 MPa (general), 21 MPa (special seismic systems)
# Steel
= Es = 200,000 MPa | rebar fy 230 / 275 / 415 MPa
= A36: Fy 248, Fu 400-550 | A572 Gr50: Fy 345, Fu 450 (MPa)
= Unit weight 77 kN/m3 | thermal ~ 12e-6 /C"""),
 ("Units & Conversions", None, """# Force / stress
= 1 kN = 0.2248 kip = 101.97 kgf
= 1 kip = 4.448 kN
= 1 kPa = 20.885 psf = 0.145 psi
= 1 MPa = 145.04 psi = 10.197 kgf/cm2
= 1 ksi = 6.895 MPa
# Moment / distributed
= 1 kN-m = 0.7376 kip-ft
= 1 kN/m = 0.0685 kip/ft
# Length
= 1 m = 3.2808 ft | 1 in = 25.4 mm
! The Calculators tab has a quick unit converter."""),
 ("Peer-Review Checklist", "process", """# Design basis
- Occupancy / importance, site class, wind speed, materials & grades documented.
- Geotechnical report: bearing, settlement, groundwater, liquefaction.
# Loads & analysis
- D, SDL, L (with reduction), Lr, W, E, soil, uplift; LRFD & service combinations.
- Seismic mass source, accidental torsion, irregularity checks, modal mass >= 90%.
- Drift (strength & service), P-Delta, stiffness modifiers.
# Members
- Beams: flexure, shear, torsion, deflection.  Columns: P-M-M, slenderness, confinement.
- Slabs: punching, deflection.  Connections: development, laps, base plates, anchors.
# Drawings & construction
- Typical details, general notes (grades, cover, laps), schedules, shoring / sequence.
- Special inspection & testing; coordinate MEP openings and sleeves.
- Independent peer review and calculation sign-off."""),
]))

# ------------------------------------------------------------- calculators
def calc_vb(v):
    T = v["Ct"] * v["hn"] ** .75; I, W, R = v["I"], v["W"], v["R"]
    V = v["Cv"] * I * W / (R * T); Vmax = 2.5 * v["Ca"] * I * W / R; Vmin = .11 * v["Ca"] * I * W
    Vz = .8 * v["Z"] * v["Nv"] * I * W / R if v["Z"] >= .4 else 0
    Vd = max(min(V, Vmax), Vmin, Vz); Ft = 0 if T <= .7 else min(.07 * T * Vd, .25 * Vd)
    return (f"T  = Ct·hn^0.75 = {T:.3f} s\nV (Cv·I·W/RT)   = {V:,.1f} kN\nVmax (2.5CaIW/R) = {Vmax:,.1f} kN\n"
            f"Vmin (0.11CaIW)  = {Vmin:,.1f} kN\nZone4 min        = {Vz:,.1f} kN\n\nDESIGN V = {Vd:,.1f} kN  ({Vd / W * 100:.1f}% of W)\nFt (top)  = {Ft:,.1f} kN")

def calc_wind(v):
    q = .613 * v["Kz"] * v["Kzt"] * v["Kd"] * v["V"] ** 2 * v["I"]
    p = q * v["G"] * v["Cp"] - q * v["GCpi"]
    return f"qz = {q:,.1f} N/m² = {q / 1000:.3f} kPa\np  = q·G·Cp − q·GCpi = {p:,.1f} N/m² = {p / 1000:.3f} kPa\n(+ toward surface, − suction)"

def calc_beam(v):
    b, d, fc, fy, As = v["b"], v["d"], v["fc"], v["fy"], v["As"]
    b1 = .85 if fc <= 28 else max(.65, .85 - .05 * (fc - 28) / 7)
    a = As * fy / (.85 * fc * b); cc = a / b1; et = .003 * (d - cc) / cc; ey = fy / 200000
    phi = min(.9, max(.65, .65 + .25 * (et - ey) / .003)); Mn = As * fy * (d - a / 2) / 1e6
    rho = As / (b * d); rmin = max(.25 * fc ** .5 / fy, 1.4 / fy)
    st = "TENSION-CONTROLLED (ductile) ✔" if et >= ey + .003 else "transition / compression - redesign recommended ⚠"
    return (f"β1 = {b1:.3f}   a = {a:.1f} mm   c = {cc:.1f} mm\nεt = {et:.5f}   φ = {phi:.3f}\n{st}\n\nMn  = {Mn:,.1f} kN·m\nφMn = {phi * Mn:,.1f} kN·m\n\n"
            f"ρ = {rho:.5f}   ρmin = {rmin:.5f}   {'OK ✔' if rho >= rmin else 'below ρmin ⚠'}")

def calc_combo(v):
    D, L, Lr, W, E, f1 = v["D"], v["L"], v["Lr"], v["W"], v["E"], v["f1"]
    r = [("1.4D", 1.4 * D), ("1.2D+1.6L+0.5Lr", 1.2 * D + 1.6 * L + .5 * Lr), ("1.2D+1.6Lr+f1L", 1.2 * D + 1.6 * Lr + f1 * L),
         ("1.2D+1.6Lr+0.5W", 1.2 * D + 1.6 * Lr + .5 * W), ("1.2D+1.0W+f1L+0.5Lr", 1.2 * D + W + f1 * L + .5 * Lr),
         ("1.2D+1.0E+f1L", 1.2 * D + E + f1 * L), ("0.9D+1.0W", .9 * D + W), ("0.9D+1.0E", .9 * D + E)]
    g = max(r, key=lambda t: abs(t[1]))
    return "\n".join(f"{n:<22}{x:>12,.2f}" for n, x in r) + f"\n\nGOVERNING: {g[0]} = {g[1]:,.2f}\n(enter W/E with sign; run again with − to check reversal)"

CALCS = [
 ("Base Shear", [("Ca", "Ca", .44), ("Cv", "Cv", .64), ("I", "Importance I", 1.0), ("R", "R", 8.5), ("W", "Seismic weight W (kN)", 10000),
                 ("hn", "Height hn (m)", 20), ("Ct", "Ct (0.0731 RC frame)", .0731), ("Z", "Zone factor Z", .4), ("Nv", "Near-source Nv", 1.0)], calc_vb,
  "Static force procedure. Get Ca, Cv from the soil/zone tables in your copy."),
 ("Wind Pressure", [("V", "Basic wind speed V (m/s)", 70), ("Kz", "Kz", .85), ("Kzt", "Kzt", 1.0), ("Kd", "Kd", .85), ("I", "Importance I", 1.0),
                    ("G", "Gust factor G", .85), ("Cp", "Cp", .8), ("GCpi", "GCpi", .18)], calc_wind, "q = 0.613KzKztKdV²I. Use Cp sign for surface (−0.5 leeward, etc.)."),
 ("RC Beam", [("b", "b (mm)", 300), ("d", "d (mm)", 450), ("fc", "fc' (MPa)", 28), ("fy", "fy (MPa)", 420), ("As", "As (mm²)", 1800)], calc_beam,
  "Singly reinforced rectangular beam flexural capacity."),
 ("Load Combos", [("D", "D", 100), ("L", "L", 50), ("Lr", "Lr / R", 0), ("W", "W (signed)", 20), ("E", "E (signed)", 40), ("f1", "f1 (1.0 or 0.5)", .5)], calc_combo,
  "LRFD combinations - any consistent unit (kN, kN·m, kPa)."),
]

# ======================= PROFESSIONAL EXTENSION CALCULATORS =======================
def conv(x):
    try: return float(x)
    except ValueError: return x

def calc_dev(v):
    db, fy, fc, lam = v["db"], v["fy"], v["fc"], v["lam"]; k = min(v["pt"] * v["pe"], 1.7); sq = lam * fc ** .5
    den = (2.1 if db <= 19 else 1.7) if v["case"] == 1 else (1.4 if db <= 19 else 1.1)
    ld = max(fy * k / (den * sq) * db, 300); ldh = max(.24 * v["pe"] * fy / sq * db, 8 * db, 150)
    ldc = max(max(.24 * fy / sq, .043 * fy) * db, 200); lapc = max(.071 * fy * db, 300) if fy <= 420 else max((.13 * fy - 24) * db, 300)
    return (f"ψt·ψe used = {k:.2f}   (limit 1.7)\n\nTension  ld        = {ld:,.0f} mm  ({ld / db:.0f} db)\nClass B tension lap = {max(1.3 * ld, 300):,.0f} mm\n"
            f"Std hook ldh       = {ldh:,.0f} mm\nCompression ldc    = {ldc:,.0f} mm\nCompression lap    = {lapc:,.0f} mm\n\nSimplified ACI 318-14 formulas; confirm with full equation if needed.")

def calc_punch(v):
    c1, c2, d, fc, lam, Vu = v["c1"], v["c2"], v["d"], v["fc"], v["lam"], v["Vu"]
    bo = 2 * (c1 + d) + 2 * (c2 + d); beta = max(c1, c2) / min(c1, c2); sq = lam * fc ** .5
    opts = [.33 * sq, .17 * (1 + 2 / beta) * sq, .083 * (v["as"] * d / bo + 2) * sq]; vc = min(opts); pv = .75 * vc * bo * d / 1000
    return (f"bo = {bo:,.0f} mm   β = {beta:.2f}\nvc options: {opts[0]:.3f} / {opts[1]:.3f} / {opts[2]:.3f} MPa\nGoverning vc = {vc:.3f} MPa\n\n"
            f"φVc = {pv:,.1f} kN\nVu  = {Vu:,.1f} kN\nDCR = {Vu / pv:.2f}   {'OK ✔' if Vu <= pv else 'FAILS ⚠'}")

def calc_ltb(v):
    E = 200000; Fy, Zx, Sx, ry, rts, J, ho, Lb, Cb = (v[k] for k in ("Fy", "Zx", "Sx", "ry", "rts", "J", "ho", "Lb", "Cb"))
    Mp = Fy * Zx; r = J / (Sx * ho); Lp = 1.76 * ry * (E / Fy) ** .5
    Lr = 1.95 * rts * E / (.7 * Fy) * math.sqrt(r + math.sqrt(r * r + 6.76 * (.7 * Fy / E) ** 2))
    if Lb <= Lp: Mn, z = Mp, "Plastic (Lb ≤ Lp)"
    elif Lb <= Lr: Mn, z = min(Cb * (Mp - (Mp - .7 * Fy * Sx) * (Lb - Lp) / (Lr - Lp)), Mp), "Inelastic LTB"
    else: Mn, z = min(Cb * math.pi ** 2 * E / (Lb / rts) ** 2 * math.sqrt(1 + .078 * r * (Lb / rts) ** 2) * Sx, Mp), "Elastic LTB"
    return f"Mp = {Mp / 1e6:,.1f} kN·m\nLp = {Lp / 1000:.2f} m   Lr = {Lr / 1000:.2f} m\nZone: {z}\n\nMn  = {Mn / 1e6:,.1f} kN·m\nφbMn = {.9 * Mn / 1e6:,.1f} kN·m  (φb = 0.90)\n\nSection values are illustrative - enter your own W-shape properties (mm units)."

def calc_ret(v):
    H, tb, B, toe, ts, gs, ph, gc = v["H"], v["tb"], v["B"], v["toe"], v["ts"], v["gs"], math.radians(v["phi"]), 24.0
    Ka = (1 - math.sin(ph)) / (1 + math.sin(ph)); Hs = H - tb; heel = B - toe - ts
    Pa = .5 * Ka * gs * H ** 2 + Ka * v["q"] * H; Mo = .5 * Ka * gs * H ** 2 * H / 3 + Ka * v["q"] * H * H / 2
    W = [(ts * Hs * gc, toe + ts / 2), (B * tb * gc, B / 2), (heel * Hs * gs, toe + ts + heel / 2), (v["q"] * heel, toe + ts + heel / 2)]
    SV = sum(a for a, _ in W); Mr = sum(a * x for a, x in W); mu = math.tan(2 * ph / 3)
    fo, fs = Mr / Mo, mu * SV / Pa; xb = (Mr - Mo) / SV; e = B / 2 - xb
    qmax = SV / B * (1 + 6 * e / B) if abs(e) <= B / 6 else 2 * SV / (3 * xb)
    return (f"Ka = {Ka:.3f}   Pa = {Pa:.1f} kN/m   Mo = {Mo:.1f} kN·m/m\nΣV = {SV:.1f} kN/m   Mr = {Mr:.1f} kN·m/m\n\n"
            f"FS overturning = {fo:.2f}  {'OK ✔' if fo >= 2 else '< 2.0 ⚠'}\nFS sliding     = {fs:.2f}  {'OK ✔' if fs >= 1.5 else '< 1.5 ⚠'} (no passive)\n"
            f"e = {e:.3f} m  (B/6 = {B / 6:.3f})  {'OK ✔' if abs(e) <= B / 6 else 'outside middle third ⚠'}\nq_max ≈ {qmax:.1f} kPa  (compare with allowable)")

def calc_foot(v):
    B = math.ceil(math.sqrt(v["P"] / v["qa"]) * 10) / 10; qu = v["Pu"] / B ** 2; c, fc = v["c"], v["fc"]; sq = fc ** .5
    for d in range(150, 2000, 5):
        bo = 4 * (c + d); Vu2 = v["Pu"] - qu * ((c + d) / 1000) ** 2; vc = min(.33, .51, .083 * (40 * d / bo + 2)) * sq
        Vu1 = qu * B * (B / 2 - c / 2000 - d / 1000)
        if .75 * vc * bo * d / 1000 >= Vu2 and .75 * .17 * sq * B * d >= Vu1: break
    return (f"Required area = {v['P'] / v['qa']:.2f} m²  → square B = {B:.1f} m\nqu = Pu / B² = {qu:.1f} kPa\n\nMin d (punching & one-way) = {d} mm\n"
            f"Suggested h ≈ {math.ceil((d + 100) / 50) * 50} mm (75 mm cover + bar)\n\nFlexure steel & min. thickness (≥150 mm above bars) not included.")

def calc_kz(v):
    a, zg = {1: (7, 365.76), 2: (9.5, 274.32), 3: (11.5, 213.36)}[int(v["ex"])]
    kz = 2.01 * (max(v["z"], 4.6) / zg) ** (2 / a); q = .613 * kz * v["Kzt"] * v["Kd"] * v["V"] ** 2 * v["I"]
    return f"Exposure {'BCD'[int(v['ex']) - 1]}:  Kz = {kz:.3f}\nqz = {q:,.0f} N/m² = {q / 1000:.3f} kPa"

def calc_drift(v):
    dm = .7 * v["R"] * v["ds"]; lim = (.025 if v["T"] < .7 else .02) * v["h"]
    return f"ΔM = 0.7·R·Δs = {dm:.1f} mm\nLimit = {lim:.1f} mm  ({'0.025h' if v['T'] < .7 else '0.020h'})\nRatio = {dm / lim:.2f}   {'OK ✔' if dm <= lim else 'EXCEEDS ⚠'}\nDrift ratio = {dm / v['h'] * 100:.2f}% of story height"

def calc_dist(v):
    W = [float(x) for x in str(v["Ws"]).split(",")]; H = [float(x) for x in str(v["Hs"]).split(",")]; V, T = v["V"], v["T"]
    Ft = 0 if T <= .7 else min(.07 * T * V, .25 * V); s = sum(w * h for w, h in zip(W, H)); F = [(V - Ft) * w * h / s for w, h in zip(W, H)]; F[-1] += Ft
    Vx, run = [0] * len(F), 0
    for i in range(len(F) - 1, -1, -1): run += F[i]; Vx[i] = run
    lines = ["Lvl     wi       hi        Fx     Story V"] + [f"{i + 1:<4}{W[i]:>8.0f}{H[i]:>8.1f}{F[i]:>10.1f}{Vx[i]:>11.1f}" for i in range(len(F))]
    return "\n".join(lines) + f"\n\nFt = {Ft:.1f} kN   ΣF = {sum(F):.1f} kN\nOverturning moment at base = {sum(f * h for f, h in zip(F, H)):,.1f} kN·m\n(weights bottom→top, heights measured from base)"

def calc_units(v):
    x = v["x"]
    return "\n".join(f"{x:g} {a} = {x * k:,.4g} {b}" for a, b, k in (("kN", "kip", .2248), ("kip", "kN", 4.448), ("kPa", "psf", 20.885), ("psf", "kPa", .04788),
            ("MPa", "psi", 145.04), ("MPa", "kgf/cm²", 10.197), ("kN·m", "kip·ft", .7376), ("kip·ft", "kN·m", 1.3558), ("kN/m", "kip/ft", .0685), ("m", "ft", 3.2808), ("mm", "in", .03937)))

CALCS += [
 ("Development Length & Laps", [("db", "Bar dia db (mm)", 20), ("fy", "fy (MPa)", 415), ("fc", "fc' (MPa)", 28), ("lam", "λ", 1.0), ("pt", "ψt (1.3 top bars)", 1.0),
     ("pe", "ψe (1.0 uncoated)", 1.0), ("case", "Case 1 good spacing/cover, 2 other", 1)], calc_dev, "Simplified ACI 318-14 development, hook and lap lengths (SI)."),
 ("Punching Shear", [("c1", "Column c1 (mm)", 400), ("c2", "Column c2 (mm)", 400), ("d", "Eff. depth d (mm)", 250), ("fc", "fc' (MPa)", 28), ("lam", "λ", 1.0),
     ("as", "αs (40 int / 30 edge / 20 corner)", 40), ("Vu", "Vu (kN)", 600)], calc_punch, "Two-way shear at critical section d/2 from column (no moment transfer)."),
 ("Steel Beam (LTB)", [("Fy", "Fy (MPa)", 345), ("Zx", "Zx (mm³)", 629000), ("Sx", "Sx (mm³)", 549000), ("ry", "ry (mm)", 22), ("rts", "rts (mm)", 26), ("J", "J (mm⁴)", 78000),
     ("ho", "ho (mm)", 300), ("Lb", "Unbraced Lb (mm)", 3000), ("Cb", "Cb", 1.0)], calc_ltb, "AISC 360-10 Ch. F2 doubly-symmetric compact I-shapes. Defaults are illustrative only."),
 ("Retaining Wall", [("H", "Total height H (m)", 3.0), ("tb", "Base thickness (m)", .4), ("B", "Base width B (m)", 2.2), ("toe", "Toe length (m)", .5), ("ts", "Stem thickness (m)", .3),
     ("gs", "Soil γ (kN/m³)", 18), ("phi", "Soil φ (deg)", 30), ("q", "Surcharge q (kPa)", 10)], calc_ret, "Rankine stability per metre of wall (level backfill, no passive resistance)."),
 ("Square Footing Sizing", [("P", "Service load P (kN)", 800), ("Pu", "Factored load Pu (kN)", 1150), ("qa", "Allowable q (kPa)", 150), ("c", "Column size c (mm)", 400), ("fc", "fc' (MPa)", 28)],
     calc_foot, "Preliminary concentric square footing - sizes plan and minimum depth for shear."),
 ("Kz & Velocity Pressure", [("z", "Height z (m)", 20), ("ex", "Exposure (1=B, 2=C, 3=D)", 2), ("V", "V (m/s)", 70), ("Kzt", "Kzt", 1.0), ("Kd", "Kd", .85), ("I", "Importance I", 1.0)],
     calc_kz, "Velocity pressure at height z."),
 ("Story Drift Check", [("ds", "Elastic Δs (mm)", 12), ("R", "R", 8.5), ("h", "Story height h (mm)", 3500), ("T", "Period T (s)", .8)], calc_drift, "ΔM = 0.7RΔs vs code limit."),
 ("Seismic Story Forces", [("V", "Base shear V (kN)", 1500), ("T", "T (s)", .8), ("Ws", "Floor weights, kN (bottom→top)", "3000,3000,3000,2500"),
     ("Hs", "Heights from base, m", "3.5,7.0,10.5,14.0")], calc_dist, "Vertical distribution of base shear, story shears and overturning moment."),
 ("Unit Converter", [("x", "Value", 1)], calc_units, "Enter a number; all common conversions are listed."),
]

# --------------------------------------------------------------------- GUI
class TopicView(ttk.Frame):
    def __init__(s, parent, key, content, uid=""):
        super().__init__(parent); s.uid = uid
        bar = tk.Frame(s, bg="#eceff1"); bar.pack(side="bottom", fill="x")
        s.star = tk.Button(bar, relief="flat", bg="#eceff1", font=("Segoe UI", 10, "bold"), command=s.toggle, cursor="hand2"); s.star.pack(side="left", padx=6)
        tk.Label(bar, text="My notes:", bg="#eceff1").pack(side="left")
        s.nt = tk.Text(bar, height=3, font=("Segoe UI", 10), relief="flat"); s.nt.pack(side="left", fill="x", expand=True, padx=6, pady=4)
        s.nt.insert("1.0", DB["notes"].get(uid, "")); s.nt.bind("<KeyRelease>", s.savenote); s.refresh()
        pn = tk.PanedWindow(s, orient="horizontal", sashwidth=6, bg="#cfd8dc"); pn.pack(fill="both", expand=True)
        lf = ttk.Frame(pn); sb = ttk.Scrollbar(lf)
        t = tk.Text(lf, wrap="word", width=52, font=("Segoe UI", 11), bg="#fffdf8", padx=14, pady=10, relief="flat", yscrollcommand=sb.set)
        sb.config(command=t.yview); sb.pack(side="right", fill="y"); t.pack(fill="both", expand=True)
        t.tag_config("h", font=("Segoe UI", 13, "bold"), foreground=NAVY, spacing1=10, spacing3=4)
        t.tag_config("b", lmargin1=14, lmargin2=28, spacing1=2)
        t.tag_config("f", font=("Consolas", 10), background="#eaf2f8", lmargin1=10, lmargin2=10)
        t.tag_config("w", foreground=RED, font=("Segoe UI", 10, "bold"), spacing1=8)
        for ln in content.strip().split("\n"):
            if ln.startswith("# "): t.insert("end", ln[2:] + "\n", "h")
            elif ln.startswith("- "): t.insert("end", "•  " + ln[2:] + "\n", "b")
            elif ln.startswith("= "): t.insert("end", ln[2:] + "\n", "f")
            elif ln.startswith("! "): t.insert("end", "⚠ " + ln[2:] + "\n", "w")
            else: t.insert("end", ln + "\n")
        t.config(state="disabled")
        s.cv = tk.Canvas(pn, bg="white", highlightthickness=0); pn.add(lf, minsize=340); pn.add(s.cv, minsize=380)
        s.fn = DIAGRAMS.get(key, lambda c, w, h: txt(c, w / 2, h / 2, "Reference table - see text", "#888", 12)); s.cv.bind("<Configure>", s.draw)

    def refresh(s): s.star.config(text="★ Bookmarked" if s.uid in DB["marks"] else "☆ Bookmark", fg=ACC if s.uid in DB["marks"] else "#555")
    def toggle(s):
        DB["marks"].remove(s.uid) if s.uid in DB["marks"] else DB["marks"].append(s.uid); save_db(); s.refresh()
    def savenote(s, e=None):
        DB["notes"][s.uid] = s.nt.get("1.0", "end").strip(); save_db()

    def draw(s, e=None):
        s.cv.delete("all"); w, h = s.cv.winfo_width(), s.cv.winfo_height()
        if w > 50 and h > 50: s.fn(s.cv, w, h)

class Calc(ttk.Frame):
    def __init__(s, parent, fields, fn, note):
        super().__init__(parent, padding=14); s.fn = fn; s.v = {}
        ttk.Label(s, text=note, wraplength=380, foreground="#555").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        for i, (k, lab, d) in enumerate(fields, 1):
            ttk.Label(s, text=lab).grid(row=i, column=0, sticky="w", pady=2)
            s.v[k] = tk.StringVar(value=str(d)); ttk.Entry(s, textvariable=s.v[k], width=14).grid(row=i, column=1, sticky="w", padx=8)
        bf = ttk.Frame(s); bf.grid(row=len(fields) + 1, column=0, columnspan=2, pady=12, sticky="w")
        ttk.Button(bf, text="Compute  ▶", command=s.run).pack(side="left")
        ttk.Button(bf, text="Copy result", command=lambda: (s.clipboard_clear(), s.clipboard_append(s.out.get("1.0", "end")))).pack(side="left", padx=6)
        s.out = tk.Text(s, width=58, height=18, font=("Consolas", 10), bg="#fffdf5", state="disabled")
        s.out.grid(row=0, column=2, rowspan=len(fields) + 2, padx=20, sticky="n")

    def run(s):
        try: r = s.fn({k: conv(x.get()) for k, x in s.v.items()})
        except Exception as ex: r = f"Input error: {ex}"
        s.out.config(state="normal"); s.out.delete("1.0", "end"); s.out.insert("end", r); s.out.config(state="disabled")

class App(tk.Tk):
    def __init__(s):
        super().__init__(); s.title("NSCP 2015 Interactive Design Guide"); s.geometry("1320x780"); s.minsize(1000, 600)
        st = ttk.Style(s)
        try: st.theme_use("clam")
        except tk.TclError: pass
        st.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(12, 6))
        hd = tk.Frame(s, bg=NAVY); hd.pack(fill="x")
        tk.Label(hd, text="NSCP 2015  •  Design Guide", bg=NAVY, fg="white", font=("Segoe UI", 17, "bold")).pack(side="left", padx=16, pady=10)
        tk.Label(hd, text="National Structural Code of the Philippines, Vol. 1 (7th Ed.)", bg=NAVY, fg="#aab7b8").pack(side="left")
        s.q = tk.StringVar(); e = tk.Entry(hd, textvariable=s.q, width=26, font=("Segoe UI", 11)); e.pack(side="right", padx=16)
        e.bind("<Return>", lambda ev: s.search()); tk.Label(hd, text="🔍 Search topics:", bg=NAVY, fg="white").pack(side="right")
        bd = tk.Frame(s); bd.pack(fill="both", expand=True)
        s.side = tk.Frame(bd, bg="#243b55", width=250); s.side.pack(side="left", fill="y"); s.side.pack_propagate(False)
        s.main = tk.Frame(bd, bg="#f4f6f8"); s.main.pack(side="left", fill="both", expand=True)
        s.btns = {}
        s._btn("home", "🏠  Home", s.home)
        for i, (n, t, _) in enumerate(CHAPTERS): s._btn(i, f"Ch. {n}   {t}", lambda i=i: s.chapter(i))
        s._btn("calc", "🧮  Calculators", s.calcs)
        s._btn("marks", "⭐  Bookmarks", s.bookmarks)
        s.home()

    def _btn(s, key, text, cmd):
        b = tk.Button(s.side, text=text, anchor="w", bg="#243b55", fg="white", activebackground=ACC, activeforeground="white",
                      relief="flat", font=("Segoe UI", 11), padx=16, pady=5, command=cmd, cursor="hand2")
        b.pack(fill="x", pady=1); s.btns[key] = b

    def _sel(s, key):
        for k, b in s.btns.items(): b.config(bg=ACC if k == key else "#243b55")
        for w in s.main.winfo_children(): w.destroy()

    def home(s):
        s._sel("home")
        tk.Label(s.main, text="Welcome, engineer 👷", font=("Segoe UI", 20, "bold"), bg="#f4f6f8", fg=NAVY).pack(anchor="w", padx=24, pady=(20, 4))
        tk.Label(s.main, justify="left", bg="#f4f6f8", font=("Segoe UI", 11), fg="#444", wraplength=900,
                 text="Pick a chapter on the left (or a card below). Each topic has a plain-language explanation on the left and a diagram on the right. "
                      "Use ★ to bookmark, add notes per topic, and the 🔍 box to search all content. Use Calculators for quick checks.\n\n⚠ This is a study aid that simplifies the code. Verify every value and clause number with the official NSCP 2015 before design.").pack(anchor="w", padx=24)
        g = tk.Frame(s.main, bg="#f4f6f8"); g.pack(anchor="w", padx=24, pady=20)
        for i, (n, t, tp) in enumerate(CHAPTERS):
            tk.Button(g, text=f"Chapter {n}\n{t}\n{len(tp)} topic(s)", width=24, height=4, bg=PAL[i % 6], relief="flat", font=("Segoe UI", 11, "bold"),
                      cursor="hand2", command=lambda i=i: s.chapter(i)).grid(row=i // 3, column=i % 3, padx=8, pady=8)

    def chapter(s, i, sel=0):
        s._sel(i); n, t, topics = CHAPTERS[i]
        tk.Label(s.main, text=f"Chapter {n} — {t}", font=("Segoe UI", 16, "bold"), bg="#f4f6f8", fg=NAVY).pack(anchor="w", padx=16, pady=(12, 4))
        row = tk.Frame(s.main, bg="#f4f6f8"); row.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        lb = tk.Listbox(row, width=27, font=("Segoe UI", 11), activestyle="none", exportselection=False, selectbackground=ACC, relief="flat", highlightthickness=0)
        lb.pack(side="left", fill="y")
        for nm, _, _ in topics: lb.insert("end", "  " + nm)
        host = tk.Frame(row); host.pack(side="left", fill="both", expand=True, padx=(8, 0))
        def show(e=None):
            if not lb.curselection(): return
            for w in host.winfo_children(): w.destroy()
            nm, k, ct = topics[lb.curselection()[0]]; TopicView(host, k, ct, f"{n}:{nm}").pack(fill="both", expand=True)
        lb.bind("<<ListboxSelect>>", show); lb.selection_set(sel); show()

    def calcs(s):
        s._sel("calc")
        tk.Label(s.main, text="Quick Calculators", font=("Segoe UI", 16, "bold"), bg="#f4f6f8", fg=NAVY).pack(anchor="w", padx=16, pady=(12, 4))
        cb = ttk.Combobox(s.main, values=[x[0] for x in CALCS], state="readonly", width=34, font=("Segoe UI", 11)); cb.pack(anchor="w", padx=16, pady=4)
        box = tk.Frame(s.main); box.pack(fill="both", expand=True, padx=12, pady=8)
        def pick(e=None):
            for w in box.winfo_children(): w.destroy()
            _, f, fn, note = CALCS[cb.current()]; Calc(box, f, fn, note).pack(fill="both", expand=True)
        cb.bind("<<ComboboxSelected>>", pick); cb.current(0); pick()

    def _list(s, title, items):
        s._sel(None); tk.Label(s.main, text=title, font=("Segoe UI", 16, "bold"), bg="#f4f6f8", fg=NAVY).pack(anchor="w", padx=16, pady=12)
        if not items: tk.Label(s.main, text="Nothing here yet.", bg="#f4f6f8", font=("Segoe UI", 11)).pack(anchor="w", padx=24)
        for i, j in items:
            tk.Button(s.main, text=f"Ch. {CHAPTERS[i][0]}  ›  {CHAPTERS[i][2][j][0]}", anchor="w", font=("Segoe UI", 11), relief="flat", bg="white",
                      cursor="hand2", command=lambda i=i, j=j: s.chapter(i, j)).pack(fill="x", padx=24, pady=2)

    def _all(s, test):
        return [(i, j) for i, (n, t, tp) in enumerate(CHAPTERS) for j, (nm, k, ct) in enumerate(tp) if test(f"{n}:{nm}", nm, t, ct)]

    def search(s):
        q = s.q.get().lower().strip()
        r = s._all(lambda u, nm, t, ct: bool(q) and (q in nm.lower() or q in t.lower() or q in ct.lower()))
        s._list(f'Search: "{q}"  ({len(r)} found)', r)

    def bookmarks(s):
        s._list("⭐ Bookmarked topics", s._all(lambda u, nm, t, ct: u in DB["marks"]))

if __name__ == "__main__":
    App().mainloop()