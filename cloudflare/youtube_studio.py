"""Browser-based YouTube Shorts publisher.

OAuth access tokens stay in the browser memory. Video bytes go directly from
the user's selected local file to Google's resumable upload endpoint; they are
never sent through the Cloudflare Worker or stored by REELBOT.
"""
YOUTUBE_UPLOAD_HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#111315"><title>REELBOT AI — YouTube Upload</title>
<script src="https://accounts.google.com/gsi/client" async defer></script>
<style>
:root{color-scheme:dark;font-family:Inter,system-ui,sans-serif;background:#111315;color:#e7e3dc;--panel:#1b1f22;--line:#394147;--orange:#e88a45;--muted:#a6aaa8}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% -20%,#30251d,#111315 55%);min-height:100vh}
header{padding:18px max(16px,calc((100vw - 900px)/2));background:#191c1f;border-bottom:1px solid var(--line)}
h1{font-size:20px;margin:0}h1 b{color:var(--orange)}header p{font-size:12px;color:var(--muted);margin:6px 0 0}
main{max-width:900px;margin:24px auto;padding:0 16px}.panel{background:linear-gradient(145deg,#1d2124,#181b1e);border:1px solid var(--line);border-radius:14px;padding:18px;margin-bottom:14px}
h2{font-size:16px;margin:0 0 8px}.muted{font-size:12px;color:var(--muted);line-height:1.65}
label{display:block;font-size:12px;color:#c5c7c3;margin:12px 0 5px}
input,textarea,select,button{font:inherit;color:inherit;background:#252a2e;border:1px solid #424a50;border-radius:9px;padding:11px}
input,textarea,select{width:100%}textarea{min-height:90px;resize:vertical}
button{cursor:pointer;font-size:12px;font-weight:700}button.primary{background:var(--orange);color:#24180f;border-color:var(--orange)}button:disabled{opacity:.45;cursor:not-allowed}
.row{display:flex;gap:9px;align-items:center;flex-wrap:wrap}.row button{min-height:42px}
.status{font-size:12px;line-height:1.6;color:#e7b17e;min-height:22px;margin-top:10px;overflow-wrap:anywhere}
.notice{border:1px solid #604a32;background:#29231e;color:#dfc69f;border-radius:10px;padding:12px;font-size:11px;line-height:1.7;margin:12px 0}
.good{color:#9bc7a5}.bad{color:#ffaaa0}.progress{height:9px;background:#30363a;border-radius:99px;overflow:hidden;margin-top:12px}.progress>div{height:100%;width:0;background:var(--orange);transition:width .2s}
a{color:#e9a36e}@media(max-width:600px){main{margin:12px auto;padding:0 10px}.panel{padding:13px}header{padding:15px 12px}}
</style>
</head>
<body>
<header><h1><b>REELBOT AI</b> · YouTube Shorts Upload</h1><p>Publish a locally exported Short to your own YouTube channel</p></header>
<nav class="rb-topnav" aria-label="Main navigation"><a href="/">Overview</a><a href="/discover">Discovery</a><a href="/comedy-ai">Comedy AI</a><a href="/warehouse">Warehouse</a><a href="/automation">Automation</a><a href="/pipeline">Pipeline</a><a href="/youtube">YouTube</a><a href="/youtube/channels">Channel Connections</a><a href="/live">Live Operations</a><a href="/monitor">System Monitor</a></nav>
<main>
<section class="panel">
<h2>1. Connect your YouTube channel</h2>
<p class="muted">Sign in with the Google account that owns the channel. REELBOT requests only YouTube upload permission. Your Google password is never entered here.</p>
<label for="clientId">Google OAuth Web Client ID</label>
<input id="clientId" type="text" autocomplete="off" placeholder="xxxx.apps.googleusercontent.com">
<div class="row" style="margin-top:12px"><button id="connect" class="primary" type="button">Connect YouTube</button><span id="connection" class="muted">Not connected</span></div>
<p class="muted">Create a Google OAuth Client ID of type <b>Web application</b>, add this website's exact origin to Authorized JavaScript origins, and enable YouTube Data API v3.</p>
</section>
<section class="panel">
<h2>2. Select your finished video</h2>
<p class="muted">Choose an already prepared vertical Short (WebM or MP4) from your device. The video is uploaded directly from your browser to Google; it is not uploaded to REELBOT storage.</p>
<label for="video">Vertical Short (WebM or MP4)</label><input id="video" type="file" accept="video/mp4,video/*">
<div id="fileInfo" class="muted" style="margin-top:7px">No file selected</div>
<label for="title">YouTube title (max 100 characters)</label><input id="title" maxlength="100" placeholder="Your Short title #Shorts">
<label for="description">Description</label><textarea id="description" maxlength="5000" placeholder="Add context, credits and any required attribution."></textarea>
<label for="tags">Tags (comma separated, optional)</label><input id="tags" maxlength="400" placeholder="funny, shorts, comedy">
<label for="shortsCategory">Shorts content category</label><select id="shortsCategory"><option value="animals_and_pets">Animals & pets</option><option value="funny_human_moments">Funny human moments</option><option value="unexpected_fails">Unexpected fails</option><option value="pranks_and_reactions">Pranks & reactions</option><option value="comedy_and_skits">Comedy & skits</option><option value="funny_babies_and_children">Funny babies & children</option><option value="funny_sports_moments">Funny sports moments</option><option value="memes_and_voiceover_comedy">Memes & voiceover comedy</option></select>
<div class="row" style="margin-top:8px"><button id="autoMetadata" type="button">Generate title & tags</button><span class="muted">Rule-based Shorts metadata helper</span></div>
<label for="visibility">Visibility</label><select id="visibility"><option value="private">Private (recommended for first test)</option><option value="unlisted">Unlisted</option><option value="public">Public</option></select>
<div class="notice">Before publishing: confirm you own or have permission to use the video, music, voices, people and other material. A Creative Commons label or search result is not proof of permission. Public visibility is your choice; the first test defaults to Private.</div>
<div class="row"><button id="upload" class="primary" type="button" disabled>Upload to YouTube</button><button id="disconnect" type="button">Disconnect</button></div>
<div class="progress"><div id="progressBar"></div></div><div id="status" class="status" role="status" aria-live="polite"></div>
<div id="result" class="muted"></div>
</section>
<section class="panel"><h2>Privacy & limitations</h2><p class="muted">The OAuth access token exists only in this page's memory and is discarded when you close or reload it. REELBOT does not store your Google refresh token or video. Read-only YouTube access is also requested so successful uploads can be verified for the monitoring dashboard. If the token expires, reconnect. YouTube may initially restrict uploads from unverified API projects to Private visibility until Google's required audit is completed.</p><p class="muted"> · <a href="/">Back to REELBOT Home</a></p></section>
</main>
<script>
(()=>{
const $=id=>document.getElementById(id);
let accessToken="",tokenClient=null,busy=false;
const status=(s,bad=false)=>{$("status").textContent=s;$("status").className="status "+(bad?"bad":"")};
const update=()=>{$("upload").disabled=!accessToken||!$("video").files.length||busy};
$("video").addEventListener("change",()=>{
 const f=$("video").files[0];$("fileInfo").textContent=f?f.name+" · "+(f.size/1048576).toFixed(1)+" MB · "+(f.type||"unknown type"):"No file selected";
 update();
});
$("connect").addEventListener("click",()=>{
 const clientId=$("clientId").value.trim();
 if(!clientId.endsWith(".apps.googleusercontent.com")){status("Enter a valid Google OAuth Web Client ID.",true);return}
 if(!window.google?.accounts?.oauth2){status("Google sign-in library is still loading. Wait a moment and retry.",true);return}
 try{
  tokenClient=google.accounts.oauth2.initTokenClient({client_id:clientId,scope:"https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly",callback:response=>{
   if(response.error){accessToken="";$("connection").textContent="Not connected";status("Google authorization failed: "+response.error,true);update();return}
   accessToken=response.access_token||"";
   $("connection").textContent=accessToken?"Connected · upload permission granted":"Not connected";
   $("connection").className=accessToken?"muted good":"muted";
   status(accessToken?"YouTube connected. Select your MP4 and upload when ready.":"No access token returned.",!accessToken);update();
  },error_callback:error=>status("Google sign-in popup error: "+(error?.type||"unknown"),true)});
  tokenClient.requestAccessToken({prompt:"consent"});
 }catch(e){status("Could not start Google sign-in: "+e.message,true)}
});
$("autoMetadata").addEventListener("click",()=>{
  const labels={animals_and_pets:"Funny Animal Moments",funny_human_moments:"Funny Human Moments",unexpected_fails:"Unexpected Fails",pranks_and_reactions:"Pranks & Reactions",comedy_and_skits:"Comedy Skits",funny_babies_and_children:"Cute Baby Moments",funny_sports_moments:"Funny Sports Moments",memes_and_voiceover_comedy:"Meme Comedy"};
  const file=$("video").files[0];const base=(file?.name||"").replace(/\.[^.]+$/,"").replace(/[_-]+/g," ").replace(/\s+/g," ").trim();
  const category=$("shortsCategory").value;const words=(base||labels[category]||"Funny Short").split(" ").filter(Boolean).slice(0,7);
  const title=(words.join(" ").replace(/\b\w/g,x=>x.toUpperCase())+" | "+labels[category]+" #Shorts").slice(0,100);
  $("title").value=title;$("tags").value=[category.replaceAll("_"," "), "shorts", "ytshorts", "funny", "viral shorts"].join(",");
  if(!$("description").value.trim())$("description").value=labels[category]+" short video. #Shorts";
  status("Generated a title and tags from the selected category and file name. Review them before upload.");
});
$("disconnect").addEventListener("click",()=>{
 if(accessToken&&window.google?.accounts?.oauth2)google.accounts.oauth2.revoke(accessToken,()=>{});
 accessToken="";tokenClient=null;$("connection").textContent="Not connected";$("connection").className="muted";status("Disconnected. The token has been cleared from this page.");update();
});
$("upload").addEventListener("click",async()=>{
 if(busy||!accessToken)return;
 const file=$("video").files[0],title=$("title").value.trim();
 if(!file){status("Choose a video file first.",true);return}
 if(!title){status("Enter a YouTube title.",true);$("title").focus();return}
 if(title.length>100){status("YouTube titles must be 100 characters or fewer.",true);return}
 if(!file.type.startsWith("video/")){status("Choose a valid video file.",true);return}
 const probe=document.createElement("video");probe.preload="metadata";const probeUrl=URL.createObjectURL(file);
 try{
  await new Promise((resolve,reject)=>{probe.onloadedmetadata=resolve;probe.onerror=()=>reject(new Error("Cannot read this video's format."));probe.src=probeUrl});
  if(probe.videoHeight<=probe.videoWidth)throw new Error("REELBOT uploads Shorts only. Upload an already prepared vertical 9:16 video.");
  if(probe.duration>180)throw new Error("Shorts upload limit: this video is longer than 3 minutes.");
 }catch(e){URL.revokeObjectURL(probeUrl);status(e.message,true);return}
 URL.revokeObjectURL(probeUrl);
 busy=true;update();$("result").textContent="";$("progressBar").style.width="0%";
 try{
  const description=$("description").value;
  const categoryKey=$("shortsCategory").value;const tags=[...new Set([...$("tags").value.split(",").map(x=>x.trim()).filter(Boolean),"shorts","ytshorts"])].slice(0,30);
  const finalTitle=/#shorts/i.test(title)?title:title+" #Shorts";
  const metadata={snippet:{title:finalTitle,description,tags,categoryId:"23"},status:{privacyStatus:$("visibility").value,selfDeclaredMadeForKids:false}};
  status("Starting secure resumable upload…");
  const start=await fetch("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",{method:"POST",headers:{"Authorization":"Bearer "+accessToken,"Content-Type":"application/json; charset=UTF-8","X-Upload-Content-Length":String(file.size),"X-Upload-Content-Type":file.type},body:JSON.stringify(metadata)});
  if(!start.ok){const body=await start.text();throw new Error("YouTube could not start the upload (HTTP "+start.status+"): "+body.slice(0,500))}
  const sessionUrl=start.headers.get("Location");
  if(!sessionUrl)throw new Error("Google did not return a resumable upload URL. Check browser network/privacy extensions and retry.");
  status("Uploading "+file.name+" to YouTube… Keep this tab open.");
  const response=await fetch(sessionUrl,{method:"PUT",headers:{"Authorization":"Bearer "+accessToken,"Content-Type":file.type},body:file});
  const payload=await response.json().catch(()=>({}));
  if(!response.ok){if(response.status===401)accessToken="";throw new Error("YouTube upload failed (HTTP "+response.status+"): "+(payload.error?.message||"Check authorization, file format and API project status."))}
  if(!payload.id)throw new Error("YouTube returned no video ID. Check YouTube Studio before retrying to avoid duplicate uploads.");
  $("progressBar").style.width="100%";
  const watch="https://www.youtube.com/watch?v="+encodeURIComponent(payload.id);
  status("Upload received by YouTube. Processing may continue in YouTube Studio.");
  $("result").innerHTML='Video ID: <b>'+payload.id+'</b><br><a href="'+watch+'" target="_blank" rel="noopener noreferrer">Open uploaded video ↗</a><br><span class="muted">Visibility: '+$("visibility").value+'. Confirm processing and Shorts classification in YouTube Studio.</span>';
  try{
   const tracked=await fetch("/api/automation/upload-event",{method:"POST",headers:{"Content-Type":"application/json","Authorization":"Bearer "+accessToken},body:JSON.stringify({video_id:payload.id,category_key:categoryKey,title:finalTitle})});
   const trackingResult=await tracked.json().catch(()=>({}));
   if(tracked.ok&&trackingResult.tracked){$("result").innerHTML+=' <br><span class="good">✓ Verified and added to REELBOT monitoring.</span>';}
   else{$("result").innerHTML+=' <br><span class="muted">Upload succeeded; monitoring could not verify it. Reconnect YouTube with read access and retry tracking if needed.</span>';}
  }catch(_){$("result").innerHTML+=' <br><span class="muted">Upload succeeded; monitoring connection was unavailable.</span>';}

 }catch(e){status(e.message||String(e),true)}
 finally{busy=false;update()}
});
})();
</script>
</body></html>'''
