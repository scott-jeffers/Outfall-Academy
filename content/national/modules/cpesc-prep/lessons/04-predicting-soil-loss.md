---
id: predicting-soil-loss
title: Predicting soil loss with RUSLE
minutes: 30
sources:
  - id: cfr-7-610-12
    section: "(a)-(c)"
  - id: ars-rusle2-overview
    note: four factors, unit plot, land use as the factor most easily changed
  - id: epa-erosivity-waiver-factsheet
    section: "How do I compute the R factor for my project?; worked examples"
  - id: epa-cgp-2022-text
    section: "Part 9.6.1 (New Mexico conditions)"
    pages: "73-74"
  - id: envirocert-cpesc-jta
    section: "Exam blueprint, SAOP 4"
    pages: "1-45"
---
Predicting soil loss is 10 to 13 percent of the CPESC exam. ECI's blueprint asks you to
**calculate** potential soil loss and **use the result** to design controls.

### The equation

Federal regulation (7 CFR 610.12) gives the same form for the Universal Soil Loss Equation (USLE)
and the Revised USLE (RUSLE):

```
A = R × K × LS × C × P
```

| Factor | What it is (7 CFR 610.12) |
|---|---|
| **A** | Average annual soil loss from **sheet and rill erosion**, in **tons per acre** |
| **R** | Rainfall erosivity: the energy and intensity of storms |
| **K** | Soil erodibility under a standard condition. RUSLE adjusts it for freezing, thawing and soil moisture. |
| **LS** | Slope length and steepness |
| **C** | Cover and management |
| **P** | Support practices (in farming: contouring, stripcropping, buffer strips, terraces) |

Two limits to remember: **A covers sheet and rill erosion only**, not gullies or channels, and it
is an **average** over time, not a single storm.

### What each factor means on a site

USDA's Agricultural Research Service explains RUSLE2, the current computer version, in terms of
four site features:

- **Climate (R).** Choosing a location sets the erosivity, rainfall and temperature.
- **Soil (K).** Erodibility is measured on a standard **unit plot**: 72.6 ft long, on a 9 percent
  slope, kept bare and tilled up and down the slope. RUSLE2 can estimate K for highly disturbed
  construction soils.
- **Topography (LS).** Slope length, steepness and shape.
- **Land use (C and P).** ARS calls land use the single most important factor, because it is the
  one you can most easily change.

That last point is the designer's lever. R and K come with the site. Grading changes LS. Cover
(C) and practices (P) are what the erosion control plan controls.

### R for a construction window

A construction project rarely lasts a full year, and rain energy is not spread evenly through
the year. EPA's erosivity waiver fact sheet shows how to find R for just the construction period:

1. Note the start and end dates of disturbance.
2. Find the site's **erosivity index (EI) zone** on EPA's map.
3. In the **EI table**, read the cumulative percent of annual EI at each date. The difference is
   the share of the year's erosivity that falls in the window.
4. Read the site's **annual R** from the **isoerodent map**.
5. Multiply: R for the window = share × annual R.

Under the federal Phase II rule, a permitting authority may waive permit requirements for a
**small construction site** (it isn't available above 5 acres) whose R for the window is **less
than 5**. This is the **rainfall erosivity waiver**. Permitting authorities can set a lower
threshold, suspend the waiver in sensitive watersheds or not offer it at all. EPA notes RUSLE2 as
an acceptable alternative way to compute R. If work runs past the end date, the operator must
recalculate.

### Worked example

The factor values below are invented for practice. Real values come from the maps, soil survey
and tables for your site.

A bare graded slope has annual R = 150, K = 0.30, LS = 2.0. Bare soil with no support practice:
C = 1.0, P = 1.0.

```
A = 150 × 0.30 × 2.0 × 1.0 × 1.0 = 90 tons/acre/year
```

Construction runs through a window holding 30 percent of the year's erosivity, so R for the
window is 0.30 × 150 = 45:

```
A(window) = 45 × 0.30 × 2.0 × 1.0 × 1.0 = 27 tons/acre
```

Now suppose a cover practice brings C down to 0.10 (also an invented value):

```
A(window) = 45 × 0.30 × 2.0 × 0.10 × 1.0 = 2.7 tons/acre
```

Because the equation is a product, cutting any one factor by 90 percent cuts the predicted loss by
90 percent. And as ARS notes, cover and practices are the factors **most easily changed**.

### Why it matters for the plan

Some permits make soil loss prediction a requirement. EPA's CGP conditions for New Mexico require
BMPs for sites over 5 acres to be chosen with a soil loss model (it names SEDCAD, RUSLE, SEDIMOT
and MULTISED) or an equivalent tool.

> **Exam habit:** know what each letter stands for, which ones a designer can change, and how to
> scale R to a construction window. Practice the arithmetic by hand.
