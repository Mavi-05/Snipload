"""Auto-Clips: Snipload schaut in einen Ordner und schneidet dort abgelegte Auftraege von selbst.

Gedacht fuer Clip-Kanaele mit festem Format, z. B. Reactions eines Streamers auf Memes: jemand (etwa Claude)
legt einen Auftrag als JSON-Datei in <Ordner>/_jobs. Snipload laedt die Stelle(n) aus dem Stream, erkennt
Facecam und Inhalt (das Meme), setzt den Short 1080x1920 zusammen (Facecam oben ueber die ganze Breite,
Inhalt darunter), haengt mehrere Teile aneinander, auf Wunsch mit Untertiteln und Topaz-Hochskalierung,
und legt die fertige MP4 direkt in <Ordner>.

Auftrag (<Ordner>/_jobs/<id>.json):
  {
    "title": "the deadliest block in minecraft?😭",       Name des fertigen Shorts
    "url": "https://www.youtube.com/watch?v=…",          Stream (gilt fuer alle Teile ohne eigene url)
    "parts": [{"start": "0:32:29", "end": "0:33:10"},    ein oder mehrere Abschnitte, nacheinander
              {"start": "0:41:25", "end": "0:41:58", "url": "…"}],
    "layout": {"cam": "auto" | [x, y, w, h],              Facecam im Stream (normiert 0..1)
               "cam_fallback": [x, y, w, h],              falls die Erkennung nichts findet
               "content": "auto" | "full" | [x, y, w, h], Bereich fuer unten (Meme)
               "cam_height": 608},                         Hoehe der Facecam im Short (Pixel)
    "captions": false | true | {"mode": "burn" | "premiere", "model": "fast", "lang": "en", "style": {…},
                                "srt": "C:/…/geprueft.srt" | "words": [{"w","t0","t1"}, …], "review": false},
                 burn (Standard): in Komika Axis ins Bild (wie in den Shorts), dazu <Name>.srt daneben.
                 premiere: nur <Name>.srt, in Premiere als Untertitelspur. Teile, deren Meme schon eigene
                 Untertitel hat, bekommen keine. srt/words: fertige (gepruefte) Untertitel statt Spracherkennung,
                 Zeiten auf der Zeitachse des fertigen Shorts.
    "upscale": "topaz" | "fast",                          Facecam mit Topaz Video AI (falls installiert) oder schnell
    "topaz_model": "iris-3",                              wie in der Topaz-App: Auto, "Recover original detail" 20, x2
    "upscale_content": false,                             auch das Meme mit Topaz (Proteus) – dauert doppelt so lange
    "trim": true,                                         Anfang/Ende jedes Teils pruefen: erst ab dem Moment, in
                                                          dem das Meme offen ist, und Schluss, wenn es zugeht oder
                                                          die Szene wechselt
    "quality": "1440",                                    Download-Aufloesung (best, 2160, 1440, 1080, 720)
    "open_in": "premiere",                                fertigen Short als Sequenz in Premiere anlegen (mit .srt)
    "keep_raw": false                                     geladene Rohteile behalten (zum Nachpruefen)
  }

Ausserdem (nur Uebergabe an Premiere, ohne Schneiden):
  {"type": "premiere", "name": "…", "video": "C:/…/clip.mp4", "captions": "C:/…/clip.srt"}

Snipload schreibt den Stand nach <Ordner>/_jobs/<id>.status.json und verschiebt erledigte Auftraege nach
_jobs/done bzw. _jobs/failed. Beim naechsten Start werden liegengebliebene Auftraege neu begonnen.
"""
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time

from . import tools
from .i18n import _
from .jobs import Job, Runner
from .util import BELOW_NORMAL, NO_WINDOW, clean_env, parse_time, safe_filename

BG = NO_WINDOW | BELOW_NORMAL      # alles im Hintergrund mit niedriger Prioritaet: der PC bleibt benutzbar
TOPAZ_VRAM = 0.5                   # Topaz bekommt nur die Haelfte des Grafikspeichers

JOBS_DIR = "_jobs"
OUT_W, OUT_H = 1080, 1920
CAM_H = 608
MAX_PARTS = 8
MAX_TOTAL = 15 * 60            # Sekunden – Schutz vor versehentlich riesigen Auftraegen
POLL = 2.0

# Wie der Inhalt unten in die Flaeche kommt
DEFAULT_QUALITY = "1440"        # wie beim Schneiden von Hand: Facecam dann 640x360 statt 480x270

MIN_VISIBLE_WIDTH = 0.42       # breiter Inhalt: mindestens so viel der Breite zeigen (sonst Rand unscharf)
MAX_TALL_CROP = 0.34           # hoher Inhalt (z. B. 9:16-Meme): bis zu so viel oben/unten abschneiden, damit er die Breite fuellt

# Untertitel wie in den @donutclipsz-Shorts: Komika Axis, weiss mit schwarzem Rand und Schatten, ein Wort (zwei
# ganz kurze zusammen), direkt unter dem Titelbalken des Memes. Die Schrift kommt vom PC (dort installiert);
# die Groesse wird aus der Schrift berechnet, sodass Grossbuchstaben CAPTION_CAP_PX hoch sind (bei 1920 px).
CAPTION_FONT = "Komika Axis"
CAPTION_CAP_PX = 58
CAPTION_STYLE = {
    "preset": "comic", "font": "Bangers", "size": 4.2, "color": "#ffffff", "hl_color": "#ffffff",
    "hl_mode": "none", "outline": 8.0, "outline_color": "#000000", "shadow": 5.0, "shadow_color": "#000000",
    "box": False, "uppercase": True, "pos": 42.5, "words": 1, "lines": 1, "anim": "none", "word_pop": False,
    "spacing": 0.0,
}


def caption_font():
    """Komika Axis vom PC -> (Stil-Ergaenzung, Hinweis). Fehlt sie, bleibt Bangers (mitgeliefert)."""
    from . import captions
    try:
        fonts = captions.system_fonts()
    except Exception:
        fonts = []
    want = CAPTION_FONT.lower()
    hit = (next((f for f in fonts if f["family"].lower() == want and f["style"].lower() in ("regular", "normal")), None)
           or next((f for f in fonts if f["family"].lower() == want), None)
           or next((f for f in fonts if want in f["name"].lower()), None))
    if not hit:
        return {}, f"{CAPTION_FONT} is not installed – captions in Bangers"
    name = captions.register_font(hit["name"], hit["file"])
    out = {"font": name, "font_file": hit["file"]}
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(hit["file"], 200)
        _l, t, _r, b = f.getbbox("H")
        ratio = (b - t) / 200.0
        if 0.3 < ratio < 1.2:
            out["size"] = round(100.0 * CAPTION_CAP_PX / ratio / OUT_H, 2)
    except Exception:
        pass
    return out, ""


def parse_srt(text):
    """SRT -> [{"w", "t0", "t1"}] (ein Eintrag je Untertitel)."""
    out = []
    for block in re.split(r"\r?\n\s*\r?\n", (text or "").strip()):
        lines = [ln.strip() for ln in block.strip().splitlines() if ln.strip()]
        k = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if k is None:
            continue
        a, b = (x.strip() for x in lines[k].split("-->", 1))
        try:
            t0, t1 = _srt_secs(a), _srt_secs(b.split()[0])
        except ValueError:
            continue
        txt = " ".join(lines[k + 1:]).strip()
        if txt and t1 > t0:
            out.append({"w": txt, "t0": t0, "t1": t1})
    return out


def _srt_secs(v):
    m = re.match(r"^(\d+):(\d\d):(\d\d)[,.](\d{1,3})$", v.strip())
    if not m:
        raise ValueError(v)
    h, mi, se, ms = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(se) + int(ms.ljust(3, "0")) / 1000.0


class OrderError(Exception):
    pass


# ================================================================ Auftrag lesen
def _secs(v, what):
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        if v < 0:
            raise OrderError(f"{what}: negative time")
        return float(v)
    if isinstance(v, str):
        try:
            return parse_time(v)
        except ValueError:
            pass
    raise OrderError(f"{what}: not a time ({v!r})")


def _box(v, what):
    if not (isinstance(v, (list, tuple)) and len(v) == 4):
        raise OrderError(f"{what}: expected [x, y, w, h]")
    try:
        x, y, w, h = (float(a) for a in v)
    except (TypeError, ValueError):
        raise OrderError(f"{what}: expected numbers")
    if not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1 and x + w <= 1.001 and y + h <= 1.001):
        raise OrderError(f"{what}: values must be between 0 and 1")
    return (x, y, min(w, 1 - x), min(h, 1 - y))


def _layout(lay, what):
    """Aufbau pruefen: cam "auto" | "none" | [x, y, w, h], content "auto" | "full" | [x, y, w, h]."""
    if not isinstance(lay, dict):
        raise OrderError(f"{what}: expected an object")
    out = {}
    cam = lay.get("cam", "auto")
    out["cam"] = cam if cam in ("auto", "none") else ("auto" if cam is None else _box(cam, f"{what}.cam"))
    fb = lay.get("cam_fallback")
    out["cam_fallback"] = _box(fb, f"{what}.cam_fallback") if fb is not None else None
    content = lay.get("content", "auto")
    out["content"] = content if content in ("auto", "full") else (
        "auto" if content is None else _box(content, f"{what}.content"))
    cam_h = int(lay.get("cam_height") or CAM_H)
    out["cam_height"] = max(300, min(1100, cam_h)) // 2 * 2
    out["_given"] = sorted(k for k in lay if k in ("cam", "cam_fallback", "content", "cam_height"))
    return out


def part_layout(order, k):
    """Aufbau fuer Teil k: allgemeiner Aufbau, ueberschrieben von dem, was der Teil selbst angibt."""
    lay = dict(order["layout"])
    own = order["parts"][k].get("layout")
    if own:
        for key in own.get("_given") or ():
            if key != "cam_height":         # Hoehe der Facecam gilt fuer den ganzen Short
                lay[key] = own[key]
    return lay


def parse_order(data, default_id):
    """JSON-Auftrag pruefen und vereinheitlichen. Wirft OrderError mit einer verstaendlichen Meldung."""
    if not isinstance(data, dict):
        raise OrderError("the order must be a JSON object")
    oid = str(data.get("id") or default_id)
    oid = re.sub(r"[^\w.-]+", "_", oid)[:60] or "clip"
    title = str(data.get("title") or data.get("name") or oid).strip()[:200] or oid
    parts_in = data.get("parts")
    if parts_in is None and data.get("start") is not None:
        parts_in = [{"start": data.get("start"), "end": data.get("end")}]
    if not isinstance(parts_in, list) or not parts_in:
        raise OrderError("no parts (start/end) given")
    if len(parts_in) > MAX_PARTS:
        raise OrderError(f"too many parts (max. {MAX_PARTS})")
    url = data.get("url")
    parts, total = [], 0.0
    for i, p in enumerate(parts_in, 1):
        if not isinstance(p, dict):
            raise OrderError(f"part {i}: expected an object")
        u = p.get("url") or url
        if not isinstance(u, str) or not re.match(r"^https?://", u.strip()):
            raise OrderError(f"part {i}: no http(s) link")
        u = u.strip()
        url = u
        s = _secs(p.get("start"), f"part {i} start")
        e = _secs(p.get("end"), f"part {i} end")
        if e - s < 0.5:
            raise OrderError(f"part {i}: end must be after start")
        total += e - s
        part = {"url": u, "start": s, "end": e}
        if p.get("layout") is not None:
            part["layout"] = _layout(p["layout"], f"part {i} layout")
        if p.get("upscale_content") is not None:
            part["upscale_content"] = bool(p.get("upscale_content"))
        if p.get("topaz_model"):
            part["topaz_model"] = str(p.get("topaz_model"))
        if p.get("trim") is not None:
            part["trim"] = p.get("trim") is not False
        if isinstance(p.get("file"), str) and p["file"].strip():
            part["file"] = os.path.normpath(p["file"].strip())     # schon geladen (z. B. Vorschlag in "Reactions")
        parts.append(part)
    if total > MAX_TOTAL:
        raise OrderError(f"too long ({int(total)} s, max. {MAX_TOTAL} s)")
    lay = _layout(data.get("layout") or {}, "layout")
    cam, fb, content, cam_h = lay["cam"], lay["cam_fallback"], lay["content"], lay["cam_height"]
    cap = data.get("captions")
    if cap is True:
        cap = {}
    if isinstance(cap, str):
        cap = {"mode": cap}
    if cap is not None and cap is not False and not isinstance(cap, dict):
        raise OrderError("captions: expected true/false or an object")
    if isinstance(cap, dict):
        cap = dict(cap)
        cap["mode"] = cap.get("mode") or "burn"
        if cap["mode"] not in ("premiere", "burn"):
            raise OrderError("captions.mode: 'premiere' or 'burn'")
        if cap.get("srt") is not None and not isinstance(cap.get("srt"), str):
            raise OrderError("captions.srt: path of an .srt file expected")
        if cap.get("words") is not None:
            ws = cap["words"]
            if not isinstance(ws, list) or not all(isinstance(w, dict) and "w" in w and "t0" in w and "t1" in w
                                                    for w in ws):
                raise OrderError("captions.words: [{w, t0, t1}, …] expected")
    up = data.get("upscale") or "fast"
    if up not in ("topaz", "fast"):
        raise OrderError("upscale: 'topaz' or 'fast'")
    q = str(data.get("quality") or DEFAULT_QUALITY)
    if q not in ("best", "2160", "1440", "1080", "720"):
        q = DEFAULT_QUALITY
    open_in = data.get("open_in") or None
    if open_in is not None and open_in not in ("premiere",):
        open_in = None
    short = str(data.get("short") or "").strip()
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", short)
    short = m.group(1) if m else short
    short = short if re.fullmatch(r"[\w-]{11}", short) else ""
    short_audio = data.get("short_audio")
    short_audio = os.path.normpath(short_audio.strip()) if isinstance(short_audio, str) and short_audio.strip() else ""
    ae = data.get("ae")
    if isinstance(ae, dict) and str(ae.get("title") or "").strip():
        ae = {"title": re.sub(r"\s+", " ", str(ae["title"])).strip()[:150], "render": ae.get("render", True) is not False}
    else:
        ae = None
    try:
        vram = max(0.1, min(1.0, float(data.get("topaz_vram") or TOPAZ_VRAM)))
    except (TypeError, ValueError):
        vram = TOPAZ_VRAM
    return {
        "id": oid, "title": title, "parts": parts, "duration": total,
        "layout": {"cam": cam, "cam_fallback": fb, "content": content, "cam_height": cam_h},
        "captions": cap if isinstance(cap, dict) else None,
        "upscale": up, "topaz_model": str(data.get("topaz_model") or "iris-3"),
        "upscale_content": bool(data.get("upscale_content")), "trim": data.get("trim", True) is not False,
        "open_in": open_in, "keep_raw": bool(data.get("keep_raw")), "quality": q,
        "short": short, "short_audio": short_audio, "ae": ae, "suggestion": str(data.get("suggestion") or "")[:120],
        "topaz_vram": vram, "low_priority": data.get("low_priority", True) is not False,
    }


def parse_premiere_order(data, default_id):
    """Auftrag nur zum Uebergeben an Premiere: {"type": "premiere", "video": …, "captions": …, "name": …}"""
    oid = re.sub(r"[^\w.-]+", "_", str(data.get("id") or default_id))[:60] or "premiere"
    video = data.get("video")
    if not isinstance(video, str) or not video.strip():
        raise OrderError("video: path of the finished clip missing")
    video = os.path.normpath(video.strip())
    if not os.path.isfile(video):
        raise OrderError(f"video not found: {video}")
    cap = data.get("captions") or None
    if cap is not None:
        if not isinstance(cap, str):
            raise OrderError("captions: path of an .srt file expected")
        cap = os.path.normpath(cap.strip())
        if not os.path.isfile(cap):
            raise OrderError(f"captions not found: {cap}")
    name = str(data.get("name") or os.path.splitext(os.path.basename(video))[0]).strip()[:200]
    return {"id": oid, "video": video, "captions": cap, "name": name}


# ================================================================ Bildanalyse
def _frame_rect(img, cam=None, thr=18):
    """Rechteck (x0, y0, x1, y1, normiert) des groessten Inhalts in einem Standbild – oder None.

    Gedacht fuer Memes, die im Stream mittig auf schwarzem Grund laufen: helle Flaeche finden, Titel-Text
    darueber/darunter dazunehmen, Facecam (und den Chat darunter) und duenne Linien (Player-Balken) ignorieren."""
    import cv2
    import numpy as np
    from PIL import Image
    W, H = 480, 270
    g = np.asarray(img.convert("L").resize((W, H), Image.BILINEAR), dtype=np.uint8)
    mask = (g > thr).astype(np.uint8)
    if cam:
        cx, cy, cw, ch = cam
        x0, x1 = int((cx - 0.015) * W), int((cx + cw + 0.015) * W)
        y0, y1 = int((cy - 0.02) * H), int(min(1.0, cy + ch * 2.4) * H)
        mask[max(0, y0):max(0, y1), max(0, x0):min(W, max(0, x1))] = 0
    for k_long, k_thick in (((61, 1), (1, 9)), ((1, 41), (9, 1))):
        longrun = cv2.morphologyEx(mask, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, k_long))
        solid = cv2.morphologyEx(longrun, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, k_thick))
        mask[(longrun > 0) & (solid == 0)] = 0
    closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)))
    n, _lab, stats, _c = cv2.connectedComponentsWithStats(closed, 8)
    comps = [(int(stats[i, cv2.CC_STAT_AREA]), int(stats[i, cv2.CC_STAT_LEFT]), int(stats[i, cv2.CC_STAT_TOP]),
              int(stats[i, cv2.CC_STAT_WIDTH]), int(stats[i, cv2.CC_STAT_HEIGHT])) for i in range(1, n)]
    comps = [c for c in comps if c[0] >= W * H * 0.004]
    if not comps:
        return None
    main = max(comps, key=lambda c: c[0])
    if main[0] < W * H * 0.03:
        return None
    _a, x, y, w, h = main
    X0, Y0, X1, Y1 = x, y, x + w, y + h
    for c in comps:
        if c is main:
            continue
        _a, cx, cy, cw, ch = c
        overlap = min(X1, cx + cw) - max(X0, cx)
        above, below = cy + ch <= Y0 + 4, cy >= Y1 - 4
        # Titelbalken ueber/unter dem Meme sind etwa so breit wie das Meme - schmale Leisten (z. B. die
        # Vorschaubilder unter einem Discord-Video) gehoeren nicht dazu
        if overlap > 0.5 * min(cw, X1 - X0) and (above or below) and cw >= 0.8 * (X1 - X0):
            gap = Y0 - (cy + ch) if above else cy - Y1
            if gap < H * 0.12:
                X0, Y0, X1, Y1 = min(X0, cx), min(Y0, cy), max(X1, cx + cw), max(Y1, cy + ch)
    return (X0 / W, Y0 / H, X1 / W, Y1 / H)


def content_rect(frames, cam=None):
    """Bereich des Inhalts ueber mehrere Standbilder: (x, y, w, h normiert, Art).

    Art: "meme" (Inhalt mittig auf schwarzem Grund), "full" (Bild voll, z. B. Gameplay) oder "none"."""
    import numpy as np
    found = [(f, r) for f, r in ((f, _frame_rect(f, cam)) for f in frames) if r]
    if not found:
        return (0.0, 0.0, 1.0, 1.0), "none"
    part = [(f, r) for f, r in found if (r[2] - r[0]) * (r[3] - r[1]) <= 0.86]
    if len(part) < max(1, len(found) * 0.4):
        return (0.0, 0.0, 1.0, 1.0), "full"
    a = np.array([r for _f, r in part])
    x0, y0 = float(np.percentile(a[:, 0], 15)), float(np.percentile(a[:, 1], 15))
    x1, y1 = float(np.percentile(a[:, 2], 85)), float(np.percentile(a[:, 3], 85))
    # Raender nur an den Bildern verfeinern, in denen das Meme auch zu sehen ist (nicht an Discord-Ansichten)
    x0, y0, x1, y1 = _refine_edges([f for f, _r in part], (x0, y0, x1, y1), cam)
    x0, y0, x1, y1 = _cut_at_gaps([f for f, _r in part], (x0, y0, x1, y1))
    return (x0, y0, x1 - x0, y1 - y0), "meme"


def _cut_at_gaps(frames, r, dark=7.0, min_gap=0.012, edge=0.25):
    """Schwarze Fugen nahe am Rand des Inhalts: dahinter liegt etwas anderes (z. B. die Vorschaubilder unter
    einem Discord-Video oder ein Balken des Players) - dort abschneiden."""
    import numpy as np
    from PIL import Image
    if not frames:
        return r
    W = 960
    H = max(2, int(W * frames[0].size[1] / frames[0].size[0]))
    acc = None
    for im in frames[:8]:
        g = np.asarray(im.convert("L").resize((W, H), Image.BILINEAR), dtype=np.float32)
        acc = g if acc is None else acc + g
    acc /= min(8, len(frames))
    x0, y0, x1, y1 = int(r[0] * W), int(r[1] * H), int(r[2] * W), int(r[3] * H)
    if x1 - x0 < 20 or y1 - y0 < 20:
        return r
    box = acc[y0:y1, x0:x1]

    def gaps(profile, n_min):
        out, start = [], None
        for i, v in enumerate(profile):
            if v < dark:
                start = i if start is None else start
            elif start is not None:
                if i - start >= n_min:
                    out.append((start, i))
                start = None
        if start is not None and len(profile) - start >= n_min:
            out.append((start, len(profile)))
        return out
    rows = box.mean(axis=1)
    n = len(rows)
    for a, b in gaps(rows, max(3, int(min_gap * H))):
        if a > 0 and b < n:
            if b <= n * edge:           # oben: Inhalt beginnt nach der Fuge
                y0 = y0 + b
            elif a >= n * (1 - edge):   # unten: Inhalt endet vor der Fuge
                y1 = y0 + a
    box = acc[y0:y1, x0:x1]
    cols = box.mean(axis=0)
    m = len(cols)
    for a, b in gaps(cols, max(3, int(min_gap * W))):
        if a > 0 and b < m:
            if b <= m * edge:
                x0 = x0 + b
            elif a >= m * (1 - edge):
                x1 = x0 + a
    return (x0 / W, y0 / H, x1 / W, y1 / H)


def _refine_edges(frames, r, cam=None, thr=18):
    """Raender des Inhalts genauer setzen (die Suche oben laeuft auf 480 px Breite): je Kante im Umkreis die
    erste Zeile/Spalte mit Inhalt. Auch duenner Titeltext zaehlt als Inhalt."""
    import numpy as np
    from PIL import Image
    if not frames:
        return r
    W = 960
    H = max(2, int(W * frames[0].size[1] / frames[0].size[0]))
    acc = None
    for im in frames[:8]:
        g = np.asarray(im.convert("L").resize((W, H), Image.BILINEAR), dtype=np.int16) > thr
        acc = g.astype(np.float32) if acc is None else acc + g
    acc /= min(8, len(frames))
    if cam:                                   # Facecam und Chat darunter nicht mitzaehlen
        cx, cy, cw, ch = cam
        acc[max(0, int((cy - 0.02) * H)):int(min(1.0, cy + ch * 2.4) * H),
            max(0, int((cx - 0.015) * W)):int(min(1.0, cx + cw + 0.015) * W)] = 0
    x0, y0, x1, y1 = int(r[0] * W), int(r[1] * H), int(r[2] * W), int(r[3] * H)
    win = 14
    ys = slice(max(0, y0), max(y0 + 1, min(H, y1)))
    xs = slice(max(0, x0), max(x0 + 1, min(W, x1)))
    cols = acc[ys, :].mean(axis=0)
    rows = acc[:, xs].mean(axis=1)

    def first(profile, lo, hi, step):
        rng = range(lo, hi, step)
        for i in rng:
            if 0 <= i < len(profile) and profile[i] > 0.03:
                return i
        return None
    nx0 = first(cols, max(0, x0 - win), min(W, x0 + win), 1)
    nx1 = first(cols, min(W - 1, x1 + win), max(-1, x1 - win), -1)
    ny0 = first(rows, max(0, y0 - win), min(H, y0 + win), 1)
    ny1 = first(rows, min(H - 1, y1 + win), max(-1, y1 - win), -1)
    x0 = nx0 if nx0 is not None else x0
    x1 = (nx1 + 1) if nx1 is not None else x1
    y0 = ny0 if ny0 is not None else y0
    y1 = (ny1 + 1) if ny1 is not None else y1
    return (max(0.0, x0 / W), max(0.0, y0 / H), min(1.0, x1 / W), min(1.0, y1 / H))


def title_band(frames, rect):
    """Hoehe eines dunklen Titelbalkens oben im Inhalt (Anteil 0..1 der Inhaltshoehe) – 0, wenn keiner da ist.

    Memes haben oft oben einen schwarzen Balken mit weissem Text; die Untertitel sollen direkt darunter stehen."""
    import numpy as np
    from PIL import Image
    vals = []
    for im in frames:
        W, H = im.size
        x, y, w, h = rect
        box = (int(x * W), int(y * H), max(int(x * W) + 2, int((x + w) * W)), max(int(y * H) + 2, int((y + h) * H)))
        c = im.crop(box).convert("L")
        nh = max(20, int(270 * c.size[1] / max(1, c.size[0])))
        g = np.asarray(c.resize((270, nh), Image.BILINEAR), dtype=np.int16)
        dark = (g < 45).mean(axis=1)
        end = 0
        run = 0
        for i, d in enumerate(dark):
            if d < 0.5:
                run += 1
                if run >= 8:
                    end = i - run + 1
                    break
            else:
                run = 0
        frac = end / nh
        if 0.03 <= frac <= 0.45:
            vals.append(frac)
        elif end == 0:
            vals.append(0.0)
    if not vals:
        return 0.0
    return float(sorted(vals)[len(vals) // 2])


def caption_pos(plan, rect, band, src_w, src_h, cam_h):
    """Untertitel-Mitte (Prozent der Bildhoehe): knapp unter dem Titelbalken des Memes, sonst bei 42,5 %."""
    if band < 0.03:
        return CAPTION_STYLE["pos"]
    con = plan["content"]
    crop = con.get("crop")
    if not crop:
        return CAPTION_STYLE["pos"]
    cx, cy, cw, ch = crop
    top = cam_h if (cam_h and plan.get("cam")) else 0
    scale = con["size"][1] / ch
    y_band = top + con["pos"][1] + (rect[1] * src_h + band * rect[3] * src_h - cy) * scale
    y = max(y_band, top + 20) + 64
    y = max(top + 70, min(OUT_H * 0.78, y))
    return round(100.0 * y / OUT_H, 2)


def grab_frames(ffmpeg, path, duration, n=12, t0=0.0):
    """n Standbilder gleichmaessig aus der Datei (PIL, Originalgroesse) -> [(t, Bild)] - ab t0 (Sekunden)."""
    from concurrent.futures import ThreadPoolExecutor
    from io import BytesIO
    from PIL import Image
    dur = max(0.5, float(duration or 0))
    ts = [t0 + min(dur - 0.15, 0.2 + (dur - 0.4) * (i + 0.5) / n) for i in range(n)]

    def one(t):
        cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-ss", f"{max(0.0, t):.3f}", "-i", path,
               "-frames:v", "1", "-an", "-f", "image2pipe", "-vcodec", "png", "-"]
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=60, creationflags=BG, env=clean_env(),
                               stdin=subprocess.DEVNULL)
            if r.returncode == 0 and r.stdout:
                return (t, Image.open(BytesIO(r.stdout)).convert("RGB"))
        except Exception:
            pass
        return (t, None)
    with ThreadPoolExecutor(max_workers=3) as ex:
        out = list(ex.map(one, ts))
    return [(t, im) for t, im in out if im is not None]


def find_cam(frames, fallback=None):
    """Facecam suchen (wie im Editor). -> (Box normiert oder None, Meldung)"""
    from . import facecam
    if not frames or not facecam.available():
        return fallback, "no frames"
    W, H = frames[0][1].size
    small = [(t, im.resize((960, max(2, int(960 * im.size[1] / im.size[0]))))) for t, im in frames]
    try:
        res = facecam.analyze(small, W / H, prefer_corner=True)
    except Exception as ex:  # noqa
        return fallback, f"facecam error: {ex}"
    if not res.get("ok") or res.get("fullscreen"):
        return fallback, res.get("message") or "no facecam"
    box = res["box"]
    try:
        good = [t for t, _im in frames if t not in set(res.get("missing") or [])]
        px = facecam.refine(frames, box, good)
        if px:
            box = facecam.px_to_norm(px)
    except Exception:
        pass
    box = tuple(min(1.0, max(0.0, float(v))) for v in box)
    box = trim_dark(frames, box)
    box = trim_moving(frames, box)
    return box, res.get("message") or ""


def trim_moving(frames, box, min_keep=0.6):
    """Neben der Kamera laeuft oft Gameplay mit in die Box. Die Kamera selbst aendert sich zwischen den Bildern
    wenig (Raum, Person), Gameplay stark. Rechts/links bzw. unten den Teil abschneiden, der sich viel staerker
    aendert als die Kamera - nur an Seiten, die nicht am Bildrand liegen."""
    import numpy as np
    if len(frames) < 6:
        return box
    x, y, w, h = box
    stack = []
    for _t, im in frames[:16]:
        W, H = im.size
        c = im.crop((int(x * W), int(y * H), max(int(x * W) + 2, int((x + w) * W)),
                     max(int(y * H) + 2, int((y + h) * H)))).convert("L")
        stack.append(np.asarray(c.resize((192, max(8, int(192 * c.size[1] / max(1, c.size[0]))))), dtype=np.float32))
    a = np.stack(stack)
    sd = a.std(axis=0)                                   # zeitliche Streuung je Pixel
    ny0, ny1 = 0, sd.shape[0]
    nx0, nx1 = 0, sd.shape[1]

    def cut(profile, from_end):
        n = len(profile)
        k = max(3, n // 20)
        prof = np.convolve(profile, np.ones(3) / 3, mode="same")
        edge = prof[-k:] if from_end else prof[:k]
        out_level = float(np.median(edge))
        inner = float(np.median(prof[n // 4: 3 * n // 4]))
        if out_level < 12 or out_level < 2 * max(1.0, inner):
            return None
        rng = range(n - 1, int(n * min_keep) - 1, -1) if from_end else range(0, int(n * (1 - min_keep)) + 1)
        run = 0
        for i in rng:
            if prof[i] < out_level * 0.45:
                run += 1
                if run >= 3:
                    return (i + 3) if from_end else (i - 2)
            else:
                run = 0
        return None
    if x + w < 0.98:                                     # rechte Kante liegt im Bild
        c = cut(sd.mean(axis=0), True)
        if c is not None:
            nx1 = c
    if x > 0.02:
        c = cut(sd.mean(axis=0), False)
        if c is not None:
            nx0 = c
    if y + h < 0.98:
        c = cut(sd[:, nx0:nx1].mean(axis=1), True)
        if c is not None:
            ny1 = c
    if (nx0, nx1, ny0, ny1) == (0, sd.shape[1], 0, sd.shape[0]):
        return box
    fw, fh = sd.shape[1], sd.shape[0]
    return (x + w * nx0 / fw, y + h * ny0 / fh, w * (nx1 - nx0) / fw, h * (ny1 - ny0) / fh)


def _iou(a, b):
    ix = max(0.0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = ix * iy
    u = a[2] * a[3] + b[2] * b[3] - inter
    return inter / u if u > 0 else 0.0


def unify_cams(cams, infos, fallback=None):
    """Alle Teile kommen meist aus demselben Stream mit derselben Facecam. Wo in mehreren Teilen ungefaehr
    dieselbe Box gefunden wurde, die sauberste (Seitenverhaeltnis am naechsten an 16:9) fuer alle nehmen –
    neben schwarzem Hintergrund findet die Erkennung die Raender genauer als ueber Gameplay."""
    out = list(cams)
    found = [(i, c) for i, c in enumerate(cams) if c is not None]

    def score(i_c):
        i, c = i_c
        w = c[2] * (infos[i].get("w") or 1920)
        h = c[3] * (infos[i].get("h") or 1080)
        return abs(math.log((w / max(1.0, h)) / (16 / 9)))
    for i, c in found:
        group = [(k, d) for k, d in found if _iou(c, d) > 0.5]
        best = min(group, key=score)[1]
        if len(group) > 1:
            # Ueberlappende Funde: die Kamera ist hoechstens so gross wie ihre Schnittmenge (zu grosse Boxen
            # entstehen, wenn neben der Kamera schwarzer Hintergrund oder Chat liegt). Nur, wenn die
            # Schnittmenge nicht viel kleiner ist als der kleinste Fund.
            ix0 = max(d[0] for _k, d in group)
            iy0 = max(d[1] for _k, d in group)
            ix1 = min(d[0] + d[2] for _k, d in group)
            iy1 = min(d[1] + d[3] for _k, d in group)
            mw = min(d[2] for _k, d in group)
            mh = min(d[3] for _k, d in group)
            if ix1 - ix0 >= 0.85 * mw and iy1 - iy0 >= 0.6 * mh:
                best = (ix0, iy0, ix1 - ix0, iy1 - iy0)
        out[i] = best
    if found:                               # Teile ohne Treffer: Box aus einem anderen Teil
        best_all = min(found, key=score)[1]
        out = [c if c is not None else best_all for c in out]
    elif fallback is not None:              # nirgends gefunden: Vorgabe aus dem Auftrag
        out = [fallback for _c in out]
    return out


def trim_dark(frames, box, dark=28, frac=0.7):
    """Schwarze Zeilen/Spalten am Rand der Facecam abschneiden (z. B. Chat unter der Kamera, der mit in den
    Rahmen geraten ist: schwarz mit etwas weisser Schrift)."""
    import numpy as np
    x, y, w, h = box
    acc = None
    for _t, im in frames[:8]:
        W, H = im.size
        c = im.crop((int(x * W), int(y * H), int((x + w) * W), int((y + h) * H))).convert("L")
        a = (np.asarray(c.resize((160, max(8, int(160 * c.size[1] / max(1, c.size[0]))))), dtype=np.int16) < dark)
        acc = a.astype(np.float32) if acc is None else acc + a
    if acc is None:
        return box
    acc /= min(8, len(frames))
    rows = acc.mean(axis=1)
    n = len(rows)
    k = max(3, int(n * 0.06))
    smooth = np.convolve(rows, np.ones(k) / k, mode="same")   # Textzeilen im Chat mitteln sich weg
    top, bottom = 0, n
    while top < n * 0.4 and smooth[top] >= frac:
        top += 1
    while bottom > n * 0.6 and smooth[bottom - 1] >= frac:
        bottom -= 1
    # genaue Grenze: letzte/erste Zeile, die wirklich nach Kamera aussieht
    while bottom < n and rows[bottom] < 0.5:
        bottom += 1
    while bottom > top + 1 and rows[bottom - 1] >= 0.6:
        bottom -= 1
    while top > 0 and rows[top - 1] < 0.5:
        top -= 1
    while top < bottom - 1 and rows[top] >= 0.6:
        top += 1
    # Spalten: links/rechts schwarzer Hintergrund (z. B. Discord neben der Kamera) gehoert nicht zur Kamera.
    # Eine echte Kamera ist nie ueber die ganze Hoehe in fast allen Bildern schwarz.
    cols = acc[top:bottom].mean(axis=0) if bottom > top else acc.mean(axis=0)
    m = len(cols)
    left, right = 0, m
    while left < m * 0.3 and cols[left] >= 0.9:
        left += 1
    while right > m * 0.7 and cols[right - 1] >= 0.9:
        right -= 1
    if top == 0 and bottom == n and left == 0 and right == m:
        return box
    ny, nh = y + h * top / n, h * (bottom - top) / n
    nx, nw = x + w * left / m, w * (right - left) / m
    return (nx, ny, nw, nh)


# ================================================================ Anfang und Ende eines Teils
EDGE_WIN = 8.0          # so viele Sekunden am Anfang und am Ende jedes Teils werden geprueft
EDGE_FPS = 5            # Bilder pro Sekunde bei der Pruefung
EDGE_RUN = 3            # so viele passende Bilder hintereinander: ab hier stimmt das Bild wieder
EDGE_MAX = 0.45         # hoechstens dieser Anteil eines Teils wird je Seite abgeschnitten
EDGE_MIN_LEFT = 1.5     # so viele Sekunden muessen mindestens uebrig bleiben


def read_frames(ffmpeg, path, t0, dur, fps=None, width=480, src_w=1920, src_h=1080, native_fps=60.0):
    """Kleine Standbilder ab t0 fuer dur Sekunden -> [(t, PIL)]. fps None = jedes Bild der Datei."""
    import numpy as np
    from PIL import Image
    W = int(width)
    H = max(2, int(round(W * src_h / max(1, src_w) / 2)) * 2)
    vf = (f"fps={fps}," if fps else "") + f"scale={W}:{H}:flags=area"
    cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-ss", f"{max(0.0, t0):.3f}", "-i", path,
           "-t", f"{max(0.05, dur):.3f}", "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=180, creationflags=BG, env=clean_env(),
                           stdin=subprocess.DEVNULL)
    except Exception:
        return []
    buf = r.stdout or b""
    n = len(buf) // (W * H * 3)
    if not n:
        return []
    arr = np.frombuffer(buf[: n * W * H * 3], dtype=np.uint8).reshape(n, H, W, 3)
    step = 1.0 / (fps or native_fps or 60.0)
    return [(max(0.0, t0) + k * step, Image.fromarray(arr[k])) for k in range(n)]


def _cam_thumbs(im, cam):
    """Facecam-Bereich klein: (Graustufen 48x27 leicht weichgezeichnet, Farbe 16x9)."""
    import numpy as np
    from PIL import Image, ImageFilter
    W, H = im.size
    x, y, w, h = cam
    box = (int(x * W), int(y * H), max(int(x * W) + 2, int((x + w) * W)), max(int(y * H) + 2, int((y + h) * H)))
    c = im.crop(box)
    g = np.asarray(c.convert("L").resize((48, 27), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.8)),
                   dtype=np.float32)
    col = np.asarray(c.convert("RGB").resize((16, 9), Image.BILINEAR), dtype=np.float32)
    return g, col


def _ncc(a, b):
    import numpy as np
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 1e-6 else 0.0


class LayoutCheck:
    """Passt ein Standbild noch zum erkannten Aufbau eines Teils? Facecam am selben Platz (ihr Bereich sieht
    aus wie sonst in diesem Teil) und – bei Memes – das Meme an derselben Stelle. So fallen am Anfang und Ende
    eines Teils Discord-Ansichten, das vorige Meme oder ein Szenenwechsel (z. B. grosse Kamera mit Chat) weg."""

    CAM_NCC = 0.5         # Aehnlichkeit des Kamerabereichs mit seinem ueblichen Aussehen (1 = gleich)
    CAM_COLOR = 22.0      # mittlerer Farbunterschied (0..255), ab dem es nicht mehr die Kamera ist
    TOL_X, TOL_Y = 0.015, 0.03

    def __init__(self, frames, cam, rect, mode):
        import numpy as np
        self.cam = cam
        self.rect = rect if mode == "meme" else None
        self.ref = self.cref = None
        if cam and frames:
            th = [_cam_thumbs(im, cam) for _t, im in frames]
            self.ref = np.median(np.stack([g for g, _c in th]), axis=0)
            self.cref = np.median(np.stack([c for _g, c in th]), axis=0)

    @property
    def active(self):
        return self.ref is not None or self.rect is not None

    def ok(self, im):
        import numpy as np
        if self.ref is not None:
            g, c = _cam_thumbs(im, self.cam)
            if _ncc(g, self.ref) < self.CAM_NCC or float(np.abs(c - self.cref).mean()) > self.CAM_COLOR:
                return False
        if self.rect is not None:
            r = _frame_rect(im, self.cam)
            if r is not None:                       # nichts gefunden (ganz dunkel) zaehlt als passend
                x, y, w, h = self.rect
                if (r[0] < x - self.TOL_X or r[2] > x + w + self.TOL_X or r[1] < y - self.TOL_Y
                        or r[3] > y + h + self.TOL_Y):
                    return False
        return True


def _first_run(oks, n):
    run = 0
    for i, v in enumerate(oks):
        run = run + 1 if v else 0
        if run >= n:
            return i - n + 1
    return None


def _last_run(oks, n):
    run = 0
    for i in range(len(oks) - 1, -1, -1):
        run = run + 1 if oks[i] else 0
        if run >= n:
            return i + n - 1
    return None


def find_edges(ffmpeg, path, info, check, cancel=lambda: False):
    """Bereich (t0, t1) eines geladenen Teils, in dem das Bild zum Aufbau passt. Abgeschnitten wird nur, wenn
    der Teil mit einem unpassenden Bild beginnt bzw. endet – bildgenau."""
    dur = float(info.get("duration") or 0)
    if not check.active or dur < 3:
        return 0.0, dur, ""
    sw, sh = info.get("w") or 1920, info.get("h") or 1080
    fps = float(info.get("fps") or 60.0)
    win = min(EDGE_WIN, dur * EDGE_MAX)
    t0, t1 = 0.0, dur
    notes = []
    fr = read_frames(ffmpeg, path, 0.0, win, EDGE_FPS, 480, sw, sh, fps)
    oks = [check.ok(im) for _t, im in fr]
    if oks and not oks[0] and not cancel():
        i = _first_run(oks, EDGE_RUN)
        if i is not None and i > 0:
            t0 = _refine_edge(ffmpeg, path, fr[i - 1][0], fr[i][0], fps, check, sw, sh, True)
            notes.append(f"start +{t0:.1f}s")
    s = max(t0 + 0.5, dur - win)
    fr = read_frames(ffmpeg, path, s, dur - s, EDGE_FPS, 480, sw, sh, fps)
    tail = read_frames(ffmpeg, path, max(s, dur - 0.12), 0.12, None, 480, sw, sh, fps)
    if tail and (not fr or tail[-1][0] > fr[-1][0] + 0.02):
        fr.append(tail[-1])                      # das allerletzte Bild auch pruefen
    oks = [check.ok(im) for _t, im in fr]
    if oks and not oks[-1] and not cancel():
        j = _last_run(oks, EDGE_RUN)
        if j is not None and j < len(oks) - 1:
            t1 = _refine_edge(ffmpeg, path, fr[j][0], fr[j + 1][0], fps, check, sw, sh, False)
            notes.append(f"end -{dur - t1:.1f}s")
    if t1 - t0 < max(EDGE_MIN_LEFT, dur * (1 - 2 * EDGE_MAX)) or t0 > dur * EDGE_MAX or dur - t1 > dur * EDGE_MAX:
        return 0.0, dur, ""                      # passt so nicht – lieber nichts abschneiden
    return t0, t1, ", ".join(notes)


def _refine_edge(ffmpeg, path, ta, tb, fps, check, sw, sh, start):
    """Zwischen ta (letztes Bild der einen Art) und tb (erstes der anderen) bildgenau suchen. Ein Bild Abstand
    als Sicherheit, damit nichts vom unpassenden Bild aufblitzt."""
    step = 1.0 / fps
    fr = read_frames(ffmpeg, path, ta, (tb - ta) + 1.5 * step, None, 480, sw, sh, fps)
    if not fr:
        return tb if start else ta
    oks = [check.ok(im) for _t, im in fr]
    if start:
        k = len(oks)
        while k > 0 and oks[k - 1]:
            k -= 1
        return min(tb, ta + (k + 1) * step)
    k = 0
    while k < len(oks) and oks[k]:
        k += 1
    return max(ta, ta + (k - 1) * step)


# ================================================================ Eigene Untertitel im Meme?
def _text_mask(rgb):
    """Weisse (oder gelbe) Schrift mit schwarzem Rand – so sehen eingebrannte TikTok-Untertitel aus."""
    import cv2
    import numpy as np
    mn = rgb.min(axis=2).astype(np.int16)
    mx = rgb.max(axis=2).astype(np.int16)
    r, g, b = (rgb[..., k].astype(np.int16) for k in range(3))
    bright = ((mn > 200) & (mx - mn < 45)) | ((r > 210) & (g > 180) & (b < 110))
    dark = mx < 60
    near = cv2.dilate(dark.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))) > 0
    return bright & near


def burned_captions(frames, band=0.0):
    """Hat das Meme eigene, eingebrannte Untertitel? frames: Bilder nur vom Meme (gleich gross).

    Gesucht wird eine Textzeile (helle Schrift mit dunklem Rand, ungefaehr mittig), die in vielen Bildern an
    derselben Hoehe steht und sich dabei aendert – ein fester Titelbalken aendert sich nicht."""
    import numpy as np
    if len(frames) < 6:
        return False
    cands = []          # (Bild-Index, Mitte y, y0, y1, Maske)
    for k, im in enumerate(frames):
        a = np.asarray(im.convert("RGB"))
        H, W = a.shape[:2]
        m = _text_mask(a)
        prof = np.convolve(m.mean(axis=1), np.ones(5) / 5, mode="same")
        on = prof > 0.012
        y = 0
        while y < H:
            if not on[y]:
                y += 1
                continue
            y0 = y
            while y < H and on[y]:
                y += 1
            y1 = y
            hh = (y1 - y0) / H
            yc = (y0 + y1) / 2 / H
            if 0.022 <= hh <= 0.2 and yc > band + 0.03:
                cols = np.where(m[y0:y1].any(axis=0))[0]
                if len(cols):
                    wb = (cols[-1] - cols[0]) / W
                    xc = (cols[-1] + cols[0]) / 2 / W
                    if 0.08 <= wb <= 0.98 and abs(xc - 0.5) <= 0.15:
                        cands.append((k, yc, y0, y1, m))
    if not cands:
        return False
    best = None
    for _k, yc, *_r in cands:                    # haeufigste Hoehe
        group = [c for c in cands if abs(c[1] - yc) <= 0.06]
        frames_with = len({c[0] for c in group})
        if best is None or frames_with > best[0]:
            best = (frames_with, group)
    frames_with, group = best
    if frames_with < max(4, 0.35 * len(frames)):
        return False
    by_frame = {}
    for c in group:
        by_frame.setdefault(c[0], c)
    keys = sorted(by_frame)
    changed = pairs = 0
    for a, b in zip(keys, keys[1:]):
        if b != a + 1:
            continue
        ca, cb = by_frame[a], by_frame[b]
        y0, y1 = min(ca[2], cb[2]), max(ca[3], cb[3])
        ma, mb = ca[4][y0:y1], cb[4][y0:y1]
        union = int((ma | mb).sum())
        if union:
            pairs += 1
            if (ma ^ mb).sum() / union > 0.4:
                changed += 1
    return pairs >= 3 and changed / pairs >= 0.3


def meme_frames(ffmpeg, path, info, rect, t0, t1, fps=2.0, max_n=40, width=320):
    """Bilder nur vom Meme-Bereich (fuer die Untertitel-Pruefung)."""
    from PIL import Image
    sw, sh = info.get("w") or 1920, info.get("h") or 1080
    dur = max(0.5, t1 - t0)
    fps = min(fps, max_n / dur)
    fr = read_frames(ffmpeg, path, t0, dur, fps, 960, sw, sh, info.get("fps") or 60)
    x, y, w, h = rect
    out = []
    for _t, im in fr:
        W, H = im.size
        c = im.crop((int(x * W), int(y * H), max(int(x * W) + 2, int((x + w) * W)), max(int(y * H) + 2, int((y + h) * H))))
        nh = max(8, int(round(width * c.size[1] / max(1, c.size[0]))))
        out.append(c.resize((width, nh), Image.LANCZOS))
    return out


# ================================================================ Geometrie
def cam_crop(cam, src_w, src_h, panel_w, panel_h):
    """Ausschnitt der Facecam (Pixel) im Seitenverhaeltnis der Flaeche oben (mittig, nichts verzerrt)."""
    x, y, w, h = cam[0] * src_w, cam[1] * src_h, cam[2] * src_w, cam[3] * src_h
    a = panel_w / panel_h
    if w / h > a:
        nw = h * a
        x += (w - nw) / 2
        w = nw
    else:                       # zu hoch: eher unten abschneiden (dort ist oft Chat oder Tisch)
        nh = w / a
        if cam[1] <= 0.01:      # Facecam oben am Rand (Chat darunter): von oben an nehmen, sonst fehlt der Kopf
            pass
        elif cam[1] + cam[3] >= 0.99:
            y += h - nh         # unten am Rand: von unten an
        else:
            y += (h - nh) * 0.3
        h = nh
    return _even(x, y, w, h, src_w, src_h)


def _even(x, y, w, h, src_w, src_h):
    w = max(2, int(round(w)) // 2 * 2)
    h = max(2, int(round(h)) // 2 * 2)
    x = int(round(min(max(0.0, x), src_w - w)))
    y = int(round(min(max(0.0, y), src_h - h)))
    return (x, y, w, h)


def content_plan(rect, src_w, src_h, panel_w, panel_h, keep_top=False):
    """Wie der Inhalt (rect normiert) in die Flaeche unten kommt. keep_top: oben nichts abschneiden (das Meme
    hat oben einen Titelbalken, den Donut vorliest – der muss ganz zu sehen sein).

    -> {"crop": (x, y, w, h) Pixel, "size": (w, h), "pos": (x, y), "bg": unscharfer Rand?}"""
    rx, ry, rw, rh = rect[0] * src_w, rect[1] * src_h, rect[2] * src_w, rect[3] * src_h
    r, R = rw / rh, panel_w / panel_h
    if r >= R:                                   # breiter als die Flaeche
        if R / r >= MIN_VISIBLE_WIDTH:           # Hoehe fuellen, Seiten mittig abschneiden
            cw = rh * R
            return {"crop": _even(rx + (rw - cw) / 2, ry, cw, rh, src_w, src_h), "size": (panel_w, panel_h),
                    "pos": (0, 0), "bg": False}
        cw = rw * MIN_VISIBLE_WIDTH              # sehr breit: Mitte zeigen, oben/unten unscharf
        crop = _even(rx + (rw - cw) / 2, ry, cw, rh, src_w, src_h)
        h = int(round(panel_w * crop[3] / crop[2] / 2)) * 2
        return {"crop": crop, "size": (panel_w, h), "pos": (0, (panel_h - h) // 2), "bg": True}
    over = 1 - r / R                             # hoeher als die Flaeche
    if over <= MAX_TALL_CROP:                    # wenig: oben weniger abschneiden als unten (Titel bleibt)
        ch = rw / R
        top = 0.0 if keep_top else (rh - ch) * 0.35
        return {"crop": _even(rx, ry + top, rw, ch, src_w, src_h), "size": (panel_w, panel_h),
                "pos": (0, 0), "bg": False}
    crop = _even(rx, ry, rw, rh, src_w, src_h)   # viel: ganz zeigen, links/rechts unscharf
    w = int(round(panel_h * crop[2] / crop[3] / 2)) * 2
    return {"crop": crop, "size": (w, panel_h), "pos": ((panel_w - w) // 2, 0), "bg": True}


def _panel(inp, out, crop, size, pos, bg, W, H, sharpen=False):
    """ffmpeg-Filter fuer eine Flaeche W x H aus [inp]. crop None = ganzes Bild."""
    c = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else ""
    sh = ",unsharp=5:5:0.55:5:5:0" if sharpen else ""
    if not bg:
        return f"[{inp}]{c}scale={W}:{H}:flags=lanczos{sh},setsar=1[{out}]"
    fw, fh = size
    return (f"[{inp}]{c}split=2[{out}a][{out}b];"
            f"[{out}a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=20:2,"
            f"eq=brightness=-0.08:saturation=1.1[{out}bg];"
            f"[{out}b]scale={fw}:{fh}:flags=lanczos{sh}[{out}fg];"
            f"[{out}bg][{out}fg]overlay={pos[0]}:{pos[1]},setsar=1[{out}]")


def build_graph(parts, cam_h, fps, ass=None, fonts_dir=None):
    """Ein ffmpeg-Filtergraph fuer alle Teile -> ([vout], [aout]).

    parts: [{"main": Eingang, "cam": {"in", "crop", "sharpen"} oder None, "content": {"in", "crop", "size",
    "pos", "bg", "sharpen"}, "audio": bool}]"""
    from . import captions
    W, H = OUT_W, OUT_H
    ch = H - cam_h
    g, pairs = [], []
    for i, p in enumerate(parts):
        cam, con = p.get("cam"), p["content"]
        uses = {}
        for key, src in (("c", cam), ("m", con)):
            if src is not None:
                inp = p["main"] if src.get("in") is None else src["in"]
                uses.setdefault(inp, []).append(f"{key}{i}")
        for inp, labels in uses.items():
            if len(labels) == 1:
                g.append(f"[{inp}:v]null[{labels[0]}]")
            else:
                g.append(f"[{inp}:v]split={len(labels)}" + "".join(f"[{l}]" for l in labels))
        if cam is not None:
            g.append(_panel(f"c{i}", f"cp{i}", cam.get("crop"), (W, cam_h), (0, 0), False, W, cam_h,
                            cam.get("sharpen")))
            g.append(_panel(f"m{i}", f"mp{i}", con.get("crop"), con["size"], con["pos"], con["bg"], W, ch,
                            con.get("sharpen")))
            g.append(f"[cp{i}][mp{i}]vstack=inputs=2,fps={fps},format=yuv420p,setsar=1[v{i}]")
        else:   # keine Facecam: Inhalt fuellt den ganzen Short
            g.append(_panel(f"m{i}", f"v{i}x", con.get("crop"), con["size"], con["pos"], con["bg"], W, H,
                            con.get("sharpen")))
            g.append(f"[v{i}x]fps={fps},format=yuv420p,setsar=1[v{i}]")
        if p.get("audio_in") is not None:      # Ton des Original-Shorts (Stream stumm)
            g.append(f"[{p['audio_in']}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,"
                     f"apad,atrim=0:{p['duration']:.3f}[a{i}]")
        elif p.get("audio"):
            g.append(f"[{p['main']}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS[a{i}]")
        else:
            g.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{p['duration']:.3f}[a{i}]")
        pairs.append(f"[v{i}][a{i}]")
    if len(parts) > 1:
        g.append("".join(pairs) + f"concat=n={len(parts)}:v=1:a=1[vc][ac]")
        v, a = "vc", "ac"
    else:
        v, a = "v0", "a0"
    if ass:
        g.append(f"[{v}]{captions.ffmpeg_filter(ass, fonts_dir)}[vout]")
        v = "vout"
    return ";".join(g), v, a


# ================================================================ Auftrag als Job in der Warteschlange
class AutoJob(Job):
    auto = True

    def __init__(self, order, root, src_path):
        p0 = order["parts"][0]
        work = os.path.join(root, JOBS_DIR, "work", order["id"])
        super().__init__(p0["url"], {"title": order["title"], "channel": "", "duration": None}, p0["start"],
                         p0["end"], "video", order["quality"], "mp3", "original", True, work,
                         safe_filename(order["title"]) or order["id"])
        self.order = order
        self.root = root
        self.src_path = src_path            # die Auftragsdatei
        self.runner = AutoRunner
        self.open_in = None                 # Premiere uebernimmt der Watcher (Sequenz + Untertitelspur)
        self.open_mode = None
        self.vid = None
        self.finalized = False
        self.moved_to = None
        self.total = order["duration"]
        self._last_status = 0.0
        self.trims = None                   # je Teil (Anfang, Ende) im geladenen Teil
        self.captions_file = None           # .srt fuer Premiere
        self.captions_note = ""
        self.topaz = []                     # was Topaz gemacht hat (Modell, Einstellungen)
        self.premiere = None                # Stand der Uebergabe an Premiere
        self.align = None                   # je Teil: wo der Original-Short liegt (Vorschlaege)
        self.ae = None                      # Ergebnis des After-Effects-Schritts
        self.after = None                   # Rueckruf fuer den After-Effects-Schritt (setzt der Watcher)

    @property
    def duration(self):
        cur = super().duration
        return cur if self.status == Job.RUNNING and getattr(self, "_in_part", False) else self.total

    def format_label(self):
        n = len(self.order["parts"])
        return _("Auto-Clip · 9:16") + (_(" · {n} parts").format(n=n) if n > 1 else "")

    def status_dict(self):
        st = {Job.WAITING: "waiting", Job.RUNNING: "running", Job.DONE: "done", Job.FAILED: "failed",
              Job.CANCELLED: "cancelled"}.get(self.status, self.status)
        d = {"id": self.order["id"], "title": self.order["title"], "state": st,
             "progress": round(self.progress, 3), "stage": self.stage, "detail": self.detail,
             "error": self.error or None, "file": self.file if self.status == Job.DONE else None,
             "updated": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if self.trims is not None:
            d["parts"] = [{"start": round(p["start"] + a, 3), "end": round(p["start"] + b, 3)}
                          for p, (a, b) in zip(self.order["parts"], self.trims)]
        if self.captions_file or self.captions_note:
            d["captions"] = {"file": self.captions_file, "note": self.captions_note}
        if self.topaz:
            d["topaz"] = self.topaz
        if self.premiere:
            d["premiere"] = self.premiere
        if self.align:
            d["align"] = self.align
        if self.ae:
            d["ae"] = self.ae
        if self.order.get("suggestion"):
            d["suggestion"] = self.order["suggestion"]
        tail = getattr(self, "tail", None)
        if tail and self.status == Job.FAILED:
            d["log"] = list(tail)[-8:]
        return d

    def write_status(self, force=False):
        now = time.time()
        if not force and now - self._last_status < 1.0:
            return
        self._last_status = now
        p = os.path.join(self.root, JOBS_DIR, f"{self.order['id']}.status.json")
        _write_json(p, self.status_dict())


def _write_json(path, data):
    try:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except OSError:
        pass


class _AeStep:
    """Fortschritt des After-Effects-Schritts in den Auto-Clip-Job umrechnen (wie ein Task: set(), cancelled)."""

    def __init__(self, runner, lo, hi):
        self.r, self.lo, self.hi = runner, lo, hi

    def set(self, progress=None, label=None):
        p = None if progress is None else self.lo + (self.hi - self.lo) * max(0.0, min(1.0, progress))
        self.r.set(p, label, None)

    @property
    def cancelled(self):
        return bool(self.r.job._cancel)


class AutoRunner(Runner):
    """Laedt alle Teile, erkennt Facecam/Inhalt, schneidet die Raender sauber ab und rendert den Short in einem
    ffmpeg-Lauf. Untertitel kommen standardmaessig als .srt fuer Premiere daneben (nicht eingebrannt)."""

    def __init__(self, job, notify):
        super().__init__(job, notify)
        self._base = None          # beim Laden: Fortschritt dieses Teils beginnt hier
        job.tail = self.tail       # letzte Ausgaben (zum Nachsehen bei Fehlern)
        # Laden und Rendern mit niedriger Prioritaet - ausser im Turbo (ueber Nacht: volle Leistung)
        self.flags = BG if job.order.get("low_priority", True) else NO_WINDOW
        self.boost = False

    def set(self, progress=None, stage=None, detail=None):
        if progress is not None and self._base is not None:
            progress = self._base + progress
        super().set(progress, stage, detail)
        self.job.write_status()

    def run(self):
        j = self.job
        o = j.order
        j.status = Job.RUNNING
        j.started_at = time.time()
        self.set(0.0, _("Starting…"), "")
        base = tools.ytdlp_cmd()
        ffmpeg = tools.find_tool("ffmpeg")
        if not base or not ffmpeg:
            missing = [n for n, ok in (("yt-dlp", base), ("ffmpeg", ffmpeg)) if not ok]
            return self.fail(_("{names} missing. Install it under Settings → Tools.").format(names=" & ".join(missing)))
        os.makedirs(j.folder, exist_ok=True)
        files = []
        try:
            # 1) Teile laden (0 .. 0.4)
            done = 0.0
            n = len(o["parts"])
            for i, p in enumerate(o["parts"]):
                part_len = p["end"] - p["start"]
                local = self.local_part(p)
                if local:                   # schon geladen (z. B. der Vorschlag liegt in "Reactions")
                    files.append(local)
                    done += part_len
                    continue
                j.url, j.start, j.end = p["url"], p["start"], p["end"]
                j._in_part = True
                self._base = 0.4 * done / o["duration"]
                self.span = 0.4 * part_len / o["duration"]
                label = _("Downloading part {i} of {n}…").format(i=i + 1, n=n) if n > 1 else None
                if label:
                    self.set(0.0, label, "")
                ok, f = self.download_robust(base, ffmpeg, f"part{i + 1}")
                j._in_part = False
                self._base = None
                if j._cancel:
                    return self.cancelled()
                if not ok:
                    return self.fail(self.error_text())
                files.append(f)
                done += part_len
            # Fuer Anzeige und Bibliothek: ganzer Short statt des zuletzt geladenen Teils
            j.url, j.start, j.end = o["parts"][0]["url"], 0.0, o["duration"]
            # 1b) Original-Short im Teil wiederfinden: genau so schneiden wie das Original, stummen Stream-Ton ersetzen
            aligned = [None] * len(files)
            short_audio = None
            if o.get("short") or o.get("short_audio"):
                self.span = 0.4
                self.set(0.4, _("Finding the original Short in the stream…"), "")
                short_audio = self.get_short_audio(base, ffmpeg)
                if short_audio and not j._cancel:
                    aligned = self.align_parts(ffmpeg, files, short_audio)
                j.align = [({"a": round(x["a"], 2), "b": round(x["b"], 2), "offset": x["offset"], "score": x["score"],
                             "muted": x["muted"]} if x else None) for x in aligned]
            if j._cancel:
                return self.cancelled()
            # 2) Facecam und Inhalt erkennen (0.4 .. 0.44)
            from . import finish
            self.span = 0.4
            self.set(0.41, _("Finding the facecam and the meme…"), "")
            infos = [finish.probe(f) for f in files]
            lays = [part_layout(o, k) for k in range(len(files))]
            frames, cams = [], []
            for k, (f, info, lay) in enumerate(zip(files, infos, lays)):
                # Steht schon fest, welcher Bereich gezeigt wird (Original-Short gefunden): nur dort suchen
                rng = (aligned[k]["a"], aligned[k]["b"]) if aligned[k] else None
                fr, cam = self.detect_part(ffmpeg, f, info, lay, rng)
                frames.append(fr)
                cams.append(cam)
                if j._cancel:
                    return self.cancelled()
            auto = [k for k, lay in enumerate(lays) if lay["cam"] == "auto"]
            if auto:                    # gleiche Facecam in allen Teilen mit automatischer Erkennung
                uni = unify_cams([cams[k] for k in auto], [infos[k] for k in auto], o["layout"].get("cam_fallback"))
                for k, c in zip(auto, uni):
                    cams[k] = c
            plans = [self.plan_part(fr, info, lay, cam) for fr, info, lay, cam in zip(frames, infos, lays, cams)]
            # 3) Anfang und Ende jedes Teils pruefen (0.44 .. 0.47): erst ab offenem Meme, Schluss beim Wechsel
            trims = [(0.0, float(info.get("duration") or (p["end"] - p["start"])))
                     for info, p in zip(infos, o["parts"])]
            notes = [pl["note"] for pl in plans if pl.get("note")]
            for k, al in enumerate(aligned):
                if al:                      # wie im Original-Short geschnitten
                    trims[k] = (al["a"], al["b"])
            if o.get("trim", True):
                self.set(0.44, _("Checking where the meme starts and ends…"), "")
                for k in range(len(files)):
                    if j._cancel:
                        return self.cancelled()
                    if not frames[k] or o["parts"][k].get("trim") is False or aligned[k]:
                        continue
                    try:
                        chk = LayoutCheck(frames[k], cams[k], plans[k]["rect"], plans[k]["mode"])
                        a, b, note = find_edges(ffmpeg, files[k], infos[k], chk, lambda: j._cancel)
                    except Exception as ex:  # noqa – ohne Pruefung weitermachen
                        self.tail.append(f"edges part {k + 1}: {ex}")
                        continue
                    trims[k] = (a, b)
                    if note:
                        notes.append((_("part {i}").format(i=k + 1) + ": " if n > 1 else "") + note)
            j.trims = trims
            durs = [b - a for a, b in trims]
            self.save_thumb(files[0], infos[0], ffmpeg, trims[0][0])
            j.detail = " · ".join(notes)[:200]
            if j._cancel:
                return self.cancelled()
            # Eingaenge fuer ffmpeg: (Datei, Bereich oder None)
            inputs = [(f, trims[k]) for k, f in enumerate(files)]
            # 4) Topaz (0.47 .. 0.72)
            self.upscale_parts(ffmpeg, files, infos, plans, inputs, o, trims)
            if j._cancel:
                return self.cancelled()
            # Ton: wo der Stream stumm ist (Musik), kommt der Ton des Original-Shorts drunter - fuer den ganzen Teil
            audio_in = {}
            for k, al in enumerate(aligned):
                if al and short_audio and self.use_short_audio(al):
                    a, b = trims[k]
                    inputs.append((short_audio, (max(0.0, a - al["offset"]), max(0.0, a - al["offset"]) + (b - a))))
                    audio_in[k] = len(inputs) - 1
            if audio_in:
                notes.append(_("sound from the original Short (the stream was muted)"))
                j.detail = " · ".join(notes)[:200]
            # 5) Untertitel (.. 0.76): Woerter erkennen; Teile mit eigenen Untertiteln im Meme bleiben frei
            ass = fonts_dir = None
            words = None
            cap = o["captions"]
            if cap is not None:
                if cap.get("srt") or cap.get("words") is not None:
                    words = self.given_words(cap)
                else:
                    words = self.make_words(ffmpeg, files, infos, plans, trims, cap)
                if j._cancel:
                    return self.cancelled()
                if words and cap.get("mode") == "burn":
                    ass, fonts_dir = self.write_ass(words, cap, plans, trims)
            # 6) Short rendern (0.76 .. 0.98)
            fps = self.out_fps(infos)
            parts = []
            for k, (f, info, pl) in enumerate(zip(files, infos, plans)):
                parts.append({"main": k, "cam": pl["cam"], "content": pl["content"], "audio": info.get("audio"),
                              "duration": durs[k], "audio_in": audio_in.get(k)})
            graph, vlab, alab = build_graph(parts, o["layout"]["cam_height"], fps, ass, fonts_dir)
            out = self.unique_out(os.path.join(j.root, f"{j.name}.mp4"))
            tmp = out + ".part.mp4"
            total = sum(durs)
            self.span = 0.76
            ok = False
            for attempt in range(2):
                self.encoder, venc = tools.video_encoder(allow_hw=not self.no_hw)
                cmd = [ffmpeg, "-hide_banner", "-y"]
                for path, trim in inputs:
                    if trim:
                        cmd += ["-ss", f"{trim[0]:.3f}", "-t", f"{trim[1] - trim[0]:.3f}"]
                    cmd += ["-i", path]
                cmd += ["-filter_complex", graph, "-map", f"[{vlab}]", "-map", f"[{alab}]", *high_quality(venc),
                        "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-progress", "pipe:1", "-nostats",
                        tmp]
                ok = self.run_ffmpeg(cmd, _("Rendering the Short…"), total)
                if ok or j._cancel or self.encoder in (None, "libx264"):
                    break
                tools.hw_broken = True      # Grafikkarten-Encoder kam nicht klar -> CPU
                self.no_hw = True
            if j._cancel:
                self._cleanup(tmp)
                return self.cancelled()
            if not ok:
                self._cleanup(tmp)
                return self.fail(self.error_text() or _("Rendering the Short didn't work."))
            os.replace(tmp, out)
            j.file = out
            j.size = os.path.getsize(out)
            # 7) Untertitel als .srt neben den Short (zum Nachpruefen; bei "premiere" kommt sie als Spur rein)
            if words is not None:
                self.write_srt(out, words, track=cap.get("mode") == "premiere")
            # 8) After Effects: Vorlage mit Titel, rendern (Fehler dort lassen den fertigen Schnitt bestehen)
            if o.get("ae") and callable(getattr(j, "after", None)) and not j._cancel:
                self.span = 1.0
                self.set(0.98, _("After Effects …"), "")
                try:
                    j.ae = j.after(j, out, _AeStep(self, 0.98, 0.999)) or {}
                except Exception as ex:  # noqa – der Schnitt ist fertig, nur AE hat nicht geklappt
                    j.ae = {"error": str(ex)[:300]}
                    self.tail.append(f"after effects: {ex}")
            j.status = Job.DONE
            secs = time.time() - j.started_at
            self.set(1.0, _("Done"), _("{files}in {secs:.0f} s").format(files="", secs=secs))
        finally:
            j._in_part = False
            self._base = None
            if not o.get("keep_raw"):
                shutil.rmtree(j.folder, ignore_errors=True)
            j.write_status(force=True)

    # -------------------------------------------------- Vorschlaege: schon geladene Teile, Ton des Original-Shorts
    def local_part(self, p):
        """Schon geladene Datei des Teils (gleiche Laenge) - sonst None (dann wird geladen)."""
        f = p.get("file")
        if not f or not os.path.isfile(f):
            return None
        from . import finish
        dur = float(finish.probe(f).get("duration") or 0)
        want = p["end"] - p["start"]
        if dur <= 0 or abs(dur - want) > max(1.5, 0.05 * want):
            self.tail.append(f"local file skipped ({dur:.1f}s, expected {want:.1f}s): {f}")
            return None
        return f

    def get_short_audio(self, base, ffmpeg):
        """Ton des Original-Shorts: liegt er schon da (Vorschlaege: "… (Short-Audio).mp3"), sonst kurz laden."""
        j, o = self.job, self.job.order
        if o.get("short_audio") and os.path.isfile(o["short_audio"]):
            return o["short_audio"]
        if not o.get("short"):
            return None
        self.set(0.4, _("Downloading the sound of the original Short…"), "")
        cmd = base + tools.cookie_args() + [
            "--no-playlist", "--newline", "--no-colors", "--encoding", "utf-8", "--windows-filenames",
            "--force-overwrites", "--no-mtime", "--print", "after_move:SNIPLOAD_FILE:%(filepath)s",
            "-P", j.folder, "-o", "short_audio.%(ext)s", "--ffmpeg-location", ffmpeg, "-f", "ba/b",
            f"https://www.youtube.com/shorts/{o['short']}"]
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=180, creationflags=self.flags,
                               env=clean_env({"PYTHONIOENCODING": "utf-8"}), stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired) as ex:
            self.tail.append(f"short audio: {ex}")
            return None
        out = (r.stdout or b"").decode("utf-8", "replace")
        for line in out.splitlines():
            if line.startswith("SNIPLOAD_FILE:"):
                f = line[len("SNIPLOAD_FILE:"):].strip()
                if os.path.isfile(f):
                    return f
        for n in os.listdir(j.folder):
            if n.startswith("short_audio.") and not n.endswith((".part", ".ytdl")):
                return os.path.join(j.folder, n)
        self.tail.append("short audio: " + (out or (r.stderr or b"").decode("utf-8", "replace"))[-200:])
        return None

    def align_parts(self, ffmpeg, files, short_audio):
        from . import kurzton
        out = [None] * len(files)
        try:
            S = kurzton.load(ffmpeg, short_audio)
        except Exception as ex:  # noqa
            self.tail.append(f"short audio unreadable: {ex}")
            return out
        for k, f in enumerate(files):
            if self.job._cancel:
                break
            try:
                out[k] = kurzton.align(kurzton.load(ffmpeg, f), S)
            except Exception as ex:  # noqa – dann wie bisher: Anfang/Ende am Bild erkennen
                self.tail.append(f"align part {k + 1}: {ex}")
        return out

    @staticmethod
    def use_short_audio(al):
        """Stream-Ton ersetzen, sobald darin etwas stumm geschaltet ist (ab 1 s)."""
        n = sum(1 for w in al.get("windows") or () if w.get("kind") == "muted" and al["s0"] <= w["t"] < al["s1"])
        return n >= 2

    # -------------------------------------------------- Teile
    def detect_part(self, ffmpeg, path, info, lay, rng=None):
        """Standbilder holen und (falls nicht vorgegeben) die Facecam suchen. -> (Bilder, Box oder None)
        rng: (a, b) - nur aus diesem Bereich (der Teil, der spaeter zu sehen ist)."""
        cam = lay["cam"] if lay["cam"] not in ("auto", "none") else None
        if rng and rng[1] - rng[0] >= 1.0:
            frames = grab_frames(ffmpeg, path, rng[1] - rng[0], 12, rng[0])
        else:
            frames = grab_frames(ffmpeg, path, info.get("duration") or 10, 12)
        if lay["cam"] == "auto":
            cam, _msg = find_cam(frames, None)
        return frames, cam

    def plan_part(self, frames, info, lay, cam):
        """Facecam- und Inhaltsflaeche fuer einen Teil festlegen."""
        W, H = info.get("w") or 1920, info.get("h") or 1080
        note = "" if cam is not None or lay["cam"] == "none" else _("no facecam found")
        if lay["content"] == "full":
            rect, mode = (0.0, 0.0, 1.0, 1.0), "full"
        elif lay["content"] == "auto":
            rect, mode = content_rect([im for _t, im in frames or []], cam)
        else:
            rect, mode = lay["content"], "given"
        cam_h = lay["cam_height"]
        band = title_band([im for _t, im in frames or []][:6], rect) if frames and mode != "full" else 0.0
        keep = band >= 0.03
        if cam is not None:
            cc = cam_crop(cam, W, H, OUT_W, cam_h)
            cam_plan = {"in": None, "crop": cc, "sharpen": cc[3] < cam_h * 0.75}
            con = content_plan(rect, W, H, OUT_W, OUT_H - cam_h, keep)
        else:
            cam_plan = None
            con = content_plan(rect, W, H, OUT_W, OUT_H, keep)
        con["sharpen"] = con["crop"][2] < con["size"][0] * 0.75
        plan = {"cam_box": cam, "cam": cam_plan, "content": con, "mode": mode, "rect": rect, "note": note,
                "band": band}
        plan["caption_pos"] = caption_pos(plan, rect, band, W, H, cam_h if cam is not None else 0)
        return plan

    def save_thumb(self, path, info, ffmpeg, t0=0.0):
        try:
            from .util import thumbs_dir
            fr = read_frames(ffmpeg, path, t0 + 0.5, 0.1, None, 640, info.get("w") or 1920, info.get("h") or 1080)
            if fr:
                p = os.path.join(thumbs_dir(), f"auto_{self.job.order['id']}.jpg")
                fr[0][1].save(p, quality=85)
                self.job.thumb = p
        except Exception:
            pass

    def out_fps(self, infos):
        f = max([float(i.get("fps") or 30) for i in infos] or [30.0])
        if f > 50:
            return 60
        if f > 26:
            return 30
        return 25

    def unique_out(self, path):
        if not os.path.exists(path):
            return path
        stem, ext = os.path.splitext(path)
        for k in range(2, 200):
            p = f"{stem} ({k}){ext}"
            if not os.path.exists(p):
                return p
        return f"{stem} {int(time.time())}{ext}"

    # -------------------------------------------------- Topaz
    def upscale_parts(self, ffmpeg, files, infos, plans, inputs, o, trims):
        """Facecam (und auf Wunsch das Meme) mit Topaz hochskalieren - wie von Hand: Iris 3, Auto, "Recover
        original detail" 20, x2, nur der genutzte Bereich. Klappt das nicht, geht es mit der schnellen
        Skalierung weiter."""
        from . import upscale
        j = self.job
        cam_h = o["layout"]["cam_height"]
        for pl in plans:                        # Standard: Ausschnitte direkt aus dem Teil
            if pl["cam"]:
                pl["cam"]["in"] = None
            pl["content"]["in"] = None
        todo = []
        if o["upscale"] == "topaz" and upscale.topaz_ffmpeg():
            for k, pl in enumerate(plans):
                if pl["cam"] and pl["cam"]["crop"][3] < cam_h * 0.9:
                    todo.append((k, "cam", pl["cam"]["crop"]))
                con = pl["content"]
                want = o["parts"][k].get("upscale_content", o.get("upscale_content"))
                if want and con["size"][1] / con["crop"][3] > 1.3:
                    todo.append((k, "content", con["crop"]))
        elif o["upscale"] == "topaz":
            j.topaz.append("Topaz Video AI not found – fast scaling")
        for idx, (k, which, crop) in enumerate(todo):
            if j._cancel:
                return
            label = (_("Upscaling the facecam with Topaz…") if which == "cam" else _("Upscaling the meme with Topaz…"))
            self.set(0.47 + 0.25 * idx / len(todo), label, "")
            src = os.path.join(j.folder, f"{which}{k + 1}.mov")
            x, y, w, h = crop
            a, b = trims[k]
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}",
                                "-t", f"{b - a:.3f}", "-i", files[k], "-vf", f"crop={w}:{h}:{x}:{y}", "-an",
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "8", "-pix_fmt", "yuv420p", src],
                               capture_output=True, creationflags=self.flags, env=clean_env(), stdin=subprocess.DEVNULL)
            if r.returncode != 0:
                self.tail.append("crop: " + (r.stderr or b"").decode("utf-8", "replace")[-200:])
                continue
            dst = os.path.join(j.folder, f"{which}{k + 1}_up.mp4")
            cb = lambda f, idx=idx, label=label: self.set(0.47 + 0.25 * (idx + f) / len(todo), label, "")
            info = {"w": w, "h": h, "duration": b - a}
            if which == "cam":
                models = [(o.get("topaz_model") or "iris-3", upscale.IRIS_AUTO)]
            else:
                models = [(o["parts"][k].get("topaz_model") or "prob-4", upscale.IRIS_AUTO)]
            if models[0][0] != "prob-4":
                models.append(("prob-4", upscale.IRIS_AUTO))
            desc = None
            for model, params in models:
                try:
                    desc = upscale.topaz_video(src, dst, 2, info, cb, lambda: j._cancel, model=model,
                                               vram=o.get("topaz_vram") or TOPAZ_VRAM, flags=self.flags,
                                               params=params, log=self.tail)
                    break
                except Exception as ex:  # noqa
                    self.tail.append(f"topaz {model}: {ex}")
                    if j._cancel:
                        return
            if desc and os.path.exists(dst):
                j.topaz.append(f"part {k + 1} {which}: {desc}")
                inputs.append((dst, None))      # schon auf den genutzten Bereich gekuerzt
                plan = plans[k]["cam"] if which == "cam" else plans[k]["content"]
                plan["in"] = len(inputs) - 1
                plan["crop"] = None
                plan["sharpen"] = False
            else:
                j.topaz.append(f"part {k + 1} {which}: Topaz failed – fast scaling")

    # -------------------------------------------------- Untertitel
    def make_words(self, ffmpeg, files, infos, plans, trims, cap):
        """Woerter mit Zeiten (auf der Zeitachse des fertigen Shorts). Teile, deren Meme eigene Untertitel hat,
        bekommen keine (sonst stehen zwei Untertitel gleichzeitig im Bild). -> Liste oder None bei Fehler."""
        from . import captions
        j = self.job
        model = cap.get("model") or "fast"
        skip = []
        for k, pl in enumerate(plans):
            if cap.get("skip_burned", True) and pl["mode"] == "meme":
                try:
                    a, b = trims[k]
                    mf = meme_frames(ffmpeg, files[k], infos[k], pl["rect"], a, b)
                    if burned_captions(mf, pl.get("band") or 0.0):
                        skip.append(k)
                except Exception as ex:  # noqa
                    self.tail.append(f"burned captions part {k + 1}: {ex}")
        try:
            if not captions.whisper_exe():
                self.set(0.72, _("Downloading the AI speech engine…"), "")
                captions.install_whisper()
            if not captions.model_path(model):
                mb = captions.MODELS.get(model, captions.MODELS["fast"])[1]
                self.set(0.72, _("Downloading the AI model ({mb} MB, only once)…").format(mb=mb), "")
                captions.install_model(model)
            self.set(0.73, _("Creating captions…"), "")
            wav = os.path.join(j.folder, "audio16k.wav")
            cmd = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y"]
            for k, f in enumerate(files):
                a, b = trims[k]
                cmd += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", f]
            if len(files) > 1:
                cmd += ["-filter_complex", "".join(f"[{k}:a]" for k in range(len(files))) +
                        f"concat=n={len(files)}:v=0:a=1[a]", "-map", "[a]"]
            cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav]
            r = subprocess.run(cmd, capture_output=True, creationflags=BG, env=clean_env(),
                               stdin=subprocess.DEVNULL)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-200:])
            res = captions.transcribe(wav, model, cap.get("lang") or "en", False,
                                      lambda f: self.set(0.73 + 0.03 * f), lambda: j._cancel, flags=BG)
            words = list(res.get("words") or [])
        except Exception as ex:  # noqa – ohne Untertitel weitermachen
            self.tail.append(f"captions: {ex}")
            j.hint = "captions_failed"
            j.captions_note = f"failed: {ex}"[:200]
            return None
        # Woerter in Teilen mit eigenen Untertiteln weglassen
        bounds, t = [], 0.0
        for a, b in trims:
            bounds.append((t, t + (b - a)))
            t += b - a
        keep = []
        for w in words:
            mid = (float(w["t0"]) + float(w["t1"])) / 2
            k = next((i for i, (s0, s1) in enumerate(bounds) if s0 <= mid < s1), len(bounds) - 1)
            if k not in skip:
                keep.append(w)
        if skip:
            j.captions_note = _("no captions in part {parts}: the meme already has its own").format(
                parts=", ".join(str(k + 1) for k in skip)) if len(plans) > 1 else _(
                "no captions: the meme already has its own")
        return keep

    def given_words(self, cap):
        """Fertige Untertitel aus dem Auftrag (von Claude geprueft): .srt-Datei oder Wortliste."""
        j = self.job
        try:
            if cap.get("srt"):
                with open(cap["srt"], encoding="utf-8-sig") as f:
                    ws = parse_srt(f.read())
            else:
                ws = [{"w": str(w["w"]), "t0": float(w["t0"]), "t1": float(w["t1"])} for w in cap["words"]]
            j.captions_note = "checked captions from the order"
            self._given = True
            return ws
        except Exception as ex:  # noqa
            self.tail.append(f"captions: {ex}")
            j.captions_note = f"failed: {ex}"[:200]
            return None

    def write_ass(self, words, cap, plans, trims=None):
        """Untertitel in Komika Axis (wie in den Shorts) als ASS zum Einbrennen."""
        from . import captions
        j = self.job
        style = dict(CAPTION_STYLE)
        extra, note = caption_font()
        style.update(extra)
        if note:
            j.captions_note = (j.captions_note + " · " if j.captions_note else "") + note
        style["pos"] = self.caption_y(words, plans, trims)
        style.update(cap.get("style") or {})
        groups = caption_groups(words) if not (cap.get("srt") or cap.get("words")) else words
        ass = os.path.join(j.folder, "captions.ass")
        with open(ass, "w", encoding="utf-8") as f:
            f.write(captions.build_ass(groups, style, OUT_W, OUT_H))
        fonts_dir = captions.fonts_dir_for(style, tempfile.mkdtemp(prefix="snipload_fonts_"))
        return ass, fonts_dir

    @staticmethod
    def caption_y(words, plans, trims):
        """Hoehe der Untertitel: vom ersten Teil, in dem Untertitel vorkommen."""
        if trims and words:
            t, bounds = 0.0, []
            for a, b in trims:
                bounds.append((t, t + (b - a)))
                t += b - a
            first = float(words[0]["t0"])
            for k, (s0, s1) in enumerate(bounds):
                if s0 <= first < s1:
                    return plans[k]["caption_pos"]
        return plans[0]["caption_pos"]

    def write_srt(self, out, words, track=False):
        """<Short>.srt (ein Wort je Untertitel, wie in den Shorts) und <Short>.words.json neben den Short.
        track: die .srt soll in Premiere als Untertitelspur kommen (sonst nur zum Nachpruefen)."""
        j = self.job
        stem = os.path.splitext(out)[0]
        try:
            with open(stem + ".words.json", "w", encoding="utf-8") as f:
                json.dump({"words": words, "parts": j.trims}, f, ensure_ascii=False, indent=1)
            if not words:
                return
            with open(stem + ".srt", "w", encoding="utf-8") as f:
                f.write(words_to_srt(words, grouped=getattr(self, "_given", False)))
            if track:
                j.captions_file = stem + ".srt"
        except OSError as ex:
            self.tail.append(f"srt: {ex}")


def _srt_time(t):
    ms = int(round(max(0.0, t) * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def caption_groups(words, max_chars=8, max_gap=0.4):
    """Woerter zu Untertiteln wie Premieres "Untertitel erstellen" mit kurzer Zeilenlaenge: so viele Woerter, wie in
    max_chars Zeichen passen ("FOR A", "OKAY", "SATISFYING."); neuer Untertitel nach Satzende oder Pause."""
    ws = [dict(w, w=str(w.get("w", "")).strip()) for w in words if str(w.get("w", "")).strip()]
    out = []
    cur = None
    for w in ws:
        if cur is not None:
            gap = float(w["t0"]) - float(cur["t1"])
            if (len(cur["w"]) + 1 + len(w["w"]) <= max_chars and gap <= max_gap
                    and not cur["w"].endswith((".", "!", "?", ","))):
                cur = {"w": cur["w"] + " " + w["w"], "t0": cur["t0"], "t1": w["t1"]}
                continue
            out.append(cur)
        cur = {"w": w["w"], "t0": w["t0"], "t1": w["t1"]}
    if cur is not None:
        out.append(cur)
    return out


def words_to_srt(words, max_gap=0.6, min_len=0.25, upper=True, grouped=False):
    """Ein Wort (oder zwei kurze) je Untertitel, in Grossbuchstaben. Ein Untertitel bleibt stehen, bis der naechste
    kommt - aber nicht ueber Pausen hinweg. grouped: schon fertig eingeteilt (z. B. gepruefte .srt)."""
    out = []
    ws = [dict(w, w=str(w["w"]).strip()) for w in words if str(w.get("w", "")).strip()] if grouped else \
        caption_groups(words)
    for i, w in enumerate(ws):
        t0 = float(w["t0"])
        t1 = max(float(w["t1"]), t0 + min_len)
        if i + 1 < len(ws):
            nxt = float(ws[i + 1]["t0"])
            if nxt - t1 <= max_gap:
                t1 = max(t0 + 0.05, nxt)
            else:
                t1 = min(t1 + 0.15, nxt)
        txt = w["w"].upper() if upper else w["w"]
        out.append(f"{len(out) + 1}\n{_srt_time(t0)} --> {_srt_time(t1)}\n{txt}\n")
    return "\n".join(out)


def high_quality(venc):
    """Encoder-Argumente fuer den fertigen Short: hoehere Qualitaet als beim Laden (geht danach noch durch
    Premiere bzw. YouTube)."""
    a = list(venc)
    swap = {"-cq": "16", "-crf": "15", "-global_quality": "16", "-qp_i": "16", "-qp_p": "18"}
    for i, v in enumerate(a[:-1]):
        if v in swap:
            a[i + 1] = swap[v]
    return a


# ================================================================ Ordner beobachten
class Watcher:
    """Schaut alle paar Sekunden in den Auftragsordner und legt neue Auftraege in die Warteschlange."""

    def __init__(self, backend):
        self.b = backend
        self.known = {}          # Pfad der Auftragsdatei -> AutoJob
        self.bad = {}            # Pfad -> mtime (fehlerhaft, nicht nochmal melden)
        self._stop = False
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()
        threading.Thread(target=self._bridge, daemon=True).start()

    @staticmethod
    def _bridge():
        """Premiere-Erweiterung aktuell halten (die Logik laedt Premiere bei jedem Auftrag neu)."""
        try:
            from . import editors
            editors.update_premiere_bridge()
        except Exception:
            pass

    def root(self):
        if not self.b.cfg.get("autoclips"):
            return None
        d = self.b.cfg.get("autoclips_dir")
        return d if d and os.path.isdir(d) else None

    def _loop(self):
        while not self._stop:
            try:
                self.tick()
            except Exception:
                pass
            time.sleep(POLL)

    def tick(self):
        root = self.root()
        for path, job in list(self.known.items()):
            if not job.active and not job.finalized:
                self.finalize(job)
        if not root:
            return
        jd = os.path.join(root, JOBS_DIR)
        for sub in ("", "done", "failed"):
            os.makedirs(os.path.join(jd, sub), exist_ok=True)
        try:
            names = sorted(os.listdir(jd))
        except OSError:
            return
        for n in names:
            if not n.lower().endswith(".json") or n.endswith(".status.json") or n.endswith(".tmp"):
                continue
            path = os.path.join(jd, n)
            if path in self.known or not os.path.isfile(path):
                continue
            try:
                mtime = os.path.getmtime(path)
            except OSError:
                continue
            if self.bad.get(path) == mtime or time.time() - mtime < 1.0:   # noch im Schreiben?
                continue
            self.add(path, root, mtime)
        # Auftragsdatei geloescht -> Auftrag abbrechen (auch wenn er schon laeuft)
        for path, job in list(self.known.items()):
            if job.active and not os.path.exists(path):
                job.cancel()

    def add(self, path, root, mtime=None):
        oid = os.path.splitext(os.path.basename(path))[0]
        try:
            with open(path, encoding="utf-8-sig") as f:
                data = json.load(f)
            if isinstance(data, dict) and data.get("type") == "premiere":
                return self.add_premiere(path, root, data, oid, mtime)
            order = parse_order(data, oid)
        except (OSError, ValueError, OrderError) as ex:
            self.bad[path] = mtime
            msg = str(ex)
            _write_json(os.path.join(root, JOBS_DIR, f"{oid}.status.json"),
                        {"id": oid, "state": "failed", "error": f"invalid order: {msg}",
                         "updated": time.strftime("%Y-%m-%dT%H:%M:%S")})
            self._move(path, os.path.join(root, JOBS_DIR, "failed"))
            self.b.toast(_("Auto-Clips: the order {name} can't be read: {error}").format(name=oid, error=msg), "error")
            return None
        job = AutoJob(order, root, path)
        if order.get("ae"):
            job.after = getattr(self.b, "auto_ae", None)
        self.known[path] = job
        if self.b.server:
            self.b.server.allow(root)
        job.write_status(force=True)
        self.b.queue.add(job)
        if not order.get("suggestion"):      # Vorschlaege melden sich selbst (Seite "Vorschlaege")
            self.b.toast(_("Auto-Clips: new order “{title}”").format(title=order["title"]), "info")
        return job

    def finalize(self, job):
        job.finalized = True
        o = job.order
        if job.status == Job.DONE and o.get("open_in") == "premiere" and job.file:
            cap = o.get("captions") or {}
            if cap.get("review"):
                job.premiere = {"state": "waiting", "note": "captions are checked first"}
            else:
                job.premiere = self.send_premiere(job.root, o["id"], job.file, job.captions_file, o["title"],
                                                  start=bool(o.get("start_premiere")))
        job.write_status(force=True)
        sub = "done" if job.status == Job.DONE else "failed"
        job.moved_to = self._move(job.src_path, os.path.join(job.root, JOBS_DIR, sub))
        self.known.pop(job.src_path, None)
        cb = getattr(self.b, "auto_done", None)
        if cb:
            try:
                cb(job)
            except Exception:
                pass

    # -------------------------------------------------- Premiere
    def send_premiere(self, root, oid, video, srt, name, start=False):
        """Fertigen Short als neue Sequenz in Premiere anlegen (mit .srt als Untertitelspur). Premiere schreibt
        das Ergebnis nach _jobs/<id>.premiere.status.json."""
        from . import editors
        ed = next((e for e in editors.detect(self.b.cfg.get("custom_editors") or [])
                   if e.get("kind") == "premiere"), None)
        if not ed:
            self.b.toast(_("Auto-Clips: Premiere Pro wasn't found on this PC."), "error")
            return {"state": "failed", "error": "Premiere Pro not found"}
        result = os.path.join(root, JOBS_DIR, f"{oid}.premiere.status.json")
        try:
            os.remove(result)
        except OSError:
            pass
        try:
            res = editors.send_premiere(ed, [video], "short", name, captions=srt, result=result, start=start)
        except Exception as ex:  # noqa
            return {"state": "failed", "error": str(ex)[:200]}
        if res.get("first"):
            self.b.toast(_("Premiere integration installed. Restart Premiere once – after that clips arrive "
                           "automatically."), "info")
        elif res.get("running"):
            self.b.toast(_("Auto-Clips: “{title}” is going to Premiere as a new sequence.").format(title=name),
                         "success")
        else:
            self.b.toast(_("Auto-Clips: “{title}” is waiting for Premiere – it arrives as soon as you open a "
                           "project.").format(title=name), "info")
        return {"state": "sent", "first_install": bool(res.get("first")), "premiere_running": bool(res.get("running")),
                "result": result, "captions": srt}

    def add_premiere(self, path, root, data, oid, mtime=None):
        """Auftrag {"type": "premiere", "video": …, "captions": …}: nur an Premiere uebergeben."""
        st_path = os.path.join(root, JOBS_DIR, f"{oid}.status.json")
        try:
            req = parse_premiere_order(data, oid)
        except OrderError as ex:
            self.bad[path] = mtime
            _write_json(st_path, {"id": oid, "type": "premiere", "state": "failed", "error": str(ex),
                                  "updated": time.strftime("%Y-%m-%dT%H:%M:%S")})
            self._move(path, os.path.join(root, JOBS_DIR, "failed"))
            self.b.toast(_("Auto-Clips: the order {name} can't be read: {error}").format(name=oid, error=str(ex)),
                         "error")
            return None
        res = self.send_premiere(root, req["id"], req["video"], req["captions"], req["name"],
                                 start=bool(data.get("start_premiere")))
        ok = res.get("state") == "sent"
        _write_json(st_path, {"id": oid, "type": "premiere", "state": "done" if ok else "failed",
                              "premiere": res, "error": None if ok else res.get("error"),
                              "updated": time.strftime("%Y-%m-%dT%H:%M:%S")})
        self._move(path, os.path.join(root, JOBS_DIR, "done" if ok else "failed"))
        return None

    @staticmethod
    def _move(path, folder):
        try:
            os.makedirs(folder, exist_ok=True)
            dst = os.path.join(folder, os.path.basename(path))
            if os.path.exists(dst):
                stem, ext = os.path.splitext(dst)
                dst = f"{stem}.{int(time.time())}{ext}"
            os.replace(path, dst)
            return dst
        except OSError:
            return None

    def retry(self, old):
        """Auftrag nochmal (Exporte → Nochmal): die Auftragsdatei zurueck in den Ordner legen."""
        src = getattr(old, "moved_to", None)
        if not src or not os.path.exists(src):
            return False
        dst = os.path.join(old.root, JOBS_DIR, os.path.basename(old.src_path))
        try:
            os.replace(src, dst)
        except OSError:
            return False
        self.bad.pop(dst, None)
        return True
