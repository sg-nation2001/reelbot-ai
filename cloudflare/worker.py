"""REELBOT AI cloud discovery preview.

This Worker intentionally exposes metadata discovery only until D1, R2 and
owner authentication are provisioned. It never downloads or publishes media.
"""
from urllib.parse import parse_qs, urlencode, urlparse

from js import fetch
from workers import WorkerEntrypoint, Response

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "REELBOT-AI/0.3 (rights-aware discovery; https://github.com/sg-nation2001/reelbot-ai)"

FUNNY_CATEGORIES = {
    "animals_and_pets": ("Animals and pets", '"funny animal" OR "funny dog" OR "funny cat" OR "cute animal" OR perro OR gato OR hund OR katze OR chien OR chat OR 動物 OR 猫 OR 犬'),
    "funny_human_moments": ("Funny human moments", '"funny people" OR "funny moment" OR "comic moment" OR humor OR humour OR comedia OR comédie OR lustig OR 笑い'),
    "unexpected_fails": ("Unexpected fails", '"funny fail" OR blooper OR mishap OR pratfall OR accidente OR fail compilación OR 転倒'),
    "pranks_and_reactions": ("Pranks and reactions", 'prank OR reaction OR surprise OR broma OR sorpresa OR streiche OR いたずら'),
    "comedy_and_skits": ("Comedy and skits", 'comedy OR sketch OR skit OR comedian OR comedia OR comédie OR komödie OR コメディ'),
    "funny_babies_and_children": ("Funny babies and children", 'baby OR toddler OR child OR children OR bebé OR bébé OR kleinkind OR 赤ちゃん'),
    "funny_sports_moments": ("Funny sports moments", '"funny sports" OR sports blooper OR football blooper OR basketball blooper OR deporte OR sport'),
    "memes_and_voiceover_comedy": ("Memes and voiceover comedy", 'meme OR parody OR satire OR voiceover OR dubbing OR parodia OR parodie OR ミーム'),
}

def _value(metadata, key):
    item = (metadata or {}).get(key) or {}
    return item.get("value") if isinstance(item, dict) else None

def _license(name):
    normalized = (name or "").lower().replace(" ", "").replace("-", "").replace("_", "")
    if not name:
        return "rejected", "No explicit licence found."
    if any(term in normalized for term in ("bync", "bynd", "noncommercial", "noderivatives")):
        return "rejected", "NonCommercial or NoDerivatives terms are incompatible with this workflow."
    if "cc0" in normalized or "publicdomain" in normalized:
        return "eligible_for_human_review", "CC0/Public Domain indication found; verify source record and all third-party rights."
    if "bysa" in normalized:
        return "eligible_for_human_review", "Attribution and ShareAlike obligations apply; verify exact version and compliance."
    if "ccby" in normalized or "creativecommonsattribution" in normalized or "attribution" in normalized:
        return "eligible_for_human_review", "Attribution required; verify exact licence version and source evidence."
    return "rejected", "Licence is unknown or not on the allowlist."

async def _search_commons(terms, limit):
    params = {
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": "filetype:video " + terms, "gsrnamespace": 6,
        "gsrlimit": max(1, min(limit, 10)), "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
    }
    response = await fetch(API + "?" + urlencode(params), {
        "headers": {"User-Agent": USER_AGENT, "Accept": "application/json"}
    })
    if not response.ok:
        raise RuntimeError("Wikimedia returned HTTP " + str(response.status))
    payload = await response.json()
    pages = (payload.get("query") or {}).get("pages") or {}
    items = []
    for page in pages.values():
        info = (page.get("imageinfo") or [{}])[0]
        mime = (info.get("mime") or "").lower()
        media_url = info.get("url") or ""
        clean_url = media_url.lower().split("?", 1)[0]
        if not (mime.startswith("video/") or clean_url.endswith((".webm", ".ogv", ".ogg", ".mp4", ".m4v", ".mov"))):
            continue
        metadata = info.get("extmetadata") or {}
        source_url = info.get("descriptionurl") or ""
        license_name = _value(metadata, "LicenseShortName")
        license_url = _value(metadata, "LicenseUrl")
        status, reason = _license(license_name)
        items.append({
            "title": page.get("title") or "Untitled video",
            "source_url": source_url,
            "media_url": media_url,
            "mime_type": info.get("mime"),
            "creator": _value(metadata, "Artist"),
            "license_name": license_name,
            "license_url": license_url,
            "rights_status": status,
            "rights_notes": reason + " Audio, embedded third-party material, privacy/publicity and trademark rights are not verified. Human review is mandatory.",
            "review_required": True,
            "download_enabled": False,
            "publish_enabled": False,
        })
    return items

HOME = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#111318"><title>REELBOT AI — Funny Shorts Studio</title>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#101114;color:#f5f5f5}
*{box-sizing:border-box}body{margin:0}header{padding:24px max(18px,calc((100vw - 1120px)/2));background:#191a1f;border-bottom:1px solid #30313a}
h1{margin:0;font-size:25px}header p{color:#a5a7b0;margin:7px 0 0;font-size:13px}
main{max-width:1120px;margin:25px auto;padding:0 18px}.top{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.badge{border:1px solid #70532c;color:#ffcf91;border-radius:30px;padding:6px 10px;font-size:11px}
.notice{background:#27231d;border:1px solid #70532c;color:#ffdb9d;border-radius:12px;padding:13px;font-size:13px;line-height:1.5;margin:18px 0}
.controls{display:flex;gap:9px;flex-wrap:wrap;margin:16px 0}button,select{background:#262830;color:#fff;border:1px solid #41434d;border-radius:9px;padding:11px 14px;cursor:pointer}
button.primary{background:#f07824;border-color:#f07824;color:#171717;font-weight:700}button:disabled{opacity:.45;cursor:not-allowed}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}.card{background:#1b1c22;border:1px solid #343640;border-radius:14px;overflow:hidden}
.preview{width:100%;aspect-ratio:16/9;background:#090a0c;display:block;object-fit:contain}.body{padding:14px}
.title{font-weight:700;margin-bottom:7px}.meta{font-size:12px;color:#b4b6c0;line-height:1.65;overflow-wrap:anywhere}
.pill{display:inline-block;border-radius:30px;background:#343640;padding:4px 8px;font-size:11px;margin:4px 4px 4px 0}
.good{color:#9fe2ad}.warn{color:#ffcc80}a{color:#ffad69}.check{display:flex;gap:8px;align-items:center;font-size:13px;margin-top:10px}
#status{color:#b8bbc5;font-size:13px;margin:12px 0}.empty{padding:35px;color:#aeb0b9;text-align:center;background:#1b1c22;border-radius:12px}
footer{max-width:1120px;margin:28px auto;padding:0 18px 30px;color:#858894;font-size:12px}
@media(max-width:600px){main{margin:16px auto}.controls>*{flex:1}}
</style></head><body>
<header><h1>REELBOT AI <span style="color:#f07824">/ Funny Shorts Studio</span></h1><p>Discover funny clips, inspect licence evidence, and shortlist candidates for human review.</p></header>
<main>
<div class="top"><strong>Discovery workspace</strong><span class="badge">Cloud preview · metadata only</span></div>
<div class="notice">A search result is not copyright clearance. Open the original source and verify the exact licence, attribution, audio/music, third-party and privacy rights. Only explicitly reusable material may proceed to review. Nothing is downloaded or published automatically.</div>
<div class="controls"><select id="category"><option value="">All funny categories</option></select><select id="limit"><option value="3">3 per category</option><option value="5" selected>5 per category</option><option value="10">10 per category</option></select><button class="primary" id="search">Find funny videos</button></div>
<div id="status">Loading categories…</div><div id="results" class="grid"><div class="empty">Choose a category and search to discover candidate videos.</div></div>
</main><footer>REELBOT AI · Human approval required · No automatic downloading or publishing · Creator attribution and watermarks must be preserved.</footer>
<script>
const $=id=>document.getElementById(id);let items=[];
const safe=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function init(){try{const r=await fetch("/api/categories");if(!r.ok)throw Error("Could not load categories");const cats=await r.json();Object.entries(cats).forEach(([k,v])=>{const o=document.createElement("option");o.value=k;o.textContent=v;$("category").append(o)});$("status").textContent="Ready. "+Object.keys(cats).length+" categories available."}catch(e){$("status").textContent=e.message}}
async function search(){const btn=$("search");btn.disabled=true;$("status").textContent="Searching Wikimedia Commons…";$("results").innerHTML="";
try{const p=new URLSearchParams({limit:$("limit").value});if($("category").value)p.set("category",$("category").value);const r=await fetch("/api/discover?"+p);const d=await r.json();if(!r.ok)throw Error(d.error||"Search failed");items=d.items||[];$("status").textContent="Found "+items.length+" candidates. Check each source before considering reuse.";render()}catch(e){$("status").textContent="Search error: "+e.message;$("results").innerHTML='<div class="empty">Discovery is temporarily unavailable. Please try again.</div>'}finally{btn.disabled=false}}
function render(){const root=$("results");root.innerHTML="";if(!items.length){root.innerHTML='<div class="empty">No video candidates found. Try another category or search later.</div>';return}
items.forEach(item=>{const c=document.createElement("article");c.className="card";const playable=item.media_url&&/^https:\/\//i.test(item.media_url);c.innerHTML=(playable?'<video class="preview" controls preload="metadata" playsinline src="'+safe(item.media_url)+'"></video>':'<div class="preview" style="display:grid;place-items:center;color:#aaa">Preview unavailable</div>')+'<div class="body"><div class="title">'+safe(item.title)+'</div><span class="pill">'+safe(item.license_name||"Licence missing")+'</span><span class="pill '+(item.rights_status==="eligible_for_human_review"?"good":"warn")+'">'+safe(item.rights_status)+'</span><div class="meta">Creator: '+safe(item.creator||"Not listed")+'<br>Rights note: '+safe(item.rights_notes)+'<br><a href="'+safe(item.source_url)+'" target="_blank" rel="noopener noreferrer">Open original file page ↗</a><br>'+(item.license_url?'<a href="'+safe(item.license_url)+'" target="_blank" rel="noopener noreferrer">Inspect licence ↗</a>':'Licence link unavailable')+'</div><div class="meta warn">Candidate only — audio and third-party rights are not verified.</div></div>';root.append(c)})}
$("search").addEventListener("click",search);init();
</script></body></html>"""

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        url = urlparse(request.url)
        if request.method == "GET" and url.path == "/":
            return Response(HOME, headers={"content-type": "text/html; charset=utf-8"})
        if request.method == "GET" and url.path == "/health":
            return Response.json({
                "status": "ok", "service": "reelbot-ai",
                "mode": "cloud_discovery_preview",
                "discovery_enabled": True, "review_queue_enabled": False,
                "persistent_database": False, "media_storage": False,
                "authentication": False, "publishing_enabled": False,
            })
        if request.method == "GET" and url.path == "/api/categories":
            return Response.json({key: value[0] for key, value in FUNNY_CATEGORIES.items()})
        if request.method == "GET" and url.path == "/api/discover":
            query = parse_qs(url.query)
            category = (query.get("category") or [""])[0]
            try:
                limit = max(1, min(int((query.get("limit") or ["5"])[0]), 10))
            except ValueError:
                return Response.json({"error": "limit must be a number"}, {"status": 400})
            selected = [category] if category else list(FUNNY_CATEGORIES)
            if any(key not in FUNNY_CATEGORIES for key in selected):
                return Response.json({"error": "Unknown category"}, {"status": 400})
            results, seen = [], set()
            failures = []
            for key in selected:
                label, terms = FUNNY_CATEGORIES[key]
                try:
                    found = await _search_commons(terms, limit)
                    for item in found:
                        source = item.get("source_url") or item.get("media_url")
                        if source and source not in seen:
                            seen.add(source)
                            item["category"] = key
                            item["category_label"] = label
                            results.append(item)
                except Exception as exc:
                    failures.append({"category": key, "error": type(exc).__name__})
            return Response.json({
                "provider": "Wikimedia Commons", "items": results,
                "results_count": len(results), "categories_requested": selected,
                "provider_errors": failures,
                "rights_notice": "Candidates only. Verify licence, audio, attribution and third-party rights manually.",
            })
        if url.path.startswith("/api/review") or url.path.startswith("/api/media"):
            return Response.json({
                "error": "Cloud review queue and media storage are not enabled yet. They require configured D1, R2 and owner authentication."
            }, {"status": 503})
        return Response.json({"error": "Not found"}, {"status": 404})
