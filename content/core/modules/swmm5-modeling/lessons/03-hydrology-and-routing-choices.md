---
id: hydrology-and-routing-choices
title: Hydrology and routing choices
minutes: 15
sources:
  - id: swmm-users-manual-5-1
    section: "Ch. 3 and Ch. 8"
    note: infiltration and flow routing options; analysis options
  - id: swmm-reference-hydrology
    note: infiltration methods
  - id: swmm-reference-hydraulics
    note: flow routing methods
---
### Infiltration methods

| Method | Inputs | Notes |
|---|---|---|
| Horton, modified Horton | Max and min rates, decay constant, drying time | Empirical; easy to calibrate |
| Green-Ampt, modified Green-Ampt | Suction head, saturated conductivity, initial deficit | Physically based; ties to soil data |
| Curve Number | NRCS curve number, drying time | Familiar from TR-55; matches local practice where CN is required |

Pick the method your reviewing agency accepts and that you can support with data. Many manuals
restrict which loss methods may be used.

### Flow routing methods

| Method | What it handles | When to use |
|---|---|---|
| Steady flow | Translates hydrographs with no attenuation | Quick screening only |
| Kinematic wave | Attenuation and storage in conduits; no backwater | Dendritic systems without downstream control |
| Dynamic wave | Backwater, surcharge, pressurized flow, flow reversal, looped networks | Design and analysis of real pipe systems and ponds with tailwater |

Dynamic wave is the most complete and the most demanding: it needs short routing time steps
(often seconds) and well-connected geometry, or it becomes unstable.

### Time steps

- **Wet weather runoff step**: how often runoff is computed during rain. It must be short enough
  to resolve the peak of the storm.
- **Routing step**: for dynamic wave, small enough for stability; SWMM can vary it automatically.
- **Reporting step**: how often results are saved. A long reporting step can hide the true peak.

### Design storms

SWMM routes whatever rainfall you give it. For design storms, build the hyetograph your agency
requires (for example a 24-hour distribution with depths from NOAA Atlas 14) as a time series and
attach it to the rain gage.
