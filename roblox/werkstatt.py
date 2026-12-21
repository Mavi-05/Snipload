"""Werkstatt: alles, was Claude zwischen Text und fertigem Video braucht (Ablauf: docs/roblox-video-machen.md).

  python3 roblox/werkstatt.py start   <id> <gestagter Ordner "Roblox Stories">     Stimme, Wortzeiten und Geraeusche holen
  python3 roblox/werkstatt.py woerter <id>                                         Zeilen mit Wortzeiten (fuer Beats und Kamera)
  python3 roblox/werkstatt.py bauen   <id> <nr> <grund.rbxlx> <set_x.luau> [...]   Zeitleiste + Place-Datei
  python3 roblox/werkstatt.py bilder  <id> <nr>                                    Luau: je Einstellung ein Standbild (max. 34 je Aufnahme)
  python3 roblox/werkstatt.py stills  <aufnahme.mp4> <bogen.jpg>                   Bogen aus der Standbild-Aufnahme
  python3 roblox/werkstatt.py teile   <id>                                         Luau + Zeiten fuer die Aufnahme in Stuecken
  python3 roblox/werkstatt.py bogen   <id> <nr> <aufnahme.mp4> <start> <von> <bis> <bogen.jpg> [schritt]   alle 0,4 s ein Bild
  python3 roblox/werkstatt.py schnitt <id> <teil1.mp4> <start1> <teil2.mp4> <start2@ab> ...   verbinden, schneiden, pruefen

Arbeitsordner: $WERKSTATT oder /tmp/ws (base/<id> = Story-Ordner, wie ihn Snipload kennt)."""
import bisect
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "src")]
WS = os.environ.get("WERKSTATT") or "/tmp/ws"
BASE = os.path.join(WS, "base")
CFG = {"stories_dir": BASE, "story_watermark": ""}
PART, LEAD = 25.0, 2.0          # Stuecke zu 25 s, jedes 2 s frueher anfangen (Studio nimmt hoechstens 30 s auf)


def d(sid):
    return os.path.join(BASE, sid)


def tl_path(sid, nr):
    return os.path.join(WS, "%s-%s.json" % (sid, nr))


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def start(sid, src):
    os.makedirs(os.path.join(d(sid), "clips"), exist_ok=True)
    got = []
    for f in ("voice.mp3", "words.json", "timing.json", "tempo.json", "music.mp3"):
        p = os.path.join(src, sid, f)
        if os.path.isfile(p):
            shutil.copyfile(p, os.path.join(d(sid), f))
            got.append(f)
    snd = os.path.join(BASE, "sounds")
    os.makedirs(snd, exist_ok=True)
    for p in glob.glob(os.path.join(src, "sounds", "*.mp3")):
        shutil.copyfile(p, os.path.join(snd, os.path.basename(p)))
    print("geholt:", ", ".join(got) or "NICHTS", "|", len(os.listdir(snd)), "Geraeusche")
    if "words.json" not in got:
        sys.exit("words.json fehlt: Stimme zuerst in Snipload machen lassen")


def words(sid):
    return json.load(open(os.path.join(d(sid), "words.json"), encoding="utf-8"))


def woerter(sid):
    from snipload import stories as S
    w = words(sid)
    st = S.get(sid)
    for i, (who, _t) in enumerate(st["lines"]):
        print(i, who, "|", " ".join("%s@%.2f" % (x["w"], x["t0"]) for x in w if x.get("line") == i))
    print("Ende %.2f s" % max(x["t1"] for x in w))
    for r in st.get("regie") or []:
        print("REGIE", r)


def bauen(sid, nr, grund, *sets):
    out = tl_path(sid, nr)
    run([sys.executable, os.path.join(HERE, "timeline.py"), os.path.join(d(sid), "words.json"), sid, out])
    place = os.path.join(WS, sid + ".rbxlx")
    run([sys.executable, os.path.join(HERE, "make_place.py"), out, place, "--base", grund,
         *[s if os.path.isfile(s) else os.path.join(HERE, s) for s in sets]])
    import shots
    cams, _t = shots.times(json.load(open(out)))
    gaps = [b - a for a, b in zip(cams, cams[1:])]
    print(len(cams), "Einstellungen, im Schnitt %.2f s, laengste %.1f s bei %.1f s" % (sum(gaps) / len(gaps), max(gaps), cams[gaps.index(max(gaps))]),
          "| in den ersten 5,5 s:", sum(1 for c in cams if c < 5.5))


def bilder(sid, nr):
    import shots
    _c, ts = shots.times(json.load(open(tl_path(sid, nr))))
    for a in range(0, len(ts), 34):
        print("-- Aufnahme %d: Einstellungen %d-%d (Client, waehrend video_capture laeuft)" % (a // 34 + 1, a, min(len(ts), a + 34) - 1))
        print("""task.wait(0.8) local n = %d
for _, t in ipairs({%s}) do
	n += 1 game.ReplicatedStorage.StoryCommand.Value = ("still:%%.2f:%%d"):format(t, n) task.wait(0.8)
end
return "ok" """ % (100 + a, ", ".join("%.2f" % t for t in ts[a:a + 34])))


def _size(v, w, h):
    return ["-vf", "fps=20,crop=ih*9/16:ih,scale=%d:%d" % (w, h), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]


def stills(video, out):
    import numpy as np
    from PIL import Image, ImageDraw
    W, H, C = 225, 400, 8
    raw = run(["ffmpeg", "-loglevel", "error", "-i", video, *_size(video, W, H)], capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    flash = a.reshape(len(a), -1)[:, ::7].astype(np.float32).std(1) < 12           # einfarbig = Blitz zwischen zwei Standbildern
    ims, i = [], 0
    while i < len(a):
        if flash[i]:
            while i < len(a) and flash[i]:
                i += 1
            if i + 6 < len(a):
                ims.append(a[i + 6])
        else:
            i += 1
    sh = Image.new("RGB", (W * C, H * max(1, (len(ims) + C - 1) // C)))
    for k, x in enumerate(ims):
        im = Image.fromarray(x)
        ImageDraw.Draw(im).text((3, 3), str(k + 1), fill=(255, 0, 0))
        sh.paste(im, ((k % C) * W, (k // C) * H))
    sh.save(out, quality=86)
    print(len(ims), "Standbilder ->", out)


def teile(sid):
    total = max(x["t1"] for x in words(sid)) + 0.6
    a, k, args = 0.0, 0, []
    while a < total - 0.5:
        rec = a if k == 0 else a - LEAD
        end = min(total, a + PART)
        k += 1
        print("-- Stueck %d: aufgenommen ab %g, benutzt ab %g bis %g" % (k, rec, a, end))
        print('task.wait(0.8) game.ReplicatedStorage.StoryCommand.Value = "play:%g:%d" task.wait(%.1f) return "ok"' % (rec, 20 + k, end - rec + 1.0))
        args.append("teil%d.mp4 %s" % (k, "0" if k == 1 else "%g@%g" % (rec, a)))
        a = end
    print("-- danach: werkstatt.py schnitt", sid, " ".join(args))


def bogen(sid, nr, video, st, t0, t1, out, dt=0.4):
    from PIL import Image, ImageDraw
    import shots
    st, t0, t1, dt = float(st), float(t0), float(t1), float(dt)
    s = shots.flash_end(video)
    W, H, C = 150, 267, 12
    raw = run(["ffmpeg", "-loglevel", "error", "-ss", "%.3f" % (s + t0 - st), "-t", "%.3f" % (t1 - t0), "-i", video,
               "-vf", "fps=%.4f:round=near,crop=ih*9/16:ih,scale=%d:%d" % (1 / dt, W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
              capture_output=True).stdout
    k = len(raw) // (W * H * 3)
    cams = [c["t"] for c in json.load(open(tl_path(sid, nr)))["cues"] if "cam" in c]
    sh = Image.new("RGB", (W * C, H * max(1, (k + C - 1) // C)))
    for i in range(k):
        im = Image.frombytes("RGB", (W, H), raw[i * W * H * 3:(i + 1) * W * H * 3])
        t = t0 + i * dt
        ImageDraw.Draw(im).text((3, 3), "%.1f #%d" % (t, bisect.bisect_right(cams, t + 0.02) - 1), fill=(255, 255, 0))
        sh.paste(im, ((i % C) * W, (i // C) * H))
    sh.save(out, quality=85)
    print("Blitz-Ende %.2f s, %d Bilder ->" % (s, k), out)


def pegel(sid, video):
    """Stimme, Musik (Rest) und jedes Geraeusch im fertigen Ton messen"""
    import numpy as np
    from snipload import stories as S

    def dec(f):
        return np.frombuffer(run(["ffmpeg", "-loglevel", "error", "-i", f, "-vn", "-f", "f32le", "-ar", "48000", "-ac", "1", "-"],
                                 capture_output=True).stdout, np.float32)
    mix, v = dec(video), dec(os.path.join(d(sid), "voice.mp3"))
    n = 48000 * 20
    F, G = np.fft.rfft(mix[96000:96000 + n], 2 * n), np.fft.rfft(v[96000:96000 + n], 2 * n)
    lag = int(np.argmax(np.abs(np.fft.irfft(F * np.conj(G)))))
    lag = max(0, lag - 2 * n if lag > n else lag)
    m = min(len(mix) - lag, len(v))
    x, y = mix[lag:lag + m], v[:m]
    rest = x - float((x * y).sum() / (y * y).sum()) * y

    def db(z):
        return 20 * np.log10(np.sqrt((z ** 2).mean()) + 1e-9)
    w = words(sid)
    mask = np.zeros(m, bool)
    for q in w:
        mask[int(q["t0"] * 48000):int(q["t1"] * 48000)] = True
    a, b = db((x - rest)[mask]), db(rest)
    print("Stimme %.1f dB, Musik+Geraeusche %.1f dB -> %.1f dB Abstand (Ziel 11-14)" % (a, b, a - b))
    for t, f, g in S.sound_cues(CFG, S.get(sid), w):
        q = rest[int(t * 48000):int((t + .5) * 48000)]
        if len(q):
            print("  %.2f s %s (%+.0f dB): Spitze %.1f dB (Ziel -5 bis -18)" % (t, os.path.basename(f), g, 20 * np.log10(np.abs(q).max() + 1e-9)))


def schnitt(sid, *parts):
    from PIL import Image, ImageDraw
    from snipload import storycut
    total = max(x["t1"] for x in words(sid)) + 0.6
    clips = os.path.join(d(sid), "clips")
    os.makedirs(clips, exist_ok=True)
    run([sys.executable, os.path.join(HERE, "stitch.py"), os.path.join(clips, "take.mp4"), "%.3f" % total, *parts])
    json.dump({"sync": 0.0}, open(os.path.join(clips, "take.json"), "w"))
    out = storycut.cut(CFG, sid, allow_hw=False)
    pegel(sid, out)
    joints = [float(p.partition("@")[2] or p) for p in parts[3::2]]                # Bild vor und nach jeder Stossstelle
    ts = [t + o for t in joints for o in (-.04, .04)] + [total * k / 16 for k in range(16)]
    sh = Image.new("RGB", (225 * 8, 400 * ((len(ts) + 7) // 8)))
    for i, t in enumerate(ts):
        z = os.path.join(WS, "_z.jpg")
        run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "%.3f" % t, "-i", out, "-frames:v", "1", "-vf", "scale=225:400", z])
        im = Image.open(z).copy()
        ImageDraw.Draw(im).text((3, 3), "%.2f" % t, fill=(255, 255, 0))
        sh.paste(im, ((i % 8) * 225, (i // 8) * 400))
    p = os.path.join(WS, sid + "-kontrolle.jpg")
    sh.save(p, quality=88)
    print("FERTIG", out, "| Kontrollbogen", p)


if __name__ == "__main__":
    fn = {f.__name__: f for f in (start, woerter, bauen, bilder, stills, teile, bogen, schnitt, pegel)}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    if not fn:
        sys.exit(__doc__)
    fn(*sys.argv[2:])
