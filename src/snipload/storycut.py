"""Roblox-Story fertig schneiden: die Roblox-Aufnahmen je Einstellung im Takt der Stimme, Hochformat 1080x1920,
Untertitel Wort fuer Wort (wie bei den grossen Story-Shorts), darunter die Stimme.

Einstellung k (stories.STORIES[..]["shots"][k]) beginnt an ihrer Zeile ("line", dazu "at": Anteil der Zeile) und
laeuft bis zur naechsten Einstellung. Die Aufnahme dazu liegt in clips/shot_<k+1>.mp4 (Roblox filmt quer; hier wird
ein 9:16-Streifen herausgeschnitten, "focus" 0..1 sagt wo, Standard Mitte).
"""
import json
import os
import re
import shutil
import subprocess
import tempfile

from . import captions, stories, tools
from .i18n import _
from .util import NO_WINDOW, clean_env

W, H, FPS = 1080, 1920, 30
TAIL = 0.6            # nach dem letzten Wort steht das Bild noch so lange
LEAD = 0.06           # Schnitt so viel vor dem ersten Wort der Zeile (wirkt im Takt)
SKIP = 0.25           # so viel vom Anfang jeder Aufnahme weglassen (Roblox braucht einen Moment)

# Untertitel wie bei den grossen Story-Shorts: ein Wort (kurze Woerter paarweise), weiss, fett, weicher Schatten,
# eher klein, bei etwa drei Vierteln der Hoehe
STYLE = dict(captions.DEFAULT_STYLE, preset="story", font="Montserrat ExtraBold", size=4.6, color="#ffffff",
             hl_mode="none", outline=7.0, outline_color="#000000", shadow=9.0, uppercase=False, pos=74.0,
             words=1, lines=1, anim="pop", word_pop=False)
PAIR_MAX = 8          # zwei kurze Woerter zusammen ("I was", "in my", "a giant"), wenn zusammen hoechstens so lang


def caption_words(words):
    """Woerter fuer die Untertitel: kurze Woerter mit dem naechsten zusammen (nie ueber ein Satzende)."""
    out, i = [], 0
    while i < len(words):
        w = dict(words[i])
        if i + 1 < len(words):
            n = words[i + 1]
            a, b = w["w"], n["w"]
            short = len(a.strip(".,!?\"'")) <= 3
            if (short and len(a) + 1 + len(b) <= PAIR_MAX and not re.search(r"[.!?…:]$", a)
                    and w.get("line") == n.get("line") and n["t0"] - w["t1"] < 0.25):
                out.append({"w": a + " " + b, "t0": w["t0"], "t1": n["t1"]})
                i += 2
                continue
        out.append({"w": w["w"], "t0": w["t0"], "t1": w["t1"]})
        i += 1
    return out


class CutError(Exception):
    pass


def take_path(folder):
    """Eine Aufnahme der ganzen Story aus Roblox (der Regisseur schneidet selbst) - clips/take.mp4"""
    for ext in (".mp4", ".mov", ".mkv"):
        p = os.path.join(folder, "clips", "take" + ext)
        if os.path.isfile(p):
            return p
    return None


def flash_end(path, ff=None, limit=12.0):
    """Ende des weissen Blitzes am Anfang der Aufnahme (dort beginnt die Story) in Sekunden, sonst None."""
    ff = ff or tools.find_tool("ffmpeg")
    if not ff:
        return None
    r = subprocess.run([ff, "-hide_banner", "-nostdin", "-t", f"{limit:.1f}", "-i", path, "-vf",
                        "scale=32:18,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                        "-an", "-f", "null", "-"], capture_output=True, text=True, creationflags=NO_WINDOW,
                       env=clean_env())
    t, frames = None, []
    for line in (r.stdout or "").splitlines():
        if "pts_time:" in line:
            try:
                t = float(line.split("pts_time:")[1].split()[0])
            except ValueError:
                t = None
        elif "YAVG=" in line and t is not None:
            try:
                frames.append((t, float(line.split("YAVG=")[1])))
            except ValueError:
                pass
    white = False
    for t, y in frames:
        if y >= 225:
            white = True
        elif white:
            return t
    return None


def take_sync(folder, take):
    """Startzeit der Story in der Aufnahme: aus clips/take.json ({"sync": s}), sonst ueber den Blitz."""
    meta = os.path.join(folder, "clips", "take.json")
    try:
        with open(meta, encoding="utf-8") as f:
            v = json.load(f).get("sync")
        if v is not None:
            return float(v)
    except (OSError, ValueError):
        pass
    return flash_end(take) or 0.0


def clip_path(folder, k):
    for ext in (".mp4", ".mov", ".mkv"):
        p = os.path.join(folder, "clips", f"shot_{k + 1:02d}{ext}")
        if os.path.isfile(p):
            return p
    return None


def _line_spans(words):
    """Zeile -> (Beginn erstes Wort, Ende letztes Wort)."""
    spans = {}
    for w in words:
        ln = w.get("line")
        if ln is None:
            continue
        a, b = spans.get(ln, (w["t0"], w["t1"]))
        spans[ln] = (min(a, w["t0"]), max(b, w["t1"]))
    return spans


def timeline(story, words, total):
    """-> [(k, t0, t1)] je Einstellung: wann sie im Video zu sehen ist."""
    spans = _line_spans(words)
    shots = story.get("shots") or []
    starts = []
    for k, s in enumerate(shots):
        ln = s.get("line", 0)
        a, b = spans.get(ln, (None, None))
        if a is None:                                   # Zeile ohne Woerter (sollte nicht vorkommen)
            starts.append(starts[-1] if starts else 0.0)
            continue
        t = a + float(s.get("at") or 0.0) * max(0.0, b - a)
        starts.append(0.0 if k == 0 else max(0.0, t - LEAD))
    out = []
    for k in range(len(shots)):
        t0 = starts[k]
        t1 = starts[k + 1] if k + 1 < len(shots) else total
        if t1 - t0 >= 0.2:
            out.append((k, t0, t1))
        elif out:                                       # zu kurz: die vorige Einstellung laeuft weiter
            out[-1] = (out[-1][0], out[-1][1], t1)
    return out


def _probe(path):
    """(Breite, Hoehe, Dauer) einer Aufnahme."""
    size = tools.probe_size(path) or (1920, 1080)
    return size[0], size[1], stories._duration(path)


def _load(cfg, sid):
    story = stories.get(sid)
    d = stories.story_dir(cfg, sid)
    voice = os.path.join(d, "voice.mp3")
    wpath = os.path.join(d, "words.json")
    if not (os.path.isfile(voice) and os.path.isfile(wpath)):
        raise CutError(_("Make the voice first."))
    with open(wpath, encoding="utf-8") as f:
        words = json.load(f)
    vdur = stories._duration(voice) or max((w["t1"] for w in words), default=0.0)
    total = vdur + TAIL
    return story, d, voice, words, total, timeline(story, words, total)


def missing(cfg, sid):
    """Nummern der Einstellungen, deren Roblox-Aufnahme noch fehlt (nur die, die im Video vorkommen)."""
    _s, d, _v, _w, _t, tl = _load(cfg, sid)
    if take_path(d):
        return []
    return [k + 1 for k, _a, _b in tl if not clip_path(d, k)]


def cut(cfg, sid, progress=None, cancelled=None, placeholders=False, allow_hw=None):
    """Fertiges Video in den Story-Ordner (Dateiname = Titel). -> Pfad"""
    try:
        stories.ensure_level(cfg, sid)             # aeltere Stimme: Lautstaerke der Figuren angleichen
    except stories.StoryError:
        pass
    story, d, voice, words, total, tl = _load(cfg, sid)
    prog = progress or (lambda p, l=None: None)
    caps = bool(cfg.get("story_captions", False))      # Untertitel einbrennen? (aus: der Nutzer macht sie selbst)
    take = take_path(d)
    gone = [] if take else [k + 1 for k, _a, _b in tl if not clip_path(d, k)]
    if gone and not placeholders:
        raise CutError(_("Roblox scenes missing: {list}").format(list=", ".join(str(m) for m in gone)))
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise CutError(_("ffmpeg is missing."))
    if allow_hw is None:
        allow_hw = tools.HW_ALLOWED
    tmp = tempfile.mkdtemp(prefix="snip_storycut_")
    out = os.path.join(d, stories._video_name(story))
    part = out + ".part.mp4"
    try:
        prog(0.03, _("Putting the story together …"))
        ass = os.path.join(tmp, "caps.ass")
        if caps:
            with open(ass, "w", encoding="utf-8") as f:
                f.write(captions.build_ass(caption_words(words), STYLE, W, H))
        args, flt = [], []
        shots = story.get("shots") or []
        if take:
            # eine Aufnahme: ab dem Blitz die ganze Laenge, Mitte als 9:16
            sync = take_sync(d, take)
            iw, ih, cdur = _probe(take)
            cw = min(iw, int(round(ih * 9 / 16 / 2)) * 2)
            x = int(round((iw - cw) / 4)) * 2
            pad = max(0.0, total - max(0.0, cdur - sync)) + 0.1
            args += ["-i", take]
            flt.append(f"[0:v]trim=start={sync:.3f},setpts=PTS-STARTPTS,fps={FPS},"
                       f"tpad=stop_mode=clone:stop_duration={pad:.3f},trim=duration={total:.3f},setpts=PTS-STARTPTS,"
                       f"crop={cw}:{ih}:{x}:0,scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p[v0]")
            tl = [(0, 0.0, total)]
        for n, (k, t0, t1) in enumerate([] if take else tl):
            dur = t1 - t0
            p = clip_path(d, k)
            if p:
                iw, ih, cdur = _probe(p)
                skip = SKIP if cdur > SKIP + 0.5 else 0.0
                args += ["-i", p]
                cw = min(iw, int(round(ih * 9 / 16 / 2)) * 2)
                fx = min(1.0, max(0.0, float(shots[k].get("focus", 0.5))))
                x = int(round((iw - cw) * fx / 2)) * 2
                pad = max(0.0, dur - max(0.0, cdur - skip)) + 0.1
                flt.append(f"[{n}:v]trim=start={skip:.3f},setpts=PTS-STARTPTS,fps={FPS},"
                           f"tpad=stop_mode=clone:stop_duration={pad:.3f},trim=duration={dur:.3f},setpts=PTS-STARTPTS,"
                           f"crop={cw}:{ih}:{x}:0,scale={W}:{H}:flags=lanczos,setsar=1,format=yuv420p[v{n}]")
            else:                                       # nur zum Testen: Platzhalter
                args += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", f"color=c=0x202634:s={W}x{H}:r={FPS}"]
                flt.append(f"[{n}:v]setsar=1,format=yuv420p[v{n}]")
        n = len(tl)
        args += ["-i", voice]
        flt.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cat]")
        flt.append(f"[cat]{captions.ffmpeg_filter(ass, captions.fonts_dir_for(STYLE, tmp))}[vout]" if caps
                   else "[cat]null[vout]")
        flt.append(f"[{n}:a]apad=pad_dur={TAIL:.2f},atrim=duration={total:.3f},aresample=48000[aout]")
        prog(0.06, _("Rendering the video …"))
        last_err = ""
        for hw in ([True, False] if allow_hw else [False]):
            name, venc = tools.video_encoder(hw)
            cmd = [ff, "-hide_banner", "-v", "error", "-y", *args, "-filter_complex", ";".join(flt),
                   "-map", "[vout]", "-map", "[aout]", *venc, "-r", str(FPS), "-c:a", "aac", "-b:a", "192k",
                   "-movflags", "+faststart", "-t", f"{total:.3f}", "-progress", "pipe:1", "-nostats", part]
            err_path = os.path.join(tmp, "ffmpeg_err.txt")
            with open(err_path, "wb") as err:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, stdin=subprocess.DEVNULL,
                                        creationflags=NO_WINDOW, env=clean_env())
                try:
                    for line in proc.stdout:
                        line = line.decode("utf-8", "replace").strip()
                        if line.startswith(("out_time_us=", "out_time_ms=")) and total:
                            try:
                                prog(0.06 + 0.92 * min(1.0, int(line.split("=", 1)[1]) / 1e6 / total),
                                     _("Rendering the video …"))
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
                raise CutError("abgebrochen")
            if proc.returncode == 0 and os.path.isfile(part) and os.path.getsize(part) > 1000:
                os.replace(part, out)
                prog(1.0, _("Video ready"))
                return out
            try:
                with open(err_path, "rb") as f:
                    last_err = f.read().decode("utf-8", "replace").strip()[-600:]
            except OSError:
                pass
            if name == "libx264":
                break
        raise CutError("ffmpeg: " + (last_err or "?"))
    finally:
        try:
            if os.path.isfile(part):
                os.remove(part)
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)
