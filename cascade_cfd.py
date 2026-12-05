"""2D impulse-blade cascade in the rotor's frame (rhoPimpleFoam, transonic, time-accurate, k-omega SST, wall functions).

A blade row at its mean radius, unwrapped: x axial, y tangential (blade motion +y), one blade
passage with translational cyclic sides. The inflow is the relative velocity w1 at angle beta1
from the wheel plane. Measures the blade velocity coefficient the 1-D model uses:

    tangential force per unit span F_y = mdot (w1u - w2u)      (w2u < 0 for an impulse blade)
    psi_eff = F_y / (mdot w1u) - 1     (= psi of a symmetric blade with no deviation)

Also reports the kinetic-energy psi (|w2| / |w1|) and the exit flow angle.

Blade: circular-arc camber from +theta to -theta (theta = 90 - metal angle, from axial),
thickness t_e + (t_max - t_e)(1 - (2s - 1)^2) about the camber, rounded edges of diameter t_e.

    python cascade_cfd.py mesh <design.json> <out.msh>      (Gmsh in a subprocess)
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PY = Path.home() / "CFDAI" / ".venv" / "Scripts" / "python.exe"
CP, GAMMA, R_AIR = 1005.0, 1.4, 287.0
ITERATIONS = 4000


@dataclass
class Blade:
    name: str = "b0"
    chord_x: float = 0.008     # m, axial chord
    metal: float = 22.0        # deg from the wheel plane, inlet and exit (symmetric)
    metal_out: float = None    # deg, exit metal angle if different (asymmetric blade)
    t_max: float = 0.0018      # m
    t_edge: float = 0.0004     # m, printable edge
    pitch: float = 0.0050      # m
    span: float = 0.0001       # m, extrusion depth (2D)
    h_blade: float = 6e-5      # m, cell size on the blade
    h_far: float = 1.6e-4      # m
    first: float = 2.5e-5      # m, first cell at the wall (boundary_layer only)
    boundary_layer: bool = False   # thin wall cells set a tiny time step; wall functions instead
    up: float = 1.0            # inlet distance ahead of the leading edge, axial chords
    shape: str = "const_area"  # const_area: passage of constant width (supersonic impulse); parabolic: t_max
    down: float = 1.5


@dataclass
class Inflow:
    w: float = 410.0           # m/s relative speed
    beta: float = 21.8         # deg from the wheel plane
    T: float = 166.0           # K static
    p: float = 101325.0        # Pa static


def camber(b: Blade, n=121):
    """Camber points (x, y) from LE to TE and their angles (rad, from axial)."""
    th_in = math.radians(90 - b.metal)
    th_out = -math.radians(90 - (b.metal_out or b.metal))
    s = np.linspace(0, 1, n)
    ang = th_in + (th_out - th_in) * s            # direction of the camber line
    # integrate unit vectors; scale to the axial chord
    ds = 1.0 / (n - 1)
    dx, dy = np.cos(ang), np.sin(ang)
    x = np.concatenate([[0], np.cumsum(0.5 * (dx[1:] + dx[:-1]) * ds)])
    y = np.concatenate([[0], np.cumsum(0.5 * (dy[1:] + dy[:-1]) * ds)])
    k = b.chord_x / x[-1]
    return x * k, y * k, ang, s


def thickness(b: Blade, ang, s):
    if b.shape == "const_area":
        # gap to the next blade, normal to the camber: pitch cos(theta) - t; hold it at its edge value
        return np.maximum(b.t_edge, b.pitch * (np.cos(ang) - np.cos(ang[0])) + b.t_edge) if b.metal_out is None             else np.maximum(b.t_edge, b.pitch * (np.cos(ang) - np.maximum(np.cos(ang[0]), np.cos(ang[-1]))) + b.t_edge)
    return b.t_edge + (b.t_max - b.t_edge) * (1 - (2 * s - 1) ** 2)


def outline(b: Blade, n=121, n_edge=8):
    """Closed blade outline, counter-clockwise, as (x, y) points."""
    x, y, ang, s = camber(b, n)
    t = thickness(b, ang, s)
    nx, ny = -np.sin(ang), np.cos(ang)           # left normal
    up = np.c_[x + nx * t / 2, y + ny * t / 2]
    lo = np.c_[x - nx * t / 2, y - ny * t / 2]
    r = b.t_edge / 2
    te = [(x[-1] + r * math.cos(ang[-1] + a), y[-1] + r * math.sin(ang[-1] + a))
          for a in np.linspace(-math.pi / 2, math.pi / 2, n_edge + 2)[1:-1]]
    le = [(x[0] + r * math.cos(ang[0] + a), y[0] + r * math.sin(ang[0] + a))
          for a in np.linspace(math.pi / 2, 3 * math.pi / 2, n_edge + 2)[1:-1]]
    pts = list(map(tuple, lo)) + te + list(map(tuple, up[::-1])) + le
    return np.array(pts)


def periodic_line(b: Blade, n=121):
    """Mid-passage line below the blade: inlet extension, camber, outlet extension (y -pitch/2)."""
    x, y, ang, _ = camber(b, n)
    L1, L2 = b.up * b.chord_x, b.down * b.chord_x
    a1, a2 = ang[0], ang[-1]
    pre = [(x[0] - L1 * f, y[0] - L1 * f * math.tan(a1)) for f in np.linspace(1, 0, 12)[:-1]]
    post = [(x[-1] + L2 * f, y[-1] + L2 * f * math.tan(a2)) for f in np.linspace(0, 1, 16)[1:]]
    pts = np.array(pre + list(zip(x, y)) + post)
    pts[:, 1] -= b.pitch / 2
    return pts


def mesh(b: Blade, out: Path):
    import gmsh
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.option.setNumber("General.NumThreads", 1)
    gmsh.model.add("cascade")
    geo = gmsh.model.geo
    low = periodic_line(b)
    lp = [geo.addPoint(px, py, 0) for px, py in low]
    hp = [geo.addPoint(px, py + b.pitch, 0) for px, py in low]
    c_low = geo.addSpline(lp)
    c_high = geo.addSpline(hp)
    c_in = geo.addLine(lp[0], hp[0])
    c_out = geo.addLine(lp[-1], hp[-1])
    outer = geo.addCurveLoop([c_low, c_out, -c_high, -c_in])
    bp = outline(b)
    bt = [geo.addPoint(px, py, 0) for px, py in bp]
    bl = [geo.addLine(bt[i], bt[(i + 1) % len(bt)]) for i in range(len(bt))]
    hole = geo.addCurveLoop(bl)
    surf = geo.addPlaneSurface([outer, hole])
    geo.synchronize()
    gmsh.model.mesh.setPeriodic(1, [c_high], [c_low], [1, 0, 0, 0, 0, 1, 0, b.pitch, 0, 0, 1, 0, 0, 0, 0, 1])
    # sizes
    f1 = gmsh.model.mesh.field.add("Distance")
    gmsh.model.mesh.field.setNumbers(f1, "CurvesList", bl)
    gmsh.model.mesh.field.setNumber(f1, "Sampling", 200)
    f2 = gmsh.model.mesh.field.add("Threshold")
    gmsh.model.mesh.field.setNumber(f2, "InField", f1)
    gmsh.model.mesh.field.setNumber(f2, "SizeMin", b.h_blade)
    gmsh.model.mesh.field.setNumber(f2, "SizeMax", b.h_far)
    gmsh.model.mesh.field.setNumber(f2, "DistMin", 3e-4)
    gmsh.model.mesh.field.setNumber(f2, "DistMax", 2.5e-3)
    gmsh.model.mesh.field.setAsBackgroundMesh(f2)
    if b.boundary_layer:
        bl_f = gmsh.model.mesh.field.add("BoundaryLayer")
        gmsh.model.mesh.field.setNumbers(bl_f, "CurvesList", bl)
        gmsh.model.mesh.field.setNumber(bl_f, "Size", b.first)
        gmsh.model.mesh.field.setNumber(bl_f, "Ratio", 1.25)
        gmsh.model.mesh.field.setNumber(bl_f, "Thickness", 2.2e-4)
        gmsh.model.mesh.field.setNumber(bl_f, "Quads", 1)
        gmsh.model.mesh.field.setAsBoundaryLayer(bl_f)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 0)
    gmsh.option.setNumber("Mesh.Algorithm", 6)
    # extrude one layer
    ext = geo.extrude([(2, surf)], 0, 0, b.span, numElements=[1], recombine=True)
    geo.synchronize()
    vol = [e[1] for e in ext if e[0] == 3]
    # ext: [top, volume, side surfaces in the order of the surface's boundary curves]
    sides = [e[1] for e in ext if e[0] == 2][1:]
    top = ext[0][1]
    curves = [c_low, c_out, -c_high, -c_in] + bl
    side_of = dict(zip([abs(c) for c in curves], sides))
    pg = gmsh.model.addPhysicalGroup
    pg(2, [side_of[c_in]], name="inlet")
    pg(2, [side_of[c_out]], name="outlet")
    pg(2, [side_of[c_low]], name="per_lo")
    pg(2, [side_of[c_high]], name="per_hi")
    pg(2, [side_of[c] for c in bl], name="bladew")
    pg(2, [surf, top], name="fb")
    pg(3, vol, name="fluid")
    gmsh.model.mesh.generate(3)
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
    gmsh.write(str(out))
    n = len(gmsh.model.mesh.getElementsByType(6 if False else 5)[0]) if False else None
    gmsh.finalize()


# ---------------------------------------------------------------- case files
HEAD = "FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {cls};\n    object {obj};\n}}\n\n"


def fdict(cls, obj, body):
    return HEAD.format(cls=cls, obj=obj) + body


def write_case(b: Blade, inf: Inflow, case: Path, end_time=None, cores=1, flow_throughs=8.0, inlet="velocity"):
    """inlet='total': ramped total pressure + total temperature + flow direction at the inlet, static p at the
    outlet = design inlet static (impulse condition); the inflow speed then comes out of the solution."""
    case = Path(case)
    for sub in ("0", "constant", "system"):
        (case / sub).mkdir(parents=True, exist_ok=True)
    json.dump(dict(blade=asdict(b), inflow=asdict(inf)), open(case / "design.json", "w"), indent=1)
    rc = subprocess.run([str(PY), str(HERE / "cascade_cfd.py"), "mesh", str(case / "design.json"),
                         str(case / "mesh.msh")], capture_output=True, text=True)
    if rc.returncode:
        raise RuntimeError(rc.stderr[-2000:])
    a = math.radians(inf.beta)
    u = (inf.w * math.sin(a), inf.w * math.cos(a), 0.0)     # x axial, y tangential
    k_in = 1.5 * (0.02 * inf.w) ** 2
    om_in = math.sqrt(k_in) / (0.09 ** 0.25 * 0.1 * b.chord_x)
    axial_time = (b.up + 1 + b.down) * b.chord_x / (inf.w * math.sin(math.radians(inf.beta)))
    end_time = end_time or flow_throughs * axial_time      # s, time-accurate
    w = lambda p, t: (case / p).write_text(t, encoding="utf-8", newline="\n")
    w("constant/thermophysicalProperties", fdict("dictionary", "thermophysicalProperties", """
thermoType { type hePsiThermo; mixture pureMixture; transport sutherland; thermo hConst;
             equationOfState perfectGas; specie specie; energy sensibleEnthalpy; }
mixture { specie { molWeight 28.96; } thermodynamics { Cp 1005; Hf 0; }
          transport { As 1.458e-06; Ts 110.4; } }
"""))
    w("constant/turbulenceProperties", fdict("dictionary", "turbulenceProperties",
      "simulationType RAS;\nRAS { RASModel kOmegaSST; turbulence on; printCoeffs off; }\n"))
    w("system/controlDict", fdict("dictionary", "controlDict", f"""
application rhoPimpleFoam;
startFrom latestTime; startTime 0; stopAt endTime; endTime {end_time:.6g};
deltaT 1e-9; writeControl adjustable; writeInterval {end_time / 2:.6g}; purgeWrite 1;
adjustTimeStep yes; maxCo 0.8; maxDeltaT 1e-6;
writeFormat binary; writePrecision 8; timeFormat general; timePrecision 8;
functions
{{
    forces {{ type forces; libs (forces); patches (blade); rho rhoInf; rhoInf 1; CofR (0 0 0);
             writeControl timeStep; writeInterval 20; }}
    mIn  {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name inlet;
            operation sum; fields (phi); writeFields false; writeControl timeStep; writeInterval 20; }}
    mOut {{ $mIn; name outlet; }}
    avgOut {{ type surfaceFieldValue; libs (fieldFunctionObjects); regionType patch; name outlet;
            operation weightedAverage; weightField phi; fields (U p T); writeFields false;
            writeControl timeStep; writeInterval 20; }}
    avgIn {{ $avgOut; name inlet; }}
}}
"""))
    w("system/fvSchemes", fdict("dictionary", "fvSchemes", """
ddtSchemes { default Euler; }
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
    w("system/fvOptions", fdict("dictionary", "fvOptions", """
limitT { type limitTemperature; active yes; selectionMode all; min 60; max 600; }
"""))
    w("system/fvSolution", fdict("dictionary", "fvSolution", """
solvers {
  p { solver PBiCGStab; preconditioner DILU; tolerance 1e-8; relTol 0.05; }
  pFinal { $p; relTol 0; }
  "(rho|U|h|k|omega)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
  "(rho|U|h|k|omega)Final" { $U; relTol 0; }
}
PIMPLE { momentumPredictor yes; transonic yes; nOuterCorrectors 2; nCorrectors 2; nNonOrthogonalCorrectors 1;
  pMinFactor 0.2; pMaxFactor 3; }
relaxationFactors { equations { ".*" 1; } }
"""))
    w("system/createPatchDict", fdict("dictionary", "createPatchDict", f"""
pointSync false;
patches
(
  {{ name cyc_lo; patchInfo {{ type cyclicAMI; neighbourPatch cyc_hi; transform translational;
      separationVector (0 {b.pitch:.9g} 0); matchTolerance 1e-3; }} constructFrom patches; patches (per_lo); }}
  {{ name cyc_hi; patchInfo {{ type cyclicAMI; neighbourPatch cyc_lo; transform translational;
      separationVector (0 {-b.pitch:.9g} 0); matchTolerance 1e-3; }} constructFrom patches; patches (per_hi); }}
  {{ name frontBack; patchInfo {{ type empty; }} constructFrom patches; patches (fb); }}
  {{ name blade; patchInfo {{ type wall; }} constructFrom patches; patches (bladew); }}
);
"""))
    t0 = inf.T + inf.w ** 2 / (2 * CP)
    p0 = inf.p * (t0 / inf.T) ** (GAMMA / (GAMMA - 1))
    sup = inf.w / math.sqrt(GAMMA * R_AIR * inf.T) > 1.0
    common = "    cyc_lo { type cyclicAMI; }\n    cyc_hi { type cyclicAMI; }\n    frontBack { type empty; }\n"
    uvec = f"({u[0]:.6g} {u[1]:.6g} 0)"
    t_ramp = 0.5 * axial_time
    u0 = f"({0.2*u[0]:.6g} {0.2*u[1]:.6g} 0)"
    ramp_U = (f"type uniformFixedValue; uniformValue table ((0 {u0}) ({t_ramp:.6g} {uvec})); value uniform {u0};")
    if sup:     # supersonic relative inflow: everything fixed (total-pressure inlets diverge here)
        in_U = ramp_U
        in_p = f"type fixedValue; value uniform {inf.p:.8g};"
        in_T = f"type fixedValue; value uniform {inf.T:.6g};"
    elif inlet == "total":   # subsonic, impulse condition: p0/T0/direction in, design static p out
        ua = math.radians(inf.beta)
        in_U = (f"type pressureDirectedInletOutletVelocity; inletDirection uniform ({math.sin(ua):.6g} {math.cos(ua):.6g} 0); "
                f"value uniform {u0};")
        in_p = (f"type uniformTotalPressure; psi thermo:psi; gamma {GAMMA}; "
                f"p0 table ((0 {inf.p:.8g}) ({t_ramp:.6g} {p0:.8g})); value uniform {inf.p:.8g};")
        in_T = f"type totalTemperature; psi thermo:psi; gamma {GAMMA}; T0 uniform {t0:.6g}; value uniform {inf.T:.6g};"
    else:       # subsonic: velocity and temperature fixed, pressure from inside
        in_U = ramp_U
        in_p = f"type zeroGradient;"
        in_T = f"type fixedValue; value uniform {inf.T:.6g};"
    fields = {
        "U": ("volVectorField", "[0 1 -1 0 0 0 0]", u0, in_U, "type pressureInletOutletVelocity; value uniform (0 0 0);",
              "type noSlip;"),
        "p": ("volScalarField", "[1 -1 -2 0 0 0 0]", f"{inf.p:.8g}", in_p,
              f"type fixedValue; value uniform {inf.p:.8g};", "type zeroGradient;"),
        "T": ("volScalarField", "[0 0 0 1 0 0 0]", f"{inf.T:.6g}", in_T,
              "type inletOutlet; inletValue uniform %.6g; value uniform %.6g;" % (inf.T, inf.T), "type zeroGradient;"),
        "k": ("volScalarField", "[0 2 -2 0 0 0 0]", f"{k_in:.6g}", f"type fixedValue; value uniform {k_in:.6g};",
              f"type inletOutlet; inletValue uniform {k_in:.6g}; value uniform {k_in:.6g};",
              f"type kqRWallFunction; value uniform {k_in:.6g};"),
        "omega": ("volScalarField", "[0 0 -1 0 0 0 0]", f"{om_in:.6g}", f"type fixedValue; value uniform {om_in:.6g};",
                  f"type inletOutlet; inletValue uniform {om_in:.6g}; value uniform {om_in:.6g};",
                  f"type omegaWallFunction; value uniform {om_in:.6g};"),
        "nut": ("volScalarField", "[0 2 -1 0 0 0 0]", "0", "type calculated; value uniform 0;",
                "type calculated; value uniform 0;", "type nutUSpaldingWallFunction; value uniform 0;"),
        "alphat": ("volScalarField", "[1 -1 -1 0 0 0 0]", "0", "type calculated; value uniform 0;",
                   "type calculated; value uniform 0;", "type compressible::alphatWallFunction; Prt 0.85; value uniform 0;"),
    }
    for name, (cls, dim, val, bin_, bout, bwall) in fields.items():
        w(f"0/{name}", fdict(cls, name, f"dimensions {dim};\ninternalField uniform {val};\nboundaryField\n{{\n"
          f"    inlet {{ {bin_} }}\n    outlet {{ {bout} }}\n    blade {{ {bwall} }}\n{common}}}\n"))
    return dict(end_time=end_time, supersonic_inlet=sup, p0_rel=p0, T0_rel=t0, inlet=inlet)


def run(case: Path, env, wsl_root="$HOME/cfdai_cases/hackallax_cascade", timeout=6 * 3600):
    case = Path(case).resolve()
    script = (
        "set -u\n"
        f'SRC="{env.to_wsl_path(case)}"\nDST="{wsl_root}/{case.name}"\n'
        'rm -rf "$DST" && mkdir -p "$DST" && cp -r "$SRC/0" "$SRC/constant" "$SRC/system" "$SRC/mesh.msh" "$DST/" || exit 2\n'
        'find "$DST/0" "$DST/constant" "$DST/system" -type f -exec sed -i "s/\\r$//" {} +\n'
        'cd "$DST" || exit 2\n'
        'gmshToFoam mesh.msh > log.gmshToFoam 2>&1 || { cp log.gmshToFoam "$SRC/"; exit 3; }\n'
        'createPatch -overwrite > log.createPatch 2>&1 || { cp log.createPatch "$SRC/"; exit 4; }\n'
        'checkMesh > log.checkMesh 2>&1\n'
        'rhoPimpleFoam > log.rhoPimpleFoam 2>&1\n'
        'RC=$?\n'
        'foamToVTK -latestTime -noPointValues -excludePatches "(frontBack)" > log.foamToVTK 2>&1\n'
        'rm -rf "$SRC/postProcessing" "$SRC/VTK"\n'
        'cp -r postProcessing log.* "$SRC/" 2>/dev/null\n'
        '[ -d VTK ] && cp -r VTK "$SRC/"\n'
        'exit $RC\n')
    return env.run(script, timeout=timeout)


def _series(case: Path, fo: str):
    f = sorted(p for p in (case / "postProcessing" / fo).glob("*/*.dat") if p.name != "moment.dat")
    if not f:
        return None
    rows = []
    for ln in f[-1].read_text().splitlines():
        if ln.startswith("#") or not ln.strip():
            continue
        rows.append([float(v) for v in re.sub(r"[()]", " ", ln).split()])
    return np.array(rows)


def evaluate(case: Path, frac=0.4):
    """psi from the blade force averaged over the last `frac` of the run."""
    case = Path(case)
    d = json.load(open(case / "design.json"))
    inf = Inflow(**d["inflow"])
    fo = _series(case, "forces")
    m_in, m_out, avg_out = _series(case, "mIn"), _series(case, "mOut"), _series(case, "avgOut")
    if fo is None or m_in is None:
        return None
    n = len(fo)
    k = slice(int(n * (1 - frac)), None)
    fy = fo[k, 2]                             # total force on the blade, y (+: blade pushed along)
    mdot = -m_in[k, 1]
    w1u = inf.w * math.cos(math.radians(inf.beta))
    psi_eff = fy / (mdot * w1u) - 1
    avg_in = _series(case, "avgIn")
    extra = {}
    if avg_in is not None and len(avg_in) >= n:
        uin_x, uin_y, p_in = avg_in[k, 1], avg_in[k, 2], avg_in[k, 4]
        psi_meas = fy / (mdot * np.abs(uin_y)) - 1          # against the inflow actually achieved
        extra = dict(psi_meas=float(np.mean(psi_meas)),
                     psi_meas_blocks=[float(x.mean()) for x in np.array_split(psi_meas, 4)],
                     w_in_ratio=float(np.mean(np.hypot(uin_x, uin_y)) / inf.w),
                     beta_in=float(math.degrees(math.atan2(np.mean(uin_x), np.mean(np.abs(uin_y))))),
                     p_in=float(np.mean(p_in)))
    ux, uy, p_out, t_out = avg_out[k, 1], avg_out[k, 2], avg_out[k, 4], avg_out[k, 5]
    w2 = np.hypot(ux, uy)
    blocks = [b.mean() for b in np.array_split(psi_eff, 4)]
    return dict(psi_eff=float(np.mean(psi_eff)), psi_blocks=blocks,
                psi_ke=float(np.mean(w2) / inf.w), exit_angle=float(math.degrees(math.atan2(np.mean(ux), abs(np.mean(uy))))),
                mass_imbalance=float(np.mean(np.abs(m_out[k, 1] + m_in[k, 1]) / np.abs(m_in[k, 1]))),
                mdot_per_m=float(np.mean(mdot)) / Blade(**d["blade"]).span, p_out=float(np.mean(p_out)), **extra)


if __name__ == "__main__":
    if sys.argv[1] == "mesh":
        d = json.load(open(sys.argv[2]))
        from dataclasses import replace
        b0 = Blade(**d["blade"])
        for kw in ({}, dict(first=b0.first * 1.3), dict(first=b0.first * 1.6), dict(h_blade=b0.h_blade * 1.3)):
            try:
                mesh(replace(b0, **kw), Path(sys.argv[3]))
                break
            except Exception as e:          # Gmsh boundary-layer recovery is flaky; nudge sizes
                import gmsh
                if gmsh.isInitialized():
                    gmsh.finalize()
                print("mesh retry:", kw, e, file=sys.stderr)
        else:
            sys.exit(1)
