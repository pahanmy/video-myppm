#!/usr/bin/env python3
"""Bina 6 part video 9:16 (projek HyperFrames) daripada rakaman skrin MyPPM.

Guna:  python3 scripts/build.py --source <video.mp4> --music <muzik.mp3> \
           --sfx <folder sfx> --gsap <gsap.min.js> [--only 1,2]
"""
import argparse, html, json, shutil, subprocess, wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
FPS, SR = 30, 48000
SPF = SR // FPS

# Crop buang status bar & nav bar Android (sumber 596x1280)
CW, CH, CY = 596, 1170, 42
# Kad skrin atas kanvas 1080x1920
CARD_X, CARD_Y, CARD_W, CARD_H = 142, 322, 796, 1562   # ruang atas untuk menu TikTok
K = CARD_W / CW

ZOOM_STRENGTH = 0.75   # 1.0 = zoom penuh ikut jadual ZOOMS

# Julat kekal = indeks perkataan transkrip (inklusif). Yang tertinggal = ayat berulang / filler.
PARTS = [
    dict(title="Kenali MyPPM & Cara Log Masuk", hook=(321, 326), keep=[
        (34, 47), (55, 66), (86, 101), (108, 113), (118, 129), (130, 146), (147, 165)]),
    dict(title="Paparan Baharu MyPPM", hook=(167, 171), keep=[
        (167, 178), (182, 182), (183, 203), (205, 233), (234, 246)]),
    dict(title="Isi Laporan Harian", hook=(364, 370), keep=[
        (257, 267), (272, 288), (293, 294), (296, 346), (348, 370), (376, 385)]),
    dict(title="Design PDF & Hantar Laporan", hook=(430, 434), keep=[
        (391, 400), (405, 413), (422, 429), (439, 456), (477, 480), (484, 510), (512, 526), (531, 559)]),
    dict(title="Data Selamat di Google Drive", hook=(654, 662), keep=[
        (568, 580), (586, 605), (607, 630), (632, 639), (643, 648), (649, 675)]),
    dict(title="Kalendar Gaji, Cuti & Sertai Kelas", hook=(698, 708), keep=[
        (677, 727), (735, 741), (752, 766), (791, 802), (804, 839), (841, 858), (859, 872),
        (885, 897), (908, 915)]),
]

# Pembetulan teks kapsyen ("" = gabung/buang daripada paparan)
FIX = {341: "automatik,", 348: "tick.", 396: "design", 407: "catatan", 427: "pra-tayang", 428: "",
       533: "tandatangan", 629: "pelaporan", 632: "pelaporan", 803: ""}

# Cinematic zoom: (masa sumber, skala, fokus x, fokus y) dalam koordinat crop
ZOOMS = [
    (0.0, 1.00, 298, 585), (2.5, 1.30, 298, 430), (10.5, 1.10, 298, 500), (18.0, 1.22, 298, 420),
    (24.0, 1.34, 298, 400), (30.0, 1.00, 298, 585), (37.7, 1.22, 298, 440), (47.6, 1.55, 298, 430),
    (50.0, 1.00, 298, 585), (57.0, 1.28, 298, 500), (65.0, 1.36, 298, 630), (70.8, 1.30, 298, 500),
    (78.0, 1.00, 298, 585),
    (84.6, 1.00, 298, 585), (89.8, 1.34, 298, 250), (99.0, 1.00, 298, 585), (106.0, 1.16, 298, 640),
    (112.0, 1.45, 480, 220), (117.5, 1.08, 298, 585), (120.0, 1.18, 298, 440),
    (124.0, 1.55, 500, 478), (129.0, 1.16, 298, 500), (135.0, 1.30, 298, 520), (141.0, 1.38, 298, 200),
    (146.0, 1.10, 298, 500), (149.8, 1.38, 370, 660), (152.2, 1.38, 370, 500), (156.0, 1.14, 298, 600),
    (162.0, 1.22, 298, 330), (167.5, 1.05, 298, 585), (174.0, 1.34, 298, 535), (178.6, 1.20, 298, 300),
    (184.0, 1.06, 298, 585),
    (186.5, 1.28, 298, 540), (192.5, 1.10, 298, 650), (199.5, 1.40, 298, 1000), (202.5, 1.30, 298, 200),
    (207.0, 1.12, 298, 700), (213.0, 1.22, 298, 450), (223.0, 1.00, 298, 585), (228.0, 1.12, 298, 420),
    (233.0, 1.00, 298, 585), (240.0, 1.28, 298, 575), (245.5, 1.28, 298, 877), (253.0, 1.06, 298, 585),
    (262.0, 1.20, 298, 800),
    (271.0, 1.00, 298, 585), (276.0, 1.18, 298, 300), (285.0, 1.06, 298, 585), (290.0, 1.34, 340, 330),
    (293.5, 1.00, 298, 585), (299.0, 1.14, 298, 640), (309.0, 1.00, 298, 585), (313.0, 1.14, 298, 600),
    (317.5, 1.00, 298, 585), (324.0, 1.14, 298, 600), (329.0, 1.50, 420, 340), (331.6, 1.55, 170, 650),
    (335.0, 1.16, 298, 560), (339.0, 1.34, 440, 420), (345.0, 1.08, 298, 600), (352.0, 1.14, 298, 420),
    (366.0, 1.00, 298, 585), (374.0, 1.16, 298, 380), (384.0, 1.00, 298, 585), (392.0, 1.18, 298, 500),
    (400.0, 1.06, 298, 585), (408.0, 1.16, 298, 420), (418.0, 1.00, 298, 585),
]

# Kotak highlight: (mula, tamat) masa sumber, (x, y, w, h) koordinat crop
HIGHLIGHTS = [
    ((1.0, 4.5), (236, 374, 124, 136)), ((47.7, 49.9), (236, 374, 124, 136)),
    ((57.6, 61.5), (50, 447, 496, 98)), ((66.0, 70.3), (50, 595, 496, 73)),
    ((72.0, 74.4), (50, 447, 496, 98)), ((112.6, 116.0), (440, 205, 112, 40)),
    ((124.0, 125.5), (452, 452, 110, 52)), ((135.0, 138.6), (22, 390, 552, 258)),
    ((141.4, 145.6), (16, 150, 564, 56)), 
    ((152.8, 154.9), (303, 467, 157, 40)), ((174.8, 178.2), (22, 438, 546, 196)),
    ((243.0, 245.0), (48, 437, 500, 278)), ((247.0, 251.0), (48, 739, 500, 277)),
    ((290.4, 292.6), (299, 188, 142, 76)), ((329.6, 331.4), (505, 273, 70, 28)),
    ((331.6, 333.6), (105, 614, 80, 80)),
]

# Label motion graphics: (mula, tamat) masa sumber, ikon, teks
CALLOUTS = [
    ((15.4, 20.5), "device", "2 versi: Laptop/PC & Telefon"),
    ((39.8, 44.0), "phone", "Android & iOS"),
    ((57.4, 61.8), "check", "Dah daftar? Terus log masuk"),
    ((65.4, 70.4), "id", "Baharu? No. KP + kata laluan"),
    ((90.0, 95.0), "user", "Profil & cover baharu"),
    ((108.0, 112.0), "phone", "Telefon: rekod harian"),
    ((113.0, 118.0), "device", "Muat turun cover: guna web"),
    ((124.2, 127.8), "tap", "Tekan LAPOR"),
    ((141.3, 145.8), "chart", "Pantau % kemajuan laporan"),
    ((150.4, 158.0), "check", "1 butang: SEMUA SELESAI"),
    ((172.6, 178.4), "tool", "Lapor kerosakan prasekolah"),
    ((180.0, 185.5), "send", "Aduan terus ke pentadbir"),
    ((188.0, 192.5), "palette", "4 pilihan design"),
    ((202.8, 207.5), "eye", "Pra-tayang sebelum hantar"),
    ((231.0, 236.0), "check", "2 mod pengesahan"),
    ((240.0, 245.0), "cloud", "Mod 1: Online"),
    ((245.6, 251.5), "print", "Mod 2: Manual (cetak)"),
    ((289.0, 297.0), "cloud", "Google Drive anda sendiri"),
    ((329.6, 334.6), "money", "Hari gaji ditanda"),
    ((335.6, 345.0), "calendar", "Cuti sekolah ditanda"),
    ((374.0, 383.0), "device", "Portal: lebih banyak fungsi"),
]

# Kad besar untuk bahagian skrin yang statik: (mula, tamat) masa sumber, ikon, label, tajuk
CARDS = [
    ((0.3, 5.9), "user", "ASSALAMUALAIKUM", "Selamat datang ke SPARK"),
    ((6.4, 14.8), "chart", "UPDATE TERKINI", "Spark Trion • MyPPM"),
    ((31.0, 37.5), "tap", "HARI INI", "MyPPM dalam bentuk apps"),
    ((43.6, 47.5), "phone", "LANGKAH 1", "Muat turun apps SPARK"),
    ((276.5, 286.0), "cloud", "APA YANG MENARIK?", "Bukan sekadar simpan di cloud MyPPM"),
    ((361.0, 372.5), "phone", "PILIHAN ANDA", "Guna apps atau portal web"),
    ((388.8, 397.8), "calendar", "KELAS MyPPM", "Rabu • 10.00 pagi"),
    ((402.0, 416.0), "send", "BERMINAT?", "PM di bawah • Link di bio"),
]

FINGERPRINT = (74.47, 77.97)     # skrin hitam semasa imbas cap jari
DRIVE_FLOW = (298.5, 307.5)
SHIELD = (309.2, 315.4)

ICONS = {
    "device": '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M2 20h20"/>',
    "phone": '<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18h2"/>',
    "check": '<circle cx="12" cy="12" r="10"/><path d="M7 12.5l3.5 3.5L17 9"/>',
    "id": '<rect x="2" y="5" width="20" height="14" rx="2"/><circle cx="8" cy="11" r="2"/><path d="M5 16c.6-2 5.4-2 6 0M14 10h5M14 14h4"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c1-7 15-7 16 0"/>',
    "tap": '<path d="M9 11V5a2 2 0 014 0v6l5 1.5c1.3.4 2 1.4 1.8 2.7L19 21h-8l-5-7c-.8-1.5 1-2.8 2.2-1.5L9 13.5"/>',
    "chart": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "tool": '<path d="M14 7a4 4 0 015.5-3.7L17 6l1 3 3 1 2.7-2.5A5 5 0 0117 14l-8 8-4-4 8-8z" transform="scale(.92)"/>',
    "send": '<path d="M22 2L11 13M22 2l-7 20-4-9-9-4z"/>',
    "palette": '<path d="M12 3a9 9 0 100 18c2 0 2-1.500 1.500-2.500-.6-1.2.2-2.500 1.500-2.500H18a3 3 0 003-3c0-5.500-4-10-9-10z"/><path d="M7.5 11h.01M11 7h.01M16 8.5h.01"/>',
    "eye": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "cloud": '<path d="M7 19a5 5 0 01-.5-10A6 6 0 0118 8a5.500 5.500 0 01-.5 11z"/><path d="M12 16v-6M9 12.500L12 9.500l3 3"/>',
    "print": '<path d="M6 9V3h12v6M6 18H4a2 2 0 01-2-2v-5a2 2 0 012-2h16a2 2 0 012 2v5a2 2 0 01-2 2h-2"/><rect x="6" y="14" width="12" height="7"/>',
    "money": '<circle cx="12" cy="12" r="10"/><path d="M15 8.500c-1-2-6-2-6 .7 0 3 6 1.8 6 5 0 2.800-5 2.800-6 .6M12 5.500v13"/>',
    "calendar": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
}


def svg(name, size=52, color="#14083a"):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


def run(*a):
    subprocess.run([str(x) for x in a], check=True)


def read_wav(p):
    with wave.open(str(p)) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
        return a.reshape(-1, w.getnchannels())


def write_wav(p, a):
    with wave.open(str(p), "wb") as w:
        w.setnchannels(a.shape[1]); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


class Source:
    def __init__(self, audio48, words, vad):
        self.audio, self.words = audio48, words
        mono = audio48.mean(1)
        n = SR // 100
        self.rms = np.sqrt((mono[: len(mono) // n * n].reshape(-1, n) ** 2).mean(1))
        self.gaps = [(vad[i][1], vad[i + 1][0]) for i in range(len(vad) - 1)]

    def quietest(self, lo, hi):
        i, j = max(0, int(lo * 100)), max(int(lo * 100) + 1, int(hi * 100))
        return (i + int(np.argmin(self.rms[i:j]))) / 100 + 0.005

    def segments(self, ranges):
        """Indeks perkataan -> selang masa sumber, dipotong di titik paling senyap, tanpa silence."""
        W = self.words
        segs = []
        for a, b in ranges:
            s, e = W[a]["s"], W[b]["e"]
            prev_e = W[a - 1]["e"] if a else 0
            next_s = W[b + 1]["s"] if b + 1 < len(W) else e + 1
            s = self.quietest(max(s - 0.12, prev_e - 0.04), s + 0.05)
            e = self.quietest(e - 0.02, min(e + 0.18, next_s + 0.06))
            if segs and s - segs[-1][1] < 0.12:
                segs[-1][1] = e
            else:
                segs.append([s, e])
        out = []
        for s, e in segs:
            for g0, g1 in self.gaps:
                if g1 - g0 > 0.32 and g0 > s + 0.2 and g1 < e - 0.2:
                    out.append([s, g0 + 0.07]); s = g1 - 0.06
            out.append([s, e])
        return [[round(s * FPS) / FPS, round(e * FPS) / FPS] for s, e in out if e - s > 0.2]


class Timeline:
    def __init__(self, segs, offset):
        self.items, t = [], offset
        for s, e in segs:
            self.items.append((s, e, t)); t += e - s
        self.end = t

    def at(self, src):
        """Masa output bagi masa sumber; None jika selepas potongan terakhir."""
        for s, e, t in self.items:
            if src < e:
                return t + max(0, src - s)
        return None

    def span(self, a, b, minimum=0.6):
        """Bahagian output bagi julat sumber [a, b]; None jika semuanya dipotong."""
        spans = [(t + max(a, s) - s, t + min(b, e) - s) for s, e, t in self.items if min(b, e) - max(a, s) > 0]
        if not spans or spans[-1][1] - spans[0][0] < minimum:
            return None
        return spans[0][0], spans[-1][1]


def words_in(src, ranges, tl):
    out = []
    for a, b in ranges:
        for i in range(a, b + 1):
            w = src.words[i]
            text = FIX.get(i, w["w"].strip())
            mid = (w["s"] + w["e"]) / 2
            hit = next((x for x in tl.items if x[0] - 0.08 <= mid < x[1] + 0.08), None)
            if not hit:
                continue
            s, e, t = hit
            ws, we = t + min(max(w["s"], s), e) - s, t + min(max(w["e"], s), e) - s
            if (not text or text.startswith("-")) and out:
                out[-1][0] += text
                out[-1][2] = we
                continue
            if text:
                out.append([text, ws, max(we, ws + 0.08)])
    return out


def caption_groups(words):
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= 4 or w[1] - cur[-1][2] > 0.35 or cur[-1][0][-1] in ",.?!"
                    or len(" ".join(x[0] for x in cur)) + len(w[0]) > 21):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return groups


def prepare_media(src_video, src, segs, hook, intro, total, assets, work):
    scale = f"crop={CW}:{CH}:0:{CY},scale=894:1756:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,fps={FPS}"
    listing = []
    for i, (s, e) in enumerate(segs):
        out = work / f"seg{i:03d}.mp4"
        run("ffmpeg", "-v", "error", "-y", "-ss", f"{s:.4f}", "-i", src_video, "-vf", scale, "-an",
            "-frames:v", round((e - s) * FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "16",
            "-g", "30", "-pix_fmt", "yuv420p", out)
        listing.append(f"file '{out.name}'")
    (work / "list.txt").write_text("\n".join(listing))
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", work / "list.txt",
        "-c", "copy", "-movflags", "+faststart", assets / "base.mp4")

    voice = np.zeros((int(total * SR) + SR, 2), np.float32)

    def place(s, e, at):
        clip = src.audio[int(round(s * SR)): int(round(e * SR))].copy()
        f = min(int(0.015 * SR), len(clip) // 2)
        ramp = np.linspace(0, 1, f)[:, None]
        clip[:f] *= ramp; clip[-f:] *= ramp[::-1]
        i = int(round(at * SR))
        voice[i:i + len(clip)] += clip

    t = 0.45
    for s, e in hook:
        place(s, e, t); t += e - s
    t = intro
    for s, e in segs:
        place(s, e, t); t += e - s
    write_wav(work / "voice_raw.wav", voice[: int(total * SR)])
    run("ffmpeg", "-v", "error", "-y", "-i", work / "voice_raw.wav", "-af",
        "highpass=f=80,afftdn=nr=10:nf=-40,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=150,"
        "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", SR, assets / "voice.wav")


def build_html(n, part, tl, words, hook_words, intro, total):
    esc = html.escape
    title = esc(part["title"])
    body, anim, sfx = [], [], []
    main_end = tl.end

    def add_sfx(name, at, vol, dur):
        sfx.append((name, max(0, at), vol, min(dur, total - at)))

    def clip(cid, start, end, inner, cls="", style="", z=1, extra=""):
        body.append(f'<div id="{cid}" class="clip {cls}" data-start="{start:.3f}" '
                    f'data-duration="{end - start:.3f}" style="z-index:{z};{style}" {extra}>{inner}</div>')

    # --- zoom ---
    def pose(s, fx, fy):
        s = round(1 + (s - 1) * ZOOM_STRENGTH, 3)
        x = min(0, max(CARD_W - CARD_W * s, CARD_W / 2 - fx * K * s))
        y = min(0, max(CARD_H - CARD_H * s, CARD_H / 2 - fy * K * s))
        return f"{{scale:{s},x:{x:.1f},y:{y:.1f}}}"

    shots = []
    for s0, e0, t0 in tl.items:
        inside = [z for z in ZOOMS if s0 < z[0] < e0]
        before = [z for z in ZOOMS if z[0] <= s0]
        shots.append((t0, before[-1] if before else ZOOMS[0], True))
        shots += [(t0 + z[0] - s0, z, False) for z in inside]
    merged = []
    for t, z, cut in shots:
        if merged and merged[-1][1] == z:
            continue
        merged.append((t, z, cut))
    for i, (t, z, cut) in enumerate(merged):
        nxt = merged[i + 1][0] if i + 1 < len(merged) else main_end
        _, s, fx, fy = z
        move = 0 if i == 0 else min(0.7, max(0.05, nxt - t))
        if i == 0:
            anim.append(f"tl.set('#zoom',{pose(s, fx, fy)},0);")
        else:
            anim.append(f"tl.to('#zoom',Object.assign({pose(s, fx, fy)},{{duration:{move:.3f},ease:'power2.inOut'}}),{t:.3f});")
        if nxt - t - move > 0.8:   # hanyutan perlahan supaya tak kaku
            anim.append(f"tl.to('#zoom',Object.assign({pose(round(s + 0.04, 3), fx, fy)},"
                        f"{{duration:{nxt - t - move - 0.02:.3f},ease:'none'}}),{t + move + 0.01:.3f});")

    # --- highlight (ikut zoom) ---
    marks = []
    for i, ((a, b), (x, y, w, h)) in enumerate(HIGHLIGHTS):
        sp = tl.span(a, b)
        if not sp:
            continue
        marks.append(f'<div id="hl{i}" class="clip hl" data-start="{sp[0]:.3f}" data-duration="{sp[1] - sp[0]:.3f}" '
                     f'style="left:{x * K:.0f}px;top:{y * K:.0f}px;width:{w * K:.0f}px;height:{h * K:.0f}px">'
                     f'<div class="ring"></div></div>')
        anim.append(f"tl.fromTo('#hl{i} .ring',{{scale:1.25,opacity:0}},{{scale:1,opacity:1,duration:.35,ease:'back.out(2)'}},{sp[0]:.3f});")
        pulses = int((sp[1] - sp[0] - 0.5) / 0.6)
        if pulses > 0:
            anim.append(f"tl.to('#hl{i} .ring',{{scale:1.045,duration:.3,yoyo:true,repeat:{pulses * 2 - 1},ease:'sine.inOut'}},{sp[0] + .4:.3f});")
        add_sfx("click-soft", sp[0] + 0.05, 0.16, 0.36)

    # --- callout ---
    last_end = 0
    for i, ((a, b), icon, text) in enumerate(CALLOUTS):
        sp = tl.span(a, b, 1.2)
        if not sp:
            continue
        start = max(sp[0], last_end + 0.05)
        end = min(max(sp[1], start + 2.0), main_end - 0.05)
        if end - start < 1.0:
            continue
        last_end = end
        clip(f"co{i}", start, end, f'<div class="pill">{svg(icon)}<span>{esc(text)}</span></div>', "callout", z=6)
        anim.append(f"tl.fromTo('#co{i} .pill',{{y:-40,scale:.7,opacity:0}},{{y:0,scale:1,opacity:1,duration:.45,ease:'back.out(1.8)'}},{start:.3f});")
        anim.append(f"tl.to('#co{i} .pill',{{y:-26,opacity:0,duration:.22,ease:'power2.in'}},{end - 0.23:.3f});")
        add_sfx("pop", start + 0.03, 0.11, 0.72)

    # --- kad besar ---
    for i, ((a, b), icon, label, text) in enumerate(CARDS):
        sp = tl.span(a, b, 1.6)
        if not sp:
            continue
        start, end = sp
        clip(f"cd{i}", start, end, f'<div class="bigcard"><div class="ico">{svg(icon, 84)}</div>'
                                   f'<small>{esc(label)}</small><b>{esc(text)}</b></div>', "cardwrap", z=5)
        anim.append(f"tl.fromTo('#cd{i} .bigcard',{{y:90,scale:.85,opacity:0}},{{y:0,scale:1,opacity:1,duration:.5,ease:'back.out(1.6)'}},{start:.3f});")
        anim.append(f"tl.fromTo('#cd{i} .ico',{{rotation:-25,scale:0}},{{rotation:0,scale:1,duration:.55,ease:'back.out(2.4)'}},{start + .2:.3f});")
        anim.append(f"tl.to('#cd{i} .bigcard',{{y:-50,opacity:0,duration:.25,ease:'power2.in'}},{end - 0.26:.3f});")
        add_sfx("pop", start + 0.03, 0.11, 0.72)

    # --- cap jari ---
    sp = tl.span(*FINGERPRINT, 1.0)
    if sp:
        a, b = sp
        arcs = "".join(f'<path class="arc" pathLength="100" d="{d}"/>' for d in [
            "M60 205C40 120 90 50 160 50s125 70 100 160", "M88 228C62 150 92 80 160 80s100 62 82 130",
            "M118 245C90 170 110 110 160 110s66 48 56 110", "M150 258c-30-60-22-118 10-118s34 40 24 92",
            "M160 170c-6 34 2 66 14 92"])
        clip("fp", a, b, f'<div class="fpin"><svg width="320" height="300" viewBox="0 0 320 300">{arcs}</svg>'
                         f'<div class="fptext">Imbas cap jari / Face ID</div><div class="fpok">{svg("check", 120, "#3ddc97")}</div></div>',
             "fingerprint", z=4)
        anim.append(f"tl.fromTo('#fp .fpin',{{opacity:0,scale:.85}},{{opacity:1,scale:1,duration:.3}},{a:.3f});")
        anim.append(f"tl.fromTo('#fp .arc',{{strokeDashoffset:110}},{{strokeDashoffset:0,duration:1.2,stagger:.15,autoRound:false}},{a + .15:.3f});")
        anim.append(f"tl.fromTo('#fp .fpok',{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:.4,ease:'back.out(2.5)'}},{b - 1.0:.3f});")
        add_sfx("chime", b - 0.98, 0.11, 1.8)

    # --- aliran Google Drive & perisai ---
    sp = tl.span(*DRIVE_FLOW, 1.5)
    if sp:
        a, b = sp
        dots = "".join('<i class="dot"></i>' for _ in range(5))
        clip("flow", a, b, f'<div class="panel"><div class="node">{svg("print", 92, "#fff")}<b>Laporan PDF</b></div>'
                           f'<div class="dots">{dots}</div><div class="node">{svg("cloud", 92, "#FFD400")}<b>Google Drive</b></div>'
                           f'<div class="tag">AUTO EXPORT</div></div>', "flow", z=5)
        anim.append(f"tl.fromTo('#flow .panel',{{y:60,opacity:0}},{{y:0,opacity:1,duration:.45,ease:'power3.out'}},{a:.3f});")
        anim.append(f"tl.fromTo('#flow .dot',{{opacity:.15,scale:.7}},{{opacity:1,scale:1.3,duration:.25,stagger:{{each:.12,repeat:{max(1, int((b - a) / 0.9))},yoyo:true}}}},{a + .3:.3f});")
        add_sfx("whoosh-short", a, 0.11, 0.57)
    sp = tl.span(*SHIELD, 1.5)
    if sp:
        a, b = sp
        shield = ('<svg width="190" height="210" viewBox="0 0 24 26" fill="none" stroke="#3ddc97" stroke-width="1.8" '
                  'stroke-linecap="round" stroke-linejoin="round"><path d="M12 2l9 3.500v7c0 6-4 9.500-9 11.500-5-2-9-5.500-9-11.500v-7z"/>'
                  '<path class="tick" pathLength="100" d="M7.500 12.500l3 3 6-6.500"/></svg>')
        clip("shield", a, b, f'<div class="panel col">{shield}<b>Sistem rosak?<br>Data tetap selamat</b></div>', "flow", z=5)
        anim.append(f"tl.fromTo('#shield .panel',{{scale:.6,opacity:0}},{{scale:1,opacity:1,duration:.5,ease:'back.out(1.7)'}},{a:.3f});")
        anim.append(f"tl.fromTo('#shield .tick',{{strokeDashoffset:110}},{{strokeDashoffset:0,duration:.6,autoRound:false}},{a + .4:.3f});")
        add_sfx("chime", a + 0.4, 0.10, 2.0)

    # --- kapsyen ---
    def captions(prefix, groups, top, z, limit):
        for i, g in enumerate(groups):
            start = max(0.05, g[0][1] - 0.04)
            nxt = groups[i + 1][0][1] - 0.04 if i + 1 < len(groups) else limit
            end = min(nxt, g[-1][2] + 0.45, limit)
            if end - start < 0.12:
                end = start + 0.12
            spans = "".join(f'<span id="{prefix}{i}w{j}" class="w">{esc(w[0])}</span> ' for j, w in enumerate(g))
            clip(f"{prefix}{i}", start, end, f'<div class="cap">{spans}</div>', "capwrap", f"top:{top}px", z, 'data-track-kind="captions"')
            anim.append(f"tl.fromTo('#{prefix}{i} .cap',{{scale:.86,opacity:0}},{{scale:1,opacity:1,duration:.12,ease:'back.out(2)'}},{start:.3f});")
            for j, w in enumerate(g):
                off = g[j + 1][1] if j + 1 < len(g) else end
                anim.append(f"tl.set('#{prefix}{i}w{j}',{{color:'#14083a',backgroundColor:'#FFD400'}},{max(start, w[1]):.3f});")
                if j + 1 < len(g):
                    anim.append(f"tl.set('#{prefix}{i}w{j}',{{color:'#ffffff',backgroundColor:'rgba(255,212,0,0)'}},{off:.3f});")

    captions("h", caption_groups(hook_words), 1330, 22, intro - 0.3)
    captions("c", caption_groups(words), 1330, 7, main_end)

    # --- intro: logo + nombor part + tajuk + hook ---
    clip("intro", 0, intro + 0.35,
         f'<div class="introbg"></div><div class="introin"><img class="biglogo" src="assets/logo.webp" alt="MyPPM">'
         f'<div class="chip big">PART {n} / {len(PARTS)}</div><h1>{title}</h1></div>', "intro", z=20)
    anim += [
        "tl.fromTo('#intro .biglogo',{scale:.82,rotation:-6},{scale:1,rotation:0,duration:.6,ease:'back.out(1.7)'},0);",
        "tl.fromTo('#intro .chip',{x:-80,opacity:0},{x:0,opacity:1,duration:.4,ease:'power3.out'},.25);",
        "tl.fromTo('#intro h1',{y:60,opacity:0},{y:0,opacity:1,duration:.5,ease:'power3.out'},.4);",
        f"tl.to('#intro .biglogo',{{scale:1.05,duration:{intro - .9:.3f},ease:'none'}},.62);",
        f"tl.to('#intro .introin',{{y:-220,opacity:0,duration:.35,ease:'power2.in'}},{intro - .05:.3f});",
        f"tl.to('#intro .introbg',{{opacity:0,duration:.35}},{intro:.3f});",
    ]
    add_sfx("whoosh-short", 0.0, 0.11, 0.57)
    add_sfx("pop", 0.42, 0.10, 0.72)
    add_sfx("whoosh", intro - 0.2, 0.10, 0.9)

    # --- penutup ---
    if n < len(PARTS):
        next_title = esc(PARTS[n]["title"])
        outro = f'<div class="chip big">SETERUSNYA • PART {n + 1}</div><h2>{next_title}</h2>'
    else:
        outro = '<div class="chip big">SERTAI KELAS MyPPM</div><h2>PM di bawah<br>atau klik link di bio</h2>'
    clip("outro", main_end, total,
         f'<div class="introbg"></div><div class="introin"><img class="biglogo small" src="assets/logo.webp" alt="MyPPM">{outro}</div>'
         f'<div class="credit">Muzik: “Carefree” – Kevin MacLeod (incompetech.com) • CC BY 4.0</div>', "intro", z=21)
    anim += [
        f"tl.fromTo('#outro .introbg',{{opacity:0}},{{opacity:1,duration:.25}},{main_end:.3f});",
        f"tl.fromTo('#outro .introin',{{y:80,opacity:0}},{{y:0,opacity:1,duration:.45,ease:'power3.out'}},{main_end + .08:.3f});",
    ]
    add_sfx("whoosh-short", main_end, 0.10, 0.57)

    # --- latar, header, bar kemajuan ---
    anim += [
        f"tl.fromTo('#blob1',{{x:-80,y:0}},{{x:160,y:220,duration:{total:.3f},ease:'sine.inOut'}},0);",
        f"tl.fromTo('#blob2',{{x:80,y:0}},{{x:-180,y:-260,duration:{total:.3f},ease:'sine.inOut'}},0);",
        f"tl.fromTo('#bar',{{scaleX:0}},{{scaleX:1,duration:{main_end - intro:.3f},ease:'none'}},{intro:.3f});",
    ]

    audio = [f'<audio id="voice" src="assets/voice.wav" data-start="0" data-duration="{total:.3f}" data-volume="1"></audio>',
             f'<audio id="music" src="assets/music.mp3" data-start="0" data-duration="{total:.3f}" data-volume="0.11" '
             f'data-fade-in="0.8" data-fade-out="1.6"></audio>']
    audio += [f'<audio id="sfx{i}" src="assets/sfx/{nm}.mp3" data-start="{at:.3f}" data-duration="{d:.3f}" data-volume="{v}"></audio>'
              for i, (nm, at, v, d) in enumerate(sorted(sfx, key=lambda x: x[1])) if d > 0.05]

    nl = "\n      "
    return f'''<!doctype html>
<html lang="ms">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=1080, height=1920">
  <script src="assets/gsap.min.js"></script>
  <style>
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    html,body {{ width:1080px; height:1920px; overflow:hidden; background:#14083a; }}
    #root {{ position:relative; width:1080px; height:1920px; overflow:hidden; font-family:Poppins, sans-serif; color:#fff; }}
    #bg {{ position:absolute; inset:0; background:linear-gradient(165deg,#2a0a6b 0%,#14083a 48%,#3b0f8f 100%); }}
    .blob {{ position:absolute; width:720px; height:720px; border-radius:50%; }}
    #blob1 {{ left:-260px; top:-160px; background:radial-gradient(circle,rgba(168,70,255,.55),rgba(168,70,255,0) 68%); }}
    #blob2 {{ right:-300px; bottom:-120px; background:radial-gradient(circle,rgba(40,110,255,.55),rgba(40,110,255,0) 68%); }}
    #header {{ position:absolute; left:60px; right:60px; top:150px; height:150px; display:flex; align-items:center; gap:28px; z-index:3; }}
    #header img {{ width:146px; height:146px; border-radius:50%; clip-path:circle(49.6%); }}
    #header h2 {{ font-size:44px; line-height:1.12; font-weight:800; }}
    .chip {{ display:inline-block; background:#FFD400; color:#14083a; font-weight:800; font-size:28px; padding:4px 22px; border-radius:40px; margin-bottom:8px; }}
    .chip.big {{ font-size:44px; padding:10px 38px; margin:46px 0 26px; }}
    #track {{ position:absolute; left:{CARD_X + 40}px; width:{CARD_W - 80}px; top:306px; height:8px; border-radius:8px; background:rgba(255,255,255,.18); z-index:3; }}
    #bar {{ width:100%; height:100%; border-radius:8px; background:linear-gradient(90deg,#b14cff,#FFD400); transform-origin:left center; }}
    #card {{ position:absolute; left:{CARD_X}px; top:{CARD_Y}px; width:{CARD_W}px; height:{CARD_H}px; border-radius:40px; overflow:hidden; background:#0b0522; z-index:2;
            box-shadow:0 0 0 4px rgba(190,130,255,.75), 0 30px 80px rgba(0,0,0,.55), 0 0 60px rgba(150,70,255,.45); }}
    #zoom {{ position:absolute; left:0; top:0; width:{CARD_W}px; height:{CARD_H}px; transform-origin:0 0; }}
    #base {{ position:absolute; left:0; top:0; width:{CARD_W}px; height:{CARD_H}px; object-fit:fill; }}
    .hl {{ position:absolute; }}
    .ring {{ position:absolute; inset:0; border:7px solid #FFD400; border-radius:22px; box-shadow:0 0 28px 6px rgba(255,212,0,.6), inset 0 0 18px rgba(255,212,0,.45); }}
    .callout {{ position:absolute; left:0; right:0; top:350px; display:flex; justify-content:center; }}
    .pill {{ display:flex; align-items:center; gap:18px; background:#FFD400; color:#14083a; font-weight:800; font-size:40px; padding:18px 34px; border-radius:60px; max-width:960px; box-shadow:0 14px 40px rgba(0,0,0,.45); }}
    .cardwrap {{ position:absolute; left:0; right:0; top:390px; display:flex; justify-content:center; }}
    .bigcard {{ width:740px; display:flex; flex-direction:column; align-items:center; text-align:center; gap:10px; padding:40px 44px 46px; border-radius:46px; background:rgba(22,9,66,.94); border:4px solid #b14cff; box-shadow:0 30px 70px rgba(10,4,40,.45); }}
    .bigcard .ico {{ width:148px; height:148px; border-radius:50%; background:#FFD400; display:flex; align-items:center; justify-content:center; margin-bottom:8px; }}
    .bigcard small {{ font-size:32px; font-weight:700; letter-spacing:4px; color:#FFD400; }}
    .bigcard b {{ font-size:56px; line-height:1.18; font-weight:800; }}
    .capwrap {{ position:absolute; left:0; right:0; display:flex; justify-content:center; }}
    .cap {{ max-width:840px; text-align:center; text-transform:uppercase; font-weight:800; font-size:52px; line-height:1.38; padding:14px 24px; border-radius:30px; background:rgba(14,6,44,.9); box-shadow:0 12px 36px rgba(0,0,0,.4); }}
    .w {{ display:inline-block; padding:0 10px; border-radius:12px; background-color:rgba(255,212,0,0); }}
    .fingerprint {{ position:absolute; left:{CARD_X}px; top:{CARD_Y}px; width:{CARD_W}px; height:{CARD_H}px; border-radius:40px; overflow:hidden; background:#0b0522; }}
    .fpin {{ position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:36px; padding-bottom:420px; }}
    .arc {{ fill:none; stroke:#b98bff; stroke-width:11; stroke-linecap:round; stroke-dasharray:100 120; stroke-dashoffset:110; }}
    .fptext {{ font-size:44px; font-weight:700; }}
    .fpok {{ height:130px; }}
    .flow {{ position:absolute; left:0; right:0; top:620px; display:flex; justify-content:center; }}
    .panel {{ position:relative; display:flex; align-items:center; gap:34px; background:rgba(18,8,56,.95); border:4px solid #b14cff; border-radius:44px; padding:54px 48px 62px; box-shadow:0 30px 80px rgba(0,0,0,.55); }}
    .panel.col {{ flex-direction:column; text-align:center; font-size:48px; padding:50px 70px; }}
    .node {{ display:flex; flex-direction:column; align-items:center; gap:12px; font-size:32px; width:230px; }}
    .dots {{ display:flex; gap:16px; }}
    .dot {{ display:block; width:20px; height:20px; border-radius:50%; background:#FFD400; }}
    .tag {{ position:absolute; bottom:-30px; left:50%; margin-left:-150px; width:300px; text-align:center; background:#3ddc97; color:#08261a; font-weight:800; font-size:32px; padding:8px 0; border-radius:40px; }}
    .tick {{ stroke-dasharray:100 120; stroke-dashoffset:110; }}
    .intro {{ position:absolute; inset:0; }}
    .introbg {{ position:absolute; inset:0; background:radial-gradient(circle at 50% 34%,#4a19b0 0%,#1c0a52 45%,#0c0428 100%); }}
    .introin {{ position:absolute; left:70px; right:70px; top:250px; display:flex; flex-direction:column; align-items:center; text-align:center; }}
    .biglogo {{ width:660px; height:660px; border-radius:50%; clip-path:circle(49.6%); }}
    .biglogo.small {{ width:520px; height:520px; margin-top:60px; }}
    .introin h1 {{ font-size:86px; line-height:1.14; font-weight:800; }}
    .introin h2 {{ font-size:68px; line-height:1.18; font-weight:800; }}
    .credit {{ position:absolute; left:40px; right:40px; bottom:150px; text-align:center; font-size:28px; color:rgba(255,255,255,.65); }}
  </style>
</head>
<body>
  <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="1080" data-height="1920">
    <div id="bg"><div id="blob1" class="blob"></div><div id="blob2" class="blob"></div></div>
    <div id="header"><img src="assets/logo.webp" alt="MyPPM"><div><div class="chip" data-layout-allow-occlusion>PART {n} / {len(PARTS)}</div><h2 data-layout-allow-occlusion>{title}</h2></div></div>
    <div id="track"><div id="bar"></div></div>
    <div id="card"><div id="zoom" data-layout-allow-overflow>
      <video id="base" src="assets/base.mp4" data-start="{intro:.3f}" data-duration="{main_end - intro:.3f}" muted playsinline></video>
      {nl.join(marks)}
    </div></div>
      {nl.join(body)}
      {nl.join(audio)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {nl.join(anim)}
    window.__timelines = window.__timelines || {{}};
    window.__timelines["main"] = tl;
  </script>
</body>
</html>
'''


def main():
    ap = argparse.ArgumentParser()
    for a in ("--source", "--music", "--sfx", "--gsap"):
        ap.add_argument(a, required=True)
    ap.add_argument("--only", default="")
    ap.add_argument("--html-only", action="store_true")
    args = ap.parse_args()
    only = {int(x) for x in args.only.split(",") if x}

    words = [w for s in json.loads((ROOT / "data/transcript.json").read_text()) for w in s["words"]]
    vad = json.loads((ROOT / "data/vad.json").read_text())
    cache = ROOT / ".cache"; cache.mkdir(exist_ok=True)
    a48 = cache / "audio48.wav"
    if not a48.exists():
        run("ffmpeg", "-v", "error", "-y", "-i", args.source, "-vn", "-ac", "2", "-ar", SR, a48)
    src = Source(read_wav(a48), words, vad)
    plan = []

    for n, part in enumerate(PARTS, 1):
        if only and n not in only:
            continue
        segs = src.segments(part["keep"])
        hook = src.segments([part["hook"]])
        hook_len = sum(e - s for s, e in hook)
        intro = round(max(3.0, hook_len + 0.95) * FPS) / FPS
        tl = Timeline(segs, intro)
        total = round((tl.end + 2.6) * FPS) / FPS
        hook_words = words_in(src, [part["hook"]], Timeline(hook, 0.45))

        pdir = ROOT / f"parts/part{n}"
        assets = pdir / "assets"; (assets / "sfx").mkdir(parents=True, exist_ok=True)
        if not args.html_only:
            work = cache / f"part{n}"; shutil.rmtree(work, ignore_errors=True); work.mkdir()
            prepare_media(args.source, src, segs, hook, intro, total, assets, work)
            shutil.rmtree(work)
        shutil.copy(args.music, assets / "music.mp3")
        shutil.copy(args.gsap, assets / "gsap.min.js")
        shutil.copy(ROOT / "assets/logo-myppm.webp", assets / "logo.webp")
        for name in ("click-soft", "pop", "chime", "whoosh", "whoosh-short"):
            shutil.copy(Path(args.sfx) / f"{name}.mp3", assets / f"sfx/{name}.mp3")
        (pdir / "index.html").write_text(build_html(n, part, tl, words_in(src, part["keep"], tl), hook_words, intro, total))
        (pdir / "hyperframes.json").write_text(json.dumps({"paths": {"assets": "assets"}}, indent=2) + "\n")
        (pdir / "meta.json").write_text(json.dumps({"id": f"myppm-part{n}", "name": f"MyPPM Part {n}"}, indent=2) + "\n")
        kept = sum(e - s for s, e in segs)
        plan.append(dict(part=n, title=part["title"], intro=intro, content=round(kept, 1), total=round(total, 1),
                         source=[round(segs[0][0], 1), round(segs[-1][1], 1)], cuts=len(segs)))
        print(plan[-1])


if __name__ == "__main__":
    main()
