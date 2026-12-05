"""Relative inflow to each blade row of the best designs, at the start and the middle of the run."""
import json, math
from system_model import *
res = json.load(open("results_plastic.json"))["results"]
lo = Losses()
out = {}
for o in res:
    if not o.get("snapped"): continue
    d = Design(**o["snapped"]["design"]); h = simulate(d, record=True)["hist"]
    for t_s in (3.0, 15.0):
        i = int(t_s / 0.02); pt, p1, rpm = h[i,1], h[i,2], h[i,4]
        tt = T_AMB * (pt/(225*PSI+PA)) ** (0.3/1.3)
        u = rpm*RPM*d.d_mean/2
        stages = stage_pressures(p1, tt, d); t0 = tt; ke = 0
        for k,(pin,pout) in enumerate(stages):
            a_t = d.at1*d.at2_ratio**k; eps = d.eps1 if k==0 else d.eps2
            m, c = jet_velocity(pin, t0, pout, a_t, eps, lo.phi)
            c = math.sqrt(c*c + 2*lo.carryover*ke)
            a = math.radians(lo.alpha); cu, cx = c*math.cos(a), c*math.sin(a)
            rows = 2 if d.arch=="curtis" else 1
            for r_ in range(rows):
                ts = t0 - (cu*cu+cx*cx)/(2*CP)
                wu, wx = cu-u, cx; w = math.hypot(wu,wx)
                key = f"{o['arch']}_t{int(t_s)}_s{k+1}r{r_+1}"
                out[key] = dict(w=w, beta=math.degrees(math.atan2(wx,wu)), T=ts, p=pout, M=w/math.sqrt(1.4*287*ts), U=u, c=math.hypot(cu,cx))
                print(f"{key:22s} c {math.hypot(cu,cx):5.0f} U {u:4.0f} w {w:5.0f} beta {out[key]['beta']:5.1f} T {ts:5.0f} M_rel {out[key]['M']:4.2f} p {pout/1e3:6.1f} kPa")
                wn, cu2, cx2 = row(cu, cx, u, lo.psi)
                if r_==0 and rows==2:
                    cm = math.hypot(cu2,cx2)*lo.psi_guide; ang=math.atan2(cx2,abs(cu2))
                    print(f"{'  guide vane in':22s} c {math.hypot(cu2,cx2):5.0f} angle {math.degrees(ang):5.1f} M {math.hypot(cu2,cx2)/math.sqrt(1.4*287*(t0-(cu2**2+cx2**2)/2/CP)):4.2f}")
                    cu, cx = cm*math.cos(ang), cm*math.sin(ang)
                else:
                    cu, cx = cu2, cx2
            w_, ke = stage_work(c, u, rows, lo); t0 -= w_*lo.eta_misc/CP
json.dump(out, open("design_points.json","w"), indent=1)
