---
id: quantifying-loads
title: Quantifying pollutant loads and soil loss
minutes: 25
sources:
  - id: envirocert-cpswq-manual-toc
    section: "Sections 7 and 8 (contents)"
  - id: nydec-simple-method
    section: "Background"
  - id: stormwater-atlas-model-manual
    section: "3.3, 4.2"
    note: adapted under CC BY 4.0 (Stormwater Atlas, Model Stormwater Design Manual, draft 0.10); draft values, not adopted rules
  - id: cfr-7-610-12
    section: "(a)-(c)"
  - id: cfr-40-130-2
    section: "(h)-(i)"
---
"Quantification" means putting numbers on pollution: how many pounds of a pollutant leave a
site in a year, and how many a BMP removes. TMDLs can be expressed as mass per time (40 CFR
130.2), so an MS4 manager with a TMDL needs this math.

### Load = concentration × volume

A load is a concentration times a volume of water. The **Simple Method**, which New York's
Department of Environmental Conservation uses in its load reduction calculator, estimates the annual load from a drainage
area:

```
L = 0.226 × R × C × A
R = P × Pj × Rv
```

| Term | Meaning |
|---|---|
| L | Annual load, **lb/year** |
| R | Annual runoff, **inches** |
| C | Pollutant concentration in runoff, **mg/L** |
| A | Area, **acres** |
| 0.226 | Unit conversion factor |
| P | Annual rainfall, inches |
| Pj | Fraction of rainfall that produces runoff, **usually 0.9** |
| Rv | Runoff coefficient, **0.05 + 0.009 × I** (I = percent impervious) |

**Example** (invented values). A 20-acre commercial area is 70 percent impervious, gets 45 in of
rain a year, and its runoff averages 0.3 mg/L total phosphorus.

```
Rv = 0.05 + 0.009 × 70 = 0.68
R  = 45 × 0.9 × 0.68  = 27.5 in
L  = 0.226 × 27.5 × 0.3 × 20 = 37 lb of phosphorus per year
```

**Removal.** If a BMP treating that area removes 50 percent of the phosphorus, the load reduction
is 0.5 × 37 = about 19 lb a year.

Fig. 1 compares the two common ways to get the concentration: a grab sample from one moment or a flow-weighted composite over the storm.

!!! figure "grab-vs-composite-sampling"

### Performance targets

The model manual (a draft) proposes that the part of the water-quality volume that can't be
retained be treated to remove at least **80 percent of total suspended solids**, the most common
target in U.S. manuals. States with impaired waters may set higher targets or add nutrient
targets.

### Soil loss on construction sites

The review manual's construction section covers erosion prediction with **RUSLE**, which federal
regulation writes as **A = R × K × LS × C × P**: average annual sheet and rill soil loss in tons
per acre (7 CFR 610.12). Lesson 4 of the *CPESC prep* course has the factors and a worked example.

> **Where states differ:** states can set their own loading inputs and BMP removal credits. New
> York's calculator, for example, assigns its own efficiencies from its state design manual. Use
> your state's values when you report loads.
