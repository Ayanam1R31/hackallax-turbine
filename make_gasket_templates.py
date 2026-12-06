"""1:1 SVG cutting templates for the 0.8 mm gasket sheet -> PRINT_READY/gaskets/*.svg (print at 100 %, check the 50 mm bar)."""
import make_print_ready as pr
import make_full_cad as mf

OUT = pr.OUT / "gaskets"


def svg(name, w, h, body, note):
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}">\n'
         f'<g fill="none" stroke="black" stroke-width="0.2">\n{body}</g>\n'
         f'<line x1="5" y1="{h-5}" x2="55" y2="{h-5}" stroke="black" stroke-width="0.5"/>'
         f'<text x="5" y="{h-7}" font-size="3.5" font-family="sans-serif">50 mm check bar | {note}</text>\n</svg>\n')
    (OUT / f"{name}.svg").write_text(s)


def rrect(x0, y0, x1, y1, r):
    return (f'<rect x="{x0:.2f}" y="{y0:.2f}" width="{x1-x0:.2f}" height="{y1-y0:.2f}" rx="{r}" ry="{r}"/>\n')


c = pr.TOL["fit_side"]
ro, ri = mf.RING_RO + 0.2 + c - 0.2, mf.RING_RI - 0.2 - c + 0.2
m = 8
svg("gasket_ring_x6", 2 * ro + 2 * m, 2 * ro + 2 * m + 12,
    f'<circle cx="{ro+m}" cy="{ro+m}" r="{ro:.2f}"/>\n<circle cx="{ro+m}" cy="{ro+m}" r="{ri:.2f}"/>\n',
    f"casing-ring gasket, cut 6: OD {2*ro:.1f} ID {2*ri:.1f}")

y0, y1, z0, z1 = mf.plenum_outline()
M = mf.COVER_M
oy, oz = -(y0 - M) + m, -(z0 - M) + m
b = rrect(y0 - M + oy, z0 - M + oz, y1 + M + oy, z1 + M + oz, 5.0) + rrect(y0 + oy, z0 + oz, y1 + oy, z1 + oz, 3.0)
b += "".join(f'<circle cx="{y+oy:.2f}" cy="{z+oz:.2f}" r="{5.7/2}"/>\n' for (y, z) in mf.cover_bolts())
svg("gasket_plenum_cover_x1", (y1 + M) - (y0 - M) + 2 * m, (z1 + M) - (z0 - M) + 2 * m + 14, b,
    "plenum cover gasket (face the cover side up as drawn)")

wo, wi = pr.BRG_OD / 2 - 0.3, (pr.SPACER_OD + pr.TOL["shaft_pass"]) / 2 + 0.25
b = "".join(f'<circle cx="{m + wo + k*(2*wo+6):.2f}" cy="{m+wo}" r="{r:.2f}"/>\n' for k in range(2) for r in (wo, wi))
svg("gasket_seal_washer_x2", 4 * wo + 6 + 2 * m + 30, 2 * wo + 2 * m + 12, b,
    f"seal-bearing washers, cut 2: OD {2*wo:.1f} ID {2*wi:.1f}")
print(f"ring OD {2*ro:.2f} ID {2*ri:.2f}; washer OD {2*wo:.2f} ID {2*wi:.2f}")
