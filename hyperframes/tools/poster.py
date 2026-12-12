"""Poster-style promo video (no voiceover): car photos + SAMBUNG BAYAR + model + deposit + monthly + music.

    python3 tools/poster.py --video poster_hrv25      # reads videos/poster_hrv25.json
    ./hf.sh render -c poster_hrv25.html --quality delivery -o renders/X.mp4

Writes <name>.html at the project root (Feed 4:5, 1080x1350, 30 s) and assets/audio/<name>/mix.wav.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True
HF = Path(__file__).resolve().parents[1]
ROOT = HF.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HF / "tools"))
import audio as A  # noqa: E402
import music as M  # noqa: E402

W, H, FPS = 1080, 1350, 30
BEAT = 60 / 118
SR = A.SR


def rm(n):
    return f"{n:,}"


def timeline(cfg):
    total = float(cfg.get("duration", 30))
    b = BEAT
    shots = [(cfg["hero"], 0.0, "flash")]
    if not cfg.get("photos"):          # single photo: one long shot, slow push-in
        return total, shots
    t = 8 * b
    shots.append((cfg["photos"][0], t, "flash"))       # deposit
    t += 8 * b
    shots.append((cfg["photos"][1], t, "flash"))       # bulanan
    t += 8 * b
    rest = cfg["photos"][2:]
    final_at = total - 10 * b
    step = (final_at - t) / max(1, len(rest))
    for p in rest:
        shots.append((p, t, "slide"))
        t += step
    shots.append((cfg["hero"], final_at, "flash"))
    return total, shots


def prep_photos(cfg, name):
    out = HF / "assets" / "photos" / name
    out.mkdir(parents=True, exist_ok=True)
    for p in {cfg["hero"], *cfg.get("photos", [])}:
        im = Image.open(ROOT / "photos" / cfg["src"] / p).convert("RGB")
        s = max(W * 1.12 / im.width, H * 1.12 / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        l, t = (im.width - round(W * 1.12)) // 2, (im.height - round(H * 1.12)) // 2
        im.crop((l, t, l + round(W * 1.12), t + round(H * 1.12))).save(out / p, quality=90)


def make_audio(name, total, shots, ev):
    hero2 = shots[-1][1] if len(shots) > 1 else total - 10 * BEAT
    scenes = [{"start": 0.0}, {"start": ev["dep"] / 2}, {"start": ev["dep"] - 0.1},
              {"start": hero2, "words": [{"t1": total - 1.6}]}]
    mus = M.cinema(total, scenes, BEAT)
    n = mus.shape[1]
    fx = np.zeros(n)
    A.place(fx, A.impact(True), ev["sb"], 0.55)
    A.place(fx, A.impact(False), ev["dep"], 0.6)
    A.place(fx, A.impact(False), ev["bul"], 0.6)
    for k in ("dep_fly", "bul_fly"):
        A.place(fx, A.whoosh(0.5, False), ev[k] - 0.1, 0.5)
    for p, t, kind in shots[3:-1]:
        A.place(fx, A.whoosh(0.45, True), t - 0.2, 0.3)
    mix = mus * 0.55 + np.stack([fx, fx]) * 0.5
    fade = int(1.4 * SR)
    mix[:, -fade:] *= np.linspace(1, 0, fade) ** 1.5
    mix /= np.abs(mix).max() + 1e-9
    d = HF / "assets" / "audio" / name
    d.mkdir(parents=True, exist_ok=True)
    raw = d / "raw.f32"
    mix.T.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), str(d / "mix.wav")], check=True)
    raw.unlink()


CSS = """
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-SemiBold.ttf"); font-weight: 600; }
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-Bold.ttf"); font-weight: 700; }
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-ExtraBold.ttf"); font-weight: 800; }
@font-face { font-family: "Montserrat"; src: url("assets/fonts/Montserrat.ttf"); font-weight: 100 900; }
:root { --ground: #0b0d12; --red: #e2232d; --gold: #ffd24a; }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1350px; overflow: hidden; background: var(--ground); }
#root { position: relative; width: 1080px; height: 1350px; overflow: hidden; background: var(--ground); font-family: "Poppins"; }
.shot { position: absolute; inset: 0; overflow: hidden; }
.shot img { position: absolute; left: -54px; top: -67px; width: 1188px; height: 1484px; object-fit: cover; }
#grad { position: absolute; inset: 0; z-index: 20;
  background: linear-gradient(180deg, rgba(11,13,18,.88) 0%, rgba(11,13,18,.55) 17%, rgba(11,13,18,0) 30%,
              rgba(11,13,18,0) 70%, rgba(11,13,18,.6) 82%, rgba(11,13,18,.9) 100%); }
#scrim { position: absolute; inset: 0; z-index: 21; background: rgba(11,13,18,.62); opacity: 0; }
#hdr { position: absolute; left: 0; top: 46px; width: 1080px; text-align: center; z-index: 30; }
.sb { display: inline-block; position: relative; overflow: hidden; background: var(--red); padding: 4px 46px 10px;
      transform: skewX(-8deg); border-radius: 10px; box-shadow: 0 10px 34px rgba(226,35,45,.45); }
.sb span { display: inline-block; transform: skewX(8deg); color: #fff; font-weight: 800; font-size: 88px; line-height: 1.12; letter-spacing: 2px; }
.sb i { position: absolute; top: -20px; left: -260px; width: 180px; height: 180px;
        background: linear-gradient(105deg, transparent 20%, rgba(255,255,255,.55) 50%, transparent 80%); }
.mdl { margin-top: 18px; color: #fff; font-weight: 800; font-size: 64px; line-height: 1.1; letter-spacing: 1px;
       text-shadow: 0 4px 18px rgba(0,0,0,.7); }
.var { margin-top: 8px; color: #d9dde2; font-family: "Montserrat"; font-weight: 700; font-size: 32px; letter-spacing: 6px;
       text-shadow: 0 3px 12px rgba(0,0,0,.7); }
.crd { position: absolute; top: 1100px; width: 488px; height: 212px; z-index: 30; border-radius: 24px; text-align: center;
       background: rgba(11,13,18,.78); border: 2px solid rgba(255,255,255,.14); border-top: 7px solid var(--red); opacity: 0; }
#c0 { left: 36px; } #c1 { left: 556px; }
.crd .l { margin-top: 22px; color: #d9dde2; font-family: "Montserrat"; font-weight: 800; font-size: 32px; letter-spacing: 6px; }
.crd .v { margin-top: 2px; color: #fff; font-weight: 800; font-size: 92px; line-height: 1.15; }
.crd .v small, .big .v small { font-size: .55em; margin-right: 6px; color: var(--gold); }
.glow { position: absolute; inset: -4px; border-radius: 24px; box-shadow: 0 0 46px 8px rgba(255,210,74,.75); opacity: 0; }
.big { position: absolute; left: 0; top: 470px; width: 1080px; text-align: center; z-index: 40; opacity: 0; }
.big .l { display: inline-block; background: var(--red); color: #fff; font-family: "Montserrat"; font-weight: 800;
          font-size: 46px; letter-spacing: 8px; padding: 8px 34px 10px; border-radius: 12px; }
.big .v { color: #fff; font-weight: 800; font-size: 168px; line-height: 1.15; text-shadow: 0 10px 40px rgba(0,0,0,.8); }
.ring { position: absolute; left: 290px; top: 420px; width: 500px; height: 500px; border-radius: 50%; z-index: 39;
        border: 10px solid var(--gold); opacity: 0; }
#flash { position: absolute; inset: 0; background: #fff; opacity: 0; z-index: 60; }
"""


def build(name):
    cfg = json.loads((HF / "videos" / f"{name}.json").read_text())
    total, shots = timeline(cfg)
    prep_photos(cfg, name)
    b = BEAT
    ev = {"sb": 0.25, "mdl": 0.85, "dep": 8 * b + 0.1, "bul": 16 * b + 0.1}
    ev["dep_fly"] = ev["dep"] + 2.5
    ev["bul_fly"] = ev["bul"] + 2.5
    make_audio(name, total, shots, ev)

    js, html = [], []
    for i, (p, t, kind) in enumerate(shots):
        end = shots[i + 1][1] + 0.6 if i + 1 < len(shots) else total
        dur = end - t
        html.append(f'<div id="p{i}" class="shot clip" data-start="{t:.3f}" data-duration="{dur:.3f}" '
                    f'data-track-index="{1 + i % 2}" style="z-index:{1 + i}"><img id="p{i}i" src="assets/photos/{name}/{p}" alt="" data-layout-allow-overflow /></div>')
        z0, z1 = ((1.0, 1.09) if i % 2 == 0 else (1.09, 1.0)) if len(shots) > 1 else (1.0, 1.12)
        js.append(f'tl.fromTo("#p{i}i",{{scale:{z0}}},{{scale:{z1},duration:{dur:.3f},ease:"none"}},{t:.3f});')
        if i == 0:
            continue
        if kind == "flash":
            js.append(f'tl.fromTo("#flash",{{opacity:0.9}},{{opacity:0,duration:0.35,ease:"power2.out",immediateRender:false}},{t:.3f});')
            js.append(f'tl.fromTo("#p{i}",{{scale:1.08}},{{scale:1,duration:0.45,ease:"power3.out",immediateRender:false}},{t:.3f});')
        else:
            js.append(f'tl.fromTo("#p{i}",{{x:1080}},{{x:0,duration:0.45,ease:"power3.inOut",immediateRender:false}},{t - 0.2:.3f});')
            js.append(f'tl.fromTo("#p{i-1}",{{x:0}},{{x:-320,duration:0.45,ease:"power3.inOut",immediateRender:false}},{t - 0.2:.3f});')

    # header
    js += [f'tl.fromTo("#sb",{{scale:2.4,opacity:0}},{{scale:1,opacity:1,duration:0.45,ease:"back.out(1.6)"}},{ev["sb"]});',
           f'tl.fromTo("#mdl",{{y:40,opacity:0}},{{y:0,opacity:1,duration:0.5,ease:"power3.out"}},{ev["mdl"]});',
           f'tl.fromTo("#var",{{y:30,opacity:0}},{{y:0,opacity:1,duration:0.5,ease:"power3.out"}},{ev["mdl"] + 0.2:.3f});']
    for t in (ev["sb"] + 0.6, (shots[-1][1] if len(shots) > 1 else total - 10 * b) + 0.3, total - 2.2):
        js.append(f'tl.fromTo("#shine",{{x:0}},{{x:1300,duration:0.9,ease:"power2.inOut",immediateRender:false}},{t:.3f});')
    # deposit / bulanan: slam centre, count up, fly down to card
    for k, (key, val, cx) in enumerate((("dep", cfg["deposit"], 280), ("bul", cfg["monthly"], 800))):
        t0, tf = ev[key], ev[f"{key}_fly"]
        dx, dy = cx - 540, 1206 - 640
        js += [f'tl.fromTo("#scrim",{{opacity:0}},{{opacity:1,duration:0.25,immediateRender:false}},{t0:.3f});',
               f'tl.to("#scrim",{{opacity:0,duration:0.4}},{tf:.3f});',
               f'tl.fromTo("#b{k}",{{scale:2.2,opacity:0,x:0,y:0}},{{scale:1,opacity:1,duration:0.4,ease:"back.out(1.7)",immediateRender:false}},{t0:.3f});',
               f'tl.fromTo("#r{k}",{{scale:0.3,opacity:1}},{{scale:1.7,opacity:0,duration:0.7,ease:"power2.out",immediateRender:false}},{t0 + 0.1:.3f});',
               f'(()=>{{const el=document.getElementById("bv{k}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{val},duration:0.8,ease:"power2.out",immediateRender:false,onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t0:.3f});}})();',
               f'tl.fromTo("#b{k}",{{scale:1}},{{scale:1.05,duration:0.35,ease:"sine.inOut",yoyo:true,repeat:1,immediateRender:false}},{t0 + 1.0:.3f});',
               f'tl.to("#b{k}",{{x:{dx},y:{dy},scale:0.5,opacity:0,duration:0.5,ease:"power3.in"}},{tf:.3f});',
               f'tl.fromTo("#c{k}",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)",immediateRender:false}},{tf + 0.45:.3f});',
               f'tl.fromTo("#g{k}",{{opacity:1}},{{opacity:0,duration:0.9,immediateRender:false}},{tf + 0.5:.3f});']
    # keep the price cards alive through the montage + final
    fin = shots[-1][1] if len(shots) > 1 else total - 10 * b
    pulses = [(s[1] + 0.3, i % 2) for i, s in enumerate(shots[3:-1])] if len(shots) > 1 else \
        [(ev["bul_fly"] + 2 * b * (j + 1), j % 2) for j in range(int((fin - ev["bul_fly"]) / (2 * b)) - 1)]
    pulses += [(fin + 0.5, 0), (fin + 0.8, 1)]
    if len(shots) == 1:
        js += [f'tl.fromTo("#flash",{{opacity:0.8}},{{opacity:0,duration:0.4,ease:"power2.out",immediateRender:false}},{fin:.3f});',
               f'tl.fromTo("#p0",{{scale:1.06}},{{scale:1,duration:0.5,ease:"power3.out",immediateRender:false}},{fin:.3f});']
    for t, k in pulses:
        js += [f'tl.fromTo("#c{k}",{{scale:1}},{{scale:1.07,duration:0.22,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{t:.3f});',
               f'tl.fromTo("#g{k}",{{opacity:0.9}},{{opacity:0,duration:0.8,immediateRender:false}},{t:.3f});']
    js.append(f'tl.fromTo("#hdr",{{scale:1}},{{scale:1.05,duration:0.3,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{fin + 0.1:.3f});')

    cards = "".join(
        f'<div id="c{k}" class="crd"><div id="g{k}" class="glow"></div><div class="l">{lbl}</div>'
        f'<div class="v"><small>RM</small>{rm(v)}</div></div>'
        for k, (lbl, v) in enumerate((("DEPOSIT", cfg["deposit"]), ("BULANAN", cfg["monthly"]))))
    bigs = "".join(
        f'<div id="r{k}" class="ring"></div><div id="b{k}" class="big"><div class="l">{lbl}</div>'
        f'<div class="v"><small>RM</small><span id="bv{k}">{rm(v)}</span></div></div>'
        for k, (lbl, v) in enumerate((("DEPOSIT", cfg["deposit"]), ("BULANAN", cfg["monthly"]))))
    doc = f"""<!doctype html>
<html lang="ms">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <title>KL AUTO SB - {cfg['brand']} {cfg['model']} poster</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>{CSS}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H}" data-fps="{FPS}">
      {chr(10).join(html)}
      <div id="ov" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="3" data-track-kind="graphics" data-layout-allow-safe-zone style="position:absolute;inset:0;z-index:30">
        <div id="grad"></div><div id="scrim" data-layout-ignore></div>
        <div id="hdr"><div id="sb" class="sb"><i id="shine" data-layout-allow-overflow></i><span>SAMBUNG BAYAR</span></div>
          <div id="mdl" class="mdl">{cfg['brand']} {cfg['model']}</div><div id="var" class="var">{cfg['variant']}</div></div>
        {cards}{bigs}
        <div id="flash" data-layout-ignore></div>
      </div>
      <audio id="music" class="clip" src="assets/audio/{name}/mix.wav" data-start="0" data-duration="{total:.3f}" data-track-index="8"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      {chr(10).join('      ' + j for j in js).lstrip()}
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    (HF / f"{name}.html").write_text(doc)
    print(f"wrote {name}.html  ({total:.1f}s, {len(shots)} shots)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    build(ap.parse_args().video)
