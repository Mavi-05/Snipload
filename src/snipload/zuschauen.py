"""Facecam-Spur fuer Fake-Reactions: er schaut still zu, ohne dass sich etwas sichtbar wiederholt.

Das Warten (und nach der Reaktion das Weiterschauen bis zum Ende des Clips) wird aus ruhigen Stuecken DERSELBEN
Aufnahme zusammengesetzt - nicht vor und zurueck wie frueher, sondern immer vorwaerts:
- Gesprungen wird nur zwischen Stellen, an denen er fast genauso sitzt und sich genauso bewegt (Bildvergleich mit den
  Nachbarbildern, ueber Hauptkomponenten -> schnell).
- An jedem Sprung eine kurze Bewegungs-Ueberblendung (optischer Fluss: beide Bilder werden zueinander hin verschoben
  und gemischt) - sieht aus wie eine kleine Kopfbewegung, kein Doppelbild.
- Jedes Stueck moeglichst nur einmal; was echt vorkommt (Vorlauf, Reaktion), wird nicht nochmal gezeigt.
- Laesst sich ein Uebergang nicht sauber verschieben (z. B. eine Hand ist ploetzlich woanders -> Doppelbild), lieber
  ein harter Schnitt.
- Viele Facecams stammen aus fertigen Shorts und sind dort schon geschnitten: Sprung-Schnitte (der Kopf springt von einem
  Bild zum naechsten) und kopierte Stuecke (dieselbe Bewegung kommt alle paar Sekunden wieder). Beides wird beim Analysieren
  erkannt (struktur): ueber einen Schnitt laeuft nie ein Stueck, und was eine Kopie von schon Gezeigtem ist, zaehlt als
  Wiederholung - auch der "echte" Teil am Stueck wird so gekuerzt, dass darin nichts doppelt ist und kein Sprung.
- Deutliche Kopfbewegungen werden nie zum Auffuellen benutzt (nur, wo sie echt dazugehoeren) - eine Bewegung, die
  wiederkommt, faellt sofort auf; ein ruhiges Gesicht nicht.
Ruhige Stuecke, Vorlauf und Weiterschauen stehen in der Facecam-Sammlung ("fake": ruhig/vorlauf/nach).
Die Bildanalyse einer Reaktion wird zwischengespeichert (%LOCALAPPDATA%\\Snipload\\zuschauen) - beim naechsten Mal geht es
sofort.
"""
import hashlib
import json
import os
import subprocess
import tempfile

import numpy as np

from .util import NO_WINDOW, clean_env

A_FPS = 30            # Analyse-Bildrate
SW, SH = 64, 36       # Analyse-Groesse (Graustufen)
MW, MH = 32, 24       # Mund-Ausschnitt (Graustufen) - an Spruengen soll auch der Mund gleich sein
MOUTH_W = 1.2         # so stark zaehlt der Mund beim Vergleich (sonst bewegt er sich beim Ueberblenden wie beim Reden)
CTX = 3               # Nachbarbilder (+-) fuer den Vergleich -> auch die Bewegung muss passen
MIN_SEG = 1.0         # so lange laeuft ein Stueck mindestens (s)
GOOD_SEG = 2.5        # kuerzere Stuecke kosten etwas extra
LONG_W = 0.33         # lange Stuecke sind besser: je Sekunde, die danach noch fehlt, so viel Aufschlag
JUMP_OK = 3.0         # Spruenge bis hier sieht man kaum
REUSE_PICK = 2.5      # beim Aussuchen: so viel kostet ein Stueck, das schon einmal lief (ruhig, mit Abstand - sieht man kaum)
REUSE_W = 1.5         # je Sekunde, die zum zweiten Mal kommt (das faellt auf: "macht er das gleiche nochmal?")
XF_FRAMES = 12        # Ueberblendung an einem Sprung (Bilder bei 60 fps = 0,2 s)
FLEX = 1.2            # so viel darf ein Stueck vorne/hinten gekuerzt werden, wenn der Sprung dann besser passt (s)
REAL_LEAD = 1.0       # so viel echter Vorlauf direkt vor der Reaktion mindestens (s)
REUSE_GAP = 9.0       # ein Stueck darf hoechstens nochmal vorkommen, wenn dazwischen so viel anderes lief (s)
CALM_AFTER = 2.5      # so lange nach dem Ende der Reaktion hat er sich wieder beruhigt (dann taugt es auch fuers Warten)
PCA_K = 48            # Hauptkomponenten je Bild
MORPH_BAD = 2.0       # so viel % des Bildes erklaert die Bewegung nicht (Hand woanders ...) -> harter Schnitt
XF_MAX = 20           # groessere Spruenge bekommen eine laengere, langsamere Ueberblendung (Bilder bei 60 fps)
XF_LONG = 48          # Sprung ueber JUMP_OK (nur, wenn es nicht anders geht, z. B. nach der Reaktion zurueck ins ruhige
XF_LONG_MAX = 72      # Zuschauen): langsam morphen (0,8-1,2 s) - wirkt wie ein Gesichtsausdruck, der nachlaesst
EDGE = 5              # so viele Analysebilder vor/nach einem Uebergang muessen sauber sein (dort wird ueberblendet)
SEAM_K = 2.5          # Sprung-Schnitt in der Aufnahme: von einem Bild zum naechsten so viel mal mehr als sonst ...
SEAM_NB = 2.0         # ... und so viel mehr als direkt davor und danach (echte Bewegung ist weich)
COPY_TAU = 2.0        # Kopie: zwei Bilder im Abstand >= COPY_MIN so aehnlich wie sonst zwei direkt hintereinander
COPY_MIN = 1.0        # so lange (s) muss ein kopiertes Stueck mindestens sein
COPY_CORR = 0.5       # ... und die Bewegung darin muss an beiden Stellen gleich laufen (Korrelation)
COPY_MOT = 2.0        # ... und es muss sich darin etwas bewegen (sonst ist es nur Stillsitzen - das sieht man nicht doppelt)
BIG = 3.0             # Bewegung (ueber 5 Bilder gemittelt) ab so viel mal normal = deutliche Kopfbewegung
JITTER = 0.25         # kleine Zufallsunterschiede bei der Auswahl - sonst entsteht beim Wiederverwenden ein Muster
PP_MINRUN = 3.5       # Vor-und-Zurueck (nur ruhiges Material): so lange laeuft er mindestens in eine Richtung (s)
PP_MIN_PATH = 4.0     # ... und so lang muss der ruhige Weg sein - sonst faellt das Umdrehen auf
PP_MAX_PASSES = 3     # der ruhige Weg laeuft HOECHSTENS so oft (hin, zurueck, hin = er "loopt" zweimal). Vorgabe vom
                      # 19.12.2026: "vielleicht 1-2 Mal ... so soll es nicht ewig loopen" - reicht das nicht, wird diese
                      # Facecam fuer den Clip nicht genommen
MAX_SHOW = 3          # kein Moment der Aufnahme ist oefter als so oft zu sehen (egal wie der Plan entstand)
LOOP_WINDOW = 5.0     # ... und nie dreimal innerhalb so weniger Sekunden (das waere ein schnelles Hin und Her)
PP_REUSE_W = 0.35     # so viel zaehlt eine Sekunde, die rueckwaerts/nochmal laeuft (ruhig, ohne Ruck - sieht man kaum)
PP_TURN_GAP = 1.2     # so weit (s) weg von einem Uebergang im Weg wird umgedreht
PP_PASS_W = 1.2       # je Durchgang ueber den ruhigen Weg (ab dem zweiten): ein kurzer Weg zehnmal faellt eher auf als ein
                      # langer mit ein paar weichen Uebergaengen
CACHE_VER = 4


def _pp_zu_kurz(Lp, need):
    """Taugt ein ruhiger Weg von Lp Sekunden nicht, um `need` Sekunden vor und zurueck zu laufen? Ein kurzer Weg darf
    hoechstens einmal umdrehen (hin und zurueck) - mehrfach hin und her geht nur auf einem langen (ab PP_MIN_PATH),
    und nie oefter als PP_MAX_PASSES Mal."""
    if Lp < 0.5:
        return True
    if need > PP_MAX_PASSES * Lp + 1e-6:
        return True
    return Lp < PP_MIN_PATH and need > 2.0 * Lp + 1e-6


def pp_passes(total, path_len):
    """Strafe fuer Vor und Zurueck: wie oft der ruhige Weg (path_len s) fuer total s durchlaufen wird, ab dem zweiten Mal"""
    if not path_len or path_len <= 0:
        return 0.0
    return PP_PASS_W * max(0.0, total / path_len - 2.0)


def schleife(parts, step=0.1):
    """Wie oft sieht man dieselbe Stelle der Aufnahme? parts: [(a, b), ...] in Sekunden der Datei (b < a: rueckwaerts),
    in der Reihenfolge, in der sie im Video laufen. -> {"max": so oft kommt die haeufigste Stelle, "schnell": True, wenn
    eine Stelle dreimal innerhalb von LOOP_WINDOW Sekunden kommt (schnelles Hin und Her), "doppelt": Sekunden, die nicht
    zum ersten Mal laufen}"""
    seen, t, again = {}, 0.0, 0.0
    for a, b in parts or []:
        lo, hi = min(a, b), max(a, b)
        # jedes 0,1-s-Kaestchen der Aufnahme, dessen Mitte in diesem Teil liegt, zaehlt genau einmal
        k0, k1 = int(np.ceil(lo / step - 0.5)), int(np.ceil(hi / step - 0.5))
        for key in range(k0, k1):
            mid = (key + 0.5) * step
            lst = seen.setdefault(key, [])
            if lst:
                again += step
            lst.append(t + (mid - a if b >= a else a - mid))
        t += hi - lo
    mx, fast = 0, False
    for lst in seen.values():
        mx = max(mx, len(lst))
        for i in range(len(lst) - 2):
            if lst[i + 2] - lst[i] < LOOP_WINDOW:
                fast = True
    return {"max": mx, "schnell": fast, "doppelt": round(again, 2)}


def zu_oft(parts):
    """True: dieser Plan wuerde sichtbar loopen (Vorgabe: hoechstens ein-, zweimal, nie ein schnelles Hin und Her)."""
    m = schleife(parts)
    return m["max"] > MAX_SHOW or m["schnell"]


class TexturError(Exception):
    pass


def _popen(args, **kw):
    return subprocess.Popen(args, creationflags=NO_WINDOW, env=clean_env(), **kw)


def _gray(ff, path, a, b, vf, w, h):
    vf = vf or "null"                           # Facecam hat schon genau die Groesse: kein Ausschnitt noetig
    span = ["-t", f"{b - a:.3f}"] if b is not None else []
    p = _popen([ff, "-hide_banner", "-v", "error", "-ss", f"{a:.3f}", *span, "-i", path, "-an",
                "-vf", vf + f",fps={A_FPS},scale={w}:{h},format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
               stdout=subprocess.PIPE, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw, _ = p.communicate(timeout=600)
    n = len(raw) // (w * h)
    x = np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, w * h).astype(np.float32)
    x -= x.mean(axis=1, keepdims=True)          # Helligkeit angleichen (Flackern ist kein Sprung)
    return x


def small_frames(ff, path, a, b, cam_vf, face=None, size=None):
    """Bilder von a bis b (Sekunden; b=None: bis zum Ende), A_FPS je Sekunde: (Ausschnitt wie oben im Short als (N, SH*SW),
    Mund-Ausschnitt als (N, MW*MH) oder None). face = Gesicht im Bild der Datei (x, y, w, h), size = (Breite, Hoehe)."""
    x = _gray(ff, path, a, b, cam_vf, SW, SH)
    if len(x) < 2:
        raise TexturError("Facecam nicht lesbar")
    m = None
    if face and len(face) == 4 and face[2] > 20 and face[3] > 20 and size and size[0] and size[1]:
        fx, fy, fw, fh = (float(v) for v in face)
        W0, H0 = int(size[0]), int(size[1])
        mx, my = max(0, int(fx + 0.15 * fw)), max(0, int(fy + 0.55 * fh))
        mw = max(8, min(int(0.7 * fw), W0 - mx)) // 2 * 2
        mh = max(8, min(int(0.55 * fh), H0 - my)) // 2 * 2
        if mx + mw <= W0 and my + mh <= H0:
            try:
                m = _gray(ff, path, a, b, f"crop={mw}:{mh}:{mx}:{my}", MW, MH)
            except Exception:  # noqa - ohne Mundvergleich geht es auch
                m = None
        if m is not None and len(m) < 2:
            m = None
        if m is not None and len(m) != len(x):
            k = min(len(m), len(x))
            x, m = x[:k], m[:k]
    return x, m


def _pca(X):
    """Hauptkomponenten je Bild (N, PCA_K) - Abstaende zwischen Bildern bleiben fast gleich, Rechnen geht viel schneller."""
    X = X - X.mean(axis=0, keepdims=True)
    k = max(1, min(PCA_K, len(X) - 1))
    u, s, _vt = np.linalg.svd(X, full_matrices=False)
    return (u[:, :k] * s[:k]).astype(np.float32)


def _dist(Z):
    Z = Z.astype(np.float32)
    sq = (Z ** 2).sum(axis=1)
    return np.sqrt(np.maximum(0.0, sq[:, None] + sq[None, :] - 2.0 * Z @ Z.T)).astype(np.float32)


def struktur(Z):
    """Was in der Aufnahme schon geschnitten ist (Bild-Komponenten der ganzen Datei, A_FPS je Sekunde):
    {"cuts": Bilder i mit Sprung-Schnitt zwischen i und i+1, "big": je Bild deutliche Kopfbewegung,
     "pa", "pb": Bildpaare, die Kopien voneinander sind (pa < pb), "med": normale Bewegung von Bild zu Bild}.
    Kopien: auf jeder Nebendiagonale der Abstands-Matrix (Abstand L >= COPY_MIN) Strecken von mindestens COPY_MIN, auf
    denen die Bilder so gleich sind wie sonst nur zwei direkt hintereinander - und auf denen sich an beiden Stellen
    dasselbe bewegt (sonst ist es nur Stillsitzen, das man doppelt nicht sieht)."""
    n = len(Z)
    empty = {"cuts": np.zeros(0, np.int32), "big": np.zeros(n, bool), "pa": np.zeros(0, np.int32),
             "pb": np.zeros(0, np.int32), "med": 1.0, "sm": np.zeros(n, np.float32)}
    if n < 4:
        return empty
    D = _dist(Z)
    d1 = np.diagonal(D, 1).copy()
    med = max(float(np.median(d1)), 1e-6)
    # Sprung-Schnitte: ein einzelner grosser Sprung, davor und danach ruhig
    nb = np.zeros_like(d1)
    for o in (-2, -1, 1, 2):
        sh = np.zeros_like(d1)
        if o < 0:
            sh[-o:] = d1[:o]
        else:
            sh[:-o] = d1[o:]
        nb = np.maximum(nb, sh)
    cuts = np.flatnonzero((d1 > SEAM_K * med) & (d1 > SEAM_NB * nb)).astype(np.int32)
    # deutliche Bewegung (gemittelt ueber 5 Bilder)
    sm = np.convolve(np.r_[d1, d1[-1:]], np.ones(5, np.float32) / 5.0, mode="same") / med
    big = sm >= BIG
    # Kopien
    R = max(2, int(round(COPY_MIN * A_FPS)))
    pa, pb = [], []
    for L in range(R, n - R + 1):
        dl = np.diagonal(D, L)
        okm = dl <= COPY_TAU * med
        if int(okm.sum()) < R:
            continue
        idx = np.flatnonzero(okm)
        brk = np.flatnonzero(np.diff(idx) > 3)              # kleine Luecken (1-2 Bilder) gehoeren noch dazu
        for a, b in zip(np.r_[idx[0], idx[brk + 1]], np.r_[idx[brk], idx[-1]] + 1):
            if b - a < R:
                continue
            e = min(b - 1, len(d1) - L)
            x, y = d1[a:e], d1[a + L:e + L]
            if len(x) < 5 or len(x) != len(y):
                continue
            if max(float(x.max()), float(y.max())) < COPY_MOT * med or x.std() <= 0 or y.std() <= 0:
                continue
            if float(np.corrcoef(x, y)[0, 1]) < COPY_CORR:
                continue
            ii = np.arange(a, b, dtype=np.int32)
            pa.append(ii)
            pb.append(ii + L)
    return {"cuts": cuts, "big": big, "med": med, "sm": sm.astype(np.float32),
            "pa": np.concatenate(pa) if pa else np.zeros(0, np.int32),
            "pb": np.concatenate(pb) if pb else np.zeros(0, np.int32)}


def _twins(S, i0, n):
    """Kopien als {Bild: Array der Kopien} - nur Bilder i0 .. i0+n-1, Nummern ab i0 gezaehlt"""
    tw = {}
    pa, pb = S.get("pa"), S.get("pb")
    if pa is None or not len(pa):
        return tw
    m = (pa >= i0) & (pa < i0 + n) & (pb >= i0) & (pb < i0 + n)
    a, b = pa[m] - i0, pb[m] - i0
    lst = {}
    for x, y in zip(a.tolist(), b.tolist()):
        lst.setdefault(x, []).append(y)
        lst.setdefault(y, []).append(x)
    for k, v in lst.items():
        tw[k] = np.array(sorted(set(v)), np.int32)
    return tw


def sauber_bis(S, start, end, ein_cut=None):
    """Echter Teil am Stueck, der bei Sekunde `end` endet: wie weit zurueck (frueheste Sekunde >= start) laeuft er ohne
    Sprung-Schnitt und ohne dass etwas darin doppelt vorkommt? Plus EDGE Bilder Rand fuer die Ueberblendung davor.
    ein_cut = (a, b): Schnitte in dieser Zeit sind erlaubt (der Schnitt auf seine Reaktion)."""
    e = int(round(end * A_FPS))
    s0 = max(0, int(round(start * A_FPS)))
    cuts = set(int(c) for c in S.get("cuts", ()))
    allow = range(int(ein_cut[0] * A_FPS), int(ein_cut[1] * A_FPS) + 1) if ein_cut else range(0)
    n = e + 1
    tw = _twins(S, 0, max(n, 1))
    have = {e}
    k = e
    while k > s0:
        if (k - 1) in cuts and (k - 1) not in allow:
            break
        t = tw.get(k - 1)
        if t is not None and any(int(x) in have for x in t):
            break
        have.add(k - 1)
        k -= 1
    if k > s0:                                               # nicht bis ganz vorne: Rand fuer die Ueberblendung
        k = min(e, k + EDGE)
    return k / A_FPS


def sauber_ab(S, start, end, n):
    """Wie sauber_bis, nur vorwaerts: ab Sekunde `start` - bis wohin (spaeteste Sekunde <= end) ohne Schnitt/Doppeltes?"""
    s = int(round(start * A_FPS))
    e = min(n - 1, int(round(end * A_FPS)))
    cuts = set(int(c) for c in S.get("cuts", ()))
    tw = _twins(S, 0, n)
    have = {s}
    k = s
    while k < e:
        if k in cuts:
            break
        t = tw.get(k + 1)
        if t is not None and any(int(x) in have for x in t):
            break
        have.add(k + 1)
        k += 1
    if k < e:
        k = max(s, k - EDGE)
    return k / A_FPS


def _cache_dir():
    return os.path.join(os.environ.get("LOCALAPPDATA") or tempfile.gettempdir(), "Snipload", "zuschauen")


def _prune(folder, keep=120):
    try:
        fs = [os.path.join(folder, f) for f in os.listdir(folder) if f.endswith(".npz")]
        fs.sort(key=lambda f: os.path.getmtime(f), reverse=True)
        for f in fs[keep:]:
            os.remove(f)
    except OSError:
        pass


def analyse(ff, r, cam_vf):
    """Die ganze Reaktions-Datei, A_FPS Bilder je Sekunde ab 0: (Bild-Komponenten (N, k), Mund-Komponenten oder None,
    struktur). Zwischengespeichert - die Datei wird nur beim ersten Mal gelesen."""
    path = r["path"]
    cpath = None
    try:
        st = os.stat(path)
        sig = [CACHE_VER, os.path.abspath(path), st.st_size, int(st.st_mtime), cam_vf, r.get("gesicht"), r.get("w"),
               r.get("h"), A_FPS, SW, SH, MW, MH, PCA_K, SEAM_K, SEAM_NB, COPY_TAU, COPY_MIN, COPY_CORR, COPY_MOT, BIG]
        cpath = os.path.join(_cache_dir(), hashlib.sha1(json.dumps(sig).encode("utf-8")).hexdigest()[:24] + ".npz")
        with np.load(cpath) as z:
            Z, Zm = z["Z"], z["Zm"]
            S = {"cuts": z["cuts"], "big": z["big"], "pa": z["pa"], "pb": z["pb"], "med": float(z["med"]),
                 "sm": z["sm"]}
        if len(Z) >= 2 and len(S["big"]) == len(Z):
            return Z, (Zm if len(Zm) == len(Z) else None), S
    except Exception:  # noqa - nicht da oder kaputt: neu
        pass
    F, M = small_frames(ff, path, 0.0, None, cam_vf, r.get("gesicht"), (r.get("w"), r.get("h")))
    Z = _pca(F)
    Zm = _pca(M) if M is not None else None
    S = struktur(Z)
    if cpath:
        try:
            os.makedirs(os.path.dirname(cpath), exist_ok=True)
            tmp = cpath[:-4] + ".tmp.npz"
            np.savez(tmp, Z=Z, Zm=Zm if Zm is not None else np.zeros((0, 1), np.float32), cuts=S["cuts"],
                     big=S["big"], pa=S["pa"], pb=S["pb"], med=np.float32(S["med"]), sm=S["sm"])
            os.replace(tmp, cpath)
            _prune(os.path.dirname(cpath))
        except Exception:  # noqa - ohne Zwischenspeicher geht es auch
            pass
    return Z, Zm, S


def _context_dist(Z, ok):
    """Abstand aller Bilder zueinander (aus den Hauptkomponenten), gemittelt mit den Nachbarbildern, in Einheiten von
    "so viel bewegt er sich in 1 s von selbst"."""
    n = len(Z)
    Z = Z.astype(np.float32)
    sq = (Z ** 2).sum(axis=1)
    D = np.sqrt(np.maximum(0.0, sq[:, None] + sq[None, :] - 2.0 * Z @ Z.T)).astype(np.float32)
    acc = np.zeros_like(D)
    cnt = np.zeros_like(D)
    for o in range(-CTX, CTX + 1):
        if o >= 0:
            acc[:n - o, :n - o] += D[o:, o:]
            cnt[:n - o, :n - o] += 1
        else:
            acc[-o:, -o:] += D[:n + o, :n + o]
            cnt[-o:, -o:] += 1
    Dc = acc / np.maximum(cnt, 1)
    lag = min(A_FPS, n - 1)
    ii = np.arange(n - lag)
    m = ok[ii] & ok[ii + lag]
    d1 = D[ii[m], ii[m] + lag] if m.any() else D[ii, ii + lag]
    scale = float(np.median(d1)) if len(d1) else 1.0
    return Dc / max(scale, 1e-6), scale


class Textur:
    def __init__(self, F, t0, pool, mouth=None, pre_until=None, post_from=None, S=None, gi0=0, seed=None):
        """F: Bild-Komponenten (analyse) ab Zeit t0 (Sekunden); pool: Liste (a, b) in Sekunden (ruhige Stuecke); mouth:
        Mund-Komponenten (gleich viele Bilder); pre_until: fuers Warten VOR der Reaktion nur Stuecke bis hier (direkt
        danach ist er oft noch in der Reaktion - offener Mund, Grinsen - das soll vorher nicht vorkommen), ausser ab
        post_from (da hat er sich wieder beruhigt). S: struktur der ganzen Datei, gi0: Nummer von F[0] darin -> ueber
        Sprung-Schnitte laeuft kein Stueck, deutliche Kopfbewegungen werden nicht zum Auffuellen benutzt, Kopien zaehlen
        als dasselbe Bild."""
        self.t0 = t0
        self.n = n = len(F)
        self.ok = np.zeros(n, bool)
        for a, b in pool:
            self.ok[max(0, self.idx(a)):min(n, self.idx(b) + 1)] = True
        self.cut_after = np.zeros(n, bool)                  # Sprung-Schnitt zwischen Bild i und i+1
        self.tw = {}
        if S is not None:
            for c in S.get("cuts", ()):
                c = int(c) - gi0
                if 0 <= c < n:
                    self.cut_after[c] = True
                    self.ok[max(0, c - 1):min(n, c + 3)] = False   # direkt am Schnitt auch nicht (Ueberblendung)
            big = S.get("big")
            if big is not None and len(big) >= gi0 + n:
                self.ok &= ~np.asarray(big[gi0:gi0 + n], bool)     # deutliche Kopfbewegung: nie zum Auffuellen
            self.tw = _twins(S, gi0, n)
        self.D, self.scale = _context_dist(F, self.ok)
        if mouth is not None and len(mouth) == n:
            Dm, _ = _context_dist(mouth, self.ok)
            self.D = self.D + MOUTH_W * Dm
        self.ok_pre = self.ok.copy()
        if pre_until is not None:
            stop = self.idx(post_from) if post_from is not None else n
            self.ok_pre[max(0, self.idx(pre_until)):max(0, stop)] = False
        self.seed = seed
        self.reset()
        # Laeufe: am Stueck, ohne Schnitt, und ohne dass ein Bild darin eine Kopie eines anderen darin ist
        self.run_s = self._runs_back(self.ok)
        self.run_s_pre = self._runs_back(self.ok_pre)
        self.run_e = self._runs_fwd(self.ok)

    def _runs_back(self, ok):
        """je Bild: wo der saubere Lauf beginnt, der hier endet (laengster ohne Schnitt und ohne Doppeltes)"""
        n = self.n
        out = np.zeros(n, int)
        s0 = None
        for i in range(n):
            if not ok[i]:
                s0 = None
                continue
            if s0 is None or (i > 0 and self.cut_after[i - 1]):
                s0 = i
            else:
                t = self.tw.get(i)
                if t is not None:
                    m = t[(t >= s0) & (t < i)]
                    if len(m):
                        s0 = int(m.max()) + 1
            out[i] = s0
        return out

    def _runs_fwd(self, ok):
        """je Bild: wo der saubere Lauf endet, der hier beginnt"""
        n = self.n
        out = np.zeros(n, int)
        e0 = None
        for i in range(n - 1, -1, -1):
            if not ok[i]:
                e0 = None
                continue
            if e0 is None or self.cut_after[i]:
                e0 = i
            else:
                t = self.tw.get(i)
                if t is not None:
                    m = t[(t > i) & (t <= e0)]
                    if len(m):
                        e0 = int(m.min()) - 1
            out[i] = e0
        return out

    def reset(self, gap=REUSE_GAP, long_w=LONG_W, seed=None):
        """fuer einen neuen Versuch: nichts benutzt"""
        import random
        self.gap = gap
        self.long_w = long_w
        self.used = np.zeros(self.n, np.float32)
        self.used_at = np.full(self.n, -1e9, np.float32)   # wann im Video ein Bild zuletzt gezeigt wurde (s)
        self.jumps = []
        self.reused = 0
        self.rnd = random.Random(f"{self.seed}|{seed}|{gap}|{long_w}")

    def idx(self, t):
        return int(round((t - self.t0) * A_FPS))

    def time(self, i):
        return self.t0 + i / A_FPS

    def _also(self, ks, add, at=None):
        """Kopien der Bilder ks mitmarkieren (eine Kopie ist dasselbe Bild)"""
        if not self.tw:
            return
        for j, k in enumerate(ks):
            t = self.tw.get(int(k))
            if t is not None:
                self.used[t] += add
                if at is not None:
                    self.used_at[t] = at[j]

    def block(self, a, b):
        """Bilder von a bis b (Sekunden) kommen echt vor - nicht nochmal zeigen (auch keine Kopie davon)."""
        ks = np.arange(max(0, self.idx(a)), min(self.n, self.idx(b) + 1))
        self.used[ks] += 9
        self._also(ks, 9)

    def mark(self, i0, i1, pos):
        """Bilder i0..i1 werden im Video ab Sekunde pos gezeigt."""
        ks = np.arange(i0, i1 + 1)
        at = pos + (ks - i0) / A_FPS
        self.reused += int((self.used[i0:i1 + 1] >= 1).sum())     # schon einmal gezeigt (oder eine Kopie) -> Wiederholung
        self.used[i0:i1 + 1] += 1
        self.used_at[i0:i1 + 1] = at
        self._also(ks, 1, at)

    def _best(self, dist, need, forward, near, pos=None, max_jump=None):
        """Bestes Stueck fuer einen Sprung. dist = Abstand je Bild zum Ziel, need = fehlende Bilder, pos = Sekunde im
        Video, an der der Sprung liegt. forward=False: Stueck endet bei e (Lauf davor), True: beginnt bei e (Lauf
        danach). Ein Bild darf nur nochmal vorkommen, wenn seit dem letzten Mal mindestens self.gap Sekunden liefen.
        Rund um den Sprung muessen EDGE Bilder sauber sein (dort wird ueberblendet). -> (Kosten, e, take, d)"""
        n = self.n
        hx = EDGE
        idx = np.arange(n)
        m = (self.ok if forward else self.ok_pre) & (self.used < 2)
        # nicht ein Stueck zurueck (dann kaeme gleich Gezeigtes nochmal) - ein kleines Stueck nach vorne geht (wie ein
        # unsichtbarer Schnitt), sonst mindestens 1,5 s weg
        far = int(1.5 * A_FPS)
        if forward:
            m &= ((idx - near) >= 3) | ((near - idx) >= far)
        else:
            m &= ((near - idx) >= 3) | ((idx - near) >= far)
        if forward:
            m &= (idx - self.run_s) >= hx                  # davor sauber (Ueberblendung ins Stueck)
        else:
            m &= (self.run_e - idx) >= hx                  # danach sauber (Ueberblendung aus dem Stueck)
        ua, gap = self.used_at, self.gap
        if pos is not None:                                 # gerade erst gezeigt (oder eine Kopie davon): nicht jetzt
            m &= (ua < -1e8) | (np.abs(ua - pos) >= gap)
        if max_jump is not None:
            m &= dist <= max_jump
        cand = np.nonzero(m)[0]
        if not len(cand):
            return None
        cand = cand[np.argsort(dist[cand])][:400]           # die naechsten zuerst (reicht)
        rnd = self.rnd

        def free(k, t):                                     # darf Bild k zur Sekunde t (nochmal) gezeigt werden?
            return self.used[k] < 2 and (ua[k] < -1e8 or pos is None or abs(float(ua[k]) - t) >= gap)

        best = None
        for e in cand:
            e = int(e)
            if best is not None and float(dist[e]) > best[0]:
                break                                       # weiter hinten wird es nur schlechter
            if not free(e, pos if pos is not None else 0.0):
                continue
            f = e
            if forward:
                lim = min(self.run_e[e] - hx, e + need)     # am Ende Rand fuer die naechste Ueberblendung
                while f < lim and free(f + 1, (pos or 0.0) + (f + 1 - e) / A_FPS):
                    f += 1
                take = f - e
            else:
                lim = max(self.run_s_pre[e] + hx, e - need)
                while f > lim and free(f - 1, (pos or 0.0) - (e - f + 1) / A_FPS):
                    f -= 1
                take = e - f
            if take < MIN_SEG * A_FPS and take < need:
                continue
            rest = need - take
            if 0 < rest < MIN_SEG * A_FPS and take - (MIN_SEG * A_FPS - rest) >= MIN_SEG * A_FPS:
                take -= int(MIN_SEG * A_FPS - rest)          # kein winziges Reststueck uebrig lassen
            seg = self.used[e:e + take + 1] if forward else self.used[e - take:e + 1]
            d = float(dist[e])
            c = d + 4.0 * max(0.0, d - JUMP_OK) + REUSE_PICK * float(seg.mean())
            if take < need and take < GOOD_SEG * A_FPS:
                c += 0.6 * (GOOD_SEG * A_FPS - take) / A_FPS
            c += self.long_w * (need - take) / A_FPS        # was jetzt nicht drankommt, braucht spaeter mehr Spruenge
            c += JITTER * rnd.random()                      # kein festes Muster, wenn Material wiederkommt
            if best is None or c < best[0]:
                best = (c, e, take, d)
        return best

    def before(self, x, need, flex, pos=0.0, max_jump=None):
        """Rueckwaerts: Stuecke, zusammen `need` Bilder, die genau bei Bild x ankommen (dort beginnt das Echte, das
        vorne um bis zu `flex` Bilder gekuerzt werden darf; pos = Sekunde im Video, an der x liegt).
        -> (Einstieg, [(a, b), ...], fehlende Bilder)"""
        segs, entry, first = [], x, True
        for _guard in range(80):
            if need <= 0:
                break
            best = None
            for dlt in range(0, max(0, flex) + 1, 3):
                b = self._best(self.D[:, x + dlt], need + dlt, False, x + dlt, pos + dlt / A_FPS, max_jump)
                if b and (best is None or b[0] < best[0][0]):
                    best = (b, dlt)
            if best is None:
                break
            (_c, e, take, d), dlt = best
            if first:
                entry, first = x + dlt, False
            elif dlt:
                a0, b0 = segs[0]
                segs[0] = (a0 + dlt, b0)
            segs.insert(0, (e - take, e))
            self.jumps.insert(0, round(d, 2))
            pos = pos + dlt / A_FPS - take / A_FPS
            self.mark(e - take, e, pos)
            need = need + dlt - take
            x = e - take
            flex = max(0, min(int(FLEX * A_FPS), take - int(MIN_SEG * A_FPS)))
        return entry, segs, need

    def after(self, x, need, flex, pos=0.0, max_jump=None):
        """Vorwaerts: Stuecke ab dem Bild x (letztes echtes Bild; darf bis zu `flex` Bilder frueher verlassen werden),
        zusammen `need` Bilder; pos = Sekunde im Video, an der x liegt. -> (Ausstieg, [(a, b), ...], fehlende Bilder)"""
        segs, exit_, first = [], x, True
        for _guard in range(80):
            if need <= 0:
                break
            best = None
            for dlt in range(0, max(0, flex) + 1, 3):
                b = self._best(self.D[x - dlt, :], need + dlt, True, x - dlt, pos - dlt / A_FPS, max_jump)
                if b and (best is None or b[0] < best[0][0]):
                    best = (b, dlt)
            if best is None:
                break
            (_c, s0, take, d), dlt = best
            if first:
                exit_, first = x - dlt, False
            elif dlt:
                a0, b0 = segs[-1]
                segs[-1] = (a0, b0 - dlt)
            segs.append((s0, s0 + take))
            self.jumps.append(round(d, 2))
            pos = pos - dlt / A_FPS
            self.mark(s0, s0 + take, pos)
            pos += take / A_FPS
            need = need + dlt - take
            x = s0 + take
            flex = max(0, min(int(FLEX * A_FPS), take - int(MIN_SEG * A_FPS)))
        return exit_, segs, need


def _pool_mask(pool, n):
    m = np.zeros(n, bool)
    for a, b in pool:
        m[max(0, int(round(a * A_FPS))):min(n, int(round(b * A_FPS)) + 1)] = True
    return m


def ganz_stellen(S, pool, d, n, seed=None, k=4):
    """Er guckt die ganze Zeit nur zu ("ganz"): Stellen fuer den echten Teil am Stueck - die laengsten Strecken in den
    ruhigen Stuecken ohne Sprung-Schnitt und ohne dass darin etwas doppelt ist. -> [(Ende, Anfang) in Sekunden, ...],
    bis zu k verschiedene (die laengsten zuerst, gleich lange in zufaelliger Reihenfolge)."""
    import random
    inpool = _pool_mask(pool, n)
    big = S.get("big")
    if big is not None and len(big) >= n:
        inpool &= ~np.asarray(big[:n], bool)                # nur ruhig - dann sind auch die Uebergaenge davor weich
    cut_after = np.zeros(n, bool)
    for c in S.get("cuts", ()):
        if 0 <= int(c) < n:
            cut_after[int(c)] = True
    tw = _twins(S, 0, n)
    start = np.full(n, -1, int)
    s = 0
    for i in range(n):
        if not inpool[i]:
            s = i + 1
            continue
        if i > 0 and cut_after[i - 1]:
            s = i
        t = tw.get(i)
        if t is not None:
            m = t[(t >= s) & (t < i)]
            if len(m):
                s = int(m.max()) + 1
        start[i] = s
    need = int(round(d * A_FPS))
    lens = np.where(start >= 0, np.arange(n) - start, -1)
    # Rand fuer die Ueberblendung davor (ausser es geht ganz von vorne los)
    lens = np.where((start > 0) & (lens > EDGE), lens - EDGE, lens)
    if lens.max() < A_FPS * 0.5:
        return []
    rnd = random.Random(f"{seed}")
    out, taken = [], np.zeros(n, bool)
    for _ in range(k):
        cand = np.flatnonzero((lens >= 0) & ~taken)
        if not len(cand):
            break
        top = min(int(lens[cand].max()), need)
        good = cand[lens[cand] >= max(0, top - int(0.5 * A_FPS))]
        if not len(good):
            break
        e = int(good[rnd.randrange(len(good))])
        L = min(int(lens[e]), need) if lens[e] > need else int(lens[e])
        if lens[e] > need:                                   # laenger als noetig: irgendwo darin enden (Abwechslung)
            room = int(lens[e]) - need
            e = e - rnd.randint(0, room)
            L = need
        out.append(((e + 1) / A_FPS, (e + 1 - L) / A_FPS))
        taken[max(0, e - L - A_FPS):min(n, e + A_FPS)] = True    # die naechste woanders
        if L >= need:
            break                                            # reicht ganz echt - dann genau so
    return out


def material(ff, r, cam_vf):
    """Fuer "ganz": wie viel ruhiges Material es wirklich gibt (Sekunden): (ohne Kopien und ohne deutliche Bewegung,
    laengste saubere Strecke am Stueck)."""
    Z, _Zm, S = analyse(ff, r, cam_vf)
    n = len(Z)
    pool = [tuple(p) for p in r.get("pool") or []]
    m = _pool_mask(pool, n) & ~np.asarray(S["big"][:n], bool)
    for c in S.get("cuts", ()):
        m[max(0, int(c) - 1):min(n, int(c) + 3)] = False
    if len(S["pb"]):
        m[S["pb"][S["pb"] < n]] = False                     # spaetere Kopien zaehlen nicht
    st = ganz_stellen(S, pool, 1e6, n, k=1)
    longest = (st[0][0] - st[0][1]) if st else 0.0
    return round(float(m.sum()) / A_FPS, 2), round(longest, 2)


def plan_track(ff, r, t_on, d, cam_vf, seed=None):
    """Teile der Facecam-Datei fuer ein d Sekunden langes Stueck, in dem bei t_on seine Reaktion einsetzt.
    r: Reaktion (path, einsatz, ende, pool, vorlauf, nach, weiter; "ganz": er guckt die ganze Zeit nur zu).
    -> {"parts": [(a, b)...], "jumps", "missing", "reuse" (s doppelt), "pad_pre" (s erstes Bild stehen lassen),
        "xf": Ueberblendung je Uebergang (Bilder bei 60 fps)}"""
    pool = [tuple(p) for p in r.get("pool") or []]
    Z, Zm, S = analyse(ff, r, cam_vf)
    n_all = len(Z)
    ganz = bool(r.get("ganz"))
    varianten = [r]
    if ganz and pool:
        st = ganz_stellen(S, pool, d, n_all, seed)
        if st:
            varianten = [dict(r, einsatz=e, ende=e + 0.3, nach=e + 0.3, vorlauf=v, weiter=False) for e, v in st]
        else:
            varianten = []
    best = None
    for rv in varianten:
        res = _plan_one(ff, rv, t_on, d, Z, Zm, S, ganz, seed)
        if res is None:
            continue
        if best is None or res[0] < best[0]:
            best = res
    if best is None:
        raise TexturError("Facecam zu kurz")
    res = best[1]
    if res.get("xf"):
        res["xf"] = _xf_frei(S, res["parts"], res["xf"])
    return res


def _xf(jumps):
    """Ueberblendung je Uebergang: kleine Spruenge kurz, groessere laenger (wirkt wie eine langsame Kopfbewegung);
    ein grosser Sprung (sonst ging es nicht) ganz langsam, so sieht es aus, als ob sein Gesicht sich entspannt"""
    out = []
    for j in jumps:
        if j > JUMP_OK:
            out.append(int(min(XF_LONG_MAX, round(XF_LONG + 8 * (j - JUMP_OK)))))
        else:
            out.append(int(min(XF_MAX, max(XF_FRAMES, round(XF_FRAMES + 8 * (j - 0.5))))))
    return out


def _xf_frei(S, parts, xf):
    """Beim Ueberblenden laeuft Teil i noch etwas weiter und Teil i+1 faengt etwas frueher an: liegt dort ein
    Sprung-Schnitt der Datei, kaeme er als Zucken ins Bild - dann die Ueberblendung so weit kuerzen."""
    if S is None or not xf:
        return xf
    cuts = np.array([(c + 1) / A_FPS for c in S.get("cuts", [])], dtype=float)
    if not len(cuts):
        return xf
    out = list(xf)
    for i in range(min(len(out), len(parts) - 1)):
        a, b = parts[i]
        a2, b2 = parts[i + 1]
        if b >= a:
            nx = cuts[cuts > b + 1e-6]
            room_a = (nx.min() - b) if len(nx) else 1e9
        else:
            pv = cuts[cuts < b - 1e-6]
            room_a = (b - pv.max()) if len(pv) else 1e9
        if b2 >= a2:
            pv = cuts[cuts < a2 - 1e-6]
            room_b = (a2 - pv.max()) if len(pv) else 1e9
        else:
            nx = cuts[cuts > a2 + 1e-6]
            room_b = (nx.min() - a2) if len(nx) else 1e9
        lim = int(2 * max(0.0, min(room_a, room_b) - 1.0 / A_FPS) * 60)
        if out[i] > lim:
            out[i] = lim
    return out


def _plan_one(ff, r, t_on, d, Z, Zm, S, ganz, seed):
    ein = r["einsatz"]
    pool = [tuple(p) for p in r.get("pool") or []]
    vorlauf = r.get("vorlauf", r.get("ab", 0.0))
    nach = r.get("nach", r["ende"])
    n_all = len(Z)
    if ganz:
        return _plan_ganz(r, d, Z, Zm, S, pool, vorlauf, ein, seed)
    # der echte Teil am Stueck: kein Sprung-Schnitt, nichts doppelt - sonst faengt das Echte spaeter an (davor wird aus
    # ruhigen Stuecken gewartet) bzw. hoert frueher auf
    if ein - 0.35 > vorlauf:
        vorlauf = min(ein - 0.3, max(vorlauf, sauber_bis(S, vorlauf, ein - 0.35)))
    if nach > r["ende"] + 0.35:
        nach = max(r["ende"], min(nach, sauber_ab(S, r["ende"] + 0.3, nach, n_all)))
    real1 = ein + (d - t_on)
    need_post = real1 > nach + 1e-3 and r.get("weiter")
    if vorlauf <= ein - t_on + 1e-3 and not need_post or not pool:
        real0 = max(vorlauf, ein - t_on)
        if real0 > ein - t_on + 1e-3:                       # zu wenig Material: er setzt etwas spaeter ein (Notfall)
            res = {"parts": [(real0, min(real1, nach) if not r.get("weiter") else real1)], "jumps": [],
                   "missing": real0 - (ein - t_on), "reuse": 0.0, "pad_pre": real0 - (ein - t_on), "xf": []}
        else:
            res = {"parts": [(ein - t_on, min(real1, r.get("dur") or real1))], "jumps": [], "missing": 0.0,
                   "reuse": 0.0, "xf": []}
        return plan_score(res), res
    T = _textur(r, Z, Zm, S, pool, min(vorlauf, ein - 0.5), max(nach, ein), ein - 0.25, r["ende"] + CALM_AFTER, seed)
    if T is None:
        return None

    def bad(res):
        return res["missing"] > 0.05 or res["reuse"] > 0.5 or any(j > JUMP_OK for j in res["jumps"])

    best = _plan_core(T, S, r, t_on, d, ein, vorlauf, nach, need_post, seed)
    # Warten klappt nicht ohne Ruck/Loch: das Echte vor der Reaktion kuerzer (spaeter anfangen) - dann bleibt mehr ruhiges
    # Material zum Warten, und der ruhige Weg laeuft direkt ins Echte hinein
    if best is not None and bad(best[1]):
        for k in (4.5, 3.0, REAL_LEAD + 0.8):
            v2 = ein - k
            if v2 <= vorlauf + 0.4 or v2 <= ein - t_on + 0.3:
                continue
            alt = _plan_core(T, S, r, t_on, d, ein, v2, nach, need_post, seed)
            if alt is not None and alt[0] < best[0]:
                best = alt
            if not bad(best[1]):
                break
    return best


def _plan_core(T, S, r, t_on, d, ein, vorlauf, nach, need_post, seed):
    """Plan mit festem Vorlauf (Beginn des Echten): Varianten vorwaerts aus ruhigen Stuecken, notfalls vor und zurueck"""
    real0 = max(vorlauf, ein - t_on)
    real1 = ein + (d - t_on)
    need_pre = real0 > ein - t_on + 1e-3
    best = None
    # mehrere Varianten, die beste nehmen: mit/ohne Verschieben, lange Stuecke stark/gar nicht bevorzugt; reicht das
    # Material nicht (oder ruckt es sonst), mit kuerzerem Abstand fuer Wiederholungen (lieber ein ruhiges Stueck nach
    # ein paar Sekunden nochmal als ein Loch oder ein Ruck)
    for use_flex, gap, long_w in ((True, REUSE_GAP, LONG_W), (True, REUSE_GAP, 0.0), (False, REUSE_GAP, LONG_W),
                                  (True, 6.0, LONG_W), (False, 4.0, LONG_W), (False, 2.5, LONG_W)):
        if best is not None and gap < REUSE_GAP and best[1]["missing"] <= 0.05 and \
                all(j <= JUMP_OK for j in best[1]["jumps"]):
            break                                          # Wiederholungen nur, wenn sonst etwas fehlt oder ruckt
        T.reset(gap, long_w, seed)
        res = _build(T, r, t_on, d, ein, vorlauf, nach, need_pre, need_post, use_flex, S=S, seed=seed)
        if "xf" not in res:
            res["xf"] = _xf(res["jumps"])
        score = plan_score(res)
        if best is None or score < best[0]:
            best = (score, res)
    if best is None or not need_pre:
        return best
    n_pre = int(best[1].get("n_pre", 0))
    pre_bad = best[1].get("pad_pre", 0) > 0.05 or any(j > JUMP_OK for j in best[1]["jumps"][:n_pre]) \
        or best[1]["reuse"] - float(best[1].get("reuse_pp") or 0.0) > 0.5
    if not pre_bad:
        return best
    # reicht das ruhige Material fuers Warten nicht ohne Ruck: ruhiger Weg vor und zurueck, der beim Echten ankommt
    r1 = min(real1, nach) if (real1 > nach and not need_post) else min(real1, nach)
    pp = _plan_pp_end(T, S, T.idx(real0), t_on - (ein - real0), seed, block=(real0, r1))
    if pp is None:
        return best
    pre = pp[1]
    parts = list(pre["parts"])
    jumps, xf = list(pre["jumps"]), list(pre["xf"])
    missing, reuse = pre["missing"], pre["reuse"]
    score = pp[0]
    reuse_pp = pre["reuse"]
    pp_pen = pp_passes(sum(abs(b - a) for a, b in pre["parts"]), float(pre.get("pp_len") or 1e9))
    if need_post:
        # danach weiterschauen: frisch planen (das Echte und das Warten sind schon gezeigt)
        T.reset(REUSE_GAP, LONG_W, seed)
        T.block(real0, nach)
        t = 0.0
        for a, b in parts:
            ia, ib = T.idx(min(a, b)), T.idx(max(a, b))
            T.mark(ia, ib, t)
            t += abs(b - a)
        T.reused = 0
        x = min(T.n - 1, T.idx(nach))
        need = int(round((real1 - nach) * A_FPS))
        flex = max(0, min(int(FLEX * A_FPS), x - T.idx(r["ende"] + 0.3)))
        T.jumps = []
        ex, post, left = T.after(x, need, flex, pos=t_on + (nach - ein))
        fwd = 6.0 * max(0, left) / A_FPS + REUSE_W * T.reused / A_FPS + sum(jump_cost(j) for j in T.jumps) \
            + 0.35 * len(T.jumps)
        q = None
        if any(j > JUMP_OK for j in T.jumps[1:]):
            fj, fr, fpost, fleft, fex = list(T.jumps), T.reused, post, left, ex
            pq = _plan_pp_post(T, S, x, need / A_FPS, seed, pos=t_on + (nach - ein),
                               blocks=[(real0, nach)] + [(min(a, b), max(a, b)) for a, b in parts], flex=flex)
            if pq is not None and pq[0] < fwd:
                q = pq
            else:
                T.jumps, T.reused, post, left, ex = fj, fr, fpost, fleft, fex
        if q is not None:
            parts.append((real0, T.time(q[1]["exit"])))
            parts += q[1]["parts"]
            jumps += q[1]["jumps"]
            xf += q[1]["xf"]
            missing = round(missing + q[1]["missing"], 2)
            reuse = round(reuse + q[1]["reuse"], 2)
            reuse_pp = round(reuse_pp + q[1]["reuse"], 2)
            pp_pen += pp_passes(q[1]["pp_sum"], q[1]["pp_len"])
            score += q[0]
        else:
            parts.append((real0, T.time(ex)))
            for a, b in post:
                parts.append((T.time(a), T.time(b)))
            jumps += list(T.jumps)
            xf += _xf(T.jumps)
            missing = round(missing + max(0, left) / A_FPS, 2)
            reuse = round(reuse + T.reused / A_FPS, 2)
            score += fwd
    else:
        parts.append((real0, r1))
    # das Warten davor (und ggf. das Weiterschauen danach) laeuft vor und zurueck: so auch bewerten (fakereact.quality)
    res = {"parts": parts, "jumps": jumps, "xf": xf, "missing": missing, "reuse": reuse, "pad_pre": 0.0,
           "pingpong": True, "pp_len": pre.get("pp_len", 0.0), "reuse_pp": reuse_pp,
           "pp_sum": round(sum(abs(b - a) for a, b in pre["parts"]), 2), "pp_pen": round(pp_pen, 3)}
    if score < best[0]:
        return score, res
    return best


def _textur(r, Z, Zm, S, pool, a, b, pre_until, post_from, seed):
    lo = max(0.0, min(min(x for x, y in pool), a) - 0.5)
    hi = max(max(y for x, y in pool), b) + 0.5
    if r.get("dur"):
        hi = min(hi, r["dur"])
    i0 = max(0, int(lo * A_FPS))
    i1 = min(len(Z), int(np.ceil(hi * A_FPS)) + 1)
    if i1 - i0 < 2:
        return None
    return Textur(Z[i0:i1], i0 / A_FPS, pool, mouth=Zm[i0:i1] if Zm is not None else None, pre_until=pre_until,
                  post_from=post_from, S=S, gi0=i0, seed=f"{seed}|{r.get('id')}|{r.get('einsatz')}")


def _plan_ganz(r, d, Z, Zm, S, pool, v, e, seed):
    """Er guckt die ganze Zeit nur zu: zuerst das saubere Stueck [v, e] echt am Stueck, danach vorwaerts weiter aus
    ruhigen Stuecken (lange Stuecke, Uebergaenge nur, wo er fast genauso sitzt, Wiederholtes erst nach Abstand)."""
    first = (v, min(e, v + d))
    rest = d - (first[1] - first[0])
    if rest <= 0.02 or not pool:
        res = {"parts": [first], "jumps": [], "missing": max(0.0, round(rest, 2)), "reuse": 0.0, "xf": []}
        return plan_score(res), res
    T = _textur(r, Z, Zm, S, pool, first[0], first[1], None, None, seed)
    if T is None:
        return None
    best = None
    for use_flex, gap, long_w in ((True, REUSE_GAP, LONG_W), (True, REUSE_GAP, 0.0), (True, 6.0, LONG_W),
                                  (True, 4.0, LONG_W), (False, 6.0, LONG_W), (True, 2.5, LONG_W)):
        T.reset(gap, long_w, seed)
        x0, x1 = T.idx(first[0]), T.idx(first[1])
        T.mark(x0, x1, 0.0)
        T.reused = 0
        flex = max(0, min(int(FLEX * A_FPS), x1 - x0 - int(MIN_SEG * A_FPS))) if use_flex else 0
        ex, post, left = T.after(x1, int(round(rest * A_FPS)), flex, pos=(x1 - x0) / A_FPS)
        parts = [(first[0], T.time(ex))] + [(T.time(a), T.time(b)) for a, b in post]
        res = {"parts": parts, "jumps": list(T.jumps), "missing": round(max(0, left) / A_FPS, 2),
               "reuse": round(T.reused / A_FPS, 2), "pad_pre": 0.0}
        res["xf"] = _xf(res["jumps"])
        score = plan_score(res)
        if best is None or score < best[0]:
            best = (score, res)
    if best is not None and (best[1]["missing"] > 0.05 or best[1]["reuse"] > 0.5
                             or any(j > JUMP_OK for j in best[1]["jumps"])):
        pp = _plan_pp(T, S, first, d, seed)
        if pp is not None and pp[0] < best[0]:
            best = pp
    return best


def _calm_path(T, a, b, need):
    """Laengster Weg OHNE Wiederholung durch ruhige Stuecke, rund um das saubere Stueck [a, b] (Analysebilder): danach
    und davor weiter, aber nur ueber Uebergaenge, die man nicht sieht (<= JUMP_OK). -> (Teile [(i, j), ...], Spruenge)"""
    T.reset(1e9, LONG_W, "pfad")
    T.mark(a, b, 0.0)
    flex = max(0, min(int(FLEX * A_FPS), (b - a) // 3))
    ex, post, _left = T.after(b, need, flex, pos=0.0, max_jump=JUMP_OK)
    entry, pre, _left2 = T.before(a, need, flex, pos=0.0, max_jump=JUMP_OK)
    jumps = list(T.jumps)
    parts = pre + [(entry, ex)] + post
    # kurze Stuecke an den Enden weglassen: dort wuerde beim Vor und Zurueck gleich zweimal ueberblendet
    short = int((PP_TURN_GAP + 0.3) * A_FPS)
    while len(parts) > 1 and (parts[-1][1] - parts[-1][0]) < short:
        parts.pop()
        jumps.pop()
    while len(parts) > 1 and (parts[0][1] - parts[0][0]) < short:
        parts.pop(0)
        jumps.pop(0)
    return parts, jumps


def _pp_runs(Lp, need, calm, rnd, start_dir=1):
    """Vor und zurueck ueber einen ruhigen Weg der Laenge Lp (Sekunden), zusammen `need` Sekunden: jede Richtung
    mindestens PP_MINRUN, umgedreht wird an Stellen, an denen er sich gerade am wenigsten bewegt, nie zweimal an fast
    derselben Stelle (kein festes Muster). calm(u) -> Bewegung an der Stelle u. -> [(von, bis), ...] in Weg-Sekunden"""
    if need > PP_MAX_PASSES * Lp + 1e-6:
        return None                                          # das waere mehr als zweimal loopen
    runs, pos, dirn, total = [], (0.0 if start_dir > 0 else Lp), start_dir, 0.0
    turns = []
    minrun = min(PP_MINRUN, Lp)                              # kurzer Weg: nur an den Enden umdrehen
    for _guard in range(400):
        rest = need - total
        if rest <= 1e-6:
            break
        room = (Lp - pos) if dirn > 0 else pos
        if rest <= room:
            runs.append((pos, pos + dirn * rest))
            break
        lo, hi = (pos + minrun, Lp) if dirn > 0 else (0.0, pos - minrun)
        if hi - lo < 0.05:
            t = Lp if dirn > 0 else 0.0
        else:
            best = None
            k = max(2, int((hi - lo) / 0.1))
            for j in range(k + 1):
                t = lo + (hi - lo) * j / k
                far = abs(t - pos) / max(1e-6, room)
                c = calm(t) + 0.6 * (1.0 - far) + 0.25 * rnd.random()
                if any(abs(t - u) < 0.8 for u in turns[-4:]):
                    c += 1.0                                 # nicht immer an derselben Stelle umdrehen
                if best is None or c < best[0]:
                    best = (c, t)
            t = best[1]
        runs.append((pos, t))
        turns.append(t)
        total += abs(t - pos)
        pos, dirn = t, -dirn
    if len(runs) > PP_MAX_PASSES:
        # zu viele Wenden: stattdessen jedes Mal ganz bis zum Ende laufen (das sind die wenigsten Durchgaenge)
        runs, pos, dirn, total = [], (0.0 if start_dir > 0 else Lp), start_dir, 0.0
        while need - total > 1e-6:
            room = (Lp - pos) if dirn > 0 else pos
            step = min(room, need - total)
            runs.append((pos, pos + dirn * step))
            total += step
            pos, dirn = pos + dirn * step, -dirn
        if len(runs) > PP_MAX_PASSES:
            return None
    return runs


def _pp_parts(path, pjumps, runs):
    """Vor-und-Zurueck-Laeufe (Weg-Sekunden) -> Teile der Datei (a, b) in Sekunden (b < a: rueckwaerts), Spruenge und
    Ueberblendungen je Uebergang (0 = direkt weiter, z. B. beim Umdrehen)."""
    U = [0.0]
    for a, b in path:
        U.append(U[-1] + (b - a))
    parts, jumps, xf = [], [], []
    for ri, (u0, u1) in enumerate(runs):
        fwd = u1 >= u0
        lo, hi = min(u0, u1), max(u0, u1)
        ks = [k for k in range(len(path)) if U[k + 1] > lo + 1e-6 and U[k] < hi - 1e-6]
        if not fwd:
            ks = ks[::-1]
        for n_k, k in enumerate(ks):
            a, b = path[k]
            s0 = a + max(lo, U[k]) - U[k]
            s1 = a + min(hi, U[k + 1]) - U[k]
            seg = (s0, s1) if fwd else (s1, s0)
            if abs(seg[1] - seg[0]) < 1.0 / 60:
                continue
            if parts:
                if n_k == 0:                                 # Umdrehen: geht direkt weiter (selbe Stelle)
                    jumps.append(0.0)
                    xf.append(0)
                else:                                        # Uebergang im Weg (in beide Richtungen gleich)
                    j = pjumps[min(k, ks[n_k - 1])] if pjumps else 0.0
                    jumps.append(j)
                    xf.append(_xf([j])[0])
            parts.append(seg)
    return parts, jumps, xf


def _plan_pp(T, S, first, d, seed):
    """Er guckt die ganze Zeit nur zu, das Material reicht aber nicht: ein langer ruhiger Weg ohne sichtbare Uebergaenge,
    der vor und zurueck laeuft (rueckwaerts sieht ein ruhiges Gesicht genauso aus - ein Sprung oder eine Schleife
    nicht). -> (score, res) oder None"""
    import random
    a, b = T.idx(first[0]), T.idx(first[1])
    path_i, pj = _calm_path(T, a, b, int(round(d * A_FPS)))
    path = [(T.time(i), T.time(j)) for i, j in path_i]
    Lp = sum(y - x for x, y in path)
    if _pp_zu_kurz(Lp, d):
        return None
    sm = S.get("sm")
    U = [0.0]
    for x, y in path:
        U.append(U[-1] + (y - x))

    def calm(u):
        for k in range(len(path)):
            if U[k] - 1e-9 <= u <= U[k + 1] + 1e-9:
                if (u - U[k] < PP_TURN_GAP and k > 0) or (U[k + 1] - u < PP_TURN_GAP and k < len(path) - 1):
                    return 5.0                               # nicht kurz an einem Uebergang umdrehen (2x Ueberblendung)
                fr = int(round((path[k][0] + u - U[k]) * A_FPS))
                if sm is not None and 0 <= fr < len(sm):
                    lo, hi = max(0, fr - 3), min(len(sm), fr + 4)
                    return float(np.mean(sm[lo:hi]))
                return 1.0
        return 1.0
    rnd = random.Random(f"{seed}|pp")
    runs = _pp_runs(Lp, d, calm, rnd)
    if runs is None:
        return None
    parts, jumps, xf = _pp_parts(path, pj, runs)
    total = sum(abs(y - x) for x, y in parts)
    res = {"parts": parts, "jumps": [j for j in jumps], "xf": xf, "missing": round(max(0.0, d - total), 2),
           "reuse": round(max(0.0, total - Lp), 2), "pad_pre": 0.0, "pingpong": True, "pp_len": round(Lp, 2)}
    score = round(6.0 * res["missing"] + PP_REUSE_W * res["reuse"] + sum(jump_cost(j) for j in jumps)
                  + 0.35 * sum(1 for j in jumps if j > 0) + pp_passes(total, Lp), 3)
    return score, res


def _plan_pp_end(T, S, x, need_s, seed, block=None):
    """Warten VOR dem Echten (das bei Bild x beginnt), wenn das ruhige Material nicht reicht: ein ruhiger Weg ohne
    sichtbare Uebergaenge, der genau bei x ankommt, vor und zurueck. -> (score, res) oder None (res: nur die Teile davor)"""
    import random
    T.reset(1e9, LONG_W, "pfad-ende")
    if block:
        T.block(*block)                                      # das Echte (und Kopien davon) nicht im Warten zeigen
    entry, pre, _left = T.before(x, int(round(need_s * A_FPS)) + int(30 * A_FPS), 0, pos=0.0, max_jump=JUMP_OK)
    if not pre:
        return None
    pj = list(T.jumps)                                       # pj[-1]: Uebergang vom Weg ins Echte
    while len(pre) > 1 and (pre[0][1] - pre[0][0]) < int((PP_TURN_GAP + 0.3) * A_FPS):   # kurze Stuecke vorne weg
        pre.pop(0)
        pj.pop(0)
    path = [(T.time(a), T.time(b)) for a, b in pre]
    Lp = sum(y - x0 for x0, y in path)
    if _pp_zu_kurz(Lp, need_s):
        return None
    sm = S.get("sm")
    U = [0.0]
    for x0, y in path:
        U.append(U[-1] + (y - x0))

    def calm(u):
        for k in range(len(path)):
            if U[k] - 1e-9 <= u <= U[k + 1] + 1e-9:
                if (u - U[k] < PP_TURN_GAP and k > 0) or (U[k + 1] - u < PP_TURN_GAP and k < len(path) - 1):
                    return 5.0
                fr = int(round((path[k][0] + u - U[k]) * A_FPS))
                if sm is not None and 0 <= fr < len(sm):
                    return float(np.mean(sm[max(0, fr - 3):min(len(sm), fr + 4)]))
                return 1.0
        return 1.0
    rnd = random.Random(f"{seed}|ppe")
    runs = _pp_runs(Lp, need_s, calm, rnd, start_dir=-1)       # rueckwaerts in der Zeit gebaut ...
    if runs is None:
        return None
    runs = [(b, a) for a, b in runs[::-1]]                    # ... und umgedreht: der letzte Lauf kommt bei x an
    parts, jumps, xf = _pp_parts(path, pj[:-1], runs)
    jumps.append(pj[-1])                                      # dann ins Echte
    xf.append(_xf([pj[-1]])[0])
    total = sum(abs(y - x0) for x0, y in parts)
    res = {"parts": parts, "jumps": jumps, "xf": xf, "missing": round(max(0.0, need_s - total), 2),
           "reuse": round(max(0.0, total - Lp), 2), "pingpong": True, "pp_len": round(Lp, 2)}
    score = round(6.0 * res["missing"] + PP_REUSE_W * res["reuse"] + sum(jump_cost(j) for j in jumps)
                  + 0.35 * sum(1 for j in jumps if j > 0) + pp_passes(total, Lp), 3)
    return score, res


def plan_warten(ff, r, real_from, real_to, lead_end, need, cam_vf, pool, seed=None):
    """Er wartet `need` Sekunden, dann laeuft ab `real_from` das Echte bis `real_to` (z. B. Jumpscare: Schrei bei
    lead_end + 0.35). Ist im Echten vor lead_end ein Sprung-Schnitt oder etwas doppelt, faengt das Echte spaeter an und
    es wird entsprechend laenger gewartet. Gewartet wird in den ruhigen Stuecken `pool` (vorwaerts, Uebergaenge nur wo
    er fast genauso sitzt, sonst ein ruhiger Weg vor und zurueck, der ins Echte hineinlaeuft); klappt das nicht sauber,
    faengt das Echte noch etwas spaeter an (mehr ruhiges Material zum Warten).
    -> {"parts" (inkl. Echtem), "jumps", "xf", "missing", "reuse", "real_from"}"""
    Z, Zm, S = analyse(ff, r, cam_vf)
    rf0 = real_from
    if lead_end > real_from:
        rf0 = min(lead_end, max(real_from, sauber_bis(S, real_from, lead_end)))
    T = _textur(dict(r, einsatz=lead_end), Z, Zm, S, pool, real_from, real_to, None, None, seed) if pool else None
    # das Echte darf spaeter anfangen (bis REAL_LEAD + 0,2 s vor der Reaktion): dann bleibt davor mehr ruhiges Material,
    # und der Weg dorthin laeuft ohne Sprung ins Echte hinein - so reicht ein laengeres Stueck fuer ein, zwei Durchgaenge
    cands = [rf0] + [lead_end + 0.35 - k for k in (4.0, 2.5, REAL_LEAD + 0.2) if lead_end + 0.35 - k > rf0 + 0.4]
    best = None
    for rf in cands:
        need_rf = need + (rf - real_from)
        real = (rf, real_to)
        if need_rf <= 0.02 or T is None:
            res = {"parts": [real], "jumps": [], "xf": [], "missing": round(max(0.0, need_rf), 2), "reuse": 0.0}
            cand = (plan_score(res), res, rf)
        else:
            x = T.idx(rf)
            cb = None
            for gap, long_w in ((REUSE_GAP, LONG_W), (REUSE_GAP, 0.0), (6.0, LONG_W), (4.0, LONG_W), (2.5, LONG_W)):
                T.reset(gap, long_w, seed)
                T.block(rf, real_to)
                entry, pre, left = T.before(x, int(round(need_rf * A_FPS)), 0, pos=need_rf)
                res = {"parts": [(T.time(a), T.time(b)) for a, b in pre], "jumps": list(T.jumps),
                       "missing": round(max(0, left) / A_FPS, 2), "reuse": round(T.reused / A_FPS, 2)}
                res["xf"] = _xf(res["jumps"])
                sc = plan_score(res)
                if cb is None or sc < cb[0]:
                    cb = (sc, res)
            if cb[1]["missing"] > 0.05 or cb[1]["reuse"] > 0.5 or any(j > JUMP_OK for j in cb[1]["jumps"]):
                pp = _plan_pp_end(T, S, x, need_rf, seed, block=(rf, real_to))
                if pp is not None and pp[0] < cb[0]:
                    cb = pp
            res = dict(cb[1])
            res["parts"] = list(res["parts"]) + [real]
            res["jumps"], res["xf"] = list(res["jumps"]), list(res["xf"])
            if len(res["jumps"]) < len(res["parts"]) - 1:
                res["jumps"].append(0.0)
                res["xf"].append(XF_FRAMES)
            cand = (cb[0], res, rf)
        if best is None or cand[0] < best[0]:
            best = cand
        if best[1]["missing"] <= 0.05 and best[1].get("reuse", 0) <= 0.5 and all(j <= JUMP_OK for j in best[1]["jumps"]):
            break
    sc, res, rf = best
    out = dict(res)
    out["real_from"] = rf
    out.setdefault("reuse", 0.0)
    if out.get("xf"):
        out["xf"] = _xf_frei(S, out["parts"], out["xf"])
    return out


def jump_cost(j):
    """Strafe fuer einen Sprung: bis JUMP_OK sieht man ihn (mit Ueberblendung) kaum; darueber wird es ein sichtbarer Ruck
    oder ein harter Schnitt - das ist schlimmer als ein ruhiges Stueck, das nach ein paar Sekunden nochmal kommt."""
    j = float(j)
    if j <= JUMP_OK:
        return max(0.0, j - 1.5)
    return (JUMP_OK - 1.5) + 4.0 * (j - JUMP_OK)


def plan_score(res):
    """kleiner = besser: fehlendes Material, Wiederholungen, grosse Spruenge, viele Spruenge (was vor und zurueck
    laeuft - reuse_pp - zaehlt weniger, dafuer die Durchgaenge ueber den ruhigen Weg)"""
    rpp = min(float(res.get("reuse_pp") or 0.0), float(res.get("reuse", 0.0)))
    sc = 6.0 * res["missing"] + REUSE_W * (res.get("reuse", 0.0) - rpp) + PP_REUSE_W * rpp \
        + sum(jump_cost(j) for j in res["jumps"]) + 0.35 * len(res["jumps"])
    if res.get("pp_pen") is not None:
        sc += float(res["pp_pen"])
    elif res.get("pingpong") and res.get("pp_len") and res.get("pp_sum"):
        sc += pp_passes(float(res["pp_sum"]), float(res["pp_len"]))
    return round(sc, 3)


def _build(T, r, t_on, d, ein, vorlauf, nach, need_pre, need_post, use_flex, S=None, seed=None):
    real0 = max(vorlauf, ein - t_on)
    real1 = ein + (d - t_on)
    T.block(real0, min(real1, nach))
    pre, post, missing, pad_pre = [], [], 0.0, 0.0
    if need_pre:
        x = T.idx(real0)
        need = int(round((t_on - (ein - real0)) * A_FPS))
        flex = max(0, min(int(FLEX * A_FPS), T.idx(ein - REAL_LEAD) - x)) if use_flex else 0
        entry, pre, left = T.before(x, need, flex, pos=t_on - (ein - real0))
        real0 = T.time(entry)
        pad_pre = max(0, left) / A_FPS                     # fehlt vorne: dort steht das erste Bild kurz (Reaktion bleibt im Takt)
        missing += pad_pre
    pre_s = [(T.time(a), T.time(b)) for a, b in pre]
    if need_post:
        x = min(T.n - 1, T.idx(nach))
        need = int(round((real1 - nach) * A_FPS))
        flex = max(0, min(int(FLEX * A_FPS), x - T.idx(r["ende"] + 0.3))) if use_flex else 0
        nj, reused0 = len(T.jumps), T.reused
        ex, post, left = T.after(x, need, flex, pos=t_on + (nach - ein))
        pj = T.jumps[nj:]
        if S is not None and any(j > JUMP_OK for j in pj[1:]):
            # vorwaerts geht es nur mit mehreren sichtbaren Spruengen weiter: einmal ins ruhige Zuschauen, dort vor
            # und zurueck (das Echte und das Warten davor nicht nochmal)
            jumps0 = list(T.jumps[:nj])
            fwd = sum(jump_cost(j) for j in pj) + 0.35 * len(pj) + 6.0 * max(0, left) / A_FPS \
                + REUSE_W * (T.reused - reused0) / A_FPS
            snap = (list(T.jumps), T.reused)
            pp = _plan_pp_post(T, S, x, need / A_FPS, seed, pos=t_on + (nach - ein),
                               blocks=[(real0, nach)] + pre_s, flex=flex)
            T.jumps, T.reused = snap                       # T ist danach neu gemischt - fuer vorwaerts gilt das alte
            if pp is not None and pp[0] < fwd:
                q = pp[1]
                parts = pre_s + [(real0, T.time(q["exit"]))] + q["parts"]
                xf = _xf(jumps0) + q["xf"]
                missing += q["missing"]
                reuse = reused0 / A_FPS + q["reuse"]
                return {"parts": parts, "jumps": jumps0 + q["jumps"], "xf": xf, "missing": round(missing, 2),
                        "reuse": round(reuse, 2), "pad_pre": round(pad_pre, 3), "n_pre": len(pre),
                        "pingpong": True, "pp_len": q["pp_len"], "pp_sum": q["pp_sum"], "reuse_pp": q["reuse"],
                        "pp_pen": round(pp_passes(q["pp_sum"], q["pp_len"]), 3)}
        real1 = T.time(ex)
        missing += max(0, left) / A_FPS
    elif real1 > nach:
        real1 = nach
    parts = pre_s + [(real0, real1)] + [(T.time(a), T.time(b)) for a, b in post]
    return {"parts": parts, "jumps": list(T.jumps), "missing": round(missing, 2), "reuse": round(T.reused / A_FPS, 2),
            "pad_pre": round(pad_pre, 3), "n_pre": len(pre)}


def _plan_pp_post(T, S, x, need_s, seed, pos=0.0, blocks=(), flex=0):
    """Weiterschauen NACH dem Echten (letztes echtes Bild x), wenn es vorwaerts nur mit mehreren sichtbaren Spruengen
    weiterginge: einmal (langsam ueberblendet) ins ruhige Zuschauen - sein Gesicht entspannt sich nach der Reaktion -
    und dort ein ruhiger Weg ohne sichtbare Uebergaenge, der vor und zurueck laeuft. -> (score, res) oder None
    res: "parts" (Sekunden, ab dem Einstieg), "jumps"/"xf" (der erste: vom Echten in den Weg), "missing", "reuse",
    "pp_len", "pp_sum" (so lang laeuft es insgesamt)"""
    import random
    need = int(round(need_s * A_FPS))
    if need <= 0:
        return None
    T.reset(1e9, LONG_W, "pfad-nach")
    for a, b in blocks:
        T.block(a, b)
    ex, first, _left = T.after(x, min(need, int(PP_MIN_PATH * A_FPS)), flex, pos=pos)
    if not first:
        return None
    need_s += (x - ex) / A_FPS                               # etwas frueher raus aus dem Echten: entsprechend mehr
    need = int(round(need_s * A_FPS))
    j0 = T.jumps[0]
    s0, s1 = first[0]
    _ex2, more, _left2 = T.after(s1, need + int(30 * A_FPS), 0, pos=pos + (s1 - s0) / A_FPS, max_jump=JUMP_OK)
    pj = list(T.jumps[1:])
    path_i = [(s0, s1)] + list(more)
    short = int((PP_TURN_GAP + 0.3) * A_FPS)
    while len(path_i) > 1 and (path_i[-1][1] - path_i[-1][0]) < short:    # kurze Stuecke hinten weg
        path_i.pop()
        pj.pop()
    path = [(T.time(a), T.time(b)) for a, b in path_i]
    Lp = sum(y - x0 for x0, y in path)
    if Lp < need_s - 1e-6 and _pp_zu_kurz(Lp, need_s):
        return None
    sm = S.get("sm")
    U = [0.0]
    for x0, y in path:
        U.append(U[-1] + (y - x0))

    def calm(u):
        for k in range(len(path)):
            if U[k] - 1e-9 <= u <= U[k + 1] + 1e-9:
                if (u - U[k] < PP_TURN_GAP and k > 0) or (U[k + 1] - u < PP_TURN_GAP and k < len(path) - 1):
                    return 5.0
                fr = int(round((path[k][0] + u - U[k]) * A_FPS))
                if sm is not None and 0 <= fr < len(sm):
                    return float(np.mean(sm[max(0, fr - 3):min(len(sm), fr + 4)]))
                return 1.0
        return 1.0
    rnd = random.Random(f"{seed}|ppn")
    runs = _pp_runs(Lp, need_s, calm, rnd, start_dir=1)
    if runs is None:
        return None
    parts, jumps, xf = _pp_parts(path, pj, runs)
    total = sum(abs(y - x0) for x0, y in parts)
    res = {"parts": parts, "jumps": [j0] + jumps, "xf": _xf([j0]) + xf,
           "missing": round(max(0.0, need_s - total), 2), "reuse": round(max(0.0, total - Lp), 2),
           "pp_len": round(Lp, 2), "pp_sum": round(total, 2), "exit": ex}
    score = round(6.0 * res["missing"] + PP_REUSE_W * res["reuse"] + sum(jump_cost(j) for j in res["jumps"])
                  + 0.35 * sum(1 for j in res["jumps"] if j > 0) + pp_passes(total, Lp), 3)
    return score, res


# ------------------------------------------------------------------ Schreiben (mit Bewegungs-Ueberblendung)
def _flow(cv2, a, b, w, h):
    sa = cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    sb = cv2.resize(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    f = cv2.calcOpticalFlowFarneback(sa, sb, None, 0.5, 4, 21, 3, 5, 1.2, 0)
    return cv2.resize(f, (w, h), interpolation=cv2.INTER_LINEAR) * 4.0


def _blend(cv2, a, b, alpha, grid):
    """Zwischenbild bei alpha (0 = a, 1 = b): beide zueinander hin verschieben, dann mischen."""
    h, w = a.shape[:2]
    fab = _flow(cv2, a, b, w, h)
    fba = _flow(cv2, b, a, w, h)
    ma = grid - alpha * fab
    mb = grid - (1.0 - alpha) * fba
    wa = cv2.remap(a, ma[..., 0], ma[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wb = cv2.remap(b, mb[..., 0], mb[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(wa, 1.0 - alpha, wb, alpha, 0.0)


def _morph_ok(cv2, a, b):
    """Erklaert Bewegung den Unterschied zwischen a und b? (sonst gibt die Ueberblendung ein Doppelbild, z. B. eine
    Hand, die ploetzlich woanders ist - dann lieber ein harter Schnitt)"""
    h, w = a.shape[:2]
    sw, sh = max(8, w // 4), max(8, h // 4)
    ga = cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (sw, sh), interpolation=cv2.INTER_AREA)
    gb = cv2.resize(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (sw, sh), interpolation=cv2.INTER_AREA)
    f = cv2.calcOpticalFlowFarneback(gb, ga, None, 0.5, 4, 21, 3, 5, 1.2, 0)
    gy, gx = np.mgrid[0:sh, 0:sw].astype(np.float32)
    wa = cv2.remap(ga, gx + f[..., 0], gy + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return float((cv2.absdiff(wa, gb) > 30).mean() * 100.0) <= MORPH_BAD


class _Reader:
    """Bilder eines Teils der Datei (bgr24, schon im Facecam-Ausschnitt), genau `nframes` Stueck."""

    def __init__(self, ff, path, start, nframes, vf, w, h, fps):
        self.size, self.w, self.h = w * h * 3, w, h
        s = max(0.0, start)
        vf = vf or "null"
        self.pad = int(round((s - start) * fps))            # vor dem Dateianfang: erstes Bild wiederholen
        self.p = _popen([ff, "-hide_banner", "-v", "error", "-ss", f"{s:.4f}", "-i", path, "-an", "-vf",
                         f"{vf},fps={fps},format=bgr24", "-frames:v", str(max(1, nframes)), "-f", "rawvideo",
                         "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)
        self.last = None

    def read(self):
        if self.pad > 0 and self.last is not None:
            self.pad -= 1
            return self.last
        b = self.p.stdout.read(self.size)
        if len(b) == self.size:
            self.last = np.frombuffer(b, np.uint8).reshape(self.h, self.w, 3)
        elif self.last is None:
            raise TexturError("Facecam nicht lesbar")
        if self.pad > 0:
            self.pad -= 1
        return self.last                                     # am Ende: letztes Bild halten

    def close(self):
        try:
            self.p.stdout.close()
        except OSError:
            pass
        try:
            self.p.kill()
            self.p.wait(timeout=10)
        except Exception:  # noqa
            pass


class _RevReader:
    """Wie _Reader, nur rueckwaerts: Bilder ab Sekunde `top` abwaerts, genau `nframes` Stueck (in Haeppchen gelesen,
    damit nicht alles auf einmal im Speicher liegt)."""
    CHUNK = 30

    def __init__(self, ff, path, top, nframes, vf, w, h, fps):
        self.args = (ff, path, vf, w, h, fps)
        self.top, self.n, self.fps = top, max(1, nframes), fps
        self.done = 0
        self.buf = []
        self.last = None

    def _fill(self):
        ff, path, vf, w, h, fps = self.args
        k = min(self.CHUNK, self.n - self.done)
        if k <= 0:
            return
        lo = self.top - (self.done + k - 1) / fps                   # aeltestes Bild dieses Haeppchens
        rd = _Reader(ff, path, lo, k, vf, w, h, fps)
        try:
            frames = [rd.read().copy() for _ in range(k)]
        finally:
            rd.close()
        self.buf = frames[::-1]
        self.done += k

    def read(self):
        if not self.buf:
            self._fill()
        if self.buf:
            self.last = self.buf.pop(0)
        elif self.last is None:
            raise TexturError("Facecam nicht lesbar")
        return self.last

    def close(self):
        self.buf = []


def write_track(ff, path, parts, out, vf, w, h, fps, enc, cancelled=None, xf=None, src_dur=None):
    """Teile (a, b) der Datei hintereinander als Video schreiben (b < a: dieses Stueck rueckwaerts); an jedem Uebergang
    Bewegungs-Ueberblendung (xf[i] Bilder bei 60 fps, sonst XF_FRAMES; 0 = direkt weiter, z. B. beim Umdrehen; oder ein
    harter Schnitt, wenn die Bewegung den Unterschied nicht erklaert). src_dur: Laenge der Datei (dann laeuft keine
    Ueberblendung ueber Anfang oder Ende hinaus, wo nur noch ein stehendes Bild kaeme). -> Anzahl Bilder"""
    import cv2
    n = len(parts)
    lens = [max(1, int(round(abs(b - a) * fps))) for a, b in parts]
    # halbe Ueberblendung je Uebergang (kurze Teile bekommen eine kuerzere)
    xf = list(xf or [])
    hj = [min(int(round((xf[i] if i < len(xf) else XF_FRAMES) * fps / 60.0)) // 2, lens[i] // 2, lens[i + 1] // 2)
          for i in range(n - 1)]
    if src_dur:
        for i in range(n - 1):
            a, b = parts[i]
            a2, b2 = parts[i + 1]
            room_a = (src_dur - b) if b >= a else b            # hinter dem Ende von Teil i (rueckwaerts: davor)
            room_b = a2 if b2 >= a2 else (src_dur - a2)        # vor dem Anfang von Teil i+1
            room = int(max(0.0, min(room_a, room_b) - 0.02) * fps)
            hj[i] = min(hj[i], room)
    gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
    grid = np.dstack([gx, gy])
    p = _popen([ff, "-hide_banner", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                "-r", str(fps), "-i", "-", "-an", *enc, out], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    readers = []
    try:
        def reader(i):
            pre = hj[i - 1] if i > 0 else 0
            post = hj[i] if i < n - 1 else 0
            a, b = parts[i]
            if b < a:                                       # rueckwaerts: "davor" liegt in der Datei dahinter
                return _RevReader(ff, path, a + pre / fps, lens[i] + pre + post, vf, w, h, fps)
            return _Reader(ff, path, a - pre / fps, lens[i] + pre + post, vf, w, h, fps)

        cur = reader(0)
        readers.append(cur)
        for i in range(n):
            pre = hj[i - 1] if i > 0 else 0
            post = hj[i] if i < n - 1 else 0
            for _ in range(max(0, lens[i] - pre - post)):
                p.stdin.write(cur.read().tobytes())
            if cancelled and cancelled():
                raise TexturError("abgebrochen")
            if i == n - 1:
                break
            nxt = reader(i + 1)
            readers.append(nxt)
            k = 2 * hj[i]
            A = [cur.read() for _ in range(k)]
            B = [nxt.read() for _ in range(k)]
            if k and not _morph_ok(cv2, A[k // 2 - 1], B[k // 2]):
                for j in range(k):                           # harter Schnitt genau an der Stelle
                    p.stdin.write((A[j] if j < k // 2 else B[j]).tobytes())
            else:
                for j in range(k):
                    p.stdin.write(_blend(cv2, A[j], B[j], (j + 0.5) / k, grid).tobytes())
            cur.close()
            cur = nxt
    finally:
        for rd in readers:
            rd.close()
        try:
            p.stdin.close()
        except OSError:
            pass
        p.wait()
    if p.returncode != 0:
        raise TexturError("Facecam-Spur konnte nicht geschrieben werden")
    return sum(lens)
