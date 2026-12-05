from fastapi import FastAPI, Query, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
from pathlib import Path
from .media_import import DEFAULT_IMPORT_DIR
from pydantic import BaseModel, Field
from .discovery import search_commons, discover_funny_videos, FUNNY_CATEGORIES
from .review_store import add_candidates, list_queue, get_item, decide_item
from .media_import import import_approved_video
from .publishing import PublishRequest, prepare_publish

app = FastAPI(
    title="REELBOT AI",
    version="0.4.0",
    description="Rights-aware Shorts discovery and review, with a separate local production agent for rendering and YouTube publishing.",
)

class ImportCandidates(BaseModel):
    items: list[dict] = Field(min_length=1, max_length=100)

class PreparePublish(BaseModel):
    platform: str
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=5000)
    visibility: str = "private"
    platform_approved: bool = False

class ReviewDecision(BaseModel):
    decision: str
    reviewer: str = Field(min_length=1, max_length=100)
    notes: str = Field(default="", max_length=2000)
    verify_audio: bool = False
    verify_third_party: bool = False
    attribution_text: str = Field(default="", max_length=1000)

@app.get("/", response_class=HTMLResponse)
def review_dashboard():
    return HTMLResponse("""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>REELBOT AI — Review Studio</title>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#101114;color:#f5f5f5}
*{box-sizing:border-box}body{margin:0}header{padding:22px max(18px,calc((100vw - 1120px)/2));background:#191a1f;border-bottom:1px solid #30313a}
h1{margin:0;font-size:23px}header p{color:#a5a7b0;margin:6px 0 0;font-size:13px}
main{max-width:1120px;margin:24px auto;padding:0 18px}.bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:18px}
button,select{background:#262830;color:#fff;border:1px solid #41434d;border-radius:9px;padding:10px 14px;cursor:pointer}
button.primary{background:#f07824;border-color:#f07824;color:#171717;font-weight:700}
button:disabled{opacity:.45;cursor:not-allowed}.tabs{display:flex;gap:8px;margin-bottom:18px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:15px}
.card{background:#1b1c22;border:1px solid #343640;border-radius:14px;overflow:hidden}
.preview{width:100%;aspect-ratio:16/9;background:#090a0c;display:block;object-fit:contain}
.body{padding:14px}.title{font-weight:700;margin-bottom:7px}.meta{font-size:12px;color:#b4b6c0;line-height:1.6;overflow-wrap:anywhere}
.pill{display:inline-block;border-radius:30px;background:#343640;padding:4px 8px;font-size:11px;margin:4px 4px 4px 0}
.warn{color:#ffcc80}.ok{color:#9fe2ad}.actions{display:flex;gap:8px;align-items:center;margin-top:12px;flex-wrap:wrap}
.notice{background:#27231d;border:1px solid #70532c;color:#ffdb9d;border-radius:10px;padding:12px;font-size:13px;margin-bottom:16px}
#status{color:#b8bbc5;font-size:13px;margin:10px 0}.hidden{display:none}.empty{padding:30px;color:#aeb0b9;text-align:center}
a{color:#ffad69}.check{display:flex;gap:8px;align-items:center;font-size:13px}
@media(max-width:600px){main{margin:16px auto}.bar>*{flex:1}}
</style></head><body>
<header><h1>REELBOT AI <span style="color:#f07824">/ Review Studio</span></h1><p>Discover funny videos, inspect source evidence, and import candidates for human review.</p></header>
<main>
<div class="notice">Preview only: a playable source file is not proof of reuse permission. Do not import or publish unless the original licence or written creator permission is verified. Creator watermarks and attribution must remain intact.</div>
<div class="tabs"><button id="discoverTab" class="primary">Discover videos</button><button id="queueTab">Review queue</button></div>
<section id="discoverPane">
<div class="bar"><select id="category"><option value="">All funny categories</option></select><select id="limit"><option>3</option><option selected>5</option><option>10</option></select><button class="primary" id="search">Find videos</button><button id="import" disabled>Import selected (<span id="selectedCount">0</span>)</button></div>
<div id="status">Ready to search Wikimedia Commons metadata.</div><div id="results" class="grid"></div>
</section>
<section id="queuePane" class="hidden"><div class="bar"><select id="queueStatus"><option>pending</option><option>approved</option><option>rejected</option><option>all</option></select><button class="primary" id="refreshQueue">Refresh queue</button></div><div id="queueResults" class="grid"></div></section>
</main>
<script>
const $=id=>document.getElementById(id);let found=[];let selected=new Set();
async function loadCategories(){
 const select=$("category");
 select.innerHTML='<option value="">All funny categories</option>';
 try{
  const response=await fetch("/categories");
  if(!response.ok)throw new Error("Categories API returned "+response.status);
  const categories=await response.json();
  Object.entries(categories).forEach(([key,label])=>{
   const option=document.createElement("option");
   option.value=key;option.textContent=label;select.append(option);
  });
  $("status").textContent="Ready. "+Object.keys(categories).length+" categories loaded.";
 }catch(error){
  $("status").textContent="Could not load categories: "+error.message+". Refresh the page.";
 }
}
loadCategories();
function safe(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function updateCount(){$("selectedCount").textContent=selected.size;$("import").disabled=!selected.size}
function renderFound(){
 const root=$("results");root.innerHTML="";
 if(!found.length){root.innerHTML='<div class="empty">No candidates returned. Try another category or search later.</div>';return}
 found.forEach((item,i)=>{
  const r=item.rights||{};const card=document.createElement("article");card.className="card";
  const playable=item.media_url&&/^https:\/\//i.test(item.media_url);
  card.innerHTML=(playable?'<video class="preview" controls preload="metadata" playsinline src="'+safe(item.media_url)+'"></video>':'<div class="preview" style="display:grid;place-items:center;color:#aaa">Preview unavailable</div>')+
  '<div class="body"><div class="title">'+safe(item.title||"Untitled video")+'</div><div class="meta">'+safe(item.category_label||item.category)+'</div>'+
  '<span class="pill">'+safe(r.license_name||"Licence missing")+'</span><span class="pill warn">'+safe(r.status||"needs review")+'</span>'+
  '<div class="meta">Creator: '+safe(r.creator||"Not listed")+'<br>Audio rights: Not verified<br>Source: <a target="_blank" rel="noopener" href="'+safe(item.source_url)+'">Original file page</a><br>Licence: '+(r.license_url?'<a target="_blank" rel="noopener" href="'+safe(r.license_url)+'">Licence details</a>':'Not supplied')+'</div>'+
  '<label class="check"><input type="checkbox" data-index="'+i+'"> Select for review queue</label><div class="meta warn">Candidate only — source and all rights require human verification.</div></div>';
  root.append(card);
 });
 root.querySelectorAll('input[type=checkbox]').forEach(el=>el.addEventListener("change",e=>{const i=Number(e.target.dataset.index);e.target.checked?selected.add(i):selected.delete(i);updateCount()}));
}
async function search(){
 $("status").textContent="Searching sources…";$("results").innerHTML="";found=[];selected.clear();updateCount();
 const cat=$("category").value;const limit=$("limit").value;const params=new URLSearchParams({limit_per_category:limit});if(cat)params.append("categories",cat);
 try{
  const res=await fetch("/discover/funny?"+params);
  const data=await res.json();
  if(!res.ok)throw Error(data.detail||"Discovery failed");
  found=data.items||[];
  const failed=Object.entries(data.categories||{}).filter(([key,value])=>value.error).map(([key,value])=>value.label+": "+value.error);
  $("status").textContent="Found "+found.length+" candidate(s) across "+(data.categories_requested||[]).length+" selected categories."+(failed.length?" Provider errors: "+failed.join(", "):"")+" Results are not copyright-cleared.";
  renderFound();
 }catch(e){$("status").textContent="Search error: "+e.message}
}
async function importSelected(){
 const items=[...selected].map(i=>found[i]);if(!items.length)return;
 $("import").disabled=true;$("status").textContent="Importing selected candidates…";
 try{const res=await fetch("/review/import",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({items})});const data=await res.json();if(!res.ok)throw Error(data.detail||"Import failed");$("status").textContent="Imported "+data.added+"; already in queue "+data.already_present+".";selected.clear();updateCount()}
 catch(e){$("status").textContent="Import error: "+e.message;updateCount()}
}
async function sendDecision(id,decision,audio,third,reviewer,notes,attribution,card){
 const status=card.querySelector(".decisionStatus");
 if(!reviewer.trim()){status.textContent="Enter reviewer name first.";return}
 if(decision==="approved"&&(!audio||!third)){status.textContent="Approval blocked: verify audio and third-party rights first.";return}
 if(decision==="approved"&&!confirm("Confirm you personally checked the source licence, audio, third-party rights and any creator permission?"))return;
 status.textContent="Saving decision…";
 try{
  const res=await fetch("/review/items/"+id+"/decision",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({decision,reviewer,notes,verify_audio:audio,verify_third_party:third,attribution_text:attribution})});
  const data=await res.json();if(!res.ok)throw Error(data.detail||"Decision failed");
  status.textContent="Decision saved: "+decision+". No video was uploaded.";
  await refreshQueue();
 }catch(e){status.textContent="Could not save: "+e.message}
}
async function refreshQueue(){
 $("queueResults").innerHTML='<div class="empty">Loading queue…</div>';
 try{const res=await fetch("/review/queue?status="+encodeURIComponent($("queueStatus").value));const data=await res.json();if(!res.ok)throw Error(data.detail||"Queue failed");
 const root=$("queueResults");root.innerHTML="";
 (data.items||[]).forEach(item=>{
  const card=document.createElement("article");card.className="card";
  card.innerHTML='<div class="body"><div class="title">'+safe(item.title)+'</div><span class="pill">'+safe(item.review_status)+'</span><span class="pill">'+safe(item.license_name||"Licence missing")+'</span><div class="meta">Creator: '+safe(item.creator||"Not listed")+'<br>Category: '+safe(item.category||"")+'<br><a target="_blank" rel="noopener" href="'+safe(item.source_url)+'">Open original source</a><br><a target="_blank" rel="noopener" href="'+safe(item.license_url||item.source_url)+'">Inspect licence/source</a><br>Audio rights verified: '+(item.audio_rights_verified?"Yes":"No")+'<br>Third-party rights verified: '+(item.third_party_rights_verified?"Yes":"No")+'</div>'+
  (item.review_status==="pending"?'<div class="meta" style="margin-top:12px">Human review checklist</div><label class="check"><input type="checkbox" class="audio"> Audio/music rights checked</label><label class="check"><input type="checkbox" class="third"> Third-party/privacy rights checked</label><input class="reviewer" placeholder="Your reviewer name" value="Channel owner" style="width:100%;margin-top:8px;padding:9px;background:#111;color:white;border:1px solid #444;border-radius:8px"><textarea class="attribution" placeholder="Required attribution (if applicable)" style="width:100%;margin-top:8px;padding:9px;background:#111;color:white;border:1px solid #444;border-radius:8px"></textarea><textarea class="notes" placeholder="Review notes / creator permission evidence reference" style="width:100%;margin-top:8px;padding:9px;background:#111;color:white;border:1px solid #444;border-radius:8px"></textarea><div class="actions"><button class="approve primary">Approve review</button><button class="reject">Reject</button></div><div class="meta decisionStatus"></div>':item.review_status==="approved"?'<div class="actions"><button class="importMedia primary">Import approved video to this PC</button></div><div class="meta decisionStatus">Import saves a local copy only; no upload.</div>':'')+'</div>';
  root.append(card);
  if(item.review_status==="pending"){
   const $c=card.querySelector.bind(card);
   $c(".approve").onclick=()=>sendDecision(item.id,"approved",$c(".audio").checked,$c(".third").checked,$c(".reviewer").value,$c(".notes").value,$c(".attribution").value,card);
   $c(".reject").onclick=()=>sendDecision(item.id,"rejected",false,false,$c(".reviewer").value,$c(".notes").value,"",card);
  } else if(item.review_status==="approved"){
   card.querySelector(".importMedia").onclick=async()=>{
    const status=card.querySelector(".decisionStatus");
    if(!confirm("Import this approved video file to your local REELBOT data/imports folder? This will not publish it."))return;
    status.textContent="Importing video…";
    try{const res=await fetch("/review/items/"+item.id+"/import",{method:"POST"});const data=await res.json();if(!res.ok)throw Error(data.detail||"Import failed");status.innerHTML="Saved locally ("+data.bytes+" bytes). <a target=\"_blank\" rel=\"noopener\" href=\""+safe(data.preview_url)+"\">Preview imported video</a>. No upload was made."}
    catch(e){status.textContent="Import failed: "+e.message}
   };
  }
 });
 if(!(data.items||[]).length)root.innerHTML='<div class="empty">No items in this queue.</div>';
 }catch(e){$("queueResults").innerHTML='<div class="empty">Could not load queue: '+safe(e.message)+'</div>'}
}
$("search").onclick=search;$("import").onclick=importSelected;$("refreshQueue").onclick=refreshQueue;
$("discoverTab").onclick=()=>{$("discoverPane").classList.remove("hidden");$("queuePane").classList.add("hidden");$("discoverTab").classList.add("primary");$("queueTab").classList.remove("primary")};
$("queueTab").onclick=()=>{$("queuePane").classList.remove("hidden");$("discoverPane").classList.add("hidden");$("queueTab").classList.add("primary");$("discoverTab").classList.remove("primary");refreshQueue()};
</script></body></html>""")

@app.get("/health")
def health():
    return {"status":"ok","service":"reelbot-ai","publishing_enabled":False,"downloading_enabled":False,"categories":list(FUNNY_CATEGORIES)}

@app.get("/categories")
def categories():
    return {key:value["label"] for key,value in FUNNY_CATEGORIES.items()}

@app.get("/discover")
def discover(q: str = Query(min_length=2), limit: int = Query(default=10, ge=1, le=30)):
    try:
        return {"query":q,"items":search_commons(q,limit)}
    except Exception as exc:
        raise HTTPException(status_code=502,detail=f"Discovery provider error: {type(exc).__name__}")

@app.get("/discover/funny")
def discover_funny(categories: list[str] | None = Query(default=None), limit_per_category: int = Query(default=5,ge=1,le=20)):
    try:
        return discover_funny_videos(categories,limit_per_category)
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502,detail=f"Discovery provider error: {type(exc).__name__}")

@app.post("/review/import")
def import_discoveries(payload: ImportCandidates):
    try:
        return add_candidates(payload.items)
    except Exception as exc:
        raise HTTPException(status_code=400,detail=f"Could not import candidates: {type(exc).__name__}")

@app.get("/review/queue")
def review_queue(status: str = "pending", limit: int = Query(default=50,ge=1,le=200)):
    try:
        return {"items":list_queue(status,limit)}
    except ValueError as exc:
        raise HTTPException(status_code=400,detail=str(exc))

@app.get("/review/items/{item_id}")
def review_item(item_id: int):
    item=get_item(item_id)
    if not item: raise HTTPException(status_code=404,detail="Review item not found")
    return item

@app.post("/review/items/{item_id}/import")
def import_reviewed_video(item_id: int):
    item = get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Review item not found")
    try:
        result = import_approved_video(item)
        result["preview_url"] = "/local-media/" + Path(result["saved_path"]).name
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Media import failed: {type(exc).__name__}")

@app.get("/local-media/{filename}")
def local_media_preview(filename: str):
    # Serve only a simple filename from the dedicated local import directory.
    if filename != Path(filename).name or not filename.lower().endswith((".webm", ".ogv", ".ogg", ".mp4", ".m4v", ".mov")):
        raise HTTPException(status_code=400, detail="Invalid media filename")
    path = Path(DEFAULT_IMPORT_DIR) / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Imported media not found")
    return FileResponse(path, media_type="video/" + path.suffix.lstrip("."), filename=filename)

@app.post("/review/items/{item_id}/decision")
def review_decision(item_id: int,payload: ReviewDecision):
    try:
        return decide_item(item_id=item_id,decision=payload.decision,reviewer=payload.reviewer,notes=payload.notes,verify_audio=payload.verify_audio,verify_third_party=payload.verify_third_party,attribution_text=payload.attribution_text)
    except KeyError: raise HTTPException(status_code=404,detail="Review item not found")
    except ValueError as exc: raise HTTPException(status_code=400,detail=str(exc))


@app.post("/review/items/{item_id}/prepare-publish")
def prepare_item_for_publishing(item_id: int, payload: PreparePublish):
    """Validate publication prerequisites; this endpoint never uploads."""
    item = get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Review item not found")
    request = PublishRequest(
        platform=payload.platform,
        title=payload.title,
        description=payload.description,
        visibility=payload.visibility,
    )
    result = prepare_publish(item, request, payload.platform_approved)
    if not result["ready"]:
        return result
    # Platform OAuth adapters are intentionally not activated until the account
    # owner authorizes the relevant official API integration.
    result["status"] = "waiting_for_platform_oauth"
    result["ready"] = False
    result["errors"] = ["Official platform OAuth authorization and upload adapter are not configured."]
    return result
