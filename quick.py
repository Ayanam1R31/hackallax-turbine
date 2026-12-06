import sys, re, time; sys.path.insert(0, "."); from pathlib import Path; sys.path.insert(0, str(Path.home() / "CFDAI"))
from pathlib import Path
from cascade_cfd import *
from cfdai.foam.env import FoamEnv
case = Path("cfd/cascade_test").resolve()
def last(case):
    log = (case/"log.rhoPimpleFoam").read_text()
    its = re.findall(r"^Time = (\d+)", log, re.M)
    return its[-1] if its else None, "FOAM exiting" in log or "stack trace" in log
variant = sys.argv[1]
write_case(Blade(), Inflow(), case, end_time=int(sys.argv[2]) if len(sys.argv)>2 else 300)
fs = (case/"system/fvSolution"); s = fs.read_text()
if "co01" in variant: s = s.replace("maxCo 0.5", "maxCo 0.1")
if "damp" in variant: s = s.replace("rDeltaTDampingCoeff 0.5", "rDeltaTDampingCoeff 0.1").replace("rDeltaTSmoothingCoeff 0.05","rDeltaTSmoothingCoeff 0.02")
if "outer" in variant: s = s.replace("nOuterCorrectors 1", "nOuterCorrectors 2").replace('relaxationFactors { equations { ".*" 1; } }', 'relaxationFactors { fields { p 0.3; rho 1; } equations { U 0.7; h 0.7; ".*" 0.7; } }')
fs.write_text(s)
if "fixin" in variant:
    for f in ("U","p","T"):
        t = (case/"0"/f).read_text()
        d = {"U":"type fixedValue; value uniform (152.261 380.679 0);","p":"type fixedValue; value uniform 101325;","T":"type fixedValue; value uniform 166;"}[f]
        t = re.sub(r"inlet \{[^}]*\}", "inlet { "+d+" }", t); (case/"0"/f).write_text(t)
if "lam" in variant:
    (case/"constant/turbulenceProperties").write_text(HEAD.format(cls="dictionary", obj="turbulenceProperties")+"simulationType laminar;\n")
t=time.time(); rc,_ = run(case, FoamEnv()); print(variant, "rc", rc, "last it", last(case), round(time.time()-t), "s", evaluate(case) and {k: v for k, v in evaluate(case).items() if k in ("psi_eff","psi_ke","exit_angle","mass_imbalance")})
