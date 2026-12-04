from fastapi import FastAPI, Query, HTTPException
from .discovery import search_commons, discover_funny_videos, FUNNY_CATEGORIES

app = FastAPI(
    title="REELBOT AI",
    version="0.2.0",
    description="Funny Shorts discovery with rights evidence. Downloading and publishing remain disabled until authorised workflows are implemented.",
)

@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "reelbot-ai",
        "publishing_enabled": False,
        "downloading_enabled": False,
        "categories": list(FUNNY_CATEGORIES),
    }

@app.get("/categories")
def categories():
    return {key: value["label"] for key, value in FUNNY_CATEGORIES.items()}

@app.get("/discover")
def discover(q: str = Query(min_length=2), limit: int = Query(default=10, ge=1, le=30)):
    try:
        return {"query": q, "items": search_commons(q, limit)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Discovery provider error: {type(exc).__name__}")

@app.get("/discover/funny")
def discover_funny(
    categories: list[str] | None = Query(default=None),
    limit_per_category: int = Query(default=5, ge=1, le=20),
):
    try:
        return discover_funny_videos(categories, limit_per_category)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Discovery provider error: {type(exc).__name__}")
