# ADR 0015: Render availability and the vin-truth service

Date: 2026-12-21
Status: Accepted

## Context

The site looked down in two different ways, with two different causes.

1. `https://vin-truth.onrender.com` returned 404 with
   `x-render-routing: no-server`. That header means Render's edge found no
   service for the hostname, so the app never saw the request. ADR 0014
   renamed the service in the dashboard, but a free `onrender.com` slug is
   fixed when the service is created, so the real URL stayed
   `vin-lookup-test-framework.onrender.com` while the README pointed at an
   address nothing was serving.
2. Lookups could hang. The provider fan-out used `with ThreadPoolExecutor`,
   which waits for every thread on exit, so a hung provider held the whole
   request and the per provider `timeout_s` was never a real cap. CarAPI
   alone can take up to 32s in the worst case (sign in, request, re-auth,
   request, 8s each). Gunicorn ran two sync workers on a free instance with
   0.1 CPU, so two slow lookups could block every other request.

## Decision

1. **Real deadlines.** The fan-out stops waiting at each provider's
   `timeout_s` plus a one second grace period, reports a "timed out" error
   for that provider, and returns the rest. The executor is shut down
   without waiting.
2. **One threaded worker.** The container runs `gunicorn --worker-class
   gthread --workers 1 --threads 4 --timeout 30` and logs to stdout. SQLite
   already opens a connection per call (ADR 0007), so threads are safe.
   This replaces the two sync workers mentioned in ADR 0007.
3. **New service named vin-truth.** Created from `render.yaml` with
   `name: vin-truth`, so the slug matches the brand. The CarAPI and
   Auto.dev keys are entered by hand in the Render dashboard, never in the
   repo. The old service is retired once the new one is verified.

## Consequences

- A hung provider now costs at most its timeout plus one second.
- `https://vin-truth.onrender.com` is the live address and matches the
  README and `render.yaml`.
- Free tier limits are unchanged: idle spin down after 15 minutes, a slow
  first request after that, and a cache that resets on restart.
- CarAPI returning 404 for VINs missing from its free dataset is still
  treated as a provider failure. That is a separate fix.
