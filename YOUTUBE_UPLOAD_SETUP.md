# REELBOT AI — YouTube Shorts upload setup

## What this adds

- Open **Video Studio → YouTube Upload** or visit `/youtube`.
- Export an MP4 in Video Studio, then select that local file on the upload page.
- Connect the Google account that owns the YouTube channel.
- Choose title, description, tags and visibility, then click **Upload to YouTube**.
- REELBOT sends the selected file directly from the browser to Google's resumable upload endpoint. The Worker and D1 do not receive or store video bytes.
- The OAuth access token is held only in page memory. Closing/reloading the page clears it; reconnect after expiry.

## Google Cloud setup (one-time)

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project and enable **YouTube Data API v3** under APIs & Services → Library.
3. Configure the OAuth consent screen. Add your Google account as a test user while the app is in Testing.
4. Create Credentials → OAuth client ID → **Web application**.
5. Under **Authorized JavaScript origins**, add the exact origin where REELBOT is deployed, for example:
   `https://reelbot-ai.tubeforyou40.workers.dev`
   Do not add a path such as `/youtube`; origins contain scheme, hostname and optional port only.
6. Copy the OAuth client ID (ending in `.apps.googleusercontent.com`). The browser upload page asks for this ID.
7. Open REELBOT → Video Studio → YouTube Upload, paste the client ID, and select **Connect YouTube**. Sign in with the channel-owning Google account and grant the YouTube upload permission.

The OAuth client ID is a public identifier and is entered in the page. Never paste a client secret into the website, GitHub, chat, or browser. This implementation does not use a client secret or store refresh tokens.

## First upload

1. In Video Studio, finish your vertical Short and export MP4.
2. Open YouTube Upload and connect the channel.
3. Select the exported MP4, add a title and description, and keep visibility set to **Private** for the first test.
4. Click **Upload to YouTube** once. Keep the tab open until the response returns.
5. Open the returned YouTube link and check processing, audio, framing, captions and Shorts classification in YouTube Studio before changing visibility.

## Important limitations

- YouTube's API quota, OAuth consent/testing rules, channel policies and upload restrictions still apply. Google may restrict uploads from unverified API projects to private visibility until the required verification/audit is completed.
- The page does not schedule uploads or run in the background. A human must connect the channel and click Upload.
- The access token is short-lived. Reconnect when it expires.
- If the browser blocks Google's resumable upload CORS response or a privacy extension blocks Google Identity Services, allow the Google sign-in/upload requests for this site and retry.
- A successful API response means YouTube accepted the upload; processing and public availability can take longer.
- A 401 means reconnect. A quota or API-project error must be fixed in Google Cloud Console. Do not repeatedly retry an upload if YouTube may already have created a video; check YouTube Studio first.
- You are responsible for rights to video, audio/music, people, logos and third-party material. Search results and licence labels are not proof of permission.

## Privacy model

The video file is selected locally and sent from the browser directly to Google. It is not proxied through Cloudflare, saved in D1, or copied to R2. The OAuth access token is not stored by REELBOT and is cleared when the page is closed or reloaded.
