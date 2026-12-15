"""'Hook' ad (gaya masalah -> penyelesaian -> ayat hentak), feed 4:5, no person, music + sfx only.

    python3 tools/hook.py --video hook_crv18      # reads videos/hook_crv18.json
    -> hook_crv18.html (1080x1350) + assets/audio/hook_crv18/mix.wav + assets/photos/hook_crv18/*

Scenes (fixed timing, ~15 s):
  1. MALAM   dark graded dashboard photo, clock ticking to 2:47 AM, two problem lines,
             "Semakan loan" progress bar stuck at 99% then a red DITOLAK stamp
  2. KILAU   sparkle + white flash
  3. TERANG  gold sunburst, KL AUTO SB wordmark, "Sambung bayar." / "Bukan submit loan baru.",
             car photo card with sparkles, model pill, location pill
  4. HENTAK  red sunburst, stacked slam lines (deposit / bulanan / baki / BAWA BALIK!),
             three photo tiles with info labels, PM pill
"""
import argparse
import html as H
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFile, ImageFilter, ImageOps

ImageFile.LOAD_TRUNCATED_IMAGES = True
HF = Path(__file__).resolve().parents[1]
ROOT = HF.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HF / "tools"))
import audio as A  # noqa: E402
import music as M  # noqa: E402

W, HH = 1080, 1350
SR = A.SR
T_FLASH, T_SOL, T_SLAM, TOTAL = 4.55, 4.9, 9.6, 15.2


def esc(s):
    return H.escape(str(s))


def prep(cfg, name):
    src = ROOT / "photos" / cfg["src"]
    out = HF / "assets" / "photos" / name
    out.mkdir(parents=True, exist_ok=True)
    # night background: the dashboard photo, cooled, darkened, softened
    im = Image.open(src / cfg["night_photo"]).convert("RGB")
    im = ImageOps.fit(im, (W, HH), Image.LANCZOS, centering=(0.5, 0.55))
    im = ImageEnhance.Color(im).enhance(0.25)
    im = ImageEnhance.Brightness(im).enhance(0.42)
    r, g, b = im.split()
    im = Image.merge("RGB", (r.point(lambda v: v * 0.75), g.point(lambda v: v * 0.9), b.point(lambda v: min(255, v * 1.25 + 8))))
    im.filter(ImageFilter.GaussianBlur(3)).save(out / "night.jpg", quality=90)
    for p in set(cfg["hero"] + [t[0] for t in cfg["tiles"]]):
        im = Image.open(src / p).convert("RGB")
        ImageOps.fit(im, (960, 720), Image.LANCZOS).save(out / p, quality=92)


def sparkles(prefix, n, box, seed, t0, js):
    """deterministic 4-point stars inside box=(x0,y0,x1,y1); pop in around t0"""
    rng = np.random.default_rng(seed)
    out = []
    for k in range(n):
        x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        s = rng.uniform(26, 70)
        d = t0 + rng.uniform(0, 0.9)
        sid = f"{prefix}{k}"
        out.append(f'<svg id="{sid}" class="spk" style="left:{x - s / 2:.0f}px;top:{y - s / 2:.0f}px;width:{s:.0f}px;height:{s:.0f}px" viewBox="-10 -10 20 20">'
                   '<path d="M0,-10 Q1.2,-1.2 10,0 Q1.2,1.2 0,10 Q-1.2,1.2 -10,0 Q-1.2,-1.2 0,-10Z" fill="#fff"/></svg>')
        js.append(f'tl.fromTo("#{sid}",{{scale:0,opacity:0,rotation:0}},{{scale:1,opacity:1,rotation:90,duration:0.35,ease:"back.out(2)",immediateRender:false}},{d:.3f});')
        js.append(f'tl.to("#{sid}",{{scale:0,opacity:0,rotation:180,duration:0.4,ease:"power2.in"}},{d + 0.55 + rng.uniform(0, 0.5):.3f});')
    return "".join(out)


def build(name):
    cfg = json.loads((HF / "videos" / f"{name}.json").read_text())
    prep(cfg, name)
    js, fx = [], np.zeros(int((TOTAL + 3) * SR))
    P = f"assets/photos/{name}"

    # ------------------------------------------------------------ 1. malam
    n1, n2 = cfg["night_lines"]
    js += ['tl.fromTo("#night",{opacity:0},{opacity:1,duration:0.4},0);',
           'tl.fromTo("#clock",{opacity:0,y:-20},{opacity:1,y:0,duration:0.35,ease:"power3.out"},0.1);',
           '(()=>{const el=document.getElementById("clkt"),o={m:72};'
           'tl.fromTo(o,{m:72},{m:167,duration:1.7,ease:"power2.inOut",immediateRender:false,onUpdate:()=>{const m=Math.round(o.m);'
           'el.textContent=Math.floor(m/60)+":"+String(m%60).padStart(2,"0");}},0.2);})();',
           'tl.fromTo("#nl1",{opacity:0,y:24},{opacity:1,y:0,duration:0.35,ease:"power3.out",immediateRender:false},0.55);',
           'tl.fromTo("#nl2",{opacity:0,y:24},{opacity:1,y:0,duration:0.35,ease:"power3.out",immediateRender:false},1.55);',
           'tl.fromTo("#loan",{opacity:0,y:40},{opacity:1,y:0,duration:0.4,ease:"power3.out",immediateRender:false},0.9);',
           '(()=>{const el=document.getElementById("pct"),o={v:0};tl.fromTo(o,{v:0},{v:99,duration:1.8,ease:"power1.out",immediateRender:false,'
           'onUpdate:()=>{el.textContent=Math.round(o.v)+"%";}},1.0);})();',
           'tl.fromTo("#bar i",{scaleX:0},{scaleX:0.99,duration:1.8,ease:"power1.out",immediateRender:false},1.0);',
           'tl.fromTo("#bar i",{opacity:1},{opacity:0.45,duration:0.12,yoyo:true,repeat:5,immediateRender:false},2.85);',
           'tl.to("#bar i",{backgroundColor:"#ff3b3b",duration:0.1},3.45);',
           'tl.to("#ltxt",{color:"#ff6b6b",duration:0.1},3.45);',
           'tl.fromTo("#stamp",{opacity:0,scale:2.4,rotation:-14},{opacity:1,scale:1,rotation:-8,duration:0.28,ease:"power4.in",immediateRender:false},3.45);',
           'tl.fromTo("#s1",{x:0},{x:14,duration:0.05,yoyo:true,repeat:5,ease:"none",immediateRender:false},3.73);',
           f'tl.to("#s1",{{opacity:0,duration:0.2}},{T_FLASH:.3f});']
    for k in range(int(1.9 / 0.5)):
        A.place(fx, A.hat(False), 0.2 + k * 0.45, 0.35)
    A.place(fx, A.whoosh(0.4, True), 0.45, 0.18)
    A.place(fx, A.whoosh(0.4, True), 1.45, 0.18)
    A.place(fx, A.impact(True), 3.66, 0.9)

    # ------------------------------------------------------------ 2. kilau
    js += [f'tl.fromTo("#star",{{scale:0,opacity:0,rotation:0}},{{scale:1,opacity:1,rotation:120,duration:0.4,ease:"power2.in",immediateRender:false}},{T_FLASH - 0.25:.3f});',
           f'tl.to("#star",{{scale:9,opacity:0,duration:0.3,ease:"power2.out"}},{T_FLASH + 0.15:.3f});',
           f'tl.fromTo("#flash",{{opacity:0}},{{opacity:1,duration:0.18,ease:"power2.in",immediateRender:false}},{T_FLASH + 0.1:.3f});',
           f'tl.to("#flash",{{opacity:0,duration:0.45,ease:"power2.out"}},{T_SOL:.3f});']
    A.place(fx, A.riser(0.6), T_FLASH - 0.45, 0.5)
    A.place(fx, A.shimmer_chord([72, 76, 79, 84], 2.5), T_FLASH + 0.25, 0.7)

    # ------------------------------------------------------------ 3. terang
    t = T_SOL
    h1, h2 = cfg["sol_lines"]
    js += [f'tl.fromTo("#s3",{{opacity:0}},{{opacity:1,duration:0.01,immediateRender:false}},{t:.3f});',
           f'tl.fromTo("#rays3",{{rotation:0}},{{rotation:40,duration:{T_SLAM - t:.3f},ease:"none",immediateRender:false}},{t:.3f});',
           f'tl.fromTo("#logo",{{opacity:0,scale:0.5,y:-30}},{{opacity:1,scale:1,y:0,duration:0.45,ease:"back.out(2)",immediateRender:false}},{t + 0.1:.3f});',
           f'tl.fromTo("#sl1",{{opacity:0,x:-120,filter:"blur(10px)"}},{{opacity:1,x:0,filter:"blur(0px)",duration:0.35,ease:"power3.out",immediateRender:false}},{t + 0.55:.3f});',
           f'tl.fromTo("#sl2",{{opacity:0,x:120,filter:"blur(10px)"}},{{opacity:1,x:0,filter:"blur(0px)",duration:0.35,ease:"power3.out",immediateRender:false}},{t + 1.0:.3f});',
           f'tl.fromTo("#hero",{{opacity:0,y:80,scale:0.85,rotation:-4}},{{opacity:1,y:0,scale:1,rotation:-2,duration:0.55,ease:"back.out(1.6)",immediateRender:false}},{t + 0.3:.3f});',
           f'tl.fromTo("#hero1",{{opacity:0}},{{opacity:1,duration:0.35,immediateRender:false}},{t + 2.4:.3f});',
           f'tl.to("#hero",{{rotation:2,duration:2.4,ease:"sine.inOut"}},{t + 1.0:.3f});',
           f'tl.fromTo("#mdl",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)",immediateRender:false}},{t + 1.5:.3f});',
           f'tl.fromTo("#loc",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)",immediateRender:false}},{t + 2.9:.3f});',
           f'tl.to("#s3",{{opacity:0,duration:0.12}},{T_SLAM - 0.05:.3f});']
    spk3 = sparkles("a", 14, (80, 380, 1000, 1080), 3, t + 0.2, js) + sparkles("b", 8, (80, 380, 1000, 1080), 5, t + 2.3, js)
    A.place(fx, A.impact(False), t + 0.1, 0.5)
    for d in (0.55, 1.0):
        A.place(fx, A.whoosh(0.35, True), t + d - 0.12, 0.3)
    for d in (1.5, 2.9):
        A.place(fx, A.hat(True), t + d, 0.4)

    # ------------------------------------------------------------ 4. hentak
    t = T_SLAM
    js += [f'tl.fromTo("#s4",{{opacity:0}},{{opacity:1,duration:0.01,immediateRender:false}},{t:.3f});',
           f'tl.fromTo("#rays4",{{rotation:0}},{{rotation:-35,duration:{TOTAL - t:.3f},ease:"none",immediateRender:false}},{t:.3f});']
    slam = []
    for k, (txt, cls) in enumerate(cfg["slam"]):
        d = t + 0.15 + k * 0.6
        slam.append(f'<div id="sm{k}" class="sm {cls}">{esc(txt)}</div>')
        js.append(f'tl.fromTo("#sm{k}",{{opacity:0,x:260,scaleX:1.25,filter:"blur(14px)"}},{{opacity:1,x:0,scaleX:1,filter:"blur(0px)",duration:0.22,ease:"power4.out",immediateRender:false}},{d:.3f});')
        A.place(fx, A.whoosh(0.3, True), d - 0.12, 0.3)
        A.place(fx, A.impact(cls == "big"), d + 0.12, 0.55 if cls == "big" else 0.4)
    last = t + 0.15 + (len(cfg["slam"]) - 1) * 0.6
    js.append(f'tl.fromTo(".sm.big",{{scale:1}},{{scale:1.08,duration:0.15,yoyo:true,repeat:1,ease:"power2.out",immediateRender:false}},{last + 0.25:.3f});')
    tiles = []
    for k, (p, lab) in enumerate(cfg["tiles"]):
        d = last + 0.45 + k * 0.32
        tiles.append(f'<div id="tl{k}" class="tile t{k}"><img src="{P}/{p}" alt=""><span class="tlab">{esc(lab)}</span></div>')
        js.append(f'tl.fromTo("#tl{k}",{{opacity:0,y:120,scale:0.8}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"back.out(1.7)",immediateRender:false}},{d:.3f});')
        A.place(fx, A.hat(True), d, 0.4)
    tpm = last + 0.45 + len(cfg["tiles"]) * 0.32 + 0.35
    js.append(f'tl.fromTo("#pm",{{opacity:0,scale:0.5}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(2.4)",immediateRender:false}},{tpm:.3f});')
    js.append(f'tl.fromTo("#pm",{{scale:1}},{{scale:1.06,duration:0.35,yoyo:true,repeat:3,ease:"sine.inOut",immediateRender:false}},{tpm + 0.6:.3f});')
    A.place(fx, A.impact(False), tpm, 0.45)

    # ------------------------------------------------------------ music
    mus = make_music(len(fx))
    mix = mus + np.stack([fx, fx]) * 0.55
    fade = int(1.0 * SR)
    end = int(TOTAL * SR)
    mix = mix[:, :end]
    mix[:, -fade:] *= np.linspace(1, 0, fade)
    mix /= np.abs(mix).max() + 1e-9
    d = HF / "assets" / "audio" / name
    d.mkdir(parents=True, exist_ok=True)
    raw = d / "raw.f32"
    mix.T.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), str(d / "mix.wav")], check=True)
    raw.unlink()

    # ------------------------------------------------------------ html
    hero = "".join(f'<img id="hero{k}" class="hp" src="{P}/{p}" alt="">' for k, p in enumerate(cfg["hero"]))
    doc = f"""<!doctype html>
<html lang="ms">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={HH}" />
    <title>KL AUTO SB - {esc(cfg['model'])} (gaya hook)</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>{CSS}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL:.3f}" data-width="{W}" data-height="{HH}" data-fps="30">
      <div id="s1" class="clip scene" data-start="0" data-duration="{T_FLASH + 0.25:.3f}" data-track-index="1" style="z-index:2">
        <img id="night" src="{P}/night.jpg" alt="">
        <div id="clock"><span id="clkt">1:12</span><span class="am">AM</span></div>
        <div id="nl1" class="nl">{esc(n1)}</div>
        <div id="nl2" class="nl">{esc(n2)}</div>
        <div id="loan"><div id="ltop"><span id="ltxt">{esc(cfg['bar_text'])}</span><span id="pct">0%</span></div><div id="bar"><i></i></div></div>
        <div id="stamp">DITOLAK</div>
      </div>
      <div id="s3" class="clip scene" data-start="{T_SOL:.3f}" data-duration="{T_SLAM - T_SOL + 0.1:.3f}" data-track-index="2" style="z-index:3">
        <div id="rays3" class="rays"></div><div class="glow"></div>
        <div id="logo">KL AUTO SB</div>
        <div id="sl1" class="sl">{esc(h1)}</div>
        <div id="sl2" class="sl dark">{esc(h2)}</div>
        <div id="hero">{hero}</div>
        <div id="mdl">{esc(cfg['model'])}</div>
        <div id="loc">{esc(cfg['loc'])}</div>
        {spk3}
      </div>
      <div id="s4" class="clip scene" data-start="{T_SLAM:.3f}" data-duration="{TOTAL - T_SLAM:.3f}" data-track-index="3" style="z-index:4">
        <div id="rays4" class="rays red"></div><div class="glow red"></div>
        <div id="slam">{''.join(slam)}</div>
        <div id="tiles">{''.join(tiles)}</div>
        <div id="pm">{esc(cfg['pm'])}</div>
      </div>
      <div id="fx" style="z-index:9" data-layout-ignore><div id="flash"></div>
        <svg id="star" viewBox="-10 -10 20 20"><path d="M0,-10 Q1.2,-1.2 10,0 Q1.2,1.2 0,10 Q-1.2,1.2 -10,0 Q-1.2,-1.2 0,-10Z" fill="#fff"/></svg></div>
      <audio id="mix" class="clip" src="assets/audio/{name}/mix.wav" data-start="0" data-duration="{TOTAL:.3f}" data-track-index="8"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
{chr(10).join('      ' + j for j in js)}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    (HF / f"{name}.html").write_text(doc)
    print(f"wrote {name}.html ({TOTAL:.2f}s)")


def make_music(n):
    """dark ticking pad for the night, then a bright 124 bpm groove from the flash on"""
    L, R = np.zeros(n), np.zeros(n)
    # night: low minor pad + heartbeat sub
    p = M.pad([45, 52, 57, 60], T_FLASH + 0.3)
    A.place(L, p, 0.0, 0.45)
    A.place(R, p, 0.0, 0.45)
    for k in range(5):
        A.place(L, M.bass(21, 0.35), 0.3 + k * 0.85, 0.6)
        A.place(R, M.bass(21, 0.35), 0.3 + k * 0.85, 0.6)
    beat = 60 / 124
    K, C = A.kick(), A.clap()
    chords = [([60, 64, 67, 71], 36), ([57, 60, 64, 67], 33), ([53, 57, 60, 64], 29), ([55, 59, 62, 67], 31)]
    b = 0
    while T_SOL + b * beat < TOTAL:
        tt = T_SOL + b * beat
        ch, root = chords[(b // 4) % 4]
        for buf in (L, R):
            A.place(buf, K, tt, 0.85)
            if b % 2 == 1:
                A.place(buf, C, tt, 0.45)
            A.place(buf, M.bass(root, beat * 0.9), tt + beat / 2, 0.55)
        A.place(L, A.hat(False), tt + beat / 2, 0.5)
        A.place(R, A.hat(False), tt + beat / 2 + 0.005, 0.5)
        st = M.stab(ch, 0.2)
        A.place(L, st, tt + beat / 2, 0.35)
        A.place(R, st, tt + beat / 2, 0.3)
        b += 1
    return np.stack([L, R])


CSS = """
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-Bold.ttf"); font-weight: 700; }
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-ExtraBold.ttf"); font-weight: 800; }
@font-face { font-family: "Montserrat"; src: url("assets/fonts/Montserrat.ttf"); font-weight: 100 900; }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1350px; overflow: hidden; background: #07080c; }
#root { position: relative; width: 1080px; height: 1350px; overflow: hidden; background: #07080c; font-family: "Poppins"; color: #fff; }
.scene { position: absolute; inset: 0; overflow: hidden; }
/* 1. malam */
#night { position: absolute; inset: 0; width: 1080px; height: 1350px; object-fit: cover; }
#s1::after { content: ""; position: absolute; inset: 0; background: linear-gradient(180deg, rgba(5,6,12,.85) 0%, rgba(5,6,12,.2) 45%, rgba(5,6,12,.9) 100%); }
#clock, .nl, #loan, #stamp { z-index: 2; }
#clock { position: absolute; left: 0; top: 90px; width: 1080px; text-align: center; font-family: "Montserrat"; font-weight: 900; font-size: 170px; line-height: 1; letter-spacing: -2px; }
#clock .am { font-size: 64px; margin-left: 14px; letter-spacing: 0; }
.nl { position: absolute; left: 0; width: 1080px; text-align: center; font-family: "Montserrat"; font-weight: 800; font-size: 66px; line-height: 1.15; opacity: 0; }
#nl1 { top: 300px; } #nl2 { top: 384px; color: #c9d2ff; }
#loan { position: absolute; left: 90px; top: 1010px; width: 900px; opacity: 0; background: rgba(15,17,26,.85); border: 1px solid rgba(255,255,255,.18);
  border-radius: 22px; padding: 26px 32px 32px; }
#ltop { display: flex; justify-content: space-between; font-weight: 700; font-size: 38px; margin-bottom: 18px; }
#bar { height: 18px; border-radius: 9px; background: rgba(255,255,255,.12); overflow: hidden; }
#bar i { display: block; height: 100%; width: 100%; background: #f5c518; transform-origin: 0 50%; }
#stamp { position: absolute; left: 50%; top: 640px; margin-left: -300px; width: 600px; text-align: center; opacity: 0;
  font-family: "Montserrat"; font-weight: 900; font-size: 120px; line-height: 1; padding: 16px 0 22px; color: #ff3b3b;
  border: 10px solid #ff3b3b; border-radius: 20px; background: rgba(20,0,0,.35); }
/* sunburst */
.rays { position: absolute; left: -680px; top: -500px; width: 2440px; height: 2440px; border-radius: 50%;
  background: repeating-conic-gradient(from 0deg, #ffcf1f 0deg 9deg, #ffb800 9deg 18deg); }
.rays.red { background: repeating-conic-gradient(from 0deg, #b3121f 0deg 9deg, #8a0a16 9deg 18deg); }
.glow { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 48%, rgba(255,250,220,.75) 0%, rgba(255,240,180,0) 55%); }
.glow.red { background: radial-gradient(ellipse at 50% 40%, rgba(255,120,90,.35) 0%, rgba(0,0,0,0) 50%, rgba(40,0,6,.55) 100%); }
/* 3. terang */
#logo { position: absolute; left: 0; top: 56px; width: 1080px; text-align: center; font-family: "Montserrat"; font-weight: 900; font-size: 92px;
  letter-spacing: 4px; color: #b3121f; opacity: 0; text-shadow: 0 4px 0 #fff; }
.sl { position: absolute; left: 0; width: 1080px; text-align: center; font-family: "Montserrat"; font-weight: 900; font-size: 64px; line-height: 1.1; color: #fff;
  opacity: 0; text-shadow: 0 4px 0 #b3121f, 0 8px 24px rgba(120,40,0,.35); }
#sl1 { top: 180px; color: #1a1a1a; text-shadow: none; } #sl2 { top: 262px; color: #b3121f; text-shadow: none; }
#hero { position: absolute; left: 80px; top: 400px; width: 920px; height: 690px; border-radius: 28px; overflow: hidden; opacity: 0;
  border: 8px solid #fff; box-shadow: 0 24px 60px rgba(120,60,0,.45); background: #fff; }
.hp { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
#hero1 { opacity: 0; }
#mdl { position: absolute; left: 50%; top: 1112px; transform: translateX(-50%); white-space: nowrap; opacity: 0; background: #1a1a1a; color: #fff;
  border-radius: 16px; padding: 10px 34px 14px; font-family: "Montserrat"; font-weight: 900; font-size: 52px; letter-spacing: 1px; }
#loc { position: absolute; left: 50%; top: 1218px; transform: translateX(-50%); white-space: nowrap; opacity: 0; background: #b3121f; color: #fff;
  border-radius: 40px; padding: 8px 34px 12px; font-weight: 800; font-size: 40px; letter-spacing: 1px; border: 4px solid #fff; }
.spk { position: absolute; z-index: 6; opacity: 0; filter: drop-shadow(0 0 8px rgba(255,255,255,.9)); }
/* 4. hentak */
#slam { position: absolute; left: 0; top: 50px; width: 1080px; }
.sm { position: relative; width: 1080px; text-align: center; font-family: "Montserrat"; font-weight: 900; font-size: 84px; line-height: 1.08;
  color: #fff; opacity: 0; white-space: nowrap; text-shadow: 0 6px 0 rgba(60,0,8,.55); }
.sm.y { color: #ffd21f; }
.sm.big { font-size: 132px; color: #ffd21f; line-height: 1.12; }
#tiles { position: absolute; left: 0; top: 600px; width: 1080px; height: 540px; }
.tile { position: absolute; top: 0; width: 320px; height: 480px; border-radius: 24px; overflow: hidden; opacity: 0; border: 6px solid #fff;
  box-shadow: 0 18px 44px rgba(40,0,6,.6); background: #000; }
.tile img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
.tile.t0 { left: 40px; top: 20px; transform: rotate(-4deg); } .tile.t1 { left: 380px; } .tile.t2 { left: 720px; top: 20px; transform: rotate(4deg); }
.tlab { position: absolute; left: 50%; bottom: 18px; transform: translateX(-50%); white-space: nowrap; background: #ffd21f; color: #1a1a1a;
  border-radius: 12px; padding: 6px 14px 9px; font-family: "Montserrat"; font-weight: 900; font-size: 26px; }
#pm { position: absolute; left: 50%; top: 1176px; margin-left: -380px; width: 760px; text-align: center; opacity: 0; background: #fff; color: #b3121f;
  border-radius: 60px; padding: 14px 0 20px; font-family: "Montserrat"; font-weight: 900; font-size: 58px; box-shadow: 0 12px 34px rgba(40,0,6,.5); }
/* kilau */
#fx { position: absolute; inset: 0; pointer-events: none; }
#flash { position: absolute; inset: 0; background: #fff; opacity: 0; }
#star { position: absolute; left: 440px; top: 575px; width: 200px; height: 200px; opacity: 0; filter: drop-shadow(0 0 30px #fff); }
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    build(ap.parse_args().video)
