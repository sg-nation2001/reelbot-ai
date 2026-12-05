# REELBOT AI — 100 Shorts/day local production agent

This is a local-first production runner. Cloudflare continues to host the dashboard and timetable; the Windows PC performs video rendering and official YouTube uploads. The PC must stay powered on, connected to the internet and not asleep for unattended work.

## What the agent does

1. Accepts owner-supplied originals from `data/originals` only after the owner explicitly confirms commercial rights for every file.
2. Imports only candidates already marked **Approved** in the local Review Studio, with licence evidence, audio/music checks and third-party/privacy checks completed.
3. Uses local Ollama (`qwen2.5:3b` by default) to draft original commentary, local Piper to narrate it, and FFmpeg to render 1080×1920 H.264/AAC Shorts.
4. Mutes the source video's original audio and uses the generated narration track to avoid accidentally reusing unverified music.
5. Uploads through Google's official YouTube Data API using a locally stored OAuth token. The default visibility is **Private** until the first tests are reviewed.
6. Keeps a local SQLite production ledger, paces uploads evenly across the day, caps at 100 uploads/day, and never automatically retries an interrupted upload whose remote result is uncertain.

The agent does not automatically decide that a public clip is legally reusable. Every third-party source must first pass the existing human rights review. AI-generated narration must be checked for accuracy and quality. Do not mass-repost minimally edited clips; meaningful original commentary and channel value are required.

## 1. Install the free local tools (Windows)

- Python 3.11+ (already required by the REELBOT launcher).
- FFmpeg and FFprobe: install a trusted Windows build and add its `bin` directory to PATH. Verify with `ffmpeg -version` and `ffprobe -version`.
- Ollama: install from https://ollama.com/download/windows, then open a terminal and run `ollama pull qwen2.5vl:3b`. Verify `ollama list` shows the model. The vision model samples three frames and must return a conservative safety decision plus original narration; if it cannot inspect the clip or flags a risk, the job is blocked.
- Piper: install the Piper executable from the official Piper project release and download a compatible English `.onnx` voice model plus its matching `.onnx.json` file. Keep them in a local folder such as `C:\REELBOT\models\`.

The 3B language model and Piper run on CPU; expect slower generation on an Intel-only PC. Do not run many render jobs in parallel on 16 GB RAM.

## 2. Create local YouTube OAuth credentials

The existing REELBOT browser uploader uses a Web OAuth client and short-lived browser tokens. The unattended local agent needs a separate **OAuth Client ID → Desktop app** credential so it can obtain and securely refresh a token on this PC.

1. Open Google Cloud Console and select the project where YouTube Data API v3 is enabled.
2. Go to APIs & Services → Credentials → Create Credentials → OAuth client ID.
3. Choose **Desktop app**. If Google asks for the consent screen, keep the app in Testing and add the Google account that owns comyMAN as a test user.
4. Download the JSON file and save it locally in the REELBOT repository root as `client_secret.json`. Never commit or share this file.
5. The agent requests only `youtube.upload`. On first run, a browser window opens for the channel owner to authorize the local agent. The refresh token is stored locally at `data/youtube_token.json` and is excluded from Git by `.gitignore`.

A testing-mode OAuth refresh token may expire after a limited period; production use requires completing Google's OAuth verification/publishing requirements where applicable. Never paste OAuth client secrets or token files into ChatGPT.

## 3. Configure REELBOT

1. Copy `.env.production.example` to `.env`.
2. Set `REELBOT_PIPER_MODEL` to the full path of your downloaded `.onnx` voice model. Keep `REELBOT_OLLAMA_VISION_MODEL=qwen2.5vl:3b` unless you have installed a different compatible vision model.
3. Keep `REELBOT_YOUTUBE_VISIBILITY=private` for initial testing.
4. Do not change public-publishing confirmation until you have reviewed a real private test upload.
5. Run `START_REELBOT_WINDOWS.bat` once to install Python dependencies and start the local Review Studio at `http://127.0.0.1:8000/`.

### Connect the local agent heartbeat to the cloud dashboard

1. Generate a random token locally in PowerShell: `py -c "import secrets; print(secrets.token_urlsafe(48))"`.
2. In Cloudflare, open Workers & Pages → `reelbot-ai` → Settings → Variables and Secrets. Add a **Secret** named `REELBOT_AGENT_TOKEN` and paste the generated token as its value.
3. Put the same token in your local `.env` as `REELBOT_AGENT_TOKEN=...`. Do not share it in chat or commit it to Git.
4. After the new Cloudflare deployment is live, start the local agent. The Automation dashboard should show **Local production agent: LIVE** within about a minute. If it remains OFFLINE, check the token matches exactly and that the PC can reach the Worker URL.

## 4. Add source videos

**Owner originals:** put only videos you own or have commercial permission to use in `data/originals`. Open `data/originals/RIGHTS_CONFIRMED.txt` and replace the template with this exact sentence only after checking every file:

`I CONFIRM I OWN OR HAVE COMMERCIAL PERMISSION FOR EVERY FILE IN THIS FOLDER`

This confirmation covers the video, music/audio, people and other third-party material. If you cannot confirm all of those rights, do not place the file in this folder.

**Mixed licensed sources:** in the local Review Studio, discover candidates, open the original file and licence pages, verify creator authority, exact licence, attribution, music and third-party/privacy rights, then approve only those you have actually cleared. The production agent imports approved candidates only. CC BY/CC BY-SA attribution is included in the video description when available.

Every job also needs original commentary generated locally. If Ollama is not running or cannot produce a valid script, the job stays failed and is not uploaded.

## 5. Test safely before automatic public publishing

1. In a terminal at the repository root run `python -m reelbot.production_agent init`.
2. Run `python -m reelbot.production_agent scan` to queue confirmed originals and already-approved review items.
3. Run `python -m reelbot.production_agent status` to inspect the local queue.
4. Double-click `START_PRODUCTION_AGENT.bat` or run `python -m reelbot.production_agent run`. Authorize comyMAN in the browser when asked. The agent renders and uploads at evenly spaced intervals, up to the configured daily target.
5. Keep visibility `private` until you have inspected the first videos in YouTube Studio for picture, narration, captions/metadata, rights and Shorts formatting.
6. Only after a successful private test, if you explicitly want public auto-publishing, set `REELBOT_YOUTUBE_VISIBILITY=public` and `REELBOT_PUBLIC_PUBLISH_CONFIRMED=YES_I_CHECKED_CHANNEL_AND_OAUTH` in your local `.env`, then restart the agent.

The agent enforces a hard ceiling of 100 uploads/day. The Cloudflare dashboard's default timetable is configured for 100 evenly spaced slots over 00:00–23:59 Asia/Kolkata. Actual production still depends on having 100 eligible source assets, completed narration/rendering, an active PC, working OAuth, YouTube quota and channel upload eligibility.

## 6. Recovery and safety

- `python -m reelbot.production_agent status` shows local job states and daily counts.
- Jobs in `upload_unknown` mean the PC stopped during an upload. Check YouTube Studio manually before any retry; the agent intentionally does not blindly retry and create duplicates.
- Failed jobs show their last error in the local console and remain in the local ledger.
- Stop with Ctrl+C. Restart with the same `run` command.
- Keep `client_secret.json`, `.env`, and `data/youtube_token.json` private. Do not commit them or send them in chat.
- YouTube's default upload allowance is 100 `videos.insert` calls/day per project in current documentation, but quota can change, projects/channels can have other restrictions, and 100 uploads/day is not guaranteed. See https://developers.google.com/youtube/data/determine_quota_cost and https://developers.google.com/youtube/data/guides/quota_and_compliance_audits.

## Current limitation

This local production runner is a first production pipeline, not a guarantee of 100 finished videos every day. Discovery, rights clearance and creative quality remain limiting factors. The local runner and Cloudflare dashboard use separate ledgers in this release; the Cloudflare upload counters are populated by uploads verified through the browser uploader. Do not treat a local upload as reflected in the cloud dashboard until the agent/cloud reporting bridge is implemented.


## Cloud-approved discovery hand-off

The production agent polls the authenticated Cloudflare endpoint `/api/agent/approved`. It imports only Category A records explicitly approved by the owner with audio/music and third-party/privacy checks recorded. Category B YouTube references are excluded. The bounded importer currently supports direct HTTPS video files hosted on Wikimedia Commons and Internet Archive, limits downloads to 100 MB and rejects redirects. Pixabay CDN import is not enabled until its media host and licence flow are verified.

This bridge requires a deployed Worker, the same `REELBOT_AGENT_TOKEN` secret in Cloudflare and the local `.env`, and the Windows agent running. Licence labels are screening evidence, not legal clearance; owner approval remains mandatory.
