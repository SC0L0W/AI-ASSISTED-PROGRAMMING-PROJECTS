"""AISC 360-22 LRFD W-shape preliminary member checker with a Tkinter GUI.

Checks included:
- Axial compression: E3/E4, only for W-shapes without slender elements
- Major-axis flexure: F2, compact W-shapes only
- Minor-axis flexure: F6, compact flanges only
- Major-axis shear: G2
- Compression + biaxial bending interaction: H1-1a / H1-1b

This is a member-checking aid, not a complete structural design program.
The required member forces must already include applicable analysis effects.
"""

from __future__ import annotations

import csv
from math import pi, sqrt
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from openpyxl import load_workbook
except ImportError:
    load_workbook = None


APP_TITLE = "W-Section Strength Checker"
SHAPES_FILE = "aisc-shapes-database-v16.0.xlsx"

# AISC customary units
E_STEEL = 29000.0  # ksi
G_STEEL = 11200.0  # ksi
PHI_COMPRESSION = 0.90
PHI_FLEXURE = 0.90

REQUIRED_PROPERTIES = (
    "AISC_Manual_Label", "Type", "A", "d", "bf", "tw", "tf", "h",
    "Ix", "Zx", "Sx", "rx", "Iy", "Zy", "Sy", "ry", "J", "Cw",
    "rts", "ho",
)


def normalize_shape_name(name: str) -> str:
    return name.strip().upper().replace(" ", "").replace("×", "X")


def _shape_from_record(record: dict) -> dict | None:
    label = record.get("AISC_Manual_Label")
    shape_type = record.get("Type")
    if label is None or shape_type is None:
        return None
    if str(shape_type).strip().upper() != "W":
        return None

    shape = {"label": str(label).strip().upper()}
    for prop in REQUIRED_PROPERTIES[2:]:
        try:
            shape[prop] = float(record.get(prop))
        except (TypeError, ValueError):
            return None
        if shape[prop] <= 0:
            return None
    return shape


def load_shape_database(database_path: str) -> dict[str, dict]:
    """Load W-shapes from an AISC database XLSX or exported database CSV."""
    path = Path(database_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"Database file not found:\n{path}")

    sections: dict[str, dict] = {}

    if path.suffix.lower() == ".csv":
        with path.open("r", newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames or "AISC_Manual_Label" not in reader.fieldnames:
                raise ValueError(
                    "CSV needs the AISC database header row, including "
                    "AISC_Manual_Label and Type."
                )
            missing = [key for key in REQUIRED_PROPERTIES if key not in reader.fieldnames]
            if missing:
                raise ValueError("CSV is missing required columns: " + ", ".join(missing))
            for record in reader:
                shape = _shape_from_record(record)
                if shape:
                    sections[normalize_shape_name(shape["label"])] = shape

    elif path.suffix.lower() in {".xlsx", ".xlsm"}:
        if load_workbook is None:
            raise RuntimeError(
                "The openpyxl package is not installed. In the VS Code terminal, "
                "run: python -m pip install openpyxl\n\n"
                "You may also export the AISC database sheet as CSV and load that file."
            )

        workbook = load_workbook(path, read_only=True, data_only=True)
        try:
            for worksheet in workbook.worksheets:
                # The calculations expect AISC U.S. customary units.
                if "metric" in worksheet.title.lower():
                    continue

                header_row_number = None
                header_map = {}
                for row_number, row in enumerate(
                    worksheet.iter_rows(min_row=1, max_row=20, values_only=True),
                    start=1,
                ):
                    candidate = {
                        str(value).strip(): index
                        for index, value in enumerate(row)
                        if value is not None
                    }
                    if "AISC_Manual_Label" in candidate and "Type" in candidate:
                        header_row_number = row_number
                        header_map = candidate
                        break

                if header_row_number is None:
                    continue

                missing = [key for key in REQUIRED_PROPERTIES if key not in header_map]
                if missing:
                    continue

                for row in worksheet.iter_rows(
                    min_row=header_row_number + 1,
                    values_only=True,
                ):
                    record = {
                        name: row[index]
                        for name, index in header_map.items()
                        if index < len(row)
                    }
                    shape = _shape_from_record(record)
                    if shape:
                        sections[normalize_shape_name(shape["label"])] = shape
        finally:
            workbook.close()
    else:
        raise ValueError("Choose an AISC .xlsx workbook or a database .csv file.")

    if not sections:
        raise ValueError(
            "No W-shapes were found. Use the U.S. customary AISC Shapes Database "
            "v16.0 sheet, or export that sheet to CSV."
        )
    return sections


def calculate_member(shape: dict, values: dict) -> dict:
    """Run the same limited member checks as the pasted command-line script."""
    fy = values["fy"]
    pu = values["pu"]
    mux = values["mux_ft"] * 12.0  # kip-in
    muy = values["muy_ft"] * 12.0  # kip-in
    vux = values["vux"]
    klx = values["klx_ft"] * 12.0
    kly = values["kly_ft"] * 12.0
    klz = values["klz_ft"] * 12.0
    lb = values["lb_ft"] * 12.0
    cb = values["cb"]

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

    flange_ratio = bf / (2.0 * tf)
    web_ratio = h / tw
    root_efy = sqrt(E_STEEL / fy)

    compression_elements_ok = (
        flange_ratio <= 0.56 * root_efy
        and web_ratio <= 1.49 * root_efy
    )
    compact_for_major_flexure = (
        flange_ratio <= 0.38 * root_efy
        and web_ratio <= 3.76 * root_efy
    )
    compact_flange_for_minor_flexure = flange_ratio <= 0.38 * root_efy

    rows = []
    notes = [
        f"Section: {shape['label']}",
        f"Material label: {values['material']}",
        f"Fy entered: {fy:.3f} ksi",
        "Design basis: AISC 360-22 LRFD",
        "Section data: AISC Shapes Database v16.0, U.S. customary units",
        f"Flange bf/(2tf) = {flange_ratio:.3f}; web h/tw = {web_ratio:.3f}",
    ]

    # Compression E3/E4: only for W-shapes without slender elements.
    pc = None
    compression_details = None
    if compression_elements_ok:
        fe_x = pi**2 * E_STEEL / ((klx / rx) ** 2)
        fe_y = pi**2 * E_STEEL / ((kly / ry) ** 2)
        fe_torsion = (
            (pi**2 * E_STEEL * cw / (klz**2)) + (G_STEEL * j)
        ) / (ix + iy)
        fe_governing = min(fe_x, fe_y, fe_torsion)
        if fe_governing <= 0:
            raise ValueError("Calculated elastic buckling stress is not positive.")
        fy_over_fe = fy / fe_governing
        fcr = (0.658 ** fy_over_fe) * fy if fy_over_fe <= 2.25 else 0.877 * fe_governing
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
        rows.append({
            "check": "Axial compression",
            "demand": f"{pu:.2f} kips",
            "capacity": f"{pc:.2f} kips",
            "ratio": pu / pc,
        })
        notes.append(
            f"Compression: Fe,x={fe_x:.2f}, Fe,y={fe_y:.2f}, "
            f"Fe,torsion={fe_torsion:.2f}, governing Fe={fe_governing:.2f} ksi"
        )
    else:
        rows.append({
            "check": "Axial compression",
            "demand": f"{pu:.2f} kips",
            "capacity": "Not checked",
            "ratio": None,
        })
        notes.append("Compression NOT CHECKED: slender-element provisions are required.")

    # Major-axis flexure F2: compact doubly symmetric W-shapes only.
    mcx = None
    major_details = None
    if compact_for_major_flexure:
        mp_x = min(fy * zx, 1.6 * fy * sx)
        lp = 1.76 * ry * sqrt(E_STEEL / fy)
        lterm = j / (sx * ho)
        lr = (
            1.95 * rts * E_STEEL / (0.7 * fy)
            * sqrt(lterm + sqrt(lterm**2 + 6.76 * (0.7 * fy / E_STEEL) ** 2))
        )

        if lb <= lp:
            mn_x = mp_x
            mode = "plastic yielding"
        elif lb <= lr:
            mn_x = cb * (
                mp_x - (mp_x - 0.7 * fy * sx) * ((lb - lp) / (lr - lp))
            )
            mn_x = min(mn_x, mp_x)
            mode = "inelastic lateral-torsional buckling"
        else:
            fcr_ltb = (
                cb * pi**2 * E_STEEL / ((lb / rts) ** 2)
                * sqrt(1.0 + 0.078 * (j / (sx * ho)) * (lb / rts) ** 2)
            )
            mn_x = min(fcr_ltb * sx, mp_x)
            mode = "elastic lateral-torsional buckling"

        mcx = PHI_FLEXURE * mn_x
        major_details = {"Lp": lp, "Lr": lr, "mode": mode}
        rows.append({
            "check": "Major-axis flexure",
            "demand": f"{values['mux_ft']:.2f} kip-ft",
            "capacity": f"{mcx / 12.0:.2f} kip-ft",
            "ratio": mux / mcx,
        })
        notes.append(f"Major-axis flexure limit state: {mode}.")
    else:
        rows.append({
            "check": "Major-axis flexure",
            "demand": f"{values['mux_ft']:.2f} kip-ft",
            "capacity": "Not checked",
            "ratio": None,
        })
        notes.append("Major-axis flexure NOT CHECKED: noncompact/slender case required.")

    # Minor-axis flexure F6: compact flange only.
    mcy = None
    if compact_flange_for_minor_flexure:
        mp_y = min(fy * zy, 1.6 * fy * sy)
        mcy = PHI_FLEXURE * mp_y
        rows.append({
            "check": "Minor-axis flexure",
            "demand": f"{values['muy_ft']:.2f} kip-ft",
            "capacity": f"{mcy / 12.0:.2f} kip-ft",
            "ratio": muy / mcy,
        })
    else:
        rows.append({
            "check": "Minor-axis flexure",
            "demand": f"{values['muy_ft']:.2f} kip-ft",
            "capacity": "Not checked",
            "ratio": None,
        })
        notes.append("Minor-axis flexure NOT CHECKED: noncompact/slender flange case required.")

    # Major-axis shear G2.
    kv = 5.34
    h_over_tw = h / tw
    cv_limit = 1.10 * sqrt(kv * E_STEEL / fy)
    cv1 = 1.0 if h_over_tw <= cv_limit else cv_limit / h_over_tw
    cv1 = min(cv1, 1.0)
    aw = d * tw
    vn = 0.6 * fy * aw * cv1

    shear_exceptions_for_fy50 = {
        "W44X230", "W40X149", "W36X135", "W33X118",
        "W30X90", "W24X55", "W16X26", "W12X14",
    }
    phi_v = (
        1.00
        if abs(fy - 50.0) < 0.01 and shape["label"] not in shear_exceptions_for_fy50
        else 0.90
    )
    phi_v_vn = phi_v * vn
    rows.append({
        "check": "Major-axis shear",
        "demand": f"{vux:.2f} kips",
        "capacity": f"{phi_v_vn:.2f} kips",
        "ratio": vux / phi_v_vn,
    })
    notes.append(f"Shear: Aw=d*tw={aw:.3f} in^2; Cv1={cv1:.3f}; phi_v={phi_v:.2f}.")

    # H1-1a / H1-1b compression and biaxial bending interaction.
    interaction = None
    interaction_equation = None
    if mcx is not None and mcy is not None and (pu == 0.0 or pc is not None):
        axial_ratio = 0.0 if pu == 0.0 else pu / pc
        flexural_sum = (mux / mcx) + (muy / mcy)
        if axial_ratio >= 0.20:
            interaction = axial_ratio + (8.0 / 9.0) * flexural_sum
            interaction_equation = "H1-1a"
        else:
            interaction = axial_ratio / 2.0 + flexural_sum
            interaction_equation = "H1-1b"
        rows.append({
            "check": f"Combined interaction ({interaction_equation})",
            "demand": "Combined",
            "capacity": "1.000",
            "ratio": interaction,
        })
    else:
        rows.append({
            "check": "Combined interaction",
            "demand": "Combined",
            "capacity": "Not checked",
            "ratio": None,
        })
        notes.append("Combined H1 interaction NOT CHECKED because required capacities are unavailable.")

    notes.extend([
        "Material specification/grade is shown for reporting only; verify Fy from project documents or the mill test report.",
        "Not checked: tension rupture/net area, connections, torsion demand, deflection, seismic design, second-order analysis, local slender-element strength, and shear-moment interaction.",
        "Required forces must already include the applicable structural analysis effects.",
        "Have a qualified structural engineer verify inputs, assumptions, and results before design use.",
    ])

    check_ratios = [row["ratio"] for row in rows if row["ratio"] is not None]
    complete = all(row["ratio"] is not None for row in rows)
    passed = complete and all(ratio <= 1.0 for ratio in check_ratios)
    if not complete:
        result_text = "INCOMPLETE — do not treat this as a pass"
    elif passed:
        result_text = "PASS within the limited checks in this app"
    else:
        result_text = "FAIL — one or more ratios exceed 1.000"

    return {
        "rows": rows,
        "notes": notes,
        "result": result_text,
        "passed": passed,
        "complete": complete,
    }


class WSectionCheckerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1180x820")
        self.root.minsize(990, 680)
        self.sections: dict[str, dict] = {}

        self._configure_style()
        self._build_ui()

        default_db = Path(__file__).resolve().with_name(SHAPES_FILE)
        self.database_var.set(str(default_db))
        if default_db.exists():
            self._load_database(show_errors=False)
        elif load_workbook is None:
            self.db_status.set("openpyxl is missing; install it or choose a CSV database")
        else:
            self.db_status.set("Choose the AISC Shapes Database v16.0 file")

    def _configure_style(self):
        self.root.configure(bg="#eef2f7")
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TFrame", background="#eef2f7")
        style.configure("Card.TLabelframe", background="#ffffff", padding=12)
        style.configure("Card.TLabelframe.Label", background="#ffffff", foreground="#25354a", font=("Segoe UI", 10, "bold"))
        style.configure("Title.TLabel", background="#eef2f7", foreground="#17324d", font=("Segoe UI", 20, "bold"))
        style.configure("Subtitle.TLabel", background="#eef2f7", foreground="#526174", font=("Segoe UI", 10))
        style.configure("TLabel", background="#ffffff", foreground="#263446", font=("Segoe UI", 9))
        style.configure("TButton", font=("Segoe UI", 9), padding=(8, 6))
        style.configure("Run.TButton", background="#176b87", foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=(12, 8))
        style.map("Run.TButton", background=[("active", "#12546b")])
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

    def _build_ui(self):
        outer = ttk.Frame(self.root, style="App.TFrame", padding=18)
        outer.pack(fill="both", expand=True)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(3, weight=1)

        ttk.Label(outer, text=APP_TITLE, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(
            outer,
            text="AISC 360-22 LRFD • preliminary member checks for W-shapes",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(2, 12))

        db_frame = ttk.LabelFrame(outer, text="Section properties database", style="Card.TLabelframe")
        db_frame.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        db_frame.columnconfigure(0, weight=1)
        self.database_var = tk.StringVar()
        ttk.Entry(db_frame, textvariable=self.database_var).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Button(db_frame, text="Browse…", command=self._browse_database).grid(row=0, column=1, padx=(0, 6))
        ttk.Button(db_frame, text="Load database", command=lambda: self._load_database(True)).grid(row=0, column=2)
        self.db_status = tk.StringVar(value="Choose the AISC Shapes Database v16.0 file")
        ttk.Label(db_frame, textvariable=self.db_status).grid(row=1, column=0, columnspan=3, sticky="w", pady=(7, 0))

        content = ttk.Frame(outer, style="App.TFrame")
        content.grid(row=3, column=0, sticky="nsew")
        content.columnconfigure(0, weight=0, minsize=380)
        content.columnconfigure(1, weight=1, minsize=500)
        content.rowconfigure(0, weight=1)

        self.inputs = {}
        self._build_input_panel(content)
        self._build_results_panel(content)

        footer = ttk.Label(
            outer,
            text="For screening and review only. An INCOMPLETE result is not a pass; verify the design with the governing standard and a qualified engineer.",
            style="Subtitle.TLabel",
            wraplength=1100,
        )
        footer.grid(row=4, column=0, sticky="w", pady=(12, 0))

    def _build_input_panel(self, parent):
        panel = ttk.Frame(parent, style="App.TFrame")
        panel.grid(row=0, column=0, sticky="nsw", padx=(0, 12))

        section_box = ttk.LabelFrame(panel, text="Section and material", style="Card.TLabelframe")
        section_box.pack(fill="x", pady=(0, 10))
        section_box.columnconfigure(1, weight=1)

        ttk.Label(section_box, text="W-shape").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        self.shape_var = tk.StringVar()
        self.shape_combo = ttk.Combobox(section_box, textvariable=self.shape_var, width=18)
        self.shape_combo.grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Label(section_box, text="Example: W14X90", foreground="#65758a").grid(row=1, column=0, columnspan=2, sticky="w")

        self._add_entry(section_box, 2, "Material spec/grade", "material", "")
        self._add_entry(section_box, 3, "Fy (ksi)", "fy", "")

        force_box = ttk.LabelFrame(panel, text="Required member forces", style="Card.TLabelframe")
        force_box.pack(fill="x", pady=(0, 10))
        self._add_entry(force_box, 0, "Pu compression (kips)", "pu", "")
        self._add_entry(force_box, 1, "|Mux| major moment (kip-ft)", "mux_ft", "0")
        self._add_entry(force_box, 2, "|Muy| minor moment (kip-ft)", "muy_ft", "0")
        self._add_entry(force_box, 3, "|Vux| major shear (kips)", "vux", "0")

        length_box = ttk.LabelFrame(panel, text="Member lengths and factors", style="Card.TLabelframe")
        length_box.pack(fill="x", pady=(0, 10))
        self._add_entry(length_box, 0, "Effective KLx (ft)", "klx_ft", "")
        self._add_entry(length_box, 1, "Effective KLy (ft)", "kly_ft", "")
        self._add_entry(length_box, 2, "Effective KLz (ft)", "klz_ft", "")
        self._add_entry(length_box, 3, "Major-axis Lb (ft)", "lb_ft", "")
        self._add_entry(length_box, 4, "Cb", "cb", "1.0")

        ttk.Button(panel, text="Run W-Section Check", style="Run.TButton", command=self._run_check).pack(fill="x", pady=(2, 6))
        ttk.Button(panel, text="Clear results", command=self._clear_results).pack(fill="x")

    def _add_entry(self, parent, row, label, key, default):
        var = tk.StringVar(value=default)
        self.inputs[key] = var
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(parent, textvariable=var, width=13).grid(row=row, column=1, sticky="ew", pady=4)
        parent.columnconfigure(1, weight=1)

    def _build_results_panel(self, parent):
        panel = ttk.LabelFrame(parent, text="Check results", style="Card.TLabelframe")
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)

        self.result_banner = tk.StringVar(value="Enter the member information, then run the check.")
        self.banner_label = ttk.Label(
            panel,
            textvariable=self.result_banner,
            background="#e5edf4",
            foreground="#263446",
            padding=10,
            font=("Segoe UI", 10, "bold"),
        )
        self.banner_label.grid(row=0, column=0, sticky="ew", pady=(0, 10))

        table_frame = ttk.Frame(panel)
        table_frame.grid(row=1, column=0, sticky="nsew")
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        columns = ("check", "demand", "capacity", "ratio", "status")
        self.result_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=8)
        headings = {
            "check": ("Check", 220),
            "demand": ("Demand", 125),
            "capacity": ("Available strength", 145),
            "ratio": ("D/C", 75),
            "status": ("Status", 95),
        }
        for column, (heading, width) in headings.items():
            self.result_tree.heading(column, text=heading)
            self.result_tree.column(column, width=width, anchor="w" if column == "check" else "center")
        yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=yscroll.set)
        self.result_tree.grid(row=0, column=0, sticky="nsew")
        yscroll.grid(row=0, column=1, sticky="ns")
        self.result_tree.tag_configure("pass", foreground="#14734a")
        self.result_tree.tag_configure("fail", foreground="#b42318")
        self.result_tree.tag_configure("skip", foreground="#7a5b00")

        ttk.Label(panel, text="Calculation notes and scope", font=("Segoe UI", 9, "bold")).grid(
            row=2, column=0, sticky="w", pady=(12, 5)
        )
        details_frame = ttk.Frame(panel)
        details_frame.grid(row=3, column=0, sticky="nsew")
        details_frame.columnconfigure(0, weight=1)
        details_frame.rowconfigure(0, weight=1)
        self.details = tk.Text(
            details_frame,
            height=12,
            wrap="word",
            relief="solid",
            borderwidth=1,
            font=("Segoe UI", 9),
            padx=9,
            pady=8,
            background="#fbfcfe",
            foreground="#263446",
        )
        details_scroll = ttk.Scrollbar(details_frame, orient="vertical", command=self.details.yview)
        self.details.configure(yscrollcommand=details_scroll.set, state="disabled")
        self.details.grid(row=0, column=0, sticky="nsew")
        details_scroll.grid(row=0, column=1, sticky="ns")

    def _browse_database(self):
        path = filedialog.askopenfilename(
            title="Select AISC Shapes Database",
            filetypes=[
                ("AISC database files", "*.xlsx *.xlsm *.csv"),
                ("Excel workbook", "*.xlsx *.xlsm"),
                ("CSV file", "*.csv"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.database_var.set(path)
            self._load_database(show_errors=True)

    def _load_database(self, show_errors=True):
        path = self.database_var.get().strip()
        if not path:
            if show_errors:
                messagebox.showerror("Database required", "Choose the AISC section database file first.")
            return
        try:
            self.sections = load_shape_database(path)
            labels = sorted(shape["label"] for shape in self.sections.values())
            self.shape_combo["values"] = labels
            self.db_status.set(f"Loaded {len(labels)} W-shapes from {Path(path).name}")
            if self.shape_var.get() and normalize_shape_name(self.shape_var.get()) not in self.sections:
                self.shape_var.set("")
        except Exception as error:
            self.sections = {}
            self.shape_combo["values"] = []
            self.db_status.set("Database could not be loaded")
            if show_errors:
                messagebox.showerror("Could not load database", str(error))

    @staticmethod
    def _number(var: tk.StringVar, label: str, minimum=None) -> float:
        raw = var.get().strip()
        if not raw:
            raise ValueError(f"Enter a value for {label}.")
        try:
            number = float(raw)
        except ValueError:
            raise ValueError(f"Enter a valid number for {label}.")
        if minimum is not None and number < minimum:
            raise ValueError(f"{label} must be at least {minimum}.")
        return number

    def _run_check(self):
        if not self.sections:
            self._load_database(show_errors=False)
        if not self.sections:
            messagebox.showerror(
                "Database required",
                "Load the AISC Shapes Database v16.0 workbook or a CSV export of its U.S. customary database sheet."
            )
            return

        shape_key = normalize_shape_name(self.shape_var.get())
        if not shape_key:
            messagebox.showerror("Section required", "Enter or select a W-section, for example W14X90.")
            return
        shape = self.sections.get(shape_key)
        if shape is None:
            messagebox.showerror("Section not found", f"'{self.shape_var.get()}' is not in the loaded W-shape database.")
            return

        material = self.inputs["material"].get().strip()
        if not material:
            messagebox.showerror("Material required", "Enter the material specification or grade label.")
            return

        try:
            values = {
                "material": material,
                "fy": self._number(self.inputs["fy"], "Fy", minimum=1.0),
                "pu": self._number(self.inputs["pu"], "Pu", minimum=0.0),
                "mux_ft": self._number(self.inputs["mux_ft"], "Mux", minimum=0.0),
                "muy_ft": self._number(self.inputs["muy_ft"], "Muy", minimum=0.0),
                "vux": self._number(self.inputs["vux"], "Vux", minimum=0.0),
                "klx_ft": self._number(self.inputs["klx_ft"], "effective KLx", minimum=0.01),
                "kly_ft": self._number(self.inputs["kly_ft"], "effective KLy", minimum=0.01),
                "klz_ft": self._number(self.inputs["klz_ft"], "effective KLz", minimum=0.01),
                "lb_ft": self._number(self.inputs["lb_ft"], "Lb", minimum=0.01),
                "cb": self._number(self.inputs["cb"], "Cb", minimum=0.01),
            }
            result = calculate_member(shape, values)
            self._show_result(shape, values, result)
        except Exception as error:
            messagebox.showerror("Could not run check", str(error))

    def _show_result(self, shape, values, result):
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)

        for row in result["rows"]:
            ratio = row["ratio"]
            if ratio is None:
                status, tag, ratio_text = "NOT CHECKED", "skip", "—"
            else:
                status = "PASS" if ratio <= 1.0 else "FAIL"
                tag = "pass" if ratio <= 1.0 else "fail"
                ratio_text = f"{ratio:.3f}"
            self.result_tree.insert(
                "",
                "end",
                values=(row["check"], row["demand"], row["capacity"], ratio_text, status),
                tags=(tag,),
            )

        self.result_banner.set(f"{result['result']}  |  {shape['label']}  |  {values['material']}")
        if not result["complete"]:
            self.banner_label.configure(background="#fff1cc", foreground="#6c4d00")
        elif result["passed"]:
            self.banner_label.configure(background="#dff3e8", foreground="#125c3b")
        else:
            self.banner_label.configure(background="#fde5e3", foreground="#922018")

        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("end", "\n".join("• " + note for note in result["notes"]))
        self.details.configure(state="disabled")

    def _clear_results(self):
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        self.result_banner.set("Enter the member information, then run the check.")
        self.banner_label.configure(background="#e5edf4", foreground="#263446")
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.configure(state="disabled")


def main():
    root = tk.Tk()
    WSectionCheckerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
