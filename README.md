# REELBOT AI

A zero-cost-first, rights-aware funny Shorts discovery and local production workspace.

## Workflow

- Automation Control Center: `/automation` provides three operating modes, up to 100 evenly distributed daily publishing slots, fixed minute/hour intervals, selectable weekdays and a publishing window. A Cloudflare Cron Trigger checks the timetable every minute and records each due slot once in D1. Settings and queue history are protected by the `REELBOT_OWNER_PASSWORD` owner session.
- Local production agent: `python -m reelbot.production_agent run` processes only owner-confirmed originals and clips already approved in the local Review Studio, creates locally grounded commentary with Ollama Vision, narrates with Piper, renders vertical MP4 with FFmpeg, and uploads through the official YouTube API. It paces uploads across the day, checks the connected channel is `comyMAN`, defaults to Private, and has a hard 100/day cap. See `PRODUCTION_AGENT_SETUP.md`.
- The Cloudflare timetable and local agent are separate schedulers/ledgers in this first release. The agent heartbeat can be shown in the cloud dashboard after `REELBOT_AGENT_TOKEN` is configured as a Cloudflare Worker secret and in the local `.env`.

1. Search Wikimedia Commons and Internet Archive metadata. Optional Pixabay video search and YouTube Creative Commons metadata search are available when their API keys are configured.
2. Open each original source and inspect the exact item licence and creator attribution.
3. Save only supported media candidates to the private D1 review queue (cloud) or local review queue (Windows).
4. Owner sign-in protects review records and approval decisions.
5. Confirm audio/music rights, third-party/privacy rights, and required attribution before approving.
6. Produce a Short locally in the browser: up to five clips, 300 MB source limit, per-clip trim points, vertical 9:16 framing, headline, caption, creator credit, SRT subtitles, up to four mixed background audio tracks, and fade-to-black or hard-cut transitions.
7. Export WebM. Optionally convert WebM to H.264/AAC MP4 in the browser with the single-thread FFmpeg.wasm core. Conversion is memory-intensive and limited to 120 MB input.
8. Export MP4 and publish to YouTube through the browser-based upload page at `/youtube` after configuring Google OAuth. Instagram and TikTok remain manual.

## ₹0 architecture

- Cloudflare Worker: website and metadata API.
- Cloudflare D1: candidate metadata, owner sessions, review decisions and audit history.
- Windows PC: local Ollama Vision, Piper, FFmpeg rendering, SQLite production ledger and direct YouTube uploads. Media files and OAuth refresh tokens remain on the owner's PC.
- GitHub Actions: tests and deployment.
- No R2, paid AI API, hosted video transcoding or paid server.

Free services have usage limits. Cloudflare Workers Free currently has request/CPU limits and D1 Free has daily read/write and storage limits. Reaching a limit pauses requests until reset; it does not create a free unlimited service.

## Discovery sources and restrictions

- Wikimedia Commons: metadata and original source links.
- Internet Archive: item metadata and candidate media links; uploader-supplied rights metadata must be checked.
- Pixabay: optional API key; content is governed by the Pixabay Content License and item restrictions.
- YouTube: optional Data API key; Creative Commons search results are metadata-only trend references. REELBOT does not download YouTube media.
- Pexels API key issuance is currently paused, so no Pexels integration is enabled.
- Instagram and TikTok do not provide an unrestricted official global search API for arbitrary public videos. REELBOT does not scrape or download their sites.
- A provider result is never copyright clearance. Public visibility is not reuse permission.

## Rights safeguards

- CC0/Public Domain, CC BY and CC BY-SA labels can enter human review only after the original source record is checked.
- NC, ND, missing and unknown licences are rejected.
- Pixabay Content License items are eligible for human review only; check the exact licence restrictions and third-party rights.
- Approval requires separate confirmation of audio/music rights and third-party/privacy rights. CC BY/CC BY-SA approvals require attribution text.
- The scanner is triage, not legal clearance. Confirm creator authority, source licence, attribution, ShareAlike obligations, music, embedded third-party works, publicity/privacy, trademarks and platform policies.
- Copyright permission and YouTube monetization/reused-content eligibility are separate questions. Add meaningful original creative value; do not mass-repost minimally changed clips.


## Shorts channel planning and monitoring

- Automation settings let the owner select Shorts niches. When no explicit category is supplied, discovery uses those saved category preferences.
- The one-time favourite planner stores a specific future date/time, niche and user-written video brief. The minute scheduler marks the brief due. The local production agent can generate original narration from sampled frames of an approved/owner-confirmed source, then render a 9:16 MP4 with Piper and FFmpeg. One-time briefs are not yet automatically converted into production jobs.
- The YouTube uploader rejects non-vertical files and videos longer than three minutes, adds #Shorts, and offers a rule-based title/tag helper. The helper uses the selected niche and filename; it is not an AI copywriting model.
- Successful uploads can be verified through YouTube Data API and counted in the owner monitoring dashboard. The dashboard also has an optional YouTube Analytics connection for daily channel views and most-viewed videos, plus channel lifetime views, subscriber count and published-video count from YouTube Data API. Enable YouTube Analytics API in Google Cloud Console and authorize `youtube.readonly` and `yt-analytics.readonly` scopes to use those reports. While the dashboard is open, channel metrics and the latest 10 uploads' view/like/comment counts refresh automatically every 60 seconds. This is near-real-time polling, not a second-by-second live feed; YouTube may delay Analytics and public metric updates. Scheduler monitoring reports the last Cron heartbeat age and persisted execution errors.
- The current monitoring counts include uploads made through REELBOT after this tracking feature is deployed. Older uploads are not backfilled automatically.
- REELBOT does not remove third-party watermarks or automatically clear copyright. Source licences, audio, privacy, people and third-party rights still require review. YouTube search results are metadata-only and are never imported as source video.

## Owner access

The Automation Control Center requires the Cloudflare Worker secret `REELBOT_OWNER_PASSWORD`. If this secret is not configured, admin settings cannot be accessed or changed. Do not share the password in chat or commit it to source control.

The review API is private and requires an owner session. Configure the Cloudflare Worker secret named `REELBOT_OWNER_PASSWORD` before signing in. Sessions are stored as token hashes in D1 and expire after seven days. Never put the password in source code or commit it to GitHub.

## Publishing status

There are two YouTube paths: the manual browser uploader at `/youtube` (short-lived browser token, manual file selection) and the local unattended production agent described in `PRODUCTION_AGENT_SETUP.md` (Desktop OAuth refresh token stored only on the owner's PC). The local agent must be installed and running on an awake Windows computer. It defaults to Private visibility until the owner inspects a real test upload. Instagram and TikTok publishing are not active. Platform account authorization and app credentials are required:
- YouTube: Google OAuth consent, an OAuth Web Client ID, the YouTube Data API v3 and the `youtube.upload` scope. See `YOUTUBE_UPLOAD_SETUP.md`.
- TikTok: registered developer app, Content Posting API product, approved `video.publish` scope and creator authorization. Unaudited apps are restricted to private posts.
- Instagram: eligible professional account, Meta app and the required publishing permissions. Reels publishing requires a publicly accessible video URL; REELBOT deliberately has no cloud video storage.
Until the local Desktop OAuth credentials, Ollama Vision model, Piper voice, FFmpeg and local agent are configured and tested, use the official manual upload page. After setup, the local agent can publish approved/owner-confirmed videos automatically to YouTube; it does not publish to Instagram or TikTok.

## Quota protection and usage telemetry

The Automation Control Center includes the REELBOT quota guard. Its default safety presets are aligned to Cloudflare Workers Free plan limits and should be overridden if the account is on a different plan or shares the account with other workloads.

- **70%:** dashboard warning.
- **85%:** pause nonessential discovery, comedy AI checks and warehouse filling/storage.
- **95%:** emergency pause for nonessential work; scheduled YouTube publishing and recovery may use the protected final 15%.
- **100%:** stop resource-consuming operations and new publishing claims until the daily quota resets.

The guard reads Worker requests, D1 rows/storage and Workers AI Neurons from Cloudflare GraphQL Analytics when configured. It reads R2 account storage through the existing R2 metrics API. Analytics may be delayed or sampled; missing telemetry is shown as unavailable, never as zero. Discovery, AI review, warehouse filling/storage and new publisher claims fail closed while required Worker/D1/AI metrics are unavailable. The AI check also has a conservative internal fallback budget of 250 units/day: each check reserves two inference-call units to cover the initial vision request and one possible malformed-JSON retry. This allows roughly 100 verified candidates in a UTC day before the 85% pause. The fallback is not a Neurons measurement; the real Neurons metric is displayed separately when available.

### One-time setup for account-wide metrics

1. In Cloudflare, create or update an API token with **Account Analytics Read** permission for the REELBOT account and **Account R2 Storage Read** permission for the R2 metric.
2. Either add it to GitHub repository Actions secrets as `CLOUDFLARE_ANALYTICS_TOKEN`, or update the existing `CLOUDFLARE_API_TOKEN` secret if using one token for both permissions. The Worker tries the separate Analytics token first, then the existing API token.
3. Deploy the updated Worker and apply migration `0016_quota_guard.sql`. The deployment workflow applies this migration automatically when the change reaches `main`.

If the account uses a paid plan or other workloads share the account, adjust the Worker environment variables to match the account's actual budgets: `REELBOT_WORKER_DAILY_REQUEST_LIMIT`, `REELBOT_D1_DAILY_ROWS_READ_LIMIT`, `REELBOT_D1_DAILY_ROWS_WRITTEN_LIMIT`, `REELBOT_D1_STORAGE_BUDGET_BYTES`, `REELBOT_R2_STORAGE_BUDGET_BYTES`, `REELBOT_WAREHOUSE_STORAGE_BUDGET_BYTES`, `REELBOT_AI_DAILY_NEURON_LIMIT` and `REELBOT_AI_DAILY_INFERENCE_BUDGET`. Defaults are conservative Free-plan guard values, not a live account-plan detector.

The default presets use 100,000 Worker requests/day, 5 million D1 rows read/day, 100,000 D1 rows written/day, 500 MB maximum storage per Free-plan D1 database (within the account-wide 5 GB included pool), and a 10 GB-month R2 storage allowance as reference limits. The AI inference-call budget remains an independent fallback safeguard alongside the measured daily Neurons metric. Scheduled publishing is deliberately preferred over discovery and warehouse fill when resource headroom becomes low.

## Live service

- Site: https://reelbot-ai.tubeforyou40.workers.dev
- Health: https://reelbot-ai.tubeforyou40.workers.dev/health
- Validation: `.github/workflows/validate.yml`
- Deployment: `.github/workflows/deploy-cloudflare.yml`

A green deployment is not a substitute for testing a real local video export in Chrome. Browser memory, codecs and FFmpeg.wasm performance vary by device.
