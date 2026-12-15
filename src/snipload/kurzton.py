"""Ton des Original-Shorts im geladenen Stream-Teil wiederfinden.

Wofuer: Ein Vorschlag ist ein Short eines anderen Kanals, dessen Stelle im Stream gefunden wurde (mit etwas Luft davor
und danach). Liegt der Ton des Shorts daneben, sagt der Abgleich
  - wo genau der Short im geladenen Teil anfaengt und aufhoert (so geschnitten wie das Original, das ja schon viral ging),
  - ob im Stream-VOD der Ton stumm ist (YouTube schaltet Musik stumm) - dann kommt der Ton des Shorts drunter.

Verfahren: beide Tonspuren als Mono 8 kHz, daraus je 10 ms ein Merkmal (Lautstaerke in 12 Baendern), grob per
Kreuzkorrelation der Bandverlaeufe, dann fein am Signal selbst (+-40 ms). Danach wird in halben Sekunden geprueft, wo
der Short wirklich zum Teil passt (bei Shorts aus mehreren Stellen passt jeder Teil nur zu einem Stueck des Shorts)."""
import subprocess

from .util import NO_WINDOW, clean_env

SR = 8000
HOP = 80                 # 10 ms
WIN = 256
BANDS = 12
STEP = 0.5               # Pruefabschnitte in Sekunden
MUTED_DB = -52.0         # leiser als das = Stream stumm
MIN_SCORE = 0.32         # so gut muss die Korrelation der Baender mindestens sein


class AlignError(Exception):
    pass


def _np():
    import numpy as np
    return np


def load(ffmpeg, path, start=None, dur=None):
    """Ton als float32-Mono (8 kHz)."""
    np = _np()
    cmd = [ffmpeg, "-hide_banner", "-v", "error", "-nostdin"]
    if start:
        cmd += ["-ss", f"{start:.3f}"]
    if dur:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    r = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, env=clean_env(), timeout=300)
    if r.returncode != 0 and not r.stdout:
        raise AlignError((r.stderr or b"").decode("utf-8", "replace").strip()[-200:] or "ffmpeg")
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768.0


def features(x):
    """Je 10 ms: log-Energie in BANDS Baendern (300 Hz .. 3,6 kHz) und Gesamtpegel in dB."""
    np = _np()
    n = max(0, (len(x) - WIN) // HOP + 1)
    if n < 4:
        return np.zeros((0, BANDS), np.float32), np.zeros(0, np.float32)
    idx = np.arange(WIN)[None, :] + HOP * np.arange(n)[:, None]
    fr = x[idx] * np.hanning(WIN).astype(np.float32)[None, :]
    spec = np.abs(np.fft.rfft(fr, axis=1)) ** 2
    freqs = np.fft.rfftfreq(WIN, 1.0 / SR)
    edges = np.geomspace(300, 3600, BANDS + 1)
    feat = np.zeros((n, BANDS), np.float32)
    for b in range(BANDS):
        m = (freqs >= edges[b]) & (freqs < edges[b + 1])
        feat[:, b] = spec[:, m].sum(1)
    level = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-10)
    return np.log(feat + 1e-7), level.astype(np.float32)


def _xcorr_feat(fa, fb):
    """Kreuzkorrelation zweier Merkmalsfolgen (je Band normiert, ueber die Baender gemittelt).
    -> Array ueber alle Versaetze d (fb[t] ~ fa[t + d]), d = -(len(fb)-1) .. len(fa)-1."""
    np = _np()
    na, nb = len(fa), len(fb)
    size = 1
    while size < na + nb:
        size *= 2
    acc = np.zeros(na + nb - 1, np.float64)
    for b in range(fa.shape[1]):
        a = fa[:, b] - fa[:, b].mean()
        c = fb[:, b] - fb[:, b].mean()
        a /= (a.std() + 1e-6)
        c /= (c.std() + 1e-6)
        A = np.fft.rfft(a, size)
        C = np.fft.rfft(c[::-1], size)
        r = np.fft.irfft(A * C, size)[:na + nb - 1]
        acc += r
    return acc / fa.shape[1]


def _overlap_norm(na, nb):
    """Wie viele Merkmale sich bei jedem Versatz ueberlappen (fuer eine faire Normierung)."""
    np = _np()
    d = np.arange(-(nb - 1), na)
    lo = np.maximum(0, d)
    hi = np.minimum(na, d + nb)
    return np.maximum(1, hi - lo)


def _corr(a, b):
    np = _np()
    if len(a) < 3:
        return 0.0
    a = a - a.mean()
    b = b - b.mean()
    den = float(np.sqrt((a * a).sum() * (b * b).sum()))
    return float((a * b).sum() / den) if den > 1e-9 else 0.0


def align(part, short):
    """part, short: Ton als float32 (8 kHz). -> {"offset": Sekunde im Teil, an der der Short beginnt (kann negativ
    sein), "a", "b": Bereich im Teil, der zum Short passt, "s0", "s1": derselbe Bereich im Short, "score",
    "muted": Anteil stummer Stream-Abschnitte im passenden Bereich, "windows": Liste je Pruefabschnitt}."""
    np = _np()
    fa, la = features(part)
    fb, lb = features(short)
    if len(fa) < 50 or len(fb) < 50:
        raise AlignError("too short")
    cc = _xcorr_feat(fa, fb)
    nrm = _overlap_norm(len(fa), len(fb))
    # mindestens 2 s oder ein Drittel des Shorts muessen sich ueberlappen
    need = max(200, min(len(fa), len(fb)) // 3)
    score = np.where(nrm >= need, cc / nrm, -1.0)
    k = int(np.argmax(score))
    d = k - (len(fb) - 1)                         # Merkmalsversatz: fb[t] ~ fa[t + d]
    best = float(score[k])
    # fein: am Signal (+- 40 ms) - nur wo beide Ton haben
    off = d * HOP / SR
    fine = _refine(part, short, off)
    if fine is not None:
        off = fine
    # Pruefabschnitte: wo passt der Short wirklich, wo ist der Stream stumm?
    wins = []
    step = int(STEP * 100)
    for t0 in range(0, len(fb) - step + 1, step):
        ta = t0 + int(round(off * 100))
        if ta < 0 or ta + step > len(fa):
            wins.append({"t": t0 / 100.0, "inside": False})
            continue
        c = np.mean([_corr(fa[ta:ta + step, b], fb[t0:t0 + step, b]) for b in range(BANDS)])
        lev_a = float(np.percentile(la[ta:ta + step], 90))
        lev_b = float(np.percentile(lb[t0:t0 + step], 90))
        wins.append({"t": t0 / 100.0, "inside": True, "corr": round(float(c), 3), "db_stream": round(lev_a, 1),
                     "db_short": round(lev_b, 1)})
    for w in wins:
        if not w["inside"]:
            w["kind"] = "outside"
        elif w["db_stream"] < MUTED_DB and w["db_short"] > MUTED_DB + 12:
            w["kind"] = "muted"
        elif w["db_short"] < MUTED_DB and w["db_stream"] < MUTED_DB:
            w["kind"] = "quiet"
        elif w["corr"] >= 0.35:
            w["kind"] = "match"
        else:
            w["kind"] = "other"
    # zusammenhaengender Bereich um die beste Stelle: passend, stumm oder leise - "other" bis 1 s Luecke wird ueberbrueckt
    good = [w["kind"] in ("match", "muted", "quiet") for w in wins]
    runs, cur = [], None
    for i, g in enumerate(good):
        if g:
            if cur is None:
                cur = [i, i]
            elif i - cur[1] <= 3:
                cur[1] = i
            else:
                runs.append(cur)
                cur = [i, i]
    if cur:
        runs.append(cur)
    if not runs:
        raise AlignError("no match")
    # der Lauf mit den meisten echten Treffern
    def hits(r):
        return sum(1 for w in wins[r[0]:r[1] + 1] if w["kind"] == "match")
    r = max(runs, key=hits)
    if hits(r) < 2 or best < MIN_SCORE * 0.6:
        raise AlignError(f"weak match ({best:.2f})")
    s0 = wins[r[0]]["t"]
    s1 = min(len(short) / SR, wins[r[1]]["t"] + STEP)
    if r[1] == len(wins) - 1:                 # bis zum Ende des Shorts (auch das letzte angefangene Stueck)
        s1 = len(short) / SR
    part_len = len(part) / SR
    a = max(0.0, s0 + off)
    b = min(part_len, s1 + off)
    seg = wins[r[0]:r[1] + 1]
    muted = sum(1 for w in seg if w["kind"] == "muted") / max(1, len(seg))
    return {"offset": round(off, 3), "a": round(a, 3), "b": round(b, 3), "s0": round(a - off, 3),
            "s1": round(b - off, 3), "score": round(best, 3), "muted": round(muted, 3), "windows": wins,
            "matches": hits(r)}


def _refine(part, short, off, span=0.04):
    """Versatz am Signal auf ~1 ms genau (Bereich +-span) - None, wenn nicht genug Ton da ist."""
    np = _np()
    n = len(short)
    lo = int((off - span) * SR)
    best, best_d = None, None
    # nur die lautesten 6 s des Shorts (wo auch der Stream Ton hat)
    seg = min(n, 6 * SR)
    if seg < SR:
        return None
    # Startpunkt im Short mit viel Energie
    e = np.convolve(short ** 2, np.ones(SR // 4) / (SR // 4), mode="same")
    order = np.argsort(e)[::-1]
    for start in order[:20:5]:
        s = int(max(0, min(n - seg, start - seg // 2)))
        b = short[s:s + seg]
        a0 = s + lo
        a1 = a0 + seg + int(2 * span * SR)
        if a0 < 0 or a1 > len(part):
            continue
        a = part[a0:a1]
        if np.sqrt(np.mean(a ** 2)) < 1e-3:
            continue
        size = 1
        while size < len(a) + len(b):
            size *= 2
        r = np.fft.irfft(np.fft.rfft(a, size) * np.conj(np.fft.rfft(b, size)), size)[:len(a) - len(b) + 1]
        k = int(np.argmax(r))
        val = float(r[k] / (np.sqrt((b * b).sum() * (a[k:k + len(b)] ** 2).sum()) + 1e-9))
        if best is None or val > best:
            best, best_d = val, (lo + k) / SR
        break
    if best is None or best < 0.3:
        return None
    return best_d
