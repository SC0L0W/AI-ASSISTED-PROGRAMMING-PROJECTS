"""
=============================================================================
ISOLATED FOOTING DESIGN  (NSCP 2015 / ACI 318-14 based, Strength Design)
=============================================================================
Features
  * GUI (tkinter) with inputs and a results report
  * Auto-sizes a SQUARE footing (plan dimension B x B) from soil bearing
  * Auto-selects the footing thickness h (iterates until shears pass)
  * Wide-beam (one-way) shear check
  * Punching (two-way) shear check
  * Flexural reinforcement (bar count and spacing, both directions)
  * Extra checks: minimum steel, maximum spacing, development length
  * Scaled DIAGRAM (plan + section) showing size, thickness, bar layout,
    critical shear sections and the recommended design summary

Assumptions / limitations (read before using for real design!)
  * Concentric AXIAL column load only (no moment, no uplift)
  * Interior column, normal-weight concrete (lambda = 1.0)
  * Square footing, same reinforcement in both directions
  * Units: kN, kPa, MPa, mm (soil/footing sizes are shown in mm)
  * This is a learning / preliminary-design tool. A licensed Civil Engineer
    must verify all results.

NSCP 2015 references (Chapter 4, same numbering as ACI 318-14)
  * Load combination        : Sec. 405.3  ->  U = 1.2D + 1.6L
  * Strength reduction (phi): Sec. 421.2  ->  flexure 0.90, shear 0.75
  * One-way shear           : Sec. 422.5   (Vc = 0.17*lambda*sqrt(fc')*b*d)
  * Two-way shear           : Sec. 422.6   (three Vc equations, smallest governs)
  * Minimum flexural steel  : Sec. 409.6.1.2 / 407.6.1.1 (shrinkage steel)
  * Development length      : Sec. 425.4
=============================================================================
"""

import math
import tkinter as tk
from tkinter import ttk, messagebox

# ---------------------------------------------------------------------------
# CONSTANTS
# ---------------------------------------------------------------------------
PHI_FLEXURE = 0.90      # strength reduction factor, tension-controlled flexure
PHI_SHEAR = 0.75        # strength reduction factor, shear
GAMMA_CONC = 24.0       # unit weight of reinforced concrete, kN/m^3
LAMBDA = 1.0            # normal-weight concrete factor
ALPHA_S = 40            # interior column factor for punching shear (Eq. 3)
MIN_H = 300             # starting (minimum) footing thickness, mm
H_STEP = 25             # thickness increment, mm
B_STEP = 50             # footing plan size is rounded UP to multiples of 50 mm


# ---------------------------------------------------------------------------
# DESIGN ENGINE  (pure calculation, no GUI code)
# ---------------------------------------------------------------------------
def design_footing(DL, LL, cx, cy, qa, gs, Df, fc, fy, db, cover):
    """
    Design a square isolated footing.

    Parameters
    ----------
    DL, LL : dead / live column load (kN)
    cx, cy : column dimensions (mm)
    qa     : allowable soil bearing capacity (kPa)
    gs     : unit weight of soil backfill (kN/m^3)
    Df     : depth from ground surface to BOTTOM of footing (m)
    fc, fy : concrete f'c and steel fy (MPa)
    db     : main bar diameter (mm)
    cover  : concrete clear cover to bars (mm), 75 mm when cast against soil

    Returns
    -------
    dict of results, or None if no thickness up to 3 m satisfies the code.
    """
    # ---- 1. Service and factored loads ------------------------------------
    P_service = DL + LL                    # used for soil bearing (kN)
    Pu = 1.2 * DL + 1.6 * LL               # NSCP 405.3 factored load (kN)

    # beta1 factor for the equivalent stress block (NSCP 422.2.2.4.3)
    if fc <= 28:
        beta1 = 0.85
    else:
        beta1 = max(0.65, 0.85 - 0.05 * (fc - 28) / 7)

    # Minimum flexural steel ratio on gross section (shrinkage/temperature)
    rho_min = 0.0020 if fy < 420 else max(0.0018 * 420 / fy, 0.0014)

    # Maximum steel ratio for a tension-controlled section (et >= 0.005)
    rho_max = 0.85 * beta1 * fc / fy * (0.003 / (0.003 + 0.005))

    Ab = math.pi * db ** 2 / 4             # area of ONE bar (mm^2)

    # ---- 2. Iterate on thickness h ----------------------------------------
    # For each trial thickness: size the plan area, then check shear/flexure.
    # The first (smallest) h that passes every check is recommended.
    for h in range(MIN_H, 3001, H_STEP):
        hm = h / 1000.0                                   # thickness in m

        # Net (effective) allowable soil pressure = qa minus the weight of
        # the footing and the soil sitting on top of it.
        qe = qa - GAMMA_CONC * hm - gs * max(Df - hm, 0.0)
        if qe <= 0:
            continue                                      # footing too heavy

        # Required plan area and square dimension (rounded UP to 50 mm)
        A_req = P_service / qe                            # m^2
        B_mm = math.ceil(math.sqrt(A_req) * 1000 / B_STEP - 1e-9) * B_STEP
        B_m = B_mm / 1000.0

        # Factored net upward soil pressure (used for ALL strength checks;
        # footing self-weight and backfill do not cause shear/moment)
        qu = Pu / B_m ** 2                                # kPa = kN/m^2
        qu_mpa = qu / 1000.0                              # N/mm^2

        # Effective depth. Two layers of bars cross each other, so the
        # inner layer governs: d = h - cover - 1.5*db (conservative).
        d = h - cover - 1.5 * db
        if d <= 0:
            continue

        c_min = min(cx, cy)               # governs one-way shear and moment

        # ---- 2a. WIDE-BEAM (ONE-WAY) SHEAR --------------------------------
        # Critical section: distance d from the column face.
        arm = (B_mm - c_min) / 2.0 - d                    # tributary strip, mm
        Vu_beam = qu_mpa * B_mm * max(arm, 0.0)           # N
        Vc_beam = 0.17 * LAMBDA * math.sqrt(fc) * B_mm * d    # N
        phiVc_beam = PHI_SHEAR * Vc_beam

        # ---- 2b. PUNCHING (TWO-WAY) SHEAR ---------------------------------
        # Critical perimeter: d/2 from the column face on all sides.
        b1, b2 = cx + d, cy + d
        bo = 2 * (b1 + b2)                                # perimeter, mm
        Vu_punch = qu_mpa * (B_mm ** 2 - b1 * b2)         # N
        beta = max(cx, cy) / min(cx, cy)                  # column aspect ratio
        sq = LAMBDA * math.sqrt(fc)
        vc = min(
            0.33 * sq,                                    # Eq. (a)
            0.17 * (1 + 2 / beta) * sq,                   # Eq. (b) aspect ratio
            0.083 * (ALPHA_S * d / bo + 2) * sq,          # Eq. (c) perimeter
        )
        phiVc_punch = PHI_SHEAR * vc * bo * d             # N

        beam_ok = phiVc_beam >= Vu_beam
        punch_ok = phiVc_punch >= Vu_punch

        # ---- 2c. FLEXURE ---------------------------------------------------
        # Critical section: face of the column (cantilever of length L).
        L = (B_mm - c_min) / 2.0                          # mm
        Mu = qu_mpa * B_mm * L ** 2 / 2.0                 # N-mm
        Rn = Mu / (PHI_FLEXURE * B_mm * d ** 2)           # MPa
        term = 1 - 2 * Rn / (0.85 * fc)
        if term < 0:
            continue                                      # section too small
        rho = (0.85 * fc / fy) * (1 - math.sqrt(term))
        if rho > rho_max:
            continue                                      # not tension-controlled

        As_flex = rho * B_mm * d                          # required, mm^2
        As_min = rho_min * B_mm * h                       # minimum, mm^2
        As_req = max(As_flex, As_min)

        if beam_ok and punch_ok:
            break                                         # thickness found
    else:
        return None                                       # loop never broke

    # ---- 3. Select reinforcement ------------------------------------------
    s_max = min(3 * h, 450)                               # NSCP 407.7.2.1
    n = max(math.ceil(As_req / Ab), 2)                    # number of bars
    # Add bars until spacing is not more than the maximum allowed
    while (B_mm - 2 * cover - db) / (n - 1) > s_max:
        n += 1
    s_calc = (B_mm - 2 * cover - db) / (n - 1)            # centre-to-centre
    s_rec = math.floor(s_calc / 5) * 5                    # round down to 5 mm
    As_prov = n * Ab

    # ---- 4. Development length check (NSCP 425.4.2.3, simplified) --------
    # psi_t = psi_e = psi_s = 1.0 and (cb + Ktr)/db limited to 2.5
    ld = max(300.0, fy * db / (1.1 * LAMBDA * math.sqrt(fc) * 2.5))
    l_avail = L - cover                                   # straight length, mm

    # ---- 5. Gross soil pressure check (service loads) ---------------------
    q_gross = P_service / B_m ** 2 + GAMMA_CONC * hm + gs * max(Df - hm, 0.0)

    return dict(
        Pu=Pu, P=P_service, qe=qe, A_req=A_req, B=B_mm, h=h, d=d, qu=qu,
        q_gross=q_gross, qa=qa,
        Vu_beam=Vu_beam / 1e3, phiVc_beam=phiVc_beam / 1e3,
        Vu_punch=Vu_punch / 1e3, phiVc_punch=phiVc_punch / 1e3, bo=bo,
        Mu=Mu / 1e6, Rn=Rn, rho=rho, rho_min=rho_min,
        As_flex=As_flex, As_min=As_min, As_req=As_req,
        n=n, db=db, s=s_rec, As_prov=As_prov, s_max=s_max,
        ld=ld, l_avail=l_avail,
    )


def format_report(r):
    """Turn the result dictionary into a readable text report."""
    ok = lambda cond: "OK" if cond else "NOT OK"
    lines = [
        "=" * 62,
        "  ISOLATED FOOTING DESIGN  -  NSCP 2015",
        "=" * 62,
        "LOADS",
        f"  Service load  P  = {r['P']:.1f} kN",
        f"  Factored load Pu = 1.2D + 1.6L = {r['Pu']:.1f} kN",
        "",
        "RECOMMENDED FOOTING SIZE",
        f"  Net allowable pressure qe = {r['qe']:.1f} kPa",
        f"  Required area             = {r['A_req']:.3f} m2",
        f"  Plan size   B x B         = {r['B']:.0f} x {r['B']:.0f} mm",
        f"  Thickness   h             = {r['h']:.0f} mm",
        f"  Effective depth d         = {r['d']:.1f} mm",
        f"  Gross soil pressure       = {r['q_gross']:.1f} kPa <= qa "
        f"{r['qa']:.1f} kPa  [{ok(r['q_gross'] <= r['qa'] + 1e-6)}]",
        f"  Factored pressure qu      = {r['qu']:.1f} kPa",
        "",
        "WIDE-BEAM (ONE-WAY) SHEAR  (critical section d from column face)",
        f"  Vu     = {r['Vu_beam']:.1f} kN",
        f"  phiVc  = {r['phiVc_beam']:.1f} kN   "
        f"[{ok(r['phiVc_beam'] >= r['Vu_beam'])}]  "
        f"ratio = {r['Vu_beam'] / r['phiVc_beam']:.2f}",
        "",
        "PUNCHING (TWO-WAY) SHEAR  (critical perimeter d/2 from column face)",
        f"  bo     = {r['bo']:.0f} mm",
        f"  Vu     = {r['Vu_punch']:.1f} kN",
        f"  phiVc  = {r['phiVc_punch']:.1f} kN   "
        f"[{ok(r['phiVc_punch'] >= r['Vu_punch'])}]  "
        f"ratio = {r['Vu_punch'] / r['phiVc_punch']:.2f}",
        "",
        "FLEXURE  (critical section at column face)",
        f"  Mu            = {r['Mu']:.1f} kN-m",
        f"  Rn            = {r['Rn']:.3f} MPa",
        f"  rho required  = {r['rho']:.5f}   (rho min = {r['rho_min']:.5f})",
        f"  As (flexure)  = {r['As_flex']:.0f} mm2",
        f"  As (minimum)  = {r['As_min']:.0f} mm2",
        f"  As governing  = {r['As_req']:.0f} mm2",
        "",
        "RECOMMENDED REINFORCEMENT (each way, bottom mat)",
        f"  {r['n']} - {r['db']:.0f} mm dia bars @ {r['s']:.0f} mm o.c.",
        f"  As provided = {r['As_prov']:.0f} mm2   "
        f"[{ok(r['As_prov'] >= r['As_req'])}]",
        f"  Max spacing = {r['s_max']:.0f} mm   [{ok(r['s'] <= r['s_max'])}]",
        "",
        "DEVELOPMENT LENGTH",
        f"  Required ld = {r['ld']:.0f} mm,  available = {r['l_avail']:.0f} mm"
        f"   [{ok(r['l_avail'] >= r['ld'])}]",
        "=" * 62,
        "Preliminary design only - verify by a licensed Civil Engineer.",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# GUI
# ---------------------------------------------------------------------------
class FootingApp(tk.Tk):
    # (label, dictionary key, default value, unit text)
    FIELDS = [
        ("Dead load, DL",               "DL",    "600",  "kN"),
        ("Live load, LL",               "LL",    "300",  "kN"),
        ("Column width, cx",            "cx",    "400",  "mm"),
        ("Column depth, cy",            "cy",    "400",  "mm"),
        ("Allowable bearing, qa",       "qa",    "200",  "kPa"),
        ("Soil unit weight",            "gs",    "18",   "kN/m3"),
        ("Footing depth below grade Df", "Df",   "1.5",  "m"),
        ("Concrete f'c",                "fc",    "28",   "MPa"),
        ("Steel yield fy",              "fy",    "415",  "MPa"),
        ("Concrete cover",              "cover", "75",   "mm"),
    ]

    CW, CH = 560, 700          # diagram canvas width / height (pixels)

    def __init__(self):
        super().__init__()
        self.title("Isolated Footing Design - NSCP 2015")
        self.entries = {}

        # ---- Input panel ----
        frm = ttk.LabelFrame(self, text=" INPUTS ", padding=10)
        frm.grid(row=0, column=0, padx=10, pady=10, sticky="n")
        for i, (label, key, default, unit) in enumerate(self.FIELDS):
            ttk.Label(frm, text=label).grid(row=i, column=0, sticky="w", pady=2)
            e = ttk.Entry(frm, width=10)
            e.insert(0, default)
            e.grid(row=i, column=1, padx=5)
            ttk.Label(frm, text=unit).grid(row=i, column=2, sticky="w")
            self.entries[key] = e

        # Bar diameter drop-down list
        r = len(self.FIELDS)
        ttk.Label(frm, text="Main bar diameter").grid(row=r, column=0, sticky="w")
        self.bar = ttk.Combobox(frm, values=[12, 16, 20, 25, 28, 32],
                                width=8, state="readonly")
        self.bar.set(16)
        self.bar.grid(row=r, column=1, padx=5)
        ttk.Label(frm, text="mm").grid(row=r, column=2, sticky="w")

        ttk.Button(frm, text="DESIGN FOOTING", command=self.run).grid(
            row=r + 1, column=0, columnspan=3, pady=(12, 0), sticky="ew")

        # ---- Output panel: two tabs (text report / diagram) ----
        self.nb = ttk.Notebook(self)
        self.nb.grid(row=0, column=1, padx=10, pady=10)

        tab_report = ttk.Frame(self.nb)
        self.text = tk.Text(tab_report, width=68, height=42,
                            font=("Courier New", 9))
        self.text.pack()
        self.nb.add(tab_report, text=" Report ")

        tab_diagram = ttk.Frame(self.nb)
        self.canvas = tk.Canvas(tab_diagram, width=self.CW, height=self.CH,
                                bg="white")
        self.canvas.pack()
        self.nb.add(tab_diagram, text=" Diagram ")

    # ------------------------------------------------------------------
    # Helper: dimension line with arrows at both ends and a text label
    # ------------------------------------------------------------------
    def _dim(self, x1, y1, x2, y2, text, tx, ty, anchor="center"):
        self.canvas.create_line(x1, y1, x2, y2, arrow=tk.BOTH, fill="#1a5276")
        self.canvas.create_text(tx, ty, text=text, fill="#1a5276",
                                font=("Arial", 9, "bold"), anchor=anchor)

    # ------------------------------------------------------------------
    # DIAGRAM: scaled plan view + section A-A + design summary
    # ------------------------------------------------------------------
    def draw_diagram(self, r):
        c = self.canvas
        c.delete("all")

        B, h, d = r["B"], r["h"], r["d"]
        cx, cy, cover = r["cx"], r["cy"], r["cover"]
        db, n, s = r["db"], r["n"], r["s"]

        S = 240.0                       # footing plan size on screen (px)
        k = S / B                       # scale factor: pixels per mm
        x0 = (self.CW - S) / 2          # left edge of footing (px)
        y0 = 60                         # top edge of plan view (px)
        mx, my = x0 + S / 2, y0 + S / 2 # centre of the plan view

        # ================= PLAN VIEW =================
        c.create_text(self.CW / 2, 12, text="PLAN VIEW",
                      font=("Arial", 11, "bold"))
        c.create_rectangle(x0, y0, x0 + S, y0 + S, width=2, fill="#f4f4f4")

        # Reinforcement: n bars each way, evenly spread cover-to-cover.
        first = cover + db / 2
        step = (B - 2 * cover - db) / (n - 1)
        for i in range(n):
            p = (first + i * step) * k
            # bars running in Y-direction (vertical lines)
            c.create_line(x0 + p, y0 + cover * k, x0 + p, y0 + S - cover * k,
                          fill="#c0392b")
            # bars running in X-direction (horizontal lines)
            c.create_line(x0 + cover * k, y0 + p, x0 + S - cover * k, y0 + p,
                          fill="#2e86c1")

        # Column (drawn on top of the bars)
        c.create_rectangle(mx - cx * k / 2, my - cy * k / 2,
                           mx + cx * k / 2, my + cy * k / 2,
                           fill="#7f8c8d", outline="black", width=2)
        c.create_text(mx, my, text=f"{cx:.0f}x{cy:.0f}", fill="white",
                      font=("Arial", 8, "bold"))

        # Punching-shear critical perimeter (d/2 from column face)
        c.create_rectangle(mx - (cx + d) * k / 2, my - (cy + d) * k / 2,
                           mx + (cx + d) * k / 2, my + (cy + d) * k / 2,
                           outline="#1e8449", width=2, dash=(5, 3))

        # Wide-beam shear critical sections (d from column face)
        for sign in (-1, 1):
            xb = mx + sign * (cx / 2 + d) * k
            c.create_line(xb, y0, xb, y0 + S, fill="#e67e22", width=2,
                          dash=(6, 3))

        # Plan dimensions
        self._dim(x0, y0 - 15, x0 + S, y0 - 15, f"B = {B:.0f} mm",
                  mx, y0 - 27)
        self._dim(x0 + S + 15, y0, x0 + S + 15, y0 + S, f"B = {B:.0f} mm",
                  x0 + S + 22, my, anchor="w")

        # Legend
        lx, ly = 10, y0 + 10
        for i, (col, dash, label) in enumerate([
                ("#2e86c1", None, "Bars, X-direction"),
                ("#c0392b", None, "Bars, Y-direction"),
                ("#1e8449", (5, 3), "Punching perimeter"),
                ("#e67e22", (6, 3), "Wide-beam section")]):
            yy = ly + i * 18
            c.create_line(lx, yy, lx + 25, yy, fill=col, width=2, dash=dash)
            c.create_text(lx + 30, yy, text=label, anchor="w",
                          font=("Arial", 8))

        # ================= SECTION A-A =================
        sy = y0 + S + 45                       # y of section title
        c.create_text(self.CW / 2, sy, text="SECTION THROUGH FOOTING",
                      font=("Arial", 11, "bold"))
        stub_top = sy + 20                     # top of column stub
        ft = stub_top + 50                     # top of footing
        hs = min(max(h * k, 20), 130)          # footing thickness on screen
        fb = ft + hs                           # bottom of footing

        # Column stub (with a break line)
        c.create_rectangle(mx - cx * k / 2, stub_top, mx + cx * k / 2, ft,
                           fill="#bdc3c7", outline="black", width=2)
        c.create_line(mx - cx * k / 2 - 5, stub_top + 8, mx + cx * k / 2 + 5,
                      stub_top + 14, width=2)

        # Footing
        c.create_rectangle(x0, ft, x0 + S, fb, fill="#d5d8dc",
                           outline="black", width=2)

        # Bottom bar in the plane of the section + dots for crossing bars
        yb = fb - (cover + db / 2) * k * (hs / (h * k))
        c.create_line(x0 + cover * k, yb, x0 + S - cover * k, yb,
                      fill="#c0392b", width=3)
        for i in range(n):
            xp = x0 + (first + i * step) * k
            c.create_oval(xp - 2.5, yb - 8, xp + 2.5, yb - 3,
                          fill="#2e86c1", outline="#2e86c1")

        # Section dimensions
        self._dim(x0 + S + 18, ft, x0 + S + 18, fb, f"h = {h:.0f} mm",
                  x0 + S + 24, (ft + fb) / 2, anchor="w")
        dpx = hs * d / h                       # d scaled to the drawn height
        self._dim(x0 - 18, ft, x0 - 18, ft + dpx, f"d = {d:.0f}",
                  x0 - 24, ft + dpx / 2, anchor="e")
        self._dim(x0, fb + 15, x0 + S, fb + 15, f"B = {B:.0f} mm",
                  mx, fb + 27)
        c.create_text(x0 + 4, fb + 42, anchor="w", font=("Arial", 8),
                      text=f"Clear cover = {cover:.0f} mm")

        # ================= DESIGN SUMMARY BOX =================
        by = fb + 60
        c.create_rectangle(15, by, self.CW - 15, self.CH - 10,
                           outline="#1a5276", width=2, fill="#eaf2f8")
        ok = lambda cond: "OK" if cond else "NOT OK"
        lines = [
            "RECOMMENDED DESIGN",
            f"Footing size : {B:.0f} x {B:.0f} mm,  thickness h = {h:.0f} mm",
            f"Main bars    : {n} - {db:.0f} mm dia @ {s:.0f} mm o.c. "
            f"each way (bottom)",
            f"As req / prov: {r['As_req']:.0f} / {r['As_prov']:.0f} mm2",
            f"Mu           : {r['Mu']:.1f} kN-m   "
            f"qu = {r['qu']:.1f} kPa",
            f"Wide-beam    : Vu {r['Vu_beam']:.0f} <= phiVc "
            f"{r['phiVc_beam']:.0f} kN [{ok(r['phiVc_beam'] >= r['Vu_beam'])}]",
            f"Punching     : Vu {r['Vu_punch']:.0f} <= phiVc "
            f"{r['phiVc_punch']:.0f} kN "
            f"[{ok(r['phiVc_punch'] >= r['Vu_punch'])}]",
            f"Dev. length  : ld {r['ld']:.0f} <= avail {r['l_avail']:.0f} mm "
            f"[{ok(r['l_avail'] >= r['ld'])}]",
        ]
        for i, line in enumerate(lines):
            c.create_text(25, by + 14 + i * 16, anchor="w", text=line,
                          font=("Courier New", 9, "bold" if i == 0 else "normal"),
                          fill="#1a5276" if i == 0 else "black")

    # ------------------------------------------------------------------
    def run(self):
        """Read inputs, validate, run the design, show report and diagram."""
        try:
            v = {k: float(e.get()) for k, e in self.entries.items()}
            db = float(self.bar.get())
            if min(v["DL"], v["LL"]) < 0 or min(v["cx"], v["cy"], v["qa"],
                                                 v["fc"], v["fy"]) <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Input error",
                                 "Please enter valid positive numbers.")
            return

        res = design_footing(v["DL"], v["LL"], v["cx"], v["cy"], v["qa"],
                             v["gs"], v["Df"], v["fc"], v["fy"], db, v["cover"])

        self.text.delete("1.0", tk.END)
        self.canvas.delete("all")
        if res is None:
            self.text.insert(tk.END, "No footing thickness up to 3000 mm "
                             "satisfies the checks.\nIncrease f'c / qa, or "
                             "reduce the loads.")
            self.nb.select(0)
        else:
            self.text.insert(tk.END, format_report(res))
            # add the inputs the drawing needs, then draw and show it
            res.update(cx=v["cx"], cy=v["cy"], cover=v["cover"])
            self.draw_diagram(res)
            self.nb.select(1)


if __name__ == "__main__":
    FootingApp().mainloop()
    