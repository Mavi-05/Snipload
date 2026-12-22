"""Gemalte Texturen: Kleidung (Atlas je Koerperteil: 4 Spalten = vorn, links, hinten, rechts) und Gesichter (Zeichentrick)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops

S = 512            # Pixel je Seite


def hexc(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def atlas(col):
    return Image.new("RGB", (S * 4, S), hexc(col))


def folds(im, seed=1, strength=.22, n=26, top=1.0):
    """weiche Stoff-Falten wie gemalt: dunkle und helle, verwischte Striche"""
    r = random.Random(seed)
    W, H = im.size; org = im.copy()                               # top < 1: nur der Stoff oben bekommt Falten, die Haut nicht
    for col, k in ((0, strength), (255, strength * .55)):
        m = Image.new("L", im.size, 0)
        d = ImageDraw.Draw(m)
        for _ in range(n):
            x, y = r.uniform(0, W), r.uniform(0, H)
            a = r.uniform(-.5, .5) + (math.pi / 2 if r.random() < .55 else 0)
            L = r.uniform(.08, .3) * H
            pts = [(x + math.cos(a) * L * t + math.sin(a) * 14 * math.sin(t * 5), y + math.sin(a) * L * t) for t in np.linspace(0, 1, 9)]
            d.line(pts, fill=int(255 * k * r.uniform(.5, 1)), width=int(r.uniform(5, 16)), joint="curve")
        m = m.filter(ImageFilter.GaussianBlur(7))
        im = Image.composite(Image.new("RGB", im.size, (col,) * 3), im, m)
    if top < 1:
        im.paste(org.crop((0, int(H * top), W, H)), (0, int(H * top)))
    # unten und oben etwas dunkler (Kanten sitzen satter)
    g = np.linspace(0, 1, H)
    e = (np.exp(-(g / .05) ** 2) * .16 + np.exp(-((1 - g) / .06) ** 2) * .22)[:, None, None]
    a = np.asarray(im).astype(np.float32) * (1 - e)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def side(d_im, k):
    return d_im.crop((k * S, 0, k * S + S, S))


def paste(im, part, k):
    im.paste(part, (k * S, 0))


def flowers(im, seed, cols, n, box):
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    x0, y0, x1, y1 = box
    pts = []
    for _ in range(n * 30):
        if len(pts) >= n:
            break
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if all((x - a) ** 2 + (y - b) ** 2 > 46 ** 2 for a, b in pts):
            pts.append((x, y))
    for x, y in pts:
        c = hexc(r.choice(cols)); s = r.uniform(7, 10); a0 = r.uniform(0, 6)
        d.line([(x, y), (x + r.uniform(-12, 12), y + 20)], fill=(110, 150, 96), width=3)
        for i in range(5):
            a = a0 + i * 2 * math.pi / 5
            d.ellipse([x + math.cos(a) * s - s * .7, y + math.sin(a) * s - s * .7, x + math.cos(a) * s + s * .7, y + math.sin(a) * s + s * .7], fill=c)
        d.ellipse([x - s * .5, y - s * .5, x + s * .5, y + s * .5], fill=(246, 206, 92))


def plaid(col, a, b, size=(S * 4, S), step=86):
    W, H = size
    im = np.ones((H, W, 3), np.float32) * np.array(hexc(col), np.float32)
    A, B = np.array(hexc(a), np.float32), np.array(hexc(b), np.float32)
    x, y = np.arange(W) % step, np.arange(H) % step
    for v, c, w0, w1, k in ((x, A, 0, 34, .55), (x, B, 52, 58, .8), (x, A, 66, 70, .7)):
        m = (v >= w0) & (v < w1); im[:, m] = im[:, m] * (1 - k) + c * k
    for v, c, w0, w1, k in ((y, A, 0, 34, .55), (y, B, 52, 58, .8), (y, A, 66, 70, .7)):
        m = (v >= w0) & (v < w1); im[m] = im[m] * (1 - k) + c * k
    # Koeper-Webung
    yy, xx = np.mgrid[0:H, 0:W]
    im *= (1 - .06 * (((xx + yy) // 3) % 2))[..., None]
    return Image.fromarray(im.clip(0, 255).astype(np.uint8))


def denim(col="#3c5f94", seed=3):
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S * 4]
    a = np.ones((S, S * 4, 3), np.float32) * np.array(hexc(col), np.float32)
    a *= (1 - .10 * (((xx + yy) // 2) % 2))[..., None]
    n = np.asarray(Image.fromarray((r.random((16, 64)) * 255).astype(np.uint8)).resize((S * 4, S), Image.BICUBIC), np.float32) / 255
    a = a * (1 - .10 * n[..., None]) + 255 * (.05 * (1 - n))[..., None]
    a += r.normal(0, 5, a.shape)
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for k in range(4):                                             # Naehte
        x = k * S
        for o in (6, 14):
            for y in range(0, S, 14):
                d.line([(x + o, y), (x + o, y + 8)], fill=(214, 158, 84), width=2)
    return im


# ------------------------------------------------------------------------------------------------ Gesichter
def face(kind, size=1024):
    """Zeichentrick-Gesicht mit Alpha. Mitte = Gesichtsmitte, Bild = 1,5 x 1,5 Kopfbreiten."""
    k = 4; W = size * k // 2
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    u = W / 100
    ink = (24, 18, 22, 255)

    def ell(cx, cy, rx, ry, fill=None, ol=None, w=0):
        d.ellipse([(cx - rx) * u, (cy - ry) * u, (cx + rx) * u, (cy + ry) * u], fill=fill, outline=ol, width=int(w * u))

    def curve(pts, w, col=ink):
        p = np.array(pts, float); n = len(p) - 1
        from math import comb
        q = [(sum(comb(n, i) * (1 - t) ** (n - i) * t ** i * p[i] for i in range(n + 1)) * u) for t in np.linspace(0, 1, 40)]
        d.line([tuple(a) for a in q], fill=col, width=int(w * u), joint="curve")
        for a in (q[0], q[-1]):
            d.ellipse([a[0] - w * u / 2, a[1] - w * u / 2, a[0] + w * u / 2, a[1] + w * u / 2], fill=col)

    def eye(cx, cy, rx, ry, px=0, py=0, pr=2.6, lid=0):
        ell(cx, cy, rx, ry, (255, 255, 255, 255), ink, .9)
        ell(cx + px, cy + py, pr, pr * 1.12, ink); ell(cx + px + pr * .3, cy + py - pr * .4, pr * .32, pr * .32, (255, 255, 255, 255))

    def poly_mouth(top, bot, teeth=0, tongue=True):
        from math import comb
        def bez(pts):
            p = np.array(pts, float); n = len(p) - 1
            return [tuple(sum(comb(n, i) * (1 - t) ** (n - i) * t ** i * p[i] for i in range(n + 1)) * u) for t in np.linspace(0, 1, 40)]
        a, b = bez(top), bez(bot)
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).polygon(a + b[::-1], fill=255)
        lay = Image.new("RGBA", im.size, (92, 24, 34, 255)); ld = ImageDraw.Draw(lay)
        if tongue:
            cx = sum(p[0] for p in bot) / len(bot) * u; cy = max(p[1] for p in b)
            ld.ellipse([cx - 7 * u, cy - 3.2 * u, cx + 7 * u, cy + 6 * u], fill=(226, 112, 112, 255))
        if teeth:
            for i, p in enumerate(a[:-1]):
                ld.polygon([p, a[i + 1], (a[i + 1][0], a[i + 1][1] + teeth * u), (p[0], p[1] + teeth * u)], fill=(255, 255, 255, 255))
        im.paste(lay, (0, 0), m)
        d.line(a + b[::-1] + [a[0], a[1]], fill=ink, width=int(1.1 * u), joint="curve")

    if kind == "granny_calm":                                     # Oma: halb geschlossene Lider, suesses, siegessicheres Laecheln
        for s in (-1, 1):
            cx = 50 + s * 12.5
            eye(cx, 47, 6.0, 5.6, px=2.2, py=.8, pr=2.7)
            d.pieslice([(cx - 6.6) * u, (47 - 6.2) * u, (cx + 6.6) * u, (47 + 6.2) * u], 180, 360, fill=(233, 190, 160, 255))
            curve([(cx - 6.6, 47), (cx, 45.6), (cx + 6.6, 47)], 1.2)
            curve([(cx - 5.6, 37 + s * .4), (cx, 34.6), (cx + 5.6, 37 - s * .4)], 1.5, (196, 190, 194, 255))
            for q in (0, 1):                                      # Lachfalten
                curve([(cx + s * 8.6, 46 + q * 2.4), (cx + s * 10.6, 46.4 + q * 3.2)], .55, (178, 122, 98, 255))
            ell(cx + s * 3.4, 57, 4.4, 2.6, (236, 134, 122, 90))
        curve([(41, 60.5), (47, 66.5), (56, 66), (61, 58.5)], 1.5)
        curve([(60, 57.2), (61.6, 58), (62.4, 59.6)], .9)
    elif kind == "rick_strain":                                   # Onkel: zusammengebissene Zaehne, Augen weit, Stirnfalte
        for s in (-1, 1):
            cx = 50 + s * 11.5
            eye(cx, 45, 7.2, 7.6, px=-1.6, py=.6, pr=2.1)
            curve([(cx - s * 7.4, 39.6), (cx, 34.4), (cx + s * 7.4, 33.6)], 2.6, (74, 46, 30, 255))
        a = [(35, 60), (36.5, 58.4), (63.5, 58.4), (65, 60), (64, 68.6), (62.4, 70), (37.6, 70), (36, 68.6)]
        d.polygon([(x * u, y * u) for x, y in a], fill=(255, 255, 255, 255))
        for x in (41.2, 47.1, 53, 58.9):
            d.line([(x * u, 58.4 * u), (x * u, 70 * u)], fill=(120, 104, 108, 255), width=int(.55 * u))
        d.line([(35.5 * u, 64.2 * u), (64.5 * u, 64.2 * u)], fill=(90, 74, 80, 255), width=int(.7 * u))
        d.line([(x * u, y * u) for x, y in a + a[:1]], fill=ink, width=int(1.2 * u), joint="curve")
        for q in (0, 1):
            curve([(46, 31 + q * 2.4), (50, 30.2 + q * 2.4), (54, 31 + q * 2.4)], .6, (160, 88, 62, 255))
        # Schweiss
        for x, y, r in ((28.5, 40, 1.9), (72, 34, 1.6), (70.6, 47, 1.3)):
            d.polygon([((x) * u, (y - 2.6 * r) * u), ((x - r) * u, y * u), ((x + r) * u, y * u)], fill=(150, 214, 246, 240)); ell(x, y, r, r, (150, 214, 246, 240))
        # Schnauzer
        for s in (-1, 1):
            d.polygon([(px * u, py * u) for px, py in ((50, 51.4), (50 + s * 6, 50.6), (50 + s * 14, 54.6), (50 + s * 17.5, 60), (50 + s * 11, 58.4), (50, 57.6))], fill=(86, 54, 34, 255))
    elif kind == "hero_grin":                                     # Held: die Brille ist ein eigenes Teil, hier nur schiefes Grinsen + Narbe
        curve([(41, 60), (47, 65), (56, 65), (62.5, 57.4)], 1.7)
        curve([(61.2, 55.8), (63.4, 57), (64, 58.8)], 1.0)
        curve([(66.5, 52), (68, 55), (69.4, 58.6)], .7, (120, 74, 56, 255))
        for s in (-1, 1):
            curve([(50 + s * 5.4, 35.8 - (2 if s > 0 else 0)), (50 + s * 11, 33 - (3 if s > 0 else 0)), (50 + s * 17, 35.6 - (2 if s > 0 else 0))], 2.0, (52, 34, 26, 255))
    elif kind == "dad_worried":
        for s in (-1, 1):
            cx = 50 + s * 12
            eye(cx, 46, 6.6, 7.2, px=0, py=1.2, pr=2.2)
            curve([(cx - s * 6.6, 34.4), (cx, 34.6), (cx + s * 7, 39)], 2.0, (62, 40, 28, 255))
        poly_mouth([(41, 62.5), (46, 58.6), (54, 58.6), (59, 62.5)], [(41, 62.5), (46, 66.6), (54, 66.6), (59, 62.5)], teeth=1.8)
    elif kind in ("granny_blink", "granny_wink", "granny_win"):    # Oma: blinzeln / zwinkern / Siegesjubel
        for s in (-1, 1):
            cx = 50 + s * 12.5
            if kind == "granny_wink" and s < 0:
                eye(cx, 46.4, 6.4, 6.6, px=.6, py=.2, pr=3.0)
                d.pieslice([(cx - 7) * u, (46.4 - 7.2) * u, (cx + 7) * u, (46.4 + 4.2) * u], 180, 360, fill=(233, 190, 160, 255)); curve([(cx - 7, 44.9), (cx, 42.4), (cx + 7, 44.9)], 1.2)
                curve([(cx - 5.8, 35.4), (cx, 32.0), (cx + 5.8, 34.6)], 1.6, (196, 190, 194, 255))
            else:
                up = kind != "granny_blink"                       # lachende Augen nach oben gebogen, Blinzeln nach unten
                curve([(cx - 6.4, 48.6 if up else 46.6), (cx, 42.6 if up else 50), (cx + 6.4, 48.6 if up else 46.6)], 1.7)
                curve([(cx - 5.6, 37 if not up else 36), (cx, 34.6 if not up else 32.6), (cx + 5.6, 36.6 if not up else 36.4)], 1.5, (196, 190, 194, 255))
            for q in (0, 1):
                curve([(cx + s * 8.6, 46 + q * 2.4), (cx + s * 10.6, 46.4 + q * 3.2)], .55, (178, 122, 98, 255))
            ell(cx + s * 3.4, 57, 4.4, 2.6, (236, 134, 122, 90))
        if kind == "granny_blink":
            curve([(41, 60.5), (47, 66.5), (56, 66), (61, 58.5)], 1.5); curve([(60, 57.2), (61.6, 58), (62.4, 59.6)], .9)
        elif kind == "granny_wink":
            poly_mouth([(41.5, 59.4), (47, 61.6), (55, 61), (61, 56.8)], [(41.5, 59.4), (46, 68.6), (57.5, 69), (61, 56.8)], teeth=2.6)
        else:
            poly_mouth([(38.5, 57.4), (45, 60.2), (55, 60.2), (61.5, 57.4)], [(38.5, 57.4), (42, 74), (58, 74), (61.5, 57.4)], teeth=3)
    elif kind in ("rick_strain2", "rick_shock"):
        sh = kind == "rick_shock"
        for s in (-1, 1):
            cx = 50 + s * 11.5
            if sh:
                eye(cx, 43, 9.0, 10.6, px=-.6, py=.6, pr=1.5); curve([(cx - s * 7, 28.4), (cx, 25.0), (cx + s * 7.4, 28.6)], 2.6, (74, 46, 30, 255))
            else:                                                 # Augen zusammengekniffen
                curve([(cx - s * 5.6, 47.4), (cx + s * 1.5, 45.4), (cx + s * 6.6, 42.8)], 1.9); curve([(cx - s * 5.6, 47.4), (cx + s * 1.5, 47.6), (cx + s * 6.2, 49.2)], 1.5)
                curve([(cx - s * 7.6, 42.8), (cx, 37.6), (cx + s * 7.4, 35)], 2.8, (74, 46, 30, 255))
        if sh:
            poly_mouth([(41, 62), (45, 57.4), (55, 57.4), (59, 62)], [(41, 62), (41, 78), (59, 78), (59, 62)], teeth=2.4)
        else:
            a = [(34, 60.4), (36, 58.2), (64, 58.2), (66, 60.4), (65, 70), (63, 71.6), (37, 71.6), (35, 70)]
            d.polygon([(x * u, y * u) for x, y in a], fill=(255, 255, 255, 255))
            for x in (41, 47, 53, 59):
                d.line([(x * u, 58.4 * u), (x * u, 71.4 * u)], fill=(120, 104, 108, 255), width=int(.55 * u))
            d.line([(34.6 * u, 64.8 * u), (65.4 * u, 64.8 * u)], fill=(90, 74, 80, 255), width=int(.7 * u)); d.line([(x * u, y * u) for x, y in a + a[:1]], fill=ink, width=int(1.2 * u), joint="curve")
        for x, y, r in ((27.6, 38, 2.2), (73, 32, 2.0), (71.4, 47, 1.6), (29.6, 50, 1.4)):
            d.polygon([((x) * u, (y - 2.6 * r) * u), ((x - r) * u, y * u), ((x + r) * u, y * u)], fill=(150, 214, 246, 240)); ell(x, y, r, r, (150, 214, 246, 240))
        for s in (-1, 1):
            d.polygon([(px * u, (py - (2.2 if sh else 0)) * u) for px, py in ((50, 51.4), (50 + s * 6, 50.6), (50 + s * 14, 54.6), (50 + s * 17.5, 60), (50 + s * 11, 58.4), (50, 57.6))], fill=(86, 54, 34, 255))
    elif kind == "hero_wow":
        poly_mouth([(40, 57.6), (46, 59.6), (54, 59.6), (61, 56.4)], [(40, 57.6), (43, 73), (58, 73), (61, 56.4)], teeth=2.8)
        curve([(66.5, 52), (68, 55), (69.4, 58.6)], .7, (120, 74, 56, 255))
        for s in (-1, 1):
            curve([(50 + s * 5.4, 33.4), (50 + s * 11, 29.4), (50 + s * 17, 32.4)], 2.0, (52, 34, 26, 255))
    elif kind in ("dad_shock", "dad_blink"):
        for s in (-1, 1):
            cx = 50 + s * 12
            if kind == "dad_blink":
                curve([(cx - 6, 46), (cx, 49), (cx + 6, 46)], 1.7); curve([(cx - s * 6.6, 34.4), (cx, 34.6), (cx + s * 7, 39)], 2.0, (62, 40, 28, 255))
            else:
                eye(cx, 44.6, 8.4, 9.6, px=0, py=.8, pr=1.7); curve([(cx - s * 6.6, 30.4), (cx, 27.4), (cx + s * 7, 31)], 2.0, (62, 40, 28, 255))
        if kind == "dad_blink":
            poly_mouth([(41, 62.5), (46, 58.6), (54, 58.6), (59, 62.5)], [(41, 62.5), (46, 66.6), (54, 66.6), (59, 62.5)], teeth=1.8)
        else:
            poly_mouth([(42, 63), (45, 58), (55, 58), (58, 63)], [(42, 63), (42, 77), (58, 77), (58, 63)], teeth=2.2)
    return im.resize((size, size), Image.LANCZOS)


def save(im, name, d):
    p = os.path.join(d, name + ".png"); im.save(p); return p


def all_textures(d):
    os.makedirs(d, exist_ok=True)
    # ---- Oma: fliederfarbene Strickjacke, Bluse, gebluemte Schuerze
    t = atlas("#b79ad8")
    a = np.asarray(t).astype(np.float32); yy, xx = np.mgrid[0:S, 0:S * 4]
    a *= (1 - .10 * ((xx // 7) % 2) - .05 * ((yy // 9) % 2))[..., None]                   # Strickmuster
    t = Image.fromarray(a.clip(0, 255).astype(np.uint8)); f = side(t, 0); g = ImageDraw.Draw(f)
    g.polygon([(170, 0), (342, 0), (300, 150), (256, 210), (212, 150)], fill=(250, 246, 240))
    g.polygon([(176, 0), (256, 96), (214, 128), (150, 20)], fill=(255, 255, 255)); g.polygon([(336, 0), (256, 96), (298, 128), (362, 20)], fill=(255, 255, 255))
    ap = Image.new("RGB", (S, S), hexc("#fbf1dc")); flowers(ap, 4, ["#ef8fa8", "#8fb7ec", "#f2b36b", "#c79be6"], 34, (110, 215, 402, 500))
    m = Image.new("L", (S, S), 0); md = ImageDraw.Draw(m); md.rounded_rectangle([98, 205, 414, 540], 26, fill=255); md.rectangle([120, 0, 146, 230], fill=255); md.rectangle([366, 0, 392, 230], fill=255)
    f.paste(ap, (0, 0), m); g = ImageDraw.Draw(f)
    for y in range(212, 512, 22):
        for x in (100, 410):
            g.ellipse([x - 8, y - 8, x + 8, y + 8], fill=(255, 250, 238))
    for y in (250, 330, 410):
        pass
    g.line([(98, 418), (414, 418)], fill=(226, 206, 176), width=5)
    paste(t, f, 0); b = side(t, 2); g = ImageDraw.Draw(b); g.rectangle([0, 388, 512, 418], fill=(251, 241, 220)); g.polygon([(226, 372), (180, 350), (180, 440), (226, 430)], fill=(251, 241, 220)); g.polygon([(286, 372), (332, 350), (332, 440), (286, 430)], fill=(251, 241, 220)); paste(t, b, 2)
    save(folds(t, 2, .16), "oma_torso", d)
    t2 = Image.fromarray(a.clip(0, 255).astype(np.uint8)); g = ImageDraw.Draw(t2); sk = hexc("#edc4a6")
    g.rectangle([0, 262, S * 4, S], fill=sk)                                              # Aermel hochgekrempelt, darunter Haut
    g.rectangle([0, 232, S * 4, 266], fill=(206, 182, 232)); g.line([(0, 266), (S * 4, 266)], fill=(150, 118, 178), width=4)
    save(folds(t2, 5, .12, 18, .5), "oma_arm", d)
    save(folds(atlas("#5b4a78"), 6), "oma_bein", d)
    # ---- Onkel Rick: rotes Karohemd ohne Aermel ueber weissem Unterhemd, Jeans, Tattoo
    t = plaid("#c23a32", "#2a2230", "#f0d9b8"); f = side(t, 0); g = ImageDraw.Draw(f)
    g.polygon([(196, 0), (316, 0), (300, 512), (212, 512)], fill=(246, 244, 240)); g.line([(196, 0), (212, 512)], fill=(70, 20, 22), width=6); g.line([(316, 0), (300, 512)], fill=(70, 20, 22), width=6)
    g.polygon([(120, 0), (200, 0), (232, 110), (150, 70)], fill=(176, 48, 42)); g.polygon([(392, 0), (312, 0), (280, 110), (362, 70)], fill=(176, 48, 42))
    g.rounded_rectangle([352, 150, 452, 262], 10, outline=(90, 22, 24), width=5)
    paste(t, f, 0); save(folds(t, 8, .20), "rick_torso", d)
    sk = "#d99a72"; t = atlas(sk); g = ImageDraw.Draw(t)
    pl = plaid("#c23a32", "#2a2230", "#f0d9b8"); t.paste(pl.crop((0, 0, S * 4, 96)), (0, 0))
    for x in range(0, S * 4, 10):                                                         # ausgefranster Aermel
        g.polygon([(x, 96), (x + 10, 96), (x + 5, 96 + random.Random(x).randint(6, 18))], fill=(190, 56, 48))
    for k in (0, 1, 3):                                                                   # Tattoo: Herz mit Band
        x = k * S + 256; ink = (52, 74, 96)
        g.polygon([(x, 250), (x - 52, 190), (x - 40, 158), (x - 14, 156), (x, 176), (x + 14, 156), (x + 40, 158), (x + 52, 190)], fill=(196, 64, 70), outline=ink)
        g.line([(x, 250), (x - 52, 190), (x - 40, 158), (x - 14, 156), (x, 176), (x + 14, 156), (x + 40, 158), (x + 52, 190), (x, 250)], fill=ink, width=6, joint="curve")
        g.rectangle([x - 66, 194, x + 66, 222], fill=(240, 226, 196), outline=ink, width=4)
        from PIL import ImageFont
        try:
            fn = ImageFont.truetype("/home/claude/snipload/src/snipload/web/fonts/Montserrat-Black.ttf", 24); g.text((x, 208), "RICK", font=fn, fill=ink, anchor="mm")
        except Exception:
            pass
    a = np.asarray(t.filter(ImageFilter.GaussianBlur(.8))).astype(np.float32)             # Muskelschatten
    v = np.linspace(0, 1, S)
    sh = 1 - .16 * np.exp(-((v - .56) / .05) ** 2) - .10 * np.exp(-((v - .26) / .04) ** 2)
    save(Image.fromarray((a * sh[:, None, None]).clip(0, 255).astype(np.uint8)), "rick_arm", d)
    save(folds(denim(), 9, .16), "jeans", d)
    # ---- Held: weisser Anzug, schwarzes Hemd (wie sein Avatar)
    t = atlas("#f3f3f1"); f = side(t, 0); g = ImageDraw.Draw(f)
    g.polygon([(206, 0), (306, 0), (256, 236)], fill=(26, 26, 30))
    for s in (-1, 1):
        x = 256
        g.polygon([(x + s * 56, 0), (x + s * 118, 0), (x + s * 104, 96), (x + s * 74, 110), (x + s * 84, 128), (x + s * 6, 246), (x, 236)], fill=(236, 236, 234), outline=(176, 176, 180))
        g.line([(x + s * 118, 0), (x + s * 104, 96), (x + s * 74, 110), (x + s * 84, 128), (x + s * 6, 246)], fill=(168, 168, 174), width=5, joint="curve")
        g.rounded_rectangle(sorted([x + s * 96, x + s * 196])[0:1] + [372] + sorted([x + s * 96, x + s * 196])[1:] + [396], 6, outline=(178, 178, 184), width=4)
    g.line([(256, 240), (256, 512)], fill=(172, 172, 178), width=5); g.ellipse([266, 270, 284, 288], fill=(210, 210, 214), outline=(140, 140, 146), width=3); g.ellipse([266, 350, 284, 368], fill=(210, 210, 214), outline=(140, 140, 146), width=3)
    g.rectangle([334, 158, 414, 168], fill=(170, 24, 34))
    paste(t, f, 0); save(folds(t, 11, .13), "held_torso", d)
    t = atlas("#f3f3f1"); g = ImageDraw.Draw(t); g.rectangle([0, 408, S * 4, S], fill=hexc("#d9aa86")); g.rectangle([0, 396, S * 4, 410], fill=(24, 24, 28))
    save(folds(t, 12, .13, 26, .77), "held_arm", d); save(folds(atlas("#efefed"), 13, .13), "held_bein", d)
    # ---- Papa: gelbes Polo
    t = atlas("#e9b44a"); f = side(t, 0); g = ImageDraw.Draw(f); g.polygon([(186, 0), (326, 0), (256, 120)], fill=hexc("#e2b08c")); g.polygon([(170, 0), (256, 128), (214, 150), (140, 24)], fill=(214, 156, 52)); g.polygon([(342, 0), (256, 128), (298, 150), (372, 24)], fill=(214, 156, 52)); paste(t, f, 0)
    save(folds(t, 14, .17), "papa_torso", d); t = atlas("#e2b08c"); g = ImageDraw.Draw(t); g.rectangle([0, 0, S * 4, 210], fill=hexc("#e9b44a")); g.rectangle([0, 196, S * 4, 212], fill=(208, 150, 48)); save(folds(t, 15, .12, 20, .38), "papa_arm", d)
    for k in ("granny_calm", "granny_blink", "granny_wink", "granny_win", "rick_strain", "rick_strain2", "rick_shock", "hero_grin", "hero_wow", "dad_worried", "dad_blink", "dad_shock"):
        save(face(k), "g_" + k, d)


if __name__ == "__main__":
    all_textures("/tmp/look/tex")
    fs = sorted(os.listdir("/tmp/look/tex")); sh = Image.new("RGB", (1600, 900), (120, 150, 120)); x = y = 0
    for f in fs:
        im = Image.open("/tmp/look/tex/" + f).convert("RGBA"); im.thumbnail((400, 260)); sh.paste(im, (x, y), im); x += 400
        if x >= 1600: x = 0; y += 225
    sh.save("/tmp/look/tex.jpg")
