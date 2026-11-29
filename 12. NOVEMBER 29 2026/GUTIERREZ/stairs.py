
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math

CHANNELS = [
    "C75x40x5",
    "C100x50x5",
    "C125x50x6",
    "C150x65x6",
    "C150x75x6",
    "C200x75x6",
    "C200x75x8",
    "C250x75x8",
]

class SteelStairGUI:

    def __init__(self, root):
        self.root = root
        self.root.title("Steel Stair Drawing Generator")
        self.root.geometry("1150x780")

        self.entries = {}

        panel = ttk.Frame(root, padding=10)
        panel.pack(side="left", fill="y")

        ttk.Label(
            panel, text="STEEL STAIR PARAMETERS",
            font=("Arial", 13, "bold")
        ).pack(pady=10)

        fields = [
            ("Total stair height (mm)", "3000"),
            ("Number of risers", "18"),
            ("Tread depth (mm)", "300"),
            ("Stair width (mm)", "1000"),
            ("Plate thickness (mm)", "2"),
            ("Bent return (mm)", "50"),
            ("Channel spacing from edge (mm)", "50"),
        ]

        for label, value in fields:
            row = ttk.Frame(panel)
            row.pack(fill="x", pady=4)

            ttk.Label(row, text=label, width=29).pack(side="left")

            entry = ttk.Entry(row, width=12)
            entry.insert(0, value)
            entry.pack(side="right")

            self.entries[label] = entry

        ttk.Label(
            panel, text="Channel Stringer Section",
            font=("Arial", 10, "bold")
        ).pack(pady=(15, 5))

        self.channel = ttk.Combobox(
            panel, values=CHANNELS, state="readonly", width=18
        )
        self.channel.current(3)
        self.channel.pack()

        ttk.Label(
            panel, text="Drawing Scale (display only)"
        ).pack(pady=(15, 5))

        self.scale = ttk.Combobox(
            panel, values=["Fit", "1:10", "1:20", "1:25"],
            state="readonly", width=18
        )
        self.scale.current(0)
        self.scale.pack()

        ttk.Button(
            panel, text="GENERATE DRAWING",
            command=self.generate
        ).pack(fill="x", pady=(25, 8))

        ttk.Button(
            panel, text="EXPORT SVG DRAWING",
            command=self.export_svg
        ).pack(fill="x", pady=5)

        ttk.Button(
            panel, text="CLEAR",
            command=self.clear
        ).pack(fill="x", pady=5)

        self.result = tk.Text(panel, width=42, height=13)
        self.result.pack(pady=15)

        drawing = ttk.Frame(root, padding=5)
        drawing.pack(side="right", fill="both", expand=True)

        ttk.Label(
            drawing, text="STAIR DRAWING PREVIEW",
            font=("Arial", 12, "bold")
        ).pack(pady=5)

        self.canvas = tk.Canvas(
            drawing, background="white"
        )
        self.canvas.pack(fill="both", expand=True)

        self.data = None
        self.root.after(200, self.generate)

    def get_value(self, label):
        return float(self.entries[label].get())

    def clear(self):
        self.canvas.delete("all")
        self.result.delete("1.0", "end")

    def calculate(self):
        height = self.get_value("Total stair height (mm)")
        risers = int(self.get_value("Number of risers"))
        tread = self.get_value("Tread depth (mm)")
        width = self.get_value("Stair width (mm)")
        plate = self.get_value("Plate thickness (mm)")
        bend = self.get_value("Bent return (mm)")
        edge = self.get_value("Channel spacing from edge (mm)")

        if height <= 0 or risers < 2:
            raise ValueError("Invalid stair height or riser count.")

        if tread <= 0 or width <= 0 or plate <= 0 or bend < 0:
            raise ValueError("Dimensions must be positive.")

        if edge < 0 or 2 * edge >= width:
            raise ValueError("Invalid channel edge spacing.")

        if plate > 20:
            raise ValueError("Check plate thickness input.")

        rise = height / risers
        steps = risers - 1
        run = steps * tread
        slope = math.degrees(math.atan2(height, run))
        length = math.sqrt(height**2 + run**2)

        self.data = {
            "height": height,
            "risers": risers,
            "steps": steps,
            "rise": rise,
            "tread": tread,
            "width": width,
            "run": run,
            "slope": slope,
            "length": length,
            "plate": plate,
            "bend": bend,
            "edge": edge,
            "channel": self.channel.get()
        }

    def generate(self):
        try:
            self.calculate()
            self.draw()
            d = self.data

            self.result.delete("1.0", "end")
            self.result.insert("end", "STAIR GEOMETRY\n")
            self.result.insert("end", "-------------------------\n")
            self.result.insert(
                "end", f"Total height: {d['height']:.1f} mm\n"
            )
            self.result.insert(
                "end", f"Number of risers: {d['risers']}\n"
            )
            self.result.insert(
                "end", f"Number of treads: {d['steps']}\n"
            )
            self.result.insert(
                "end", f"Riser height: {d['rise']:.2f} mm\n"
            )
            self.result.insert(
                "end", f"Tread depth: {d['tread']:.1f} mm\n"
            )
            self.result.insert(
                "end", f"Horizontal run: {d['run']:.1f} mm\n"
            )
            self.result.insert(
                "end", f"Stringer length: {d['length']:.1f} mm\n"
            )
            self.result.insert(
                "end", f"Stair slope: {d['slope']:.2f} degrees\n"
            )
            self.result.insert(
                "end", f"Channel: {d['channel']}\n"
            )
            self.result.insert(
                "end", f"Plate: {d['plate']} mm\n"
            )
            self.result.insert(
                "end", f"Bent return: {d['bend']} mm\n"
            )

        except Exception as e:
            messagebox.showerror("Input Error", str(e))

    def draw(self):
        self.canvas.delete("all")
        d = self.data

        self.root.update_idletasks()

        cw = self.canvas.winfo_width()
        ch = self.canvas.winfo_height()

        margin = 65
        available_w = cw - 2 * margin
        available_h = ch - 2 * margin - 100

        scale = min(
            available_w / (d["run"] + 250),
            available_h / (d["height"] + 350)
        )

        scale = max(scale, 0.01)

        x0 = margin + 30
        y0 = ch - margin - 100

        tread = d["tread"] * scale
        rise = d["rise"] * scale
        bend = d["bend"] * scale
        height = d["height"] * scale
        width = d["width"] * scale

        # SIDE ELEVATION
        self.canvas.create_text(
            180, 25, text="SIDE ELEVATION",
            font=("Arial", 11, "bold")
        )

        # Floor reference
        self.canvas.create_line(
            x0 - 30, y0, x0 + d["run"]*scale + 100,
            y0, fill="black", width=2
        )

        # Stair treads
        for i in range(d["steps"]):
            x = x0 + i * tread
            y = y0 - (i + 1) * rise

            # Horizontal chequer plate
            self.canvas.create_rectangle(
                x, y, x + tread, y + d["plate"]*scale,
                outline="blue", width=2
            )

            # Bent return at rear and front
            self.canvas.create_line(
                x, y,
                x, y + bend,
                fill="blue", width=2
            )

            self.canvas.create_line(
                x + tread, y,
                x + tread, y + bend,
                fill="blue", width=2
            )

        # Channel stringer side profile - schematic
        x_start = x0
        y_start = y0 + 15
        x_end = x0 + d["run"] * scale
        y_end = y0 - height + 15

        self.canvas.create_line(
            x_start, y_start, x_end, y_end,
            fill="red", width=5
        )

        self.canvas.create_line(
            x_start, y_start + 8, x_end, y_end + 8,
            fill="red", width=2
        )

        # Dimensions
        self.canvas.create_text(
            x0 + d["run"]*scale/2,
            y0 + 28,
            text=f"RUN = {d['run']:.0f} mm"
        )

        self.canvas.create_text(
            x0 - 20, y0 - height/2,
            text=f"H = {d['height']:.0f} mm",
            angle=90
        )

        self.canvas.create_text(
            x0 + d["run"]*scale/2,
            y0 - height/2 - 35,
            text=f"{d['risers']} RISERS @ {d['rise']:.1f} mm"
        )

        # PLAN VIEW
        py = y0 + 95
        px = x0

        self.canvas.create_text(
            px + width/2, py - 25,
            text="PLAN VIEW",
            font=("Arial", 11, "bold")
        )

        # Stair boundary
        self.canvas.create_rectangle(
            px, py, px + d["run"]*scale,
            py + width, outline="black", width=2
        )

        # Two channel stringers
        edge = d["edge"] * scale

        for yy in [py + edge, py + width - edge]:
            self.canvas.create_rectangle(
                px, yy - 4, px + d["run"]*scale,
                yy + 4, fill="red", outline="red"
            )

        # Tread divisions
        for i in range(d["steps"] + 1):
            xx = px + i * tread
            self.canvas.create_line(
                xx, py, xx, py + width,
                fill="blue", width=1
            )

        self.canvas.create_text(
            px + d["run"]*scale/2,
            py + width + 18,
            text=f"WIDTH = {d['width']:.0f} mm"
        )

        self.canvas.create_text(
            cw/2, ch - 15,
            text=f"CHANNEL STRINGERS: 2 - {d['channel']}  |  "
                 f"CHEQUER PLATE: {d['plate']} mm",
            font=("Arial", 9, "bold")
        )

    def export_svg(self):
        if self.data is None:
            self.generate()

        if self.data is None:
            return

        d = self.data

        filename = filedialog.asksaveasfilename(
            defaultextension=".svg",
            filetypes=[("SVG Drawing", "*.svg")]
        )

        if not filename:
            return

        # Create dimensioned vector side elevation and plan.
        scale = 0.35
        x0, y0 = 100, 700
        tread = d["tread"] * scale
        rise = d["rise"] * scale
        run = d["run"] * scale
        height = d["height"] * scale
        bend = d["bend"] * scale
        width = d["width"] * scale

        elements = []

        def line(x1, y1, x2, y2, color="black", sw=2):
            elements.append(
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" '
                f'x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="{color}" stroke-width="{sw}"/>'
            )

        def rect(x, y, w, h, color="black"):
            elements.append(
                f'<rect x="{x:.2f}" y="{y:.2f}" '
                f'width="{w:.2f}" height="{h:.2f}" '
                f'fill="none" stroke="{color}" stroke-width="2"/>'
            )

        def txt(x, y, value, size=14):
            elements.append(
                f'<text x="{x:.2f}" y="{y:.2f}" '
                f'font-size="{size}" font-family="Arial">{value}</text>'
            )

        txt(100, 40, "STEEL STAIR - SIDE ELEVATION", 20)

        # Side elevation
        line(x0-20, y0, x0+run+60, y0, "black", 2)

        for i in range(d["steps"]):
            x = x0 + i*tread
            y = y0 - (i+1)*rise
            rect(x, y, tread, d["plate"]*scale, "blue")
            line(x, y, x, y+bend, "blue")
            line(x+tread, y, x+tread, y+bend, "blue")

        # Stringer schematic
        line(x0, y0+15, x0+run, y0-height+15, "red", 6)

        txt(x0+run/2, y0+35, f"RUN = {d['run']:.0f} mm")
        txt(x0+run/2, y0-height-20,
            f"HEIGHT = {d['height']:.0f} mm")
        txt(x0, y0-height-45,
            f"{d['risers']} RISERS @ {d['rise']:.1f} mm")

        # Plan view
        px, py = 100, 850
        txt(px, py-35, "STAIR PLAN", 20)
        rect(px, py, run, width)

        edge = d["edge"]*scale

        for yy in [py+edge, py+width-edge]:
            line(px, yy, px+run, yy, "red", 5)

        for i in range(d["steps"]+1):
            line(px+i*tread, py, px+i*tread, py+width, "blue", 1)

        txt(px, py+width+30,
            f"WIDTH = {d['width']:.0f} mm")

        txt(100, 1050,
            f"2 CHANNEL STRINGERS: {d['channel']}")
        txt(100, 1080,
            f"CHEQUERED PLATE: {d['plate']} mm")
        txt(100, 1110,
            f"BENT RETURNS: {d['bend']} mm")

        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'width="1600" height="1200" viewBox="0 0 1600 1200">'
            '<rect width="100%" height="100%" fill="white"/>'
            + "".join(elements) + '</svg>'
        )

        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(svg)

            messagebox.showinfo(
                "Export Complete",
                "SVG drawing successfully exported."
            )

        except Exception as e:
            messagebox.showerror("Export Error", str(e))


if __name__ == "__main__":
    root = tk.Tk()
    app = SteelStairGUI(root)
    root.mainloop()
