"""Free-first creative studio for GrowthMind AI.
Local poster + slideshow video work without paid APIs. Optional Pollinations generation requires a user key.
"""
from __future__ import annotations
import io, os, re, json, textwrap, tempfile, subprocess, shutil
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).parent
ASSET_DIR = BASE_DIR / "generated_assets"
ASSET_DIR.mkdir(exist_ok=True)


def inspect_website(url: str) -> dict:
    if not urlparse(url).scheme:
        url = "https://" + url
    r = requests.get(url, timeout=20, headers={"User-Agent":"GrowthMindAI/1.0 (+website content analysis)"})
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    for x in soup(["script", "style", "noscript", "svg"]): x.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    desc = ""
    md = soup.find("meta", attrs={"name": re.compile("description", re.I)})
    if md: desc = md.get("content", "")
    headings = [h.get_text(" ", strip=True) for h in soup.find_all(["h1", "h2", "h3"])][:30]
    text = " ".join(soup.stripped_strings)
    return {"url":r.url,"title":title,"description":desc,"headings":headings,"text_excerpt":text[:9000]}


def build_campaign_plan(brand: str, industry: str, audience: str, objective: str, facts: dict) -> dict:
    title = facts.get("title") or brand
    topics = [
        f"How {brand} approaches {industry.lower()} challenges",
        f"A practical guide to {objective.lower()} for {audience}",
        f"What decision-makers should know about {industry.lower()} technology",
        f"From detection to action: improving operational visibility",
        f"Questions to ask when evaluating {industry.lower()} solutions",
    ]
    return {"brand":brand,"website":facts.get("url",""),"source_title":title,"objective":objective,"audience":audience,
            "content_calendar":[{"day":i*3+1,"format":["LinkedIn post","Carousel","Short video","Infographic","Blog excerpt"][i],"topic":t,"cta":"Learn more / Request a demo"} for i,t in enumerate(topics)],
            "source_facts":{"page_title":facts.get("title",""),"meta_description":facts.get("description",""),"headings":facts.get("headings",[])},
            "verification_note":"Only the listed website facts were extracted. Verify product capabilities, statistics, certifications and customer claims against approved company materials before publishing."}


def _font(size, bold=False):
    candidates = ["C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in candidates:
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()


def create_poster(brand: str, headline: str, subline: str, accent: str="#2F6FED", size=(1080,1350)) -> Path:
    w,h=size; im=Image.new("RGB", size, (12,22,42)); d=ImageDraw.Draw(im)
    # restrained technology-inspired geometry
    d.rounded_rectangle((58,58,w-58,h-58), radius=34, outline=(68,100,151), width=3)
    d.ellipse((w-420,130,w+100,650), fill=(22,49,83))
    d.ellipse((w-330,220,w+10,560), outline=(66,113,190), width=5)
    d.rounded_rectangle((90,105,w-90,170), radius=18, fill=(25,43,70))
    d.text((120,122), brand.upper(), font=_font(30,True), fill=(235,242,255))
    d.rounded_rectangle((90,230,270,242), radius=6, fill=accent)
    y=340
    for line in textwrap.wrap(headline, 22):
        d.text((90,y), line, font=_font(72,True), fill=(255,255,255), stroke_width=0); y += 91
    y += 35
    for line in textwrap.wrap(subline, 45):
        d.text((95,y), line, font=_font(31), fill=(190,205,226)); y += 48
    # abstract monitoring-grid motif; deliberately not a fabricated product screenshot
    gx,gy=95,h-390
    for row in range(3):
        for col in range(6):
            x=gx+col*145; yy=gy+row*72
            d.rounded_rectangle((x,yy,x+105,yy+42), radius=8, outline=(48,77,119), width=2)
            if (row+col)%3==0: d.ellipse((x+42,yy+12,x+57,yy+27), fill=(79,154,230))
    d.text((95,h-145), "SAFETY INTELLIGENCE  •  VISIBILITY  •  ACTION", font=_font(22,True), fill=(139,165,202))
    path=ASSET_DIR/f"{datetime.now():%Y%m%d_%H%M%S}_poster.png"; im.save(path); return path


def create_slideshow_video(brand: str, scenes: list[dict], fps: int=12, seconds_per_scene: int=3) -> Path:
    """Creates a real MP4 from branded title cards. This is motion-graphic assembly, not generative video."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        try:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            raise RuntimeError("FFmpeg helper is missing. Run: python -m pip install imageio-ffmpeg")
    w,h=1280,720
    frames=[]
    for idx, scene in enumerate(scenes):
        im=Image.new("RGB",(w,h),(12,22,42)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((48,48,w-48,h-48),radius=28,outline=(65,96,145),width=3)
        d.text((90,90),brand.upper(),font=_font(28,True),fill=(130,177,245))
        d.text((90,185),f"SCENE {idx+1:02d}",font=_font(22,True),fill=(115,143,184))
        y=265
        for line in textwrap.wrap(scene.get("on_screen",scene.get("visual","")),34):
            d.text((90,y),line,font=_font(55,True),fill=(255,255,255)); y+=70
        for line in textwrap.wrap(scene.get("voiceover",""),68):
            d.text((95,y+30),line,font=_font(25),fill=(194,208,228)); y+=38
        d.rectangle((90,h-105,w-90,h-99),fill=(38,57,86)); d.rectangle((90,h-105,int(90+(w-180)*(idx+1)/len(scenes)),h-99),fill=(58,133,230))
        frames.append(im)
    out=ASSET_DIR/f"{datetime.now():%Y%m%d_%H%M%S}_storyboard_video.mp4"
    # Use ffmpeg concat from still frames for broad Windows compatibility
    with tempfile.TemporaryDirectory() as td:
        files=[]
        for i,im in enumerate(frames):
            fp=Path(td)/f"frame_{i:03d}.png"; im.save(fp); files.append(fp)
        concat=Path(td)/"frames.txt"
        with concat.open("w",encoding="utf-8") as f:
            for fp in files: f.write(f"file '{fp.as_posix()}'\nduration {seconds_per_scene}\n")
            f.write(f"file '{files[-1].as_posix()}'\n")
        cmd=[ffmpeg,"-y","-f","concat","-safe","0","-i",str(concat),"-vf",f"fps={fps},format=yuv420p","-c:v","libx264","-movflags","+faststart",str(out)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        if p.returncode: raise RuntimeError((p.stderr or "FFmpeg video export failed")[-1500:])
    return out


def pollinations_image(prompt: str, api_key: str, model: str="") -> bytes:
    """Optional user-key image generation. Current Pollinations generation requires an sk_ key."""
    if not api_key.strip(): raise ValueError("A Pollinations secret key is required for hosted AI image generation.")
    params={"prompt":prompt,"width":1024,"height":1024,"nologo":"true"}
    if model.strip(): params["model"]=model.strip()
    r=requests.get("https://gen.pollinations.ai/image/"+requests.utils.quote(prompt,safe=""),params={k:v for k,v in params.items() if k!="prompt"},headers={"Authorization":f"Bearer {api_key.strip()}"},timeout=180)
    r.raise_for_status(); return r.content


def pollinations_video(prompt: str, api_key: str, model: str="") -> bytes:
    """Optional hosted video generation; model support and pricing are provider/model dependent."""
    if not api_key.strip(): raise ValueError("A Pollinations secret key is required for hosted AI video generation.")
    payload={"prompt":prompt}
    if model.strip(): payload["model"]=model.strip()
    r=requests.post("https://gen.pollinations.ai/video",json=payload,headers={"Authorization":f"Bearer {api_key.strip()}"},timeout=600)
    r.raise_for_status(); return r.content
