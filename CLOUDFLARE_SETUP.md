# REELBOT AI — zero-payment Cloudflare setup

## Current architecture

- Worker: `reelbot-ai`
- D1 database: `reelbot-ai-db`, binding `DB`
- D1 stores only source metadata, review decisions, audit events and hashed owner session tokens.
- Local media files remain in the browser. No R2 or cloud video storage.
- No paid AI services or server-side transcoding.

## Required owner password

In Cloudflare Dashboard:
1. Open Workers & Pages → `reelbot-ai` → Settings → Variables and Secrets.
2. Add a Secret named `REELBOT_OWNER_PASSWORD`.
3. Use a strong, unique password. Never put it in source code, a public form, or a Git commit.
4. Redeploy the Worker.
5. Open the site and sign in.

If the secret is missing, the login panel explains that owner setup is incomplete. Review endpoints remain locked.

## Optional discovery API keys

Set these as Worker Secrets only if you want the extra providers:
- `PIXABAY_API_KEY` — enables Pixabay video metadata search. Follow Pixabay API rate limits and its 24-hour caching requirement.
- `YOUTUBE_API_KEY` — enables YouTube Creative Commons metadata-only references. It does not permit downloading YouTube videos.

Use Cloudflare Dashboard → Workers & Pages → `reelbot-ai` → Settings → Variables and Secrets → Add → Secret. Redeploy after setting secrets. Do not share keys in chat or commit them to GitHub.

Pexels API key issuance is currently paused, so Pexels is not configured. Instagram/TikTok public media scraping is not supported.

## Video editor

- Local files only; up to five clips and 300 MB total per project.
- Per-clip start/end trim points.
- Vertical 9:16 preview, headline, caption, creator credit.
- Optional SRT subtitles and one background music/audio track.
- Fade-to-black or hard-cut transitions.
- WebM recording with canvas/video audio and music mixing.
- Optional H.264/AAC MP4 conversion using FFmpeg.wasm single-thread core. It loads on demand and converts locally; input is capped at 120 MB to reduce browser memory failures.
- No cloud uploads, cloud processing, or automatic publishing.

## Publishing prerequisites

Automatic publishing cannot be activated solely by deploying this Worker:
- YouTube requires a Google OAuth client, consent configuration, and user-granted YouTube upload scope.
- TikTok requires a developer app, Content Posting API, approved `video.publish` scope, creator authorization and app audit for public visibility.
- Instagram Reels publishing requires an eligible professional account, Meta app permissions and a publicly accessible video URL. This project has no R2 or public video hosting, so the current zero-storage design cannot meet that media URL requirement for locally edited files.

Manual publishing through official upload pages is the active path. No account tokens are collected or stored by this release.

## GitHub deployment

The GitHub repository secret `CLOUDFLARE_API_TOKEN` is used by Actions to apply D1 migrations and deploy the Worker. Do not expose it.

## Free-tier limits

Cloudflare Free is not unlimited. Workers Free has request/CPU limits. D1 Free includes finite daily row reads/writes and storage; once a daily limit is reached, D1 queries fail until reset. Avoid broad repeated discovery searches and review the Cloudflare usage dashboard. Never enable paid upgrades for this project without explicit approval.

## Rights

A search result is not copyright clearance. Verify the exact source licence, uploader authority, attribution, ShareAlike conditions, audio/music, embedded third-party works, privacy/publicity, trademarks and platform policies. Creator watermarks must not be removed. YouTube monetization eligibility is separate from copyright permission.
