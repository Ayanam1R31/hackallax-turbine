"""Shock check: per-stage nozzle pressure ratio, jet Mach and blade relative inflow Mach over the 30 s run,
plus the Mach field of the built blade's CFD case (T_m30_N100). -> cad_full/views/8_blade_cfd.png"""
import json, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pyvista as pv
from system_model import *
from system_model import jet_velocity, stage_work, stage_pressures

res = json.load(open("results_cfd_psi060.json"))["results"]
dd = [r for r in res if r["arch"] == "rateau3"][0]["snapped"]["design"]; dd.update(eps1=1.0, eps2=1.0)
d = Design(**dd); LO = Losses(phi=0.96, psi=0.72, psi_guide=0.72); SUP = Supply()
P0 = SUP.p_gauge_psi * PSI + PA
o = simulate(d, SUP, LO, record=True); h = o["hist"]

def mach_from_ratio(pr):          # fully expanded Mach for p0/p
    return math.sqrt(2 / (GAMMA - 1) * (pr ** K - 1))

rows = []
for tm in (0.5, 5, 10, 15, 20, 25, 29.9):
    i = int(np.argmin(abs(h[:, 0] - tm)))
    pt, p1, omega = h[i, 1], h[i, 2], h[i, 4] * RPM
    tt = T_AMB * (pt / P0) ** ((SUP.n_poly - 1) / SUP.n_poly)
    u = omega * d.d_mean / 2
    t0, ke = tt, 0.0
    for k, (pin, pout) in enumerate(stage_pressures(p1, tt, d)):
        a_t = d.at1 * d.at2_ratio ** k
        m, c = jet_velocity(pin, t0, pout, a_t, 1.0, LO.phi)
        c = math.sqrt(c * c + 2 * LO.carryover * ke)
        T = t0 - c * c / (2 * CP); a = math.sqrt(GAMMA * R_AIR * T)
        al = math.radians(LO.alpha)
        w1 = math.hypot(c * math.cos(al) - u, c * math.sin(al))
        rows.append(dict(t=tm, stage=k + 1, pr=pin / pout, choked=pin / pout > 1 / CHOKE,
                         M_jet_ideal=mach_from_ratio(pin / pout), M_jet=c / a, M_rel=w1 / a, u=u, c=c, w1=w1))
        w, ke = stage_work(c, u, 1, LO); t0 -= w * LO.eta_misc / CP
for r in rows:
    print(f"t {r['t']:5.1f}  stage {r['stage']}  p_in/p_out {r['pr']:.2f} {'CHOKED' if r['choked'] else 'subsonic'}"
          f"  jet M {r['M_jet']:.2f} (ideal {r['M_jet_ideal']:.2f})  blade inflow M_rel {r['M_rel']:.2f}  c {r['c']:.0f} u {r['u']:.0f} w1 {r['w1']:.0f}")

# ---- CFD field of the built blade
cases = {"T_m30_N100": "Built rotor blade: 30°, 100 blades (ψ 0.72)", "T_m40_p5_ref": "40° blade, 5 mm pitch (ψ 0.72)"}
fig, axs = plt.subplots(2, 2, figsize=(15, 10.5), gridspec_kw=dict(height_ratios=[1, 1]))
summary = {}
for col, (case, title) in enumerate(cases.items()):
    g = pv.read(f"cfd/{case}/VTK/" + [f for f in __import__('os').listdir(f"cfd/{case}/VTK") if f.endswith(".vtm") and "series" not in f][0])
    mesh = g["internal"] if "internal" in g.keys() else g[0]
    mesh = mesh.cell_data_to_point_data() if "U" not in mesh.point_data else mesh
    U = mesh.point_data["U"]; T = mesh.point_data["T"]; p = mesh.point_data["p"]
    M = np.linalg.norm(U[:, :2], axis=1) / np.sqrt(GAMMA * R_AIR * T)
    pts = mesh.points
    sl = pts[:, 2] < pts[:, 2].min() + 1e-9                 # one face of the 2D slab
    x, y = pts[sl, 0] * 1e3, pts[sl, 1] * 1e3
    import matplotlib.tri as mtri
    tri = mtri.Triangulation(x, y)
    # mask triangles spanning the blade (long edges)
    xy = np.c_[x, y][tri.triangles]
    edge = np.max(np.linalg.norm(xy - np.roll(xy, 1, axis=1), axis=2), axis=1)
    tri.set_mask(edge > 0.35)
    summary[case] = dict(M_max=float(M.max()), M_p99=float(np.percentile(M, 99.5)), p_min=float(p.min()), p_max=float(p.max()))
    ax = axs[0, col]
    pitch = json.load(open(f"cfd/{case}/design.json"))["blade"]["pitch"] * 1e3
    for sh in (-pitch, 0, pitch):
        cs = ax.tricontourf(mtri.Triangulation(x, y + sh, tri.triangles, mask=tri.mask), M[sl], levels=np.linspace(0, 1.2, 25), cmap="turbo", extend="max")
    ax.tricontour(mtri.Triangulation(x, y, tri.triangles, mask=tri.mask), M[sl], levels=[1.0], colors="white", linewidths=1.5)
    ax.set_aspect("equal"); ax.set_title(f"{title}\nrelative Mach number (max {M.max():.2f}; white line would mark Mach 1)", fontsize=11)
    ax.set_xlabel("axial, mm"); ax.set_ylabel("along the rim, mm")
    fig.colorbar(cs, ax=ax, shrink=0.8, label="Mach (rotor frame)")
    ax = axs[1, col]
    for sh in (-pitch, 0, pitch):
        cp_ = ax.tricontourf(mtri.Triangulation(x, y + sh, tri.triangles, mask=tri.mask), p[sl] / 1e3, levels=30, cmap="viridis")
    ax.set_aspect("equal"); ax.set_title("static pressure, kPa (smooth: no pressure jumps = no shocks)", fontsize=11)
    ax.set_xlabel("axial, mm"); fig.colorbar(cp_, ax=ax, shrink=0.8, label="kPa")
fig.suptitle("Blade-passage CFD (2D cascade, rhoPimpleFoam, k-ω SST, rotor frame, one condition: design inflow Mach 0.47, reached about 0.35-0.40)", fontsize=14, fontweight="bold")
fig.tight_layout(); fig.savefig("cad_full/views/8_blade_cfd.png", dpi=110)
print(json.dumps(summary, indent=1))
json.dump(dict(stages=rows, cfd=summary), open("mach_check.json", "w"), indent=1, default=float)
