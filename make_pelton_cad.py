"""Pelton wheel for the 225 psi blowdown: CAD (mm). Axis = +x, wheel mid-plane x = 0, jets tangential.

Construction (3-axis machinable and printable without supports):
  * buckets are separate parts: flat back, two ellipsoidal cups milled/printed from the open face (the cups
    are shallower than a hemisphere, so there is no undercut), splitter ridge, notch at the tip, and a root
    tab in the mid-plane that is bolted between two wheel plates (2 x M3 per bucket);
  * wheel plates: flat discs, D-bore, one has the 3 mm hub boss that sets the tab gap;
  * nozzles: rectangular de Laval (convergent-divergent) channel milled into a base block, closed by a
    bolted cover that carries the 1/4 NPT inlet. Two nozzles, opposite each other;
  * housing: two side plates + the nozzle blocks as spacers + 4 tie posts. The wheel runs at ~1 atm,
    so only the nozzle blocks hold pressure.

    python make_pelton_cad.py <results_json> <case_tag>
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import gmsh
import numpy as np

HERE = Path(__file__).resolve().parent
CD = 0.955

# ------------------------------------------------------------------ design inputs (overwritten from the search)
D_PITCH = 160.0           # jet pitch-circle diameter
AT_TOTAL = 9.85           # mm2 effective throat area (both nozzles)
EPS = 1.66                # nozzle exit / throat area
N_JETS = 2
NOZ_H = 3.0               # channel height (axial), mm

PHI_EXIT = 15.0           # bucket exit lean (deflection 165 deg)
WALL = 1.6
TAB_T = 3.0               # tab thickness (axial) = gap between the wheel plates
PLATE_T = 3.0
BOLT_D = 3.2              # M3 clearance
SHAFT_D, FLAT = 12.0, 0.5


def sizes():
    at_n = AT_TOTAL / CD / N_JETS                       # physical throat area per nozzle
    w_t = at_n / NOZ_H
    a_exit = at_n * EPS
    d_j = math.sqrt(4 * a_exit / math.pi)               # equivalent round jet
    B, L, depth = 3.2 * d_j, 2.8 * d_j, 0.95 * d_j
    m = D_PITCH / d_j
    z = int(round(15 + 0.5 * m))
    S = dict(at_n=at_n, w_t=w_t, w_e=w_t * EPS, d_j=d_j, B=B, L=L, depth=depth, z=z)
    S["depth"] = cup_params(S)[5]
    return S


CUP_K = 1.35              # cup tangential semi-axis / axial semi-axis


def cup_params(S):
    """Ellipsoidal cup, semi-axes (ax, ay, az); its centre sits h outside the bucket face so the rim leans out
    by PHI_EXIT (cup shallower than a half-ellipsoid: no undercut). Returns ax, ay, az, h, x_rim, depth."""
    ax, az = 0.27 * S["B"], 0.45 * S["L"]
    ay = CUP_K * ax
    tphi = math.tan(math.radians(PHI_EXIT))
    lean = lambda h: (h / ay ** 2) / (ax * math.sqrt(1 - (h / ay) ** 2) / ax ** 2)
    lo, hi = 0.0, 0.95 * ay
    for _ in range(60):
        h = 0.5 * (lo + hi)
        lo, hi = (h, hi) if lean(h) < tphi else (lo, h)
    xr = ax * math.sqrt(1 - (h / ay) ** 2)
    return ax, ay, az, h, xr, ay - h


# ------------------------------------------------------------------ geometry
def ellipsoid(occ, c, a):
    s = occ.addSphere(*c, 1.0)
    occ.dilate([(3, s)], *c, *a)
    return (3, s)


def bucket(occ, S, theta=0.0):
    """One bucket at the top (+z) of the wheel, cup face at y = 0 facing -y (towards the jet, which moves +y)."""
    ax, ay, az, h, xr, _ = cup_params(S)
    s = xr + 0.3                                         # cup centres: ridge 0.6 mm wide at the face
    half_w = s + xr + WALL
    t_back = S["depth"] + WALL
    R = D_PITCH / 2
    z_lo, z_hi = R - 0.35 * S["L"], R + 0.65 * S["L"]
    zc = R + 0.10 * S["L"]
    body = occ.addBox(-half_w, 0, z_lo, 2 * half_w, t_back, z_hi - z_lo)
    cups = [ellipsoid(occ, (sx, -h, zc), (ax, ay, az)) for sx in (-s, s)]
    nd = 0.30 * S["L"]
    notch = occ.addBox(-0.6 * S["d_j"], -1, z_hi - nd, 1.2 * S["d_j"], t_back + 2, nd + 1)
    tab_len = 0.6 * S["L"] + 6
    tab = occ.addBox(-TAB_T / 2, 0, z_lo - tab_len, TAB_T, t_back, tab_len + 1)
    blk, _ = occ.fuse([(3, body)], [(3, tab)])
    blk, _ = occ.cut(blk, cups + [(3, notch)])
    holes = [(3, occ.addCylinder(-5, t_back / 2, z_lo - tab_len + f * tab_len, 10, 0, 0, BOLT_D / 2))
             for f in (0.25, 0.70)]
    blk, _ = occ.cut(blk, holes)
    if theta:
        occ.rotate(blk, 0, 0, 0, 1, 0, 0, theta)
    return blk


def bolt_radii(S):
    z_lo = D_PITCH / 2 - 0.35 * S["L"]
    tab_len = 0.6 * S["L"] + 6
    return [z_lo - tab_len + f * tab_len for f in (0.25, 0.70)], z_lo - tab_len, z_lo


def wheel_plate(occ, S, side):
    """side = +1 (x > TAB_T/2, with the hub boss) or -1."""
    radii, r_tab_in, z_lo = bolt_radii(S)
    r_out = z_lo - 0.3
    x0 = TAB_T / 2 if side > 0 else -TAB_T / 2 - PLATE_T
    plate = occ.addCylinder(x0, 0, 0, PLATE_T, 0, 0, r_out)
    parts = [(3, plate)]
    if side > 0:
        boss = occ.addCylinder(-TAB_T / 2, 0, 0, TAB_T + 0.01, 0, 0, 20.0)
        parts, _ = occ.fuse(parts, [(3, boss)])
    tools = []
    for k in range(S["z"]):
        a = 2 * math.pi * k / S["z"]
        for r in radii:
            tools.append((3, occ.addCylinder(-10, -r * math.sin(a) + 0 * 0, r * math.cos(a), 20, 0, 0, BOLT_D / 2)))
    # bucket blocks sit at y in [0, t_back] in their own frame: holes are at y = t_back/2 there
    bore = occ.addCylinder(-20, 0, 0, 40, 0, 0, SHAFT_D / 2 + 0.02)
    keep = occ.addBox(-21, -10, -10, 42, 20, 10 + SHAFT_D / 2 - FLAT)
    dbore = occ.intersect([(3, bore)], [(3, keep)])[0]
    tools += dbore
    for k in range(6):                                   # lightening / balance holes
        a = 2 * math.pi * (k + 0.5) / 6
        rr = 0.5 * (20 + r_tab_in)
        tools.append((3, occ.addCylinder(-20, rr * math.sin(a), rr * math.cos(a), 40, 0, 0, 0.18 * (r_tab_in - 20))))
    return occ.cut(parts, tools)[0]


def wheel(occ, S):
    t_back = S["depth"] + WALL
    out = wheel_plate(occ, S, +1) + wheel_plate(occ, S, -1)
    for k in range(S["z"]):
        b = bucket(occ, S)
        occ.translate(b, 0, -t_back / 2, 0)               # centre the bucket (and its bolt holes) on y = 0
        occ.rotate(b, 0, 0, 0, 1, 0, 0, 2 * math.pi * k / S["z"])
        out += b
    return out


def nozzle_profile(S, n=40):
    """Channel width (radial, z) along y: 30 deg convergent from 3 x throat, throat land, 8 deg divergent."""
    wt, we = S["w_t"], S["w_e"]
    w_in = 3 * wt
    l_c = (w_in - wt) / 2 / math.tan(math.radians(30))
    l_d = max(0.5, (we - wt) / 2 / math.tan(math.radians(8)))
    l_land = 0.5 * wt
    ys = [0, l_c, l_c + l_land, l_c + l_land + l_d]
    ws = [w_in, wt, wt, we]
    return np.array(ys), np.array(ws)


def nozzle_parts(S, case_w):
    """Base block + cover for the nozzle at the top, jet along +y at z = R. Returns builders and the exit y."""
    R = D_PITCH / 2
    r_tip = R + 0.65 * S["L"]
    y_exit = -math.sqrt((r_tip + 3.5) ** 2 - R ** 2)
    ys, ws = nozzle_profile(S)
    plen_l = 12.0
    y0 = y_exit - ys[-1] - plen_l
    blk_w = max(18.0, 3 * S["w_e"] + 12)
    return dict(R=R, r_tip=r_tip, y_exit=y_exit, ys=ys + (y_exit - ys[-1]), ws=ws, y0=y0, plen_l=plen_l, blk_w=blk_w, case_w=case_w)


def nozzle_base(occ, S, N, theta=0.0):
    x_lo, x_split = -N["case_w"] / 2, NOZ_H / 2
    zc = N["R"]
    body = occ.addBox(x_lo, N["y0"] - 8, zc - N["blk_w"] / 2, x_split - x_lo, N["y_exit"] - N["y0"] + 8, N["blk_w"])
    pts = [(N["ys"][i], zc + N["ws"][i] / 2) for i in range(len(N["ys"]))]
    pts += [(N["ys"][i], zc - N["ws"][i] / 2) for i in reversed(range(len(N["ys"])))]
    pts = [(N["y0"], zc + N["ws"][0] / 2)] + pts[:len(N["ys"])] + [(N["y_exit"] + 2, zc + N["ws"][-1] / 2),
                                                                    (N["y_exit"] + 2, zc - N["ws"][-1] / 2)] + pts[len(N["ys"]):] + [(N["y0"], zc - N["ws"][0] / 2)]
    p = [occ.addPoint(x_split - NOZ_H, y, z) for y, z in pts]
    ln = [occ.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
    sf = occ.addPlaneSurface([occ.addCurveLoop(ln)])
    ch = [e for e in occ.extrude([(2, sf)], NOZ_H + 1, 0, 0) if e[0] == 3]
    plen = occ.addCylinder(x_split - NOZ_H, N["y0"] + 5, zc, NOZ_H + 1, 0, 0, 5.0)
    tools = ch + [(3, plen)]
    for (yy, zz) in bolt_pattern(N):
        tools.append((3, occ.addCylinder(x_lo - 1, yy, zz, N["case_w"] + 2, 0, 0, 3.4 / 2)))
    for (yy, zz) in mount_holes(N):
        tools.append((3, occ.addCylinder(x_lo - 1, yy, zz, 9, 0, 0, 2.5 / 2)))
    tools.append((3, occ.addCylinder(-50, 0, 0, 100, 0, 0, N["r_tip"] + 1.5)))   # keep out of the bucket path
    out = occ.cut([(3, body)], tools)[0]
    if theta:
        occ.rotate(out, 0, 0, 0, 1, 0, 0, theta)
    return out


def block_corner_r(N):
    return max(math.hypot(y, N["R"] + s * N["blk_w"] / 2) for y in (N["y0"] - 8, N["y_exit"]) for s in (-1, 1))


def bolt_pattern(N):
    """M3 through-bolts: side plate - cover - base - side plate (they also clamp the cover on)."""
    zc, hw = N["R"], N["blk_w"] / 2 - 3
    pts = [(y, zc + s * hw) for y in np.linspace(N["y0"] - 4, N["y_exit"] - 4, 3) for s in (-1, 1)]
    return [(y, z) for y, z in pts if math.hypot(y, z) > N["r_tip"] + 1.5 + 3.5]


def mount_holes(N):
    return []


def nozzle_cover(occ, S, N, theta=0.0):
    x_split, x_hi = NOZ_H / 2, N["case_w"] / 2
    zc = N["R"]
    body = occ.addBox(x_split, N["y0"] - 8, zc - N["blk_w"] / 2, x_hi - x_split, N["y_exit"] - N["y0"] + 8, N["blk_w"])
    tools = [(3, occ.addCylinder(x_split - 1, y, z, 30, 0, 0, 3.4 / 2)) for (y, z) in bolt_pattern(N)]
    tools.append((3, occ.addCylinder(x_split - 1, N["y0"] + 5, zc, 30, 0, 0, 11.1 / 2)))  # 1/4 NPT tap drill
    for (yy, zz) in mount_holes(N):
        tools.append((3, occ.addCylinder(x_hi - 8, yy, zz, 9, 0, 0, 2.5 / 2)))
    tools.append((3, occ.addCylinder(-50, 0, 0, 100, 0, 0, N["r_tip"] + 1.5)))
    out = occ.cut([(3, body)], tools)[0]
    if theta:
        occ.rotate(out, 0, 0, 0, 1, 0, 0, theta)
    return out


SIDE_T = 10.0


def r_case(S, N):
    return max(D_PITCH / 2 + 0.65 * S["L"] + 12, block_corner_r(N) + 8)


def side_plate(occ, S, N, side):
    """Housing side plate; side = +1 carries the through bearing (shaft end), -1 the blind bearing pocket."""
    r_tip = D_PITCH / 2 + 0.65 * S["L"]
    rc = r_case(S, N)
    x0 = N["case_w"] / 2 if side > 0 else -N["case_w"] / 2 - SIDE_T
    body = [(3, occ.addCylinder(x0, 0, 0, SIDE_T, 0, 0, rc))]
    x_in = N["case_w"] / 2 if side > 0 else -N["case_w"] / 2 - 8.0      # bearing pocket 8 deep from the inner face
    tools = [(3, occ.addCylinder(x_in, 0, 0, 8.0, 0, 0, 14.02))]
    if side > 0:
        tools.append((3, occ.addCylinder(x0 - 1, 0, 0, SIDE_T + 2, 0, 0, 7.0)))
    else:
        tools.append((3, occ.addCylinder(x_in - 1.5, 0, 0, 2.0, 0, 0, 7.0)))   # relief behind the bearing
    for k in range(8):                                   # exhaust windows: the air leaves the buckets sideways
        a = 2 * math.pi * (k + 0.5) / 8
        if abs(math.cos(a)) > 0.85:
            continue                                     # keep solid where the nozzle blocks sit (top/bottom)
        rr = 0.5 * (30 + r_tip)
        tools.append((3, occ.addCylinder(x0 - 1, rr * math.sin(a), rr * math.cos(a), SIDE_T + 2, 0, 0,
                                         0.32 * (r_tip - 30))))
    for th in (0.0, math.pi):
        for (yy, zz) in bolt_pattern(N):
            y, z = yy * math.cos(th) - zz * math.sin(th), yy * math.sin(th) + zz * math.cos(th)
            tools.append((3, occ.addCylinder(x0 - 1, y, z, SIDE_T + 2, 0, 0, 3.4 / 2)))
    for (y, z) in post_positions(S, N):
        tools.append((3, occ.addCylinder(x0 - 1, y, z, SIDE_T + 2, 0, 0, 6.4 / 2)))
    return occ.cut(body, tools)[0]


def post_positions(S, N):
    rc = r_case(S, N)
    return [((rc - 7) * math.sin(a), (rc - 7) * math.cos(a)) for a in np.radians([60, 120, 240, 300])]


def spacer(occ, S, N, side):
    a, b = 4.5, N["case_w"] / 2
    x0 = a if side > 0 else -b
    o = occ.addCylinder(x0, 0, 0, b - a, 0, 0, 8.0)
    i = occ.addCylinder(x0 - 1, 0, 0, b - a + 2, 0, 0, SHAFT_D / 2 + 0.1)
    return occ.cut([(3, o)], [(3, i)])[0]


def build(path, fn, stl=None, mesh_size=1.0):
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add(path.stem)
    occ = gmsh.model.occ
    fn(occ)
    occ.synchronize()
    vols = gmsh.model.getEntities(3)
    vol = sum(occ.getMass(3, t) for _, t in vols)
    bb = gmsh.model.getBoundingBox(-1, -1)
    gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
    gmsh.write(str(path))
    if stl is not None:
        gmsh.option.setNumber("Mesh.MeshSizeMax", mesh_size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.05)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16)
        gmsh.option.setNumber("Mesh.Binary", 1)
        gmsh.model.mesh.generate(2)
        gmsh.write(str(stl))
    gmsh.finalize()
    return dict(solids=len(vols), volume_cm3=round(vol / 1e3, 3),
                size_mm=[round(bb[3] - bb[0], 1), round(bb[4] - bb[1], 1), round(bb[5] - bb[2], 1)])


if __name__ == "__main__":
    if len(sys.argv) > 2:
        res = json.load(open(sys.argv[1]))[sys.argv[2]]["design"]
        D_PITCH, AT_TOTAL, EPS = res["d_mean"] * 1e3, res["at1"] * 1e6, res["eps1"]
    tag = sys.argv[2] if len(sys.argv) > 2 else "pelton"
    S = sizes()
    t_back = S["depth"] + WALL
    case_w = max(S["B"] + 2 * 6, 2 * (TAB_T / 2 + PLATE_T) + 10, 24.0)
    case_w = math.ceil(case_w)
    N = nozzle_parts(S, case_w)
    out = HERE / "cad_pelton" / tag
    for sub in ("print", "cnc"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    rep = dict(design=dict(D_pitch=D_PITCH, throat_total_eff_mm2=AT_TOTAL, eps=EPS, jets=N_JETS, **{k: round(v, 3) for k, v in S.items()},
                           cup=[round(v, 3) for v in cup_params(S)], case_width=case_w, nozzle_exit_y=round(N["y_exit"], 2)))
    def lay_flat_bucket(occ):           # print: cup face up (no undercut)
        b = bucket(occ, S)
        occ.rotate(b, 0, 0, 0, 1, 0, 0, -math.pi / 2)   # cup opening (-y) -> +z: no supports
        return b
    jobs = {
        "bucket": (lambda occ: bucket(occ, S), lay_flat_bucket),
        "wheel_plate_hub": (lambda occ: wheel_plate(occ, S, +1), None),
        "wheel_plate": (lambda occ: wheel_plate(occ, S, -1), None),
        "nozzle_base": (lambda occ: nozzle_base(occ, S, N), None),
        "nozzle_cover": (lambda occ: nozzle_cover(occ, S, N), None),
        "side_plate_shaft_end": (lambda occ: side_plate(occ, S, N, +1), None),
        "side_plate_blind": (lambda occ: side_plate(occ, S, N, -1), None),
        "spacer": (lambda occ: spacer(occ, S, N, +1), None),
    }
    for name, (fn, fn_print) in jobs.items():
        r = build(out / "cnc" / f"{name}.step", fn)
        rp = build(out / "print" / f"{name}.step", fn_print or fn, stl=out / "print" / f"{name}.stl",
                   mesh_size=0.4 if name == "bucket" else 1.5)
        rep[name] = dict(cnc=r, print=rp)
        print(name, r, flush=True)

    def assembly(occ):
        wheel(occ, S)
        for th in (0.0, math.pi):
            nozzle_base(occ, S, N, th)
            nozzle_cover(occ, S, N, th)
        side_plate(occ, S, N, +1)
        side_plate(occ, S, N, -1)
        spacer(occ, S, N, +1); spacer(occ, S, N, -1)
        occ.addCylinder(-case_w / 2 - 8, 0, 0, case_w + 8 + SIDE_T + 40, 0, 0, SHAFT_D / 2)
        for (y, z) in post_positions(S, N):
            occ.addCylinder(-case_w / 2 - SIDE_T - 3, y, z, case_w + 2 * SIDE_T + 6, 0, 0, 3.0)
    rep["assembly"] = build(out / "pelton_assembly.step", assembly)
    print("assembly", rep["assembly"])
    json.dump(rep, open(out / "pelton_report.json", "w"), indent=1)
