"""Nozzle matrix: area ratio x plenum pressure; writes nozzle_results.json."""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(Path.home()/"CFDAI"))
from nozzle_cfd import Nozzle, write_case, run, evaluate
from cfdai.foam.env import FoamEnv
ROOT = Path(__file__).parent / "cfd"
CASES = {f"N_eps{e}_p{p}": Nozzle(name=f"N_eps{e}_p{p}", eps=e, p0_psig=p) for e in (1.0, 1.5, 2.0, 2.7) for p in (150, 100, 60)}
if __name__ == "__main__":
    names = sys.argv[2:] or list(CASES); workers = int(sys.argv[1])
    env = FoamEnv()
    def go(name):
        case = ROOT / name
        write_case(CASES[name], case, end_time=16000)
        t = time.time(); rc, _ = run(case, env, timeout=8 * 3600)
        try: r = evaluate(case) or {}
        except Exception as e: r = dict(error=str(e))
        r.update(rc=rc, minutes=(time.time() - t) / 60)
        print(name, json.dumps(r), flush=True); return name, r
    with ThreadPoolExecutor(workers) as ex:
        res = dict(ex.map(go, names))
    json.dump(res, open("nozzle_results.json", "w"), indent=1)
