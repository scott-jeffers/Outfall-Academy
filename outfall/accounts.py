"""Pages for optional accounts: My learning, certificates, verify, joining a city program and the
manager dashboard. They are static shells; assets/account.js fills them from the Outfall Academy API
(api/ in this repo). With no `api_url` in site.yaml they explain that accounts are not switched on yet.
"""
from __future__ import annotations

import html

from . import art

e = html.escape

NOT_CERT = ("This is a certificate of completion for a free Outfall Academy course. It is not a license, a "
            "certification or a credential from any certifying body or regulator, and it does not by itself "
            "earn continuing-education credit.")


def _off(up: str) -> str:
    return (f'<p class="banner" data-api-off hidden>Accounts are not switched on yet. You can still take every course: '
            f'your progress is kept in this browser. <a href="{up}progress/index.html">See your progress</a>.</p>')


def _signin_form(intro: str) -> str:
    return f"""<form class="signin" data-signin>
<label for="signin-email"><b>Email address</b></label>
<p class="small muted" id="signin-help">{intro}</p>
<div class="signin-row"><input id="signin-email" type="email" name="email" autocomplete="email" required aria-describedby="signin-help">
<button class="btn primary" type="submit">Email me a sign-in link</button></div>
<p class="small" data-signin-status role="status" aria-live="polite"></p></form>"""


def account_html(up: str) -> str:
    return f"""<div class="wrap page reading">
<h1 class="title squiggle">My learning</h1>
{_off(up)}
<div data-my-learning style="margin-bottom:32px"></div>
<div data-signed-out hidden>
<div class="acct-intro">{art.rainy(72, "curious")}<div><p class="lede">Sign in to keep your progress on every device and
earn certificates of completion you can print and anyone can verify.</p>
<p style="margin-top:10px">An account is optional. Every course stays free and open without one.</p></div></div>
<div class="panel" style="margin-top:24px">
{_signin_form("No password. We email you a link that signs you in on this device. Lessons you have already read here come with you.")}
</div>
<details class="small muted" style="margin-top:18px"><summary>What we keep about you</summary>
<p style="margin-top:8px">Your email address, the name you choose for certificates, the lessons you read and your quiz scores.
Nothing else: no password, no tracking, no ads. You can delete your account and all of it at any time from this page.</p></details>
</div>

<div data-signed-in hidden>
<p class="lede">Signed in as <b data-email></b>.</p>
<form class="panel name-form" data-name-form style="margin-top:22px">
<label for="cert-name"><b>Name on your certificates</b></label>
<p class="small muted" id="cert-name-help">Write it the way you want it printed. Certificates already issued keep the name they were issued with.</p>
<div class="signin-row"><input id="cert-name" type="text" name="name" maxlength="120" autocomplete="name" aria-describedby="cert-name-help">
<button class="btn primary" type="submit">Save name</button></div>
<p class="small" data-name-status role="status" aria-live="polite"></p></form>

<h2 class="h2" style="margin-top:40px">Certificates</h2>
<div data-cert-list style="margin-top:14px"></div>

<div data-org-block hidden><h2 class="h2" style="margin-top:40px">Your programs</h2>
<ul class="plain-list" data-org-list style="margin-top:14px"></ul></div>

<h2 class="h2" style="margin-top:40px">Quiz scores</h2>
<div data-my-progress style="margin-top:14px"></div>

<div class="acct-end">
<button class="btn small" type="button" data-signout>Sign out</button>
<details><summary class="small">Delete my account</summary>
<div class="panel warn" style="margin-top:12px"><p>This removes your email, name, progress and quiz results, and your
certificates stop verifying. It cannot be undone.</p>
<p style="margin-top:12px"><button class="btn small" type="button" data-delete-account>Delete my account and everything in it</button></p>
<p class="small" data-delete-status role="status"></p></div></details>
</div>
</div>
</div>"""


def certificate_html(up: str) -> str:
    return f"""<div class="wrap page cert-page">
{_off(up)}
<div class="no-print cert-tools" data-cert-tools hidden>
<button class="btn primary" type="button" onclick="window.print()">Print or save as PDF</button>
<a class="btn" data-cert-verify href="#">Open the verify page</a>
<a class="btn" href="{up}account/index.html">My learning</a></div>
<p class="lede" data-cert-message role="status"></p>
<div data-cert-empty hidden><h1 class="title squiggle">Certificate</h1>
<p class="lede" style="margin-top:14px">Open a certificate from My learning, or check one by its code.</p>
<p style="margin-top:20px;display:flex;flex-wrap:wrap;gap:10px"><a class="btn primary" href="{up}verify/index.html">Verify a certificate</a>
<a class="btn" href="{up}account/index.html">My learning</a></p></div>
<article class="certificate" data-certificate hidden aria-label="Certificate of completion">
<div class="cert-top">{art.logo(44)}<span class="cert-brand">Outfall Academy</span></div>
<p class="cert-kind">Certificate of completion</p>
<p class="cert-line">This records that</p>
<p class="cert-name" data-c-name></p>
<p class="cert-line">completed the free online course</p>
<p class="cert-course" data-c-course></p>
<p class="cert-detail" data-c-detail></p>
<div class="cert-foot">
<div class="cert-seal">{art.seal(96)}</div>
<div class="cert-id"><p>Certificate <b data-c-code></b></p><p>Issued <span data-c-date></span></p>
<p class="small">Check it at <span data-c-url></span></p></div>
<div class="cert-qr" data-c-qr aria-hidden="true"></div>
</div>
<p class="cert-review" data-c-review hidden>The course content was still in expert review when this certificate was issued.</p>
<p class="cert-note">{e(NOT_CERT)}</p>
</article>
</div>"""


def verify_html(up: str) -> str:
    return f"""<div class="wrap page reading">
<h1 class="title squiggle">Verify a certificate</h1>
<p class="lede" style="margin-top:14px">Enter the code printed on an Outfall Academy certificate, or scan its QR code.</p>
{_off(up)}
<form class="panel" data-verify-form style="margin-top:22px"><label for="vcode"><b>Certificate code</b></label>
<div class="signin-row" style="margin-top:8px"><input id="vcode" name="code" type="text" placeholder="OA-XXXX-XXXX" autocomplete="off" spellcheck="false" required>
<button class="btn primary" type="submit">Check</button></div></form>
<div data-verify-result role="status" aria-live="polite" style="margin-top:22px"></div>
<p class="small muted" style="margin-top:30px">{e(NOT_CERT)}</p>
</div>"""


def join_html(up: str) -> str:
    return f"""<div class="wrap page reading">
<h1 class="title squiggle">Join a program</h1>
{_off(up)}
<div data-join role="status" aria-live="polite" style="margin-top:18px"></div>
<div data-join-signin hidden class="panel" style="margin-top:22px">
{_signin_form("Sign in first. We email you a link, and it brings you back here to finish joining.")}
</div>
<div data-join-go hidden style="margin-top:22px"><button class="btn primary" type="button" data-join-accept>Join</button></div>
<p class="small muted" style="margin-top:30px">Your program manager will see your name, email address and the courses you finish,
so they can keep the training log for their permit. They do not see lessons you have read or quiz attempts that did not pass.</p>
</div>"""


def manage_html(up: str) -> str:
    return f"""<div class="wrap page">
<p class="kicker" data-m-kicker>Program dashboard</p>
<h1 class="title squiggle" data-m-title>Program dashboard</h1>
{_off(up)}
<p class="lede" data-m-message role="status" style="margin-top:14px"></p>
<div data-manage hidden>
<div class="m-grid">
<section class="panel"><h2>Invite your staff</h2>
<p class="small">Share a link. Anyone who opens it and signs in joins this program. Links last 30 days.</p>
<p style="margin-top:12px"><button class="btn small" type="button" data-invite="learner">New staff link</button>
<button class="btn small" type="button" data-invite="manager">New manager link</button></p>
<div data-invite-out hidden style="margin-top:12px"><label for="invite-url" class="small"><b data-invite-label></b></label>
<div class="signin-row"><input id="invite-url" type="text" readonly><button class="btn small" type="button" data-copy>Copy</button></div></div>
</section>
<section class="panel"><h2>Training log</h2>
<p class="small">Every course your staff have passed, with hours, dates and certificate codes. Use it for your annual report.</p>
<p style="margin-top:12px"><a class="btn small primary" data-csv href="#">Download as a spreadsheet (CSV)</a></p>
</section>
</div>

<h2 class="h2" style="margin-top:36px">Assigned courses</h2>
<div data-assign-list style="margin-top:12px"></div>
<form class="panel assign-form" data-assign-form style="margin-top:14px">
<div><label for="assign-course"><b>Course</b></label><select id="assign-course" name="quiz_key" required></select></div>
<div><label for="assign-due"><b>Due date</b> <span class="small muted">(optional)</span></label><input id="assign-due" name="due_on" type="date"></div>
<div><button class="btn primary" type="submit">Assign</button></div>
<p class="small" data-assign-status role="status"></p></form>

<h2 class="h2" style="margin-top:36px">Staff</h2>
<div data-staff style="margin-top:12px; overflow-x:auto"></div>
</div>
</div>"""
