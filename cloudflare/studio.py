EDITOR_HTML = r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#111315"><title>REELBOT AI Video Studio</title>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#111315;color:#e7e3dc;--p:#1b1f22;--q:#252a2e;--line:#394147;--orange:#e88a45;--muted:#a6aaa8}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -20%,#30251d,#111315 55%);min-height:100vh}header{padding:17px 22px;background:#191c1f;border-bottom:1px solid var(--line);display:flex;justify-content:space-between;align-items:center}h1{font-size:19px;margin:0}h1 b{color:var(--orange)}main{max-width:1450px;margin:18px auto;padding:0 16px}button,input,select,textarea{font:inherit;color:inherit;background:var(--q);border:1px solid #424a50;border-radius:8px;padding:9px}button{cursor:pointer;font-size:12px;font-weight:650}button:hover{border-color:var(--orange)}button.primary{background:var(--orange);color:#24180f;border-color:var(--orange)}button:disabled{opacity:.4}.bar,.actions{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}.layout{display:grid;grid-template-columns:minmax(0,1fr) 310px;gap:14px}.panel{background:linear-gradient(145deg,#1d2124,#181b1e);border:1px solid var(--line);border-radius:13px;padding:14px;min-width:0}.preview{display:grid;grid-template-columns:minmax(0,1fr) 230px;gap:14px}.stage{background:#080a0b;border:1px solid #343b40;border-radius:10px;min-height:330px;display:grid;place-items:center}.stage canvas{max-width:100%;max-height:65vh}.muted{font-size:11px;color:var(--muted);line-height:1.6}.field{display:grid;gap:5px;margin:9px 0;font-size:11px;color:#c5c7c3}.field input,.field select{width:100%}.field input[type=range]{padding:0;accent-color:var(--orange)}.track{border:1px solid var(--line);background:#15191b;border-radius:9px;padding:9px;margin:8px 0}.trackhead{display:flex;justify-content:space-between;font-size:11px;margin-bottom:7px}.clips{display:flex;gap:7px;overflow:auto}.clip{flex:0 0 145px;background:#30363a;border:1px solid #515a60;border-radius:7px;padding:7px;font-size:10px;cursor:grab}.clip.active{border-color:var(--orange);background:#38291f}.clip small{display:block;color:#b6b9b6}.ai{border:1px solid #6b4b32;background:#29231e;border-radius:9px;padding:10px;margin:10px 0}.status{min-height:24px;color:#e7b17e;font-size:11px;margin-top:9px}.list{max-height:150px;overflow:auto;font-size:10px}.list div{padding:4px;border-bottom:1px solid var(--line)}a{color:#e8a16c}@media(max-width:900px){.layout{grid-template-columns:1fr}.preview{grid-template-columns:1fr}.stage{min-height:230px}}@media(max-width:550px){main{padding:0 9px}.panel{padding:10px}header{padding:14px}}
/* Mobile-first editor refinements */
html{overflow-x:hidden;scroll-behavior:smooth}
body{overflow-x:hidden}
button,input,select,textarea{max-width:100%}
@media(max-width:680px){
  header{gap:10px;align-items:center;padding:12px 12px;position:sticky;top:0;z-index:20}
  h1{font-size:15px;line-height:1.25}
  header button{min-height:40px;padding:8px 10px;white-space:nowrap}
  main{margin:10px auto;padding:0 8px}
  .bar{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin-bottom:9px}
  .bar>label,.bar>button{min-width:0;width:100%}
  .bar>label>button{width:100%;min-height:44px}
  .bar>button{min-height:44px;padding:10px 7px;font-size:12px}
  .bar>button.primary{grid-column:1/-1}
  .layout{grid-template-columns:minmax(0,1fr);gap:10px}
  .panel{padding:10px;border-radius:11px;min-width:0}
  .preview{grid-template-columns:minmax(0,1fr);gap:12px}
  .stage{min-height:0;padding:8px;min-width:0}
  .stage canvas{display:block;width:auto;height:auto;max-width:100%;max-height:52svh;object-fit:contain}
  .actions{gap:7px}
  .actions button{flex:1 1 auto;min-height:42px;padding:10px 8px}
  .field{font-size:12px;margin:8px 0}
  .field input,.field select{min-height:42px;font-size:16px;padding:9px}
  .field input[type=range]{min-height:30px}
  .track{padding:8px;margin:7px 0}
  .clips{overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x proximity;padding-bottom:5px;-webkit-overflow-scrolling:touch}
  .clip{flex-basis: min(68vw,190px);min-height:54px;scroll-snap-align:start;padding:9px}
  .trackhead{font-size:11px;gap:8px}
  .ai{padding:10px;margin:8px 0}
  .ai button{min-height:42px;padding:10px}
  .list{max-height:125px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere}
  #info,.muted{overflow-wrap:anywhere}
  #status{font-size:12px}
  aside.panel{margin-bottom:16px}
}
@media(max-width:390px){
  header{padding:10px 8px}
  h1{font-size:13px}
  header button{font-size:11px;padding:7px}
  .bar{gap:6px}
  .bar>button{font-size:11px}
  .stage canvas{max-height:46svh}
}
@media(hover:none){
  button:hover{border-color:#424a50}
  button:active{border-color:var(--orange);transform:scale(.99)}
}

/* REELBOT mobile product redesign — editor */
:root{--orange:#ff914d;--p:#151b21;--q:#202830;--line:#303b45;--muted:#a6b0b8}
body{background:radial-gradient(ellipse at 80% -20%,#392719,#10151a 55%,#0b0e12)}
header{background:#11171d;border-bottom-color:#303a43;box-shadow:0 8px 24px #0004}
.panel{background:linear-gradient(150deg,#192129,#11171d);border-color:#303a43;border-radius:15px}
.stage{border-color:#303a43;background:#05080b}
.track{background:#10161c;border-color:#303a43}
.clip{background:#202a33;border-color:#3a4650}
.clip.active{background:#39271c;border-color:var(--orange)}
.ai{background:#1e211f;border-color:#59452f}
@media(max-width:680px){
 body{padding-bottom:env(safe-area-inset-bottom)}
 header{padding:10px 12px;min-height:58px}
 header h1{font-size:14px;letter-spacing:-.2px}
 header button{font-size:12px;min-height:42px;padding:9px 11px}
 main{margin:9px auto;padding:0 9px}
 .bar{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px;background:#121920;border:1px solid #2c3740;border-radius:14px;position:sticky;top:58px;z-index:15}
 .bar>label{width:100%;min-width:0}
 .bar>label>button,.bar>button{width:100%;min-height:46px;font-size:12px;padding:9px 7px}
 .bar>button.primary{grid-column:1/-1}
 .layout{display:flex;flex-direction:column;gap:10px}
 .layout>section{order:1}
 .layout>aside{order:2}
 .panel{padding:11px;border-radius:14px}
 .preview{display:flex;flex-direction:column;gap:12px}
 .preview>div:first-child{display:flex;flex-direction:column}
 .stage{width:100%;min-height:0;padding:8px;border-radius:12px}
 .stage canvas{width:auto;height:auto;max-width:100%;max-height:52svh;object-fit:contain}
 .actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
 .actions button{min-height:45px;font-size:12px}
 #status{font-size:12px;line-height:1.5;padding:9px 10px;background:#10171d;border:1px solid #29343d;border-radius:9px}
 .preview>div:nth-child(2){display:grid;grid-template-columns:1fr 1fr;gap:0 10px}
 .preview>div:nth-child(2)>b{grid-column:1/-1;font-size:14px!important;margin:3px 0 5px}
 #info{grid-column:1/-1;padding:7px 0}
 .field{font-size:12px;min-width:0}
 .field input,.field select{min-height:44px;font-size:16px;width:100%}
 .field input[type=range]{min-height:32px}
 .preview>div:nth-child(2) .actions{grid-column:1/-1;display:grid;grid-template-columns:1fr 1fr}
 .track{padding:9px;border-radius:11px}
 .clips{overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x proximity;-webkit-overflow-scrolling:touch;padding-bottom:6px}
 .clip{flex:0 0 68vw;max-width:230px;min-height:62px;scroll-snap-align:start;padding:10px;font-size:11px}
 .trackhead{font-size:11px}
 aside.panel{margin-bottom:18px}
 .ai{padding:12px;border-radius:12px}
 .ai button{min-height:45px;width:100%;margin:4px 0;font-size:12px}
 .field input,.field select{font-size:16px}
}
@media(max-width:390px){
 header h1{font-size:12px}
 header button{font-size:11px;padding:8px}
 .bar{gap:6px;padding:8px}
 .bar>label>button,.bar>button{font-size:11px}
 .preview>div:nth-child(2){grid-template-columns:1fr}
 .preview>div:nth-child(2)>b,#info,.preview>div:nth-child(2) .actions{grid-column:1}
 .stage canvas{max-height:46svh}
}
.rb-topnav{position:sticky;top:0;z-index:1000;display:flex;gap:7px;align-items:center;flex-wrap:nowrap;overflow-x:auto;padding:10px max(14px,calc((100vw - 1240px)/2));background:#0d1412f2;border-bottom:1px solid #355341;backdrop-filter:blur(14px);scrollbar-width:thin}.rb-topnav a{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;padding:9px 13px;border:1px solid #314638;border-radius:9px;background:#17231b;color:#dcebe0;text-decoration:none;font-size:12px;font-weight:700;white-space:nowrap}.rb-topnav a:hover{border-color:#91dfaa;background:#203528}.rb-topnav a:first-child{background:#284331;border-color:#53785c}@media(max-width:600px){.rb-topnav{gap:6px;padding:8px 10px}.rb-topnav a{padding:9px 11px;font-size:11px}}</style></head><body>
<header><div style="display:flex;align-items:center;gap:12px"><img src="/brand.svg" alt="REELBOT AI" style="width:160px;max-width:42vw;height:auto"><h1><b>/ VIDEO STUDIO</b></h1></div><div style="display:flex;gap:7px;flex-wrap:wrap"><button onclick="location.href='/youtube'">YouTube Upload ↗</button><button id="back">Back to dashboard</button></div></header><nav class="rb-topnav" aria-label="Main navigation"><a href="/">Home</a><a href="/discovery">Discover</a><a href="/editor">Video Studio</a><a href="/pdf">PDF Studio</a><a href="/automation">Automation</a><a href="/pipeline">4 Stages</a><a href="/monitor">Monitor</a><a href="/youtube">YouTube</a></nav><main>
<div class="bar"><label><input id="videos" type="file" accept="video/*" multiple hidden><button onclick="document.getElementById('videos').click()">＋ Import clips</button></label><label><input id="audios" type="file" accept="audio/*" multiple hidden><button onclick="document.getElementById('audios').click()">＋ Add audio</button></label><button id="undo" disabled>Undo</button><button id="redo" disabled>Redo</button><button id="save">Save project</button><button id="load">Load project</button><input id="project" type="file" accept=".json" hidden><button class="primary" id="export">Export WebM</button></div>
<div class="layout"><section class="panel"><div class="preview"><div><div class="stage"><canvas id="canvas" width="720" height="1280"></canvas></div><div class="actions" style="margin-top:9px"><button id="play">▶ Preview</button><button id="stop">■ Stop</button><button id="prev">Previous</button><button id="next">Next</button></div><div id="status" class="status">Import local videos to begin. Your media stays on this device.</div></div>
<div><b style="font-size:13px">Clip settings</b><div id="info" class="muted">No clip selected</div><label class="field">Trim start (sec)<input id="start" type="number" min="0" step=".1" value="0"></label><label class="field">Trim end (sec)<input id="end" type="number" min="0" step=".1" value="0"></label><label class="field">Speed<select id="speed"><option>.5</option><option>.75</option><option selected>1</option><option>1.25</option><option>1.5</option><option>2</option></select></label><label class="field">Framing<select id="fit"><option value="cover">Fill / crop</option><option value="contain">Fit</option></select></label><label class="field">Brightness<input id="bright" type="range" min="50" max="150" value="100"></label><label class="field">Contrast<input id="contrast" type="range" min="50" max="150" value="100"></label><div class="actions"><button id="apply">Apply</button><button id="remove">Remove</button></div></div></div>
<h3 style="font-size:13px;margin:16px 0 5px">MULTI-CLIP TIMELINE <span class="muted">· drag to reorder</span></h3><div class="track"><div class="trackhead"><b>VIDEO TRACK</b><span id="vc">0 clips</span></div><div id="vtrack" class="clips"></div></div><div class="track"><div class="trackhead"><b>AUDIO TRACKS</b><span id="ac">0 tracks</span></div><div id="atrack" class="clips"></div></div><div class="track"><div class="trackhead"><b>SUBTITLE TRACK</b><span id="sc">0 cues</span></div><div id="strack" class="clips"></div></div>
</section><aside class="panel"><h3 style="font-size:14px;margin:0">AI EDITING ASSISTANT</h3><p class="muted">Local browser processing. First-time AI model download can be large; CPU processing may be slow.</p>
<div class="ai"><b style="font-size:12px">Scene detection</b><p class="muted">Find visual changes and suggest cut points. Review suggestions yourself; this does not identify humour.</p><button id="scenes">Analyse selected clip</button><div id="sceneList" class="list"></div></div>
<div class="ai"><b style="font-size:12px">Automatic subtitles — Whisper Tiny</b><p class="muted">Runs speech recognition in your browser with a free open model. English model; model files are cached locally.</p><button id="transcribe">Transcribe selected clip</button><button id="srt" disabled>Download SRT</button><div id="transcript" class="list"></div></div>
<div class="ai"><b style="font-size:12px">Shorts overlays</b><label class="field">Canvas format<select id="ratio" disabled><option value="9:16">9:16 Vertical · YouTube Shorts only</option></select></label><label class="field">Headline<input id="headline" maxlength="90" placeholder="WAIT FOR IT…"></label><label class="field">Caption<input id="caption" maxlength="180" placeholder="Punchline"></label><label class="field">Creator credit<input id="credit" maxlength="100" placeholder="Attribution"></label><label class="field">Channel brand overlay<input id="brandMark" maxlength="40" value="REELBOT AI" placeholder="REELBOT AI"></label><label class="field"><input id="showBrand" type="checkbox" checked> Show REELBOT AI brand mark on exported Short</label><label class="field">Text colour<select id="color"><option value="#fff">White</option><option value="#ffb36d">Orange</option><option value="#fff06a">Yellow</option></select></label><label class="field">Transition<select id="transition"><option value="cut">Hard cut</option><option value="fade">Fade to black</option></select></label></div>
<div class="ai"><b style="font-size:12px">Subtitles</b><label class="field">Import SRT<input id="srtfile" type="file" accept=".srt,text/plain"></label><label class="field">Add subtitle<input id="subtext" placeholder="Subtitle line"></label><div class="actions"><input id="subtime" type="number" min="0" step=".1" placeholder="Start sec"><button id="addsub">Add cue</button></div><div id="sublist" class="list"></div></div>
<p class="muted">Files stay in this browser; project JSON saves edit settings only. For advanced manual desktop editing use <a href="https://kdenlive.org/en/" target="_blank" rel="noopener">Kdenlive</a>.</p></aside></div></main><video id="vid" playsinline muted style="display:none"></video>
<script type="module">
const $=x=>document.getElementById(x),c=$("canvas"),g=c.getContext("2d"),v=$("vid");let clips=[],aud=[],subs=[],sel=-1,urls=[],hist=[],future=[],playing=false,whisper=null,rec=null;
const msg=t=>$("status").textContent=t,esc=s=>String(s||"").replace(/[&<>"']/g,x=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[x]));
function state(){return{clips:clips.map(x=>({...x})),subs:structuredClone(subs)}}function checkpoint(){hist.push(state());if(hist.length>30)hist.shift();future=[];buttons()}function buttons(){$("undo").disabled=!hist.length;$("redo").disabled=!future.length}
function size(){let r=$("ratio").value,w=r==="9:16"?720:r==="1:1"?1080:1280,h=r==="9:16"?1280:r==="1:1"?1080:720;if(c.width!==w||c.height!==h){c.width=w;c.height=h}}
function render(){size();$("vtrack").innerHTML="";clips.forEach((x,i)=>{let d=document.createElement("div");d.className="clip"+(i===sel?" active":"");d.draggable=true;d.innerHTML="<b>"+(i+1)+". "+esc(x.name)+"</b><small>"+x.start.toFixed(1)+"s – "+x.end.toFixed(1)+"s · "+x.speed+"×</small>";d.onclick=()=>select(i);d.ondragstart=e=>e.dataTransfer.setData("text",i);d.ondragover=e=>e.preventDefault();d.ondrop=e=>{e.preventDefault();let from=+e.dataTransfer.getData("text");checkpoint();let a=clips.splice(from,1)[0];clips.splice(i,0,a);sel=i;render()};$("vtrack").append(d)});$("atrack").innerHTML="";aud.forEach(x=>{let d=document.createElement("div");d.className="clip";d.textContent=x.name;$("atrack").append(d)});$("strack").innerHTML="";subs.forEach(x=>{let d=document.createElement("div");d.className="clip";d.textContent=x.start.toFixed(1)+"s · "+x.text;$("strack").append(d)});$("vc").textContent=clips.length+" clips";$("ac").textContent=aud.length+" tracks";$("sc").textContent=subs.length+" cues";if(sel>=0&&clips[sel]){$("info").textContent=clips[sel].name;$("start").value=clips[sel].start;$("end").value=clips[sel].end;$("speed").value=clips[sel].speed;$("fit").value=clips[sel].fit}}
async function loadclip(i){sel=i;let x=clips[i];v.pause();v.src=x.url;await new Promise((r,j)=>{if(v.readyState>=2)return r();v.onloadeddata=r;v.onerror=()=>j(Error("Video codec not supported"))});v.currentTime=x.start;render();draw()}
function select(i){if(i>=0&&i<clips.length)loadclip(i).catch(e=>msg(e.message))}
function draw(){size();g.fillStyle="#080a0b";g.fillRect(0,0,c.width,c.height);if(v.readyState>=2){let x=clips[sel]||{},w=v.videoWidth,h=v.videoHeight,s=x.fit==="contain"?Math.min(c.width/w,c.height/h):Math.max(c.width/w,c.height/h),dw=w*s,dh=h*s;g.save();g.filter="brightness("+$("bright").value+"%) contrast("+$("contrast").value+"%)";g.drawImage(v,(c.width-dw)/2,(c.height-dh)/2,dw,dh);g.restore()}g.textAlign="center";g.fillStyle=$("color").value;g.strokeStyle="#111";g.lineWidth=5;g.font="bold "+Math.round(c.width*.055)+"px Arial";g.strokeText($("headline").value,c.width/2,c.height*.12,c.width*.9);g.fillText($("headline").value,c.width/2,c.height*.12,c.width*.9);let cue=subs.find(x=>v.currentTime>=x.start&&v.currentTime<=x.end),txt=cue?cue.text:$("caption").value;if(txt){g.strokeText(txt,c.width/2,c.height*.86,c.width*.9);g.fillText(txt,c.width/2,c.height*.86,c.width*.9)}if($("credit").value){g.font=Math.round(c.width*.022)+"px Arial";g.fillText($("credit").value,c.width/2,c.height*.96)}if($("showBrand").checked&&$("brandMark").value.trim()){const brand=$("brandMark").value.trim();g.save();g.textAlign="right";g.font="bold "+Math.round(c.width*.032)+"px Arial";g.lineWidth=5;g.strokeStyle="rgba(0,0,0,.8)";g.fillStyle="#ff9a45";g.strokeText(brand,c.width*.95,c.height*.055);g.fillText(brand,c.width*.95,c.height*.055);g.restore()}}
async function importQueuedSource(){
 const params=new URLSearchParams(location.search),url=params.get("media"),title=params.get("title")||"Queued video";
 if(!url)return;
 try{
  const parsed=new URL(url);
  if(parsed.protocol!=="https:"||!(parsed.hostname==="upload.wikimedia.org"||parsed.hostname==="archive.org"||parsed.hostname.endsWith(".archive.org")||parsed.hostname==="pixabay.com"||parsed.hostname.endsWith(".pixabay.com")))throw new Error("This source host is not approved for browser import.");
  msg("Loading queued video into browser memory — no manual download…");
  const response=await fetch(url,{mode:"cors"});
  if(!response.ok)throw new Error("Source returned HTTP "+response.status);
  const blob=await response.blob();
  if(!blob.size)throw new Error("The source returned an empty video.");
  const filename=title.replace(/[^a-z0-9._-]+/gi,"_").slice(0,90)||"queued-video";
  const file=new File([blob],filename+".mp4",{type:blob.type||"video/mp4"});
  const objectUrl=URL.createObjectURL(file);urls.push(objectUrl);
  const meta=document.createElement("video");meta.preload="metadata";meta.src=objectUrl;
  await new Promise((resolve,reject)=>{meta.onloadedmetadata=resolve;meta.onerror=()=>reject(new Error("Browser cannot decode this video format."))});
  checkpoint();clips.push({name:title,url:objectUrl,duration:meta.duration,start:0,end:meta.duration,speed:1,fit:"cover",file});
  await loadclip(clips.length-1);
  msg("Queued video is ready to edit. It is held in browser memory only; no file was saved to your device.");
 }catch(err){msg("Could not open queued video: "+err.message+". This source may block browser access (CORS) or use an unsupported format. Use Import clips for a file you are authorised to edit.");}
}
$("videos").onchange=async e=>{checkpoint();for(let f of e.target.files){let url=URL.createObjectURL(f),m=document.createElement("video");urls.push(url);m.src=url;await new Promise(r=>m.onloadedmetadata=r);clips.push({name:f.name,url,duration:m.duration,start:0,end:m.duration,speed:1,fit:"cover",file:f})}render();if(clips.length)select(clips.length-1);msg("Imported local video files.")};
$("audios").onchange=e=>{checkpoint();for(let f of e.target.files){let url=URL.createObjectURL(f);urls.push(url);aud.push({name:f.name,url,el:new Audio(url),file:f})}render()};
$("apply").onclick=()=>{if(sel<0)return;checkpoint();let x=clips[sel];x.start=Math.max(0,+$("start").value);x.end=Math.min(x.duration,+$("end").value);x.speed=+$("speed").value;x.fit=$("fit").value;if(x.end<=x.start)return msg("Clip end must be after start.");render();draw();if(new URLSearchParams(location.search).has("media"))importQueuedSource();msg("Clip edits applied.")};
$("remove").onclick=()=>{if(sel<0)return;checkpoint();clips.splice(sel,1);sel=clips.length?Math.min(sel,clips.length-1):-1;render();draw()};
$("play").onclick=async()=>{if(sel<0&&clips.length)await loadclip(0);if(sel<0)return;v.currentTime=clips[sel].start;v.playbackRate=clips[sel].speed;playing=true;await v.play();let tick=()=>{draw();if(v.currentTime>=clips[sel].end){v.pause();playing=false;return}if(playing)requestAnimationFrame(tick)};tick()};$("stop").onclick=()=>{playing=false;v.pause();draw()};$("prev").onclick=()=>select(Math.max(0,sel-1));$("next").onclick=()=>select(Math.min(clips.length-1,sel+1));
$("undo").onclick=()=>{if(!hist.length)return;future.push(state());let s=hist.pop();clips=s.clips.map(x=>({...x}));subs=s.subs;sel=Math.min(sel,clips.length-1);render();buttons()};$("redo").onclick=()=>{if(!future.length)return;hist.push(state());let s=future.pop();clips=s.clips.map(x=>({...x}));subs=s.subs;sel=Math.min(sel,clips.length-1);render();buttons()};
["ratio","headline","caption","credit","brandMark","showBrand","color","bright","contrast"].forEach(id=>$(id).addEventListener("input",draw));
$("addsub").onclick=()=>{let t=$("subtext").value.trim(),s=+$("subtime").value;if(!t)return;checkpoint();subs.push({start:s,end:s+2.5,text:t});subs.sort((a,b)=>a.start-b.start);render();draw()};
$("srtfile").onchange=async e=>{let f=e.target.files[0];if(!f)return;let raw=await f.text();checkpoint();subs=raw.replace(/\r/g,"").split(/\n\s*\n/).map(b=>{let l=b.split("\n"),i=l.findIndex(x=>x.includes("-->")),m=(l[i]||"").match(/(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[,.](\d{3})/);if(!m)return null;let sec=(h,m,s,ms)=>+h*3600+ +m*60+ +s+ +ms/1000;return{start:sec(...m.slice(1,5)),end:sec(...m.slice(5,9)),text:l.slice(i+1).join(" ").trim()}}).filter(Boolean);render();draw();msg("Imported "+subs.length+" subtitle cues.")};
$("save").onclick=()=>{let p={version:1,clips:clips.map(x=>({name:x.name,start:x.start,end:x.end,speed:x.speed,fit:x.fit})),subs,settings:{ratio:$("ratio").value,headline:$("headline").value,caption:$("caption").value,credit:$("credit").value,brandMark:$("brandMark").value,showBrand:$("showBrand").checked}};let a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(p,null,2)],{type:"application/json"}));a.download="reelbot-project.json";a.click();msg("Project settings saved; source media must be re-imported next time.")};$("load").onclick=()=>$("project").click();$("project").onchange=async e=>{try{let p=JSON.parse(await e.target.files[0].text());subs=p.subs||[];for(let [k,val] of Object.entries(p.settings||{}))if($(k)){if($(k).type==="checkbox")$(k).checked=!!val;else $(k).value=val;}render();draw();msg("Project loaded. Re-import source media to reconnect clips.")}catch{msg("Invalid project file.")}};
function timeSrt(t){let ms=Math.round(t*1000),h=Math.floor(ms/3600000),m=Math.floor(ms%3600000/60000),s=Math.floor(ms%60000/1000),z=ms%1000;return [h,m,s].map(x=>String(x).padStart(2,"0")).join(":")+","+String(z).padStart(3,"0")}
$("scenes").onclick=async()=>{if(sel<0)return msg("Select a clip first.");try{await loadclip(sel);let marks=[],cv=document.createElement("canvas"),cx=cv.getContext("2d",{willReadFrequently:true}),prev=null;cv.width=24;cv.height=14;for(let t=clips[sel].start;t<clips[sel].end;t+=1){v.currentTime=t;await new Promise(r=>v.onseeked=r);cx.drawImage(v,0,0,24,14);let d=cx.getImageData(0,0,24,14).data,now=[];for(let i=0;i<d.length;i+=4)now.push((d[i]+d[i+1]+d[i+2])/3);let diff=prev?now.reduce((a,x,i)=>a+Math.abs(x-prev[i]),0)/now.length:999;if(diff>38)marks.push(t);prev=now} $("sceneList").textContent=marks.map(x=>"Possible cut at "+x.toFixed(1)+" seconds").join("\n")||"No strong visual changes found.";msg("Visual scan complete. Suggested cuts need human review.")}catch(e){msg("Scene analysis failed: "+e.message)}};
$("transcribe").onclick=async()=>{if(sel<0)return msg("Select a clip first.");$("transcribe").disabled=true;try{msg("Loading Whisper Tiny model… first run downloads model files.");if(!whisper){let {pipeline,env}=await import("https://cdn.jsdelivr.net/npm/@xenova/transformers@2.17.2");env.allowLocalModels=false;env.useBrowserCache=true;whisper=await pipeline("automatic-speech-recognition","Xenova/whisper-tiny.en",{progress_callback:p=>{if(p.status==="progress")msg("Downloading Whisper model…")}})}let res=await fetch(clips[sel].url),buf=await res.arrayBuffer(),ac=new AudioContext(),decoded=await ac.decodeAudioData(buf),rate=16000,n=Math.ceil(decoded.duration*rate),mono=new Float32Array(n);for(let ch=0;ch<decoded.numberOfChannels;ch++){let d=decoded.getChannelData(ch);for(let i=0;i<n;i++)mono[i]+=d[Math.min(d.length-1,Math.floor(i*decoded.sampleRate/rate))]/decoded.numberOfChannels}await ac.close();msg("Whisper is transcribing locally; CPU may take several minutes.");let out=await whisper(mono,{chunk_length_s:20,stride_length_s:4,return_timestamps:true}),parts=out.chunks||[{text:out.text,timestamp:[0,clips[sel].duration]}];checkpoint();for(let x of parts){let ts=x.timestamp||[0,clips[sel].duration];subs.push({start:ts[0]||0,end:ts[1]||((ts[0]||0)+2),text:(x.text||"").trim()})}subs.sort((a,b)=>a.start-b.start);render();$("transcript").textContent=out.text||"Transcription complete";$("srt").disabled=!subs.length;msg("Whisper completed. Check subtitle timing and wording.")}catch(e){msg("Whisper failed: "+e.message+". Import an SRT instead.")}finally{$("transcribe").disabled=false}};
$("srt").onclick=()=>{let text=subs.map((x,i)=>(i+1)+"\n"+timeSrt(x.start)+" --> "+timeSrt(x.end)+"\n"+x.text).join("\n\n"),a=document.createElement("a");a.href=URL.createObjectURL(new Blob([text],{type:"text/plain"}));a.download="reelbot-subtitles.srt";a.click()};
$("export").onclick=async()=>{if(!clips.length)return msg("Import video clips first.");if(!MediaRecorder||!c.captureStream)return msg("This browser does not support export.");let mime=["video/webm;codecs=vp9,opus","video/webm;codecs=vp8,opus","video/webm"].find(MediaRecorder.isTypeSupported);if(!mime)return msg("No supported browser video encoder.");$("export").disabled=true;let ac;try{let stream=c.captureStream(30);ac=new AudioContext();let dest=ac.createMediaStreamDestination();for(let a of aud){let src=ac.createMediaElementSource(a.el),gain=ac.createGain();gain.gain.value=.3;src.connect(gain).connect(dest);a.el.currentTime=0;await a.el.play().catch(()=>{})}dest.stream.getAudioTracks().forEach(t=>stream.addTrack(t));let chunks=[];rec=new MediaRecorder(stream,{mimeType:mime,videoBitsPerSecond:6000000});let stopped=new Promise(r=>rec.onstop=r);rec.ondataavailable=e=>{if(e.data.size)chunks.push(e.data)};rec.start(1000);for(let i=0;i<clips.length;i++){await loadclip(i);let x=clips[i];v.currentTime=x.start;v.playbackRate=x.speed;await v.play();msg("Rendering clip "+(i+1)+" of "+clips.length);await new Promise((resolve,reject)=>{let tick=()=>{draw();if(v.currentTime>=x.end){v.pause();resolve()}else requestAnimationFrame(tick)};tick()})}rec.stop();await stopped;let blob=new Blob(chunks,{type:mime}),url=URL.createObjectURL(blob),a=document.createElement("a");a.href=url;a.download="reelbot-short.webm";a.click();setTimeout(()=>URL.revokeObjectURL(url),60000);msg("Export finished: "+(blob.size/1048576).toFixed(1)+" MB WebM. Files remain on your computer.")}catch(e){if(rec&&rec.state!=="inactive")rec.stop();msg("Export failed: "+e.message)}finally{$("export").disabled=false;v.pause();aud.forEach(x=>x.el.pause());if(ac)await ac.close();draw()}};
$("back").onclick=()=>location.href="/";render();draw();importQueuedSource();
</script></body></html>'''
