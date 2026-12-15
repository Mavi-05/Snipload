"""Eigene Clown-Jumpscares: eine spannende Szene, dann rennt der Clown rein, Vollbild-Gesicht und Evans Nachbild
("are you okay?") - wie bei @itsevantan, nur mit Szenen, in denen eigentlich etwas anderes kommt.

Die Bausteine liegen nur auf dem eigenen PC im Einstellungsordner unter "clown" (sie stammen aus den Clown-Videos und
gehoeren nicht ins Programm):
  clown.json    {"fps": 30, "frames": [{"file": "c18.png", "x": 569, "y": 671, "anchor": [621.0, 815.0], "h": 145.0}, ...],
                 "after": "nachbild.mp4", "audio": "ton.wav", "audio_lead": 0.45, "scream_lead": 0.40}
  cNN.png       Clown mit Alpha, zugeschnitten - x/y: linke obere Ecke im 1080x1920-Bild, anchor: Mitte unten, h: Hoehe
  nachbild.mp4  ab dem Vollbild-Gesicht (Bild 0), ab Bild 1 kommt Evan rein - ohne Ton
  ton.wav       Schreck-Ton und Nachbild-Ton, beginnt audio_lead Sekunden bevor Evan reinkommt
Die Szene steht in der Meme-Liste ("eigen"):
  {"t_start": 5.0, "t_end": 9.05,      Ausschnitt; t_end = letztes Bild, bevor im Original etwas auftaucht
   "anchor": [520, 870],                da taucht der Clown auf (Mitte unten, im 1080x1920-Bild)
   "s0": 0.8,                           Groesse ganz am Anfang (1 = wie im Clown-Video)
   "g_far": 0.5, "g_near": 0.85,        Helligkeit hinten / vorne (dunkle Szenen: kleiner)
   "sat_far": 0.7,                      Farbe hinten (1 = unveraendert)
   "halten": true,                      liegt der Horizont der Szene viel tiefer als im Clown-Video (langer Flur, Strasse):
                                        den Versatz halten, bis der Clown gross ist - sonst "fliegt" er beim Naeherkommen hoch
   "ohne_evan": true}                   danach kein Evan: das Clown-Gesicht bleibt stehen, rueckt naeher und wackelt
Waehrend der Clown rennt, steht die Szene still (sonst taucht das Original-Monster auf).
"""
import json
import os
import random
import shutil
import subprocess
import tempfile

from . import tools
from .util import NO_WINDOW, clean_env, config_dir

W, H, FPS, SR = 1080, 1920, 30, 48000


class ClownError(Exception):
    pass


def folder():
    return os.path.join(config_dir(), "clown")


def scene_folder():
    return os.path.join(folder(), "szenen")


def _num(v, lo, hi, default):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return min(hi, max(lo, x))


def clean_scene(raw):
    """Szenen-Angaben aus der Liste pruefen -> dict oder None."""
    if not isinstance(raw, dict):
        return None
    try:
        t0, t1 = float(raw.get("t_start")), float(raw.get("t_end"))
        ax, ay = [float(v) for v in raw.get("anchor")]
    except (TypeError, ValueError):
        return None
    if not (0 <= t0 < t1 <= 600) or t1 - t0 < 0.5 or not (0 <= ax <= W and 0 <= ay <= H):
        return None
    return {"t_start": t0, "t_end": t1, "anchor": [ax, ay], "s0": _num(raw.get("s0"), 0.2, 3.0, 1.0),
            "g_far": _num(raw.get("g_far"), 0.2, 1.5, 1.0), "g_near": _num(raw.get("g_near"), 0.2, 1.5, 1.0),
            "sat_far": _num(raw.get("sat_far"), 0.0, 1.5, 1.0), "halten": bool(raw.get("halten")),
            "ohne_evan": bool(raw.get("ohne_evan"))}


def assets():
    """Bausteine vom eigenen PC -> dict (mit "dir") oder None, wenn etwas fehlt."""
    d = folder()
    try:
        with open(os.path.join(d, "clown.json"), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    frames = data.get("frames") if isinstance(data, dict) else None
    if not frames:
        return None
    for fr in frames:
        if not isinstance(fr, dict) or not os.path.isfile(os.path.join(d, str(fr.get("file") or ""))):
            return None
    for k in ("after", "audio"):
        if not os.path.isfile(os.path.join(d, str(data.get(k) or ""))):
            return None
    data["dir"] = d
    return data


def _np():
    import numpy as np
    return np


def _cv():
    import cv2
    return cv2


def _decoder(ff, path, t0=None, dur=None):
    cmd = [ff, "-v", "error", "-nostdin"]
    if t0 is not None:
        cmd += ["-ss", f"{t0:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", path, "-an", "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H}",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, env=clean_env())


def _frames(proc):
    np = _np()
    n = W * H * 3
    while True:
        buf = proc.stdout.read(n)
        if not buf or len(buf) < n:
            break
        yield np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    proc.stdout.close()
    proc.wait()


def _audio(ff, path, t0=None, dur=None):
    np = _np()
    cmd = [ff, "-v", "error", "-nostdin"]
    if t0 is not None:
        cmd += ["-ss", f"{t0:.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, env=clean_env(), timeout=300)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy()


def _glow(bgr):
    """Rote leuchtende Augen - die bleiben hell, auch wenn der Clown in einer dunklen Szene dunkler wird."""
    np, cv2 = _np(), _cv()
    b, g, r = [bgr[..., c].astype(np.int16) for c in range(3)]
    m = ((r > 170) & (r - g > 60) & (r - b > 40)).astype(np.float32)
    return cv2.GaussianBlur(m, (0, 0), 3)


def _composite(bg, spr, M, grade, sat):
    np, cv2 = _np(), _cv()
    rgba = cv2.warpAffine(spr, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    rgb = rgba[..., :3].astype(np.float32)
    a = rgba[..., 3:4].astype(np.float32) / 255.0
    if abs(grade - 1.0) > 1e-3 or abs(sat - 1.0) > 1e-3:
        gm = _glow(rgba[..., :3])[..., None]
        gray = rgb.mean(axis=2, keepdims=True)
        rgb = (gray + (rgb - gray) * sat) * grade * (1 - gm) + rgb * gm
    out = rgb * a + bg.astype(np.float32) * (1 - a)
    return np.clip(out, 0, 255).astype(np.uint8)


HALTEN_BIS, HALTEN_WEG = 540.0, 1250.0      # Clown-Hoehe (px): bis hier voller Versatz, ab hier wie im Clown-Video
HALTEN_SEK = 2.5                           # ohne Evan: so lange bleibt das Gesicht stehen
OHNE_EVAN_TON = 0.75                       # ohne Evan: so lange nach dem Schnitt laeuft der Schrei noch (danach kaeme "are you okay?")


def _halten(h):
    """Anteil des Versatzes bei Clown-Hoehe h (nur mit "halten"): erst ganz, dann schnell weg."""
    return min(1.0, max(0.0, (HALTEN_WEG - h) / (HALTEN_WEG - HALTEN_BIS)))


def build(scene_path, scene, out_path, progress=None, cancelled=None):
    """Szene + Clown + Nachbild -> out_path (1080x1920, 30 fps, H.264/AAC). -> {"cut": Sekunde, in der Evan kommt,
    "duration": Laenge}. scene: geprueft (clean_scene)."""
    np, cv2 = _np(), _cv()
    prog = progress or (lambda p: None)
    a = assets()
    if not a:
        raise ClownError("Bausteine fehlen")
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise ClownError("ffmpeg fehlt")
    d = a["dir"]
    sprites = []
    for fr in a["frames"]:
        im = cv2.imread(os.path.join(d, fr["file"]), cv2.IMREAD_UNCHANGED)
        if im is None or im.ndim != 3 or im.shape[2] != 4:
            raise ClownError("Clown-Bild kaputt: " + fr["file"])
        sprites.append((im, float(fr["x"]), float(fr["y"]), [float(v) for v in fr["anchor"]], float(fr["h"])))
    tmp = tempfile.mkdtemp(prefix="snipload_clown_")
    try:
        vid = os.path.join(tmp, "bild.mp4")
        enc = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS),
                                "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", vid],
                               stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, env=clean_env())
        t0, t1 = scene["t_start"], scene["t_end"]
        n_scene = int(round((t1 - t0) * FPS)) + 1
        total = n_scene + len(sprites) + 150
        written = 0

        def put(frame):
            nonlocal written
            enc.stdin.write(np.ascontiguousarray(frame).tobytes())
            written += 1
            if written % 10 == 0:
                prog(min(0.95, written / total))
                if cancelled and cancelled():
                    raise ClownError("abgebrochen")

        last = None
        try:
            for f in _frames(_decoder(ff, scene_path, t0, t1 - t0 + 0.5 / FPS)):
                put(f)
                last = f
            if last is None:
                raise ClownError("Szene ohne Bild")
            n_scene = written
            # Clown: hinten klein an der Stelle aus der Liste, vorne wie im Clown-Video
            h0, c0 = sprites[0][4], np.array(sprites[0][3])
            o0 = np.array(scene["anchor"], dtype=np.float64) - c0
            for im, x, y, anc, h in sprites:
                w = h0 / h                              # 1 = weit weg, gegen 0 = ganz nah
                s = 1.0 + (scene["s0"] - 1.0) * w
                o = o0 * (_halten(h) if scene.get("halten") else w)
                M = np.array([[s, 0, s * x + (1 - s) * anc[0] + o[0]],
                              [0, s, s * y + (1 - s) * anc[1] + o[1]]], np.float32)
                grade = scene["g_near"] + (scene["g_far"] - scene["g_near"]) * w
                sat = 1.0 + (scene["sat_far"] - 1.0) * w
                put(_composite(last, im, M, grade, sat))
            n_after = 0
            if scene.get("ohne_evan"):
                # Nur der Clown: erstes Nachbild (volles Gesicht, Evan noch nicht da) - rueckt naeher und wackelt
                face = next(_frames(_decoder(ff, os.path.join(d, a["after"]), 0.0, 1.5 / FPS)), None)
                if face is None:
                    raise ClownError("Nachbild fehlt")
                face = face.copy()
                n_hold = int(round(HALTEN_SEK * FPS))
                rnd = random.Random(int(scene["t_end"] * 1000))
                cx, cy = W / 2.0, H * 0.37             # da ist das Gesicht
                for i in range(n_hold):
                    k = i / max(1, n_hold - 1)
                    z = 1.0 + 0.16 * (1 - (1 - k) ** 2.5)
                    amp = 14.0 * max(0.0, 1.0 - i / (0.6 * FPS))
                    dx, dy = rnd.uniform(-amp, amp), rnd.uniform(-amp, amp)
                    M = np.array([[z, 0, (1 - z) * cx + dx], [0, z, (1 - z) * cy + dy]], np.float32)
                    put(cv2.warpAffine(face, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
                    n_after += 1
            else:
                for f in _frames(_decoder(ff, os.path.join(d, a["after"]))):
                    put(f)
                    n_after += 1
            if n_after < 2:
                raise ClownError("Nachbild fehlt")
        finally:
            try:
                enc.stdin.close()
            except OSError:
                pass
            enc.wait()
        if enc.returncode != 0:
            raise ClownError("Bild konnte nicht geschrieben werden")
        # Ton: Szene bis der Clown kommt, dann Schreck + Nachbild aus dem Clown-Video
        n_all = written
        dur = n_all / FPS
        t_cut = (n_scene + len(sprites) + 1) / FPS          # da kommt Evan rein
        mix = np.zeros((int(dur * SR) + SR, 2), np.float32)
        sa = _audio(ff, scene_path, t0, t1 - t0 + 0.1)
        stop = t_cut - float(a.get("scream_lead", 0.40))
        n = min(len(sa), int((stop + 0.03) * SR))
        if n > 0:
            sa = sa[:n]
            fo = min(n, int(0.07 * SR))
            sa[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
            mix[:n] += sa
        ca = _audio(ff, os.path.join(d, a["audio"]))
        lead = float(a.get("audio_lead", 0.45))
        p = max(0, int((t_cut - lead) * SR))
        fi = min(len(ca), int(0.01 * SR))
        if fi:
            ca[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
        if scene.get("ohne_evan"):
            keep = int((lead + OHNE_EVAN_TON) * SR)
            if len(ca) > keep:
                ca = ca[:keep].copy()
                fo = min(len(ca), int(0.25 * SR))
                ca[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        m = max(0, min(len(ca), len(mix) - p))
        mix[p:p + m] += ca[:m]
        mix = mix[:int(dur * SR)]
        fo = min(len(mix), int(0.15 * SR))
        if fo:
            mix[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        peak = float(np.abs(mix).max()) if len(mix) else 0.0
        if peak > 0.99:
            mix *= 0.99 / peak
        wav = os.path.join(tmp, "ton.f32")
        mix.astype(np.float32).tofile(wav)
        part = out_path + ".part.mp4"
        r = subprocess.run([ff, "-v", "error", "-y", "-i", vid, "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", wav,
                            "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", part],
                           capture_output=True, creationflags=NO_WINDOW, env=clean_env(), timeout=300)
        if r.returncode != 0 or not os.path.isfile(part):
            raise ClownError("Ton konnte nicht angelegt werden")
        os.replace(part, out_path)
        prog(1.0)
        return {"cut": round(t_cut, 3), "duration": round(dur, 3), "clown_at": round(t_cut - (len(sprites) + 1) / FPS, 3)}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
