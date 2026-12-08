COMEDY_AI_HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#090d0b"><title>REELBOT AI · Comedy AI</title>
<style>
:root{color-scheme:dark;--bg:#090d0b;--panel:#111a15;--line:#294334;--muted:#91a398;--green:#91dfaa;--amber:#e7c17f;--red:#ff9188;--blue:#8bcbd0}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 15% 0,#183321,transparent 42%),var(--bg);color:#e7eee9;font:14px Inter,system-ui,sans-serif}
nav{position:sticky;top:0;z-index:10;display:flex;gap:7px;overflow:auto;padding:9px 14px;background:#0d1412f2;border-bottom:1px solid #355341}nav a{white-space:nowrap;color:#dcebe0;text-decoration:none;border:1px solid #314638;border-radius:8px;padding:8px 11px;font-size:12px}nav a.active{border-color:var(--green);color:var(--green)}
main{max-width:1440px;margin:auto;padding:20px}.head{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}.eyebrow{font:10px ui-monospace,monospace;letter-spacing:.16em;color:var(--green)}h1{font-size:26px;margin:5px 0}.sub{color:var(--muted);font-size:12px;line-height:1.6}.actions{display:flex;gap:8px;flex-wrap:wrap}
button{background:#17231b;color:#e7eee9;border:1px solid var(--line);border-radius:9px;padding:9px 12px;font:inherit;cursor:pointer}button:hover{border-color:var(--green)}button.primary{background:#24422e;border-color:#548363;color:#d8f4df;font-weight:700}button:disabled{opacity:.45;cursor:wait}
.stats{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:18px 0}.stat,.panel,.card{background:linear-gradient(145deg,#142019,#0e1511);border:1px solid var(--line);border-radius:13px}.stat{padding:13px}.stat small{display:block;color:var(--muted);font-size:11px}.stat b{display:block;font:25px ui-monospace,monospace;color:var(--green);margin-top:5px}
.panel{padding:15px;margin:12px 0}.notice{border:1px solid #665033;background:#241e14;color:#e5c996;border-radius:10px;padding:11px;font-size:11px;line-height:1.6;margin-top:12px}.toolbar{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0}.toolbar input,.toolbar select,input{background:#0a100c;color:#e7eee9;border:1px solid #355341;border-radius:8px;padding:10px;font:inherit}.toolbar input{flex:1;min-width:180px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.card{overflow:hidden;min-width:0}.preview{width:100%;aspect-ratio:16/9;background:#050806;display:block;object-fit:contain}.body{padding:12px}.title{font-size:13px;font-weight:750;line-height:1.4;min-height:36px}.meta{display:flex;gap:6px;flex-wrap:wrap;margin:8px 0}.tag{font:10px ui-monospace,monospace;padding:4px 7px;border:1px solid #405347;border-radius:20px;color:var(--muted)}.tag.pass{color:var(--green);border-color:#37664a}.tag.reject{color:var(--red);border-color:#75443f}.reason{font-size:11px;line-height:1.5;color:#b7c6bb;min-height:34px;margin:8px 0}.buttons{display:flex;gap:7px}.buttons button{flex:1;font-size:11px;padding:8px 5px}.status{min-height:24px;color:var(--muted);font-size:11px;padding:8px 0}.empty{border:1px dashed #405347;color:var(--muted);padding:28px;text-align:center;border-radius:12px;line-height:1.6}
.login{max-width:470px;margin:50px auto}.login form{display:flex;gap:8px;flex-wrap:wrap}.login input{flex:1;min-width:190px}
footer{color:#718078;font-size:10px;line-height:1.6;padding:12px 0 25px}
@media(max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.stats{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media(max-width:560px){main{padding:12px}.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.body{padding:9px}.title{font-size:11px;min-height:32px}.reason{font-size:10px}.buttons button{font-size:10px}.panel{padding:11px}.stats{gap:7px}.stat{padding:10px}.stat b{font-size:21px}}
</style></head><body>
<nav aria-label="Main navigation"><a href="/">Overview</a><a href="/discover">Discovery</a><a href="/comedy-ai" class="active">Comedy AI</a><a href="/warehouse">Warehouse</a><a href="/automation">Automation</a><a href="/youtube">YouTube</a><a href="/youtube/channels">Channels</a><a href="/operator">AI Operator</a><a href="/live">Operations</a></nav>
<main>
<header class="head"><div><div class="eyebrow">FREE-TIER VISION FILTER · REAL VIDEO FRAMES</div><h1>Comedy AI Workspace</h1><div class="sub">Inspect stored videos with a vision model. Eight frames are sampled across each clip and judged in sequence against its selected category.</div></div><div class="actions"><button id="refresh">↻ Refresh</button><button id="batch" class="primary">Run all unverified checks</button><button id="logout" hidden>Sign out</button></div></header>
<section class="stats"><div class="stat"><small>Videos in queue</small><b id="total">—</b></div><div class="stat"><small>AI verified comedy</small><b id="passed">—</b></div><div class="stat"><small>Rejected as not comedy</small><b id="rejected">—</b></div><div class="stat"><small>Waiting for AI check</small><b id="pending">—</b></div><div class="stat"><small>Needs manual retry</small><b id="errors">—</b></div></section>
<section class="panel"><div class="sub"><b style="color:#dcebe0">AI engine:</b> Cloudflare Workers AI · Meta Llama 3.2 11B Vision</div><div class="sub">New downloads are checked before R2 storage. Stored videos are not continuously rescanned. New videos must pass the comedy gate before storage; scheduled publishing only processes eligible, verified assets. The free Workers AI allowance is limited to 10,000 Neurons per day; model errors are retried on later cycles rather than treated as passes.</div><div class="notice">First-time setup: Cloudflare requires acceptance of the model terms before its first use. Read the <a href="https://github.com/meta-llama/llama-models/blob/main/models/llama3_2/LICENSE" target="_blank" rel="noopener">Meta Llama License</a> and <a href="https://github.com/meta-llama/llama-models/blob/main/models/llama3_2/USE_POLICY.md" target="_blank" rel="noopener">Acceptable Use Policy</a>. Then, if you agree, use the button below to activate the model on this account.</div><label class="terms-confirm" style="display:flex;gap:9px;align-items:flex-start;margin-top:12px;font-size:12px;line-height:1.5;color:#d7e4da"><input id="termsConfirm" type="checkbox" style="margin-top:2px;accent-color:#91dfaa"> I have read and agree to the Meta Llama License and Acceptable Use Policy linked above. I authorize REELBOT to activate this model on my Cloudflare account.</label><div class="actions" style="margin-top:10px"><button id="acceptTerms" disabled>I agree · Enable free vision AI</button><span id="activationState" class="sub" role="status"></span></div><div class="notice">Only clear comedy that matches its selected category can pass. General entertainment, ordinary activity, tutorials, sports highlights without a visible comedic moment, and uncertain clips are rejected. A video must pass the visual comedy check before it can be stored or prepared for publishing. AI errors and uncertain results fail closed. A pass is a relevance screen only—not copyright clearance or a guarantee that every viewer will find the clip funny. Rejected warehouse files are quarantined from publishing; they are not permanently erased.</div></section>
<section class="panel"><div class="toolbar"><input id="search" type="search" placeholder="Search title or category"><select id="filter"><option value="all">All videos</option><option value="pending">Needs AI check</option><option value="pass">AI passed</option><option value="reject">AI rejected</option><option value="error">Needs retry</option></select></div><div class="status" id="status" role="status">Sign in to load your private video warehouse.</div><div class="grid" id="grid"></div></section>
<footer>AI checks sample eight frames at approximately 8%, 20%, 32%, 44%, 56%, 68%, 80% and 92% of the video. The contact sheet is sent to Cloudflare Workers AI for visual classification. A frame-based check can miss events between sampled frames, so uncertain clips are rejected rather than automatically approved.</footer>
</main>
<section id="login" class="panel login"><h2>Owner sign-in</h2><p class="sub">Sign in with your REELBOT owner password to inspect private warehouse videos.</p><form id="loginForm"><input id="password" type="password" autocomplete="current-password" placeholder="Owner password" required><button class="primary" type="submit">Sign in</button></form><div class="status" id="loginStatus" role="status"></div></section>
<script>
(function(){
const $=id=>document.getElementById(id);let items=[],authenticated=false,busy=false;
const esc=s=>String(s==null?"":s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
async function api(path,opts){const r=await fetch(path,Object.assign({credentials:"same-origin",cache:"no-store"},opts||{}));const d=await r.json().catch(()=>({}));if(!r.ok)throw Error(d.error||("Request failed ("+r.status+")"));return d}
function eventOf(x){return x.comedy_event||""}
function verdict(x){const e=eventOf(x);return e==="comedy_ai_pass"?"pass":e==="comedy_ai_rejected"?"reject":e==="comedy_ai_error"?"error":"pending"}
function setAuth(ok){authenticated=ok;$("login").hidden=ok;$("logout").hidden=!ok}
function render(){
 const q=$("search").value.trim().toLowerCase(),f=$("filter").value;const filtered=items.filter(x=>(!q||(String(x.title||"")+" "+String(x.category||"")).toLowerCase().includes(q))&&(f==="all"||verdict(x)===f));
 $("grid").innerHTML="";
 if(!filtered.length){$("grid").innerHTML='<div class="empty" style="grid-column:1/-1">No videos match this filter.</div>';return}
 for(const x of filtered){
  const v=verdict(x),r=x.comedy_result||{},card=document.createElement("article");card.className="card";
  const thumb=document.createElement("video");thumb.className="preview";thumb.controls=true;thumb.preload="metadata";thumb.playsInline=true;thumb.src="/api/warehouse/stream?id="+encodeURIComponent(x.asset_id);thumb.setAttribute("aria-label","Preview video "+x.asset_id);
  const body=document.createElement("div");body.className="body";
  const title=document.createElement("div");title.className="title";title.textContent=x.title||("Video #"+x.asset_id);
  const meta=document.createElement("div");meta.className="meta";meta.innerHTML='<span class="tag">'+esc(x.category||"uncategorised")+'</span><span class="tag">'+esc(x.status||"")+'</span><span class="tag '+(v==="pass"?"pass":v==="reject"?"reject":v==="error"?"reject":"")+'">'+(v==="pass"?"AI PASSED":v==="reject"?"AI REJECTED":v==="error"?"RETRY NEEDED":"NOT CHECKED")+'</span>';
  const reason=document.createElement("div");reason.className="reason";reason.textContent=r.reason||x.last_error||"No AI decision recorded yet.";
  if(r.visual_summary){const summary=document.createElement("div");summary.className="reason";summary.textContent="AI saw: "+r.visual_summary;body.append(title,meta,reason,summary)}else body.append(title,meta,reason);
  if(r.humor_evidence){const evidence=document.createElement("div");evidence.className="reason";evidence.textContent="Comedy evidence: "+r.humor_evidence;body.append(evidence)}
  if(r.confidence!==undefined){const confidence=document.createElement("div");confidence.className="meta";confidence.textContent="AI confidence: "+r.confidence+"% · Category match: "+(r.category_match?"yes":"no");body.append(confidence)}
  const buttons=document.createElement("div");buttons.className="buttons";const check=document.createElement("button");check.textContent=v==="pending"?"▶ Run AI check":"↻ Recheck";check.disabled=x.status==="publishing"||x.status==="uploaded";check.addEventListener("click",()=>checkOne(x,check));buttons.append(check);
  body.append(buttons);card.append(thumb,body);$("grid").append(card);
 }
}
function metrics(){const p=items.filter(x=>verdict(x)==="pass").length,r=items.filter(x=>verdict(x)==="reject").length;$("total").textContent=items.length;$("passed").textContent=p;$("rejected").textContent=r;$("pending").textContent=items.filter(x=>verdict(x)==="pending").length;$("errors").textContent=items.filter(x=>verdict(x)==="error").length}
async function load(){if(!authenticated)return;$("status").textContent="Loading stored videos and previous AI decisions…";try{const d=await api("/api/ai/comedy-queue");items=d.items||[];metrics();render();$("status").textContent="Loaded "+items.length+" warehouse videos · "+new Date().toLocaleTimeString()}catch(e){$("status").textContent=e.message;if(/sign in|owner/i.test(e.message))setAuth(false)}}
function waitEvent(el,name){return new Promise((resolve,reject)=>{const ok=()=>{clean();resolve()};const bad=()=>{clean();reject(Error("This video cannot be decoded by the browser."))};const clean=()=>{el.removeEventListener(name,ok);el.removeEventListener("error",bad)};el.addEventListener(name,ok,{once:true});el.addEventListener("error",bad,{once:true})})}
async function contactSheet(x){
 const v=document.createElement("video");v.muted=true;v.playsInline=true;v.preload="auto";v.src="/api/warehouse/stream?id="+encodeURIComponent(x.asset_id);
 const loaded=waitEvent(v,"loadedmetadata");v.load();await loaded;
 if(!Number.isFinite(v.duration)||v.duration<=0||v.duration>=60)throw Error("Video duration is invalid or outside the Shorts limit.");
 const canvas=document.createElement("canvas");canvas.width=1280;canvas.height=360;const ctx=canvas.getContext("2d");
 const fractions=[0.08,0.20,0.32,0.44,0.56,0.68,0.80,0.92];
 for(let i=0;i<fractions.length;i++){
  const t=Math.max(0.05,Math.min(v.duration-0.05,v.duration*fractions[i]));const seek=waitEvent(v,"seeked");v.currentTime=t;await seek;
  ctx.drawImage(v,(i%4)*320,Math.floor(i/4)*180,320,180);
 }
 v.removeAttribute("src");v.load();return canvas.toDataURL("image/jpeg",0.72);
}
async function checkOne(x,button){
 if(busy)return;busy=true;if(button)button.disabled=true;$("batch").disabled=true;$("status").textContent="Sampling video frames and asking the vision model to verify comedy: "+(x.title||x.asset_id);
 try{
  const image=await contactSheet(x);const d=await api("/api/ai/comedy-check",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({asset_id:x.asset_id,item_id:x.review_item_id,title:x.title,category:x.category,image})});
  $("status").textContent=(d.passed?"AI PASS · ":"AI REJECT · ")+d.reason;await load();return d;
 }catch(e){$("status").textContent="CHECK FAILED (not approved): "+e.message;return null}
 finally{busy=false;$("batch").disabled=false;if(button)button.disabled=false}
}
async function batch(){
 if(busy)return;const pending=items.filter(x=>verdict(x)==="pending"&&x.status!=="publishing"&&x.status!=="uploaded");
 if(!pending.length){$("status").textContent="No unverified videos are waiting.";return}
 for(let i=0;i<pending.length;i++){if(!authenticated)break;$("status").textContent="AI batch "+(i+1)+"/"+pending.length;const result=await checkOne(pending[i],null);if(!result)break}
 await load()
}
$("refresh").addEventListener("click",load);$("batch").addEventListener("click",batch);$("search").addEventListener("input",render);$("filter").addEventListener("change",render);
$("termsConfirm").addEventListener("change",()=>{$("acceptTerms").disabled=!$("termsConfirm").checked});$("acceptTerms").addEventListener("click",async()=>{const b=$("acceptTerms");if(!$("termsConfirm").checked){$("status").textContent="Read and accept both model policies before activation.";return}b.disabled=true;$("status").textContent="Activating Cloudflare vision model…";$("activationState").textContent="Checking model access…";try{const d=await api("/api/ai/accept-terms",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});if(d.accepted!==true)throw Error("Cloudflare did not confirm model activation.");$("status").textContent="Vision model activated. Run a visual comedy check to verify real inference."; $("activationState").textContent="Model activation confirmed";$("batch").disabled=false;await load()}catch(e){$("status").textContent="Activation failed: "+e.message;$("activationState").textContent="Not activated — retry after resolving the Cloudflare model access requirement."}finally{b.disabled=!$("termsConfirm").checked}});
$("loginForm").addEventListener("submit",async e=>{e.preventDefault();$("loginStatus").textContent="Signing in…";try{await api("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({password:$("password").value})});$("password").value="";setAuth(true);await load()}catch(err){$("loginStatus").textContent=err.message}});
$("logout").addEventListener("click",async()=>{try{await api("/api/logout",{method:"POST"})}catch(e){}setAuth(false);items=[];render()});
api("/api/ai/comedy-queue").then(d=>{setAuth(true);items=d.items||[];metrics();render();$("status").textContent="Connected · "+items.length+" warehouse videos"}).catch(e=>{setAuth(false);$("loginStatus").textContent=e.message});
})();
</script></body></html>'''
