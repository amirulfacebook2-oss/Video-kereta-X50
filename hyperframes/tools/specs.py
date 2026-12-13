"""'Spec card' style video (gaya kad spesifikasi): navy blueprint grid, photo card, spec rows that build up,
yellow section pills, word-chunk captions. Reuses an existing processed voiceover (vo_N.wav + vo_timings.json).

    python3 tools/specs.py --video spec_x50hitam      # reads videos/spec_x50hitam.json
    -> spec_x50hitam.html (1080x1920, full 9:16, photo card = half the screen)
       assets/audio/spec_x50hitam/mix.wav
"""
import argparse
import html as H
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFile, ImageOps

ImageFile.LOAD_TRUNCATED_IMAGES = True
HF = Path(__file__).resolve().parents[1]
ROOT = HF.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HF / "tools"))
import audio as A  # noqa: E402
import music as M  # noqa: E402

W, H_, FPS = 1080, 1920, 30
SR = A.SR
BEAT = 60 / 118
GAP, LEAD, TAIL = 0.35, 0.4, 1.8
CARD_W, CARD_H = 1000, 960


def esc(s):
    return H.escape(s, quote=True)


def prep_photos(cfg, name):
    out = HF / "assets" / "photos" / name
    out.mkdir(parents=True, exist_ok=True)
    pw, ph = int(CARD_W * 1.12), int(CARD_H * 1.12)
    for p in {p for s in cfg["scenes"] for p in s["photos"]}:
        im = ImageOps.exif_transpose(Image.open(ROOT / "photos" / cfg["src"] / p)).convert("RGB")
        ImageOps.fit(im, (pw, ph), Image.LANCZOS, centering=(0.5, cfg.get("focus", {}).get(p, 0.5))).save(out / p, quality=88)


def cue(scene, word, default):
    w = word.lower()
    for t in scene["words"]:
        if t["display"].strip(".,!?").lower().startswith(w):
            return t["t0"]
    return default


def chunks(words, max_n=4, max_chars=22):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_n or len(" ".join(x["display"] for x in cur + [w])) > max_chars):
            out.append(cur)
            cur = []
        cur.append(w)
        if w["display"][-1] in ".?!,":
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def build(name):
    cfg = json.loads((HF / "videos" / f"{name}.json").read_text())
    vdir = HF / "assets" / "audio" / cfg["voice_from"]
    tim = json.loads((vdir / "vo_timings.json").read_text())
    prep_photos(cfg, name)

    # ---------------------------------------------------------------- timeline from the voice clips
    scenes, t = [], LEAD
    for i, sc in enumerate(cfg["scenes"]):
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                             "-of", "csv=p=0", str(vdir / f"vo_{i}.wav")]))
        words = [dict(w, t0=round(w["t0"] + t, 3), t1=round(w["t1"] + t, 3)) for w in tim[i]["tokens"]]
        scenes.append(dict(sc, i=i, start=t if i else 0.0, vo=t, dur=dur, words=words))
        t += dur + GAP
    total = round(t - GAP + TAIL, 3)
    for i, s in enumerate(scenes):
        s["end"] = scenes[i + 1]["start"] if i + 1 < len(scenes) else total
        if i:
            s["start"] = s["vo"] - 0.25

    # ---------------------------------------------------------------- audio
    vo = np.zeros(int(total * SR) + SR)
    for s in scenes:
        raw = HF / "assets" / "audio" / f"_{name}_{s['i']}.f32"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(vdir / f"vo_{s['i']}.wav"), "-ar", str(SR),
                        "-ac", "1", "-f", "f32le", str(raw)], check=True)
        A.place(vo, np.fromfile(raw, dtype=np.float32).astype(np.float64), s["vo"])
        raw.unlink()
    mscenes = [{"start": 0.0}, {"start": scenes[1]["start"] / 2}, {"start": scenes[1]["start"]},
               {"start": scenes[-1]["start"], "words": [{"t1": scenes[-1]["words"][-1]["t1"]}]}]
    mus = M.cinema(total, mscenes, BEAT)
    n = mus.shape[1]
    vo = vo[:n]
    fx = np.zeros(n)
    js, sfx_at = [], []

    # ---------------------------------------------------------------- photos inside the card
    shots = []
    for s in scenes:
        ps = s["photos"]
        cuts = [s["start"]] + [cue(s, w, s["start"] + 2) - 0.15 for w in s.get("photo_cues", [])]
        for k, p in enumerate(ps):
            shots.append((p, cuts[k] if k < len(cuts) else s["start"] + k * 2.5))
    imgs = []
    for k, (p, t0) in enumerate(shots):
        t1 = shots[k + 1][1] + 0.5 if k + 1 < len(shots) else total
        imgs.append(f'<img id="ph{k}" class="ph clip" src="assets/photos/{name}/{p}" alt="" data-start="{t0:.3f}" '
                    f'data-duration="{t1 - t0:.3f}" data-track-index="{10 + k % 2}" data-layout-allow-overflow style="z-index:{k + 1}" />')
        z0, z1 = (1.0, 1.08) if k % 2 == 0 else (1.08, 1.0)
        js.append(f'tl.fromTo("#ph{k}",{{scale:{z0}}},{{scale:{z1},duration:{t1 - t0:.3f},ease:"none"}},{t0:.3f});')
        if k:
            js.append(f'tl.fromTo("#ph{k}",{{opacity:0,x:60}},{{opacity:1,x:0,duration:0.45,ease:"power3.out",immediateRender:false}},{t0:.3f});')
            js.append(f'tl.fromTo("#card",{{scale:1}},{{scale:1.02,duration:0.15,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{t0:.3f});')
            A.place(fx, A.whoosh(0.4, True), t0 - 0.15, 0.22)

    # card tag text per scene
    tags = []
    for s in scenes:
        tags.append(f'<span id="tg{s["i"]}" class="tagt">{esc(s.get("tag", cfg["tag"]))}</span>')
        if s["i"]:
            js.append(f'tl.set("#tg{s["i"] - 1}",{{opacity:0}},{s["start"]:.3f});')
            js.append(f'tl.fromTo("#tg{s["i"]}",{{opacity:0}},{{opacity:1,duration:0.2,immediateRender:false}},{s["start"]:.3f});')
        else:
            js.append('tl.set("#tg0",{opacity:1},0);')

    # ---------------------------------------------------------------- header: title row, then yellow pills
    heads = []
    for s in scenes:
        if s.get("pill"):
            heads.append((s["start"], f'<div id="hp{s["i"]}" class="hpill">{esc(s["pill"])}</div>', f'#hp{s["i"]}'))
    js += ['tl.fromTo("#ttl .a",{x:-80,opacity:0},{x:0,opacity:1,duration:0.5,ease:"power3.out"},0.15);',
           'tl.fromTo("#ttl .vs",{scale:0,opacity:0},{scale:1,opacity:1,duration:0.35,ease:"back.out(2)"},0.45);',
           'tl.fromTo("#ttl .b",{x:80,opacity:0},{x:0,opacity:1,duration:0.5,ease:"power3.out"},0.6);',
           'tl.fromTo("#card",{y:60,opacity:0},{y:0,opacity:1,duration:0.6,ease:"power3.out"},0.05);',
           'tl.fromTo("#brand",{x:-40,opacity:0},{x:0,opacity:1,duration:0.5,ease:"power3.out"},0.1);',
           'tl.fromTo("#corner",{opacity:0},{opacity:1,duration:0.6},0);',
           'tl.fromTo("#grid",{backgroundPosition:"0px 0px"},{backgroundPosition:"0px 120px",duration:%.3f,ease:"none"},0);' % total]
    prev = "#ttl"
    for t0, _, sel in heads:
        js.append(f'tl.to("{prev}",{{opacity:0,y:-20,duration:0.25,ease:"power2.in"}},{t0 - 0.05:.3f});')
        js.append(f'tl.fromTo("{sel}",{{opacity:0,scale:1.4}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(2)",immediateRender:false}},{t0 + 0.15:.3f});')
        A.place(fx, A.impact(False), t0 + 0.15, 0.25)
        prev = sel

    # ---------------------------------------------------------------- spec rows (build up, then stay)
    rows = []
    for r, row in enumerate(cfg["rows"]):
        s = scenes[row["scene"]]
        t0 = cue(s, row["cue"], s["start"] + 0.4) - 0.05
        val = row["value"]
        num = row.get("count")
        inner = (f'<span class="rm">RM</span><span id="rv{r}">{num:,}</span>' if num else esc(val))
        rows.append(f'<div id="row{r}" class="row" style="top:{1292 + r * 118}px"><div class="rl">{esc(row["label"])}</div>'
                    f'<div id="rb{r}" class="rbox">{inner}</div></div>')
        js += [f'tl.fromTo("#row{r}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.4,ease:"power3.out",immediateRender:false}},{t0:.3f});',
               f'tl.fromTo("#rb{r}",{{boxShadow:"0 0 0px 0px rgba(61,220,132,0)"}},{{boxShadow:"0 0 34px 6px rgba(61,220,132,.75)",duration:0.3,yoyo:true,repeat:1,immediateRender:false}},{t0 + 0.2:.3f});']
        if num:
            js.append(f'(()=>{{const el=document.getElementById("rv{r}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{num},duration:0.8,ease:"power2.out",immediateRender:false,onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t0:.3f});}})();')
        A.place(fx, A.impact(False), t0, 0.35)
        for t in row.get("pulse_scenes", []):
            tp = scenes[t]["start"] + 0.6
            js.append(f'tl.fromTo("#rb{r}",{{scale:1}},{{scale:1.04,duration:0.2,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{tp + r * 0.15:.3f});')

    # ---------------------------------------------------------------- pills over the photo
    tagsov = []
    for s in scenes:
        ov = s.get("over", [])
        for k, (txt, w) in enumerate(ov):
            oid = f"ov{s['i']}_{k}"
            t0 = cue(s, w, s["start"] + 0.5 + k)
            top = CARD_H // 2 - 40 - (len(ov) - 1) * 46 + k * 92
            tagsov.append(f'<div id="{oid}" class="ovp" style="top:{top}px">{esc(txt)}</div>')
            js.append(f'tl.fromTo("#{oid}",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2.2)",immediateRender:false}},{t0:.3f});')
            js.append(f'tl.to("#{oid}",{{opacity:0,duration:0.2}},{s["end"] - 0.1:.3f});')
            A.place(fx, A.hat(True), t0, 0.12)

    # ---------------------------------------------------------------- captions
    caps = []
    for s in scenes:
        cs = chunks(s["words"])
        for k, c in enumerate(cs):
            cid = f"cp{s['i']}_{k}"
            t0 = c[0]["t0"]
            t1 = cs[k + 1][0]["t0"] if k + 1 < len(cs) else max(c[-1]["t1"] + 0.3, t0 + 0.6 + 0.3 * len(c))
            body = " ".join(f'<span class="{"hi" if w["style"] else ""}">{esc(w["display"])}</span>' for w in c)
            caps.append(f'<div id="{cid}" class="cap">{body}</div>')
            js.append(f'tl.fromTo("#{cid}",{{opacity:0,y:14}},{{opacity:1,y:0,duration:0.14,ease:"power2.out",immediateRender:false}},{t0:.3f});')
            js.append(f'tl.set("#{cid}",{{opacity:0}},{t1:.3f});')

    # ---------------------------------------------------------------- end
    last = scenes[-1]
    tend = last["words"][-1]["t1"] + 0.2
    js.append(f'tl.fromTo("#card",{{scale:1}},{{scale:1.03,duration:0.3,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{tend:.3f});')

    # ---------------------------------------------------------------- mix
    mix = mus * 0.30 + np.stack([fx, fx]) * 0.4 + np.stack([vo, vo]) * 0.62
    fade = int(1.2 * SR)
    mix[:, -fade:] *= np.linspace(1, 0, fade)
    mix /= np.abs(mix).max() + 1e-9
    d = HF / "assets" / "audio" / name
    d.mkdir(parents=True, exist_ok=True)
    raw = d / "raw.f32"
    mix.T.astype(np.float32).tofile(raw)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(raw),
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), str(d / "mix.wav")], check=True)
    raw.unlink()

    a, b = cfg["title"]
    doc = f"""<!doctype html>
<html lang="ms">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H_}" />
    <title>KL AUTO SB - {esc(cfg['meta'])} (gaya kad spesifikasi)</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>{CSS}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H_}" data-fps="{FPS}">
      <div id="bgl" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="1" style="z-index:1"><div id="grid"></div><div id="vig"></div></div>
      <div id="ui" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="2" data-track-kind="graphics" data-layout-allow-safe-zone style="z-index:10">
        <div id="corner" data-layout-ignore><i class="c1"></i><i class="c2"></i><i class="c3"></i><i class="c4"></i></div>
        <div id="brand"><span class="bn">KL AUTO SB</span><span class="bt">{esc(cfg['meta'].upper())}</span></div>
        <div id="hd"><div id="ttl"><span class="a">{esc(a)}</span><span class="vs">·</span><span class="b">{esc(b)}</span></div>{''.join(h for _, h, _ in heads)}</div>
        <div id="card"><div id="photos">{''.join(imgs)}</div><div class="tag">{''.join(tags)}</div>{''.join(tagsov)}</div>
        <div id="credit">{esc(cfg.get('credit', ''))}</div>
        {''.join(rows)}
        <div id="caps">{''.join(caps)}</div>
      </div>
      <audio id="mix" class="clip" src="assets/audio/{name}/mix.wav" data-start="0" data-duration="{total:.3f}" data-track-index="8"></audio>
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
    print(f"wrote {name}.html ({total:.2f}s, {len(shots)} photos, {len(caps)} captions)")


CSS = """
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-SemiBold.ttf"); font-weight: 600; }
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-Bold.ttf"); font-weight: 700; }
@font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-ExtraBold.ttf"); font-weight: 800; }
@font-face { font-family: "Montserrat"; src: url("assets/fonts/Montserrat.ttf"); font-weight: 100 900; }
:root { --navy: #0a1f3f; --line: rgba(120,170,255,.16); --yel: #ffc928; --grn: #3ddc84; --red: #ff3b3b; }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1920px; overflow: hidden; background: var(--navy); }
#root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: var(--navy); font-family: "Poppins"; color: #fff; }
#bgl { position: absolute; inset: 0; }
#grid { position: absolute; inset: 0;
  background-image: linear-gradient(var(--line) 2px, transparent 2px), linear-gradient(90deg, var(--line) 2px, transparent 2px),
                    linear-gradient(rgba(120,170,255,.06) 1px, transparent 1px), linear-gradient(90deg, rgba(120,170,255,.06) 1px, transparent 1px);
  background-size: 120px 120px, 120px 120px, 30px 30px, 30px 30px; }
#vig { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 45%, rgba(20,60,130,.35) 0%, rgba(5,14,32,.0) 45%, rgba(4,10,24,.75) 100%); }
#ui { position: absolute; inset: 0; }
#corner i { position: absolute; width: 56px; height: 56px; border-color: #3fa9ff; border-style: solid; border-width: 0; }
#corner .c1 { left: 30px; top: 60px; border-left-width: 4px; border-top-width: 4px; }
#corner .c2 { right: 30px; top: 60px; border-right-width: 4px; border-top-width: 4px; }
#corner .c3 { left: 30px; top: 1804px; border-left-width: 4px; border-bottom-width: 4px; }
#corner .c4 { right: 30px; top: 1804px; border-right-width: 4px; border-bottom-width: 4px; }
#brand { position: absolute; left: 70px; top: 82px; width: 940px; height: 64px; }
#brand .bn { position: absolute; left: 0; top: 0; font-weight: 800; font-style: italic; font-size: 50px; line-height: 1.2; letter-spacing: 1px;
  background: linear-gradient(180deg, #ffffff 0%, #c9d3e0 55%, #ff4a4a 56%, #c81e1e 100%); -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 3px 0 rgba(0,0,0,.5)); }
#brand .bt { position: absolute; right: 0; top: 16px; font-family: "Montserrat"; font-weight: 700; font-size: 26px; letter-spacing: 1px; color: #e8eef8; }
#hd { position: absolute; left: 0; top: 168px; width: 1080px; height: 96px; }
#ttl { position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; gap: 30px; }
#ttl .a { font-weight: 800; font-size: 54px; color: #e8eef8; }
#ttl .vs { font-weight: 800; font-size: 54px; color: var(--yel); }
#ttl .b { font-weight: 800; font-size: 54px; color: var(--red); }
.hpill { position: absolute; left: 50%; top: 8px; transform: translateX(-50%); white-space: nowrap; opacity: 0;
  border: 4px solid var(--yel); background: rgba(10,20,40,.85); color: var(--yel); border-radius: 18px;
  padding: 6px 40px 10px; font-weight: 800; font-size: 50px; letter-spacing: 1px; }
#card { position: absolute; left: 40px; top: 280px; width: 1000px; height: 960px; border-radius: 28px; overflow: hidden;
  border: 4px solid rgba(220,232,255,.85); box-shadow: 0 18px 50px rgba(0,0,0,.55); background: #000; }
#photos { position: absolute; inset: 0; }
.ph { position: absolute; left: -60px; top: -58px; width: 1120px; height: 1075px; object-fit: cover; }
.tag { position: absolute; left: 24px; top: 22px; z-index: 50; }
.tagt { position: absolute; left: 0; top: 0; white-space: nowrap; opacity: 0; background: rgba(6,14,28,.88); border: 3px solid #fff;
  border-radius: 14px; padding: 4px 18px 6px; font-family: "Montserrat"; font-weight: 800; font-size: 26px; letter-spacing: 1px; }
.ovp { position: absolute; left: 50%; transform: translateX(-50%); z-index: 60; white-space: nowrap; opacity: 0;
  background: rgba(8,30,22,.9); border: 4px solid var(--grn); border-radius: 18px; padding: 6px 28px 10px;
  font-weight: 800; font-size: 38px; color: #fff; box-shadow: 0 8px 24px rgba(0,0,0,.5); }
#credit { position: absolute; right: 50px; top: 1250px; font-family: "Montserrat"; font-weight: 700; font-size: 26px; color: rgba(220,232,255,.75); }
.row { position: absolute; left: 90px; width: 900px; height: 110px; opacity: 0; }
.rl { height: 30px; text-align: center; font-family: "Montserrat"; font-weight: 800; font-size: 24px; letter-spacing: 3px; color: #b9c7dd; }
.rbox { margin-top: 4px; height: 74px; border-radius: 16px; border: 4px solid var(--grn); background: rgba(8,26,40,.85);
  text-align: center; font-weight: 800; font-size: 48px; line-height: 64px; color: var(--grn); }
.rbox .rm { font-size: 30px; margin-right: 6px; color: #fff; }
#caps { position: absolute; left: 0; top: 1680px; width: 1080px; height: 96px; }
.cap { position: absolute; left: 50%; top: 0; transform: translateX(-50%); white-space: nowrap; opacity: 0;
  background: rgba(6,12,24,.9); border-radius: 18px; padding: 8px 34px 12px; font-weight: 800; font-size: 52px; color: #fff; }
.cap .hi { color: var(--yel); font-style: italic; }
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    build(ap.parse_args().video)
