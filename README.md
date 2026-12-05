# REELBOT AI

A zero-cost-first, rights-aware funny Shorts discovery and local production workspace.

## Workflow

- Automation Control Center: `/automation` provides three operating modes, a daily video target, evenly distributed minute-level publishing slots, fixed minute/hour intervals, selectable weekdays and a publishing window. A Cloudflare Cron Trigger checks the timetable every minute and records each due slot once in D1. Settings and queue history are protected by the `REELBOT_OWNER_PASSWORD` owner session.
- Important current limitation: the scheduler creates durable due-slot records; it does not yet render videos or upload them unattended. Automatic publishing still requires a secure server-side Google OAuth refresh-token flow and a completed video asset pipeline. The existing `/youtube` uploader remains browser-based.

1. Search Wikimedia Commons and Internet Archive metadata. Optional Pixabay video search and YouTube Creative Commons metadata search are available when their API keys are configured.
2. Open each original source and inspect the exact item licence and creator attribution.
3. Save only supported media candidates to the private D1 review queue.
4. Owner sign-in protects review records and approval decisions.
5. Confirm audio/music rights, third-party/privacy rights, and required attribution before approving.
6. Produce a Short locally in the browser: up to five clips, 300 MB source limit, per-clip trim points, vertical 9:16 framing, headline, caption, creator credit, SRT subtitles, up to four mixed background audio tracks, and fade-to-black or hard-cut transitions.
7. Export WebM. Optionally convert WebM to H.264/AAC MP4 in the browser with the single-thread FFmpeg.wasm core. Conversion is memory-intensive and limited to 120 MB input.
8. Export MP4 and publish to YouTube through the browser-based upload page at `/youtube` after configuring Google OAuth. Instagram and TikTok remain manual.

## ₹0 architecture

- Cloudflare Worker: website and metadata API.
- Cloudflare D1: candidate metadata, owner sessions, review decisions and audit history.
- Browser: local video/audio processing. Media files are not uploaded to REELBOT or stored in cloud storage.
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

- The Video Studio is locked to vertical 9:16 output and adds an optional REELBOT AI brand text overlay to exported clips. This adds our branding; it does not erase or conceal another creator's watermark.
- Automation settings let the owner select Shorts niches. When no explicit category is supplied, discovery uses those saved category preferences.
- The one-time favourite planner stores a specific future date/time, niche and user-written video brief. The minute scheduler marks the brief due. **The current release does not generate a finished video from the brief**; the video-generation/rendering pipeline remains a separate implementation task.
- The YouTube uploader rejects non-vertical files and videos longer than three minutes, adds #Shorts, and offers a rule-based title/tag helper. The helper uses the selected niche and filename; it is not an AI copywriting model.
- Successful uploads can be verified through YouTube Data API and counted in the owner monitoring dashboard. The dashboard also has an optional YouTube Analytics connection for daily channel views and most-viewed videos, plus channel lifetime views, subscriber count and published-video count from YouTube Data API. Enable YouTube Analytics API in Google Cloud Console and authorize `youtube.readonly` and `yt-analytics.readonly` scopes to use those reports. While the dashboard is open, channel metrics and the latest 10 uploads' view/like/comment counts refresh automatically every 60 seconds. This is near-real-time polling, not a second-by-second live feed; YouTube may delay Analytics and public metric updates. Scheduler monitoring reports the last Cron heartbeat age and persisted execution errors.
- The current monitoring counts include uploads made through REELBOT after this tracking feature is deployed. Older uploads are not backfilled automatically.
- REELBOT does not remove third-party watermarks or automatically clear copyright. Source licences, audio, privacy, people and third-party rights still require review. YouTube search results are metadata-only and are never imported as source video.

## Owner access

The Automation Control Center requires the Cloudflare Worker secret `REELBOT_OWNER_PASSWORD`. If this secret is not configured, admin settings cannot be accessed or changed. Do not share the password in chat or commit it to source control.

The review API is private and requires an owner session. Configure the Cloudflare Worker secret named `REELBOT_OWNER_PASSWORD` before signing in. Sessions are stored as token hashes in D1 and expire after seven days. Never put the password in source code or commit it to GitHub.

## Publishing status

YouTube upload integration is implemented as a browser-to-YouTube resumable upload. Configure the Google OAuth Web Client ID and follow `YOUTUBE_UPLOAD_SETUP.md`; channel authorization is required each session. Video bytes and OAuth tokens are not stored by REELBOT. Instagram and TikTok publishing are not active. Platform account authorization and app credentials are required:
- YouTube: Google OAuth consent, an OAuth Web Client ID, the YouTube Data API v3 and the `youtube.upload` scope. See `YOUTUBE_UPLOAD_SETUP.md`.
- TikTok: registered developer app, Content Posting API product, approved `video.publish` scope and creator authorization. Unaudited apps are restricted to private posts.
- Instagram: eligible professional account, Meta app and the required publishing permissions. Reels publishing requires a publicly accessible video URL; REELBOT deliberately has no cloud video storage.
Until those prerequisites and secure token storage are configured, use the official manual upload pages. No post is sent automatically.

## Live service

- Site: https://reelbot-ai.tubeforyou40.workers.dev
- Health: https://reelbot-ai.tubeforyou40.workers.dev/health
- Validation: `.github/workflows/validate.yml`
- Deployment: `.github/workflows/deploy-cloudflare.yml`

A green deployment is not a substitute for testing a real local video export in Chrome. Browser memory, codecs and FFmpeg.wasm performance vary by device.
