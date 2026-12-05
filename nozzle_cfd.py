"""One turbine nozzle (conical de Laval) blowing into still air: 2D axisymmetric wedge,
rhoPimpleFoam (transonic, local time stepping), k-omega SST with wall functions.

Measures the two numbers the 1-D model uses for a nozzle:
    Cd  = mdot / ideal choked mdot through the throat
    phi = F / (mdot * c_is)   with F = integral of (rho u^2 + p - pa) over the jet just past the
          exit (the momentum the blades receive) and c_is the isentropic speed from p0 to pa.

Geometry (m): plenum radius 3 r_t, 30 deg convergent cone, throat rounded by a short straight,
conical divergence of `half_angle` to r_e = r_t sqrt(eps); a 0.4 mm lip; still air around.
"""
from __future__ import annotations

import json
import math
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cascade_cfd import HEAD, fdict  # noqa: E402

PA, T_AMB, CP, GAMMA, R_AIR = 101325.0, 293.15, 1005.0, 1.4, 287.0
PSI = 6894.757
WEDGE = 5.0
RAMP = 1500      # iterations to raise the plenum pressure from ambient


@dataclass
class Nozzle:
    name: str = "n0"
    r_t: float = 0.0010
    eps: float = 2.0
    half_angle: float = 10.0
    p0_psig: float = 100.0
    t0: float = 293.15
    lip: float = 0.0004
    h: float = 3.5e-5          # cell size at the throat / in the jet


def wall_points(n: Nozzle):
    r_in, r_t = 3 * n.r_t, n.r_t
    r_e = r_t * math.sqrt(n.eps)
    l_conv = (r_in - r_t) / math.tan(math.radians(30))
    l_thr = 0.3 * r_t
    l_div = max((r_e - r_t) / math.tan(math.radians(n.half_angle)), 1e-6)
    x = [-l_conv - 2 * r_t, -l_conv, 0.0, l_thr, l_thr + l_div]
    r = [r_in, r_in, r_t, r_t, r_e]
    return np.array(x), np.array(r)


def block_mesh(n: Nozzle) -> str:
    xw, rw = wall_points(n)
    x_in, x_e = xw[0], xw[-1]
    r_e, r_lip = rw[-1], rw[-1] + n.lip
    R = max(6 * r_e, 5e-3)
    x_back = x_e - min(2.5 * r_e, x_e - xw[2] - 1e-5) if x_e - xw[2] > 2e-4 else x_e - 0.3 * r_e
    x_out = x_e + 14 * r_e
    a = math.radians(WEDGE / 2)
    verts = []

    def v(x, r):
        verts.append((x, r * math.cos(a), -r * math.sin(a)))
        verts.append((x, r * math.cos(a), r * math.sin(a)))
        return len(verts) - 2     # index of the back point; front = +1

    h = n.h
    nx_noz = max(20, int((x_e - x_in) / h * 0.6))
    nr_jet = max(12, int(r_e / h))
    nr_lip = max(3, int(n.lip / h / 1.5))
    nr_out = 30
    nx_plume = 140
    nx_back = 20
    # points
    P = {}
    P["in0"], P["in1"] = v(x_in, 0), v(x_in, rw[0])
    P["e0"], P["e1"], P["e2"], P["e3"] = v(x_e, 0), v(x_e, r_e), v(x_e, r_lip), v(x_e, R)
    P["o0"], P["o1"], P["o2"], P["o3"] = v(x_out, 0), v(x_out, r_e), v(x_out, r_lip), v(x_out, R)
    P["b2"], P["b3"] = v(x_back, r_lip), v(x_back, R)

    def hexb(p00, p10, p11, p01, nx, ny, grading="simpleGrading (1 1 1)"):
        # (x,r) corners counter-clockwise: p00 (x0,r0) p10 (x1,r0) p11 (x1,r1) p01 (x0,r1)
        return (f"hex ({P[p00]} {P[p10]} {P[p11]} {P[p01]} {P[p00]+1} {P[p10]+1} {P[p11]+1} {P[p01]+1}) "
                f"({nx} {ny} 1) {grading}")

    blocks = [
        hexb("in0", "e0", "e1", "in1", nx_noz, nr_jet),
        hexb("e0", "o0", "o1", "e1", nx_plume, nr_jet, "simpleGrading (8 1 1)"),
        hexb("e1", "o1", "o2", "e2", nx_plume, nr_lip, "simpleGrading (8 1 1)"),
        hexb("e2", "o2", "o3", "e3", nx_plume, nr_out, "simpleGrading (8 6 1)"),
        hexb("b2", "e2", "e3", "b3", nx_back, nr_out, "simpleGrading (0.5 6 1)"),
    ]
    # curved nozzle wall (back and front)
    inner = list(zip(xw[1:-1], rw[1:-1]))
    def pl(i0, i1, side):
        s = -1 if side == 0 else 1
        pts = " ".join(f"({x:.9g} {r*math.cos(a):.9g} {s*r*math.sin(a):.9g})" for x, r in inner)
        return f"polyLine {i0+side} {i1+side} ({pts})"
    edges = [pl(P["in1"], P["e1"], 0), pl(P["in1"], P["e1"], 1)]

    def face(p0, p1):   # face between two (x,r) points, both wedge sides
        return f"({P[p0]} {P[p1]} {P[p1]+1} {P[p0]+1})"
    bnd = {
        "inlet": ("patch", [face("in0", "in1")]),
        "nozzle": ("wall", [face("in1", "e1"), face("e1", "e2"), face("b2", "e2")]),
        "entrain": ("patch", [face("b2", "b3")]),
        "ambient": ("patch", [face("b3", "e3"), face("e3", "o3")]),
        "outlet": ("patch", [face("o0", "o1"), face("o1", "o2"), face("o2", "o3")]),
    }
    wedge_back = [f"({P[a_]} {P[b_]} {P[c_]} {P[d_]})" for a_, b_, c_, d_ in
                  [("in0", "e0", "e1", "in1"), ("e0", "o0", "o1", "e1"), ("e1", "o1", "o2", "e2"),
                   ("e2", "o2", "o3", "e3"), ("b2", "e2", "e3", "b3")]]
    wedge_front = [f"({P[a_]+1} {P[d_]+1} {P[c_]+1} {P[b_]+1})" for a_, b_, c_, d_ in
                   [("in0", "e0", "e1", "in1"), ("e0", "o0", "o1", "e1"), ("e1", "o1", "o2", "e2"),
                    ("e2", "o2", "o3", "e3"), ("b2", "e2", "e3", "b3")]]
    body = "mergeType points;\nscale 1;\nvertices\n(\n" + "\n".join(f"  ({x:.9g} {y:.9g} {z:.9g})" for x, y, z in verts) \
        + "\n);\nblocks\n(\n  " + "\n  ".join(blocks) + "\n);\nedges\n(\n  " + "\n  ".join(edges) + "\n);\nboundary\n(\n"
    for name, (typ, faces) in bnd.items():
        body += f"  {name} {{ type {typ}; faces ( {' '.join(faces)} ); }}\n"
    body += f"  wedgeBack {{ type wedge; faces ( {' '.join(wedge_back)} ); }}\n"
    body += f"  wedgeFront {{ type wedge; faces ( {' '.join(wedge_front)} ); }}\n);\nmergePatchPairs ();\n"
    return fdict("dictionary", "blockMeshDict", body), dict(x_e=x_e, r_e=r_e, r_lip=r_lip)


def write_case(n: Nozzle, case: Path, end_time=None):
    case = Path(case)
    for sub in ("0", "constant", "system"):
        (case / sub).mkdir(parents=True, exist_ok=True)
    bmd, geo = block_mesh(n)
    w = lambda p, t: (case / p).write_text(t, encoding="utf-8", newline="\n")
    w("system/blockMeshDict", bmd)
    json.dump(dict(nozzle=asdict(n), geo=geo), open(case / "design.json", "w"), indent=1)
    p0 = n.p0_psig * PSI + PA
    end_time = end_time or 2.5e-4
    w("constant/thermophysicalProperties", fdict("dictionary", "thermophysicalProperties", """
thermoType { type hePsiThermo; mixture pureMixture; transport sutherland; thermo hConst;
             equationOfState perfectGas; specie specie; energy sensibleEnthalpy; }
mixture { specie { molWeight 28.96; } thermodynamics { Cp 1005; Hf 0; }
          transport { As 1.458e-06; Ts 110.4; } }
"""))
    w("constant/turbulenceProperties", fdict("dictionary", "turbulenceProperties",
      "simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n"))
    its = int(end_time) if end_time and end_time > 1 else 12000
    w("system/controlDict", fdict("dictionary", "controlDict", f"""
application rhoPimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {its};
deltaT 1; writeControl timeStep; writeInterval {its // 2}; purgeWrite 1;
writeFormat binary; writePrecision 8; timeFormat general; timePrecision 8;
functions
{{
    mIn {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name inlet;
           operation sum; fields (phi); writeFields false; writeControl timeStep; writeInterval 10; }}
}}
"""))
    w("system/fvSchemes", fdict("dictionary", "fvSchemes", """
ddtSchemes { default localEuler; }
gradSchemes { default Gauss linear; limited cellLimited Gauss linear 1; grad(U) $limited; grad(h) $limited; grad(k) $limited; grad(omega) $limited; }
divSchemes { default none;
  div(phi,U) Gauss linearUpwind grad(U); div(phi,h) Gauss linearUpwind grad(h);
  div(phi,K) Gauss upwind; div(phid,p) Gauss limitedLinear 1; div(phiv,p) Gauss linear;
  div(phi,k) Gauss upwind; div(phi,omega) Gauss upwind;
  div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
"""))
    w("system/fvSolution", fdict("dictionary", "fvSolution", """
solvers {
  p { solver PBiCGStab; preconditioner DILU; tolerance 1e-8; relTol 0.05; }
  pFinal { $p; relTol 0; }
  "(rho|U|h|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
  "(rho|U|h|k|omega)Final" { $U; relTol 0; }
}
PIMPLE { momentumPredictor yes; transonic yes; nOuterCorrectors 1; nCorrectors 2; nNonOrthogonalCorrectors 1;
  maxCo 0.1; rDeltaTSmoothingCoeff 0.05; rDeltaTDampingCoeff 0.5; maxDeltaT 5e-8;
  pMinFactor 0.2; pMaxFactor 3; }
relaxationFactors { equations { ".*" 1; } }
"""))
    k0, om0 = 1.0, 1e5
    wedges = "    wedgeBack { type wedge; }\n    wedgeFront { type wedge; }\n"
    amb_p = f"type totalPressure; p0 uniform {PA}; psi thermo:psi; gamma 1.4; value uniform {PA};"
    F = {
        "U": ("volVectorField", "[0 1 -1 0 0 0 0]", "(0 0 0)", {
            "inlet": "type pressureInletOutletVelocity; value uniform (0 0 0);",
            "nozzle": "type noSlip;",
            "entrain": "type pressureInletOutletVelocity; value uniform (0 0 0);",
            "ambient": "type pressureInletOutletVelocity; value uniform (0 0 0);",
            "outlet": "type inletOutlet; inletValue uniform (0 0 0); value uniform (0 0 0);"}),
        "p": ("volScalarField", "[1 -1 -2 0 0 0 0]", f"{PA}", {
            "inlet": f"type totalPressure; p0 uniform {p0:.8g}; psi thermo:psi; gamma 1.4; value uniform {p0:.8g};",
            "nozzle": "type zeroGradient;", "entrain": amb_p, "ambient": amb_p,
            "outlet": f"type fixedValue; value uniform {PA};"}),
        "T": ("volScalarField", "[0 0 0 1 0 0 0]", f"{T_AMB}", {
            "inlet": f"type totalTemperature; T0 uniform {n.t0}; gamma 1.4; value uniform {n.t0};",
            "nozzle": "type zeroGradient;",
            "entrain": f"type inletOutlet; inletValue uniform {T_AMB}; value uniform {T_AMB};",
            "ambient": f"type inletOutlet; inletValue uniform {T_AMB}; value uniform {T_AMB};",
            "outlet": f"type inletOutlet; inletValue uniform {T_AMB}; value uniform {T_AMB};"}),
    }
    for nm, dim, val, wf in (("k", "[0 2 -2 0 0 0 0]", k0, "type kqRWallFunction; value uniform %g;" % k0),
                             ("omega", "[0 0 -1 0 0 0 0]", om0, "type omegaWallFunction; value uniform %g;" % om0)):
        io = f"type inletOutlet; inletValue uniform {val}; value uniform {val};"
        F[nm] = ("volScalarField", dim, f"{val}", {"inlet": io, "nozzle": wf, "entrain": io, "ambient": io, "outlet": io})
    F["nut"] = ("volScalarField", "[0 2 -1 0 0 0 0]", "0", {**{b: "type calculated; value uniform 0;" for b in
                ("inlet", "entrain", "ambient", "outlet")}, "nozzle": "type nutUSpaldingWallFunction; value uniform 0;"})
    F["alphat"] = ("volScalarField", "[1 -1 -1 0 0 0 0]", "0", {**{b: "type calculated; value uniform 0;" for b in
                   ("inlet", "entrain", "ambient", "outlet")}, "nozzle": "type compressible::alphatWallFunction; Prt 0.85; value uniform 0;"})
    for name, (cls, dim, val, bc) in F.items():
        w(f"0/{name}", fdict(cls, name, f"dimensions {dim};\ninternalField uniform {val};\nboundaryField\n{{\n"
          + "".join(f"    {b} {{ {t} }}\n" for b, t in bc.items()) + wedges + "}\n"))
    # start with the plenum (upstream of the throat) full at p0, t0: a clean start-up
    w("system/setFieldsDict", fdict("dictionary", "setFieldsDict", f"""
defaultFieldValues ( volScalarFieldValue p {PA} volScalarFieldValue T {T_AMB} );
regions ( boxToCell {{ box (-1 -1 -1) (0 1 1); fieldValues ( volScalarFieldValue p {p0:.8g} volScalarFieldValue T {n.t0} ); }} );
"""))
    return dict(end_time=end_time, **geo)


def run(case: Path, env, wsl_root="$HOME/cfdai_cases/hackallax_nozzle", timeout=6 * 3600):
    case = Path(case).resolve()
    script = (
        "set -u\n"
        f'SRC="{env.to_wsl_path(case)}"\nDST="{wsl_root}/{case.name}"\n'
        'rm -rf "$DST" && mkdir -p "$DST" && cp -r "$SRC/0" "$SRC/constant" "$SRC/system" "$DST/" || exit 2\n'
        'find "$DST/0" "$DST/constant" "$DST/system" -type f -exec sed -i "s/\\r$//" {} +\n'
        'cd "$DST" || exit 2\n'
        'blockMesh > log.blockMesh 2>&1 || { cp log.blockMesh "$SRC/"; exit 3; }\n'
        'checkMesh > log.checkMesh 2>&1\n'
        'rhoPimpleFoam > log.rhoPimpleFoam 2>&1\n'
        'RC=$?\n'
        'foamToVTK -latestTime -noPointValues -excludePatches "(wedgeBack wedgeFront)" > log.foamToVTK 2>&1\n'
        'rm -rf "$SRC/postProcessing" "$SRC/VTK"\n'
        'cp -r postProcessing log.* "$SRC/" 2>/dev/null\n'
        '[ -d VTK ] && cp -r VTK "$SRC/"\n'
        'exit $RC\n')
    return env.run(script, timeout=timeout)


def evaluate(case: Path, gap=0.5e-3):
    """Cd and phi from the VTK field on a plane `gap` past the nozzle exit (jet side of the lip)."""
    import glob
    import pyvista as pv
    case = Path(case)
    d = json.load(open(case / "design.json"))
    n, geo = Nozzle(**d["nozzle"]), d["geo"]
    f = sorted(glob.glob(str(case / "VTK" / "*" / "internal.vtu")) + glob.glob(str(case / "VTK" / "*internal*.vtu")))
    if not f:
        return None
    m = pv.read(f[-1])
    s = m.slice(normal=(1, 0, 0), origin=(geo["x_e"] + gap, 0, 0)).compute_cell_sizes(length=False, volume=False)
    c = s.cell_centers().points
    r = np.hypot(c[:, 1], c[:, 2])
    keep = r < geo["r_lip"] + 0.0005
    rho, U, p = s.cell_data["rho"][keep], s.cell_data["U"][keep], s.cell_data["p"][keep]
    A = s.cell_data["Area"][keep] * 360.0 / WEDGE
    ux = U[:, 0]
    jet = ux > 0
    mdot = float(np.sum((rho * ux * A)[jet]))
    F = float(np.sum(((rho * ux * ux + p - PA) * A)[jet]))
    p0 = n.p0_psig * PSI + PA
    c_is = math.sqrt(2 * CP * n.t0 * (1 - (PA / p0) ** ((GAMMA - 1) / GAMMA)))
    a_t = math.pi * n.r_t ** 2
    m_ideal = a_t * p0 / math.sqrt(n.t0) * math.sqrt(GAMMA / R_AIR) * (2 / (GAMMA + 1)) ** ((GAMMA + 1) / (2 * (GAMMA - 1)))
    # inlet mass flow from the function object, as a check
    mi = None
    fo = sorted((case / "postProcessing" / "mIn").glob("*/*.dat"))
    if fo:
        rows = [ln.split() for ln in fo[-1].read_text().splitlines() if ln.strip() and not ln.startswith("#")]
        vals = np.array([float(x[1]) for x in rows])
        mi = float(-np.mean(vals[-len(vals) // 4:]) * 360 / WEDGE)
    # the slice also catches a little entrained air; the jet's own mass flow is the inlet's
    mj = mi or mdot
    return dict(cd=mj / m_ideal, phi=F / (mj * c_is), mdot=mj, mdot_slice=mdot, F=F, c_eff=F / mj, c_is=c_is,
                p0=p0, eps=n.eps)
