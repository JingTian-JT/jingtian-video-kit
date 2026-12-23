"""Generate a self-contained review interface linked to a local MP4."""
import argparse
from html import escape
import json
import os
from pathlib import Path
from string import Template
from urllib.parse import quote


def stamp(t):
    m, s = divmod(int(t), 60)
    return f"{m:02}:{s:02}"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("edl", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--title", default="逐句审片")
    p.add_argument("--jump", action="append", default=[], help="场景号=短标题")
    args = p.parse_args()
    if not args.video.is_file() or args.out.suffix.lower() != ".html":
        p.error("请指定已有视频和新 HTML 文件")
    _, cues, spans = json.loads(args.edl.read_text(encoding="utf-8-sig"))
    if not cues or any(b[0] < a[0] for a, b in zip(cues, cues[1:])):
        p.error("字幕缺失或未排序")
    roles = {"S": "来访者", "J": "主讲"}
    rows, starts, jumps = [], {}, []
    for t, line, role, scene in cues:
        starts.setdefault(str(scene), t)
        matches = [(a, b, x, y) for a, b, who, x, y, idx in spans
                   if who == role and idx == scene and a-.001 <= t < b and b > a]
        src = "待查"
        if len(matches) == 1:
            a, b, x, y = matches[0]
            src = stamp(x + max(0, t-a)*(y-x)/(b-a))
        rows.append(f'<button data-t="{float(t)}"><time>{stamp(t)}</time>'
                    f'<b class="{"guest" if role == "S" else ""}">{escape(roles.get(role, role))}</b>'
                    f'<span>{escape(line)}</span><small>{src}</small></button>')
    for jump in args.jump:
        scene, label = jump.split("=", 1)
        jumps.append(f'<button data-t="{float(starts[scene])}">{escape(label)}</button>')
    video = args.video.resolve()
    if video.drive != args.out.resolve().drive:
        link = video.as_uri()
    else:
        link = quote(Path(os.path.relpath(video, args.out.resolve().parent)).as_posix())
    page = PAGE.substitute(title=escape(args.title), link=escape(link), cues="".join(rows),
                           jumps="".join(jumps), count=len(rows))
    with args.out.open("x", encoding="utf-8") as f:
        f.write(page)


PAGE = Template("""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>$title ｜ 主讲</title>
<style>
*{box-sizing:border-box}body{background:#f1ede3;color:#182a2a;font:16px/1.6 "Microsoft YaHei",sans-serif;margin:auto;max-width:1160px;padding:3vh 3vw}
main{display:grid;grid-template-columns:min(36vw,50vh) 1fr;gap:4vw}
video{width:100%;max-height:91vh;background:#102b29;border-radius:9px;aspect-ratio:9/16}
section{height:90vh;display:flex;flex-direction:column;min-width:0}
header,footer{font-size:13px;color:#536660}header{letter-spacing:2px;font-weight:bold}
h1{font:700 clamp(22px,2.1vw,34px)/1.4 "SimSun",serif;margin:10px 0 16px}
button,input{color:inherit;font:inherit;border:none;background:none}button{cursor:pointer;text-align:left}
nav{display:flex;gap:6px;flex-wrap:wrap}nav button{font-size:14px;background:#dde4da;border-radius:5px;padding:6px 12px}
button:hover{background:#cfdcd1}input{width:100%;background:#fffcf3;padding:10px 12px;border-radius:5px;margin:15px 0 6px}
.row,article button{display:grid;grid-template-columns:54px 46px 1fr 52px;align-items:center;padding:11px 10px;width:100%;border-bottom:1px solid #182a2a1f}
.row{font-size:13px;color:#596860;border-color:#182a2a70}
article{overflow-y:auto;flex:1;scrollbar-gutter:stable}article button[hidden]{display:none}
time,small{font:13px Consolas,monospace}small,.row span:last-child{text-align:right}b{font-size:14px;color:#126455}.guest{color:#9f3824}
article button.on{background:#102b29;color:#fffcf3}.on b{color:#9ccfc0}.on .guest{color:#d6bb84}
footer{margin-top:12px}#empty{padding:16px}
@media(max-width:760px){main{display:block}video{height:34vh;width:100%}section{height:60vh}h1{font-size:19px;margin:3px 0}header{display:none}body{padding:1vh 3vw}nav button{font-size:12px;padding:3px 7px}input{margin:6px 0;padding:6px}article button{font-size:14px}.row{padding-block:5px}}
</style><main>
<video src="$link" controls playsinline preload="metadata"></video>
<section><header>主讲　／　内部审片　·　$count 句</header>
<h1>$title</h1><nav>$jumps</nav>
<input type="search" placeholder="搜字幕或说话人，点击句子播放" aria-label="搜字幕或说话人">
<div class="row"><span>成片</span><span>角色</span><span>对话</span><span>原录音</span></div>
<article>$cues<div id="empty" hidden>没有匹配的字幕</div></article>
<footer>只播放本地成片。右侧原音时间为剪辑表推算值，引用前请回听。</footer>
</section></main>
<script>
const v=document.querySelector("video"),q=document.querySelector("input"),list=document.querySelector("article");
const rows=[...list.querySelectorAll("button")];
let active;
function sync(force=false){
 const r=rows.findLast(x=>Number(x.dataset.t)<=v.currentTime+.01);
 if(!force && r===active)return;
 active?.classList.remove("on");active=r;
 if(!r)return;
 r.classList.add("on");
 if(!r.hidden && (!q.value || force))list.scrollTop+=r.getBoundingClientRect().top-list.getBoundingClientRect().top-list.clientHeight*.35;
}
function filter(){
 const key=q.value.trim().toLowerCase();
 for(const r of rows)r.hidden=!r.textContent.toLowerCase().includes(key);
 document.querySelector("#empty").hidden=rows.some(r=>!r.hidden);
 list.scrollTop=0;if(!key)sync(true);
}
q.oninput=filter;
v.ontimeupdate=()=>sync();
for(const b of document.querySelectorAll("button"))b.onclick=()=>{
 if(b.closest("nav")){q.value="";filter()}
 v.currentTime=Number(b.dataset.t);sync(true);v.play().catch(()=>{});
};
v.onerror=()=>document.querySelector("footer").textContent="视频未能读取，请检查本地文件位置与浏览器解码支持。";
</script></html>""")


if __name__ == "__main__":
    main()
