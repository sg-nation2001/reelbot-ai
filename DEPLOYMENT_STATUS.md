# Deployment and completion status

Last verified: 2026-12-05

## Live deployment

- Cloudflare Worker: https://reelbot-ai.tubeforyou40.workers.dev
- Health endpoint: https://reelbot-ai.tubeforyou40.workers.dev/health
- Latest deployed commit: `e1ecd6a7a27bd21dc01644621019ad0d35322c7b`
- Cloudflare deployment workflow: successful (run 47476749213)
- Validation workflow: successful (run 47476749207)
- D1 schema migrations, including owner authentication tables: applied by deployment workflow.
- Live health response verified: `status=ok`, D1 persistence, discovery, review queue and authentication enabled.
- Worker reports media storage disabled and publishing disabled.

## Available now

- Funny-video discovery from Wikimedia Commons and Internet Archive metadata.
- Optional Pixabay and YouTube Creative Commons metadata providers when their API keys are configured.
- Eight discovery categories and multilingual search terms.
- Owner sign-in and private review queue backed by Cloudflare D1.
- Review decisions with audio/music and third-party/privacy confirmation gates; Creative Commons attribution text is required where applicable.
- Browser-based local video editor at `/editor`: multi-clip timeline, trimming, reordering, crop/fit, speed, brightness/contrast, overlays, SRT subtitles, scene-change suggestions, Whisper Tiny transcription, WebM export and optional local FFmpeg.wasm MP4 conversion.
- Local editing files remain in the browser; no video file is uploaded to REELBOT.

## Important limits

- Discovery results are candidates, not copyright clearance. Verify the original licence, creator authority, attribution, music/audio, embedded works, privacy/publicity, trademarks and platform terms.
- YouTube results are metadata-only; REELBOT does not download YouTube videos.
- No automatic Instagram, TikTok or YouTube publishing is enabled. Publishing links lead to official manual upload pages.
- No cloud video storage or hosted transcoding is enabled. Instagram's Reels publishing flow would require a publicly accessible video URL.
- Browser export and FFmpeg.wasm performance depend on the device, available memory, browser codecs and file size. The MP4 converter is limited to 120 MB input.
- The health endpoint confirms the owner password secret is configured, but it does not prove every owner login/review action has been manually exercised.

## Remaining work before calling the project fully complete

1. Run a real end-to-end browser test with user-supplied/licensed sample clips: import, trim, reorder, add audio/subtitles, preview, WebM export and MP4 conversion.
2. Test owner sign-in, session expiry/logout, candidate saving and approve/reject flows against the live D1 database.
3. Add and test request rate limiting and stronger abuse controls for login and discovery endpoints.
4. Complete a security review covering CSRF/origin handling, session lifecycle, secret rotation, audit retention and error handling.
5. Add official publishing adapters only after platform app approval, OAuth consent, secure token storage and user authorization are available.
6. The Expo companion remains a read-only starter; it is not a signed Android APK.
7. Automated scheduled discovery/review reminders are not enabled.

## Local desktop option

The Python API can be run with Docker Compose for local development. The Compose port is bound to localhost. The browser editor is the recommended no-cost path for local video processing; Kdenlive is linked in the editor for advanced manual editing.

## Safety

Do not treat a green deployment as proof that the complete editor workflow or production security has been tested. Keep the owner password private and never commit credentials or tokens.
