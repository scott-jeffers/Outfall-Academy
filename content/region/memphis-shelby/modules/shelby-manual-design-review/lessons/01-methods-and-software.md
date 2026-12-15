---
id: methods-and-software
title: Accepted methods and software
minutes: 15
sources:
  - id: shelby-manual-3e
    section: "4.4, Table 4.1"
    pages: "40"
  - id: shelby-manual-3e
    section: "4.6.5"
    pages: "43-44"
  - id: shelby-manual-3e
    section: "4.10.2-4.10.4"
    pages: "47-50"
---
### Software (4.4, Table 4.1)

Acceptable hydrologic software includes, for both active and passive systems:

| Government | Commercial |
|---|---|
| USDA-NRCS TR-55-Win | HydroCAD |
| USACE HEC-HMS | Civil3D |
| US-EPA Storm Water Management Model (SWMM) | StormCAD |

The Designer must coordinate with {{ vars.engineer_title }} **early** to confirm a proposed
program is acceptable.

### Rainfall (4.10.2)

- **NOAA Atlas 14 is the only accepted source** of frequency rainfall for return periods of 1 to
  1,000 years and durations of 5 minutes to 24 hours. Designers may pull values for the project
  coordinates or use the depths in Figure D.1.
- Use **partial duration** values for return periods of 10 years or less (and they are acceptable
  for all return periods).
- Table D.4 gives accepted intensities for 5 to 60 minutes.

### Which method for which flow (4.6.5 and 4.10)

- Return periods are **not related to drainage area**; they come from the table in each
  component's design chapter.
- The **rational method** may be used for a subbasin of **10 acres or less**, when only a peak flow
  is needed. Table 4.2 makes it required for pavement spread, curb and gutter, pipe drains, road
  ditches, side drains and swales, and optional for cross drains and other open channels. Pipe
  drains are sized by the rational method even when the total drainage area exceeds 10 acres
  (see 7.12.4.1).
- **Unit hydrograph** methods (such as the NRCS TR-55 dimensionless unit hydrograph or kinematic
  wave) may be used for any subbasin size compatible with the method and software.
- The **modified rational method shall not be used** to develop a hydrograph.
- **Routing** is required to design storage structures and to determine regional channel routing
  effects.

### Losses and distributions (4.10.4.6-4.10.4.8)

- Accepted loss methods: **NRCS curve number** (based on **antecedent moisture condition 2**),
  **Philip's** infiltration equation, and **Green and Ampt**. The City or County may cap losses to
  account for soils compacted during construction.
- If the TR-55 rainfall distribution is used, it must be the **NRCS Type II** distribution.
- Table D.3 lists Shelby County soil series with hydrologic soil group and likely fragipans.
