# REELBOT AI — Cloudflare setup and deployment status

## Live cloud discovery preview

The separate `reelbot-ai` Worker serves a responsive discovery studio and queries Wikimedia Commons metadata from the Worker runtime. The public preview supports:
- Eight funny-video categories with multilingual search terms.
- Video-only Commons search and source/creator/licence metadata.
- Conservative preliminary licence triage.
- Direct links to the original file page and licence evidence.

The preview is intentionally read-only. It does not download, import, store, approve or publish videos. A playable file is not proof of reuse permission. The owner must separately verify the exact licence, attribution, audio/music, third-party, privacy/publicity and trademark rights.

## Cloud resources needed for the full review workflow

The next production stage needs dedicated resources for this Worker. Do not connect the existing SG NATION Worker or its data.

1. Create a Cloudflare D1 database named `reelbot-ai-db`.
2. Create a private R2 bucket named `reelbot-ai-media`.
3. Bind D1 as `DB` and R2 as `MEDIA` in `wrangler.jsonc`.
4. Apply `migrations/0001_review_queue.sql` to the new D1 database.
5. Configure Worker secrets `REELBOT_OWNER_PASSWORD` and `REELBOT_SESSION_SECRET`; never put them in GitHub files or source code.
6. Implement and test owner-only sign-in, D1-backed review decisions, R2 media import, rate limiting, CSRF protections and audit logging before exposing review actions.

The D1 migration creates the review queue and audit log tables. It does not create Cloudflare resources automatically.

## GitHub deployment credentials

The current GitHub Actions secret is `CLOUDFLARE_API_TOKEN`. For the current preview deploy, the token needs Workers Scripts: Edit.

To provision D1 and R2 from the deployment workflow later, the token will also need the narrowly scoped account permissions for D1: Edit and R2: Edit. Do not paste the token into chat. Update the existing GitHub repository secret only after creating a new scoped token.

## Publishing safeguards

There is no automatic publishing. YouTube, Instagram and TikTok uploads require their official APIs, platform eligibility, OAuth consent and account-owner authorization. Manual approval remains mandatory for every publication. No workflow can guarantee that a clip is copyright-free or immune from claims.

## Cost and limits

The design targets Cloudflare free allowances where available. Free tiers have quotas and limits; storage, requests and media egress must be monitored. Do not assume unlimited free storage or publishing.

## Android companion

The Expo companion is only a starter for later work. It is not a signed APK and does not yet provide a complete authenticated review workflow.
