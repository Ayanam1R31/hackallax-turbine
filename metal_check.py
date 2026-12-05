import sys, json
from multiprocessing import Pool
from system_model import *
def job(a):
    arch, ns, umax, gmin = a
    base = Design(arch=arch, n_stages=ns, motor="baldor2hp", rho_disk=2700.0)
    lim = Limits(u_max=umax)
    s, x, d, r = search(base, lim=lim, n_random=250 if arch=="rateau" else 500, n_refine=200 if arch=="rateau" else 400)
    h = simulate(d, record=True)["hist"]
    return f"{arch}{ns if arch=='rateau' else ''} U<={umax}: avg {r['avg']:.0f} W peak {r['peak']:.0f} W  D {d.d_mean*1e3:.0f} mm  {h[:,4].max():.0f} rpm  gear 1:{1/d.gear:.1f}"
if __name__ == "__main__":
    jobs = [(a, n, u, 0) for u in (150, 200) for a, n in (("single",1),("curtis",1),("rateau",2),("rateau",3))]
    with Pool(8) as p:
        for line in p.map(job, jobs): print(line, flush=True)
