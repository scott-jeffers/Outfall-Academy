---
id: streams-and-hydrology
title: Streams, watershed hydrology and hydraulics
minutes: 25
sources:
  - id: envirocert-cpswq-manual-toc
    section: "Sections 5 and 6 (contents)"
  - id: epa-caddis-urbanization
    section: "Hydrology; Physical habitat"
  - id: stormwater-atlas-model-manual
    section: "3.4-3.6, 4.4-4.6, 8.3.2"
    note: adapted under CC BY 4.0 (Stormwater Atlas, Model Stormwater Design Manual, draft 0.10); draft values, not adopted rules
---
### What development does to streams

EPA's CADDIS urbanization module summarizes decades of studies. Paving and piping a watershed
changes how water reaches streams:

- **Less infiltration and more surface runoff** from impervious surfaces.
- **Faster delivery** to streams through storm drains.
- **Less evapotranspiration** where vegetation is removed.

The stream responds. Commonly reported effects include **more frequent and larger high flows**,
**flashier** flows that rise and fall quickly, and **shorter lag time** between rain and the peak.
Effects on baseflow vary from stream to stream.

### Channels change too

CADDIS describes a two-stage pattern:

1. **Early in development**, disturbed soil raises the sediment supply, and channels fill in
   (aggradation).
2. **Later**, with more pavement and higher flows but less sediment, channels **cut down (incise)
   and widen**.

Urban streams also tend to have less woody debris, simpler habitat and more piping and burial.
This is why permits ask for **channel protection**, not just peak control. The Stormwater Atlas
model manual (a draft) proposes **24 hours of extended detention** of the 1-year, 24-hour storm for
channel protection, plus **peak control** for the 2- and 10-year storms and safe passage of the
100-year storm.

### Hydrology you should be able to do

The review manual teaches NRCS's TR-55 method. Lesson 5 of the *CPESC prep* course walks through
the rational method, time of concentration and water-quality volume. The pieces most often
tested:

- **Time of concentration** by segments: sheet flow (the draft limits it to **100 ft**), shallow
  concentrated flow, then channel flow.
- **Curve numbers**: **CN 98** for directly connected impervious area. Compute impervious and
  pervious runoff separately where impervious cover exceeds 10 percent.
- **NRCS unit hydrograph**: peak rate factor **484**, with **lag = 0.6 Tc**.

### Hydraulics: pipe capacity

The draft gives Manning's equation for a pipe flowing full:

```
Q = (0.463 / n) × D^2.67 × S^0.5        (Q in cfs, D in ft, S in ft/ft)
```

with **n = 0.013** for concrete and smooth plastic pipe.

**Example** (invented values): an 18 in (1.5 ft) concrete pipe on a 1 percent slope.

```
Q = (0.463 / 0.013) × 1.5^2.67 × 0.01^0.5
  = 35.6 × 2.95 × 0.1
  ≈ 10.5 cfs
```

> **Rainy's field tip:** a stream with raw, vertical banks and exposed tree roots is telling you
> about its watershed's runoff. Photograph it. It's evidence for the post-construction program.
