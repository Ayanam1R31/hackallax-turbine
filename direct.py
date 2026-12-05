from system_model import *
for arch, kw in (("single", {}), ("curtis", {})):
    for motor in ("baldor2hp", "baldor1hp", "pittman12"):
        s, x, d, r = search(Design(arch=arch, motor=motor, gear=1.0), lim=Limits(u_max=90), fixed=("gear",), n_random=300, n_refine=300)
        print(arch, motor, f"avg {r['avg']:.0f} peak {r['peak']:.0f} D {d.d_mean*1e3:.0f} mm R {d.load:.1f} pen {penalty(d, r, Limits(u_max=90), Supply(), Losses(), hose_table(Supply())):.2f}", flush=True)
