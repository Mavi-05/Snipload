# Eigene Musik (frech, Pizzicato + Klarinette + Holzklang) und Geraeusche fuer "glued-chair", alles selbst erzeugt
# Aufruf: python3 audio_school.py <ordner der Story> <ordner fuer Geraeusche> <Soundeffekte-Ordner> <sounds-Ordner vom PC>
import numpy as np, subprocess, sys
from scipy.signal import butter, sosfilt, fftconvolve
OUT, S, E, U = [a.rstrip("/") + "/" for a in sys.argv[1:5]]
SR = 44100; rng = np.random.default_rng(11)


def bp(x, lo, hi): return sosfilt(butter(2, [lo, hi], "bandpass", fs=SR, output="sos"), x)
def lp(x, f): return sosfilt(butter(2, f, "lowpass", fs=SR, output="sos"), x)
def hz(m): return 440 * 2 ** ((m - 69) / 12)


def wav(name, x, peak=.89):
    x = np.asarray(x, dtype=np.float64); x = x / np.abs(x).max() * peak
    if x.ndim == 1: x = np.stack([x, x], 1)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "f64le", "-ar", str(SR), "-ac", "2", "-i", "-", "-b:a", "192k", name],
                   input=x.tobytes(), check=True)


def dec(f):
    r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", f, "-f", "f64le", "-ar", str(SR), "-ac", "1", "-"], capture_output=True, check=True).stdout
    y = np.frombuffer(r).copy(); return y / np.abs(y).max()


# ---------------------------------------------------------------- Instrumente
def env(x, a, r, d):
    t = np.arange(len(x)) / SR; return x * np.minimum(1, t / a) * np.minimum(1, (d - t) / r)
def pizz(m, d=.5):
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return env(sum(np.sin(2 * np.pi * k * f * t) / k ** 1.2 * np.exp(-(5.5 + 2.4 * k) * t) for k in range(1, 9)), .003, .05, d)
def xyl(m, d=.4):
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return env(np.sin(2 * np.pi * f * t) * np.exp(-11 * t) + .4 * np.sin(2 * np.pi * 3.0 * f * t) * np.exp(-24 * t) + .15 * np.sin(2 * np.pi * 6.1 * f * t) * np.exp(-40 * t), .0015, .04, d)
def clar(m, d):
    t = np.arange(int(d * SR)) / SR; f = hz(m) * (1 + .004 * np.sin(2 * np.pi * 5.2 * t) * np.minimum(1, t / .3)); ph = 2 * np.pi * np.cumsum(f) / SR
    return env(np.sin(ph) + .42 * np.sin(3 * ph) + .2 * np.sin(5 * ph) + .07 * np.sin(2 * ph) + .06 * np.sin(7 * ph), .025, .05, d) * .7
def bass(m, d=.42):
    t = np.arange(int(d * SR)) / SR; f = hz(m)
    return env((np.sin(2 * np.pi * f * t) + .5 * np.sin(4 * np.pi * f * t) * np.exp(-6 * t) + .25 * np.sin(6 * np.pi * f * t) * np.exp(-10 * t)) * np.exp(-3.2 * t), .004, .06, d)
def pad(m, d):
    t = np.arange(int(d * SR)) / SR; f = hz(m); x = 0
    for det in (-.35, 0, .4): x = x + sum(np.sin(2 * np.pi * k * (f + det) * t + det * k) / k ** 1.9 for k in range(1, 7))
    return env(x, .25, .3, d) / 3
def noise(d, lo, hi, k):
    n = int(d * SR); return bp(rng.standard_normal(n), lo, hi) * np.exp(-k * np.arange(n) / SR)
def wood(f=1900): t = np.arange(int(.07 * SR)) / SR; return np.sin(2 * np.pi * f * t) * np.exp(-75 * t) + .3 * noise(.07, 1500, 6000, 120)[:len(t)]
def shaker(): return noise(.07, 5500, 12000, 55)
def snap(): return noise(.12, 1400, 5200, 42) * 1.6
def kick(): t = np.arange(int(.2 * SR)) / SR; return np.sin(2 * np.pi * np.cumsum(120 * np.exp(-24 * t) + 48) / SR) * np.exp(-15 * t)


T = 116.4; N = int(T * SR); L = np.zeros(N + SR * 3); R = np.zeros(N + SR * 3)
def add(t, x, g=1, pan=0):
    i = int(t * SR); n = min(len(x), len(L) - i)
    if n > 0: L[i:i + n] += x[:n] * g * (1 - pan) ** .5; R[i:i + n] += x[:n] * g * (1 + pan) ** .5


# Abschnitte (Sekunden aus der Zeitleiste): frech, Papa, Uhr laeuft, Trick, gestellt, Jagd, gut
# "clock" steigt dreimal um einen Halbton und wird schneller (die Uhr laeuft); "stop" = fast nur Herzschlag: kurz bevor sich etwas entscheidet
# (wer schaut auf seine Haende? / Chase kann nicht aufstehen), danach setzt die Musik wieder ein. {Beginn, Art, Halbtoene, Tempo, Lautstaerke}
SECT = [(0, "cheeky", 0, 112, 1), (12.9, "sad", 0, 84, .85), (23.5, "clock", 0, 112, .8), (34.7, "clock", 1, 120, .95), (43.7, "clock", 2, 128, 1.1),
        (54.9, "clock", 3, 134, 1.2), (59.9, "sly", 0, 104, 1), (70.05, "stop", 0, 100, .62), (71.9, "tense", 0, 96, .95), (82.2, "stop", 0, 112, .62),
        (84.2, "sly", 0, 104, .9), (87.2, "chase", 0, 152, 1.12), (100.9, "bright", 0, 116, 1), (999, "", 0, 0, 0)]
PROG = {  # Bass, Akkord
    "cheeky": [(36, (60, 63, 67)), (43, (59, 62, 67)), (36, (60, 63, 67)), (44, (60, 63, 68))],
    "sad": [(44, (60, 63, 68)), (43, (58, 62, 67)), (41, (56, 60, 65)), (43, (59, 62, 67))],
    "clock": [(36, (60, 63, 67)), (36, (60, 63, 68)), (41, (60, 65, 68)), (43, (59, 62, 67))],
    "sly": [(36, (58, 63, 67)), (41, (57, 60, 65)), (36, (58, 63, 67)), (43, (59, 65, 67))],
    "tense": [(36, (60, 63, 66)), (37, (61, 65, 68)), (36, (60, 63, 66)), (35, (59, 62, 65))],
    "chase": [(36, (60, 63, 67)), (44, (60, 63, 68)), (41, (60, 65, 68)), (43, (59, 62, 67))],
    "bright": [(36, (60, 64, 67)), (45, (60, 64, 69)), (41, (60, 65, 69)), (43, (59, 62, 67))],
}
for si in range(len(SECT) - 1):
    t0, name, up, bpm, _ = SECT[si]; t1 = min(T, SECT[si + 1][0]); q = 60 / bpm
    bars = max(1, round((t1 - t0) / (4 * q))); q = (t1 - t0) / bars / 4                       # Takte gehen genau auf
    for b in range(bars):
        B = t0 + b * 4 * q; root, ch = PROG.get(name, PROG["tense"])[b % 4]; root += up; ch = tuple(m + up for m in ch); last = b == bars - 1
        if name == "cheeky":
            for k, m in enumerate((root, root + 7, root + 12, root + 7)): add(B + k * q, bass(m), .55)
            for k in (.5, 1.5, 2.5, 3.5): add(B + k * q, sum(pizz(m, .3) for m in ch), .15, -.2)
            mel = [(0, 72, .5), (.5, 75, .5), (1, 74, .5), (1.5, 72, .5), (2, 67, 1), (3.5, 71, .5)] if b % 2 == 0 else [(0, 72, .5), (.75, 74, .25), (1, 75, 1), (2.5, 74, .5), (3, 71, .8)]
            for p, m, d in mel: add(B + p * q, clar(m, d * q), .2, .2); add(B + p * q, xyl(m + 12), .14, .35)
            for k in range(8): add(B + k * q / 2, shaker(), .13 if k % 2 else .2, .4)
        elif name == "sad":
            for m in ch: add(B, pad(m, 4 * q + .25), .12, -.15)
            add(B, bass(root, 1.6), .45)
            for p, m in ((0, ch[2] + 12), (1, ch[1] + 12), (2, ch[0] + 12), (3, ch[1] + 12)): add(B + p * q, pizz(m, .7), .24, .2)
        elif name == "clock":
            grow = .75 + .25 * b / bars; late = t0 > 34
            for k in range(8): add(B + k * q / 2, wood(2100 if k % 2 == 0 else 1650), .22 * grow, .3)
            for k in range(4): add(B + k * q, bass(root + (0, 7, 0, 10)[k]), .5 * grow)
            for k in (.5, 1.5, 2.5, 3.5): add(B + k * q, sum(pizz(m, .28) for m in ch), .14 * grow, -.2)
            if b % 2:
                for p, m in ((0, 79), (.5, 78), (1, 79), (2, 75), (3, 74)): add(B + p * q, pizz(m + up, .35), .22, .25)
            if late or b > bars * .45:
                for m in ch: add(B, pad(m, 4 * q + .2), .06, -.1)
                add(B, kick(), .5); add(B + 2 * q, kick(), .4)
        elif name == "sly":
            for k, m in enumerate((root, root + 7, root + 10, root + 9)): add(B + k * q, bass(m), .6)
            for k in (1, 3): add(B + k * q, snap(), .3, .15)
            mel = [(.5, 75, .5), (1, 74, .5), (1.5, 72, .5), (2.5, 70, .5), (3, 72, .9)] if b % 2 == 0 else [(.5, 67, .5), (1, 70, .5), (1.5, 72, .5), (2, 75, .5), (2.5, 74, 1)]
            for p, m, d in mel: add(B + p * q, clar(m, d * q), .24, .2)
        elif name == "stop":
            for k in range(4): add(B + k * q, kick(), 1.0); add(B + (k + .28) * q, kick(), .6)          # Herzschlag
            add(B, pad(84, 4 * q + .2), .05, .2); add(B, pad(85, 4 * q + .2), .04, -.2)                  # duenner, schiefer Ton
        elif name == "tense":
            for m in ch: add(B, pad(m - 12, 4 * q + .25), .11, 0)
            for k in range(8): add(B + k * q / 2, pizz(ch[k % 3] + (12 if k % 4 == 3 else 0), .3), .17, .2)
            add(B, bass(root, .9), .6); add(B + 2.5 * q, bass(root, .5), .4); add(B, kick(), .5)
        elif name == "chase":
            for k in range(4):
                add(B + k * q, bass(root + (0 if k % 2 == 0 else 7), .3), .62); add(B + (k + .5) * q, sum(pizz(m, .22) for m in ch), .2, -.2)
                add(B + k * q, kick(), .55); add(B + (k + .5) * q, shaker(), .3, .35)
            scale = [72, 74, 75, 77, 79, 80, 79, 77] if b % 2 == 0 else [84, 83, 80, 79, 77, 75, 74, 71]
            for k, m in enumerate(scale): add(B + k * q / 2, xyl(m), .28, .3); add(B + k * q / 2, pizz(m, .2), .16, .1)
        elif name == "bright":
            for k, m in enumerate((root, root + 7, root + 12, root + 7)): add(B + k * q, bass(m), .5)
            for k in (.5, 1.5, 2.5, 3.5): add(B + k * q, sum(pizz(m, .3) for m in ch), .15, -.2)
            for m in ch: add(B, pad(m, 4 * q + .2), .07, 0)
            for k in range(8): add(B + k * q / 2, shaker(), .12 if k % 2 else .2, .4)
            mel = [(0, 76, 1), (1, 79, .5), (1.5, 76, .5), (2, 72, 1), (3, 74, 1)] if b % 2 == 0 else [(0, 77, .5), (.5, 76, .5), (1, 74, .5), (1.5, 72, .5), (2, 74, 1), (3, 79, 1)]
            if last: mel = [(0, 76, .5), (.5, 79, .5), (1, 84, 2.4)]
            for p, m, d in mel: add(B + p * q, clar(m, d * q), .2, .2); add(B + p * q, xyl(m + 12, .6), .2, .3)
ir = rng.standard_normal((int(1.1 * SR), 2)) * np.exp(-6 * np.arange(int(1.1 * SR)) / SR)[:, None]
ir = np.stack([bp(ir[:, 0], 250, 7000), bp(ir[:, 1], 250, 7000)], 1); ir /= np.sqrt((ir ** 2).sum(0))
out = np.stack([L + .18 * fftconvolve(L, ir[:, 0])[:len(L)], R + .18 * fftconvolve(R, ir[:, 1])[:len(R)]], 1)[:N]
# Abschnitte gleich laut (sonst springt die Musik)
for si in range(len(SECT) - 1):
    a, b = int(SECT[si][0] * SR), min(N, int(SECT[si + 1][0] * SR)); r = np.sqrt((out[a:b] ** 2).mean()); out[a:b] *= .1 * SECT[si][4] / r
f = int(.5 * SR); out[-f:] *= np.linspace(1, 0, f)[:, None]
out = np.tanh(out * 1.6) / 1.6
wav(OUT + "music.mp3", out)


# ---------------------------------------------------------------- Geraeusche
def place(D, items):
    x = np.zeros(int(D * SR))
    for t, y in items:
        i = int(t * SR); n = min(len(y), len(x) - i)
        if n > 0: x[i:i + n] += y[:n]
    return x
def speed(y, k): return np.interp(np.arange(0, len(y) - 1, k), np.arange(len(y)), y)
# Klasse lacht: sein Lacher (Soundeffekte-Ordner) sechsfach, verschieden hoch und versetzt
la = dec(E + "Funny laugh sound effect for your vlog.mp3"); e = np.convolve(np.abs(la), np.ones(2205) / 2205, "same"); on = np.where(e > .12 * e.max())[0]
la = la[on[0]:on[-1]]
it = []
for k, (sp, g, t) in enumerate([(1.0, .8, 0), (1.18, .7, .06), (1.34, .55, .14), (1.52, .5, .02), (1.1, .5, .22), (1.7, .35, .1)]):
    y = speed(la, sp); o = int(rng.uniform(0, max(1, len(y) - 2.4 * SR))) if len(y) > 2.6 * SR else 0; it.append((t, y[o:o + int(2.4 * SR)] * g))
x = place(2.4, it); t = np.arange(len(x)) / SR; x = lp(x, 6500) * np.minimum(1, t / .05) * np.minimum(1, (2.4 - t) / .8); wav(S + "classlaugh.mp3", x)
# Naht reisst: ein Stich
n = int(.16 * SR); t = np.arange(n) / SR; cr = np.repeat(rng.random(n // 130 + 1) ** 2, 130)[:n]
p = np.arange(int(.1 * SR)) / SR; pluck = np.sin(2 * np.pi * np.cumsum(900 * np.exp(-14 * p) + 260) / SR) * np.exp(-34 * p)
wav(S + "stitch.mp3", place(.45, [(0, bp(rng.standard_normal(n), 1800, 8000) * cr * np.linspace(.3, 1, n) * 1.4), (.15, pluck * 1.1), (.15, noise(.05, 2000, 9000, 90))]))
# Platsch auf den offenen Leim
plop = speed(dec(E + "water plop.mp3"), .82); n = int(.3 * SR); t = np.arange(n) / SR
sq = bp(rng.standard_normal(n), 350, 2600) * np.sin(np.pi * t / .3) ** 2 * (1 + .8 * np.sin(2 * np.pi * 27 * t)); wav(S + "squish.mp3", place(.7, [(0, plop), (.03, sq * 1.2)]))
# Stuhl knallt in den Tuerrahmen
thud = dec(U + "thud.mp3"); clat = dec(U + "clatter.mp3"); bam = dec(E + "bamboo-hit-sound-effect.mp3")
low = np.sin(2 * np.pi * np.cumsum(110 * np.exp(-9 * np.arange(int(.35 * SR)) / SR) + 45) / SR) * np.exp(-10 * np.arange(int(.35 * SR)) / SR)
wav(S + "doorbang.mp3", place(1.0, [(0, low * 1.2), (0, thud), (0, speed(bam, .7) * .8), (.07, speed(bam, .85) * .45), (.1, clat * .25)]))
# Uhr tickt (sein Tick-Geraeusch), zweimal Klopfen auf Holz/Plastik
tk = dec(E + "clock-tick.mp3"); wav(S + "tick.mp3", tk[:int(1.0 * SR)] * np.minimum(1, (1.0 - np.arange(min(len(tk), SR)) / SR) / .1), .7)
knock = place(.2, [(0, noise(.12, 180, 1400, 38) * 1.6), (0, low[:int(.12 * SR)] * .5)])
wav(S + "pat.mp3", place(.9, [(0, knock), (.33, knock * .85), (.66, knock * .7)]))
print("fertig")
