# REELBOT AI

A rights-aware discovery, review and browser-based Shorts production workspace.

## Current workflow

1. Discover candidate funny videos from Wikimedia Commons metadata.
2. Open the original Commons file page and inspect the exact licence and attribution.
3. Save candidate metadata to the Cloudflare D1 review queue.
4. Manually approve or reject a candidate.
5. For production, use a video file you own or are licensed to reuse. The browser editor processes local files on your device and exports a vertical WebM.
6. Review the finished video, creator credit, audio, privacy and platform rules yourself.
7. Export and upload manually. No platform publishing integration is enabled.

## ₹0 architecture

- Cloudflare Worker: website/API only.
- Cloudflare D1: candidate and review metadata only.
- Browser: local video preview/compositing/export. Source video files are not sent to the Worker.
- GitHub Actions: tests and deployment.
- No R2, paid AI API, hosted video transcoding, or automatic social upload.

Free plans have quotas and can pause/reject requests when limits are reached. ₹0 means using available free allowances, not unlimited usage.

## Rights and safety

- Publicly viewable does not mean reusable.
- The licence label scanner is a conservative first filter, not legal clearance.
- Only CC0/Public Domain, CC BY and CC BY-SA labels are eligible for human review. NC, ND, missing and unknown labels are rejected.
- Check the original source page and full licence. Confirm the uploader/creator, attribution text, ShareAlike requirements, audio/music rights, embedded third-party works, privacy/publicity rights and trademarks.
- Permission and copyright are separate from YouTube monetization eligibility. Add original commentary, reaction, narrative or meaningful creative value; do not mass-produce near-identical clip reposts.
- Never remove creator watermarks or misrepresent authorship.

## Important access warning

The current review dashboard intentionally has no login because the owner requested authentication be removed. Anyone with the public URL can view, add, approve and reject review records. Do not treat this as a private admin panel. Do not enter secrets or personal data. Re-enable authentication before sharing the URL widely.

## Current limitations

- Discovery is Wikimedia Commons only. Social platforms are not scraped or downloaded.
- Search results are candidates, not guaranteed funny, safe, current or cleared.
- The editor is a basic browser editor: vertical canvas, sequential clips, headline/caption/credit and WebM export. It is not a professional multi-track editor.
- Export performance and codecs depend on the visitor's browser and computer. Large videos may exhaust browser memory.
- No automatic MP4 conversion, AI subtitles, voice generation, music catalogue, cloud media storage, Android APK, or YouTube/Instagram/TikTok upload is enabled.
- Manual upload is the only publication path.

## Run and verify

- Live site: https://reelbot-ai.tubeforyou40.workers.dev
- Health endpoint: https://reelbot-ai.tubeforyou40.workers.dev/health
- Validate workflow: `.github/workflows/validate.yml`
- Deploy workflow: `.github/workflows/deploy-cloudflare.yml`

Always check both GitHub Actions workflows and the live `/health` endpoint after changes. A green deploy does not replace a real browser export test.
