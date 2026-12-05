import time
from system_model import *
for arch, n in (("single",1),("curtis",1),("rateau",2),("rateau",3)):
    d = Design(arch=arch, n_stages=n, d_mean=0.12, gear=0.12, at1=10e-6, eps1=2.5, at2_ratio=2.5, eps2=1.3, load=20)
    t=time.time(); r = simulate(d, record=True); h=r["hist"]
    print(arch, n, f"{time.time()-t:.2f}s avg {r['avg']:.0f} peak {r['peak']:.0f} rpm {h[:,4].max():.0f} mdot0 {h[0,3]*1e3:.1f}")
    print("  stages at start:", [(round(a/PSI-14.7,1), round(b/PSI-14.7,1)) for a,b in stage_pressures(h[0,2], T_AMB, d)])
