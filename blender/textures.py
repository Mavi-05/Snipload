"""Texturen fuer die Roblox-Stories (Stoffe, Gesichter, Schilder) - mit PIL gemalt, 4-fach gross gezeichnet und
verkleinert, damit Kanten weich sind. Alles kachelbar, wo es um Stoff geht."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.environ.get("TEX_OUT", "/tmp/bl/tex")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _save(img, name, size=None):
    if size:
        img = img.resize((size, size) if isinstance(size, int) else size, Image.LANCZOS)
    p = os.path.join(OUT, name + ".png")
    img.save(p)
    return p


def _noise(img, amount=10, seed=1):
    rnd = random.Random(seed)
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, *a = px[x, y]
            n = rnd.randint(-amount, amount)
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)), *a)
    return img


def knit(name, rgb, seed=1):
    """Strick: kleine V-Maschen in Reihen"""
    S = 512
    im = Image.new("RGB", (S, S), rgb)
    d = ImageDraw.Draw(im)
    dark = tuple(int(c * 0.8) for c in rgb)
    light = tuple(min(255, int(c * 1.12 + 8)) for c in rgb)
    step = 32
    for y in range(0, S, step):
        for x in range(0, S, step):
            d.line([(x + 2, y + 2), (x + step // 2, y + step - 4)], fill=dark, width=6)
            d.line([(x + step - 2, y + 2), (x + step // 2, y + step - 4)], fill=dark, width=6)
            d.line([(x + 6, y + 4), (x + step // 2, y + step - 8)], fill=light, width=2)
    return _save(_noise(im.filter(ImageFilter.GaussianBlur(1.2)), 6, seed), name, 256)


def stripes(name, c1, c2, n=8, vertical=True, seed=2):
    S = 512
    im = Image.new("RGB", (S, S), c1)
    d = ImageDraw.Draw(im)
    w = S // (n * 2)
    for i in range(n):
        x = i * 2 * w + w
        if vertical:
            d.rectangle([x, 0, x + w - 1, S], fill=c2)
        else:
            d.rectangle([0, x, S, x + w - 1], fill=c2)
    return _save(_noise(im, 5, seed), name, 256)


def plaid(name, base, line1, line2, seed=3):
    S = 512
    im = Image.new("RGB", (S, S), base)
    ov = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(0, S, 128):
        d.rectangle([i + 40, 0, i + 88, S], fill=line1 + (110,))
        d.rectangle([0, i + 40, S, i + 88], fill=line1 + (110,))
        d.rectangle([i + 100, 0, i + 106, S], fill=line2 + (160,))
        d.rectangle([0, i + 100, S, i + 106], fill=line2 + (160,))
    im = Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB")
    return _save(_noise(im, 6, seed), name, 256)


def fabric(name, rgb, seed=4, amount=7):
    """glatter Stoff mit feiner Webstruktur"""
    S = 256
    im = Image.new("RGB", (S, S), rgb)
    d = ImageDraw.Draw(im)
    dark = tuple(int(c * 0.93) for c in rgb)
    for i in range(0, S, 4):
        d.line([(i, 0), (i, S)], fill=dark, width=1)
        d.line([(0, i + 2), (S, i + 2)], fill=dark, width=1)
    return _save(_noise(im, amount, seed), name)


def denim(name, rgb=(64, 92, 150), seed=5):
    S = 512
    im = Image.new("RGB", (S, S), rgb)
    d = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    for i in range(-S, S, 6):
        c = tuple(min(255, int(v * rnd.uniform(0.85, 1.15))) for v in rgb)
        d.line([(i, 0), (i + S, S)], fill=c, width=3)
    return _save(_noise(im.filter(ImageFilter.GaussianBlur(0.8)), 8, seed), name, 256)


def wood(name, rgb=(170, 112, 66), planks=6, vertical=False, seed=6):
    S = 512
    rnd = random.Random(seed)
    im = Image.new("RGB", (S, S), rgb)
    d = ImageDraw.Draw(im)
    pw = S // planks
    for p in range(planks):
        c = tuple(int(v * rnd.uniform(0.86, 1.08)) for v in rgb)
        box = [0, p * pw, S, p * pw + pw - 1] if not vertical else [p * pw, 0, p * pw + pw - 1, S]
        d.rectangle(box, fill=c)
        for k in range(10):   # Maserung
            o = rnd.randint(4, pw - 4)
            cc = tuple(int(v * 0.88) for v in c)
            if not vertical:
                y = p * pw + o
                d.line([(0, y), (S, y + rnd.randint(-6, 6))], fill=cc, width=1)
            else:
                x = p * pw + o
                d.line([(x, 0), (x + rnd.randint(-6, 6), S)], fill=cc, width=1)
        line = tuple(int(v * 0.6) for v in rgb)
        if not vertical:
            d.line([(0, p * pw), (S, p * pw)], fill=line, width=4)
        else:
            d.line([(p * pw, 0), (p * pw, S)], fill=line, width=4)
    return _save(_noise(im.filter(ImageFilter.GaussianBlur(0.7)), 5, seed), name, 256)


def plush(name, rgb, seed=7):
    """Teddy-Fell: viele kleine Flocken"""
    S = 256
    rnd = random.Random(seed)
    im = Image.new("RGB", (S, S), rgb)
    d = ImageDraw.Draw(im)
    for _ in range(2600):
        x, y = rnd.randrange(S), rnd.randrange(S)
        f = rnd.uniform(0.75, 1.2)
        c = tuple(max(0, min(255, int(v * f))) for v in rgb)
        d.ellipse([x, y, x + 3, y + 3], fill=c)
    return _save(im.filter(ImageFilter.GaussianBlur(0.6)), name)


def asphalt(name, rgb=(70, 66, 74), seed=8):
    S = 512
    rnd = random.Random(seed)
    im = Image.new("RGB", (S, S), rgb)
    d = ImageDraw.Draw(im)
    for _ in range(9000):
        x, y = rnd.randrange(S), rnd.randrange(S)
        f = rnd.uniform(0.7, 1.35)
        d.point((x, y), fill=tuple(max(0, min(255, int(v * f))) for v in rgb))
    return _save(im.filter(ImageFilter.GaussianBlur(0.5)), name)


def straw(name, seed=9):
    S = 256
    rnd = random.Random(seed)
    im = Image.new("RGB", (S, S), (232, 205, 130))
    d = ImageDraw.Draw(im)
    for y in range(0, S, 8):
        for x in range(0, S, 16):
            o = 8 if (y // 8) % 2 else 0
            c = tuple(int(v * rnd.uniform(0.86, 1.05)) for v in (232, 205, 130))
            d.rounded_rectangle([x + o, y + 1, x + o + 14, y + 7], radius=3, fill=c, outline=(190, 160, 90))
    return _save(im, name)


# ---------------- Gesichter ----------------
def face(name, mouth="smile", brows="none", eyes="normal", mustache=False, lashes=False, skin=None, blush=False):
    """Klassisches Roblox-Gesicht: schwarze ovale Augen mit Glanzpunkt, Mund je Ausdruck. Transparent, liegt als
    Ebene vor dem Kopf. 4-fach gezeichnet und verkleinert."""
    S = 1024
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    K = (24, 20, 22, 255)
    ey = 400
    for sx in (-1, 1):
        cx = S // 2 + sx * 150
        if eyes == "normal":
            d.ellipse([cx - 40, ey - 80, cx + 40, ey + 80], fill=K)   # klassisch Roblox: schwarzes Oval, kein Glanz
        elif eyes == "wide":
            d.ellipse([cx - 78, ey - 92, cx + 78, ey + 92], fill=(255, 255, 255, 255), outline=K, width=14)
            d.ellipse([cx - 30, ey - 30, cx + 30, ey + 30], fill=K)
        elif eyes == "closed":   # Lachen: ^ ^
            d.arc([cx - 64, ey - 40, cx + 64, ey + 70], 200, 340, fill=K, width=26)
        elif eyes == "half":     # gelangweilt / schlau
            d.ellipse([cx - 52, ey - 40, cx + 52, ey + 78], fill=K)
            d.rectangle([cx - 60, ey - 60, cx + 60, ey - 4], fill=(0, 0, 0, 0))
            d.line([cx - 64, ey - 4, cx + 64, ey - 4], fill=K, width=18)
        elif eyes == "x":
            d.line([cx - 50, ey - 50, cx + 50, ey + 50], fill=K, width=26)
            d.line([cx - 50, ey + 50, cx + 50, ey - 50], fill=K, width=26)
        if lashes and eyes in ("normal", "wide"):
            for a in (-40, -10, 20):
                d.line([cx + sx * 40 + a * 0.3, ey - 80, cx + sx * 70 + a * 0.6, ey - 110], fill=K, width=12)
        # Brauen
        by = ey - 130
        if brows == "none":
            pass
        elif brows == "normal":
            d.line([cx - 55, by + 8, cx + 55, by - 6 if sx > 0 else by + 8], fill=K, width=20) if False else d.arc([cx - 60, by - 10, cx + 60, by + 40], 200, 340, fill=K, width=18)
        elif brows == "angry":
            d.line([cx - 60 * sx, by - 20, cx + 50 * sx, by + 30], fill=K, width=24)
        elif brows == "up":
            d.arc([cx - 60, by - 40, cx + 60, by + 20], 200, 340, fill=K, width=18)
        elif brows == "sad":
            d.line([cx - 55 * sx, by + 26, cx + 50 * sx, by - 18], fill=K, width=20)
        elif brows == "smug":
            if sx > 0:
                d.arc([cx - 60, by - 40, cx + 60, by + 20], 200, 340, fill=K, width=18)
            else:
                d.line([cx - 55, by + 10, cx + 55, by + 10], fill=K, width=18)
    if blush:
        for sx in (-1, 1):
            cx = S // 2 + sx * 230
            d.ellipse([cx - 60, 540, cx + 60, 590], fill=(255, 120, 140, 90))
    my = 660
    M = S // 2
    if mouth == "smile":
        d.arc([M - 170, my - 170, M + 170, my + 60], 28, 152, fill=K, width=24)
    elif mouth == "grin":       # offenes Lachen mit Zaehnen
        d.chord([M - 170, my - 110, M + 170, my + 150], 0, 180, fill=K)
        d.rectangle([M - 130, my + 20, M + 130, my + 52], fill=(255, 255, 255, 255))
        d.chord([M - 90, my + 70, M + 90, my + 140], 180, 360, fill=(220, 80, 90, 255))
    elif mouth == "laugh":
        d.chord([M - 190, my - 130, M + 190, my + 190], 0, 180, fill=K)
        d.rectangle([M - 150, my + 10, M + 150, my + 48], fill=(255, 255, 255, 255))
        d.chord([M - 110, my + 80, M + 110, my + 180], 180, 360, fill=(220, 80, 90, 255))
    elif mouth == "o":
        d.ellipse([M - 70, my - 40, M + 70, my + 120], fill=K)
        d.ellipse([M - 40, my + 40, M + 40, my + 110], fill=(220, 80, 90, 255))
    elif mouth == "sad":
        d.arc([M - 120, my + 10, M + 120, my + 170], 205, 335, fill=K, width=22)
    elif mouth == "smirk":
        d.arc([M - 160, my - 110, M + 130, my + 60], 20, 110, fill=K, width=22)
    elif mouth == "flat":
        d.line([M - 100, my + 30, M + 100, my + 30], fill=K, width=22)
    elif mouth == "scream":
        d.ellipse([M - 110, my - 70, M + 110, my + 200], fill=K)
        d.ellipse([M - 60, my + 90, M + 60, my + 180], fill=(220, 80, 90, 255))
    elif mouth == "teeth":   # zusammengebissen (Wut / Strom)
        d.rounded_rectangle([M - 160, my - 10, M + 160, my + 90], radius=30, fill=K)
        d.rounded_rectangle([M - 140, my + 6, M + 140, my + 74], radius=18, fill=(255, 255, 255, 255))
        for x in range(M - 100, M + 120, 50):
            d.line([x, my + 6, x, my + 74], fill=K, width=8)
    if mustache:
        mc = (40, 26, 20, 255)
        d.chord([M - 210, my - 150, M + 10, my + 10], 180, 360, fill=mc)
        d.chord([M - 10, my - 150, M + 210, my + 10], 180, 360, fill=mc)
        d.ellipse([M - 250, my - 110, M - 170, my - 30], fill=mc)
        d.ellipse([M + 170, my - 110, M + 250, my - 30], fill=mc)
    return _save(im, name, 256)


def sign(name, text, w=1024, h=256, bg=(200, 30, 40), fg=(255, 230, 90), outline=(90, 10, 10), bulbs=True, size=150):
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, w - 8, h - 8], radius=40, outline=fg, width=10)
    f = ImageFont.truetype(FONT, size)
    tw = d.textlength(text, font=f)
    x, y = (w - tw) / 2, (h - size) / 2 - 12
    for ox in range(-8, 9, 2):
        for oy in range(-8, 9, 2):
            d.text((x + ox, y + oy), text, font=f, fill=outline)
    d.text((x, y), text, font=f, fill=fg)
    if bulbs:
        for i in range(24):
            bx = 30 + i * (w - 60) / 23
            for by in (24, h - 24):
                d.ellipse([bx - 9, by - 9, bx + 9, by + 9], fill=(255, 250, 200))
    return _save(im, name)


def digits(name, text, w=256, h=256, fg=(255, 60, 40)):
    im = Image.new("RGB", (w, h), (18, 16, 22))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, int(h * 0.7))
    tw = d.textlength(text, font=f)
    d.text(((w - tw) / 2, h * 0.08), text, font=f, fill=fg)
    return _save(im, name)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    knit("knit_pink", (236, 120, 170)); knit("knit_navy", (52, 62, 110), 11)
    stripes("vest_stripes", (236, 236, 228), (206, 34, 44), 6)
    stripes("awning", (240, 238, 230), (214, 38, 48), 5)
    stripes("counter_front", (240, 236, 226), (212, 36, 46), 7)
    stripes("tent_blue", (240, 236, 226), (46, 98, 200), 6)
    fabric("jacket_white", (236, 236, 240)); fabric("pants_black", (40, 40, 46), 12)
    fabric("pants_white", (226, 226, 230), 13); fabric("shirt_navy", (52, 60, 104), 14)
    denim("denim"); wood("wood_floor", (168, 116, 72)); wood("wood_wall", (140, 86, 54), 5, True, 16)
    wood("counter_top", (196, 146, 92), 4, False, 17)
    plush("plush_brown", (140, 94, 58)); plush("plush_pink", (236, 150, 186), 18); plush("plush_blue", (110, 160, 230), 19)
    plush("plush_tan", (196, 150, 104), 20)
    asphalt("ground"); straw("straw")
    plaid("plaid_red", (190, 40, 40), (40, 30, 60), (250, 220, 120))
    sign("sign_shock", "SHOCK TOWER", size=118); sign("sign_prize", "GRAND PRIZE", 1024, 256, (250, 200, 40), (200, 30, 40), (120, 60, 0), False, 140)
    for n in ("0", "1", "8", "9", "10"):
        digits("timer_" + n, n)
    # Gesichter (klassischer Roblox-Stil: schwarze Ovale, Brauen nur bei Wut/Angst/Trauer)
    face("face_kid_calm", "smile"); face("face_kid_smug", "smirk", "smug"); face("face_kid_angry", "flat", "angry")
    face("face_kid_shock", "o", "up", "wide"); face("face_kid_bored", "flat", "none", "half"); face("face_kid_sad", "sad", "sad")
    face("face_mia_happy", "smile", lashes=True, blush=True)
    face("face_mia_nervous", "flat", "up", lashes=True, blush=True)
    face("face_mia_shock", "scream", "up", "wide", lashes=True)
    face("face_mia_sad", "sad", "sad", lashes=True, blush=True)
    face("face_mia_cry", "sad", "sad", "closed", lashes=True)
    face("face_rick_smug", "smirk", "smug", mustache=True); face("face_rick_laugh", "laugh", "none", "closed", mustache=True)
    face("face_rick_grin", "grin", "none", mustache=True); face("face_rick_angry", "teeth", "angry", mustache=True)
    face("face_rick_shock", "scream", "up", "wide", mustache=True)
    face("face_boy_happy", "grin"); face("face_crowd_smile", "smile")
    print("ok", len(os.listdir(OUT)))
