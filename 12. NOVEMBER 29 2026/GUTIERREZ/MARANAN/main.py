#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NSCP 2015 (Vol. 1, 7th Ed.) - Preliminary RC Building Frame Design + 3D Viewer
=============================================================================

Install the only third-party dependency (needed only for the 3D view):

    pip install plotly

Run:

    python nscp2015_rc_frame.py                 # uses CONFIG below
    python nscp2015_rc_frame.py --interactive   # prompts for every input
    python nscp2015_rc_frame.py --no-show       # write HTML only, don't open browser
    python nscp2015_rc_frame.py --no-plot       # calculations only

Scope / method (PRELIMINARY DESIGN ONLY - not a substitute for a full 3D
analysis, seismic/wind design, or review by a licensed Civil/Structural
Engineer in the Philippines):

  * Load combination  : U = 1.2D + 1.6L  (NSCP 2015 Sec. 405.3.2 / 405.3.1)
  * phi factors       : flexure 0.90, shear 0.75, tied column 0.65 (Sec. 421.2)
  * Slab              : one-way / two-way check, h_min (Sec. 407.3.1, 408.3.1),
                        strip design, min. steel (Sec. 424.4.3)
  * Beam              : approximate coefficients (Sec. 406.5), flexure (Sec. 409),
                        shear (Sec. 422.5 / 409.6.3)
  * Column            : axial design of the critical interior column (Sec. 410,
                        422.4.2), ties (Sec. 425.7.2), 1%-8% steel (Sec. 410.6.1)
  * Footing           : isolated square, service-load sizing, one-way and
                        punching shear, flexure (Sec. 413, 422.5, 422.6)

NOT included: lateral (EQ/wind) loads, moment-frame analysis, slenderness
magnification, development lengths, serviceability beyond h_min, footing
eccentricity, column dowels/lap splices. Verify these in final design.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

# =============================================================================
# 1. USER INPUTS  (edit here, or run with --interactive)
# =============================================================================
CONFIG: Dict[str, float] = dict(
    nx=3,            # number of spans (bays) in X-direction
    ny=3,            # number of spans (bays) in Y-direction
    Lx=5.0,          # span length in X (m)
    Ly=6.0,          # span length in Y (m)
    n_floors=4,      # number of elevated floors (suspended slabs)
    h_floor=3.2,     # typical floor-to-floor height (m)
    DL_sqm=2.0,      # superimposed dead load, EXCLUDING self-weight (kPa)
    LL_sqm=2.4,      # live load (kPa)  (NSCP Table 205-1: offices = 2.4 kPa)
    fc=28.0,         # f'c, concrete compressive strength (MPa)
    fy=415.0,        # main bar yield strength (MPa)
    fyt=275.0,       # tie / stirrup yield strength (MPa)
    qa=150.0,        # allowable soil bearing capacity (kPa)
    Df=1.5,          # footing depth below finished grade (m)
    gamma_soil=18.0, # unit weight of backfill soil (kN/m3)
)

# ---- Fixed constants --------------------------------------------------------
GAMMA_C = 24.0            # concrete unit weight (kN/m3)
PHI_FLEX, PHI_SHEAR, PHI_COL = 0.90, 0.75, 0.65   # NSCP 421.2
COVER_SLAB, COVER_BEAM, COVER_COL, COVER_FTG = 20.0, 40.0, 40.0, 75.0  # mm, NSCP 420.6
STIRRUP_DIA = 10.0        # mm, beam stirrups
SUPPORT_W = 0.30          # m, assumed support width for slab clear span
LAMBDA = 1.0              # normal-weight concrete (NSCP 419.2.4)


# =============================================================================
# Helpers
# =============================================================================
def bar_area(db: float) -> float:
    """Area of one round bar (mm2)."""
    return math.pi * db ** 2 / 4.0


def ceil_to(x: float, step: float) -> float:
    return math.ceil(x / step - 1e-9) * step


def floor_to(x: float, step: float) -> float:
    return math.floor(x / step + 1e-9) * step


def beta1(fc: float) -> float:
    """Stress-block factor beta1 (NSCP 422.2.2.4.3)."""
    if fc <= 28.0:
        return 0.85
    return max(0.65, 0.85 - 0.05 * (fc - 28.0) / 7.0)


def rho_max_tension_controlled(fc: float, fy: float) -> float:
    """Max. steel ratio for tension-controlled section, eps_t >= 0.005 (NSCP 421.2.2, 409.3.3)."""
    return 0.85 * beta1(fc) * fc / fy * 0.003 / (0.003 + 0.005)


def rho_required(Mu_kNm: float, b: float, d: float, fc: float, fy: float,
                 phi: float = PHI_FLEX) -> Optional[float]:
    """Required steel ratio for a singly reinforced rectangular section.
    Mu in kN-m, b and d in mm. Returns None if the section is too small."""
    Rn = Mu_kNm * 1e6 / (phi * b * d ** 2)
    disc = 1.0 - 2.0 * Rn / (0.85 * fc)
    if disc < 0:
        return None
    return 0.85 * fc / fy * (1.0 - math.sqrt(disc))


def rho_min_slab(fy: float) -> float:
    """Minimum shrinkage & temperature steel ratio for slabs (NSCP 407.6.1.1 / 424.4.3.2)."""
    if fy < 420.0:
        return 0.0020
    return max(0.0014, 0.0018 * 420.0 / fy)


def pf(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


# =============================================================================
# Inputs container
# =============================================================================
@dataclass
class Inputs:
    nx: int
    ny: int
    Lx: float
    Ly: float
    n_floors: int
    h_floor: float
    DL_sqm: float
    LL_sqm: float
    fc: float = 28.0
    fy: float = 415.0
    fyt: float = 275.0
    qa: float = 150.0
    Df: float = 1.5
    gamma_soil: float = 18.0

    def __post_init__(self) -> None:
        self.nx, self.ny, self.n_floors = int(self.nx), int(self.ny), int(self.n_floors)
        if min(self.nx, self.ny, self.n_floors) < 1:
            raise ValueError("nx, ny and n_floors must be >= 1")
        if min(self.Lx, self.Ly, self.h_floor) <= 0 or self.qa <= 0:
            raise ValueError("Lengths and qa must be positive")


# =============================================================================
# 2.1  SLAB  (NSCP Sec. 407 one-way / Sec. 408 two-way)
# =============================================================================
@dataclass
class SlabResult:
    system: str
    m: float                 # long/short ratio
    ls: float
    ll: float
    h_min_mm: float
    h_mm: float
    sw: float                # self weight (kPa)
    wu: float                # factored load (kPa)
    two_way: bool
    bar_dia: float
    rebar: Dict[str, str] = field(default_factory=dict)
    moments: Dict[str, float] = field(default_factory=dict)
    Vu: float = 0.0
    phiVc: float = 0.0
    temp_bar: str = ""
    ok_flexure: bool = False
    ok_shear: bool = False


def slab_min_thickness(inp: Inputs, ls: float, ll: float, two_way: bool) -> float:
    """Minimum slab thickness h_min (mm).
    One-way (NSCP 407.3.1.1, Table): L/24 (one end continuous, conservative for a
    typical panel) x (0.4 + fy/700).
    Two-way with beams on all sides (NSCP 408.3.1.2, alpha_fm > 2.0 assumed):
    h = ln (0.8 + fy/1400) / (36 + 9 beta) >= 90 mm."""
    if two_way:
        ln = (ll - SUPPORT_W) * 1000.0
        beta = (ll - SUPPORT_W) / (ls - SUPPORT_W)
        return max(ln * (0.8 + inp.fy / 1400.0) / (36.0 + 9.0 * beta), 90.0)
    return ls * 1000.0 / 24.0 * (0.4 + inp.fy / 700.0)


def _design_slab_bars(demands: Dict[str, Tuple[float, int]], h: float, inp: Inputs,
                      as_min: float, s_max: float):
    """Try 10/12/16 mm bars; return (bar, {name: (As_req, spacing, d)}) or None.
    demands: name -> (Mu kN-m/m, layer index 0 = outer layer, 1 = inner layer)."""
    rmax = rho_max_tension_controlled(inp.fc, inp.fy)
    for bar in (10.0, 12.0, 16.0):
        out, ok = {}, True
        for name, (Mu, layer) in demands.items():
            d = h - COVER_SLAB - bar * (layer + 0.5)
            rho = rho_required(Mu, 1000.0, d, inp.fc, inp.fy)
            if rho is None or rho > rmax:
                return None                     # section too thin -> thicken
            As = max(rho * 1000.0 * d, as_min)
            s = min(floor_to(bar_area(bar) * 1000.0 / As, 10.0), s_max)
            if s < 100.0:
                ok = False
                break
            out[name] = (As, s, d)
        if ok:
            return bar, out
    return None


def design_slab(inp: Inputs) -> SlabResult:
    """Design the typical interior slab panel (1 m strips).
    Two-way: load split by rigid-support strip (Grashof) factor
    wu_short = wu*ll^4/(ls^4+ll^4); each strip: M- = w l^2/12, M+ = w l^2/24
    (sum = w l^2/8). One-way: NSCP 406.5 coefficients (M- = wl^2/11, M+ = wl^2/14)."""
    ls, ll = min(inp.Lx, inp.Ly), max(inp.Lx, inp.Ly)
    m = ll / ls
    two_way = m < 2.0                                    # NSCP 408 / 407 criterion
    h_min = slab_min_thickness(inp, ls, ll, two_way)
    as_min_ratio = rho_min_slab(inp.fy)
    h = max(ceil_to(h_min, 10.0), 100.0)                 # 100 mm practical minimum

    while h <= 400.0:
        sw = GAMMA_C * h / 1000.0
        wu = 1.2 * (inp.DL_sqm + sw) + 1.6 * inp.LL_sqm  # kPa = kN/m per m strip
        as_min = as_min_ratio * 1000.0 * h
        if two_way:
            ws = wu * ll ** 4 / (ls ** 4 + ll ** 4)
            wl = wu - ws
            dem = {"short_bottom": (ws * ls ** 2 / 24.0, 0), "short_top": (ws * ls ** 2 / 12.0, 0),
                   "long_bottom": (wl * ll ** 2 / 24.0, 1), "long_top": (wl * ll ** 2 / 12.0, 1)}
            s_max = min(2.0 * h, 450.0)                  # NSCP 408.7.2.2
        else:
            dem = {"main_bottom": (wu * ls ** 2 / 14.0, 0), "main_top": (wu * ls ** 2 / 11.0, 0)}
            s_max = min(3.0 * h, 450.0)                  # NSCP 407.7.2.2
        res = _design_slab_bars(dem, h, inp, as_min, s_max)
        if res is None:
            h += 10.0
            continue
        bar, out = res
        d0 = h - COVER_SLAB - bar * 0.5
        Vu = wu * (ls / 2.0 - d0 / 1000.0)               # shear at d from support, kN/m
        phiVc = PHI_SHEAR * 0.17 * LAMBDA * math.sqrt(inp.fc) * 1000.0 * d0 / 1000.0
        if Vu > phiVc:
            h += 10.0
            continue

        # shrinkage & temperature steel (NSCP 407.6.1 / 424.4.3)
        As_t = as_min_ratio * 1000.0 * h
        tb = 10.0
        s_t = min(floor_to(bar_area(tb) * 1000.0 / As_t, 10.0), min(5.0 * h, 450.0))
        rebar = {k: f"Ø{bar:.0f} @ {v[1]:.0f} mm" for k, v in out.items()}
        moments = {k: v[0] for k, v in dem.items()}
        return SlabResult(
            system="TWO-WAY" if two_way else "ONE-WAY", m=m, ls=ls, ll=ll,
            h_min_mm=h_min, h_mm=h, sw=sw, wu=wu, two_way=two_way, bar_dia=bar,
            rebar=rebar, moments=moments, Vu=Vu, phiVc=phiVc,
            temp_bar=f"Ø{tb:.0f} @ {s_t:.0f} mm", ok_flexure=True, ok_shear=True)

    raise RuntimeError("Slab could not be designed up to h = 400 mm; reduce span or loads.")


# =============================================================================
# 2.2  TRIBUTARY AREA / LOAD PATH  (45-degree method)
# =============================================================================
def tributary_line_loads(wu: float, Lb: float, Lp: float, two_way: bool) -> Tuple[float, float]:
    """Equivalent UNIFORM factored line loads (kN/m) on an INTERIOR beam of span Lb,
    with panels of width Lp on both sides (45-degree tributary areas).

    Returns (w_moment, w_shear).
      * Short-span beam (Lb <= Lp): triangular load, w_m = 2*wu*ls/3, w_v = wu*ls/2
      * Long-span beam (Lb > Lp): trapezoidal, with m = ls/ll,
            w_m = wu*ls*(3 - m^2)/3,  w_v = wu*ls*(1 - m/2)
      * One-way slab: only the beams perpendicular to the slab span (long beams)
        pick up load: w = wu*ls; beams parallel to the span get self-weight only."""
    ls, ll = min(Lb, Lp), max(Lb, Lp)
    if not two_way:
        return (wu * Lp, wu * Lp) if Lb >= Lp else (0.0, 0.0)
    if Lb <= Lp:
        return 2.0 * wu * ls / 3.0, wu * ls / 2.0
    m = ls / ll
    return wu * ls * (3.0 - m ** 2) / 3.0, wu * ls * (1.0 - m / 2.0)


# =============================================================================
# 2.3  BEAM  (NSCP Sec. 409, coefficients Sec. 406.5)
# =============================================================================
@dataclass
class BeamDir:
    direction: str
    span: float
    nspans: int
    wu_m: float
    wu_v: float
    Mu_neg: float
    Mu_pos: float
    Vu: float
    top: Tuple[float, int]        # (dia, count) at supports
    bot: Tuple[float, int]        # (dia, count) at midspan
    As_top: float
    As_bot: float
    phiMn_neg: float
    phiMn_pos: float
    stirrup_end: float
    stirrup_mid: float
    phiVn: float
    ok_flexure: bool
    ok_shear: bool


@dataclass
class BeamResult:
    b: float
    h: float
    dirs: Dict[str, BeamDir]
    governing: str
    h_min_defl: float
    sw: float                     # kN/m (web below slab)
    ok_defl: bool


def _beam_coeffs(n: int) -> Tuple[float, float, float]:
    """NSCP 406.5.2 coefficients: (neg denominator, pos denominator, shear factor).
    n = 1 span: conservative 1/12 and 1/8. n = 2: first-interior-support neg 1/9.
    n >= 3: 1/10 at first interior support. Positive end span 1/14."""
    if n == 1:
        return 12.0, 8.0, 1.0
    if n == 2:
        return 9.0, 14.0, 1.15
    return 10.0, 14.0, 1.15


def _bars_fit(n: int, db: float, b: float) -> bool:
    if n < 2:
        return False
    clear = (b - 2.0 * (COVER_BEAM + STIRRUP_DIA) - n * db) / (n - 1)
    return clear >= max(25.0, db)                       # NSCP 425.2.1


def _select_beam_bars(Mu: float, b: float, h: float, inp: Inputs):
    """Select single-layer bars for Mu (kN-m). Returns dict or None."""
    rmax = rho_max_tension_controlled(inp.fc, inp.fy)
    for db in (16.0, 20.0, 25.0, 28.0, 32.0):
        d = h - COVER_BEAM - STIRRUP_DIA - db / 2.0
        rho = rho_required(Mu, b, d, inp.fc, inp.fy)
        if rho is None or rho > rmax:
            continue
        As_min = max(0.25 * math.sqrt(inp.fc) / inp.fy, 1.4 / inp.fy) * b * d   # 409.6.1.2
        As_req = max(rho * b * d, As_min)
        n = max(2, math.ceil(As_req / bar_area(db) - 1e-9))
        if not _bars_fit(n, db, b):
            continue
        As = n * bar_area(db)
        a = As * inp.fy / (0.85 * inp.fc * b)
        phiMn = PHI_FLEX * As * inp.fy * (d - a / 2.0) / 1e6
        return dict(db=db, n=n, As=As, d=d, phiMn=phiMn, ok=phiMn >= Mu - 1e-6)
    return None


def _design_stirrups(Vu: float, wuv: float, b: float, d: float, inp: Inputs):
    """Vertical stirrups (NSCP 422.5, 409.6.3). Returns (s_end, s_mid, phiVn, ok)."""
    sq = math.sqrt(inp.fc)
    Vu_d = max(Vu - wuv * d / 1000.0, 0.0)                     # at d from support face
    Vc = 0.17 * LAMBDA * sq * b * d / 1000.0
    Vs_req = max(Vu_d / PHI_SHEAR - Vc, 0.0)
    Vs_max = 0.66 * sq * b * d / 1000.0
    Av = 2.0 * bar_area(STIRRUP_DIA)
    s_req = Av * inp.fyt * d / (Vs_req * 1000.0) if Vs_req > 0 else 1e9
    s_avmin = Av / max(0.062 * sq * b / inp.fyt, 0.35 * b / inp.fyt)
    if Vs_req <= 0.33 * sq * b * d / 1000.0:
        s_lim = min(d / 2.0, 600.0)
    else:
        s_lim = min(d / 4.0, 300.0)
    s_end = floor_to(min(s_req, s_avmin, s_lim), 25.0)
    s_mid = floor_to(min(s_avmin, min(d / 2.0, 600.0)), 25.0)
    ok = (Vs_req <= Vs_max) and s_end >= 75.0
    phiVn = PHI_SHEAR * (Vc + (Av * inp.fyt * d / max(s_end, 1.0)) / 1000.0)
    return s_end, s_mid, phiVn, ok


def _beam_demands(inp: Inputs, slab: SlabResult, b: float, h: float, direction: str):
    Lb, Lp, n = (inp.Lx, inp.Ly, inp.nx) if direction == "X" else (inp.Ly, inp.Lx, inp.ny)
    sw = GAMMA_C * (b / 1000.0) * ((h - slab.h_mm) / 1000.0)    # web below slab, kN/m
    w_m, w_v = tributary_line_loads(slab.wu, Lb, Lp, slab.two_way)
    wum, wuv = w_m + 1.2 * sw, w_v + 1.2 * sw
    cn, cp, vf = _beam_coeffs(n)
    return dict(Lb=Lb, n=n, wum=wum, wuv=wuv, Mu_neg=wum * Lb ** 2 / cn,
                Mu_pos=wum * Lb ** 2 / cp, Vu=vf * wuv * Lb / 2.0)


def design_beam(inp: Inputs, slab: SlabResult) -> BeamResult:
    """Size a single typical beam section (B1) that satisfies both X and Y beams."""
    Lmax = max(inp.Lx, inp.Ly)
    h = max(ceil_to(Lmax * 1000.0 / 16.0, 50.0), 300.0)
    last = None
    while h <= 1200.0:
        b = max(250.0, ceil_to(0.5 * h, 50.0))
        dirs: Dict[str, BeamDir] = {}
        feasible = True
        for direction in ("X", "Y"):
            dm = _beam_demands(inp, slab, b, h, direction)
            neg = _select_beam_bars(dm["Mu_neg"], b, h, inp)
            pos = _select_beam_bars(dm["Mu_pos"], b, h, inp)
            if neg is None or pos is None:
                feasible = False
                break
            d_use = min(neg["d"], pos["d"])
            s_end, s_mid, phiVn, ok_v = _design_stirrups(dm["Vu"], dm["wuv"], b, d_use, inp)
            dirs[direction] = BeamDir(
                direction, dm["Lb"], dm["n"], dm["wum"], dm["wuv"], dm["Mu_neg"], dm["Mu_pos"],
                dm["Vu"], (neg["db"], neg["n"]), (pos["db"], pos["n"]), neg["As"], pos["As"],
                neg["phiMn"], pos["phiMn"], s_end, s_mid, phiVn,
                ok_flexure=neg["ok"] and pos["ok"], ok_shear=ok_v)
        if feasible:
            # deflection-control minimum thickness, NSCP Table 409.3.1.1 (one end continuous: L/18.5)
            h_defl = Lmax * 1000.0 / 18.5 * (0.4 + inp.fy / 700.0)
            gov = max(dirs, key=lambda k: dirs[k].Mu_neg)
            sw = GAMMA_C * (b / 1000.0) * ((h - slab.h_mm) / 1000.0)
            ok_all = all(x.ok_flexure and x.ok_shear for x in dirs.values())
            last = BeamResult(b, h, dirs, gov, h_defl, sw, h >= h_defl)
            if ok_all and h >= h_defl:
                return last
        h += 50.0
    if last is None:
        raise RuntimeError("Beam could not be designed (singly reinforced) up to h = 1200 mm.")
    return last


# =============================================================================
# 2.4  COLUMN  (NSCP Sec. 410 / 422.4.2 / 425.7.2)
# =============================================================================
@dataclass
class ColumnResult:
    c: float
    Pu: float
    PD: float
    PL: float
    Ast_req: float
    n_bars: int
    bar_dia: float
    Ast: float
    rho: float
    tie_dia: float
    tie_s: float
    phiPn_max: float
    slenderness: float
    floor_Pu: List[float]
    ok_axial: bool
    ok_rho: bool
    ok_slender: bool


def _select_col_bars(Ast_req: float, c: float):
    """Square tied column: bars in multiples of 4 (corners + faces)."""
    for db in (16.0, 20.0, 25.0, 28.0, 32.0):
        Ab = bar_area(db)
        n = max(4, int(ceil_to(Ast_req / Ab, 4)))
        while n <= 32:
            nf = n // 4 + 1                                       # bars per face
            clear = (c - 2.0 * (COVER_COL + 10.0) - db) / (nf - 1) - db
            if clear >= max(40.0, 1.5 * db):                      # NSCP 425.2.3
                return db, n
            n += 4
    return None


def design_column(inp: Inputs, slab: SlabResult, beam: BeamResult) -> ColumnResult:
    """Critical interior column at the ground floor: accumulates slab, beam and
    column self-weight + superimposed DL and LL from all floors above
    (tributary area Lx x Ly; no live-load reduction)."""
    A = inp.Lx * inp.Ly
    D_slab = (inp.DL_sqm + slab.sw) * A
    D_beam = beam.sw * (inp.Lx + inp.Ly)          # 4 half-spans of beam
    L_fl = inp.LL_sqm * A
    fc, fy = inp.fc, inp.fy
    result = None
    for c in range(300, 1201, 50):
        D_col = GAMMA_C * (c / 1000.0) ** 2 * inp.h_floor
        floor_Pu = [1.2 * (D_slab + D_beam + D_col) + 1.6 * L_fl for _ in range(inp.n_floors)]
        PD = inp.n_floors * (D_slab + D_beam + D_col)
        PL = inp.n_floors * L_fl
        Pu = 1.2 * PD + 1.6 * PL
        Ag = float(c * c)
        # Pu = phi * 0.80 * [0.85 f'c (Ag - Ast) + fy Ast]   (NSCP 422.4.2.1, tied)
        Ast_req = (Pu * 1000.0 / (PHI_COL * 0.80) - 0.85 * fc * Ag) / (fy - 0.85 * fc)
        Ast_req = max(Ast_req, 0.01 * Ag)
        if Ast_req / Ag > 0.03:
            continue                                         # grow section for economy
        Lu = inp.h_floor * 1000.0 - beam.h
        sl = Lu / (0.3 * c)                                  # k = 1.0 (braced), r = 0.3c
        if sl > 22.0:                                        # NSCP 410.10.1 (ignore slenderness)
            continue
        sel = _select_col_bars(Ast_req, float(c))
        if sel is None:
            continue
        db, n = sel
        Ast = n * bar_area(db)
        rho = Ast / Ag
        phiPn = PHI_COL * 0.80 * (0.85 * fc * (Ag - Ast) + fy * Ast) / 1000.0
        tie = 10.0 if db <= 32 else 12.0
        tie_s = floor_to(min(16.0 * db, 48.0 * tie, float(c)), 25.0)
        result = ColumnResult(float(c), Pu, PD, PL, Ast_req, n, db, Ast, rho, tie, tie_s, phiPn,
                              sl, floor_Pu, phiPn >= Pu, 0.01 <= rho <= 0.08, sl <= 22.0)
        break
    if result is None:
        raise RuntimeError("Column could not be sized up to 1200 mm; check inputs.")
    return result


# =============================================================================
# 2.5  ISOLATED SQUARE FOOTING  (NSCP Sec. 413 / 422.5 / 422.6)
# =============================================================================
@dataclass
class FootingResult:
    B: float
    H: float
    d: float
    Ps: float
    q_net: float
    q_actual: float
    qu: float
    Vu1: float
    phiVc1: float
    Vu2: float
    phiVc2: float
    Mu: float
    As_req: float
    n_bars: int
    bar_dia: float
    spacing: float
    ok_bearing: bool
    ok_oneway: bool
    ok_punching: bool
    ok_flexure: bool


def design_footing(inp: Inputs, col: ColumnResult) -> FootingResult:
    """Footing sized with service load (D+L) against net allowable pressure; thickness
    from one-way and punching shear using factored net pressure qu = Pu/B^2."""
    Ps = col.PD + col.PL
    c = col.c
    sq = math.sqrt(inp.fc)
    rmax = rho_max_tension_controlled(inp.fc, inp.fy)
    H = 0.30
    while H <= 2.0001:
        # net allowable pressure after deducting footing + backfill weight
        q_net = inp.qa - GAMMA_C * H - inp.gamma_soil * max(inp.Df - H, 0.0)
        if q_net <= 0:
            H += 0.05
            continue
        B = ceil_to(math.sqrt(Ps / q_net), 0.05)
        qu = col.Pu / B ** 2
        db_try = 16.0
        d = H * 1000.0 - COVER_FTG - db_try                  # average effective depth, mm

        # one-way (beam) shear, critical section d from column face (NSCP 422.5)
        Vu1 = qu * B * max((B - c / 1000.0) / 2.0 - d / 1000.0, 0.0)
        phiVc1 = PHI_SHEAR * 0.17 * LAMBDA * sq * B * 1000.0 * d / 1000.0
        # two-way (punching) shear at d/2 from column face (NSCP 422.6.5.2)
        bo = 4.0 * (c + d)
        Vu2 = qu * (B ** 2 - ((c + d) / 1000.0) ** 2)
        vc = min(0.33, 0.17 * (1.0 + 2.0 / 1.0), 0.083 * (2.0 + 40.0 * d / bo)) * LAMBDA * sq
        phiVc2 = PHI_SHEAR * vc * bo * d / 1000.0
        if Vu1 > phiVc1 or Vu2 > phiVc2:
            H += 0.05
            continue

        # flexure at column face
        Mu = qu * B * ((B - c / 1000.0) / 2.0) ** 2 / 2.0    # kN-m (full width)
        rho = rho_required(Mu, B * 1000.0, d, inp.fc, inp.fy)
        if rho is None or rho > rmax:
            H += 0.05
            continue
        As_min = rho_min_slab(inp.fy) * B * 1000.0 * H * 1000.0       # NSCP 413.4.? / 407.6.1
        As_req = max(rho * B * 1000.0 * d, As_min)
        chosen = None
        for db in (16.0, 20.0, 25.0):
            s = min(floor_to(bar_area(db) * B * 1000.0 / As_req, 5.0), 450.0, 3.0 * H * 1000.0)
            if s >= 100.0:
                n = int(math.ceil((B * 1000.0 - 2.0 * COVER_FTG - db) / s)) + 1
                chosen = (db, n, s)
                break
        if chosen is None:
            H += 0.05
            continue
        db, n, s = chosen
        # bearing check with actual footing + backfill weight
        W_extra = (GAMMA_C * H + inp.gamma_soil * max(inp.Df - H, 0.0)) * B ** 2
        q_act = (Ps + W_extra) / B ** 2
        return FootingResult(B, H, d, Ps, q_net, q_act, qu, Vu1, phiVc1, Vu2, phiVc2, Mu,
                             As_req, n, db, s, q_act <= inp.qa + 1e-6, True, True, True)
    raise RuntimeError("Footing could not be designed up to H = 2.0 m; check loads / soil.")


# =============================================================================
# 3. CONSOLE REPORT
# =============================================================================
W = 78


def _hdr(t: str) -> None:
    print("\n" + "=" * W)
    print(f" {t}")
    print("=" * W)


def _row(label: str, value: str) -> None:
    print(f"  {label:<44}{value}")


def print_report(inp: Inputs, slab: SlabResult, beam: BeamResult,
                 col: ColumnResult, ftg: FootingResult) -> None:
    print("=" * W)
    print(" NSCP 2015 (Vol.1, 7th Ed.) - PRELIMINARY RC FRAME DESIGN SUMMARY".center(W))
    print(" U = 1.2D + 1.6L  |  phi: flexure 0.90, shear 0.75, tied column 0.65".center(W))
    print("=" * W)

    _hdr("INPUT PARAMETERS")
    _row("Spans in X / Y (nx / ny)", f"{inp.nx} / {inp.ny}")
    _row("Span length Lx / Ly", f"{inp.Lx:.2f} m / {inp.Ly:.2f} m")
    _row("Number of floors / floor height", f"{inp.n_floors} / {inp.h_floor:.2f} m")
    _row("Superimposed DL (excl. self-wt)", f"{inp.DL_sqm:.2f} kPa")
    _row("Live load", f"{inp.LL_sqm:.2f} kPa")
    _row("f'c / fy / fyt", f"{inp.fc:.0f} / {inp.fy:.0f} / {inp.fyt:.0f} MPa")
    _row("Allowable bearing qa / Df", f"{inp.qa:.0f} kPa / {inp.Df:.2f} m")

    _hdr("1. SLAB  (NSCP 407 / 408)")
    _row("Panel (short x long) / ratio", f"{slab.ls:.2f} x {slab.ll:.2f} m / {slab.m:.2f}")
    _row("System", slab.system)
    _row("h_min (code) / h provided", f"{slab.h_min_mm:.0f} mm / {slab.h_mm:.0f} mm")
    _row("Self-weight / factored load wu", f"{slab.sw:.2f} kPa / {slab.wu:.2f} kPa")
    for k, v in slab.moments.items():
        _row(f"  Mu {k.replace('_', ' ')} (per m)", f"{v:.2f} kN-m/m   ->  {slab.rebar[k]}")
    _row("Shrinkage/temperature steel", slab.temp_bar)
    _row("Vu @ d / phi*Vc (per m)", f"{slab.Vu:.1f} / {slab.phiVc:.1f} kN/m")

    _hdr("2. BEAM B1  (NSCP 409 / 406.5)  - interior beams, tributary 45-deg")
    _row("Section b x h", f"{beam.b:.0f} x {beam.h:.0f} mm  (h_min defl. {beam.h_min_defl:.0f} mm)")
    _row("Web self-weight (below slab)", f"{beam.sw:.2f} kN/m")
    for dname, bd in beam.dirs.items():
        tag = "  <-- governs" if dname == beam.governing else ""
        print(f"\n  [{dname}-direction beam, L = {bd.span:.2f} m, {bd.nspans} span(s)]{tag}")
        _row("  Equivalent wu (moment / shear)", f"{bd.wu_m:.1f} / {bd.wu_v:.1f} kN/m")
        _row("  Mu(-) support / Mu(+) midspan", f"{bd.Mu_neg:.1f} / {bd.Mu_pos:.1f} kN-m")
        _row("  Vu (support face)", f"{bd.Vu:.1f} kN")
        _row("  TOP bars (supports)", f"{bd.top[1]}-Ø{bd.top[0]:.0f}  (As={bd.As_top:.0f} mm2)  "
                                      f"phiMn={bd.phiMn_neg:.1f}")
        _row("  BOTTOM bars (midspan)", f"{bd.bot[1]}-Ø{bd.bot[0]:.0f}  (As={bd.As_bot:.0f} mm2)  "
                                        f"phiMn={bd.phiMn_pos:.1f}")
        _row("  Stirrups Ø10 (2-leg)", f"1@50, then @{bd.stirrup_end:.0f} mm within 2h of support, "
                                        f"@{bd.stirrup_mid:.0f} mm at midspan")
    _row("\n  rho_min / rho_max", f"{max(0.25*math.sqrt(inp.fc)/inp.fy, 1.4/inp.fy):.4f} / "
                                  f"{rho_max_tension_controlled(inp.fc, inp.fy):.4f}")

    _hdr("3. COLUMN C1  (NSCP 410)  - critical interior, ground floor")
    _row("Section", f"{col.c:.0f} x {col.c:.0f} mm")
    _row("Service PD / PL", f"{col.PD:.0f} / {col.PL:.0f} kN")
    _row("Factored Pu (all floors accumulated)", f"{col.Pu:.0f} kN")
    _row("Pu increment per floor (typical)", f"{col.floor_Pu[0]:.0f} kN")
    _row("Longitudinal steel", f"{col.n_bars}-Ø{col.bar_dia:.0f}  (Ast={col.Ast:.0f} mm2, rho={col.rho*100:.2f}%)")
    _row("Lateral ties", f"Ø{col.tie_dia:.0f} @ {col.tie_s:.0f} mm (use s/2 within joint zones)")
    _row("phi*Pn,max / Pu", f"{col.phiPn_max:.0f} / {col.Pu:.0f} kN")
    _row("Slenderness kLu/r (limit 22)", f"{col.slenderness:.1f}")

    _hdr("4. ISOLATED FOOTING F1  (NSCP 413)")
    _row("Service load Ps = D + L", f"{ftg.Ps:.0f} kN")
    _row("Net allowable pressure", f"{ftg.q_net:.1f} kPa")
    _row("Plan size B x B", f"{ftg.B:.2f} x {ftg.B:.2f} m")
    _row("Thickness H / avg. d", f"{ftg.H:.2f} m / {ftg.d:.0f} mm")
    _row("Factored net pressure qu", f"{ftg.qu:.1f} kPa")
    _row("One-way shear Vu / phiVc", f"{ftg.Vu1:.0f} / {ftg.phiVc1:.0f} kN")
    _row("Punching shear Vu / phiVc", f"{ftg.Vu2:.0f} / {ftg.phiVc2:.0f} kN")
    _row("Mu at column face / As req.", f"{ftg.Mu:.0f} kN-m / {ftg.As_req:.0f} mm2")
    _row("Bottom bars (both directions)", f"{ftg.n_bars}-Ø{ftg.bar_dia:.0f} each way @ ~{ftg.spacing:.0f} mm o.c.")
    _row("Max. bearing pressure (incl. footing+soil)", f"{ftg.q_actual:.1f} kPa  (qa = {inp.qa:.0f})")

    _hdr("DESIGN CHECKS")
    checks = [
        ("Slab flexure (rho <= rho_max, tension-controlled)", slab.ok_flexure),
        ("Slab shear (Vu <= phiVc)", slab.ok_shear),
        ("Beam flexure (phiMn >= Mu, rho <= rho_max)", all(b.ok_flexure for b in beam.dirs.values())),
        ("Beam shear (Vs <= 0.66*sqrt(f'c)*b*d, s >= 75 mm)", all(b.ok_shear for b in beam.dirs.values())),
        ("Beam depth >= h_min deflection control", beam.ok_defl),
        ("Column axial (phiPn,max >= Pu)", col.ok_axial),
        ("Column steel ratio 1% <= rho <= 8%", col.ok_rho),
        ("Column slenderness kLu/r <= 22", col.ok_slender),
        ("Footing bearing (q_max <= qa)", ftg.ok_bearing),
        ("Footing one-way shear", ftg.Vu1 <= ftg.phiVc1),
        ("Footing punching shear", ftg.Vu2 <= ftg.phiVc2),
        ("Footing flexure", ftg.ok_flexure),
    ]
    for label, ok in checks:
        print(f"  [{pf(ok)}]  {label}")
    print("\n  NOTE: Preliminary design only. Gravity loads only; verify lateral (seismic/wind),")
    print("  development lengths, splices, and detailing (NSCP Ch. 4 & 5) in final design.")
    print("=" * W)


# =============================================================================
# 4. 3D VISUALIZATION (Plotly)
# =============================================================================
class _MeshBuilder:
    """Accumulates many boxes into a single Mesh3d trace."""
    _FACES = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (0, 1, 5), (0, 5, 4),
              (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]

    def __init__(self) -> None:
        self.x: List[float] = []
        self.y: List[float] = []
        self.z: List[float] = []
        self.i: List[int] = []
        self.j: List[int] = []
        self.k: List[int] = []

    def add_box(self, x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> None:
        off = len(self.x)
        for (X, Y, Z) in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                          (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]:
            self.x.append(X)
            self.y.append(Y)
            self.z.append(Z)
        for a, b, c in self._FACES:
            self.i.append(a + off)
            self.j.append(b + off)
            self.k.append(c + off)

    def trace(self, go, name: str, color: str, opacity: float, hover: str):
        return go.Mesh3d(x=self.x, y=self.y, z=self.z, i=self.i, j=self.j, k=self.k,
                         color=color, opacity=opacity, name=name, showlegend=True,
                         flatshading=True, hoverinfo="text", text=[hover] * len(self.x))


def build_figure(inp: Inputs, slab: SlabResult, beam: BeamResult,
                 col: ColumnResult, ftg: FootingResult):
    """Footings (top at z = 0), columns, X/Y beams and semi-transparent slabs."""
    import plotly.graph_objects as go                      # lazy import

    xs = [i * inp.Lx for i in range(inp.nx + 1)]
    ys = [j * inp.Ly for j in range(inp.ny + 1)]
    c, b, hb, hs = col.c / 1000.0, beam.b / 1000.0, beam.h / 1000.0, slab.h_mm / 1000.0
    H_tot = inp.n_floors * inp.h_floor

    mf, mc, mbx, mby, ms = (_MeshBuilder() for _ in range(5))
    for x in xs:
        for y in ys:
            mf.add_box(x - ftg.B / 2, x + ftg.B / 2, y - ftg.B / 2, y + ftg.B / 2, -ftg.H, 0.0)
            mc.add_box(x - c / 2, x + c / 2, y - c / 2, y + c / 2, 0.0, H_tot)
    for k in range(1, inp.n_floors + 1):
        zt = k * inp.h_floor
        for j, y in enumerate(ys):                          # X-direction beams
            for i in range(inp.nx):
                mbx.add_box(xs[i] + c / 2, xs[i + 1] - c / 2, y - b / 2, y + b / 2, zt - hb, zt)
        for i, x in enumerate(xs):                          # Y-direction beams
            for j in range(inp.ny):
                mby.add_box(x - b / 2, x + b / 2, ys[j] + c / 2, ys[j + 1] - c / 2, zt - hb, zt)
        ms.add_box(0.0, xs[-1], 0.0, ys[-1], zt - hs, zt)

    fig = go.Figure()
    fig.add_trace(mf.trace(go, f"F1: {ftg.B:.2f}x{ftg.B:.2f}x{ftg.H:.2f} m", "#8d6e63", 1.0,
                           f"F1: {ftg.B:.2f} x {ftg.B:.2f} x {ftg.H:.2f} m<br>"
                           f"{ftg.n_bars}-Ø{ftg.bar_dia:.0f} each way @ {ftg.spacing:.0f} mm"))
    fig.add_trace(mc.trace(go, f"C1: {col.c:.0f}x{col.c:.0f} mm", "#1565c0", 1.0,
                           f"C1: {col.c:.0f} x {col.c:.0f} mm<br>{col.n_bars}-Ø{col.bar_dia:.0f}, "
                           f"Ø{col.tie_dia:.0f} ties @ {col.tie_s:.0f} mm<br>Pu = {col.Pu:.0f} kN"))
    for nm, mb, dname, colr in (("B1-X", mbx, "X", "#e65100"), ("B1-Y", mby, "Y", "#ef6c00")):
        bd = beam.dirs[dname]
        fig.add_trace(mb.trace(go, f"{nm}: {beam.b:.0f}x{beam.h:.0f} mm", colr, 1.0,
                               f"B1 ({dname}-dir): {beam.b:.0f} x {beam.h:.0f} mm<br>"
                               f"Top {bd.top[1]}-Ø{bd.top[0]:.0f}, Bot {bd.bot[1]}-Ø{bd.bot[0]:.0f}<br>"
                               f"Stirrups Ø10 @ {bd.stirrup_end:.0f} mm (ends)<br>"
                               f"Mu-/Mu+ = {bd.Mu_neg:.0f}/{bd.Mu_pos:.0f} kN-m"))
    first_bar = next(iter(slab.rebar.values()))
    fig.add_trace(ms.trace(go, f"S1: {slab.h_mm:.0f} mm slab ({slab.system.lower()})", "#26a69a", 0.25,
                           f"S1: {slab.h_mm:.0f} mm {slab.system.lower()} slab<br>"
                           f"Main bars: {first_bar} (typ.)<br>Temp/shrinkage: {slab.temp_bar}"))
    fig.update_layout(
        title=(f"NSCP 2015 RC Frame - {inp.nx}x{inp.ny} bays, {inp.n_floors} floors "
               f"(Lx={inp.Lx} m, Ly={inp.Ly} m)"),
        scene=dict(aspectmode="data", xaxis_title="X (m)", yaxis_title="Y (m)", zaxis_title="Z (m)"),
        legend=dict(itemsizing="constant"), margin=dict(l=0, r=0, t=50, b=0))
    return fig


# =============================================================================
# CLI
# =============================================================================
def _ask(label: str, default, cast=float):
    raw = input(f"  {label} [{default}]: ").strip()
    return cast(raw) if raw else default


def interactive_inputs() -> Dict[str, float]:
    print("\nEnter inputs (press Enter to keep default):")
    c = dict(CONFIG)
    c["nx"] = _ask("Number of spans in X (nx)", c["nx"], int)
    c["ny"] = _ask("Number of spans in Y (ny)", c["ny"], int)
    c["Lx"] = _ask("Span length Lx (m)", c["Lx"])
    c["Ly"] = _ask("Span length Ly (m)", c["Ly"])
    c["n_floors"] = _ask("Number of floors", c["n_floors"], int)
    c["h_floor"] = _ask("Floor-to-floor height (m)", c["h_floor"])
    c["DL_sqm"] = _ask("Superimposed dead load (kPa, excl. self-wt)", c["DL_sqm"])
    c["LL_sqm"] = _ask("Live load (kPa)", c["LL_sqm"])
    c["fc"] = _ask("f'c (MPa)", c["fc"])
    c["fy"] = _ask("fy main bars (MPa)", c["fy"])
    c["fyt"] = _ask("fyt ties (MPa)", c["fyt"])
    c["qa"] = _ask("Allowable soil bearing qa (kPa)", c["qa"])
    return c


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="NSCP 2015 preliminary RC frame design")
    ap.add_argument("--interactive", action="store_true", help="prompt for inputs")
    ap.add_argument("--no-plot", action="store_true", help="skip 3D model")
    ap.add_argument("--no-show", action="store_true", help="write HTML but do not open browser")
    ap.add_argument("--out", default="rc_frame_3d.html", help="output HTML file")
    args = ap.parse_args(argv)

    inp = Inputs(**(interactive_inputs() if args.interactive else CONFIG))
    slab = design_slab(inp)
    beam = design_beam(inp, slab)
    col = design_column(inp, slab, beam)
    ftg = design_footing(inp, col)
    print_report(inp, slab, beam, col, ftg)

    if not args.no_plot:
        try:
            fig = build_figure(inp, slab, beam, col, ftg)
            fig.write_html(args.out, include_plotlyjs="cdn")
            print(f"\n3D model saved to: {args.out}")
            if not args.no_show:
                fig.show()
        except ImportError:
            print("\n[!] Plotly not installed - run:  pip install plotly   (3D view skipped)")
    return 0


if __name__ == "__main__":
    sys.exit(main())