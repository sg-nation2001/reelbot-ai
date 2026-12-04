# REELBOT AI

A funny-video discovery and Shorts publishing assistant. The product goal is deliberately simple: find suitable short funny videos, verify that reuse is authorised, make only necessary technical adjustments, show a preview, and publish only after the owner's approval.

## Product rules

- Shorts only; no long-form video workflow.
- Minimal editing: preserve the source video. Only perform technical conversion when required for Shorts compatibility, trimming only when necessary, and user-requested blur for unrelated sensitive details.
- Never remove creator watermarks, channel names, attribution, or source identifiers to disguise ownership. Blurring a watermark does not grant reuse rights.
- Never download videos from social platforms by scraping or bypassing their controls.
- A video is eligible only when there is credible evidence of permission or a licence that allows the intended redistribution and commercial use where monetisation is planned.
- Check audio/music rights separately from visual rights.
- Unknown or ambiguous rights = reject / request human review.
- Every upload requires explicit manual approval.
- Rights clearance does not guarantee YouTube monetisation. YouTube's reused-content policy can reject minimally changed reposts even when permission exists. The channel owner must accept this risk or focus on creator-supplied/licensed content with meaningful permission and a platform-compliant format.

## Discovery sources

Initial adapters should prioritise:
1. Wikimedia Commons files with explicit licence metadata.
2. Public-domain collections, verifying each individual item and any audio rights.
3. Direct creator submissions and written permissions that expressly cover editing, reposting, platforms, territory, duration, and commercial use.
4. Openverse as a discovery index only; verify rights on the original source page.

YouTube, Instagram, and TikTok may be used for trend research and creator outreach, not as automatic download sources for other people's uploads.

## Current implementation

- Wikimedia Commons metadata discovery
- Conservative licence triage
- FastAPI health and discovery endpoints
- Human approval gate helper
- GitHub Actions test workflow

Not implemented yet: authorised media fetching, video technical validation, blur editor, persistent queue/database, Android app, TinyFish adapter, or social platform publishing.

## Quick start (Python 3.11+)

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn reelbot.api:app --reload
```

Open http://127.0.0.1:8000/docs

## Discover candidates

```bash
python -m reelbot.cli discover --query "funny cat" --limit 10
```

Discovery returns source metadata and rights evidence. It does not download or republish media.

## Environment

Copy `.env.example` to `.env`. Never commit API keys, OAuth tokens, or passwords.

## Roadmap

1. Improve funny Shorts discovery and source/rights records.
2. Add authorised download/import and a minimal technical processing pipeline.
3. Add manual review queue and explicit per-platform approval.
4. Add official YouTube Shorts publishing; then Instagram/Facebook Reels.
5. Add Android control app and cloud scheduling.
6. Add TinyFish as optional discovery assistance with non-paid fallback.

## Licence

Project source code: MIT. This does not change the licences of discovered media.
