"""Write and run the blade-cascade matrix in parallel (one core each); writes cascade_results.json."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path.home()/"CFDAI"))
from cascade_cfd import Blade, Inflow, write_case, run, evaluate
from cfdai.foam.env import FoamEnv
ROOT = Path(__file__).parent / "cfd"
CASES = {
 "A_single_row1_M1.6":   (Blade(metal=22, pitch=0.006), Inflow(w=410, beta=21.8, T=166, p=101325)),
 "A_metal25":            (Blade(metal=25, pitch=0.006), Inflow(w=410, beta=21.8, T=166, p=101325)),
 "A_pitch7":             (Blade(metal=22, pitch=0.007), Inflow(w=410, beta=21.8, T=166, p=101325)),
 "B_rateau3_stage_M0.66":(Blade(metal=25), Inflow(w=208, beta=25.6, T=245, p=403400)),
 "C_rateau2_stage2_M1.24":(Blade(metal=22), Inflow(w=330, beta=22.7, T=175, p=101325)),
 "D_curtis_row2_sym22":  (Blade(metal=22), Inflow(w=156, beta=45.0, T=262, p=101325)),
 "D_curtis_row2_sym40":  (Blade(metal=40, t_max=0.0015), Inflow(w=156, beta=45.0, T=262, p=101325)),
 "B_stage3_M0.47":        (Blade(metal=28, pitch=0.006), Inflow(w=136, beta=29.7, T=208, p=101325)),
 "B_pitch8":              (Blade(metal=25, pitch=0.008), Inflow(w=208, beta=25.6, T=245, p=403400)),
 "G_curtis_guide_M0.84": (Blade(metal=29), Inflow(w=268, beta=28.9, T=257, p=101325)),
 "S3_pitch4":    (Blade(metal=28, pitch=0.004), Inflow(w=136, beta=29.7, T=208, p=101325)),
 "S3_m35_p45":   (Blade(metal=35, pitch=0.0045, t_max=0.0015), Inflow(w=136, beta=29.7, T=208, p=101325)),
 "S3_m40_p5":    (Blade(metal=40, pitch=0.005, t_max=0.0015), Inflow(w=136, beta=29.7, T=208, p=101325)),
 "FINAL_m30_N100": (Blade(metal=30, pitch=0.00479, t_edge=0.0008), Inflow(w=136, beta=29.7, T=208, p=101325)),
 "T_m40_p5_ref":  (Blade(metal=40, t_max=0.0015), Inflow(w=156, beta=45.0, T=262, p=101325)),
 "T_m30_N100":    (Blade(metal=30, pitch=0.00479, t_edge=0.0008), Inflow(w=136, beta=29.7, T=208, p=101325)),
 "T_m28_p6_ref":  (Blade(metal=28, pitch=0.006), Inflow(w=136, beta=29.7, T=208, p=101325)),
}
TOTAL_INLET = lambda name: name.startswith("T_")
if __name__ == "__main__":
    names = sys.argv[1:] or list(CASES)
    env = FoamEnv()
    def go(name):
        b, inf = CASES[name]; b.name = name
        case = ROOT / name
        info = write_case(b, inf, case, inlet="total" if TOTAL_INLET(name) else "velocity")
        t = time.time(); rc, out = run(case, env, timeout=10 * 3600)
        r = evaluate(case) or {}
        r.update(rc=rc, minutes=(time.time() - t) / 60, **info)
        print(name, json.dumps(r), flush=True)
        return name, r
    with ThreadPoolExecutor(len(names)) as ex:
        res = dict(ex.map(go, names))
    old = json.load(open("cascade_results.json")) if Path("cascade_results.json").exists() else {}
    old.update(res); json.dump(old, open("cascade_results.json", "w"), indent=1)
