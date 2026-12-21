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
MUSIC_UNDER = 5.0     # Abstand VOR dem Ducken; das Ducken nimmt nochmal ~11 dB -> gemessen 15-17 dB unter der Stimme
                      # (grosse Story-Kanaele: etwa 12-16; mit 15.0 waren es real 25 dB, kaum hoerbar - 21.12.2026)
MUSIC_DUCK = "threshold=0.02:ratio=2.5:attack=15:release=450"    # waehrend gesprochen wird, noch etwas leiser
LEAD = 0.06           # Schnitt so viel vor dem ersten Wort der Zeile (wirkt im Takt)
SKIP = 0.25           # so viel vom Anfang jeder Aufnahme weglassen (Roblox braucht einen Moment)

# Untertitel wie bei den grossen Story-Shorts: ein Wort (kurze Woerter paarweise), weiss, fett, bei etwa drei Vierteln der
# Hoehe. Rand und Schatten satt schwarz (User 21.12.2026: "schwarzer machen wie His Story und der Roblox-Channel");
# gemessen bei Gneef: Rand rund 8 px bei 1080 Breite, dazu ein harter schwarzer Schatten nach unten
STYLE = dict(captions.DEFAULT_STYLE, preset="story", font="Montserrat ExtraBold", size=4.6, color="#ffffff",
             hl_mode="none", outline=9.0, outline_color="#000000", shadow=5.5, shadow_opacity=1.0, uppercase=False, pos=74.0,
             words=1, lines=1, anim="pop", word_pop=False)
PAIR_MAX = 11         # zwei kurze Woerter zusammen ("I was", "in my", "a giant"), wenn zusammen hoechstens so lang


WATERMARK = ""      # kein Wasserzeichen: "StoryBlox" im Bild hat ihn gestoert (20.12.2026). Name hier = klein, halb durchsichtig
MARK_SPOTS = ((0.20, 0.105), (0.79, 0.43), (0.23, 0.63))     # wandert alle paar Sekunden: schwer wegzuschneiden
MARK_EVERY = 11.0


def watermark_events(text, total):
    """ASS-Zeilen fuer das Wasserzeichen (Stil "Cap" der Untertitel, aber klein, ohne Rand, fast durchsichtig)."""
    text = (text or "").strip()
    if not text:
        return []
    ev, t, i = [], 0.0, 0
    while t < total:
        x, y = MARK_SPOTS[i % len(MARK_SPOTS)]
        b = min(total, t + MARK_EVERY)
        tags = (f"\\an5\\pos({int(W * x)},{int(H * y)})\\fs{int(H * 0.021)}\\bord0\\shad1.2\\blur0.6"
                f"\\1c&HFFFFFF&\\1a&HBE&\\4a&HD8&\\fad(500,500)")
        ev.append(f"Dialogue: 1,{captions._ass_time(t)},{captions._ass_time(b)},Cap,,0,0,0,,{{{tags}}}{captions._esc(text)}")
        t, i = b, i + 1
    return ev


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


def take_warp(folder, words, total):
    """Wurde die Aufnahme zu anderen Wortzeiten gedreht (Stimme seither schneller, Pausen gekuerzt, neu gesprochen),
    wird das Bild mitgezogen: jedes Wort bleibt auf seinem Bild. -> setpts-Ausdruck (Sekunden) oder None"""
    try:
        with open(os.path.join(folder, "clips", stories.TAKE_WORDS), encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        return None
    if not old or not words:
        return None
    if len(old) == len(words):
        pts = [(float(a["t0"]), float(b["t0"])) for a, b in zip(old, words)]
    else:                                               # anderer Text: wenigstens die Zeilenanfaenge halten
        o0, n0 = {}, {}
        for w in old:
            o0.setdefault(w.get("line"), float(w["t0"]))
        for w in words:
            n0.setdefault(w.get("line"), float(w["t0"]))
        pts = [(o0[k], n0[k]) for k in sorted(set(o0) & set(n0), key=lambda k: o0[k])]
    if not pts or max(abs(a - b) for a, b in pts) < 0.04:
        return None
    old_total = max(float(w["t1"]) for w in old) + TAIL
    pts = [(0.0, 0.0)] + [p for p in pts if p[0] > 0.05] + [(max(old_total, pts[-1][0] + 0.1), total)]
    # streng steigend halten und vereinfachen (Punkte, die auf der Geraden ihrer Nachbarn liegen, weglassen)
    mono = [pts[0]]
    for x, y in pts[1:]:
        if x > mono[-1][0] + 0.01:
            mono.append((x, max(y, mono[-1][1] + 0.002)))
    keep = [mono[0]]
    for i in range(1, len(mono) - 1):
        (x0, y0), (x1, y1), (x2, y2) = keep[-1], mono[i], mono[i + 1]
        if abs(y0 + (y2 - y0) * (x1 - x0) / (x2 - x0) - y1) > 0.02:
            keep.append(mono[i])
    keep.append(mono[-1])
    terms = []
    for (x0, y0), (x1, y1) in zip(keep, keep[1:]):
        terms.append(f"{(y1 - y0) / (x1 - x0):.4f}*clip(T-{x0:.3f},0,{x1 - x0:.3f})")
    return "+".join(terms)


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
    caps = bool(cfg.get("story_captions", True))       # Untertitel einbrennen? (aus: der Nutzer macht sie selbst)
    mark = watermark_events(cfg.get("story_watermark", WATERMARK), total)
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
    os.makedirs(stories.done_dir(cfg), exist_ok=True)
    out = os.path.join(stories.done_dir(cfg), stories._video_name(story))
    part = out + ".part.mp4"
    try:
        prog(0.03, _("Putting the story together …"))
        ass = os.path.join(tmp, "caps.ass")
        if caps or mark:
            with open(ass, "w", encoding="utf-8") as f:
                f.write(captions.build_ass(caption_words(words) if caps else [], STYLE, W, H)
                        + "\n".join(mark) + ("\n" if mark else ""))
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
            warp = take_warp(d, words, total)
            retime = f"setpts='({warp})/TB'," if warp else ""
            flt.append(f"[0:v]trim=start={sync:.3f},setpts=PTS-STARTPTS,{retime}fps={FPS},"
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
        music = os.path.join(d, stories.MUSIC_FILE)
        if not (cfg.get("story_music", True) and os.path.isfile(music)):
            music = None
        if music:
            # Musik in Endlosschleife (falls kuerzer als die Story), Lautheit gemessen -> fester Abstand zur Stimme
            cur = stories._lufs(ff, music, 0.0, min(total, 90.0))
            gain = max(-40.0, min(12.0, (stories.LEVEL_TARGET - MUSIC_UNDER) - (cur if cur is not None else -23.0)))
            args += ["-stream_loop", "-1", "-i", music]
        flt.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[cat]")
        flt.append(f"[cat]{captions.ffmpeg_filter(ass, captions.fonts_dir_for(STYLE, tmp))}[vout]" if caps or mark
                   else "[cat]null[vout]")
        if music:
            flt.append(f"[{n}:a]apad=pad_dur={TAIL:.2f},atrim=duration={total:.3f},aresample=48000,"
                       f"aformat=channel_layouts=stereo,asplit=2[vo][vk]")
            flt.append(f"[{n + 1}:a]atrim=duration={total:.3f},aresample=48000,aformat=channel_layouts=stereo,"
                       f"volume={gain:.2f}dB,afade=t=in:st=0:d=0.3,"
                       f"afade=t=out:st={max(0.0, total - 1.0):.3f}:d=1.0[mu]")
            flt.append(f"[mu][vk]sidechaincompress={MUSIC_DUCK}[mud]")
            # amix teilt durch die Zahl der Eingaenge -> danach wieder verdoppeln
            flt.append("[vo][mud]amix=inputs=2:duration=first:dropout_transition=100000,volume=2[bed]")
        else:
            flt.append(f"[{n}:a]apad=pad_dur={TAIL:.2f},atrim=duration={total:.3f},aresample=48000,"
                       f"aformat=channel_layouts=stereo[bed]")
        cues = stories.sound_cues(cfg, story, words) if cfg.get("story_sounds", True) else []
        cues = [c for c in cues if c[0] < total - 0.1][:40]
        if cues:
            base = n + (2 if music else 1)
            for i, (t, path, db) in enumerate(cues):
                args += ["-i", path]
                ms = int(round(t * 1000))
                flt.append(f"[{base + i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={db:.1f}dB,"
                           f"adelay={ms}|{ms}[s{i}]")
            k = len(cues) + 1
            flt.append("[bed]" + "".join(f"[s{i}]" for i in range(len(cues)))
                       + f"amix=inputs={k}:duration=first:dropout_transition=100000,volume={k},"
                       f"alimiter=limit=0.95:attack=3:release=60:level=disabled[aout]")
        else:
            flt.append("[bed]alimiter=limit=0.95:attack=3:release=60:level=disabled[aout]")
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
