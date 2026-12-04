# REELBOT AI — zero-payment Cloudflare deployment

## Current architecture

- Cloudflare Worker: `reelbot-ai`
- D1 database: `reelbot-ai-db` (binding `DB`)
- Persistent data: candidate metadata, source/licence links, owner review decisions and audit history in D1.
- Video files are **not copied or stored**. Preview links point to Wikimedia Commons.
- R2 is intentionally not enabled because its subscription activation asks for billing details.
- No automated downloads, social scraping, or publishing.

## One-time owner password setup

In Cloudflare Dashboard open Workers & Pages → `reelbot-ai` → Settings → Variables and Secrets → Add → Secret.
Set the variable name to `REELBOT_OWNER_PASSWORD` and enter a strong, unique password. Save and deploy/redeploy the Worker. Never put this password in GitHub or source files.

## GitHub deployment

The repository secret `CLOUDFLARE_API_TOKEN` must be scoped to this account and include Workers Scripts: Edit and D1: Edit. The workflow applies the idempotent D1 schema, then deploys the Python Worker.

## Usage

1. Open the Worker URL.
2. Sign in with the owner password.
3. Search funny video candidates.
4. Open the original file and licence record; verify all rights independently.
5. Save suitable candidates to the private D1 review queue.
6. Approve/reject with a note. Approval only marks an internal review decision; it does not publish.

## Cost and rights

This design avoids R2 and media-copy storage. Cloudflare Worker/D1 usage remains subject to their free-tier quotas and limits; monitor usage and do not enable paid upgrades. Licence triage is not legal clearance. Verify audio/music, attribution, third-party, privacy/publicity and trademark rights. Keep creator watermarks and attribution. Platform publishing remains manual and is not implemented.
