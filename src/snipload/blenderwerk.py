"""Blender-Werkstatt: rendert Roblox-Stories auf der Grafikkarte dieses PCs mit dem installierten Blender.

Auftraege liegen als <name>.blend + <name>.json in "Roblox Stories/_studio/render". Snipload startet Blender unsichtbar im
Hintergrund (niedrige Prioritaet), schreibt den Stand nach <name>.stand.json und das Ergebnis nach <name>.mp4 (oder .png bei
einem einzelnen Bild). Gerendert wird nur mit dem festen Skript hier unten: ein Auftrag bringt Szene und Zahlen mit, keinen
Code - Skripte, die in einer .blend stecken, fuehrt Blender nicht aus (-Y).
"""
import glob
import json
import os
import re
import subprocess
import tempfile
import threading
import time

from . import stories, tools
from .util import BELOW_NORMAL, IS_WIN, NO_WINDOW, clean_env

SKRIPT = r'''
import bpy, json, sys, time
a = json.loads(sys.argv[sys.argv.index("--") + 1])
sc = bpy.context.scene; r = sc.render; cy = sc.cycles
r.engine = "CYCLES"
geraet, prefs = "CPU", bpy.context.preferences.addons["cycles"].preferences
if a.get("gpu", True):
    for typ in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = typ
            prefs.refresh_devices()
        except Exception:
            continue
        gut = [d for d in prefs.devices if d.type == typ]
        if gut:
            for d in prefs.devices:
                d.use = d.type == typ
            geraet = typ + " " + gut[0].name
            break
if geraet != "CPU":
    cy.device = "GPU"
    if geraet.startswith("OPTIX") and cy.use_denoising:
        try:
            cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_use_gpu = True
        except Exception:
            pass
print("SNIP_GERAET " + geraet, flush=True)
if a.get("w"): r.resolution_x, r.resolution_y, r.resolution_percentage = int(a["w"]), int(a["h"]), 100
if a.get("spp"): cy.samples = int(a["spp"])
r.use_persistent_data = True
r.use_file_extension = True; r.use_overwrite = False; r.use_placeholder = False
r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.image_settings.compression = 15
r.filepath = a["bilder"]
sc.frame_start, sc.frame_end, sc.frame_step = int(a["von"]), int(a["bis"]), int(a.get("schritt", 1))
t = [time.time()]
def fertig(s, *_):
    print("SNIP_BILD %d %.2f" % (s.frame_current, time.time() - t[0]), flush=True); t[0] = time.time()
bpy.app.handlers.render_write.append(fertig)
bpy.ops.render.render(animation=True)
print("SNIP_FERTIG", flush=True)
'''

NAME = re.compile(r"^[\w-]{1,60}$")


def folder(cfg):
    return os.path.join(stories.base_dir(cfg), "_studio", "render")


def find_blender():
    """neueste installierte blender.exe (Setup-Ordner, Steam) oder None"""
    if not IS_WIN:
        import shutil
        return shutil.which("blender")
    hits = []
    for root in filter(None, (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432"))):
        hits += glob.glob(os.path.join(root, "Blender Foundation", "Blender *", "blender.exe"))
    hits.sort(key=lambda p: [int(x) for x in re.findall(r"\d+", os.path.basename(os.path.dirname(p)))], reverse=True)
    if hits:
        return hits[0]
    steam = os.path.join(os.environ.get("ProgramFiles(x86)") or "", "Steam", "steamapps", "common", "Blender", "blender.exe")
    return steam if os.path.isfile(steam) else None


def _read(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _write(p, d):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _number(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


class Werkstatt:
    def __init__(self, cfg, emit=lambda *a: None, ruhe=lambda: False):
        self.cfg, self.emit, self.ruhe = cfg, emit, ruhe      # ruhe(): gerade wird etwas anderes gemacht -> spaeter
        self.now = None                                       # Stand des laufenden Auftrags
        self.proc = None
        self.stop = False
        self.zu = False                                       # Snipload geht zu

    def start(self):
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.zu:
            try:
                for name, job in self.waiting():
                    if self.ruhe():
                        break
                    self.run(name, job)
            except Exception:  # noqa - beim naechsten Mal wieder
                self.now = None
            time.sleep(10)

    def waiting(self):
        """offene Auftraege, der aelteste zuerst"""
        d, out = folder(self.cfg), []
        for p in glob.glob(os.path.join(glob.escape(d), "*.json")):
            name = os.path.basename(p)[:-5]
            if not NAME.match(name):
                continue
            job = _read(p)
            if not isinstance(job, dict) or not job.get("id") or not os.path.isfile(os.path.join(d, name + ".blend")):
                continue
            done = _read(os.path.join(d, name + ".stand.json")) or {}
            if done.get("id") == job["id"] and done.get("stand") in ("fertig", "fehler", "angehalten"):
                continue
            out.append((os.path.getmtime(p), name, job))
        return [(n, j) for _, n, j in sorted(out, key=lambda x: x[:2])]

    def state(self):
        n = self.now
        return dict(n) if n else None

    def cancel(self):
        self.stop = True
        p = self.proc
        if p and p.poll() is None:
            p.terminate()

    def close(self):
        """Snipload geht zu: Blender mit beenden. Die fertigen Bilder bleiben, beim naechsten Start geht es dort weiter."""
        self.zu = True
        p = self.proc
        if p and p.poll() is None:
            p.kill()

    def _say(self, name, **kw):
        self.now.update(kw)
        _write(os.path.join(folder(self.cfg), name + ".stand.json"), dict(self.now, zeit=int(time.time())))
        self.emit("blender", self.state())

    def run(self, name, job):
        d = folder(self.cfg)
        von = _number(job.get("von"), 0, 100000, 1)
        bis = _number(job.get("bis"), von, 100000, von)
        step = _number(job.get("schritt"), 1, 100, 1)
        n = (bis - von) // step + 1
        self.stop = False
        self.now = {"id": job["id"], "name": name, "titel": str(job.get("titel") or name)[:80], "stand": "startet", "bild": 0, "bilder": n}
        exe = find_blender()
        if not exe:
            self._say(name, stand="fehler", fehler="Blender ist nicht installiert")
            self.now = None
            return
        jid = re.sub(r"[^\w-]", "", str(job["id"]))[:40] or "x"
        pics = os.path.join(d, "bilder", f"{name}-{jid}")
        os.makedirs(pics, exist_ok=True)
        have = len(glob.glob(os.path.join(glob.escape(pics), "*.png")))
        args = {"bilder": os.path.join(pics, "b_####"), "von": von, "bis": bis, "schritt": step, "gpu": job.get("gpu") is not False}
        if job.get("w") and job.get("h"):
            args.update(w=_number(job["w"], 16, 4096, 1080), h=_number(job["h"], 16, 4096, 1920))
        if job.get("spp"):
            args["spp"] = _number(job["spp"], 1, 4096, 64)
        fd, script = tempfile.mkstemp(suffix=".py", prefix="snipload_blender_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(SKRIPT)
        cmd = [exe, "-b", "-noaudio", "-Y", "--factory-startup", os.path.join(d, name + ".blend"), "-P", script, "--", json.dumps(args)]
        self._say(name, stand="startet", bild=have, blender=os.path.basename(os.path.dirname(exe)))
        t0, last, tail, ok, times = time.time(), 0, [], False, []
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True,
                                         encoding="utf-8", errors="replace", env=clean_env(), creationflags=NO_WINDOW | BELOW_NORMAL)
            for line in self.proc.stdout:
                line = line.strip()
                if line.startswith("SNIP_GERAET "):
                    self._say(name, stand="rendert", geraet=line[12:])
                elif line.startswith("SNIP_BILD "):
                    times.append(float(line.split()[2])); have += 1
                    avg = sum(times[-12:]) / len(times[-12:])
                    if time.time() - last > 3 or have >= n:
                        last = time.time()
                        self._say(name, stand="rendert", bild=min(have, n), je_bild=round(avg, 2), rest=int(avg * max(0, n - have)))
                elif line == "SNIP_FERTIG":
                    ok = True
                elif line:
                    tail = (tail + [line])[-25:]
            self.proc.wait()
        finally:
            self.proc = None
            try:
                os.remove(script)
            except OSError:
                pass
        if self.zu:
            return
        if self.stop:
            self._say(name, stand="angehalten")
        elif not ok:
            self._say(name, stand="fehler", fehler="\n".join(tail)[-1800:])
        else:
            try:
                out = self._finish(name, job, pics, von, n)
                self._say(name, stand="fertig", bild=n, rest=0, datei=out, dauer=int(time.time() - t0))
            except Exception as ex:  # noqa
                self._say(name, stand="fehler", fehler=str(ex)[-1800:])
        self.now = None
        self.emit("blender", None)

    def _finish(self, name, job, pics, von, n):
        """Bilder -> <name>.mp4 (hohe Qualitaet, ohne Ton) oder <name>.png bei einem einzelnen Bild"""
        d = folder(self.cfg)
        files = sorted(glob.glob(os.path.join(glob.escape(pics), "*.png")))
        if len(files) < n:
            raise RuntimeError(f"nur {len(files)} von {n} Bildern da")
        if n == 1:
            out = os.path.join(d, name + ".png")
            os.replace(files[0], out)
        else:
            out, tmp = os.path.join(d, name + ".mp4"), os.path.join(d, name + ".teil.mp4")
            lst = os.path.join(pics, "liste.txt")
            fps = _number(job.get("fps"), 1, 120, 30)
            with open(lst, "w", encoding="utf-8") as f:
                f.writelines("file '%s'\nduration %.6f\n" % (os.path.basename(x), 1 / fps) for x in files)
            p = subprocess.run([tools.find_tool("ffmpeg") or "ffmpeg", "-y", "-v", "error", "-r", str(fps), "-f", "concat", "-safe", "0", "-i", lst,
                                "-r", str(fps), "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL,
                               creationflags=NO_WINDOW | BELOW_NORMAL, env=clean_env())
            if p.returncode:
                raise RuntimeError(p.stderr[-800:])
            os.replace(tmp, out)
        for x in files + [os.path.join(pics, "liste.txt")]:       # nur die eigenen Zwischenbilder dieses Auftrags
            try:
                os.remove(x)
            except OSError:
                pass
        try:
            os.rmdir(pics)
        except OSError:
            pass
        return os.path.basename(out)
