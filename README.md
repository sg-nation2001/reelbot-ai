# REELBOT AI

A local-first funny Shorts discovery, rights-review, authorised media-import and preview workspace. Content categories: animals and pets, funny human moments, unexpected fails, pranks/reactions, comedy/skits, funny babies/children, sports moments, memes/voiceover comedy. Search uses multilingual terms; it is not universal language detection.

## Run on Windows

1. Install Python 3.11+ and enable **Add Python to PATH**.
2. Extract the repository ZIP.
3. Open the inner project folder and double-click `START_REELBOT_WINDOWS.bat`.
4. Open http://127.0.0.1:8000/ in your browser.
5. Keep the terminal open while using the app.

Manual setup alternative:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn reelbot.api:app --reload
```

## Implemented

- Wikimedia Commons metadata-only discovery for eight selected funny categories.
- Multilingual search terms and video MIME/extension filtering.
- Creator, source page, licence name and licence URL capture where available.
- SQLite local review queue and duplicate prevention.
- Browser Review Studio with source preview where supported, source/licence links and candidate selection/import to queue.
- Human approval/rejection controls with reviewer, notes, attribution and audio/third-party rights checklist.
- Fail-closed approval conditions for licence triage, audio and third-party review, and attribution.
- **Authorised local media import** only after an item is manually approved, with HTTPS host allowlisting to Wikimedia's upload host, video extension checks, 100 MB cap, redirect rejection and local file preview.
- No automatic upload occurs when an item is approved or imported.

## Important rights and security limits

- Public availability is not permission to reuse. Licence triage is not legal clearance.
- Verify the exact source licence/version, attribution, audio/music, embedded third-party content, privacy/publicity rights and any written creator permission yourself.
- Do not remove creator watermarks or attribution. Blurring a watermark does not grant rights.
- CC BY and CC BY-SA have attribution/share-alike obligations. NonCommercial, NoDerivatives, unknown or ambiguous licences are rejected by the initial triage.
- YouTube reused-content monetisation rules are separate from copyright permission; minimally changed reposts may not qualify.
- The API has **no authentication** and is intended for local trusted use only. Do not expose it to the public internet or deploy it publicly.
- The import engine currently accepts only HTTPS media hosted at `upload.wikimedia.org`. It does not fetch from YouTube, Instagram, TikTok or arbitrary links.

## Not yet implemented

- YouTube/Instagram/TikTok official publishing and OAuth account connection.
- Cloud hosting, scheduled cloud workers and persistent hosted database.
- Android control app.
- Automatic rights clearance (not technically possible to guarantee).
- Automated video editing, blur or watermark removal (watermark removal is intentionally excluded).
- TinyFish integration.

Publishing is intentionally not enabled yet. A production publishing integration needs the user's platform account authorization, secure token storage, API compliance, per-platform review and explicit final confirmation. Platform API quotas and eligibility may apply.

## API

- `GET /` — local Review Studio
- `GET /health`
- `GET /categories`
- `GET /discover/funny`
- `POST /review/import`
- `GET /review/queue?status=pending|approved|rejected|all`
- `POST /review/items/{id}/decision`
- `POST /review/items/{id}/import` — approved candidate local import only
- `GET /local-media/{filename}` — local imported preview

## Tests

Run locally with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```
