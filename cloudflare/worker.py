"""REELBOT AI zero-cost cloud studio.

Discovery metadata and owner review records live in D1. Video files are never
copied to cloud storage; candidates link to their original Wikimedia pages.
No automated downloads or publishing are implemented.
"""
import hashlib
import hmac
import json
import secrets
import time
from urllib.parse import parse_qs, urlencode, urlparse

from js import fetch
from workers import WorkerEntrypoint, Response

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "REELBOT-AI/0.4 (rights-aware discovery; https://github.com/sg-nation2001/reelbot-ai)"
COOKIE = "rb_session"
SESSION_SECONDS = 7 * 24 * 60 * 60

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

def _json(data, status=200, headers=None):
    options = {"status": status}
    if headers:
        options["headers"] = headers
    return Response.json(data, options)

def _cookie_value(request):
    raw = request.headers.get("Cookie", "") or ""
    for part in raw.split(";"):
        name, sep, value = part.strip().partition("=")
        if sep and name == COOKIE:
            return value
    return ""

def _digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def _password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310000).hex()

def _verify_password(password, salt_hex, hash_hex):
    try:
        salt = bytes.fromhex(salt_hex)
        expected = _password_hash(password, salt)
        return hmac.compare_digest(expected, hash_hex)
    except (ValueError, TypeError):
        return False

async def _owner_record(db):
    return await db.prepare("SELECT password_salt, password_hash FROM owner_credentials WHERE id = 1").first()

async def _issue_session(db):
    owner = await _owner_record(db)
    if not owner:
        raise RuntimeError("Owner account is not configured")
    expires = int(time.time()) + SESSION_SECONDS
    nonce = secrets.token_urlsafe(32)
    message = str(expires) + "." + nonce
    signature = hmac.new(
        owner["password_hash"].encode("utf-8"), message.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    token = message + "." + signature
    return f"{COOKIE}={token}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age={SESSION_SECONDS}"

def _same_origin(request):
    origin = request.headers.get("Origin")
    if not origin:
        return True
    return urlparse(origin).netloc == urlparse(request.url).netloc

async def _session(self, request):
    token = _cookie_value(request)
    if not token:
        return None
    owner = await _owner_record(self.env.DB)
    if not owner:
        return None
    try:
        expires_text, nonce, supplied_sig = token.split(".", 2)
        expires_at = int(expires_text)
        if expires_at <= int(time.time()):
            return None
        message = expires_text + "." + nonce
        expected_sig = hmac.new(
            owner["password_hash"].encode("utf-8"), message.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        if not hmac.compare_digest(supplied_sig, expected_sig):
            return None
        return {"authenticated": True, "expires_at": expires_at}
    except (ValueError, TypeError):
        return None

HOME = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#111318"><title>REELBOT AI — Funny Shorts Studio</title>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#101114;color:#f5f5f5}
*{box-sizing:border-box}body{margin:0}header{padding:22px max(18px,calc((100vw - 1120px)/2));background:#191a1f;border-bottom:1px solid #30313a}
h1{margin:0;font-size:25px}header p{color:#a5a7b0;margin:7px 0 0;font-size:13px}
main{max-width:1120px;margin:24px auto;padding:0 18px}.top{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.badge{border:1px solid #70532c;color:#ffcf91;border-radius:30px;padding:6px 10px;font-size:11px}
.notice{background:#27231d;border:1px solid #70532c;color:#ffdb9d;border-radius:12px;padding:13px;font-size:13px;line-height:1.5;margin:18px 0}
.controls{display:flex;gap:9px;flex-wrap:wrap;margin:16px 0}button,select,input,textarea{background:#262830;color:#fff;border:1px solid #41434d;border-radius:9px;padding:11px 14px}
button{cursor:pointer}button.primary{background:#f07824;border-color:#f07824;color:#171717;font-weight:700}button:disabled{opacity:.45;cursor:not-allowed}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}.card{background:#1b1c22;border:1px solid #343640;border-radius:14px;overflow:hidden}
.preview{width:100%;aspect-ratio:16/9;background:#090a0c;display:block;object-fit:contain}.body{padding:14px}
.title{font-weight:700;margin-bottom:7px}.meta{font-size:12px;color:#b4b6c0;line-height:1.65;overflow-wrap:anywhere}
.pill{display:inline-block;border-radius:30px;background:#343640;padding:4px 8px;font-size:11px;margin:4px 4px 4px 0}
.good{color:#9fe2ad}.warn{color:#ffcc80}a{color:#ffad69}
#status{color:#b8bbc5;font-size:13px;margin:12px 0}.empty{padding:30px;color:#aeb0b9;text-align:center;background:#1b1c22;border-radius:12px}
.panel{background:#1b1c22;border:1px solid #343640;border-radius:14px;padding:16px;margin:16px 0}.hidden{display:none!important}
.row{display:flex;gap:9px;flex-wrap:wrap;align-items:center}.row input{min-width:220px}.item{padding:12px 0;border-bottom:1px solid #343640}.item:last-child{border:0}
small{color:#aeb0b9}footer{max-width:1120px;margin:28px auto;padding:0 18px 30px;color:#858894;font-size:12px}
@media(max-width:600px){main{margin:16px auto}.controls>*{flex:1}}
</style></head><body>
<header><h1>REELBOT AI <span style="color:#f07824">/ Funny Shorts Studio</span></h1><p>Discover funny clips, inspect licence evidence, and manage your private review queue.</p></header>
<main>
<div class="top"><strong>Discovery workspace</strong><div class="row"><span class="badge">D1 metadata only · ₹0 storage setup</span><button id="logout" class="hidden">Sign out</button></div></div>
<div class="notice">A search result is not copyright clearance. Verify the exact licence, attribution, audio/music, third-party and privacy rights. Only explicitly reusable material may proceed to review. REELBOT stores metadata and source links only: it does not copy video files or publish automatically.</div>
<section id="login" class="panel"><h3 id="authTitle">Owner sign in</h3><p><small id="authHelp">Sign in with your private owner password.</small></p><form id="loginForm" class="row"><input id="password" type="password" autocomplete="current-password" placeholder="Owner password" required><input id="confirmPassword" class="hidden" type="password" autocomplete="new-password" placeholder="Confirm password"><button class="primary" id="authSubmit">Sign in</button></form><div id="loginMsg" class="meta"></div></section>
<section id="app" class="hidden">
<div class="controls"><select id="category"><option value="">All funny categories</option></select><select id="limit"><option value="3">3 per category</option><option value="5" selected>5 per category</option><option value="10">10 per category</option></select><button class="primary" id="search">Find funny videos</button><button id="queue">Review queue</button></div>
<div id="status">Loading categories…</div><div id="results" class="grid"><div class="empty">Choose a category and search to discover candidate videos.</div></div>
<div class="panel"><div class="top"><strong>Owner security</strong><button id="showPasswordChange">Change password</button></div><form id="changePasswordForm" class="row hidden"><input id="currentPassword" type="password" placeholder="Current password" required><input id="newPassword" type="password" placeholder="New password (12+ characters)" required><input id="confirmNewPassword" type="password" placeholder="Confirm new password" required><button class="primary">Update password</button></form><div id="passwordMsg" class="meta"></div></div><div id="queuePanel" class="panel hidden"><div class="top"><strong>Saved review queue</strong><button id="refreshQueue">Refresh</button></div><div id="queueItems" class="meta">Loading…</div></div>
</section>
</main><footer>REELBOT AI · Human approval required · No automatic downloading or publishing · Creator attribution and watermarks must be preserved.</footer>
<script>
const $=id=>document.getElementById(id);let items=[];
const safe=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(path,options={}){const r=await fetch(path,{credentials:"same-origin",...options,headers:{"Content-Type":"application/json",...(options.headers||{})}});const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||"Request failed ("+r.status+")");return d}
function signedIn(on){$("login").classList.toggle("hidden",on);$("app").classList.toggle("hidden",!on);$("logout").classList.toggle("hidden",!on)}
async function checkSession(){try{const d=await api("/api/session");if(d.authenticated){signedIn(true);init();return}const st=await api("/api/setup-status");if(!st.configured){$("authTitle").textContent="Create owner password";$("authHelp").textContent="First-time setup: choose a password with at least 12 characters."; $("confirmPassword").classList.remove("hidden");$("authSubmit").textContent="Create owner account";$("loginForm").dataset.setup="1"}signedIn(false)}catch(e){signedIn(false)}}
$("loginForm").addEventListener("submit",async e=>{e.preventDefault();$("loginMsg").textContent="Please wait…";try{const setup=$("loginForm").dataset.setup==="1";const payload=setup?{password:$("password").value,confirm_password:$("confirmPassword").value}:{password:$("password").value};await api(setup?"/api/setup-owner":"/api/login",{method:"POST",body:JSON.stringify(payload)});$("password").value="";$("confirmPassword").value="";$("loginMsg").textContent="Signed in.";signedIn(true);init()}catch(err){$("loginMsg").textContent=err.message}});
$("showPasswordChange").addEventListener("click",()=>$("changePasswordForm").classList.toggle("hidden"));
$("changePasswordForm").addEventListener("submit",async e=>{e.preventDefault();$("passwordMsg").textContent="Updating…";try{await api("/api/change-password",{method:"POST",body:JSON.stringify({current_password:$("currentPassword").value,new_password:$("newPassword").value,confirm_password:$("confirmNewPassword").value})});$("passwordMsg").textContent="Password changed. Please sign in again.";$("changePasswordForm").reset();$("changePasswordForm").classList.add("hidden");signedIn(false)}catch(err){$("passwordMsg").textContent=err.message}});
$("logout").addEventListener("click",async()=>{try{await api("/api/logout",{method:"POST",body:"{}"})}catch(e){}signedIn(false)});
async function init(){try{const cats=await api("/api/categories");if(!$("category").options.length||$("category").options.length===1)Object.entries(cats).forEach(([k,v])=>{const o=document.createElement("option");o.value=k;o.textContent=v;$("category").append(o)});$("status").textContent="Ready. "+Object.keys(cats).length+" funny categories available."}catch(e){$("status").textContent=e.message}}
async function search(){const btn=$("search");btn.disabled=true;$("status").textContent="Searching Wikimedia Commons…";$("results").innerHTML="";
try{const p=new URLSearchParams({limit:$("limit").value});if($("category").value)p.set("category",$("category").value);const d=await api("/api/discover?"+p);items=d.items||[];$("status").textContent="Found "+items.length+" candidates. Save only after checking the source and licence.";render()}catch(e){$("status").textContent="Search error: "+e.message;$("results").innerHTML='<div class="empty">Discovery is temporarily unavailable. Please try again.</div>'}finally{btn.disabled=false}}
function render(){const root=$("results");root.innerHTML="";if(!items.length){root.innerHTML='<div class="empty">No video candidates found. Try another category.</div>';return}
items.forEach((item,index)=>{const c=document.createElement("article");c.className="card";const playable=item.media_url&&/^https:\/\//i.test(item.media_url);c.innerHTML=(playable?'<video class="preview" controls preload="metadata" playsinline src="'+safe(item.media_url)+'"></video>':'<div class="preview" style="display:grid;place-items:center;color:#aaa">Preview unavailable</div>')+'<div class="body"><div class="title">'+safe(item.title)+'</div><span class="pill">'+safe(item.license_name||"Licence missing")+'</span><span class="pill '+(item.rights_status==="eligible_for_human_review"?"good":"warn")+'">'+safe(item.rights_status)+'</span><div class="meta">Creator: '+safe(item.creator||"Not listed")+'<br>Rights note: '+safe(item.rights_notes)+'<br><a href="'+safe(item.source_url)+'" target="_blank" rel="noopener noreferrer">Open original file page ↗</a><br>'+(item.license_url?'<a href="'+safe(item.license_url)+'" target="_blank" rel="noopener noreferrer">Inspect licence ↗</a>':'Licence link unavailable')+'</div><div class="meta warn">Candidate only — audio and third-party rights are not verified.</div><button class="primary save" data-index="'+index+'">Save to review queue</button></div>';root.append(c)})}
$("results").addEventListener("click",async e=>{const b=e.target.closest(".save");if(!b)return;const item=items[Number(b.dataset.index)];b.disabled=true;try{await api("/api/review",{method:"POST",body:JSON.stringify(item)});b.textContent="Saved";$("status").textContent="Candidate saved to your private D1 review queue."}catch(err){b.disabled=false;$("status").textContent=err.message}});
async function loadQueue(){const root=$("queueItems");root.textContent="Loading…";try{const d=await api("/api/review");root.innerHTML="";if(!d.items.length){root.innerHTML='<div class="empty">Your review queue is empty.</div>';return}d.items.forEach(it=>{const el=document.createElement("div");el.className="item";el.innerHTML='<strong>'+safe(it.title)+'</strong><div>'+safe(it.category)+' · '+safe(it.license_name||"Licence unknown")+' · <b>'+safe(it.review_status)+'</b></div><div><a href="'+safe(it.source_url)+'" target="_blank" rel="noopener noreferrer">Open source ↗</a></div><div class="row" style="margin-top:8px"><input placeholder="Review note" id="note-'+it.id+'"><button data-id="'+it.id+'" data-status="approved">Approve for next manual stage</button><button data-id="'+it.id+'" data-status="rejected">Reject</button></div>';root.append(el)})}catch(e){root.textContent=e.message}}
$("queueItems").addEventListener("click",async e=>{const b=e.target.closest("button[data-id]");if(!b)return;b.disabled=true;try{await api("/api/review/"+b.dataset.id+"/decision",{method:"POST",body:JSON.stringify({status:b.dataset.status,notes:$("note-"+b.dataset.id).value})});await loadQueue()}catch(err){b.disabled=false;alert(err.message)}});
$("search").addEventListener("click",search);$("queue").addEventListener("click",()=>{$("queuePanel").classList.remove("hidden");loadQueue()});$("refreshQueue").addEventListener("click",loadQueue);checkSession();
</script></body></html>"""

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        url = urlparse(request.url)
        method, path = request.method, url.path
        db = self.env.DB

        if method == "GET" and path == "/":
            return Response(HOME, headers={"content-type": "text/html; charset=utf-8"})
        if method == "GET" and path == "/health":
            try:
                await db.prepare("SELECT 1 AS ok").first()
                db_ready = True
            except Exception:
                db_ready = False
            return _json({
                "status": "ok" if db_ready else "degraded",
                "service": "reelbot-ai",
                "mode": "d1_metadata_review",
                "discovery_enabled": True,
                "review_queue_enabled": db_ready,
                "persistent_database": db_ready,
                "media_storage": False,
                "authentication": bool(await _owner_record(db)),
                "publishing_enabled": False,
                "storage_mode": "metadata_and_source_links_only",
            }, 200 if db_ready else 503)

        if method == "GET" and path == "/api/setup-status":
            owner = await _owner_record(db)
            return _json({"configured": bool(owner)}, 200, {"Cache-Control": "no-store"})

        if method == "GET" and path == "/api/categories":
            return _json({key: value[0] for key, value in FUNNY_CATEGORIES.items()})

        if method == "POST" and path == "/api/setup-owner":
            if not _same_origin(request):
                return _json({"error": "Invalid request origin"}, 403)
            try:
                body = await request.json()
                supplied = str(body.get("password", ""))
                confirm = str(body.get("confirm_password", ""))
            except Exception:
                supplied, confirm = "", ""
            if len(supplied) < 12:
                return _json({"error": "Use at least 12 characters for your password."}, 400)
            if supplied != confirm:
                return _json({"error": "Passwords do not match."}, 400)
            salt = secrets.token_bytes(16)
            try:
                await db.prepare("INSERT INTO owner_credentials (id, password_salt, password_hash, updated_at) VALUES (1, ?, ?, ?)").bind(salt.hex(), _password_hash(supplied, salt), int(time.time())).run()
            except Exception:
                return _json({"error": "Owner account is already set up. Please sign in."}, 409)
            cookie = await _issue_session(db)
            return _json({"authenticated": True}, 200, {"Set-Cookie": cookie, "Cache-Control": "no-store"})

        if method == "POST" and path == "/api/login":
            if not _same_origin(request):
                return _json({"error": "Invalid request origin"}, 403)
            try:
                body = await request.json()
                supplied = str(body.get("password", ""))
            except Exception:
                supplied = ""
            owner = await _owner_record(db)
            if not owner or not _verify_password(supplied, owner["password_salt"], owner["password_hash"]):
                return _json({"error": "Incorrect password"}, 401)
            cookie = await _issue_session(db)
            return _json({"authenticated": True}, 200, {"Set-Cookie": cookie, "Cache-Control": "no-store"})

        if method == "POST" and path == "/api/change-password":
            if not _same_origin(request):
                return _json({"error": "Invalid request origin"}, 403)
            if not await _session(self, request):
                return _json({"error": "Owner sign-in required"}, 401)
            try:
                body = await request.json()
                current = str(body.get("current_password", ""))
                new_password = str(body.get("new_password", ""))
                confirm = str(body.get("confirm_password", ""))
            except Exception:
                current, new_password, confirm = "", "", ""
            owner = await _owner_record(db)
            if not owner or not _verify_password(current, owner["password_salt"], owner["password_hash"]):
                return _json({"error": "Current password is incorrect."}, 401)
            if len(new_password) < 12 or new_password != confirm:
                return _json({"error": "New passwords must match and contain at least 12 characters."}, 400)
            if hmac.compare_digest(current, new_password):
                return _json({"error": "Choose a different password."}, 400)
            salt = secrets.token_bytes(16)
            await db.prepare("UPDATE owner_credentials SET password_salt = ?, password_hash = ?, updated_at = ? WHERE id = 1").bind(salt.hex(), _password_hash(new_password, salt), int(time.time())).run()
            return _json({"password_changed": True, "reauthenticate": True}, 200, {"Set-Cookie": f"{COOKIE}=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0", "Cache-Control": "no-store"})

        if method == "GET" and path == "/api/session":
            session = await _session(self, request)
            return _json({"authenticated": bool(session)}, 200, {"Cache-Control": "no-store"})

        if method == "POST" and path == "/api/logout":
            if not _same_origin(request):
                return _json({"error": "Invalid request origin"}, 403)
            token = _cookie_value(request)
            if token:
                await db.prepare("DELETE FROM owner_sessions WHERE token_hash = ?").bind(_digest(token)).run()
            return _json({"authenticated": False}, 200, {"Set-Cookie": f"{COOKIE}=; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age=0"})

        if method == "GET" and path == "/api/discover":
            query = parse_qs(url.query)
            category = (query.get("category") or [""])[0]
            try:
                limit = max(1, min(int((query.get("limit") or ["5"])[0]), 10))
            except ValueError:
                return _json({"error": "limit must be a number"}, 400)
            selected = [category] if category else list(FUNNY_CATEGORIES)
            if any(key not in FUNNY_CATEGORIES for key in selected):
                return _json({"error": "Unknown category"}, 400)
            results, seen, failures = [], set(), []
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
            return _json({
                "provider": "Wikimedia Commons", "items": results,
                "results_count": len(results), "categories_requested": selected,
                "provider_errors": failures,
                "rights_notice": "Candidates only. Verify licence, audio, attribution and third-party rights manually.",
            })

        if path.startswith("/api/review"):
            if not await _session(self, request):
                return _json({"error": "Owner sign-in required"}, 401)
            if not _same_origin(request):
                return _json({"error": "Invalid request origin"}, 403)

            if method == "GET" and path == "/api/review":
                result = await db.prepare(
                    "SELECT id, title, category, source_url, creator, license_name, license_url, rights_status, rights_notes, review_status, reviewer_notes, created_at, reviewed_at FROM review_items ORDER BY created_at DESC LIMIT 200"
                ).all()
                return _json({"items": result.results or []})

            if method == "POST" and path == "/api/review":
                try:
                    item = await request.json()
                    title = str(item.get("title", "Untitled"))[:500]
                    source_url = str(item.get("source_url", ""))
                    parsed_source = urlparse(source_url)
                    if parsed_source.scheme != "https" or parsed_source.hostname != "commons.wikimedia.org":
                        return _json({"error": "Only Wikimedia Commons source pages can be saved"}, 400)
                    category = str(item.get("category", "uncategorized"))[:80]
                    fields = [
                        title, category, source_url, str(item.get("media_url", ""))[:2000],
                        str(item.get("mime_type", ""))[:100], str(item.get("creator", ""))[:1000],
                        str(item.get("license_name", ""))[:200], str(item.get("license_url", ""))[:2000],
                        str(item.get("rights_status", "rejected"))[:80], str(item.get("rights_notes", ""))[:2000],
                    ]
                    await db.prepare(
                        """INSERT OR IGNORE INTO review_items
                        (title, category, source_url, media_url, mime_type, creator, license_name, license_url, rights_status, rights_notes)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
                    ).bind(*fields).run()
                    saved = await db.prepare("SELECT id FROM review_items WHERE source_url = ?").bind(source_url).first()
                    await db.prepare(
                        "INSERT INTO audit_log (event_type, item_id, actor, details_json) VALUES ('candidate_saved', ?, 'owner', ?)"
                    ).bind(saved["id"], json.dumps({"source_url": source_url})).run()
                    return _json({"saved": True, "id": saved["id"]})
                except Exception:
                    return _json({"error": "Could not save this candidate"}, 400)

            parts = path.strip("/").split("/")
            if method == "POST" and len(parts) == 4 and parts[1] == "review" and parts[3] == "decision":
                try:
                    item_id = int(parts[2])
                    body = await request.json()
                    status = str(body.get("status", ""))
                    notes = str(body.get("notes", ""))[:2000]
                    if status not in ("approved", "rejected"):
                        return _json({"error": "Decision must be approved or rejected"}, 400)
                    existing = await db.prepare("SELECT id FROM review_items WHERE id = ?").bind(item_id).first()
                    if not existing:
                        return _json({"error": "Review item not found"}, 404)
                    now = int(time.time())
                    await db.batch([
                        db.prepare("UPDATE review_items SET review_status = ?, reviewer = 'owner', reviewer_notes = ?, reviewed_at = ? WHERE id = ?").bind(status, notes, now, item_id),
                        db.prepare("INSERT INTO audit_log (event_type, item_id, actor, details_json) VALUES (?, ?, 'owner', ?)").bind("review_" + status, item_id, json.dumps({"notes": notes})),
                    ])
                    return _json({"updated": True, "id": item_id, "status": status})
                except Exception:
                    return _json({"error": "Could not update this review item"}, 400)

        return _json({"error": "Not found"}, 404)
