#!/usr/bin/env python3
"""
Quantity Estimator - 1 Story Building  (v2)
-------------------------------------------
For each item: description, length, width, height, number of items, unit,
unit cost, waste % and (optionally) a material type. The script calculates
volume, area, net quantity, gross quantity (net + waste), cost, and a
material breakdown (cement, sand, aggregate, bricks). Results can be exported
to CSV or to Excel (with live formulas).

Dimensions are in metres. Net quantity is picked from the unit of measure:
    m3 -> volume   (L x W x H x No.)
    m2 -> area     (L x W x No.  or  L x H x No. for walls where W = 0)
    m  -> length   (L x No.)
    no -> count    (No.)

Gross quantity = net quantity x (1 + waste%).  Cost = gross quantity x rate.
Materials are worked out from the gross quantity of items tagged with a
material type: "concrete", "brickwork" or "plaster".
"""

import csv
import math
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# SETTINGS - adjust to your region / specification
# ---------------------------------------------------------------------------
CEMENT_BAG_M3 = 0.0347           # volume of one 50 kg bag of cement (m3)

CONCRETE_MIX = (1, 2, 4)         # cement : sand : aggregate
CONCRETE_DRY_FACTOR = 1.54       # dry volume / wet volume

BRICK_MORTAR_MIX = (1, 4)        # cement : sand
PLASTER_MIX = (1, 4)             # cement : sand
MORTAR_DRY_FACTOR = 1.27         # dry volume / wet volume (brick mortar)
PLASTER_DRY_FACTOR = 1.30        # dry volume / wet volume (plaster)

BRICKS_PER_M2 = 55               # half-brick (single skin) wall, 10 mm joints
BRICK_MORTAR_M3_PER_M2 = 0.03    # wet mortar per m2 of that wall
PLASTER_THICKNESS = 0.012        # m (12 mm)

# Material unit rates (for the reference cost of the breakdown)
MATERIAL_RATES = {
    "Cement":           ("bag", 8.00),
    "Sand":             ("m3", 25.00),
    "Coarse aggregate": ("m3", 30.00),
    "Bricks":           ("no", 0.25),
}


@dataclass
class Item:
    description: str
    length: float
    width: float
    height: float
    number: int
    unit: str            # "m3", "m2", "m" or "no"
    unit_cost: float     # cost per unit
    waste_pct: float = 0.0   # e.g. 5 means 5 %
    material: str = ""       # "", "concrete", "brickwork" or "plaster"

    @property
    def volume(self) -> float:
        if self.length and self.width and self.height:
            return self.length * self.width * self.height * self.number
        return 0.0

    @property
    def area(self) -> float:
        if self.length and self.width:
            return self.length * self.width * self.number
        if self.length and self.height:
            return self.length * self.height * self.number
        return 0.0

    @property
    def quantity(self) -> float:
        """Net quantity (no waste)."""
        if self.unit == "m3":
            return self.volume
        if self.unit == "m2":
            return self.area
        if self.unit == "m":
            return self.length * self.number
        return float(self.number)

    @property
    def gross_quantity(self) -> float:
        """Quantity including waste."""
        return self.quantity * (1 + self.waste_pct / 100)

    @property
    def cost(self) -> float:
        return self.gross_quantity * self.unit_cost


# ---------------------------------------------------------------------------
# Sample data: a small 1-story building (8 m x 6 m). Edit freely.
# (description, L, W, H, nos, unit, rate, waste %, material)
# ---------------------------------------------------------------------------
SAMPLE_ITEMS = [
    Item("Excavation for footings",        0.60, 0.60, 1.00, 12, "m3", 15.0,   0, ""),
    Item("Footing concrete",               0.60, 0.60, 0.30, 12, "m3", 120.0,  5, "concrete"),
    Item("Ground slab concrete",           8.00, 6.00, 0.10,  1, "m3", 110.0,  5, "concrete"),
    Item("Columns (0.25 x 0.25 x 3.0)",    0.25, 0.25, 3.00, 12, "m3", 130.0,  5, "concrete"),
    Item("Brick wall - external",         28.00, 0.00, 3.00,  1, "m2", 25.0,   5, "brickwork"),
    Item("Brick wall - internal",          9.00, 0.00, 3.00,  1, "m2", 22.0,   5, "brickwork"),
    Item("Plaster (both faces of walls)", 37.00, 0.00, 3.00,  2, "m2", 8.0,   10, "plaster"),
    Item("Floor tiles",                    8.00, 6.00, 0.00,  1, "m2", 18.0,  10, ""),
    Item("Roof sheeting",                  8.50, 6.50, 0.00,  1, "m2", 20.0,   5, ""),
    Item("Ceiling board",                  8.00, 6.00, 0.00,  1, "m2", 12.0,   5, ""),
    Item("Wall paint",                    37.00, 0.00, 3.00,  2, "m2", 4.5,    5, ""),
    Item("Doors",                          0.90, 0.00, 2.10,  4, "no", 150.0,  0, ""),
    Item("Windows",                        1.20, 0.00, 1.20,  6, "no", 100.0,  0, ""),
]


# ---------------------------------------------------------------------------
# Material breakdown
# ---------------------------------------------------------------------------
def _mix(wet_volume: float, mix: tuple, dry_factor: float):
    """Return (cement bags, sand m3, aggregate m3) for a wet volume."""
    dry = wet_volume * dry_factor
    parts = sum(mix)
    cement_bags = dry * mix[0] / parts / CEMENT_BAG_M3
    sand = dry * mix[1] / parts
    aggregate = dry * mix[2] / parts if len(mix) == 3 else 0.0
    return cement_bags, sand, aggregate


def material_breakdown(items: list[Item]) -> dict:
    """Total cement, sand, aggregate and bricks for tagged items."""
    totals = {"Cement": 0.0, "Sand": 0.0, "Coarse aggregate": 0.0, "Bricks": 0.0}

    for it in items:
        q = it.gross_quantity
        if it.material == "concrete":
            c, s, a = _mix(q, CONCRETE_MIX, CONCRETE_DRY_FACTOR)
        elif it.material == "brickwork":
            totals["Bricks"] += q * BRICKS_PER_M2
            c, s, a = _mix(q * BRICK_MORTAR_M3_PER_M2, BRICK_MORTAR_MIX, MORTAR_DRY_FACTOR)
        elif it.material == "plaster":
            c, s, a = _mix(q * PLASTER_THICKNESS, PLASTER_MIX, PLASTER_DRY_FACTOR)
        else:
            continue
        totals["Cement"] += c
        totals["Sand"] += s
        totals["Coarse aggregate"] += a

    return totals


def material_rows(items: list[Item]) -> list[tuple]:
    """(name, quantity to order, unit, rate, cost) - bags and bricks rounded up."""
    rows = []
    for name, qty in material_breakdown(items).items():
        unit, rate = MATERIAL_RATES[name]
        qty = math.ceil(qty) if unit in ("bag", "no") else round(qty, 2)
        rows.append((name, qty, unit, rate, qty * rate))
    return rows


# ---------------------------------------------------------------------------
# Console output
# ---------------------------------------------------------------------------
def print_table(items: list[Item]) -> float:
    header = (f"{'No':>3} {'Description':<31}{'L':>7}{'W':>7}{'H':>7}{'Nos':>5}"
              f"{'Volume':>9}{'Area':>9}{'Net Qty':>9}{'Waste%':>7}{'Gross':>9}"
              f"{'Unit':>5}{'Rate':>9}{'Cost':>12}")
    line = "-" * len(header)
    print(line)
    print(header)
    print(line)

    total = 0.0
    for i, it in enumerate(items, start=1):
        total += it.cost
        print(f"{i:>3} {it.description:<31}{it.length:>7.2f}{it.width:>7.2f}"
              f"{it.height:>7.2f}{it.number:>5}{it.volume:>9.2f}{it.area:>9.2f}"
              f"{it.quantity:>9.2f}{it.waste_pct:>7.1f}{it.gross_quantity:>9.2f}"
              f"{it.unit:>5}{it.unit_cost:>9.2f}{it.cost:>12,.2f}")

    print(line)
    print(f"{'TOTAL COST':>{len(line) - 12}}{total:>12,.2f}")
    print(line)
    return total


def print_materials(items: list[Item]) -> None:
    rows = material_rows(items)
    if not any(r[1] for r in rows):
        return
    print("\nMATERIAL BREAKDOWN (from items tagged concrete / brickwork / plaster)")
    print("-" * 62)
    print(f"{'Material':<20}{'Quantity':>12}{'Unit':>6}{'Rate':>10}{'Cost':>12}")
    print("-" * 62)
    for name, qty, unit, rate, cost in rows:
        print(f"{name:<20}{qty:>12,.2f}{unit:>6}{rate:>10.2f}{cost:>12,.2f}")
    print("-" * 62)
    print("Note: material costs are for reference only. They are already")
    print("included in the item rates above, so they are not added to the total.")


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------
def export_csv(items: list[Item], filename: str = "quantity_estimate.csv") -> None:
    with open(filename, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Description", "Length", "Width", "Height", "Number", "Volume",
                    "Area", "Net Qty", "Waste %", "Gross Qty", "Unit", "Unit Cost",
                    "Cost", "Material"])
        for it in items:
            w.writerow([it.description, it.length, it.width, it.height, it.number,
                        round(it.volume, 3), round(it.area, 3),
                        round(it.quantity, 3), it.waste_pct,
                        round(it.gross_quantity, 3), it.unit, it.unit_cost,
                        round(it.cost, 2), it.material])
        w.writerow(["TOTAL"] + [""] * 11 + [round(sum(i.cost for i in items), 2)])
        w.writerow([])
        w.writerow(["Material", "Quantity", "Unit", "Rate", "Cost"])
        for name, qty, unit, rate, cost in material_rows(items):
            w.writerow([name, qty, unit, rate, round(cost, 2)])
    print(f"Saved to {filename}")


def export_excel(items: list[Item], filename: str = "quantity_estimate.xlsx") -> None:
    """Excel workbook with live formulas (edit a blue cell and it recalculates)."""
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    except ImportError:
        print("Excel export needs openpyxl:  pip install openpyxl")
        return

    font = Font(name="Arial", size=10)
    bold = Font(name="Arial", size=10, bold=True)
    blue = Font(name="Arial", size=10, color="0000FF")           # inputs
    head_font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    head_fill = PatternFill("solid", fgColor="1F4E78")
    thin = Side(style="thin", color="BBBBBB")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)

    wb = Workbook()
    ws = wb.active
    ws.title = "Estimate"

    ws["A1"] = "Quantity Estimate - 1 Story Building"
    ws["A1"].font = Font(name="Arial", size=14, bold=True)
    ws["A2"] = ("Blue = input cells you can change. Dimensions in metres. "
                "Gross Qty = Net Qty x (1 + Waste %). Cost = Gross Qty x Unit Cost.")
    ws["A2"].font = Font(name="Arial", size=9, italic=True)

    headers = ["No", "Description", "Length", "Width", "Height", "Nos", "Volume",
               "Area", "Unit", "Net Qty", "Waste %", "Gross Qty", "Unit Cost",
               "Cost", "Material"]
    hr = 4
    for c, h in enumerate(headers, start=1):
        cell = ws.cell(row=hr, column=c, value=h)
        cell.font, cell.fill, cell.border = head_font, head_fill, box
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    first = hr + 1
    for i, it in enumerate(items):
        r = first + i
        values = {1: i + 1, 2: it.description, 3: it.length, 4: it.width,
                  5: it.height, 6: it.number, 9: it.unit,
                  11: it.waste_pct / 100, 13: it.unit_cost, 15: it.material or "-"}
        for col, v in values.items():
            ws.cell(row=r, column=col, value=v)
        # formulas
        ws.cell(row=r, column=7,
                value=f"=IF(AND(C{r}>0,D{r}>0,E{r}>0),C{r}*D{r}*E{r}*F{r},0)")
        ws.cell(row=r, column=8,
                value=f"=IF(AND(C{r}>0,D{r}>0),C{r}*D{r}*F{r},"
                      f"IF(AND(C{r}>0,E{r}>0),C{r}*E{r}*F{r},0))")
        ws.cell(row=r, column=10,
                value=f'=IF(I{r}="m3",G{r},IF(I{r}="m2",H{r},IF(I{r}="m",C{r}*F{r},F{r})))')
        ws.cell(row=r, column=12, value=f"=J{r}*(1+K{r})")
        ws.cell(row=r, column=14, value=f"=L{r}*M{r}")

        for col in range(1, 16):
            cell = ws.cell(row=r, column=col)
            cell.border = box
            cell.font = blue if col in (2, 3, 4, 5, 6, 9, 11, 13, 15) else font
        for col in (3, 4, 5):
            ws.cell(row=r, column=col).number_format = "0.00"
        for col in (7, 8, 10, 12):
            ws.cell(row=r, column=col).number_format = "#,##0.00"
        ws.cell(row=r, column=11).number_format = "0.0%"
        ws.cell(row=r, column=13).number_format = "#,##0.00"
        ws.cell(row=r, column=14).number_format = "#,##0.00"

    last = first + len(items) - 1
    tr = last + 1
    ws.cell(row=tr, column=13, value="TOTAL COST").font = bold
    total = ws.cell(row=tr, column=14, value=f"=SUM(N{first}:N{last})")
    total.font, total.number_format = bold, "#,##0.00"
    total.border = Border(top=Side(style="medium"), bottom=Side(style="double"))

    for col, w in zip("ABCDEFGHIJKLMNO",
                      [5, 34, 9, 9, 9, 6, 10, 10, 7, 11, 9, 11, 11, 14, 12]):
        ws.column_dimensions[col].width = w
    ws.row_dimensions[hr].height = 28
    ws.freeze_panes = ws.cell(row=first, column=3)

    # ---- Materials sheet --------------------------------------------------
    wm = wb.create_sheet("Materials")
    wm["A1"] = "Material Breakdown"
    wm["A1"].font = Font(name="Arial", size=14, bold=True)
    wm["A2"] = ("Quantities come from items tagged concrete / brickwork / plaster. "
                "Bags and bricks are rounded up. Costs are for reference and are "
                "already included in the item rates on the Estimate sheet.")
    wm["A2"].font = Font(name="Arial", size=9, italic=True)
    for c, h in enumerate(["Material", "Quantity", "Unit", "Rate", "Cost"], start=1):
        cell = wm.cell(row=4, column=c, value=h)
        cell.font, cell.fill, cell.border = head_font, head_fill, box
        cell.alignment = Alignment(horizontal="center")
    rows = material_rows(items)
    for i, (name, qty, unit, rate, _) in enumerate(rows):
        r = 5 + i
        wm.cell(row=r, column=1, value=name)
        wm.cell(row=r, column=2, value=qty)
        wm.cell(row=r, column=3, value=unit)
        wm.cell(row=r, column=4, value=rate)
        wm.cell(row=r, column=5, value=f"=B{r}*D{r}")
        for col in range(1, 6):
            cell = wm.cell(row=r, column=col)
            cell.border = box
            cell.font = blue if col in (2, 4) else font
        for col in (2, 4, 5):
            wm.cell(row=r, column=col).number_format = "#,##0.00"
    end = 4 + len(rows)
    wm.cell(row=end + 1, column=4, value="TOTAL").font = bold
    t = wm.cell(row=end + 1, column=5, value=f"=SUM(E5:E{end})")
    t.font, t.number_format = bold, "#,##0.00"
    for col, w in zip("ABCDE", [22, 12, 8, 10, 14]):
        wm.column_dimensions[col].width = w

    # ---- Assumptions sheet ------------------------------------------------
    wa = wb.create_sheet("Assumptions")
    wa["A1"] = "Assumptions used for the material breakdown"
    wa["A1"].font = Font(name="Arial", size=12, bold=True)
    notes = [
        ("Cement bag volume (m3)", CEMENT_BAG_M3, "50 kg bag"),
        ("Concrete mix (cement:sand:aggregate)", ":".join(map(str, CONCRETE_MIX)), ""),
        ("Concrete dry/wet factor", CONCRETE_DRY_FACTOR, "typical value"),
        ("Brick mortar mix", ":".join(map(str, BRICK_MORTAR_MIX)), ""),
        ("Plaster mix", ":".join(map(str, PLASTER_MIX)), ""),
        ("Mortar dry/wet factor", MORTAR_DRY_FACTOR, "typical value"),
        ("Plaster dry/wet factor", PLASTER_DRY_FACTOR, "typical value"),
        ("Bricks per m2 of wall", BRICKS_PER_M2, "half-brick wall, 10 mm joints"),
        ("Mortar per m2 of brick wall (m3)", BRICK_MORTAR_M3_PER_M2, "wet volume"),
        ("Plaster thickness (m)", PLASTER_THICKNESS, "12 mm"),
        ("Unit rates and waste %", "sample values", "replace with your own prices"),
    ]
    for i, (a, b, c) in enumerate(notes, start=3):
        wa.cell(row=i, column=1, value=a).font = font
        wa.cell(row=i, column=2, value=b).font = font
        wa.cell(row=i, column=3, value=c).font = font
    wa.column_dimensions["A"].width = 38
    wa.column_dimensions["B"].width = 16
    wa.column_dimensions["C"].width = 34

    wb.save(filename)
    print(f"Saved to {filename}")


# ---------------------------------------------------------------------------
# Input
# ---------------------------------------------------------------------------
def ask_float(prompt: str, default: float = 0.0) -> float:
    while True:
        raw = input(prompt).strip()
        if not raw:
            return default
        try:
            return float(raw)
        except ValueError:
            print("  Please enter a number.")


def input_items() -> list[Item]:
    items = []
    print("Enter items (leave description blank to finish).")
    while True:
        desc = input("\nDescription: ").strip()
        if not desc:
            break
        length = ask_float("  Length (m): ")
        width = ask_float("  Width (m) [0 for walls]: ")
        height = ask_float("  Height/thickness (m): ")
        number = int(ask_float("  Number of items [1]: ", 1))
        unit = ""
        while unit not in ("m3", "m2", "m", "no"):
            unit = input("  Unit (m3 / m2 / m / no): ").strip().lower()
        rate = ask_float("  Unit cost: ")
        waste = ask_float("  Waste % [5]: ", 5)
        material = "x"
        while material not in ("", "concrete", "brickwork", "plaster"):
            material = input("  Material type (concrete / brickwork / plaster / blank): ").strip().lower()
        items.append(Item(desc, length, width, height, number, unit, rate, waste, material))
    return items


def main() -> None:
    print("\n=== QUANTITY ESTIMATOR - 1 STORY BUILDING ===")
    choice = input("Use [S]ample data or [E]nter your own items? (S/E): ").strip().lower()
    items = input_items() if choice == "e" else SAMPLE_ITEMS
    if not items:
        print("No items entered.")
        return

    print()
    print_table(items)
    print_materials(items)

    print("\nExport options:  [C]SV   [X] Excel   [B]oth   [N]one")
    out = input("Choice: ").strip().lower()
    if out in ("c", "b"):
        export_csv(items)
    if out in ("x", "b"):
        export_excel(items)


if __name__ == "__main__":
    main()