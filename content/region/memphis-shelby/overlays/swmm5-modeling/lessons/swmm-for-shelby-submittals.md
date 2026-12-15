---
id: swmm-for-shelby-submittals
title: Using SWMM for Shelby manual submittals
minutes: 12
sources:
  - id: shelby-manual-3e
    section: "4.4, Table 4.1"
    pages: "40"
  - id: shelby-manual-3e
    section: "2.7.1; 4.8; 4.9; 4.10.2; 4.10.4"
    pages: "20, 45, 47-50"
  - id: swmm-users-manual-5-1
    section: "Ch. 3 and Ch. 8"
---
The Shelby manual lists **US-EPA SWMM** as acceptable hydrologic software for both the active and
the passive system (Table 4.1). Coordinate with {{ vars.engineer_title }} early, then set the model
up so it answers the manual's questions directly.

| Shelby manual rule | How it shows up in SWMM |
|---|---|
| 24-hour storm, most intense period centered (2.7.1) | Build the design hyetograph as a time series and assign it to the rain gage |
| NOAA Atlas 14 depths only (4.10.2) | Scale the time series to Atlas 14 depths for the project location, or Figure D.1 |
| TR-55 distribution, if used, is Type II (4.10.4.8) | Use the Type II pattern for the hyetograph |
| Loss method: curve number (AMC-2), Philip's, or Green and Ampt (4.10.4.6) | Set `INFILTRATION` to `CURVE_NUMBER` or `GREEN_AMPT`; SWMM does not offer Philip's equation |
| Computational time step 5 to 15 minutes (4.8.2) | Set the wet-weather runoff step within that range and the reporting step no longer than it |
| Routing required for storage design (4.6.5.5) | Model ponds as storage units with their outlet structures |
| Document both events and pond routing input and output (4.9) | Submit the `.inp` and `.rpt` for the active and the passive event |

### One point to settle early

Dynamic wave routing in SWMM normally needs a **routing step of seconds** to stay stable, which is
shorter than the manual's 5-minute floor in 4.8.2. Ask {{ vars.engineer_title }} how the time step
rule applies to the hydraulic routing step versus the hydrologic computation step, and record the
answer in the design narrative.

> **Remember the name clash:** "SWMM" here is EPA's model. The county design manual is the Shelby
> manual.
