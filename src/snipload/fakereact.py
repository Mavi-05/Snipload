"""Fake-Reaction fuer normale Clips: oben schaut DrDonut still zu, genau beim Hoehepunkt des Clips macht er das passende
Gesicht (staunen, lachen, Hand vor dem Mund, …). Unten laeuft der Clip mit seinem eigenen Ton.

- Warten und Reaktion stammen aus derselben Aufnahme (der Zuschau-Teil kurz vor seiner echten Reaktion) - nichts
  springt. Reicht der ruhige Teil nicht bis zum Hoehepunkt, wartet er darin (vor und zurueck mit wechselnden Laengen,
  wie bei den Jumpscares - faellt nicht auf).
- Er reagiert DELAY Sekunden nach dem Hoehepunkt (so schnell reagiert man echt).
- Sein Ton ist aus (er sagt nichts); nur bei Reaktionen, in denen man nur ihn hoert ("ton": "voice"), kommt sein
  kurzer Ausruf (Oh, Lachen) leise dazu.
- Ende: wenn seine Reaktion vorbei ist. Ist der Clip vorher zu Ende, bleibt sein letztes Bild kurz stehen.

Reaktionen kommen aus der Facecam-Sammlung (facefind): Clips mit
  "fake": {"art": "staunen", "ruhig": [0.0, 3.8], "einsatz": 4.1, "ende": 6.2, "ton": "mute" | "voice"}
(Sekunden im Clip): ruhiger Zuschau-Teil, Moment, in dem die Reaktion anfaengt, Ende."""
import os
import random
import shutil
import subprocess
import tempfile

from . import finish, jumpscare, tools
from .util import NO_WINDOW, clean_env

W, H, CAM_H, MEME_H, FPS = jumpscare.W, jumpscare.H, jumpscare.CAM_H, jumpscare.MEME_H, jumpscare.FPS
DELAY = 0.30            # so lange nach dem Hoehepunkt faengt seine Reaktion an
FREEZE_MAX = 2.5        # so lange darf das letzte Bild des Clips hoechstens stehen bleiben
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


def reactions(lib_items):
    """Reaktionen mit Vorlauf aus der Facecam-Sammlung."""
    out = []
    for it in lib_items or []:
        fk = it.get("fake")
        if not isinstance(fk, dict) or not it.get("path") or not os.path.isfile(it["path"]):
            continue
        ein, end = _f(fk.get("einsatz")), _f(fk.get("ende"))
        ruhig = fk.get("ruhig") if isinstance(fk.get("ruhig"), (list, tuple)) and len(fk.get("ruhig")) == 2 else None
        if ein is None or end is None or not ruhig or end <= ein:
            continue
        a, b = _f(ruhig[0], 0.0), _f(ruhig[1], ein)
        dur = _f(it.get("dur"), 0.0)
        w, h = int(it.get("w") or 0), int(it.get("h") or 0)
        if dur <= 0 or not w or not h:
            pr = finish.probe(it["path"])
            dur = dur if dur > 0 else _f(pr.get("duration"), 0.0)
            w, h = w or int(pr.get("w") or 0), h or int(pr.get("h") or 0)
        if not w or not h:
            continue
        out.append({"id": it["id"], "path": it["path"], "name": it.get("name") or os.path.basename(it["path"]),
                    "thumb": it.get("thumb"), "w": w, "h": h, "dur": dur, "art": str(fk.get("art") or it.get("cat") or ""),
                    "einsatz": ein, "ab": max(0.0, a), "calm_end": max(a + 0.3, min(b, ein)), "ende": min(end, dur or end),
                    "ton": "voice" if fk.get("ton") == "voice" else "mute", "stars": int(_f(it.get("stars"), 2) or 2)})
    return out


def pick(reacts, art, used=(), seed=None, pick_id=None):
    """Passende Reaktion: die gewaehlte, sonst die Art des Clips (nicht zweimal in einem Video, sonst zufaellig)."""
    if not reacts:
        raise FakeError("keine Reaktion")
    if pick_id:
        r = next((x for x in reacts if x["id"] == pick_id), None)
        if r:
            return r
    rnd = random.Random(seed)
    for a in [art] + NAECHSTE.get(art, []) + list(ARTEN):
        pool = [x for x in reacts if x["art"] == a]
        fresh = [x for x in pool if x["id"] not in used] or pool
        if fresh:
            best = max(x["stars"] for x in fresh)
            top = [x for x in fresh if x["stars"] >= best]
            return rnd.choice(top)
    return rnd.choice(reacts)


def _meme_filter(w, h, top_frac=None):
    """Clip unten randlos; top_frac = so viel der Bildhoehe oben weg (Text im Clip, den der Titel ersetzt)."""
    top_frac = jumpscare.MEME_TOP if top_frac is None else float(top_frac)
    sc = max(W / float(w), MEME_H / float(h))
    over = max(1.0, h * sc - MEME_H)
    top = min(1.0, max(0.0, (top_frac * h * sc) / over))
    return jumpscare._cover(w, h, W, MEME_H, top)


def plan(meme, r):
    """meme: {"path", "at" (Hoehepunkt), "dur"} -> Abschnitt fuer render()."""
    at = max(0.3, float(meme["at"]))
    t_on = at + DELAY                          # hier faengt seine Reaktion an (Zeit im Short)
    d = t_on + (r["ende"] - r["einsatz"])
    mdur = float(meme.get("dur") or d)
    if d > mdur + FREEZE_MAX:                  # Clip viel frueher zu Ende: Reaktion kuerzen
        d = max(t_on + 1.2, mdur + FREEZE_MAX)
    fs = r["einsatz"] - t_on                   # Zeit in der Facecam am Anfang des Shorts
    filler = max(0.0, r["ab"] - fs)
    return {"meme": meme, "react": r, "d": round(d, 3), "t_on": round(t_on, 3),
            "fc_from": round(max(fs, r["ab"]), 3), "filler": round(filler, 3)}


def render(segs, out_path, progress=None, cancelled=None, allow_hw=True):
    """Abschnitte hintereinander als ein 1080x1920-Video (60 fps, H.264, AAC 48 kHz)."""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise FakeError("ffmpeg fehlt")
    prog = progress or (lambda p, label=None: None)
    tmp = tempfile.mkdtemp(prefix="snipload_fake_")
    try:
        fill = {}
        for k, s in enumerate(segs):
            if s["filler"] > 0.02:
                prog(0.02, "Vorlauf")
                try:
                    fill[k] = jumpscare._filler(ff, s["react"], s["filler"], tmp, f"s{k}")
                except jumpscare.JumpscareError as ex:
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
            fc_len = r["ende"] - s["fc_from"] + 0.2
            args += ["-ss", f"{s['fc_from']:.3f}", "-t", f"{fc_len:.3f}", "-i", r["path"]]
            ic = n_in
            n_in += 1
            iff = None
            if k in fill:
                args += ["-i", fill[k]]
                iff = n_in
                n_in += 1
            # Clip unten (letztes Bild bleibt stehen, wenn er vor dem Ende der Reaktion aufhoert)
            vf = _meme_filter(mw, mh, m.get("top")) + [f"fps={FPS}", "setsar=1", "format=yuv420p"]
            if mdur < d + 0.05:
                vf.append(f"tpad=stop_mode=clone:stop_duration={d - mdur + 0.3:.3f}")
            vf += [f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]
            graph.append(f"[{im}:v]" + ",".join(vf) + f"[mv{k}]")
            # Facecam oben (mit Warten im ruhigen Teil, wenn noetig)
            cf = jumpscare._cam_filter(r["w"], r["h"]) + [f"fps={FPS}", "setsar=1", "format=yuv420p"]
            if iff is not None:
                graph.append(f"[{ic}:v]" + ",".join(cf) + f"[cc{k}]")
                graph.append(f"[{iff}:v]fps={FPS},setsar=1,format=yuv420p[cf{k}]")
                graph.append(f"[cf{k}][cc{k}]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=1,"
                             f"trim=duration={d:.3f},setpts=PTS-STARTPTS[cv{k}]")
            else:
                graph.append(f"[{ic}:v]" + ",".join(cf + ["tpad=stop_mode=clone:stop_duration=1",
                                                           f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]) + f"[cv{k}]")
            graph.append(f"[cv{k}][mv{k}]vstack=inputs=2,setsar=1,format=yuv420p[v{k}]")
            # Ton: der Clip durchgehend, sein Ausruf nur bei "voice"
            if mp.get("audio"):
                graph.append(f"[{im}:a]{af},apad,atrim=duration={d:.3f},asetpts=PTS-STARTPTS[ma{k}]")
            else:
                graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f},{af}[ma{k}]")
            rp = finish.probe(r["path"])
            if r["ton"] == "voice" and rp.get("audio"):
                pre = 0.25                                  # kurz vor dem Einsatz (Einatmen, Anlaut)
                a0 = max(0.0, r["einsatz"] - pre - s["fc_from"])
                # Der Facecam-Eingang beginnt bei fc_from, das liegt im Short bei "filler" -> Versatz filler + a0
                delay_ms = int(round((s["filler"] + a0) * 1000))
                graph.append(f"[{ic}:a]{af},atrim=start={a0:.3f},asetpts=PTS-STARTPTS,volume={VOICE_DB}dB,"
                             f"afade=t=in:d=0.05,adelay={delay_ms}|{delay_ms},apad,atrim=duration={d:.3f}[fa{k}]")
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
