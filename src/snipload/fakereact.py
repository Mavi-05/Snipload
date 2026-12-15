"""Fake-Reaction fuer normale Clips: oben schaut DrDonut still zu, genau beim Hoehepunkt des Clips macht er das passende
Gesicht (staunen, lachen, Hand vor dem Mund, …). Unten laeuft der Clip mit seinem eigenen Ton.

- Das Video ist genau so lang wie der Clip: fertig, wenn der Clip fertig ist.
- Vorlauf, Reaktion und was direkt danach kommt sind echt (eine Aufnahme am Stueck). Davor wartet er und danach schaut er
  weiter - beides aus ruhigen Stuecken derselben Aufnahme, immer vorwaerts, mit weichen Uebergaengen an Stellen, an
  denen er fast genauso sitzt (zuschauen.py). Nichts laeuft rueckwaerts, nichts wiederholt sich sichtbar.
- Er reagiert DELAY Sekunden nach dem Hoehepunkt (so schnell reagiert man echt).
- Sein Ton ist aus (er sagt nichts); nur bei Reaktionen, in denen man nur ihn hoert ("ton": "voice"), kommt sein
  kurzer Ausruf (Oh, Lachen) leise dazu - nur der Ausruf, nicht was er danach sagt.

Reaktionen kommen aus der Facecam-Sammlung (facefind): Clips mit
  "fake": {"art": "staunen", "einsatz": 24.1, "ende": 26.2, "ton": "mute" | "voice",
           "ruhig": [[0.5, 6.9], [9.9, 23.8], ...],   ruhige Stuecke (er schaut still zu) - daraus wird gewartet
           "vorlauf": 13.7,                           ab hier laeuft es echt bis zur Reaktion (ruhig, am Stueck)
           "nach": 36.8}                              bis hier darf es nach der Reaktion echt weiterlaufen
(Sekunden im Clip). Liegt "nach" in einem ruhigen Stueck (oder faengt bis 1,5 s danach eins an, oder steht "weiter": true
dabei), kann er danach beliebig lange weiterschauen; sonst reicht die Reaktion nur bis "nach". In "ruhig" nur Stellen,
an denen er wirklich nur guckt (Mund still) - sonst sieht man ihn reden, ohne dass etwas zu hoeren ist. Zwischen "vorlauf" und "nach" darf die Aufnahme keinen
Schnitt haben (ausser genau beim Einsatz), die ruhigen Stuecke auch nicht. Alte Eintraege mit "ruhig": [a, b] gehen auch (ein Stueck, Vorlauf ab a)."""
import os
import random
import shutil
import subprocess
import tempfile

from . import finish, jumpscare, tools, zuschauen
from .util import NO_WINDOW, clean_env

W, H, CAM_H, MEME_H, FPS = jumpscare.W, jumpscare.H, jumpscare.CAM_H, jumpscare.MEME_H, jumpscare.FPS
DELAY = 0.30            # so lange nach dem Hoehepunkt faengt seine Reaktion an
VOICE_DB = -4.0         # sein Ausruf etwas leiser als der Clip
ARTEN = ("staunen", "lachen", "grinsen", "schock", "fassungslos", "cringe", "aww", "traurig", "nachdenklich")
# Was passt, wenn die gewuenschte Art fehlt
NAECHSTE = {"staunen": ["schock", "fassungslos"], "schock": ["staunen", "fassungslos"],
            "fassungslos": ["schock", "staunen"], "lachen": ["grinsen", "fassungslos"], "grinsen": ["lachen", "aww"],
            "cringe": ["fassungslos", "lachen"], "aww": ["grinsen", "staunen"], "traurig": ["aww"],
            "nachdenklich": ["staunen"]}


class FakeError(Exception):
    pass


def _f(v, d=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _ranges(v):
    """[[a, b], ...] oder [a, b] -> Liste (a, b)"""
    if not isinstance(v, (list, tuple)) or not v:
        return []
    if all(isinstance(x, (int, float)) for x in v) and len(v) == 2:
        v = [v]
    out = []
    for x in v:
        if isinstance(x, (list, tuple)) and len(x) == 2:
            a, b = _f(x[0]), _f(x[1])
            if a is not None and b is not None and b - a >= 0.3:
                out.append((max(0.0, a), b))
    return sorted(out)


def reactions(lib_items):
    """Reaktionen mit Vorlauf aus der Facecam-Sammlung."""
    out = []
    for it in lib_items or []:
        fk = it.get("fake")
        if not isinstance(fk, dict) or not it.get("path") or not os.path.isfile(it["path"]):
            continue
        ein, end = _f(fk.get("einsatz")), _f(fk.get("ende"))
        pool = _ranges(fk.get("ruhig"))
        if ein is None or end is None or not pool or end <= ein:
            continue
        pool = [(a, min(b, ein - 0.3) if a < ein < b + 0.3 else b) for a, b in pool]   # nicht in die Reaktion
        pool = [(a, b) for a, b in pool if b - a >= 0.3 and not (a < ein + 0.3 and b > ein - 0.3)]
        if not pool:
            continue
        before = [(a, b) for a, b in pool if b <= ein]
        vor = _f(fk.get("vorlauf"))
        if vor is None:
            vor = before[-1][0] if before and ein - before[-1][1] < 0.8 else max(0.0, ein - 1.0)
        vor = min(max(0.0, vor), ein - 0.3)
        for a, b in before:                         # liegt der Vorlauf in einem ruhigen Stueck, darf es dort frueher anfangen
            if a <= vor <= b + 0.05 and ein - b < 0.8:
                vor = min(vor, a)
        dur = _f(it.get("dur"), 0.0)
        w, h = int(it.get("w") or 0), int(it.get("h") or 0)
        if dur <= 0 or not w or not h:
            pr = finish.probe(it["path"])
            dur = dur if dur > 0 else _f(pr.get("duration"), 0.0)
            w, h = w or int(pr.get("w") or 0), h or int(pr.get("h") or 0)
        if not w or not h:
            continue
        end = min(end, dur or end)
        nach = _f(fk.get("nach"), end)
        nach = max(end, min(nach, dur or nach))
        # liegt "nach" in einem ruhigen Stueck, laeuft es dort echt weiter (bis zu dessen Ende)
        weiter = False
        for a, b in pool:
            if a > ein - 0.3 and a - 0.05 <= nach <= b:
                nach, weiter = max(nach, b), True
        # sonst: faengt kurz danach ein ruhiges Stueck an, dorthin weich ueberblenden (z. B. ueber einen Schnitt hinweg)
        weiter = weiter or any(a - 1.5 <= nach <= b + 0.05 for a, b in pool if a > ein - 0.3 and b > nach)
        weiter = weiter or bool(fk.get("weiter"))           # von Hand geprueft: der Uebergang danach sieht gut aus
        out.append({"id": it["id"], "path": it["path"], "name": it.get("name") or os.path.basename(it["path"]),
                    "thumb": it.get("thumb"), "w": w, "h": h, "dur": dur, "art": str(fk.get("art") or it.get("cat") or ""),
                    "einsatz": ein, "ende": end, "pool": pool, "vorlauf": vor, "nach": nach, "weiter": weiter,
                    "ruhe": round(sum(b - a for a, b in pool), 2),
                    "ton": "voice" if fk.get("ton") == "voice" else "mute", "stars": int(_f(it.get("stars"), 2) or 2)})
    return out


def length(r):
    """So lange dauert die Reaktion selbst (ab Einsatz)."""
    return r["ende"] - r["einsatz"]


def reicht(r):
    """So lange (ab Einsatz) kann es nach der Reaktion echt weitergehen - unendlich, wenn er danach weiterschauen kann."""
    return float("inf") if r.get("weiter") else r.get("nach", r["ende"]) - r["einsatz"]


def pick(reacts, art, used=(), seed=None, pick_id=None, need=0.0, wait=0.0):
    """Passende Reaktion: die gewaehlte, sonst eine der Art des Clips. need = so lange laeuft der Clip ab seinem
    Einsatz noch (so lange muss die Aufnahme reichen), wait = so lange wartet er vorher (so viel ruhiges Material
    braucht es).
    - Lieber eine verwandte Art (Schock statt Fassungslos), als dass die Aufnahme nicht reicht.
    - In einem Video nicht zweimal dieselbe, wenn es anders geht.
    - Reaktionen mit 1 Stern nur, wenn man sie selbst auswaehlt."""
    if not reacts:
        raise FakeError("keine Reaktion")
    if pick_id:
        r = next((x for x in reacts if x["id"] == pick_id), None)
        if r:
            return r
    rnd = random.Random(seed)
    good = [x for x in reacts if x["stars"] >= 2] or list(reacts)
    nah = [art] + [a for a in NAECHSTE.get(art, []) if a != art]
    weiter_weg = []
    for a in nah[1:]:
        weiter_weg += [b for b in NAECHSTE.get(a, []) if b not in nah and b not in weiter_weg]
    rest = [a for a in ARTEN if a not in nah and a not in weiter_weg]
    need = max(0.0, float(need or 0.0))
    wait = max(0.0, float(wait or 0.0))

    def fits(x):
        lead = x["einsatz"] - x.get("vorlauf", 0.0)
        frei = max(0.0, x.get("ruhe", 0.0) - lead)          # ruhiges Material ausser dem echten Vorlauf
        can_wait = lead >= wait - 0.05 or lead + 1.6 * frei >= wait
        return reicht(x) >= need - 0.05 and can_wait

    def best(pool, by_len=False):
        if by_len:
            top_len = max(reicht(x) for x in pool)
            pool = [x for x in pool if reicht(x) >= top_len - 0.05]
        key = max(x["stars"] for x in pool)
        return rnd.choice([x for x in pool if x["stars"] == key])

    def first(arts, cond):
        for a in arts:
            c = [x for x in good if x["art"] == a and cond(x)]
            if c:
                return c
        return None

    for arts, cond, by_len in ((nah, lambda x: x["id"] not in used and fits(x), False),
                               (nah, fits, False),
                               (weiter_weg, lambda x: x["id"] not in used and fits(x), False),
                               (nah, lambda x: x["id"] not in used, True),
                               (nah + weiter_weg + rest, fits, False),
                               (nah + weiter_weg + rest, lambda x: True, True)):
        c = first(arts, cond)
        if c:
            return best(c, by_len)
    return rnd.choice(good)


def _meme_filter(w, h, top_frac=None):
    """Clip unten randlos; top_frac = so viel der Bildhoehe oben weg (Text im Clip, den der Titel ersetzt)."""
    top_frac = jumpscare.MEME_TOP if top_frac is None else float(top_frac)
    sc = max(W / float(w), MEME_H / float(h))
    over = max(1.0, h * sc - MEME_H)
    top = min(1.0, max(0.0, (top_frac * h * sc) / over))
    return jumpscare._cover(w, h, W, MEME_H, top)


def plan(meme, r):
    """meme: {"path", "at" (Hoehepunkt), "dur"} -> Abschnitt fuer render(). Das Stueck ist so lang wie der Clip; nur
    wenn die Aufnahme nach der Reaktion vorher aufhoert (kein Weiterschauen moeglich), endet es dort."""
    at = max(0.3, float(meme["at"]))
    t_on = at + DELAY                          # hier faengt seine Reaktion an (Zeit im Short)
    mdur = _f(meme.get("dur"), 0.0) or (t_on + length(r))
    d = mdur
    if not r.get("weiter"):
        d = min(d, t_on + reicht(r))
    d = max(d, t_on + 0.6)                     # die Reaktion soll man wenigstens kurz sehen
    return {"meme": meme, "react": r, "d": round(d, 3), "t_on": round(t_on, 3)}


def render(segs, out_path, progress=None, cancelled=None, allow_hw=True):
    """Abschnitte hintereinander als ein 1080x1920-Video (60 fps, H.264, AAC 48 kHz)."""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise FakeError("ffmpeg fehlt")
    prog = progress or (lambda p, label=None: None)
    tmp = tempfile.mkdtemp(prefix="snipload_fake_")
    try:
        cams = {}
        n_seg = len(segs)
        for k, s in enumerate(segs):
            r = s["react"]
            prog(0.02 + 0.33 * k / n_seg, "Facecam")
            cam_vf = ",".join(jumpscare._cam_filter(r["w"], r["h"]))
            try:
                trk = zuschauen.plan_track(ff, r, s["t_on"], s["d"], cam_vf)
                s["parts"], s["jumps"], s["missing"] = trk["parts"], trk["jumps"], trk["missing"]
                cams[k] = os.path.join(tmp, f"s{k}_cam.mkv")
                zuschauen.write_track(ff, r["path"], trk["parts"], cams[k], cam_vf, W, CAM_H, FPS, jumpscare.INTER,
                                      cancelled)
            except zuschauen.TexturError as ex:
                if cancelled and cancelled():
                    raise FakeError("abgebrochen")
                raise FakeError(str(ex))
            if cancelled and cancelled():
                raise FakeError("abgebrochen")
        args, graph, outs, n_in = [], [], [], 0
        af = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
        for k, s in enumerate(segs):
            m, r, d = s["meme"], s["react"], s["d"]
            mp = finish.probe(m["path"])
            mw, mh = int(mp.get("w") or 1080), int(mp.get("h") or 1920)
            mdur = _f(mp.get("duration"), d) or d
            args += ["-t", f"{min(mdur, d + 0.2):.3f}", "-i", m["path"]]
            im = n_in
            n_in += 1
            args += ["-i", cams[k]]
            ic = n_in
            n_in += 1
            # Clip unten (nur falls er kuerzer ist als das Stueck: letztes Bild steht kurz)
            vf = _meme_filter(mw, mh, m.get("top")) + [f"fps={FPS}", "setsar=1", "format=yuv420p"]
            if mdur < d + 0.05:
                vf.append(f"tpad=stop_mode=clone:stop_duration={d - mdur + 0.3:.3f}")
            vf += [f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]
            graph.append(f"[{im}:v]" + ",".join(vf) + f"[mv{k}]")
            # Facecam oben (fertige Spur: Warten, Reaktion, Weiterschauen)
            graph.append(f"[{ic}:v]fps={FPS},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration=1,"
                         f"trim=duration={d:.3f},setpts=PTS-STARTPTS[cv{k}]")
            graph.append(f"[cv{k}][mv{k}]vstack=inputs=2,setsar=1,format=yuv420p[v{k}]")
            # Ton: der Clip durchgehend, sein Ausruf nur bei "voice" (nur der Ausruf, nicht was er danach sagt)
            if mp.get("audio"):
                graph.append(f"[{im}:a]{af},apad,atrim=duration={d:.3f},asetpts=PTS-STARTPTS[ma{k}]")
            else:
                graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f},{af}[ma{k}]")
            rp = finish.probe(r["path"])
            if r["ton"] == "voice" and rp.get("audio"):
                pre = 0.25                                  # kurz vor dem Einsatz (Einatmen, Anlaut)
                a0 = max(0.0, r["einsatz"] - pre)
                vlen = min(r["ende"] - a0 + 0.3, max(0.3, d - (s["t_on"] - (r["einsatz"] - a0))))
                args += ["-ss", f"{a0:.3f}", "-t", f"{vlen:.3f}", "-i", r["path"]]
                iv = n_in
                n_in += 1
                delay_ms = int(round(max(0.0, s["t_on"] - (r["einsatz"] - a0)) * 1000))
                graph.append(f"[{iv}:a]{af},asetpts=PTS-STARTPTS,volume={VOICE_DB}dB,afade=t=in:d=0.05,"
                             f"afade=t=out:st={max(0.0, vlen - 0.3):.3f}:d=0.3,adelay={delay_ms}|{delay_ms},apad,"
                             f"atrim=duration={d:.3f}[fa{k}]")
                graph.append(f"[ma{k}][fa{k}]amix=inputs=2:duration=first:normalize=0[a{k}]")
            else:
                graph.append(f"[ma{k}]anull[a{k}]")
            outs.append(f"[v{k}][a{k}]")
        graph.append("".join(outs) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
        total = sum(s["d"] for s in segs)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
        part = out_path + ".part.mp4"
        last_err = ""
        for hw in ([True, False] if allow_hw else [False]):
            name, venc = jumpscare._encoder(hw)
            cmd = [ff, "-hide_banner", "-v", "error", "-y", *args, "-filter_complex", ";".join(graph),
                   "-map", "[v]", "-map", "[a]", *venc, "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                   "-movflags", "+faststart", "-progress", "pipe:1", "-nostats", part]
            err_path = os.path.join(tmp, "ffmpeg_err.txt")
            with open(err_path, "wb") as err:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, stdin=subprocess.DEVNULL,
                                        creationflags=NO_WINDOW, env=clean_env())
                try:
                    for line in proc.stdout:
                        line = line.decode("utf-8", "replace").strip()
                        if line.startswith(("out_time_us=", "out_time_ms=")) and total:
                            try:
                                prog(0.05 + 0.93 * min(1.0, int(line.split("=", 1)[1]) / 1e6 / total))
                            except ValueError:
                                pass
                        if cancelled and cancelled():
                            proc.kill()
                            break
                    proc.wait()
                finally:
                    if proc.poll() is None:
                        proc.kill()
            if cancelled and cancelled():
                raise FakeError("abgebrochen")
            if proc.returncode == 0 and os.path.isfile(part) and os.path.getsize(part) > 1000:
                os.replace(part, out_path)
                prog(1.0)
                return {"file": out_path, "duration": round(total, 2), "encoder": name}
            try:
                with open(err_path, "rb") as f:
                    last_err = f.read().decode("utf-8", "replace").strip()[-600:]
            except OSError:
                pass
            if name == "libx264":
                break
        raise FakeError(last_err or "ffmpeg")
    finally:
        try:
            if os.path.isfile(out_path + ".part.mp4"):
                os.remove(out_path + ".part.mp4")
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)
