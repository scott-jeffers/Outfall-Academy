# Stormwater Atlas training data

`requirements.json` and `materials.json` are copied from the
[Stormwater Atlas training page](https://www.stormwateratlas.com/training/)
(`/data/training/requirements.json` and `/data/training/materials.json`).

- **Dataset version:** 2026.12.53 (Atlas build 2026-12-16, with the Tennessee TNEPSC and Utah RSI
  link fixes; the files' own `generated_at` fields still read 2026-12-04 and 2026-12-03)
- **Retrieved:** 2026-12-16
- **License:** [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Attribution:** "Training and credential requirements data from Stormwater Atlas
  (stormwateratlas.com/training), CC BY 4.0."

The files are unmodified. `outfall credentials <STATE>` reads `requirements.json` to show a
state's credential rules before a client interview; lessons cite the dataset as the source
`stormwater-atlas-training`. Any page or course that shows this data must carry the attribution
above. To refresh, download both files again, update the version and dates here, run
`outfall refresh-credentials` to bring the credential records' Atlas facts up to date, and re-run
`outfall validate`.
