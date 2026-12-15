# Moodle deployment

Moodle is the default delivery platform: open source, native SCORM, completion tracking,
certificates, and familiar to municipal staff. Content is built in this repository and imported;
Moodle is never the place content is edited.

## Version

Use a Moodle release that both has long support and is supported by the multi-tenancy plugin
below. As of December 2026:

- **Moodle 5.3** is the current LTS (released 2026-10-05; security support to 2029-10-01).
  **Moodle 5.2** is supported to 2027-10-04 for security fixes.
  See <https://moodledev.io/general/releases>.
- The MuTMS multi-tenancy plugin publishes branches through Moodle 5.2, with 5.3 in development
  ([Packagist](https://packagist.org/packages/mutms/moodle-tool_mutenancy)).

So: start on **5.2** if you need tenancy on day one, and plan the move to 5.3 LTS when MuTMS
releases its 5.3 branch. Without tenancy (see below), start on 5.3 LTS.

## Hosting

One small production site is enough for the first clients:

- Linux VM (2 to 4 vCPU, 8 GB RAM to start), nginx or Apache with PHP-FPM.
- **PostgreSQL** (MuTMS supports PostgreSQL and MariaDB; it does not recommend MySQL).
- `moodledata` on persistent disk, backed up with the database nightly.
- Moodle cron every minute; outgoing mail through a transactional mail service.
- HTTPS, and a staging site that mirrors production for testing content and upgrades.

Check the Moodle release notes for the PHP and database versions the chosen release requires. A
Moodle Partner hosting plan is a reasonable alternative if the non-profit would rather not run
servers.

## Tenancy: one site, many municipalities

Each client should see only its own courses, users and reports, with its own branding.

**Option A, MuTMS multi-tenancy (recommended once there are several clients).**
[tool_mutenancy](https://moodle.org/plugins/tool_mutenancy) by Petr Skoda gives each tenant its
own users, roles, branding and login. It is GPL and production ready, but it **requires a core
patch**, so install it from the MuTMS distribution or apply the patch to a git checkout, then
install the *Additional tools library* plugin and the tenancy plugin. Every Moodle upgrade must use
a matching MuTMS release; test on staging first.

**Option B, categories (simplest start).** One course category per client, client managers
assigned the *Manager* role at category level, cohorts per client. No core patch, but branding is
shared and the separation is by permission only.

Moodle Workplace (commercial, through Moodle Partners) also has native multi-tenancy.

## Structure inside Moodle

| Outfall Academy | Moodle |
|---|---|
| Client | Tenant (Option A) or course category (Option B) |
| Role in the intake (inspectors, field crews...) | Cohort, used for cohort sync enrolment |
| Track | Course |
| Module | SCORM package activity |
| Track completion | Course completion, which issues a certificate |

## Importing a client's program

1. `outfall build clients/<id>` (formats `html,scorm12`).
2. **Courses:** *Site administration > Courses > Upload courses*, upload `dist/<id>/moodle/courses.csv`.
   It creates one course per track, with completion tracking enabled, in the client's category.
3. **Activities:** in each course, add a *SCORM package* activity per module, in the order in
   `dist/<id>/moodle/README.md`, from `dist/<id>/scorm12/`. Recommended settings:
   - Grading method: highest grade; attempts: unlimited.
   - Completion: require status *passed* or *completed* (modules without a quiz report *completed*).
   - Display: current window.
4. **Course completion:** all activities complete.
5. **Certificates:** install Moodle HQ's free *Certificate manager* (tool_certificate) and
   *Course certificate* (mod_coursecertificate). Issue on course completion. Put the client's name,
   the track, the completion date and the content version on the template, and state that the
   course is training, not a state credential.
6. **Enrolment:** cohort sync from the role cohorts; or manual enrolment for small groups.
7. **Exams that must hold up:** import `dist/<id>/moodle/question-bank/<module>.gift.txt` into the
   course question bank (format: GIFT) and build a Moodle Quiz with it. The SCORM quizzes are scored
   in the browser and are for practice and completion.

## Updating content

Rebuild from the new commit or tag, then in each SCORM activity upload the new package
(*Edit settings > Package file*). Moodle keeps earlier attempts. Bump module versions so learners
and reviewers can see what changed. For a permit reissuance, decide with the client whether staff
must retake the affected modules, and reset those activities' completion if so.

## Reports for the annual report

Small MS4 permits such as Tennessee's TNS000000 ask how many employees in each job category were
not trained on time. Build a custom report (*Reports > Report builder*) from the *Course
participants* report source with: user, cohort (job category), course, course completion date, and the
user's first access date or a custom profile field for hire/transfer date. Filter by tenant or
category and export to CSV each reporting year.

## Single sign-on

Use the core OAuth 2 services (Microsoft or Google) or the Microsoft 365 plugin set when a client
wants staff to sign in with their municipal accounts. With MuTMS, configure sign-in per tenant.
