# REELBOT AI

A funny-video discovery and Shorts publishing assistant. The goal is to find funny short videos across the selected categories and languages, collect reuse evidence, preserve original footage with minimal changes, show a preview, and publish only after explicit approval.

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

## Rights rules

- Publicly viewable does not mean reusable.
- A discovery result is never automatically cleared for upload.
- Prefer CC0, Public Domain, CC BY and CC BY-SA only after verifying exact terms, source page and attribution obligations.
- Reject NonCommercial, NoDerivatives, unknown and ambiguous licences for this workflow.
- Check music/audio rights separately.
- Written creator permission must expressly cover reposting, platforms and commercial use where applicable.
- Do not remove creator watermarks, channel names or attribution to disguise ownership. Blurring a watermark does not grant rights.
- Rights evidence is triage, not a guarantee against claims.
- YouTube monetisation may reject minimally changed reused content even when permission exists.

## Implemented foundation

- Wikimedia Commons metadata-only funny-video discovery
- Eight selected categories and multilingual search terms
- Video MIME/extension filtering
- Creator, source URL, licence name and licence URL capture where available
- Conservative rights triage
- Persistent SQLite review queue
- Review queue endpoints with fail-closed approval checks for licence, audio, third-party rights and attribution
- Human decision records: pending, approved, rejected

## Run locally

Python 3.11+:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn reelbot.api:app --reload
```

Open http://127.0.0.1:8000/docs

### Discover

```bash
python -m reelbot.cli discover-funny --limit-per-category 5
```

### Import discoveries into the review queue

Call `GET /discover/funny`, then send its `items` array to `POST /review/import`.

### Review endpoints

- `GET /review/queue?status=pending`
- `GET /review/items/{id}`
- `POST /review/items/{id}/decision`

Example decision body:

```json
{
  "decision": "approved",
  "reviewer": "channel-owner",
  "notes": "Original source and permissions checked",
  "verify_audio": true,
  "verify_third_party": true,
  "attribution_text": "Creator name, CC BY 4.0"
}
```

Approval here records a human rights-review decision only. It does not trigger downloading or publishing.

## Security warning

The current API has no login/authentication and is intended for local development only. Do not expose it to the public internet or deploy it as a public service until authentication, authorization, rate limits and secure storage are implemented. Keep API tokens out of the repository.

## Not implemented yet

Automated downloads, video processing/blur, Android app, cloud database, TinyFish integration and social platform publishing.

## Roadmap

1. Rights review queue (implemented foundation).
2. Add source-page verification and manual permission evidence uploads.
3. Add authorised video import and basic technical validation.
4. Add optional blur for unrelated sensitive content while preserving attribution.
5. Add manual preview and per-platform approval.
6. Add official YouTube Shorts publishing, then Instagram/Facebook Reels.
7. Add Android control app, cloud scheduling and optional TinyFish assistance.

## Project code licence

MIT. This does not change the licences of discovered media.
