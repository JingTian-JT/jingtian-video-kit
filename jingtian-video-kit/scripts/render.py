"""Render local editorial cards. All source times are seconds."""
import argparse, io, json, os, shutil, subprocess, sys, wave
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("plan", nargs="?", type=Path)
p.add_argument("--demo", action="store_true")
p.add_argument("--rough", action="store_true")
p.add_argument("--font")
p.add_argument("--out", required=True, type=Path)
a = p.parse_args()
if bool(a.plan) == a.demo:
    p.error("Specify either --demo or a plan")
plan = a.plan or Path(__file__).resolve().parents[1]/"assets/example.json"
data = json.loads(plan.read_text(encoding="utf-8-sig"))
src = (plan.parent/data["source"]).resolve()
if not a.demo and not src.is_file():
    raise FileNotFoundError(src)
ff = os.getenv("VIDEO_FFMPEG")
if not ff:
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        ff = shutil.which("ffmpeg")
if not ff:
    p.error("Install imageio-ffmpeg or set VIDEO_FFMPEG")
cmd = [ff, "-hide_banner", "-loglevel", "error", "-nostdin", "-n"]
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=False)
clips = data["clips"]
if not clips:
    p.error("Empty clips")
sc, cues, spans, parts = [], [], [], []
pos = 0

def stamp(frame):
    m, ms = divmod(round(frame*1000/30), 60000)
    return f"{m//60:02}:{m%60:02}:{ms//1000:02},{ms%1000:03}"

with wave.open(str(out/"voice.wav"),"wb") as audio:
    audio.setparams((1,2,48000,0,"NONE",""))
    for i,c in enumerate(clips,1):
        x,y,r = c["start"],c["end"],c["role"]
        n = round((y-x)*30)
        if x < 0 or n < 3 or r not in ("J","S"):
            p.error(f"Invalid clip {i}")
        d = n/30
        sc.append(pos/30)
        spans.append([pos/30,(pos+n)/30,r,x,y,i])
        cap = c["captions"]
        times = [round(t*30) for t,_ in cap]+[n]
        if times[0] or any(b<=z for z,b in zip(times,times[1:])):
            p.error(f"Check captions {i}")
        for j,(_,line) in enumerate(cap):
            cues.append([(pos+times[j])/30,line,r,i])
            parts.append((pos+times[j],pos+times[j+1],i,line))
        inp = (["-f","lavfi","-i",f"sine=frequency={330+i*55}:duration={d}:sample_rate=48000"]
               if a.demo else ["-ss",str(x),"-t",str(y-x),"-i",str(src)])
        filters = "aresample=48000"
        if r=="S":
            filters += ",apad=pad_dur=0.08,asetrate=41600,aresample=48000,atempo=1.153846"
        filters += f",afade=t=in:d=0.008,afade=t=out:st={d-.02}:d=0.02"
        if a.demo:
            filters += ",afade=t=out:st=0.08:d=0.8"
        pcm = subprocess.check_output(cmd+inp+["-vn","-af",filters,"-ac","1","-ar","48000","-f","s16le","-"])
        if not pcm or len(pcm)<3200*n-9600:
            raise ValueError(f"Short source at clip {i}")
        audio.writeframes(pcm[:3200*n].ljust(3200*n,b"\0"))
        pos += n
(out/"edl.json").write_text(json.dumps([sc,cues,spans],ensure_ascii=False),encoding="utf8")
(out/"captions.srt").write_text("".join(f"{j}\n{stamp(t)} --> {stamp(u)}\n{s}\n\n"
    for j,(t,u,i,s) in enumerate(parts,1)),encoding="utf8")
if a.rough:
    sys.exit(0)

from PIL import Image, ImageDraw, ImageFont
fonts = Path(os.getenv("WINDIR","."))/"Fonts"
font = a.font or next((str(f) for f in [fonts/"msyh.ttc",fonts/"simhei.ttf",
    Path("/System/Library/Fonts/PingFang.ttc"),Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")] if f.is_file()),None)
if not font:
    p.error("Use --font with a CJK font")
ink,paper,rust,gold = "#102B29","#F1EDE3","#9F3824","#D6BB84"
def card(i,s):
    c = clips[i-1]
    im = Image.new("RGB",(1080,1920),paper)
    g = ImageDraw.Draw(im)
    def label(x,y,txt,size,color=ink,width=865,rows=1,bold=0):
        ft = ImageFont.truetype(font,size)
        lines = [""]
        for ch in txt:
            if ft.getlength(lines[-1]+ch)>width:
                lines.append("")
            lines[-1]+=ch
        if len(lines)>rows:
            raise ValueError("请精简文字 "+txt)
        for k,line in enumerate(lines):
            g.text((x,y+k*round(size*1.38)),line,font=ft,fill=color,anchor="lt",stroke_width=bold)
    g.rectangle((0,0,1080,32),ink)
    label(90,132,"虚构演示" if a.demo else data["series"],38,rust,610)
    label(795,132,f"{i:02} / {len(clips):02}",36)
    g.line((90,218,980,218),ink,3)
    label(90,295,data["title"],66,ink,860,3,1)
    label(90,680,f"—  {i:02}",46,rust)
    label(90,775,c["heading"],81,ink,860,2,2)
    if len(c["lines"])>2:
        raise ValueError("每屏至多两行依据")
    for k,line in enumerate(c["lines"]):
        label(94,1070+87*k,line,46)
    g.rectangle((0,1310,1080,1920),ink)
    g.rectangle((0,1310,round(1080*i/len(clips)),1320),gold)
    label(90,1400,"示例字幕" if a.demo else ("主讲" if c["role"]=="J" else "来访者"),36,gold)
    label(90,1500,s,55,paper,830,3,1)
    return im

enc = os.getenv("VIDEO_ENCODER","libx264")
opts = ["-preset","veryfast","-crf","18"] if enc=="libx264" else ["-b:v","6M"]
movie = out/"video.mp4"
with subprocess.Popen(cmd+["-f","image2pipe","-framerate","30","-vcodec","mjpeg","-i","pipe:0",
    "-i",str(out/"voice.wav"),"-c:v",enc]+opts+["-pix_fmt","yuv420p","-c:a","aac","-b:a","160k",
    "-movflags","+faststart",str(movie)],stdin=subprocess.PIPE) as proc:
    for t,u,i,s in parts:
        im = card(i,s)
        if not t:
            im.save(out/"cover.png")
        buf = io.BytesIO()
        im.save(buf,"JPEG",quality=95,subsampling=0)
        for _ in range(u-t):
            proc.stdin.write(buf.getvalue())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("FFmpeg failed")
subprocess.run([sys.executable,str(Path(__file__).with_name("review.py")),str(movie),
    str(out/"edl.json"),str(out/"review.html"),"--title",data["title"]],check=True)
print(movie)
