"""
REINFORCED CONCRETE ISOLATED FOOTING DESIGN GUI
================================================

A preliminary, educational design/checking tool using Python Tkinter.

DESIGN BASIS / SCOPE
--------------------
* SI units throughout: kN, m, mm, MPa.
* Rectangular footing with a centrally located rectangular column/pedestal.
* Concentric vertical loads only. The program does NOT design for column moments,
  horizontal loads, uplift, eccentricity, seismic overturning, sliding, or stability.
* Soil pressure is checked using the SERVICE load plus estimated footing self-weight.
* Flexure and shear are checked using the user-entered FACTORED column load plus
  1.2 times footing self-weight. This is a simplified load treatment; the user must
  confirm the governing load combinations for the project.
* Concrete one-way and punching shear equations are simplified ACI 318-style
  expressions in SI units. Confirm the applicable adopted code edition and all
  provisions before using the results for construction.
* Flexural reinforcement is calculated independently in each direction. The
  program assumes bottom reinforcement and does not detail bar spacing, anchorage,
  development length, dowels, construction joints, or reinforcement congestion.
* The program assumes uniform soil pressure for structural shear/flexure checks.
  It is NOT suitable where significant moments/eccentricity cause nonuniform pressure.

IMPORTANT
---------
This is not a sealed engineering design. A qualified structural engineer must
independently verify inputs, geotechnical recommendations, load combinations,
code equations, detailing, and the final drawings.

Run:
    python isolated_footing_gui.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
import math


def get_float(entries, key):
    """Read a numeric entry and reject blank, non-numeric, or non-finite values."""
    try:
        value = float(entries[key].get())
    except (ValueError, KeyError):
        raise ValueError(f"Please enter a valid number for: {key}")
    if not math.isfinite(value):
        raise ValueError(f"{key} must be a finite number.")
    return value


def required_steel_area(mu_knm_per_m, d_mm, fc_mpa, fy_mpa,
                         phi_flexure=0.90, width_mm=1000.0):
    """
    Solve phi*As*fy*(d-a/2) >= Mu for As, per 1 m wide strip.

    Mu: kN-m per metre
    d, width: mm
    fc, fy: MPa = N/mm2
    Return As in mm2/m.

    The rectangular stress block depth is a = As*fy/(0.85*fc*b).
    A binary search is used rather than the quadratic formula to keep the
    positive, physically meaningful root straightforward.
    """
    mu_nmm = mu_knm_per_m * 1.0e6
    if mu_nmm <= 0:
        return 0.0

    def moment_capacity(as_mm2):
        a = as_mm2 * fy_mpa / (0.85 * fc_mpa * width_mm)
        return phi_flexure * as_mm2 * fy_mpa * (d_mm - a / 2.0)

    low, high = 0.0, width_mm * d_mm * 0.05
    # Increase upper bound until it can resist the required moment.
    while moment_capacity(high) < mu_nmm and high < width_mm * d_mm:
        high *= 2.0
    if high >= width_mm * d_mm or moment_capacity(high) < mu_nmm:
        raise ValueError("Flexural demand exceeds the usable section capacity.")

    for _ in range(100):
        mid = (low + high) / 2.0
        if moment_capacity(mid) >= mu_nmm:
            high = mid
        else:
            low = mid
    return high


def calculate_design(v):
    """
    Perform preliminary footing checks.

    Direction X:
      * cantilever projection = (footing length X - column dimension X)/2
      * strip width = footing length Y

    Direction Y:
      * cantilever projection = (footing length Y - column dimension Y)/2
      * strip width = footing length X

    Flexural moment is reported per metre strip. One-way shear is checked at
    distance d from the column face. Punching shear is checked on a perimeter
    located d/2 from the column faces.
    """
    lx, ly = v["Footing length X"], v["Footing length Y"]
    h = v["Footing thickness"]
    cx, cy = v["Column dimension X"], v["Column dimension Y"]
    cover, bar_dia = v["Clear cover"], v["Bar diameter"]
    fc, fy = v["Concrete strength f'c"], v["Steel yield strength fy"]
    p_service, p_ultimate = v["Service column load"], v["Factored column load"]
    q_allow = v["Allowable soil bearing"]
    gamma_c = v["Concrete unit weight"]

    positive = [lx, ly, h, cx, cy, bar_dia, fc, fy, p_service,
                p_ultimate, q_allow, gamma_c]
    if any(x <= 0 for x in positive):
        raise ValueError("All dimensions, strengths, loads, and bearing values must be greater than zero.")
    if cover < 0:
        raise ValueError("Clear cover cannot be negative.")
    if cx >= lx or cy >= ly:
        raise ValueError("Column dimensions must be smaller than the footing dimensions.")
    if 2 * cover + bar_dia >= h * 1000.0:
        raise ValueError("Cover and bar diameter leave no effective depth.")

    # Effective depth measured from the top compression face to bar centroid.
    d = h * 1000.0 - cover - bar_dia / 2.0
    if d <= 0:
        raise ValueError("Calculated effective depth is not positive.")

    area = lx * ly
    footing_weight = area * h * gamma_c  # kN
    service_total = p_service + footing_weight
    ultimate_total = p_ultimate + 1.2 * footing_weight

    q_service = service_total / area  # kN/m2 = kPa
    q_ultimate = ultimate_total / area

    # ACI-style minimum flexural steel ratio used here as a preliminary minimum.
    # Confirm the correct minimum reinforcement rule for the governing code.
    as_min = 0.0018 * 1000.0 * h * 1000.0  # mm2/m

    results = []
    direction_data = [
        ("X direction", lx, cx, ly),
        ("Y direction", ly, cy, lx),
    ]

    for name, footing_dim, column_dim, strip_width_m in direction_data:
        projection = (footing_dim - column_dim) / 2.0
        if projection <= 0:
            raise ValueError(f"Invalid cantilever projection in {name}.")

        # Cantilever moment per metre width, using uniform factored pressure.
        mu = q_ultimate * projection ** 2 / 2.0  # kN-m/m
        as_flex = required_steel_area(mu, d, fc, fy)
        as_req = max(as_flex, as_min)

        # One-way shear at a section d from the column face.
        # If projection <= d, the critical section is within the column face:
        # no positive cantilever shear region remains in this simplified check.
        shear_length = max(projection - d / 1000.0, 0.0)
        vu_oneway = q_ultimate * shear_length * 1.0  # kN per metre strip
        phi_vc_oneway = 0.75 * 0.17 * math.sqrt(fc) * 1000.0 * d / 1000.0
        # MPa*N/mm2 conversion gives N; divide by 1000 for kN.
        one_way_ok = vu_oneway <= phi_vc_oneway

        results.append({
            "name": name,
            "projection": projection,
            "Mu": mu,
            "As_flex": as_flex,
            "As_min": as_min,
            "As_req": as_req,
            "Vu_oneway": vu_oneway,
            "phiVc_oneway": phi_vc_oneway,
            "one_way_ok": one_way_ok,
        })

    # Punching shear critical perimeter at d/2 from column faces.
    # Critical dimensions are (cx+d) and (cy+d), with all dimensions in metres.
    d_m = d / 1000.0
    critical_x = cx + d_m
    critical_y = cy + d_m
    if critical_x >= lx or critical_y >= ly:
        raise ValueError("Punching shear critical perimeter does not fit inside the footing. Increase footing size or revise depth.")
    b0_mm = 2.0 * ((cx * 1000.0 + d) + (cy * 1000.0 + d))
    inside_area = critical_x * critical_y
    vu_punch = q_ultimate * (area - inside_area)  # kN

    beta = max(cx, cy) / min(cx, cy)
    # alpha_s = 40 for an interior column; edge/corner cases are not included.
    vc1 = 0.33 * math.sqrt(fc) * b0_mm * d / 1000.0
    vc2 = (0.17 + 0.33 / beta) * math.sqrt(fc) * b0_mm * d / 1000.0
    vc3 = (0.17 + 0.083 * 40.0 * d / b0_mm) * math.sqrt(fc) * b0_mm * d / 1000.0
    phi_vc_punch = 0.75 * min(vc1, vc2, vc3)
    punching_ok = vu_punch <= phi_vc_punch

    bearing_ok = q_service <= q_allow

    return {
        "area": area,
        "footing_weight": footing_weight,
        "service_total": service_total,
        "ultimate_total": ultimate_total,
        "q_service": q_service,
        "q_ultimate": q_ultimate,
        "d": d,
        "as_min": as_min,
        "directions": results,
        "Vu_punch": vu_punch,
        "phiVc_punch": phi_vc_punch,
        "punching_ok": punching_ok,
        "bearing_ok": bearing_ok,
    }


class FootingDesignGUI:
    """Tkinter front end: input form, calculation button, and scrollable report."""

    def __init__(self, root):
        self.root = root
        root.title("RC Isolated Footing Design - Preliminary Calculator")
        root.geometry("1050x850")
        root.minsize(850, 650)

        self.entries = {}
        self.input_specs = [
            ("Footing length X", "2.50", "m"),
            ("Footing length Y", "2.50", "m"),
            ("Footing thickness", "0.50", "m"),
            ("Column dimension X", "0.40", "m"),
            ("Column dimension Y", "0.40", "m"),
            ("Clear cover", "75", "mm"),
            ("Bar diameter", "16", "mm"),
            ("Concrete strength f'c", "28", "MPa"),
            ("Steel yield strength fy", " fy".strip() if False else "415", "MPa"),
            ("Service column load", "500", "kN"),
            ("Factored column load", "750", "kN"),
            ("Allowable soil bearing", "150", "kPa"),
            ("Concrete unit weight", "24", "kN/m3"),
        ]

        self._build_interface()

    def _build_interface(self):
        header = ttk.Label(
            self.root,
            text="REINFORCED CONCRETE ISOLATED FOOTING DESIGN",
            font=("Arial", 16, "bold")
        )
        header.pack(pady=(12, 4))

        note = ttk.Label(
            self.root,
            text="SI units | Centrally loaded rectangular footing | Preliminary ACI-style checks",
            font=("Arial", 9)
        )
        note.pack(pady=(0, 10))

        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)

        input_frame = ttk.LabelFrame(main, text="DESIGN INPUTS", padding=10)
        input_frame.pack(side="left", fill="y", padx=(0, 10))

        for i, (label, default, unit) in enumerate(self.input_specs):
            ttk.Label(input_frame, text=label).grid(row=i, column=0, sticky="w", pady=4)
            entry = ttk.Entry(input_frame, width=13)
            entry.insert(0, default)
            entry.grid(row=i, column=1, padx=6, pady=4)
            ttk.Label(input_frame, text=unit).grid(row=i, column=2, sticky="w")
            self.entries[label] = entry

        ttk.Button(input_frame, text="CALCULATE DESIGN",
                   command=self.calculate).grid(
            row=len(self.input_specs), column=0, columnspan=3,
            sticky="ew", pady=(14, 5)
        )
        ttk.Button(input_frame, text="CLEAR RESULTS",
                   command=self.clear_results).grid(
            row=len(self.input_specs) + 1, column=0, columnspan=3,
            sticky="ew", pady=5
        )

        output_frame = ttk.LabelFrame(main, text="CALCULATION OUTPUT / DESIGN REPORT", padding=8)
        output_frame.pack(side="right", fill="both", expand=True)

        self.output = tk.Text(output_frame, wrap="word", font=("Consolas", 10))
        scrollbar = ttk.Scrollbar(output_frame, orient="vertical", command=self.output.yview)
        self.output.configure(yscrollcommand=scrollbar.set)
        self.output.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.output.insert(
            "end",
            "Enter the project design data, then click CALCULATE DESIGN.\n\n"
            "The output includes:\n"
            "  1. Estimated footing self-weight\n"
            "  2. Service soil bearing pressure\n"
            "  3. Effective depth\n"
            "  4. Flexural steel demand in X and Y directions\n"
            "  5. One-way shear checks in X and Y directions\n"
            "  6. Punching shear check\n\n"
            "IMPORTANT: Read the design limitations in the script header and "
            "the engineering notes at the end of the report.\n"
        )

    def clear_results(self):
        self.output.delete("1.0", "end")

    def calculate(self):
        try:
            values = {label: get_float(self.entries, label) for label, _, _ in self.input_specs}
            r = calculate_design(values)
            self.show_report(values, r)
        except Exception as exc:
            messagebox.showerror("Input / Design Error", str(exc))

    def show_report(self, v, r):
        """Format calculations and pass/fail checks into a readable report."""
        self.output.delete("1.0", "end")
        lines = []
        lines.append("=" * 72)
        lines.append("REINFORCED CONCRETE ISOLATED FOOTING - DESIGN SUMMARY")
        lines.append("=" * 72)
        lines.append("\n1. INPUT SUMMARY")
        for label, _, unit in self.input_specs:
            lines.append(f"   {label:<30} {v[label]:>10.3f} {unit}")

        lines.append("\n2. LOADS AND SOIL BEARING")
        lines.append(f"   Footing plan area                 = {r['area']:.3f} m2")
        lines.append(f"   Estimated footing self-weight     = {r['footing_weight']:.2f} kN")
        lines.append(f"   Total service vertical load       = {r['service_total']:.2f} kN")
        lines.append(f"   Total factored vertical load      = {r['ultimate_total']:.2f} kN")
        lines.append(f"   Service soil pressure             = {r['q_service']:.2f} kPa")
        lines.append(f"   Allowable soil bearing            = {v['Allowable soil bearing']:.2f} kPa")
        lines.append(f"   SOIL BEARING CHECK                = {'PASS' if r['bearing_ok'] else 'FAIL'}")

        lines.append("\n3. SECTION DEPTH")
        lines.append(f"   Effective depth d                 = {r['d']:.1f} mm")
        lines.append(f"   Preliminary minimum steel As,min  = {r['as_min']:.0f} mm2/m")

        lines.append("\n4. FLEXURE AND ONE-WAY SHEAR")
        for d in r["directions"]:
            lines.append(f"\n   {d['name']}")
            lines.append(f"     Cantilever projection           = {d['projection']:.3f} m")
            lines.append(f"     Factored moment Mu              = {d['Mu']:.2f} kN-m/m")
            lines.append(f"     Flexural steel As,flex          = {d['As_flex']:.0f} mm2/m")
            lines.append(f"     Minimum steel As,min            = {d['As_min']:.0f} mm2/m")
            lines.append(f"     REQUIRED STEEL As               = {d['As_req']:.0f} mm2/m")
            lines.append(f"     One-way shear Vu                = {d['Vu_oneway']:.2f} kN/m")
            lines.append(f"     Design shear strength phiVc     = {d['phiVc_oneway']:.2f} kN/m")
            lines.append(f"     ONE-WAY SHEAR CHECK             = {'PASS' if d['one_way_ok'] else 'FAIL'}")

        lines.append("\n5. TWO-WAY (PUNCHING) SHEAR")
        lines.append(f"   Punching shear demand Vu          = {r['Vu_punch']:.2f} kN")
        lines.append(f"   Design punching strength phiVc    = {r['phiVc_punch']:.2f} kN")
        lines.append(f"   PUNCHING SHEAR CHECK              = {'PASS' if r['punching_ok'] else 'FAIL'}")

        overall = r["bearing_ok"] and r["punching_ok"] and all(
            item["one_way_ok"] for item in r["directions"]
        )
        lines.append("\n6. PRELIMINARY CHECK SUMMARY")
        lines.append(f"   OVERALL RESULT                    = {'PASS' if overall else 'NOT OK - REVISE DESIGN'}")

        lines.append("\n7. ENGINEERING / DETAILING ITEMS NOT CHECKED")
        lines.append("   - Column moments, eccentricity, biaxial soil pressure, uplift and overturning")
        lines.append("   - Sliding, lateral loads, seismic effects and global geotechnical stability")
        lines.append("   - Actual geotechnical report requirements, settlement and groundwater")
        lines.append("   - Load combinations and footing self-weight factor for the adopted code")
        lines.append("   - Development length, bar cut-off, anchorage, dowels and column-footing joint")
        lines.append("   - Bar spacing, clear spacing, crack control and reinforcement detailing")
        lines.append("   - Edge/corner column punching shear and nonuniform shear distribution")
        lines.append("   - Minimum thickness, durability, exposure and constructability requirements")

        lines.append("\n8. IMPORTANT DESIGN DISCLAIMER")
        lines.append("   This is a preliminary calculation aid, not an approved design.")
        lines.append("   Verify every equation and provision against the project-adopted code")
        lines.append("   (e.g., applicable NSCP / ACI 318 edition), geotechnical report, and")
        lines.append("   governing load combinations. Final design must be reviewed and")
        lines.append("   approved by the responsible licensed structural engineer.")
        lines.append("=" * 72)

        self.output.insert("end", "\n".join(lines))
        self.output.see("1.0")


if __name__ == "__main__":
    root = tk.Tk()
    app = FootingDesignGUI(root)
    root.mainloop()
