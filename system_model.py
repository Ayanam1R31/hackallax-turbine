"""Hackallax air turbine: whole-system model of one 30 s run.

tank (blowdown, polytropic) -> 1/4" hose + quick-disconnects (Fanno flow + fitting losses)
-> plenum -> turbine nozzles (choked, convergent-divergent) -> blade row(s) -> gearbox
-> brushed DC generator -> load resistor.  Score: P = V^2/R, 30 s average and best 1 s.

Turbine architectures (all impulse, partial admission, axial):
  "single"  one nozzle set + one rotor row (de Laval)
  "curtis"  one nozzle set + two rotor rows with reversing guide vanes between (velocity compounded)
  "rateau"  two stages, each a nozzle set + rotor row (pressure compounded): high- then low-pressure

Everything is 1-D (meanline) with loss coefficients from the steam/air-turbine literature;
CFD (cfdai) is meant to replace the nozzle and blade coefficients for the chosen design.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

CP, GAMMA, R_AIR = 1005.0, 1.4, 287.0
K = (GAMMA - 1) / GAMMA
PA, T_AMB = 101325.0, 293.15
PSI, GAL, FT, RPM = 6894.757, 3.785411784e-3, 0.3048, math.pi / 30
CHOKE = (2 / (GAMMA + 1)) ** (GAMMA / (GAMMA - 1))          # 0.528
FLUX_STAR = math.sqrt(GAMMA / R_AIR) * (2 / (GAMMA + 1)) ** ((GAMMA + 1) / (2 * (GAMMA - 1)))


# ------------------------------------------------------------------ air supply
@dataclass
class Supply:
    p_gauge_psi: float = 225.0      # tank pressure at the start
    tanks: int = 1
    volume_gal: float = 15.0        # per tank
    n_poly: float = 1.3             # tank gas: 1 isothermal .. 1.4 adiabatic; ~1.2-1.3 over 30 s
    hose_ft: float = 25.0
    hose_id_mm: float = 6.35        # 1/4" shop hose
    friction: float = 0.02          # Darcy f
    k_fittings: float = 6.0         # QD couplers + plugs + tank valve, in hose velocity heads

    @property
    def volume(self):
        return self.tanks * self.volume_gal * GAL

    @property
    def area(self):
        return math.pi / 4 * (self.hose_id_mm * 1e-3) ** 2

    @property
    def flk(self):   # total resistance f L/D + K
        return self.friction * self.hose_ft * FT / (self.hose_id_mm * 1e-3) + self.k_fittings


def fanno(m):  # Darcy-based f L*/D for Mach m
    g = GAMMA
    return (1 - m * m) / (g * m * m) + (g + 1) / (2 * g) * math.log((g + 1) * m * m / (2 + (g - 1) * m * m))


def p_pstar(m):
    return math.sqrt((GAMMA + 1) / (2 + (GAMMA - 1) * m * m)) / m


def inv_fanno(val):  # subsonic Mach with fanno(M) = val
    lo, hi = 1e-4, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if fanno(mid) > val else (lo, mid)
    return 0.5 * (lo + hi)


def hose_table(sup: Supply, n=200):
    """Hose flow function g(r) = mdot sqrt(Tt) / (pt A_hose) against r = p_out / pt.

    Inlet: isentropic from the tank to Mach M1; then Fanno over flk; static exit pressure p_out.
    """
    flk = sup.flk
    m1max = inv_fanno(flk)                       # choked at the hose exit
    ms = np.linspace(1e-3, m1max, n)
    r, g = [], []
    for m1 in ms:
        rem = fanno(m1) - flk
        m2 = 1.0 if rem <= 0 else inv_fanno(rem)
        p1_pt = (1 + 0.5 * (GAMMA - 1) * m1 * m1) ** (-1 / K)
        r.append(p1_pt * p_pstar(m2) / p_pstar(m1))
        g.append(p1_pt * m1 * math.sqrt(GAMMA / R_AIR) * math.sqrt(1 + 0.5 * (GAMMA - 1) * m1 * m1))
    r, g = np.array(r), np.array(g)
    order = np.argsort(r)
    return r[order], g[order]          # r ascending; below r[0] the hose is choked (g = g[0])


# ------------------------------------------------------------------ nozzles
def nozzle_flux(p0, t0, pb):
    """mdot per unit throat area through a convergent(-divergent) nozzle."""
    r = pb / p0
    if r <= CHOKE:
        return FLUX_STAR * p0 / math.sqrt(t0)
    return p0 / math.sqrt(R_AIR * t0) * math.sqrt(2 * GAMMA / (GAMMA - 1) * (r ** (2 / GAMMA) - r ** ((GAMMA + 1) / GAMMA)))


def exit_pressure_ratio(eps):
    """Supersonic design exit p/p0 for area ratio eps = Ae/A*."""
    lo, hi = 1.0, 6.0
    for _ in range(60):
        m = 0.5 * (lo + hi)
        ar = (1 / m) * ((2 / (GAMMA + 1)) * (1 + 0.5 * (GAMMA - 1) * m * m)) ** ((GAMMA + 1) / (2 * (GAMMA - 1)))
        lo, hi = (m, hi) if ar < eps else (lo, m)
    m = 0.5 * (lo + hi)
    return (1 + 0.5 * (GAMMA - 1) * m * m) ** (-1 / K)


def jet_velocity(p0, t0, pb, at, eps, phi):
    """Momentum-equivalent jet speed leaving a nozzle of throat at, area ratio eps, into pb."""
    mdot = nozzle_flux(p0, t0, pb) * at
    if pb / p0 > CHOKE or eps <= 1.0001:
        if pb / p0 > CHOKE:
            return mdot, phi * math.sqrt(2 * CP * t0 * max(0.0, 1 - (pb / p0) ** K))
        pe = CHOKE * p0                       # convergent, choked: sonic + pressure thrust
    else:
        pe = exit_pressure_ratio(eps) * p0
    ve = phi * math.sqrt(2 * CP * t0 * (1 - (pe / p0) ** K))
    c = ve + (pe - pb) * at * eps / mdot      # under-expanded (+) / over-expanded (-)
    c_floor = 0.75 * phi * math.sqrt(2 * CP * t0 * max(0.0, 1 - (pb / p0) ** K))   # shock in the nozzle
    return mdot, max(c, c_floor)


# ------------------------------------------------------------------ blades
@dataclass
class Losses:
    phi: float = 0.94          # nozzle velocity coefficient
    psi: float = 0.85          # rotor blade relative-velocity coefficient (supersonic impulse, small)
    psi_guide: float = 0.85    # Curtis reversing vanes
    alpha: float = 18.0        # nozzle angle from the wheel plane, deg
    eta_misc: float = 0.92     # partial-admission sector ends, tip leakage, fanning
    carryover: float = 0.3     # Rateau: fraction of stage-1 leaving energy reaching stage 2
    cm_disk: float = 0.004     # disk friction + windage coefficient (both faces), P = cm rho w^3 r^5
    rho_case: float = 1.5      # cold exhaust in the casing, kg/m3
    p_bearing: float = 6.0     # W, bearings + seal
    psi_bucket: float = 0.85   # Pelton bucket relative-velocity coefficient
    deflect: float = 165.0     # Pelton bucket turning angle, deg (180 = full reversal)
    cm_pelton: float = 2.0     # Pelton windage multiplier on cm_disk (open buckets churn the casing air)


def row(cu, cx, u, psi):
    """Symmetric impulse row; returns work per kg and the leaving absolute (cu, cx)."""
    wu, wx = cu - u, cx
    w = math.hypot(wu, wx) * psi
    beta = math.atan2(wx, wu)
    wu2, wx2 = -w * math.cos(beta), w * math.sin(beta)
    cu2, cx2 = wu2 + u, wx2
    return u * (cu - cu2), cu2, cx2


def pelton_work(c, u, lo: Losses):
    """Pelton: jet tangential (in the wheel plane), bucket turns the relative flow by `deflect`."""
    w1 = c - u
    w2 = lo.psi_bucket * abs(w1)
    th = math.radians(180.0 - lo.deflect)
    cu2 = u - math.copysign(w2 * math.cos(th), w1)
    cs = w2 * math.sin(th)                    # sideways (axial) leaving component
    return u * (c - cu2), 0.5 * (cu2 * cu2 + cs * cs)


def stage_work(c, u, arch_rows, lo: Losses):
    a = math.radians(lo.alpha)
    cu, cx = c * math.cos(a), c * math.sin(a)
    w, cu, cx = row(cu, cx, u, lo.psi)
    if arch_rows == 2:                         # Curtis: reverse with a fixed vane, second rotor row
        cmag = math.hypot(cu, cx) * lo.psi_guide
        ang = math.atan2(cx, abs(cu))           # mirror the tangential component
        w2, cu, cx = row(cmag * math.cos(ang), cmag * math.sin(ang), u, lo.psi)
        w += w2
    return w, 0.5 * (cu * cu + cx * cx)


# ------------------------------------------------------------------ generators
@dataclass(frozen=True)
class Motor:
    name: str
    ke: float      # V per rpm
    kt: float      # N m per A
    rw: float      # ohm
    t0: float      # N m no-load torque
    imax: float    # A continuous
    rated_rpm: float
    j: float       # kg m2 armature (estimate)


MOTORS = {
    "pittman12": Motor("Pittman 14203S010 12 V", 0.00342, 0.0327, 0.37, 0.011, 4.5, 3000, 4e-6),
    "pittman24": Motor("Pittman 14203S009 24 V", 0.00685, 0.0654, 1.38, 0.011, 2.8, 2950, 4e-6),
    "baldor1hp": Motor("Baldor CDP3450 1 hp 90 V", 0.0333, 0.318, 0.425, 0.22, 9.7, 2500, 0.006),
    "baldor2hp": Motor("Baldor CDP3590 2 hp 180 V", 0.0715, 0.682, 0.494, 0.48, 10.0, 2500, 0.012),
}


def load_values():
    """Resistances the bank can make: series chains of up to 3 parallel groups of like resistors."""
    groups = set()
    for val, n in ((1.0, 6), (10.0, 4), (33.0, 2)):
        for k in range(1, n + 1):          # k in parallel
            groups.add((val / k, val, k))
    vals = set()
    gl = sorted(groups)
    for a in gl:
        vals.add(a[0])
        for b in gl:
            for c in [None] + gl:
                use = {}
                for gg in (a, b) + ((c,) if c else ()):
                    use[gg[1]] = use.get(gg[1], 0) + gg[2]
                if use.get(1.0, 0) <= 6 and use.get(10.0, 0) <= 4 and use.get(33.0, 0) <= 2:
                    vals.add(round(a[0] + b[0] + (c[0] if c else 0), 4))
    return np.array(sorted(vals))


LOADS = load_values()


# ------------------------------------------------------------------ design + run
@dataclass
class Design:
    arch: str = "single"         # single | curtis | rateau | pelton
    motor: str = "baldor2hp"
    d_mean: float = 0.10         # m, rotor mean diameter (both stages)
    gear: float = 0.15           # generator rpm / turbine rpm
    at1: float = 12e-6           # m2, total throat area of the (first-stage) nozzles
    eps1: float = 3.0            # first nozzles' exit/throat area ratio
    at2_ratio: float = 3.0       # rateau: second-stage throat area / first
    eps2: float = 1.3
    load: float = 15.0           # ohm
    blade_h: float = 0.008       # m
    disk_t: float = 0.006        # m, disk thickness (inertia)
    rho_disk: float = 1250.0     # printed plastic (PLA/PETG ~1.25; aluminium 2.7)
    eta_gear: float = 0.95
    n_stages: int = 2            # rateau


def plenum(sup, tab, pt, tt, d: Design):
    """Pressure ahead of the nozzles where hose flow = nozzle flow."""
    r_tab, g_tab = tab
    lo, hi = PA * 1.0001, pt * 0.9999
    for _ in range(32):
        p1 = 0.5 * (lo + hi)
        r = p1 / pt
        g = g_tab[0] if r <= r_tab[0] else np.interp(r, r_tab, g_tab)
        m_hose = g * pt * sup.area / math.sqrt(tt)
        m_noz = turbine_flow(p1, tt, d)
        lo, hi = (p1, hi) if m_noz < m_hose else (lo, p1)
    return 0.5 * (lo + hi)


def stage_pressures(p1, t1, d: Design):
    """Inlet/outlet pressure of each stage. Rateau: stage k has throat at1 * at2_ratio**(k-1);
    the mass flow is the one for which marching back from ambient gives the plenum pressure p1."""
    n = d.n_stages if d.arch == "rateau" else 1
    if n == 1:
        return [(p1, PA)]
    areas = [d.at1 * d.at2_ratio ** k for k in range(n)]

    def back(mdot):   # pressures p_n ... p_1 needed to pass mdot, from the last stage back
        ps = [PA]
        for a in reversed(areas):
            pout = ps[-1]
            lo, hi = pout, 50 * p1
            for _ in range(28):
                pin = 0.5 * (lo + hi)
                tk = t1 * (pin / p1) ** (0.6 * K)        # ~ work taken out upstream
                lo, hi = (pin, hi) if nozzle_flux(pin, tk, pout) * a < mdot else (lo, pin)
            ps.append(0.5 * (lo + hi))
        return ps[::-1]          # [p_1, p_2, ..., p_n, PA]

    m_choked = nozzle_flux(p1, t1, 0.0) * d.at1
    ps = back(m_choked)
    if ps[0] <= p1:                  # first nozzles choked: flow fixed by p1 alone
        ps[0] = p1
        return list(zip(ps[:-1], ps[1:]))
    lo, hi = 0.0, m_choked
    for _ in range(40):
        m = 0.5 * (lo + hi)
        lo, hi = (m, hi) if back(m)[0] < p1 else (lo, m)
    ps = back(0.5 * (lo + hi))
    ps[0] = p1
    return list(zip(ps[:-1], ps[1:]))


def turbine_flow(p1, t1, d):
    (pin, pout) = stage_pressures(p1, t1, d)[0]
    return nozzle_flux(p1, t1, pout) * d.at1


def turbine_torque(p1, t1, omega, d: Design, lo: Losses, stages=None):
    omega = max(omega, 1e-2)               # torque = power / omega stays finite at standstill
    u = omega * d.d_mean / 2
    rows = 2 if d.arch == "curtis" else 1
    stages = stages or stage_pressures(p1, t1, d)
    t0, ke, work, m = t1, 0.0, 0.0, None
    for k, (pin, pout) in enumerate(stages):
        a = d.at1 * d.at2_ratio ** k
        eps = d.eps1 if k == 0 else d.eps2
        mk, c = jet_velocity(pin, t0, pout, a, eps, lo.phi)
        m = m if m is not None else mk
        c = math.sqrt(c * c + 2 * lo.carryover * ke)
        w, ke = pelton_work(c, u, lo) if d.arch == "pelton" else stage_work(c, u, rows, lo)
        w *= lo.eta_misc
        work += w
        t0 -= w / CP
    n_disks = len(stages) * rows
    p_loss = n_disks * lo.cm_disk * (lo.cm_pelton if d.arch == "pelton" else 1.0) * lo.rho_case * omega ** 3 * (d.d_mean / 2 + d.blade_h) ** 5         + lo.p_bearing * min(1.0, omega / 100)
    power = m * work - p_loss
    return power / omega, m, power


def simulate(d: Design, sup: Supply = Supply(), lo: Losses = Losses(), t_end=30.0, dt=0.02, tab=None,
             record=False):
    mo = MOTORS[d.motor]
    tab = tab or hose_table(sup)
    p0 = sup.p_gauge_psi * PSI + PA
    pt, tt = p0, T_AMB
    v = sup.volume
    r_disk = d.d_mean / 2 + d.blade_h
    j = 0.5 * d.rho_disk * math.pi * r_disk ** 4 * d.disk_t * (d.n_stages if d.arch == "rateau" else (2 if d.arch == "curtis" else 1)) \
        + mo.j * d.gear ** 2
    omega = 0.0
    n = int(round(t_end / dt))
    p_load = np.zeros(n)
    hist = []
    rs = d.load + mo.rw
    # tabulate flow vs tank pressure once (flow does not depend on speed: choked nozzles)
    pgrid = np.linspace(PA * 1.02, p0, 24)
    m_grid, p1_grid, st_grid = [], [], []
    for pg in pgrid:
        tg = T_AMB * (pg / p0) ** ((sup.n_poly - 1) / sup.n_poly)
        p1 = plenum(sup, tab, pg, tg, d)
        st = stage_pressures(p1, tg, d)
        m_grid.append(nozzle_flux(p1, tg, st[0][1]) * d.at1)
        p1_grid.append(p1)
        st_grid.append([q for pair in st for q in pair])
    m_grid, p1_grid, st_grid = np.array(m_grid), np.array(p1_grid), np.array(st_grid)
    for i in range(n):
        tt = T_AMB * (pt / p0) ** ((sup.n_poly - 1) / sup.n_poly)
        p1 = float(np.interp(pt, pgrid, p1_grid))
        mdot = float(np.interp(pt, pgrid, m_grid))
        if pt < PA * 1.03:
            mdot, p1 = 0.0, PA
        if mdot > 0:
            flat = [float(np.interp(pt, pgrid, st_grid[:, c])) for c in range(st_grid.shape[1])]
            tq = turbine_torque(p1, tt, omega, d, lo, stages=list(zip(flat[0::2], flat[1::2])))[0]
        else:
            tq = 0.0
        w_gen = omega * d.gear
        emf = mo.ke * w_gen / RPM
        i_a = emf / rs
        t_gen = mo.kt * i_a + (mo.t0 if w_gen > 0.5 else 0.0)
        t_load_turb = t_gen * d.gear / d.eta_gear
        omega = max(0.0, omega + dt * (tq - t_load_turb) / j)
        p_load[i] = i_a * i_a * d.load
        # tank: m = pV/RT, polytropic p ~ rho^n  ->  dp = n p / m dm
        m_tank = pt * v / (R_AIR * tt)
        pt = max(PA, pt - dt * sup.n_poly * pt / m_tank * mdot)
        if record:
            hist.append((i * dt, pt, p1, mdot, omega / RPM, w_gen / RPM, i_a, p_load[i], tq * omega))
    k = int(round(1.0 / dt))
    peak = np.convolve(p_load, np.ones(k) / k, "valid").max()
    out = dict(avg=float(p_load.mean()), peak=float(peak), j=j)
    if record:
        out["hist"] = np.array(hist)
    return out


# ------------------------------------------------------------------ search
BOUNDS = {   # name: (lo, hi, log?)
    "d_mean": (0.04, 0.40, False),
    "gear": (0.03, 1.0, True),
    "at1": (3e-6, 40e-6, True),
    "eps1": (1.0, 6.0, False),
    "load": (1.0, 120.0, True),
    "at2_ratio": (1.2, 8.0, True),
    "eps2": (1.0, 3.0, False),
}


@dataclass
class Limits:
    u_max: float = 200.0          # m/s blade speed at the mean diameter
    rpm_max: float = 40000.0      # turbine shaft
    gen_rpm_max: float = 3000.0   # generator overspeed limit
    i_peak_factor: float = 1.5    # peak current / max continuous


def penalty(d: Design, res, lim: Limits, sup, lo, tab):
    """Feasibility from the speeds/currents actually reached (res from a record=True run)."""
    hist = res["hist"] if "hist" in res else simulate(d, sup, lo, tab=tab, record=True)["hist"]
    mo = MOTORS[d.motor]
    rpm = hist[:, 4].max()
    u = rpm * RPM * d.d_mean / 2
    bad = max(0, u / lim.u_max - 1) + max(0, rpm / lim.rpm_max - 1) + \
        max(0, hist[:, 5].max() / lim.gen_rpm_max - 1) + max(0, hist[:, 6].max() / (lim.i_peak_factor * mo.imax) - 1) + \
        max(0, hist[:, 6].mean() / mo.imax - 1)
    return bad


def vec_to_design(x, base: Design, names):
    kw = {}
    for v, nm in zip(x, names):
        a, b, lg = BOUNDS[nm]
        kw[nm] = math.exp(math.log(a) + v * (math.log(b) - math.log(a))) if lg else a + v * (b - a)
    return replace(base, **kw)


def search(base: Design, sup=Supply(), lo=Losses(), lim=Limits(), n_random=400, n_refine=300, seed=0,
           objective=lambda r: r["avg"], fixed=()):
    names = ["d_mean", "gear", "at1", "eps1", "load"] + (["at2_ratio", "eps2"] if base.arch == "rateau" else [])
    names = [nm for nm in names if nm not in fixed]
    rng = np.random.default_rng(seed)
    tab = hose_table(sup)

    def score(x):
        d = vec_to_design(np.clip(x, 0, 1), base, names)
        r = simulate(d, sup, lo, tab=tab, dt=0.05, record=True)
        pen = penalty(d, r, lim, sup, lo, tab)
        return objective(r) * (1 - 3 * pen) - 50 * pen, d, r

    best = None
    for _ in range(n_random):
        x = rng.random(len(names))
        s, d, r = score(x)
        if best is None or s > best[0]:
            best = (s, x, d, r)
    step = 0.15
    x = best[1]
    for it in range(n_refine):
        cand = np.clip(x + rng.normal(0, step, len(names)), 0, 1)
        s, d, r = score(cand)
        if s > best[0]:
            best = (s, cand, d, r)
            x = cand
        if it % 50 == 49:
            step *= 0.6
    return best


def snap_load(d: Design, sup=Supply(), lo=Losses(), lim=Limits()):
    """Replace the load with the nearest values the bank can make; keep the best feasible."""
    tab = hose_table(sup)
    best = None
    for r in LOADS[np.argsort(np.abs(np.log(LOADS / d.load)))[:6]]:
        dd = replace(d, load=float(r))
        res = simulate(dd, sup, lo, tab=tab, record=True)
        if penalty(dd, res, lim, sup, lo, tab) > 1e-3:
            continue
        if best is None or res["avg"] > best[1]["avg"]:
            best = (dd, res)
    return best
