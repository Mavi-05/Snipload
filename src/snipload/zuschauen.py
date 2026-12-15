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
JUMP_MAX_COST = 8.0   # ein riesiger Sprung wird ein harter Schnitt - zaehlt hoechstens so viel
REUSE_W = 1.5         # je Sekunde, die zum zweiten Mal kommt (das faellt auf: "macht er das gleiche nochmal?")
XF_FRAMES = 12        # Ueberblendung an einem Sprung (Bilder bei 60 fps = 0,2 s)
FLEX = 1.2            # so viel darf ein Stueck vorne/hinten gekuerzt werden, wenn der Sprung dann besser passt (s)
REAL_LEAD = 1.0       # so viel echter Vorlauf direkt vor der Reaktion mindestens (s)
REUSE_GAP = 9.0       # ein Stueck darf hoechstens nochmal vorkommen, wenn dazwischen so viel anderes lief (s)
CALM_AFTER = 2.5      # so lange nach dem Ende der Reaktion hat er sich wieder beruhigt (dann taugt es auch fuers Warten)
PCA_K = 48            # Hauptkomponenten je Bild
MORPH_BAD = 2.0       # so viel % des Bildes erklaert die Bewegung nicht (Hand woanders ...) -> harter Schnitt
CACHE_VER = 1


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
    """Die ganze Reaktions-Datei, A_FPS Bilder je Sekunde ab 0: (Bild-Komponenten (N, k), Mund-Komponenten oder None).
    Zwischengespeichert - die Datei wird nur beim ersten Mal gelesen."""
    path = r["path"]
    cpath = None
    try:
        st = os.stat(path)
        sig = [CACHE_VER, os.path.abspath(path), st.st_size, int(st.st_mtime), cam_vf, r.get("gesicht"), r.get("w"),
               r.get("h"), A_FPS, SW, SH, MW, MH, PCA_K]
        cpath = os.path.join(_cache_dir(), hashlib.sha1(json.dumps(sig).encode("utf-8")).hexdigest()[:24] + ".npz")
        with np.load(cpath) as z:
            Z, Zm = z["Z"], z["Zm"]
        if len(Z) >= 2:
            return Z, (Zm if len(Zm) == len(Z) else None)
    except Exception:  # noqa - nicht da oder kaputt: neu
        pass
    F, M = small_frames(ff, path, 0.0, None, cam_vf, r.get("gesicht"), (r.get("w"), r.get("h")))
    Z = _pca(F)
    Zm = _pca(M) if M is not None else None
    if cpath:
        try:
            os.makedirs(os.path.dirname(cpath), exist_ok=True)
            tmp = cpath[:-4] + ".tmp.npz"
            np.savez(tmp, Z=Z, Zm=Zm if Zm is not None else np.zeros((0, 1), np.float32))
            os.replace(tmp, cpath)
            _prune(os.path.dirname(cpath))
        except Exception:  # noqa - ohne Zwischenspeicher geht es auch
            pass
    return Z, Zm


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
    def __init__(self, F, t0, pool, mouth=None, pre_until=None, post_from=None):
        """F: Bild-Komponenten (analyse) ab Zeit t0 (Sekunden); pool: Liste (a, b) in Sekunden (ruhige Stuecke); mouth:
        Mund-Komponenten (gleich viele Bilder); pre_until: fuers Warten VOR der Reaktion nur Stuecke bis hier (direkt
        danach ist er oft noch in der Reaktion - offener Mund, Grinsen - das soll vorher nicht vorkommen), ausser ab
        post_from (da hat er sich wieder beruhigt)."""
        self.t0 = t0
        self.n = n = len(F)
        self.ok = np.zeros(n, bool)
        for a, b in pool:
            self.ok[max(0, self.idx(a)):min(n, self.idx(b) + 1)] = True
        self.D, self.scale = _context_dist(F, self.ok)
        if mouth is not None and len(mouth) == n:
            Dm, _ = _context_dist(mouth, self.ok)
            self.D = self.D + MOUTH_W * Dm
        self.ok_pre = self.ok.copy()
        if pre_until is not None:
            stop = self.idx(post_from) if post_from is not None else n
            self.ok_pre[max(0, self.idx(pre_until)):max(0, stop)] = False
        self.reset()
        self.run_s = np.zeros(n, int)
        self.run_s_pre = np.zeros(n, int)                  # dasselbe nur ueber die Bilder, die vor der Reaktion taugen
        self.run_e = np.zeros(n, int)
        s0 = s1 = None
        for i in range(n):
            if self.ok[i]:
                s0 = i if s0 is None else s0
                self.run_s[i] = s0
            else:
                s0 = None
            if self.ok_pre[i]:
                s1 = i if s1 is None else s1
                self.run_s_pre[i] = s1
            else:
                s1 = None
        e0 = None
        for i in range(n - 1, -1, -1):
            if self.ok[i]:
                e0 = i if e0 is None else e0
                self.run_e[i] = e0
            else:
                e0 = None

    def reset(self, gap=REUSE_GAP, long_w=LONG_W):
        """fuer einen neuen Versuch: nichts benutzt"""
        self.gap = gap
        self.long_w = long_w
        self.used = np.zeros(self.n, np.float32)
        self.used_at = np.full(self.n, -1e9, np.float32)   # wann im Video ein Bild zuletzt gezeigt wurde (s)
        self.jumps = []
        self.reused = 0

    def idx(self, t):
        return int(round((t - self.t0) * A_FPS))

    def time(self, i):
        return self.t0 + i / A_FPS

    def block(self, a, b):
        """Bilder von a bis b (Sekunden) kommen echt vor - nicht nochmal zeigen."""
        self.used[max(0, self.idx(a)):min(self.n, self.idx(b) + 1)] += 9

    def mark(self, i0, i1, pos):
        """Bilder i0..i1 werden im Video ab Sekunde pos gezeigt."""
        self.reused += int((self.used[i0:i1 + 1] >= 1).sum())     # schon einmal gezeigt -> Wiederholung
        self.used[i0:i1 + 1] += 1
        self.used_at[i0:i1 + 1] = pos + (np.arange(i1 - i0 + 1) / A_FPS)

    def _best(self, dist, need, forward, near, pos=None):
        """Bestes Stueck fuer einen Sprung. dist = Abstand je Bild zum Ziel, need = fehlende Bilder, pos = Sekunde im
        Video, an der der Sprung liegt. forward=False: Stueck endet bei e (Lauf davor), True: beginnt bei e (Lauf
        danach). Ein Bild darf nur nochmal vorkommen, wenn seit dem letzten Mal mindestens self.gap Sekunden liefen.
        -> (Kosten, e, take, d)"""
        n = self.n
        hx = XF_FRAMES // 4 + 1                           # Ueberblendung (in Analysebildern) braucht Bilder am Rand
        idx = np.arange(n)
        m = (self.ok if forward else self.ok_pre) & (self.used < 2) & (np.abs(idx - near) >= int(1.5 * A_FPS))
        if forward:
            m &= (idx - hx >= 0) & np.roll(self.ok, hx)
        else:
            m &= (idx + hx < n) & np.roll(self.ok, -hx)
        cand = np.nonzero(m)[0]
        if not len(cand):
            return None
        cand = cand[np.argsort(dist[cand])][:400]           # die naechsten zuerst (reicht)
        ua, gap = self.used_at, self.gap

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
                lim = min(self.run_e[e], e + need)
                while f < lim and free(f + 1, (pos or 0.0) + (f + 1 - e) / A_FPS):
                    f += 1
                take = f - e
            else:
                lim = max(self.run_s_pre[e], e - need)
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
            c = d + 6.0 * float(seg.mean())
            if take < need and take < GOOD_SEG * A_FPS:
                c += 0.6 * (GOOD_SEG * A_FPS - take) / A_FPS
            c += self.long_w * (need - take) / A_FPS        # was jetzt nicht drankommt, braucht spaeter mehr Spruenge
            if best is None or c < best[0]:
                best = (c, e, take, d)
        return best

    def before(self, x, need, flex, pos=0.0):
        """Rueckwaerts: Stuecke, zusammen `need` Bilder, die genau bei Bild x ankommen (dort beginnt das Echte, das
        vorne um bis zu `flex` Bilder gekuerzt werden darf; pos = Sekunde im Video, an der x liegt).
        -> (Einstieg, [(a, b), ...], fehlende Bilder)"""
        segs, entry, first = [], x, True
        for _guard in range(60):
            if need <= 0:
                break
            best = None
            for dlt in range(0, max(0, flex) + 1, 3):
                b = self._best(self.D[:, x + dlt], need + dlt, False, x + dlt, pos + dlt / A_FPS)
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

    def after(self, x, need, flex, pos=0.0):
        """Vorwaerts: Stuecke ab dem Bild x (letztes echtes Bild; darf bis zu `flex` Bilder frueher verlassen werden),
        zusammen `need` Bilder; pos = Sekunde im Video, an der x liegt. -> (Ausstieg, [(a, b), ...], fehlende Bilder)"""
        segs, exit_, first = [], x, True
        for _guard in range(60):
            if need <= 0:
                break
            best = None
            for dlt in range(0, max(0, flex) + 1, 3):
                b = self._best(self.D[x - dlt, :], need + dlt, True, x - dlt, pos - dlt / A_FPS)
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


def plan_track(ff, r, t_on, d, cam_vf):
    """Teile der Facecam-Datei fuer ein d Sekunden langes Stueck, in dem bei t_on seine Reaktion einsetzt.
    r: Reaktion (path, einsatz, ende, pool, vorlauf, nach, weiter).
    -> {"parts": [(a, b)...], "jumps", "missing", "reuse" (s doppelt), "pad_pre" (s erstes Bild stehen lassen)}"""
    ein = r["einsatz"]
    pool = [tuple(p) for p in r.get("pool") or []]
    vorlauf = r.get("vorlauf", r.get("ab", 0.0))
    nach = r.get("nach", r["ende"])
    real0 = max(vorlauf, ein - t_on)
    real1 = ein + (d - t_on)
    need_pre = real0 > ein - t_on + 1e-3
    need_post = real1 > nach + 1e-3 and r.get("weiter")
    if not need_pre and not need_post or not pool:
        if real0 > ein - t_on + 1e-3:                       # zu wenig Material: er setzt etwas spaeter ein (Notfall)
            return {"parts": [(real0, min(real1, nach) if not r.get("weiter") else real1)], "jumps": [],
                    "missing": real0 - (ein - t_on), "reuse": 0.0, "pad_pre": real0 - (ein - t_on)}
        return {"parts": [(ein - t_on, min(real1, r.get("dur") or real1))], "jumps": [], "missing": 0.0, "reuse": 0.0}
    lo = max(0.0, min(min(a for a, b in pool), real0) - 0.5)
    hi = max(max(b for a, b in pool), nach) + 0.5
    if r.get("dur"):
        hi = min(hi, r["dur"])
    Z, Zm = analyse(ff, r, cam_vf)
    i0 = max(0, int(lo * A_FPS))
    i1 = min(len(Z), int(np.ceil(hi * A_FPS)) + 1)
    if i1 - i0 < 2:
        raise TexturError("Facecam zu kurz")
    T = Textur(Z[i0:i1], i0 / A_FPS, pool, mouth=Zm[i0:i1] if Zm is not None else None, pre_until=ein - 0.25,
               post_from=r["ende"] + CALM_AFTER)
    best = None
    # mehrere Varianten, die beste nehmen: mit/ohne Verschieben, lange Stuecke stark/gar nicht bevorzugt; reicht das
    # Material nicht, mit kuerzerem Abstand fuer Wiederholungen (lieber ein Stueck nach 5 s nochmal als ein Loch)
    for use_flex, gap, long_w in ((True, REUSE_GAP, LONG_W), (True, REUSE_GAP, 0.0), (False, REUSE_GAP, LONG_W),
                                  (False, 5.0, LONG_W), (False, 2.5, LONG_W)):
        if best is not None and gap < REUSE_GAP and best[1]["missing"] <= 0.05:
            break                                          # Wiederholungen nur, wenn sonst etwas fehlt
        T.reset(gap, long_w)
        res = _build(T, r, t_on, d, ein, vorlauf, nach, need_pre, need_post, use_flex)
        score = plan_score(res)
        if best is None or score < best[0]:
            best = (score, res)
    return best[1]


def jump_cost(j):
    """Strafe fuer einen Sprung: ab JUMP_OK sichtbar; ganz grosse sind ein harter Schnitt - schlimmer wird es dann nicht"""
    return min(JUMP_MAX_COST, max(0.0, j - JUMP_OK))


def plan_score(res):
    """kleiner = besser: fehlendes Material, Wiederholungen, grosse Spruenge, viele Spruenge"""
    return round(6.0 * res["missing"] + REUSE_W * res.get("reuse", 0.0) + sum(jump_cost(j) for j in res["jumps"])
                 + 0.35 * len(res["jumps"]), 3)


def _build(T, r, t_on, d, ein, vorlauf, nach, need_pre, need_post, use_flex):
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
    if need_post:
        x = min(T.n - 1, T.idx(nach))
        need = int(round((real1 - nach) * A_FPS))
        flex = max(0, min(int(FLEX * A_FPS), x - T.idx(r["ende"] + 0.3))) if use_flex else 0
        ex, post, left = T.after(x, need, flex, pos=t_on + (nach - ein))
        real1 = T.time(ex)
        missing += max(0, left) / A_FPS
    elif real1 > nach:
        real1 = nach
    parts = [(T.time(a), T.time(b)) for a, b in pre] + [(real0, real1)] + [(T.time(a), T.time(b)) for a, b in post]
    return {"parts": parts, "jumps": list(T.jumps), "missing": round(missing, 2), "reuse": round(T.reused / A_FPS, 2),
            "pad_pre": round(pad_pre, 3)}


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


def write_track(ff, path, parts, out, vf, w, h, fps, enc, cancelled=None):
    """Teile (a, b) der Datei hintereinander als Video schreiben; an jedem Uebergang bis zu XF_FRAMES Bilder
    Bewegungs-Ueberblendung (oder ein harter Schnitt, wenn die Bewegung den Unterschied nicht erklaert). -> Anzahl Bilder"""
    import cv2
    n = len(parts)
    lens = [max(1, int(round((b - a) * fps))) for a, b in parts]
    # halbe Ueberblendung je Uebergang (kurze Teile bekommen eine kuerzere)
    hj = [min(XF_FRAMES // 2, lens[i] // 2, lens[i + 1] // 2) for i in range(n - 1)]
    gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
    grid = np.dstack([gx, gy])
    p = _popen([ff, "-hide_banner", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                "-r", str(fps), "-i", "-", "-an", *enc, out], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    readers = []
    try:
        def reader(i):
            pre = hj[i - 1] if i > 0 else 0
            post = hj[i] if i < n - 1 else 0
            return _Reader(ff, path, parts[i][0] - pre / fps, lens[i] + pre + post, vf, w, h, fps)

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
