"""
================================================================================
2D HOWE ROOF TRUSS STRUCTURAL ANALYSIS APPLICATION (SINGLE-FILE GUI)
================================================================================
Description:
    A self-contained structural analysis desktop GUI built with Tkinter, NumPy,
    and Matplotlib that automatically generates, solves, and visualizes a simply
    supported pitched Howe Roof Truss using the 2D Direct Stiffness Method (FEA).

Howe Truss Geometry Convention:
    - Even number of equal panels (N = 4, 6, 8, 10, 12...) across total span L.
    - Symmetric pitched top chord peaking at midspan with height H.
    - Pin support at left eave (x = 0, y = 0); Roller support at right eave (x = L, y = 0).
    - Vertical web members at every interior panel station.
    - Diagonal web members slope UPWARD toward the center ridge (characteristic of
      a Howe truss, placing diagonals in compression and verticals in tension
      under standard downward gravity loads).

Sign Conventions:
    - Downward nodal loads are entered as POSITIVE values (converted to -Y internally).
    - Axial Member Forces:
        * (+) POSITIVE = TENSION
        * (-) NEGATIVE = COMPRESSION
    - Support Reactions:
        * (+) POSITIVE = Upward (Y) / Rightward (X)

Author: Structural Engineering Automation Workshop
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


class HoweTrussApp:
    """Main GUI and 2D Finite Element Solver for a Pitched Howe Roof Truss."""

    def __init__(self, root: tk.Tk):
        """Initialize the main application window, frames, inputs, tables, and canvas."""
        self.root = root
        self.root.title("2D Howe Roof Truss Structural Analyzer (Direct Stiffness Method)")
        self.root.geometry("1280x780")
        self.root.minsize(1100, 680)

        # Configure clean engineering UI styling
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Header.TLabel", font=("Segoe UI", 11, "bold"), foreground="#1f4e78")
        style.configure("Calc.TButton", font=("Segoe UI", 10, "bold"), padding=6)
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

        # Split layout: Left control/output panel | Right interactive truss plot
        self.left_frame = ttk.Frame(self.root, padding="12")
        self.left_frame.pack(side=tk.LEFT, fill=tk.Y)

        self.right_frame = ttk.Frame(self.root, padding="10")
        self.right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self._build_input_panel()
        self._build_output_panel()
        self._build_plot_panel()

        # Run initial analysis with default parameters upon startup
        self.run_analysis()

    def _build_input_panel(self):
        """Construct geometry, material, and loading input fields."""
        ttk.Label(
            self.left_frame,
            text="1. HOWE TRUSS PARAMETERS",
            style="Header.TLabel"
        ).pack(anchor=tk.W, pady=(0, 6))

        input_box = ttk.LabelFrame(self.left_frame, text="Geometry, Material & Gravity Loads", padding="10")
        input_box.pack(fill=tk.X, pady=(0, 8))

        # Parameter definitions: key -> (Display Label, Default Value)
        param_defs = {
            "span": ("Total Truss Span, L (m):", "12.0"),
            "height": ("Ridge Height at Midspan, H (m):", "3.0"),
            "panels": ("Number of Panels (Even, >= 4):", "6"),
            "E_gpa": ("Modulus of Elasticity, E (GPa):", "200.0"),
            "area_cm2": ("Member Cross-Section Area, A (cm²):", "25.0"),
            "p_top": ("Interior Top-Chord Point Load, P_top (kN, ↓+):", "15.0"),
            "p_eave": ("Eave Top-Chord Point Load, P_eave (kN, ↓+):", "7.5"),
            "p_bot": ("Interior Bottom-Chord Load, P_bot (kN, ↓+):", "5.0"),
            "scale_def": ("Deflection Magnification Factor:", "50"),
        }

        self.entries = {}
        for row_idx, (key, (label_text, default_val)) in enumerate(param_defs.items()):
            ttk.Label(input_box, text=label_text).grid(
                row=row_idx, column=0, sticky=tk.W, pady=3, padx=(0, 10)
            )
            entry = ttk.Entry(input_box, width=12, justify=tk.RIGHT)
            entry.insert(0, default_val)
            entry.grid(row=row_idx, column=1, sticky=tk.E, pady=3)
            self.entries[key] = entry

        # Action Buttons
        btn_row = ttk.Frame(self.left_frame)
        btn_row.pack(fill=tk.X, pady=6)

        ttk.Button(
            btn_row,
            text="Analyze Howe Truss",
            style="Calc.TButton",
            command=self.run_analysis
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        ttk.Button(
            btn_row,
            text="Reset Defaults",
            command=self.reset_defaults
        ).pack(side=tk.RIGHT)

    def _build_output_panel(self):
        """Construct summary text box and member force Treeview table."""
        ttk.Label(
            self.left_frame,
            text="2. STRUCTURAL ANALYSIS OUTPUTS",
            style="Header.TLabel"
        ).pack(anchor=tk.W, pady=(6, 4))

        # Summary reactions & max deflection display
        summary_box = ttk.LabelFrame(self.left_frame, text="Equilibrium & Deflection Summary", padding="6")
        summary_box.pack(fill=tk.X, pady=(0, 8))

        self.summary_text = tk.Text(
            summary_box,
            width=46,
            height=8,
            font=("Consolas", 9),
            bg="#f8f9fa",
            relief=tk.FLAT,
            padx=6,
            pady=4
        )
        self.summary_text.pack(fill=tk.X)
        self.summary_text.config(state=tk.DISABLED)

        # Scrollable Table for Individual Member Axial Forces & Stresses
        table_box = ttk.LabelFrame(self.left_frame, text="Member Axial Forces (+ Tension / - Compression)", padding="6")
        table_box.pack(fill=tk.BOTH, expand=True)

        columns = ("id", "group", "nodes", "force", "stress", "state")
        self.tree = ttk.Treeview(table_box, columns=columns, show="headings", height=12)

        self.tree.heading("id", text="Mem")
        self.tree.heading("group", text="Type")
        self.tree.heading("nodes", text="Nodes")
        self.tree.heading("force", text="Force (kN)")
        self.tree.heading("stress", text="Stress (MPa)")
        self.tree.heading("state", text="State")

        self.tree.column("id", width=42, anchor=tk.CENTER)
        self.tree.column("group", width=92, anchor=tk.W)
        self.tree.column("nodes", width=58, anchor=tk.CENTER)
        self.tree.column("force", width=78, anchor=tk.E)
        self.tree.column("stress", width=80, anchor=tk.E)
        self.tree.column("state", width=65, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_box, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_plot_panel(self):
        """Embed a 2-subplot Matplotlib figure (Force Diagram + Deflected Shape)."""
        self.fig, (self.ax_force, self.ax_def) = plt.subplots(
            nrows=2,
            ncols=1,
            figsize=(8.0, 7.2),
            dpi=100
        )
        self.fig.tight_layout(pad=2.8)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def reset_defaults(self):
        """Restore default input parameters and re-run the analysis."""
        defaults = {
            "span": "12.0",
            "height": "3.0",
            "panels": "6",
            "E_gpa": "200.0",
            "area_cm2": "25.0",
            "p_top": "15.0",
            "p_eave": "7.5",
            "p_bot": "5.0",
            "scale_def": "50",
        }
        for key, val in defaults.items():
            self.entries[key].delete(0, tk.END)
            self.entries[key].insert(0, val)
        self.run_analysis()

    def parse_inputs(self) -> dict:
        """Read and validate all user inputs from the GUI."""
        try:
            L = float(self.entries["span"].get())
            H = float(self.entries["height"].get())
            N = int(self.entries["panels"].get())
            E_gpa = float(self.entries["E_gpa"].get())
            area_cm2 = float(self.entries["area_cm2"].get())
            p_top = float(self.entries["p_top"].get())
            p_eave = float(self.entries["p_eave"].get())
            p_bot = float(self.entries["p_bot"].get())
            scale_def = float(self.entries["scale_def"].get())
        except ValueError:
            raise ValueError("Please enter valid numeric values in all input fields.")

        if L <= 0 or H <= 0:
            raise ValueError("Span (L) and Ridge Height (H) must be greater than 0 m.")
        if N < 4 or N % 2 != 0:
            raise ValueError("Number of panels (N) must be an EVEN integer >= 4 (e.g., 4, 6, 8, 10).")
        if E_gpa <= 0 or area_cm2 <= 0:
            raise ValueError("Elastic Modulus (E) and Area (A) must be strictly positive.")

        return {
            "L": L,
            "H": H,
            "N": N,
            "E_kpa": E_gpa * 1e6,       # Convert GPa -> kN/m² (kPa)
            "A_m2": area_cm2 * 1e-4,    # Convert cm² -> m²
            "p_top": p_top,
            "p_eave": p_eave,
            "p_bot": p_bot,
            "scale_def": scale_def,
        }

    def generate_howe_truss(self, params: dict):
        """
        Programmatically generate nodes, members, boundary conditions, and nodal loads
        for a symmetric pitched Howe Roof Truss with N panels.

        Node Numbering Scheme (1-based for engineering readability, 0-based internally):
            - Bottom chord nodes: 0 to N  (stations i = 0, 1, ..., N along y = 0)
            - Top chord interior nodes: (N + 1) to (2N - 1) corresponding to stations i = 1 .. N-1
              (Note: at i = 0 and i = N, top and bottom chords meet at the eave nodes 0 and N).
        """
        L = params["L"]
        H = params["H"]
        N = params["N"]
        half_N = N // 2
        dx = L / N

        coords = []  # List of (x, y) tuples

        # 1. Bottom Chord Nodes: indices 0 .. N
        for i in range(N + 1):
            coords.append((i * dx, 0.0))

        # 2. Top Chord Interior Nodes: indices N+1 .. 2N-1 (for stations i = 1 .. N-1)
        top_node_map = {0: 0, N: N}  # Eave nodes shared by top and bottom chords
        for i in range(1, N):
            x_i = i * dx
            # Linear roof pitch rising to H at midspan (i = half_N)
            if i <= half_N:
                y_i = H * (i / half_N)
            else:
                y_i = H * ((N - i) / half_N)
            node_idx = len(coords)
            coords.append((x_i, y_i))
            top_node_map[i] = node_idx

        coords = np.array(coords, dtype=float)
        num_nodes = len(coords)

        # 3. Member Connectivity: list of (start_node, end_node, group_name)
        members = []

        # Bottom Chord members (N segments)
        for i in range(N):
            members.append((i, i + 1, "Bottom Chord"))

        # Top Chord members (N segments)
        for i in range(N):
            members.append((top_node_map[i], top_node_map[i + 1], "Top Chord"))

        # Vertical Web members at every interior station i = 1 .. N-1
        for i in range(1, N):
            members.append((i, top_node_map[i], "Vertical Web"))

        # Diagonal Web members (HOWE PATTERN: diagonals slope UPWARD toward midspan)
        # Left half (i = 1 .. half_N - 1): connect bottom node i -> top node i+1
        for i in range(1, half_N):
            members.append((i, top_node_map[i + 1], "Diagonal Web"))

        # Right half (i = half_N + 1 .. N - 1): connect bottom node i -> top node i-1
        for i in range(half_N + 1, N):
            members.append((i, top_node_map[i - 1], "Diagonal Web"))

        # 4. Nodal Load Vector F (2 DOFs per node: [Fx, Fy])
        F = np.zeros(2 * num_nodes, dtype=float)

        # Apply eave loads at station 0 and station N (downward = negative Y)
        F[2 * 0 + 1] -= params["p_eave"]
        F[2 * N + 1] -= params["p_eave"]

        # Apply interior top-chord loads at stations 1 .. N-1
        for i in range(1, N):
            t_node = top_node_map[i]
            F[2 * t_node + 1] -= params["p_top"]

        # Apply interior bottom-chord loads at stations 1 .. N-1
        for i in range(1, N):
            F[2 * i + 1] -= params["p_bot"]

        # 5. Boundary Conditions (Supports)
        # Node 0 (Left Eave): Pin Support -> Ux = 0, Uy = 0 (DOFs 0 and 1 restrained)
        # Node N (Right Eave): Roller Support -> Uy = 0 (DOF 2*N + 1 restrained)
        restrained_dofs = [0, 1, 2 * N + 1]

        return coords, members, F, restrained_dofs

    def solve_2d_truss(self, coords: np.ndarray, members: list, F: np.ndarray,
                       restrained_dofs: list, E: float, A: float):
        """
        Assemble the global stiffness matrix [K], enforce boundary conditions,
        solve [K]{U} = {F}, and recover support reactions and member axial forces.
        """
        num_nodes = len(coords)
        ndof = 2 * num_nodes
        K_global = np.zeros((ndof, ndof), dtype=float)

        # Assemble element stiffness matrices into global stiffness matrix
        for n1, n2, _ in members:
            x1, y1 = coords[n1]
            x2, y2 = coords[n2]
            dx = x2 - x1
            dy = y2 - y1
            length = np.hypot(dx, dy)

            c = dx / length  # cos(theta)
            s = dy / length  # sin(theta)

            # 4x4 Element Stiffness Matrix in Global Coordinates
            k_factor = (E * A) / length
            k_elem = k_factor * np.array([
                [ c*c,  c*s, -c*c, -c*s],
                [ c*s,  s*s, -c*s, -s*s],
                [-c*c, -c*s,  c*c,  c*s],
                [-c*s, -s*s,  c*s,  s*s]
            ])

            dofs = [2 * n1, 2 * n1 + 1, 2 * n2, 2 * n2 + 1]
            for r in range(4):
                for col in range(4):
                    K_global[dofs[r], dofs[col]] += k_elem[r, col]

        # Partition free DOFs vs. restrained DOFs
        all_dofs = np.arange(ndof)
        free_dofs = np.setdiff1d(all_dofs, restrained_dofs)

        K_ff = K_global[np.ix_(free_dofs, free_dofs)]
        F_f = F[free_dofs]

        # Solve linear system for unknown nodal displacements
        U = np.zeros(ndof, dtype=float)
        U[free_dofs] = np.linalg.solve(K_ff, F_f)

        # Compute full nodal force vector {R_total} = [K_global]{U} - {F_applied}
        R_total = K_global @ U - F

        # Recover Member Axial Forces and Axial Stresses
        member_results = []
        for idx, (n1, n2, group) in enumerate(members, start=1):
            x1, y1 = coords[n1]
            x2, y2 = coords[n2]
            dx = x2 - x1
            dy = y2 - y1
            length = np.hypot(dx, dy)
            c = dx / length
            s = dy / length

            u_elem = np.array([U[2 * n1], U[2 * n1 + 1], U[2 * n2], U[2 * n2 + 1]])
            # Axial elongation delta = [-c, -s, c, s] . u_elem
            elongation = (-c * u_elem[0] - s * u_elem[1] + c * u_elem[2] + s * u_elem[3])
            axial_force = (E * A / length) * elongation   # kN (+ Tension, - Compression)
            axial_stress_mpa = (axial_force / A) / 1000.0   # kPa -> MPa

            if abs(axial_force) < 1e-6:
                state = "Zero"
            elif axial_force > 0:
                state = "TENSION"
            else:
                state = "COMP"

            member_results.append({
                "id": idx,
                "n1": n1,
                "n2": n2,
                "group": group,
                "length": length,
                "force": axial_force,
                "stress": axial_stress_mpa,
                "state": state,
            })

        return U, R_total, member_results

    def update_outputs(self, params: dict, coords: np.ndarray, U: np.ndarray,
                       R_total: np.ndarray, member_results: list):
        """Populate the equilibrium summary box and member forces table."""
        N = params["N"]

        # Extract support reactions
        Rx_left = R_total[0]
        Ry_left = R_total[1]
        Ry_right = R_total[2 * N + 1]

        # Extract peak displacements (in mm)
        ux_mm = U[0::2] * 1000.0
        uy_mm = U[1::2] * 1000.0
        max_def_y = np.min(uy_mm)  # Maximum downward deflection
        max_def_node = int(np.argmin(uy_mm)) + 1

        # Extract governing tension and compression members
        max_tension = max(member_results, key=lambda m: m["force"])
        max_comp = min(member_results, key=lambda m: m["force"])

        summary = (
            f"Left Pin Reaction (Rx, Ry) : {Rx_left:>7.2f} kN, {Ry_left:>8.2f} kN\n"
            f"Right Roller Reaction (Ry) : {Ry_right:>17.2f} kN\n"
            f"Total Applied Vertical Load: {Ry_left + Ry_right:>17.2f} kN\n"
            f"----------------------------------------------\n"
            f"Max Vertical Deflection    : {max_def_y:>10.3f} mm (Node {max_def_node})\n"
            f"Peak Tension Member (#{max_tension['id']:<2})  : {max_tension['force']:>+10.2f} kN ({max_tension['group']})\n"
            f"Peak Compression Mem (#{max_comp['id']:<2}) : {max_comp['force']:>+10.2f} kN ({max_comp['group']})"
        )

        self.summary_text.config(state=tk.NORMAL)
        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert(tk.END, summary)
        self.summary_text.config(state=tk.DISABLED)

        # Clear and repopulate Treeview table
        for row in self.tree.get_children():
            self.tree.delete(row)

        for m in member_results:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    f"M{m['id']}",
                    m["group"],
                    f"{m['n1']+1}-{m['n2']+1}",
                    f"{m['force']:+.2f}",
                    f"{m['stress']:+.2f}",
                    m["state"],
                )
            )

    def update_plots(self, params: dict, coords: np.ndarray, U: np.ndarray,
                     R_total: np.ndarray, member_results: list):
        """Plot Axial Force Color Map (Top) and Exaggerated Deflected Shape (Bottom)."""
        L = params["L"]
        H = params["H"]
        N = params["N"]
        scale = params["scale_def"]

        self.ax_force.clear()
        self.ax_def.clear()

        # ----------------------------------------------------------------------
        # TOP PLOT: AXIAL FORCE DIAGRAM (COLOR-CODED TENSION VS. COMPRESSION)
        # ----------------------------------------------------------------------
        max_abs_f = max((abs(m["force"]) for m in member_results), default=1.0)
        if max_abs_f < 1e-6:
            max_abs_f = 1.0

        for m in member_results:
            x_vals = [coords[m["n1"], 0], coords[m["n2"], 0]]
            y_vals = [coords[m["n1"], 1], coords[m["n2"], 1]]
            f_val = m["force"]

            # Color code: Blue = Tension (+), Red = Compression (-), Gray = Zero
            if f_val > 1e-4:
                color = "#0275d8"
            elif f_val < -1e-4:
                color = "#d9534f"
            else:
                color = "#777777"

            # Line width proportional to force magnitude
            lw = 1.8 + 3.2 * (abs(f_val) / max_abs_f)
            self.ax_force.plot(x_vals, y_vals, color=color, linewidth=lw, zorder=2)

            # Label axial force at member midpoint
            xm = 0.5 * (x_vals[0] + x_vals[1])
            ym = 0.5 * (y_vals[0] + y_vals[1])
            self.ax_force.text(
                xm, ym, f"{f_val:+.1f}",
                fontsize=7.5, fontweight="bold", color="#111111",
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="white", edgecolor="none", alpha=0.8)
            )

        # Plot joints and node numbers
        self.ax_force.scatter(coords[:, 0], coords[:, 1], color="#222222", s=28, zorder=4)
        for idx, (nx, ny) in enumerate(coords, start=1):
            self.ax_force.text(nx, ny + 0.04 * H, f"{idx}", fontsize=7.5, color="#333333", ha="center")

        # Draw supports and reaction labels
        self.ax_force.plot(0, -0.04 * H, marker="^", markersize=11, color="black", zorder=5)
        self.ax_force.plot(L, -0.04 * H, marker="o", markersize=10, color="black", zorder=5)
        self.ax_force.text(0, -0.14 * H, f"Ry={R_total[1]:.1f} kN", ha="center", fontsize=8.5, fontweight="bold")
        self.ax_force.text(L, -0.14 * H, f"Ry={R_total[2*N+1]:.1f} kN", ha="center", fontsize=8.5, fontweight="bold")

        # Custom legend for Tension / Compression
        self.ax_force.plot([], [], color="#0275d8", lw=3, label="Tension (+ kN)")
        self.ax_force.plot([], [], color="#d9534f", lw=3, label="Compression (- kN)")
        self.ax_force.legend(loc="upper right", fontsize=8.5)

        self.ax_force.set_title(
            f"Howe Truss Axial Forces (kN) — Span L = {L} m, Height H = {H} m, {N} Panels",
            fontsize=10, fontweight="bold"
        )
        self.ax_force.set_ylabel("Elevation, Y (m)", fontsize=9)
        self.ax_force.set_xlim(-0.08 * L, 1.08 * L)
        self.ax_force.set_ylim(-0.22 * H, 1.22 * H)
        self.ax_force.grid(True, linestyle="--", alpha=0.4)

        # ----------------------------------------------------------------------
        # BOTTOM PLOT: UNDEFORMED VS. EXAGGERATED DEFLECTED SHAPE
        # ----------------------------------------------------------------------
        disp_coords = coords + scale * U.reshape(-1, 2)

        for m in member_results:
            n1, n2 = m["n1"], m["n2"]
            # Original geometry (dashed gray)
            self.ax_def.plot(
                [coords[n1, 0], coords[n2, 0]],
                [coords[n1, 1], coords[n2, 1]],
                color="#999999", linestyle="--", linewidth=1.2, zorder=1
            )
            # Deformed geometry (solid dark green)
            self.ax_def.plot(
                [disp_coords[n1, 0], disp_coords[n2, 0]],
                [disp_coords[n1, 1], disp_coords[n2, 1]],
                color="#2e7d32", linewidth=2.0, zorder=3
            )

        self.ax_def.scatter(disp_coords[:, 0], disp_coords[:, 1], color="#1b5e20", s=24, zorder=4)
        self.ax_def.plot([], [], color="#999999", ls="--", lw=1.2, label="Undeformed Truss")
        self.ax_def.plot([], [], color="#2e7d32", lw=2.0, label=f"Deformed Shape ({scale:.0f}x)")
        self.ax_def.legend(loc="upper right", fontsize=8.5)

        self.ax_def.set_title(
            f"Deformed Truss Profile (Displacements Magnified {scale:.0f}x)",
            fontsize=10, fontweight="bold"
        )
        self.ax_def.set_xlabel("Span Position, X (m)", fontsize=9)
        self.ax_def.set_ylabel("Elevation, Y (m)", fontsize=9)
        self.ax_def.set_xlim(-0.08 * L, 1.08 * L)
        y_min_plot = min(-0.25 * H, np.min(disp_coords[:, 1]) - 0.1 * H)
        self.ax_def.set_ylim(y_min_plot, 1.22 * H)
        self.ax_def.grid(True, linestyle="--", alpha=0.4)

        self.fig.tight_layout(pad=2.2)
        self.canvas.draw()

    def run_analysis(self):
        """Execute input parsing, FEA stiffness assembly/solution, and UI refresh."""
        try:
            params = self.parse_inputs()
            coords, members, F, restrained_dofs = self.generate_howe_truss(params)
            U, R_total, member_results = self.solve_2d_truss(
                coords=coords,
                members=members,
                F=F,
                restrained_dofs=restrained_dofs,
                E=params["E_kpa"],
                A=params["A_m2"],
            )
            self.update_outputs(params, coords, U, R_total, member_results)
            self.update_plots(params, coords, U, R_total, member_results)
        except ValueError as err:
            messagebox.showerror("Input Error", str(err))
        except np.linalg.LinAlgError:
            messagebox.showerror("Solver Error", "Stiffness matrix is singular. Check truss geometry.")
        except Exception as err:
            messagebox.showerror("Unexpected Error", f"An error occurred:\n{err}")


# ==============================================================================
# ENTRY POINT
# ==============================================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = HoweTrussApp(root)
    root.mainloop()  