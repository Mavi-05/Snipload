"""Deine Shorts: erkennt, ob ein Meme schon in einem deiner fertigen Shorts steckt, und welche Facecam du
damals dazu genommen hast.

Erkennung ueber einen Ton-Fingerabdruck wie bei Shazam: Spitzen im Spektrogramm (Zeit, Frequenz), je zwei
zu einem Hash (f1, f2, Abstand) verbunden. Steckt das Meme in einem Short, haben sehr viele Hashes denselben
Zeitversatz - das ergibt Treffer und Versatz zugleich, auch wenn im Short noch seine Stimme mitlaeuft.

Die fertigen Shorts sind 9:16; die Facecam liegt oben als Streifen ueber die ganze Breite. Der Streifen wird
erkannt (harte Kante zwischen Facecam und Meme) und fuer den Vorschlag passend zum Meme ausgeschnitten.

Fingerabdruecke werden je Datei zwischengespeichert (Pfad + Groesse + Aenderungszeit), damit nur neue Shorts
Zeit kosten.
"""
import hashlib
import json
import os
import subprocess
import threading

from . import finish, tools
from .i18n import _
from .util import NO_WINDOW, clean_env, config_dir

SR = 8000
NFFT = 512
HOP = 128
FPS = SR / HOP            # 62,5 Spektrogramm-Spalten je Sekunde
MAX_SECONDS = 240
FAN = 8                   # so viele Nachfolger je Spitze werden zu Hashes
PEAKS_PER_S = 30
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".webm")
CACHE_VERSION = 2
OUT_FOLDER = "Aus deinen Shorts"

_lock = threading.Lock()
_build_lock = threading.Lock()
_warming = threading.Event()
_mem = {"key": None, "index": None}
_state = {"f": 0.0, "msg": ""}


def _run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=NO_WINDOW, env=clean_env(),
                          stdin=subprocess.DEVNULL)


def _ff():
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise RuntimeError(_("ffmpeg is missing – install it in the settings first."))
    return ff


# ------------------------------------------------------------------ Fingerabdruck
def _audio(path, start=0.0, length=None):
    import numpy as np
    cmd = [_ff(), "-v", "error"]
    if start > 0:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-t", f"{min(length or MAX_SECONDS, MAX_SECONDS):.3f}", "-i", path, "-vn", "-ac", "1", "-ar", str(SR),
            "-f", "s16le", "-"]
    r = _run(cmd)
    return np.frombuffer(r.stdout or b"", np.int16).astype(np.float32) / 32768.0


def _spectrogram(x):
    import numpy as np
    n = 1 + (len(x) - NFFT) // HOP
    if n <= 0:
        return np.zeros((0, NFFT // 2 + 1), np.float32)
    x = np.ascontiguousarray(x)
    frames = np.lib.stride_tricks.as_strided(x, shape=(n, NFFT), strides=(x.strides[0] * HOP, x.strides[0]))
    spec = np.abs(np.fft.rfft(frames * np.hanning(NFFT).astype(np.float32), axis=1))
    return (20 * np.log10(spec + 1e-6)).astype(np.float32)


def _maxfilter(a, k, axis):
    import numpy as np
    out = a.copy()
    pad = [(0, 0), (0, 0)]
    pad[axis] = (k, k)
    p = np.pad(a, pad, mode="constant", constant_values=-1e9)
    size = a.shape[axis]
    for s in range(2 * k + 1):
        sl = [slice(None), slice(None)]
        sl[axis] = slice(s, s + size)
        np.maximum(out, p[tuple(sl)], out=out)
    return out


def peaks(x):
    """-> (Zeiten, Frequenzen) der markanten Spitzen, nach Zeit sortiert."""
    import numpy as np
    S = _spectrogram(x)
    if len(S) < 10:
        return np.zeros(0, np.int32), np.zeros(0, np.int32)
    S = S[:, 4:250]                                   # sehr tiefe und sehr hohe Toene weglassen
    loud = float(np.percentile(S, 99.5))
    m = _maxfilter(_maxfilter(S, 10, 1), 6, 0)
    cand = (S >= m) & (S > loud - 55) & (S > np.median(S, axis=1, keepdims=True) + 8)
    t, f = np.nonzero(cand)
    if len(t) == 0:
        return np.zeros(0, np.int32), np.zeros(0, np.int32)
    v = S[t, f]
    # Dichte begrenzen: je Sekunde die staerksten
    block = (t / FPS).astype(np.int32)
    order = np.lexsort((-v, block))
    t, f, block = t[order], f[order], block[order]
    first = np.r_[0, np.flatnonzero(np.diff(block)) + 1]
    rank = np.arange(len(t)) - np.repeat(first, np.diff(np.r_[first, len(t)]))
    keep = rank < PEAKS_PER_S
    t, f = t[keep], f[keep] + 4
    order = np.lexsort((f, t))
    return t[order].astype(np.int32), f[order].astype(np.int32)


def hashes(t, f):
    """-> (Hash, Zeit der ersten Spitze) fuer Paare von Spitzen."""
    import numpy as np
    hs, ts = [], []
    n = len(t)
    for k in range(1, FAN + 1):
        if n <= k:
            break
        dt = t[k:] - t[:-k]
        df = f[k:] - f[:-k]
        ok = (dt >= 1) & (dt <= 63) & (np.abs(df) <= 120)
        h = (f[:-k][ok].astype(np.uint32) << 15) | (f[k:][ok].astype(np.uint32) << 6) | dt[ok].astype(np.uint32)
        hs.append(h)
        ts.append(t[:-k][ok])
    if not hs:
        return np.zeros(0, np.uint32), np.zeros(0, np.int32)
    return np.concatenate(hs), np.concatenate(ts).astype(np.int32)


def fingerprint(path, start=0.0, length=None):
    t, f = peaks(_audio(path, start, length))
    return hashes(t, f)


# ------------------------------------------------------------------ Ordner mit fertigen Shorts
def _exe_dir():
    import sys
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return None


def folders(cfg):
    """Ordner mit seinen fertigen Shorts: eingestellt, sonst "Videos" neben dem Snipload-Ordner bzw. auf dem
    Desktop unter Youtube Shorts."""
    out = []
    if cfg.get("shorts_dir"):
        out.append(cfg["shorts_dir"])
    exe = _exe_dir()
    if exe:
        out.append(os.path.join(os.path.dirname(exe), "Videos"))
    home = os.path.expanduser("~")
    for desk in (os.path.join(home, "Desktop"), os.path.join(home, "OneDrive", "Desktop")):
        out.append(os.path.join(desk, "Youtube Shorts", "Videos"))
    seen, res = set(), []
    for d in out:
        k = os.path.normcase(os.path.abspath(d))
        if k not in seen and os.path.isdir(d):
            seen.add(k)
            res.append(d)
    return res


def _cache_dir():
    d = os.path.join(config_dir(), "pastshorts")
    os.makedirs(d, exist_ok=True)
    return d


def _key(path, st):
    raw = f"{CACHE_VERSION}|{os.path.normcase(os.path.abspath(path))}|{st.st_size}|{int(st.st_mtime)}"
    return hashlib.sha1(raw.encode("utf-8", "replace")).hexdigest()[:20]


def _list_videos(folder):
    out = []
    try:
        names = os.listdir(folder)
    except OSError:
        return out
    for n in names:
        p = os.path.join(folder, n)
        if os.path.splitext(n)[1].lower() in VIDEO_EXT and os.path.isfile(p):
            out.append(p)
    return sorted(out)


def _entry(path, cache):
    """Fingerabdruck + Eckdaten eines Shorts, aus dem Zwischenspeicher oder neu berechnet (None = kein Short)."""
    import numpy as np
    try:
        st = os.stat(path)
    except OSError:
        return None
    key = _key(path, st)
    fn = os.path.join(cache, key + ".npz")
    meta_fn = os.path.join(cache, key + ".json")
    if os.path.isfile(meta_fn):
        try:
            with open(meta_fn, encoding="utf-8") as f:
                meta = json.load(f)
            if not meta.get("short"):
                return None
            z = np.load(fn)
            return {**meta, "h": z["h"], "t": z["t"]}
        except (OSError, ValueError, KeyError):
            pass
    info = finish.probe(path)
    w, hgt, dur = int(info.get("w") or 0), int(info.get("h") or 0), float(info.get("duration") or 0)
    meta = {"path": path, "name": os.path.splitext(os.path.basename(path))[0], "w": w, "h_px": hgt,
            "dur": dur, "short": bool(hgt > w > 0 and 3 <= dur <= 300 and info.get("audio", True))}
    if meta["short"]:
        h, t = fingerprint(path)
        if len(h) < 30:
            meta["short"] = False
        else:
            np.savez_compressed(fn, h=h, t=t)
    try:
        with open(meta_fn, "w", encoding="utf-8") as f:
            json.dump(meta, f)
    except OSError:
        pass
    if not meta["short"]:
        return None
    return {**meta, "h": h, "t": t}


def build_index(cfg, progress=None, cancel=None):
    """Liest alle fertigen Shorts ein (neue werden berechnet) und baut den Suchindex im Speicher."""
    paths = []
    for d in folders(cfg):
        paths += _list_videos(d)
    key = tuple((p, os.path.getsize(p), int(os.path.getmtime(p))) for p in paths if os.path.isfile(p))
    # baut gerade jemand anderes (Vorbereitung im Hintergrund)? Dann dessen Fortschritt zeigen und warten
    while not _build_lock.acquire(timeout=0.3):
        if progress and _state["msg"]:
            progress(_state["f"], _state["msg"])
    try:
        with _lock:
            if _mem["key"] == key and _mem["index"] is not None:
                return _mem["index"]

        def prog(f, msg):
            _state["f"], _state["msg"] = f, msg
            if progress:
                progress(f, msg)
        try:
            return _build(paths, key, prog, cancel)
        finally:
            _state["f"], _state["msg"] = 0.0, ""
    finally:
        _build_lock.release()


def _build(paths, key, progress, cancel):
    import numpy as np
    cache = _cache_dir()
    shorts, H, S, T = [], [], [], []
    for i, p in enumerate(paths):
        if cancel and cancel():
            break
        if progress:
            progress(i / max(1, len(paths)), _("Getting to know your shorts … {n}/{total}").format(
                n=i + 1, total=len(paths)))
        try:
            e = _entry(p, cache)
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError):
            e = None
        if not e:
            continue
        sid = len(shorts)
        shorts.append({k: v for k, v in e.items() if k not in ("h", "t")})
        H.append(e["h"])
        S.append(np.full(len(e["h"]), sid, np.uint16))
        T.append(e["t"])
    if H:
        H, S, T = np.concatenate(H), np.concatenate(S), np.concatenate(T)
        order = np.argsort(H, kind="stable")
        index = {"shorts": shorts, "H": H[order], "S": S[order], "T": T[order]}
    else:
        index = {"shorts": [], "H": np.zeros(0, np.uint32), "S": np.zeros(0, np.uint16), "T": np.zeros(0, np.int32)}
    with _lock:
        _mem["key"], _mem["index"] = key, index
    return index


def match(index, q_h, q_t, top=3):
    """-> Treffer [{short, offset (s: Zeit im Short = Zeit im Meme + offset), hits, share}] bester zuerst."""
    import numpy as np
    H, S, T = index["H"], index["S"], index["T"]
    if len(H) == 0 or len(q_h) == 0:
        return []
    lo = np.searchsorted(H, q_h, "left")
    hi = np.searchsorted(H, q_h, "right")
    cnt = hi - lo
    total = int(cnt.sum())
    if total == 0:
        return []
    if total > 8_000_000:          # sehr haeufige Hashes (Stille, Brummen) nicht ausufern lassen
        keep = cnt < np.percentile(cnt[cnt > 0], 90)
        lo, hi, cnt, q_t = lo[keep], hi[keep], cnt[keep], q_t[keep]
        total = int(cnt.sum())
    starts = np.repeat(lo, cnt)
    within = np.arange(total) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    pos = starts + within
    qt = np.repeat(q_t, cnt)
    sid = S[pos].astype(np.int64)
    off = T[pos].astype(np.int64) - qt + (1 << 20)
    keyv = (sid << 22) | off
    u, c = np.unique(keyv, return_counts=True)
    # benachbarte Versaetze (+-1 Spalte) zusammenzaehlen
    best = {}
    for k, n in zip(u.tolist(), c.tolist()):
        s, o = k >> 22, (k & ((1 << 22) - 1)) - (1 << 20)
        b = best.get(s)
        if b is None or n > b[1]:
            best[s] = (o, n)
    res = []
    for s, (o, n) in best.items():
        near = c[(u >= ((s << 22) | (o - 1 + (1 << 20)))) & (u <= ((s << 22) | (o + 1 + (1 << 20))))].sum()
        res.append({"sid": int(s), "offset": o / FPS, "hits": int(near), "share": float(near) / len(q_h)})
    res.sort(key=lambda r: -r["hits"])
    # Zufallstreffer gibt es immer ein paar - ein echter Treffer liegt weit darueber
    noise = res[len(res) // 2]["hits"] if len(res) > 4 else 3
    out = []
    for r in res[:top]:
        if r["hits"] >= max(25, 6 * noise) and r["share"] >= 0.04:
            out.append({**r, "short": index["shorts"][r["sid"]]})
    return out


def find_all(cfg, meme_path, progress=None):
    """In welchen fertigen Shorts steckt dieses Meme? -> Treffer, bester zuerst (leer = in keinem)."""
    index = build_index(cfg, progress=lambda f, msg: progress(0.05 + 0.6 * f, msg) if progress else None)
    if not index["shorts"]:
        return []
    if progress:
        progress(0.7, _("Comparing with your shorts …"))
    q_h, q_t = fingerprint(meme_path)
    return match(index, q_h, q_t)


def warm(cfg):
    """Index im Hintergrund vorbereiten (beim Oeffnen der Seite), damit das erste Meme schnell geht."""
    if _warming.is_set():
        return
    _warming.set()

    def run():
        try:
            build_index(cfg)
        except Exception:  # noqa - beim Meme wird es nochmal versucht
            pass
        finally:
            _warming.clear()
    threading.Thread(target=run, daemon=True).start()


def thumbnail(clip, out, at):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    _run([_ff(), "-v", "error", "-y", "-ss", f"{max(0.0, at):.2f}", "-i", clip, "-frames:v", "1",
          "-vf", "scale=320:-2", "-q:v", "4", out], timeout=60)


# ------------------------------------------------------------------ Facecam im fertigen Short
def _keyframes(path, vf, count):
    """Nur Schluesselbilder dekodieren (schnell) -> Rohbytes der Bilder (Format laut vf)."""
    import numpy as np
    r = _run([_ff(), "-v", "error", "-skip_frame", "nokey", "-i", path, "-an", "-vf", vf, "-fps_mode", "passthrough",
              "-frames:v", str(count), "-f", "rawvideo", "-"], timeout=120)
    return np.frombuffer(r.stdout or b"", np.uint8)


def facecam_box(path, dur=None):
    """Wo im 9:16-Short die Facecam liegt -> (x, y, w, h) in Pixeln oder None.

    Seine Shorts haben die Facecam oben ueber die ganze Breite. Die Unterkante ist die Zeile, an der sich das
    Bild ueber die ganze Zeit am haeufigsten hart aendert (Facecam und Meme haben nichts miteinander zu tun)."""
    import numpy as np
    info = finish.probe(path)
    w, h = int(info.get("w") or 0), int(info.get("h") or 0)
    dur = dur or float(info.get("duration") or 0)
    if not (w and h and h > w):
        return None
    sw, sh = 108, int(round(108 * h / w))
    raw = _keyframes(path, f"scale={sw}:{sh},format=gray", 24)
    n = len(raw) // (sw * sh)
    if n < 3:
        return None
    fr = raw[: n * sw * sh].reshape(n, sh, sw).astype(np.float32)
    edge = np.abs(fr[:, 1:, :] - fr[:, :-1, :]).mean(axis=2)       # (n, sh-1)
    # Die Facecam ist ein 16:9-Streifen oben. Darunter beginnt das Meme, oft mit dem Titel als Balken darueber -
    # dessen Unterkante ist auch eine harte Kante, deshalb nur knapp um die 16:9-Hoehe suchen und im Zweifel
    # lieber ein paar Pixel weniger nehmen als ein Stueck Titel.
    score = np.median(edge, axis=0)
    expect = w * 9 / 16 * sh / h
    lo, hi = max(1, int(expect - 20 * sh / h * 1.0) - 1), min(len(score), int(expect + 4 * sh / h) + 1)
    y = lo + int(np.argmax(score[lo:hi])) if hi > lo else int(expect) - 1
    if score[y] < 4:
        y = int(expect - 8 * sh / h)
    box_h = min(int(w * 9 / 16), int((y + 1) * h / sh)) // 2 * 2
    if not has_face(path, (0, 0, w, box_h), dur):
        return None
    return (0, 0, w, box_h)


def has_face(path, box, dur):
    """Ist im Bereich in den meisten Bildern ein Gesicht?"""
    import cv2
    import numpy as np
    x, y, bw, bh = box
    sw = 320
    shh = int(round(sw * bh / bw)) // 2 * 2
    raw = _keyframes(path, f"crop={bw}:{bh}:{x}:{y},scale={sw}:{shh},format=gray", 10)
    n = len(raw) // (sw * shh)
    if n == 0:
        return False
    casc = cv2.CascadeClassifier(os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml"))
    found = 0
    for i in range(n):
        g = raw[i * sw * shh:(i + 1) * sw * shh].reshape(shh, sw)
        if len(casc.detectMultiScale(g, 1.1, 4, minSize=(shh // 5, shh // 5))):
            found += 1
    return found >= max(1, n // 3)


def cut_facecam(short_path, box, start, length, out_path):
    """Schneidet den Facecam-Streifen aus dem fertigen Short (mit dessen Ton: Meme + seine Reaktion)."""
    x, y, w, h = box
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    tmp = out_path + ".part.mp4"
    cmd = [_ff(), "-v", "error", "-y", "-ss", f"{max(0.0, start):.3f}", "-i", short_path, "-t", f"{length:.3f}",
           "-vf", f"crop={w}:{h}:{x}:{y}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp]
    r = _run(cmd, timeout=600)
    if r.returncode != 0 or not os.path.isfile(tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise RuntimeError(_("Couldn't cut the facecam out of your short."))
    os.replace(tmp, out_path)
    return out_path


def safe_name(name):
    keep = []
    for ch in name:
        keep.append(ch if (ch.isalnum() or ch in " ._-") else " ")
    out = " ".join("".join(keep).split()).strip(" .")
    return out[:80] or "Short"
