"""Facecam-Finder: zu einem Meme die passende Reaktion aus der eigenen Facecam-Sammlung finden.

Die Sammlung ist ein Ordner "Facecams" mit Unterordnern je Gefuehl und einer _index.json:
  [{"datei": "Schreck/Duckt sich weg ….mp4", "vorschau": "_vorschau/….jpg", "kategorie": "schreck",
    "ordner": "Schreck", "name": "…", "beschreibung": "…", "sagt": "", "sterne": 1-3, "dauer": s,
    "breite": px, "hoehe": px, "quelle": "…", "von": s, "bis": s, "stichworte": [...],
    "hoehepunkt": s | null  (wann die Reaktion im Clip am staerksten ist),
    "ton": "fast nur er" | "etwas Hintergrund" | "viel Hintergrund" | "stumm"}]

Gesucht wird: eingestellter Ordner (facecam_dir) -> "Facecams" neben dem Snipload-Ordner -> Desktop\\Youtube Shorts\\Facecams
-> Desktop\\Facecams -> Videos\\Facecams.

Das Meme wird ohne KI untersucht: Lautstaerke-Verlauf (lauter Knall nach ruhiger Stelle = Jumpscare, lautester
Moment), Bild (dunkel, Blitz/harter Schnitt, wie viele Schnitte, wie viel Bewegung) und Woerter im Dateinamen.
Daraus gibt es Punkte je Gefuehl; die besten Facecams werden so angelegt, dass ihr Hoehepunkt auf die Stelle im
Meme faellt.
"""
import json
import os
import re
import subprocess
import sys

from . import finish, tools
from .i18n import _
from .util import NO_WINDOW, clean_env

INDEX = "_index.json"
CLEANUP = "_aussortiert.json"   # Liste von Clips, die aus der Sammlung raus sollen (werden nach _aussortiert verschoben)
LEAD_CATS = ("zuschauen", "nachdenklich")  # stilles Zuschauen, das vor eine Reaktion passt
RATE = 10  # Werte je Sekunde
MAX_SECONDS = 300
VIDEO_EXT = (".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".wmv", ".flv", ".gif", ".ts")

# Gefuehle, bei denen die Reaktion auf eine Stelle im Meme gelegt wird (die anderen laufen einfach mit)
MOMENT = {"schreck", "schrei", "schock", "fassungslos", "staunen", "lachen", "grinsen", "cringe", "verwirrt"}
CALM = {"traurig", "aww", "zuschauen", "nachdenklich", "nervoes", "muede", "chillen"}
REACT_DELAY = 0.25  # so viel spaeter als der Knall kommt eine echte Reaktion

# Woerter im Dateinamen -> Gefuehl (Englisch und Deutsch, klein geschrieben; Emojis zaehlen auch)
KEYWORDS = {
    "schreck": ["jumpscare", "jump scare", "scare", "scary", "horror", "creepy", "ghost", "monster", "scream",
                "fnaf", "backrooms", "herobrine", "spooky", "haunted", "entity", "skinwalker", "nightmare", "grusel",
                "gruselig", "angst", "erschreck", "😱", "👻"],
    "schock": ["omg", "no way", "wtf", "shock", "shocked", "unexpected", "plot twist", "what the", "🤯", "😳", "😨"],
    "staunen": ["build", "builds", "craziest", "insane", "satisfying", "illusion", "glitch", "hack", "hacks", "trick",
                "tricks", "biggest", "longest", "fastest", "redstone", "seed", "parkour", "speedrun", "record",
                "castle", "machine", "farm", "secret", "impossible", "art", "artwork", "realistic", "shader", "mod",
                "wow", "krass", "unglaublich", "🤩"],
    "lachen": ["funny", "lol", "lmao", "meme", "fail", "fails", "troll", "prank", "joke", "witzig", "lustig", "😂",
               "🤣", "💀", "☠", "😭"],
    "fassungslos": ["cooked", "trap", "trapped", "scam", "scammed", "griefed", "stolen", "destroyed", "ruined",
                    "lost everything", "gone wrong", "worst", "noo", "😩", "🤦"],
    "traurig": ["sad", "rip", "miss", "technoblade", "goodbye", "cry", "crying", "emotional", "tribute", "memorial",
                "last", "never gave up", "traurig", "💔", "😔", "😢", "🥲"],
    "aww": ["cute", "wholesome", "love", "send this", "favourite person", "favorite person", "dog", "cat", "puppy",
            "kitten", "baby", "friend", "friendship", "gift", "süß", "suess", "❤", "💝", "🥺", "🥰"],
    "cringe": ["cringe", "weird", "awkward", "sus", "ohio", "skibidi", "rizz", "bruh", "😬"],
    "verwirrt": ["confused", "huh", "explain", "makes no sense", "???", "🤔", "😕"],
    "schrei": ["hype", "victory", "lets go", "let's go", "clutch", "win", "goal", "🔥"],
    "nachdenklich": ["quiz", "guess", "riddle", "puzzle", "which one", "can you", "spot the", "find the", "iq",
                     "iq test", "rätsel", "raetsel", "🧠"],
    "muede": ["boring", "sleep", "tired", "slow", "langweilig", "😴"],
}


# ------------------------------------------------------------------ Sammlung
def _exe_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return None


def candidates(cfg):
    out = []
    if cfg.get("facecam_dir"):
        out.append(cfg["facecam_dir"])
    exe = _exe_dir()
    if exe:
        out += [os.path.join(os.path.dirname(exe), "Facecams"), os.path.join(exe, "Facecams")]
    home = os.path.expanduser("~")
    for desk in (os.path.join(home, "Desktop"), os.path.join(home, "OneDrive", "Desktop")):
        out += [os.path.join(desk, "Youtube Shorts", "Facecams"), os.path.join(desk, "Facecams")]
    out.append(os.path.join(home, "Videos", "Facecams"))
    seen, res = set(), []
    for d in out:
        k = os.path.normcase(os.path.abspath(d))
        if k not in seen:
            seen.add(k)
            res.append(d)
    return res


def _num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def load(cfg):
    """-> {"found", "folder", "items", "looked"} - items mit absoluten Pfaden, nur Dateien, die es gibt."""
    looked = candidates(cfg)
    for d in looked:
        p = os.path.join(d, INDEX)
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8-sig") as f:
                raw = json.load(f)
        except (OSError, ValueError):
            continue
        _cleanup(d)
        items = []
        for e in raw if isinstance(raw, list) else []:
            if not isinstance(e, dict) or not e.get("datei"):
                continue
            path = os.path.normpath(os.path.join(d, str(e["datei"]).replace("/", os.sep)))
            if not os.path.isfile(path):
                continue
            thumb = e.get("vorschau")
            thumb = os.path.normpath(os.path.join(d, str(thumb).replace("/", os.sep))) if thumb else None
            peak = e.get("hoehepunkt")
            items.append({
                "id": str(e["datei"]), "path": path, "thumb": thumb if thumb and os.path.isfile(thumb) else None,
                "cat": str(e.get("kategorie") or "zuschauen"), "folder": str(e.get("ordner") or ""),
                "name": str(e.get("name") or os.path.splitext(os.path.basename(path))[0]),
                "desc": str(e.get("beschreibung") or ""), "says": str(e.get("sagt") or ""),
                "stars": int(_num(e.get("sterne"), 2)), "dur": _num(e.get("dauer"), 0.0),
                "w": int(_num(e.get("breite"), 0)), "h": int(_num(e.get("hoehe"), 0)),
                "peak": None if peak is None else _num(peak, None), "sound": str(e.get("ton") or ""),
                "tags": [str(x) for x in e.get("stichworte") or []], "source": str(e.get("quelle") or ""),
                "still": bool(e.get("still")), "look": _look(e.get("look")),
                "jumpscare": e.get("jumpscare") if isinstance(e.get("jumpscare"), dict) else None,
                "fake": e.get("fake") if isinstance(e.get("fake"), dict) else None,
            })
        return {"found": True, "folder": d, "items": items, "looked": looked}
    return {"found": False, "folder": looked[0] if looked else "", "items": [], "looked": looked}


def _look(v):
    if isinstance(v, list) and len(v) == 36:
        try:
            return [float(x) for x in v]
        except (TypeError, ValueError):
            return None
    return None


def _inside(folder, path):
    try:
        a = os.path.normcase(os.path.abspath(folder))
        return os.path.commonpath([a, os.path.normcase(os.path.abspath(path))]) == a
    except ValueError:
        return False


def _cleanup(folder):
    """Clips, die aus der Sammlung geflogen sind, einmalig nach _aussortiert verschieben (nicht loeschen)."""
    p = os.path.join(folder, CLEANUP)
    if not os.path.isfile(p):
        return
    try:
        with open(p, encoding="utf-8-sig") as f:
            names = json.load(f)
    except (OSError, ValueError):
        return
    dest = os.path.join(folder, "_aussortiert")
    for rel in names if isinstance(names, list) else []:
        src = os.path.normpath(os.path.join(folder, str(rel).replace("/", os.sep)))
        if not _inside(folder, src) or _inside(dest, src) or not os.path.isfile(src):
            continue
        dst = os.path.join(dest, os.path.relpath(src, folder))
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if os.path.exists(dst):
                os.remove(dst)
            os.replace(src, dst)
        except OSError:
            pass
    try:
        os.makedirs(dest, exist_ok=True)
        os.replace(p, os.path.join(dest, "erledigt.json"))
    except OSError:
        pass


# ------------------------------------------------------------------ Meme untersuchen
def _run(cmd, timeout=240):
    return subprocess.run(cmd, capture_output=True, timeout=timeout, creationflags=NO_WINDOW, env=clean_env(),
                          stdin=subprocess.DEVNULL)


def _curves(path, progress=None):
    """Lautstaerke (dB) und Bildwerte (Helligkeit, Aenderung) je 1/RATE s."""
    import numpy as np
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise RuntimeError(_("ffmpeg is missing – install it in the settings first."))
    hop = 16000 // RATE
    if progress:
        progress(0.1, _("Listening to the meme …"))
    r = _run([ff, "-v", "error", "-t", str(MAX_SECONDS), "-i", path, "-vn", "-ac", "1", "-ar", "16000",
              "-f", "s16le", "-"])
    x = np.frombuffer(r.stdout or b"", np.int16).astype(np.float32) / 32768.0
    n = len(x) // hop
    if n:
        rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
        db = 20 * np.log10(rms + 1e-5)
    else:
        db = np.zeros(0, np.float32)
    if progress:
        progress(0.45, _("Looking at the picture …"))
    W, H = 64, 36
    r = _run([ff, "-v", "error", "-t", str(MAX_SECONDS), "-i", path, "-an", "-vf",
              f"fps={RATE},scale={W}:{H},format=gray", "-f", "rawvideo", "-"])
    raw = np.frombuffer(r.stdout or b"", np.uint8)
    nf = len(raw) // (W * H)
    if nf:
        fr = raw[: nf * W * H].reshape(nf, H, W).astype(np.float32)
        bright = fr.mean(axis=(1, 2))
        diff = np.concatenate([[0.0], np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2))])
    else:
        bright = diff = np.zeros(0, np.float32)
    m = max(len(db), nf)
    if m == 0:
        raise RuntimeError(_("Couldn't read this video."))
    if len(db) < m:
        db = np.concatenate([db, np.full(m - len(db), -100.0)])
    if nf < m:
        fill = bright[-1] if nf else 0.0
        bright = np.concatenate([bright, np.full(m - nf, fill)])
        diff = np.concatenate([diff, np.zeros(m - nf)])
    return db, bright, diff


def _smooth(a, n):
    import numpy as np
    if n <= 1 or len(a) < 2:
        return a
    k = np.ones(n) / n
    return np.convolve(np.pad(a, (n // 2, n - 1 - n // 2), mode="edge"), k, mode="valid")


def _bangs(db):
    """Laute Knalle: der Pegel springt binnen 0,3 s deutlich ueber die 1,5 s davor."""
    import numpy as np
    n = len(db)
    if n < 10:
        return []
    loud = float(np.percentile(db, 75))
    out = []
    for i in range(15, n):
        pre = float(np.median(db[max(0, i - 15):i]))
        if pre < -60 and i < 30:
            continue  # der Ton faengt erst an - das ist kein Knall
        peak = float(db[i:i + 3].max())
        rise = peak - pre
        if rise >= 14.0 and peak >= loud - 1.0 and peak > -45:
            out.append((i, rise, pre, peak))
    # pro 2 s nur den staerksten behalten
    out.sort(key=lambda x: -x[1])
    keep = []
    for c in out:
        if all(abs(c[0] - k[0]) > 2 * RATE for k in keep):
            keep.append(c)
    keep.sort()
    return [{"t": round(i / RATE, 2), "rise": round(rise, 1), "before": round(pre, 1), "level": round(peak, 1)}
            for i, rise, pre, peak in keep]


def _cuts(diff):
    import numpy as np
    if len(diff) < 3:
        return []
    med = float(np.median(diff)) + 1e-3
    thr = max(22.0, med * 5)
    idx = [i for i in range(1, len(diff)) if diff[i] > thr and diff[i] >= diff[i - 1]]
    out = []
    for i in idx:
        if not out or i - out[-1] > 3:
            out.append(i)
    return out


def _words(name):
    s = name.lower().replace("_", " ").replace("-", " ").replace(".", " ")
    s = re.sub(r"\s+", " ", s)
    return f" {s} "


def _keyword_hits(name):
    s = _words(name)
    hits = {}
    for cat, words in KEYWORDS.items():
        found = []
        for w in words:
            if not w.isascii() or " " in w:
                ok = w in s
            else:
                ok = re.search(r"(?<![a-zäöüß])" + re.escape(w) + r"(?![a-zäöüß])", s) is not None
            if ok:
                found.append(w)
        if found:
            hits[cat] = found
    return hits


def _clock(t):
    """Zeit als m:ss fuer die Begruendungen."""
    t = max(0.0, float(t))
    m, s = divmod(int(round(t)), 60)
    return f"{m}:{s:02d}"


def analyze(path, progress=None):
    """-> {"duration", "curve", "bangs", "cuts", "moment", "features", "scores", "reasons"}"""
    import numpy as np
    info = finish.probe(path)
    db, bright, diff = _curves(path, progress)
    if progress:
        progress(0.8, _("Choosing facecams …"))
    n = len(db)
    dur = float(info.get("duration") or n / RATE)
    audible = db > -60
    has_audio = bool(audible.any())
    med_db = float(np.median(db[audible])) if has_audio else -100.0
    dyn = float(np.percentile(db, 95) - np.percentile(db, 10)) if has_audio else 0.0
    dark = float(np.median(bright)) < 60
    cuts = _cuts(diff)
    cut_rate = len(cuts) / max(1.0, dur) * 10
    motion = float(np.median(diff))
    bangs = _bangs(db) if has_audio else []
    # gleichmaessiger Pegel ueber lange Strecken = eher Musik
    near = np.abs(_smooth(db, 5) - med_db) < 6 if has_audio else np.zeros(n, bool)
    music = has_audio and float(near.mean()) > 0.7 and med_db > -32 and dur > 4
    quiet = has_audio and med_db < -34
    # Hoehepunkt ohne Knall: lauteste Sekunde, bei flachem Ton die groesste Bildaenderung in der zweiten Haelfte
    s_db, s_diff = _smooth(db, 10), _smooth(diff, 5)
    lo = min(n - 1, int(0.5 * RATE))
    if has_audio and dyn > 8:
        peak_i = lo + int(np.argmax(s_db[lo:])) if n > lo else 0
    else:
        half = n // 2
        peak_i = half + int(np.argmax(s_diff[half:])) if n > half else 0
    flashes = [c / RATE for c in cuts if abs(bright[c] - bright[max(0, c - 3)]) > 40]

    scores = {k: 0.0 for k in KEYWORDS}
    scores.update({"zuschauen": 0.35, "grinsen": 0.5, "nervoes": 0.0})
    scores["lachen"] += 0.6
    reasons = []
    hits = _keyword_hits(os.path.splitext(os.path.basename(path))[0])
    for cat, found in hits.items():
        scores[cat] = scores.get(cat, 0.0) + 1.6 + 0.4 * (len(found) - 1)
    main = None
    if bangs:
        b = max(bangs, key=lambda x: x["rise"])
        main = b
        calm_before = b["before"] < med_db - 3 or b["before"] < -35
        if music and not dark:
            # Knall in laufender Musik: eher ein Drop oder die Aufloesung als ein Jumpscare
            scores["schreck"] += 1.0 if b["rise"] >= 20 else 0.5
            scores["schock"] += 0.9
            scores["staunen"] += 0.4
        elif b["rise"] >= 20:
            scores["schreck"] += 2.0
            scores["schock"] += 0.8
        else:
            scores["schreck"] += 0.9
            scores["schock"] += 0.9
        drop = music and not dark
        if calm_before and not drop:
            scores["schreck"] += 0.5
            if b["t"] >= 3:
                scores["nervoes"] += 0.9
                reasons.append(("buildup", {"time": _clock(b["t"])}))
        if dark:
            scores["schreck"] += 0.6
        if any(abs(f - b["t"]) < 0.6 for f in flashes):
            scores["schreck"] += 0.4
            reasons.insert(0, ("flash", {"time": _clock(b["t"])}))
        reasons.insert(0, ("bang_quiet" if calm_before and not drop else "bang", {"time": _clock(b["t"])}))
    if dark:
        reasons.append(("dark", {}))
        scores["schreck"] += 0.3
    if music and not bangs:
        scores["staunen"] += 0.6
        scores["aww"] += 0.2
        reasons.append(("music", {}))
    if cut_rate >= 4:
        scores["lachen"] += 0.4
        scores["schrei"] += 0.2
        reasons.append(("cuts", {"n": round(cut_rate)}))
    elif cut_rate <= 1 and motion < 4 and has_audio and not bangs:
        scores["traurig"] += 0.4
        scores["aww"] += 0.4
        scores["nachdenklich"] += 0.3
        scores["zuschauen"] += 0.3
        reasons.append(("calm", {}))
    if quiet and not bangs:
        scores["traurig"] += 0.3
        scores["aww"] += 0.2
    if dur > 60 and motion < 4:
        scores["muede"] += 0.5
    if not has_audio:
        reasons.append(("silent", {}))
    if not bangs:
        reasons.append(("peak", {"time": _clock(peak_i / RATE)}))
    for cat, found in hits.items():
        reasons.append(("word", {"word": found[0]}))
    moment = main["t"] if main else round(peak_i / RATE, 2)
    # fuer die Kurve in der Oberflaeche: hoechstens 600 Punkte, 0..1
    step = max(1, n // 600)
    c = db[: n - n % step].reshape(-1, step).max(axis=1) if n >= step else db
    lo_db, hi_db = (float(np.percentile(c, 5)), float(c.max())) if len(c) else (0.0, 1.0)
    curve = [round(float(v), 3) for v in np.clip((c - lo_db) / max(1e-3, hi_db - lo_db), 0, 1)]
    return {
        "duration": round(dur, 2), "width": info.get("w"), "height": info.get("h"),
        "curve": curve, "curve_step": step / RATE, "bangs": bangs, "cuts": [round(c / RATE, 2) for c in cuts],
        "moment": moment, "moment_kind": "bang" if main else "peak",
        "features": {"dark": dark, "music": bool(music), "quiet": bool(quiet), "cut_rate": round(cut_rate, 1),
                     "motion": round(motion, 1), "audio": has_audio, "loudness": round(med_db, 1)},
        "scores": {k: round(v, 2) for k, v in scores.items()}, "reasons": reasons, "words": hits,
    }


# ------------------------------------------------------------------ Vorschlaege
def place(item, meme):
    """Wann die Facecam im Meme beginnt ("at") und ab welcher Stelle im Clip ("from")."""
    dur = meme["duration"]
    if item["cat"] == "nervoes" and meme.get("moment_kind") == "bang":
        # die angespannte Facecam laeuft bis zum Knall
        at = max(0.0, meme["moment"] - item["dur"])
        return {"at": round(at, 2), "from": round(max(0.0, item["dur"] - meme["moment"]), 2), "hit": meme["moment"]}
    if item["cat"] in MOMENT and item.get("peak") is not None:
        target = min(dur, meme["moment"] + REACT_DELAY)
        start = target - item["peak"]
        if start >= 0:
            return {"at": round(start, 2), "from": 0.0, "hit": meme["moment"]}
        return {"at": 0.0, "from": round(-start, 2), "hit": meme["moment"]}
    return {"at": 0.0, "from": 0.0, "hit": None}


def _item_score(item, cat, meme):
    s = item["stars"] * 1.0
    snd = item.get("sound")
    if snd == "fast nur er":
        s += 0.3
    elif snd == "etwas Hintergrund":
        s += 0.15
    elif snd == "stumm":
        s += 0.0 if cat in CALM else -0.4
    if cat in CALM:
        s += 0.3 if item["dur"] >= min(meme["duration"], 8) else 0.0
        s += 0.6 if item.get("still") else 0.0
    elif item.get("peak") is not None:
        s += 0.2
    return s


def _look_dist(a, b):
    """Wie verschieden sehen zwei Clips aus? Farben im 4x3-Raster; das Shirt (unten Mitte) zaehlt am meisten,
    weil der Raum fast immer derselbe ist."""
    if not a or not b or len(a) != len(b):
        return 999.0
    allv = (sum((x - y) ** 2 for x, y in zip(a, b)) / len(a)) ** 0.5
    shirt = (sum((a[i] - b[i]) ** 2 for i in range(27, 33)) / 6) ** 0.5
    return 0.35 * allv + 0.65 * shirt


def lead_for(item, at, lib_items):
    """Stilles Zuschauen fuer die Zeit vor der Reaktion: am liebsten aus derselben Aufnahme, sonst mit
    gleichem Raum/Shirt (Farben), lang genug. None, wenn nichts passt."""
    if at < 1.0:
        return None
    best, best_s = None, None
    for x in lib_items:
        if x["id"] == item["id"] or x["cat"] not in LEAD_CATS or not x.get("still"):
            continue
        same = bool(item.get("source")) and x.get("source") == item.get("source")
        d = _look_dist(x.get("look"), item.get("look"))
        # gleiche Aufnahme ist am besten - manche Quellen sind aber aus mehreren Streams zusammengeschnitten
        if d > (18 if same else 11):
            continue
        sc = -d + (25 if same else 0) + (0 if x["dur"] >= at else -15) + x.get("stars", 2) * 2
        if best_s is None or sc > best_s:
            best, best_s = x, sc
    if not best:
        return None
    return {"id": best["id"], "from": round(max(0.0, best["dur"] - at), 2), "until": round(at, 2)}


def suggest(lib_items, meme, n=6):
    """-> (Gefuehle nach Punkten, Vorschlaege) - je Vorschlag Facecam-id, Gefuehl, Einsatz, Punkte
    und bei spaeter Reaktion ein stiller Clip davor ("lead")."""
    by_cat = {}
    for it in lib_items:
        by_cat.setdefault(it["cat"], []).append(it)
    ranked = sorted(((c, s) for c, s in meme["scores"].items() if by_cat.get(c)), key=lambda x: -x[1])
    if not ranked:
        return [], []
    quota = [3, 2, 1]
    out, used_src = [], set()
    for k, (cat, score) in enumerate(ranked[:3]):
        items = sorted(by_cat[cat], key=lambda it: -_item_score(it, cat, meme))
        take = quota[k]
        for it in items:
            if take <= 0 or len(out) >= n:
                break
            if it["source"] in used_src and len(items) > take:
                continue
            used_src.add(it["source"])
            pl = place(it, meme)
            sug = {"id": it["id"], "cat": cat, "score": round(score, 2), **pl}
            if cat in MOMENT:
                lead = lead_for(it, pl["at"], lib_items)
                if lead:
                    sug["lead"] = lead
            out.append(sug)
            take -= 1
    # Immer auch einmal einfach nur still zuschauen anbieten (laeuft ueber das ganze Meme)
    if not any(o["cat"] in CALM for o in out):
        calm = [it for it in by_cat.get("zuschauen", []) if it.get("still")]
        calm.sort(key=lambda it: (-(it["dur"] >= meme["duration"]), -it["stars"], -it["dur"]))
        if calm:
            it = calm[0]
            if len(out) >= n:
                out = out[:n - 1]
            out.append({"id": it["id"], "cat": "zuschauen", "score": 0.0, "at": 0.0, "from": 0.0, "hit": None})
    return [{"cat": c, "score": s} for c, s in ranked], out


def is_video(path):
    return os.path.splitext(path)[1].lower() in VIDEO_EXT
