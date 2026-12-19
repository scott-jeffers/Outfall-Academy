---
id: modeling-in-falls-church
title: Modeling a Falls Church drainage area
minutes: 12
sources:
  - id: noaa-atlas14-falls-church
  - id: usgs-01652620
  - id: fc-watersheds-layer
  - id: fc-aging-infrastructure-page
  - id: fc-stormwater-permit-guide-2016
    pages: "2, 6"
  - id: openfema-nfip-claims
---
Falls Church is small, built out and drained mostly by pipe. Four things shape a useful SWMM model
here.

### 1. Model past the City line

Tripps Run, Four Mile Run and Pimmit Run all carry water across the City boundary. A model that
stops at the City line has to guess its inflows and its tailwater. Trace the full contributing
area upstream into Fairfax or Arlington County, and carry the network far enough downstream that
the boundary condition does not control City results. Use the City's watershed layer to start.

### 2. Use local rainfall

For design storms, take NOAA Atlas 14 depths for the site. At the City centroid:

| Duration | 2-yr | 10-yr | 25-yr | 100-yr |
|---|---|---|---|---|
| 1 hour | 1.50 in | 2.18 in | 2.58 in | 3.22 in |
| 6 hours | 2.28 in | 3.37 in | 4.09 in | 5.38 in |
| 24 hours | 3.19 in | 4.90 in | 6.13 in | 8.46 in |

Short, intense bursts cause most of the City's flooding, so check the 1-hour and 6-hour storms,
not only the 24-hour.

### 3. Expect surcharge, and route it

The City says many pipes are overwhelmed by storms smaller than the 10-year event, and some are
broken. A model that shows every pipe flowing within capacity at the 10-year storm deserves a
second look. Use dynamic wave routing, let nodes pond or route overflow along streets, and report
where water leaves the system. About a third of the City's flood insurance claims are outside the FEMA
floodplain; the model should be able to show why.

### 4. Calibrate to the gage

Since March 2023, **USGS 01652620, Tripps Run at Falls Church** has recorded stage and flow. Pair
it with radar or gage rainfall for real storms and compare peaks, volumes and timing before using
the model to design anything.

### What the City reviews

City Stormwater Permit quantity calculations must address channel protection, flood protection
and sheet flow, with pre- and post-development drainage divides on the plan (permit guide, pp. 2,
6). When SWMM is the tool, submit the input and report files with the narrative so a reviewer can
rerun them.

> **Name check:** "SWMM" here is always EPA's Storm Water Management Model.
