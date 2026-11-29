"""
AISC 360-22 LRFD — W-shape preliminary member checker

Checks included:
- Axial compression: E3/E4, only for W-shapes without slender elements
- Major-axis flexure: F2, compact W-shapes only
- Minor-axis flexure: F6, compact flanges only
- Major-axis shear: G2
- Compression + biaxial bending interaction: H1-1a / H1-1b

Limitations:
- Uses user-entered Fy and AISC Shapes Database v16.0 properties.
- Checks only a W-shape member, not the whole structure.
- Tension, net-section rupture, connections, torsion demand, deflection,
  seismic requirements, and second-order analysis are not checked.
- Required forces must already include the applicable analysis effects.
- An incomplete check is never reported as a pass.
"""

from pathlib import Path
from math import pi, sqrt
from openpyxl import load_workbook


# Put the AISC v16.0 workbook in the same folder as this script.
SHAPES_FILE = "aisc-shapes-database-v16.0.xlsx"

# AISC customary units
E_STEEL = 29000.0  # ksi
G_STEEL = 11200.0  # ksi

PHI_COMPRESSION = 0.90
PHI_FLEXURE = 0.90


def ask_text(prompt):
    value = input(prompt).strip()
    if not value:
        raise ValueError("This field is required.")
    return value


def ask_number(prompt, default=None, minimum=None):
    if default is None:
        shown_prompt = f"{prompt}: "
    else:
        shown_prompt = f"{prompt} [{default}]: "

    raw = input(shown_prompt).strip()

    if not raw and default is not None:
        value = float(default)
    elif not raw:
        raise ValueError("This numeric field is required.")
    else:
        try:
            value = float(raw)
        except ValueError:
            raise ValueError(f"Enter a valid number for: {prompt}")

    if minimum is not None and value < minimum:
        raise ValueError(f"{prompt} must be at least {minimum}.")

    return value


def normalize_shape_name(name):
    return (
        name.strip()
        .upper()
        .replace(" ", "")
        .replace("×", "X")
    )


def load_w_shape(workbook_path, requested_name):
    """Find a W-shape in the AISC database workbook."""
    workbook_path = Path(workbook_path)

    if not workbook_path.exists():
        raise FileNotFoundError(
            f"Cannot find '{workbook_path}'. Download the AISC Shapes "
            "Database v16.0 workbook and put it next to this script."
        )

    wanted = normalize_shape_name(requested_name)

    required = [
        "AISC_Manual_Label",
        "Type",
        "A",
        "d",
        "bf",
        "tw",
        "tf",
        "h",
        "Ix",
        "Zx",
        "Sx",
        "rx",
        "Iy",
        "Zy",
        "Sy",
        "ry",
        "J",
        "Cw",
        "rts",
        "ho",
    ]

    wb = load_workbook(
        filename=workbook_path,
        read_only=True,
        data_only=True,
    )

    try:
        for ws in wb.worksheets:
            # This script expects the U.S. customary database values.
            if "metric" in ws.title.lower():
                continue

            rows = list(ws.iter_rows(values_only=True))
            header_row_index = None
            header_map = {}

            # Find the database header row.
            for row_index, row in enumerate(rows[:20]):
                candidate = {
                    str(value).strip(): col_index
                    for col_index, value in enumerate(row)
                    if value is not None
                }

                if "AISC_Manual_Label" in candidate and "Type" in candidate:
                    header_row_index = row_index
                    header_map = candidate
                    break

            if header_row_index is None:
                continue

            missing_columns = [name for name in required if name not in header_map]
            if missing_columns:
                continue

            for row in rows[header_row_index + 1:]:
                record = {
                    column_name: row[column_index]
                    for column_name, column_index in header_map.items()
                    if column_index < len(row)
                }

                label = record.get("AISC_Manual_Label")
                shape_type = record.get("Type")

                if label is None or shape_type is None:
                    continue

                if str(shape_type).strip().upper() != "W":
                    continue

                if normalize_shape_name(str(label)) != wanted:
                    continue

                shape = {}
                for prop in required:
                    value = record.get(prop)
                    try:
                        shape[prop] = float(value)
                    except (TypeError, ValueError):
                        raise ValueError(
                            f"Missing or invalid '{prop}' property for {label}."
                        )

                shape["label"] = str(label).strip().upper()

                for prop in required[2:]:
                    if shape[prop] <= 0:
                        raise ValueError(
                            f"Property '{prop}' for {label} must be positive."
                        )

                return shape

        raise ValueError(
            f"W-section '{requested_name}' was not found. "
            "Use the exact AISC label, for example W14X90."
        )

    finally:
        wb.close()


def check_member():
    print("=" * 72)
    print("AISC 360-22 LRFD — W-SECTION PRELIMINARY MEMBER CHECK")
    print("=" * 72)
    print("Inputs use ksi, kips, feet, and kip-ft as indicated.")
    print("Enter compression Pu as a positive value.")
    print()

    section_name = ask_text("AISC W-shape label (example W14X90)")
    material_spec = ask_text("Material specification/grade (for report only)")
    fy = ask_number("Specified minimum yield stress Fy (ksi)", minimum=1.0)

    shape = load_w_shape(SHAPES_FILE, section_name)

    print(f"\nSection found: {shape['label']}")
    print("Enter required member forces from your structural analysis.")
    print("Use absolute moment and shear magnitudes.")
    print()

    pu = ask_number(
        "Pu axial compression (kips; tension is not supported)",
        minimum=0.0,
    )
    mux_kip_ft = ask_number("|Mux| major-axis moment (kip-ft)", default=0.0, minimum=0.0)
    muy_kip_ft = ask_number("|Muy| minor-axis moment (kip-ft)", default=0.0, minimum=0.0)
    vux = ask_number("|Vux| major-axis shear (kips)", default=0.0, minimum=0.0)

    klx_ft = ask_number(
        "Effective length KLx about x-axis (ft)",
        minimum=0.01,
    )
    kly_ft = ask_number(
        "Effective length KLy about y-axis (ft)",
        minimum=0.01,
    )
    klz_ft = ask_number(
        "Effective torsional effective length KLz (ft)",
        minimum=0.01,
    )
    lb_ft = ask_number(
        "Major-axis lateral unbraced length Lb (ft)",
        minimum=0.01,
    )
    cb = ask_number("Lateral-torsional buckling factor Cb", default=1.0, minimum=0.01)

    # Convert lengths to inches and moments to kip-in.
    klx = klx_ft * 12.0
    kly = kly_ft * 12.0
    klz = klz_ft * 12.0
    lb = lb_ft * 12.0
    mux = mux_kip_ft * 12.0
    muy = muy_kip_ft * 12.0

    # Read section properties.
    area = shape["A"]
    d = shape["d"]
    bf = shape["bf"]
    tw = shape["tw"]
    tf = shape["tf"]
    h = shape["h"]
    ix = shape["Ix"]
    zx = shape["Zx"]
    sx = shape["Sx"]
    rx = shape["rx"]
    iy = shape["Iy"]
    zy = shape["Zy"]
    sy = shape["Sy"]
    ry = shape["ry"]
    j = shape["J"]
    cw = shape["Cw"]
    rts = shape["rts"]
    ho = shape["ho"]

    # Width-to-thickness ratios.
    flange_ratio = bf / (2.0 * tf)
    web_ratio = h / tw
    root_efy = sqrt(E_STEEL / fy)

    # Local element limits used for the supported cases.
    flange_comp_limit = 0.56 * root_efy
    web_comp_limit = 1.49 * root_efy

    flange_compact_limit = 0.38 * root_efy
    web_compact_limit = 3.76 * root_efy

    compression_elements_ok = (
        flange_ratio <= flange_comp_limit
        and web_ratio <= web_comp_limit
    )

    compact_for_major_flexure = (
        flange_ratio <= flange_compact_limit
        and web_ratio <= web_compact_limit
    )

    compact_flange_for_minor_flexure = (
        flange_ratio <= flange_compact_limit
    )

    # ---------------------------------------------------------------
    # Compression strength: E3/E4 for W-shapes without slender elements
    # ---------------------------------------------------------------
    pc = None
    compression_details = None

    if compression_elements_ok:
        fe_x = (pi**2 * E_STEEL) / ((klx / rx) ** 2)
        fe_y = (pi**2 * E_STEEL) / ((kly / ry) ** 2)

        # Doubly symmetric W-shape torsional elastic buckling stress.
        fe_torsion = (
            (pi**2 * E_STEEL * cw / (klz**2))
            + (G_STEEL * j)
        ) / (ix + iy)

        fe_governing = min(fe_x, fe_y, fe_torsion)

        if fe_governing <= 0:
            raise ValueError("Calculated elastic buckling stress is not positive.")

        fy_over_fe = fy / fe_governing

        if fy_over_fe <= 2.25:
            fcr = (0.658 ** fy_over_fe) * fy
        else:
            fcr = 0.877 * fe_governing

        pn = fcr * area
        pc = PHI_COMPRESSION * pn

        compression_details = {
            "Fe-x": fe_x,
            "Fe-y": fe_y,
            "Fe-torsion": fe_torsion,
            "Fe-governing": fe_governing,
            "Fcr": fcr,
            "Pn": pn,
            "phiPn": pc,
        }

    # ---------------------------------------------------------------
    # Major-axis flexure: F2, compact doubly symmetric W-shapes
    # ---------------------------------------------------------------
    mcx = None
    major_flexure_details = None

    if compact_for_major_flexure:
        mp_x = min(fy * zx, 1.6 * fy * sx)
        lp = 1.76 * ry * sqrt(E_STEEL / fy)

        lterm = j / (sx * ho)
        lr = (
            1.95
            * rts
            * E_STEEL
            / (0.7 * fy)
            * sqrt(
                lterm
                + sqrt(
                    lterm**2
                    + 6.76 * (0.7 * fy / E_STEEL) ** 2
                )
            )
        )

        if lb <= lp:
            mn_x = mp_x
            flexure_mode = "plastic yielding"
        elif lb <= lr:
            mn_x = cb * (
                mp_x
                - (mp_x - 0.7 * fy * sx)
                * ((lb - lp) / (lr - lp))
            )
            mn_x = min(mn_x, mp_x)
            flexure_mode = "inelastic lateral-torsional buckling"
        else:
            fcr_ltb = (
                cb
                * pi**2
                * E_STEEL
                / ((lb / rts) ** 2)
                * sqrt(
                    1.0
                    + 0.078
                    * (j / (sx * ho))
                    * (lb / rts) ** 2
                )
            )
            mn_x = min(fcr_ltb * sx, mp_x)
            flexure_mode = "elastic lateral-torsional buckling"

        mcx = PHI_FLEXURE * mn_x
        major_flexure_details = {
            "Mp": mp_x,
            "Lp": lp,
            "Lr": lr,
            "Mn": mn_x,
            "phiMn": mcx,
            "mode": flexure_mode,
        }

    # ---------------------------------------------------------------
    # Minor-axis flexure: F6, compact flange only
    # ---------------------------------------------------------------
    mcy = None
    minor_flexure_details = None

    if compact_flange_for_minor_flexure:
        mp_y = min(fy * zy, 1.6 * fy * sy)
        mny = mp_y
        mcy = PHI_FLEXURE * mny
        minor_flexure_details = {
            "Mp": mp_y,
            "Mn": mny,
            "phiMn": mcy,
        }

    # ---------------------------------------------------------------
    # Major-axis shear: G2, rolled W-shape web
    # ---------------------------------------------------------------
    kv = 5.34
    h_over_tw = h / tw
    cv_limit = 1.10 * sqrt(kv * E_STEEL / fy)

    if h_over_tw <= cv_limit:
        cv1 = 1.0
    else:
        cv1 = cv_limit / h_over_tw

    cv1 = min(cv1, 1.0)
    aw = d * tw
    vn = 0.6 * fy * aw * cv1

    shear_exceptions_for_fy50 = {
        "W44X230",
        "W40X149",
        "W36X135",
        "W33X118",
        "W30X90",
        "W24X55",
        "W16X26",
        "W12X14",
    }

    if abs(fy - 50.0) < 0.01 and shape["label"] not in shear_exceptions_for_fy50:
        phi_v = 1.00
    else:
        phi_v = 0.90

    phi_v_vn = phi_v * vn

    # ---------------------------------------------------------------
    # H1 interaction: axial compression + biaxial flexure
    # ---------------------------------------------------------------
    interaction = None
    interaction_equation = None

    if mcx is not None and mcy is not None:
        if pu == 0.0:
            axial_ratio = 0.0
            can_calculate_interaction = True
        elif pc is not None:
            axial_ratio = pu / pc
            can_calculate_interaction = True
        else:
            axial_ratio = None
            can_calculate_interaction = False

        if can_calculate_interaction:
            flexural_sum = (mux / mcx) + (muy / mcy)

            if axial_ratio >= 0.20:
                interaction = axial_ratio + (8.0 / 9.0) * flexural_sum
                interaction_equation = "H1-1a"
            else:
                interaction = (axial_ratio / 2.0) + flexural_sum
                interaction_equation = "H1-1b"

    # ---------------------------------------------------------------
    # Report
    # ---------------------------------------------------------------
    print("\n" + "=" * 72)
    print("CHECK SUMMARY")
    print("=" * 72)
    print(f"Section: {shape['label']}")
    print(f"Material label: {material_spec}")
    print(f"Fy entered: {fy:.3f} ksi")
    print(f"Section properties source: AISC Shapes Database v16.0")
    print("Design basis: AISC 360-22 LRFD")
    print("\nSection classification:")
    print(
        f"  Flange bf/(2tf) = {flange_ratio:.3f}; "
        f"web h/tw = {web_ratio:.3f}"
    )

    if compression_elements_ok:
        print("  Compression elements: non-slender criteria satisfied")
    else:
        print(
            "  Compression elements: slender-element case is not implemented"
        )

    if compact_for_major_flexure:
        print("  Major-axis flexure: compact-section case is supported")
    else:
        print(
            "  Major-axis flexure: noncompact/slender case is not implemented"
        )

    if compact_flange_for_minor_flexure:
        print("  Minor-axis flexure: compact-flange case is supported")
    else:
        print(
            "  Minor-axis flexure: noncompact/slender flange case is not implemented"
        )

    print("\nAvailable strengths and demand ratios:")

    utilization = {}
    complete = True

    if pc is not None:
        ratio = pu / pc
        utilization["Axial compression"] = ratio
        print(
            f"  Compression  Pu = {pu:.2f} kips; "
            f"phiPn = {pc:.2f} kips; ratio = {ratio:.3f}"
        )
        print(
            f"    Governing elastic buckling stress = "
            f"{compression_details['Fe-governing']:.2f} ksi"
        )
    else:
        complete = False
        print("  Compression  NOT CHECKED: slender-element provisions required")

    if mcx is not None:
        ratio = mux / mcx
        utilization["Major-axis flexure"] = ratio
        print(
            f"  Major flexure |Mux| = {mux_kip_ft:.2f} kip-ft; "
            f"phiMn = {mcx / 12.0:.2f} kip-ft; ratio = {ratio:.3f}"
        )
        print(f"    Limit state: {major_flexure_details['mode']}")
    else:
        complete = False
        print("  Major flexure NOT CHECKED: noncompact/slender case required")

    if mcy is not None:
        ratio = muy / mcy
        utilization["Minor-axis flexure"] = ratio
        print(
            f"  Minor flexure |Muy| = {muy_kip_ft:.2f} kip-ft; "
            f"phiMn = {mcy / 12.0:.2f} kip-ft; ratio = {ratio:.3f}"
        )
    else:
        complete = False
        print("  Minor flexure NOT CHECKED: noncompact/slender case required")

    shear_ratio = vux / phi_v_vn
    utilization["Major-axis shear"] = shear_ratio
    print(
        f"  Major shear   |Vux| = {vux:.2f} kips; "
        f"phiVn = {phi_v_vn:.2f} kips; ratio = {shear_ratio:.3f}"
    )
    print(
        f"    Aw = d*tw = {aw:.3f} in^2; Cv1 = {cv1:.3f}; "
        f"phi_v = {phi_v:.2f}"
    )

    if interaction is not None:
        utilization["H1 interaction"] = interaction
        print(
            f"  Combined check {interaction_equation}: "
            f"interaction ratio = {interaction:.3f}"
        )
    else:
        complete = False
        print("  Combined H1 interaction NOT CHECKED")

    print("\n" + "-" * 72)

    all_within_capacity = all(value <= 1.0 for value in utilization.values())

    if complete and all_within_capacity:
        print("RESULT: PASS WITHIN THE LIMITED CHECKS IN THIS SCRIPT")
    elif complete:
        print("RESULT: FAIL — one or more calculated demand/capacity ratios exceed 1.0")
    else:
        print("RESULT: INCOMPLETE — do not treat this as a pass")

    print("\nImportant:")
    print("- The material grade text is recorded only; verify Fy from project documents")
    print("  and the applicable material specification or mill test report.")
    print("- This script does not verify Fu, tension rupture, net area, or connections.")
    print("- It does not calculate wind/seismic demands, second-order effects,")
    print("  deflection, local slender-element strength, or shear-moment interaction.")
    print("- Have a qualified structural engineer verify inputs, assumptions, and results.")
    print("=" * 72)


if __name__ == "__main__":
    try:
        check_member()
    except (ValueError, FileNotFoundError, KeyError) as error:
        print(f"\nERROR: {error}")