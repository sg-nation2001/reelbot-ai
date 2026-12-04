# REELBOT AI

A funny-video discovery and Shorts publishing assistant. The target is simple: find funny short videos across the selected categories and languages, check reuse evidence, preserve the original footage with minimal changes, show a preview, and publish only after explicit approval.

## Content strategy

All languages; mixed funny content:
- Animals and pets
- Funny human moments
- Unexpected fails
- Pranks and reactions
- Comedy and skits
- Funny babies and children
- Funny sports moments
- Memes and voiceover comedy

## Important rights rules

- Publicly viewable does not mean reusable.
- A discovery result is never automatically cleared for upload.
- Prefer CC0, Public Domain, CC BY and CC BY-SA only after verifying exact terms, source page and attribution obligations.
- Reject NonCommercial, NoDerivatives, unknown and ambiguous licences for this commercial/minimal-edit workflow.
- Check music/audio rights separately.
- Written creator permission must expressly cover reposting, editing (if any), monetisation, platforms and duration.
- Do not remove creator watermarks, channel names or attribution to disguise ownership. Blurring a watermark does not grant rights.
- Rights evidence is triage, not a guarantee against claims.
- YouTube monetisation may reject minimally changed reused content even when permission exists.

## Current discovery implementation

- Wikimedia Commons metadata-only search.
- Eight selected categories with multilingual search terms.
- Video MIME/extension filtering.
- Creator, source URL, licence name and licence URL captured where available.
- Conservative rights status; audio remains unverified.
- Results require human review. This version does not download or publish videos.

### Run

```bash
pip install -r requirements.txt
python -m reelbot.cli discover-funny --limit-per-category 5
```

Or choose categories:

```bash
python -m reelbot.cli discover-funny --categories animals_and_pets funny_sports_moments --limit-per-category 5
```

### API

```bash
uvicorn reelbot.api:app --reload
```

- `GET /health`
- `GET /categories`
- `GET /discover/funny?limit_per_category=5`
- `GET /discover/funny?categories=animals_and_pets&categories=unexpected_fails`

## Roadmap

1. Expand rights-aware funny Shorts discovery.
2. Add permission evidence review and duplicate/risk checks.
3. Add authorised download/import and minimal technical processing.
4. Add manual preview and per-platform approval.
5. Add official YouTube Shorts publishing, then Instagram/Facebook Reels.
6. Add Android control app, cloud scheduling and optional TinyFish research assistance.

## Not implemented yet

Automated creator permission acquisition, reliable copyright clearance, social-media downloading, FFmpeg blur interface, Android app, persistent cloud database, TinyFish integration and platform publishing.

## Project code licence

MIT. This does not change the licences of discovered media.
