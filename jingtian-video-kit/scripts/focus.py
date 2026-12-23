"""Make a silent vertical detail shot from a redacted still. Coordinates are normalized."""
import argparse
from pathlib import Path
import math
import av
from PIL import Image, ImageOps

def crop(box, phase):
    x, y, r, b = box
    size = min(1., max(.56, (r-x)*1.16, (b-y)*1.16))
    left = max(0., min(1.-size, (x+r-size)/2))
    top = max(0., min(1.-size, (y+b-size)/2))
    t = max(0., min(1., (phase-.26)/.34))
    t = (1.-math.cos(math.pi*t))/2
    side = 1.-(1.-size)*t
    return left*t, top*t, min(1.,left*t+side), min(1.,top*t+side)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--box", type=float, nargs=4, required=True)
    p.add_argument("--pull", action="store_true")
    p.add_argument("--seconds", type=float, default=5.)
    a = p.parse_args()
    x,y,r,b = a.box
    if not (0<=x<r<=1 and 0<=y<b<=1 and 1<=a.seconds<=60):
        p.error("Check box and duration")
    if a.output.suffix.lower() != ".mp4":
        p.error("Use a new MP4")
    with Image.open(a.image) as src:
        im = ImageOps.exif_transpose(src).convert("RGB")
    w,h = im.size
    if w*16 != h*9:
        p.error("Prepare a 9:16 still without cropping away context")
    if crop(a.box,1.) == (0.,0.,1.,1.):
        p.error("Keep full-frame still or redesign the evidence layout")
    n = round(30*a.seconds)
    with a.output.open("xb") as sink, av.open(sink, "w", format="mp4") as mux:
        s = mux.add_stream("libx264",rate=30)
        s.width, s.height, s.pix_fmt = 1080,1920,"yuv420p"
        s.options = {"crf":"17","preset":"veryfast"}
        last = None
        for i in range(n):
            t = i/(n-1)
            box = tuple(u*v for u,v in zip(crop(a.box,1-t if a.pull else t),(w,h,w,h)))
            if box != last:
                shot = im.resize((1080,1920),Image.Resampling.BICUBIC,box=box)
                last = box
            frame = av.VideoFrame.from_image(shot)
            frame.pts = i
            mux.mux(s.encode(frame))
        mux.mux(s.encode())

if __name__ == "__main__":
    main()
