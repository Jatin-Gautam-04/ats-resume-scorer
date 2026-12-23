# Deployment preparation

Nothing has been published or purchased. Docker is not installed on the tested machine, so these container configurations are prepared but not build-tested.

## Capacity

Measured on Windows after live analysis: backend 909.2 MB resident and 1869.3 MB private committed memory, frontend about 88 MB resident. Wrapper processes add a few MB. These are snapshots, not a load/peak benchmark; Linux usage will differ. Start with one backend worker and at least 4 GB RAM for low-volume demonstrations. Additional workers each load model weights. Public use needs a measured concurrency limit, rate limiting and monitoring before launch.

Render Free currently offers 512 MB RAM, below observed requirements: https://render.com/docs/compute-plans . A paid memory tier requires owner approval.
Hugging Face CPU Basic currently lists 2 vCPUs and 16 GB RAM: https://huggingface.co/docs/hub/spaces-overview . It has sleeping/ephemeral storage constraints; the supplied two-service Compose setup needs adaptation to a single Space port. This is a possible demo host, not a deployment already prepared for Spaces.

## Container deployment on an approved host

1. Store credentials in host-managed secrets/environment. Do not upload `.env`, `.local`, `.audit`, logs, test artifacts or virtual environments.
2. Use `docker compose build`, then `docker compose up -d` on a host you control. Compose binds both ports to loopback. Add HTTPS through a reverse proxy before exposing the Streamlit UI. Keep the backend private; Streamlit calls it server to server.
3. Set frontend `BACKEND_URL` to its private backend address and `AUTH_REDIRECT_URL` to the public HTTPS frontend URL. Only backend gets `SUPABASE_KEY`, `GROQ_API_KEY` and any JWT secret. Only frontend needs the public Supabase URL/anon key.
4. Configure the public frontend redirect in Supabase Authentication > URL Configuration. Keep Google Cloud's authorized redirect as the Supabase `/auth/v1/callback` URL. Keep email confirmation enabled. Verify actual email delivery and callback after deployment. See https://supabase.com/docs/guides/auth/redirect-urls .
5. Use one frontend process: transient PKCE verifiers live in process memory for 15 minutes and are single-use. An in-flight login must restart after a process restart. Multiple frontend replicas need a shared expiring verifier store and browser binding; not implemented here.
6. Check `/api/v1/health`, password login, Google return, fictional PDF/DOCX uploads, history isolation and report downloads on the target host before publishing.

## Existing database security

Per the owner's instruction, no RLS policies were changed. `analyses` has RLS enabled and no client policies. Anonymous and signed-in clients cannot directly read/insert rows. FastAPI uses its existing privileged server credential, verifies issuer/audience/expiry/signature/role/user UUID, and adds the verified user ID to every history read/write/delete. Cross-user history and report retrieval passed live checks. Service-role secrets must remain backend-only. The SQL proposal in `supabase/001_history_policies.sql` was NOT applied and is not required for this server-managed configuration. Do not run it automatically.

## Release gates

- Build and smoke-test the Docker image on Linux; capture a fresh lockfile in that image. `requirements-lock-windows.txt` is a local environment snapshot, not a Linux lockfile.
- Confirm upstream licensing/permission: the downloaded original repository has no LICENSE file. Keep attribution and resolve redistribution rights before publishing its code publicly.
- Complete real email confirmation delivery/callback with an owned inbox. Admin-confirmed fictional accounts test password login, not mail delivery.
- Add abuse controls appropriate to public Groq usage, HTTPS and monitoring.
- Owner approval is required before any public push, publication, paid hosting or database security changes.
