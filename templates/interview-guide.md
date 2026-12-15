# Client interview guide

Use this with `templates/intake.yaml`. Plan on 60 to 90 minutes with the stormwater manager, and
ask them to bring whoever runs construction inspection, plan review and field operations.
Record answers straight into the intake file.

## Before the interview

- Run `outfall credentials <STATE>` for the state's credential rules (Stormwater Atlas data).
- Find the client's permit: Phase I individual permit or the state's small MS4 general permit, and
  their notice of coverage.
- Check whether a region layer already covers their design manual (for example
  `region/memphis-shelby` for jurisdictions using the Shelby manual).
- Collect the public documents you can find: stormwater ordinance, design manual, SWMP, annual
  reports, enforcement response plan.

## 1. Program and permit (15 min)

1. Which permit covers you, and when does it expire? Any reissuance changes you are preparing for?
2. Has the state audited your program recently? Were there findings about training or records?
3. Where is your program strongest and weakest across the six minimum control measures?
4. What does your annual report ask you to show about training today, and how do you produce it?

## 2. People and roles (20 min)

For each group, get a title, headcount, turnover and current credentials:

- Program staff and managers
- Construction site inspectors
- Plan reviewers and engineers (do they model in SWMM5, HEC-HMS, HydroCAD...?)
- Post-construction SCM inspectors
- Field crews: streets, drainage, fleet, parks, facilities
- Contractors and developers (do you want to train them too?)
- Elected officials and leadership

Then: which credentials does each group need by permit or state rule, and which do they hold now?
Who is coming up on a deadline (for example Tennessee's CGP State Supplement after October 1, 2027)?

## 3. Local content (15 min)

1. Which local documents must staff know: ordinance sections, design manual chapters, SOPs, forms?
2. Which mistakes do you see most in the field or in submittals? (These become lessons and quiz
   questions.)
3. Who on your staff can review draft content for accuracy, and how quickly?
4. May we quote your documents in the course? Any material we cannot reuse?

## 4. Delivery (10 min)

1. Do you have an LMS already (which one, SCORM 1.2 or cmi5)? Or should we host it on Moodle?
2. Single sign-on? Devices (field crews on phones)? Accessibility or language needs?
3. What should completion records and certificates look like, and who receives reports?
4. Any seat-time limits, deadlines, or go-live date?

## 5. Close (5 min)

- Read back the top three priorities in their words.
- Agree on the reviewer, the pilot group and the date of the next check-in.

## After the interview

1. Finish `clients/<id>/intake.yaml` and set `interview.status: complete`.
2. Draft `clients/<id>/manifest.yaml`: pick layers, then a track per role from the intake.
3. Add any new municipal sources and modules under `content/municipality/<id>/`.
4. `outfall validate`, `outfall build clients/<id>`, and send the client `dist/<id>/matrix.md`
   and the review site for sign-off.
