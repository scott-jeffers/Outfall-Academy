# Outfall Academy API

Optional accounts for the public academy. It runs on Cloudflare Workers with a D1 database and sends
sign-in email through Cloudflare Email Service. The static site keeps working without it, and every
course stays free and open without an account.

## What it does

- **Sign-in with an emailed link.** There are no passwords. The email links to a confirm page, and the
  sign-in only happens when the learner presses its button, so mail scanners that open links cannot use
  the link up. A link works once and expires after 15 minutes. Each address can ask for 5 links an hour.
  Only SHA-256 hashes of the link tokens and session ids are stored. The session is an `HttpOnly`,
  `Secure`, `SameSite=Lax` cookie on `api.outfallacademy.org` that lasts 30 days.
- **Progress.** Lessons read in the browser, including as a guest before signing in, are merged into the
  account. The earliest date is kept.
- **Quizzes and certificates.** Quizzes are graded on the server against `/data/quizzes.json`, which
  `outfall pages` publishes. A pass issues a certificate of completion (`OA-XXXX-XXXX`) once the learner
  has set the name to print. Course title, hours, score, name and the content's review status are copied
  onto the certificate when it is issued. `GET /certificates/:code` is public and backs `/verify/`. It
  never shows an email address. Certificates say plainly that they are not issuer credentials.
- **City programs.** The team creates a program and gets a manager invite link. Managers invite staff by
  link, with learner or manager roles. They assign courses with due dates, see who has passed what, and
  download the training log as CSV for the MS4 annual report.
- **Minimal data.** The API keeps an email address, an optional name, lessons read, quiz results and
  program memberships. It stores no IP addresses and runs no tracking. `DELETE /me` removes the account
  and everything in it.

The routes are listed at the top of [`src/index.ts`](src/index.ts). Every request that changes data
must come from the site's origin; the one exception is the API's own sign-in confirm form.

## Develop and test

```sh
cd api
npm install
npm test           # Vitest in the Workers runtime, with a local D1 and the migrations applied
npm run typecheck
```

To try it end to end:

1. Apply the migrations to a local database:

   ```sh
   npx wrangler d1 migrations apply outfall-academy --local
   ```

2. Start the API:

   ```sh
   npx wrangler dev --local --port 8787 \
     --var SITE_URL:http://localhost:8000 \
     --var API_URL:http://localhost:8787 \
     --var EXTRA_ORIGINS:http://localhost:8000
   ```

3. Build the site with `api_url: http://localhost:8787` in `site.yaml` and serve it on port 8000.

Local email is not sent. Wrangler prints where it saved each message, and the sign-in link is in the
text file.

## One-time setup on Cloudflare

All of this happens on the Outfall Academy Cloudflare account. Workers Paid is needed to send email to
any address.

1. **DNS.** `outfallacademy.org` uses Cloudflare nameservers. The GitHub Pages records stay
   **DNS only**, with a grey cloud.
2. **Email sending.** In the dashboard, go to Email Service, then Email Sending, then Onboard domain,
   and add `outfallacademy.org`. Cloudflare adds the SPF, DKIM and DMARC records itself.
3. **Database.** `outfall-academy` exists, and its id is in `wrangler.jsonc`. To make it again, run
   `npx wrangler d1 create outfall-academy` and put the new id in `wrangler.jsonc`.
4. **Deploy from GitHub.** `.github/workflows/api-deploy.yml` runs on every push to `main` that changes
   `api/`, and you can also start it by hand. It runs the tests, applies the migrations and deploys. The
   deploy also attaches `api.outfallacademy.org`. The workflow needs a repository secret called
   `CLOUDFLARE_API_TOKEN`. Make the token in Cloudflare from the "Edit Cloudflare Workers" template, and
   add **Account, D1, Edit** and **Zone, DNS, Edit** for outfallacademy.org.
5. **Admin token.** In the Cloudflare dashboard, go to Workers, then outfall-api, then Settings, then
   Variables and secrets. Add a secret named `ADMIN_TOKEN` with a long random value of at least 24
   characters, and keep it in the team's password manager. You can also set it with
   `npx wrangler secret put ADMIN_TOKEN`.
6. **Switch accounts on in the site.** Set `api_url: https://api.outfallacademy.org` in `site.yaml`
   and merge. The header then shows **My learning**, and quizzes issue certificates.

## Set up a city program

```sh
curl -X POST https://api.outfallacademy.org/admin/orgs \
  -H "Authorization: Bearer $ADMIN_TOKEN" -H "Content-Type: application/json" \
  -d '{"slug":"shelby-county-tn","name":"Shelby County, TN"}'
```

The response holds `manager_invite.url`. Send it to the program manager. They sign in, join, and
invite their own staff from the dashboard at `/manage/?org=shelby-county-tn`.
