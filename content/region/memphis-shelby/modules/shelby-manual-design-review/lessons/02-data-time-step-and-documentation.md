---
id: data-time-step-and-documentation
title: Land data, time steps and documentation
minutes: 10
sources:
  - id: shelby-manual-3e
    section: "4.7"
    pages: "44-45"
  - id: shelby-manual-3e
    section: "4.8"
    pages: "45"
  - id: shelby-manual-3e
    section: "4.9"
    pages: "45"
---
### Land data (4.7)

The Designer obtains land data for pre- and post-construction conditions: land use, topography,
soils, vegetative cover, cultivation practice, impervious area (roads, lots, rooftops and other
artificial surfaces) and surface roughness.

- **Lidar** must be recent enough to reflect existing conditions. Lidar sold by the City or County
  is acceptable; other lidar needs full metadata with an accuracy report and must meet 2-foot
  contour mapping requirements under the ASPRS positional accuracy standards.
- **STATSGO** is acceptable for soil series; **NLCD** is an acceptable starting point for cover and
  impervious area.
- Existing land use must be checked and documented by **field inspection**.

### Computational time step (4.8)

For a 24-hour storm, the computational time step used for drainage and flooding (subbasin
hydrographs, level-pool reservoir routing and channel routing) must:

- **not exceed 15 minutes**, and
- be short enough to resolve the peak, but **not less than 5 minutes**.

If TDEC requires a particular time step for a water quality analysis of an SCM, use that step for
the water quality analysis.

### Minimum documentation (4.9)

1. Land data.
2. Frequency rainfall for the required design event.
3. Subbasin delineation.
4. Support for time of concentration, runoff coefficient or curve number, and accumulated
   drainage area.
5. Routing input and output for detention and retention ponds.
6. Results for both the active system design event and the passive system design event.

> **Review checklist habit:** tick each of the six items, and send back submittals that show
> results without the inputs that produced them.

Fig. 1 shows where these documents fit in a project's path through review, from the preliminary plan to the Inspection and Maintenance Agreement.

!!! figure "shelby-plan-review-flow"
