"""Fake-Reaction fuer normale Clips: oben schaut DrDonut still zu, genau beim Hoehepunkt des Clips macht er das passende
Gesicht (staunen, lachen, Hand vor dem Mund, …). Unten laeuft der Clip mit seinem eigenen Ton.

- Das Video ist genau so lang wie der Clip: fertig, wenn der Clip fertig ist.
- Vorlauf, Reaktion und was direkt danach kommt sind echt (eine Aufnahme am Stueck). Davor wartet er und danach schaut er
  weiter - beides aus ruhigen Stuecken derselben Aufnahme, immer vorwaerts, mit weichen Uebergaengen an Stellen, an
  denen er fast genauso sitzt (zuschauen.py). Nichts laeuft rueckwaerts, nichts wiederholt sich sichtbar.
- Welche Reaktion: die passenden (Art des Clips, dann verwandte) werden der Reihe nach durchgeplant (choose) - zuerst
  die, bei denen alles echt ist; genommen wird die erste ohne sichtbare Uebergaenge, sonst die sauberste.
- Er reagiert DELAY Sekunden nach dem Hoehepunkt (so schnell reagiert man echt).
- Sein Ton ist aus (er sagt nichts); nur bei Reaktionen, in denen man nur ihn hoert ("ton": "voice"), kommt sein
  kurzer Ausruf (Oh, Lachen) leise dazu - nur der Ausruf, nicht was er danach sagt.

Reaktionen kommen aus der Facecam-Sammlung (facefind): Clips mit
  "fake": {"art": "staunen", "einsatz": 24.1, "ende": 26.2, "ton": "mute" | "voice",
           "ruhig": [[0.5, 6.9], [9.9, 23.8], ...],   ruhige Stuecke (er schaut still zu) - daraus wird gewartet
           "vorlauf": 13.7,                           ab hier laeuft es echt bis zur Reaktion (ruhig, am Stueck)
           "nach": 36.8,                              bis hier darf es nach der Reaktion echt weiterlaufen
           "gesicht": [x, y, w, h]}                   wo sein Gesicht im Bild ist (Mund soll an Spruengen gleich sein)
(Sekunden im Clip). Liegt "nach" in einem ruhigen Stueck (oder faengt bis 1,5 s danach eins an, oder steht "weiter": true
dabei), kann er danach beliebig lange weiterschauen; sonst reicht die Reaktion nur bis "nach". In "ruhig" nur Stellen,
an denen er wirklich nur guckt (Mund still) - sonst sieht man ihn reden, ohne dass etwas zu hoeren ist. Zwischen "vorlauf" und "nach" darf die Aufnahme keinen
Schnitt haben (ausser genau beim Einsatz), die ruhigen Stuecke auch nicht. Alte Eintraege mit "ruhig": [a, b] gehen auch (ein Stueck, Vorlauf ab a)."""
import os
import random
import shutil
import subprocess
import tempfile

from . import finish, jumpscare, tools, zuschauen
from .util import NO_WINDOW, clean_env

W, H, FPS = jumpscare.W, jumpscare.H, jumpscare.FPS
# Aufbau wie in deinen Shorts: Facecam 1080x616, darunter der schwarze Balken mit dem Titel genau in der Mitte (so
# hoch wie der Titel es braucht: grosse Schrift, eng drumherum - titelmass.band_hoehe), darunter der Clip
CAM_H = 616
MEME_H = H - CAM_H      # 1304: Balken + Clip
BAND_H = 120            # schwarzer Balken zwischen Facecam und Clip - dort sitzt dein Titel, mittig (passt sich
#                         beim Schneiden dem Titel an: titelmass.band_hoehe, eine Zeile meist 100-140 px)
DELAY = 0.30            # so lange nach dem Hoehepunkt faengt seine Reaktion an
VOICE_DB = -4.0         # sein Ausruf etwas leiser als der Clip
ARTEN = ("staunen", "lachen", "grinsen", "schock", "fassungslos", "cringe", "aww", "traurig", "nachdenklich", "trocken")
# "trocken": er reagiert gar nicht, guckt nur (bloed) weiter - kurz nach dem Hoehepunkt ist Schluss. Facecams mit
# "art": "trocken" sind echte Aufnahmen davon (z. B. aus deinem Nuke-Short): die laufen ganz normal, "einsatz" ist dann
# die Stelle, die auf den Hoehepunkt des Clips faellt. Fehlen die, nimmt er von anderen Reaktionen das stille Zuschauen davor.
# Was passt, wenn die gewuenschte Art fehlt
NAECHSTE = {"staunen": ["schock", "fassungslos"], "schock": ["staunen", "fassungslos"],
            "fassungslos": ["schock", "staunen"], "lachen": ["grinsen", "fassungslos"], "grinsen": ["lachen", "aww"],
            "cringe": ["fassungslos", "lachen"], "aww": ["grinsen", "staunen"], "traurig": ["aww"],
            "nachdenklich": ["staunen"]}


class FakeError(Exception):
    pass


def _f(v, d=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _ranges(v):
    """[[a, b], ...] oder [a, b] -> Liste (a, b)"""
    if not isinstance(v, (list, tuple)) or not v:
        return []
    if all(isinstance(x, (int, float)) for x in v) and len(v) == 2:
        v = [v]
    out = []
    for x in v:
        if isinstance(x, (list, tuple)) and len(x) == 2:
            a, b = _f(x[0]), _f(x[1])
            if a is not None and b is not None and b - a >= 0.3:
                out.append((max(0.0, a), b))
    return sorted(out)


def _box(v):
    """Gesicht im Bild der Datei (x, y, w, h) - fuer den Mundvergleich an Spruengen."""
    if isinstance(v, (list, tuple)) and len(v) == 4 and all(isinstance(x, (int, float)) for x in v) and v[2] > 0 < v[3]:
        return [float(x) for x in v]
    return None


def reactions(lib_items):
    """Reaktionen mit Vorlauf aus der Facecam-Sammlung."""
    out = []
    for it in lib_items or []:
        fk = it.get("fake")
        if not isinstance(fk, dict) or not it.get("path") or not os.path.isfile(it["path"]):
            continue
        ein, end = _f(fk.get("einsatz")), _f(fk.get("ende"))
        pool = _ranges(fk.get("ruhig"))
        if ein is None or end is None or not pool or end <= ein:
            continue
        pool = [(a, min(b, ein - 0.3) if a < ein < b + 0.3 else b) for a, b in pool]   # nicht in die Reaktion
        pool = [(a, b) for a, b in pool if b - a >= 0.3 and not (a < ein + 0.3 and b > ein - 0.3)]
        if not pool:
            continue
        before = [(a, b) for a, b in pool if b <= ein]
        vor = _f(fk.get("vorlauf"))
        if vor is None:
            vor = before[-1][0] if before and ein - before[-1][1] < 0.8 else max(0.0, ein - 1.0)
        vor = min(max(0.0, vor), ein - 0.3)
        for a, b in before:                         # liegt der Vorlauf in einem ruhigen Stueck, darf es dort frueher anfangen
            if a <= vor <= b + 0.05 and ein - b < 0.8:
                vor = min(vor, a)
        dur = _f(it.get("dur"), 0.0)
        w, h = int(it.get("w") or 0), int(it.get("h") or 0)
        if dur <= 0 or not w or not h:
            pr = finish.probe(it["path"])
            dur = dur if dur > 0 else _f(pr.get("duration"), 0.0)
            w, h = w or int(pr.get("w") or 0), h or int(pr.get("h") or 0)
        if not w or not h:
            continue
        end = min(end, dur or end)
        nach = _f(fk.get("nach"), end)
        nach = max(end, min(nach, dur or nach))
        # liegt "nach" in einem ruhigen Stueck, laeuft es dort echt weiter (bis zu dessen Ende)
        weiter = False
        for a, b in pool:
            if a > ein - 0.3 and a - 0.05 <= nach <= b:
                nach, weiter = max(nach, b), True
        # sonst: faengt kurz danach ein ruhiges Stueck an, dorthin weich ueberblenden (z. B. ueber einen Schnitt hinweg)
        weiter = weiter or any(a - 1.5 <= nach <= b + 0.05 for a, b in pool if a > ein - 0.3 and b > nach)
        weiter = weiter or bool(fk.get("weiter"))           # von Hand geprueft: der Uebergang danach sieht gut aus
        out.append({"id": it["id"], "path": it["path"], "name": it.get("name") or os.path.basename(it["path"]),
                    "thumb": it.get("thumb"), "w": w, "h": h, "dur": dur, "art": str(fk.get("art") or it.get("cat") or ""),
                    "einsatz": ein, "ende": end, "pool": pool, "vorlauf": vor, "nach": nach, "weiter": weiter,
                    "ruhe": round(sum(b - a for a, b in pool), 2), "gesicht": _box(fk.get("gesicht")),
                    "ruhe_vor": round(sum(min(b, ein - 0.25) - a for a, b in pool if a < ein - 0.25), 2),
                    "ton": "voice" if fk.get("ton") == "voice" else "mute", "stars": int(_f(it.get("stars"), 2) or 2),
                    "ganz": bool(fk.get("ganz"))})     # ganze Aufnahme ist Zuschauen (z. B. traurig), keine Reaktion
    return out


def length(r):
    """So lange dauert die Reaktion selbst (ab Einsatz)."""
    return r["ende"] - r["einsatz"]


def reicht(r):
    """So lange (ab Einsatz) kann es nach der Reaktion echt weitergehen - unendlich, wenn er danach weiterschauen kann."""
    return float("inf") if r.get("weiter") else r.get("nach", r["ende"]) - r["einsatz"]


def kandidaten(reacts, art, used=(), seed=None, pick_id=None, need=0.0, wait=0.0):
    """Reaktionen in der Reihenfolge, in der sie passen (die gewaehlte zuerst, sonst die Art des Clips). need = so lange
    laeuft der Clip ab seinem Einsatz noch (so lange muss die Aufnahme reichen), wait = so lange wartet er vorher (so viel
    ruhiges Material braucht es).
    - Lieber eine verwandte Art (Schock statt Fassungslos), als dass die Aufnahme nicht reicht.
    - In einem Video nicht zweimal dieselbe, wenn es anders geht.
    - Reaktionen mit 1 Stern nur, wenn man sie selbst auswaehlt."""
    if not reacts:
        raise FakeError("keine Reaktion")
    out, seen = [], set()

    def add(lst):
        for x in lst:
            if x["id"] not in seen:
                seen.add(x["id"])
                out.append(x)

    if pick_id:
        add([x for x in reacts if x["id"] == pick_id])
    rnd = random.Random(seed)
    # echtes "nur Gucken" (trocken, oder die ganze Aufnahme lang traurig) ist keine Reaktion - fuer andere Arten nur,
    # wenn man es selbst auswaehlt
    reacts = [x for x in reacts if x["id"] == pick_id or not (x.get("ganz") or (x["art"] == "trocken" and art != "trocken"))
              ] or list(reacts)
    good = [x for x in reacts if x["stars"] >= 2] or list(reacts)
    nah = [art] + [a for a in NAECHSTE.get(art, []) if a != art]
    weiter_weg = []
    for a in nah[1:]:
        weiter_weg += [b for b in NAECHSTE.get(a, []) if b not in nah and b not in weiter_weg]
    rest = [a for a in ARTEN if a not in nah and a not in weiter_weg]
    need = max(0.0, float(need or 0.0))
    wait = max(0.0, float(wait or 0.0))

    def material(x):
        """-> (Warten braucht, ruhiges Material dafuer, insgesamt braucht, Material insgesamt) in Sekunden"""
        lead = x["einsatz"] - x.get("vorlauf", 0.0)
        real_post = x.get("nach", x["ende"]) - x["einsatz"]
        still_post = max(0.0, real_post - length(x))          # ruhiger echter Teil nach der Reaktion
        frei = max(0.0, x.get("ruhe", 0.0) - lead - still_post)
        frei_vor = max(0.0, x.get("ruhe_vor", x.get("ruhe", 0.0)) - lead)   # zum Warten nur Material von vorher
        vor = max(0.0, wait - lead)
        return vor, frei_vor, vor + max(0.0, need - real_post), frei

    def fits(x):
        # reicht die Aufnahme bis zum Ende des Clips, und gibt es genug ruhiges Material fuers Warten (und, wenn er
        # nach der Reaktion weiterschaut, auch dafuer)? Jedes Stueck darf hoechstens einmal wiederkommen.
        if reicht(x) < need - 0.05:
            return False
        vor, frei_vor, brauch, frei = material(x)
        return (vor <= 0.05 or vor <= 1.6 * frei_vor) and (brauch <= 0.05 or brauch <= 1.6 * frei)

    def bequem(x):
        """genug Material, dass sich gar nichts wiederholen muss"""
        vor, frei_vor, brauch, frei = material(x)
        return vor <= frei_vor + 0.05 and brauch <= frei + 0.05

    def ordered(c, by_len):
        rnd.shuffle(c)                                      # Gleichstand: zufaellig
        if by_len:
            return sorted(c, key=lambda x: (-min(reicht(x), 1e6), -x["stars"], not bequem(x)))
        return sorted(c, key=lambda x: (-x["stars"], not bequem(x)))

    for arts, cond, by_len in ((nah, lambda x: x["id"] not in used and fits(x), False),
                               (nah, fits, False),
                               (weiter_weg, lambda x: x["id"] not in used and fits(x), False),
                               (nah, lambda x: x["id"] not in used, True),
                               (nah + weiter_weg + rest, fits, False),
                               (nah + weiter_weg + rest, lambda x: True, True)):
        for a in arts:
            add(ordered([x for x in good if x["art"] == a and cond(x)], by_len))
    add(ordered(list(good), False))
    return out


def pick(reacts, art, used=(), seed=None, pick_id=None, need=0.0, wait=0.0):
    """Die am besten passende Reaktion (siehe kandidaten)."""
    return kandidaten(reacts, art, used, seed, pick_id, need, wait)[0]


def trocken(reacts, dur, used=(), seed=None, pick_id=None):
    """Fuer "trocken" (er guckt nur): zuerst echte Aufnahmen davon ("art": "trocken" in der Sammlung), sonst von jeder
    Reaktion nur das stille Zuschauen davor - die laengsten zuerst (dann ist alles echt), die Reaktion selbst kommt nie
    ins Bild."""
    rnd = random.Random(seed)
    out = []
    for r in reacts:
        if (r["stars"] < 2 or r.get("ganz")) and r["id"] != pick_id:     # traurig gucken passt nicht zu trocken
            continue
        if r["art"] == "trocken":                         # echte Aufnahme: laeuft normal, Einsatz = Hoehepunkt
            out.append(dict(r, ton="mute"))
            continue
        e2 = r["einsatz"] - 0.45                          # Schluss kurz bevor er reagiert
        if e2 - r.get("vorlauf", 0.0) < 1.0:
            continue
        out.append(dict(r, einsatz=e2, nach=e2, weiter=False, ton="mute", art="trocken", nur_vorlauf=True))
    rnd.shuffle(out)
    out.sort(key=lambda x: (x["id"] != pick_id, bool(x.get("nur_vorlauf")), x["id"] in used,
                            not (x["einsatz"] - x.get("vorlauf", 0.0) >= dur - 0.05),
                            -min(x["einsatz"] - x.get("vorlauf", 0.0), dur)))
    return out


def traurig(reacts, dur, used=(), seed=None, pick_id=None):
    """Fuer traurige Clips: er guckt die ganze Zeit nur traurig zu (Facecams mit "ganz" in der Sammlung, ruhige Stellen
    ohne Reden und ohne Augen-hin-und-her) - die mit dem meisten Material zuerst, dann muss sich am wenigsten
    wiederholen. Gibt es keine, das stille Zuschauen vor anderen Reaktionen (wie bei "trocken")."""
    rnd = random.Random(seed)
    out = [dict(r, ton="mute") for r in reacts
           if r.get("ganz") and (r["art"] == "traurig" or r["id"] == pick_id) and (r["stars"] >= 2 or r["id"] == pick_id)]
    rnd.shuffle(out)
    out.sort(key=lambda x: (x["id"] != pick_id, x["id"] in used, -min(x["ruhe"], dur)))
    if not out:
        out = trocken([r for r in reacts if not r.get("ganz")], dur, used, seed, pick_id)
    return out


TEMPO_MIN = 0.8         # so viel langsamer darf seine Facecam laufen, wenn sie fuer einen langen traurigen Clip nicht reicht


def tempo(r, d, ff=None):
    """Er guckt die ganze Zeit nur zu ("ganz"): reicht die laengste saubere Strecke seiner Aufnahme (ohne Sprung-Schnitt,
    ohne Doppeltes) knapp nicht fuer d Sekunden, laeuft sie etwas langsamer - dann ist alles echt, am Stueck. Das sieht
    man bei einem ruhigen Gesicht nicht, eine Wiederholung oder einen Uebergang schon. Reicht auch das nicht, so viel
    langsamer, dass weniger zusammengesetzt werden muss. 1.0 = normal."""
    if not r.get("ganz") or d <= 0:
        return 1.0
    have, longest = float(r.get("ruhe_vor") or 0.0), 0.0
    if ff:
        try:
            have, longest = zuschauen.material(ff, r, cam_vf(r["w"], r["h"]))
        except Exception:  # noqa - ohne Analyse wie frueher
            pass
    if longest >= d - 0.05:
        return 1.0
    if longest >= TEMPO_MIN * d:
        return round(longest / d - 0.005, 3)          # gerade so langsam, dass alles echt am Stueck laeuft
    t = have / 1.3 / d
    return 1.0 if t >= 1.0 else round(max(TEMPO_MIN, t), 3)


def stelle(r, need, seed=None):
    """(alt) Stelle in einer "ganz"-Aufnahme - sucht jetzt zuschauen.plan_track selbst aus (nur saubere Strecken)."""
    return r


JUMP_OK = zuschauen.JUMP_OK     # Uebergaenge bis hier sieht man kaum (Einheit: so viel bewegt er sich in 1 s von selbst)
MISS_MAX = 0.3                  # fehlt mehr ruhiges Material (s), passt die Facecam nicht zu dem Clip
RUCK_MAX = 2                    # mehr sichtbare Uebergaenge als so viele: "ein Kopfruck alle paar Sekunden faellt auf"
TRIES_MAX = 40                  # so viele Facecams werden hoechstens durchprobiert, bis eine ohne Dauerschleife passt


def quality(s, mdur=None):
    """Wie gut wird das Stueck? -> (0 = sauber, 1 = mit Abstrichen, 2 = unbrauchbar; Strafpunkte) - kleiner ist besser.
    Schlecht: das Video hoert vor dem Clip auf, es fehlt Material, etwas kommt zweimal, grosse oder viele Uebergaenge.
    Unbrauchbar (Vorgabe 19.12.2026): er muesste oefter als ein-, zweimal loopen oder schnell hin und her gehen, es
    fehlt deutlich ruhiges Material (er redet gleich) oder es gaebe mehr als RUCK_MAX sichtbare Uebergaenge - so eine
    Facecam wird fuer den Clip nicht genommen."""
    jumps = s.get("jumps") or []
    short = max(0.0, float(mdur or s["d"]) - s["d"])
    miss = float(s.get("missing") or 0.0)
    again = float(s.get("reuse") or 0.0)
    # ruhiges Material, das vor und zurueck laeuft, sieht man kaum - eine Schleife vorwaerts schon eher
    # (reuse_pp: nur so viel davon lief vor und zurueck, der Rest kam vorwaerts nochmal)
    if s.get("pingpong"):
        a_pp = again if s.get("reuse_pp") is None else min(again, float(s["reuse_pp"]))
    else:
        a_pp = 0.0
    pen = 6.0 * short + 6.0 * miss + zuschauen.PP_REUSE_W * a_pp + zuschauen.REUSE_W * (again - a_pp) \
        + sum(zuschauen.jump_cost(j) for j in jumps) + 0.35 * sum(1 for j in jumps if j > 0)
    if s.get("pingpong") and s.get("pp_pen") is not None:
        pen += float(s["pp_pen"])                       # schon fuer jeden Vor-und-zurueck-Teil einzeln gerechnet
    elif s.get("pingpong") and s.get("pp_len"):
        pp_sum = s.get("pp_sum") or sum(abs(b - a) for a, b in s.get("parts") or [])
        pen += zuschauen.pp_passes(float(pp_sum), float(s["pp_len"]))
    clean = short <= 0.1 and miss <= 0.05 and again <= 0.5 and all(j <= JUMP_OK for j in jumps)
    rucke = sum(1 for j in jumps if j > JUMP_OK)          # sichtbare Uebergaenge (Kopfruck / harter Schnitt)
    if miss > MISS_MAX or rucke > RUCK_MAX or zuschauen.zu_oft(s.get("parts")):
        return (2, round(pen, 2))
    return (0 if clean else 1, round(pen, 2))


def choose(meme, reacts, art, used=(), seed=None, pick_id=None, tries=10, cancelled=None, recent=()):
    """Reaktion fuer einen Clip aussuchen UND die Facecam-Spur planen: die passenden der Reihe nach durchprobieren, die
    erste ohne sichtbare Uebergaenge nehmen (sonst die mit den wenigsten/kleinsten). recent = in den letzten Videos
    benutzt: nur, wenn keine andere sauber passt (Abwechslung). -> Abschnitt fuer render() (mit fertigem Plan).
    meme: {"path", "at", "dur", ...}"""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise FakeError("ffmpeg fehlt")
    at = max(0.3, float(meme["at"]))
    t_on = at + DELAY
    mdur = _f(meme.get("dur"), 0.0) or 0.0
    need = max(0.0, mdur - t_on)
    if art == "trocken":
        order = trocken(reacts, mdur, used, seed, pick_id)  # echte zuerst, dann nach "alles echt" sortiert
    elif art == "traurig":
        order = traurig(reacts, mdur, used, seed, pick_id)  # guckt die ganze Zeit nur traurig zu
    else:
        order = kandidaten(reacts, art, used, seed, pick_id, need=need, wait=t_on)
    if pick_id and order and order[0]["id"] == pick_id:
        order = order[:1]                                  # selbst ausgesucht (oder fuer den Clip festgelegt): genau die
    elif art not in ("trocken", "traurig"):
        # zuerst die, bei denen alles echt ist (Vorlauf reicht fuers ganze Warten, danach laeuft es echt bis zum Ende)
        nah = {art, *NAECHSTE.get(art, [])}

        def echt(x):
            return (x["einsatz"] - x.get("vorlauf", 0.0) >= t_on - 0.05
                    and x.get("nach", x["ende"]) - x["einsatz"] >= need - 0.05)
        head = [x for x in order if x["art"] in nah and x["id"] not in used and echt(x)]
        order = head + [x for x in order if x not in head]
    best, err, again = None, None, None
    recent = set(recent or ()) - {pick_id}

    def planned(r):
        s = plan(meme, r)
        s["tempo"] = tempo(r, s["d"], ff)
        trk = zuschauen.plan_track(ff, r, s["t_on"] * s["tempo"], s["d"] * s["tempo"], cam_vf(r["w"], r["h"]),
                                   seed=f"{seed}{r['id']}")
        for key in ("parts", "jumps", "missing", "reuse", "pad_pre", "xf", "pingpong", "pp_len", "pp_sum"):
            s[key] = trk.get(key, 0.0)
        s["reuse_pp"] = trk.get("reuse_pp")                # None: alles Doppelte lief vor und zurueck (bei pingpong)
        s["pp_pen"] = trk.get("pp_pen")
        s["quality"] = quality(s, mdur)
        return s

    for n_try, r in enumerate(order[:TRIES_MAX]):
        if n_try >= max(1, int(tries)) and best is not None and best["quality"][0] < 2:
            break                                           # genug probiert - nur weiter, solange alles loopen wuerde
        if cancelled and cancelled():
            raise FakeError("abgebrochen")
        try:
            s = planned(r)
            if mdur - s["d"] > 0.1 and not r.get("weiter") and r.get("pool"):
                # hoert sonst vor dem Clip auf: danach doch aus ruhigen Stuecken weiterschauen, wenn das sauberer ist
                s2 = planned(dict(r, weiter=True))
                if s2["quality"] < s["quality"]:
                    s = s2
        except zuschauen.TexturError as ex:
            err = str(ex)
            continue
        if s["quality"][0] == 0 and r["id"] in recent:
            again = again or s                              # sauber, kam aber gerade erst: nur, wenn sonst keine
            continue
        if best is None or s["quality"] < best["quality"]:
            best = s
        if s["quality"][0] == 0:
            break
    if again is not None and (best is None or best["quality"][0] != 0):
        best = again
    if best is not None and best["quality"][0] >= 2:
        if pick_id:
            # die ausgesuchte (oder fuer den Clip festgelegte) Facecam muesste dauernd loopen: lieber eine andere
            return choose(meme, reacts, art, used, seed, None, tries, cancelled, recent)
        raise FakeError("no facecam fits this clip without looping - he'd have to watch for {:.0f} s and every facecam "
                        "would repeat more than twice or he starts talking. Shorten the clip or add a facecam where he "
                        "just watches for longer".format(mdur))
    if best is None:
        raise FakeError(err or "keine Reaktion passt")
    return best


def cam_vf(w, h):
    """Facecam (w x h) randlos auf 1080 x CAM_H (Mitte bleibt)."""
    return ",".join(jumpscare._cover(w, h, W, CAM_H, 0.5)) or "null"      # schon genau so gross: unveraendert


def _meme_filter(w, h, top_frac=None, box=None, band=BAND_H):
    """Clip unten randlos unter dem schwarzen Balken (band Pixel hoch, dort steht der Titel); top_frac = so viel der
    Bildhoehe oben weg (Text im Clip, den der Titel ersetzt); box = (x, y, w, h) Inhalt ohne schwarze Balken des Clips."""
    pre = []
    if box and len(box) == 4 and box[2] > 16 and box[3] > 16:
        bx, by, bw, bh = (int(v) for v in box)
        pre = [f"crop={bw}:{bh}:{bx}:{by}"]
        w, h = bw, bh
        top_frac = 0.0 if top_frac is None else top_frac          # oben ist hier schon Inhalt, kein Text-Rand
    area = MEME_H - band
    top_frac = jumpscare.MEME_TOP if top_frac is None else float(top_frac)
    sc = max(W / float(w), area / float(h))
    over = max(1.0, h * sc - area)
    top = min(1.0, max(0.0, (top_frac * h * sc) / over))
    pad = [f"pad={W}:{MEME_H}:0:{band}:black"] if band else []
    return pre + jumpscare._cover(w, h, W, area, top) + pad


def plan(meme, r):
    """meme: {"path", "at" (Hoehepunkt), "dur"} -> Abschnitt fuer render(). Das Stueck ist so lang wie der Clip; nur
    wenn die Aufnahme nach der Reaktion vorher aufhoert (kein Weiterschauen moeglich), endet es dort."""
    at = max(0.3, float(meme["at"]))
    t_on = at + DELAY                          # hier faengt seine Reaktion an (Zeit im Short)
    mdur = _f(meme.get("dur"), 0.0) or (t_on + length(r))
    if r.get("nur_vorlauf") or r.get("ganz"):  # nur gucken: seine Reaktion kaeme erst nach dem Ende (bzw. es gibt keine)
        return {"meme": meme, "react": r, "d": round(mdur, 3), "t_on": round(mdur, 3)}
    d = mdur
    if not r.get("weiter"):
        d = min(d, t_on + reicht(r))
    d = max(d, t_on + 0.6)                     # die Reaktion soll man wenigstens kurz sehen
    return {"meme": meme, "react": r, "d": round(d, 3), "t_on": round(t_on, 3)}


def render(segs, out_path, progress=None, cancelled=None, allow_hw=True, band=BAND_H):
    """Abschnitte hintereinander als ein 1080x1920-Video (60 fps, H.264, AAC 48 kHz). band = Hoehe des schwarzen
    Balkens fuer den Titel zwischen Facecam und Clip (0 = kein Balken, z. B. ohne Titel)."""
    ff = tools.find_tool("ffmpeg")
    if not ff:
        raise FakeError("ffmpeg fehlt")
    prog = progress or (lambda p, label=None: None)
    tmp = tempfile.mkdtemp(prefix="snipload_fake_")
    try:
        cams = {}
        n_seg = len(segs)
        for k, s in enumerate(segs):
            r = s["react"]
            prog(0.02 + 0.33 * k / n_seg, "Facecam")
            vf_cam = cam_vf(r["w"], r["h"])
            try:
                if not s.get("parts"):                      # noch nicht geplant (choose plant schon)
                    s["tempo"] = tempo(r, s["d"], ff)
                    trk = zuschauen.plan_track(ff, r, s["t_on"] * s["tempo"], s["d"] * s["tempo"], vf_cam)
                    for key in ("parts", "jumps", "missing", "reuse", "pad_pre", "xf"):
                        s[key] = trk.get(key, 0.0)
                cams[k] = os.path.join(tmp, f"s{k}_cam.mkv")
                zuschauen.write_track(ff, r["path"], s["parts"], cams[k], vf_cam, W, CAM_H, FPS, jumpscare.INTER,
                                      cancelled, xf=s.get("xf") or None, src_dur=_f(r.get("dur"), 0.0) or None)
            except zuschauen.TexturError as ex:
                if cancelled and cancelled():
                    raise FakeError("abgebrochen")
                raise FakeError(str(ex))
            if cancelled and cancelled():
                raise FakeError("abgebrochen")
        args, graph, outs, n_in = [], [], [], 0
        af = "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo"
        for k, s in enumerate(segs):
            m, r, d = s["meme"], s["react"], s["d"]
            mp = finish.probe(m["path"])
            mw, mh = int(mp.get("w") or 1080), int(mp.get("h") or 1920)
            mdur = _f(mp.get("duration"), d) or d
            args += ["-t", f"{min(mdur, d + 0.2):.3f}", "-i", m["path"]]
            im = n_in
            n_in += 1
            args += ["-i", cams[k]]
            ic = n_in
            n_in += 1
            # Clip unten (nur falls er kuerzer ist als das Stueck: letztes Bild steht kurz)
            vf = _meme_filter(mw, mh, m.get("top"), m.get("box"), band) + [f"fps={FPS}", "setsar=1", "format=yuv420p"]
            if mdur < d + 0.05:
                vf.append(f"tpad=stop_mode=clone:stop_duration={d - mdur + 0.3:.3f}")
            vf += [f"trim=duration={d:.3f}", "setpts=PTS-STARTPTS"]
            graph.append(f"[{im}:v]" + ",".join(vf) + f"[mv{k}]")
            # Facecam oben (fertige Spur: Warten, Reaktion, Weiterschauen) - bei langen traurigen Clips etwas langsamer
            tp = float(s.get("tempo") or 1.0)
            slow = f"setpts=(PTS-STARTPTS)/{tp:.4f}," if tp < 0.999 else ""
            pad = float(s.get("pad_pre") or 0.0) / tp       # Notfall: zu wenig ruhiges Material vorne
            hold = f"tpad=start_mode=clone:start_duration={pad:.3f}," if pad > 0.01 else ""
            graph.append(f"[{ic}:v]{slow}fps={FPS},setsar=1,format=yuv420p,{hold}tpad=stop_mode=clone:stop_duration=1,"
                         f"trim=duration={d:.3f},setpts=PTS-STARTPTS[cv{k}]")
            graph.append(f"[cv{k}][mv{k}]vstack=inputs=2,setsar=1,format=yuv420p[v{k}]")
            # Ton: der Clip durchgehend, sein Ausruf nur bei "voice" (nur der Ausruf, nicht was er danach sagt)
            if mp.get("audio"):
                graph.append(f"[{im}:a]{af},apad,atrim=duration={d:.3f},asetpts=PTS-STARTPTS[ma{k}]")
            else:
                graph.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={d:.3f},{af}[ma{k}]")
            rp = finish.probe(r["path"])
            if r["ton"] == "voice" and rp.get("audio"):
                pre = 0.25                                  # kurz vor dem Einsatz (Einatmen, Anlaut)
                a0 = max(0.0, r["einsatz"] - pre)
                vlen = min(r["ende"] - a0 + 0.3, max(0.3, d - (s["t_on"] - (r["einsatz"] - a0))))
                args += ["-ss", f"{a0:.3f}", "-t", f"{vlen:.3f}", "-i", r["path"]]
                iv = n_in
                n_in += 1
                delay_ms = int(round(max(0.0, s["t_on"] - (r["einsatz"] - a0)) * 1000))
                graph.append(f"[{iv}:a]{af},asetpts=PTS-STARTPTS,volume={VOICE_DB}dB,afade=t=in:d=0.05,"
                             f"afade=t=out:st={max(0.0, vlen - 0.3):.3f}:d=0.3,adelay={delay_ms}|{delay_ms},apad,"
                             f"atrim=duration={d:.3f}[fa{k}]")
                graph.append(f"[ma{k}][fa{k}]amix=inputs=2:duration=first:normalize=0[a{k}]")
            else:
                graph.append(f"[ma{k}]anull[a{k}]")
            outs.append(f"[v{k}][a{k}]")
        graph.append("".join(outs) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
        total = sum(s["d"] for s in segs)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
        part = out_path + ".part.mp4"
        last_err = ""
        for hw in ([True, False] if allow_hw else [False]):
            name, venc = jumpscare._encoder(hw)
            cmd = [ff, "-hide_banner", "-v", "error", "-y", *args, "-filter_complex", ";".join(graph),
                   "-map", "[v]", "-map", "[a]", *venc, "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                   "-movflags", "+faststart", "-progress", "pipe:1", "-nostats", part]
            err_path = os.path.join(tmp, "ffmpeg_err.txt")
            with open(err_path, "wb") as err:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err, stdin=subprocess.DEVNULL,
                                        creationflags=NO_WINDOW, env=clean_env())
                try:
                    for line in proc.stdout:
                        line = line.decode("utf-8", "replace").strip()
                        if line.startswith(("out_time_us=", "out_time_ms=")) and total:
                            try:
                                prog(0.05 + 0.93 * min(1.0, int(line.split("=", 1)[1]) / 1e6 / total))
                            except ValueError:
                                pass
                        if cancelled and cancelled():
                            proc.kill()
                            break
                    proc.wait()
                finally:
                    if proc.poll() is None:
                        proc.kill()
            if cancelled and cancelled():
                raise FakeError("abgebrochen")
            if proc.returncode == 0 and os.path.isfile(part) and os.path.getsize(part) > 1000:
                os.replace(part, out_path)
                prog(1.0)
                return {"file": out_path, "duration": round(total, 2), "encoder": name}
            try:
                with open(err_path, "rb") as f:
                    last_err = f.read().decode("utf-8", "replace").strip()[-600:]
            except OSError:
                pass
            if name == "libx264":
                break
        raise FakeError(last_err or "ffmpeg")
    finally:
        try:
            if os.path.isfile(out_path + ".part.mp4"):
                os.remove(out_path + ".part.mp4")
        except OSError:
            pass
        shutil.rmtree(tmp, ignore_errors=True)
