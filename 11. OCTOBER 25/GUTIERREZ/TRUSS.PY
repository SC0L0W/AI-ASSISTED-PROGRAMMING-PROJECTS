"""
Parametric Steel Truss Generator for STAAD.Pro (openstaadpy)
=============================================================

Builds a parametric steel roof truss (single truss or a 3D bay of trusses with
purlins) directly into the open STAAD.Pro model through openstaadpy, or writes
an equivalent STAAD .std input file.

Features
--------
* Profiles   : Parallel chord, Gable (symmetric pitched), Mono-pitch
* Web types  : Pratt, Howe, Warren, Warren + verticals
* Depth at heel can be 0 (triangular truss) - duplicate members are skipped
* 3D layout  : N trusses at spacing S along global Z, optional purlins
* Sections   : separate table sections for top chord, bottom chord, verticals,
               diagonals and purlins (+ optional double-angle spacing)
* Releases   : web members as TRUSS members (axial only), chords continuous
* Supports   : pinned / roller (X released) at bottom chord ends
* Bracing    : optional out-of-plane (Z) restraint at top chord panel points
               to represent roof diaphragm / purlin bracing (keeps the 3D
               model stable for gravity analysis)
* Loads      : self-weight, superimposed dead (kPa), roof live / snow (kPa)
               converted to top-chord panel-point loads by tributary area
* Combos     : NBCC 2020 (1.4D, 1.25D+1.5S, D+S) or NSCP 2015 (1.4D,
               1.2D+1.6Lr, D+Lr)
* Export     : .std file writer (works without STAAD running)
* Params     : save / load as JSON

Conventions
-----------
Global Y is vertical (STAAD default), truss plane is XY, trusses repeat in +Z.
Units: metres and kN. Start a new STAAD model in Metric (m, kN) before
building; the script also tries to set input units to m/kN.

Requirements
------------
    pip install openstaadpy        (only needed for "Build in STAAD")
Python 3.9+ with Tkinter (standard on Windows).

Author: generated for Engr. L. S. D. Gutierrez
"""

from __future__ import annotations

import json
import math
import traceback
from dataclasses import dataclass, asdict, fields
from datetime import date

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# --------------------------------------------------------------------------
# Parameters
# --------------------------------------------------------------------------

SHAPES = ["Gable", "Parallel", "Mono"]
WEBS = ["Pratt", "Howe", "Warren", "Warren+V"]
SUPPORT_TYPES = ["Pinned", "Roller"]
COMBO_SETS = ["NBCC 2020", "NSCP 2015"]

# STAAD section database country codes used by CreateBeamPropertyFromTable
COUNTRY_CODES = {
    "American": 1, "Australian": 2, "British": 3, "Canadian": 4,
    "Chinese": 5, "Dutch": 6, "European": 7, "French": 8, "German": 9,
    "Indian": 10, "Japanese": 11, "Russian": 12, "South African": 13,
    "Spanish": 14, "Venezuelan": 15, "Korean": 16,
}

# Table type spec: ST = single, D = double (angles/channels, needs spacing)
TYPE_SPECS = {"ST": 0, "RA": 1, "D": 2, "LD": 3, "SD": 4, "T": 5}

GROUPS = ["TOP", "BOT", "VERT", "DIAG", "PURLIN"]
GROUP_COLORS = {
    "TOP": "#d1495b", "BOT": "#00798c", "VERT": "#edae49",
    "DIAG": "#66a182", "PURLIN": "#8d6a9f",
}


@dataclass
class TrussParams:
    # Geometry
    span: float = 18.0          # m
    panels: int = 8
    shape: str = "Gable"
    web: str = "Pratt"
    depth_end: float = 0.6      # m, at heel (0 = triangular)
    depth_peak: float = 2.4     # m, at ridge (Gable) / high end (Mono)
    # 3D layout
    n_trusses: int = 1
    spacing: float = 6.0        # m, also tributary width for a single truss
    purlins: bool = True
    # Sections
    country: str = "Canadian"
    sec_top: str = "W200X46"
    sec_bot: str = "W200X36"
    sec_vert: str = "W150X22"
    sec_diag: str = "W150X22"
    sec_purlin: str = "W150X18"
    web_typespec: str = "ST"
    web_spacing: float = 0.0    # m, for D specs
    webs_as_truss: bool = True
    # Supports / bracing
    support_left: str = "Pinned"
    support_right: str = "Roller"
    brace_top_z: bool = True
    # Loads (kPa on horizontal projection)
    self_weight: bool = True
    sdl_kpa: float = 0.50
    live_kpa: float = 1.50
    combo_set: str = "NBCC 2020"
    # Build options
    offset_ids: bool = True     # number new nodes/members after existing ones
    run_analysis: bool = False


# --------------------------------------------------------------------------
# Geometry engine (pure Python, no STAAD dependency)
# --------------------------------------------------------------------------

def depth_at(p: TrussParams, x: float) -> float:
    """Truss depth (top chord height above bottom chord) at position x."""
    if p.shape == "Parallel":
        return p.depth_end
    if p.shape == "Gable":
        t = 1.0 - abs(2.0 * x / p.span - 1.0)
    else:  # Mono: rises from left (depth_end) to right (depth_peak)
        t = x / p.span
    return p.depth_end + (p.depth_peak - p.depth_end) * t


def validate(p: TrussParams) -> list[str]:
    """Return a list of warnings; raise ValueError for invalid input."""
    if p.span <= 0:
        raise ValueError("Span must be > 0.")
    if p.panels < 2:
        raise ValueError("Use at least 2 panels.")
    if p.depth_end < 0 or p.depth_peak < 0:
        raise ValueError("Depths cannot be negative.")
    if p.shape == "Parallel" and p.depth_end <= 0:
        raise ValueError("Parallel-chord truss needs depth at heel > 0.")
    if p.shape != "Parallel" and p.depth_peak <= 0:
        raise ValueError("Peak depth must be > 0.")
    if p.n_trusses < 1:
        raise ValueError("Number of trusses must be >= 1.")
    if p.spacing <= 0:
        raise ValueError("Spacing / tributary width must be > 0.")

    warns = []
    if p.web in ("Pratt", "Howe", "Warren+V") and p.panels % 2:
        warns.append(f"{p.web} with an odd panel count is not symmetric - "
                     "an even number of panels is recommended.")
    if p.web == "Warren" and p.shape == "Gable" and p.panels % 2 == 0:
        warns.append("Warren + Gable with an even panel count has no node at "
                     "the ridge (peak is flattened). Use an odd panel count.")
    if p.web == "Warren" and p.shape != "Parallel" and p.depth_end == 0:
        warns.append("Warren top chord starts at half a panel - the heel is "
                     "not a true triangle point.")
    if p.web_typespec in ("D", "LD", "SD") and p.web_spacing <= 0:
        warns.append("Double section type selected with zero spacing.")
    return warns


def build_truss_2d(p: TrussParams):
    """
    Build one planar truss.

    Returns
    -------
    nodes   : list[(x, y)]
    members : list[(i, j, group)]  (indices into nodes)
    top     : list[int]            top-chord node indices, sorted by x
    sup     : (left_idx, right_idx) bottom-chord support nodes
    """
    nodes: list[tuple[float, float]] = []
    index: dict[tuple[float, float], int] = {}
    members: dict[tuple[int, int], str] = {}

    def node(x, y):
        key = (round(x, 6), round(y, 6))
        if key not in index:
            index[key] = len(nodes)
            nodes.append((x, y))
        return index[key]

    def mem(a, b, g):
        if a == b:
            return  # zero-length (e.g. vertical at a triangular heel)
        k = (min(a, b), max(a, b))
        if k not in members:  # chords are added first, so they win
            members[k] = g

    L, n = p.span, p.panels
    dx = L / n

    B = [node(i * dx, 0.0) for i in range(n + 1)]
    for i in range(n):
        mem(B[i], B[i + 1], "BOT")

    if p.web == "Warren":
        # Top chord nodes at panel mid-points, diagonals only
        T = [node((i + 0.5) * dx, depth_at(p, (i + 0.5) * dx)) for i in range(n)]
        for i in range(n - 1):
            mem(T[i], T[i + 1], "TOP")
        for i in range(n):
            mem(B[i], T[i], "DIAG")
            mem(T[i], B[i + 1], "DIAG")
    else:
        T = [node(i * dx, depth_at(p, i * dx)) for i in range(n + 1)]
        for i in range(n):
            mem(T[i], T[i + 1], "TOP")
        for i in range(n + 1):
            mem(B[i], T[i], "VERT")
        half = n / 2.0
        for i in range(n):
            left = (i + 0.5) < half
            if p.web == "Pratt":    # diagonals slope down toward midspan
                a, b = (T[i], B[i + 1]) if left else (T[i + 1], B[i])
            elif p.web == "Howe":   # diagonals slope up toward midspan
                a, b = (B[i], T[i + 1]) if left else (B[i + 1], T[i])
            else:                   # Warren + verticals (alternating)
                a, b = (B[i], T[i + 1]) if i % 2 == 0 else (T[i], B[i + 1])
            mem(a, b, "DIAG")

    top = sorted(set(T), key=lambda k: nodes[k][0])
    mlist = [(a, b, g) for (a, b), g in members.items()]
    return nodes, mlist, top, (B[0], B[-1])


def tributary_lengths(p: TrussParams, xs: list[float]) -> list[float]:
    """Horizontal tributary length for each top-chord node (sorted xs)."""
    bounds = [0.0] + [(xs[i] + xs[i + 1]) / 2 for i in range(len(xs) - 1)] + [p.span]
    return [bounds[i + 1] - bounds[i] for i in range(len(xs))]


@dataclass
class Model:
    nodes: list            # (id, x, y, z)
    members: list          # (id, n1, n2, group)
    supports_left: list    # node ids
    supports_right: list
    top_nodes: list        # node ids (all trusses)
    top_brace_nodes: list  # top nodes that are not already supports
    nodal_sdl: dict        # node id -> FY (kN, negative down)
    nodal_live: dict
    truss2d: tuple         # raw 2D output for preview


def build_model(p: TrussParams, node_start=1, member_start=1) -> Model:
    nodes2d, mems2d, top2d, (sl, sr) = build_truss_2d(p)
    nper = len(nodes2d)

    def nid(k, i):
        return node_start + k * nper + i

    nodes, members = [], []
    for k in range(p.n_trusses):
        z = k * p.spacing
        for i, (x, y) in enumerate(nodes2d):
            nodes.append((nid(k, i), x, y, z))

    mid = member_start
    for k in range(p.n_trusses):
        for a, b, g in mems2d:
            members.append((mid, nid(k, a), nid(k, b), g))
            mid += 1

    if p.purlins and p.n_trusses > 1:
        for k in range(p.n_trusses - 1):
            for t in top2d:
                members.append((mid, nid(k, t), nid(k + 1, t), "PURLIN"))
                mid += 1

    # Loads: horizontal projection x tributary width
    xs = [nodes2d[t][0] for t in top2d]
    trib_x = tributary_lengths(p, xs)
    sdl, live = {}, {}
    for k in range(p.n_trusses):
        if p.n_trusses == 1:
            w = p.spacing
        elif k in (0, p.n_trusses - 1):
            w = p.spacing / 2.0
        else:
            w = p.spacing
        for t, lx in zip(top2d, trib_x):
            area = lx * w
            sdl[nid(k, t)] = -p.sdl_kpa * area
            live[nid(k, t)] = -p.live_kpa * area

    sup_l = [nid(k, sl) for k in range(p.n_trusses)]
    sup_r = [nid(k, sr) for k in range(p.n_trusses)]
    sup_set = set(sup_l) | set(sup_r)
    tops = [nid(k, t) for k in range(p.n_trusses) for t in top2d]
    braces = [n for n in tops if n not in sup_set]

    return Model(nodes, members, sup_l, sup_r, tops, braces, sdl, live,
                 (nodes2d, mems2d, top2d, (sl, sr)))


def members_by_group(m: Model) -> dict[str, list[int]]:
    out = {g: [] for g in GROUPS}
    for mid, _, _, g in m.members:
        out[g].append(mid)
    return out


def combos_for(p: TrussParams):
    """Return (live_title, live_loadtype, [(no, title, {1: fD, 2: fL})])."""
    if p.combo_set == "NSCP 2015":
        return ("ROOF LIVE (Lr)", "Roof Live", [
            (101, "1.4D", {1: 1.4}),
            (102, "1.2D + 1.6Lr", {1: 1.2, 2: 1.6}),
            (201, "SLS D + Lr", {1: 1.0, 2: 1.0}),
        ])
    return ("SNOW (S)", "Snow", [
        (101, "1.4D", {1: 1.4}),
        (102, "1.25D + 1.5S", {1: 1.25, 2: 1.5}),
        (201, "SLS D + S", {1: 1.0, 2: 1.0}),
    ])


# Support definitions: release flags FX FY FZ MX MY MZ (1 = released).
# MX is kept restrained at the bearings so continuous chords cannot spin
# about their own axis (TRUSS webs give no rotational restraint).
SUPPORT_RELEASES = {
    "Pinned": [0, 0, 0, 0, 1, 1],
    "Roller": [1, 0, 0, 0, 1, 1],
}
BRACE_RELEASES = [1, 1, 0, 0, 1, 1]  # restrain FZ (+MX) only


def releases_to_std(rel):
    names = ["FX", "FY", "FZ", "MX", "MY", "MZ"]
    rel_names = [n for n, r in zip(names, rel) if r]
    return "FIXED BUT " + " ".join(rel_names) if rel_names else "FIXED"


# --------------------------------------------------------------------------
# .std writer
# --------------------------------------------------------------------------

def std_list(ids, per_line=12):
    """Compress ids into STAAD list syntax with 'TO' ranges and continuation."""
    ids = sorted(set(ids))
    tokens, i = [], 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        if j - i >= 2:
            tokens.append(f"{ids[i]} TO {ids[j]}")
        else:
            tokens.extend(str(v) for v in ids[i:j + 1])
        i = j + 1
    lines = [" ".join(tokens[k:k + per_line]) for k in range(0, len(tokens), per_line)]
    return " -\n".join(lines)


def write_std(p: TrussParams, path: str):
    m = build_model(p)
    g = members_by_group(m)
    live_title, live_type, combos = combos_for(p)
    is_plane = p.n_trusses == 1
    out = []
    w = out.append
    w("STAAD PLANE" if is_plane else "STAAD SPACE")
    w("START JOB INFORMATION")
    w(f"ENGINEER DATE {date.today():%d-%b-%y}")
    w(f"JOB NAME PARAMETRIC {p.shape.upper()} {p.web.upper()} TRUSS")
    w("END JOB INFORMATION")
    w("INPUT WIDTH 79")
    w("UNIT METER KN")
    w("JOINT COORDINATES")
    for nid, x, y, z in m.nodes:
        w(f"{nid} {x:.4f} {y:.4f} {z:.4f};")
    w("MEMBER INCIDENCES")
    for mid, a, b, _ in m.members:
        w(f"{mid} {a} {b};")
    w("DEFINE MATERIAL START")
    w("ISOTROPIC STEEL")
    w("E 2e+08")
    w("POISSON 0.3")
    w("DENSITY 76.8195")
    w("ALPHA 1.2e-05")
    w("DAMP 0.03")
    w("TYPE STEEL")
    w("STRENGTH FY 350000 FU 450000 RY 1.5 RT 1.2")
    w("END DEFINE MATERIAL")
    w(f"MEMBER PROPERTY {p.country.upper()}")
    secmap = [("TOP", p.sec_top, "ST", 0), ("BOT", p.sec_bot, "ST", 0),
              ("VERT", p.sec_vert, p.web_typespec, p.web_spacing),
              ("DIAG", p.sec_diag, p.web_typespec, p.web_spacing),
              ("PURLIN", p.sec_purlin, "ST", 0)]
    for grp, sec, spec, sp in secmap:
        if g[grp]:
            extra = f" SP {sp:g}" if spec in ("D", "LD", "SD") and sp > 0 else ""
            w(f"{std_list(g[grp])} TABLE {spec} {sec}{extra}")
    w("CONSTANTS")
    w("MATERIAL STEEL ALL")
    truss_ids = []
    if p.webs_as_truss:
        truss_ids += g["VERT"] + g["DIAG"]
    truss_ids += g["PURLIN"]
    if truss_ids:
        w("MEMBER TRUSS")
        w(std_list(truss_ids))
    w("SUPPORTS")
    w(f"{std_list(m.supports_left)} {releases_to_std(SUPPORT_RELEASES[p.support_left])}")
    w(f"{std_list(m.supports_right)} {releases_to_std(SUPPORT_RELEASES[p.support_right])}")
    if p.brace_top_z and not is_plane and m.top_brace_nodes:
        w(f"{std_list(m.top_brace_nodes)} {releases_to_std(BRACE_RELEASES)}")
    w("LOAD 1 LOADTYPE Dead  TITLE DEAD (D)")
    if p.self_weight:
        w("SELFWEIGHT Y -1")
    if p.sdl_kpa:
        w("JOINT LOAD")
        for n, fy in m.nodal_sdl.items():
            w(f"{n} FY {fy:.3f}")
    w(f"LOAD 2 LOADTYPE {live_type}  TITLE {live_title}")
    if p.live_kpa:
        w("JOINT LOAD")
        for n, fy in m.nodal_live.items():
            w(f"{n} FY {fy:.3f}")
    for no, title, facs in combos:
        w(f"LOAD COMBINATION {no} {title}")
        w(" ".join(f"{k} {v:g}" for k, v in facs.items()))
    w("PERFORM ANALYSIS")
    w("FINISH")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    return m


# --------------------------------------------------------------------------
# openstaadpy builder
# --------------------------------------------------------------------------

class StaadBuilder:
    def __init__(self, log):
        self.log = log
        self.staad = None

    def _safe(self, label, fn, *args, quiet=False):
        try:
            r = fn(*args)
            if not quiet:
                self.log(f"  ok   {label}" + (f" -> {r}" if r not in (None, True) else ""))
            return r
        except Exception as e:  # noqa: BLE001
            self.log(f"  FAIL {label}: {e}")
            return None

    def connect(self):
        from openstaadpy import os_analytical  # imported lazily
        self.staad = os_analytical.connect()
        self.log("Connected to STAAD.Pro.")
        try:
            self.log(f"Model: {self.staad.GetSTAADFile(True)}")
        except Exception:  # noqa: BLE001
            pass
        return self.staad

    def build(self, p: TrussParams):
        s = self.staad or self.connect()
        geo, prop, sup, load = s.Geometry, s.Property, s.Support, s.Load

        self._safe("silent mode", s.SetSilentMode, 1, quiet=True)
        # Input units: length 4 = metre, force 5 = kN (OpenSTAAD enum)
        self._safe("length unit = m", s.SetInputUnitForLength, 4)
        self._safe("force unit = kN", s.SetInputUnitForForce, 5)

        node_start = member_start = 1
        if p.offset_ids:
            ln = self._safe("last node no", geo.GetLastNodeNo, quiet=True) or 0
            lb = self._safe("last beam no", geo.GetLastBeamNo, quiet=True) or 0
            node_start, member_start = int(ln) + 1, int(lb) + 1
        m = build_model(p, node_start, member_start)
        groups = members_by_group(m)

        # --- geometry
        self.log(f"Creating {len(m.nodes)} nodes from #{node_start} ...")
        for nid, x, y, z in m.nodes:
            geo.CreateNode(nid, x, y, z)
        self.log(f"Creating {len(m.members)} members from #{member_start} ...")
        for mid, a, b, _ in m.members:
            geo.CreateBeam(mid, a, b)

        # --- properties
        country = COUNTRY_CODES.get(p.country, 4)
        secmap = [("TOP", p.sec_top, "ST", 0.0), ("BOT", p.sec_bot, "ST", 0.0),
                  ("VERT", p.sec_vert, p.web_typespec, p.web_spacing),
                  ("DIAG", p.sec_diag, p.web_typespec, p.web_spacing),
                  ("PURLIN", p.sec_purlin, "ST", 0.0)]
        self.log("Assigning sections ...")
        for grp, sec, spec, sp in secmap:
            ids = groups[grp]
            if not ids:
                continue
            pid = self._safe(f"{grp} section {sec}",
                             prop.CreateBeamPropertyFromTable,
                             country, sec, TYPE_SPECS.get(spec, 0), float(sp), 0.0)
            if pid and pid > 0:
                self._safe(f"assign {grp} ({len(ids)} mbrs)",
                           prop.AssignBeamProperty, ids, pid)
            else:
                self.log(f"  !! '{sec}' not found in {p.country} table - "
                         f"check the exact STAAD database name.")

        all_ids = [mm[0] for mm in m.members]
        self._safe("material STEEL", prop.AssignMaterialToMember, "STEEL", all_ids)

        truss_ids = (groups["VERT"] + groups["DIAG"] if p.webs_as_truss else []) \
            + groups["PURLIN"]
        if truss_ids:
            spec = self._safe("truss spec", prop.CreateMemberTrussSpec)
            if spec is not None:
                self._safe(f"assign truss spec ({len(truss_ids)} mbrs)",
                           prop.AssignMemberSpecToBeam, truss_ids, spec)

        # --- supports
        zero6 = [0.0] * 6
        self.log("Creating supports ...")
        for side, nodes, typ in (("left", m.supports_left, p.support_left),
                                 ("right", m.supports_right, p.support_right)):
            rel = [float(r) for r in SUPPORT_RELEASES[typ]]
            sid = self._safe(f"{typ} support ({side})",
                             sup.CreateSupportFixedBut, rel, zero6)
            if sid:
                self._safe(f"assign {side} supports", sup.AssignSupportToNode, nodes, sid)
        if p.brace_top_z and p.n_trusses > 1 and m.top_brace_nodes:
            sid = self._safe("top-chord Z brace",
                             sup.CreateSupportFixedBut,
                             [float(r) for r in BRACE_RELEASES], zero6)
            if sid:
                self._safe(f"assign Z braces ({len(m.top_brace_nodes)} nodes)",
                           sup.AssignSupportToNode, m.top_brace_nodes, sid)
        elif p.n_trusses == 1:
            self.log("  note: single truss - set the model to PLANE or add "
                     "out-of-plane restraint to avoid instability warnings.")

        # --- loads
        live_title, _, combos = combos_for(p)
        self.log("Creating load cases ...")
        lc_d = self._safe("LC DEAD", load.CreateNewPrimaryLoad, "DEAD (D)")
        if lc_d:
            load.SetLoadActive(lc_d)
            if p.self_weight:
                self._safe("self-weight -Y", load.AddSelfWeightInXYZ, 2, -1.0)
            if p.sdl_kpa:
                for n, fy in m.nodal_sdl.items():
                    load.AddNodalLoad([n], 0.0, fy, 0.0, 0.0, 0.0, 0.0)
                self.log(f"  ok   SDL joint loads ({len(m.nodal_sdl)} nodes)")
        lc_l = self._safe(f"LC {live_title}", load.CreateNewPrimaryLoad, live_title)
        if lc_l and p.live_kpa:
            load.SetLoadActive(lc_l)
            for n, fy in m.nodal_live.items():
                load.AddNodalLoad([n], 0.0, fy, 0.0, 0.0, 0.0, 0.0)
            self.log(f"  ok   live/snow joint loads ({len(m.nodal_live)} nodes)")

        lcmap = {1: lc_d, 2: lc_l}
        for no, title, facs in combos:
            if self._safe(f"combo {no} {title}",
                          load.CreateNewLoadCombination, title, no) is None:
                continue
            for k, f in facs.items():
                if lcmap.get(k):
                    load.AddLoadAndFactorToCombination(no, lcmap[k], f)

        self._safe("refresh view", s.UpdateStructure, quiet=True)

        if p.run_analysis:
            self.log("Running analysis ...")
            self._safe("perform analysis cmd", s.Command.PerformAnalysis, 0)
            self._safe("save model", s.SaveModel, True)
            self._safe("analyze", s.Analyze)

        self.log(f"Done: {len(m.nodes)} nodes, {len(m.members)} members.")
        return m


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Parametric Steel Truss -> STAAD.Pro")
        self.geometry("1280x800")
        self.minsize(1050, 650)
        self.vars: dict[str, tk.Variable] = {}
        self.builder = StaadBuilder(self.log)
        self._make_ui()
        self.load_params(TrussParams())
        self.preview()

    # ---- widgets ----------------------------------------------------------
    def _make_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"))

        paned = ttk.PanedWindow(self, orient="horizontal")
        paned.pack(fill="both", expand=True)

        # left: scrollable parameter panel
        left_outer = ttk.Frame(paned, width=380)
        canvas = tk.Canvas(left_outer, highlightthickness=0, width=370)
        sb = ttk.Scrollbar(left_outer, orient="vertical", command=canvas.yview)
        form = ttk.Frame(canvas)
        form.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=form, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        canvas.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))
        paned.add(left_outer, weight=0)

        def section(title):
            f = ttk.LabelFrame(form, text=title, padding=6)
            f.pack(fill="x", padx=6, pady=4)
            f.columnconfigure(1, weight=1)
            return f

        def row(frame, r, label, key, kind="float", values=None, width=14):
            ttk.Label(frame, text=label).grid(row=r, column=0, sticky="w", pady=1)
            if kind == "bool":
                v = tk.BooleanVar()
                w = ttk.Checkbutton(frame, variable=v, command=self.preview)
            elif kind == "choice":
                v = tk.StringVar()
                w = ttk.Combobox(frame, textvariable=v, values=values,
                                 state="readonly", width=width)
                w.bind("<<ComboboxSelected>>", lambda e: self.preview())
            else:
                v = tk.StringVar()
                w = ttk.Entry(frame, textvariable=v, width=width + 2)
                w.bind("<Return>", lambda e: self.preview())
                w.bind("<FocusOut>", lambda e: self.preview())
            w.grid(row=r, column=1, sticky="ew", pady=1, padx=(6, 0))
            self.vars[key] = v

        f = section("Truss geometry")
        row(f, 0, "Profile", "shape", "choice", SHAPES)
        row(f, 1, "Web type", "web", "choice", WEBS)
        row(f, 2, "Span L (m)", "span")
        row(f, 3, "No. of panels", "panels", "int")
        row(f, 4, "Depth at heel (m)", "depth_end")
        row(f, 5, "Depth at peak / high end (m)", "depth_peak")

        f = section("3D layout")
        row(f, 0, "No. of trusses", "n_trusses", "int")
        row(f, 1, "Spacing / trib. width (m)", "spacing")
        row(f, 2, "Add purlins at panel points", "purlins", "bool")

        f = section("Sections (STAAD table names)")
        row(f, 0, "Database", "country", "choice", list(COUNTRY_CODES))
        row(f, 1, "Top chord", "sec_top", "str")
        row(f, 2, "Bottom chord", "sec_bot", "str")
        row(f, 3, "Verticals", "sec_vert", "str")
        row(f, 4, "Diagonals", "sec_diag", "str")
        row(f, 5, "Purlins", "sec_purlin", "str")
        row(f, 6, "Web type spec", "web_typespec", "choice", list(TYPE_SPECS))
        row(f, 7, "Web double spacing (m)", "web_spacing")
        row(f, 8, "Webs as TRUSS members", "webs_as_truss", "bool")

        f = section("Supports & bracing")
        row(f, 0, "Left support", "support_left", "choice", SUPPORT_TYPES)
        row(f, 1, "Right support", "support_right", "choice", SUPPORT_TYPES)
        row(f, 2, "Brace top chord in Z (3D)", "brace_top_z", "bool")

        f = section("Loads (kPa, horizontal projection)")
        row(f, 0, "Include self-weight", "self_weight", "bool")
        row(f, 1, "Superimposed dead (kPa)", "sdl_kpa")
        row(f, 2, "Roof live / snow (kPa)", "live_kpa")
        row(f, 3, "Combinations", "combo_set", "choice", COMBO_SETS)

        f = section("Build options")
        row(f, 0, "Number after existing IDs", "offset_ids", "bool")
        row(f, 1, "Run analysis after build", "run_analysis", "bool")

        btns = ttk.Frame(form, padding=6)
        btns.pack(fill="x")
        ttk.Button(btns, text="Update preview", command=self.preview).pack(fill="x", pady=2)
        ttk.Button(btns, text="Build in STAAD.Pro", style="Accent.TButton",
                   command=self.build_staad).pack(fill="x", pady=2)
        ttk.Button(btns, text="Export .std file", command=self.export_std).pack(fill="x", pady=2)
        bb = ttk.Frame(btns)
        bb.pack(fill="x", pady=2)
        ttk.Button(bb, text="Save params", command=self.save_json).pack(side="left", expand=True, fill="x")
        ttk.Button(bb, text="Load params", command=self.open_json).pack(side="left", expand=True, fill="x")

        # right: preview + log
        right = ttk.PanedWindow(paned, orient="vertical")
        paned.add(right, weight=1)
        pv = ttk.Frame(right)
        self.canvas = tk.Canvas(pv, bg="#fbfbf8", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self.preview())
        self.info = ttk.Label(pv, anchor="w", padding=(8, 4))
        self.info.pack(fill="x")
        right.add(pv, weight=3)

        lg = ttk.Frame(right)
        self.logbox = tk.Text(lg, height=10, font=("Consolas", 9), bg="#1e1e1e",
                              fg="#d4d4d4", insertbackground="white")
        lsb = ttk.Scrollbar(lg, command=self.logbox.yview)
        self.logbox.configure(yscrollcommand=lsb.set)
        self.logbox.pack(side="left", fill="both", expand=True)
        lsb.pack(side="right", fill="y")
        right.add(lg, weight=1)

    # ---- params <-> UI ----------------------------------------------------
    def load_params(self, p: TrussParams):
        for fld in fields(TrussParams):
            v = self.vars.get(fld.name)
            if v is not None:
                v.set(getattr(p, fld.name))

    def read_params(self) -> TrussParams:
        kw = {}
        for fld in fields(TrussParams):
            v = self.vars.get(fld.name)
            if v is None:
                continue
            raw = v.get()
            t = fld.type if isinstance(fld.type, str) else fld.type.__name__
            try:
                if t == "float":
                    kw[fld.name] = float(raw)
                elif t == "int":
                    kw[fld.name] = int(float(raw))
                elif t == "bool":
                    kw[fld.name] = bool(raw)
                else:
                    kw[fld.name] = str(raw).strip()
            except ValueError:
                raise ValueError(f"Invalid value for '{fld.name}': {raw!r}")
        return TrussParams(**kw)

    # ---- actions ----------------------------------------------------------
    def log(self, msg):
        self.logbox.insert("end", msg + "\n")
        self.logbox.see("end")
        self.update_idletasks()

    def preview(self):
        c = self.canvas
        c.delete("all")
        try:
            p = self.read_params()
            warns = validate(p)
            m = build_model(p)
        except Exception as e:  # noqa: BLE001
            c.create_text(20, 20, text=f"Input error: {e}", anchor="nw", fill="#b00020",
                          font=("Segoe UI", 11))
            return
        nodes2d, mems2d, top2d, (sl, sr) = m.truss2d
        W, H = max(c.winfo_width(), 400), max(c.winfo_height(), 250)
        pad = 60
        ymax = max(y for _, y in nodes2d) or 1.0
        sc = min((W - 2 * pad) / p.span, (H - 2 * pad) / ymax)
        ox, oy = (W - p.span * sc) / 2, H - pad - (H - 2 * pad - ymax * sc) / 2

        def X(x): return ox + x * sc
        def Y(y): return oy - y * sc

        for a, b, g in mems2d:
            (x1, y1), (x2, y2) = nodes2d[a], nodes2d[b]
            c.create_line(X(x1), Y(y1), X(x2), Y(y2), fill=GROUP_COLORS[g],
                          width=3 if g in ("TOP", "BOT") else 2, capstyle="round")
        for x, y in nodes2d:
            c.create_oval(X(x) - 3, Y(y) - 3, X(x) + 3, Y(y) + 3, fill="#333", outline="")
        # supports
        for idx, typ in ((sl, p.support_left), (sr, p.support_right)):
            x, y = nodes2d[idx]
            px, py = X(x), Y(y)
            c.create_polygon(px, py, px - 10, py + 16, px + 10, py + 16,
                             fill="" if typ == "Roller" else "#555", outline="#555", width=2)
            if typ == "Roller":
                c.create_line(px - 12, py + 21, px + 12, py + 21, fill="#555", width=2)
        # load arrows on top nodes
        for t in top2d:
            x, y = nodes2d[t]
            c.create_line(X(x), Y(y) - 28, X(x), Y(y) - 6, arrow="last", fill="#999")
        # dimensions
        c.create_line(X(0), oy + 34, X(p.span), oy + 34, arrow="both", fill="#444")
        c.create_text(X(p.span / 2), oy + 46, text=f"L = {p.span:g} m  ({p.panels} panels @ "
                      f"{p.span / p.panels:.3f} m)", fill="#444", font=("Segoe UI", 9))
        # legend
        lx = 14
        for g in GROUPS:
            if g == "PURLIN" and not (p.purlins and p.n_trusses > 1):
                continue
            c.create_line(lx, 18, lx + 22, 18, fill=GROUP_COLORS[g], width=3)
            c.create_text(lx + 27, 18, text=g, anchor="w", font=("Segoe UI", 9))
            lx += 85
        for i, wtxt in enumerate(warns):
            c.create_text(14, 38 + 16 * i, text="⚠ " + wtxt, anchor="nw",
                          fill="#a05a00", font=("Segoe UI", 9))

        grp = members_by_group(m)
        tot_d = -sum(m.nodal_sdl.values())
        tot_l = -sum(m.nodal_live.values())
        self.info.config(text=(
            f"{p.shape} {p.web}  |  {p.n_trusses} truss(es) @ {p.spacing:g} m  |  "
            f"nodes {len(m.nodes)}, members {len(m.members)} "
            f"(top {len(grp['TOP'])}, bot {len(grp['BOT'])}, vert {len(grp['VERT'])}, "
            f"diag {len(grp['DIAG'])}, purlin {len(grp['PURLIN'])})  |  "
            f"ΣSDL {tot_d:.1f} kN, ΣLive/Snow {tot_l:.1f} kN"))

    def build_staad(self):
        try:
            p = self.read_params()
            for wtxt in validate(p):
                self.log("warning: " + wtxt)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Input error", str(e))
            return
        if not messagebox.askyesno(
                "Build in STAAD.Pro",
                "This adds the truss to the model currently open in STAAD.Pro.\n"
                "Make sure the model uses metric units (m, kN). Continue?"):
            return
        self.log("=" * 60)
        try:
            self.builder.build(p)
        except ImportError:
            messagebox.showerror("openstaadpy missing",
                                 "Install it with:  pip install openstaadpy\n"
                                 "Or use 'Export .std file' instead.")
        except Exception as e:  # noqa: BLE001
            self.log(traceback.format_exc())
            messagebox.showerror("STAAD build failed", str(e))

    def export_std(self):
        try:
            p = self.read_params()
            validate(p)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Input error", str(e))
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".std", filetypes=[("STAAD input", "*.std")],
            initialfile=f"truss_{p.shape}_{p.web}_{p.span:g}m.std".replace("+", "V"))
        if not path:
            return
        m = write_std(p, path)
        self.log(f"Wrote {path}  ({len(m.nodes)} nodes, {len(m.members)} members)")

    def save_json(self):
        try:
            p = self.read_params()
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Input error", str(e))
            return
        path = filedialog.asksaveasfilename(defaultextension=".json",
                                            filetypes=[("JSON", "*.json")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(asdict(p), f, indent=2)
            self.log(f"Saved parameters to {path}")

    def open_json(self):
        path = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if not path:
            return
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        known = {fld.name for fld in fields(TrussParams)}
        self.load_params(TrussParams(**{k: v for k, v in data.items() if k in known}))
        self.preview()
        self.log(f"Loaded parameters from {path}")


if __name__ == "__main__":
    App().mainloop()