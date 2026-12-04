# REELBOT AI — Cloudflare setup

## Current stage: safe cloud preview scaffold

The Python Worker entrypoint and Wrangler configuration are in this repository.
The public preview intentionally exposes only `/` and `/health`.

The existing local Review Studio is **not** mounted in the public Worker yet:
- `reelbot/review_store.py` uses local SQLite files.
- `reelbot/media_import.py` writes videos to the local filesystem.
- The existing API has no authentication or authorization.
- Discovery currently uses the Python `requests` client, which must be adapted and tested for the Workers runtime.

Publishing these local endpoints publicly would risk data loss and unauthorized access. Do not enable them until the cloud migration is complete.

## GitHub Actions deployment

The workflow `.github/workflows/deploy-cloudflare.yml` deploys the Worker on changes to the Cloudflare entrypoint/configuration.

In GitHub, open:
Settings → Secrets and variables → Actions → New repository secret

Add:
- `CLOUDFLARE_API_TOKEN`: a scoped Cloudflare API token with permission to deploy Workers.
- `CLOUDFLARE_ACCOUNT_ID`: the account ID shown in the Cloudflare dashboard.

Never commit either value or paste them into chat.

## Cloudflare dashboard

Use the existing Cloudflare account. Keep the existing `sg-nation` Worker untouched.
The new Worker name is `reelbot-ai`.

## Remaining work before full production

1. Validate this Python Worker deployment and public health endpoint.
2. Create D1 schema and replace local SQLite review storage with D1.
3. Create R2 bucket and replace local media filesystem with R2.
4. Add owner authentication, authorization, CSRF protections, rate limiting and audit logging.
5. Adapt Wikimedia discovery to Cloudflare-compatible outbound fetch and test live provider responses.
6. Test review/import flows end-to-end in the cloud.
7. Add official platform OAuth/upload adapters only after account-owner authorization.

The cloud preview is not the completed REELBOT product. No video upload or publishing is enabled.
