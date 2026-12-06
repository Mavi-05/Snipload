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
    "captions": false | true | {"style": {…}, "model": "fast", "lang": "en"},
    "upscale": "topaz" | "fast",                          Topaz Video AI (falls installiert) oder schnell
    "topaz_model": "iris-3",
    "open_in": "premiere",                                danach an ein Schnittprogramm geben
    "keep_raw": false                                     geladene Rohteile behalten (zum Nachpruefen)
  }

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
MIN_VISIBLE_WIDTH = 0.42       # breiter Inhalt: mindestens so viel der Breite zeigen (sonst Rand unscharf)
MAX_TALL_CROP = 0.34           # hoher Inhalt (z. B. 9:16-Meme): bis zu so viel oben/unten abschneiden, damit er die Breite fuellt

# Einzelne Woerter in Comic-Schrift direkt unter dem Titelbalken des Memes (wie in @donutclipsz-Shorts).
# "pos" wird pro Auftrag aus der Lage des Titelbalkens berechnet, wenn der Auftrag keine Position vorgibt.
CAPTION_STYLE = {
    "preset": "comic", "font": "Bangers", "size": 4.2, "color": "#ffffff", "hl_color": "#ffffff",
    "hl_mode": "none", "outline": 10.0, "outline_color": "#000000", "shadow": 4.0, "shadow_color": "#000000",
    "box": False, "uppercase": True, "pos": 42.5, "words": 1, "lines": 1, "anim": "pop", "word_pop": False,
    "spacing": 1.0,
}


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
        parts.append({"url": u, "start": s, "end": e})
    if total > MAX_TOTAL:
        raise OrderError(f"too long ({int(total)} s, max. {MAX_TOTAL} s)")
    lay = data.get("layout") or {}
    if not isinstance(lay, dict):
        raise OrderError("layout: expected an object")
    cam = lay.get("cam", "auto")
    cam = "auto" if cam in (None, "auto") else _box(cam, "layout.cam")
    fb = lay.get("cam_fallback")
    fb = _box(fb, "layout.cam_fallback") if fb is not None else None
    content = lay.get("content", "auto")
    if content not in ("auto", "full", None):
        content = _box(content, "layout.content")
    cam_h = int(lay.get("cam_height") or CAM_H)
    cam_h = max(300, min(1100, cam_h)) // 2 * 2
    cap = data.get("captions")
    if cap is True:
        cap = {}
    if cap is not None and cap is not False and not isinstance(cap, dict):
        raise OrderError("captions: expected true/false or an object")
    up = data.get("upscale") or "fast"
    if up not in ("topaz", "fast"):
        raise OrderError("upscale: 'topaz' or 'fast'")
    q = str(data.get("quality") or "1080")
    if q not in ("best", "2160", "1440", "1080", "720"):
        q = "1080"
    return {
        "id": oid, "title": title, "parts": parts, "duration": total,
        "layout": {"cam": cam, "cam_fallback": fb, "content": content or "auto", "cam_height": cam_h},
        "captions": cap if isinstance(cap, dict) else None,
        "upscale": up, "topaz_model": str(data.get("topaz_model") or "iris-3"),
        "open_in": data.get("open_in") or None, "keep_raw": bool(data.get("keep_raw")), "quality": q,
    }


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
        if overlap > 0.5 * min(cw, X1 - X0) and (above or below):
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
    return (x0, y0, x1 - x0, y1 - y0), "meme"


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
    """Untertitel-Mitte (Prozent der Bildhoehe): knapp unter dem Titelbalken, sonst oben im Inhalt."""
    con = plan["content"]
    cx, cy, cw, ch = con["crop"]
    if cam_h and plan.get("cam"):
        top = cam_h
        scale = con["size"][1] / ch
        y_band = top + con["pos"][1] + (rect[1] * src_h + band * rect[3] * src_h - cy) * scale
    else:
        top = 0
        y_band = top + con["pos"][1]
    y = max(y_band, top + 20) + 64
    y = max(top + 70, min(OUT_H * 0.78, y))
    return round(100.0 * y / OUT_H, 2)


def grab_frames(ffmpeg, path, duration, n=12):
    """n Standbilder gleichmaessig aus der Datei (PIL, Originalgroesse) -> [(t, Bild)]."""
    from concurrent.futures import ThreadPoolExecutor
    from io import BytesIO
    from PIL import Image
    dur = max(0.5, float(duration or 0))
    ts = [min(dur - 0.15, 0.2 + (dur - 0.4) * (i + 0.5) / n) for i in range(n)]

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
    return box, res.get("message") or ""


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
    if top == 0 and bottom == n:
        return box
    ny, nh = y + h * top / n, h * (bottom - top) / n
    return (x, ny, w, nh)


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
        y += (h - nh) * 0.3
        h = nh
    return _even(x, y, w, h, src_w, src_h)


def _even(x, y, w, h, src_w, src_h):
    w = max(2, int(round(w)) // 2 * 2)
    h = max(2, int(round(h)) // 2 * 2)
    x = int(round(min(max(0.0, x), src_w - w)))
    y = int(round(min(max(0.0, y), src_h - h)))
    return (x, y, w, h)


def content_plan(rect, src_w, src_h, panel_w, panel_h):
    """Wie der Inhalt (rect normiert) in die Flaeche unten kommt.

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
        return {"crop": _even(rx, ry + (rh - ch) * 0.35, rw, ch, src_w, src_h), "size": (panel_w, panel_h),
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
        if p.get("audio"):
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
        self.open_in = order.get("open_in")
        self.open_mode = None
        self.vid = None
        self.finalized = False
        self.moved_to = None
        self.total = order["duration"]
        self._last_status = 0.0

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
        return {"id": self.order["id"], "title": self.order["title"], "state": st,
                "progress": round(self.progress, 3), "stage": self.stage, "detail": self.detail,
                "error": self.error or None, "file": self.file if self.status == Job.DONE else None,
                "updated": time.strftime("%Y-%m-%dT%H:%M:%S")}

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


class AutoRunner(Runner):
    """Laedt alle Teile, erkennt Facecam/Inhalt, rendert den Short in einem ffmpeg-Lauf."""

    def __init__(self, job, notify):
        super().__init__(job, notify)
        self._base = None          # beim Laden: Fortschritt dieses Teils beginnt hier
        job.tail = self.tail       # letzte Ausgaben (zum Nachsehen bei Fehlern)
        self.flags = BG            # Laden und Rendern mit niedriger Prioritaet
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
            # 1) Teile laden (0 .. 0.45)
            done = 0.0
            n = len(o["parts"])
            for i, p in enumerate(o["parts"]):
                part_len = p["end"] - p["start"]
                j.url, j.start, j.end = p["url"], p["start"], p["end"]
                j._in_part = True
                self._base = 0.45 * done / o["duration"]
                self.span = 0.45 * part_len / o["duration"]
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
            # 2) Facecam und Inhalt erkennen (0.45 .. 0.5)
            from . import finish
            self.span = 0.45
            self.set(0.46, _("Finding the facecam and the meme…"), "")
            infos = [finish.probe(f) for f in files]
            lay = o["layout"]
            frames, cams = [], []
            for f, info in zip(files, infos):
                fr, cam = self.detect_part(ffmpeg, f, info, lay)
                frames.append(fr)
                cams.append(cam)
                if j._cancel:
                    return self.cancelled()
            cams = unify_cams(cams, infos, lay.get("cam_fallback"))
            plans = [self.plan_part(fr, info, lay, cam) for fr, info, cam in zip(frames, infos, cams)]
            self.save_thumb(files[0], infos[0], ffmpeg)
            j.detail = " · ".join(pl["note"] for pl in plans if pl.get("note"))[:200]
            # 3) Topaz (0.5 .. 0.72)
            inputs = list(files)
            self.upscale_parts(ffmpeg, files, infos, plans, inputs, o)
            if j._cancel:
                return self.cancelled()
            # 4) Untertitel (.. 0.75)
            ass = fonts_dir = None
            if o["captions"] is not None:
                cap = dict(o["captions"])
                style = dict(cap.get("style") or {})
                style.setdefault("pos", plans[0]["caption_pos"])
                cap["style"] = style
                ass, fonts_dir = self.make_captions(ffmpeg, files, infos, cap)
                if j._cancel:
                    return self.cancelled()
            # 5) Short rendern (0.75 .. 0.97)
            fps = self.out_fps(infos)
            parts = []
            for k, (f, info, pl) in enumerate(zip(files, infos, plans)):
                parts.append({"main": k, "cam": pl["cam"], "content": pl["content"], "audio": info.get("audio"),
                              "duration": info.get("duration") or (o["parts"][k]["end"] - o["parts"][k]["start"])})
            graph, vlab, alab = build_graph(parts, o["layout"]["cam_height"], fps, ass, fonts_dir)
            out = self.unique_out(os.path.join(j.root, f"{j.name}.mp4"))
            tmp = out + ".part.mp4"
            total = sum(p["duration"] for p in parts)
            self.span = 0.75
            ok = False
            for attempt in range(2):
                self.encoder, venc = tools.video_encoder(allow_hw=not self.no_hw)
                cmd = [ffmpeg, "-hide_banner", "-y"]
                for f in inputs:
                    cmd += ["-i", f]
                cmd += ["-filter_complex", graph, "-map", f"[{vlab}]", "-map", f"[{alab}]", *venc,
                        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-progress", "pipe:1", "-nostats", tmp]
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
            j.status = Job.DONE
            secs = time.time() - j.started_at
            self.set(1.0, _("Done"), _("{files}in {secs:.0f} s").format(files="", secs=secs))
        finally:
            j._in_part = False
            self._base = None
            if not o.get("keep_raw"):
                shutil.rmtree(j.folder, ignore_errors=True)
            j.write_status(force=True)

    # -------------------------------------------------- Teile
    def detect_part(self, ffmpeg, path, info, lay):
        """Standbilder holen und (falls nicht vorgegeben) die Facecam suchen. -> (Bilder, Box oder None)"""
        frames = []
        cam = lay["cam"] if lay["cam"] != "auto" else None
        if cam is None or lay["content"] == "auto":
            frames = grab_frames(ffmpeg, path, info.get("duration") or 10, 12)
        if lay["cam"] == "auto":
            cam, _msg = find_cam(frames, None)
        return frames, cam

    def plan_part(self, frames, info, lay, cam):
        """Facecam- und Inhaltsflaeche fuer einen Teil festlegen."""
        W, H = info.get("w") or 1920, info.get("h") or 1080
        note = "" if cam is not None else _("no facecam found")
        if lay["content"] == "full":
            rect, mode = (0.0, 0.0, 1.0, 1.0), "full"
        elif lay["content"] == "auto":
            rect, mode = content_rect([im for _t, im in frames or []], cam)
        else:
            rect, mode = lay["content"], "given"
        cam_h = lay["cam_height"]
        if cam is not None:
            cc = cam_crop(cam, W, H, OUT_W, cam_h)
            cam_plan = {"in": None, "crop": cc, "sharpen": cc[3] < cam_h * 0.75}
            con = content_plan(rect, W, H, OUT_W, OUT_H - cam_h)
        else:
            cam_plan = None
            con = content_plan(rect, W, H, OUT_W, OUT_H)
        con["sharpen"] = con["crop"][2] < con["size"][0] * 0.75
        band = title_band([im for _t, im in frames or []][:6], rect) if frames and mode != "full" else 0.0
        plan = {"cam_box": cam, "cam": cam_plan, "content": con, "mode": mode, "rect": rect, "note": note,
                "band": band}
        plan["caption_pos"] = caption_pos(plan, rect, band, W, H, cam_h if cam is not None else 0)
        return plan

    def save_thumb(self, path, info, ffmpeg):
        try:
            from .util import thumbs_dir
            fr = grab_frames(ffmpeg, path, info.get("duration") or 5, 1)
            if fr:
                p = os.path.join(thumbs_dir(), f"auto_{self.job.order['id']}.jpg")
                im = fr[0][1]
                im.thumbnail((640, 640))
                im.save(p, quality=85)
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
    def upscale_parts(self, ffmpeg, files, infos, plans, inputs, o):
        """Facecam- und Inhalts-Ausschnitt mit Topaz hochskalieren (wie von Hand: Iris 3). Klappt das nicht,
        geht es mit der schnellen Skalierung weiter."""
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
                    todo.append((k, "cam", pl["cam"]["crop"], cam_h / pl["cam"]["crop"][3]))
                con = pl["content"]
                need = con["size"][1] / con["crop"][3]
                if need > 1.3:
                    todo.append((k, "content", con["crop"], need))
        for idx, (k, which, crop, need) in enumerate(todo):
            if j._cancel:
                return
            label = (_("Upscaling the facecam with Topaz…") if which == "cam" else _("Upscaling the meme with Topaz…"))
            self.set(0.5 + 0.22 * idx / len(todo), label, "")
            src = os.path.join(j.folder, f"{which}{k + 1}.mov")
            x, y, w, h = crop
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", files[k], "-vf",
                                f"crop={w}:{h}:{x}:{y}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "10",
                                "-pix_fmt", "yuv420p", src], capture_output=True, creationflags=BG,
                               env=clean_env(), stdin=subprocess.DEVNULL)
            if r.returncode != 0:
                continue
            factor = 2           # x2 reicht (danach nur noch wenig skalieren) und ist viel schneller als x3/x4
            dst = os.path.join(j.folder, f"{which}{k + 1}_up.mp4")
            cb = lambda f, idx=idx: self.set(0.5 + 0.22 * (idx + f) / len(todo), label, "")
            info = {"w": w, "h": h, "duration": infos[k].get("duration")}
            ok = False
            for model in dict.fromkeys([o.get("topaz_model") or "iris-3", "prob-4"]):
                try:
                    upscale.topaz_video(src, dst, factor, info, cb, lambda: j._cancel, model=model,
                                        vram=TOPAZ_VRAM, flags=BG)
                    ok = os.path.exists(dst)
                    break
                except Exception as ex:  # noqa
                    self.tail.append(f"topaz {model}: {ex}")
                    if j._cancel:
                        return
            if ok:
                inputs.append(dst)
                plan = plans[k]["cam"] if which == "cam" else plans[k]["content"]
                plan["in"] = len(inputs) - 1
                plan["crop"] = None
                plan["sharpen"] = False

    # -------------------------------------------------- Untertitel
    def make_captions(self, ffmpeg, files, infos, cap):
        from . import captions
        j = self.job
        model = cap.get("model") or "fast"
        style = dict(CAPTION_STYLE, **(cap.get("style") or {}))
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
            for f in files:
                cmd += ["-i", f]
            if len(files) > 1:
                cmd += ["-filter_complex", "".join(f"[{k}:a]" for k in range(len(files))) +
                        f"concat=n={len(files)}:v=0:a=1[a]", "-map", "[a]"]
            cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav]
            r = subprocess.run(cmd, capture_output=True, creationflags=BG, env=clean_env(),
                               stdin=subprocess.DEVNULL)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-200:])
            res = captions.transcribe(wav, model, cap.get("lang") or "en", False,
                                      lambda f: self.set(0.73 + 0.02 * f), lambda: j._cancel, flags=BG)
            words = res["words"]
            if not words:
                return None, None
            ass = os.path.join(j.folder, "captions.ass")
            with open(ass, "w", encoding="utf-8") as f:
                f.write(captions.build_ass(words, style, OUT_W, OUT_H))
            fonts_dir = captions.fonts_dir_for(style, tempfile.mkdtemp(prefix="snipload_fonts_"))
            return ass, fonts_dir
        except Exception as ex:  # noqa – ohne Untertitel weitermachen
            self.tail.append(f"captions: {ex}")
            j.hint = "captions_failed"
            return None, None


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
        self.known[path] = job
        if self.b.server:
            self.b.server.allow(root)
        job.write_status(force=True)
        self.b.queue.add(job)
        self.b.toast(_("Auto-Clips: new order “{title}”").format(title=order["title"]), "info")
        return job

    def finalize(self, job):
        job.finalized = True
        job.write_status(force=True)
        sub = "done" if job.status == Job.DONE else "failed"
        job.moved_to = self._move(job.src_path, os.path.join(job.root, JOBS_DIR, sub))
        self.known.pop(job.src_path, None)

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
