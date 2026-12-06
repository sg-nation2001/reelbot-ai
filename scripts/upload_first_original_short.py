"""Create and upload one original, rights-clean REELBOT test Short."""
from pathlib import Path
import os, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

W, H, FPS = 720, 1280, 24
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def make_frame(t):
    scene = min(2, int(t // 4))
    local = t - scene * 4
    palettes = [(20, 24, 38), (39, 25, 22), (18, 38, 34)]
    bg = palettes[scene]
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    # Original geometric motion background; no third-party footage or music.
    for i in range(12):
        x = int((i * 83 + t * (22 + i % 3 * 9)) % (W + 180)) - 90
        y = (i * 137) % H
        r = 28 + (i % 4) * 13
        d.ellipse((x-r, y-r, x+r, y+r), outline=(75, 83, 97), width=3)
    title = ["JUST ONE MORE…", "THE ALGORITHM:", "ME AT 3 AM:" ][scene]
    lines = [
        ["I'LL UPLOAD", "ONE SHORT", "AND SLEEP."],
        ["YOU SAID THAT", "47 SHORTS", "AGO."],
        ["OKAY…", "ONE MORE", "THEN SLEEP 😂"],
    ][scene]
    f1 = ImageFont.truetype(FONT_BOLD, 42)
    f2 = ImageFont.truetype(FONT_BOLD, 58)
    f3 = ImageFont.truetype(FONT_REG, 25)
    def centered(text, y, font, fill):
        box = d.textbbox((0,0), text, font=font, stroke_width=1)
        x = (W - (box[2]-box[0])) // 2
        d.text((x,y), text, font=font, fill=fill, stroke_width=1, stroke_fill=(0,0,0))
    centered("comyMAN", 90, f1, (255, 150, 82))
    centered(title, 300, f1, (238, 238, 238))
    for j, line in enumerate(lines):
        centered(line, 480 + j*100 + int(8 * (1 + __import__("math").sin(t*3))), f2, (255, 205, 135))
    centered("ORIGINAL REELBOT AI SHORT", 1120, f3, (180, 190, 200))
    centered("#Shorts", 1170, f1, (255, 150, 82))
    return im

def main():
    for key in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"):
        if not os.environ.get(key):
            raise RuntimeError("Missing GitHub secret: " + key)
    with tempfile.TemporaryDirectory(prefix="comyman-first-short-") as td:
        td = Path(td)
        frames = td / "frames"
        frames.mkdir()
        duration = 12
        for i in range(duration * FPS):
            make_frame(i / FPS).save(frames / f"frame_{i:04d}.png")
        video = td / "comyman-original-short.mp4"
        subprocess.run([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", str(FPS), "-i", str(frames / "frame_%04d.png"),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(video)
        ], check=True, timeout=300)
        creds = Credentials(
            token=None, refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.environ["YOUTUBE_CLIENT_ID"],
            client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
            scopes=["https://www.googleapis.com/auth/youtube.upload"],
        )
        creds.refresh(Request())
        youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
        body = {
            "snippet": {
                "title": "When you say just one more Short 😂 #Shorts",
                "description": "An original comyMAN short about the endless scroll. Created by REELBOT AI.\n\n#Shorts #comedy #comyMAN",
                "categoryId": "23",
                "tags": ["Shorts", "comedy", "comyMAN"],
            },
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False},
        }
        req = youtube.videos().insert(
            part="snippet,status", body=body,
            media_body=MediaFileUpload(str(video), mimetype="video/mp4", resumable=True, chunksize=8*1024*1024),
            notifySubscribers=False,
        )
        response = None
        while response is None:
            status, response = req.next_chunk()
            if status:
                print(f"Upload progress: {int(status.progress()*100)}%")
        video_id = response["id"]
        print("UPLOAD_SUCCESS")
        print("VIDEO_ID=" + video_id)
        print("VIDEO_URL=https://www.youtube.com/watch?v=" + video_id)
        print("VISIBILITY=private")
if __name__ == "__main__":
    main()
