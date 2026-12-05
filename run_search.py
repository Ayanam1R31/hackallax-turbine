"""Search architectures x generators under one set of limits; writes results_<tag>.json.
usage: run_search.py TAG '{limits}' '{supply}' [motors,comma] [archs,comma] ['{losses}']"""
import json, sys, time
from dataclasses import asdict
from multiprocessing import Pool
from system_model import *

ARCHS = {"single": dict(arch="single"), "curtis": dict(arch="curtis"),
         "rateau2": dict(arch="rateau", n_stages=2), "rateau3": dict(arch="rateau", n_stages=3),
         "pelton": dict(arch="pelton")}

def job(args):
    arch, motor, lim_kw, sup_kw, lo_kw = args
    lim, sup, lo = Limits(**lim_kw), Supply(**sup_kw), Losses(**lo_kw)
    s, x, d, r = search(Design(motor=motor, **ARCHS[arch]), sup=sup, lo=lo, lim=lim, n_random=500, n_refine=400)
    snapped = snap_load(d, sup, lo=lo, lim=lim)
    out = dict(arch=arch, motor=motor, continuous=dict(design=asdict(d), avg=r["avg"], peak=r["peak"]))
    if snapped:
        dd, rr = snapped
        h = rr["hist"]
        out["snapped"] = dict(design=asdict(dd), avg=rr["avg"], peak=rr["peak"],
                              max_turbine_rpm=float(h[:,4].max()), max_gen_rpm=float(h[:,5].max()),
                              max_current=float(h[:,6].max()), mean_current=float(h[:,6].mean()),
                              u_mean=float(h[:,4].max()*RPM*dd.d_mean/2), mdot0=float(h[0,3]),
                              p1_start_psig=float((h[0,2]-PA)/PSI), tank_end_psig=float((h[-1,1]-PA)/PSI),
                              shaft_avg=float(h[:,8].mean()))
    return out

if __name__ == "__main__":
    tag = sys.argv[1]
    lim_kw = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    sup_kw = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    motors = sys.argv[4].split(",") if len(sys.argv) > 4 else ["baldor1hp", "baldor2hp"]
    archs = sys.argv[5].split(",") if len(sys.argv) > 5 else list(ARCHS)
    lo_kw = json.loads(sys.argv[6]) if len(sys.argv) > 6 else {}
    jobs = [(a, m, lim_kw, sup_kw, lo_kw) for a in archs for m in motors]
    t = time.time()
    with Pool(min(len(jobs), 14)) as p:
        res = p.map(job, jobs)
    json.dump(dict(limits=lim_kw, supply=sup_kw, losses=lo_kw, results=res), open(f"results_{tag}.json", "w"), indent=1)
    for o in res:
        sn = o.get("snapped")
        print(f"{o['arch']:8s} {o['motor']:10s} cont {o['continuous']['avg']:6.0f} W | " +
              (f"R {sn['design']['load']:6.2f}  avg {sn['avg']:6.0f}  peak {sn['peak']:6.0f}  "
               f"D {sn['design']['d_mean']*1e3:4.0f} mm  {sn['max_turbine_rpm']:6.0f} rpm  U {sn['u_mean']:4.0f}  gear 1:{1/sn['design']['gear']:4.1f}  "
               f"At {sn['design']['at1']*1e6:4.1f} mm2  eps {sn['design']['eps1']:4.2f}  "
               f"p1 {sn['p1_start_psig']:4.0f} psig  end tank {sn['tank_end_psig']:4.0f}  I {sn['max_current']:4.1f}/{sn['mean_current']:4.1f}"
               if sn else "no feasible snap"), flush=True)
    print("time", time.time() - t)
