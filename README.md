# REELBOT AI

A rights-first video discovery and short-form editing assistant. Every candidate must carry source and licence evidence, and **nothing is published without explicit human approval**.

## Current status

This repository contains the first runnable foundation:
- Wikimedia Commons discovery adapter (metadata/API based)
- rights-evidence records and conservative licence gate
- FastAPI service for health, discovery, and review queue
- GitHub Actions validation workflow
- configuration via environment variables

Not implemented yet: media downloading/transcoding, Android app, TinyFish adapter, persistent cloud database, and platform publishing. These will be added only with tested APIs and explicit credentials.

## Safety and rights rules

- A publicly viewable video is not automatically reusable.
- Prefer CC0 and Public Domain. CC BY / CC BY-SA require attribution and licence compliance.
- Reject non-commercial, no-derivatives, unknown, or ambiguous licences by default.
- Check audio, privacy/publicity, trademarks, and third-party material separately.
- A licence check is evidence triage, not a legal guarantee.
- Publishing is disabled in this foundation. Approval must be recorded before any future publisher can run.

## Quick start (Python 3.11+)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn reelbot.api:app --reload
```

Open http://127.0.0.1:8000/docs

## Discover candidates

```bash
python -m reelbot.cli discover --query "funny cat" --limit 10
```

Discovery returns metadata and rights evidence. It does not download or republish media.

## Environment

Copy `.env.example` to `.env`. Do not commit tokens or API keys. TinyFish integration is intentionally not enabled until its current API contract and credentials are configured.

## Roadmap

1. Discovery and rights evidence (current foundation)
2. Review/approval workflow and durable database
3. Editing pipeline (FFmpeg) for explicitly licensed assets
4. TinyFish-assisted research with a compliant fallback
5. YouTube, Instagram and Facebook official API integrations
6. Android control app
7. Cloud deployment and monitoring

## Licence

Project source code: MIT. This does not change the licences of discovered media.
