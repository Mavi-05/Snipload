"""Normale Clips vorbereiten, bevor Donut darueber reagiert:
- schwarze Balken oben/unten im Clip (Letterbox) erkennen - die kommen weg, oben ist dein eigener schwarzer Balken
  mit dem Titel;
- zu lange Clips kuerzen: zieht sich der Aufbau ewig (Hoehepunkt erst nach 13 s), fliegt die Mitte raus - der Anfang
  (worum geht es) und die letzten Sekunden vor dem Hoehepunkt bleiben; nach dem Hoehepunkt hoechstens noch ein paar
  Sekunden (bei "trocken" - er guckt nur blöd - ist direkt danach Schluss). Geschnitten wird nach Moeglichkeit an
  Schnitten, die der Clip sowieso hat.
"""
import os
import subprocess

from . import finish, tools
from .util import NO_WINDOW, clean_env

HEAD = 3.0            # so viel vom Anfang bleibt (worum geht es)
LEAD = 8.0            # so viel vor dem Hoehepunkt bleibt am Stueck
MAX_AT = 13.0         # kommt der Hoehepunkt spaeter, wird gekuerzt
TAIL = 5.0            # so lange laeuft es nach dem Hoehepunkt hoechstens weiter
TAIL_TROCKEN = 1.6    # er reagiert nicht - kurz nach dem Hoehepunkt ist Schluss
GANZ = ("traurig",)   # traurige Edits laufen mit ihrer Musik ganz durch - nie kuerzen
SNAP = 1.6            # so weit darf ein Schnitt zu einem Schnitt im Clip wandern (s)
MIN_SAVE_MID = 4.0    # aus der Mitte erst rausschneiden, wenn es mindestens so viel spart (s)
MIN_SAVE_TAIL = 1.5   # hinten erst abschneiden, wenn es mindestens so viel spart (s)


def _run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=NO_WINDOW, env=clean_env(),
                          stdin=subprocess.DEVNULL)


def _gray(ff, path, fps, w, h, a=0.0, b=None):
    import numpy as np
    cmd = [ff, "-hide_banner", "-v", "error", "-ss", f"{a:.3f}"] + (["-t", f"{b - a:.3f}"] if b else []) + \
          ["-i", path, "-an", "-vf", f"fps={fps},scale={w}:{h},format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = _run(cmd).stdout or b""
    n = len(raw) // (w * h)
    return np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w) if n else np.zeros((0, h, w), np.uint8)


def letterbox(path):
    """Schwarze Balken oben/unten (immer schwarz, ueber den ganzen Clip) -> (x, y, w, h) des Inhalts oder None."""
    ff = tools.find_tool("ffmpeg")
    info = finish.probe(path)
    w, h, dur = int(info.get("w") or 0), int(info.get("h") or 0), float(info.get("duration") or 0)
    if not ff or not w or not h or dur <= 0:
        return None
    sw, sh = 90, 160
    fr = _gray(ff, path, max(0.5, 12.0 / dur), sw, sh)
    if len(fr) < 3:
        return None
    rows = fr.max(axis=0).mean(axis=1)            # hellster Wert je Zeile ueber alle Bilder (gemittelt ueber die Breite)
    dark = rows < 22
    top = 0
    while top < sh and dark[top]:
        top += 1
    bot = sh
    while bot > top and dark[bot - 1]:
        bot -= 1
    if top < 0.04 * sh and sh - bot < 0.04 * sh:
        return None                                   # kein nennenswerter Balken
    if bot - top < 0.3 * sh:
        return None                                   # fast alles dunkel (Nacht-Szene) - lieber nichts abschneiden
    y0 = int(top * h / sh) + 2
    y1 = int(bot * h / sh) - 2
    hh = (y1 - y0) // 2 * 2
    return (0, y0, w // 2 * 2, hh) if hh > 32 else None


def scene_cuts(path, a=0.0, b=None):
    """Harte Schnitte im Clip (Sekunden)."""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        return []
    import numpy as np
    fps = 15
    fr = _gray(ff, path, fps, 96, 54, a, b).astype(np.float32)
    if len(fr) < 3:
        return []
    dd = np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))
    cuts = []
    for i in range(len(dd)):
        lo, hi = max(0, i - 6), min(len(dd), i + 7)
        nb = np.concatenate([dd[lo:i], dd[i + 1:hi]])
        if dd[i] > 9.0 and dd[i] > 3.5 * max(1.0, float(np.median(nb))):
            cuts.append(round(a + (i + 1) / fps, 3))
    return cuts


def _snap(t, cuts, lo, hi):
    """Naechster Schnitt im Clip in [lo, hi] um t, sonst t."""
    near = [c for c in cuts if lo <= c <= hi]
    return min(near, key=lambda c: abs(c - t)) if near else t


def plan(at, dur, cuts=(), art=None):
    """-> (Teile [(a, b)...], neuer Hoehepunkt) oder None (nichts zu kuerzen)."""
    if art in GANZ:
        return None
    tail = TAIL_TROCKEN if art == "trocken" else TAIL
    end = min(dur, at + tail)
    if art != "trocken" and end < dur:
        end = _snap(end, cuts, end - 0.3, min(dur, end + 1.5))    # nach dem Hoehepunkt gern an einem Schnitt aufhoeren
    if dur - end < (0.3 if art == "trocken" else MIN_SAVE_TAIL):
        end = dur                                                  # fast nichts gespart: lieber bis zum Ende
    a1 = _snap(HEAD, cuts, HEAD - 1.0, HEAD + SNAP)
    b1 = _snap(at - LEAD, cuts, at - LEAD - SNAP, at - LEAD + 1.0)
    if at <= MAX_AT or b1 - a1 < MIN_SAVE_MID:                     # Mitte nur raus, wenn es sich lohnt
        return None if end >= dur - 0.05 else ([(0.0, round(end, 3))], at)
    return [(0.0, round(a1, 3)), (round(b1, 3), round(end, 3))], round(a1 + (at - b1), 3)


def write(path, segs, out):
    """Teile des Clips (Bild + Ton) hintereinander in eine Datei; an den Schnitten ein ganz kurzer Ton-Uebergang."""
    ff = tools.find_tool("ffmpeg")
    info = finish.probe(path)
    audio = bool(info.get("audio"))
    graph, labels = [], []
    for k, (a, b) in enumerate(segs):
        graph.append(f"[0:v]trim=start={a:.3f}:end={b:.3f},setpts=PTS-STARTPTS[v{k}]")
        if audio:
            fade = f",afade=t=in:d=0.015,afade=t=out:st={max(0.0, b - a - 0.02):.3f}:d=0.02" if len(segs) > 1 else ""
            graph.append(f"[0:a]atrim=start={a:.3f}:end={b:.3f},asetpts=PTS-STARTPTS{fade}[a{k}]")
            labels.append(f"[v{k}][a{k}]")
        else:
            labels.append(f"[v{k}]")
    graph.append("".join(labels) + f"concat=n={len(segs)}:v=1:a={1 if audio else 0}" + ("[v][a]" if audio else "[v]"))
    cmd = [ff, "-hide_banner", "-v", "error", "-y", "-i", path, "-filter_complex", ";".join(graph), "-map", "[v]"]
    if audio:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out]
    r = _run(cmd, 600)
    if r.returncode != 0 or not os.path.isfile(out):
        raise RuntimeError((r.stderr or b"").decode("utf-8", "replace")[-300:] or "ffmpeg")
    return out


def prepare(path, at, dur, art, tmp, name="clip"):
    """Zu langen Clip kuerzen (in tmp) -> {"path", "at", "dur", "segs"} - unveraendert, wenn nichts zu tun ist."""
    dur = float(dur or finish.probe(path).get("duration") or 0.0)
    if art in GANZ:
        return {"path": path, "at": float(at), "dur": dur, "segs": None}
    cuts = scene_cuts(path) if at > MAX_AT or dur - at > TAIL else []
    p = plan(float(at), dur, cuts, art)
    if not p:
        return {"path": path, "at": float(at), "dur": dur, "segs": None}
    segs, new_at = p
    out = os.path.join(tmp, f"{name}_gekuerzt.mp4")
    write(path, segs, out)
    nd = float(finish.probe(out).get("duration") or sum(b - a for a, b in segs))
    return {"path": out, "at": new_at, "dur": nd, "segs": segs}
