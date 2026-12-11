"""Build a KL AUTO SB Proton X50 promo as a HyperFrames project.

    python3 tools/build.py --video NAMA           # photos + voice + music + index.html for videos/NAMA.json
    python3 tools/build.py --video NAMA --html    # only regenerate index.html (keeps audio)

One house style (STYLES["v2"], see GAYA.md): ElevenLabs "Ashraf" voice, hook, ka-ching/pop/ding SFX,
green WhatsApp icon, captions under the car. To make another unit: copy videos/contoh.json.

Then:  ./hf.sh check  ->  ./hf.sh preview  ->  ./hf.sh render -o renders/<name>.mp4
Script (casual Malaysian Malay), prices and phone number live in SCRIPT / CTA below.
Token syntax:  word | DISPLAY|spoken-words | *red | ^silver
"""
import asyncio
import html
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

HF = Path(__file__).resolve().parents[1]
ROOT = HF.parent
sys.path.insert(0, str(ROOT / "src"))
import audio as A  # noqa: E402  (music + sfx synth, reused read-only)

# Brighter, "happening" bed: major-key I-V-vi-IV (Cadd9, G6, Am7, Fmaj7) instead of the minor default.
A.CHORDS = [
    ([60, 64, 67, 69, 74], 36),
    ([59, 62, 67, 69, 71], 31),
    ([57, 60, 64, 67, 72], 33),
    ([57, 60, 64, 65, 69], 29),
]
import edge_tts  # noqa: E402
import tts as _tts  # noqa: E402
from tts import PROXY, norm, parse_tokens, tighten  # noqa: E402

_tts.MAX_GAP, _tts.KEEP_GAP = 0.60, 0.45   # snappier sentence pauses

ASSETS = HF / "assets"
AUD = ASSETS / "audio" / "hitam"
PH = ASSETS / "photos"
ZOOM_SOFT = False
ZOOM_STATIC = False
POSTER = None
HUD = None
INTRO_SFX = True
SHOWROOM = None
MUSIC = None
SOFT_BG = set()
PHOTO_SRC = ROOT / "photos"


def configure(name):
    """Point the build at one video: its photos, audio folder, style and per-scene overrides."""
    global VIDEO, STYLE, AUD, PHOTO_SRC, CUES, FIT_W, SCRIPT, CTA, ZOOM_SOFT, ZOOM_STATIC, POSTER, HUD, INTRO_SFX, SHOWROOM, SOFT_BG, MUSIC
    v = VIDEOS[name] = load_video(name)
    if "script" in v:  # a different car: its own lines, headlines, moves and transitions
        SCRIPT = [dict(sc, photos=sc.get("photos", []), base_move=sc["move"], base_trans=sc.get("trans"),
                       trans=sc.get("trans"), min_beats=sc.get("min_beats", 0)) for sc in v["script"]]
        CTA = dict(CTA, **v.get("cta", {}))
    VIDEO, STYLE, CUES, FIT_W = name, STYLES[v["style"]], v.get("cues"), set(v.get("fit_width", []))
    CTA = dict(CTA, **v.get("cta", {}))
    ZOOM_SOFT = v.get("zoom") == "soft"
    ZOOM_STATIC = v.get("zoom") == "static"
    POSTER = v.get("poster")
    HUD = v.get("hud")
    INTRO_SFX = v.get("intro_sfx", True)
    SHOWROOM = v.get("showroom")
    MUSIC = v.get("music")
    SOFT_BG = set(v.get("soft_bg", []))
    AUD = ASSETS / "audio" / name
    PHOTO_SRC = ROOT / "photos" / v["src"] if v["src"] else ROOT / "photos"
    custom = "script" in v
    for i, sc in enumerate(SCRIPT):
        sc["photos"] = v["photos"][i]
        sc["move"] = sc["base_move"] if custom else STYLE["moves"].get(i, sc["base_move"])
        sc["trans"] = sc["base_trans"] if custom else STYLE["trans"].get(i, sc["base_trans"])

VOICE, RATE, PITCH = "ms-MY-OsmanNeural", "-4%", "-1Hz"   # "Suara B", calmer: slower, lower, no "!"
BPM = 118
BEAT = 60 / BPM
SR = 48000

# --------------------------------------------------------------------- videos & styles
VIDEOS = {}   # every video lives in videos/<name>.json (template: videos/contoh.json)
STYLES = {
    "v2": dict(music="groove", countup=True, bump=True, montage="slide", shade="v2",
               photo_bright=1.07, bg_bright=0.72, captions="bottom",   # brighter look, captions bottom-centre
               sfx_plus=True, wa_green=True,                           # ka-ching / pops / ding; green WhatsApp icon
               trans={5: "leak"},                       # light-leak into the interior
               moves={0: "reveal", 2: "orbit", 4: "track", 6: "drift"}),
}
DEFAULT_STYLE = "v2"   # "Gaya KL AUTO SB" - the saved house style for every new video (see GAYA.md)
VIDEO, STYLE, CUES, FIT_W = None, STYLES["v2"], None, set()


def load_video(name):
    """A video is either built in (VIDEOS) or a JSON file in videos/<name>.json (see videos/contoh.json)."""
    if name in VIDEOS:
        return VIDEOS[name]
    f = HF / "videos" / f"{name}.json"
    if not f.exists():
        raise SystemExit(f"Tiada video '{name}': tambah videos/{name}.json (salin videos/contoh.json)")
    v = json.loads(f.read_text())
    v = {k: val for k, val in v.items() if not k.startswith("_")}
    v.setdefault("style", DEFAULT_STYLE)
    return v

# --------------------------------------------------------------------- script
SCRIPT = [
    dict(  # 1 HOOK
        vo="Ada satu unit ^Proton ^X50|X-fifty ^Executive ^Spec nak dijual secara *sambung *bayar *berdeposit.",
        head=[("SAMBUNG BAYAR", "hero", "pearl"), ("LEASE TO OWN", "label", "silver")],
        photos=["01_hitam_depan34.jpg"], move="push", trans=None, min_beats=0),
    dict(  # 2 MODEL
        vo="^Proton ^X50|X-fifty ^Executive ^Facelift ^2026.|dua-ribu-dua-puluh-enam. Kereta baru, jualan koyak plastik.",
        head=[("PROTON X50", "hero", "silver"), ("EXECUTIVE FACELIFT 2026", "label", "pearl")],
        photos=["02_hitam_depan.jpg"], move="rise", trans="whip-left", min_beats=8),
    dict(  # 3 DEPOSIT
        vo="*Deposit? *RM13,000.|tiga-belas-ribu-ringgit.",
        head=[("DEPOSIT", "label", "silver"), ("RM13,000", "price", "red")],
        photos=["03_hitam_belakang34.jpg"], move="pull", trans="flash", min_beats=6),
    dict(  # 4 BULANAN
        vo="*Bulanan pula, *RM1,300.|seribu-tiga-ratus-ringgit. *Loan *9|sembilan *tahun.",
        head=[("BULANAN", "label", "silver"), ("RM1,300", "price", "red"), ("LOAN 9 TAHUN", "tag", "pearl")],
        photos=["04_hitam_badge.jpg"], move="push", trans="whip-up", min_beats=6),
    dict(  # 5 AGREEMENT
        vo="Yang bestnya,|besnya, ^agreement *terus *dengan *owner. Semua urusan kita bantu sampai selesai.",
        head=[("AGREEMENT", "label", "silver"), ("DIRECT OWNER", "hero", "pearl"), ("PROSES MUDAH & PANTAS", "tag", "pearl")],
        photos=["05_hitam_belakang.jpg"], move="track", trans="zoom", min_beats=8),
    dict(  # 6 INTERIOR MONTAGE
        vo="Tengoklah interior dia. ^Moden, ^selesa, ruang pun ^luas. Memang ngam untuk bawa ^family.",
        head=[("MODERN INTERIOR", "hero-s", "pearl"), ("COMFORTABLE FAMILY SUV", "label", "silver")],
        photos=["06_stereng.jpg", "07_tempat_duduk_depan.jpg", "08_tempat_duduk_belakang.jpg"],
        move="montage", trans="whip-left", min_beats=8),
    dict(  # 7a RECAP
        vo="Berminat dengan kereta?",
        head="recap",
        photos=["03_hitam_belakang34.jpg"], move="recap", trans="dip", min_beats=8),
    dict(  # 7b CONTACT END CARD
        vo="*WhatsApp sekarang. *017-203|kosong-satu-tujuh,-dua-kosong-tiga, *6099.|enam-kosong-sembilan-sembilan. Jangan tunggu lama.",
        head="cta",
        photos=["01_hitam_depan34.jpg"], move="cta", trans="zoom", min_beats=0),
]
for _s in SCRIPT:
    _s["base_move"], _s["base_trans"] = _s["move"], _s["trans"]
CTA = dict(q="NAK VIEW KERETA?", sub="WHATSAPP SEKARANG", phone="017-203 6099",
           title="SAMBUNG BAYAR BERDEPOSIT", meta="Proton X50 Executive Facelift 2026",
           checks=["Deposit RM13,000", "Bulanan RM1,300", "Loan 9 tahun", "Agreement direct owner"])

VO_LEAD = 0.25
TAIL_PAD = 0.45
CTA_HOLD = 2.8


# --------------------------------------------------------------------- voice
async def synth(i, line):
    toks = parse_tokens(line)
    text = " ".join(t["spoken"] for t in toks)
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH, boundary="WordBoundary", proxy=PROXY)
    audio, bounds = bytearray(), []
    async for ch in comm.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            bounds.append(dict(t0=ch["offset"] / 1e7, t1=(ch["offset"] + ch["duration"]) / 1e7, text=ch["text"]))
    mp3 = AUD / f"vo_{i}.mp3"
    mp3.write_bytes(bytes(audio))
    words = [b for b in bounds if norm(b["text"])]
    wi = 0
    for k, t in enumerate(toks):
        target = "".join(norm(w) for w in t["spoken"].split())
        got, acc = [], ""
        while wi < len(words) and len(acc) < len(target):
            acc += norm(words[wi]["text"])
            got.append(words[wi])
            wi += 1
        if not got:
            t0 = toks[k - 1]["t1"] if k else 0.0
            got = [dict(t0=t0, t1=t0 + 0.2)]
        t["t0"], t["t1"] = got[0]["t0"], got[-1]["t1"]
    wav = AUD / f"vo_{i}.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", str(SR), "-ac", "1", str(wav)], check=True)
    mp3.unlink()
    dur = tighten(wav, toks)
    return dict(tokens=toks, duration=dur)


def make_voice_files(src_dir):
    """Use pre-generated per-scene voice files (e.g. ElevenLabs el_<i>.mp3). Word timings are estimated:
    speech regions are found from the audio energy and each token gets a share of the speech time
    proportional to its length, so captions follow the real pauses."""
    AUD.mkdir(parents=True, exist_ok=True)
    res = []
    for i, sc in enumerate(SCRIPT):
        toks = parse_tokens(sc["vo"])
        wav = AUD / f"vo_{i}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_dir / f"el_{i}.mp3"), "-ar", str(SR), "-ac", "1", str(wav)], check=True)
        sr, x = _tts.read_wav(wav)
        hop = int(0.01 * sr)
        rms = np.array([np.sqrt(np.mean(x[k:k + hop] ** 2) + 1e-12) for k in range(0, len(x) - hop, hop)])
        db = 20 * np.log10(rms / (rms.max() + 1e-12))
        on = db > -38
        regions, k = [], 0
        while k < len(on):
            if on[k]:
                j = k
                while j < len(on) and on[j]:
                    j += 1
                regions.append([k * 0.01, j * 0.01])
                k = j
            else:
                k += 1
        merged = []
        for r in regions:  # bridge gaps shorter than 0.12 s (consonants, breaths)
            if merged and r[0] - merged[-1][1] < 0.12:
                merged[-1][1] = r[1]
            else:
                merged.append(r)
        regions = [r for r in merged if r[1] - r[0] > 0.04]
        t_start, t_end = regions[0][0], regions[-1][1]
        lead = max(0.0, t_start - 0.05)
        y = x[int(lead * sr):int(min(len(x) / sr, t_end + 0.2) * sr)]
        _tts.write_wav(wav, sr, y)
        speech = sum(r[1] - r[0] for r in regions)
        w = [len(t["spoken"].replace(" ", "")) + 1.5 for t in toks]
        tot, acc = sum(w), 0.0

        def to_time(u):  # position along concatenated speech -> real time
            for r in regions:
                d = r[1] - r[0]
                if u <= d:
                    return r[0] + u
                u -= d
            return regions[-1][1]
        for t, wt in zip(toks, w):
            t["t0"] = round(to_time(acc / tot * speech) - lead, 3)
            acc += wt
            t["t1"] = round(to_time(acc / tot * speech) - lead, 3)
        res.append(dict(tokens=toks, duration=len(y) / sr))
    (AUD / "vo_timings.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


def make_voice():
    AUD.mkdir(parents=True, exist_ok=True)

    async def run():
        return [await synth(i, s["vo"]) for i, s in enumerate(SCRIPT)]
    res = asyncio.run(run())
    (AUD / "vo_timings.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


# --------------------------------------------------------------------- timeline
def timeline(vo):
    t, scenes = 0.0, []
    for i, (cfg, v) in enumerate(zip(SCRIPT, vo)):
        last = i == len(SCRIPT) - 1
        need = VO_LEAD + v["duration"] + (CTA_HOLD if last else TAIL_PAD)
        beats = max(cfg["min_beats"] if (i in (0, len(SCRIPT) - 1) or cfg["head"] in ("recap", "specs", "process", "journey", "agreement", "versus", "stats", "bill", "problems", "service", "option", "trust")) else 0, math.ceil(need / (BEAT / 2)) / 2)  # half-beat grid
        words = [dict(w, t0=round(w["t0"] + t + VO_LEAD, 3), t1=round(w["t1"] + t + VO_LEAD, 3)) for w in v["tokens"]]
        scenes.append(dict(i=i, start=round(t, 3), end=round(t + beats * BEAT, 3), beats=beats,
                           vo_start=t + VO_LEAD, words=words, cfg=cfg))
        t += beats * BEAT
    return scenes, round(t, 3)


# --------------------------------------------------------------------- audio stems
def make_audio(scenes, total):
    n = int(total * SR)
    vo = np.zeros(n)
    for s in scenes:
        raw = AUD / f"vo_{s['i']}.raw"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", str(AUD / f"vo_{s['i']}.wav"), "-af",
            "highpass=f=85,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
            "acompressor=threshold=-20dB:ratio=3:attack=4:release=90:makeup=3,alimiter=limit=0.93",
            "-ar", str(SR), "-ac", "1", "-f", "f32le", str(raw)], check=True)
        A.place(vo, np.fromfile(raw, dtype=np.float32).astype(np.float64), s["vo_start"])
        raw.unlink()
    # audio.py expects cfg["head"] on scenes; give it our scenes as-is
    if MUSIC == "cinema":
        import music as M
        mus = M.cinema(total, scenes, BEAT)
    elif MUSIC == "night":
        import music as M
        mus = M.night(total, scenes, BEAT)
    elif STYLE["music"] == "groove":
        import music as M
        mus = M.groove(total, scenes, BEAT)
    else:
        mus, _ = A.music(total, scenes)
    fx = sfx_bed(total, scenes)
    if not INTRO_SFX:  # no opening hit/sting: clear the hook's first moments of the effects bed
        fx[: int(1.5 * SR)] = 0
    if STYLE.get("sfx_plus"):
        fx = fx + extra_sfx(total, scenes)
    from scipy.signal import lfilter
    rel = np.exp(-1 / (0.35 * SR))
    env = lfilter([1 - rel], [1, -rel], np.abs(vo))
    env = np.minimum(1, env / (np.percentile(env, 95) + 1e-9))
    duck = 1 - 0.5 * env
    mus = mus / (np.abs(mus).max() + 1e-9) * 0.34 * duck
    fx = fx * 0.55
    fade = int(0.6 * SR)
    mus[:, -fade:] *= np.linspace(1, 0, fade)
    # one gain for all stems so their sum lands at -14 LUFS
    mix = np.stack([mus[0] + fx + vo, mus[1] + fx + vo]).T.astype(np.float32)
    mix.tofile(AUD / "_mix.raw")
    out = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(AUD / "_mix.raw"),
                          "-af", "loudnorm=I=-14:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    (AUD / "_mix.raw").unlink()
    meas = json.loads(out[out.rindex("{"):])
    g = 10 ** ((-14 - float(meas["input_i"])) / 20)

    def soft_limit(x, ceil, knee=0.75):
        """Transparent below knee*ceil; peaks above are rounded off smoothly up to ceil."""
        k = knee * ceil
        ax = np.abs(x)
        over = ax > k
        y = x.copy()
        y[over] = np.sign(x[over]) * (k + (ceil - k) * np.tanh((ax[over] - k) / (ceil - k)))
        return y
    ceilings = {"music": 0.3, "sfx": 0.4, "vo": 0.56}   # sums stay under ~-1 dBFS together
    for name, data in (("music", mus.T), ("sfx", np.stack([fx, fx]).T), ("vo", np.stack([vo, vo]).T)):
        p = AUD / f"{name}.raw"
        soft_limit(data * g, ceilings[name]).astype(np.float32).tofile(p)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(p),
                        "-c:a", "pcm_s16le", str(AUD / f"{name}.wav")], check=True)
        p.unlink()
    print(f"audio stems: gain {20 * math.log10(g):+.1f} dB, mix in {float(meas['input_i']):.1f} LUFS")


# --------------------------------------------------------------------- extra sound design (style v2)
def _env(n, a, d):
    t = np.arange(n) / SR
    return (1 - np.exp(-t / a)) * np.exp(-t / d)


def sfx_ching():
    """Cash-register style 'ka-ching' for prices: short click then two bright bell partials."""
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    click = A.hp(np.random.default_rng(3).standard_normal(n), 3000) * np.exp(-t / 0.006) * 0.4
    bell = np.zeros(n)
    for f0, dl, g in ((2093, 0.06, 0.5), (2637, 0.11, 0.45), (3136, 0.11, 0.3)):
        k = int(dl * SR)
        tt = t[: n - k]
        bell[k:] += g * np.sin(2 * np.pi * f0 * tt) * np.exp(-tt / 0.28) * (1 + 0.3 * np.sin(2 * np.pi * 6 * tt))
    return A.reverb(click + bell, 1.2, 0.25) * 0.55


def sfx_pop(pitch=1.0):
    """Bubbly UI pop for checklist ticks."""
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    f = (900 + 1600 * np.exp(-t / 0.02)) * pitch
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.035) * 0.45


def sfx_ding():
    """Message-notification ding for the WhatsApp number."""
    n = int(1.0 * SR)
    t = np.arange(n) / SR
    s = 0.6 * np.sin(2 * np.pi * 1568 * t) + 0.35 * np.sin(2 * np.pi * 2349 * t) * (t > 0.09)
    return A.reverb(s * _env(n, 0.003, 0.25), 1.0, 0.2) * 0.5


def sfx_sweep(length=0.5):
    """Airy shimmer swoosh used under the end-card glint."""
    n = int(length * SR)
    t = np.linspace(0, 1, n)
    s = A.hp(np.random.default_rng(5).standard_normal(n), 6000) * np.sin(np.pi * t) ** 2
    return s / (np.abs(s).max() + 1e-9) * 0.25


def sfx_intro():
    """Opening sting: engine-rev sweep + deep hit + camera shutter + sparkle tail."""
    n = int(1.6 * SR)
    t = np.arange(n) / SR
    f = 55 + 140 * (1 - np.exp(-t / 0.35))                       # rev 55 -> 195 Hz
    ph = 2 * np.pi * np.cumsum(f) / SR
    rev = (np.tanh(2.2 * (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3.1 * ph))) *
           np.minimum(1, t / 0.03) * np.exp(-t / 0.55) * 0.45)
    rev = A.lp(rev, 1800)
    hit = np.zeros(n)
    imp = A.impact(True)[:n]
    hit[: len(imp)] = imp * 0.9
    shutter = np.zeros(n)
    for d in (0.0, 0.07):
        k = int(d * SR)
        m = int(0.03 * SR)
        shutter[k:k + m] += A.hp(np.random.default_rng(9).standard_normal(m), 2500) * np.exp(-np.arange(m) / SR / 0.006) * 0.35
    sparkle = np.zeros(n)
    for j, fr in enumerate((2637, 3136, 3951, 4699)):
        k = int((0.15 + 0.07 * j) * SR)
        tt = np.arange(n - k) / SR
        sparkle[k:] += 0.12 * np.sin(2 * np.pi * fr * tt) * np.exp(-tt / 0.35)
    return A.reverb(rev + hit + shutter + sparkle, 1.6, 0.25)


def sfx_bed(total, scenes):
    """Same as src/audio.py sfx(), but finds the phone number from CTA["phone"] (any number, not only 017)."""
    n = int(total * SR) + SR * 3
    out = np.zeros(n)
    if INTRO_SFX:
        A.place(out, A.impact(True), 0.0, 0.8)
    for s in scenes[1:]:
        A.place(out, A.whoosh(0.6, up=s["i"] % 2 == 1), s["start"] - 0.38, 0.55)
    for s in scenes:
        if s["cfg"]["head"] and s["cfg"]["head"] != "cta" and s["i"] in (2, 3, 4):
            A.place(out, A.impact(False), s["start"] + BEAT, 0.5)
    last = scenes[-1]
    A.place(out, A.riser(2 * BEAT), last["start"] - 2 * BEAT, 0.45)
    A.place(out, A.impact(True), last["start"], 0.7)
    p1 = CTA["phone"].split()[0]
    ph = [w for w in last["words"] if w["display"].rstrip(".,") == p1]
    if ph:
        A.place(out, A.impact(False), ph[0]["t0"], 0.45)
    return out[: int(total * SR)]


def extra_sfx(total, scenes):
    out = np.zeros(int(total * SR) + 3 * SR)
    if INTRO_SFX:
        A.place(out, np.tanh(1.6 * sfx_intro()) * 0.38, 0.0)                # opening sting (soft-clipped so it does not limit the mix)
    for s in scenes:
        cfg, b = s["cfg"], s["start"]
        if isinstance(cfg["head"], list):
            for j, h in enumerate(cfg["head"]):
                if h[1] == "price":  # count-up lands -> ka-ching
                    A.place(out, sfx_ching(), b + 0.15 + BEAT + 0.85, 0.9)
                if h[1] == "tag" and s["i"] > 0:
                    A.place(out, sfx_pop(1.3), b + 0.15 + 0.14 * j + 0.2 + (BEAT + 0.2 if any(x[1] == "price" for x in cfg["head"]) else 0), 0.6)
        if cfg["head"] in ("recap", "specs"):
            rows = cfg.get("checks", CTA["checks"])
            step = min(0.42, (s["end"] - b - 1.6) / max(1, len(rows)))
            for k in range(len(rows)):
                A.place(out, sfx_pop(1 + 0.08 * k), b + 0.8 + step * k + 0.12, 0.7)
        if cfg["head"] == "journey":
            ts = step_times(s, cfg)
            for t in ts:
                A.place(out, sfx_pop(1.0), t, 0.7)
            if len(ts) == 4:  # document check: a tick per card
                g = max(0.18, min(0.45, (ts[1] - ts[0] - 0.75) / 3.2))
                for k in range(3):
                    A.place(out, sfx_pop(1.2 + 0.1 * k), ts[0] + 0.05 + g * (k + 0.8), 0.55)
            ts = ts[-3:]
            A.place(out, sfx_ching(), ts[1] + 1.25, 0.8)               # payment success
            A.place(out, A.whoosh(1.0, up=False), ts[2] + 0.2, 0.5)     # car drives home
            A.place(out, sfx_ding(), ts[2] + 1.5, 0.6)
        if cfg.get("color_cars"):
            wd = {w["display"].strip(".,!?").lower(): w["t0"] for w in s["words"]}
            for k, (_, _, c) in enumerate(cfg["color_cars"]):
                if c.lower() in wd:
                    A.place(out, sfx_pop(1.1 + 0.12 * k), wd[c.lower()], 0.7)
        if cfg.get("hook_checks"):
            wd = {w["display"].strip(".,!?").lower(): w["t0"] for w in s["words"]}
            for k, (_, c) in enumerate(cfg["hook_checks"]):
                if c.lower() in wd:
                    A.place(out, sfx_pop(1.1 + 0.1 * k), wd[c.lower()], 0.7)
        if cfg.get("hook_curtain"):  # stamp thud (same cue as the stamp animation)
            cue = cfg.get("stamp", ["", "sahaja"])[1].lower()
            ts = max(1.0, next((w["t0"] for w in s["words"] if w["display"].strip(".,!?").lower() == cue), 1.0))
            if cfg.get("badge"):
                A.place(out, A.whoosh(0.5, up=True), ts - 0.35, 0.4)
                A.place(out, sfx_ching(), ts + 1.1, 0.6)
            elif cfg.get("stamp_fx"):
                A.place(out, A.whoosh(0.35, up=False), ts - 0.3, 0.45)
                A.place(out, A.impact(True), ts + 0.03, 0.85)
            else:
                A.place(out, A.impact(False), ts + 0.2, 0.9)
        if HUD and cfg.get("hud_drop") is not None:  # centre value slam + fly down into its card
            t = b + cfg.get("hud_drop_at", 0.15)
            A.place(out, A.whoosh(0.3, up=False), t - 0.15, 0.4)
            A.place(out, A.impact(False), t + 0.3, 0.75)
            A.place(out, sfx_ching(), t + 0.9, 0.55)
            A.place(out, A.whoosh(0.4, up=False), t + cfg.get("hud_drop_hold", 1.7) - 0.05, 0.35)
            A.place(out, sfx_pop(1.1), t + cfg.get("hud_drop_hold", 1.7) + 0.35, 0.7)
        if cfg["head"] == "bill":
            A.place(out, A.impact(False), word_time(s, cfg.get("alert_cue", "membebankan"), b + 1.6) + 0.2, 0.8)
        if cfg["head"] == "problems":
            for k, t in enumerate(svc_cues(s, cfg, "rows", 2)):
                A.place(out, A.whoosh(0.3, up=True), t - 0.2, 0.35)
        if cfg["head"] in ("service", "option"):
            for k, t in enumerate(svc_cues(s, cfg, "options" if cfg["head"] == "service" else "rows", 1)):
                A.place(out, sfx_pop(1.0 + 0.08 * k), t, 0.6)
        if cfg["head"] == "trust":
            A.place(out, sfx_ching(), word_time(s, cfg.get("years_cue", "lima"), b + 1.2) + 0.9, 0.6)
        if cfg["head"] == "stats":
            for k, t in enumerate(stats_times(s, cfg)):
                A.place(out, A.whoosh(0.3, up=True), t - 0.2, 0.35)
                A.place(out, sfx_pop(1.0 + 0.1 * k), t + 0.25, 0.7)
        if cfg["head"] == "versus":
            lt, rt = versus_times(s, cfg)
            for t in lt:
                A.place(out, sfx_pop(0.8), t, 0.5)
            for k, t in enumerate(rt):
                A.place(out, sfx_pop(1.15 + 0.08 * k), t, 0.7)
            A.place(out, sfx_ching(), rt[-1] + 0.6, 0.8)
        if cfg.get("hook_reel"):
            for k in range(1, len(cfg["hook_reel"]) + 1):
                A.place(out, A.whoosh(0.3, up=k % 2 == 0), k * cfg.get("reel_dur", 0.42) - 0.12, 0.45)
        if cfg["head"] == "agreement":
            A.place(out, sfx_pop(0.9), b + 1.75, 0.7)
            A.place(out, sfx_pop(1.1), b + 2.0, 0.6)
            for k, t in enumerate(step_times(s, cfg)):
                A.place(out, sfx_pop(1.15 + 0.08 * k), t, 0.65)
        if cfg["head"] == "process":
            for t in step_times(s, cfg):
                A.place(out, sfx_pop(1.1), t + 0.12, 0.75)
        if cfg["head"] == "cta2":
            A.place(out, sfx_ching(), b + 0.45 + 0.85, 0.9)
        if cfg["head"] in ("cta", "cta2"):
            w = {x["display"].rstrip(".,"): x["t0"] for x in s["words"]}
            p1, p2 = CTA["phone"].split()
            A.place(out, sfx_ding(), w[p1] - 0.05, 0.8)
            A.place(out, sfx_ding(), w[p2] - 0.05, 0.6)
            A.place(out, sfx_sweep(0.8), w[p2] + 1.2, 0.8)
    return out[: int(total * SR)]


# --------------------------------------------------------------------- photos
_REMBG = None


def soften_background(im):
    """Blur and slightly darken/desaturate everything except the car, using a rembg mask (feathered edge)."""
    global _REMBG
    from rembg import new_session, remove
    _REMBG = _REMBG or new_session("isnet-general-use")
    small = im.copy()
    small.thumbnail((1600, 1600), Image.LANCZOS)
    mask = remove(small, session=_REMBG, only_mask=True, post_process_mask=True).resize(im.size, Image.LANCZOS)
    mask = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3))
    blur = im.filter(ImageFilter.GaussianBlur(max(6, im.width // 220)))
    blur = ImageEnhance.Color(ImageEnhance.Brightness(blur).enhance(0.8)).enhance(0.6)
    return Image.composite(im, blur, mask)


def make_photos():
    PH.mkdir(parents=True, exist_ok=True)
    for name in sorted({p for s in SCRIPT for p in s["photos"]} | {p for s in SCRIPT for p in s.get("hook_reel", []) + s.get("grid", [])}):
        im = ImageOps.exif_transpose(Image.open(PHOTO_SRC / name)).convert("RGB")
        im = ImageEnhance.Contrast(im).enhance(1.05)
        if STYLE["photo_bright"] != 1.0:
            im = ImageEnhance.Brightness(im).enhance(STYLE["photo_bright"])
        if name in SOFT_BG:  # soften the scene behind the car (depth-of-field look); car pixels stay untouched
            im = soften_background(im)
        fg = im.copy()
        fg.thumbnail((2400, 2400), Image.LANCZOS)
        fg.save(PH / name, quality=90)
        sc = max(1080 / im.width, 1920 / im.height) * 1.2
        bg = im.resize((int(im.width * sc / 4), int(im.height * sc / 4)), Image.BILINEAR)
        bg = bg.filter(ImageFilter.GaussianBlur(14))
        bg = ImageEnhance.Color(ImageEnhance.Brightness(bg).enhance(STYLE["bg_bright"])).enhance(0.85)
        bg.resize((int(im.width * sc / 2), int(im.height * sc / 2)), Image.BILINEAR).save(PH / f"bg_{name}", quality=85)


def make_cutouts():
    """Real-car cutouts (background removed, car pixels untouched) for studio / journey scenes."""
    need = set()
    for sc in SCRIPT:
        for k in ("studio", "car_side"):
            if sc.get(k):
                need.add(sc[k])
        for name, _, _ in sc.get("studio_trio", []):
            need.add(name)
        for name, _, _ in sc.get("color_cars", []):
            need.add(name)
        if SHOWROOM:
            for k in ("showroom_car", "hook_curtain"):
                if sc.get(k):
                    need.add(sc[k])
    if not need:
        return
    from rembg import new_session, remove
    sess = None
    for name in sorted(need):
        out = PH / f"cut_{name.rsplit('.', 1)[0]}.png"
        if out.exists():
            continue
        sess = sess or new_session("isnet-general-use")
        im = ImageOps.exif_transpose(Image.open(PHOTO_SRC / name)).convert("RGB")
        im = ImageEnhance.Contrast(im).enhance(1.05)
        cut = remove(im, session=sess, post_process_mask=True)
        cut = cut.crop(cut.getbbox())
        cut.thumbnail((1600, 1600), Image.LANCZOS)
        cut.save(out)


def cut_path(name):
    return f"assets/photos/cut_{name.rsplit('.', 1)[0]}.png"


def is_portrait(name):
    w, h = Image.open(PH / name).size
    return w / h < 0.8


# --------------------------------------------------------------------- html
def esc(s):
    return html.escape(s, quote=True)


def head_html(i, head):
    out = []
    for j, (txt, style, color) in enumerate(head):
        fit = ' style="margin:0 -100px"' if style == "price" and len(txt) >= 8 else ""  # long prices keep full size: widen the line
        out.append(f'<div class="line {style}"{fit}><span id="h{i}_{j}" class="{color}">{esc(txt)}</span></div>')
    return f'<div class="heads">{"".join(out)}</div>'


def chunks(words, max_n=5, max_chars=24):
    """Phrase-based groups: break at sentence ends, at commas once a group has 2+ words,
    or at the size limit, so every caption reads as a tidy phrase (max 2 short lines)."""
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_n or len(" ".join(x["display"] for x in cur + [w])) > max_chars):
            out.append(cur)
            cur = []
        cur.append(w)
        end = w["display"][-1]
        if end in ".!?" or (end == "," and len(cur) >= 2):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    # never leave a lonely single word if it can join the previous phrase
    merged = []
    for g in out:
        if (merged and len(g) == 1 and len(merged[-1]) <= max_n and merged[-1][-1]["display"][-1] not in ".!?"
                and len(" ".join(x["display"] for x in merged[-1] + g)) <= max_chars + 4):
            merged[-1] = merged[-1] + g
        else:
            merged.append(g)
    return merged


PRE = {"whip-left": 0.18, "whip-up": 0.18, "zoom": 0.2, "flash": 0.0, "dip": 0.0, "leak": 0.35, None: 0.0}
POST = {"whip-left": 0.18, "whip-up": 0.18, "zoom": 0.2, "flash": 0.0, "dip": 0.0, "leak": 0.35, None: 0.0}


def showroom_plate(i, cfg, name, inner):
    """Real car (rembg cutout, pixels untouched) standing on the video's showroom backdrop, with shadow and floor reflection."""
    cp = cut_path(name)
    cw, ch = Image.open(HF / cp).size
    w = cfg.get("car_w", 960)
    h = int(w * ch / cw)
    if h > 640:  # tall shots (front/rear on) are scaled down so the car keeps a sensible size
        h = 640
        w = int(h * cw / ch)
    floor = cfg.get("car_floor", 1360)
    inner.append(f'<img id="s{i}bg" class="bg" src="{SHOWROOM}" alt="" />')
    inner.append(f'<div id="s{i}kb" class="kb"><div id="s{i}car" class="scar" style="left:{(1080 - w) // 2}px;width:{w}px;top:{floor - h}px;height:{h * 2}px">'
                 f'<div class="cshadow" style="left:{w * 0.02:.0f}px;width:{w * 0.96:.0f}px;top:{h - 50}px;height:110px"></div>'
                 f'<div class="ccontact" style="left:{w * 0.08:.0f}px;width:{w * 0.84:.0f}px;top:{h - 22}px"></div>'
                 f'<img class="cimg" src="{cp}" style="width:{w}px;height:{h}px" alt="" />'
                 f'<img class="crefl" src="{cp}" style="width:{w}px;top:{h}px;height:{h}px" alt="" /></div></div>'
                 f'<div id="s{i}ssw" class="ssweep"></div>')


CAR_SVG = ('<svg viewBox="0 0 620 220" width="100%" height="100%" aria-hidden="true">'
           '<defs><linearGradient id="cbody" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3f4a"/><stop offset="1" stop-color="#14161c"/></linearGradient></defs>'
           '<ellipse cx="310" cy="188" rx="290" ry="14" fill="rgba(0,0,0,.6)"/>'
           '<path d="M38 150 L38 124 Q44 106 74 100 L176 92 Q222 58 278 50 L392 48 Q444 50 486 84 L552 96 Q580 102 584 122 L584 150 Q560 156 536 156 L118 156 Q70 156 38 150 Z" fill="url(#cbody)" stroke="#f6f5f1" stroke-width="3"/>'
           '<path d="M196 92 Q232 64 280 58 L314 58 L314 92 Z" fill="#0b0d12" stroke="#9aa0a9" stroke-width="2"/>'
           '<path d="M326 58 L388 56 Q426 58 456 88 L326 92 Z" fill="#0b0d12" stroke="#9aa0a9" stroke-width="2"/>'
           '<path d="M60 118 L560 118" stroke="#e2232d" stroke-width="4" stroke-linecap="round"/>'
           '<path d="M552 104 L582 110" stroke="#fff" stroke-width="6" stroke-linecap="round"/>'
           '<path d="M40 112 L62 108" stroke="#e2232d" stroke-width="6" stroke-linecap="round"/>'
           '<g class="whl" style="transform-origin:150px 156px"><circle cx="150" cy="156" r="36" fill="#0b0d12" stroke="#f6f5f1" stroke-width="3"/><circle cx="150" cy="156" r="18" fill="none" stroke="#9aa0a9" stroke-width="3"/><path d="M150 138 L150 174 M132 156 L168 156" stroke="#9aa0a9" stroke-width="3"/></g>'
           '<g class="whl" style="transform-origin:476px 156px"><circle cx="476" cy="156" r="36" fill="#0b0d12" stroke="#f6f5f1" stroke-width="3"/><circle cx="476" cy="156" r="18" fill="none" stroke="#9aa0a9" stroke-width="3"/><path d="M476 138 L476 174 M458 156 L494 156" stroke="#9aa0a9" stroke-width="3"/></g>'
           '</svg>')


def anim_plate(i, s, cfg, inner, J):
    """Photo-free animated backdrop: dark gradient, drifting red light streaks, faint grid, optional line-art car."""
    inner.append(f'<div class="abg"></div><div id="s{i}ag" class="agrid"></div>'
                 f'<div id="s{i}as0" class="astreak"></div><div id="s{i}as1" class="astreak as2"></div><div class="aglow"></div>')
    b, e = s["start"], s["end"]
    J(f'tl.fromTo("#s{i}as0",{{x:-700}},{{x:700,duration:{max(2.0, e - b + 1):.2f},ease:"none"}},{max(0, b - 0.5):.3f});')
    J(f'tl.fromTo("#s{i}as1",{{x:600}},{{x:-600,duration:{max(2.0, e - b + 1):.2f},ease:"none"}},{max(0, b - 0.5):.3f});')
    J(f'tl.fromTo("#s{i}ag",{{y:0}},{{y:-60,duration:{max(2.0, e - b + 1):.2f},ease:"none"}},{max(0, b - 0.5):.3f});')
    ac = cfg.get("anim_car")
    if ac:
        top = ac.get("top", 1120)
        inner.append(f'<div class="aroad" style="top:{top + 200}px"><div id="s{i}rd" class="adash"></div></div>'
                     f'<div id="s{i}car" class="acar" style="top:{top}px">{CAR_SVG}</div>')
        J(f'tl.fromTo("#s{i}car",{{x:900}},{{x:0,duration:1.2,ease:"power3.out"}},{b + ac.get("delay", 0.4):.3f});')
        J(f'tl.fromTo("#s{i}car .whl",{{rotation:0}},{{rotation:720,duration:1.2,ease:"power3.out"}},{b + ac.get("delay", 0.4):.3f});')
        J(f'tl.fromTo("#s{i}rd",{{x:0}},{{x:-480,duration:{max(2.0, e - b):.2f},ease:"none"}},{b:.3f});')
        J(f'tl.fromTo("#s{i}car",{{y:0}},{{y:-5,duration:0.5,ease:"sine.inOut",yoyo:true,repeat:{int(max(2, (e - b - 1.6) / 0.5))}}},{b + ac.get("delay", 0.4) + 1.2:.3f});')


def make_html(scenes, total):
    body, js = [], []
    J = js.append
    for s in scenes:
        i, cfg = s["i"], s["cfg"]
        nxt = scenes[i + 1]["cfg"]["trans"] if i + 1 < len(scenes) else None
        c0 = max(0.0, s["start"] - PRE[cfg["trans"]])
        c1 = min(total, s["end"] + POST[nxt])
        dur = round(c1 - c0, 3)
        s["clip"] = (round(c0, 3), dur)
        inner = []
        if VIDEOS[VIDEO].get("anim_bg") and not cfg.get("photo_bg"):
            anim_plate(i, s, cfg, inner, J)
        elif cfg.get("hook_curtain"):  # hook: dark curtains part to reveal the real (uncropped) photo, then a stamp slams on
            ph = cfg["hook_curtain"]
            if SHOWROOM:
                showroom_plate(i, cfg, ph, inner)
                J(f'tl.fromTo("#s{i}ssw",{{x:-1300}},{{x:1300,duration:1.2,ease:"power1.inOut"}},0.9);')
            else:
                inner.append(f'<img id="s{i}bg" class="bg" src="assets/photos/bg_{ph}" alt="" />')
                pt = f' style="top:{cfg["photo_top"]}px"' if cfg.get("photo_top") else ""
                inner.append(f'<div id="s{i}kb" class="kb"><img class="contain hi"{pt} src="assets/photos/{ph}" alt="" /></div>')
            if cfg.get("hook_reel"):  # fast cuts through other angles before landing on the main photo
                rd = cfg.get("reel_dur", 0.42)
                for k, rp in enumerate(cfg["hook_reel"]):
                    inner.append(f'<div id="s{i}rl{k}" class="reel"><img class="bg" src="assets/photos/bg_{rp}" alt="" />'
                                 f'<img class="contain hi" style="top:{cfg.get("photo_top", 110)}px" src="assets/photos/{rp}" alt="" /></div>')
                    J(f'tl.set("#s{i}rl{k}",{{opacity:{1 if k == 0 else 0}}},0);')
                    if k:
                        J(f'tl.set("#s{i}rl{k}",{{opacity:1}},{k * rd:.3f});')
                    J(f'tl.fromTo("#s{i}rl{k}",{{scale:1.14}},{{scale:1.0,duration:{rd:.2f},ease:"power3.out"}},{k * rd:.3f});')
                    J(f'tl.set("#s{i}rl{k}",{{opacity:0}},{(k + 1) * rd:.3f});')
                inner.append(f'<div id="s{i}rflash" class="sflash"></div>')
                for k in range(1, len(cfg["hook_reel"]) + 1):
                    J(f'tl.set("#s{i}rflash",{{opacity:0.45}},{k * rd:.3f});')
                    J(f'tl.to("#s{i}rflash",{{opacity:0,duration:0.22,ease:"power2.out"}},{k * rd + 0.001:.3f});')
            if cfg.get("curtain", True):
                inner.append(f'<div id="s{i}cl" class="curl"></div><div id="s{i}cr" class="curr"></div><div id="s{i}cln" class="curline"></div>')
            st_txt, st_cue = cfg.get("stamp", ["1 UNIT SAHAJA", "sahaja"])
            if cfg.get("badge"):  # professional info card instead of a rubber stamp
                bl, bv, bsub = cfg["badge"]
                inner.append(f'<div id="s{i}bdg" class="pbadge" style="top:{cfg.get("badge_top", 640)}px"><div id="s{i}bbar" class="pbar"></div>'
                             f'<div id="s{i}blab" class="plab">{esc(bl)}</div><div class="pvalw"><div id="s{i}bval" class="pval">{esc(bv)}</div></div>'
                             f'<div id="s{i}bsub" class="psub">{esc(bsub)}</div><div id="s{i}bgl" class="pglint"></div></div>')
            inner.append(f'<div id="s{i}stamp" class="stamp" data-layout-allow-occlusion style="top:{cfg.get("stamp_top", 700)}px;font-size:{cfg.get("stamp_size", 76)}px{';background:rgba(255,255,255,.94)' if cfg.get("stamp_white") else ''}{';overflow:hidden' if cfg.get("stamp_fx") else ''}">{esc(st_txt)}{f'<span id="s{i}sglint" class="sglint"></span>' if cfg.get("stamp_fx") else ''}</div>')
            if cfg.get("curtain", True):
                J(f'tl.fromTo("#s{i}cln",{{opacity:1,scaleY:1}},{{opacity:0,scaleY:1.2,duration:0.3,ease:"power2.in"}},0.12);')
                J(f'tl.fromTo("#s{i}cl",{{xPercent:0}},{{xPercent:-102,duration:0.8,ease:"power3.inOut"}},0.15);')
                J(f'tl.fromTo("#s{i}cr",{{xPercent:0}},{{xPercent:102,duration:0.8,ease:"power3.inOut"}},0.15);')
            J(f'tl.fromTo("#s{i}kb",{{scale:1.06}},{{scale:1.0,duration:1.2,ease:"power2.out"}},0.15);')
            J(f'tl.to("#s{i}kb",{{scale:1.03,duration:{max(1.0, s["end"] - 1.4):.3f},ease:"sine.inOut"}},1.35);')
            wt = {w["display"].strip(".,!?").lower(): w["t0"] for w in s["words"]}
            ts = max(1.0, wt.get(st_cue.lower(), 1.0))
            J(f'tl.set("#s{i}stamp",{{opacity:0}},0);')
            for q, sub in enumerate(cfg.get("stamp_sub", [])):  # small lines under the stamp, one per cue word
                txt, cue = sub
                sy2 = cfg.get("stamp_top", 700) + int(cfg.get("stamp_size", 76) * cfg.get("stamp_sub_gap", 1.6)) + (70 if cfg.get("stamp_rot", 1) else 10) + q * 92
                sy2 = cfg.get("stamp_sub_top", sy2)
                inner.append(f'<div id="s{i}ss{q}" class="ssub" data-layout-allow-occlusion style="top:{sy2}px">{esc(txt)}</div>')
                tq = max(ts + 0.6, wt.get(cue.lower(), ts + 0.8 + 0.5 * q))
                J(f'tl.fromTo("#s{i}ss{q}",{{opacity:0,y:30,scale:0.9}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"back.out(1.8)"}},{tq:.3f});')
            if cfg.get("badge"):
                bvn = int("".join(c for c in cfg["badge"][1] if c.isdigit()) or 0)
                J(f'tl.set(["#s{i}bdg","#s{i}blab","#s{i}bval","#s{i}bsub"],{{opacity:0}},0);')
                J(f'tl.set("#s{i}bbar",{{scaleX:0}},0);')
                J(f'tl.to("#s{i}bbar",{{scaleX:1,duration:0.45,ease:"power3.inOut"}},{ts - 0.35:.3f});')
                J(f'tl.fromTo("#s{i}bdg",{{opacity:0,clipPath:"inset(0% 50% 0% 50%)"}},{{opacity:1,clipPath:"inset(0% 0% 0% 0%)",duration:0.55,ease:"power3.out"}},{ts - 0.1:.3f});')
                J(f'tl.fromTo("#s{i}blab",{{opacity:0,y:16}},{{opacity:1,y:0,duration:0.5,ease:"power3.out"}},{ts + 0.1:.3f});')
                J(f'tl.fromTo("#s{i}bval",{{opacity:0,yPercent:100}},{{opacity:1,yPercent:0,duration:0.5,ease:"power3.out"}},{ts + 0.2:.3f});')
                J(f'(()=>{{const el=document.getElementById("s{i}bval"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{bvn},duration:0.9,ease:"power2.out",onUpdate:()=>{{el.textContent="RM"+Math.round(o.v).toLocaleString("en-US");}}}},{ts + 0.2:.3f});}})();')
                J(f'tl.fromTo("#s{i}bsub",{{opacity:0,y:12}},{{opacity:1,y:0,duration:0.4,ease:"power2.out"}},{ts + 0.9:.3f});')
                J(f'tl.fromTo("#s{i}bgl",{{x:-500}},{{x:900,duration:0.9,ease:"power2.inOut"}},{ts + 1.2:.3f});')
            elif cfg.get("stamp_fx"):  # cinematic slam: shadow lands first, stamp slams, flash + shockwave + ink burst, settle wobble, glint, pulse
                sy = cfg.get("stamp_top", 700)
                inner.append(f'<div id="s{i}sshd" class="sshadow" style="top:{sy + 10}px"></div>'
                             f'<div id="s{i}sring" class="sring" style="top:{sy + 60}px"></div><div id="s{i}sring2" class="sring" style="top:{sy + 60}px"></div>'
                             + "".join(f'<div id="s{i}sp{k}" class="sdot" style="top:{sy + 55}px"></div>' for k in range(10))
                             + f'<div id="s{i}sflash" class="sflash"></div>')
                J(f'tl.set(["#s{i}sshd","#s{i}sring","#s{i}sring2","#s{i}sflash"' + "".join(f',"#s{i}sp{k}"' for k in range(10)) + f'],{{opacity:0}},0);')
                J(f'tl.set("#s{i}sshd",{{scale:2.2}},{ts - 0.26:.3f});')
                J(f'tl.to("#s{i}sshd",{{opacity:0.55,scale:1,duration:0.3,ease:"power3.in"}},{ts - 0.25:.3f});')
                J(f'tl.to("#s{i}sshd",{{opacity:0,duration:0.2}},{ts + 0.1:.3f});')
                rr = cfg.get("stamp_rot", 1)
                J(f'tl.fromTo("#s{i}stamp",{{opacity:0,scale:3.2,rotation:{-24 * rr},y:-60}},{{opacity:1,scale:0.9,rotation:{-9 * rr},y:0,duration:0.28,ease:"power4.in"}},{ts - 0.25:.3f});')
                J(f'tl.to("#s{i}stamp",{{scale:1,rotation:{-11 * rr},duration:0.5,ease:"elastic.out(1.2,0.35)"}},{ts + 0.03:.3f});')
                J(f'tl.set("#s{i}sflash",{{opacity:0.55}},{ts + 0.03:.3f});')
                J(f'tl.to("#s{i}sflash",{{opacity:0,duration:0.35,ease:"power2.out"}},{ts + 0.031:.3f});')
                for r, (d, sc) in enumerate(((0.6, 3.2), (0.8, 4.2))):
                    J(f'tl.set("#s{i}sring{"2" if r else ""}",{{opacity:0.9,scale:0.4}},{ts + 0.03 + 0.08 * r:.3f});')
                    J(f'tl.to("#s{i}sring{"2" if r else ""}",{{opacity:0,scale:{sc},duration:{d},ease:"power2.out"}},{ts + 0.031 + 0.08 * r:.3f});')
                for k in range(10):
                    ang = k * 36 + 8
                    dx = int(math.cos(math.radians(ang)) * (300 + 40 * (k % 3)))
                    dy = int(math.sin(math.radians(ang)) * (150 + 30 * (k % 2)))
                    J(f'tl.set("#s{i}sp{k}",{{opacity:1,x:0,y:0,scale:1}},{ts + 0.03:.3f});')
                    J(f'tl.to("#s{i}sp{k}",{{opacity:0,x:{dx},y:{dy},scale:0.3,duration:0.55,ease:"power3.out"}},{ts + 0.031:.3f});')
                J(f'tl.fromTo("#s{i}cam",{{x:0,y:0}},{{x:14,y:-9,duration:0.045,ease:"none",yoyo:true,repeat:7}},{ts + 0.03:.3f});')
                J(f'tl.set("#s{i}cam",{{x:0,y:0}},{ts + 0.42:.3f});')
                J(f'tl.fromTo("#s{i}sglint",{{x:-700}},{{x:900,duration:0.8,ease:"power2.inOut"}},{ts + 0.8:.3f});')
                J(f'tl.to("#s{i}stamp",{{scale:1.05,duration:0.45,ease:"sine.inOut",yoyo:true,repeat:{max(1, int((s["end"] - ts - 2) / 0.9)) * 2 - 1}}},{ts + 1.7:.3f});')
            else:
                J(f'tl.fromTo("#s{i}stamp",{{opacity:0,scale:2.6,rotation:-18}},{{opacity:1,scale:1,rotation:-10,duration:0.22,ease:"power4.in"}},{ts:.3f});')
                J(f'tl.fromTo("#s{i}cam",{{x:0,y:0}},{{x:10,y:-6,duration:0.05,ease:"none",yoyo:true,repeat:5}},{ts + 0.22:.3f});')
                J(f'tl.set("#s{i}cam",{{x:0,y:0}},{ts + 0.55:.3f});')
            if cfg.get("hook_checks"):  # requirement checklist on the hook; each row ticks in on its cue word
                rows = "".join(f'<div id="s{i}hc{k}" class="hcrow"><span class="ack">✓</span>{esc(txt)}</div>' for k, (txt, _) in enumerate(cfg["hook_checks"]))
                inner.append(f'<div id="s{i}hcp" class="hcpanel" style="top:{cfg.get("checks_top", 520)}px"><div class="hctitle">{esc(cfg.get("checks_title", "SYARAT"))}</div>{rows}</div>')
                tcs = [wt.get(c.lower(), 1.0 + 0.5 * k) for k, (_, c) in enumerate(cfg["hook_checks"])]
                J(f'tl.set("#s{i}hcp",{{opacity:0}},0);')
                J(f'tl.fromTo("#s{i}hcp",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35,ease:"power3.out"}},{max(0.3, tcs[0] - 0.45):.3f});')
                for k, tc in enumerate(tcs):
                    J(f'tl.fromTo("#s{i}hc{k}",{{opacity:0.25,x:-24}},{{opacity:1,x:0,duration:0.3,ease:"power3.out"}},{tc - 0.05:.3f});')
            if cfg.get("hook_note"):  # soft reminder card on the hook (e.g. deposit required), on its cue word
                hn = cfg["hook_note"]
                inner.append(f'<div id="s{i}hnote" class="c2note hnote" data-layout-allow-occlusion style="top:{cfg.get("note_top", 1250)}px"><b>{esc(hn[0])}</b><span>{esc(hn[1])}</span></div>')
                tn = max(ts + 0.6, wt.get(hn[2].lower(), ts + 1.0))
                J(f'tl.set("#s{i}hnote",{{opacity:0}},0);')
                J(f'tl.fromTo("#s{i}hnote",{{opacity:0,y:30,scale:0.95}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"back.out(1.6)"}},{tn - 0.05:.3f});')
        elif SHOWROOM and cfg.get("showroom_car"):  # exterior shot rebuilt on the showroom: car glides in, slow push, light sweep
            showroom_plate(i, cfg, cfg["showroom_car"], inner)
            b0 = s["start"]
            J(f'tl.fromTo("#s{i}car",{{x:300,opacity:0}},{{x:0,opacity:1,duration:0.8,ease:"power3.out"}},{b0 + 0.05:.3f});')
            J(f'tl.fromTo("#s{i}kb",{{scale:1}},{{scale:1.04,duration:{max(1.0, s["end"] - b0):.3f},ease:"none"}},{b0:.3f});')
            J(f'tl.fromTo("#s{i}bg",{{scale:1.04}},{{scale:1,duration:{max(1.0, s["end"] - b0):.3f},ease:"none"}},{b0:.3f});')
            J(f'tl.fromTo("#s{i}ssw",{{x:-1300}},{{x:1300,duration:1.2,ease:"power1.inOut"}},{b0 + 0.9:.3f});')
        elif cfg.get("hook_card"):  # hook: the real photo, uncropped, as a framed print that lands on its own blurred backdrop
            ph = cfg["hook_card"]
            iw, ih = Image.open(PH / ph).size
            cw = cfg.get("card_w", 720)
            chh = int(cw * ih / iw)
            inner.append(f'<img id="s{i}bg" class="bg" src="assets/photos/bg_{ph}" alt="" />')
            inner.append(f'<div class="hcdim"></div><div id="s{i}card" class="hcard" style="left:{(1080 - cw) // 2 - 14}px;top:{cfg.get("card_top", 400)}px">'
                         f'<img src="assets/photos/{ph}" style="width:{cw}px;height:{chh}px" alt="" /><div id="s{i}cgl" class="hcglint"></div></div>')
            b0 = s["start"]
            J(f'tl.fromTo("#s{i}card",{{rotation:-4,y:-30,scale:1.04}},{{rotation:1.5,y:0,scale:1,duration:0.7,ease:"back.out(1.6)"}},0);')
            J(f'tl.to("#s{i}card",{{rotation:0,scale:1.03,duration:{max(1.0, s["end"] - 0.8):.3f},ease:"sine.inOut"}},0.7);')
            J(f'tl.fromTo("#s{i}bg",{{scale:1.15}},{{scale:1.05,duration:{s["end"]:.3f},ease:"sine.out"}},0);')
            J(f'tl.fromTo("#s{i}cgl",{{x:-900}},{{x:900,duration:1.1,ease:"power1.inOut"}},0.9);')
        elif cfg.get("studio_trio"):  # hook with 3 colour choices: back-left, back-right, centre-front on one stage
            inner.append('<div class="studio"></div><div class="spot"></div><div class="sfloor"></div><div class="pool"></div>')
            spots = [(110, 960, 450), (500, 960, 450), (220, 1225, 640)]  # (left, floor y, width) for cars 0,1,2
            order = [0, 1, 2]
            for k in order:
                name, lab, cue = cfg["studio_trio"][k]
                cp = cut_path(name)
                cw, ch = Image.open(HF / cp).size
                x, fy, w = spots[k]
                h = int(w * ch / cw)
                inner.append(
                    f'<div id="s{i}car{k}" class="scar" style="left:{x}px;width:{w}px;top:{fy - h}px;height:{h * 2}px">'
                    f'<div class="cshadow" style="left:{w * 0.04:.0f}px;width:{w * 0.92:.0f}px;top:{h - 40}px"></div>'
                    f'<img class="cimg" src="{cp}" style="width:{w}px;height:{h}px" alt="" />'
                    f'<img class="crefl" src="{cp}" style="width:{w}px;top:{h}px;height:{h}px" alt="" /></div>'
                    )
            inner.append(f'<div id="s{i}ssw" class="ssweep"></div><div id="s{i}dim" class="sdim"></div>')
            for k, (_, lab, _) in enumerate(cfg["studio_trio"]):  # one row of colour labels under the cars, above the dim layer
                inner.append(f'<div id="s{i}cl{k}" class="clab" data-layout-allow-safe-zone style="left:{[160, 700, 430][k]}px;top:1262px">{esc(lab)}</div>')
            b0 = s["start"]
            J(f'tl.fromTo("#s{i}dim",{{opacity:0.55}},{{opacity:0,duration:0.7,ease:"power2.out"}},0.05);')
            wt = {w["display"].strip(".,!?").lower(): w["t0"] for w in s["words"]}
            for k, (_, lab, cue) in enumerate(cfg["studio_trio"]):
                tc = wt.get(cue.lower(), b0 + 1.0 + 0.5 * k)
                J(f'tl.fromTo("#s{i}cl{k}",{{opacity:0,y:20,scale:0.7}},{{opacity:1,y:0,scale:1,duration:0.35,ease:"back.out(2.2)"}},{tc - 0.05:.3f});')
                J(f'tl.fromTo("#s{i}car{k}",{{y:0}},{{y:-14,duration:0.22,ease:"power2.out",yoyo:true,repeat:1}},{tc - 0.05:.3f});')
            J(f'tl.fromTo("#s{i}ssw",{{x:-1300}},{{x:1300,duration:1.2,ease:"power1.inOut"}},{b0 + 1.0:.3f});')
        elif cfg.get("studio"):
            cp = cut_path(cfg["studio"])
            cw, ch = Image.open(HF / cp).size
            w = 1000
            h = int(w * ch / cw)
            top = 1185 - h
            inner.append(
                f'<div class="studio"></div><div class="spot"></div><div class="sfloor"></div><div class="pool"></div>'
                f'<div id="s{i}car" class="scar" style="top:{top}px;height:{h * 2}px">'
                f'<div class="cshadow" style="top:{h - 40}px"></div>'
                f'<img class="cimg" src="{cp}" style="height:{h}px" alt="" />'
                f'<img class="crefl" src="{cp}" style="top:{h}px;height:{h}px" alt="" /></div>'
                f'<div id="s{i}ssw" class="ssweep"></div>')
            b0 = s["start"]
            if i == 0:  # hook: car is on stage at frame 0 (thumbnail); studio lights come up around it
                inner.append(f'<div id="s{i}dim" class="sdim"></div>')
                J(f'tl.fromTo("#s{i}dim",{{opacity:0.55}},{{opacity:0,duration:0.7,ease:"power2.out"}},0.05);')
                J(f'tl.fromTo("#s{i}car",{{x:0,opacity:1}},{{x:0,opacity:1,duration:0.01}},0);')
            else:
                J(f'tl.fromTo("#s{i}car",{{x:420,opacity:0}},{{x:0,opacity:1,duration:0.9,ease:"power3.out"}},{b0 + 0.05:.3f});')
            J(f'tl.fromTo("#s{i}car",{{scale:1}},{{scale:1.05,duration:{max(1.0, s["end"] - b0 - 1.0):.3f},ease:"none"}},{b0 + 0.95:.3f});')
            J(f'tl.fromTo("#s{i}ssw",{{x:-1300}},{{x:1300,duration:1.2,ease:"power1.inOut"}},{b0 + 1.0:.3f});')
        elif cfg["move"] == "montage":
            n = len(cfg["photos"])
            seg = (s["end"] - s["start"]) / n
            slide = STYLE["montage"] == "slide"
            XF = 0.55 if slide else 0.45  # slide / crossfade between interior shots
            cuts = [s["start"] + k * seg for k in range(n)]
            if CUES:  # cut on the spoken word
                wt = {w["display"].strip(".,?!"): w["t0"] for w in s["words"]}
                cuts = [s["start"] if c is None else wt[c] - 0.12 for c in CUES]
            cuts.append(s["end"])
            for k, ph in enumerate(cfg["photos"]):
                a = c0 if k == 0 else cuts[k] - XF
                b = c0 + dur if k == n - 1 else cuts[k + 1]
                inner.append(
                    f'<div id="s{i}m{k}" class="sub clip" data-start="{a:.3f}" data-duration="{b - a:.3f}" data-track-index="{10 + k}" style="z-index:{k + 1}">'
                    f'<div id="s{i}m{k}kb" class="kb"><img class="bg" src="assets/photos/bg_{ph}" alt="" />'
                    f'<img class="contain" src="assets/photos/{ph}" alt="" /></div></div>')
                if k and slide:  # no zoom: the next shot slides in, the last one drifts back (parallax)
                    J(f'tl.fromTo("#s{i}m{k}kb",{{x:1080}},{{x:0,duration:{XF},ease:"power3.inOut"}},{a:.3f});')
                    J(f'tl.fromTo("#s{i}m{k - 1}kb",{{x:0,opacity:1}},{{x:-320,opacity:0.4,duration:{XF},ease:"power3.inOut"}},{a:.3f});')
                elif k:
                    J(f'tl.fromTo("#s{i}m{k}kb",{{opacity:0}},{{opacity:1,duration:{XF},ease:"sine.inOut"}},{a:.3f});')
        else:
            ph = cfg["photos"][0]
            portrait = is_portrait(ph)
            card_cls = "full" if portrait else {"cta": "card cta-card", "recap": "card card-low"}.get(cfg["move"], "card")
            if ph in FIT_W:
                card_cls = "contain hi"
            inner.append(f'<img id="s{i}bg" class="bg" src="assets/photos/bg_{ph}" alt="" />')
            pt = f' style="top:{cfg["photo_top"]}px"' if cfg.get("photo_top") else ""
            inner.append(f'<div id="s{i}kb" class="kb"><img class="{card_cls}"{pt} src="assets/photos/{ph}" alt="" /></div>')
            if cfg["move"] in ("rise", "cta"):
                inner.append(f'<div id="s{i}sw" class="sweep"></div>')
            d = s["end"] - s["start"] + POST[nxt]
            t0 = c0
            mv = {
                "push": ("{scale:1.0}", "{scale:1.12}", "power1.out"),
                "pull": ("{scale:1.16}", "{scale:1.03}", "sine.inOut"),
                "rise": ("{scale:1.08,y:40}", "{scale:1.08,y:-40}", "sine.inOut"),
                "track": ("{scale:1.1,x:60}", "{scale:1.1,x:-60}", "sine.inOut"),
                "cta": ("{scale:1.0}", "{scale:1.05}", "sine.inOut"),
                "recap": ("{scale:1.02,x:30}", "{scale:1.08,x:-30}", "sine.inOut"),
                "reveal": ("{scale:1.08}", "{scale:1.0}", "expo.out"),            # fast pull-back, then settle
                "orbit": ("{scale:1.14,x:80,rotation:0.8}", "{scale:1.14,x:-80,rotation:-0.8}", "sine.inOut"),
                "drift": ("{scale:1.1,x:-50,y:30}", "{scale:1.16,x:40,y:-20}", "sine.inOut"),
            }[cfg["move"]]
            if ZOOM_SOFT:  # gentler camera: zoom and travel cut to about a third, so the whole car stays in frame
                def soften(js):
                    js = re.sub(r"scale:([0-9.]+)", lambda m: f"scale:{1 + (float(m.group(1)) - 1) * 0.35:.3f}", js)
                    js = re.sub(r"([xy]):(-?[0-9.]+)", lambda m: f"{m.group(1)}:{float(m.group(2)) * 0.4:.0f}", js)
                    return re.sub(r"rotation:(-?[0-9.]+)", "rotation:0", js)
                mv = (soften(mv[0]), soften(mv[1]), mv[2])
            if ZOOM_STATIC:  # "zoom": "static": the photo stays still (only a barely-visible 2% breathe)
                mv = ("{scale:1.0}", "{scale:1.02}", "none")
            J(f'tl.fromTo("#s{i}kb",{mv[0]},{{...{mv[1]},duration:{d + PRE[cfg["trans"]]:.3f},ease:"{mv[2]}"}},{t0:.3f});')
            J(f'tl.fromTo("#s{i}bg",{{scale:1.0}},{{scale:1.05,duration:{d + PRE[cfg["trans"]]:.3f},ease:"none"}},{t0:.3f});')
            if cfg["move"] in ("rise", "cta"):
                sw = s["start"] + (0.4 if cfg["move"] == "rise" else 1.4)
                J(f'tl.fromTo("#s{i}sw",{{x:-1300}},{{x:1300,duration:1.3,ease:"power1.inOut"}},{sw:.3f});')
        inner.append('<div class="shade"></div>')
        if cfg.get("disclaimer"):
            inner.append(f'<div id="s{i}disc" class="disc" data-layout-allow-safe-zone>{esc(cfg["disclaimer"])}</div>')
            J(f'tl.fromTo("#s{i}disc",{{opacity:0}},{{opacity:1,duration:0.5}},{s["start"] + 1.0:.3f});')
        if cfg.get("color_cars"):  # small real-car cutouts pop in as each colour is spoken
            wtc = {w["display"].strip(".,!?").lower(): w["t0"] for w in s["words"]}
            n = len(cfg["color_cars"])
            cards = ""
            for k, (name, lab, cue) in enumerate(cfg["color_cars"]):
                cards += (f'<div id="s{i}cc{k}" class="ccar"><img src="{cut_path(name)}" alt="" /><div class="cclab">{esc(lab)}</div></div>')
                tc = wtc.get(cue.lower(), s["start"] + 2 + 0.5 * k)
                J(f'tl.fromTo("#s{i}cc{k}",{{opacity:0,y:40,scale:0.6}},{{opacity:1,y:0,scale:1,duration:0.4,ease:"back.out(2)"}},{tc - 0.05:.3f});')
            inner.append(f'<div id="s{i}ccrow" class="ccrow" style="top:{cfg.get("color_top", 450)}px">{cards}</div>')
            J(f'tl.set("#s{i}ccrow .ccar",{{opacity:0}},{s["start"]:.3f});')
        if cfg["head"] == "cta":
            inner.append(cta_html(i))
            cta_js(J, s)
        elif cfg["head"] == "journey":
            inner.append(journey_html(i, cfg))
            journey_js(J, s, cfg)
        elif cfg["head"] in ("bill", "problems", "service", "option", "trust"):
            inner.append(svc_html(i, cfg))
            svc_js(J, s, cfg)
        elif cfg["head"] == "stats":
            inner.append(stats_html(i, cfg))
            stats_js(J, s, cfg)
        elif cfg["head"] == "versus":
            inner.append(versus_html(i, cfg))
            versus_js(J, s, cfg)
        elif cfg["head"] == "agreement":
            inner.append(agreement_html(i, cfg))
            agreement_js(J, s, cfg)
        elif cfg["head"] == "process":
            inner.append(process_html(i, cfg))
            process_js(J, s, cfg)
        elif cfg["head"] == "cta2":
            inner.append(cta2_html(i, cfg))
            cta2_js(J, s, cfg)
        elif cfg["head"] in ("recap", "specs"):
            inner.append(recap_html(i, cfg))
            recap_js(J, s, cfg)
        elif cfg["head"]:
            inner.append(head_html(i, cfg["head"]))
            if cfg.get("head2"):
                cue = next((w["t0"] for w in s["words"] if w["display"].strip(".,!?").lower() == cfg["head2_cue"].lower()), s["start"] + 2.5)
                h2 = "".join(f'<div class="line {st}"><span id="h{i}b{j}" class="{co}">{esc(tx)}</span></div>' for j, (tx, st, co) in enumerate(cfg["head2"]))
                inner.append(f'<div id="h{i}grp2" class="heads h2">{h2}</div>')
                J(f'tl.set("#h{i}grp2",{{opacity:0}},0);')
                J(f'tl.set("#h{i}grp2",{{opacity:1}},{cue - 0.02:.3f});')
                J(f'tl.to("#s{i}cam .heads:not(.h2)",{{opacity:0,y:-30,duration:0.3,ease:"power2.in"}},{cue - 0.25:.3f});')
                for j, (tx, st, co) in enumerate(cfg["head2"]):
                    if st == "tag":
                        J(f'tl.fromTo("#h{i}b{j}",{{opacity:0,y:18}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{cue + 0.25 + 0.12 * j:.3f});')
                    else:
                        J(f'tl.fromTo("#h{i}b{j}",{{yPercent:110,scale:1.15}},{{yPercent:0,scale:1,duration:0.45,ease:"back.out(1.6)"}},{cue + 0.05 + 0.12 * j:.3f});')
            pidx = next((k for k, h in enumerate(cfg["head"]) if h[1] == "price"), None)
            for j, (txt, style, color) in enumerate(cfg["head"]):
                at = s["start"] + (0.0 if i == 0 else 0.15) + (BEAT if style == "price" else 0.14 * j)
                if pidx is not None and j > pidx:
                    at = s["start"] + 0.15 + BEAT + 0.35
                elif style == "tag":
                    at = s["start"] + 0.15 + 0.14 * j + 0.2
                if i == 0:  # frame 0 is the thumbnail: hook title already on screen (only the big line punches in)
                    if style.startswith("hero"):
                        J(f'tl.fromTo("#h{i}_{j}",{{scale:1.08}},{{scale:1,duration:0.35,ease:"power3.out"}},0);')
                elif style == "tag":
                    J(f'tl.fromTo("#h{i}_{j}",{{opacity:0,y:18}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{at:.3f});')
                elif style == "price":
                    J(f'tl.fromTo("#h{i}_{j}",{{yPercent:110,scale:0.9,opacity:0}},{{yPercent:0,scale:1,opacity:1,duration:0.5,ease:"back.out(1.5)"}},{at:.3f});')
                    if STYLE["countup"] and txt.startswith("RM"):
                        val = int("".join(ch for ch in txt if ch.isdigit()))
                        J(f'(()=>{{const el=document.getElementById("h{i}_{j}"),o={{v:0}};'
                          f'tl.fromTo(o,{{v:0}},{{v:{val},duration:0.9,ease:"power2.out",onUpdate:()=>{{'
                          f'el.textContent="RM"+Math.round(o.v).toLocaleString("en-US");}}}},{at:.3f});}})();')
                    if STYLE["bump"]:
                        J(f'tl.fromTo("#s{i}cam",{{scale:1.035}},{{scale:1,duration:0.4,ease:"power3.out"}},{at + 0.9:.3f});')
                else:
                    J(f'tl.fromTo("#h{i}_{j}",{{yPercent:110}},{{yPercent:0,duration:0.5,ease:"power3.out"}},{at:.3f});')
        body.append(
            f'<div id="s{i}" class="scene clip" data-start="{c0:.3f}" data-duration="{dur:.3f}" data-track-index="{1 + i % 2}" '
            f'data-track-kind="graphics" style="z-index:{10 + i}"><div id="s{i}cam" class="cam">{"".join(inner)}</div></div>')
        transition_js(J, scenes, s)

    # captions
    words = [w for s in scenes for w in s["words"]]
    groups = chunks(words)
    caps = []
    cta_start = scenes[-1]["start"]
    for g_i, g in enumerate(groups):
        start = g[0]["t0"] - 0.08
        end = (groups[g_i + 1][0]["t0"] - 0.1) if g_i + 1 < len(groups) else min(total, g[-1]["t1"] + 0.8)
        end = min(end, g[-1]["t1"] + 0.9)
        cls = "grp cta-pos" if start >= cta_start - 0.05 else "grp"
        spans = " ".join(f'<span class="w {w["style"] or ""}">{esc(w["display"])}</span>' for w in g)
        caps.append(f'<div id="c{g_i}" class="{cls}"><span id="c{g_i}p" class="pill">{spans}</span></div>')
        J(f'tl.set("#c{g_i}",{{opacity:1,visibility:"visible"}},{start:.3f});')
        J(f'tl.fromTo("#c{g_i}p",{{opacity:0}},{{opacity:1,duration:0.14,ease:"power2.out"}},{start:.3f});')
        J(f'tl.to("#c{g_i}",{{opacity:0,duration:0.1,ease:"power2.in"}},{end - 0.1:.3f});')
        J(f'tl.set("#c{g_i}",{{opacity:0,visibility:"hidden"}},{end:.3f});')
    if HUD:  # fixed title on top + deposit/bulanan cards at the bottom, on screen the whole video, with motion
        global SCENES_HUD
        SCENES_HUD = scenes
        body.append(hud_html(total))
        hud_js(J, scenes)
    if POSTER:  # one static poster layer (banners, model, price boxes, WhatsApp) over every scene: no animation
        body.append(poster_html(total))
    body.append(f'<div id="captions" class="clip" data-start="0" data-duration="{total}" data-track-index="5" '
                f'data-track-kind="captions" data-layout-allow-safe-zone style="z-index:40">{"".join(caps)}</div>')
    # brand bug (hidden on the end card, which carries the brand itself)
    body.append(f'<div id="bug" class="clip" data-start="0" data-duration="{total}" data-track-index="6" '
                f'data-track-kind="graphics" data-layout-allow-safe-zone style="z-index:41"><span class="bar"></span><span class="bt">KL AUTO SB</span></div>')
    body.append(f'<div id="fx" class="clip" data-start="0" data-duration="{total}" data-track-index="7" data-track-kind="graphics" style="z-index:42">'
                f'<div id="flash"></div><div id="dip"></div><div id="leak"></div></div>')
    for k, (name, idx) in enumerate((("music", 8), ("sfx", 9), ("vo", 4))):
        body.append(f'<audio id="{name}" class="clip" src="assets/audio/{VIDEO}/{name}.wav" data-start="0" data-duration="{total}" data-track-index="{idx}"></audio>')

    page = TEMPLATE
    if STYLE["shade"] == "v2":  # lighter overall: thin top shade, light bottom; text carries its own shadow
        page = page.replace("background: linear-gradient(180deg, rgba(11,13,18,.9) 0%, rgba(11,13,18,.78) 16%, rgba(11,13,18,.5) 26%, rgba(11,13,18,0) 36%,",
                            "background: linear-gradient(180deg, rgba(11,13,18,.62) 0%, rgba(11,13,18,.46) 15%, rgba(11,13,18,.2) 27%, rgba(11,13,18,0) 35%,")
        page = page.replace("rgba(11,13,18,0) 54%, rgba(11,13,18,.62) 63%, rgba(11,13,18,.72) 72%, rgba(11,13,18,.45) 100%",
                            "rgba(11,13,18,0) 58%, rgba(11,13,18,.16) 66%, rgba(11,13,18,.2) 72%, rgba(11,13,18,.32) 100%")
        page = page.replace("</style>", """      .line span, .qw { filter: drop-shadow(0 2px 3px rgba(0,0,0,.6)) drop-shadow(0 4px 10px rgba(0,0,0,.45)); }
      .line { padding: 0 24px 14px; margin-bottom: -14px; }
      .tag span { filter: none; }
      #s0 .line { overflow: visible; }
      .cta::before { content: ""; position: absolute; left: 0; right: 0; top: 150px; height: 620px; z-index: -1;
                     background: radial-gradient(ellipse 60% 50% at 50% 45%, rgba(11,13,18,.6), rgba(11,13,18,0) 80%); }
      .dlab { background: rgba(11,13,18,.72); padding: 8px 16px; border-radius: 30px; }
      .heads::before { content: ""; position: absolute; left: -200px; right: -200px; top: -70px; bottom: -60px; z-index: -1;
                       background: radial-gradient(ellipse 55% 60% at 50% 50%, rgba(11,13,18,.55), rgba(11,13,18,0) 75%); }
      #bug { filter: drop-shadow(0 2px 8px rgba(0,0,0,.6)); }
    </style>""", 1)
    if STYLE.get("wa_green"):
        page = page.replace("</style>", """      .cicon { background: #25D366; box-shadow: 0 0 30px rgba(37,211,102,.55); }
      .ring { border-color: rgba(37,211,102,.9); }
    </style>""", 1)
    if HUD:
        page = page.replace("</style>", HUD_CSS + "\n    </style>", 1)
    if POSTER:
        page = page.replace("</style>", POSTER_CSS + "\n      #bug { display: none; }\n      .grp, .grp.cta-pos { top: auto !important; bottom: 560px !important; }\n    </style>", 1)
    if VIDEOS[VIDEO].get("css"):
        page = page.replace("</style>", VIDEOS[VIDEO]["css"] + "\n    </style>", 1)
    if VIDEOS[VIDEO].get("red_kw"):
        page = page.replace("</style>", """      .grp .red { color: #ff3b45; }
    </style>""", 1)
    if STYLE["captions"] == "bottom":  # bottom-centre: last line ends at y 1520, below the car
        page = page.replace("</style>", """      .grp, .grp.cta-pos { top: auto; bottom: 380px; }
    </style>""", 1)
    page = page.replace("%%TOTAL%%", f"{total}").replace("%%BODY%%", "\n      ".join(body)).replace("%%JS%%", "\n      ".join(js))
    (HF / "index.html").write_text(page)
    print(f"index.html [{VIDEO}, style {VIDEOS[VIDEO]['style']}]: {len(scenes)} scenes, {len(groups)} caption groups, {total:.2f}s")


def transition_js(J, scenes, s):
    """Animate the seam INTO scene s (the outgoing scene is the previous one)."""
    i, kind = s["i"], s["cfg"]["trans"]
    if not kind:
        return
    b = s["start"]
    prev = f"#s{i - 1}cam"
    cur = f"#s{i}cam"
    if kind in ("whip-left", "whip-up"):
        ax, size = ("x", 1080) if kind == "whip-left" else ("y", 1920)
        J(f'tl.fromTo("{prev}",{{{ax}:0}},{{{ax}:{-size},duration:0.36,ease:"power2.inOut"}},{b - 0.18:.3f});')
        J(f'tl.fromTo("{cur}",{{{ax}:{size}}},{{{ax}:0,duration:0.36,ease:"power2.inOut"}},{b - 0.18:.3f});')
    elif kind == "zoom":
        J(f'tl.fromTo("{prev}",{{scale:1,opacity:1}},{{scale:1.6,opacity:0,duration:0.4,ease:"power2.in"}},{b - 0.2:.3f});')
        J(f'tl.fromTo("{cur}",{{scale:1.18,opacity:0}},{{scale:1,opacity:1,duration:0.45,ease:"power2.out"}},{b - 0.2:.3f});')
        J(f'tl.set("{prev}",{{zIndex:2}},{b - 0.2:.3f});')
    elif kind == "flash":
        J(f'tl.fromTo("#flash",{{opacity:0}},{{opacity:0.85,duration:0.12,ease:"power2.in"}},{b - 0.2:.3f});')
        J(f'tl.to("#flash",{{opacity:0,duration:0.22,ease:"power2.out"}},{b - 0.08:.3f});')
        J(f'tl.fromTo("{cur}",{{scale:1.06}},{{scale:1,duration:0.4,ease:"power3.out"}},{b:.3f});')
    elif kind == "leak":  # warm light leak sweeps across while the scenes cross-dissolve
        J(f'tl.fromTo("{cur}",{{opacity:0}},{{opacity:1,duration:0.6,ease:"sine.inOut"}},{b - 0.3:.3f});')
        J(f'tl.fromTo("#leak",{{opacity:0,x:-900}},{{opacity:0.95,x:-100,duration:0.4,ease:"power2.out"}},{b - 0.4:.3f});')
        J(f'tl.to("#leak",{{opacity:0,x:600,duration:0.55,ease:"power2.in"}},{b:.3f});')
    elif kind == "dip":
        J(f'tl.fromTo("#dip",{{opacity:0}},{{opacity:1,duration:0.25,ease:"power2.in"}},{b - 0.25:.3f});')
        J(f'tl.to("#dip",{{opacity:0,duration:0.4,ease:"power2.out"}},{b:.3f});')


CHECK_SVG = ('<svg viewBox="0 0 24 24" width="30" height="30" aria-hidden="true"><path d="M5 12.5l4.2 4.2L19 7" '
             'fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def recap_html(i, cfg):
    """Checklist card: 'recap' (NAK VIEW KERETA?) or 'specs' (car details) - title + ticked rows."""
    title = cfg.get("title", CTA["q"])
    rows_txt = cfg.get("checks", CTA["checks"])
    q = "".join(f'<span id="r{i}q{k}" class="qw">{esc(w)}</span> ' for k, w in enumerate(title.split()))
    rows = "".join(f'<div id="r{i}c{k}" class="crow"><span id="r{i}k{k}" class="ck">{CHECK_SVG}</span><span>{esc(t)}</span></div>'
                   for k, t in enumerate(rows_txt))
    return f'''<div class="cta">
          <div class="ctaq">{q.strip()}</div>
          <div id="r{i}rule" class="rule"></div>
          <div id="r{i}panel" class="checks{' many' if len(rows_txt) > 5 else ''}">{rows}</div>
        </div>'''


def recap_js(J, s, cfg):
    b, i = s["start"], s["i"]
    title = cfg.get("title", CTA["q"])
    rows_txt = cfg.get("checks", CTA["checks"])
    for k in range(len(title.split())):
        J(f'tl.fromTo("#r{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.12 * k:.3f});')
    J(f'tl.fromTo("#r{i}rule",{{scaleX:0}},{{scaleX:1,duration:0.5,ease:"power3.out"}},{b + 0.5:.3f});')
    J(f'tl.fromTo("#r{i}panel",{{opacity:0}},{{opacity:1,duration:0.35,ease:"power2.out"}},{b + 0.55:.3f});')
    step = min(0.42, (s["end"] - b - 1.6) / max(1, len(rows_txt)))
    for k in range(len(rows_txt)):
        t = b + 0.8 + step * k
        J(f'tl.fromTo("#r{i}c{k}",{{opacity:0,x:-40}},{{opacity:1,x:0,duration:0.4,ease:"power3.out"}},{t:.3f});')
        J(f'tl.fromTo("#r{i}k{k}",{{scale:0}},{{scale:1,duration:0.35,ease:"back.out(2.2)"}},{t + 0.12:.3f});')


def step_times(s, cfg):
    """Each process step lands on its cue word (falls back to an even spread)."""
    wt = {}
    for w in s["words"]:
        wt.setdefault(w["display"].strip(".,?!").lower(), w["t0"])
    out = []
    for k, (_, cue) in enumerate(cfg["steps"]):
        t = wt.get((cue or "").lower())
        out.append(t - 0.1 if t is not None else s["start"] + 0.9 + 0.6 * k)
    return out


def journey_html(i, cfg):
    """Animated 3-step explainer: sign the agreement -> pay the deposit -> drive the car home."""
    amount = esc(cfg.get("amount", ""))
    title = cfg.get("title", "3 LANGKAH MUDAH")
    q = "".join(f'<span id="j{i}q{k}" class="qw">{esc(w)}</span> ' for k, w in enumerate(title.split()))
    labels = [esc(t) for t, _ in cfg["steps"]]
    n = len(cfg["steps"])
    off = n - 3  # 1 when a document-check step comes first
    dots = "".join(f'<div id="j{i}d{k}" class="jdot" style="left:{120 + k * 600 / (n - 1):.0f}px">{k + 1}</div>' for k in range(n))
    car = ""
    if cfg.get("car_side"):  # car_flip mirrors a right-facing car so it drives home (to the left) nose first
        car = (f'<div id="j{i}car" class="jcar"><img src="{cut_path(cfg["car_side"])}" alt="" style="width:100%;transform:scaleX(-1)" /></div>'
               if cfg.get("car_flip") else f'<img id="j{i}car" class="jcar" src="{cut_path(cfg["car_side"])}" alt="" />')
    return f'''<div class="cta">
          <div class="ctaq">{q.strip()}</div>
          <div id="j{i}stage" class="jstage">
            <div class="jtrack"><div id="j{i}fill" class="jfill"></div></div>{dots}{docs_step(i) if off else ""}
            <div id="j{i}s{off}" class="jstep">
              <svg viewBox="0 0 840 520" width="840" height="520" aria-hidden="true">
                <rect x="240" y="20" width="360" height="460" rx="18" fill="#f6f5f1"/>
                <text x="420" y="78" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#0b0d12">PERJANJIAN</text>
                <rect x="280" y="110" width="280" height="10" rx="5" fill="#c9ced5"/><rect x="280" y="140" width="250" height="10" rx="5" fill="#c9ced5"/>
                <rect x="280" y="170" width="270" height="10" rx="5" fill="#c9ced5"/><rect x="280" y="200" width="220" height="10" rx="5" fill="#c9ced5"/>
                <rect x="280" y="230" width="260" height="10" rx="5" fill="#c9ced5"/><rect x="280" y="260" width="200" height="10" rx="5" fill="#c9ced5"/>
                <line x1="290" y1="425" x2="560" y2="425" stroke="#9aa0a9" stroke-width="3"/>
                <path id="j{i}sig" d="M300 412 C 320 360, 345 450, 368 398 S 410 360, 432 410 S 488 436, 505 392 S 540 396, 560 404" fill="none" stroke="#1d3c94" stroke-width="7" stroke-linecap="round" stroke-dasharray="520" stroke-dashoffset="520"/>
                <g id="j{i}pen"><g transform="translate(300 412) rotate(-35)">
                  <rect x="-6" y="-120" width="22" height="104" rx="6" fill="#e2232d"/><polygon points="-6,-16 16,-16 5,8" fill="#2a2f3a"/><rect x="-6" y="-130" width="22" height="14" rx="4" fill="#0b0d12"/></g></g>
                <g id="j{i}stamp" transform="translate(520 300)"><g transform="rotate(-14)">
                  <circle r="62" fill="none" stroke="#25D366" stroke-width="8"/>
                  <text y="14" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="40" fill="#25D366">SAH</text></g></g>
              </svg>
            </div>
            <div id="j{i}s{off + 1}" class="jstep">
              <svg viewBox="0 0 840 520" width="840" height="520" aria-hidden="true">
                <g id="j{i}cash">
                  <g transform="translate(70 170) rotate(-10)"><rect width="270" height="140" rx="12" fill="#3f8f5a"/><rect x="10" y="10" width="250" height="120" rx="8" fill="none" stroke="#bfe6c9" stroke-width="3"/><circle cx="135" cy="70" r="34" fill="#bfe6c9"/><text x="135" y="82" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#3f8f5a">RM</text></g>
                  <g transform="translate(90 200) rotate(-3)"><rect width="270" height="140" rx="12" fill="#4aa368"/><rect x="10" y="10" width="250" height="120" rx="8" fill="none" stroke="#d3f0db" stroke-width="3"/><circle cx="135" cy="70" r="34" fill="#d3f0db"/><text x="135" y="82" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#4aa368">RM</text></g>
                  <text x="225" y="420" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="34" fill="#fff">CASH</text>
                </g>
                <text id="j{i}atau" x="420" y="275" text-anchor="middle" font-family="Poppins" font-weight="700" font-size="30" fill="#c9ced5">atau</text>
                <g id="j{i}phone">
                  <rect x="520" y="70" width="200" height="330" rx="30" fill="#2a2f3a" stroke="#6b7280" stroke-width="4"/>
                  <rect x="536" y="100" width="168" height="270" rx="14" fill="#f6f5f1"/>
                  <text x="620" y="140" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="20" fill="#0b0d12">TRANSFER</text>
                  <g id="j{i}arrow"><circle cx="620" cy="215" r="44" fill="#1d6fe0"/><path d="M596 205 h40 l-12 -12 M644 225 h-40 l12 12" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>
                  <text id="j{i}amt" x="620" y="300" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="26" fill="#0b0d12">{amount}</text>
                  <text x="620" y="440" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="34" fill="#fff">ONLINE</text>
                </g>
                <g id="j{i}ok"><circle cx="420" cy="250" r="96" fill="#25D366"/><path d="M372 250 l32 32 l60 -66" fill="none" stroke="#fff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>
                  <rect x="300" y="360" width="240" height="56" rx="28" fill="#25D366"/><text x="420" y="399" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#fff">BERJAYA</text></g>
              </svg>
            </div>
            <div id="j{i}s{off + 2}" class="jstep">
              <svg viewBox="0 0 840 520" width="840" height="520" aria-hidden="true">
                <g id="j{i}home"><polygon points="60,250 170,160 280,250" fill="#e2232d"/><rect x="85" y="250" width="170" height="150" fill="#f6f5f1"/>
                  <rect x="150" y="320" width="45" height="80" fill="#2a2f3a"/><rect x="100" y="275" width="40" height="36" fill="#9fc3ff"/><rect x="200" y="275" width="40" height="36" fill="#9fc3ff"/></g>
                <rect x="0" y="400" width="840" height="70" fill="#2a2f3a"/>
                <g id="j{i}dash" fill="#f6f5f1">{''.join(f'<rect x="{k * 120}" y="432" width="60" height="8" rx="4"/>' for k in range(16))}</g>
              </svg>
              {car}
              <div id="j{i}yay" class="jyay">TAHNIAH! 🎉</div>
            </div>
            <div id="j{i}lab" class="jlab">{"".join(f'<span id="j{i}l{k}" class="jl">{labels[k]}</span>' for k in range(n))}</div>
          </div>
        </div>'''


def docs_step(i):
    """Journey step 0 (optional): IC, licence and bill get checked by a magnifier, then LULUS."""
    tick = lambda k, x, y: (f'<g id="j{i}dk{k}" transform="translate({x} {y})"><circle r="30" fill="#25D366"/>'
                            '<path d="M-14 0 l10 10 l18 -20" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></g>')
    return f'''
            <div id="j{i}s0" class="jstep">
              <svg viewBox="0 0 840 520" width="840" height="520" aria-hidden="true">
                <g transform="translate(50 130) rotate(-4)"><rect width="230" height="146" rx="14" fill="#d9e6f7"/><rect x="16" y="34" width="62" height="78" rx="6" fill="#9fb4d1"/>
                  <rect x="94" y="44" width="116" height="10" rx="5" fill="#9fb4d1"/><rect x="94" y="68" width="96" height="10" rx="5" fill="#9fb4d1"/><rect x="94" y="92" width="106" height="10" rx="5" fill="#9fb4d1"/>
                  <text x="115" y="26" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="20" fill="#2a4a78">MYKAD</text></g>
                <g transform="translate(305 130) rotate(3)"><rect width="230" height="146" rx="14" fill="#f7dce4"/><rect x="16" y="34" width="62" height="78" rx="6" fill="#d9a3b3"/>
                  <rect x="94" y="44" width="116" height="10" rx="5" fill="#d9a3b3"/><rect x="94" y="68" width="96" height="10" rx="5" fill="#d9a3b3"/><rect x="94" y="92" width="106" height="10" rx="5" fill="#d9a3b3"/>
                  <text x="115" y="26" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="20" fill="#8a2f4a">LESEN</text></g>
                <g transform="translate(575 70) rotate(-2)"><rect width="200" height="250" rx="10" fill="#f6f5f1"/>
                  <text x="100" y="44" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="24" fill="#0b0d12">BIL</text>
                  {"".join(f'<rect x="24" y="{70 + r * 30}" width="{152 - (r % 3) * 26}" height="10" rx="5" fill="#c9ced5"/>' for r in range(5))}
                  <rect x="24" y="222" width="80" height="12" rx="6" fill="#e2232d"/></g>
                {tick(0, 268, 130)}{tick(1, 522, 132)}{tick(2, 760, 76)}
                <g id="j{i}mag"><g transform="translate(165 205)"><circle r="58" fill="rgba(255,255,255,.12)" stroke="#fff" stroke-width="9"/>
                  <rect x="38" y="38" width="22" height="80" rx="10" fill="#fff" transform="rotate(-45 38 38)"/></g></g>
                <g id="j{i}pass"><rect x="300" y="380" width="240" height="60" rx="30" fill="#25D366"/>
                  <text x="420" y="421" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#fff">LULUS ✓</text></g>
              </svg>
            </div>'''


def journey_js(J, s, cfg):
    b, i = s["start"], s["i"]
    title = cfg.get("title", "3 LANGKAH MUDAH")
    for k in range(len(title.split())):
        J(f'tl.fromTo("#j{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.12 * k:.3f});')
    J(f'tl.fromTo("#j{i}stage",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.5,ease:"power3.out"}},{b + 0.3:.3f});')
    ts = step_times(s, cfg)
    n = len(ts)
    off = n - 3
    ends = ts[1:] + [s["end"] + 1]
    for k, t in enumerate(ts):
        J(f'tl.fromTo("#j{i}s{k}",{{opacity:0,x:120}},{{opacity:1,x:0,duration:0.45,ease:"power3.out"}},{t - 0.1:.3f});')
        J(f'tl.fromTo("#j{i}l{k}",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.4,ease:"power3.out"}},{t:.3f});')
        J(f'tl.fromTo("#j{i}d{k}",{{scale:0.7,backgroundColor:"rgba(255,255,255,.15)"}},{{scale:1,backgroundColor:"{"#25D366" if k == n - 1 else "#e2232d"}",duration:0.35,ease:"back.out(2.2)"}},{t:.3f});')
        if k < n - 1:
            J(f'tl.to("#j{i}s{k}",{{opacity:0,x:-120,duration:0.35,ease:"power2.in"}},{ends[k] - 0.25:.3f});')
            J(f'tl.to("#j{i}l{k}",{{opacity:0,y:-20,duration:0.25,ease:"power2.in"}},{ends[k] - 0.2:.3f});')
        if k:
            J(f'tl.to("#j{i}fill",{{scaleX:{k / (n - 1):.3f},duration:0.4,ease:"power2.out"}},{t:.3f});')
    J(f'tl.set({[f"#j{i}s{k}" for k in range(n)] + [f"#j{i}l{k}" for k in range(n)]},{{opacity:0}},{b:.3f});')
    J(f'tl.set("#j{i}fill",{{scaleX:0}},{b:.3f});')
    if off:  # document check: magnifier passes over each card, tick, then LULUS
        td = ts[0]
        g = max(0.18, min(0.45, (ts[1] - td - 0.75) / 3.2))  # fit the checks into the time before step 2
        J(f'tl.set(["#j{i}dk0","#j{i}dk1","#j{i}dk2","#j{i}pass"],{{opacity:0}},{b:.3f});')
        for k, x in enumerate((0, 255, 500)):
            J(f'tl.to("#j{i}mag",{{x:{x},y:{-40 if k == 2 else 0},duration:{g * 0.8:.2f},ease:"power2.inOut"}},{td + 0.05 + g * k:.3f});')
            J(f'tl.fromTo("#j{i}dk{k}",{{opacity:0,scale:0.2}},{{opacity:1,scale:1,duration:0.25,ease:"back.out(2.4)"}},{td + 0.05 + g * (k + 0.8):.3f});')
        J(f'tl.to("#j{i}mag",{{opacity:0,duration:0.15}},{td + 0.05 + g * 3:.3f});')
        J(f'tl.fromTo("#j{i}pass",{{opacity:0,scale:0.5,transformOrigin:"420px 410px"}},{{opacity:1,scale:1,duration:0.3,ease:"back.out(2)"}},{td + 0.05 + g * 3:.3f});')
    t0, t1, t2 = ts[off:]
    # step 1: signature draws while the pen follows, then the stamp lands
    J(f'tl.fromTo("#j{i}sig",{{strokeDashoffset:520}},{{strokeDashoffset:0,duration:1.1,ease:"power1.inOut"}},{t0 + 0.25:.3f});')
    J(f'tl.fromTo("#j{i}pen",{{x:0,y:0}},{{x:260,y:-8,duration:1.1,ease:"power1.inOut"}},{t0 + 0.25:.3f});')
    J(f'tl.to("#j{i}pen",{{opacity:0,duration:0.2}},{t0 + 1.4:.3f});')
    J(f'tl.fromTo("#j{i}stamp",{{opacity:0,scale:2.2,transformOrigin:"50% 50%"}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(1.6)"}},{t0 + 1.45:.3f});')
    # step 2: cash or online transfer -> BERJAYA
    J(f'tl.fromTo("#j{i}cash",{{x:-300,opacity:0}},{{x:0,opacity:1,duration:0.55,ease:"power3.out"}},{t1 + 0.05:.3f});')
    J(f'tl.fromTo("#j{i}atau",{{opacity:0}},{{opacity:1,duration:0.3}},{t1 + 0.35:.3f});')
    J(f'tl.fromTo("#j{i}phone",{{x:300,opacity:0}},{{x:0,opacity:1,duration:0.55,ease:"power3.out"}},{t1 + 0.3:.3f});')
    J(f'tl.fromTo("#j{i}arrow",{{scale:1,transformOrigin:"620px 215px"}},{{scale:1.15,duration:0.2,ease:"sine.inOut",yoyo:true,repeat:1}},{t1 + 0.85:.3f});')
    J(f'tl.to(["#j{i}cash","#j{i}phone","#j{i}atau"],{{opacity:0.15,duration:0.25}},{t1 + 1.2:.3f});')
    J(f'tl.set("#j{i}ok",{{opacity:0}},{b:.3f});')
    J(f'tl.fromTo("#j{i}ok",{{opacity:0,scale:0.3,transformOrigin:"420px 300px"}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(2)"}},{t1 + 1.2:.3f});')
    # step 3: the real car drives home (right -> left), road dashes stream past
    J(f'tl.fromTo("#j{i}dash",{{x:0}},{{x:-240,duration:1.4,ease:"power2.out"}},{t2 + 0.1:.3f});')
    if cfg.get("car_side"):
        J(f'tl.fromTo("#j{i}car",{{x:620}},{{x:0,duration:1.4,ease:"power2.out"}},{t2 + 0.1:.3f});')
        J(f'tl.fromTo("#j{i}car",{{y:0}},{{y:-4,duration:0.18,ease:"sine.inOut",yoyo:true,repeat:5}},{t2 + 0.1:.3f});')
    J(f'tl.fromTo("#j{i}yay",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(2)"}},{t2 + 1.5:.3f});')


def agreement_html(i, cfg):
    """Agreement scene: buyer and owner join on one AGREEMENT (direct, no middleman), then the perks tick in."""
    title = cfg.get("title", "DIRECT OWNER")
    q = "".join(f'<span id="a{i}q{k}" class="qw">{esc(w)}</span> ' for k, w in enumerate(title.split()))
    person = lambda k, x, lab: (f'<g id="a{i}p{k}"><circle cx="{x}" cy="130" r="44" fill="#d6dce4"/>'
                                f'<path d="M{x - 72} 290 C {x - 72} 200, {x + 72} 200, {x + 72} 290 Z" fill="#d6dce4"/>'
                                f'<text x="{x}" y="335" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="30" fill="#fff">{lab}</text></g>')
    chips = "".join(f'<div id="a{i}c{k}" class="achip"><span class="ack">✓</span>{esc(t)}</div>' for k, (t, _) in enumerate(cfg["steps"]))
    return f'''<div class="cta">
          <div class="ctaq">{q.strip()}</div>
          <div id="a{i}stage" class="jstage" style="height:700px">
            <svg class="asvg" viewBox="0 0 840 380" width="840" height="380" aria-hidden="true">
              {person(0, 120, "ANDA")}{person(1, 720, cfg.get("owner_label", "OWNER"))}
              <path id="a{i}l0" d="M200 200 H325" stroke="#e2232d" stroke-width="8" stroke-linecap="round" stroke-dasharray="130" stroke-dashoffset="130"/>
              <path id="a{i}l1" d="M640 200 H515" stroke="#e2232d" stroke-width="8" stroke-linecap="round" stroke-dasharray="130" stroke-dashoffset="130"/>
              <g id="a{i}doc"><rect x="335" y="40" width="170" height="230" rx="14" fill="#f6f5f1"/>
                <text x="420" y="82" text-anchor="middle" font-family="Poppins" font-weight="800" font-size="19" fill="#0b0d12">AGREEMENT</text>
                {"".join(f'<rect x="358" y="{104 + r * 24}" width="{124 - (r % 3) * 22}" height="9" rx="4" fill="#c9ced5"/>' for r in range(5))}
                <path d="M362 248 c 14 -22, 26 10, 40 -6 s 22 -14, 34 2 s 16 6, 28 -4" fill="none" stroke="#1d3c94" stroke-width="5" stroke-linecap="round"/></g>
              <g id="a{i}ok" transform="translate(520 40)"><circle r="30" fill="#25D366"/>
                <path d="M-15 0 l10 11 l20 -22" fill="none" stroke="#fff" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/></g>
            </svg>
            <div id="a{i}tag" class="atag">🤝 TERUS DENGAN OWNER</div>
            <div class="achips">{chips}</div>
          </div>
        </div>'''


def agreement_js(J, s, cfg):
    b, i = s["start"], s["i"]
    for k in range(len(cfg.get("title", "DIRECT OWNER").split())):
        J(f'tl.fromTo("#a{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.12 * k:.3f});')
    J(f'tl.fromTo("#a{i}stage",{{opacity:0,y:40}},{{opacity:1,y:0,duration:0.5,ease:"power3.out"}},{b + 0.3:.3f});')
    J(f'tl.fromTo("#a{i}p0",{{x:-160,opacity:0}},{{x:0,opacity:1,duration:0.5,ease:"power3.out"}},{b + 0.5:.3f});')
    J(f'tl.fromTo("#a{i}p1",{{x:160,opacity:0}},{{x:0,opacity:1,duration:0.5,ease:"power3.out"}},{b + 0.6:.3f});')
    J(f'tl.fromTo("#a{i}doc",{{opacity:0,y:30}},{{opacity:1,y:0,duration:0.45,ease:"back.out(1.8)"}},{b + 0.8:.3f});')
    J(f'tl.fromTo(["#a{i}l0","#a{i}l1"],{{strokeDashoffset:130}},{{strokeDashoffset:0,duration:0.5,ease:"power2.out"}},{b + 1.2:.3f});')
    J(f'tl.fromTo("#a{i}ok",{{opacity:0,scale:0.2,svgOrigin:"520 40"}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2.4)"}},{b + 1.75:.3f});')
    J(f'tl.fromTo("#a{i}tag",{{opacity:0,scale:0.6}},{{opacity:1,scale:1,duration:0.4,ease:"back.out(2)"}},{b + 2.0:.3f});')
    for k, t in enumerate(step_times(s, cfg)):
        J(f'tl.fromTo("#a{i}c{k}",{{opacity:0,y:24,scale:0.8}},{{opacity:1,y:0,scale:1,duration:0.35,ease:"back.out(2.2)"}},{t:.3f});')


def word_time(s, cue, fallback):
    for w in s["words"]:
        if w["display"].strip(".,!?").lower() == cue.lower():
            return w["t0"]
    return fallback


def versus_html(i, cfg):
    """Modern comparison: 'buy the usual way' (greyed, crosses) vs 'sambung bayar' (green ticks); each row lights on its cue word."""
    q = "".join(f'<span id="v{i}q{k}" class="qw">{esc(w)}</span> ' for k, w in enumerate(cfg.get("title", "BEZA DIA").split()))
    lr = "".join(f'<div id="v{i}l{k}" class="vrow vbad"><span class="vx">✕</span><span>{esc(tx)}</span></div>' for k, (tx, _) in enumerate(cfg["left"]))
    rr = "".join(f'<div id="v{i}r{k}" class="vrow"><span class="vx vok">✓</span><span>{esc(tx)}</span></div>' for k, (tx, _) in enumerate(cfg["right"]))
    return f'''<div class="vdim"></div><div class="cta">
          <div class="ctaq">{q.strip()}</div>
          <div class="vwrap">
            <div id="v{i}L" class="vcard"><div class="vhead vhl">{esc(cfg["left_title"])}</div>{lr}</div>
            <div id="v{i}R" class="vcard"><div id="v{i}glow" class="vglow"></div><div class="vhead vhr">{esc(cfg["right_title"])}</div>{rr}</div>
            <div id="v{i}vs" class="vvs">VS</div>
          </div>
        </div>'''


def versus_times(s, cfg):
    b = s["start"]
    lt = [word_time(s, c, b + 1.2 + 0.6 * k) for k, (_, c) in enumerate(cfg["left"])]
    rt = [word_time(s, c, b + 3.5 + 0.6 * k) for k, (_, c) in enumerate(cfg["right"])]
    return lt, rt


def versus_js(J, s, cfg):
    b, i = s["start"], s["i"]
    for k in range(len(cfg.get("title", "BEZA DIA").split())):
        J(f'tl.fromTo("#v{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.12 * k:.3f});')
    J(f'tl.fromTo("#v{i}L",{{opacity:0,x:-120}},{{opacity:1,x:0,duration:0.55,ease:"power3.out"}},{b + 0.3:.3f});')
    J(f'tl.fromTo("#v{i}R",{{opacity:0,x:120}},{{opacity:1,x:0,duration:0.55,ease:"power3.out"}},{b + 0.4:.3f});')
    J(f'tl.fromTo("#v{i}vs",{{opacity:0,scale:0.2,rotation:-90}},{{opacity:1,scale:1,rotation:0,duration:0.5,ease:"back.out(2.2)"}},{b + 0.7:.3f});')
    lt, rt = versus_times(s, cfg)
    for side, ts in (("l", lt), ("r", rt)):
        for k, t in enumerate(ts):
            J(f'tl.fromTo("#v{i}{side}{k}",{{opacity:0.15,x:{-24 if side == "l" else 24}}},{{opacity:1,x:0,duration:0.35,ease:"power3.out"}},{t - 0.05:.3f});')
    fin = rt[-1] + 0.6
    J(f'tl.set("#v{i}glow",{{opacity:0}},{b:.3f});')
    J(f'tl.to("#v{i}L",{{opacity:0.4,scale:0.95,duration:0.5,ease:"power2.out"}},{fin:.3f});')
    J(f'tl.to("#v{i}R",{{scale:1.05,duration:0.5,ease:"back.out(1.8)"}},{fin:.3f});')
    J(f'tl.to("#v{i}glow",{{opacity:1,duration:0.4}},{fin:.3f});')
    J(f'tl.to("#v{i}vs",{{opacity:0,scale:0.5,duration:0.3}},{fin:.3f});')


def stats_html(i, cfg):
    """Dashboard tiles: each fact pops in on its cue word, numbers count up."""
    q = "".join(f'<span id="t{i}q{k}" class="qw">{esc(w)}</span> ' for k, w in enumerate(cfg.get("title", "BUTIRAN UNIT").split()))
    tiles = "".join(f'<div id="t{i}c{k}" class="stile"><div class="sbar2"></div><div class="slab">{esc(lab)}</div>'
                    f'<div id="t{i}v{k}" class="sval">{esc(val)}</div></div>' for k, (lab, val, _) in enumerate(cfg["tiles"]))
    return f'''<div class="vdim"></div><div class="cta">
          <div class="ctaq">{q.strip()}</div>
          <div class="sgrid">{tiles}</div>
        </div>'''


def stats_times(s, cfg):
    return [word_time(s, c, s["start"] + 1.0 + 0.8 * k) for k, (_, _, c) in enumerate(cfg["tiles"])]


def stats_js(J, s, cfg):
    import re as _re
    b, i = s["start"], s["i"]
    for k in range(len(cfg.get("title", "BUTIRAN UNIT").split())):
        J(f'tl.fromTo("#t{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.12 * k:.3f});')
    for k, t in enumerate(stats_times(s, cfg)):
        lab, val, _ = cfg["tiles"][k]
        J(f'tl.fromTo("#t{i}c{k}",{{opacity:0,y:60,scale:0.7,rotation:{-6 if k % 2 == 0 else 6}}},{{opacity:1,y:0,scale:1,rotation:0,duration:0.55,ease:"back.out(1.8)"}},{t - 0.1:.3f});')
        m = _re.match(r"^(\D*)([\d,]+)(.*)$", val)
        if m:
            pre, num, suf = m.group(1), int(m.group(2).replace(",", "")), m.group(3)
            start = num - 24 if num > 1900 and num < 2100 else 0
            fmt = "" if start else '.toLocaleString("en-US")'
            J(f'(()=>{{const el=document.getElementById("t{i}v{k}"),o={{v:{start}}};tl.fromTo(o,{{v:{start}}},{{v:{num},duration:0.8,ease:"power2.out",onUpdate:()=>{{el.textContent={pre!r}+Math.round(o.v){fmt}+{suf!r};}}}},{t:.3f});}})();')


def title_words(i, pfx, title):
    """Title split into animated words; words inside [brackets] are highlighted red."""
    out, red = [], False
    for k, w in enumerate(title.split()):
        if w.startswith("["):
            red, w = True, w[1:]
        end = w.endswith("]")
        w = w.rstrip("]")
        out.append(f'<span id="{pfx}{i}q{k}" class="qw{" hl" if red else ""}">{esc(w)}</span>')
        if end:
            red = False
    return " ".join(out), len(out)


def title_js(J, i, pfx, n, b):
    for k in range(n):
        J(f'tl.fromTo("#{pfx}{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.1 * k:.3f});')


def svc_html(i, cfg):
    """Service-video scenes: bill, problems, service, option, trust."""
    h = cfg["head"]
    q, n = title_words(i, "z", cfg.get("title", ""))
    body = ""
    if h == "bill":
        rows = "".join(f'<div id="z{i}r{k}" class="brow"><span>{esc(a)}</span><b>{esc(v)}</b></div>' for k, (a, v) in enumerate(cfg["rows"]))
        body = (f'<div id="z{i}card" class="bcard"><div class="bhead">{esc(cfg.get("card_title", "BIL KOMITMEN BULANAN"))}</div>{rows}'
                f'<div class="btot"><span>JUMLAH SEBULAN</span><b id="z{i}tot">{esc(cfg["total"])}</b></div>'
                f'<div id="z{i}alert" class="balert">{esc(cfg.get("alert", "TERTUNGGAK"))}</div></div>')
    elif h == "problems":
        body = '<div class="plist">' + "".join(
            f'<div id="z{i}r{k}" class="prow{" pred" if k == len(cfg["rows"]) - 1 else ""}"><span class="pic">{ic}</span><span>{esc(tx)}</span></div>'
            for k, (ic, tx, _) in enumerate(cfg["rows"])) + '</div>'
    elif h == "service":
        body = ('<div class="svw">' + "".join(
            f'<div id="z{i}o{k}" class="svo svo{k}"><div class="svn">0{k + 1}</div><div class="svt">{esc(tx)}</div></div>'
            for k, (tx, _) in enumerate(cfg["options"])) + '</div>')
    elif h == "option":
        acc = cfg.get("accent", "red")
        rows = "".join(f'<div id="z{i}r{k}" class="orow"><span class="ock ock-{acc}">✓</span><span>{esc(tx)}</span></div>' for k, (tx, _) in enumerate(cfg["rows"]))
        body = (f'<div id="z{i}card" class="ocard ocard-{acc}"><div class="obadge obadge-{acc}">{esc(cfg["badge"])}</div>{rows}</div>')
    elif h == "trust":
        tiles = "".join(f'<div id="z{i}g{k}" class="gt"><img src="assets/photos/{ph}" alt="" /></div>' for k, ph in enumerate(cfg.get("grid", [])))
        tags = '<span class="tdot">•</span>'.join(f'<span id="z{i}t{k}" class="tword">{esc(w)}</span>' for k, (w, _) in enumerate(cfg["tags"]))
        body = (f'<div class="tbig"><span id="z{i}num" class="tnum">0</span><span class="tunit">TAHUN</span></div>'
                f'<div class="ttag">{tags}</div>' + (f'<div class="tgrid">{tiles}</div>' if tiles else ""))
    return f'<div class="vdim"></div><div class="cta"><div class="ctaq zq">{q}</div>{body}</div>'


def svc_cues(s, cfg, key, idx):
    return [word_time(s, row[idx], s["start"] + 1.0 + 0.7 * k) for k, row in enumerate(cfg[key])]


def svc_js(J, s, cfg):
    b, i, h = s["start"], s["i"], cfg["head"]
    _, n = title_words(i, "z", cfg.get("title", ""))
    if i == 0:  # hook: title already on screen at frame 0
        J(f'tl.set(".zq .qw",{{opacity:1}},0);')
    else:
        title_js(J, i, "z", n, b)
    if h == "bill":
        J(f'tl.fromTo("#z{i}card",{{opacity:0,y:60,rotation:-3}},{{opacity:1,y:0,rotation:0,duration:0.6,ease:"back.out(1.6)"}},{b + 0.15:.3f});')
        for k in range(len(cfg["rows"])):
            J(f'tl.fromTo("#z{i}r{k}",{{opacity:0,x:-30}},{{opacity:1,x:0,duration:0.35,ease:"power3.out"}},{b + 0.45 + 0.2 * k:.3f});')
        tv = int("".join(c for c in cfg["total"] if c.isdigit()))
        J(f'(()=>{{const el=document.getElementById("z{i}tot"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{tv},duration:1.0,ease:"power2.out",onUpdate:()=>{{el.textContent="RM"+Math.round(o.v).toLocaleString("en-US");}}}},{b + 0.8:.3f});}})();')
        ta = word_time(s, cfg.get("alert_cue", "membebankan"), b + 1.6)
        J(f'tl.set("#z{i}alert",{{opacity:0}},{b:.3f});')
        J(f'tl.fromTo("#z{i}alert",{{opacity:0,scale:2.4,rotation:-14}},{{opacity:1,scale:1,rotation:-8,duration:0.25,ease:"power4.in"}},{ta:.3f});')
        J(f'tl.fromTo("#z{i}card",{{x:0}},{{x:8,duration:0.05,ease:"none",yoyo:true,repeat:5}},{ta + 0.25:.3f});')
    elif h == "problems":
        ts = svc_cues(s, cfg, "rows", 2)
        for k, t in enumerate(ts):
            J(f'tl.fromTo("#z{i}r{k}",{{opacity:0,x:140,scale:0.9}},{{opacity:1,x:0,scale:1,duration:0.4,ease:"power3.out"}},{t - 0.1:.3f});')
            if cfg.get("rows_swap") and k + 1 < len(ts):  # one row at a time: the previous row slides out
                J(f'tl.to("#z{i}r{k}",{{opacity:0,x:-140,duration:0.3,ease:"power2.in"}},{ts[k + 1] - 0.3:.3f});')
    elif h == "service":
        for k, t in enumerate(svc_cues(s, cfg, "options", 1)):
            J(f'tl.fromTo("#z{i}o{k}",{{opacity:0,y:80,rotationX:60}},{{opacity:1,y:0,rotationX:0,duration:0.6,ease:"back.out(1.6)"}},{t - 0.15:.3f});')
    elif h == "option":
        J(f'tl.fromTo("#z{i}card",{{opacity:0,y:50,scale:0.95}},{{opacity:1,y:0,scale:1,duration:0.5,ease:"power3.out"}},{b + 0.3:.3f});')
        for k, t in enumerate(svc_cues(s, cfg, "rows", 1)):
            J(f'tl.fromTo("#z{i}r{k}",{{opacity:0.15,x:-30}},{{opacity:1,x:0,duration:0.35,ease:"power3.out"}},{t - 0.05:.3f});')
    elif h == "trust":
        J(f'(()=>{{const el=document.getElementById("z{i}num"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{cfg["years"]},duration:1.2,ease:"power2.out",onUpdate:()=>{{el.textContent=Math.round(o.v);}}}},{word_time(s, cfg.get("years_cue", "lima"), b + 1.2) - 0.3:.3f});}})();')
        for k, t in enumerate(svc_cues(s, cfg, "tags", 1)):
            J(f'tl.fromTo("#z{i}t{k}",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.35,ease:"power3.out"}},{t - 0.05:.3f});')
        for k in range(len(cfg.get("grid", []))):
            J(f'tl.fromTo("#z{i}g{k}",{{opacity:0,scale:0.8}},{{opacity:1,scale:1,duration:0.45,ease:"back.out(1.6)"}},{b + 0.4 + 0.12 * k:.3f});')


def process_html(i, cfg):
    """Ending variant A: numbered process steps, joined by a line that fills as each step is spoken."""
    title = cfg.get("title", "PROSES MUDAH")
    q = "".join(f'<span id="p{i}q{k}" class="qw">{esc(w)}</span> ' for k, w in enumerate(title.split()))
    rows = "".join(f'<div id="p{i}r{k}" class="srow"><span id="p{i}n{k}" class="sn">{k + 1}</span><span class="st">{esc(t)}</span></div>'
                   for k, (t, _) in enumerate(cfg["steps"]))
    return f'''<div class="cta">
          <div class="ctaq">{q.strip()}</div>
          <div id="p{i}rule" class="rule"></div>
          <div id="p{i}panel" class="steps"><div class="sline"><div id="p{i}fill" class="sfill"></div></div>{rows}</div>
        </div>'''


def process_js(J, s, cfg):
    b, i = s["start"], s["i"]
    title = cfg.get("title", "PROSES MUDAH")
    for k in range(len(title.split())):
        J(f'tl.fromTo("#p{i}q{k}",{{opacity:0,y:40,scale:1.1}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"power3.out"}},{b + 0.1 + 0.12 * k:.3f});')
    J(f'tl.fromTo("#p{i}rule",{{scaleX:0}},{{scaleX:1,duration:0.5,ease:"power3.out"}},{b + 0.5:.3f});')
    J(f'tl.fromTo("#p{i}panel",{{opacity:0}},{{opacity:1,duration:0.4,ease:"power2.out"}},{b + 0.4:.3f});')
    ts = step_times(s, cfg)
    n = len(ts)
    for k, t in enumerate(ts):
        J(f'tl.fromTo("#p{i}r{k}",{{opacity:0.25,x:-30}},{{opacity:1,x:0,duration:0.35,ease:"power3.out"}},{t:.3f});')
        J(f'tl.fromTo("#p{i}n{k}",{{scale:0.6,backgroundColor:"rgba(255,255,255,.15)"}},{{scale:1,backgroundColor:"{"#25D366" if k == n - 1 else "#e2232d"}",duration:0.35,ease:"back.out(2.2)"}},{t + 0.05:.3f});')
        if k:
            J(f'tl.to("#p{i}fill",{{scaleY:{k / (n - 1):.3f},duration:0.3,ease:"power2.out"}},{t - 0.05:.3f});')
    J(f'tl.set("#p{i}fill",{{scaleY:0}},{b:.3f});')


def cta2_html(i, cfg):
    """Ending variant B: promo deposit + documents + WhatsApp card."""
    docs = "".join(f'<span id="d{i}c{k}" class="dchip">{esc(d)}</span>' for k, d in enumerate(cfg["docs"]))
    note = (f'<div id="c2note" class="c2note"><b>{esc(cfg["note"][0])}</b><span>{esc(cfg["note"][1])}</span></div>' if cfg.get("note") else "")
    return f'''<div class="cta">
          <div class="line label c2lab"><span id="c2lab" class="pearl">{esc(cfg["promo_label"])}</span></div>
          <div class="line price c2price"><span id="c2price" class="red">{esc(cfg["promo_price"])}</span></div>
          <div id="c2docs" class="c2docs"><span class="dlab">DOKUMEN:</span>{docs}</div>
          <div id="ct_card" class="ccard c2card">
            <div id="ct_icon" class="cicon"><svg viewBox="0 0 48 48" width="62" height="62" aria-hidden="true"><circle cx="24" cy="23" r="16" fill="none" stroke="#fff" stroke-width="3.6"/><path d="M11 39 L13.5 31 L19 35.5 Z" fill="#fff"/><path d="M18.5 16.5c1.2-1 2.4-.9 3 .4l1.2 2.6c.4.9.1 1.7-.7 2.3l-.9.7c.9 2 2.5 3.6 4.5 4.6l.7-.9c.6-.8 1.4-1.1 2.3-.7l2.6 1.2c1.3.6 1.4 1.8.4 3-1.4 1.6-3.4 2-5.6 1-4.3-2-7.6-5.3-9.6-9.6-1-2.2-.6-4.2 1-5.6z" fill="#fff"/></svg><div id="ct_ring" class="ring"></div><div id="ct_ring2" class="ring"></div></div>
            <div class="ctext">
              <div class="cnum"><span id="ct_n1" class="nw">{CTA["phone"].split()[0]}</span> <span id="ct_n2" class="nw">{CTA["phone"].split()[1]}</span></div>
              <div id="ct_meta" class="cmeta">{esc(CTA["meta"])}</div>
            </div>
            <div id="ct_glint" class="glint"></div>
          </div>{note}
        </div>'''


def cta2_js(J, s, cfg):
    b = s["start"]
    w = {x["display"].rstrip(".,"): x["t0"] for x in s["words"]}
    n1, n2 = (w[x] for x in CTA["phone"].split())
    val = int("".join(ch for ch in cfg["promo_price"] if ch.isdigit()))
    J(f'tl.fromTo("#c2lab",{{yPercent:110}},{{yPercent:0,duration:0.5,ease:"power3.out"}},{b + 0.1:.3f});')
    J(f'tl.fromTo("#c2price",{{yPercent:110,scale:0.9,opacity:0}},{{yPercent:0,scale:1,opacity:1,duration:0.5,ease:"back.out(1.5)"}},{b + 0.45:.3f});')
    J(f'(()=>{{const el=document.getElementById("c2price"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{val},duration:0.9,ease:"power2.out",onUpdate:()=>{{el.textContent="RM"+Math.round(o.v).toLocaleString("en-US");}}}},{b + 0.45:.3f});}})();')
    J(f'tl.fromTo("#s{s["i"]}cam",{{scale:1.035}},{{scale:1,duration:0.4,ease:"power3.out"}},{b + 1.35:.3f});')
    J(f'tl.fromTo("#c2docs",{{opacity:0}},{{opacity:1,duration:0.3}},{b + 1.4:.3f});')
    for k in range(len(cfg["docs"])):
        J(f'tl.fromTo("#d{s["i"]}c{k}",{{opacity:0,y:20,scale:0.8}},{{opacity:1,y:0,scale:1,duration:0.35,ease:"back.out(2)"}},{b + 1.5 + 0.25 * k:.3f});')
    J(f'tl.fromTo("#ct_card",{{opacity:0,y:50,scale:0.94}},{{opacity:1,y:0,scale:1,duration:0.6,ease:"back.out(1.4)"}},{min(b + 2.2, n1 - 0.6):.3f});')
    J(f'tl.fromTo("#ct_n1",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.3,ease:"power3.out"}},{n1 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_n2",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.3,ease:"power3.out"}},{n2 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_ring",{{scale:1,opacity:0.85}},{{scale:1.9,opacity:0,duration:0.9,ease:"power2.out"}},{n1 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_ring2",{{scale:1,opacity:0.85}},{{scale:1.9,opacity:0,duration:0.9,ease:"power2.out"}},{n2 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_meta",{{opacity:0}},{{opacity:1,duration:0.5,ease:"power2.out"}},{n2 + 0.6:.3f});')
    J(f'tl.fromTo("#ct_glint",{{x:-220}},{{x:1000,duration:0.8,ease:"power2.inOut"}},{n2 + 1.2:.3f});')
    if cfg.get("note"):  # soft reminder (e.g. deposit required) lands on its cue word
        tn = next((x["t0"] for x in s["words"] if x["display"].strip(".,!?").lower() == cfg["note"][2].lower()), b + 2.0)
        J(f'tl.fromTo("#c2note",{{opacity:0,y:30,scale:0.95}},{{opacity:1,y:0,scale:1,duration:0.45,ease:"back.out(1.6)"}},{tn - 0.05:.3f});')


WA_ICON = ('<svg viewBox="0 0 48 48" width="58" height="58" aria-hidden="true"><circle cx="24" cy="23" r="16" fill="none" stroke="#fff" stroke-width="3.6"/>'
           '<path d="M11 39 L13.5 31 L19 35.5 Z" fill="#fff"/><path d="M18.5 16.5c1.2-1 2.4-.9 3 .4l1.2 2.6c.4.9.1 1.7-.7 2.3l-.9.7c.9 2 2.5 3.6 4.5 4.6l.7-.9c.6-.8 1.4-1.1 2.3-.7l2.6 1.2c1.3.6 1.4 1.8.4 3-1.4 1.6-3.4 2-5.6 1-4.3-2-7.6-5.3-9.6-9.6-1-2.2-.6-4.2 1-5.6z" fill="#fff"/></svg>')

POSTER_CSS = """
      #poster { position: absolute; inset: 0; pointer-events: none; font-family: var(--font-display); color: #fff; }
      #poster .pb { position: absolute; }
      #poster .sk { transform: skewX(-12deg); }
      #poster .un { display: block; transform: skewX(12deg); }
      .p-top { left: -40px; right: 40px; top: 120px; height: 300px; background: linear-gradient(100deg, #8d0b12 0%, #e2232d 45%, #b3121b 100%);
               border-bottom: 10px solid #f5c400; box-shadow: 0 14px 30px rgba(0,0,0,.55); }
      .p-top .t { position: absolute; left: 90px; right: 30px; top: 30px; text-align: center; font-weight: 800; font-size: 96px; line-height: 1.2; white-space: nowrap;
                  font-style: italic; letter-spacing: -1px; text-shadow: 0 5px 0 rgba(0,0,0,.35), 0 8px 18px rgba(0,0,0,.4); }
      .p-mod { left: 30px; right: 30px; top: 440px; height: 200px; background: linear-gradient(180deg, #1c1f26, #07080b);
               border: 4px solid #c9ced5; box-shadow: 0 14px 30px rgba(0,0,0,.6); }
      .p-mod .t { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; gap: 30px; font-weight: 800; font-style: italic; }
      .p-mod .a { font-size: 112px; background: linear-gradient(180deg, #ffffff 0%, #e4e7eb 45%, #9aa0a9 60%, #f1f3f5 100%);
                  -webkit-background-clip: text; background-clip: text; color: transparent; }
      .p-mod .b { font-size: 160px; color: #fff; letter-spacing: -2px; }
      .p-ex { left: 40px; right: 60px; top: 650px; height: 112px; background: linear-gradient(100deg, #b3121b, #e2232d 60%, #8d0b12);
              box-shadow: 0 10px 24px rgba(0,0,0,.5); }
      .p-ex .t { position: absolute; left: 34px; top: 16px; font-weight: 800; font-style: italic; font-size: 60px; white-space: nowrap; }
      .p-yr { right: 60px; top: 650px; height: 112px; width: 230px; background: #f5c400; }
      .p-yr .t { position: absolute; inset: 0; text-align: center; top: 12px; font-weight: 800; font-style: italic; font-size: 72px; color: #111; }
      .p-col { right: 40px; top: 800px; padding: 12px 34px 14px; background: #0b0d12; border: 4px solid #fff; box-shadow: 0 8px 20px rgba(0,0,0,.6); }
      .p-col .t { font-weight: 800; font-size: 40px; line-height: 1.1; text-align: center; }
      .p-box { top: 1395px; width: 500px; height: 280px; }
      .p-box.l { left: 30px; } .p-box.r { right: 30px; }
      .p-box .lab { position: absolute; left: 70px; right: 70px; top: 0; height: 100px; background: #0b0d12; border: 3px solid #c9ced5; z-index: 2;
                    box-shadow: 0 8px 18px rgba(0,0,0,.55); }
      .p-box .lab .t { position: absolute; inset: 0; text-align: center; top: 10px; font-weight: 800; font-size: 60px; }
      .p-box .val { position: absolute; left: 0; right: 0; top: 66px; height: 214px; background: linear-gradient(180deg, #e2232d 0%, #a50e17 100%);
                    border: 4px solid #ff6b72; box-shadow: 0 14px 30px rgba(0,0,0,.6); }
      .p-box .val .t { position: absolute; inset: 0; top: 52px; text-align: center; font-weight: 800; white-space: nowrap;
                       text-shadow: 0 5px 0 rgba(0,0,0,.35), 0 8px 18px rgba(0,0,0,.4); }
      .p-box .rm { font-size: 66px; margin-right: 12px; } .p-box .num { font-size: 112px; letter-spacing: -2px; }
      .p-wa { left: 60px; right: 60px; top: 1712px; height: 120px; border-radius: 60px; background: rgba(11,13,18,.92); border: 4px solid #25D366;
              display: flex; align-items: center; justify-content: center; gap: 22px; box-shadow: 0 10px 26px rgba(0,0,0,.6); }
      .p-wa .ic { width: 84px; height: 84px; border-radius: 50%; background: #25D366; display: flex; align-items: center; justify-content: center; }
      .p-wa .t { font-weight: 800; font-size: 66px; letter-spacing: 1px; }
      .p-wa .s { font-weight: 700; font-size: 34px; color: #25D366; margin-right: 6px; }
"""


HUD_CSS = """
      #hud { position: absolute; inset: 0; pointer-events: none; font-family: var(--font-display); color: #fff; }
      #hud .ttl { position: absolute; left: 0; right: 0; top: 150px; text-align: center; }
      #hud .ttl::before { content: ""; position: absolute; left: 80px; right: 80px; top: -30px; bottom: -20px; z-index: -1;
                          background: radial-gradient(ellipse 50% 50% at 50% 50%, rgba(11,13,18,.7), rgba(11,13,18,0) 100%); }
      #hud .mdl { position: relative; display: inline-block; overflow: hidden; font-weight: 800; font-size: 88px; line-height: 1.2; padding: 0 10px 6px; letter-spacing: -1px;
                  background: linear-gradient(180deg, #ffffff 0%, #e9ecef 45%, #a3a9b2 60%, #f4f6f8 100%); -webkit-background-clip: text; background-clip: text; color: transparent;
                  filter: drop-shadow(0 3px 4px rgba(0,0,0,.6)) drop-shadow(0 6px 14px rgba(0,0,0,.45)); }
      #hud .brand { font-family: var(--font-label); font-weight: 800; font-size: 36px; letter-spacing: 12px; color: #fff; text-shadow: 0 1px 2px rgba(0,0,0,.9), 0 2px 10px rgba(0,0,0,.8); margin-bottom: 4px; }
      #hud .shn { position: absolute; top: 0; left: 0; width: 140px; height: 100px; transform: skewX(-20deg);
                  background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.55), rgba(255,255,255,0)); mix-blend-mode: overlay; }
      #hud .var { margin-top: 6px; font-family: var(--font-label); font-weight: 700; font-size: 30px; letter-spacing: 6px; color: #fff;
                  text-shadow: 0 1px 2px rgba(0,0,0,.9), 0 2px 10px rgba(0,0,0,.8); }
      #hud .pill { display: inline-block; margin-top: 16px; padding: 8px 26px 10px; border-radius: 40px; background: #e2232d;
                   font-weight: 800; font-size: 30px; letter-spacing: 2px; box-shadow: 0 6px 18px rgba(226,35,45,.45); }
      #hud .pill.big { font-size: 50px; padding: 8px 40px 12px; letter-spacing: 3px; margin-top: 14px; }
      #hud .psub { display: table; margin: 10px auto 0; padding: 4px 18px 6px; border-radius: 20px; background: rgba(11,13,18,.78); font-weight: 800; font-size: 28px; letter-spacing: 4px; color: #fff; text-shadow: 0 1px 2px rgba(0,0,0,.9), 0 2px 10px rgba(0,0,0,.8); }
      #hud .cards { position: absolute; left: 70px; right: 70px; top: 1340px; display: flex; gap: 30px; }
      #hud .crd { flex: 1; height: 150px; border-radius: 26px; background: rgba(11,13,18,.74); border: 2px solid rgba(255,255,255,.22);
                  position: relative; overflow: hidden; box-shadow: 0 12px 30px rgba(0,0,0,.5); }
      #hud .crd::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 10px; background: #e2232d; }
      #hud .crd .l { position: absolute; left: 36px; top: 20px; font-family: var(--font-label); font-weight: 700; font-size: 26px; letter-spacing: 5px; color: #c9ced5; }
      #hud .crd .v { position: absolute; left: 34px; top: 54px; font-weight: 800; font-size: 66px; line-height: 1.1; white-space: nowrap; }
      #hud .crd .v small { font-size: 38px; margin-right: 6px; color: #ff4b55; }
      #hud .slam { position: absolute; inset: 0; }
      #hud .slam .sdk { position: absolute; inset: 0; background: radial-gradient(ellipse 70% 45% at 50% 50%, rgba(11,13,18,.82), rgba(11,13,18,.55)); }
      #hud .slam .sbox { position: absolute; left: 90px; right: 90px; top: 640px; height: 520px; border-radius: 40px; overflow: hidden; text-align: center;
                         background: linear-gradient(180deg, #e2232d 0%, #9e0d16 100%); border: 4px solid #ff6b72; box-shadow: 0 30px 80px rgba(226,35,45,.45), 0 20px 50px rgba(0,0,0,.6); }
      #hud .slam .sl1 { margin-top: 56px; font-family: var(--font-label); font-weight: 800; font-size: 54px; letter-spacing: 14px; }
      #hud .slam .sl2 { margin-top: 6px; font-weight: 800; font-size: 190px; line-height: 1.05; letter-spacing: -4px; text-shadow: 0 8px 0 rgba(0,0,0,.25), 0 14px 30px rgba(0,0,0,.35); }
      #hud .slam .sl2 small { font-size: 90px; margin-right: 10px; letter-spacing: 0; }
      #hud .slam .sl3 { display: inline-block; margin-top: 14px; padding: 8px 34px 12px; border-radius: 40px; background: #fff; color: #b3121b; font-weight: 800; font-size: 46px; letter-spacing: 6px; }
      #hud .slam .slsh { position: absolute; top: -40px; left: 0; width: 160px; height: 640px; transform: skewX(-20deg);
                         background: linear-gradient(90deg, rgba(255,255,255,0), rgba(255,255,255,.35), rgba(255,255,255,0)); }
      #hud .dsk { position: absolute; inset: 0; opacity: 0; background: radial-gradient(ellipse 75% 32% at 50% 50%, rgba(11,13,18,.78), rgba(11,13,18,0) 100%); }
      #hud .drop { position: absolute; left: 0; right: 0; top: 760px; text-align: center; opacity: 0; }
      #hud .drop .dl { display: inline-block; padding: 8px 40px 12px; border-radius: 40px; background: #e2232d; font-weight: 800; font-size: 50px; letter-spacing: 10px;
                       box-shadow: 0 8px 24px rgba(226,35,45,.5); }
      #hud .drop .dv { margin-top: 4px; font-weight: 800; font-size: 210px; line-height: 1.1; letter-spacing: -4px; white-space: nowrap; color: #fff;
                       -webkit-text-stroke: 4px #e2232d; paint-order: stroke fill; text-shadow: 0 6px 0 rgba(0,0,0,.35), 0 14px 40px rgba(0,0,0,.75); }
      #hud .drop .dv small { font-size: 100px; margin-right: 10px; letter-spacing: 0; color: #ff4b55; -webkit-text-stroke: 3px #fff; }
      #hud .drop .dring { position: absolute; left: 50%; top: 55%; width: 700px; height: 700px; margin: -350px 0 0 -350px; border-radius: 50%;
                          border: 10px solid rgba(255,255,255,.9); opacity: 0; }
      #hud .glow { position: absolute; inset: 0; border-radius: 26px; border: 3px solid #e2232d; box-shadow: inset 0 0 30px rgba(226,35,45,.5), 0 0 30px rgba(226,35,45,.6); opacity: 0; }
"""


SCENES_HUD = []


def hud_html(total):
    H = HUD
    cards = ""
    for k, (lab, val) in enumerate(H["cards"]):
        num = val.replace("RM", "").strip()
        cards += (f'<div id="hc{k}" class="crd"><div class="l">{esc(lab)}</div>'
                  f'<div class="v"><small>RM</small><span id="hv{k}">{esc(num)}</span></div><div id="hg{k}" class="glow"></div></div>')
    return (f'<div id="hud" class="clip" data-start="0" data-duration="{total}" data-track-index="3" data-track-kind="graphics" '
            f'data-layout-allow-safe-zone style="z-index:30">'
            + slam_html() + f'<div class="ttl">' + (f'<div class="brand">{esc(H["brand"])}</div>' if H.get("brand") else "") + f'<div id="hm" class="mdl">{esc(H["model"])}</div><div id="hs" class="shn"></div>'
            + (f'<div id="hvar" class="var">{esc(H["variant"])}</div>' if H.get("variant") else '') + f'<div id="hp" class="pill{' big' if H.get('pill_big') else ''}">{esc(H["pill"])}</div>'
            + (f'<div id="hps" class="psub">{esc(H["pill_sub"])}</div>' if H.get("pill_sub") else "") + '</div>'
            + drops_html() + f'<div class="cards">{cards}</div></div>')


def dropped():
    """Cards that drop in from the centre on the voice: {card index: (scene, offset)}."""
    return {s["cfg"]["hud_drop"]: s for s in SCENES_HUD if s["cfg"].get("hud_drop") is not None}


def drops_html():
    out = ""
    for k in dropped():
        lab, val = HUD["cards"][k]
        lab = HUD.get("drop_labels", {}).get(str(k), lab)
        out += (f'<div id="hd{k}" class="drop"><div class="dl">{esc(lab)}</div>'
                f'<div class="dv"><small>RM</small><span id="hdv{k}">{esc(val.replace("RM", "").strip())}</span></div><div id="hdr{k}" class="dring"></div></div>')
    return ('<div id="hdk" class="dsk" data-layout-ignore></div>' + out) if out else ""


def slam_html():
    sl = HUD.get("slam")
    if not sl:
        return ""
    return (f'<div id="hsl" class="slam"><div class="sdk"></div><div class="sbox"><div class="sl1">{esc(sl[0])}</div>'
            f'<div class="sl2"><small>RM</small>{esc(sl[1].replace("RM", "").strip())}</div><div class="sl3">{esc(sl[2])}</div>'
            f'<div id="hslsh" class="slsh"></div></div></div>')


def hud_js(J, scenes):
    """Title is up at frame 0 (thumbnail) with a light punch; cards rise in and count up; each card glows when spoken."""
    ta = HUD.get("title_at", 0)
    if ta:  # title words land on the voice: pill on "sambung bayar", model on "X50"
        pa = HUD.get("pill_at", ta)
        J(f'tl.fromTo("#hp",{{scale:0.4,opacity:0}},{{scale:1,opacity:1,duration:0.45,ease:"back.out(2.2)"}},{pa:.3f});')
        if HUD.get("pill_sub"):
            J(f'tl.fromTo("#hps",{{y:14,opacity:0}},{{y:0,opacity:1,duration:0.4,ease:"power3.out"}},{pa + 0.25:.3f});')
        J(f'tl.fromTo("#hm",{{scale:1.6,opacity:0}},{{scale:1,opacity:1,duration:0.5,ease:"expo.out"}},{ta:.3f});')
        J(f'tl.fromTo("#hvar",{{y:16,opacity:0}},{{y:0,opacity:1,duration:0.4,ease:"power3.out"}},{ta + 0.2:.3f});')
    else:
        J('tl.fromTo("#hm",{scale:1.08},{scale:1,duration:0.45,ease:"power3.out"},0);')
        J('tl.fromTo("#hp",{scale:0.9},{scale:1,duration:0.4,ease:"back.out(2)"},0.1);')
    if HUD.get("slam"):  # frame 0 = big DEPOSIT RM13,000 (thumbnail), then it flies down into the deposit card
        su = HUD.get("slam_until", 2.2)
        J('tl.fromTo("#hsl .sbox",{scale:1.1},{scale:1,duration:0.5,ease:"expo.out"},0);')
        J('tl.fromTo("#hslsh",{x:-500},{x:900,duration:0.8,ease:"power2.inOut"},0.45);')
        J(f'tl.to("#hsl .sbox",{{y:560,scale:0.45,opacity:0,duration:0.45,ease:"power3.in"}},{su:.3f});')
        J(f'tl.to("#hsl .sdk",{{opacity:0,duration:0.45}},{su:.3f});')
        J(f'tl.set("#hsl",{{visibility:"hidden"}},{su + 0.5:.3f});')
    total = scenes[-1]["end"]
    t = 1.0
    while t < total - 1:  # a light sweep across the model name every 6 s
        J(f'tl.fromTo("#hs",{{x:180,opacity:1}},{{x:900,opacity:1,duration:0.9,ease:"power2.inOut",immediateRender:false}},{t:.3f});')
        t += 6.0
    J('tl.set("#hs",{opacity:0},0);')
    c0 = HUD.get("slam_until", 0.6) + 0.2 if HUD.get("slam") else 0.8
    drops = dropped()
    for k, s in drops.items():  # value slams into the centre on the voice, holds, then flies down into its card
        b = s["start"] + s["cfg"].get("hud_drop_at", 0.15)
        hold = s["cfg"].get("hud_drop_hold", 1.7)
        n = int("".join(ch for ch in HUD["cards"][k][1] if ch.isdigit()))
        J(f'(()=>{{const sc=document.getElementById("hud").getBoundingClientRect().width/1080||1,a=document.getElementById("hd{k}").querySelector(".dv").getBoundingClientRect(),'
          f'c=document.getElementById("hc{k}").getBoundingClientRect();'
          f'tl.to("#hd{k}",{{x:((c.left+c.width/2)-(a.left+a.width/2))/sc,y:((c.top+c.height/2)-(a.top+a.height/2))/sc,scale:0.3,opacity:0,duration:0.45,ease:"power3.in"}},{b + hold:.3f});}})();')
        J(f'tl.set("#hc{k}",{{opacity:0}},0);')
        J(f'tl.fromTo("#hdk",{{opacity:0}},{{opacity:1,duration:0.25,immediateRender:false}},{b:.3f});')
        J(f'tl.to("#hdk",{{opacity:0,duration:0.4}},{b + hold:.3f});')
        J(f'tl.fromTo("#hd{k}",{{opacity:0,scale:2.6,y:-60}},{{opacity:1,scale:1,y:0,duration:0.3,ease:"power4.in",immediateRender:false}},{b:.3f});')
        J(f'tl.fromTo("#hd{k}",{{scale:1}},{{scale:1.06,duration:0.12,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{b + 0.3:.3f});')
        J(f'tl.fromTo("#hdr{k}",{{scale:0.3,opacity:0.9}},{{scale:1.6,opacity:0,duration:0.6,ease:"power2.out",immediateRender:false}},{b + 0.3:.3f});')
        J(f'(()=>{{const el=document.getElementById("hdv{k}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{n},duration:0.7,ease:"power2.out",immediateRender:false,'
          f'onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{b + 0.2:.3f});}})();')
        J(f'tl.fromTo("#hd{k}",{{scale:1}},{{scale:1.04,duration:0.4,ease:"sine.inOut",yoyo:true,repeat:1,immediateRender:false}},{b + 0.75:.3f});')
        J(f'tl.fromTo("#hc{k}",{{opacity:0,scale:1.25}},{{opacity:1,scale:1,duration:0.35,ease:"back.out(2)",immediateRender:false}},{b + hold + 0.3:.3f});')
        J(f'tl.fromTo("#hg{k}",{{opacity:0}},{{opacity:1,duration:0.2,immediateRender:false}},{b + hold + 0.3:.3f});')
        J(f'tl.to("#hg{k}",{{opacity:0,duration:0.6}},{b + hold + 1.4:.3f});')
    for k, (lab, val) in enumerate(HUD["cards"]):
        if k in drops:
            continue
        at = c0 + 0.15 * k
        J(f'tl.fromTo("#hc{k}",{{y:80,opacity:0}},{{y:0,opacity:1,duration:0.55,ease:"back.out(1.6)"}},{at:.3f});')
        n = int("".join(ch for ch in val if ch.isdigit()))
        J(f'(()=>{{const el=document.getElementById("hv{k}"),o={{v:0}};tl.fromTo(o,{{v:0}},{{v:{n},duration:1.0,ease:"power2.out",'
          f'onUpdate:()=>{{el.textContent=Math.round(o.v).toLocaleString("en-US");}}}},{at + 0.1:.3f});}})();')
    for s in scenes:
        k = s["cfg"].get("hud_pulse")
        if k is None:
            continue
        b = s["start"] + s["cfg"].get("hud_pulse_at", 0.25)
        J(f'tl.fromTo("#hc{k}",{{scale:1}},{{scale:1.07,duration:0.25,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{b:.3f});')
        J(f'tl.fromTo("#hg{k}",{{opacity:0}},{{opacity:1,duration:0.25,immediateRender:false}},{b:.3f});')
        J(f'tl.to("#hg{k}",{{opacity:0,duration:0.6}},{s["end"] - 0.3:.3f});')
    for s in scenes:
        if s["cfg"].get("hud_pill_pulse"):
            b = s["start"] + 0.3
            J(f'tl.fromTo("#hp",{{scale:1}},{{scale:1.1,duration:0.22,ease:"power2.out",yoyo:true,repeat:1,immediateRender:false}},{b:.3f});')


def poster_html(total):
    """Static poster: banners at the top, colour tag, two price boxes and a WhatsApp bar (no tweens at all)."""
    P = POSTER
    top = "<br>".join(esc(x) for x in P["top"])
    rm = lambda v: f'<span class="rm">RM</span><span class="num">{esc(v.replace("RM", "").strip())}</span>'
    boxes = ""
    for side, (lab, val) in zip(("l", "r"), P["boxes"]):
        boxes += (f'<div class="pb p-box {side}"><div class="lab sk"><div class="t un">{esc(lab)}</div></div>'
                  f'<div class="val sk"><div class="t un">{rm(val)}</div></div></div>')
    col = f'<div class="pb p-col sk"><div class="t un">{"<br>".join(esc(x) for x in P["colour"])}</div></div>' if P.get("colour") else ""
    return (f'<div id="poster" class="clip" data-start="0" data-duration="{total}" data-track-index="3" data-track-kind="graphics" '
            f'data-layout-allow-safe-zone data-layout-allow-overflow style="z-index:30">'
            f'<div class="pb p-top sk"><div class="t un">{top}</div></div>'
            f'<div class="pb p-mod sk"><div class="t un"><span class="a">{esc(P["brand"])}</span><span class="b">{esc(P["model"])}</span></div></div>'
            f'<div class="pb p-ex sk"><div class="t un">{esc(P["variant"])}</div></div>'
            f'<div class="pb p-yr sk"><div class="t un">{esc(P["year"])}</div></div>'
            f'{col}{boxes}'
            f'<div class="pb p-wa"><div class="ic">{WA_ICON}</div><div class="t"><span class="s">WHATSAPP</span>{esc(CTA["phone"])}</div></div>'
            f'</div>')


def cta_html(i):
    c = CTA
    return f'''<div class="cta">
          <div class="line hero-s ctaq2"><span id="ct_q" class="pearl">{esc(c["sub"])}</span></div>
          <div id="ct_rule" class="rule"></div>
          <div class="line label ctas"><span id="ct_sub" class="pearl">{esc(c["title"])}</span></div>
          <div id="ct_card" class="ccard">
            <div id="ct_icon" class="cicon"><svg viewBox="0 0 48 48" width="62" height="62" aria-hidden="true"><circle cx="24" cy="23" r="16" fill="none" stroke="#fff" stroke-width="3.6"/><path d="M11 39 L13.5 31 L19 35.5 Z" fill="#fff"/><path d="M18.5 16.5c1.2-1 2.4-.9 3 .4l1.2 2.6c.4.9.1 1.7-.7 2.3l-.9.7c.9 2 2.5 3.6 4.5 4.6l.7-.9c.6-.8 1.4-1.1 2.3-.7l2.6 1.2c1.3.6 1.4 1.8.4 3-1.4 1.6-3.4 2-5.6 1-4.3-2-7.6-5.3-9.6-9.6-1-2.2-.6-4.2 1-5.6z" fill="#fff"/></svg><div id="ct_ring" class="ring"></div><div id="ct_ring2" class="ring"></div></div>
            <div class="ctext">
              <div class="cnum"><span id="ct_n1" class="nw">{CTA["phone"].split()[0]}</span> <span id="ct_n2" class="nw">{CTA["phone"].split()[1]}</span></div>
              <div id="ct_meta" class="cmeta">{esc(c["meta"])}</div>
            </div>
            <div id="ct_glint" class="glint"></div>
          </div>
        </div>'''


def cta_js(J, s):
    b = s["start"]
    w = {x["display"].rstrip(".,"): x["t0"] for x in s["words"]}
    n1, n2 = (w[x] for x in CTA["phone"].split())
    J(f'tl.fromTo("#ct_q",{{yPercent:110}},{{yPercent:0,duration:0.55,ease:"power3.out"}},{b + 0.1:.3f});')
    J(f'tl.fromTo("#ct_rule",{{scaleX:0}},{{scaleX:1,duration:0.5,ease:"power3.out"}},{b + 0.4:.3f});')
    J(f'tl.fromTo("#ct_sub",{{yPercent:110}},{{yPercent:0,duration:0.5,ease:"power3.out"}},{b + 0.5:.3f});')
    J(f'tl.fromTo("#ct_card",{{opacity:0,y:50,scale:0.94}},{{opacity:1,y:0,scale:1,duration:0.6,ease:"back.out(1.4)"}},{min(b + 0.8, n1 - 0.6):.3f});')
    J(f'tl.fromTo("#ct_n1",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.3,ease:"power3.out"}},{n1 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_n2",{{opacity:0,y:20}},{{opacity:1,y:0,duration:0.3,ease:"power3.out"}},{n2 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_ring",{{scale:1,opacity:0.85}},{{scale:1.9,opacity:0,duration:0.9,ease:"power2.out"}},{n1 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_ring2",{{scale:1,opacity:0.85}},{{scale:1.9,opacity:0,duration:0.9,ease:"power2.out"}},{n2 - 0.05:.3f});')
    J(f'tl.fromTo("#ct_meta",{{opacity:0}},{{opacity:1,duration:0.5,ease:"power2.out"}},{n2 + 0.6:.3f});')
    J(f'tl.fromTo("#ct_glint",{{x:-220}},{{x:1000,duration:0.8,ease:"power2.inOut"}},{n2 + 1.2:.3f});')
    J(f'tl.fromTo("#ct_icon",{{scale:1}},{{scale:1.12,duration:0.18,ease:"power2.out",yoyo:true,repeat:1}},{n2 + 1.2:.3f});')


TEMPLATE = r"""<!doctype html>
<html lang="ms" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <title>KL AUTO SB - Proton X50 Sambung Bayar</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      @font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-SemiBold.ttf"); font-weight: 600; }
      @font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-Bold.ttf"); font-weight: 700; }
      @font-face { font-family: "Poppins"; src: url("assets/fonts/Poppins-ExtraBold.ttf"); font-weight: 800; }
      @font-face { font-family: "Montserrat"; src: url("assets/fonts/Montserrat.ttf"); font-weight: 100 900; }
      :root {
        --ground: #0b0d12; --pearl: #f6f5f1; --red: #e2232d;
        --silver-grad: linear-gradient(180deg, #f6f8fa 0%, #d9dde2 38%, #9aa0a9 52%, #c9ced5 70%, #eef1f4 100%);
        --font-display: "Poppins"; --font-label: "Montserrat";
      }
      * { margin: 0; padding: 0; box-sizing: border-box; }
      html, body { width: 1080px; height: 1920px; overflow: hidden; background: var(--ground); }
      #root { position: relative; width: 1080px; height: 1920px; overflow: hidden; background: var(--ground); font-family: var(--font-display); }
      .scene, .cam, .kb, .sub { position: absolute; inset: 0; }
      .scene { overflow: hidden; }
      .bg { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; }
      .full { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; }
      .card { position: absolute; left: -22px; top: 430px; width: 1124px; height: 843px; object-fit: cover;
              -webkit-mask-image: linear-gradient(180deg, transparent 0, #000 12%, #000 86%, transparent 100%);
                      mask-image: linear-gradient(180deg, transparent 0, #000 12%, #000 86%, transparent 100%); }
      .cta-card { left: 20px; top: 640px; width: 1040px; height: 780px; }
      .card-low { top: 640px; }
      .contain { position: absolute; left: 0; top: 240px; width: 1080px; height: 1440px; object-fit: contain; }
      .contain.hi { top: 110px; }
      .shade { position: absolute; inset: 0; z-index: 5;
               background: linear-gradient(180deg, rgba(11,13,18,.9) 0%, rgba(11,13,18,.78) 16%, rgba(11,13,18,.5) 26%, rgba(11,13,18,0) 36%,
                           rgba(11,13,18,0) 54%, rgba(11,13,18,.62) 63%, rgba(11,13,18,.72) 72%, rgba(11,13,18,.45) 100%); }
      .sweep { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; mix-blend-mode: screen;
               background: linear-gradient(105deg, transparent 42%, rgba(255,255,255,.16) 50%, transparent 58%); }
      .heads { position: absolute; left: 120px; top: 290px; width: 840px; text-align: center; z-index: 6; }
      .line { overflow: hidden; line-height: 1.12; }
      .line span { display: inline-block; filter: drop-shadow(0 6px 14px rgba(0,0,0,.6)); }
      .hero { font-weight: 800; font-size: 90px; letter-spacing: -0.01em; white-space: nowrap; }
      .hero-s { font-weight: 800; font-size: 66px; letter-spacing: -0.01em; white-space: nowrap; }
      .line.tag { margin-top: 16px; overflow: visible; }
      .tag span { font-weight: 700; font-size: 38px; letter-spacing: .06em; padding: 8px 26px; border-radius: 40px; background: var(--red); color: #fff; filter: none; box-shadow: 0 6px 18px rgba(0,0,0,.45); }
      .price { font-variant-numeric: tabular-nums; font-weight: 800; font-size: 176px; letter-spacing: -0.01em; line-height: 1.05; }
      .label { font-family: var(--font-label); font-weight: 700; font-size: 38px; letter-spacing: 0.1em; margin: 6px 0; }
      .pearl { color: #fff; }
      .silver, .red { color: #fff; }
      .price .red { text-shadow: 0 6px 30px rgba(0,0,0,.55); }
      #captions { position: absolute; inset: 0; pointer-events: none; }
      .grp { position: absolute; left: 0; top: 1096px; width: 1080px; padding: 0 170px; text-align: center;
             font-weight: 700; font-size: 48px; line-height: 1.42; color: #fff; opacity: 0; visibility: hidden; }
      .grp.cta-pos { top: 1140px; }
      .grp { text-wrap: balance; }
      .pill { display: inline; padding: 4px 20px 8px; border-radius: 16px; background: rgba(11,13,18,.62);
              -webkit-box-decoration-break: clone; box-decoration-break: clone;
              text-shadow: 0 2px 6px rgba(0,0,0,.6); }
      .grp .w { display: inline; }
      .grp .red, .grp .silver { color: #fff; }
      #bug { position: absolute; left: 64px; top: 186px; display: flex; align-items: center; gap: 14px; }
      #bug .bar { width: 8px; height: 38px; background: var(--red); }
      #bug .bt { font-weight: 700; font-size: 34px; letter-spacing: .12em; color: var(--pearl); }
      #fx { position: absolute; inset: 0; pointer-events: none; }
      #flash, #dip { position: absolute; inset: 0; opacity: 0; }
      #flash { background: #fff; }
      #leak { position: absolute; left: -500px; top: 0; width: 2080px; height: 1920px; opacity: 0; mix-blend-mode: screen;
              background: radial-gradient(ellipse 520px 900px at 40% 45%, rgba(255,176,96,.85), transparent 70%),
                          radial-gradient(ellipse 420px 700px at 62% 60%, rgba(255,96,120,.55), transparent 70%); }
      #dip { background: var(--ground); }
      .cta { position: absolute; inset: 0; text-align: center; z-index: 6; }
      .ctaq { position: absolute; top: 290px; left: 120px; width: 840px; font-weight: 800; font-size: 84px; line-height: 1.1; color: #fff; white-space: nowrap; }
      .qw { display: inline-block; filter: drop-shadow(0 6px 14px rgba(0,0,0,.6)); }
      .rule { position: absolute; top: 396px; left: 470px; width: 140px; height: 6px; background: var(--red); }
      .ctas { position: absolute; top: 412px; left: 120px; width: 840px; }
      .ctas.label { font-size: 36px; letter-spacing: .16em; white-space: nowrap; }
      .ctaq2 { position: absolute; top: 296px; left: 120px; width: 840px; }
      .checks { position: absolute; left: 50%; transform: translateX(-50%); top: 418px; width: max-content; max-width: 840px; white-space: nowrap; text-align: left; padding: 16px 34px; border-radius: 28px;
                background: rgba(11,13,18,.74); border: 2px solid rgba(255,255,255,.14); box-shadow: 0 16px 36px rgba(0,0,0,.5); }
      .crow { display: flex; align-items: center; gap: 22px; height: 70px; font-weight: 700; font-size: 42px; color: #fff;
              filter: drop-shadow(0 4px 12px rgba(0,0,0,.7)); }
      .checks.many .crow { height: 60px; font-size: 38px; }
      .ck { flex: 0 0 48px; height: 48px; border-radius: 24px; background: var(--red); display: flex; align-items: center; justify-content: center; }
      .steps { position: absolute; left: 50%; transform: translateX(-50%); top: 420px; width: max-content; max-width: 840px; white-space: nowrap;
               text-align: left; padding: 18px 36px 18px 30px; border-radius: 28px; background: rgba(11,13,18,.78);
               border: 2px solid rgba(255,255,255,.14); box-shadow: 0 16px 36px rgba(0,0,0,.5); }
      .sline { position: absolute; left: 55px; top: 52px; bottom: 52px; width: 4px; background: rgba(255,255,255,.18); border-radius: 2px; }
      .sfill { position: absolute; inset: 0; background: #e2232d; transform-origin: 50% 0; }
      .srow { position: relative; display: flex; align-items: center; gap: 22px; height: 74px; font-weight: 700; font-size: 38px; color: #fff; }
      .sn { flex: 0 0 52px; height: 52px; border-radius: 26px; display: flex; align-items: center; justify-content: center;
            font-weight: 800; font-size: 28px; color: #fff; background: rgba(255,255,255,.15); }
      .c2lab { position: absolute; top: 280px; left: 120px; width: 840px; }
      .c2lab.label { font-size: 42px; letter-spacing: .2em; }
      .c2price { position: absolute; top: 330px; left: 120px; width: 840px; }
      .c2price.price { font-size: 150px; }
      .c2docs { position: absolute; top: 548px; left: 60px; width: 960px; display: flex; gap: 10px; justify-content: center; align-items: center; }
      .dlab { font-family: var(--font-label); font-weight: 700; font-size: 26px; letter-spacing: .12em; color: #fff; filter: drop-shadow(0 2px 6px rgba(0,0,0,.7)); }
      .dchip { white-space: nowrap; font-weight: 700; font-size: 27px; color: #fff; padding: 8px 18px; border-radius: 30px; background: rgba(11,13,18,.72); border: 2px solid rgba(255,255,255,.3); }
      .ccard.c2card { top: 640px; }
      .c2note { position: absolute; top: 830px; left: 150px; width: 780px; padding: 18px 26px; border-radius: 26px; text-align: center;
                background: rgba(255,214,102,.94); color: #2a2208; box-shadow: 0 12px 30px rgba(0,0,0,.4); }
      .hnote { z-index: 9; }
      .sgrid { position: absolute; top: 420px; left: 40px; width: 1000px; display: grid; grid-template-columns: 1fr 1fr; gap: 22px; }
      .stile { position: relative; overflow: hidden; padding: 34px 26px 30px; border-radius: 28px; background: rgba(11,13,18,.9);
               border: 2px solid rgba(255,255,255,.14); box-shadow: 0 16px 36px rgba(0,0,0,.5); }
      .sbar2 { position: absolute; left: 0; top: 0; width: 100%; height: 8px; background: #e2232d; }
      .slab { font-weight: 700; font-size: 28px; letter-spacing: .14em; color: #b8bdc6; }
      .sval { margin-top: 8px; font-weight: 800; font-size: 56px; line-height: 1.05; color: #fff; }
      .hl { color: #ff3b45; text-shadow: 0 2px 4px rgba(0,0,0,.8), 0 0 18px rgba(0,0,0,.7); }
      .zq { white-space: normal; line-height: 1.12; font-size: 76px; }
      .bcard { position: absolute; top: 560px; left: 140px; width: 800px; padding: 30px 36px 26px; border-radius: 26px; background: #f6f5f1; color: #0b0d12;
               box-shadow: 0 24px 60px rgba(0,0,0,.6); }
      .bhead { font-weight: 800; font-size: 30px; letter-spacing: .12em; color: #6b7280; border-bottom: 2px dashed #c9ced5; padding-bottom: 14px; margin-bottom: 8px; }
      .brow, .btot { display: flex; justify-content: space-between; font-weight: 700; font-size: 34px; padding: 12px 0; }
      .btot { border-top: 3px solid #0b0d12; margin-top: 10px; font-weight: 800; }
      .btot b { color: #e2232d; font-size: 46px; }
      .balert { position: absolute; right: -10px; bottom: -78px; padding: 10px 26px; border: 7px solid #e2232d; border-radius: 14px; color: #e2232d;
                background: #fff; font-weight: 800; font-size: 40px; transform: rotate(-8deg); box-shadow: 0 10px 26px rgba(0,0,0,.35); }
      .plist { position: absolute; top: 560px; left: 60px; width: 960px; display: flex; flex-direction: column; gap: 22px; }
      .prow { display: flex; align-items: center; gap: 22px; padding: 22px 30px; border-radius: 24px; background: rgba(11,13,18,.9);
              border: 2px solid rgba(255,255,255,.16); font-weight: 800; font-size: 42px; color: #fff; box-shadow: 0 12px 30px rgba(0,0,0,.45); }
      .prow.pred { border-color: #e2232d; background: rgba(120,12,18,.9); }
      .pic { font-size: 46px; width: 64px; text-align: center; }
      .svw { position: absolute; top: 700px; left: 60px; width: 960px; display: flex; flex-direction: column; gap: 30px; perspective: 900px; }
      .svo { display: flex; align-items: center; gap: 30px; padding: 30px 40px; border-radius: 28px; box-shadow: 0 18px 44px rgba(0,0,0,.55); }
      .svo0 { background: #e2232d; color: #fff; } .svo1 { background: #f6f5f1; color: #0b0d12; }
      .svn { font-weight: 800; font-size: 80px; line-height: 1; opacity: .55; } .svt { font-weight: 800; font-size: 64px; letter-spacing: .02em; }
      .ocard { position: absolute; top: 480px; left: 50px; width: 980px; padding: 34px 36px 22px; border-radius: 30px; background: rgba(11,13,18,.92);
               box-shadow: 0 20px 50px rgba(0,0,0,.6); }
      .ocard-red { border: 3px solid #e2232d; } .ocard-white { border: 3px solid #f6f5f1; }
      .obadge { display: inline-block; padding: 10px 28px; border-radius: 40px; font-weight: 800; font-size: 36px; letter-spacing: .08em; margin-bottom: 14px; }
      .obadge-red { background: #e2232d; color: #fff; } .obadge-white { background: #f6f5f1; color: #0b0d12; }
      .orow { display: flex; align-items: center; gap: 18px; padding: 15px 0; font-weight: 700; font-size: 38px; line-height: 1.15; color: #fff; border-top: 1px solid rgba(255,255,255,.1); }
      .ock { flex-shrink: 0; display: inline-flex; width: 52px; height: 52px; border-radius: 26px; align-items: center; justify-content: center; font-size: 28px; }
      .ock-red { background: #e2232d; color: #fff; } .ock-white { background: #f6f5f1; color: #0b0d12; }
      .tbig { position: absolute; top: 470px; left: 0; width: 1080px; text-align: center; color: #fff; }
      .tnum { display: block; font-weight: 800; font-size: 300px; line-height: 1; color: #e2232d; text-shadow: 0 12px 40px rgba(0,0,0,.6); }
      .tunit { display: block; font-weight: 800; font-size: 64px; letter-spacing: .3em; }
      .ttag { position: absolute; top: 900px; left: 0; width: 1080px; text-align: center; font-weight: 800; font-size: 42px; color: #fff; letter-spacing: .06em; }
      .tdot { color: #e2232d; margin: 0 18px; }
      .tgrid { position: absolute; top: 1010px; left: 60px; width: 960px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
      .gt { height: 200px; border-radius: 18px; overflow: hidden; box-shadow: 0 10px 24px rgba(0,0,0,.5); border: 2px solid rgba(255,255,255,.15); }
      .gt img { width: 100%; height: 100%; object-fit: cover; display: block; }
      .disc { position: absolute; left: 0; width: 1080px; top: 1580px; text-align: center; font-weight: 600; font-size: 26px; color: rgba(255,255,255,.75); z-index: 9; }
      .abg { position: absolute; inset: 0; background: radial-gradient(ellipse 90% 60% at 50% 35%, #2a1214 0%, #13151b 55%, #07080b 100%); }
      .agrid { position: absolute; left: -60px; top: -60px; width: 1200px; height: 2100px; opacity: .07;
               background-image: linear-gradient(rgba(255,255,255,.9) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.9) 1px, transparent 1px);
               background-size: 90px 90px; }
      .astreak { position: absolute; left: 0; top: 380px; width: 1400px; height: 140px; margin-left: -160px; transform-origin: 50% 50%;
                 background: linear-gradient(90deg, transparent, rgba(226,35,45,.35), transparent); filter: blur(30px); rotate: -12deg; }
      .astreak.as2 { top: 1250px; background: linear-gradient(90deg, transparent, rgba(255,255,255,.12), transparent); rotate: 10deg; }
      .aglow { position: absolute; left: 0; right: 0; bottom: -200px; height: 600px; background: radial-gradient(ellipse 60% 50% at 50% 100%, rgba(226,35,45,.28), transparent 70%); }
      .acar { position: absolute; left: 140px; width: 800px; height: 284px; filter: drop-shadow(0 0 18px rgba(226,35,45,.35)); }
      .aroad { position: absolute; left: 0; width: 1080px; height: 8px; overflow: hidden; background: rgba(255,255,255,.08); }
      .adash { position: absolute; left: 0; top: 2px; width: 2400px; height: 4px;
               background: repeating-linear-gradient(90deg, rgba(255,255,255,.6) 0 60px, transparent 60px 120px); }
      .reel { position: absolute; inset: 0; z-index: 1; overflow: hidden; }
      .vwrap { position: absolute; top: 440px; left: 24px; width: 1032px; display: flex; gap: 22px; align-items: stretch; }
      .vcard { position: relative; flex: 1; padding: 30px 24px 20px; border-radius: 28px; background: rgba(11,13,18,.92);
               border: 2px solid rgba(255,255,255,.14); box-shadow: 0 18px 40px rgba(0,0,0,.5); }
      .vglow { position: absolute; inset: -3px; border-radius: 30px; border: 4px solid #25D366; box-shadow: 0 0 46px rgba(37,211,102,.55); }
      .vhead { font-weight: 800; font-size: 36px; letter-spacing: .06em; text-align: center; margin-bottom: 14px; }
      .vhl { color: #b8bdc6; } .vhr { color: #25D366; }
      .vrow { display: flex; gap: 14px; align-items: center; font-weight: 700; font-size: 40px; line-height: 1.15; color: #fff; padding: 18px 0;
              border-top: 1px solid rgba(255,255,255,.1); }
      .vbad { color: #eef0f4; text-shadow: 0 1px 3px rgba(0,0,0,.8); }
      .vdim { position: absolute; inset: 0; background: rgba(11,13,18,.55); z-index: 5; }
      .vx { flex-shrink: 0; display: inline-flex; width: 56px; height: 56px; border-radius: 28px; background: #5a5f69; align-items: center;
            justify-content: center; font-size: 30px; color: #fff; }
      .vok { background: #25D366; }
      .vvs { position: absolute; left: 50%; top: 44%; width: 88px; height: 88px; margin: -44px 0 0 -44px; border-radius: 44px; background: #e2232d;
             display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 32px; color: #fff; z-index: 2;
             box-shadow: 0 8px 22px rgba(0,0,0,.5); }
      .pbadge { position: absolute; left: 0; right: 0; margin: 0 auto; width: 660px; z-index: 8; overflow: hidden; text-align: center;
                padding: 22px 36px 22px; border-radius: 26px; background: linear-gradient(160deg, rgba(20,23,30,.88), rgba(11,13,18,.80));
                border: 1.5px solid rgba(255,255,255,.18); box-shadow: 0 24px 60px rgba(0,0,0,.55); backdrop-filter: blur(6px); }
      .pbar { position: absolute; left: 0; top: 0; width: 100%; height: 8px; background: #e2232d; transform-origin: 0 50%; }
      .plab { font-weight: 700; font-size: 32px; letter-spacing: .3em; color: #d6dce4; }
      .pvalw { overflow: hidden; margin-top: 4px; }
      .pval { font-weight: 800; font-size: 100px; line-height: 1.05; color: #fff; }
      .psub { margin-top: 6px; font-weight: 700; font-size: 32px; color: #fff; }
      .psub::before { content: ""; display: inline-block; width: 12px; height: 12px; border-radius: 6px; background: #25D366; margin-right: 12px; vertical-align: middle; }
      .pglint { position: absolute; top: 0; left: 0; width: 140px; height: 100%; transform: skewX(-20deg);
                background: linear-gradient(90deg, transparent, rgba(255,255,255,.18), transparent); }
      .sshadow { position: absolute; left: 0; right: 0; margin: 0 auto; width: 640px; height: 130px; border-radius: 24px; z-index: 7;
                 background: radial-gradient(ellipse 50% 50% at 50% 50%, rgba(0,0,0,.7), rgba(0,0,0,0) 70%); transform: rotate(-10deg); opacity: 0; }
      .sring { opacity: 0; position: absolute; left: 390px; width: 300px; height: 120px; border-radius: 50%; border: 8px solid #e2232d; z-index: 7; }
      .sdot { position: absolute; left: 532px; width: 16px; height: 16px; border-radius: 8px; background: #e2232d; z-index: 7; opacity: 0; }
      .sflash { position: absolute; inset: 0; background: #fff; z-index: 9; pointer-events: none; opacity: 0; }
      .sglint { position: absolute; top: -20px; left: 0; width: 160px; height: 200%; transform: skewX(-20deg);
                background: linear-gradient(90deg, transparent, rgba(226,35,45,.28), transparent); }
      .ccrow { position: absolute; left: 30px; width: 1020px; display: flex; justify-content: center; gap: 18px; z-index: 6; }
      .ccar { width: 320px; padding: 14px 10px 10px; border-radius: 24px; background: rgba(11,13,18,.72); border: 2px solid rgba(255,255,255,.2);
              box-shadow: 0 10px 26px rgba(0,0,0,.5); text-align: center; }
      .ccar img { width: 290px; height: 150px; object-fit: contain; display: block; margin: 0 auto; filter: drop-shadow(0 8px 10px rgba(0,0,0,.6)); }
      .cclab { margin-top: 6px; font-weight: 800; font-size: 32px; letter-spacing: .1em; color: #fff; }
      .hcpanel { position: absolute; left: 0; right: 0; margin: 0 auto; width: max-content; z-index: 7; padding: 18px 34px 22px; border-radius: 26px;
                 background: rgba(11,13,18,.78); border: 2px solid rgba(255,255,255,.18); box-shadow: 0 14px 34px rgba(0,0,0,.5); }
      .hctitle { font-weight: 800; font-size: 30px; letter-spacing: .2em; color: #d6dce4; text-align: center; margin-bottom: 8px; }
      .hcrow { display: flex; align-items: center; gap: 16px; font-weight: 800; font-size: 46px; color: #fff; padding: 6px 0; white-space: nowrap; }
      .c2note b { display: block; font-weight: 800; font-size: 40px; letter-spacing: .02em; }
      .c2note span { display: block; font-weight: 700; font-size: 30px; margin-top: 4px; }
      .studio { position: absolute; inset: 0; background: radial-gradient(ellipse 75% 42% at 50% 40%, #4a5262 0%, #232833 45%, #0b0d12 100%); }
      .spot { position: absolute; left: 140px; top: -120px; width: 800px; height: 1400px; mix-blend-mode: screen;
              background: linear-gradient(180deg, rgba(255,255,255,.20), rgba(255,255,255,0) 85%);
              clip-path: polygon(42% 0, 58% 0, 100% 100%, 0 100%); }
      .sfloor { position: absolute; left: 0; right: 0; top: 1150px; bottom: 0;
                background: linear-gradient(180deg, #2c313b 0%, #171a21 35%, #0b0d12 100%); border-top: 2px solid rgba(255,255,255,.08); }
      .pool { position: absolute; left: 90px; top: 1080px; width: 900px; height: 260px;
              background: radial-gradient(ellipse 50% 50% at 50% 50%, rgba(255,255,255,.18), rgba(255,255,255,0) 70%); }
      .scar { position: absolute; left: 40px; width: 1000px; transform-origin: 50% 50%; }
      .cimg, .crefl { position: absolute; left: 0; width: 1000px; }
      .cimg { top: 0; }
      .crefl { transform: scaleY(-1); opacity: .22;
               -webkit-mask-image: linear-gradient(0deg, rgba(0,0,0,.9), transparent 45%); mask-image: linear-gradient(0deg, rgba(0,0,0,.9), transparent 45%); }
      .cshadow { position: absolute; left: 40px; width: 920px; height: 80px;
                 background: radial-gradient(ellipse 50% 50% at 50% 50%, rgba(0,0,0,.75), rgba(0,0,0,0) 70%); }
      .sdim { position: absolute; inset: 0; background: #000; }
      .ccontact { position: absolute; height: 36px; background: radial-gradient(ellipse 50% 50% at 50% 50%, rgba(0,0,0,.92), rgba(0,0,0,0) 75%); }
      .curl, .curr { position: absolute; top: 0; width: 541px; height: 1920px; background: linear-gradient(90deg, #07080b, #161922 85%, #232733); }
      .curl { left: 0; }
      .curr { right: 0; transform-origin: 100% 50%; background: linear-gradient(270deg, #07080b, #161922 85%, #232733); }
      .curline { position: absolute; left: 537px; top: 0; width: 6px; height: 1920px; background: #fff; box-shadow: 0 0 30px 10px rgba(255,255,255,.55); }
      .ssub { position: absolute; left: 0; right: 0; margin: 0 auto; width: max-content; padding: 10px 30px 14px; border-radius: 16px; background: rgba(11,13,18,.82);
              border: 2px solid rgba(255,255,255,.25); font-family: var(--font-display); font-weight: 800; font-size: 48px; letter-spacing: 2px; color: #fff; z-index: 6; }
      .ssub b { color: #ff4b55; }
      .stamp { position: absolute; left: 0; right: 0; margin: 0 auto; width: max-content; padding: 14px 34px; border: 9px solid #e2232d; border-radius: 18px;
               font-weight: 800; font-size: 76px; letter-spacing: .02em; color: #e2232d; background: transparent; z-index: 8;
               text-shadow: 0 0 2px rgba(255,255,255,.6); filter: drop-shadow(0 3px 6px rgba(0,0,0,.45)); }
      .hcdim { position: absolute; inset: 0; background: rgba(11,13,18,.45); }
      .hcard { position: absolute; padding: 14px; background: #f6f5f1; border-radius: 22px; overflow: hidden; transform-origin: 50% 60%;
               box-shadow: 0 30px 60px rgba(0,0,0,.6), 0 8px 18px rgba(0,0,0,.4); }
      .hcard img { display: block; border-radius: 12px; }
      .hcglint { position: absolute; left: 0; top: 0; width: 100%; height: 100%; mix-blend-mode: screen;
                 background: linear-gradient(105deg, transparent 40%, rgba(255,255,255,.35) 50%, transparent 60%); }
      .clab { position: absolute; z-index: 6; width: 220px; text-align: center; font-weight: 800; font-size: 30px; letter-spacing: .08em; color: #fff;
              padding: 8px 0; border-radius: 30px; background: rgba(11,13,18,.75); border: 2px solid rgba(255,255,255,.35); }
      .heads.h2 { z-index: 7; }
      .ssweep { position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; mix-blend-mode: screen;
                background: linear-gradient(105deg, transparent 44%, rgba(255,255,255,.14) 50%, transparent 56%); }
      .jstage { position: absolute; left: 60px; top: 400px; width: 960px; height: 760px; border-radius: 36px; overflow: hidden;
                background: rgba(11,13,18,.82); border: 2px solid rgba(255,255,255,.14); box-shadow: 0 18px 40px rgba(0,0,0,.55); }
      .jtrack { position: absolute; left: 160px; top: 62px; width: 600px; height: 6px; border-radius: 3px; background: rgba(255,255,255,.18); }
      .jfill { position: absolute; inset: 0; background: #e2232d; transform-origin: 0 50%; }
      .jdot { position: absolute; top: 36px; width: 58px; height: 58px; margin-left: 11px; border-radius: 29px; display: flex; align-items: center;
              justify-content: center; font-weight: 800; font-size: 28px; color: #fff; background: rgba(255,255,255,.15); }
      .jstep { position: absolute; left: 60px; top: 120px; width: 840px; height: 520px; }
      .jcar { position: absolute; left: 300px; top: 205px; width: 520px; }
      .asvg { position: absolute; left: 60px; top: 40px; }
      .atag { position: absolute; left: 0; top: 440px; width: 960px; text-align: center; font-weight: 800; font-size: 40px; color: #25D366; }
      .achips { position: absolute; left: 40px; top: 520px; width: 880px; display: flex; flex-wrap: wrap; justify-content: center; gap: 18px 18px; }
      .achip { display: flex; align-items: center; gap: 12px; font-weight: 800; font-size: 32px; color: #fff; padding: 12px 26px 12px 14px;
               border-radius: 40px; background: rgba(255,255,255,.1); border: 2px solid rgba(255,255,255,.25); white-space: nowrap; }
      .ack { display: inline-flex; width: 44px; height: 44px; border-radius: 22px; background: #e2232d; align-items: center; justify-content: center; font-size: 26px; }
      .jyay { position: absolute; left: 0; top: 40px; width: 840px; text-align: center; font-weight: 800; font-size: 56px; color: #fff; }
      .jlab { position: absolute; left: 0; bottom: 34px; width: 960px; height: 70px; }
      .jl { position: absolute; left: 0; width: 960px; text-align: center; font-weight: 800; font-size: 46px; color: #fff; letter-spacing: .02em; }
      .ccard { position: absolute; overflow: hidden; left: 120px; top: 488px; width: 840px; height: 180px; border-radius: 30px;
               display: flex; align-items: center; gap: 26px; padding: 0 30px; text-align: left;
               background: rgba(11,13,18,.78); border: 2px solid rgba(255,255,255,.18);
               box-shadow: 0 18px 40px rgba(0,0,0,.55), inset 0 1px 0 rgba(255,255,255,.12); }
      .cicon { position: relative; flex: 0 0 104px; height: 104px; border-radius: 52px; background: var(--red);
               display: flex; align-items: center; justify-content: center; box-shadow: 0 0 30px rgba(226,35,45,.5); }
      .ring { position: absolute; inset: 0; border-radius: 52px; border: 4px solid rgba(226,35,45,.9); }
      .nw { display: inline-block; }
      .cnum { font-weight: 800; font-size: 72px; line-height: 1.05; color: #fff; letter-spacing: .01em; white-space: nowrap; }
      .cmeta { margin-top: 8px; font-weight: 600; font-size: 30px; color: #fff; opacity: .85; white-space: nowrap; }
      .glint { position: absolute; left: 0; top: -40px; width: 90px; height: 260px; transform: rotate(18deg);
               background: linear-gradient(90deg, transparent, rgba(255,255,255,.55), transparent); }
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="%%TOTAL%%" data-width="1080" data-height="1920" data-fps="30" data-motion-blur="on">
      %%BODY%%
    </div>
    <script>
      const tl = gsap.timeline({ paused: true });
      %%JS%%
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""


def main():
    html_only = "--html" in sys.argv
    name = sys.argv[sys.argv.index("--video") + 1]
    configure(name)
    src = VIDEOS[name].get("voice_from")
    if html_only:
        vo = json.loads((AUD / "vo_timings.json").read_text())
    else:
        make_photos()
        make_cutouts()
        if VIDEOS[name].get("voice") == "elevenlabs":
            vo = make_voice_files(ASSETS / "audio" / VIDEOS[name]["voice_dir"])
        elif src:  # same script: reuse the approved voice take
            import shutil
            AUD.mkdir(parents=True, exist_ok=True)
            for f in (ASSETS / "audio" / src).glob("vo_*"):
                shutil.copy(f, AUD / f.name)
            vo = json.loads((AUD / "vo_timings.json").read_text())
        else:
            vo = make_voice()
    scenes, total = timeline(vo)
    for s in scenes:
        print(f"  scene {s['i']}: {s['start']:6.2f}-{s['end']:6.2f}  " + " ".join(w["display"] for w in s["words"]))
    if not html_only:
        make_audio(scenes, total)
    make_html(scenes, total)


if __name__ == "__main__":
    main()
