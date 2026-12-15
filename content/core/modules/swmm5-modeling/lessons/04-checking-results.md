---
id: checking-results
title: Checking a model before you trust it
minutes: 12
sources:
  - id: swmm-users-manual-5-1
    section: "8.4"
    pages: "133"
    note: troubleshooting results, excessive continuity errors
  - id: swmm-users-manual-5-1
    section: "Ch. 9"
    note: viewing results and the status report
  - id: swmm-reference-hydraulics
    note: numerical stability of dynamic wave routing
---
A model that runs is not the same as a model that is right. Check these before reading any peak
flow off a table, whether it is your model or one you are reviewing.

### The status report

- **Continuity errors**: SWMM reports the percent error in runoff quantity and in flow routing
  mass balance. These should be small. Errors of more than about 10 percent mean the results
  should not be trusted; most well-built models are far below that.
- **Highest continuity errors and flow instability indexes** by node and link: these point to the
  places where the model is struggling, often short conduits, sudden changes in size, or time
  steps that are too long.
- **Warnings**: read all of them. Ignored warnings about elevation drops or ponding often explain
  odd results.

### Common sense checks

- Does the total runoff volume make sense for the rainfall depth and impervious area?
- Are peaks in the right order from upstream to downstream?
- Do nodes flood or surcharge where you expect, and only there?
- Do ponds fill and drain as designed, with the outlet controlling and the spillway engaged only
  in the larger events?
- If observed data exist, how do simulated depths and flows compare?

### What a reviewer should ask for

The input file, the full report file, the rainfall time series, a schematic with names that match
the model, and a short narrative of assumptions: infiltration method and parameters, routing
method, time steps, boundary conditions and how width was estimated.
