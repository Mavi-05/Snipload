"""Die Schnittstelle zwischen Oberflaeche (web/) und der Technik (yt-dlp, ffmpeg, Facecam, Untertitel, Chat ...).

Jede Methode api_<name> ist ueber POST /api/<name> erreichbar. Lange Arbeiten laufen als "Task" im Hintergrund
und melden Fortschritt ueber Ereignisse (EventHub): task, job, update, tools, toast.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
import webbrowser

from . import (APP, aefertig, autoclips, blenderwerk, captions, chat, editors, eigenclown, eigentext, facecam, facefind, fakereact, finish, i18n, jumpscare, memecut,
               memes, pastshorts, search, stories, storycut, suggestions, titelmass, tools, updater, upscale)
from .i18n import _
from .jobs import Job, JobQueue
from .server import ApiError
from .util import (build_name, clean_env, config_dir, default_folder, load_settings, safe_filename, save_settings,
                   thumbs_dir, IS_WIN)

STRINGS_FOR_UI = None


def _cache_dir(*sub):
    d = os.path.join(config_dir(), "cache", *sub)
    os.makedirs(d, exist_ok=True)
    return d


class Task:
    def __init__(self, backend, kind, label=""):
        self.id = uuid.uuid4().hex[:10]
        self.kind = kind
        self.label = label
        self.progress = 0.0
        self.status = "running"
        self.result = None
        self.error = None
        self.cancelled = False
        self.b = backend

    def emit(self):
        self.b.hub.emit("task", {"id": self.id, "kind": self.kind, "label": self.label, "progress": self.progress,
                                 "status": self.status, "error": self.error,
                                 "result": self.result if self.status == "done" else None})

    def set(self, progress=None, label=None):
        if progress is not None:
            self.progress = max(0.0, min(1.0, progress))
        if label is not None:
            self.label = label
        now = time.time()
        if now - getattr(self, "_last", 0) > 0.15 or progress in (0.0, 1.0):
            self._last = now
            self.emit()


class Backend:
    def __init__(self, hub):
        self.hub = hub
        self.server = None
        self.window = None
        self.cfg = load_settings()
        if not self.cfg.get("folder"):
            self.cfg["folder"] = default_folder()
        tools.COOKIES_BROWSER = self.cfg.get("cookies_browser") or None
        tools.HW_ALLOWED = bool(self.cfg.get("hw_encode", True))
        self.infos = {}          # vid -> volle yt-dlp-Infos
        self.meta = {}           # vid -> fuer die Oberflaeche aufbereitet
        self._meme_infos = {}    # Meme-id -> yt-dlp-Infos (fuer Vorschaubild und Download)
        self.frame_fmt = {}      # (vid, hi) -> Format fuer Standbilder
        self.tasks = {}
        self.queue = JobQueue(on_change=self._job_changed)
        self.quit_ok = False
        self.upd = {"state": None, "info": None, "progress": 0.0, "error": None, "path": None}
        self._fonts_cache = None
        self._lock = threading.Lock()
        updater.cleanup_leftovers()
        self.autoclips = autoclips.Watcher(self)
        self.blender = blenderwerk.Werkstatt(self.cfg, self.emit, ruhe=lambda: any(j.active for j in self.queue.jobs))

    # ================================================================ Hilfen
    def save(self):
        save_settings(self.cfg)

    def emit(self, kind, data=None):
        self.hub.emit(kind, data)

    def toast(self, text, kind="info", action=None):
        self.emit("toast", {"text": text, "kind": kind, "action": action})

    def task(self, kind, fn, label=""):
        t = Task(self, kind, label)
        self.tasks[t.id] = t

        def run():
            try:
                res = fn(t)
                if t.cancelled:
                    return          # schon als abgebrochen gemeldet: ein spaetes Ergebnis zaehlt nicht mehr
                t.result = res
                t.status = "done"
                t.progress = 1.0
            except Exception as ex:  # noqa
                if t.cancelled:
                    return
                t.status = "error"
                t.error = str(ex)
            t.emit()
        threading.Thread(target=run, daemon=True).start()
        t.emit()
        return {"task": t.id}

    def media(self, path):
        if not path:
            return None
        return self.server.media_url(path) if self.server else path

    def allowed_media(self, path):
        """Darf /media diese Datei liefern? (Ausgabeordner, Verlauf, Cache, Schriften)"""
        roots = [self.cfg.get("folder"), config_dir(), tempfile.gettempdir(), self.cfg.get("autoclips_dir"),
                 stories.base_dir(self.cfg)]
        roots += [os.path.dirname(h.get("file") or "") for h in self.cfg.get("history") or [] if h.get("file")]
        for r in roots:
            if not r:
                continue
            r = os.path.abspath(r)
            try:
                if os.path.commonpath([path, r]) == r:
                    return True
            except ValueError:
                continue
        try:
            for f in self._fonts():
                if os.path.abspath(f["file"]) == path:
                    return True
        except Exception:
            pass
        return False

    # ================================================================ Start
    def api_boot(self):
        strings = {}
        if i18n.LANG != "en":
            try:
                from .locales import load
                strings = load(i18n.LANG)
            except Exception:
                strings = {}
        threading.Thread(target=self._startup_checks, daemon=True).start()
        page = self.cfg.pop("_page", None)
        return {
            "app": APP, "page": page, "version": updater.current_version(), "lang": i18n.LANG, "languages": i18n.LANGUAGES,
            "strings": strings, "cfg": self._public_cfg(), "jobs": [self._job_dict(j) for j in self.queue.jobs],
            "editors": self._editors(), "platform": "windows" if IS_WIN else sys.platform,
            "presets": captions.PRESETS, "bundled_fonts": [{"name": k, "file": v[1], "css": k} for k, v in captions.FONTS.items()],
            "caption_default": captions.DEFAULT_STYLE, "chat_default": chat.DEFAULT_STYLE,
            "whisper": captions.status(), "upscale": upscale.status(),
            "premiere_bridge": editors.premiere_bridge_installed(),
            "can_self_update": updater.can_self_update(),
        }

    def _public_cfg(self):
        c = {k: v for k, v in self.cfg.items() if not k.startswith("_") and k not in ("history",)}
        return c

    def _startup_checks(self):
        self.blender.start()
        self.api_tools_status()
        time.sleep(1.5)
        if self.cfg.get("auto_update", True):
            try:
                self.api_update_check(silent=True)
            except Exception:
                pass
        after = self.cfg.pop("_updated_to", None)
        if after:
            self.save()
            if updater.parse_version(updater.current_version()) >= updater.parse_version(after):
                self.toast(_("Snipload has been updated to version {v}.").format(v=after), "success")
        self._privat_watch()

    def _privat_watch(self):
        """Solange Snipload offen ist: alle 30 s nach einer privaten Version sehen (Ordner privat-update), alle 3 Stunden nach
        einer oeffentlichen. Eine neue wird geholt und installiert sich dann von selbst (_install_soon)."""
        rounds = 0
        while True:
            try:
                if rounds in (0, 2):
                    updater.tidy_exes()
            except Exception:  # noqa
                pass
            time.sleep(30)
            rounds += 1
            try:
                if rounds % 360 == 0 and self.cfg.get("auto_update", True) and self.upd.get("state") in (None, "current", "error"):
                    self.api_update_check(silent=True)
                if not self.cfg.get("auto_update", True) or not updater.can_self_update():
                    continue
                if self.upd.get("state") in ("downloading", "checking"):
                    continue
                info = updater.check_privat()
                have = (self.upd.get("info") or {}).get("version") if self.upd.get("state") == "ready" else None
                if not info or (have and not updater.is_newer(info["version"], have)):
                    continue
                self.upd.update(state="available", info=info, error=None, path=None)
                self.emit("update", self._upd_public())
                self.api_update_download()
            except Exception:  # noqa - beim naechsten Mal wieder
                pass

    def api_set_cfg(self, key, value):
        self.cfg[key] = value
        if key == "cookies_browser":
            tools.COOKIES_BROWSER = value or None
        if key == "hw_encode":
            tools.HW_ALLOWED = bool(value)
        self.save()
        return True

    def api_set_cfg_many(self, values):
        for k, v in (values or {}).items():
            self.cfg[k] = v
        self.save()
        return True

    # ================================================================ Entdecken
    def api_resolve(self, text, platform="youtube"):
        kind, val = search.classify(text)
        if kind == "video":
            return {"kind": "video", "url": val}
        if kind == "channel":
            return {"kind": "channel", "platform": val["platform"], "id": val["id"]}
        return {"kind": "search", "query": val}

    def api_search(self, query, platform="youtube", kind="videos"):
        try:
            return {"items": search.search(query, platform, kind)}
        except search.SearchError as ex:
            raise ApiError(str(ex))

    def api_channel(self, platform, id, tab=None):
        try:
            res = search.channel(platform, id, tab)
        except search.SearchError as ex:
            raise ApiError(str(ex))
        return res

    def api_favorites(self, action="list", item=None):
        favs = self.cfg.get("favorites") or []
        if action == "add" and item:
            favs = [f for f in favs if not (f.get("platform") == item.get("platform") and f.get("id") == item.get("id"))]
            favs.insert(0, {k: item.get(k) for k in ("platform", "id", "title", "avatar", "handle", "url")})
        elif action == "remove" and item:
            favs = [f for f in favs if not (f.get("platform") == item.get("platform") and f.get("id") == item.get("id"))]
        self.cfg["favorites"] = favs[:40]
        self.save()
        return favs

    # ================================================================ Video laden
    def api_load(self, url):
        try:
            info = tools.fetch_info(url)
        except tools.InfoError as ex:
            raise ApiError(str(ex))
        vid = str(info.get("id") or hashlib.md5(url.encode()).hexdigest()[:11])
        platform = search.platform_of(info.get("webpage_url") or url)
        self.infos[vid] = info
        m = self._editor_meta(vid, info, url, platform)
        self.meta[vid] = m
        recent = [r for r in self.cfg.get("recent") or [] if r.get("id") != vid]
        recent.insert(0, {"id": vid, "url": m["url"], "title": m["title"], "thumb": m["thumb"], "channel": m["channel"],
                          "duration": m["duration"], "platform": platform, "ts": time.time()})
        self.cfg["recent"] = recent[:30]
        self.save()
        return m

    def _editor_meta(self, vid, info, url, platform):
        dur = float(info.get("duration") or 0)
        w, h = info.get("width"), info.get("height")
        if not w or not h:
            best = max([f for f in info.get("formats") or [] if f.get("height") and tools.is_video_format(f)],
                       key=lambda f: f.get("height") or 0, default=None)
            if best:
                w, h = best.get("width"), best.get("height")
        thumb = info.get("thumbnail")
        if platform == "youtube" and info.get("id"):
            thumb = f"https://i.ytimg.com/vi/{info['id']}/hqdefault.jpg"
        m = {"id": vid, "url": info.get("webpage_url") or url, "platform": platform, "title": info.get("title") or "",
             "channel": info.get("channel") or info.get("uploader") or "", "channel_url": info.get("channel_url") or
             info.get("uploader_url"), "duration": dur, "thumb": thumb, "views": info.get("view_count"),
             "date": info.get("upload_date"), "width": w, "height": h, "live": info.get("live_status") == "is_live",
             "was_live": info.get("was_live") or info.get("live_status") == "was_live",
             "chapters": [{"start": c.get("start_time"), "end": c.get("end_time"), "title": c.get("title")}
                          for c in info.get("chapters") or []],
             "heatmap": [{"s": p.get("start_time"), "e": p.get("end_time"), "v": p.get("value")}
                         for p in info.get("heatmap") or []],
             "captions": captions.sources(info), "storyboard": self._storyboard(info, dur),
             "embed": None, "play_src": None, "chat": False, "start_hint": None, "is_clip": False,
             "preview_src": self._preview_src(info), "preview_audio": self._preview_audio(info)}
        if platform == "youtube":
            m["embed"] = {"type": "youtube", "id": info.get("id")}
            m["chat"] = bool((info.get("subtitles") or {}).get("live_chat"))
        elif platform == "twitch":
            vod = chat.twitch_vod_id(m["url"])
            if vod:
                m["embed"] = {"type": "twitch", "video": vod}
                m["play_src"] = self._hls_src(info)      # direkt abspielen: volle Kontrolle, kein Twitch-Overlay
                m["chat"] = True
                try:
                    extra = search.twitch_vod_meta(vod)
                    if extra.get("storyboard"):
                        m["storyboard"] = extra["storyboard"]
                    if extra.get("chapters") and not m["chapters"]:
                        m["chapters"] = [{"start": c["start_time"], "end": c["end_time"], "title": c["title"]}
                                         for c in extra["chapters"]]
                    if extra.get("owner"):
                        m["owner"] = extra["owner"]
                except Exception:
                    pass
            else:
                m["is_clip"] = True
                direct = self._preview_src(info, progressive=True)
                if direct:
                    m["embed"] = {"type": "direct", "src": direct["url"]}
                else:
                    m["embed"] = {"type": "twitch_clip", "clip": info.get("display_id") or info.get("id")}
        elif m["preview_src"] and m["preview_src"].get("audio"):
            m["embed"] = {"type": "direct", "src": m["preview_src"]["url"]}
        tm = re.search(r"[?&#]t=(\d+h)?(\d+m)?(\d+)s?", url)
        if tm:
            hh = int((tm.group(1) or "0h")[:-1])
            mm = int((tm.group(2) or "0m")[:-1])
            m["start_hint"] = hh * 3600 + mm * 60 + int(tm.group(3))
        return m

    @staticmethod
    def _preview_src(info, progressive=False):
        """Kleine direkt abspielbare Videoquelle fuer die Live-Vorschau (9:16-Handy). Bevorzugt H.264 bis 480p."""
        cands = []
        for f in info.get("formats") or []:
            if not tools.is_video_format(f):
                continue
            proto = f.get("protocol") or ("https" if str(f.get("url", "")).startswith("http") else "")
            if proto not in ("https", "http", "m3u8", "m3u8_native"):
                continue
            has_audio = tools.has_audio(f)
            if progressive and (not has_audio or proto.startswith("m3u8")):
                continue
            h = f.get("height") or 0
            if not h:
                continue
            codec = (f.get("vcodec") or "").lower()
            if not progressive and codec and not codec.startswith(("avc", "h264", "vp9", "vp09")) and not proto.startswith("m3u8"):
                continue
            score = (0 if proto.startswith("m3u8") else 1,
                     -abs(h - (1080 if progressive else 480)),
                     1 if codec.startswith(("avc", "h264")) else 0,
                     1 if has_audio else 0)
            cands.append((score, f))
        if not cands:
            return None
        f = max(cands, key=lambda x: x[0])[1]
        return {"url": f["url"], "kind": "hls" if (f.get("protocol") or "").startswith("m3u8") else "file",
                "w": f.get("width"), "h": f.get("height"), "audio": tools.has_audio(f)}

    @staticmethod
    def _hls_src(info, target=720):
        """Stream mit Bild und Ton (Twitch-VODs) zum direkten Abspielen im Editor, moeglichst 720p."""
        cands = [f for f in info.get("formats") or []
                 if tools.is_video_format(f) and (f.get("protocol") or "").startswith("m3u8") and tools.has_audio(f) and f.get("height")]
        if not cands:
            return None
        f = min(cands, key=lambda x: (x["height"] > target, abs(x["height"] - target), -(x.get("fps") or 0)))
        return {"url": f["url"], "kind": "hls", "w": f.get("width"), "h": f.get("height"), "audio": True}

    @staticmethod
    def _preview_audio(info):
        """Tonspur als eigene Datei (YouTube liefert Bild und Ton getrennt) - fuer die direkte Wiedergabe mit Ton."""
        best = None
        for f in info.get("formats") or []:
            if f.get("vcodec") != "none" or f.get("acodec") in (None, "none") or not f.get("url"):
                continue
            if (f.get("protocol") or "") not in ("https", "http"):
                continue
            score = (1 if str(f.get("acodec", "")).startswith("mp4a") else 0, -abs((f.get("abr") or 128) - 128))
            if best is None or score > best[0]:
                best = (score, f["url"])
        return best[1] if best else None

    def _storyboard(self, info, dur):
        sbs = [f for f in info.get("formats") or [] if str(f.get("format_id", "")).startswith("sb")
               and f.get("fragments") and f.get("rows") and f.get("columns")]
        if not sbs:
            return None
        sb = max(sbs, key=lambda f: f.get("width") or 0)
        fps = sb.get("fps") or 0
        per = sb["rows"] * sb["columns"]
        interval = (1.0 / fps) if fps else ((sb["fragments"][0].get("duration") or 10) / per)
        return {"width": sb.get("width"), "height": sb.get("height"), "cols": sb["columns"], "rows": sb["rows"],
                "interval": interval, "count": int(dur / interval) + 1 if interval else None,
                "sheets": [f.get("url") for f in sb["fragments"]]}

    # ---------------------------------------------------------------- Standbilder
    def frame_path(self, qs):
        vid = (qs.get("v") or [""])[0]
        t = float((qs.get("t") or ["0"])[0])
        w = int((qs.get("w") or ["0"])[0] or 0)
        info = self.infos.get(vid)
        if not info:
            return None
        hi = w == 0 or w > 1280
        key = (vid, hi)
        fmt = self.frame_fmt.get(key)
        if fmt is None:
            fmt = tools.pick_frame_format(info, max_h=None if hi else 1080) or False
            self.frame_fmt[key] = fmt
        if not fmt:
            return None
        t = round(t * 10) / 10
        path = os.path.join(_cache_dir("frames", vid), f"{t:.1f}_{w}.jpg")
        if os.path.exists(path):
            return path
        img = tools.grab_frame(fmt, t, width=w or None)
        if img is None:
            return None
        img.convert("RGB").save(path, quality=90)
        return path

    def api_snapshot(self, vid, t):
        """Standbild in voller Aufloesung in den Ausgabeordner speichern."""
        p = self.frame_path({"v": [vid], "t": [str(t)], "w": ["0"]})
        if not p:
            raise ApiError(_("Couldn't get any frames from the video."))
        meta = self.meta.get(vid) or {}
        from .util import fmt_short
        folder = self.cfg.get("folder") or default_folder()
        os.makedirs(folder, exist_ok=True)
        name = safe_filename(f"{meta.get('title') or vid} [{fmt_short(float(t)).replace(':', '-')}]") + ".jpg"
        dst = os.path.join(folder, name)
        import shutil
        shutil.copyfile(p, dst)
        if self.server:
            self.server.allow(folder)
        return {"file": dst, "url": self.media(dst)}

    def api_name_preview(self, vid, start, end, template=None):
        info = self.infos.get(vid)
        summary = tools.info_summary(info) if info else {"title": "Video", "channel": "Channel", "id": "abc"}
        dur = (self.meta.get(vid) or {}).get("duration") or 0
        e = None if end is None else float(end)
        return safe_filename(build_name(template or self.cfg.get("name_template"), summary, float(start or 0), e,
                                        whole=(float(start or 0) <= 0 and (e is None or e >= dur - 0.5))))

    # ---------------------------------------------------------------- Facecam
    def api_facecam_detect(self, vid, start, end, aspect=16 / 9):
        info = self.infos.get(vid)
        if not info:
            raise ApiError("video not loaded")

        def work(t):
            from concurrent.futures import ThreadPoolExecutor
            fmt = tools.pick_frame_format(info, max_h=None)
            if not fmt or not facecam.available():
                return {"ok": False, "message": _("There are no frames available for this video – please set the facecam by hand."),
                        "frames": []}
            n = 10
            ts = [start + (end - start) * (i + 0.5) / n for i in range(n)]
            done = [0]

            def grab(tt):
                img = tools.grab_frame(fmt, tt, width=None)
                done[0] += 1
                t.set(0.8 * done[0] / n, _("Getting frames from the section … {i}/{n}").format(i=done[0], n=n))
                return (tt, img)
            with ThreadPoolExecutor(max_workers=3) as ex:
                frames = list(ex.map(grab, ts))
            t.set(0.85, _("Analyzing the frames and looking for the facecam …"))
            ok_frames = [(tt, im) for tt, im in frames if im is not None]
            small = [(tt, im.resize((960, max(2, int(960 * im.size[1] / im.size[0]))))) for tt, im in ok_frames]
            res = facecam.analyze(small, aspect) if small else {"ok": False, "message": _("Couldn't get any frames from the video.")}
            if res.get("ok") and not res.get("fullscreen"):
                good = [tt for tt, _x in ok_frames if tt not in set(res.get("missing") or [])]
                res["px"] = facecam.refine(ok_frames, res["box"], good)
                box = facecam.px_to_norm(res["px"]) if res.get("px") else res["box"]
                res["box"] = list(box)
                res["layout"] = facecam.suggest_layout(box, aspect, self.cfg.get("fc_sizes") or None,
                                                       cam_bottom=bool(self.cfg.get("fc_bottom")))
            out_frames = []
            d = _cache_dir("frames", vid)
            for tt, im in ok_frames:
                p = os.path.join(d, f"fc_{tt:.2f}.jpg")
                im.convert("RGB").save(p, quality=88)
                out_frames.append({"t": tt, "url": self.media(p), "w": im.size[0], "h": im.size[1],
                                   "missing": tt in set(res.get("missing") or [])})
            res["frames"] = out_frames
            for k in ("box",):
                if k in res and res[k] is not None:
                    res[k] = list(res[k])
            return json.loads(json.dumps(res, default=lambda o: list(o) if isinstance(o, tuple) else str(o)))
        return self.task("facecam", work, _("Looking for the facecam – one moment."))

    def api_facecam_preview(self, layout, aspect=16 / 9):
        """Hilfswerte fuer die Live-Vorschau des 9:16-Layouts (Geometrie wie beim Export)."""
        g = facecam.layout_geometry(layout, aspect)
        return {"cam": list(g["cam"]), "game": list(g["game"]), "hf": g["hf"], "hg": g["hg"],
                "cam_plan": {k: (list(v) if isinstance(v, tuple) else v) for k, v in g["cam_plan"].items()},
                "game_plan": {k: (list(v) if isinstance(v, tuple) else v) for k, v in g["game_plan"].items()},
                "cam_bottom": g["cam_bottom"]}

    # ---------------------------------------------------------------- Untertitel
    def api_captions_generate(self, vid, start, end, source="ai", model="balanced", lang="auto", translate=False):
        info = self.infos.get(vid)
        meta = self.meta.get(vid) or {}
        if not info:
            raise ApiError("video not loaded")

        def work(t):
            work_dir = tempfile.mkdtemp(prefix="snipload_cap_")
            if source != "ai":
                t.set(0.2, _("Getting captions from YouTube…"))
                words = captions.fetch_youtube(meta.get("url"), source, float(start), float(end), work_dir)
                return {"words": words, "source": source}
            # KI: Werkzeug + Modell sicherstellen
            if not captions.whisper_exe():
                t.set(0.02, _("Downloading the AI speech engine…"))
                captions.install_whisper(lambda f: t.set(0.02 + 0.08 * f))
            if not captions.model_path(model):
                mb = captions.MODELS.get(model, captions.MODELS["balanced"])[1]
                t.set(0.1, _("Downloading the AI model ({mb} MB, only once)…").format(mb=mb))
                captions.install_model(model, lambda f: t.set(0.1 + 0.3 * f))
            t.set(0.42, _("Loading the audio of the section…"))
            audio = self._section_audio(meta.get("url"), float(start), float(end), work_dir, t)
            t.set(0.55, _("Transcribing with AI…"))
            res = captions.transcribe(audio, model, lang, bool(translate),
                                      lambda f: t.set(0.55 + 0.44 * f), lambda: t.cancelled)
            return {"words": res["words"], "lang": res.get("lang"), "source": "ai"}
        return self.task("captions", work, _("Creating captions…"))

    def _section_audio(self, url, start, end, work_dir, task):
        base = tools.ytdlp_cmd()
        ffmpeg = tools.find_tool("ffmpeg")
        out = os.path.join(work_dir, "audio")
        from .util import fmt_ytdlp
        cmd = base + tools.cookie_args() + ["--no-playlist", "-f", "ba/b", "--download-sections",
                                            f"*{fmt_ytdlp(start)}-{fmt_ytdlp(end)}", "--ffmpeg-location", ffmpeg,
                                            "-o", out + ".%(ext)s", "--no-warnings", "--force-overwrites", url]
        r = tools.run(cmd, 600)
        files = [os.path.join(work_dir, f) for f in os.listdir(work_dir) if f.startswith("audio.")]
        if not files:
            err = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()
            raise ApiError(tools.friendly_error(err[-1]) if err else "audio download failed")
        wav = os.path.join(work_dir, "audio16k.wav")
        captions.extract_audio(files[0], wav, ffmpeg)
        return wav

    def api_captions_srt(self, words, style=None):
        return captions.srt(words, style)

    def _fonts(self):
        if self._fonts_cache is None:
            try:
                self._fonts_cache = captions.system_fonts()
            except Exception:
                self._fonts_cache = []
        return self._fonts_cache

    def api_fonts(self):
        out = []
        for f in self._fonts():
            out.append({"name": f["name"], "family": f["family"], "style": f["style"], "source": f["source"],
                        "file": f["file"], "url": self.media(f["file"])})
        return out

    def api_add_font(self):
        files = self._dialog("open", ("Fonts (*.ttf;*.otf)",))
        if not files:
            return None
        try:
            f = captions.add_user_font(files[0])
        except captions.CaptionError as ex:
            raise ApiError(str(ex))
        self._fonts_cache = None
        f["url"] = self.media(f["file"])
        return f

    def api_caption_preview(self, vid, t, words, style, width, height, offset=0.0):
        """Exakte Vorschau: Standbild + mit libass eingebrannte Untertitel (wie im fertigen Video)."""
        frame = self.frame_path({"v": [vid], "t": [str(t)], "w": ["0"]})
        if not frame:
            raise ApiError("no frame")
        d = _cache_dir("preview")
        ass = os.path.join(d, "cap.ass")
        with open(ass, "w", encoding="utf-8") as f:
            f.write(captions.build_ass(words, style, int(width), int(height)))
        fonts_dir = captions.fonts_dir_for(style, tempfile.mkdtemp(prefix="snipload_pf_"))
        out = os.path.join(d, f"cap_{uuid.uuid4().hex[:8]}.jpg")
        ff = tools.find_tool("ffmpeg")
        vf = f"scale={int(width)}:{int(height)}:force_original_aspect_ratio=increase,crop={int(width)}:{int(height)}," \
             f"setpts=PTS+{max(0.0, float(offset)):.3f}/TB," + captions.ffmpeg_filter(ass, fonts_dir)
        subprocess.run([ff, "-v", "error", "-y", "-loop", "1", "-t", "1", "-i", frame, "-vf", vf, "-frames:v", "1", out],
                       capture_output=True, creationflags=0 if not IS_WIN else 0x08000000, env=clean_env())
        return self.media(out) if os.path.exists(out) else None

    # ---------------------------------------------------------------- Chat
    def api_chat_load(self, vid, start, end):
        meta = self.meta.get(vid) or {}

        def work(t):
            url = meta.get("url") or ""
            if meta.get("platform") == "twitch":
                vod = chat.twitch_vod_id(url)
                if not vod:
                    raise ApiError(_("Chat is only available for Twitch VODs and YouTube streams."))
                t.set(0.02, _("Loading Twitch chat…"))
                msgs = chat.twitch_comments(vod, float(start), float(end), lambda f: t.set(0.05 + 0.75 * f),
                                            lambda: t.cancelled)
                owner = meta.get("owner") or {}
                t.set(0.85, _("Loading emotes and badges…"))
                emotes = chat.third_party_emotes(owner.get("id"))
                msgs = chat.apply_emotes(msgs, emotes)
                badges = chat.twitch_badges(owner.get("login") or "") if owner.get("login") else {}
            else:
                t.set(0.05, _("Loading the chat replay (whole stream, this can take a moment)…"))
                msgs = chat.youtube_chat(url, float(start), float(end), cancel=lambda: t.cancelled)
                badges = {}
            return {"messages": msgs, "badge_urls": badges, "count": len(msgs)}
        return self.task("chat", work, _("Loading chat…"))

    def api_chat_hype(self, vid):
        """Ganzen Chat laden und die Momente mit der meisten Chat-Aktivitaet finden."""
        meta = self.meta.get(vid) or {}

        def work(t):
            dur = float(meta.get("duration") or 0)
            if meta.get("platform") == "twitch":
                vod = chat.twitch_vod_id(meta.get("url") or "")
                msgs = chat.twitch_comments(vod, 0, dur, lambda f: t.set(0.95 * f), lambda: t.cancelled)
            else:
                msgs = chat.youtube_chat(meta.get("url"), 0, None, cancel=lambda: t.cancelled)
            d = chat.density(msgs, dur, 10.0)
            d["count"] = len(msgs)
            return d
        return self.task("hype", work, _("Finding hype moments in the chat…"))

    def api_chat_preview(self, messages, style, t, badge_urls=None):
        """Chat-Stand zum Zeitpunkt t als PNG (fuer die Vorschau im Editor)."""
        r = chat.Renderer(style, badge_urls)
        st = r.st
        vis = [m for m in messages if m["t"] <= t and (not st.get("max_age") or t - m["t"] < float(st["max_age"]))][-30:]
        img = r.frame(vis)
        p = os.path.join(_cache_dir("preview"), f"chat_{uuid.uuid4().hex[:8]}.png")
        img.save(p)
        return self.media(p)

    def api_task_status(self, id):
        """Stand einer Aufgabe - die Oberflaeche fragt selbst nach, falls sie ein Ereignis verpasst hat
        (z. B. wenn die Live-Verbindung kurz weg war und das "fertig" nie ankam)."""
        t = self.tasks.get(id)
        if not t:
            return {"id": id, "status": "running"}
        return {"id": t.id, "kind": t.kind, "label": t.label, "progress": t.progress, "status": t.status,
                "error": t.error, "result": t.result if t.status == "done" else None}

    def api_task_cancel(self, id):
        """Abbrechen wirkt sofort in der Oberflaeche. Die Arbeit selbst hoert beim naechsten Halt auf (eine laufende
        Anfrage an einen Dienst kann nicht mittendrin gestoppt werden) - ihr Ergebnis wird dann verworfen."""
        t = self.tasks.get(id)
        if t and not t.cancelled:
            t.cancelled = True
            if t.status == "running":
                t.status = "cancelled"
                t.error = _("Cancelled")
                t.emit()
        return True

    # ================================================================ Export
    def api_export(self, vid, clips, opts):
        """clips: [{start, end, name?}] - je Clip ein Auftrag. opts: Format, Qualitaet, Extras (spec) ..."""
        info = self.infos.get(vid)
        meta = self.meta.get(vid) or {}
        if not info:
            raise ApiError("video not loaded")
        summary = tools.info_summary(info)
        thumb = self._save_thumb(vid, meta.get("thumb"))
        folder = opts.get("folder") or self.cfg.get("folder") or default_folder()
        ids = []
        for i, c in enumerate(clips):
            s, e = float(c["start"]), c.get("end")
            e = None if e is None else float(e)
            name = c.get("name") or build_name(self.cfg.get("name_template"), summary, s, e,
                                               whole=(s <= 0 and (e is None or e >= (meta.get("duration") or 0) - 0.5)))
            name = safe_filename(name)
            spec = dict(opts.get("spec") or {})
            # Untertitel beziehen sich auf den jeweiligen Clip (Zeiten ab Clip-Anfang)
            if spec.get("captions") and c.get("caption_words") is not None:
                spec["captions"] = dict(spec["captions"], words=c["caption_words"])
            job = Job(meta.get("url"), summary, s, e, opts.get("kind", "video"), opts.get("quality", "best"),
                      opts.get("audio_fmt", "mp3"), opts.get("aspect", "original"), bool(opts.get("exact", True)),
                      folder, name, spec=spec)
            job.thumb = thumb
            job.layout = opts.get("layout")
            job.cam_px = opts.get("cam_px")
            job.also_full = bool(opts.get("also_full"))
            job.open_in = opts.get("open_in")
            job.open_mode = opts.get("open_mode")
            job.vid = vid
            self.queue.add(job)
            ids.append(job.id)
        if self.server:
            self.server.allow(folder)
        if not opts.get("keep_folder"):
            self.cfg["folder"] = folder
            self.save()
        return {"jobs": ids}

    def _save_thumb(self, vid, url):
        if not url:
            return None
        p = os.path.join(thumbs_dir(), f"{safe_filename(str(vid))}.jpg")
        if os.path.exists(p):
            return p
        try:
            import urllib.request
            req = urllib.request.Request(url, headers=search.UA)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = r.read()
            with open(p, "wb") as f:
                f.write(data)
            return p
        except Exception:
            return None

    def _job_dict(self, j):
        return {"id": j.id, "title": j.title, "name": j.name, "status": j.status, "progress": j.progress,
                "stage": j.stage, "detail": j.detail, "error": j.error, "file": j.file, "size": j.size,
                "files": [f for f in [j.file] + list(j.extra_files) if f],
                "file_url": self.media(j.file) if j.file and j.status == Job.DONE else None,
                "thumb": self.media(j.thumb) if j.thumb else None, "format": j.format_label(),
                "start": j.start, "end": j.end, "kind": j.kind, "aspect": j.aspect, "hint": j.hint,
                "sent_to": j.sent_to, "duration": j.duration}

    def _job_changed(self, job):
        if job is None:
            self.emit("jobs", [self._job_dict(j) for j in self.queue.jobs])
            return
        if job.status == Job.DONE and not getattr(job, "_handled", False):
            job._handled = True
            self._add_history(job)
            if self.cfg.get("sound", True) and not any(j.active for j in self.queue.jobs):
                from .util import win_sound_done
                win_sound_done()
            if getattr(job, "open_in", None):
                try:
                    res = self._send_to_editor(job.open_in, [job.file], getattr(job, "open_mode", None))
                    job.sent_to = job.open_in if res.get("ok") else None
                except Exception as ex:
                    self.toast(str(ex), "error")
        self.emit("job", self._job_dict(job))

    def _add_history(self, job):
        entry = {"title": job.title, "channel": (job.info or {}).get("channel") or "", "file": job.file or "",
                 "files": [f for f in job.extra_files if f], "url": job.url, "id": (job.info or {}).get("id"),
                 "start": 0 if job.whole else job.start, "end": None if job.whole else job.end, "kind": job.kind,
                 "format": job.format_label(), "size": job.size, "thumb": job.thumb, "aspect": job.aspect,
                 "duration": job.duration, "ts": time.time()}
        hist = [h for h in self.cfg.get("history", []) if h.get("file") != entry["file"] or not entry["file"]]
        self.cfg["history"] = [entry] + hist[:499]
        self.save()
        self.emit("library", None)

    def api_jobs(self):
        return [self._job_dict(j) for j in self.queue.jobs]

    def _job(self, id):
        for j in self.queue.jobs:
            if j.id == id:
                return j
        raise ApiError("job not found")

    def api_job_cancel(self, id):
        self._job(id).cancel()
        return True

    def api_job_remove(self, id):
        self.queue.remove(self._job(id))
        return True

    def api_job_retry(self, id):
        old = self._job(id)
        if getattr(old, "auto", False):           # Auto-Clip: Auftragsdatei zurueck in den Ordner
            ok = self.autoclips.retry(old)
            self.queue.remove(old)
            if not ok:
                raise ApiError(_("The order file is gone – put it into the Auto-Clips folder again."))
            return True
        j = Job(old.url, old.info, old.start, old.end, old.kind, old.quality, old.audio_fmt, old.aspect, old.exact,
                old.folder, old.name, spec=old.spec)
        for k in ("thumb", "layout", "cam_px", "also_full", "open_in", "open_mode", "vid"):
            setattr(j, k, getattr(old, k, None))
        self.queue.remove(old)
        self.queue.add(j)
        return j.id

    def api_jobs_clear(self):
        self.queue.clear_finished()
        return True

    # ================================================================ Vorschlaege
    def api_suggestions(self):
        """Vorschlaege (beliebte Clips anderer Kanaele mit gefundener Stelle im Stream)."""
        res = self._sug_extra(suggestions.load(self.cfg))
        if self.server and os.path.isdir(res["folder"]):
            self.server.allow(res["folder"])
        if res["download_folder"]:
            try:
                os.makedirs(res["download_folder"], exist_ok=True)
                if self.server:
                    self.server.allow(res["download_folder"])
            except OSError:
                res["download_folder"] = ""
        return res

    def api_suggestion_state(self, id, state=None):
        """Ausblenden (dismissed) oder zuruecknehmen (None)."""
        return {"state": suggestions.set_state(self.cfg, id, state)}

    # ---------------------------------------------------------------- Vorschlaege fertig machen (Auto-Clip + AE)
    SUG_MODES = ("topaz", "turbo", "fast")

    def _sug_root(self, res=None):
        """Wohin die fertigen 9:16-Schnitte kommen: der Auto-Clips-Ordner, sonst "Auto Clips" neben "Reactions"."""
        d = self.cfg.get("autoclips_dir")
        if not d:
            res = res or suggestions.load(self.cfg)
            dl = res.get("download_folder")
            base = os.path.dirname(os.path.normpath(dl)) if dl else None
            if not base:
                vids = os.path.join(os.path.expanduser("~"), "Videos")
                base = vids if os.path.isdir(vids) else os.path.expanduser("~")
                d = os.path.join(base, "Snipload Auto-Clips")
            else:
                d = os.path.join(base, "Auto Clips")
        os.makedirs(os.path.join(d, autoclips.JOBS_DIR), exist_ok=True)
        if self.server:
            self.server.allow(d)
        return d

    def _sug_jobs(self):
        """Laufende/letzte Auto-Clips je Vorschlag -> {id: job}"""
        out = {}
        for j in self.queue.jobs:
            sid = getattr(j, "order", {}).get("suggestion") if getattr(j, "auto", False) else None
            if sid:
                out[sid] = j
        return out

    def _sug_job_info(self, j):
        st = {Job.WAITING: "waiting", Job.RUNNING: "running", Job.DONE: "done", Job.FAILED: "failed",
              Job.CANCELLED: "cancelled"}.get(j.status, str(j.status))
        return {"state": st, "progress": round(j.progress, 3), "stage": j.stage, "detail": j.detail,
                "error": j.error or None, "ae": j.ae}

    def _sug_resume(self, res):
        """Snipload wurde mitten in "Alle fertig machen" beendet: liegengebliebene Auftraege weitermachen."""
        waiting = [it for it in res["items"] if (it.get("made") or {}).get("state") == "queued" and it["made"].get("order")]
        if not waiting:
            return
        try:
            root = self._sug_root(res)
        except OSError:
            return
        jd = os.path.join(root, autoclips.JOBS_DIR)
        busy = set(self.autoclips.known)
        for it in waiting:
            p = os.path.join(jd, it["made"]["order"] + ".json")
            if os.path.isfile(p) and p not in busy and it["id"] not in self._sug_jobs():
                self.autoclips.add(p, root)

    def _sug_extra(self, res):
        """Fuer die Seite: was schon geladen ist, laufende Auftraege, fertige Videos."""
        self._sug_resume(res)
        jobs = self._sug_jobs()
        dl = res.get("download_folder")
        for it in res["items"]:
            raws = suggestions.raw_files(self.cfg, it, dl) if it.get("kind") == "clip" else []
            it["raw"] = bool(raws) and all(raws)
            it["short_audio"] = bool(suggestions.short_audio_file(self.cfg, it, dl)) if it.get("kind") == "clip" else False
            j = jobs.get(it["id"])
            it["job"] = self._sug_job_info(j) if j else None
            made = it.get("made")
            if made:
                for key in ("file", "final"):
                    f = made.get(key)
                    if f and os.path.isfile(f):
                        if self.server:
                            self.server.allow(os.path.dirname(f))
                        made[key + "_url"] = self.media(f)
                    elif f:
                        made[key + "_gone"] = True
        res["finish"] = {"mode": self.cfg.get("sug_mode") if self.cfg.get("sug_mode") in self.SUG_MODES else "topaz",
                         "ae": bool(self.cfg.get("ae_auto", True)), "ae_ready": self._ae_ready(),
                         "ae_open": self._ae_open(), "topaz": bool(upscale.topaz_ffmpeg())}
        return res

    def api_suggestion_settings(self, mode=None, ae=None):
        if mode in self.SUG_MODES:
            self.cfg["sug_mode"] = mode
        if ae is not None:
            self.cfg["ae_auto"] = bool(ae)
        self.save()
        return {"mode": self.cfg.get("sug_mode") or "topaz", "ae": bool(self.cfg.get("ae_auto", True))}

    def api_suggestion_finish(self, ids, titles=None, mode=None, ae=None):
        """Vorschlaege fertig machen: Stelle laden (oder die schon geladene Datei nehmen), Facecam oben und Meme unten
        wie in den Shorts, so geschnitten wie der Original-Short (dessen Ton auch fehlende Musik ersetzt), Facecam mit
        Topaz hochskalieren, dann in der After-Effects-Vorlage mit Titel rendern. Laeuft nacheinander im Hintergrund."""
        ids = [str(i) for i in (ids or []) if i]
        if not ids:
            raise ApiError(_("Pick at least one suggestion."))
        titles = titles if isinstance(titles, dict) else {}
        mode = mode if mode in self.SUG_MODES else (self.cfg.get("sug_mode") if self.cfg.get("sug_mode") in self.SUG_MODES
                                                    else "topaz")
        render = bool(self.cfg.get("ae_auto", True) if ae is None else ae)
        self.cfg["sug_mode"] = mode
        self.save()
        res = suggestions.load(self.cfg)
        by_id = {it["id"]: it for it in res["items"]}
        root = self._sug_root(res)
        running = {sid for sid, j in self._sug_jobs().items() if j.active}
        started, skipped = [], []
        for sid in ids:
            it = by_id.get(sid)
            if not it or it.get("kind") != "clip":
                skipped.append(sid)
                continue
            if sid in running:
                skipped.append(sid)
                continue
            title = re.sub(r"\s+", " ", str(titles.get(sid) or it.get("ae_title") or it["title"])).strip()[:150]
            raws = suggestions.raw_files(self.cfg, it, res.get("download_folder"))
            parts = []
            for k, p in enumerate(it["parts"]):
                part = {"start": float(p["start"]), "end": float(p["end"])}
                if raws[k]:
                    part["file"] = raws[k]
                parts.append(part)
            oid = "v_" + re.sub(r"[^\w.-]+", "_", sid)[:50]
            order = {"id": oid, "title": safe_filename(title, 120) or it["title"], "suggestion": sid,
                     "url": suggestions.stream_url(it), "parts": parts, "captions": False,
                     "upscale": "fast" if mode == "fast" else "topaz", "topaz_vram": 1.0 if mode == "turbo" else 0.5,
                     "low_priority": mode != "turbo", "trim": True, "quality": "1440", "keep_raw": False,
                     "short": it.get("short") or "", "short_audio": suggestions.short_audio_file(
                         self.cfg, it, res.get("download_folder")) or "",
                     "ae": {"title": title, "render": render}}
            path = os.path.join(root, autoclips.JOBS_DIR, oid + ".json")
            try:
                with open(path + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(order, f, ensure_ascii=False, indent=1)
                os.replace(path + ".tmp", path)
            except OSError as ex:
                raise ApiError(str(ex))
            job = self.autoclips.add(path, root)
            if job is None:
                skipped.append(sid)
                continue
            suggestions.set_made(self.cfg, sid, {"state": "queued", "title": title, "order": oid,
                                                 "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
            started.append(sid)
        return {"started": started, "skipped": skipped, "folder": root}

    def api_suggestion_ae(self, id, title=None, render=None):
        """Fertigen Schnitt eines Vorschlags (After Effects war zu) jetzt in die Vorlage: Titel, rendern."""
        try:
            it = suggestions.get(self.cfg, str(id))
        except suggestions.SuggestionError:
            raise ApiError(_("This suggestion is gone."))
        st = suggestions.load(self.cfg)
        made = next((x.get("made") for x in st["items"] if x["id"] == it["id"]), None) or {}
        file = made.get("file")
        if not file or not os.path.isfile(file):
            raise ApiError(_("File no longer exists"))
        title = re.sub(r"\s+", " ", str(title or made.get("title") or it.get("ae_title") or it["title"])).strip()
        if not title:
            raise ApiError(_("Enter a title first."))
        if not self._ae_exe() and not aefertig.bridge_aktiv():
            raise ApiError(_("After Effects wasn't found on this PC."))
        render = bool(self.cfg.get("ae_auto", True) if render is None else render)

        def work(t):
            res = self._ae_run(t, file, title, render)
            m = dict(made, title=title, final=res.get("file"), opened=bool(res.get("opened")), ae_error=None,
                     ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
            m.pop("final_url", None)
            m.pop("file_url", None)
            suggestions.set_made(self.cfg, it["id"], m)
            return res
        return self.task("suggestion_ae", work, _("Sending to After Effects …"))

    def api_suggestion_stop(self, id):
        j = self._sug_jobs().get(str(id))
        if j and j.active:
            j.cancel()
            return True
        return False

    def auto_ae(self, job, file, t):
        """After-Effects-Schritt eines Auto-Clips (Vorschlaege): Vorlage, Titel, rendern - nur wenn AE offen ist."""
        ae = job.order.get("ae") or {}
        title = ae.get("title") or job.order["title"]
        if not self._ae_open():
            return {"skipped": True, "title": title,
                    "error": _("After Effects wasn't open – the cut is ready, send it to After Effects later.")}
        return self._ae_run(t, file, title, ae.get("render", True))

    def auto_done(self, job):
        """Auto-Clip fertig (oder nicht): beim Vorschlag merken, was herauskam."""
        sid = job.order.get("suggestion")
        if not sid:
            return
        ae = job.ae or {}
        made = {"state": "done" if job.status == Job.DONE else ("cancelled" if job.status == Job.CANCELLED else "failed"),
                "title": (job.order.get("ae") or {}).get("title") or job.order["title"], "order": job.order["id"],
                "file": job.file if job.status == Job.DONE else None, "final": ae.get("file"),
                "opened": bool(ae.get("opened")), "ae_error": ae.get("error"), "error": job.error or None,
                "align": job.align, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        suggestions.set_made(self.cfg, sid, made)
        if job.status == Job.DONE and ae.get("file"):
            self.toast(_("Finished: “{title}” is in your videos folder.").format(title=made["title"]), "success")

    def api_suggestion_download(self, id):
        """Die Stelle(n) aus dem Stream laden - wie ein normaler Export (Original-Format, Qualitaet aus den
        Einstellungen). Mehrere Teile = mehrere Dateien."""
        try:
            it = suggestions.get(self.cfg, id)
        except suggestions.SuggestionError:
            raise ApiError(_("This suggestion is gone."))
        url = suggestions.stream_url(it)
        try:
            info = tools.fetch_info(url)
        except tools.InfoError as ex:
            raise ApiError(str(ex))
        vid = str(info.get("id") or it["stream"])
        platform = search.platform_of(info.get("webpage_url") or url)
        self.infos[vid] = info
        self.meta[vid] = self._editor_meta(vid, info, url, platform)
        dur = float(info.get("duration") or 0)
        n = len(it["parts"])
        clips = []
        for k, p in enumerate(it["parts"]):
            s0 = max(0.0, float(p["start"]))
            e0 = float(p["end"]) if not dur else min(dur, float(p["end"]))
            if e0 - s0 < 1:
                continue
            clips.append({"start": s0, "end": e0, "name": safe_filename(it["title"] + (f" {k + 1}" if n > 1 else ""))})
        if not clips:
            raise ApiError(_("This suggestion is gone."))
        opts = {"kind": "video", "quality": self.cfg.get("quality") or "best", "audio_fmt": "mp3", "aspect": "original",
                "exact": True, "spec": {}, "folder": suggestions.download_folder(self.cfg), "keep_folder": True}
        res = self.api_export(vid, clips, opts)
        suggestions.set_state(self.cfg, id, "downloaded", {"jobs": res.get("jobs")})
        return res

    def api_suggestion_short_audio(self, id):
        """Den Ton des Original-Shorts laden - fuer Stellen, an denen im Stream-VOD die Musik stumm ist."""
        try:
            it = suggestions.get(self.cfg, id)
        except suggestions.SuggestionError:
            raise ApiError(_("This suggestion is gone."))
        if not it.get("short"):
            raise ApiError(_("This suggestion is gone."))
        url = f"https://www.youtube.com/shorts/{it['short']}"
        try:
            info = tools.fetch_info(url)
        except tools.InfoError as ex:
            raise ApiError(str(ex))
        vid = str(info.get("id") or it["short"])
        platform = search.platform_of(info.get("webpage_url") or url)
        self.infos[vid] = info
        self.meta[vid] = self._editor_meta(vid, info, url, platform)
        opts = {"kind": "audio", "quality": "best", "audio_fmt": self.cfg.get("audio_fmt") or "mp3", "aspect": "original",
                "exact": True, "spec": {}, "folder": suggestions.download_folder(self.cfg), "keep_folder": True}
        return self.api_export(vid, [{"start": 0.0, "end": None, "name": safe_filename(it["title"] + " (Short-Audio)")}], opts)

    # ================================================================ Memes (fertige Meme-Vorlagen, z. B. Clown-Jumpscares)
    def _meme_jobs(self, res):
        """Downloads, die inzwischen fertig sind, mit ihrer Datei merken - abgebrochene oder fehlgeschlagene vergessen."""
        jobs = {j.id: j for j in self.queue.jobs}
        for c in res["collections"]:
            for it in c["items"]:
                for kind, jid in list(it["jobs"].items()):
                    j = jobs.get(jid)
                    if j is not None and j.active:
                        continue
                    ok = j is not None and j.status == Job.DONE and j.file and os.path.isfile(j.file)
                    memes.finish_job(it["id"], kind, j.file if ok else None)
                    it["jobs"].pop(kind, None)
                    if ok:
                        it["files"][kind] = j.file

    # ================================================================ Roblox-Stories
    def _story_key(self):
        return stories.key_get(self.cfg)

    def api_stories(self):
        """Alle Stories mit Stand (Stimme, Aufnahmen, Video), ihren Figuren und Stimmen + ob ElevenLabs verbunden ist."""
        if not getattr(self, "_story_tidy", False):
            self._story_tidy = True
            try:
                stories.tidy(self.cfg)
            except Exception:  # noqa - Ordnung ist Beiwerk
                pass
        roles = {k: {"label": _(v[0]), "desc": _(v[1])} for k, v in stories.ROLES.items()}
        return {"stories": stories.listing(self.cfg), "key": bool(self._story_key()), "main": self._story_main(),
                "folder": stories.base_dir(self.cfg), "done_folder": stories.done_dir(self.cfg), "roles": roles, "tempo": self._story_tempo(),
                "tempos": list(stories.TEMPOS), "main_picks": list(stories.MAIN_PICKS),
                "captions": bool(self.cfg.get("story_captions", True)),
                "music": bool(self.cfg.get("story_music", True)), "blender": self.blender.state(),
                "watermark": str(self.cfg.get("story_watermark", storycut.WATERMARK))}

    def api_blender_stop(self):
        """Rendern anhalten (der Auftrag ist damit weg, ein neuer faengt neu an)"""
        self.blender.cancel()
        return True

    def api_story_watermark(self, text):
        """Name, der klein und halb durchsichtig im Video steht (leer = keiner)."""
        self.cfg["story_watermark"] = str(text or "").strip()[:40]
        self.save()
        return {"watermark": self.cfg["story_watermark"]}

    def api_story_music_on(self, on):
        """Musik unter die Stimme mischen (wenn im Story-Ordner eine music.mp3 liegt)."""
        self.cfg["story_music"] = bool(on)
        self.save()
        return {"music": self.cfg["story_music"]}

    def api_story_music(self, id):
        """Hintergrundmusik fuer eine Story komponieren lassen (ElevenLabs Music) -> Task."""
        key = self._story_key()
        if not key:
            raise ApiError(_("Connect ElevenLabs first."))
        try:
            stories.get(id)
        except stories.StoryError as e:
            raise ApiError(str(e))

        def run(t):
            t.set(0.02, _("ElevenLabs is composing …"))
            try:
                return stories.make_music(self.cfg, id, key, progress=lambda p, l=None: t.set(p, l),
                                          cancelled=lambda: t.cancelled)
            except stories.StoryError as e:
                raise RuntimeError(str(e))
        return self.task("story_music", run, _("ElevenLabs is composing …"))

    def api_story_captions(self, on):
        """Untertitel ins fertige Video einbrennen (aus = der Nutzer macht sie selbst im Schnittprogramm)."""
        self.cfg["story_captions"] = bool(on)
        self.save()
        return {"captions": self.cfg["story_captions"]}

    def _story_tempo(self):
        return stories._tempo_ok(self.cfg.get("story_tempo", stories.TEMPO_DEFAULT))

    def _story_main(self):
        return (self.cfg.get("story_cast") or {}).get(stories.MAIN) or stories.MAIN_PICKS[0]

    def _story_main_for(self, vl):
        """Stimme der Hauptfigur (gilt fuer alle Stories). Der erste eigene Klon im Konto (die Stimme des
        Nutzers) spricht die Hauptfigur; weitere Klone (Lady, Bully) sind fuer Nebenfiguren und aendern sie nicht.
        -> (voice_id, Name des neuen Klons oder None)"""
        cur = (self.cfg.get("story_cast") or {}).get(stories.MAIN)
        main, seen, new = stories.main_with_own(vl, cur, self.cfg.get("story_own_seen"), repair=not self.cfg.get("story_main_fix"))
        ids = stories.own_ids(vl)
        if main != cur or seen != sorted(self.cfg.get("story_own_seen") or []) or ids != self.cfg.get("story_own_ids") \
                or not self.cfg.get("story_main_fix"):
            self.cfg["story_cast"] = {stories.MAIN: main}
            self.cfg["story_own_seen"] = seen
            self.cfg["story_own_ids"] = ids
            self.cfg["story_main_fix"] = True
            self.save()
        return main, next((v["name"] for v in vl if new and v["id"] == new), None)

    def _story_voices_reply(self, vl):
        main, own_new = self._story_main_for(vl)
        return {"key": True, "voices": stories.options(vl), "main": main, "own_new": own_new,
                "stories": stories.listing(self.cfg)}

    def api_story_key(self, key=None):
        """ElevenLabs-Schluessel speichern (vorher pruefen: Stimmen abrufen); leer = entfernen."""
        key = (key or "").strip()
        if not key:
            stories.key_set(self.cfg, None)
            self.save()
            self._story_voices = None
            return {"key": False}
        try:
            vl = stories.voices(key)
        except stories.StoryError as e:
            raise ApiError(str(e))
        stories.key_set(self.cfg, key)
        self.save()
        self._story_voices = vl
        return self._story_voices_reply(vl)

    def api_story_voices(self, fresh=False):
        """Stimmen zur Auswahl (meine Sammlung + Konto), die Stimme der Hauptfigur und je Story die Figuren."""
        key = self._story_key()
        if not key:
            return {"key": False, "voices": [], "main": self._story_main()}
        vl = getattr(self, "_story_voices", None)
        if fresh or vl is None:
            try:
                vl = stories.voices(key)
            except stories.StoryError as e:
                raise ApiError(str(e))
            self._story_voices = vl
        return self._story_voices_reply(vl)

    def api_story_cast(self, role, voice, id=None):
        """Stimme waehlen: fuer die Hauptfigur (alle Stories) oder fuer eine Figur einer Story (id). Leer = zurueck zu
        meinem Vorschlag."""
        role, voice = str(role), str(voice or "")
        if role == stories.MAIN:
            cast = {stories.MAIN: voice or stories.MAIN_PICKS[0]}
            self.cfg["story_cast"] = cast
        else:
            try:
                stories.get(id)
            except stories.StoryError as e:
                raise ApiError(str(e))
            casts = dict(self.cfg.get("story_casts") or {})
            mine = dict(casts.get(id) or {})
            if voice:
                mine[role] = voice
            else:
                mine.pop(role, None)
            casts[id] = mine
            self.cfg["story_casts"] = casts
        self.save()
        return {"main": self._story_main(), "stories": stories.listing(self.cfg)}

    def api_story_preview(self, voice):
        """Hoerprobe von ElevenLabs fuer eine Stimme (aus dem Konto oder aus der Bibliothek) -> URL"""
        key = self._story_key()
        if not key:
            raise ApiError(_("Connect ElevenLabs first."))
        for v in getattr(self, "_story_voices", None) or []:
            if v["id"] == voice and v.get("preview"):
                return {"url": v["preview"]}
        try:
            info = stories.library_info(key, {voice}).get(voice) or {}
        except stories.StoryError as e:
            raise ApiError(str(e))
        if not info.get("preview"):
            raise ApiError(_("The preview couldn’t be played."))
        return {"url": info["preview"]}

    def api_story_sample(self, role, voice, id=None):
        """Probe: der erste Satz dieser Figur (in dieser Story) in dieser Stimme und im eingestellten Tempo -> Ton-URL"""
        key = self._story_key()
        if not key:
            raise ApiError(_("Connect ElevenLabs first."))
        try:
            p = stories.sample(self.cfg, key, str(role), str(voice), self._story_tempo(), sid=id)
        except stories.StoryError as e:
            raise ApiError(str(e))
        if self.server:
            self.server.allow(os.path.dirname(p))
        return {"url": self.media(p)}

    def api_story_tempo(self, tempo):
        """Tempo der Erzaehlung: gilt fuer alle Stories, fertige Stimmen werden gleich angepasst (ohne Guthaben)."""
        self.cfg["story_tempo"] = stories._tempo_ok(tempo)
        self.save()
        for st in stories.STORIES:
            try:
                stories.set_tempo(self.cfg, st["id"], self.cfg["story_tempo"])
            except stories.StoryError:
                pass
        return {"tempo": self.cfg["story_tempo"], "stories": stories.listing(self.cfg)}

    def api_story_voice(self, id):
        """Stimme fuer eine Story machen (ElevenLabs) -> Task."""
        key = self._story_key()
        if not key:
            raise ApiError(_("Connect ElevenLabs first."))
        try:
            story = stories.get(id)
        except stories.StoryError as e:
            raise ApiError(str(e))
        cast = stories.cast_for(self.cfg, story)
        if any(not cast.get(r) for r in stories.roles(story)):
            raise ApiError(_("Pick a voice for every role first."))

        def run(t):
            t.set(0.02, _("ElevenLabs is speaking …"))
            try:
                return stories.make_voice(self.cfg, id, key, cast, progress=lambda p, l=None: t.set(p, l),
                                          cancelled=lambda: t.cancelled, tempo=self._story_tempo())
            except stories.StoryError as e:
                raise RuntimeError(str(e))
        return self.task("story_voice", run, _("ElevenLabs is speaking …"))

    def api_story_cut(self, id):
        """Fertiges Video: Roblox-Szenen im Takt der Stimme, Untertitel Wort fuer Wort -> Task."""
        try:
            stories.get(id)
            gone = storycut.missing(self.cfg, id)
        except (stories.StoryError, storycut.CutError) as e:
            raise ApiError(str(e))
        if gone:
            raise ApiError(_("Roblox scenes missing: {list}").format(list=", ".join(str(m) for m in gone)))

        def run(t):
            t.set(0.02, _("Putting the story together …"))
            try:
                out = storycut.cut(self.cfg, id, progress=lambda p, l=None: t.set(p, l), cancelled=lambda: t.cancelled)
            except storycut.CutError as e:
                raise RuntimeError(str(e))
            return {"path": out}
        return self.task("story_cut", run, _("Putting the story together …"))

    def api_story_make(self, id):
        """Auftrag an Claude: legt auftrag.json in den Story-Ordner und oeffnet Claude mit dem fertig ausgefuellten Auftrag.
        Abschicken muss der Nutzer selbst (ein Link darf in Claude nichts von allein starten)."""
        try:
            story = stories.get(id)
        except stories.StoryError as e:
            raise ApiError(str(e))
        if not stories.status(self.cfg, story)["voice"]:
            raise ApiError(_("Make the voice first."))
        text = stories.order_text(self.cfg, story)
        stories.job_start(self.cfg, id)
        q = urllib.parse.quote(text, safe="")
        how = "web"
        if IS_WIN:
            try:
                os.startfile("claude://claude.ai/new?q=" + q)  # noqa
                how = "app"
            except OSError:                                     # Claude ist auf diesem PC nicht installiert
                pass
        if how == "web":
            webbrowser.open("https://claude.ai/new?q=" + q)
        return {"how": how, "text": text, "stories": stories.listing(self.cfg)}

    def api_story_drop(self, id):
        """Auftrag zuruecknehmen (nur die Anzeige hier; eine laufende Unterhaltung in Claude haelt der Nutzer dort an)."""
        try:
            stories.get(id)
        except stories.StoryError as e:
            raise ApiError(str(e))
        stories.job_drop(self.cfg, id)
        return {"stories": stories.listing(self.cfg)}

    def api_story_thumb(self, id):
        """kleines Bild aus dem fertigen Video einer Story -> URL"""
        try:
            v = stories.find_video(self.cfg, stories.get(id))
        except stories.StoryError:
            v = None
        if not v:
            return {"url": None}
        d = os.path.join(os.path.dirname(memes.thumb_path("x")), "stories")
        p = os.path.join(d, "%s-%d.jpg" % (re.sub(r"[^\w-]", "", str(id)), int(os.path.getmtime(v))))
        if not os.path.isfile(p):
            im = tools.grab_frame({"url": v}, 3.0, 360)
            if im is None:
                return {"url": None}
            os.makedirs(d, exist_ok=True)
            im = im.convert("RGB")
            im.thumbnail((240, 426))
            im.save(p, "JPEG", quality=84)
        if self.server:
            self.server.allow(d)
        return {"url": self.media(p)}

    def api_story_open(self, id=None):
        d = stories.story_dir(self.cfg, id, make=True) if id else stories.done_dir(self.cfg)
        os.makedirs(d, exist_ok=True)
        return self.api_open_file(d)

    def api_memes(self):
        """Alle Meme-Sammlungen mit Zustand (benutzt/ausgeblendet), geladenen Dateien und Vorschaubildern."""
        res = memes.load(self.cfg)
        self._meme_jobs(res)
        clown_ok = None
        for c in res["collections"]:
            c["download_folder"] = memes.download_folder(self.cfg, c)
            c["download_folder_exists"] = os.path.isdir(c["download_folder"])
            for it in c["items"]:
                p = memes.thumb_path(it["id"])
                it["thumb"] = self.media(p) if os.path.isfile(p) else None
                wahl = (self.cfg.get("meme_ohne_titel") or {}).get(it["id"])
                auto = (self.cfg.get("meme_eigentext") or {}).get(it["id"])
                it["ohne_titel"] = bool(wahl) if wahl is not None else (bool(auto) if auto is not None else None)
                it["ohne_titel_wahl"] = wahl is not None
                if it.get("eigen"):
                    if clown_ok is None:
                        clown_ok = bool(eigenclown.assets())
                    it["clown_ok"] = clown_ok
                    f = self._meme_video(c, it)
                    if f:
                        it["files"]["video"] = f
                        if self.server:
                            self.server.allow(os.path.dirname(f))
                        it["file_url"] = self.media(f)
        return res

    def _meme_info(self, it):
        info = self._meme_infos.get(it["id"])
        if info is None:
            try:
                info = tools.fetch_info(it["url"])
            except tools.InfoError as ex:
                raise ApiError(str(ex))
            self._meme_infos[it["id"]] = info
        return info

    def api_meme_thumb(self, id):
        """Vorschaubild eines Memes - einmal holen, dann als JPEG zwischenspeichern. Quelle: die schon geladene Datei
        (Szene kurz vor dem Jumpscare), sonst das Titelbild ueber yt-dlp, zur Not ein Standbild direkt aus dem Video."""
        p = memes.thumb_path(id)
        if os.path.isfile(p):
            return {"url": self.media(p)}
        try:
            coll, it = memes.get(self.cfg, id)
        except memes.MemeError:
            return {"url": None}
        at = it.get("at")
        t = max(0.3, at - 1.2) if at is not None else 1.0
        if it.get("eigen"):
            t = max(0.3, at - 0.2) if at is not None else 1.0

        def keep(im):
            try:
                im = im.convert("RGB")
                im.thumbnail((480, 854))
                im.save(p + ".tmp", "JPEG", quality=84)
                os.replace(p + ".tmp", p)
                return {"url": self.media(p)}
            except Exception:  # noqa
                return None

        local = (it.get("files") or {}).get("video")
        if it.get("eigen"):
            local = self._meme_video(coll, it)
        if local and os.path.isfile(local):
            im = tools.grab_frame({"url": local}, t, 480)
            if im is not None and keep(im):
                return {"url": self.media(p)}
        if it.get("eigen"):
            return {"url": None}             # das Titelbild zeigt das Original-Monster
        try:
            info = self._meme_info(it)
        except ApiError:
            return {"url": None}
        import io
        import urllib.request
        from PIL import Image
        urls = [info.get("thumbnail")] + [x.get("url") for x in reversed(info.get("thumbnails") or []) if isinstance(x, dict)]
        seen = set()
        for url in urls:
            if not url or url in seen:
                continue
            seen.add(url)
            try:
                req = urllib.request.Request(url, headers=dict(search.UA, Referer="https://www.tiktok.com/"))
                with urllib.request.urlopen(req, timeout=15) as r:
                    data = r.read(8_000_000)
                im = Image.open(io.BytesIO(data))
                im.seek(0)
                if keep(im):
                    return {"url": self.media(p)}
            except Exception:  # noqa - naechste Quelle probieren
                continue
        fmts = [f for f in info.get("formats") or [] if f.get("url") and tools.is_video_format(f)
                and str(f.get("protocol") or "https").startswith("http")]
        fmts.sort(key=lambda f: abs((f.get("height") or 720) - 540))
        for f in fmts[:1]:
            im = tools.grab_frame({"url": f["url"], "headers": f.get("http_headers") or info.get("http_headers") or {}}, t, 480)
            if im is not None and keep(im):
                return {"url": self.media(p)}
        return {"url": None}

    def api_meme_download(self, id, kind="video"):
        """Meme laden: ganzes Video (MP4), nur Ton oder nur den Schrei rund um den Jumpscare (MP3)."""
        if kind not in memes.KINDS:
            kind = "video"
        try:
            coll, it = memes.get(self.cfg, id)
        except memes.MemeError:
            raise ApiError(_("This meme is gone."))
        if it.get("eigen"):
            raise ApiError(_("Snipload builds this video itself – click “Make the video”."))
        info = self._meme_info(it)
        vid = str(info.get("id") or it["id"])
        platform = search.platform_of(info.get("webpage_url") or it["url"])
        self.infos[vid] = info
        self.meta[vid] = self._editor_meta(vid, info, it["url"], platform)
        dur = float(info.get("duration") or it.get("duration") or 0)
        folder = memes.download_folder(self.cfg, coll)
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as ex:
            raise ApiError(str(ex))
        name = memes.file_name(coll, it)
        opts = {"kind": "video", "quality": self.cfg.get("quality") or "best", "audio_fmt": "mp3", "aspect": "original",
                "exact": True, "spec": {}, "folder": folder, "keep_folder": True}
        clip = {"start": 0.0, "end": None, "name": name}
        if kind == "audio":
            opts.update(kind="audio", quality="best", audio_fmt=self.cfg.get("audio_fmt") or "mp3")
        elif kind == "scream":
            at = it.get("at") or 0.0
            end = at + 2.6
            if dur:
                end = min(dur, end)
            opts.update(kind="audio", quality="best", audio_fmt=self.cfg.get("audio_fmt") or "mp3")
            clip = {"start": max(0.0, at - 0.4), "end": end, "name": name + " - " + _("scream")}
        res = self.api_export(vid, [clip], opts)
        if res.get("jobs"):
            memes.set_job(it["id"], kind, res["jobs"][0])
        return {"jobs": res.get("jobs") or [], "folder": folder}

    def api_meme_state(self, id, state=None):
        """Als benutzt markieren, ausblenden (dismissed) oder zuruecknehmen (None)."""
        return {"state": memes.set_state(id, state)}

    def api_meme_titel(self, id, ohne=None):
        """In After Effects ohne Titel (nur Watermark)? True/False = selbst entschieden, None = wieder automatisch
        (ohne Titel, wenn das Meme oben eigenen Text hat)."""
        wahl = dict(self.cfg.get("meme_ohne_titel") or {})
        if ohne is None:
            wahl.pop(str(id), None)
        else:
            wahl[str(id)] = bool(ohne)
        self.cfg["meme_ohne_titel"] = wahl
        self.save()
        auto = (self.cfg.get("meme_eigentext") or {}).get(str(id))
        eff = bool(ohne) if ohne is not None else (bool(auto) if auto is not None else None)
        return {"ohne_titel": eff, "ohne_titel_wahl": ohne is not None}

    def _ohne_titel(self, it, path=None, bis=None, auto=True):
        """Kommt in After Effects kein Titel drueber (nur das Watermark)? Deine Wahl fuer dieses Meme, sonst (auto):
        hat das Meme oben eigenen Text (Ueberschrift, Untertitel), auf dem der Titel kleben wuerde?"""
        wahl = (self.cfg.get("meme_ohne_titel") or {}).get(it["id"])
        if wahl is not None:
            return bool(wahl)
        if not auto:
            return False
        cache = self.cfg.get("meme_eigentext") or {}
        if it["id"] in cache:
            return bool(cache[it["id"]])
        if not path:
            return False
        try:
            hat = bool(eigentext.check(path, bis)["text"])
        except Exception:  # noqa - Erkennung ist nur eine Hilfe
            return False
        cache = dict(cache)
        cache[it["id"]] = hat
        self.cfg["meme_eigentext"] = cache
        return hat

    def _ohne_titel_merken(self, ids, ohne):
        """Was du im fertigen Video gewaehlt hast, gilt fuer diese Memes auch beim naechsten Mal."""
        wahl = dict(self.cfg.get("meme_ohne_titel") or {})
        for i in ids or []:
            if isinstance(i, str) and i:
                wahl[i] = bool(ohne)
        self.cfg["meme_ohne_titel"] = wahl

    # ---------------------------------------------------------------- Fertiges Jumpscare-Video
    def _jumpscare_reactions(self):
        lib = self._facecam_lib()
        return lib, jumpscare.reactions(lib["items"] if lib.get("found") else [])

    def api_jumpscare_reactions(self):
        """Welche Facecam-Reaktionen das fertige Video nutzen kann (fuer die Auswahl auf der Memes-Seite)."""
        lib, reacts = self._jumpscare_reactions()
        out = []
        for r in reacts:
            out.append({"id": r["id"], "name": r["name"], "lead": round(r["lead"], 1), "guessed": r["guessed"],
                        "thumb_url": self.media(r["thumb"]) if r.get("thumb") else None})
        fake = fakereact.reactions(lib["items"]) if lib.get("found") else []
        return {"found": bool(lib.get("found")), "folder": lib.get("folder") or "", "reactions": out,
                "fake": [{"id": r["id"], "name": r["name"], "art": r["art"]} for r in fake],
                "pick": self.cfg.get("jumpscare_pick") or None,
                "ae_auto": bool(self.cfg.get("ae_auto", True)), "ae": bool(self._ae_exe() or aefertig.bridge_aktiv())}

    def api_meme_ae_auto(self, on=True):
        """Fertiges Video gleich in After Effects fertig machen (wenn es offen ist) - an/aus."""
        self.cfg["ae_auto"] = bool(on)
        self.save()
        return {"ae_auto": self.cfg["ae_auto"]}

    def api_jumpscare_pick(self, id=None):
        """Feste Reaktion fuer alle Videos - None: automatisch abwechseln."""
        self.cfg["jumpscare_pick"] = id or None
        self.save()
        return {"pick": self.cfg["jumpscare_pick"]}

    def _meme_video(self, coll, it):
        """Schon geladenes Meme-Video (aus dem Zustand oder am erwarteten Platz) - sonst None."""
        p = (it.get("files") or {}).get("video")
        if p and os.path.isfile(p):
            return p
        folder = memes.download_folder(self.cfg, coll)
        base = memes.file_name(coll, it)
        for ext in (".mp4", ".webm", ".mkv", ".mov"):
            p = os.path.join(folder, base + ext)
            if os.path.isfile(p):
                return p
        return None

    def _meme_fetch(self, coll, it, t, share):
        """Meme-Video laden (ueber die normale Warteschlange) und warten, bis es da ist."""
        jid = (it.get("jobs") or {}).get("video")
        job = next((j for j in self.queue.jobs if j.id == jid), None) if jid is not None else None
        if job is None or not job.active:
            res = self.api_meme_download(it["id"], "video")
            jid = (res.get("jobs") or [None])[0]
            job = next((j for j in self.queue.jobs if j.id == jid), None)
        if job is None:
            raise ApiError(_("Couldn't download {name}.").format(name=memes.file_name(coll, it)))
        while job.active:
            if t.cancelled:
                raise ApiError(_("Cancelled"))
            t.set(share[0] + (share[1] - share[0]) * (job.progress or 0.0))
            time.sleep(0.25)
        if job.status != Job.DONE or not job.file or not os.path.isfile(job.file):
            memes.finish_job(it["id"], "video", None)
            raise ApiError(_("Couldn't download {name}.").format(name=memes.file_name(coll, it)) +
                           (" " + job.error if job.error else ""))
        memes.finish_job(it["id"], "video", job.file)
        return job.file

    def _eigen_scene(self, it, t, share):
        """Szene fuer einen eigenen Clown laden (Einstellungsordner/clown/szenen) und warten, bis sie da ist."""
        folder = eigenclown.scene_folder()
        os.makedirs(folder, exist_ok=True)
        base = re.sub(r"\D", "", it["id"]) or it["id"]
        for ext in (".mp4", ".webm", ".mkv", ".mov"):
            p = os.path.join(folder, base + ext)
            if os.path.isfile(p):
                return p
        info = self._meme_info(it)
        vid = str(info.get("id") or base)
        platform = search.platform_of(info.get("webpage_url") or it["url"])
        self.infos[vid] = info
        self.meta[vid] = self._editor_meta(vid, info, it["url"], platform)
        opts = {"kind": "video", "quality": self.cfg.get("quality") or "best", "audio_fmt": "mp3", "aspect": "original",
                "exact": True, "spec": {}, "folder": folder, "keep_folder": True}
        res = self.api_export(vid, [{"start": 0.0, "end": None, "name": base}], opts)
        jid = (res.get("jobs") or [None])[0]
        job = next((j for j in self.queue.jobs if j.id == jid), None)
        name = it.get("text") or base
        if job is None:
            raise ApiError(_("Couldn't download {name}.").format(name=name))
        while job.active:
            if t.cancelled:
                raise ApiError(_("Cancelled"))
            t.set(share[0] + (share[1] - share[0]) * (job.progress or 0.0))
            time.sleep(0.25)
        if job.status != Job.DONE or not job.file or not os.path.isfile(job.file):
            raise ApiError(_("Couldn't download {name}.").format(name=name) + (" " + job.error if job.error else ""))
        return job.file

    def _eigen_build(self, coll, it, t, share=(0.0, 1.0)):
        """Eigenen Clown-Jumpscare bauen: Szene laden, Clown einbauen -> Datei im Ordner der Sammlung."""
        if not eigenclown.assets():
            raise ApiError(_("The clown parts are missing on this PC (settings folder, “clown”)."))
        a, b = share
        t.set(a, _("Downloading the scene …"))
        src = self._eigen_scene(it, t, (a, a + (b - a) * 0.4))
        if t.cancelled:
            raise ApiError(_("Cancelled"))
        folder = memes.download_folder(self.cfg, coll)
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as ex:
            raise ApiError(str(ex))
        out = os.path.join(folder, memes.file_name(coll, it) + ".mp4")
        t.set(a + (b - a) * 0.4, _("Building in the clown …"))
        try:
            eigenclown.build(src, it["eigen"], out, lambda p: t.set(a + (b - a) * (0.4 + 0.6 * p)), lambda: t.cancelled)
        except eigenclown.ClownError as ex:
            if t.cancelled:
                raise ApiError(_("Cancelled"))
            raise ApiError(_("Couldn't build in the clown.") + f" ({ex})")
        memes.finish_job(it["id"], "video", out)
        if self.server:
            self.server.allow(folder)
        return out

    def api_meme_eigen(self, id):
        """Eigenen Clown-Jumpscare nur bauen (ohne Facecam) - zum Anschauen oder fuer den eigenen Schnitt."""
        try:
            coll, it = memes.get(self.cfg, str(id))
        except memes.MemeError:
            raise ApiError(_("This meme is gone."))
        if not it.get("eigen"):
            raise ApiError(_("This meme is gone."))

        def work(t):
            out = self._meme_video(coll, it) or self._eigen_build(coll, it, t)
            if self.server:
                self.server.allow(os.path.dirname(out))
            return {"file": out, "url": self.media(out), "name": os.path.basename(out)}
        return self.task("meme_eigen", work, _("Building in the clown …"))

    def api_meme_render(self, ids, reaction=None, ae=None):
        """Fertiges Video ohne Text: Facecam-Reaktion oben, Meme unten, ab kurz vor dem Jumpscare der Original-Ton der
        Reaktion (sein Schrei). Mehrere Memes: hintereinander in einem Video, jedes mit einer anderen Reaktion."""
        ids = [str(i) for i in (ids or []) if i]
        if not ids:
            raise ApiError(_("Pick at least one meme."))
        items = []
        for iid in ids:
            try:
                items.append(memes.get(self.cfg, iid))
            except memes.MemeError:
                raise ApiError(_("This meme is gone."))
        kinds = {c.get("kind") or "jumpscare" for c, _it in items}
        if "fake" in kinds:
            if len(kinds) > 1:
                raise ApiError(_("Normal clips and jumpscares can't go into one video."))
            return self._fake_render(items, reaction, ae)
        lib, reacts = self._jumpscare_reactions()
        if not lib.get("found"):
            raise ApiError(_("Your facecam collection wasn't found."))
        if not reacts:
            raise ApiError(_("Your facecam collection has no jumpscare reaction yet."))
        pick = reaction if reaction is not None else self.cfg.get("jumpscare_pick")
        if pick and not any(r["id"] == pick for r in reacts):
            pick = None

        def work(t):
            n = len(items)
            mlist = []
            for k, (coll, it) in enumerate(items):
                name = memes.file_name(coll, it)
                path = self._meme_video(coll, it)
                if not path and it.get("eigen"):
                    path = self._eigen_build(coll, it, t, (0.3 * k / n, 0.3 * (k + 1) / n))
                elif not path:
                    t.set(0.3 * k / n, _("Downloading {name} …").format(name=name))
                    path = self._meme_fetch(coll, it, t, (0.3 * k / n, 0.3 * (k + 1) / n))
                if t.cancelled:
                    raise ApiError(_("Cancelled"))
                t.set(0.3 + 0.12 * k / n, _("Finding the jumpscare …"))
                try:
                    mo = jumpscare.moment(path, it.get("at"), it.get("duration"))
                except jumpscare.JumpscareError as ex:
                    raise ApiError(_("No jumpscare found in {name}.").format(name=name) + f" ({ex})")
                # Clown-Memes (Evans Clown, eigene Clowns): da darf man im Ton der Reaktion auch den Clown hoeren
                is_clown = coll.get("id") in ("evantan-clown", "eigener-clown") or "clown" in str(coll.get("title") or "").lower()
                mlist.append({"id": it["id"], "path": path, "cut": mo["cut"], "how": mo["how"], "clown": is_clown,
                              "label": f"{coll.get('prefix') or 'Meme'} {int(it.get('rank') or 0):02d}",
                              "ohne_titel": self._ohne_titel(it, path, mo["cut"])})
            segs, nxt = jumpscare.plan(mlist, reacts, pick=pick, start=int(self.cfg.get("jumpscare_next") or 0))
            base = os.path.dirname(memes.download_folder(self.cfg, items[0][0]))
            folder = os.path.join(base, _("Finished videos"))
            os.makedirs(folder, exist_ok=True)
            out = jumpscare.unique_path(folder, jumpscare.out_name(mlist))
            auto = (self.cfg.get("ae_auto", True) if ae is None else bool(ae)) and self._ae_open()
            hi = 0.8 if auto else 1.0
            t.set(0.43, _("Cutting the video …"))
            try:
                res = jumpscare.render(segs, out, lambda p, label=None: t.set(0.43 + (hi - 0.43) * p),
                                       lambda: t.cancelled, tools.HW_ALLOWED)
            except jumpscare.JumpscareError as ex:
                if t.cancelled:
                    raise ApiError(_("Cancelled"))
                raise ApiError(_("Couldn't cut the video.") + f" ({ex})")
            if not pick:
                self.cfg["jumpscare_next"] = nxt
                self.save()
            for coll, it in items:
                memes.set_state(it["id"], "used")
            if self.server:
                self.server.allow(folder)
            texts = [it.get("text") or "" for _c, it in items]
            titles = aefertig.vorschlaege(texts, any(m["clown"] for m in mlist), self.cfg.get("ae_titles") or [])
            # Hat ein Meme oben eigenen Text (oder hast du es so gewaehlt): kein Titel, nur das Watermark
            ohne = any(m["ohne_titel"] for m in mlist)
            plain = self._plain_name(items, mlist)
            self.save()
            ae_done, ae_error = None, None
            if auto:
                # After Effects ist offen: gleich in die Vorlage, Titel drauf, rendern - fertig im Videos-Ordner
                try:
                    ae_done = self._ae_run(t, out, None if ohne else titles[0], True, 0.8, 1.0, name=plain)
                except ApiError as ex:
                    if t.cancelled:
                        raise
                    ae_error = str(ex)
            return {"file": out, "url": self.media(out), "folder": folder, "duration": res["duration"],
                    "name": os.path.basename(out), "titles": titles[:12], "ae": self._ae_ready(),
                    "ae_done": ae_done, "ae_error": ae_error, "no_title": ohne,
                    "no_title_auto": ohne and not any((self.cfg.get("meme_ohne_titel") or {}).get(it["id"]) is not None
                                                      for _c, it in items),
                    "plain_name": plain, "ids": [it["id"] for _c, it in items],
                    "parts": [{"id": s["meme"]["id"], "label": s["meme"]["label"], "cut": s["meme"]["cut"],
                               "how": s["meme"]["how"], "reaction": s["react"]["name"], "seconds": s["d"],
                               "filler": s["filler"], "skip": s.get("skip") or 0.0} for s in segs]}
        return self.task("meme_render", work, _("Cutting the video …"))

    def _fake_reactions(self):
        lib = self._facecam_lib()
        return lib, (fakereact.reactions(lib["items"]) if lib.get("found") else [])

    @staticmethod
    def _fest_reaktion(it, reacts):
        """Feste Reaktion fuer einen Clip ("reaktion" in memes_data: Name in der Facecam-Sammlung) -> ihre id, wenn es
        sie in deiner Sammlung gibt (sonst None: dann sucht Snipload selbst aus)."""
        want = str(it.get("reaktion") or "").strip().lower()
        if not want:
            return None
        for r in reacts:
            if want in (r["name"].strip().lower(), r["id"].strip().lower()):
                return r["id"]
        return None

    def _fake_render(self, items, reaction=None, ae=None):
        """Normale Clips: oben schaut er still zu, beim Hoehepunkt reagiert er passend (Fake-Reaction)."""
        lib, reacts = self._fake_reactions()
        if not lib.get("found"):
            raise ApiError(_("Your facecam collection wasn't found."))
        if not reacts:
            raise ApiError(_("Your facecam collection has no reactions with a lead-in yet (folder Fake-Reactions)."))

        def work(t):
            tmp = tempfile.mkdtemp(prefix="snipload_clips_")
            try:
                return cut(t, tmp)
            finally:
                shutil.rmtree(tmp, ignore_errors=True)

        def cut(t, tmp):
            n = len(items)
            segs, used, labels = [], set(), []
            recent = [x for x in (self.cfg.get("fake_recent") or []) if isinstance(x, str)]
            for k, (coll, it) in enumerate(items):
                name = memes.file_name(coll, it)
                path = self._meme_video(coll, it)
                if not path:
                    t.set(0.3 * k / n, _("Downloading {name} …").format(name=name))
                    path = self._meme_fetch(coll, it, t, (0.3 * k / n, 0.3 * (k + 1) / n))
                if t.cancelled:
                    raise ApiError(_("Cancelled"))
                dur = float(finish.probe(path).get("duration") or it.get("duration") or 0)
                at = it.get("at") if it.get("at") is not None else max(1.0, dur * 0.7)
                art = it.get("art") or "staunen"
                label = f"{coll.get('prefix') or 'Clip'} {int(it.get('rank') or 0):02d}"
                labels.append({"path": path, "label": label})
                # zieht sich der Clip (Aufbau ewig lang, danach noch ewig weiter): selbst kuerzen
                t.set(0.3 + 0.12 * k / n, _("Shortening the clip …"))
                try:
                    prep = memecut.prepare(path, float(at), dur, art, tmp, name=f"c{k}")
                except (RuntimeError, OSError, subprocess.SubprocessError):
                    prep = {"path": path, "at": float(at), "dur": dur, "segs": None}
                box = memecut.letterbox(prep["path"])          # schwarze Balken im Clip kommen weg
                # die passenden Reaktionen durchprobieren, bis eine ohne sichtbare Uebergaenge reicht - ausser du hast
                # eine ausgesucht oder fuer den Clip gibt es eine feste (z. B. deine Facecam aus dem aehnlichen Short)
                t.set(0.3 + 0.12 * (k + 0.5) / n, _("Choosing the reaction …"))
                pick = (reaction if n == 1 else None) or self._fest_reaktion(it, reacts)
                try:
                    seg = fakereact.choose({"path": prep["path"], "at": prep["at"], "dur": prep["dur"],
                                            "top": it.get("top"), "box": box, "id": it["id"], "label": label,
                                            "cut_segs": prep["segs"]}, reacts, art, used,
                                           seed=f"{it['id']}{time.time():.0f}", pick_id=pick,
                                           cancelled=lambda: t.cancelled, recent=recent)
                except fakereact.FakeError as ex:
                    if t.cancelled:
                        raise ApiError(_("Cancelled"))
                    raise ApiError(_("Couldn't cut the video.") + f" ({ex})")
                used.add(seg["react"]["id"])
                segs.append(seg)
            base = os.path.dirname(memes.download_folder(self.cfg, items[0][0]))
            folder = os.path.join(base, _("Finished videos"))
            os.makedirs(folder, exist_ok=True)
            out = jumpscare.unique_path(folder, jumpscare.out_name(labels))
            auto = (self.cfg.get("ae_auto", True) if ae is None else bool(ae)) and self._ae_open()
            hi = 0.8 if auto else 1.0
            # normale Clips bekommen deinen Titel in einem schwarzen Balken (wie in deinen Shorts) - ausser du willst
            # ohne Titel, dann auch ohne Balken. Der Balken passt genau um den Titel (grosse Schrift, ein- oder
            # zweizeilig), deshalb steht der Titel schon vor dem Schneiden fest
            ohne = any(self._ohne_titel(it, auto=False) for _c, it in items)
            traurig = all(it.get("art") == "traurig" for _c, it in items)
            titles = aefertig.vorschlaege_normal([it.get("titel") for _c, it in items if it.get("titel")],
                                                 self.cfg.get("ae_titles") or [],
                                                 aefertig.TITEL_TRAURIG if traurig else None)
            band_h = 0 if (ohne or not titles) else titelmass.band_hoehe(titles[0])
            t.set(0.43, _("Cutting the video …"))
            try:
                res = fakereact.render(segs, out, lambda p, label=None: t.set(0.43 + (hi - 0.43) * p),
                                       lambda: t.cancelled, tools.HW_ALLOWED, band=band_h)
            except fakereact.FakeError as ex:
                if t.cancelled:
                    raise ApiError(_("Cancelled"))
                raise ApiError(_("Couldn't cut the video.") + f" ({ex})")
            for _coll, it in items:
                memes.set_state(it["id"], "used")
            # naechstes Mal lieber andere Reaktionen (wenn die genauso sauber passen)
            self.cfg["fake_recent"] = ([s["react"]["id"] for s in segs] + [x for x in recent if x not in used])[:6]
            self.save()
            if self.server:
                self.server.allow(folder)
            plain = self._plain_name(items)
            band = [fakereact.CAM_H, fakereact.CAM_H + band_h] if band_h else None   # dort sitzt der Titel, mittig
            ae_done, ae_error = None, None
            if auto:
                try:
                    ae_done = self._ae_run(t, out, None if ohne else titles[0], True, 0.8, 1.0, name=plain, band=band)
                except ApiError as ex:
                    if t.cancelled:
                        raise
                    ae_error = str(ex)
            return {"file": out, "url": self.media(out), "folder": folder, "duration": res["duration"],
                    "name": os.path.basename(out), "titles": titles[:12], "ae": self._ae_ready(),
                    "ae_done": ae_done, "ae_error": ae_error, "kind": "fake", "no_title": ohne, "no_title_auto": False,
                    "plain_name": plain, "ids": [it["id"] for _c, it in items], "band": band,
                    "parts": [{"id": s["meme"]["id"], "label": s["meme"]["label"], "cut": s["t_on"], "how": "fake",
                               "reaction": s["react"]["name"], "seconds": s["d"], "shortened": bool(s["meme"].get("cut_segs")),
                               "jumps": len(s.get("jumps") or [])} for s in segs]}
        return self.task("meme_render", work, _("Cutting the video …"))

    # ---------------------------------------------------------------- In After Effects fertig machen (Titel + Rendern)
    def _ae_exe(self):
        ed = next((e for e in self._editors() if e["kind"] == "aftereffects"), None)
        return ed["path"] if ed else None

    def _ae_ready(self):
        return bool(aefertig.bridge_aktiv() or self._ae_exe())

    def _ae_open(self):
        """Ist After Effects gerade offen (Bridge laeuft oder AfterFX.exe laeuft)?"""
        if aefertig.bridge_aktiv():
            return True
        return bool(self._ae_exe() and editors._running("AfterFX.exe"))

    def api_meme_ae(self, file, title, render=True, no_title=False, name=None, ids=None, band=None):
        """Fertiges Video in deiner After-Effects-Vorlage fertig machen: Video tauschen, Titel setzen, rendern
        (render=False: nur so in der Vorlage oeffnen). no_title: kein Titel, nur das Watermark (Dateiname = name);
        ids: fuer diese Memes gilt die Wahl auch beim naechsten Mal."""
        if not file or not os.path.isfile(file):
            raise ApiError(_("File no longer exists"))
        title = re.sub(r"\s+", " ", str(title or "")).strip()
        if not title and not no_title:
            raise ApiError(_("Enter a title first."))
        if not self._ae_exe() and not aefertig.bridge_aktiv():
            raise ApiError(_("After Effects wasn't found on this PC."))
        if ids:
            self._ohne_titel_merken(ids, bool(no_title))
            self.save()

        def work(t):
            return self._ae_run(t, file, None if no_title else title, render, name=name, band=band)
        return self.task("meme_ae", work, _("Sending to After Effects …"))

    def _plain_name(self, items, mlist=None):
        """Dateiname, wenn kein Titel draufkommt: der Text des (ersten) Memes, sonst "Clown 21" usw."""
        coll, it = items[0]
        text = re.sub(r"\s+", " ", str(it.get("text") or "")).strip()
        label = (mlist[0]["label"] if mlist else None) or f"{coll.get('prefix') or 'Meme'} {int(it.get('rank') or 0):02d}"
        return aefertig.dateiname(text) if text and re.search(r"[A-Za-z]", text) else label

    def _ae_run(self, t, file, title, render=True, lo=0.0, hi=1.0, name=None, band=None):
        """Auftrag an After Effects und warten, bis er fertig ist (Fortschritt lo..hi) -> Ergebnis fuer die Oberflaeche.
        title None/leer: ohne Titel, nur das Watermark (Datei heisst dann name)."""
        exe = self._ae_exe()

        def setp(p, label):
            t.set(lo + (hi - lo) * p, label)

        aefertig.aufraeumen()
        setp(0.03, _("Sending to After Effects …"))
        try:
            job = aefertig.auftrag(file, title, exe, self.cfg.get("ae_template"), self.cfg.get("ae_template_comp"),
                                   rendern=bool(render), name=name, band=band)
        except (aefertig.AeError, OSError) as ex:
            raise ApiError(_("Couldn't send it to After Effects.") + f" ({ex})")
        t0 = time.time()
        took = None                         # seit wann After Effects den Auftrag hat
        wait = 45.0 if job["weg"] == "bridge" else (60.0 if editors._running("AfterFX.exe") else 180.0)
        size, since = -1, 0.0               # Ausweg, falls die Fertig-Meldung ausbleibt: Datei steht still und ist ganz
        while True:
            res = aefertig.ergebnis(job)
            if res and not res.get("laeuft"):
                break
            now = time.time()
            if res and took is None:
                took = now
            if res and res.get("file") and res.get("laenge"):
                try:
                    sz = os.path.getsize(res["file"])
                except OSError:
                    sz = -1
                if sz != size:
                    size, since = sz, now
                elif sz > 0 and now - since > 20:
                    since = now
                    dur = finish.probe(res["file"]).get("duration") or 0
                    try:
                        want = float(res["laenge"])
                    except ValueError:
                        want = 0
                    if want and dur >= want * 0.9:
                        res = dict(res, ok=True, laeuft=False)
                        break
            if t.cancelled or (took is None and now - t0 > wait):
                if took is None and job["weg"] == "bridge":
                    try:
                        os.remove(job["skript"])        # noch nicht angenommen: nicht spaeter doch noch rendern
                    except OSError:
                        pass
                if t.cancelled:
                    raise ApiError(_("Cancelled"))
                if job["weg"] == "bridge":
                    raise ApiError(_("After Effects didn't take the job – is it open, with your project?"))
                raise ApiError(_("After Effects didn't take the job. Start the bridge there once: File > Scripts > "
                                 "Run Script File > Documents\\Claude-AE\\claude_bridge.jsx"))
            if took is not None and now - took > 900:
                raise ApiError(_("After Effects took too long."))
            if took is None:
                setp(0.03 + 0.1 * min(1.0, (now - t0) / wait), _("Waiting for After Effects …"))
            else:
                setp(min(0.95, 0.15 + 0.8 * (1 - 1 / (1 + (now - took) / 20.0))),
                     _("After Effects is rendering …") if render else _("Opening in After Effects …"))
            time.sleep(0.4)
        if not res.get("ok"):
            raise ApiError(_("After Effects: {error}").format(error=res.get("fehler") or "?"))
        if res.get("vorlage_datei"):
            self.cfg["ae_template"] = res["vorlage_datei"]
        if res.get("vorlage_komp"):
            self.cfg["ae_template_comp"] = res["vorlage_komp"]
        if res.get("geoeffnet"):
            if title:
                aefertig.merken(self.cfg, title)
            self.save()
            return {"opened": True, "comp": res.get("komp") or title or name, "title": title or "", "no_title": not title}
        out = res.get("file") or ""
        if not os.path.isfile(out):
            raise ApiError(_("After Effects: {error}").format(error=out or "?"))
        if title:
            aefertig.merken(self.cfg, title)
        self.save()
        if self.server:
            self.server.allow(os.path.dirname(out))
        return {"file": out, "url": self.media(out), "name": os.path.basename(out), "folder": os.path.dirname(out),
                "title": title or "", "no_title": not title}

    # ================================================================ Facecams (passende Reaktion zum Meme)
    def _facecam_lib(self):
        lib = facefind.load(self.cfg)
        if lib["found"] and self.server:
            self.server.allow(lib["folder"])
        return lib

    def api_facecams(self):
        """Die eigene Facecam-Sammlung (Ordner mit _index.json)."""
        lib = self._facecam_lib()
        for it in lib["items"]:
            it["url"] = self.media(it["path"])
            it["thumb_url"] = self.media(it["thumb"]) if it.get("thumb") else None
        return lib

    def api_facecams_folder(self):
        """Ordner der Sammlung selbst waehlen."""
        res = self._dialog("folder")
        if not res:
            return None
        self.cfg["facecam_dir"] = res[0]
        self.save()
        return self.api_facecams()

    def api_meme_pick(self):
        files = self._dialog("open", ("Videos (*.mp4;*.mov;*.mkv;*.webm;*.m4v;*.avi;*.gif)", "All files (*.*)"))
        return files[0] if files else None

    def api_meme_analyze(self, path):
        """Meme untersuchen und passende Facecams vorschlagen (laeuft als Task)."""
        if not path or not os.path.isfile(path):
            raise ApiError(_("File no longer exists"))
        if not facefind.is_video(path):
            raise ApiError(_("That's not a video file."))
        if self.server:
            self.server.allow(os.path.dirname(os.path.abspath(path)))

        def work(t):
            meme = facefind.analyze(path, lambda p, label: t.set(p * 0.75, label))
            lib = self._facecam_lib()
            ranked, sug = facefind.suggest(lib["items"], meme)
            meme.update({"path": path, "url": self.media(path), "name": os.path.splitext(os.path.basename(path))[0]})
            past = []
            try:
                hits = pastshorts.find_all(self.cfg, path, lambda p, label: t.set(0.75 + p * 0.2, label))
                for hit in hits[:2]:
                    item = self._past_facecam(hit, meme, lib, ranked)
                    if item:
                        past.append(item)
            except Exception as ex:  # noqa - die Erkennung ist ein Zusatz, das Meme bleibt nutzbar
                sys.stderr.write(f"pastshorts: {ex!r}\n")
            sug = [{"id": it["id"], "cat": it["cat"], "score": 9.9, "past": True, **it.pop("place")} for it in past] + sug
            return {"meme": meme, "ranked": ranked, "suggestions": sug, "past": past}
        return self.task("meme", work, _("Looking at the meme …"))

    def _past_facecam(self, hit, meme, lib, ranked):
        """Facecam aus dem fertigen Short, in dem das Meme schon steckt - so lang und so gelegt wie damals."""
        sh, off = hit["short"], hit["offset"]
        box = pastshorts.facecam_box(sh["path"], sh["dur"])
        if not box:
            return None
        start = max(0.0, off)
        end = min(sh["dur"], off + meme["duration"])
        if end - start < 0.5:
            return None
        base = lib["folder"] if lib.get("found") else os.path.join(config_dir(), "pastshorts")
        name = pastshorts.safe_name(sh["name"])
        out = os.path.join(base, pastshorts.OUT_FOLDER, name + ".mp4")
        stamp = os.path.join(config_dir(), "pastshorts", "cut_" + hashlib.sha1(out.lower().encode("utf-8", "replace")).hexdigest()[:16] + ".json")
        want = {"src": sh["path"], "size": os.path.getsize(sh["path"]), "start": round(start, 2), "end": round(end, 2), "box": list(box)}
        have = None
        try:
            with open(stamp, encoding="utf-8") as f:
                have = json.load(f)
        except (OSError, ValueError):
            pass
        if have != want or not os.path.isfile(out):
            pastshorts.cut_facecam(sh["path"], box, start, end - start, out)
            thumb = os.path.join(config_dir(), "pastshorts", os.path.basename(stamp)[:-5] + ".jpg")
            pastshorts.thumbnail(out, thumb, (end - start) / 2)
            with open(stamp, "w", encoding="utf-8") as f:
                json.dump(want, f)
        thumb = os.path.join(config_dir(), "pastshorts", os.path.basename(stamp)[:-5] + ".jpg")
        if self.server:
            self.server.allow(os.path.dirname(out))
        cat = ranked[0]["cat"] if ranked else "zuschauen"
        return {
            "id": "short:" + name, "path": out, "url": self.media(out),
            "thumb": thumb if os.path.isfile(thumb) else None,
            "thumb_url": self.media(thumb) if os.path.isfile(thumb) else None,
            "cat": cat, "folder": pastshorts.OUT_FOLDER, "name": sh["name"], "desc": "", "says": "", "stars": 3,
            "dur": round(end - start, 2), "w": box[2], "h": box[3], "peak": None, "sound": "short", "tags": [],
            "source": sh["name"], "past": {"short": sh["name"], "offset": round(off, 2), "hits": hit["hits"]},
            "place": {"at": round(start - off, 2), "from": 0.0, "hit": None},
        }

    def api_pastshorts_warm(self):
        """Fingerabdruecke der fertigen Shorts schon mal im Hintergrund vorbereiten."""
        pastshorts.warm(self.cfg)
        return {"folders": pastshorts.folders(self.cfg)}

    def on_files_dropped(self, paths):
        """Datei(en) ins Fenster gezogen (von pywebview mit vollem Pfad)."""
        vids = [p for p in paths if p and facefind.is_video(p) and os.path.isfile(p)]
        if vids:
            self.emit("meme_drop", {"path": vids[0]})

    # ================================================================ Auto-Clips
    def api_autoclips(self, on=None, folder=None):
        """Auto-Clips ein/aus und Ordner. Ohne Ordner: Videos/Snipload Auto-Clips."""
        if folder is not None:
            self.cfg["autoclips_dir"] = folder or None
        if on is not None:
            self.cfg["autoclips"] = bool(on)
        if self.cfg.get("autoclips") and not self.cfg.get("autoclips_dir"):
            vids = os.path.join(os.path.expanduser("~"), "Videos")
            self.cfg["autoclips_dir"] = os.path.join(vids if os.path.isdir(vids) else os.path.expanduser("~"),
                                                     "Snipload Auto-Clips")
        d = self.cfg.get("autoclips_dir")
        if self.cfg.get("autoclips") and d:
            try:
                os.makedirs(os.path.join(d, autoclips.JOBS_DIR), exist_ok=True)
            except OSError as ex:
                raise ApiError(str(ex))
            if self.server:
                self.server.allow(d)
        self.save()
        return self._autoclips_state()

    def _autoclips_state(self):
        return {"on": bool(self.cfg.get("autoclips")), "folder": self.cfg.get("autoclips_dir"),
                "active": sum(1 for j in self.queue.jobs if getattr(j, "auto", False) and j.active)}

    def api_autoclips_state(self):
        return self._autoclips_state()

    def api_autoclips_pick(self):
        """Ordner waehlen – damit ist Auto-Clips auch gleich an."""
        res = self._dialog("folder")
        if res:
            return self.api_autoclips(on=True, folder=res[0])
        return None

    def api_autoclips_open(self):
        d = self.cfg.get("autoclips_dir")
        if not d or not os.path.isdir(d):
            raise ApiError(_("The folder doesn't exist."))
        if IS_WIN:
            os.startfile(d)  # noqa
        else:
            subprocess.Popen(["xdg-open", d])
        return True

    # ================================================================ Bibliothek
    def api_library(self):
        out = []
        for h in self.cfg.get("history") or []:
            f = h.get("file")
            exists = bool(f and os.path.exists(f))
            if exists and self.server:
                self.server.allow(os.path.dirname(f))
            out.append(dict(h, exists=exists, file_url=self.media(f) if exists else None,
                            thumb_url=self.media(h["thumb"]) if h.get("thumb") and os.path.exists(h["thumb"]) else None))
        return out

    def api_library_remove(self, file, delete_file=False):
        hist = self.cfg.get("history") or []
        self.cfg["history"] = [h for h in hist if h.get("file") != file]
        self.save()
        if delete_file and file and os.path.isfile(file):
            try:
                os.remove(file)
            except OSError as ex:
                raise ApiError(str(ex))
        return True

    def api_library_clear(self):
        self.cfg["history"] = []
        self.save()
        return True

    def api_open_file(self, path):
        if not path or not os.path.exists(path):
            raise ApiError(_("File no longer exists"))
        if IS_WIN:
            os.startfile(path)  # noqa
        else:
            subprocess.Popen(["xdg-open", path])
        return True

    def api_reveal(self, path):
        if not path or not os.path.exists(path):
            raise ApiError(_("File no longer exists"))
        editors.reveal(path)
        return True

    def api_copy_file(self, path=None, paths=None):
        files = [p for p in (paths or ([path] if path else [])) if p]
        if not files:
            raise ApiError(_("File no longer exists"))
        return editors.copy_files_to_clipboard(files)

    # ================================================================ Schnittprogramme
    def _editors(self):
        return editors.detect(self.cfg.get("custom_editors") or [])

    def api_editors(self):
        return {"editors": self._editors(), "premiere_bridge": editors.premiere_bridge_installed()}

    def _send_to_editor(self, editor_id, files, mode=None):
        ed = next((e for e in self._editors() if e["id"] == editor_id), None)
        if not ed:
            raise ApiError(_("This program wasn't found on your PC."))
        res = editors.send(ed, files, mode or (self.cfg.get("premiere_mode") if ed["kind"] == "premiere" else None))
        if ed["kind"] == "premiere":
            msg = _("Sent to Premiere Pro – it appears in the “Snipload” bin of your open project.")
            if res.get("first"):
                msg = _("Premiere integration installed. Restart Premiere once – after that clips arrive automatically.")
            self.toast(msg, "success")
        elif ed["kind"] == "aftereffects":
            self.toast(_("Importing into After Effects…"), "success")
        elif res.get("clipboard"):
            self.toast(_("{name} opened – the clip is in your clipboard: press Ctrl+V in the media panel.").format(
                name=ed["name"]), "info")
        return res

    def api_send_to_editor(self, editor, files, mode=None):
        return self._send_to_editor(editor, files, mode)

    def api_add_editor(self):
        files = self._dialog("open", ("Programs (*.exe)",))
        if not files:
            return None
        custom = self.cfg.get("custom_editors") or []
        custom.append({"id": f"custom{int(time.time())}", "name": os.path.splitext(os.path.basename(files[0]))[0],
                       "path": files[0]})
        self.cfg["custom_editors"] = custom
        self.save()
        return self._editors()

    def api_remove_editor(self, id):
        self.cfg["custom_editors"] = [c for c in self.cfg.get("custom_editors") or [] if c.get("id") != id]
        self.save()
        return self._editors()

    def api_install_premiere_bridge(self):
        editors.install_premiere_bridge()
        return True

    # ================================================================ Werkzeuge
    def api_tools_status(self):
        st = {"ytdlp": tools.ytdlp_version(), "ffmpeg": tools.ffmpeg_version()}
        st["ytdlp_age"] = tools.version_age_days(st.get("ytdlp") or "")
        st["whisper"] = captions.status()
        st["upscale"] = upscale.status()
        self.emit("tools", st)
        age = st["ytdlp_age"]
        if st.get("ytdlp") and age is not None and age > 7:
            last = self.cfg.get("_ytdlp_auto_at") or 0
            if time.time() - last > 20 * 3600 and not any(j.status == Job.RUNNING for j in self.queue.jobs):
                self.cfg["_ytdlp_auto_at"] = time.time()
                self.save()
                self.api_update_ytdlp(silent=True)
        if not st.get("ytdlp") or not st.get("ffmpeg"):
            self.emit("tools_missing", [n for n, k in (("yt-dlp", "ytdlp"), ("ffmpeg", "ffmpeg")) if not st.get(k)])
        return st

    def api_install_tools(self, names):
        def work(t):
            failed = tools.install(names, lambda n, f: t.set(f, _("Downloading {names} … {value:.0f} %").format(
                names=n, value=f * 100)))
            st = self.api_tools_status()
            if failed:
                raise ApiError(_("Couldn't download {names}. Check your internet connection and try again.").format(
                    names=" & ".join(failed)))
            return st
        return self.task("install", work, _("Installing {names} …").format(names=" & ".join(names)))

    def api_update_ytdlp(self, silent=False):
        def work(t):
            t.set(0.1, _("Updating yt-dlp …"))
            before, after = tools.update_ytdlp()
            st = self.api_tools_status()
            if after and before != after:
                self.toast(_("yt-dlp updated: {before} → {after}").format(before=before, after=after), "success")
            elif not silent:
                self.toast(_("yt-dlp is already the latest version ({after}).").format(after=after), "info")
            return st
        return self.task("ytdlp", work, _("Updating yt-dlp …"))

    def api_install_whisper(self, model="balanced"):
        def work(t):
            if not captions.whisper_exe():
                captions.install_whisper(lambda f: t.set(0.1 * f, _("Downloading the AI speech engine…")))
            captions.install_model(model, lambda f: t.set(0.1 + 0.9 * f, _("Downloading the AI model ({mb} MB, only once)…").format(
                mb=captions.MODELS.get(model, captions.MODELS["balanced"])[1])))
            return captions.status()
        return self.task("whisper", work, _("Downloading the AI speech engine…"))

    def api_install_esrgan(self):
        def work(t):
            upscale.install_esrgan(lambda f: t.set(f, _("Downloading the AI upscaler…")))
            return upscale.status()
        return self.task("esrgan", work, _("Downloading the AI upscaler…"))

    # ================================================================ Updates
    def _busy(self):
        """Laeuft gerade etwas, das ein Neustart abbrechen wuerde?"""
        return bool(self.blender.now) or any(j.active for j in self.queue.jobs) or any(t.status == "running" and not t.cancelled for t in list(self.tasks.values()))

    def _install_soon(self):
        """Das Update liegt bereit: warten, bis nichts mehr laeuft, dann zaehlt die Oberflaeche kurz herunter und startet neu.
        Hat der Nutzer selbst nach Updates gesucht, geht es sofort los. "Nicht jetzt" = beim Schliessen."""
        ver = (self.upd.get("info") or {}).get("version")
        if self.upd.get("direct") and self._busy():
            self.toast(_("Snipload {v} is ready and installs itself as soon as nothing is running.").format(v=ver), "info")
        while self.upd.get("state") == "ready" and (self.upd.get("info") or {}).get("version") == ver and self.upd.get("later") != ver:
            if self._busy():
                time.sleep(5)
                continue
            self.emit("update_go", {"version": ver, "secs": 2 if self.upd.get("direct") else 10})
            time.sleep(20)

    def api_update_later(self):
        self.upd["later"] = (self.upd.get("info") or {}).get("version")
        return True

    def api_update_check(self, silent=False):
        if not silent:
            self.upd["direct"] = True
            if self.upd.get("state") == "ready":           # liegt schon bereit
                self.upd["later"] = None
                threading.Thread(target=self._install_soon, daemon=True).start()
                return self._upd_public()
        self.upd.update(state="checking", error=None)
        self.emit("update", self._upd_public())
        try:
            info = updater.check()
            self.upd.update(state="available" if info else "current", info=info, checked_at=time.time())
        except updater.UpdateError as ex:
            self.upd.update(state="error", error=str(ex))
        self.emit("update", self._upd_public())
        if self.upd["state"] == "available" and (not silent or self.cfg.get("auto_update", True)) and updater.can_self_update():
            self.api_update_download()
        return self._upd_public()

    def _upd_public(self):
        info = self.upd.get("info") or {}
        return {"state": self.upd["state"], "version": info.get("version"), "notes": info.get("notes"),
                "progress": self.upd.get("progress", 0), "error": self.upd.get("error"),
                "current": updater.current_version(), "page": info.get("page")}

    def api_update_download(self):
        info = self.upd.get("info")
        if not info or self.upd["state"] in ("downloading", "ready"):
            return self._upd_public()
        if not updater.can_self_update():
            webbrowser.open(info.get("page") or f"https://github.com/{updater.REPO}/releases/latest")
            return self._upd_public()
        self.upd.update(state="downloading", progress=0.0)

        def prog(f):
            self.upd["progress"] = f
            self.emit("update", self._upd_public())

        def work():
            try:
                self.upd["path"] = updater.download(info, prog)
                self.upd["state"] = "ready"
                threading.Thread(target=self._install_soon, daemon=True).start()
            except updater.UpdateError as ex:
                self.upd.update(state="error", error=str(ex))
            self.emit("update", self._upd_public())
        threading.Thread(target=work, daemon=True).start()
        return self._upd_public()

    def api_update_restart(self, page=None):
        path = self.upd.get("path")
        if not path:
            raise ApiError("no update")
        for j in self.queue.jobs:
            if j.active:
                j.cancel()
        self.cfg["_updated_to"] = (self.upd.get("info") or {}).get("version")
        self.cfg["_page"] = str(page or "")[:20] or None        # nach dem Neustart wieder dieselbe Seite
        self.save()
        updater.install(path, restart=True)
        self._close_window()
        return True

    # ================================================================ Fenster
    def _dialog(self, kind, file_types=()):
        if not self.window:
            return None
        import webview
        dt = {"open": webview.FileDialog.OPEN, "folder": webview.FileDialog.FOLDER}[kind]
        try:
            res = self.window.create_file_dialog(dt, directory=self.cfg.get("folder") or "", file_types=file_types)
        except Exception:
            res = self.window.create_file_dialog(dt, directory=self.cfg.get("folder") or "")
        return list(res) if res else None

    def api_pick_folder(self):
        res = self._dialog("folder")
        if res:
            self.cfg["folder"] = res[0]
            self.save()
            if self.server:
                self.server.allow(res[0])
            return res[0]
        return None

    def api_open_url(self, url):
        if url and re.match(r"^https?://", url):
            webbrowser.open(url)
        return True

    def api_restart(self):
        """Neustart (z. B. nach Sprachwechsel)."""
        flags = 0
        if IS_WIN:
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        cmd = [sys.executable] if getattr(sys, "frozen", False) else [sys.executable, os.path.abspath(sys.argv[0])]
        subprocess.Popen(cmd, creationflags=flags, close_fds=True, env=clean_env(), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._close_window()
        return True

    def api_quit(self, force=False):
        self.quit_ok = True
        for j in self.queue.jobs:
            if j.active:
                j.cancel()
        self._close_window()
        return True

    def _close_window(self):
        self.quit_ok = True
        if self.window:
            threading.Timer(0.3, self.window.destroy).start()

    def on_closing(self):
        """Fenster soll schliessen: bei laufenden Exporten erst fragen (Dialog in der Oberflaeche)."""
        if self.quit_ok:
            return True
        active = [j for j in self.queue.jobs if j.active]
        if active:
            self.emit("confirm_quit", {"count": len(active)})
            return False
        if self.upd.get("state") == "ready" and self.upd.get("path"):
            try:
                updater.install(self.upd["path"], restart=False)
            except Exception:
                pass
        return True
