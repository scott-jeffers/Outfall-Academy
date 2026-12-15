---
id: openswmm
title: OpenSWMM and the road beyond SWMM 5
minutes: 6
sources:
  - id: openswmm-engine
  - id: epa-swmm
---
**OpenSWMM** is a community-driven, open-source continuation of the SWMM computational engine,
developed under the HydroCouple project. Its version 6 work is a major modernization of the
engine, alongside the legacy SWMM 5 solver, with Python bindings published as the `openswmm`
package. It is released under the Apache 2.0 license.

### What it means for practitioners today

- OpenSWMM version 6 is **pre-release** as of this writing. Use EPA SWMM 5 for work submitted to
  an agency unless that agency has said otherwise.
- Models are still described with SWMM's objects and input concepts, so the skills in this module
  carry over. The project publishes a SWMM 5 to v6 migration guide.
- The Python bindings make it practical to script model building, batch runs and results
  checks, which matters for large or repeated analyses.

### Staying current

Check the project's documentation and changelog for the current release, supported features and
any differences in results compared with SWMM 5. This lesson will be expanded as OpenSWMM
reaches a stable release.
