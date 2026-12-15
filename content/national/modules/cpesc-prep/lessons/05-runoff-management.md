---
id: runoff-management
title: Runoff management and the hydrology behind it
minutes: 25
sources:
  - id: envirocert-cpesc-jta
    section: "Exam blueprint, SAOP 3 and 5"
    pages: "1-44 to 1-45"
  - id: epa-cgp-2022-text
    section: "Parts 2.1.1, 2.2.2, 2.2.11, 2.2.12"
    pages: "10-16"
  - id: stormwater-atlas-model-manual
    section: "4.2-4.6"
    note: adapted under CC BY 4.0 (Stormwater Atlas, Model Stormwater Design Manual, draft 0.10); draft values, not adopted rules
  - id: epa-bmp-menu-construction
    section: "Check Dams"
---
Runoff management is 9 to 12 percent of the exam. ECI frames it as understanding **drainage
patterns**, managing **run-on, on-site runoff and discharges**, and working drainage designs into
the erosion and sediment control plan. Site planning (domain 3) adds the hydrologic cycle,
the factors that affect runoff, and reading hydrology calculations done by a licensed
professional.

### What the permit asks

EPA's 2022 CGP sets the goals that runoff controls serve:

- Design for the site's **rainfall** and its **run-on and runoff**, and control stormwater
  **volume, velocity and peak flow** to limit erosion at and near discharge points (Part 2.1.1).
- Direct stormwater to **vegetated areas** to increase infiltration and filtering, unless the
  geology (karst, for example) makes infiltration inadvisable or the site makes it infeasible
  (Part 2.2.2).
- Control **peak flow and total volume** to limit channel and streambank erosion and scour near
  discharge points. EPA's examples include check dams, sediment traps and velocity dissipation
  devices along channels and at the outfall (Part 2.2.11).

**Run-on** is water from off the site. Diverting clean run-on around disturbed ground means less
water crossing bare soil and less water for sediment controls to treat.

### Methods you should be able to read

The Stormwater Atlas model manual (a draft) summarizes the methods most state manuals use. Your
state or local manual governs; use these to understand the calculations.

**Rational method** for peak flow, on drainage areas up to about 200 acres:

```
Q = Cf × C × i × A        (Q in cfs, i in in/h, A in acres)
```

- **C** is the runoff coefficient. The draft uses **0.90 for pavement and roofs**.
- **i** is the rainfall intensity for a duration equal to the **time of concentration (Tc)**.
- **Cf** is a frequency factor for big storms: **1.1, 1.2 and 1.25** for the 25-, 50- and
  100-year storms, with **Cf × C never above 1.0**.

**Time of concentration** is the travel time along the hydraulically longest path, added up
segment by segment: **sheet flow** (limited to **100 ft** in the draft), then **shallow
concentrated flow**, then channel or pipe flow. The draft uses no Tc shorter than **5 minutes**.

**NRCS curve numbers** for runoff volume and hydrographs: **CN 98** for directly connected
impervious area. Where impervious cover is more than 10 percent, compute impervious and pervious
runoff **separately**, because a single weighted CN understates small-storm runoff.

**Water-quality volume**, the "unified sizing formula":

```
WQv = P × Rv × A / 12        Rv = 0.05 + 0.009 × I
```

with WQv in acre-feet, P the design rainfall (in), A in acres and I the percent impervious.

### Worked examples

These inputs are invented for practice.

**Peak flow.** A 2-acre paved lot, C = 0.90, 10-year intensity at Tc of 5 in/h:

```
Q = 1.0 × 0.90 × 5 × 2 = 9.0 cfs
```

For the 100-year storm, Cf × C = 1.25 × 0.90 = 1.125, which is capped at 1.0. With an intensity
of 8 in/h: Q = 1.0 × 8 × 2 = 16 cfs.

**Water-quality volume.** 10 acres, 50 percent impervious, P = 1.0 in:

```
Rv  = 0.05 + 0.009 × 50 = 0.50
WQv = 1.0 × 0.50 × 10 / 12 = 0.42 acre-feet (about 18,000 cubic feet)
```

### Controlling velocity in channels

Concentrated flow is where erosion accelerates. EPA's check dam fact sheet gives two placement
rules worth knowing: span the channel **bank to bank with the center lower** than the edges, so
water flows over the middle; and in a series, space dams so the **crest of the downstream dam is
level with the toe of the one upstream**.

> **Exam habit:** CPESC asks you to *read and apply* hydrology done by a licensed professional,
> not to replace it. Know what each input means, what raises or lowers the answer, and how the
> result sizes a control.
