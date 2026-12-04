# REELBOT AI

Funny-video discovery and Shorts review workspace. All languages; mixed categories: animals, funny human moments, fails, pranks, comedy, babies/children, sports moments, memes and voiceover comedy.

## Current features
- Wikimedia Commons metadata-only discovery across eight categories.
- Multilingual search terms and video file filtering.
- Source, creator and licence evidence where supplied.
- SQLite review queue with duplicate prevention.
- Local browser Review Studio at `/`: preview source videos, inspect source/licence links, select candidates and import them to the review queue.
- Queue view at `/review/queue`.
- Rights decisions fail closed unless the licence is eligible for human review, audio and third-party rights are confirmed, and required attribution is supplied.

## Run locally

Python 3.11+:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn reelbot.api:app --reload
```

Open **http://127.0.0.1:8000/** for Review Studio or **http://127.0.0.1:8000/docs** for the API.

## Important limitations
- Preview streams from the original source URL where the host permits playback; not every file is browser-compatible.
- Previewing does not grant permission to download or repost.
- The app does not download or publish videos yet.
- Do not remove creator watermarks or attribution. Blurring a watermark does not create reuse rights.
- Audio and third-party rights need separate human verification.
- Minimal edits do not guarantee YouTube monetisation eligibility.
- This API has no authentication. Use only on a trusted local machine; do not expose it publicly.

## Next
1. Source-page verification and creator permission evidence.
2. Authorised media import and minimal technical validation.
3. Optional blur for non-attribution sensitive details.
4. Manual final preview and per-platform approval.
5. Official YouTube Shorts publishing, then other platforms.
