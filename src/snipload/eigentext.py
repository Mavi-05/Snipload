"""Hat ein Meme eigenen eingebrannten Text oben (Ueberschrift, Untertitel wie "Bowling Ball", "Can it survive?")?
Dann kommt in After Effects kein Titel drueber (der wuerde direkt darueber kleben), nur das Watermark.

Erkennung ohne Texterkennung: Text steht still, waehrend sich das Bild darunter bewegt. Zwischen zwei Bildern bleiben
also genau an der Schrift viele kleine, kontrastreiche Kanten gleich - in einer Zeile, im oberen Teil des Bildes.
Steht die Kamera selbst still, laesst sich das nicht unterscheiden - dann lieber "kein eigener Text" (Titel bleibt).
"""
import subprocess

from . import finish, tools
from .util import NO_WINDOW, clean_env

SW, SH = 270, 480          # Analyse-Groesse (9:16)
FRAMES = 12                # so viele Bilder vor dem Jumpscare
TOP = 0.42                 # nur Text in diesem oberen Teil zaehlt (da sitzt auch dein Titel)
MOVE_MIN = 4.0             # mittlere Bildaenderung zwischen zwei Bildern, ab der "das Bild bewegt sich" gilt


def _boxes(cv2, np, g1, g2):
    """Textzeilen, die zwischen zwei Bildern stillstehen -> [(x, y, w, h, Dichte)]"""
    e1 = cv2.Canny(g1, 60, 160) > 0
    e2 = cv2.Canny(g2, 60, 160) > 0
    st = (e1 & e2 & (cv2.absdiff(g1, g2) < 10)).astype(np.uint8)
    m = cv2.morphologyEx(st, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3)))
    n, _lab, stats, _cen = cv2.connectedComponentsWithStats(m, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, _area = (int(v) for v in stats[i])
        if not (6 <= h <= 45 and w >= 0.25 * SW and w >= 2.2 * h):         # Zeile, kein einzelnes Emoji
            continue
        sub = st[y:y + h, x:x + w]
        dens = float(sub.mean())
        k = cv2.connectedComponentsWithStats(sub, 8)[0] - 1          # viele Buchstaben, keine lange Linie
        if dens >= 0.10 and k >= 5 and y + h / 2.0 < TOP * SH:
            out.append((x, y, w, h, round(dens, 2)))
    return out


def check(path, bis=None):
    """-> {"text": bool, "hits": n, "moving": n}. bis = bis hier suchen (z. B. kurz vor dem Jumpscare)."""
    ff = tools.find_tool("ffmpeg")
    if not ff or not path:
        return {"text": False, "hits": 0, "moving": 0}
    import cv2
    import numpy as np
    dur = float(finish.probe(path).get("duration") or 0.0)
    end = (float(bis) - 0.4) if bis else dur * 0.6
    if dur:
        end = min(end, dur - 0.1)
    a = 0.2
    end = max(a + 0.6, end)
    fps = (FRAMES - 1) / (end - a)
    vf = (f"fps={fps:.5f},scale={SW}:{SH}:force_original_aspect_ratio=decrease,"
          f"pad={SW}:{SH}:(ow-iw)/2:(oh-ih)/2,format=gray")
    r = subprocess.run([ff, "-hide_banner", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{end - a + 0.05:.3f}", "-i", path,
                        "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, timeout=120,
                       creationflags=NO_WINDOW, env=clean_env(), stdin=subprocess.DEVNULL)
    raw = r.stdout or b""
    n = len(raw) // (SW * SH)
    fr = np.frombuffer(raw[:n * SW * SH], np.uint8).reshape(n, SH, SW) if n else []
    hits = moving = 0
    for g1, g2 in zip(fr, fr[1:]):
        if float(cv2.absdiff(g1, g2).mean()) < MOVE_MIN:
            continue                       # Bild steht: Text und Hintergrund nicht zu unterscheiden
        moving += 1
        if _boxes(cv2, np, g1, g2):
            hits += 1
    return {"text": moving >= 4 and hits >= max(3, 0.4 * moving), "hits": hits, "moving": moving}
