"""Is PLA-CF (Bambu) good enough for the printed rotor on a 7.7 mm shaft? Copy of petg_check.py with PLA-CF properties.

Method: axisymmetric rotating disk of stepped thickness (hub / web / rim), plane stress, solved exactly
as a linear ODE (shooting).  Blades and shroud hang on the rim as a dead load; the shroud and blades
are solved as a ring on radial springs.  Operating points come from the 1-D blowdown model.
"""
import json, math
from dataclasses import replace
import numpy as np
from system_model import *
from system_model import jet_velocity, stage_work, stage_pressures
import make_full_cad as mf
from cascade_cfd import Blade, camber, thickness

# ---------------------------------------------------------------- material (FDM PETG, 100 % infill, typical)
RHO, E, NU, ALPHA_P = 1220.0, 3.7e9, 0.35, 4.0e-5   # Bambu PLA-CF TDS: 1.22 g/cm3, XY flex modulus 3.7 GPa
ALPHA_S = 1.2e-5                                  # steel shaft
UTS_XY = 38e6       # Bambu PLA-CF TDS V3, X-Y (rotor printed flat)
UTS_Z = 26e6        # Bambu PLA-CF TDS V3, Z
FATIGUE = 9e6       # ~25 % of UTS, brittle filled PLA (assumed)

# ---------------------------------------------------------------- geometry (mm -> m), from make_full_cad
r_root = (mf.R_MEAN - mf.H_BLADE / 2) * 1e-3
r_tip = (mf.R_MEAN + mf.H_BLADE / 2) * 1e-3
a_bore = 7.7 / 2 * 1e-3                       # print-ready: 7.7 mm shaft
SEG = [(a_bore, mf.HUB_R * 1e-3, mf.HUB_L * 1e-3),                       # hub
       (mf.HUB_R * 1e-3, r_root - mf.RIM * 1e-3, mf.WEB * 1e-3),          # web
       (r_root - mf.RIM * 1e-3, r_root, mf.CHORD * 1e-3)]                 # rim
b = Blade(chord_x=mf.CHORD * 1e-3, metal=mf.METAL, pitch=2 * math.pi * mf.R_MEAN * 1e-3 / mf.N_BLADES,
          t_edge=mf.T_EDGE * 1e-3, shape="const_area")
x, y, ang, s = camber(b, 401)
t = thickness(b, ang, s)
ds = np.hypot(np.diff(x), np.diff(y))
A_B = float(np.sum(0.5 * (t[1:] + t[:-1]) * ds))                          # blade section area
# second moment of the blade section about its weakest centroidal axis (thin curved strip)
xm, ym, tm = 0.5 * (x[1:] + x[:-1]), 0.5 * (y[1:] + y[:-1]), 0.5 * (t[1:] + t[:-1])
dA = tm * ds
cx, cy = np.sum(xm * dA) / A_B, np.sum(ym * dA) / A_B
angm = 0.5 * (ang[1:] + ang[:-1])
Ixx = np.sum((ym - cy) ** 2 * dA + ds * tm ** 3 / 12 * np.cos(angm) ** 2)
Iyy = np.sum((xm - cx) ** 2 * dA + ds * tm ** 3 / 12 * np.sin(angm) ** 2)
Ixy = np.sum((xm - cx) * (ym - cy) * dA)
I_min = 0.5 * (Ixx + Iyy) - math.hypot(0.5 * (Ixx - Iyy), Ixy)
c_far = float(np.max(np.hypot(x - cx, y - cy))) + 0.5 * b.t_edge          # conservative fibre distance
r_s0, r_s1, h_s = r_tip, r_tip + mf.SHROUD * 1e-3, mf.CHORD * 1e-3
A_S = (r_s1 - r_s0) * h_s
r_s = 0.5 * (r_s0 + r_s1)
L_B = r_tip - r_root
N = mf.N_BLADES


def disk(omega, dT=lambda r: 0.0, rim_load=0.0, bore_u=None):
    """Return r, sigma_r, sigma_theta, u.  rim_load = N per radian pulling on the rim's outer edge.
    bore_u: prescribed bore displacement (bonded to the shaft); otherwise sigma_r = 0 at the bore."""
    C = E / (1 - NU ** 2)

    def run(u0, y20):
        rs, out = [], []
        u, y2 = u0, y20
        for (r0, r1, h) in SEG:
            rr = np.linspace(r0, r1, 400)
            for i in range(len(rr) - 1):
                def f(r, u, y2):
                    sr = y2 / (h * r)
                    th = E * ALPHA_P * dT(r) / (1 - NU)
                    du = (sr + th) / C - NU * u / r
                    st = C * (u / r + NU * du) - th
                    return du, h * st - RHO * omega ** 2 * r ** 2 * h, sr, st
                r, hh = rr[i], rr[i + 1] - rr[i]
                k1 = f(r, u, y2); k2 = f(r + hh / 2, u + hh / 2 * k1[0], y2 + hh / 2 * k1[1])
                k3 = f(r + hh / 2, u + hh / 2 * k2[0], y2 + hh / 2 * k2[1]); k4 = f(r + hh, u + hh * k3[0], y2 + hh * k3[1])
                rs.append((r, k1[2], k1[3], u))
                u += hh / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]); y2 += hh / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        return np.array(rs), u, y2
    if bore_u is None:                                    # free bore: y2(a)=0, shoot on u(a)
        _, ua, ya = run(0.0, 0.0); _, ub, yb = run(1e-6, 0.0)
        u0 = (rim_load - ya) / (yb - ya) * 1e-6
        res, uR, _ = run(u0, 0.0)
    else:                                                 # bonded bore: u(a) fixed, shoot on y2(a)
        _, ua, ya = run(bore_u, 0.0); _, ub, yb = run(bore_u, 1.0)
        res, uR, _ = run(bore_u, (rim_load - ya) / (yb - ya))
    return res, uR


def rotor_stress(omega, dT=lambda r: 0.0, bore_u=None):
    """Couple disk + blades + shroud.  Returns dict of peak stresses (Pa)."""
    f_blade_own = RHO * A_B * omega ** 2 * (r_tip ** 2 - r_root ** 2) / 2      # N per blade at the root
    u_shroud_free = RHO * omega ** 2 * r_s ** 3 / E + ALPHA_P * dT(r_s) * r_s
    k_b = E * A_B / L_B
    T = 0.0                                                                     # extra blade tension from the shroud
    for _ in range(60):
        rim_load = N * (f_blade_own + T) / (2 * math.pi)
        res, u_rim = disk(omega, dT, rim_load, bore_u)
        stretch = (RHO * omega ** 2 * (r_tip ** 3 / 3 - r_root ** 2 * r_tip + 2 * r_root ** 3 / 3) / E
                   + ALPHA_P * dT(r_tip) * L_B + T * L_B / (E * A_B))
        q = N * T / (2 * math.pi * r_s)                                         # N/m pulling the shroud inward
        u_s = u_shroud_free - q * r_s ** 2 / (E * A_S)
        # compatibility u_s = u_rim + stretch -> update T
        mis = u_s - (u_rim + stretch)
        T += 0.5 * mis / (L_B / (E * A_B) + N * r_s / (2 * math.pi * E * A_S))
    sig_sh = E * (u_s / r_s - ALPHA_P * dT(r_s))
    r, sr, st, u = res.T
    return dict(bore_hoop=st[0], disk_max_hoop=st.max(), disk_max_radial=sr.max(),
                rim_hoop=st[-1], blade_root=(f_blade_own + max(T, 0)) / A_B, shroud=sig_sh, T_shroud=T)


# ---------------------------------------------------------------- operating points from the 1-D model
res = json.load(open("results_cfd_psi060.json"))["results"]
dd = [r for r in res if r["arch"] == "rateau3"][0]["snapped"]["design"]; dd.update(eps1=1.0, eps2=1.0)
D0 = Design(**dd); LO = Losses(phi=0.96, psi=0.72, psi_guide=0.72); SUP = Supply()
P0 = SUP.p_gauge_psi * PSI + PA


def stage_detail(i, h, d):
    """Jet speed, work, total temperature and blade (relative-total) temperature per stage at step i."""
    pt, p1, omega = h[i, 1], h[i, 2], h[i, 4] * RPM
    tt = T_AMB * (pt / P0) ** ((SUP.n_poly - 1) / SUP.n_poly)
    u = omega * d.d_mean / 2
    st = stage_pressures(p1, tt, d)
    t0, ke, out = tt, 0.0, []
    for k, (pin, pout) in enumerate(st):
        a = d.at1 * d.at2_ratio ** k
        m, c = jet_velocity(pin, t0, pout, a, d.eps1 if k == 0 else d.eps2, LO.phi)
        c = math.sqrt(c * c + 2 * LO.carryover * ke)
        w, ke = stage_work(c, u, 1, LO)
        w *= LO.eta_misc
        al = math.radians(LO.alpha)
        w1 = math.hypot(c * math.cos(al) - u, c * math.sin(al))
        t_blade = t0 - (c * c - w1 * w1) / (2 * CP)                          # relative total (recovery) temp
        out.append(dict(c=c, work=w, m=m, t0_in=t0, t_blade=t_blade, u=u, torque=m * w / max(omega, 1e-3)))
        t0 -= w / CP
    return out, tt


def run(load=None, gear=None):
    d = replace(D0, **({"load": load} if load else {}), **({"gear": gear} if gear else {}))
    o = simulate(d, SUP, LO, record=True)
    return d, o


rep = {"material": dict(rho=RHO, E=E, nu=NU, uts_xy=UTS_XY, uts_z=UTS_Z, fatigue=FATIGUE),
       "blade": dict(area_mm2=A_B * 1e6, I_min_mm4=I_min * 1e12, c_mm=c_far * 1e3)}
print(f"blade area {A_B*1e6:.2f} mm2  I_min {I_min*1e12:.3f} mm4  c {c_far*1e3:.2f} mm")
cases = {}
for tag, kw in [("8 ohm", dict(load=8.0)), ("10 ohm", dict(load=10.0)), ("12.5 ohm", dict(load=12.5)),
                ("open circuit (load lost)", dict(load=1e6)), ("belt broken", dict(gear=1e-4, load=1e6))]:
    d, o = run(**kw)
    h = o["hist"]
    i = int(np.argmax(h[:, 4]))
    rpm = h[i, 4]
    cases[tag] = dict(rpm=rpm, u_mean=rpm * RPM * d.d_mean / 2, u_tip=rpm * RPM * r_s1, avg=o["avg"])
    print(f"{tag:26s} max {rpm:7.0f} rpm  blade {rpm*RPM*d.d_mean/2:5.0f} m/s  shroud tip {rpm*RPM*r_s1:5.0f} m/s")

# temperatures over the 10-ohm run
d, o = run(load=10.0); h = o["hist"]
temps = []
for tm in (1.0, 5.0, 15.0, 29.9):
    i = int(np.argmin(abs(h[:, 0] - tm)))
    st, tt = stage_detail(i, h, d)
    temps.append(dict(t=tm, tank_C=tt - 273.15, **{f"rotor{k+1}_blade_C": s_["t_blade"] - 273.15 for k, s_ in enumerate(st)},
                      exhaust_C=st[-1]["t0_in"] - st[-1]["work"] / CP - 273.15))
for tp in temps:
    print({k: round(v, 1) for k, v in tp.items()})
rep["temperatures_10ohm"] = temps

# blade gas load at the hardest moment (peak torque per blade)
worst = None
for i in range(0, len(h), 10):
    st, _ = stage_detail(i, h, d)
    for k, s_ in enumerate(st):
        n_noz = [1, 2, 3][k]
        w_t = [2.354, 2.059, 2.400][k] / math.sin(math.radians(LO.alpha))      # jet width along the rim, mm
        blades_in_jet = n_noz * w_t / (2 * math.pi * mf.R_MEAN / N)
        F = s_["torque"] / (mf.R_MEAN * 1e-3) / blades_in_jet                  # tangential N per loaded blade
        if worst is None or F > worst[0]:
            worst = (F, k + 1, h[i, 0], blades_in_jet)
F, kst, tw, bij = worst
M_cant = F * L_B / 2                     # cantilever, uniform load (ignores the shroud): conservative
M_shroud = F * L_B / 12                  # ends held by rim and stiff shroud
sb_cant, sb_shr = M_cant * c_far / I_min, M_shroud * c_far / I_min
print(f"blade gas load: {F:.2f} N on each of {bij:.1f} blades (stage {kst}, t={tw:.1f}s) -> "
      f"bending {sb_shr/1e6:.1f} MPa (shrouded) .. {sb_cant/1e6:.1f} MPa (no shroud)")
rep["blade_gas"] = dict(F_N=F, stage=kst, bending_shrouded_MPa=sb_shr / 1e6, bending_cantilever_MPa=sb_cant / 1e6)
# blade first bending frequency (cantilever, conservative) vs nozzle passing
f1 = 1.875 ** 2 / (2 * math.pi) * math.sqrt(E * I_min / (RHO * A_B * L_B ** 4))
rep["blade_f1_cantilever_Hz"] = f1
print(f"blade 1st bending (cantilever, no shroud) {f1:.0f} Hz; nozzle passing at 11.8k rpm: "
      f"{11821/60:.0f} x 1/2/3 = up to {3*11821/60:.0f} Hz")

# spin stress at each case
rows = []
for tag, cdat in cases.items():
    om = cdat["rpm"] * RPM
    sres = rotor_stress(om)
    peak = max(sres["bore_hoop"], sres["disk_max_hoop"], sres["blade_root"], sres["shroud"])
    rows.append(dict(case=tag, rpm=cdat["rpm"], **{k: v / 1e6 for k, v in sres.items() if k != "T_shroud"},
                     peak_MPa=peak / 1e6, SF=UTS_XY / peak, burst_rpm=cdat["rpm"] * math.sqrt(UTS_XY / peak)))
    print(f"{tag:26s} {cdat['rpm']:7.0f} rpm | bore {sres['bore_hoop']/1e6:5.1f}  disk max {sres['disk_max_hoop']/1e6:5.1f}"
          f"  rim {sres['rim_hoop']/1e6:5.1f}  blade root {sres['blade_root']/1e6:5.1f}  shroud {sres['shroud']/1e6:5.1f} MPa"
          f" | SF {UTS_XY/peak:4.1f}  burst ~{cdat['rpm']*math.sqrt(UTS_XY/peak):6.0f} rpm")
rep["spin"] = rows

# cold: rim/blades colder than the hub (thin parts cool in seconds, the 7 mm hub takes minutes)
om = cases["10 ohm"]["rpm"] * RPM
coldest = min(min(tp[f"rotor{k}_blade_C"] for k in (1, 2, 3)) for tp in temps)
dT_rim = coldest - 20.0
grad = lambda r: dT_rim * min(1.0, max(0.0, (r - mf.HUB_R * 1e-3) / (r_root - mf.HUB_R * 1e-3)))
s_cold = rotor_stress(om, grad)
print(f"spin + rim {dT_rim:.0f} K colder than hub: bore {s_cold['bore_hoop']/1e6:.1f}  disk max {s_cold['disk_max_hoop']/1e6:.1f}"
      f"  rim {s_cold['rim_hoop']/1e6:.1f}  blade {s_cold['blade_root']/1e6:.1f}  shroud {s_cold['shroud']/1e6:.1f} MPa")
rep["spin_plus_cold_rim"] = {k: v / 1e6 for k, v in s_cold.items() if k != "T_shroud"} | dict(dT_rim=dT_rim)
# bonded to the steel shaft, whole rotor cold, stopped (after a run): differential shrink
dT_all = coldest - 20.0
s_bond = rotor_stress(0.0, lambda r: dT_all, bore_u=ALPHA_S * dT_all * a_bore)
gap_needed = (ALPHA_P - ALPHA_S) * abs(dT_all) * a_bore
print(f"rotor bonded to shaft, all {dT_all:.0f} K: bore hoop {s_bond['bore_hoop']/1e6:.1f} MPa;"
      f" a slip fit needs > {gap_needed*1e6:.0f} um radial clearance (CAD has 50 um)")
rep["bonded_cold_bore_MPa"] = s_bond["bore_hoop"] / 1e6
rep["shrink_um"] = gap_needed * 1e6
rep["cases"] = cases
json.dump(rep, open("placf_check.json", "w"), indent=1, default=float)
