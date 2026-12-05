# REELBOT cloud YouTube publisher

This publisher runs on GitHub-hosted cloud runners hourly to conserve included runner minutes. It does not require the owner's Windows PC to stay on. It processes at most one due slot per run, only for an item explicitly approved in Review Studio with the existing audio, third-party/privacy and licence checks satisfied. YouTube references are excluded.

## Required repository secrets

Add these under GitHub repository Settings → Secrets and variables → Actions → New repository secret:

- `REELBOT_CLOUD_URL`: `https://reelbot-ai.tubeforyou40.workers.dev`
- `REELBOT_AGENT_TOKEN`: the same random bearer token configured as the Cloudflare Worker secret `REELBOT_AGENT_TOKEN`
- `YOUTUBE_CLIENT_ID`: Google OAuth Web/Desktop client ID
- `YOUTUBE_CLIENT_SECRET`: Google OAuth client secret
- `YOUTUBE_REFRESH_TOKEN`: long-lived refresh token authorized for the channel-owning Google account and the `youtube.upload` scope

Never commit these values or paste them into chat. The Cloudflare Worker also needs `REELBOT_AGENT_TOKEN` configured as a secret. Keep the channel's first test upload private.

## OAuth refresh token

1. In Google Cloud Console, select the project with YouTube Data API v3 enabled and create an OAuth client. Keep its client ID and client secret private.
2. Open Google's OAuth 2.0 Playground: `https://developers.google.com/oauthplayground/`.
3. Open the Playground settings (gear icon), enable **Use your own OAuth credentials**, and enter the OAuth client ID and client secret locally in that page.
4. In Step 1, enter the scope `https://www.googleapis.com/auth/youtube.upload`, authorize with the Google account that owns the **comyMAN** channel, and grant access.
5. In Step 2, exchange the authorization code. Copy the returned **refresh_token** directly into GitHub Actions secret `YOUTUBE_REFRESH_TOKEN`. Do not send it to ChatGPT or commit it.
6. Add the same OAuth client ID and secret to the two GitHub Actions secrets listed above.

If Google's OAuth consent screen is left in Testing, refresh tokens for external users can expire after seven days; publish/verify the OAuth app as required for durable unattended operation. Google may restrict API uploads from unverified projects to Private until audit/verification is complete. Never expose the client secret or refresh token in logs.

## Behavior and safeguards

- The GitHub workflow is the cloud compute runner; the local PC is not involved.
- Cloudflare D1 remains the source of truth for approvals, schedule slots and idempotency.
- Only approved HTTPS media hosts are downloaded; YouTube watch URLs are never downloaded.
- Files are limited to 100 MB, 3 minutes, and vertical/near-square aspect ratio.
- Upload visibility is hard-coded to Private. Public publishing is deliberately not enabled.
- The Worker caps publishing at five uploads per India calendar day as a conservative guard against the standard YouTube Data API daily quota; actual quota availability can vary.
- The worker emergency stop blocks new claims. An upload already accepted by YouTube may finish.
- Each review item and schedule slot can be claimed only once. Failed jobs are recorded for owner review; do not blindly retry a job that may already have been accepted by YouTube.
- GitHub Actions checks once per hour to conserve included runner minutes. Scheduled events can be delayed; a due upload may wait until the next run.
- This uses GitHub-hosted runner minutes and YouTube API quota. It is not guaranteed to remain free at unlimited volume.

## First-time test

After all secrets are configured and the migration has deployed, approve one suitable vertical video with the required rights confirmations, set automation mode to Automatic and enable the schedule. Trigger the workflow manually once from GitHub Actions. Confirm the returned video is Private in YouTube Studio before considering public publishing.
