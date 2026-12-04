"""Cloudflare Python Worker entrypoint for the REELBOT AI cloud preview."""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from workers import WorkerEntrypoint
import asgi

app = FastAPI(
    title="REELBOT AI",
    version="0.1.0-cloud-preview",
    docs_url=None,
    redoc_url=None,
)

@app.get("/", response_class=HTMLResponse)
async def home():
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>REELBOT AI — Cloud setup</title>
<style>
:root{color-scheme:dark;font-family:system-ui,sans-serif;background:#101114;color:#f5f5f5}
body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px}
main{max-width:680px;background:#1b1c22;border:1px solid #343640;border-radius:18px;padding:28px}
h1{margin-top:0}strong{color:#f07824}.muted{color:#b4b6c0;line-height:1.6}
li{margin:10px 0}.pill{display:inline-block;background:#343640;border-radius:30px;padding:5px 10px;font-size:12px}
</style></head><body><main>
<span class="pill">Cloud migration preview</span>
<h1>REELBOT AI <strong>/ Cloud</strong></h1>
<p class="muted">The Cloudflare Worker is online. The full Review Studio is not enabled on this public endpoint yet.</p>
<h3>Migration checklist</h3>
<ul>
<li>Persistent review database (Cloudflare D1)</li>
<li>Video object storage (Cloudflare R2)</li>
<li>Owner sign-in and protected review actions</li>
<li>Rights-aware discovery and manual approval</li>
<li>Official platform authorization before publishing</li>
</ul>
<p class="muted">This preview does not accept uploads, store personal data, or publish videos.</p>
</main></body></html>"""

class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await asgi.fetch(app, request.js_object, self.env)
