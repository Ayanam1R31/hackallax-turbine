import json
from dataclasses import replace
from system_model import *
res = json.load(open("results_plastic.json"))["results"]
designs = {o["arch"]: Design(**o["snapped"]["design"]) for o in res if o.get("snapped")}
cases = {"baseline": (Supply(), Losses()),
         "blade psi 0.75": (Supply(), Losses(psi=0.75, psi_guide=0.75)),
         "nozzle phi 0.90": (Supply(), Losses(phi=0.90)),
         "eta_misc 0.85": (Supply(), Losses(eta_misc=0.85)),
         "windage x2": (Supply(), Losses(cm_disk=0.008)),
         "hose 6 ft": (Supply(hose_ft=6), Losses()),
         "hose 50 ft": (Supply(hose_ft=50), Losses()),
         "fittings K 12": (Supply(k_fittings=12), Losses()),
         "tank adiabatic": (Supply(n_poly=1.4), Losses()),
         "tank 200 psig": (Supply(p_gauge_psi=200), Losses()),
         "no carryover": (Supply(), Losses(carryover=0.0))}
print(f"{'case':18s}" + "".join(f"{a:>16s}" for a in designs))
for name, (s, l) in cases.items():
    row = []
    for a, d in designs.items():
        r = simulate(d, s, l, record=True)
        row.append(f"{r['avg']:7.0f}/{r['peak']:5.0f}  ")
    print(f"{name:18s}" + "".join(f"{x:>16s}" for x in row), flush=True)
