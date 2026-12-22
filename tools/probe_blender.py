"""Probe der Blender-Werkstatt mit einem echten Blender (laeuft im CI auf Windows): python tools/probe_blender.py <blender.exe> <arbeitsordner>"""
import json, os, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from snipload import blenderwerk, stories, tools

if not tools.find_tool("ffmpeg"):
    tools.download_ffmpeg()
exe, base = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
stories.base_dir = lambda cfg: base
blenderwerk.find_blender = lambda: exe
d = blenderwerk.folder({}); os.makedirs(d, exist_ok=True)
fertig = sys.argv[3] if len(sys.argv) > 3 else None
if fertig:
    import shutil
    shutil.copy(fertig, os.path.join(d, "probe.blend"))
else:
    # kleine Szene mit Bewegung und einem eingebetteten Skript, das NICHT laufen darf
    boese = "import os; open(%r, 'w').close()" % os.path.join(d, "BOESE")
    code = ("import bpy; o=bpy.data.objects['Cube']; o.keyframe_insert('location',frame=1); o.location.x=3; o.keyframe_insert('location',frame=5)\n"
            "x=bpy.data.texts.new('boese.py'); x.write(%r); x.use_module=True\n"
            "bpy.ops.wm.save_as_mainfile(filepath=%r)\n" % (boese, os.path.join(d, "probe.blend")))
    mach = os.path.join(base, "mach.py")
    open(mach, "w", encoding="utf-8").write(code)
    subprocess.run([exe, "-b", "--factory-startup", "-P", mach], check=True, stdout=subprocess.DEVNULL)
seen = []
w = blenderwerk.Werkstatt({}, lambda k, v: seen.append(v and (v["stand"], v["bild"])))


def job(**kw):
    json.dump(dict({"titel": "Probe", "w": 90, "h": 160, "spp": 4, "fps": 30}, **kw), open(os.path.join(d, "probe.json"), "w"))
    for name, j in w.waiting():
        t = time.time(); w.run(name, j)
        st = json.load(open(os.path.join(d, name + ".stand.json"), encoding="utf-8"))
        print(json.dumps(st, ensure_ascii=False), "%.1f s" % (time.time() - t), flush=True)
        return st


a = job(id="a", von=1, bis=5)
assert a["stand"] == "fertig" and os.path.getsize(os.path.join(d, "probe.mp4")) > 500, a
assert not w.waiting(), "fertiger Auftrag kommt noch mal dran"
b = job(id="b", von=3, bis=3)
assert b["stand"] == "fertig" and os.path.getsize(os.path.join(d, "probe.png")) > 200, b
assert not os.path.exists(os.path.join(d, "BOESE")), "Skript aus der .blend ist gelaufen!"
print("Ablauf:", seen)
print("BLENDER-PROBE OK")
