from fastapi import FastAPI, Query, HTTPException
from .discovery import search_commons

app = FastAPI(title="REELBOT AI", version="0.1.0",
              description="Rights-first video discovery. Publishing is intentionally disabled.")

@app.get("/health")
def health():
    return {"status": "ok", "service": "reelbot-ai", "publishing_enabled": False}

@app.get("/discover")
def discover(q: str = Query(min_length=2), limit: int = Query(default=10, ge=1, le=30)):
    try:
        return {"query": q, "items": search_commons(q, limit)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Discovery provider error: {type(exc).__name__}")
