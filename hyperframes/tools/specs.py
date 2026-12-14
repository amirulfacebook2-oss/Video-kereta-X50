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
    if cfg.get("fit") == "contain":
        # whole car visible, no crop: media fitted inside the card, empty sides filled with a dark blurred copy
        from PIL import ImageEnhance, ImageFilter
        for p in {p for s in cfg["scenes"] for p in s["photos"]}:
            src = ROOT / "photos" / cfg["src"] / p
            if p.endswith(".mp4"):
                fc = (f"[0:v]crop=iw:min(ih\\,iw*4/3):0:(ih-min(ih\\,iw*4/3))*0.55,split[a][b];[a]scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=increase,crop={CARD_W}:{CARD_H},"
                      f"boxblur=30:3,eq=brightness=-0.28:saturation=0.7[bg];[b]scale={CARD_W}:{CARD_H}:force_original_aspect_ratio=decrease[fg];"
                      f"[bg][fg]overlay=(W-w)/2:(H-h)/2,format=yuv420p")
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-an", "-filter_complex", fc,
                                "-c:v", "libx264", "-crf", "17", str(out / p)], check=True)
                continue
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            bg = ImageOps.fit(im, (CARD_W, CARD_H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(40))
            bg = ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(0.7)).enhance(0.55)
            fg = ImageOps.contain(im, (CARD_W, CARD_H), Image.LANCZOS)
            bg.paste(fg, ((CARD_W - fg.width) // 2, (CARD_H - fg.height) // 2))
            bg.save(out / p, quality=90)
        return
    for p in {p for s in cfg["scenes"] for p in s["photos"]}:
        if p.endswith(".mp4"):
            import shutil
            shutil.copy(ROOT / "photos" / cfg["src"] / p, out / p)
            continue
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
    global CARD_H, CARD_W, H_
    cfg = json.loads((HF / "videos" / f"{name}.json").read_text())
    CARD_H = cfg.get("card_h", 960)
    CARD_W = cfg.get("card_w", 1000)
    H_ = cfg.get("height", 1920)
    feed = cfg.get("layout") == "feed"
    CT = cfg.get("card_top", 280)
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
        tagn, extra = ("video", ' muted playsinline') if p.endswith(".mp4") else ("img", ' alt=""')
        imgs.append(f'<{tagn} id="ph{k}" class="ph clip" src="assets/photos/{name}/{p}"{extra} data-start="{t0:.3f}" '
                    f'data-duration="{t1 - t0:.3f}" data-track-index="{10 + k % 2}" data-layout-allow-overflow style="z-index:{k + 1}">'
                    + ('</video>' if tagn == "video" else ''))
        z0, z1 = ((1.0, 1.0) if cfg.get("fit") == "contain" else (1.0, 1.08) if k % 2 == 0 else (1.08, 1.0))
        js.append(f'tl.fromTo("#ph{k}",{{scale:{z0}}},{{scale:{z1},duration:{t1 - t0:.3f},ease:"none"}},{t0:.3f});')
        if k:
            if cfg.get("theme") == "minimal":
                js.append(f'tl.fromTo("#ph{k}",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power1.out",immediateRender:false}},{t0:.3f});')
            else:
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
        if s.get("pill") and cfg.get("pill_in_header", False):
            heads.append((s["start"], f'<div id="hp{s["i"]}" class="hpill">{esc(s["pill"])}</div>', f'#hp{s["i"]}'))
    js += ['tl.fromTo("#card",{y:60,opacity:0},{y:0,opacity:1,duration:0.6,ease:"power3.out"},0.05);',
           ('tl.fromTo("#hd",{y:-20,opacity:0},{y:0,opacity:1,duration:0.5,ease:"power3.out"},0.1);' if feed else 'tl.fromTo("#brand",{x:-40,opacity:0},{x:0,opacity:1,duration:0.5,ease:"power3.out"},0.1);'),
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
    if cfg.get("info_mode") == "single":
        # one big info at a time under the card, swapped on its voice cue
        items = []
        for row in cfg["rows"]:
            s = scenes[row["scene"]]
            items.append((cue(s, row["cue"], s["start"] + 0.4) - 0.05, row))
        items.sort(key=lambda x: x[0])
        for r, (t0, row) in enumerate(items):
            t1 = items[r + 1][0] - 0.1 if r + 1 < len(items) else None
            num = row.get("count")
            val = row["value"]
            size = row.get("size", 150 if len(val) <= 9 else 112)
            inner = (f'<span class="rm">RM</span><span id="rv{r}">{num:,}</span>' if num else esc(val))
            rows.append(f'<div id="info{r}" class="info"><div class="il">{esc(row["label"])}</div>'
                        f'<div id="rb{r}" class="iv" style="font-size:{size}px">{inner}</div><div class="ibar"></div></div>')
            js += [f'tl.fromTo("#info{r}",{{opacity:0,y:50,scale:0.92}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"back.out(1.6)",immediateRender:false}},{t0:.3f});',
                   f'tl.fromTo("#info{r} .ibar",{{scaleX:0}},{{scaleX:1,duration:0.45,ease:"power3.out",immediateRender:false}},{t0 + 0.1:.3f});',
                   f'tl.fromTo("#rb{r}",{{textShadow:"0 0 0px rgba(226,35,45,0)"}},{{textShadow:"0 0 40px rgba(226,35,45,.95)",duration:0.3,yoyo:true,repeat:1,immediateRender:false}},{t0 + 0.25:.3f});']
            if t1 is not None:
                js.append(f'tl.to("#info{r}",{{opacity:0,y:-40,duration:0.22,ease:"power2.in"}},{t1 - 0.22:.3f});')
            if num:
                js.append(f'(()=>{{const el=document.getElementById("rv{r}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{num},duration:0.8,ease:"power2.out",immediateRender:false,onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t0:.3f});}})();')
            A.place(fx, A.impact(False), t0, 0.35)
    if cfg.get("info_mode") == "ref":
        # like the reference: two price columns, a highlight chip, then small labelled spec pills that build up
        y0 = CT + CARD_H + 44
        CX, CW = CARD_W + 40 + 34, 1040 - (CARD_W + 40 + 34)   # feed: info column right of the card
        fy = CT + 6   # feed: running top of the info column
        def at(item):
            s = scenes[item["scene"]]
            return cue(s, item["cue"], s["start"] + 0.4) - 0.05 + item.get("delay", 0)
        for r, pr in enumerate(cfg["prices"]):
            t0 = at(pr)
            num = pr["count"]
            pos = f"top:{fy}px;left:{CX}px;width:{CW}px" if feed else f"top:{y0}px;left:{40 + r * 500}px"
            if feed:
                fy += 128
            rows.append(f'<div id="pr{r}" class="prc {"r" if r else ""}" style="{pos}">'
                        f'<div class="pl">{esc(pr["label"])}</div><div class="pv"><span class="rm">RM</span><span id="pv{r}">{num:,}</span></div></div>')
            if cfg.get("prices_static"):
                # always on screen; only a short highlight when the voice says it
                js += [f'tl.fromTo("#pr{r}",{{opacity:0}},{{opacity:1,duration:0.5,ease:"power1.out"}},{0.2 + r * 0.1:.3f});',
                       f'tl.fromTo("#pr{r} .pv",{{scale:1}},{{scale:1.12,duration:0.22,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{t0:.3f});',
                       f'tl.fromTo("#pr{r} .pl",{{color:"rgba(255,255,255,0.55)"}},{{color:"rgba(255,255,255,1)",duration:0.22,yoyo:true,repeat:3,immediateRender:false}},{t0:.3f});']
                A.place(fx, A.impact(False), t0, 0.3)
                continue
            js += [f'tl.fromTo("#pr{r}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.35,ease:"power3.out",immediateRender:false}},{t0:.3f});',
                   f'(()=>{{const el=document.getElementById("pv{r}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{num},duration:0.8,ease:"power2.out",immediateRender:false,onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{t0:.3f});}})();',
                   f'tl.fromTo("#pr{r} .pv",{{scale:1}},{{scale:1.12,duration:0.18,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{t0 + 0.8:.3f});']
            A.place(fx, A.impact(False), t0, 0.35)
        ch = cfg.get("chip")
        if ch:
            t0 = at(ch)
            if feed:
                rows.append(f'<div id="chip" class="fchip" style="top:{fy + 4}px;left:{CX}px;width:{CW}px">{esc(ch["text"]).replace(chr(10), "<br>")}</div>')
                fy += 136
            else:
                rows.append(f'<div id="chip" style="top:{y0 + 150}px">{esc(ch["text"])}</div>')
            js.append(f'tl.fromTo("#chip",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)",immediateRender:false}},{t0:.3f});')
            A.place(fx, A.impact(False), t0, 0.25)
        sp = cfg.get("specs", [])
        for r, it in enumerate(sp):
            row_i, col = divmod(r, 2)
            full = r == len(sp) - 1 and len(sp) % 2 == 1
            left = 40 if full or col == 0 else 560
            wdt = 1000 if full else 480
            top = y0 + 248 + row_i * 128
            if feed:
                left, wdt, top, col = CX, CW, fy, 1
                fy += 118
            t0 = at(it)
            rows.append(f'<div id="sp{r}" class="spi" style="top:{top}px;left:{left}px;width:{wdt}px">'
                        f'<div class="sl">{esc(it["label"])}</div><div class="sv">{esc(it["value"])}</div></div>')
            js.append(f'tl.fromTo("#sp{r}",{{opacity:0,x:{-40 if col == 0 else 40}}},{{opacity:1,x:0,duration:0.35,ease:"power3.out",immediateRender:false}},{t0:.3f});')
            if cfg.get("theme") != "minimal": js.append(f'tl.fromTo("#sp{r} .sv",{{borderColor:"#e2232d",boxShadow:"0 0 30px rgba(226,35,45,.9)"}},{{borderColor:"rgba(255,255,255,.85)",boxShadow:"0 0 0px rgba(226,35,45,0)",duration:0.9,immediateRender:false}},{t0 + 0.2:.3f});')
            A.place(fx, A.hat(True), t0, 0.15)
    for r, row in enumerate([] if cfg.get("info_mode") in ("single", "ref") else cfg["rows"]):
        s = scenes[row["scene"]]
        t0 = cue(s, row["cue"], s["start"] + 0.4) - 0.05
        val = row["value"]
        num = row.get("count")
        inner = (f'<span class="rm">RM</span><span id="rv{r}">{num:,}</span>' if num else esc(val))
        rows.append(f'<div id="row{r}" class="row" style="top:{1294 + r * 128}px"><div class="rl">{esc(row["label"])}</div>'
                    f'<div id="rb{r}" class="rbox">{inner}</div></div>')
        js += [f'tl.fromTo("#row{r}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.4,ease:"power3.out",immediateRender:false}},{t0:.3f});',
               f'tl.fromTo("#rb{r}",{{textShadow:"0 0 0px rgba(226,35,45,0)"}},{{textShadow:"0 0 30px rgba(226,35,45,.95)",duration:0.3,yoyo:true,repeat:1,immediateRender:false}},{t0 + 0.2:.3f});']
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
        if s.get("pill") and not cfg.get("pill_in_header", False):
            ov = [[s["pill"], s["words"][0]["display"].strip(".,!?")]] + ov
        for k, (txt, w) in enumerate(ov):
            oid = f"ov{s['i']}_{k}"
            t0 = cue(s, w, s["start"] + 0.5 + k)
            top = (CARD_H - 30 - (len(ov) - k) * 66) if feed else (CARD_H - 34 - (len(ov) - k) * 78) if cfg.get("theme") == "minimal" else (CARD_H // 2 - 46 - (len(ov) - 1) * 54 + k * 108)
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
    if cfg.get("theme") != "minimal":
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
    <style>{CSS.replace("height: 1920px", f"height: {H_}px")}
#card {{ height: {CARD_H}px; width: {CARD_W}px; top: {CT}px; }} .ph {{ height: {int(CARD_H * 1.12)}px; top: {-int(CARD_H * 0.06)}px; }}
#credit {{ top: {CT + CARD_H + 8}px; }}
{MINIMAL if cfg.get("theme") == "minimal" else ""}
{FEED.replace("{H}", str(H_)).replace("{CREDIT_R}", str(1080 - 40 - CARD_W)) if feed else ""}
{cfg.get("css", "")}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="{W}" data-height="{H_}" data-fps="{FPS}">
      <div id="bgl" class="clip" data-start="0" data-duration="{total:.3f}" data-track-index="1" style="z-index:1"><div id="grid"></div><div id="vig"></div></div>
      <div id="ui" data-layout-allow-safe-zone style="z-index:10">
        <div id="corner" data-layout-ignore><i class="c1"></i><i class="c2"></i><i class="c3"></i><i class="c4"></i></div>
        {f'<div id="hd" class="fhd"><div class="fb">{esc(b)}</div><div class="fa">{esc(a)}</div></div>' if feed else f'<div id="brand"><span class="bn">KL AUTO SB</span><span class="bt">{esc(cfg["meta"].upper())}</span></div><div id="hd"><div id="ttl"><span class="a">{esc(a)}</span><span class="vs">·</span><span class="b">{esc(b)}</span></div>{"".join(h for _, h, _ in heads)}</div>'}
        <div id="card"><div id="photos">{''.join(imgs)}</div><div class="tag">{''.join(tags)}</div>{''.join(tagsov)}</div>
        <div id="credit">{esc(cfg.get('credit', ''))}</div>
        {''.join(rows)}
        <div id="caps" class="{"capbox" if cfg.get("cap_style") == "box" else ""}" style="top:{cfg.get("caps_top", 1722)}px">{''.join(caps)}</div>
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
:root { --navy: #07080b; --line: rgba(255,255,255,.07); --yel: #ff2a2a; --grn: #e2232d; --red: #ff2a2a; }
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1920px; overflow: hidden; background: var(--navy); }
#root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: var(--navy); font-family: "Poppins"; color: #fff; }
#bgl { position: absolute; inset: 0; }
#grid { position: absolute; inset: 0;
  background-image: linear-gradient(var(--line) 2px, transparent 2px), linear-gradient(90deg, var(--line) 2px, transparent 2px),
                    linear-gradient(rgba(255,255,255,.03) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.03) 1px, transparent 1px);
  background-size: 120px 120px, 120px 120px, 30px 30px, 30px 30px; }
#vig { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 40%, rgba(226,35,45,.16) 0%, rgba(0,0,0,0) 45%, rgba(0,0,0,.8) 100%); }
#ui { position: absolute; inset: 0; }
#corner i { position: absolute; width: 56px; height: 56px; border-color: #e2232d; border-style: solid; border-width: 0; }
#corner .c1 { left: 24px; top: 36px; border-left-width: 4px; border-top-width: 4px; }
#corner .c2 { right: 24px; top: 36px; border-right-width: 4px; border-top-width: 4px; }
#corner .c3 { left: 24px; top: 1840px; border-left-width: 4px; border-bottom-width: 4px; }
#corner .c4 { right: 24px; top: 1840px; border-right-width: 4px; border-bottom-width: 4px; }
#brand { position: absolute; left: 60px; top: 62px; width: 960px; height: 76px; }
#brand .bn { position: absolute; left: 0; top: 0; font-weight: 800; font-style: italic; font-size: 60px; line-height: 1.2; letter-spacing: 1px;
  color: #fff;
  filter: drop-shadow(0 3px 0 rgba(0,0,0,.5)); }
#brand .bt { position: absolute; right: 0; top: 18px; font-family: "Montserrat"; font-weight: 800; font-size: 32px; letter-spacing: 1px; color: #fff; }
#hd { position: absolute; left: 0; top: 160px; width: 1080px; height: 110px; }
#ttl { position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; gap: 16px; }
#ttl .a { white-space: nowrap; font-weight: 800; font-size: 54px; color: #fff; }
#ttl .vs { font-weight: 800; font-size: 54px; color: var(--red); }
#ttl .b { white-space: nowrap; font-weight: 800; font-size: 54px; color: var(--red); }
.hpill { position: absolute; left: 50%; top: 8px; transform: translateX(-50%); white-space: nowrap; opacity: 0;
  border: none; background: #e2232d; color: #fff; border-radius: 16px; box-shadow: 0 8px 30px rgba(226,35,45,.45);
  padding: 4px 44px 10px; font-weight: 800; font-size: 62px; letter-spacing: 1px; }
#card { position: absolute; left: 40px; top: 280px; width: 1000px; height: 960px; border-radius: 28px; overflow: hidden;
  border: 4px solid rgba(255,255,255,.9); box-shadow: 0 18px 50px rgba(0,0,0,.7); background: #000; }
#photos { position: absolute; inset: 0; }
.ph { position: absolute; left: -60px; top: -58px; width: 1120px; height: 1075px; object-fit: cover; }
.tag { position: absolute; left: 24px; top: 22px; z-index: 50; }
.tagt { position: absolute; left: 0; top: 0; white-space: nowrap; opacity: 0; background: #e2232d; border: 3px solid #fff;
  border-radius: 14px; padding: 4px 20px 6px; font-family: "Montserrat"; font-weight: 800; font-size: 32px; letter-spacing: 1px; }
.ovp { position: absolute; left: 50%; transform: translateX(-50%); z-index: 60; white-space: nowrap; opacity: 0;
  background: rgba(0,0,0,.82); border: 4px solid #e2232d; border-radius: 18px; padding: 6px 30px 10px;
  font-weight: 800; font-size: 48px; color: #fff; box-shadow: 0 8px 24px rgba(0,0,0,.5); }
#credit { position: absolute; right: 50px; top: 1248px; font-family: "Montserrat"; font-weight: 700; font-size: 28px; color: rgba(255,255,255,.7); }
.row { position: absolute; left: 60px; width: 960px; height: 120px; opacity: 0; display: flex; align-items: center; justify-content: space-between;
  padding: 0 18px; border-bottom: 2px solid rgba(255,255,255,.2); }
.rl { font-family: "Montserrat"; font-weight: 800; font-size: 38px; letter-spacing: 4px; color: rgba(255,255,255,.75); }
.rbox { font-weight: 800; font-size: 76px; line-height: 1; color: #fff; white-space: nowrap;
  text-shadow: 0 4px 16px rgba(0,0,0,.8); }
.rbox .rm { font-size: 42px; margin-right: 8px; color: #fff; }
.info { position: absolute; left: 40px; top: 1350px; width: 1000px; height: 330px; opacity: 0; text-align: center; }
.il { font-family: "Montserrat"; font-weight: 800; font-size: 46px; letter-spacing: 10px; color: rgba(255,255,255,.78); padding-left: 10px; }
.iv { font-weight: 800; line-height: 1.05; color: #fff; white-space: nowrap; margin-top: 6px; text-shadow: 0 6px 20px rgba(0,0,0,.8); }
.iv .rm { font-size: .45em; margin-right: 12px; vertical-align: .55em; }
.ibar { width: 360px; height: 10px; margin: 18px auto 0; background: #e2232d; border-radius: 5px; transform-origin: 50% 50%; }
.prc { position: absolute; width: 500px; opacity: 0; text-align: center; }
.pl { font-family: "Montserrat"; font-weight: 800; font-size: 32px; letter-spacing: 4px; color: rgba(255,255,255,.75); }
.pv { font-weight: 800; font-size: 92px; line-height: 1.1; color: #fff; white-space: nowrap; text-shadow: 0 6px 18px rgba(0,0,0,.8); }
.pv .rm { font-size: 44px; margin-right: 8px; vertical-align: .5em; }
.prc.r .pv { color: #ff2d38; }
#chip { position: absolute; left: 50%; transform: translateX(-50%); opacity: 0; white-space: nowrap; border: 4px solid #e2232d;
  border-radius: 14px; background: rgba(226,35,45,.14); padding: 4px 30px 8px; font-weight: 800; font-size: 46px; color: #fff; letter-spacing: 1px; }
.spi { position: absolute; opacity: 0; text-align: center; }
.sl { font-family: "Montserrat"; font-weight: 800; font-size: 26px; letter-spacing: 4px; color: rgba(255,255,255,.65); margin-bottom: 6px; }
.sv { border: 3px solid rgba(255,255,255,.85); border-radius: 14px; background: rgba(255,255,255,.06); padding: 6px 10px 10px;
  font-weight: 800; font-size: 44px; color: #fff; white-space: nowrap; }
.capbox .cap { background: rgba(10,10,14,.92); border: 4px solid #e2232d; color: #fff; font-size: 56px; }
.capbox .cap .hi { color: #ff3b45; }
#caps { position: absolute; left: 0; top: 1722px; width: 1080px; height: 110px; }
.cap { position: absolute; left: 50%; top: 0; transform: translateX(-50%); white-space: nowrap; opacity: 0;
  background: rgba(255,255,255,.96); border-radius: 18px; padding: 6px 34px 12px; font-weight: 800; font-size: 62px; color: #0b0b0b; }
.cap .hi { color: #e2232d; font-style: italic; }
"""

MINIMAL = """
#grid, #vig, #corner { display: none; }
#root, html, body { background: #0b0c0f; }
#bgl { background: linear-gradient(180deg, #121318 0%, #0b0c0f 60%); }
#brand .bn { font-style: normal; font-size: 44px; letter-spacing: 6px; font-weight: 700; filter: none; top: 10px; }
#brand .bt { font-weight: 600; font-size: 26px; letter-spacing: 3px; color: rgba(255,255,255,.6); top: 22px; }
#ttl .a, #ttl .b { font-weight: 700; font-size: 50px; color: #fff; }
#ttl .b { color: rgba(255,255,255,.72); font-weight: 600; letter-spacing: 2px; }
#ttl .vs { color: rgba(255,255,255,.35); font-size: 44px; }
#card { border: 2px solid rgba(255,255,255,.18); border-radius: 22px; box-shadow: 0 20px 50px rgba(0,0,0,.6); }
.ph { left: 0 !important; top: 0 !important; width: 100% !important; height: 100% !important; object-fit: fill; }
.tagt { background: rgba(0,0,0,.55); border: 1px solid rgba(255,255,255,.3); border-radius: 10px; font-weight: 700; font-size: 26px; letter-spacing: 3px; padding: 4px 16px 6px; }
.ovp { background: rgba(10,10,12,.72); border: 1px solid rgba(255,255,255,.28); border-radius: 12px; font-weight: 700; font-size: 38px;
  letter-spacing: 1px; padding: 6px 26px 9px; box-shadow: none; }
#credit { color: rgba(255,255,255,.4); font-weight: 600; font-size: 24px; letter-spacing: 2px; }
.pl { font-weight: 600; font-size: 28px; letter-spacing: 5px; color: rgba(255,255,255,.55); }
.pv { font-weight: 700; font-size: 86px; text-shadow: none; }
.prc.r .pv { color: #fff; }
.pv .rm { font-size: 38px; color: rgba(255,255,255,.6); font-weight: 600; }
#chip { border: 1px solid rgba(255,255,255,.35); background: rgba(255,255,255,.05); border-radius: 12px; font-weight: 600; font-size: 40px; letter-spacing: 2px; }
.sl { font-weight: 600; font-size: 24px; letter-spacing: 4px; color: rgba(255,255,255,.5); }
.sv { border: 1px solid rgba(255,255,255,.25); background: rgba(255,255,255,.04); font-weight: 600; font-size: 40px; }
.capbox .cap { background: rgba(0,0,0,.72); border: none; border-radius: 14px; color: #fff; font-weight: 600; font-size: 50px; padding: 8px 30px 12px; }
.capbox .cap .hi { color: #fff; font-style: normal; }
"""

FEED = """
#hd.fhd { top: 40px; height: 170px; text-align: center; }
.fhd .fb { font-family: "Montserrat"; font-weight: 700; font-size: 40px; letter-spacing: 14px; padding-left: 14px; color: rgba(255,255,255,.62); line-height: 1.2; }
.fhd .fa { font-weight: 700; font-size: 84px; line-height: 1.15; color: #fff; white-space: nowrap; letter-spacing: 1px; }
#credit { left: 44px; right: auto; font-size: 22px; color: rgba(255,255,255,.55); }
.prc { text-align: left; }
.pl { font-size: 24px; letter-spacing: 4px; }
.pv { font-size: 70px; }
.pv .rm { font-size: 30px; margin-right: 6px; }
#chip.fchip { transform: none; white-space: normal; text-align: left; font-size: 30px; line-height: 1.3; padding: 12px 18px 14px; letter-spacing: 1px; }
.spi { text-align: left; }
.sl { font-size: 20px; letter-spacing: 3px; margin-bottom: 4px; }
.sv { font-size: 34px; text-align: left; padding: 6px 18px 9px; }
.ovp { font-size: 30px; padding: 5px 20px 8px; }
.tagt { font-size: 22px; }
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    build(ap.parse_args().video)
