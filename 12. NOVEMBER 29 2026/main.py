"""
Concrete Materials Calculator (Philippine Standard Mix Classes)
----------------------------------------------------------------
Computes cement (bags), sand (m3) and gravel (m3) for a given concrete
volume based on the commonly used Philippine concrete classes
(NSCP / DPWH Standard Specifications, Item 405 - Structural Concrete).

Quantities per cubic meter of concrete (40-kg cement bags):

    Class   Mix (C:S:G)   Cement (bags)   Sand (m3)   Gravel (m3)
    AA      1 : 1.5 : 3        12             0.50         1.00
    A       1 : 2   : 4         9             0.50         1.00
    B       1 : 2.5 : 5         7.5           0.50         1.00
    C       1 : 3   : 6         6             0.50         1.00

Note: 50-kg bags are computed as (40-kg bags x 40/50).
These are standard estimating values. Always verify against your project
specifications and the engineer's approved mix design.

Requires: Python 3.8+ (tkinter is included in standard installers).
Run:      python concrete_calculator.py
"""

import math
import tkinter as tk
from tkinter import ttk, messagebox

# --------------------------------------------------------------------------
# Standard mix data (per 1 m3 of concrete, 40-kg bags)
# --------------------------------------------------------------------------
MIX_CLASSES = {
    "Class AA  (1 : 1.5 : 3)": {"ratio": "1 : 1.5 : 3", "cement": 12.0, "sand": 0.50, "gravel": 1.00,
                                 "use": "Water-tight / high strength: tanks, pre-stressed, marine"},
    "Class A   (1 : 2 : 4)":   {"ratio": "1 : 2 : 4",   "cement": 9.0,  "sand": 0.50, "gravel": 1.00,
                                 "use": "Reinforced concrete: slabs, beams, columns, footings"},
    "Class B   (1 : 2.5 : 5)": {"ratio": "1 : 2.5 : 5", "cement": 7.5,  "sand": 0.50, "gravel": 1.00,
                                 "use": "Plain / mass concrete: footings, gravity walls, pavements"},
    "Class C   (1 : 3 : 6)":   {"ratio": "1 : 3 : 6",   "cement": 6.0,  "sand": 0.50, "gravel": 1.00,
                                 "use": "Lean concrete: fill, non-structural, leveling course"},
}

BAG_SIZES_KG = {"40 kg (standard PH bag)": 40, "50 kg": 50}

SHAPES = [
    "Rectangular (slab / beam / footing / wall)",
    "Circular column",
    "Direct volume (m3)",
]


class ConcreteCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Concrete Materials Calculator - Philippine Standard")
        self.resizable(False, False)
        self.configure(padx=12, pady=12)

        self._build_widgets()
        self._on_shape_change()
        self._on_class_change()

    # ------------------------------------------------------------------ UI
    def _build_widgets(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("Result.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Big.TLabel", font=("Segoe UI", 12, "bold"), foreground="#0b5394")

        ttk.Label(self, text="Concrete Materials Calculator", style="Title.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 10), sticky="w")

        # ---- Mix selection -------------------------------------------------
        mix_frame = ttk.LabelFrame(self, text="1. Concrete Class & Cement Bag", padding=10)
        mix_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=4)

        ttk.Label(mix_frame, text="Concrete class:").grid(row=0, column=0, sticky="w", pady=3)
        self.class_var = tk.StringVar(value=list(MIX_CLASSES)[1])
        self.class_cb = ttk.Combobox(mix_frame, textvariable=self.class_var, state="readonly",
                                     values=list(MIX_CLASSES), width=30)
        self.class_cb.grid(row=0, column=1, sticky="w", padx=6)
        self.class_cb.bind("<<ComboboxSelected>>", lambda e: self._on_class_change())

        ttk.Label(mix_frame, text="Cement bag size:").grid(row=1, column=0, sticky="w", pady=3)
        self.bag_var = tk.StringVar(value=list(BAG_SIZES_KG)[0])
        bag_cb = ttk.Combobox(mix_frame, textvariable=self.bag_var, state="readonly",
                              values=list(BAG_SIZES_KG), width=30)
        bag_cb.grid(row=1, column=1, sticky="w", padx=6)

        self.use_lbl = ttk.Label(mix_frame, text="", foreground="#555", wraplength=380)
        self.use_lbl.grid(row=2, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # ---- Dimensions ----------------------------------------------------
        dim_frame = ttk.LabelFrame(self, text="2. Dimensions (meters)", padding=10)
        dim_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=4)

        ttk.Label(dim_frame, text="Member shape:").grid(row=0, column=0, sticky="w", pady=3)
        self.shape_var = tk.StringVar(value=SHAPES[0])
        shape_cb = ttk.Combobox(dim_frame, textvariable=self.shape_var, state="readonly",
                                values=SHAPES, width=38)
        shape_cb.grid(row=0, column=1, columnspan=2, sticky="w", padx=6)
        shape_cb.bind("<<ComboboxSelected>>", lambda e: self._on_shape_change())

        self.lbl1 = ttk.Label(dim_frame, text="Length (m):")
        self.lbl2 = ttk.Label(dim_frame, text="Width (m):")
        self.lbl3 = ttk.Label(dim_frame, text="Thickness / Depth (m):")
        self.ent1 = ttk.Entry(dim_frame, width=14)
        self.ent2 = ttk.Entry(dim_frame, width=14)
        self.ent3 = ttk.Entry(dim_frame, width=14)

        self.lbl1.grid(row=1, column=0, sticky="w", pady=3)
        self.ent1.grid(row=1, column=1, sticky="w", padx=6)
        self.lbl2.grid(row=2, column=0, sticky="w", pady=3)
        self.ent2.grid(row=2, column=1, sticky="w", padx=6)
        self.lbl3.grid(row=3, column=0, sticky="w", pady=3)
        self.ent3.grid(row=3, column=1, sticky="w", padx=6)

        ttk.Label(dim_frame, text="Number of pieces:").grid(row=4, column=0, sticky="w", pady=3)
        self.qty_ent = ttk.Entry(dim_frame, width=14)
        self.qty_ent.insert(0, "1")
        self.qty_ent.grid(row=4, column=1, sticky="w", padx=6)

        # ---- Allowance -----------------------------------------------------
        opt_frame = ttk.LabelFrame(self, text="3. Allowance", padding=10)
        opt_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=4)

        ttk.Label(opt_frame, text="Wastage / contingency (%):").grid(row=0, column=0, sticky="w")
        self.waste_ent = ttk.Entry(opt_frame, width=10)
        self.waste_ent.insert(0, "5")
        self.waste_ent.grid(row=0, column=1, sticky="w", padx=6)
        ttk.Label(opt_frame, text="(typical 5-10%)", foreground="#777").grid(row=0, column=2, sticky="w")

        # ---- Buttons -------------------------------------------------------
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=8)
        ttk.Button(btn_frame, text="Calculate", command=self.calculate).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Clear", command=self.clear).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Mix Table", command=self.show_table).pack(side="left", padx=5)

        # ---- Results -------------------------------------------------------
        res_frame = ttk.LabelFrame(self, text="Results", padding=10)
        res_frame.grid(row=5, column=0, columnspan=2, sticky="ew", pady=4)

        self.res_vars = {k: tk.StringVar(value="-") for k in
                         ("volume", "volume_w", "cement", "cement_exact", "sand", "gravel", "mix")}

        rows = [
            ("Mix ratio (C:S:G):", "mix", "Result.TLabel"),
            ("Net concrete volume:", "volume", "Result.TLabel"),
            ("Volume incl. wastage:", "volume_w", "Result.TLabel"),
            ("CEMENT (bags, rounded up):", "cement", "Big.TLabel"),
            ("Cement (exact bags):", "cement_exact", "Result.TLabel"),
            ("SAND (m3):", "sand", "Big.TLabel"),
            ("GRAVEL (m3):", "gravel", "Big.TLabel"),
        ]
        for i, (text, key, sty) in enumerate(rows):
            ttk.Label(res_frame, text=text).grid(row=i, column=0, sticky="w", pady=2)
            ttk.Label(res_frame, textvariable=self.res_vars[key], style=sty).grid(
                row=i, column=1, sticky="w", padx=12)

    # ------------------------------------------------------------- handlers
    def _on_class_change(self):
        data = MIX_CLASSES[self.class_var.get()]
        self.use_lbl.config(text=f"Typical use: {data['use']}")

    def _on_shape_change(self):
        shape = self.shape_var.get()
        for w in (self.lbl1, self.lbl2, self.lbl3, self.ent1, self.ent2, self.ent3):
            w.grid()
        if shape == SHAPES[0]:
            self.lbl1.config(text="Length (m):")
            self.lbl2.config(text="Width (m):")
            self.lbl3.config(text="Thickness / Depth (m):")
        elif shape == SHAPES[1]:
            self.lbl1.config(text="Diameter (m):")
            self.lbl2.config(text="Height (m):")
            self.lbl3.grid_remove()
            self.ent3.grid_remove()
        else:
            self.lbl1.config(text="Volume (m3):")
            self.lbl2.grid_remove()
            self.ent2.grid_remove()
            self.lbl3.grid_remove()
            self.ent3.grid_remove()

    @staticmethod
    def _num(entry, name, allow_zero=False):
        raw = entry.get().strip()
        try:
            val = float(raw)
        except ValueError:
            raise ValueError(f"'{name}' must be a valid number.")
        if val < 0 or (val == 0 and not allow_zero):
            raise ValueError(f"'{name}' must be greater than zero.")
        return val

    def calculate(self):
        try:
            shape = self.shape_var.get()
            if shape == SHAPES[0]:
                l = self._num(self.ent1, "Length")
                w = self._num(self.ent2, "Width")
                t = self._num(self.ent3, "Thickness / Depth")
                vol_each = l * w * t
            elif shape == SHAPES[1]:
                d = self._num(self.ent1, "Diameter")
                h = self._num(self.ent2, "Height")
                vol_each = math.pi * (d / 2) ** 2 * h
            else:
                vol_each = self._num(self.ent1, "Volume")

            qty = self._num(self.qty_ent, "Number of pieces")
            waste = self._num(self.waste_ent, "Wastage", allow_zero=True)
        except ValueError as err:
            messagebox.showerror("Input error", str(err))
            return

        mix = MIX_CLASSES[self.class_var.get()]
        bag_kg = BAG_SIZES_KG[self.bag_var.get()]

        volume = vol_each * qty
        volume_w = volume * (1 + waste / 100.0)

        # Cement bags per m3 scaled for bag size (data is based on 40-kg bags)
        cement_per_m3 = mix["cement"] * 40.0 / bag_kg
        cement_exact = cement_per_m3 * volume_w
        cement_bags = math.ceil(cement_exact - 1e-9)
        sand = mix["sand"] * volume_w
        gravel = mix["gravel"] * volume_w

        self.res_vars["mix"].set(mix["ratio"])
        self.res_vars["volume"].set(f"{volume:,.3f} m3")
        self.res_vars["volume_w"].set(f"{volume_w:,.3f} m3")
        self.res_vars["cement"].set(f"{cement_bags:,} bags ({bag_kg} kg)")
        self.res_vars["cement_exact"].set(f"{cement_exact:,.2f} bags")
        self.res_vars["sand"].set(f"{sand:,.3f} m3")
        self.res_vars["gravel"].set(f"{gravel:,.3f} m3")

    def clear(self):
        for e in (self.ent1, self.ent2, self.ent3):
            e.delete(0, tk.END)
        self.qty_ent.delete(0, tk.END)
        self.qty_ent.insert(0, "1")
        self.waste_ent.delete(0, tk.END)
        self.waste_ent.insert(0, "5")
        for v in self.res_vars.values():
            v.set("-")

    def show_table(self):
        win = tk.Toplevel(self)
        win.title("Standard Mix Table (per 1 m3, 40-kg bags)")
        win.resizable(False, False)
        cols = ("Class", "Mix", "Cement (bags)", "Sand (m3)", "Gravel (m3)")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=len(MIX_CLASSES))
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=110, anchor="center")
        for name, d in MIX_CLASSES.items():
            tree.insert("", "end", values=(name.split("(")[0].strip(), d["ratio"],
                                           d["cement"], d["sand"], d["gravel"]))
        tree.pack(padx=10, pady=10)
        ttk.Label(win, text="Based on NSCP / DPWH Item 405 estimating values.\n"
                            "Verify with your project specifications.",
                  foreground="#555").pack(pady=(0, 10))


if __name__ == "__main__":
    ConcreteCalculator().mainloop()