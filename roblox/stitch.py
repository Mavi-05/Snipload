# Mehrere Aufnahme-Stuecke an den Blitz-Enden ausrichten, auf 9:16 schneiden und zu einer Aufnahme verbinden.
# Aufruf: stitch.py out.mp4 total video1 start1 video2 start2 video3 start3
#   start darf "18@20" sein: ab 18 aufgenommen (Vorlauf, damit Licht und Schatten fertig sind), benutzt ab 20
import subprocess, sys, os
out, total = sys.argv[1], float(sys.argv[2])
def _st(a):
    rec, _, use = a.partition("@")
    return float(use or rec), float(use or rec) - float(rec)
parts = [(sys.argv[i], *_st(sys.argv[i + 1])) for i in range(3, len(sys.argv), 2)]
def flash_end(f):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-t", "45", "-i", f, "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    n = len(raw) // 2304
    last = None; inrun = False
    for i in range(n):
        fr = raw[i * 2304:(i + 1) * 2304]
        white = sum(fr) / 2304 > 245 and min(fr) > 200
        if white:
            inrun = True; last = i
        elif inrun:
            break
    return (last + 1) / 30.0 if last is not None else 0.0
tmp = []
for k, (f, start, lead) in enumerate(parts):
    end = parts[k + 1][1] if k + 1 < len(parts) else total
    sync = flash_end(f) + lead
    seg = f"/tmp/stitch_{k}.mp4"
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{sync:.3f}", "-i", f, "-t", f"{end - start:.3f}",
           "-vf", "crop=ih*9/16:ih:(iw-ih*9/16)/2:0,scale=1080:1920:flags=lanczos,fps=30,format=yuv420p",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-an", seg]
    subprocess.run(cmd, check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", seg], capture_output=True, text=True).stdout)
    print(f"Stueck {k}: sync {sync:.3f}  {start:.3f} -> {end:.3f}  ({end - start:.3f} s, Datei {dur:.3f} s)")
    tmp.append(seg)
lst = "/tmp/stitch_list.txt"
open(lst, "w").write("".join(f"file '{p}'\n" for p in tmp))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out], check=True)
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout)
print("fertig", out, f"{dur:.3f} s", os.path.getsize(out) // 1024, "KB")
