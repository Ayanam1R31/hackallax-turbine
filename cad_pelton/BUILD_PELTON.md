# Pelton wheel for the 225 psi blowdown

Built by `make_pelton_cad.py` from the 1-D search in `pelton_search.py`. The search results are in
`results_pelton.json` and `results_pelton_20k.json`. All sizes are in mm. The axis is x and the wheel
mid-plane is x = 0. The wheel turns so that at the top the buckets move +y, the same way the top jet points.

## How it compares (same tank, hose, generator and losses; best of each family)

| Design | 30 s average | Best 1 s | Wheel | Max rpm | Belt | Load |
|---|---|---|---|---|---|---|
| **Pelton, aluminium wheel** (`pelton_alu_b85/`) | **831 W** (739 W if bucket ψ 0.70) | 1422 W | Ø145 pitch | 20,000 | 1:10 | 13.3 Ω |
| Pelton, printed wheel (`pelton_plastic_b85/`) | 584 W (526 W at ψ 0.70) | 1087 W | Ø160 pitch | 10,600 | 1:4.7 | 22.5 Ω |
| 3-stage turbine, printed rotors (`../cad_full/`) | 821–1005 W | 1419–1703 W | Ø152 | 11,800 | 1:6.4 | 10 Ω |

**The 3-stage turbine is still the stronger entry.**
- A Pelton takes the whole tank pressure in one jet. The jet leaves at about 500 m/s, and a bucket only extracts it well when it moves at about half that speed.
- A printed wheel is limited to about 90 m/s.
- An aluminium wheel runs at 150 m/s here. Going faster needs more than 20,000 rpm, which is past the bearings and the belt.
- The aluminium Pelton roughly matches the 3-stage turbine's pessimistic case.
- The Pelton is much simpler to build, and its housing holds no pressure.

## Construction (3-axis CNC, or printed without supports)
- **Buckets (37 or 39):**
  - Two ellipsoidal cups with a 0.6 mm splitter ridge, cut 15° shallower than a half-ellipsoid. The air leaves at 165°, and the cups have no undercut.
  - On a 3-axis mill: mill the cups with a Ø3 or Ø2 ball end mill, straight down into the open face. Profile the outline from the same side. Face the flat back.
  - Printing: the STL is laid cup-up, so no supports are needed.
  - Each bucket has a notch at the tip to let the jet reach the next bucket, and a 3 mm root tab with 2 × M3 holes.
- **Wheel:**
  - Two flat 3 mm plates. The hub plate has a 3 mm boss that sets the gap the bucket tabs sit in.
  - The bore is D-shaped (Ø12 with a 0.5 mm flat), with 2 × M3 bolts per bucket.
  - The six large holes are for lightening and balancing.
- **Nozzles (2, opposite each other):**
  - A rectangular convergent-divergent channel, 3 mm tall, milled into the base block.
    - Aluminium wheel: throat 1.86 mm wide, exit 2.91 mm wide (area ratio 1.56).
    - Printed wheel: throat 1.72 mm wide, exit 2.86 mm wide.
    - Both include Cd 0.955.
  - A bolted cover closes the channel and carries the 1/4 NPT inlet (tap drill 7/16").
  - Feed both nozzles from the hose QD through a 1/4 NPT tee and two short hoses or pipes.
  - Four M3 through-bolts clamp side plate, cover, base and the other side plate. Use a thin gasket or sealant on the cover joint.
  - **The nozzle blocks must be aluminium or brass.** They hold up to 225 psig.
- **Housing:**
  - Two 10 mm side plates, each with a 6001 bearing pocket (blind on one side, through on the shaft end) and exhaust windows.
  - Four M6 tie posts.
  - The air leaves the buckets sideways at about 1 atm, so the side plates can be printed.
  - Add a printed band or a sheet-metal hoop around the outside as a shield. It catches the exhaust spray and any loose bucket.

## Notes
- Throat width tolerance is ±0.03 mm. The two nozzles together set the air flow.
- **Aluminium wheel at 20,000 rpm:**
  - That's the limit of the 6001-2RS bearings. Use 6001-2Z/ZZ (shields) with high-speed grease, or open bearings.
  - Balance the wheel dynamically if you can, and at least statically.
  - Each bucket pulls about 470 N outward. Use 12.9 M3 bolts with nylock nuts.
- **Belt:**
  - 1:10 from 20,000 rpm. For example HTD 5M, 15T turbine / 150T Baldor. That's a big generator pulley, so two belt stages (1:3.2 × 1:3.2) may be easier.
  - The printed-wheel version needs only 1:4.7.
- **Never run without the load connected.** With no load the wheel runs away toward about twice the speed.
