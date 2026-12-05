import math, time
from system_model import *
sup = Supply()
tab = hose_table(sup)
print("flk", sup.flk, "hose choked r<", tab[0][0], "g", tab[1][0])
p0 = sup.p_gauge_psi*PSI+PA
print("tank air kg", p0*sup.volume/(R_AIR*T_AMB))
for at in (5e-6, 10e-6, 20e-6, 40e-6):
    d = Design(at1=at)
    p1 = plenum(sup, tab, p0, T_AMB, d)
    print(f"At {at*1e6:4.0f} mm2: p1 {(p1-PA)/PSI:6.1f} psig  mdot {turbine_flow(p1,T_AMB,d)*1e3:5.1f} g/s")
t=time.time()
r = simulate(Design(), sup, record=True)
print(time.time()-t, r["avg"], r["peak"])
h=r["hist"]
for row_ in h[::150]: print(" ".join(f"{v:9.3g}" for v in row_))
print("LOADS", len(LOADS), LOADS[:10], LOADS[-5:])
