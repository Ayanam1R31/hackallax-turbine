import glob, json, sys, numpy as np, pyvista as pv
case = sys.argv[1]
m = pv.read(sorted(glob.glob(case + "/VTK/*/internal.vtu") + glob.glob(case + "/VTK/*internal*.vtu"))[-1])
print(m.cell_data.keys(), m.bounds)
g = json.load(open(case + "/design.json"))["geo"]
for x in np.linspace(m.bounds[0] + 1e-5, g["x_e"] + 0.003, 9):
    s = m.slice(normal=(1, 0, 0), origin=(x, 0, 0)).compute_cell_sizes(length=False, volume=False)
    A = s.cell_data["Area"] * 72
    md = np.sum(s.cell_data["rho"] * s.cell_data["U"][:, 0] * A)
    c = s.cell_centers().points; r = np.hypot(c[:,1], c[:,2])
    Ma = np.linalg.norm(s.cell_data["U"], axis=1) / np.sqrt(1.4 * 287 * s.cell_data["T"])
    print(f"x {x*1e3:6.2f} mm  mdot {md*1e3:7.3f} g/s  max Mach {Ma.max():4.2f}  p_axis {s.cell_data['p'][np.argmin(r)]/1e3:7.1f} kPa  rmax {r.max()*1e3:.2f}")
