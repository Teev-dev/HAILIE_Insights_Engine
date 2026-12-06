# Architecture Decision Record: The Feedback Form Sends Email Through Resend

**ADR Number:** 009
**Date:** December 2026
**Status:** Proposed
**Authors:** TS

## Title
Deliver the in-app feedback form by email through Resend, sending from a verified domain set by environment variables, with the form switched off until delivery is configured

## Context

Users need a way to report data issues (a wrong number, a ranking that looks off, data that seems out of date, a result that could be misread) and to ask for features. These reports matter because the dashboard's figures feed board reports and regulatory returns.

The form was built in June 2026 and merged in PR #47, hidden behind `FEEDBACK_FORM_ENABLED`, because email delivery had not been set up. It adds the app's first external service at runtime: everything else the app does uses the database baked into the image. The `resend` package has been in `pyproject.toml` and `uv.lock` since then (ADR-007 notes it). No ADR recorded the decision; this one does, before the form is switched on.

The sending domain is the maintainer's own for now, and will move to a HAILIE domain when the tool is handed over.

## Decision(s)

1. **Resend sends the email.** All transport lives in `feedback_service.py` (`send_feedback`); `dashboard.py` (`render_feedback_form`) only collects input and shows the result. Swapping provider means changing one module.
2. **Configuration is by environment variable only**, read in `config.py`:
   - `FEEDBACK_FORM_ENABLED`: shows the form. Off unless set to `1`, `true`, `yes` or `on`.
   - `RESEND_API_KEY`: without it the form shows a "not switched on yet" message and sends nothing.
   - `FEEDBACK_FROM_EMAIL`: a sender on a domain verified in Resend.
   - `FEEDBACK_TO_EMAIL`: the inbox that receives reports. It is shown to users in the fallback message, so it must be an address that can be public.
3. **The sending domain is verified in Resend** (DKIM, plus SPF and MX on Resend's bounce subdomain). These records do not touch the domain's own MX, so the domain can still receive mail.
4. **The API key has sending access only, restricted to the sending domain**, and is held only in Railway's variables, never in the repository (the gitleaks pre-commit hook guards this).
5. **Personal data is kept to the minimum.** A reporter may give an email address so the maintainer can reply. It is set as the email's `reply_to` and nowhere else: it is not logged, not stored by the app, and not written to the database. Log lines carry only the report category and provider code. The privacy page says so.
6. **Handover to HAILIE needs no code change:** verify the HAILIE domain in a HAILIE-owned Resend account, create a new key, and change `RESEND_API_KEY`, `FEEDBACK_FROM_EMAIL` and `FEEDBACK_TO_EMAIL` on Railway. Then revoke the old key.

## Consequences

**Positive**

- Reports reach a monitored inbox, and the maintainer can reply directly.
- The app still runs, and the form fails politely, when Resend is unconfigured or unreachable.
- Sender and recipient can change without a deploy of new code.
- Resend's free tier covers the expected volume.

**Negative and limits**

- **A new external dependency.** If Resend is down, reports cannot be sent; the user is asked to try again later.
- **Reports and any reply address pass through Resend**, a US-based service, on their way to the inbox. That is the one place the app handles personal data, and only when a user chooses to give it.
- Rate limits are per browser session (5 reports, 15 seconds apart). A determined sender could open new sessions; edge rate limiting (see `DEPLOYMENT.md`) is the backstop.
- Until handover, reports go to the maintainer's personal domain rather than a HAILIE one.

## Alternatives considered

- **SMTP with a mailbox password (e.g. Gmail app password).** Rejected: poor deliverability from cloud hosts, no domain authentication, and a password-like secret to manage.
- **Amazon SES.** Rejected: more setup and account overhead for no benefit at this volume.
- **Cloudflare Email Worker.** Rejected: a separate deployment, and it delivers only to routed addresses.
- **Create GitHub issues from the form.** Rejected: issues are public, so a reporter's email would be published, and it is not an inbox.
- **Store reports in the database.** Rejected: the database is read-only at runtime and rebuilt by the ETL; nobody would be told a report had arrived.

## References

- `feedback_service.py` (`send_feedback`)
- `dashboard.py` (`render_feedback_form`)
- `config.py` (feedback variables)
- `app.py` (form shown only when `FEEDBACK_FORM_ENABLED` is on)
- `pages/privacy_policy.py` (what happens to feedback)
- `DEPLOYMENT.md` ("Feedback form email (Resend)")
- `tests/test_feedback_service.py`
- ADR-004 (Railway deployment), ADR-007 (dependencies from `uv.lock`)
