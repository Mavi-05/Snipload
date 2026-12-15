"""Facecam-Spur fuer Fake-Reactions: er schaut still zu, ohne dass sich etwas sichtbar wiederholt.

Das Warten (und nach der Reaktion das Weiterschauen bis zum Ende des Clips) wird aus ruhigen Stuecken DERSELBEN
Aufnahme zusammengesetzt - nicht vor und zurueck wie frueher, sondern immer vorwaerts:
- Gesprungen wird nur zwischen Stellen, an denen er fast genauso sitzt und sich genauso bewegt (Bildvergleich mit den
  Nachbarbildern, ueber Hauptkomponenten -> schnell).
- An jedem Sprung eine kurze Bewegungs-Ueberblendung (optischer Fluss: beide Bilder werden zueinander hin verschoben
  und gemischt) - sieht aus wie eine kleine Kopfbewegung, kein Doppelbild.
- Jedes Stueck moeglichst nur einmal; was echt vorkommt (Vorlauf, Reaktion), wird nicht nochmal gezeigt.
Ruhige Stuecke, Vorlauf und Weiterschauen stehen in der Facecam-Sammlung ("fake": ruhig/vorlauf/nach).
"""
import subprocess

import numpy as np

from .util import NO_WINDOW, clean_env

A_FPS = 30            # Analyse-Bildrate
SW, SH = 64, 36       # Analyse-Groesse (Graustufen)
CTX = 3               # Nachbarbilder (+-) fuer den Vergleich -> auch die Bewegung muss passen
MIN_SEG = 1.0         # so lange laeuft ein Stueck mindestens (s)
GOOD_SEG = 2.5        # kuerzere Stuecke kosten etwas extra
XF_FRAMES = 12        # Ueberblendung an einem Sprung (Bilder bei 60 fps = 0,2 s)
FLEX = 1.2            # so viel darf ein Stueck vorne/hinten gekuerzt werden, wenn der Sprung dann besser passt (s)
REAL_LEAD = 1.0       # so viel echter Vorlauf direkt vor der Reaktion mindestens (s)
REUSE_GAP = 9.0       # ein Stueck darf hoechstens nochmal vorkommen, wenn dazwischen so viel anderes lief (s)


class TexturError(Exception):
    pass


def _popen(args, **kw):
    return subprocess.Popen(args, creationflags=NO_WINDOW, env=clean_env(), **kw)


def small_frames(ff, path, a, b, cam_vf):
    """Bilder von a bis b (Sekunden) als (N, SH*SW) float32, A_FPS je Sekunde, Ausschnitt wie oben im Short."""
    vf = cam_vf + f",fps={A_FPS},scale={SW}:{SH},format=gray"
    p = _popen([ff, "-hide_banner", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", path, "-an",
                "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE,
               stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw, _ = p.communicate(timeout=600)
    n = len(raw) // (SW * SH)
    if n < 2:
        raise TexturError("Facecam nicht lesbar")
    x = np.frombuffer(raw[:n * SW * SH], np.uint8).reshape(n, SH * SW).astype(np.float32)
    x -= x.mean(axis=1, keepdims=True)          # Helligkeit angleichen (Flackern ist kein Sprung)
    return x


class Textur:
    def __init__(self, F, t0, pool):
        """F: Analysebilder ab Zeit t0 (Sekunden); pool: Liste (a, b) in Sekunden (ruhige Stuecke)."""
        self.t0 = t0
        self.n = n = len(F)
        self.ok = np.zeros(n, bool)
        for a, b in pool:
            self.ok[max(0, self.idx(a)):min(n, self.idx(b) + 1)] = True
        X = F - F.mean(axis=0, keepdims=True)
        k = max(1, min(48, n - 1))
        u, s, _vt = np.linalg.svd(X, full_matrices=False)
        Z = u[:, :k] * s[:k]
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
        # Massstab: wie weit er sich in 1 s von selbst bewegt (ruhige Stuecke) -> 1.0 = "wie 1 s natuerliche Bewegung"
        lag = min(A_FPS, n - 1)
        ii = np.arange(n - lag)
        m = self.ok[ii] & self.ok[ii + lag]
        d1 = D[ii[m], ii[m] + lag] if m.any() else D[ii, ii + lag]
        self.scale = float(np.median(d1)) if len(d1) else 1.0
        self.D = Dc / max(self.scale, 1e-6)
        self.gap = REUSE_GAP
        self.reset()
        self.run_s = np.zeros(n, int)
        self.run_e = np.zeros(n, int)
        s0 = None
        for i in range(n):
            if self.ok[i]:
                s0 = i if s0 is None else s0
                self.run_s[i] = s0
            else:
                s0 = None
        e0 = None
        for i in range(n - 1, -1, -1):
            if self.ok[i]:
                e0 = i if e0 is None else e0
                self.run_e[i] = e0
            else:
                e0 = None

    def reset(self, gap=REUSE_GAP):
        """fuer einen neuen Versuch: nichts benutzt"""
        self.gap = gap
        self.used = np.zeros(self.n, np.float32)
        self.used_at = np.full(self.n, -1e9, np.float32)   # wann im Video ein Bild zuletzt gezeigt wurde (s)
        self.jumps = []

    def idx(self, t):
        return int(round((t - self.t0) * A_FPS))

    def time(self, i):
        return self.t0 + i / A_FPS

    def block(self, a, b):
        """Bilder von a bis b (Sekunden) kommen echt vor - nicht nochmal zeigen."""
        self.used[max(0, self.idx(a)):min(self.n, self.idx(b) + 1)] += 9

    def mark(self, i0, i1, pos):
        """Bilder i0..i1 werden im Video ab Sekunde pos gezeigt."""
        self.used[i0:i1 + 1] += 1
        self.used_at[i0:i1 + 1] = pos + (np.arange(i1 - i0 + 1) / A_FPS)

    def _best(self, dist, need, forward, near, pos=None):
        """Bestes Stueck fuer einen Sprung. dist = Abstand je Bild zum Ziel, need = fehlende Bilder.
        forward=False: Stueck endet bei e (Lauf davor), True: beginnt bei e (Lauf danach). -> (Kosten, e, take, d)"""
        n = self.n
        hx = XF_FRAMES // 4 + 1                           # Ueberblendung (in Analysebildern) braucht Bilder am Rand
        idx = np.arange(n)
        m = self.ok & (self.used < 2) & (np.abs(idx - near) >= int(1.5 * A_FPS))
        if forward:
            m &= (idx - hx >= 0) & np.roll(self.ok, hx)
        else:
            m &= (idx + hx < n) & np.roll(self.ok, -hx)
        cand = np.nonzero(m)[0]
        if not len(cand):
            return None
        cand = cand[np.argsort(dist[cand])][:400]           # die naechsten zuerst (reicht)
        best = None
        for e in cand:
            e = int(e)
            if best is not None and float(dist[e]) > best[0]:
                break                                       # weiter hinten wird es nur schlechter
            f = e
            if forward:
                lim = min(self.run_e[e], e + need)
                while f < lim and self.used[f + 1] < 2:
                    f += 1
                take = f - e
                seg = self.used[e:f + 1]
            else:
                lim = max(self.run_s[e], e - need)
                while f > lim and self.used[f - 1] < 2:
                    f -= 1
                take = e - f
                seg = self.used[f:e + 1]
            if take < MIN_SEG * A_FPS and take < need:
                continue
            if pos is not None:
                # wo dieses Stueck im Video laege - kam es dort in der Naehe schon vor?
                if forward:
                    span = self.used_at[e:e + take + 1]
                    t_mid = pos + take / (2 * A_FPS)
                else:
                    span = self.used_at[e - take:e + 1]
                    t_mid = pos - take / (2 * A_FPS)
                if len(span) and float(np.min(np.abs(span - t_mid))) < self.gap + take / (2 * A_FPS):
                    continue
            rest = need - take
            if 0 < rest < MIN_SEG * A_FPS and take - (MIN_SEG * A_FPS - rest) >= MIN_SEG * A_FPS:
                take -= int(MIN_SEG * A_FPS - rest)          # kein winziges Reststueck uebrig lassen
                seg = self.used[e:e + take + 1] if forward else self.used[e - take:e + 1]
            d = float(dist[e])
            c = d + 6.0 * float(seg.mean())
            if take < need and take < GOOD_SEG * A_FPS:
                c += 0.6 * (GOOD_SEG * A_FPS - take) / A_FPS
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
    r: Reaktion (path, einsatz, ende, pool, vorlauf, nach, weiter). -> {"parts": [(a, b)...], "jumps", "missing"}"""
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
                    "missing": real0 - (ein - t_on)}
        return {"parts": [(ein - t_on, min(real1, r.get("dur") or real1))], "jumps": [], "missing": 0.0}
    lo = max(0.0, min(min(a for a, b in pool), real0) - 0.5)
    hi = max(max(b for a, b in pool), nach) + 0.5
    if r.get("dur"):
        hi = min(hi, r["dur"])
    T = Textur(small_frames(ff, r["path"], lo, hi, cam_vf), lo, pool)
    best = None
    # erst mit allem Feinschliff; reicht das Material so nicht, ohne Verschieben und mit kuerzerem Abstand fuer
    # Wiederholungen (lieber ein Stueck nach 5 s nochmal als ein Loch)
    for use_flex, gap in ((True, REUSE_GAP), (False, REUSE_GAP), (False, 5.0), (False, 2.5)):
        T.reset(gap)
        res = _build(T, r, t_on, d, ein, vorlauf, nach, need_pre, need_post, use_flex)
        score = (round(res["missing"], 2), sum(res["jumps"]))
        if best is None or score < best[0]:
            best = (score, res)
        if res["missing"] <= 0.05:
            break
    return best[1]


def _build(T, r, t_on, d, ein, vorlauf, nach, need_pre, need_post, use_flex):
    real0 = max(vorlauf, ein - t_on)
    real1 = ein + (d - t_on)
    T.block(real0, min(real1, nach))
    pre, post, missing = [], [], 0.0
    if need_pre:
        x = T.idx(real0)
        need = int(round((t_on - (ein - real0)) * A_FPS))
        flex = max(0, min(int(FLEX * A_FPS), T.idx(ein - REAL_LEAD) - x)) if use_flex else 0
        entry, pre, left = T.before(x, need, flex, pos=t_on - (ein - real0))
        real0 = T.time(entry)
        missing += max(0, left) / A_FPS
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
    return {"parts": parts, "jumps": list(T.jumps), "missing": round(missing, 2)}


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


class _Reader:
    """Bilder eines Teils der Datei (bgr24, schon im Facecam-Ausschnitt), genau `nframes` Stueck."""

    def __init__(self, ff, path, start, nframes, vf, w, h, fps):
        self.size, self.w, self.h = w * h * 3, w, h
        s = max(0.0, start)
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
    Bewegungs-Ueberblendung. -> Anzahl Bilder"""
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
            for j in range(k):
                p.stdin.write(_blend(cv2, cur.read(), nxt.read(), (j + 0.5) / k, grid).tobytes())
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
