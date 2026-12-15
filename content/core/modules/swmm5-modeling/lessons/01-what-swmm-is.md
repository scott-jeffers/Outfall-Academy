---
id: what-swmm-is
title: What SWMM is and when to use it
minutes: 8
sources:
  - id: epa-swmm
  - id: swmm-users-manual-5-1
    section: "Ch. 1"
    note: introduction and capabilities
---
**SWMM**, the Storm Water Management Model, is EPA's dynamic rainfall-runoff and drainage
simulation model. It has been developed since the early 1970s; the current generation, SWMM 5,
is a public-domain engine with a Windows interface, and the 5.2 series is the current EPA release (5.2.4 at this writing; check EPA for updates).
In this course "SWMM" always means the model.

### What it simulates

- **Runoff** from subcatchments, with surface storage, infiltration, groundwater and snowmelt.
- **Routing** of that runoff through pipes, channels, storage units, pumps, orifices, weirs and
  outlets, including backwater, surcharge and flow reversal with dynamic wave routing.
- **Water quality**: pollutant buildup, washoff, treatment and transport.
- **Low impact development (LID) controls** such as bioretention, permeable pavement, rain
  barrels and green roofs.

It can run a single design storm or a continuous record of years of rainfall.

### When it is the right tool

| Question | SWMM is a good fit when... |
|---|---|
| Will this pipe network flood in the design storm? | Backwater, surcharge or looped networks matter |
| Does this detention pond control peak flow? | You need level-pool routing through a staged outlet |
| How do LID practices change runoff over a year? | You need continuous simulation |
| What is the peak flow from a single small area? | A simpler method may be allowed and enough |

Many local design manuals list SWMM among acceptable software. Your regional module covers what
yours requires.
