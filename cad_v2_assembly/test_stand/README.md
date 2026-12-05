# Printed test stand (iteration 1)

This replaces the v2 metal feet and base plate. The tie-rod nuts stay tight on the aluminium plates. The stand only cradles the housing, so no plastic sits inside the tie-rod clamp stack, where it would creep and loosen the O-ring seal.

| File | Qty | Print orientation | Bed footprint |
|---|---|---|---|
| `stl/STAND_cradle_x1.stl` | 1 | flange down, as exported | 160 x 300 x 105 mm |
| `stl/STAND_cap_inlet_x1.stl` | 1 | flat, as exported | 290 x 180 x 15 mm |
| `stl/STAND_cap_exhaust_x1.stl` | 1 | flat, as exported | 290 x 180 x 15 mm |

## How it fits
- **Cradle:** a saddle, R125.5, under all four Ø250 plate rims, from x -15 to 76.5 (inlet face to exhaust face). There's 0.5 mm radial clearance; line the seat with 1 mm rubber or foam tape.
- **Caps:** each clamps over the top of one end plate (inlet plate x -15..0, exhaust plate x 61.5..76.5). They're held by 2 M6 bolts per cap at z = ±132.
- **Bolt holes:** the cradle has Ø5.2 × 25 pilot holes for M6 heat-set inserts, or tap them. The caps have Ø6.6 clearance holes.
- **Base flange:** 160 x 300 x 10, with 4 slots 9 wide (30 travel, along z) for bench bolts or clamps.
- **Interference check:** clear against the plates, rings, plenum cover, tie rods, nuts and the exhaust deflector.

## Print suggestion
- PETG (or SLS nylon), 4-5 walls, 15-25% gyroid infill, 0.2-0.28 mm layers.
- **Fit check first:** slice the cradle with a cut so you only print a ~15 mm slab of the seat. Check it against a real plate before the full print.

## Hardware
- 4 x M6 x 40 bolts + washers
- 4 x M6 heat-set inserts (or tap Ø5.2)
- 1 mm rubber or foam tape for the seat
- 4 bench bolts or clamps
