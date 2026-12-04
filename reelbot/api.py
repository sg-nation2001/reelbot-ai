from fastapi import FastAPI, Query, HTTPException
from pydantic import BaseModel, Field
from .discovery import search_commons, discover_funny_videos, FUNNY_CATEGORIES
from .review_store import add_candidates, list_queue, get_item, decide_item

app = FastAPI(
    title="REELBOT AI",
    version="0.3.0",
    description="Funny Shorts discovery and human rights-review queue. Downloading and publishing remain disabled.",
)

class ImportCandidates(BaseModel):
    items: list[dict] = Field(min_length=1, max_length=100)

class ReviewDecision(BaseModel):
    decision: str
    reviewer: str = Field(min_length=1, max_length=100)
    notes: str = Field(default="", max_length=2000)
    verify_audio: bool = False
    verify_third_party: bool = False
    attribution_text: str = Field(default="", max_length=1000)

@app.get("/health")
def health():
    return {
        "status": "ok", "service": "reelbot-ai",
        "publishing_enabled": False, "downloading_enabled": False,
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

@app.post("/review/import")
def import_discoveries(payload: ImportCandidates):
    try:
        return add_candidates(payload.items)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not import candidates: {type(exc).__name__}")

@app.get("/review/queue")
def review_queue(status: str = "pending", limit: int = Query(default=50, ge=1, le=200)):
    try:
        return {"items": list_queue(status, limit)}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@app.get("/review/items/{item_id}")
def review_item(item_id: int):
    item = get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Review item not found")
    return item

@app.post("/review/items/{item_id}/decision")
def review_decision(item_id: int, payload: ReviewDecision):
    try:
        return decide_item(
            item_id=item_id, decision=payload.decision, reviewer=payload.reviewer,
            notes=payload.notes, verify_audio=payload.verify_audio,
            verify_third_party=payload.verify_third_party,
            attribution_text=payload.attribution_text,
        )
    except KeyError:
        raise HTTPException(status_code=404, detail="Review item not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
