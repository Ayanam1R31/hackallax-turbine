"""Best Pelton (plastic and aluminium wheel) vs the 3-stage design, same losses and limits."""
import json, sys
from dataclasses import asdict
from multiprocessing import Pool
from system_model import *

RPM_MAX = 20000.0   # 6001-2RS bearings ~19k rpm grease limit; belts
CASES = {  # tag: (arch kwargs, u_max, losses)
    "pelton_plastic_b85": (dict(arch="pelton"), 90, dict(phi=0.96, psi_bucket=0.85)),
    "pelton_plastic_b70": (dict(arch="pelton"), 90, dict(phi=0.96, psi_bucket=0.70)),
    "pelton_alu_b85":     (dict(arch="pelton"), 200, dict(phi=0.96, psi_bucket=0.85)),
    "pelton_alu_b70":     (dict(arch="pelton"), 200, dict(phi=0.96, psi_bucket=0.70)),
    "rateau3_alu_p72":    (dict(arch="rateau", n_stages=3), 200, dict(phi=0.96, psi=0.72, psi_guide=0.72)),
    "rateau3_alu2700_p72": (dict(arch="rateau", n_stages=3, rho_disk=2700.0, disk_t=0.004), 200, dict(phi=0.96, psi=0.72, psi_guide=0.72)),
    "rateau3_alu2700_152": (dict(arch="rateau", n_stages=3, rho_disk=2700.0, disk_t=0.004), 90, dict(phi=0.96, psi=0.72, psi_guide=0.72)),
}

def job(tag):
    kw, umax, lo_kw = CASES[tag]
    lim, lo, sup = Limits(u_max=umax, rpm_max=RPM_MAX), Losses(**lo_kw), Supply()
    s, x, d, r = search(Design(motor="baldor2hp", **kw), sup=sup, lo=lo, lim=lim, n_random=500, n_refine=400)
    sn = snap_load(d, sup, lo=lo, lim=lim)
    dd, rr = sn if sn else (d, r)
    h = simulate(dd, sup, lo, record=True)["hist"]
    return tag, dict(design=asdict(dd), avg=rr["avg"], peak=rr["peak"], rpm=float(h[:, 4].max()),
                     u=float(h[:, 4].max() * RPM * dd.d_mean / 2), gen_rpm=float(h[:, 5].max()),
                     imax=float(h[:, 6].max()), mdot0=float(h[0, 3]), p1_start_psig=float((h[0, 2] - PA) / PSI))

if __name__ == "__main__":
    with Pool(len(CASES)) as p:
        res = dict(p.map(job, [c for c in CASES if len(sys.argv) < 3 or c in sys.argv[2].split(',')]))
    json.dump(res, open(f"results_pelton{sys.argv[1] if len(sys.argv) > 1 else ''}.json", "w"), indent=1)
    for t, o in res.items():
        d = o["design"]
        print(f"{t:20s} avg {o['avg']:5.0f} peak {o['peak']:5.0f}  D {d['d_mean']*1e3:4.0f} mm  {o['rpm']:6.0f} rpm  U {o['u']:4.0f}"
              f"  gear 1:{1/d['gear']:4.1f}  At {d['at1']*1e6:5.2f} mm2  eps {d['eps1']:4.2f}  R {d['load']:5.2f}  p1 {o['p1_start_psig']:4.0f}")
