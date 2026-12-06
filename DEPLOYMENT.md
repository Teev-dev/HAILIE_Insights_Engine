# Deployment Guide

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) installed locally (for testing)
- [Railway](https://railway.app) account (for production deployment)
- GitHub repository connected to Railway

## Local Development

```bash
git clone https://github.com/Teev-dev/HAILIE_Insights_Engine.git
cd HAILIE_Insights_Engine
pip install .
streamlit run app.py
```

Opens at http://localhost:8501.

## Local Docker Testing

```bash
docker build -t hailie-insights .
docker run -p 8501:8501 -e PORT=8501 hailie-insights
```

Opens at http://localhost:8501. This runs the same container that Railway will deploy.

## Railway Deployment (5-Minute Setup)

1. Create a new project in the [Railway dashboard](https://railway.app/dashboard)
2. Select "Deploy from GitHub repo" and connect this repository
3. Railway auto-detects the `Dockerfile` and `railway.toml`
4. Click Deploy — the app starts automatically on Railway's injected `$PORT`
5. Railway provides a public URL (e.g., `https://your-app.up.railway.app`)

No environment variables are required for a basic deployment. The baked-in database works immediately.

## Environment Variables

| Variable    | Required | Default           | Description                                      |
|-------------|----------|-------------------|--------------------------------------------------|
| `PORT`      | Auto     | `8501`            | Injected by Railway automatically. Do not set manually. |
| `DATA_PATH` | No       | `./data` (in image) | Path to directory containing `hailie_analytics_v2.duckdb`. Set this to use a persistent volume. |
| `FEEDBACK_FORM_ENABLED` | No | off | Set to `true` to show the feedback form. See [Feedback form email (Resend)](#feedback-form-email-resend). |
| `RESEND_API_KEY` | For the form | none | Resend API key with sending access only. Without it the form says it is not switched on yet. |
| `FEEDBACK_FROM_EMAIL` | For the form | Resend sandbox sender | Sender on a domain verified in Resend, e.g. `HAILIE Insights <noreply@example.org>`. |
| `FEEDBACK_TO_EMAIL` | For the form | `guy@housingai.org` | Inbox that receives reports. Shown to users if sending is unavailable, so use an address that can be public. |

## Feedback form email (Resend)

The "Spotted a data issue or want to suggest a feature?" form emails reports through [Resend](https://resend.com). The decision is recorded in `ADRs/ADR-009-feedback-email-via-resend.md`. The form is hidden until `FEEDBACK_FORM_ENABLED` is set, and the rest of the app does not depend on it.

For now the form sends from the maintainer's own domain, and reports go to an address on that domain that forwards to the maintainer's inbox. On handover to HAILIE, repeat these steps with a HAILIE domain and a HAILIE-owned Resend account.

1. **Make the receiving address work.** Send a test email to the address you will use as `FEEDBACK_TO_EMAIL` and confirm it arrives. With Dynadot email forwarding, the forwarding rule must name the exact alias (e.g. `mail`); a bounce saying `550 recipient unrecognized` means the alias does not match a rule.
2. **Verify the sending domain in Resend.** In Resend, open **Domains**, add the domain, and add the records it lists to the domain's DNS: a DKIM TXT record at `resend._domainkey`, and an MX and an SPF TXT record at the `send` subdomain. They do not change the domain's own MX, so forwarding keeps working. Keep any existing SPF record at the root. Optionally add a DMARC TXT record at `_dmarc` (`v=DMARC1; p=none;`). Click **Verify**; DNS can take from minutes to a few hours.
3. **Create the API key.** In Resend, open **API Keys**, create a key with **Sending access**, restricted to the verified domain. Copy it straight into Railway. Never commit it or paste it into chat or tickets; the gitleaks pre-commit hook will block it in a tracked file.
4. **Set the Railway variables** on the service:
   - `RESEND_API_KEY` = the key
   - `FEEDBACK_FROM_EMAIL` = `HAILIE Insights <noreply@your-domain>`
   - `FEEDBACK_TO_EMAIL` = the receiving address from step 1
   - `FEEDBACK_FORM_ENABLED` = `true`

   Railway redeploys when variables change.
5. **Test.** Open the app, submit a report with your own email in the optional field, and check that it arrives, that **Reply** goes to the email you entered, and that the Resend dashboard shows it as delivered. To test locally first, set the same four variables in your shell before `streamlit run app.py`.

**To switch the form off**, remove `FEEDBACK_FORM_ENABLED` (or set it to `false`). **To change the sender or recipient**, change the variables; no code change is needed. When replacing a key, revoke the old one in Resend.

## Persistent Disk Setup (Production)

For production deployments, use a Railway persistent volume so the database survives container restarts and redeployments:

1. In Railway dashboard, go to your service settings
2. Click **Volumes** and add a new volume
3. Set the mount path (e.g., `/data`)
4. Add environment variable: `DATA_PATH=/data`
5. On first deploy, the baked-in database is used. To use the volume:
   - SSH into the container or use Railway CLI
   - Copy the database: `cp /app/data/hailie_analytics_v2.duckdb /data/`
6. Subsequent deploys use the volume data, not the baked-in copy

Without `DATA_PATH`, the application uses the database baked into the Docker image. This is fine for demos, testing, and open-source users, but data will reset on each deployment.

## Updating TSM Data

When new government TSM data is published (typically November each year):

1. Download the new TSM Excel file from the government source
2. Place it in `data/source/` locally
3. Run the ETL pipeline:
   ```bash
   python build_analytics_db_v2.py --file data/source/NEW_FILE.xlsx --year YYYY
   ```
4. Verify the data:
   ```bash
   python db_view_script.py
   ```
5. Deploy the updated database:
   - **If using persistent volume:** Copy `data/hailie_analytics_v2.duckdb` to the Railway volume
   - **If using baked-in:** Commit the updated `.duckdb` file and redeploy (Railway rebuilds the Docker image)
6. Update year defaults in code — see `MAINTENANCE.md` for the full checklist

## Health Check

- **Endpoint:** `/_stcore/health` (Streamlit built-in)
- **Railway config:** `railway.toml` sets `healthcheckPath = "/_stcore/health"` with 10s timeout
- **Docker config:** `HEALTHCHECK` in Dockerfile runs every 30s, 3 retries before marking unhealthy
- **Restart policy:** `ON_FAILURE` with 3 maximum retries (configured in `railway.toml`)

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Container exits immediately | `PORT` not set or port conflict | Railway injects `PORT` automatically. For local Docker, pass `-e PORT=8501` |
| "Database not found" error | `DATA_PATH` points to empty directory | Copy database to the volume mount path, or unset `DATA_PATH` to use baked-in data |
| Health check failing | App still starting up | Increase `--start-period` in Dockerfile HEALTHCHECK (currently 5s) |
| Stale data after redeploy | Using baked-in database, not volume | Set `DATA_PATH` to volume mount path and copy database there |
| Provider dropdown is empty | Database file is corrupted or wrong version | Rebuild with `python build_analytics_db_v2.py` |
| Port 5000 references in logs | Old `.streamlit/config.toml` cached | Delete `.streamlit/` cache in container and redeploy |

## Architecture Reference

See `ADRs/ADR-004-migration-replit-to-railway.md` for the full decision record on this deployment architecture.

## Security & Availability

### Internal exceptions are never shown to users

The runtime app (`app.py`, `dashboard.py`, `data_processor_enhanced.py`) follows a strict rule: raw exception messages, stack traces, and internal file paths never reach the browser. User-facing errors are short, generic, and actionable (e.g. "Database is unavailable. Please contact support.", "Try another provider or refresh.").

Diagnostic details are routed through a private `_report_internal_error()` helper in each module, which writes to stdout and — when `SENTRY_DSN` is set — calls `sentry_sdk.capture_exception()`. The data layer never imports `streamlit`; it returns neutral values (`None`, empty `DataFrame`, `{}`) on failure and lets the UI layer decide what the user sees.

If you add new exception handling, follow the same pattern: generic `st.error(...)` string + `_report_internal_error("<context>", exc)` call. Never interpolate `str(e)`, dict `['error']` payloads, or path variables into user-visible markdown.

### Edge protection for public exposure

Railway does not provide a Web Application Firewall. If the app is exposed to the public internet, front it with an edge layer that provides:

- **Authentication / access control** — SSO, IP allowlist, or basic-auth gateway. Cloudflare Access, a reverse proxy with OAuth, or similar.
- **TLS termination** — Railway provides TLS for the `*.railway.app` hostname, but custom domains must be configured correctly.
- **Bot mitigation** — Cloudflare's managed challenge, or equivalent, to block scraping of the provider dropdown.

If the app is intended for authenticated internal use only, put it behind a VPN or organisation-SSO gateway rather than relying on obscurity.

### Rate limiting & bot mitigation

Streamlit has no built-in rate limiting. Apply ingress-level controls at whichever layer fronts Railway:

- **Cloudflare rate-limiting rules** — 100 requests/min/IP is a sensible starting point for a dashboard of this shape.
- **Bot Fight Mode** (Cloudflare) or equivalent to reduce automated traffic.
- Consider per-endpoint caps on `/_stcore/` health and websocket endpoints if you see abnormal traffic.

### Cloudflare setup runbook

Concrete steps to put the Railway app behind Cloudflare's free tier. Use this when taking a new deployment public, or when retrofitting an existing public deployment that has only Railway's native TLS.

**Prerequisites:**
- A custom domain you control (e.g. `hailie.housingai.org`). Railway's `*.railway.app` subdomain cannot be proxied through Cloudflare.
- A Cloudflare account (free tier is sufficient for everything in this runbook).

**1. Proxy the custom domain through Cloudflare.**

- In Cloudflare: `Sites → Add site`. Enter your apex domain. Pick the Free plan.
- Update the domain's nameservers at your registrar to the two Cloudflare assigns. Propagation typically completes within an hour.
- In Railway: `Service → Settings → Networking → Custom Domain`. Add your hostname. Railway returns a `CNAME` target (e.g. `abc123.up.railway.app`).
- In Cloudflare DNS: add a `CNAME` record pointing your hostname at Railway's target. **Orange cloud on** (proxy enabled). Cloudflare provisions an edge TLS certificate automatically.

**2. Enable WebSocket proxying.** Streamlit's client uses WebSockets for every rerun — without this toggle, the app renders blank or stalls.

- Cloudflare: `Network → WebSockets → ON`.
- Also verify `SSL/TLS → Overview → Encryption mode` is `Full` (not `Flexible` — Flexible breaks Streamlit's handshake).

**3. Bot mitigation.**

- Cloudflare: `Security → Bots → Bot Fight Mode → ON`. Free. Blocks obvious automated scraping of the provider dropdown.

**4. Rate limiting.** The free tier allows one rule; use it to cap per-IP traffic.

- Cloudflare: `Security → WAF → Rate limiting rules → Create rule`.
- Field: `IP source address`. Threshold: `100 requests per 1 minute`. Action: `Block` for `1 hour`.

**5. Security headers.**

- Cloudflare: `Rules → Transform Rules → Modify Response Header → Create`.
- Add the following response headers (one rule each, matching `hostname eq "yourdomain"`):
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
  - `X-Content-Type-Options: nosniff`
  - `Referrer-Policy: strict-origin-when-cross-origin`

**6. (Optional) Authentication gate.**

Only needed if the app is intended for named users rather than fully public. Cloudflare Access (Zero Trust plan, ~$3/user/month) fronts the app with a login page backed by Google/Microsoft/magic-link SSO. No code changes required on the Streamlit side.

- Cloudflare: `Zero Trust → Access → Applications → Add an application → Self-hosted`.
- Application domain: your hostname. Policy: allow specific emails or a mail domain.

#### Verification

After DNS propagation completes:

```bash
# Headers should include `server: cloudflare` and the new security headers.
curl -sI https://yourdomain | grep -iE 'server|strict-transport|x-content-type|referrer-policy'

# Load the app in a browser. Select a provider. Charts should render normally
# — proves WebSocket proxying through Cloudflare is working.

# Rate limit should trip around request 100.
ab -n 500 -c 10 https://yourdomain/
```

If the app loads but charts never render, re-check step 2 (WebSockets toggle + `Full` SSL mode). If TLS warnings appear, wait for the Cloudflare edge certificate to finish provisioning (up to 24 hours for fresh domains, usually minutes).

#### What this does not cover

- **Railway outages.** Cloudflare cannot route around Railway being down. True multi-region availability requires a second deployment target, which is out of scope for this service's size.
- **Credential stuffing / brute force.** Not applicable unless authentication is added. When Cloudflare Access is enabled (step 6), the upstream IdP handles this.

### Replica guidance

`railway.toml` sets `numReplicas = 1`. This is a Railway platform constraint, not a preference: the production service has a persistent volume attached (`hailie_insights_engine-volume`, mounted at `/data`), and Railway blocks deploys with `numReplicas > 1` whenever a volume is attached — volumes are bound to a single instance.

**Consequences of the single-replica setup:**

- **No zero-downtime deploys.** Brief (~30–60s) unavailability while the old container is replaced.
- **No crash tolerance.** A segfault, OOM, or hung event loop takes the service fully offline until Railway's `restartPolicyType = "ON_FAILURE"` auto-restart kicks in (up to 3 retries per `restartPolicyMaxRetries`).

**To regain horizontal scaling:** remove the volume and rely on the baked-in database shipped inside the Docker image (`.dockerignore` explicitly re-includes `data/hailie_analytics_v2.duckdb`). The runtime opens the DB read-only, so nothing depends on volume persistence. Concretely:

1. Delete the Railway volume (or detach it via the service's Settings).
2. Remove the `DATA_PATH` env var; `config.py` falls back to `_BAKED_IN_DATA`.
3. Bump `numReplicas` back to 2+.
4. Ship annual TSM updates via rebuild-and-redeploy (which matches `MAINTENANCE.md`'s existing flow anyway).

Scale above `2` replicas (post-volume-removal) only if traffic justifies it (>50 concurrent users, noticeable latency). Above `4` consider a proper load-balancer health strategy and sticky sessions, since Streamlit websocket state is per-replica and not shared.
