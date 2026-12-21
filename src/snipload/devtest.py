"""Echte Probe aufs Exempel fuer den GitHub-Build (Snipload.exe --nettest ergebnis.txt).

Laeuft auf einem echten Windows mit Internet und prueft, was sich am Entwicklungsrechner nicht pruefen laesst:
Werkzeuge herunterladen, Twitch (Suche, Kanal, VOD, Chat), YouTube, Untertitel einbrennen, Chat rendern, KI-Untertitel.
Jede Zeile beginnt mit OK, FEHLER oder INFO. Der Test darf fehlschlagen, ohne den Build anzuhalten (z. B. wenn YouTube
die Adresse des Build-Rechners sperrt) - er dient zum Nachsehen.
"""
import os
import subprocess
import tempfile
import time
import traceback


# Testbild statt einer Facecam: ruhiger Hintergrund mit Bildrauschen und zwei Flaechen, die meist stillstehen und sich ab
# und zu bewegen (wie ein Kopf) - kein sich wiederholendes Muster (testsrc wiederholt sich: das waeren "Kopien")
FACECAM_TEST = ("color=c=0x406080:s=640x360:r=60:d={d}[bg];color=c=0xE0C090:s=90x90:r=60:d={d}[b1];"
                "color=c=0x202020:s=50x50:r=60:d={d}[b2];"
                "[bg][b1]overlay=x='260+80*tanh(8*(t-1.5))+50*tanh(6*(t-3.1))-70*tanh(7*(t-6.4))+40*tanh(9*(t-8.7))':"
                "y='140+45*tanh(7*(t-2.4))-60*tanh(6*(t-5.0))+35*tanh(8*(t-9.1))':eval=frame[v1];"
                "[v1][b2]overlay=x='120+25*tanh(5*(t-0.8))-30*tanh(7*(t-7.3))':y='60+20*tanh(6*(t-4.4))':eval=frame,"
                "noise=alls=14:allf=t[out0]")


# ... und eine ruhige Facecam fuer die Fake-Reaction: sitzt still (nur Bildrauschen), bei 4,6-5,9 s die "Reaktion"
FACECAM_SCHRECK = ("color=c=0x406080:s=640x360:r=60:d={d}[bg];color=c=0xE0C090:s=90x90:r=60:d={d}[b1];"
                   "color=c=0x202020:s=50x50:r=60:d={d}[b2];"
                   "[bg][b1]overlay=x='260+70*if(gte(t,{s}),min(1,(t-{s})/0.3),0)':"
                   "y='140-60*if(gte(t,{s}),min(1,(t-{s})/0.3),0)':eval=frame[v1];"
                   "[v1][b2]overlay=x=120:y=60,noise=alls=14:allf=t[out0]")
FACECAM_RUHIG = ("color=c=0x406080:s=640x360:r=60:d={d}[bg];color=c=0xE0C090:s=90x90:r=60:d={d}[b1];"
                 "color=c=0x202020:s=50x50:r=60:d={d}[b2];"
                 "[bg][b1]overlay=x='260+70*if(between(t,4.6,5.0),(t-4.6)/0.4,if(between(t,5.0,5.5),1,"
                 "if(between(t,5.5,5.9),(5.9-t)/0.4,0)))':y='140+40*if(between(t,4.6,5.0),(t-4.6)/0.4,"
                 "if(between(t,5.0,5.5),1,if(between(t,5.5,5.9),(5.9-t)/0.4,0)))':eval=frame[v1];"
                 "[v1][b2]overlay=x=120:y=60,noise=alls=14:allf=t[out0]")


def run(out_path):
    lines = []

    def log(s):
        lines.append(s)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    only = [x for x in os.environ.get("SNIPLOAD_DEVTEST_ONLY", "").split("|") if x]

    def step(name, fn):
        if only and name != "Werkzeuge laden" and not any(x in name for x in only):
            return None                                   # zum Ausprobieren einzelner Schritte (nicht im Build)
        t0 = time.time()
        try:
            res = fn()
            log(f"OK     {name}: {res} ({time.time() - t0:.1f} s)")
            return res
        except Exception as ex:  # noqa
            tb = traceback.format_exc().strip().splitlines()
            log(f"FEHLER {name}: {ex!r} | {' / '.join(tb[-3:])[:400]}")
            return None

    from . import captions, chat, finish, search, tools
    from .jobs import Job
    from .util import NO_WINDOW, clean_env

    work = tempfile.mkdtemp(prefix="snipload_test_")

    # ---------------------------------------------------------------- Werkzeuge
    def get_tools():
        failed = tools.install(["yt-dlp", "ffmpeg"])
        if failed:
            raise RuntimeError("nicht geladen: " + ", ".join(failed))
        return f"yt-dlp {tools.ytdlp_version()}, ffmpeg {str(tools.ffmpeg_version())[:30]}"
    step("Werkzeuge laden", get_tools)
    ffmpeg = tools.find_tool("ffmpeg")

    # ---------------------------------------------------------------- Twitch
    state = {}

    def tw_search():
        items = search.twitch_search("shroud")
        state["login"] = items[0]["handle"]
        return f"{len(items)} Kanaele, erster: {items[0]['title']} ({items[0].get('followers')} Follower, live={items[0]['live']})"
    step("Twitch-Suche", tw_search)

    def tw_channel():
        best = None
        for login in [state.get("login") or "shroud", "esl_csgo", "riotgames", "gronkh"]:
            res = search.twitch_channel(login, "archives")
            if res["items"]:
                best = res
                break
        if not best:
            raise RuntimeError("kein Kanal mit VODs gefunden")
        v = best["items"][0]
        state["vod"] = v["id"]
        state["vod_url"] = v["url"]
        state["owner"] = best["channel"]["id"]
        return f"{best['channel']['title']}: {len(best['items'])} VODs, erstes: {v['title'][:40]!r} {v['duration']} s, Tabs {best['tabs']}"
    step("Twitch-Kanal", tw_channel)

    def tw_clips():
        res = search.twitch_channel(state.get("owner") or "shroud", "clips_all")
        c = res["items"][0]
        state["clip_url"] = c["url"]
        return f"{len(res['items'])} Clips, erster: {c['title'][:40]!r} {c['duration']} s vod={c.get('vod')}"
    step("Twitch-Clips", tw_clips)

    def tw_meta():
        m = search.twitch_vod_meta(state["vod"])
        sb = m.get("storyboard") or {}
        return f"Storyboard {sb.get('cols')}x{sb.get('rows')} je {sb.get('interval')} s, {len(sb.get('sheets') or [])} Blaetter, {len(m['chapters'])} Kapitel, Besitzer {m.get('owner')}"
    step("Twitch-VOD-Infos", tw_meta)

    def tw_chat():
        msgs = chat.twitch_comments(state["vod"], 600, 900)
        state["msgs"] = msgs
        ex = msgs[0] if msgs else {}
        return f"{len(msgs)} Nachrichten in 5 min, Beispiel: {ex.get('user')}: {ex.get('parts')}"[:300]
    step("Twitch-Chat", tw_chat)

    def tw_extras():
        m = search.twitch_vod_meta(state["vod"])
        owner = m.get("owner") or {}
        em = chat.third_party_emotes(owner.get("id"))
        bd = chat.twitch_badges(owner.get("login") or "")
        state["badges"] = bd
        return f"{len(em)} Emotes (7TV/BTTV/FFZ), {len(bd)} Abzeichen"
    step("Twitch-Emotes und -Abzeichen", tw_extras)

    def tw_info():
        info = tools.fetch_info(state["vod_url"])
        fmts = [f for f in info.get("formats") or [] if f.get("vcodec") not in (None, "none")]
        return f"{info.get('title', '')[:40]!r} {info.get('duration')} s, {len(fmts)} Formate, Protokolle {sorted({f.get('protocol') for f in fmts})}"
    step("Twitch-VOD ueber yt-dlp", tw_info)

    def tw_clip_info():
        info = tools.fetch_info(state["clip_url"])
        from .backend import Backend
        fmts = info.get("formats") or []
        src = Backend._preview_src(info, progressive=True)
        frame = tools.pick_frame_format(info)
        return (f"{info.get('title', '')[:40]!r} {info.get('duration')} s, Formate "
                f"{[(f.get('format_id'), f.get('protocol'), f.get('vcodec'), f.get('acodec'), f.get('height')) for f in fmts][:4]}, "
                f"direkt abspielbar: {bool(src)}, Standbild-Format: {bool(frame)}")
    step("Twitch-Clip ueber yt-dlp", tw_clip_info)

    # ---------------------------------------------------------------- YouTube (kann am Build-Rechner gesperrt sein)
    def yt_search():
        items = search.youtube_search("minecraft speedrun", "videos")
        state["yt"] = items[0]["url"]
        return f"{len(items)} Videos, erstes: {items[0]['title'][:50]!r} von {items[0]['channel']}"
    step("YouTube-Suche", yt_search)

    def yt_channels():
        items = search.youtube_search("mrbeast", "channels")
        return f"{len(items)} Kanaele, erster: {items[0]['title']} ({items[0].get('followers')}), Bild: {bool(items[0].get('avatar'))}"
    step("YouTube-Kanalsuche", yt_channels)

    def yt_channel():
        res = search.youtube_channel("@MrBeast", "videos")
        ch = res["channel"]
        return f"{ch['title']}: {len(res['items'])} Videos, {ch.get('followers')} Abos, Bild {bool(ch.get('avatar'))}"
    step("YouTube-Kanal", yt_channel)

    def yt_info():
        info = tools.fetch_info(state.get("yt") or "https://www.youtube.com/watch?v=jNQXAC9IVRw")
        fmts = [f for f in info.get("formats") or [] if f.get("vcodec") not in (None, "none")]
        sb = [f for f in info.get("formats") or [] if str(f.get("format_id", "")).startswith("sb")]
        return (f"{info.get('title', '')[:40]!r} {info.get('duration')} s, {len(fmts)} Formate, {len(sb)} Storyboards, "
                f"Heatmap {len(info.get('heatmap') or [])}, Untertitel {len(captions.sources(info))}")
    step("YouTube-Video ueber yt-dlp", yt_info)

    # ---------------------------------------------------------------- TikTok (Memes-Seite: Vorschaubild und Download)
    def tt_info():
        info = tools.fetch_info("https://www.tiktok.com/@itsevantan/video/7507627007669210375")
        fmts = [f for f in info.get("formats") or [] if f.get("url") and tools.is_video_format(f)]
        state["tt"] = (info, fmts)
        return (f"{info.get('title', '')[:40]!r} {info.get('duration')} s, {len(fmts)} Formate "
                f"{[(f.get('format_id'), f.get('height'), f.get('vcodec')) for f in fmts][:3]}, Titelbild {bool(info.get('thumbnail'))}")
    step("TikTok-Video ueber yt-dlp", tt_info)

    def tt_cover():
        import io
        import urllib.request
        from PIL import Image
        info, _f = state["tt"]
        urls = [info.get("thumbnail")] + [x.get("url") for x in reversed(info.get("thumbnails") or []) if isinstance(x, dict)]
        errs = []
        for url in [u for u in urls if u]:
            try:
                req = urllib.request.Request(url, headers=dict(search.UA, Referer="https://www.tiktok.com/"))
                with urllib.request.urlopen(req, timeout=15) as r:
                    data = r.read(8_000_000)
                im = Image.open(io.BytesIO(data))
                im.seek(0)
                return f"Titelbild {im.size} {im.format} ({len(data)} Bytes) von {len(urls)} Quellen"
            except Exception as ex:  # noqa
                errs.append(repr(ex)[:80])
        raise RuntimeError("; ".join(errs) or "kein Titelbild")
    step("TikTok-Titelbild (Vorschau der Memes)", tt_cover)

    def tt_scream():
        out = os.path.join(work, "schrei")
        r = subprocess.run(tools.ytdlp_cmd() + tools.cookie_args() + [
            "--no-playlist", "--download-sections", "*5.9-8.9", "--force-keyframes-at-cuts", "-f", "ba/b", "-x",
            "--audio-format", "mp3", "--ffmpeg-location", ffmpeg, "-o", out + ".%(ext)s",
            "https://www.tiktok.com/@itsevantan/video/7507627007669210375"],
            capture_output=True, timeout=180, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0 or not os.path.isfile(out + ".mp3"):
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        return f"{os.path.getsize(out + '.mp3')} Bytes"
    step("TikTok-Abschnitt als MP3 (nur der Schrei)", tt_scream)

    def tt_download():
        out = os.path.join(work, "tiktok.mp4")
        r = subprocess.run(tools.ytdlp_cmd() + tools.cookie_args() + ["-f", "bv*+ba/b", "--no-playlist", "-o", out,
                           "https://www.tiktok.com/@itsevantan/video/7507627007669210375"],
                           capture_output=True, timeout=180, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0 or not os.path.isfile(out):
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        return f"{os.path.getsize(out)} Bytes"
    step("TikTok-Video laden", tt_download)

    # ---------------------------------------------------------------- Rendern (Windows-Pfade, Schriften, Chat)
    src = os.path.join(work, "quelle.mp4")

    def make_src():
        r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=4",
                            "-f", "lavfi", "-i", "sine=f=440:d=4", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", src], capture_output=True, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        return f"{os.path.getsize(src)} Bytes"
    step("Testvideo erzeugen", make_src)

    def render():
        words = [{"w": w, "t0": 0.2 + i * 0.4, "t1": 0.6 + i * 0.4} for i, w in enumerate("this is a caption test for snipload".split())]
        style = dict(captions.PRESETS["beast"])
        job = Job("x", {"duration": 4}, 0, 4, "video", "best", "mp3", "crop916", True, work, "ergebnis",
                  spec={"captions": {"words": words, "style": style, "burn": True}, "speed": 1.25, "fade_in": 0.3})
        info = finish.probe(src)
        lay, W, H = finish.layout_filter(job, info["w"], info["h"])
        ass = os.path.join(work, "cap test.ass")          # Leerzeichen im Pfad: so wie bei echten Dateinamen
        with open(ass, "w", encoding="utf-8") as f:
            f.write(captions.build_ass(words, style, W, H, speed=1.25))
        fonts = captions.fonts_dir_for(style, work)
        msgs = state.get("msgs") or [{"t": 0.5, "user": "mavi", "color": "#ff7a7a", "parts": [{"t": "hello chat"}], "badges": []}]
        t0 = msgs[0]["t"]
        chat_mov = os.path.join(work, "chat.mov")
        chat.render(msgs, chat_mov, 4, dict(chat.DEFAULT_STYLE), fmt="png", start=t0, badge_urls=state.get("badges"), ffmpeg=ffmpeg)
        name, enc = tools.video_encoder(allow_hw=True)
        dst = os.path.join(work, "ergebnis.mp4")
        cmd, dur = finish.build(job, ffmpeg, src, dst, info, enc, ass, fonts, chat_mov, (40, 1100, 440, 700))
        r = subprocess.run(cmd, capture_output=True, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0 or not os.path.exists(dst):
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-500:])
        p = finish.probe(dst)
        alpha = os.path.join(work, "chat alpha.mov")
        chat.render(msgs, alpha, 4, dict(chat.DEFAULT_STYLE, width=840, height=1440, font_size=44), fmt="mov", start=t0,
                    badge_urls=state.get("badges"), ffmpeg=ffmpeg)
        return f"{p['w']}x{p['h']} {p['duration']:.2f} s mit {name}, Chat-Datei {os.path.getsize(alpha) // 1024} KB"
    step("9:16 mit Untertiteln und Chat rendern", render)

    # ---------------------------------------------------------------- Fertiges Jumpscare-Video (Memes-Seite)
    def jumpscare_render():
        from . import jumpscare
        meme = os.path.join(work, "tiktok.mp4")
        if not os.path.isfile(meme):
            raise RuntimeError("TikTok fehlt")
        mo = jumpscare.moment(meme, 6.3)
        # Reaktionen zum Testen: ruhige "Facecam" (steht still, zuckt beim Schrei), Schrei bei 14,9 s bzw. 3,0 s
        reacts = []
        for k, (dur, scream) in enumerate([(16.4, 14.9), (4.6, 3.0)]):
            p = os.path.join(work, f"reaktion {k}.mp4")
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                                FACECAM_SCHRECK.format(d=dur, s=scream), "-f", "lavfi", "-i",
                                f"sine=f=330:d={dur},volume='if(gte(t,{scream}),1,0.05)':eval=frame",
                                "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", p],
                               capture_output=True, creationflags=NO_WINDOW, env=clean_env())
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
            it = {"id": f"r{k}", "path": p, "name": f"R{k}", "dur": dur, "w": 640, "h": 360, "stars": 3}
            ab = 10.0 if k == 0 else 0.0                      # die erste muss warten (ruhiges Stueck, einmal hin und zurueck)
            reacts.append(jumpscare._reaction(it, {"schrei": scream, "ton_ab": scream - 0.05, "ab": ab,
                                                   "ende": dur - 0.05, "ruhig": [ab, scream - 0.5]}))
        reacts[1]["clown_ton"] = True                     # die zweite "hoert man den Clown" - nicht unter Spinnen
        segs, _n = jumpscare.plan([{"path": meme, "cut": mo["cut"], "clown": True},
                                   {"path": meme, "cut": mo["cut"], "clown": False}], reacts)
        if segs[1]["react"]["id"] != "r0":
            raise RuntimeError("Reaktion mit Clown-Ton unter einem Meme ohne Clown")
        if max(s["filler"] for s in segs) < 0.5:
            raise RuntimeError("Test ohne Warten - pruefe die Zeiten")
        out = os.path.join(work, "jumpscare fertig.mp4")
        res = jumpscare.render(segs, out)
        p = finish.probe(out)
        if (p["w"], p["h"]) != (1080, 1920) or abs((p["duration"] or 0) - res["duration"]) > 0.25:
            raise RuntimeError(f"falsches Ergebnis: {p}")
        # Vorgabe 19.12.2026: nie eine Dauerschleife - hoechstens ein-, zweimal, kein schnelles Hin und Her
        from . import zuschauen
        for s in segs:
            if s.get("cam_plan") and zuschauen.zu_oft(s["cam_plan"]["parts"]):
                raise RuntimeError(f"Facecam loopt: {zuschauen.schleife(s['cam_plan']['parts'])}")
        if zuschauen._pp_runs(5.0, 16.0, lambda u: 1.0, __import__("random").Random(1)) is not None:
            raise RuntimeError("mehr als zwei Schleifen erlaubt")
        if not zuschauen.zu_oft([(0, 1.0), (1.0, 0), (0, 1.0), (1.0, 0)]) or zuschauen.zu_oft([(0, 5), (5, 0), (0, 4)]):
            raise RuntimeError("Schleifen-Pruefung")
        # ein viel zu langes Meme: es faengt spaeter an, statt dass die Facecam dauernd loopt
        lang, _n = jumpscare.plan([{"path": meme, "cut": mo["cut"] + 20.0, "clown": True}], reacts)
        l2 = jumpscare._seg(lang[0]["meme"], reacts[0], lang[0]["need"])
        try:
            jumpscare._cam_track(ffmpeg, l2, work, "lang")
            raise RuntimeError("langes Warten wurde nicht abgelehnt")
        except jumpscare.Dauerschleife:
            pass
        return (f"Jumpscare bei {mo['cut']} s ({mo['how']}), {p['w']}x{p['h']} {p['duration']:.2f} s mit "
                f"{res['encoder']}, Warten {max(s['filler'] for s in segs):.1f} s")
    step("Fertiges Jumpscare-Video schneiden", jumpscare_render)

    def eigen_clown():
        # Eigener Clown mit Testbildern (die echten Bausteine liegen nur beim Nutzer): Szene 1280x720 -> 1080x1920,
        # 11 Clown-Bilder mit Alpha, Nachbild und Ton - prueft cv2/numpy und die ffmpeg-Rohrleitungen in der exe
        import json as _json
        import cv2
        import numpy as np
        from . import eigenclown
        d = os.path.join(work, "clown")
        os.makedirs(d, exist_ok=True)
        frames = []
        for k in range(11):
            h = 140 + k * 150
            w = int(h * 0.7)
            im = np.zeros((h, w, 4), np.uint8)
            cv2.ellipse(im, (w // 2, h // 2), (w // 2 - 2, h // 2 - 2), 0, 0, 360, (40, 60, 230, 255), -1)
            cv2.circle(im, (w // 3, h // 3), max(3, h // 20), (60, 60, 255, 255), -1)
            fn = f"c{k:02d}.png"
            cv2.imwrite(os.path.join(d, fn), im)
            x, y = 540 - w // 2, 1700 - h
            frames.append({"file": fn, "x": x, "y": y, "anchor": [540.0, 1700.0], "h": float(h)})
        for args, name in ((["-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=2", "-c:v", "libx264", "-preset", "veryfast",
                             "-pix_fmt", "yuv420p"], "nachbild.mp4"),
                           (["-f", "lavfi", "-i", "sine=f=440:d=2.5", "-ac", "2", "-ar", "48000"], "ton.wav"),
                           (["-f", "lavfi", "-i", "testsrc2=s=1280x720:r=25:d=5", "-f", "lavfi", "-i", "sine=f=220:d=5",
                             "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest"],
                            "szene.mp4")):
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y"] + args + [os.path.join(d, name)],
                               capture_output=True, creationflags=NO_WINDOW, env=clean_env())
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        with open(os.path.join(d, "clown.json"), "w", encoding="utf-8") as f:
            _json.dump({"fps": 30, "frames": frames, "after": "nachbild.mp4", "audio": "ton.wav", "audio_lead": 0.45,
                        "scream_lead": 0.40}, f)
        old = eigenclown.folder
        eigenclown.folder = lambda: d
        try:
            scene = eigenclown.clean_scene({"t_start": 1.0, "t_end": 3.5, "anchor": [400, 900], "s0": 0.8, "g_far": 0.6,
                                            "g_near": 0.9, "sat_far": 0.8, "halten": True})
            out = os.path.join(work, "eigener clown.mp4")
            res = eigenclown.build(os.path.join(d, "szene.mp4"), scene, out)
            # ohne Evan: das Gesicht bleibt stehen und rueckt naeher
            out2 = os.path.join(work, "eigener clown ohne evan.mp4")
            eigenclown.build(os.path.join(d, "szene.mp4"), dict(scene, ohne_evan=True), out2)
        finally:
            eigenclown.folder = old
        p = finish.probe(out)
        want = (round(2.5 * 30) + 1 + 11 + 60) / 30
        if (p["w"], p["h"]) != (1080, 1920) or abs((p["duration"] or 0) - want) > 0.2 or not p.get("audio"):
            raise RuntimeError(f"falsches Ergebnis: {p} (erwartet {want:.2f} s)")
        p2 = finish.probe(out2)
        want2 = (round(2.5 * 30) + 1 + 11 + round(eigenclown.HALTEN_SEK * 30)) / 30
        if abs((p2["duration"] or 0) - want2) > 0.2 or not p2.get("audio"):
            raise RuntimeError(f"ohne Evan falsch: {p2} (erwartet {want2:.2f} s)")
        return (f"{p['w']}x{p['h']} {p['duration']:.2f} s, Evan bei {res['cut']} s, Clown ab {res['clown_at']} s; "
                f"ohne Evan {p2['duration']:.2f} s")
    step("Eigenen Clown einbauen (Testbilder)", eigen_clown)

    def jumpscare_variants():
        # zwei Clown-Videos, die nicht mit dem Evan-Bild enden (Gaho-Collab, anderer Clown) - im Browser bildgenau gemessen;
        # die geladene Datei liegt bei TikTok manchmal ~0,15 s frueher als der Web-Player, daher 0,2 s Spielraum
        from . import jumpscare
        out = []
        for vid, at, want in (("7626371837861301525", 4.0, 4.317), ("7544325927728139528", 11.8, 12.333)):
            p = os.path.join(work, f"clown_{vid}.mp4")
            r = subprocess.run(tools.ytdlp_cmd() + tools.cookie_args() + ["-f", "bv*+ba/b", "--no-playlist", "-o", p,
                               f"https://www.tiktok.com/@itsevantan/video/{vid}"],
                               capture_output=True, timeout=180, creationflags=NO_WINDOW, env=clean_env())
            if r.returncode != 0 or not os.path.isfile(p):
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
            mo = jumpscare.moment(p, at)
            out.append(f"{vid[-4:]}: {mo['cut']} s ({mo['how']})")
            if abs(mo["cut"] - want) > 0.2:
                raise RuntimeError("falsche Stelle: " + ", ".join(out))
        return ", ".join(out)
    step("Jumpscare in Clown-Videos mit anderem Ende finden", jumpscare_variants)

    def jumpscare_others():
        # "Andere Jumpscares" (Kobra, Serbian dancing lady, Zug), ein frueher Clown aus dem April 2025 (Clown klein in
        # der Tuer) und eine Spinne, die TikTok als "sensibler Inhalt" markiert (laedt sie yt-dlp trotzdem?) - Schnitt
        # im Browser gemessen, gleicher Spielraum wie oben plus ein Bild
        from . import jumpscare
        out, bad = [], []
        for vid, at, want in (("7500195510695824647", 4.5, 4.70), ("7551767486107028754", 5.3, 5.54),
                              ("7504254789442702600", 13.2, 13.44), ("7492391214902234375", 21.6, 21.78),
                              ("7396639186305977617", 13.15, 13.35)):
            p = os.path.join(work, f"andere_{vid}.mp4")
            r = subprocess.run(tools.ytdlp_cmd() + tools.cookie_args() + ["-f", "bv*+ba/b", "--no-playlist", "-o", p,
                               f"https://www.tiktok.com/@itsevantan/video/{vid}"],
                               capture_output=True, timeout=180, creationflags=NO_WINDOW, env=clean_env())
            if r.returncode != 0 or not os.path.isfile(p):
                out.append(f"{vid[-4:]}: Download fehlgeschlagen ({r.stderr.decode('utf-8', 'replace').strip()[-160:]})")
                bad.append(vid)
                continue
            mo = jumpscare.moment(p, at)
            out.append(f"{vid[-4:]}: {mo['cut']} s ({mo['how']}, erwartet {want})")
            if abs(mo["cut"] - want) > 0.25:
                bad.append(vid)
        if bad:
            raise RuntimeError("; ".join(out))
        return "; ".join(out)
    step("Jumpscare in anderen Monster-Videos finden", jumpscare_others)

    # ---------------------------------------------------------------- KI-Untertitel (whisper.cpp)
    def whisper():
        captions.install_whisper()
        captions.install_model("fast")
        wav = os.path.join(work, "sprache.wav")
        ps = ("Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
              f"$s.SetOutputToWaveFile('{wav}'); $s.Speak('Hello everyone, this is a test of the caption feature in Snipload.'); $s.Dispose()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, creationflags=NO_WINDOW, timeout=120)
        if not os.path.exists(wav):
            raise RuntimeError("keine Sprachausgabe auf diesem Rechner")
        wav16 = os.path.join(work, "sprache16.wav")
        captions.extract_audio(wav, wav16, ffmpeg)
        res = captions.transcribe(wav16, "fast", "en", False)
        text = " ".join(w["w"] for w in res["words"])
        if "test" not in text.lower():
            raise RuntimeError(f"unerwarteter Text: {text!r}")
        return f"{len(res['words'])} Woerter: {text!r}, erste Zeiten {[(w['t0'], w['t1']) for w in res['words'][:3]]}"
    step("KI-Untertitel", whisper)

    def autoclip():
        """Auto-Clips auf Windows: kuenstlicher Stream (Meme mittig auf Schwarz, Facecam oben rechts), zwei Teile,
        Meme-Erkennung, Untertitel, Filtergraph mit dem echten ffmpeg/Encoder."""
        from . import autoclips
        stream = os.path.join(work, "stream test.mp4")
        r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                            "-f", "lavfi", "-i", "color=c=black:s=1920x1080:r=60:d=6",
                            "-f", "lavfi", "-i", "testsrc2=s=600x1000:r=60:d=6",
                            "-f", "lavfi", "-i", "smptebars=s=426x240:r=60:d=6",
                            "-f", "lavfi", "-i", "sine=f=330:d=6",
                            "-filter_complex", "[0][1]overlay=660:40[a];[a][2]overlay=1494:0,format=yuv420p[v]",
                            "-map", "[v]", "-map", "3:a", "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", stream],
                           capture_output=True, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        info = finish.probe(stream)
        frames = autoclips.grab_frames(ffmpeg, stream, info["duration"], 6)
        cam = (1494 / 1920, 0.0, 426 / 1920, 240 / 1080)
        rect, mode = autoclips.content_rect([im for _t, im in frames], cam)
        plan = autoclips.content_plan(rect, info["w"], info["h"], 1080, 1312)
        cc = autoclips.cam_crop(cam, info["w"], info["h"], 1080, 608)
        words = [{"w": w, "t0": 0.3 + i * 0.5, "t1": 0.7 + i * 0.5} for i, w in enumerate("no way this is crazy".split())]
        style = dict(autoclips.CAPTION_STYLE, pos=45)
        ass = os.path.join(work, "auto cap.ass")
        with open(ass, "w", encoding="utf-8") as f:
            f.write(captions.build_ass(words, style, 1080, 1920))
        fonts = captions.fonts_dir_for(style, work)
        parts = [{"main": k, "cam": {"crop": cc, "sharpen": True}, "content": dict(plan), "audio": True,
                  "duration": info["duration"]} for k in range(2)]
        graph, v, a = autoclips.build_graph(parts, 608, 60, ass, fonts)
        name, enc = tools.video_encoder(allow_hw=True)
        dst = os.path.join(work, "auto clip.mp4")
        r = subprocess.run([ffmpeg, "-hide_banner", "-y", "-i", stream, "-i", stream, "-filter_complex", graph, "-map", f"[{v}]",
                            "-map", f"[{a}]", *enc, "-c:a", "aac", "-b:a", "256k", dst],
                           capture_output=True, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0 or not os.path.exists(dst):
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-500:])
        p = finish.probe(dst)
        if (p["w"], p["h"]) != (1080, 1920):
            raise RuntimeError(f"falsche Groesse {p['w']}x{p['h']}")
        return (f"{p['w']}x{p['h']} {p['fps']:.0f} fps {p['duration']:.1f} s mit {name}; Meme {mode} "
                f"{tuple(round(x, 3) for x in rect)}, Flaeche {plan['size']} unscharf={plan['bg']}")
    step("Auto-Clip rendern (2 Teile, Untertitel)", autoclip)

    def esrgan():
        from . import upscale
        upscale.install_esrgan()
        exe = upscale.esrgan_exe()
        models = [f for f in os.listdir(os.path.join(os.path.dirname(exe), "models"))] if exe else []
        return f"{os.path.basename(exe)}, {len(models)} Modelldateien, Topaz: {upscale.topaz_ffmpeg()}"
    step("KI-Hochskalierer laden", esrgan)

    def editors_found():
        from . import editors
        return [e["name"] for e in editors.detect([])]
    step("Schnittprogramme", editors_found)

    def ae_fertig():
        # Titel in seinem Stil + Auftrag an After Effects (hier ohne After Effects: Start nur vorgetaeuscht)
        from . import aefertig
        v = aefertig.vorschlaege(["Vogelspinne am Pool"], False, ["bro im not scared of spiders..."])
        if v[0].lower() == "bro im not scared of spiders..." or "bro im not scared of spiders..." not in v:
            raise RuntimeError("Titel: " + ", ".join(v[:4]))
        if aefertig.vorschlaege(["Kobra-Statue"], False)[0] != "bro im not scared of snakes...":
            raise RuntimeError("Tier nicht erkannt")
        if aefertig.dateiname("Does that make sense?") != "Does that make sense":
            raise RuntimeError("Dateiname: " + aefertig.dateiname("Does that make sense?"))
        vid = os.path.join(work, "ae_test.mp4")
        with open(vid, "wb") as f:
            f.write(b"x")
        exe = os.path.join(work, "AfterFX.exe")
        with open(exe, "wb") as f:
            f.write(b"x")
        seen = []
        job = aefertig.auftrag(vid, "Bro had \"no\" clue...", exe, start=lambda e, a: seen.append(a))
        src = open(job["skript"], encoding="utf-8").read()
        if job["weg"] != "afterfx" or not seen or seen[0][0] != "-r" or "//CLAUDE_END" not in src or "renderAsync" not in src:
            raise RuntimeError(f"Auftrag: {job}")
        if aefertig.ergebnis(job) is not None:
            raise RuntimeError("Ergebnis ohne Datei")
        with open(job["ergebnis"], "w", encoding="utf-8") as f:
            f.write("LAEUFT\nfile=C:/x/Bro had no clue.mp4")
        r1 = aefertig.ergebnis(job)
        with open(job["ergebnis"], "w", encoding="utf-8") as f:
            f.write("OK\nfile=C:/x/Bro had no clue.mp4\nsize=10")
        r2 = aefertig.ergebnis(job)
        if not (r1 and r1["laeuft"] and not r1["ok"]) or not (r2 and r2["ok"] and r2["file"].endswith("clue.mp4")):
            raise RuntimeError(f"Ergebnis: {r1} / {r2}")
        for p in (job["skript"], job["ergebnis"]):
            os.remove(p)
        # ohne Titel (Meme hat oben eigenen Text): nur das Watermark, Datei heisst wie das Meme
        job2 = aefertig.auftrag(vid, None, exe, start=lambda e, a: seen.append(a), name="Hitting every sports ball")
        src2 = open(job2["skript"], encoding="utf-8").read()
        if '"ohne_titel": true' not in src2 or '"name": "Hitting every sports ball"' not in src2 or "titel.enabled = false" not in src2:
            raise RuntimeError("Auftrag ohne Titel")
        os.remove(job2["skript"])
        # Titel im schwarzen Balken: grosse Schrift, Balken eng drumherum; lange Titel zweizeilig; passt in einen
        # vorhandenen Balken (anderer Titel nach dem Schneiden)
        from . import titelmass
        l1 = titelmass.layout("This one still hurts...")
        l2 = titelmass.layout("When your friends don't play anymore...")
        l3 = titelmass.layout("When your friends don't play anymore...", band_h=l1["band_h"])
        if len(l1["zeilen"]) != 1 or not (88 <= l1["groesse"] <= 100) or not (100 <= l1["band_h"] <= 140):
            raise RuntimeError(f"Titel eine Zeile: {l1}")
        if len(l2["zeilen"]) != 2 or l2["groesse"] < 80 or l2["band_h"] <= l1["band_h"]:
            raise RuntimeError(f"Titel zwei Zeilen: {l2}")
        if l3["band_h"] != l1["band_h"] or titelmass.hoehe(len(l3["zeilen"]), l3["groesse"]) > l1["band_h"] + 1:
            raise RuntimeError(f"Titel im vorhandenen Balken: {l3}")
        if abs(titelmass.breite("This one still hurts...", 65) - 656) > 8:          # so breit misst After Effects
            raise RuntimeError(f"Titelbreite: {titelmass.breite('This one still hurts...', 65):.0f}")
        job3 = aefertig.auftrag(vid, "This one still hurts...", exe, start=lambda e, a: seen.append(a),
                                band=[616, 616 + l1["band_h"]])
        src3 = open(job3["skript"], encoding="utf-8").read()
        if '"zeilen": ["This one still hurts..."]' not in src3 or "imBalken(" not in src3:
            raise RuntimeError("Auftrag mit Balken")
        os.remove(job3["skript"])
        return (f"{v[0]} | {len(src)} Zeichen Skript, ohne Titel geht | Balken {l1['band_h']} px, Schrift "
                f"{l1['groesse']}, lang: {len(l2['zeilen'])} Zeilen")
    step("After Effects: Titel und Auftrag", ae_fertig)

    def story_stimme():
        # Roblox-Stories: Stimme fuer eine ganze Story (ElevenLabs hier nachgemacht) -> voice.mp3 + Woerter mit Zeiten
        import base64 as b64
        import json
        from . import stories

        def tone(sec, path):
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            f"sine=frequency=440:duration={sec:.2f}", "-c:a", "libmp3lame", "-b:a", "128k", path],
                           check=True, creationflags=NO_WINDOW, env=clean_env())
            with open(path, "rb") as f:
                return f.read()

        seen_models = []

        def fake(method, path, key, body=None, query=None, timeout=180):
            if method == "GET":                     # Stimmen im Konto (vor dem Sprechen geprueft)
                return {"voices": [], "has_more": False}
            seen_models.append(body.get("model_id"))
            if body.get("model_id") == "eleven_v4" and no_v4[0]:
                raise stories.StoryError("ElevenLabs 400: model_not_found: The model eleven_v4 does not exist")
            if body.get("language_code") != "en":
                raise RuntimeError(f"language_code fehlt: {body.get('language_code')}")
            txt = "".join(it["text"] for it in body["inputs"])
            segs, pos = [], 0
            for i, it in enumerate(body["inputs"]):
                segs.append({"voice_id": it["voice_id"], "start_time_seconds": pos * 0.04,
                             "end_time_seconds": (pos + len(it["text"])) * 0.04, "character_start_index": pos,
                             "character_end_index": pos + len(it["text"]), "dialogue_input_index": i})
                pos += len(it["text"])
            audio = tone(len(txt) * 0.04, os.path.join(work, "story_fake.mp3"))
            return {"audio_base64": b64.b64encode(audio).decode(), "voice_segments": segs,
                    "alignment": {"characters": list(txt), "character_start_times_seconds": [i * 0.04 for i in range(len(txt))],
                                  "character_end_times_seconds": [(i + 1) * 0.04 for i in range(len(txt))]}}
        real = stories._call
        stories._call = fake
        no_v4 = [True]
        models = []
        try:
            cfg = {"stories_dir": os.path.join(work, "stories")}
            st = stories.STORIES[0]
            cast = {r: "v" + r for r in stories.roles(st)}
            # erst ohne Eleven v4 (Konto/Modell geht nicht) -> Eleven v3, dann mit v4
            for flag in (True, False):
                no_v4[0] = flag
                stories._dialog_ok = None
                r = stories.make_voice(cfg, st["id"], "KEY", cast)
                with open(os.path.join(r["folder"], "timing.json"), encoding="utf-8") as f:
                    models.append(json.load(f)["model"])
        finally:
            stories._call = real
            stories._dialog_ok = None
        if models != ["eleven_v3", "eleven_v4"]:
            raise RuntimeError(f"Modelle: {models} ({seen_models})")
        with open(os.path.join(r["folder"], "words.json"), encoding="utf-8") as f:
            words = json.load(f)
        if r["how"] != "dialogue" or len(words) != stories.word_count(st) or not (r["seconds"] > 10):
            raise RuntimeError(f"Stimme: {r}, {len(words)} Woerter")
        if any("[" in w["w"] or "]" in w["w"] for w in words) or words[0]["line"] != 0 or words[-1]["line"] != len(st["lines"]) - 1:
            raise RuntimeError("Woerter: " + json.dumps(words[:3]))
        if not stories.status(cfg, st)["voice"]:
            raise RuntimeError("Stand: keine Stimme")
        return (f"{len(words)} Woerter, {r['seconds']} s, Rollen {', '.join(stories.roles(st))}; "
                f"ohne v4 -> v3, sonst v4")
    step("Roblox-Stories: Stimme mit Wortzeiten", story_stimme)

    def story_eigene_stimme():
        # Hauptfigur mit der eigenen (geklonten) Stimme: nur eigene Klone zaehlen (keine Bibliotheksstimmen, die man
        # nur hinzugefuegt hat, keine Klone von Kollegen), der neueste wird einmal die Hauptfigur, eine Handwahl bleibt
        from . import stories
        arthur, alex = "TtRFBnwQdH1k01vR0hMz", "yl2ZDV1MzN4HbQJbMihG"
        page1 = [{"voice_id": "l7kNoIfnJKPg7779LI2t", "name": "Eddie", "category": "premade", "is_owner": False},
                 {"voice_id": arthur, "name": "Arthur", "category": "professional", "is_owner": False,
                  "sharing": {"status": "copied"}}]
        page2 = [{"voice_id": "own_old", "name": "Alt", "category": "cloned", "is_owner": True, "created_at_unix": 1000},
                 {"voice_id": "own_new", "name": "Mavi", "category": "cloned", "is_owner": True,
                  "created_at_unix": 2000},
                 {"voice_id": "ws", "name": "Kollege", "category": "cloned", "is_owner": False}]
        calls = []

        def fake(method, path, key, body=None, query=None, timeout=180):
            calls.append((path, dict(query or {})))
            if path == "/v2/voices" and v2_ok[0]:
                if (query or {}).get("next_page_token") == "p2":
                    return {"voices": page2, "has_more": False, "next_page_token": None}
                return {"voices": page1, "has_more": True, "next_page_token": "p2"}
            if path == "/v2/voices":
                raise stories.StoryError("ElevenLabs 404: Not Found")
            if path == "/v1/voices":
                return {"voices": page1 + page2}
            if path == "/v1/text-to-dialogue/with-timestamps":
                if body["model_id"] == "eleven_v4":
                    raise stories.StoryError(errors[0])
                return {"audio_base64": "", "model": body["model_id"]}
            raise RuntimeError("unerwartet: " + path)
        real = stories._call
        stories._call = fake
        v2_ok = [True]
        try:
            vl = stories.voices("KEY")
            own = stories.own_voices(vl)
            if [v["id"] for v in vl] != ["l7kNoIfnJKPg7779LI2t", arthur, "own_old", "own_new", "ws"] or \
                    own != ["own_new", "own_old"]:
                raise RuntimeError(f"Stimmen: {[(v['id'], v['own']) for v in vl]}")
            v2_ok[0] = False
            if stories.own_voices(stories.voices("KEY")) != own:
                raise RuntimeError("Ersatz /v1/voices")
            main, seen, new = stories.main_with_own(vl, arthur, [])
            if main != "own_new" or new != "own_new" or seen != ["own_new", "own_old"]:
                raise RuntimeError(f"neuer Klon: {main}, {seen}, {new}")
            main2, seen2, new2 = stories.main_with_own(vl, alex, seen)
            if main2 != alex or new2 or seen2 != seen:
                raise RuntimeError(f"Handwahl ueberschrieben: {main2}")
            vl3 = vl + [{"id": "own_3", "name": "Neu", "own": True, "made": 3000}]
            main3, _s3, new3 = stories.main_with_own(vl3, main2, seen2)
            if main3 != "own_3" or new3 != "own_3":
                raise RuntimeError(f"noch neuerer Klon: {main3}")
            # Klone fuer Nebenfiguren (Lady, Bully) werden nie Hauptstimme; stand schon eine drin, einmal zurueck
            vl4 = vl + [{"id": "own_l", "name": "Lady", "own": True, "made": 9000}]
            if stories.main_with_own(vl4, "own_new", seen2)[0] != "own_new" or \
                    stories.main_with_own(vl4, "own_l", seen2, repair=True)[0] != "own_new" or \
                    stories.main_with_own(vl4, "own_l", seen2)[0] != "own_l" or \
                    stories.main_with_own(vl4, alex, [*seen2, "own_l"])[0] != alex:
                raise RuntimeError("Nebenfigur-Klon als Hauptstimme")
            if stories.main_with_own([v for v in vl if not v["own"]], None, [])[0] != stories.MAIN_PICKS[0]:
                raise RuntimeError("ohne Klon nicht der erste Vorschlag")
            # Stimmen je Story: jede Figur hat meine Vorschlaege (aus der Sammlung), eigene Wahl gilt nur fuer die Story
            for st in stories.STORIES:
                for c in stories.characters(st):
                    picks = stories.char_info(st, c)["picks"]
                    lib = [v for v in picks if not v.startswith(stories.OWN)]
                    if not lib or any(v not in stories.VOICES for v in lib):
                        raise RuntimeError(f"{st['id']}: Figur {c} ohne Stimmen aus der Sammlung")
            st = stories.get("cookie-trap")
            cfg = {"story_cast": {"narrator": "own_new"}}
            cast = stories.cast_for(cfg, st)
            want = {"narrator": "own_new", **{c: stories.resolve_picks(cfg, stories.char_info(st, c)["picks"])[0] for c in stories.characters(st)}}
            if cast != want or len(set(cast.values())) != len(cast):
                raise RuntimeError(f"Besetzung: {cast}")
            if stories.cast_for(dict(cfg, story_own_ids=stories.own_ids(vl4)), st)["mom"] != "own_l":
                raise RuntimeError("Lady spricht nicht die Mutter")
            cfg["story_casts"] = {st["id"]: {"mom": "eigene"}}
            if stories.cast_for(cfg, st)["mom"] != "eigene" or stories.cast_for(cfg, st)["dad"] != want["dad"]:
                raise RuntimeError("eigene Wahl fuer eine Figur")
            # Modell: v4 geht nicht -> v3; Stimme nicht gefunden -> sofort Fehler (nicht am Modell)
            stories._dialog_ok = None
            errors = ["ElevenLabs 422: [{'loc': ['body', 'model_id'], 'msg': 'invalid model'}]"]
            res, m = stories._dialogue([{"text": "Hi.", "voice_id": "own_new"}], "KEY")
            if m != "eleven_v3" or stories._dialog_ok != "eleven_v3":
                raise RuntimeError(f"v4 -> v3: {m}")
            stories._dialog_ok = None
            errors = ["ElevenLabs 404: A voice with voice_id own_new was not found."]
            try:
                stories._dialogue([{"text": "Hi.", "voice_id": "own_new"}], "KEY")
                raise RuntimeError("Stimme fehlt, trotzdem weiter")
            except stories.StoryError as e:
                if not stories._not_found(e):
                    raise
        finally:
            stories._call = real
            stories._dialog_ok = None
        return (f"{len(vl)} Stimmen, eigene {own}; Hauptfigur {main}, Handwahl bleibt; Besetzung je Story "
                f"{', '.join(f'{k}={v[:6]}' for k, v in cast.items())}; v4 -> v3")
    step("Roblox-Stories: eigene Stimme als Hauptfigur", story_eigene_stimme)

    def einstellungen_bleiben():
        # Nach einem Neustart muss alles wieder da sein - auch Einstellungen, die nicht in DEFAULTS stehen
        # (frueher fielen ElevenLabs-Schluessel, Stimmen je Story, AE-Vorlage usw. beim Laden still weg)
        from . import stories, util
        real = util.config_dir
        tmp = os.path.join(work, "cfgtest")
        os.makedirs(tmp, exist_ok=True)
        util.config_dir = lambda: tmp
        try:
            cfg = util.load_settings()
            cfg.update({"story_casts": {"x": {"mom": "v"}}, "ae_template": "C:/vorlage.aep", "story_tempo": 1.1})
            stories.key_set(cfg, "sk_test_123")
            util.save_settings(cfg)
            back = util.load_settings()
            if back.get("story_casts") != {"x": {"mom": "v"}} or back.get("ae_template") != "C:/vorlage.aep" \
                    or back.get("story_tempo") != 1.1 or stories.key_get(back) != "sk_test_123":
                raise RuntimeError(f"nach Neustart fehlt etwas: {sorted(k for k in cfg if k not in back)}")
            # auch ohne den Eintrag in settings.json: der Schluessel steht zusaetzlich in eigener Datei
            if stories.key_get({}) != "sk_test_123":
                raise RuntimeError("Ersatzdatei fuer den Schluessel")
            stories.key_set(back, "")
            if stories.key_get({}) or stories.key_get(back):
                raise RuntimeError("Trennen loescht den Schluessel nicht")
        finally:
            util.config_dir = real
        return "unbekannte Einstellungen bleiben, Schluessel mit Ersatzdatei, Trennen loescht ihn"
    step("Einstellungen: alles bleibt nach Neustart", einstellungen_bleiben)

    def story_stimmen_holen():
        # Bibliotheksstimmen, die noch nicht im Konto sind, werden VOR dem Sprechen geholt (ElevenLabs findet sie
        # sonst nicht: "A voice with voice_id ... was not found") - die "The ..."-Stimmen ueber ihren bekannten Besitzer
        import base64 as b64
        from . import stories
        konto = {"own_clone"}
        added = []

        def fake(method, path, key, body=None, query=None, timeout=180):
            if path == "/v2/voices":
                return {"voices": [{"voice_id": v, "name": v, "category": "cloned" if v == "own_clone" else "professional",
                                    "is_owner": v == "own_clone"} for v in sorted(konto)], "has_more": False}
            if path.startswith("/v1/voices/add/"):
                owner, vid = path.split("/")[-2:]
                added.append((owner, vid))
                konto.add(vid)
                return {"voice_id": vid}
            if path == "/v1/shared-voices":
                return {"voices": []}
            if path == "/v1/text-to-dialogue/with-timestamps":
                for it in body["inputs"]:
                    if it["voice_id"] not in konto:
                        raise stories.StoryError(f"ElevenLabs 404: A voice with voice_id '{it['voice_id']}' was not found.")
                txt = "".join(it["text"] for it in body["inputs"])
                return {"audio_base64": b64.b64encode(b"\xff\xfb\x90\x00" * 64).decode(),
                        "alignment": {"characters": list(txt), "character_start_times_seconds": [i * 0.04 for i in range(len(txt))],
                                      "character_end_times_seconds": [(i + 1) * 0.04 for i in range(len(txt))]}}
            raise RuntimeError("unerwartet: " + path)
        real, real_speak = stories._call, stories._speak
        stories._call = fake
        try:
            st = stories.get("cookie-trap")
            cast = stories.cast_for({"story_cast": {"narrator": "own_clone"}}, st)
            stories.ensure_voices("KEY", cast.values())
            want = {(stories.EL_OWNER, v) for c, v in cast.items() if c != "narrator"}
            if set(added) != want:
                raise RuntimeError(f"geholt: {added}, erwartet {want}")
            # ein Dialog mit allen Stimmen geht jetzt durch
            res, _m = stories._dialogue([{"text": "Hi.", "voice_id": v} for v in cast.values()], "KEY")
            if not res.get("audio_base64"):
                raise RuntimeError("Dialog")
            # "Stimme nicht gefunden" darf nicht in den Zeile-fuer-Zeile-Ersatz laufen
            err = stories.StoryError("ElevenLabs 404: A voice with voice_id 'x' was not found.")
            if not stories._not_found(err):
                raise RuntimeError("nicht gefunden nicht erkannt")
        finally:
            stories._call, stories._speak = real, real_speak
            stories._dialog_ok = None
        return f"{len(added)} Bibliotheksstimmen vorher ins Konto geholt (Besitzer ElevenLabs), Dialog geht"
    step("Roblox-Stories: Bibliotheksstimmen vorher holen", story_stimmen_holen)

    def story_schnitt():
        # Roblox-Story fertig schneiden: Szenen (hier Testbilder, quer wie aus Roblox) im Takt der Stimme,
        # Hochformat 1080x1920, Untertitel eingebrannt, Ton = Stimme
        import json
        from . import stories, storycut
        cfg = {"stories_dir": os.path.join(work, "stories")}
        st = stories.STORIES[0]
        d = stories.story_dir(cfg, st["id"], make=True)
        if not os.path.isfile(os.path.join(d, "words.json")):
            raise RuntimeError("erst die Stimme (Schritt davor)")
        if len(storycut.missing(cfg, st["id"])) < len(st["shots"]) - 3:
            raise RuntimeError(f"fehlende Szenen falsch gezaehlt: {storycut.missing(cfg, st['id'])}")
        for k in range(len(st["shots"])):
            p = os.path.join(d, "clips", f"shot_{k + 1:02d}.mp4")
            subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            f"testsrc2=s=640x360:r=30:d={1.5 + (k % 3)}", "-c:v", "libx264", "-preset", "ultrafast",
                            "-pix_fmt", "yuv420p", p], check=True, creationflags=NO_WINDOW, env=clean_env())
        if storycut.missing(cfg, st["id"]):
            raise RuntimeError("Szenen nicht gefunden")
        out = storycut.cut(cfg, st["id"], allow_hw=False)
        r = subprocess.run([tools.find_tool("ffprobe") or "ffprobe", "-v", "error", "-show_entries",
                            "stream=codec_type,width,height:format=duration", "-of", "json", out],
                           capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
        info = json.loads(r.stdout or "{}")
        vs = [x for x in info.get("streams", []) if x.get("codec_type") == "video"]
        aus = [x for x in info.get("streams", []) if x.get("codec_type") == "audio"]
        dur = float(info.get("format", {}).get("duration") or 0)
        want = stories._duration(os.path.join(d, "voice.mp3")) + storycut.TAIL
        if not vs or (vs[0]["width"], vs[0]["height"]) != (1080, 1920) or not aus or abs(dur - want) > 0.25:
            raise RuntimeError(f"Video: {info}")
        if not stories.status(cfg, st)["video"]:
            raise RuntimeError("Stand: kein Video")
        # eine Aufnahme der ganzen Story (Roblox-Regisseur): 1,5 s schwarz, weisser Blitz, dann die Story
        take = os.path.join(d, "clips", "take.mp4")
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i", "color=c=black:s=640x360:r=30:d=1.5",
                        "-f", "lavfi", "-i", "color=c=white:s=640x360:r=30:d=0.25",
                        "-f", "lavfi", "-i", f"testsrc2=s=640x360:r=30:d={want + 1:.2f}",
                        "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]", "-map", "[v]",
                        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", take],
                       check=True, creationflags=NO_WINDOW, env=clean_env())
        sync = storycut.flash_end(take)
        if sync is None or abs(sync - 1.75) > 0.1:
            raise RuntimeError(f"Blitz nicht gefunden: {sync}")
        out2 = storycut.cut(cfg, st["id"], allow_hw=False)
        r = subprocess.run([tools.find_tool("ffprobe") or "ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of", "csv=p=0", out2],
                           capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
        dur2 = float((r.stdout or "0").strip() or 0)
        if abs(dur2 - want) > 0.25:
            raise RuntimeError(f"eine Aufnahme: {dur2} s statt {want:.1f}")
        return f"{len(st['shots'])} Szenen, {dur:.1f} s, 1080x1920; eine Aufnahme ab Blitz {sync:.2f} s"
    step("Roblox-Stories: Video schneiden", story_schnitt)

    def meme_text():
        # Meme mit eigenem Text oben (wie "Bowling Ball" bei Evans Clown-Videos) -> in After Effects ohne Titel
        import cv2
        import numpy as np
        from . import eigentext
        rng = np.random.default_rng(7)
        tex = cv2.GaussianBlur(rng.integers(0, 255, (480, 1200), dtype=np.uint8), (0, 0), 3)
        res = {}
        for name, text in (("mit", "Bowling Ball"), ("ohne", None)):
            out = os.path.join(work, f"meme text {name}.mp4")
            pr = subprocess.Popen([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                                   "-s", "270x480", "-r", "10", "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                                   "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE, creationflags=NO_WINDOW, env=clean_env())
            for k in range(60):                              # Bild bewegt sich, Text steht
                g = cv2.cvtColor(np.ascontiguousarray(tex[:, k * 12:k * 12 + 270] if k * 12 + 270 <= 1200 else tex[:, -270:]), cv2.COLOR_GRAY2BGR)
                if text:
                    for col, th in (((0, 0, 0), 6), ((255, 255, 255), 2)):
                        cv2.putText(g, text, (40, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, th, cv2.LINE_AA)
                pr.stdin.write(g.tobytes())
            pr.stdin.close()
            pr.wait()
            res[name] = eigentext.check(out, 5.0)
        if not res["mit"]["text"] or res["ohne"]["text"]:
            raise RuntimeError(f"Erkennung: {res}")
        return f"mit Text {res['mit']['hits']}/{res['mit']['moving']}, ohne {res['ohne']['hits']}/{res['ohne']['moving']}"
    step("Memes: eigenen Text oben erkennen (dann ohne Titel)", meme_text)

    def kurz_ton():
        # Vorschlaege: Ton des Original-Shorts im Stream-Teil wiederfinden; ein Stueck im Stream stumm
        import numpy as np
        from . import autoclips, kurzton
        rng = np.random.default_rng(7)
        sr = kurzton.SR
        t = np.arange(30 * sr) / sr
        part = (0.25 * np.sin(2 * np.pi * (220 + 120 * np.sin(t * 0.7)) * t) * (0.4 + 0.6 * (np.sin(t * 3.1) > 0))
                + 0.06 * rng.standard_normal(len(t))).astype(np.float32)
        short = part[int(7.3 * sr):int(19.3 * sr)].copy()
        part[int(12 * sr):int(15 * sr)] = 0.0005 * rng.standard_normal(3 * sr).astype(np.float32)   # stumm
        res = kurzton.align(part, short)
        if abs(res["offset"] - 7.3) > 0.02 or abs(res["a"] - 7.3) > 0.6 or abs(res["b"] - 19.3) > 0.6:
            raise RuntimeError(f"Versatz {res['offset']} Bereich {res['a']}..{res['b']}")
        if res["muted"] <= 0.1:
            raise RuntimeError(f"stumm nicht erkannt ({res['muted']})")
        order = autoclips.parse_order({"title": "x", "url": "https://www.youtube.com/watch?v=FRucMyaBfGU",
                                       "parts": [{"start": 10, "end": 40, "file": "C:/x/clip.mp4"}], "short": "hJmb9WPaaCg",
                                       "ae": {"title": "Bro is stuck forever...", "render": True}, "suggestion": "a:b",
                                       "topaz_vram": 1.0, "low_priority": False}, "t")
        if not (order["parts"][0].get("file") and order["short"] == "hJmb9WPaaCg" and order["ae"]["title"]
                and order["topaz_vram"] == 1.0 and order["low_priority"] is False):
            raise RuntimeError(f"Auftrag: {order}")
        return f"Versatz {res['offset']} s, Bereich {res['a']}–{res['b']} s, stumm {res['muted']:.0%}"
    step("Vorschlaege: Ton des Original-Shorts ausrichten", kurz_ton)

    def fake_reaction():
        # Normale Clips: still zuschauen (Warten aus ruhigen Stuecken, immer vorwaerts), Reaktion genau beim Hoehepunkt,
        # Video genau so lang wie der Clip
        from . import fakereact
        meme = os.path.join(work, "fake meme.mp4")
        cam = os.path.join(work, "fake cam.mp4")
        for out, src, aud in ((meme, "testsrc2=s=540x960:r=30:d=10", "sine=f=440:d=10"),
                              (cam, FACECAM_RUHIG.format(d=12), "sine=f=660:d=12")):
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", src, "-f", "lavfi",
                                "-i", aud, "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", out], capture_output=True, creationflags=NO_WINDOW, env=clean_env())
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        lib = [{"id": "x", "path": cam, "name": "Test", "dur": 12.0, "w": 640, "h": 360, "stars": 3,
                "fake": {"art": "staunen", "ruhig": [[0.5, 4.0], [6.5, 11.5]], "vorlauf": 0.5, "einsatz": 4.5,
                         "ende": 6.0, "nach": 9.0, "ton": "voice"}}]
        reacts = fakereact.reactions(lib)
        if not reacts or not reacts[0]["weiter"]:
            raise RuntimeError(f"Reaktionen: {reacts}")
        if fakereact.pick(reacts, "lachen", need=2.7, wait=7.3)["id"] != "x":
            raise RuntimeError("Auswahl")
        # aussuchen + planen in einem (probiert die passenden Reaktionen durch, nimmt die sauberste)
        seg = fakereact.choose({"path": meme, "at": 7.0, "dur": 10.0}, reacts, "lachen")
        if abs(seg["t_on"] - 7.3) > 1e-6 or abs(seg["d"] - 10.0) > 1e-6 or not seg.get("quality"):
            raise RuntimeError(f"Plan: {seg}")
        from . import zuschauen
        if not any(f.endswith(".npz") for f in os.listdir(zuschauen._cache_dir())):
            raise RuntimeError("Bildanalyse nicht zwischengespeichert")
        dst = os.path.join(work, "fake fertig.mp4")
        res = fakereact.render([seg], dst, allow_hw=True)
        p = finish.probe(dst)
        if (p["w"], p["h"]) != (1080, 1920) or abs(p["duration"] - 10.0) > 0.2 or not p.get("audio"):
            raise RuntimeError(f"Ergebnis: {p}")
        if seg.get("missing", 0) > 0.05 or len(seg.get("parts") or []) < 2:
            raise RuntimeError(f"Warten: {seg.get('parts')} fehlt {seg.get('missing')}")
        # Aufbau wie in seinen Shorts: Facecam bis 616, dann der schwarze Balken (Titel), darunter der Clip
        fr = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", "5", "-i", dst, "-frames:v", "1",
                             "-vf", "format=gray", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True,
                            creationflags=NO_WINDOW, env=clean_env()).stdout
        if len(fr) >= 1080 * 1920:
            rows = [sum(fr[y * 1080:(y + 1) * 1080:7]) / len(fr[y * 1080:(y + 1) * 1080:7]) for y in range(1920)]
            cam_h, band = fakereact.CAM_H, fakereact.BAND_H
            if max(rows[cam_h + 4:cam_h + band - 4]) > 6 or rows[cam_h - 6] < 10 or rows[cam_h + band + 6] < 10:
                raise RuntimeError(f"Balken: Facecam {rows[cam_h - 6]:.0f}, Balken {max(rows[cam_h + 4:cam_h + band - 4]):.0f}, "
                                   f"Clip {rows[cam_h + band + 6]:.0f}")
        # Facecam, die schon genau so gross ist, geht auch (kein leerer Filter)
        if fakereact.cam_vf(1080, fakereact.CAM_H) != "null":
            raise RuntimeError(f"Facecam-Filter: {fakereact.cam_vf(1080, fakereact.CAM_H)!r}")
        # echtes "nur gucken" (z. B. seine Facecam aus dem Nuke-Short): fest fuer den Clip, laeuft normal (Einsatz =
        # Hoehepunkt), bei anderen Arten nie von selbst
        lib2 = lib + [{"id": "t", "path": cam, "name": "Starrt", "dur": 12.0, "w": 640, "h": 360, "stars": 3,
                       "fake": {"art": "trocken", "ruhig": [[0.5, 11.5]], "vorlauf": 0.5, "einsatz": 8.0, "ende": 8.5,
                                "nach": 11.5, "ton": "mute"}}]
        reacts2 = fakereact.reactions(lib2)
        if any(x["id"] == "t" for x in fakereact.kandidaten(reacts2, "lachen")):
            raise RuntimeError("Nur-Gucken bei Lachen")
        seg2 = fakereact.choose({"path": meme, "at": 7.0, "dur": 10.0}, reacts2, "trocken", pick_id="t")
        if seg2["react"]["id"] != "t" or abs(seg2["t_on"] - 7.3) > 1e-6 or abs(seg2["d"] - 10.0) > 1e-6:
            raise RuntimeError(f"Nur gucken: {seg2['react']['id']} t_on {seg2['t_on']} d {seg2['d']}")
        # traurige Clips: er guckt die ganze Aufnahme lang nur zu ("ganz"), reicht sie knapp nicht, laeuft sie etwas
        # langsamer statt sich zu wiederholen; nie bei anderen Arten von selbst, der Clip wird nie gekuerzt
        from . import memecut
        lib3 = lib + [{"id": "s", "path": cam, "name": "Traurig", "dur": 12.0, "w": 640, "h": 360, "stars": 3,
                       "fake": {"art": "traurig", "ganz": True, "ruhig": [[0.5, 11.5]], "vorlauf": 0.5, "einsatz": 11.5,
                                "ende": 11.8, "nach": 11.8, "ton": "mute"}}]
        reacts3 = fakereact.reactions(lib3)
        if any(x["id"] == "s" for x in fakereact.kandidaten(reacts3, "staunen")):
            raise RuntimeError("Traurig bei Staunen")
        seg3 = fakereact.choose({"path": meme, "at": 3.0, "dur": 10.0}, reacts3, "traurig")
        if seg3["react"]["id"] != "s" or abs(seg3["t_on"] - 10.0) > 1e-6 or not 0.8 <= seg3.get("tempo", 1) <= 1.0 \
                or seg3.get("reuse", 0) > 0.05 or seg3.get("missing", 0) > 0.05:
            raise RuntimeError(f"Traurig: {seg3['react']['id']} t_on {seg3['t_on']} tempo {seg3.get('tempo')} "
                               f"reuse {seg3.get('reuse')}")
        dst3 = os.path.join(work, "fake_traurig.mp4")
        fakereact.render([seg3], dst3, allow_hw=False)
        d3 = float(finish.probe(dst3).get("duration") or 0)
        if abs(d3 - 10.0) > 0.15:
            raise RuntimeError(f"Traurig: {d3:.2f} s")
        if memecut.prepare(meme, 1.0, 10.0, "traurig", work, name="t")["segs"] is not None:
            raise RuntimeError("Traurig gekuerzt")
        # zu lange Clips kuerzen (Mitte raus, nach dem Hoehepunkt nicht ewig weiter), schwarze Balken im Clip erkennen
        pl = memecut.plan(20.0, 30.0, [], "schock")
        if not pl or pl[0] != [(0.0, 3.0), (12.0, 25.0)] or abs(pl[1] - 11.0) > 1e-6:
            raise RuntimeError(f"Kuerzen: {pl}")
        short = memecut.write(meme, [(0.0, 3.0), (5.0, 9.0)], os.path.join(work, "fake kurz.mp4"))
        if abs(finish.probe(short)["duration"] - 7.0) > 0.25:
            raise RuntimeError(f"Gekuerzt: {finish.probe(short)}")
        lb = os.path.join(work, "fake letterbox.mp4")
        subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=540x600:r=30:d=4",
                        "-vf", "pad=540:960:0:180:black", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", lb],
                       capture_output=True, creationflags=NO_WINDOW, env=clean_env())
        box = memecut.letterbox(lb)
        if not box or abs(box[1] - 180) > 12 or abs(box[3] - 600) > 20:
            raise RuntimeError(f"Schwarze Balken: {box}")
        return (f"{p['w']}x{p['h']} {p['duration']:.1f} s, {len(seg['parts'])} Teile, Reaktion bei {seg['t_on']} s "
                f"({res['encoder']})")
    step("Normale Clips: Fake-Reaction schneiden", fake_reaction)

    def facecam_struktur():
        # Facecams aus fertigen Shorts sind oft schon geschnitten: Sprung-Schnitte und kopierte Stuecke (Schleifen).
        # Beides muss erkannt werden - ueber einen Schnitt laeuft nie ein Stueck, was kopiert ist, zaehlt als doppelt.
        from . import zuschauen, fakereact
        base = os.path.join(work, "schleife roh.mp4")
        r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                            FACECAM_TEST.format(d=10), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                            "-pix_fmt", "yuv420p", base], capture_output=True, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        parts = []
        for k, (a, b) in enumerate([(0.0, 4.0), (0.0, 4.0), (6.0, 10.0)]):   # Schleife (4 s zweimal), dann Sprung
            pth = os.path.join(work, f"schleife {k}.mp4")
            r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a}", "-i", base, "-t",
                                f"{b - a}", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt",
                                "yuv420p", pth], capture_output=True, creationflags=NO_WINDOW, env=clean_env())
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
            parts.append(pth)
        lst = os.path.join(work, "schleife.txt")
        with open(lst, "w", encoding="utf-8") as f:
            for pth in parts:
                f.write("file '" + pth.replace("\\", "/").replace("'", "'\\''") + "'\n")
        cam = os.path.join(work, "schleife.mp4")
        r = subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                            "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", cam], capture_output=True,
                           creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
        rr = {"path": cam, "w": 640, "h": 360, "id": "schleife"}
        Z, _Zm, S = zuschauen.analyse(ffmpeg, rr, fakereact.cam_vf(640, 360))
        cuts = sorted(round((int(c) + 1) / zuschauen.A_FPS, 2) for c in S["cuts"])
        if not any(abs(c - 4.0) < 0.1 for c in cuts) or not any(abs(c - 8.0) < 0.1 for c in cuts):
            raise RuntimeError(f"Schnitte nicht erkannt: {cuts}")
        lags = {int(b) - int(a) for a, b in zip(S["pa"], S["pb"])}
        if not any(abs(L - 4 * zuschauen.A_FPS) <= 2 for L in lags):
            raise RuntimeError(f"Kopie nicht erkannt (Abstaende {sorted(lags)[:8]})")
        # sauberer echter Teil: endet er bei 7 s, faengt er nach dem Schnitt bei 4 s an (davor waere es doppelt)
        st = zuschauen.sauber_bis(S, 0.0, 7.0)
        if not 4.0 <= st <= 4.5:
            raise RuntimeError(f"sauberer Teil ab {st}")
        # ganze Zeit nur zugucken: kein Stueck ueber einen Schnitt
        lib = [{"id": "g", "path": cam, "name": "Schleife", "dur": 12.0, "w": 640, "h": 360, "stars": 3,
                "fake": {"art": "traurig", "ganz": True, "ruhig": [[0.2, 11.8]], "vorlauf": 0.2, "einsatz": 11.8,
                         "ende": 11.9, "nach": 11.9, "ton": "mute"}}]
        reacts = fakereact.reactions(lib)
        meme = os.path.join(work, "fake meme.mp4")
        seg = fakereact.choose({"path": meme, "at": 3.0, "dur": 10.0}, reacts, "traurig", pick_id="g")
        for a, b in seg["parts"]:
            lo, hi = min(a, b), max(a, b)
            if any(lo + 0.02 < c < hi - 0.02 for c in cuts):
                raise RuntimeError(f"Stueck {a:.2f}-{b:.2f} geht ueber einen Schnitt ({cuts})")
        return f"Schnitte {cuts}, Kopie im Abstand 4 s, {len(seg['parts'])} Stuecke ohne Schnitt"
    step("Facecams: Schnitte und Schleifen erkennen", facecam_struktur)

    log("ENDE")
    return 0
