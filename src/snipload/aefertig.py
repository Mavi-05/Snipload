"""Fertiges Video in After Effects fertig machen - wie von Hand: in deiner Vorlage (Komp mit dem @donutclipsz-
Wasserzeichen, einer Titel-Textebene und einer Videoebene) das Video tauschen, den Titel setzen und rendern.

Weg zu After Effects:
  1. Laeuft dort die Datei-Bridge (Dokumente\\Claude-AE, Lebenszeichen outbox\\heartbeat.txt), kommt der Auftrag in
     deren inbox - das ist erprobt und braucht nichts weiter.
  2. Sonst per AfterFX.exe -r (nutzt das offene After Effects, startet es zur Not - dann wird die zuletzt benutzte
     Vorlage geoeffnet, falls kein Projekt offen ist).
Das Skript schreibt sein Ergebnis selbst nach %APPDATA%\\Snipload\\ae\\<auftrag>.txt.

Die Vorlage bleibt unangetastet: Snipload macht eine Kopie der Komp (Projektordner "Snipload Shorts"), speichert das
Projekt nicht und rendert dorthin, wohin du zuletzt aus After Effects gerendert hast (sonst neben das Video).
Dateiname = Titel. Ohne Rendern ("In After Effects oeffnen") wird die fertige Kopie nur geoeffnet.
Ohne Titel (Meme hat oben eigenen Text, oder du willst es so): die Titelebene wird ausgeblendet, nur das Watermark
bleibt; Datei und Komp heissen dann wie das Meme.

Titel: deine eigenen von @donutclipsz (mit Aufrufen, Stand 15.12.2026); kuerzlich benutzte kommen nach hinten.
"""
import json
import os
import re
import time
import uuid

from . import titelmass
from .util import config_dir

# Deine Jumpscare-Titel, beste zuerst (Aufrufe auf YouTube)
TITEL = [
    ("bro was clueless...", 15_000_000),
    ("Bro had no idea...", 13_000_000),
    ("Bro had no clue...", 9_900_000),
    ("Bro was so clueless...", 8_200_000),
    ("That was unexpected...", 2_000_000),
    ("Bro had zero clue...", 1_400_000),
    ("He was so clueless...", 699_269),
    ("He had no idea...", 475_430),
    ("He had no clue...", 118_918),
    ("What just happened...", 53_673),
]
# Normale Clips (Fake-Reaction): deine Titel ausserhalb der Jumpscares, nach Aufrufen
TITEL_NORMAL = [
    ("simple way to hang lanterns...", 19_000_000), ("Bro fell for the optical illusion...", 19_000_000),
    ("craziest waterslide i've ever seen...", 10_000_000), ("pov you coming home after school...", 7_200_000),
    ("Did you know this?", 6_500_000), ("Bro found the biggest castle in history...", 6_000_000),
    ("we can finally sit on beds...", 4_000_000), ("This is so creative...", 3_700_000),
    ("how do they make this?", 3_500_000), ("This update is so cute...", 2_200_000),
    ("That was unexpected...", 2_000_000), ("minecraft too easy...", 1_800_000),
    ("minecraft craziest build hacks...", 1_200_000), ("how did he do that...", 1_100_000),
    ("Does that make sense?", 153_561), ("What just happened...", 53_673),
]
# Traurige Clips (er guckt nur traurig zu): deine traurigen Titel nach Aufrufen, dann neue im selben Stil (ohne Emoji -
# in deiner Vorlage war das Herz nie Teil des Titels)
TITEL_TRAURIG = [
    ("We miss u technoblade", 7_900_000), ("We miss technoblade...", 3_800_000), ("Long live technoblade...", 1_200_000),
    ("He only had one dream...", 978_000), ("He just wanted to play...", 0), ("Legends never die...", 0),
    ("This one still hurts...", 0), ("I'm not crying, you are...", 0), ("He never got to say goodbye...", 0),
]
NICHT_ANGST = "bro im not scared of {}..."      # dein Spinnen-Titel (893.192 Aufrufe) - passt auf jedes Tier

# Tier im Meme-Text (deutsch) -> englisch, Mehrzahl
TIERE = [
    (r"vogelspinne|spinne", "spiders"), (r"kobra|schlange|python|natter", "snakes"), (r"kr[oö]te", "toads"),
    (r"frosch|fr[oö]sche", "frogs"), (r"krabbe|krebs", "crabs"), (r"gecko", "geckos"), (r"eidechse|echse", "lizards"),
    (r"kakerlake|schabe", "cockroaches"), (r"biene|wespe|hornisse", "bees"), (r"skorpion", "scorpions"),
    (r"ratte", "rats"), (r"maus|m[aä]use", "mice"), (r"wurm|w[uü]rmer", "worms"), (r"puppe", "dolls"),
    (r"hai\b|haifisch", "sharks"), (r"fisch", "fish"), (r"krokodil|alligator", "crocodiles"), (r"clown", "clowns"),
]
VORLAGE_KOMP = "he did nothing wrong"
ORDNER_PROJEKT = "Snipload Shorts"
MAX_BREITE = titelmass.BREITE                    # Titel hoechstens so breit (Pixel), sonst etwas kleinere Schrift


class AeError(Exception):
    pass


# ================================================================ Titel
def tier(texts):
    """Erstes Tier in den Meme-Texten -> englische Mehrzahl oder None."""
    for text in texts or []:
        low = str(text or "").lower()
        for pat, en in TIERE:
            if re.search(pat, low):
                return en
    return None


def vorschlaege(texts, clown, zuletzt=()):
    """Titelvorschlaege in deinem Stil - der erste ist der beste. Kuerzlich benutzte (zuletzt) kommen nach hinten."""
    out = []
    t = tier(texts)
    if not clown and t and t != "clowns":
        out.append(NICHT_ANGST.format(t))
    out += [x for x, _ in TITEL]
    if clown:
        out.append(NICHT_ANGST.format("clowns"))
    seen, uniq = set(), []
    for x in out:
        if x.lower() not in seen:
            seen.add(x.lower())
            uniq.append(x)
    recent = [str(x).strip().lower() for x in list(zuletzt or [])[-6:]]
    fresh = [x for x in uniq if x.lower() not in recent]
    return fresh + [x for x in uniq if x.lower() in recent]


def merken(cfg, titel, max_n=30):
    """Benutzten Titel merken (fuer die Reihenfolge der naechsten Vorschlaege)."""
    lst = [x for x in (cfg.get("ae_titles") or []) if isinstance(x, str)]
    lst.append(titel)
    cfg["ae_titles"] = lst[-max_n:]


def dateiname(titel):
    """Titel -> Dateiname ohne Endung (nur Buchstaben, Ziffern, Leerzeichen, . _ -)."""
    s = re.sub(r"[^\w .\-]+", "", str(titel or ""), flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip().rstrip(". ").strip()
    return s[:80] or "Short"


# ================================================================ Weg zu After Effects
def bridge_ordner():
    """Ordner der Datei-Bridge (Dokumente\\Claude-AE) oder None."""
    home = os.path.expanduser("~")
    for docs in (os.path.join(home, "Documents"), os.path.join(home, "OneDrive", "Documents"),
                 os.path.join(home, "OneDrive", "Dokumente"), os.path.join(home, "Dokumente")):
        d = os.path.join(docs, "Claude-AE")
        if os.path.isdir(os.path.join(d, "inbox")):
            return d
    return None


def bridge_aktiv(max_alter=20.0):
    """Laeuft die Bridge gerade in After Effects (Lebenszeichen juenger als max_alter Sekunden)?"""
    d = bridge_ordner()
    if not d:
        return False
    try:
        return time.time() - os.path.getmtime(os.path.join(d, "outbox", "heartbeat.txt")) < max_alter
    except OSError:
        return False


def ordner():
    d = os.path.join(config_dir(), "ae")
    os.makedirs(d, exist_ok=True)
    return d


def skript(video, titel, name, ergebnis, vorlage_datei=None, vorlage_komp=None, ziel_ordner=None, rendern=True,
           band=None):
    """Das After-Effects-Skript fuer einen Auftrag (rendern=False: nur in der Vorlage oeffnen; titel leer: ohne Titel,
    nur das Watermark; band = [oben, unten] in Pixeln bei 1920 Hoehe: dort steht der Titel - so gross, wie er in den
    Balken passt, ein- oder zweizeilig, genau mittig)."""
    if not re.match(r"^[A-Za-z]:[\\/]", str(video)):
        video = os.path.abspath(video)
    band = [float(band[0]), float(band[1])] if band and len(band) == 2 and band[1] > band[0] else None
    lay = titelmass.layout(titel, band_h=band[1] - band[0]) if (band and titel) else None
    args = {"video": str(video).replace("\\", "/"), "titel": titel or "", "ohne_titel": not titel, "name": name,
            "rendern": bool(rendern),
            "ergebnis": ergebnis.replace("\\", "/"), "vorlage_datei": (vorlage_datei or "").replace("\\", "/"),
            "vorlage_komp": vorlage_komp or VORLAGE_KOMP, "ziel_ordner": (ziel_ordner or "").replace("\\", "/"),
            "projektordner": ORDNER_PROJEKT, "max_breite": MAX_BREITE, "band": band,
            "zeilen": lay["zeilen"] if lay else None, "groesse": lay["groesse"] if lay else None,
            "cap_k": titelmass.CAP_K, "pad_k": titelmass.PAD_K, "lead_k": titelmass.LEAD_K}
    return JSX.replace("__ARGS__", json.dumps(args, ensure_ascii=True))


def auftrag(video, titel, ae_exe=None, vorlage_datei=None, vorlage_komp=None, ziel_ordner=None, start=None, rendern=True,
            name=None, band=None):
    """Auftrag an After Effects schicken -> {"id", "ergebnis", "weg", "skript"}. start(exe, args) startet AfterFX.
    rendern=False: nur in deine Vorlage packen, Titel setzen und die Komp oeffnen.
    titel leer/None: ohne Titel, nur das Watermark - Datei und Komp heissen dann name (sonst wie das Video)."""
    if not video or not os.path.isfile(video):
        raise AeError("Video fehlt")
    titel = re.sub(r"\s+", " ", str(titel or "")).strip()
    if titel:
        name = dateiname(titel)
    else:
        base = re.sub(r"\s*-\s*fertig( \(\d+\))?$", "", os.path.splitext(os.path.basename(video))[0])
        name = dateiname(name or base)
    jid = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
    erg = os.path.join(ordner(), f"auftrag_{jid}.txt")
    src = skript(video, titel, name, erg, vorlage_datei, vorlage_komp, ziel_ordner, rendern, band)
    weg = None
    bd = bridge_ordner()
    if bd and bridge_aktiv():
        p = os.path.join(bd, "inbox", f"snipload_{jid}.jsx")
        with open(p + ".tmp", "w", encoding="utf-8") as f:
            f.write(src)
        os.replace(p + ".tmp", p)
        weg = "bridge"
    elif ae_exe and os.path.isfile(ae_exe):
        p = os.path.join(ordner(), f"auftrag_{jid}.jsx")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        if start is None:
            from .editors import _start as start
        start(ae_exe, ["-r", p])
        weg = "afterfx"
    else:
        raise AeError("After Effects nicht gefunden")
    return {"id": jid, "ergebnis": erg, "weg": weg, "skript": p}


def ergebnis(a):
    """Stand eines Auftrags -> None (noch nicht angenommen), {"laeuft": True, ...} (After Effects arbeitet) oder
    {"ok": True/False, "file", "fehler", ...} (fertig)."""
    try:
        with open(a["ergebnis"], encoding="utf-8") as f:
            txt = f.read()
    except OSError:
        return None
    lines = txt.replace("\r", "").split("\n")
    if not lines or lines[0] not in ("OK", "FEHLER", "LAEUFT"):
        return None
    out = {"ok": lines[0] == "OK", "laeuft": lines[0] == "LAEUFT"}
    if lines[0] != "FEHLER":
        for ln in lines[1:]:
            if "=" in ln:
                k, v = ln.split("=", 1)
                out[k.strip()] = v.strip()
    else:
        out["fehler"] = "\n".join(lines[1:]).strip() or "unbekannt"
    return out


def aufraeumen(max_alter=7 * 86400):
    """Alte Auftragsdateien loeschen (einzeln, nur unsere)."""
    d = ordner()
    now = time.time()
    try:
        names = os.listdir(d)
    except OSError:
        return
    for n in names:
        if not n.startswith("auftrag_"):
            continue
        p = os.path.join(d, n)
        try:
            if now - os.path.getmtime(p) > max_alter:
                os.remove(p)
        except OSError:
            pass


# ================================================================ Das Skript (ExtendScript, ES3)
JSX = r"""// Snipload: Short in deiner After-Effects-Vorlage fertig machen (Video tauschen, Titel setzen, rendern)
(function () {
    var A = __ARGS__;
    function schreib(s) {
        try {
            var f = new File(A.ergebnis);
            if (f.parent && !f.parent.exists) f.parent.create();
            f.encoding = "UTF-8";
            f.lineFeed = "Unix";
            if (f.open("w")) { f.write(s); f.close(); }
        } catch (e) {}
        return s;
    }
    function istText(L) { return L instanceof TextLayer; }
    function textVon(L) { try { return L.property("Source Text").value.text; } catch (e) { return ""; } }
    function hatWz(c) {
        for (var k = 1; k <= c.numLayers; k++) if (istText(c.layer(k)) && textVon(c.layer(k)).charAt(0) == "@") return true;
        return false;
    }
    function eigeneKopie(c) {
        try { var n = c.parentFolder ? c.parentFolder.name : ""; return n == A.projektordner || n == "Claude Shorts"; } catch (e) { return false; }
    }
    function vorlageSuchen(p) {
        var i, it;
        for (i = 1; i <= p.numItems; i++) { it = p.item(i); if (it instanceof CompItem && it.name == A.vorlage_komp && !eigeneKopie(it)) return it; }
        it = p.activeItem;
        if (it instanceof CompItem && !eigeneKopie(it) && hatWz(it)) return it;
        for (i = 1; i <= p.numItems; i++) { it = p.item(i); if (it instanceof CompItem && !eigeneKopie(it) && hatWz(it)) return it; }
        return null;
    }
    function q(s) { return '"' + String(s).replace(/\\/g, "\\\\").replace(/"/g, '\\"') + '"'; }
    // Titel im schwarzen Balken: so gross, wie er hineinpasst (Snipload hat Zeilen und Groesse schon ausgerechnet,
    // hier wird genau nachgemessen), dann genau mittig - waagerecht nach der Breite, senkrecht von der Oberkante der
    // Grossbuchstaben bis zur Grundlinie (Unterlaengen wie bei g/y zaehlen nicht, sonst saesse er zu hoch)
    function imBalken(L, c, t) {
        var st = L.property("Source Text");
        var tr = L.property("ADBE Transform Group");
        var pos = tr.property("ADBE Position"), anc = tr.property("ADBE Anchor Point"), sc = tr.property("ADBE Scale");
        var sv = sc.value, sx = sv[0] / 100, sy = sv[1] / 100;
        var f = c.height / 1920.0;
        var b0 = A.band[0] * f, b1 = A.band[1] * f, bh = b1 - b0;
        var maxw = A.max_breite * c.width / 1080.0;
        function setz(text, size) {
            var d = st.value;
            d.text = text;
            d.fontSize = size;
            try { d.autoLeading = false; d.leading = size * A.lead_k; } catch (eL) {}
            st.setValue(d);
        }
        setz("H", 100);                                     // Hoehe der Grossbuchstaben dieser Schrift messen
        var rh = L.sourceRectAtTime(t, false);
        var capK = (rh.top < 0 && rh.height > 20) ? -rh.top / 100 : A.cap_k;
        var n = A.zeilen.length, text = A.zeilen.join("\r"), size = A.groesse * f, r = null, k, q, cap, need;
        for (k = 0; k < 8; k++) {
            setz(text, size);
            r = L.sourceRectAtTime(t, false);
            cap = capK * size;
            need = (cap + (n - 1) * A.lead_k * size + 2 * A.pad_k * cap) * sy;
            q = 1;
            if (r.width * sx > maxw) q = Math.min(q, maxw / (r.width * sx));
            if (need > bh + 0.5) q = Math.min(q, bh / need);
            if (q >= 0.997) break;
            size = Math.floor(size * q * 10) / 10;
        }
        // Zeilenabstand so messen, wie After Effects ihn setzt (Grundlinie der zweiten Zeile), dann der echte Text
        var lead = A.lead_k * size;
        if (n > 1) {
            setz("H\rH", size);
            var r2 = L.sourceRectAtTime(t, false);
            if (r2.height > 0) lead = r2.top + r2.height;
            setz(text, size);
            r = L.sourceRectAtTime(t, false);
        }
        // senkrecht: von der Oberkante der Schrift (Grossbuchstaben/Oberlaengen) bis zur Grundlinie der letzten Zeile
        // genau in die Mitte - Unterlaengen (g, y, p) haengen darunter, wie man es liest
        try {
            if (!(pos.dimensionsSeparated || pos.numKeys > 0 || L.parent)) {
                var p = pos.value, a = anc.value;
                var mitteL = (r.top + (n - 1) * lead) / 2;                // Mitte im Text (0 = Grundlinie 1. Zeile)
                var cy = p[1] + (mitteL - a[1]) * sy;
                var cx = p[0] + (r.left + r.width / 2 - a[0]) * sx;
                var dx = c.width / 2 - cx, dy = (b0 + b1) / 2 - cy;
                pos.setValue(p.length > 2 ? [p[0] + dx, p[1] + dy, p[2]] : [p[0] + dx, p[1] + dy]);
            }
        } catch (eM) {}
        return { breite: Math.round(r.width * sx), schrift: Math.round(size * 10) / 10 };
    }
    // Waechter fuer das Rendern im Hintergrund: laeuft jede Sekunde, meldet das Ende und beendet sich dann selbst
    function waechter(ziel, erg, key) {
        var E = new File(erg), F = new File(ziel), s = "";
        function stop() { try { app.cancelTask($.global[key]); } catch (x) {} }
        try { E.encoding = "UTF-8"; if (E.open("r")) { s = E.read(); E.close(); } } catch (x0) {}
        if (s.indexOf("LAEUFT") != 0) { stop(); return; }
        var rq = app.project.renderQueue;
        if (rq.rendering) return;
        var it = null, i;
        for (i = rq.numItems; i >= 1; i--) { try { if (rq.item(i).outputModule(1).file.fsName == F.fsName) { it = rq.item(i); break; } } catch (x1) {} }
        var stt = it ? it.status : -1;
        if (stt == RQItemStatus.QUEUED || stt == RQItemStatus.RENDERING || stt == RQItemStatus.WILL_CONTINUE) return;
        var out;
        if (stt == RQItemStatus.DONE && F.exists && F.length > 0) out = "OK" + s.substring(6) + "\nsize=" + F.length;
        else out = "FEHLER\n" + (stt == RQItemStatus.USER_STOPPED ? "Rendern abgebrochen." : "After Effects hat nicht gerendert (Status " + stt + ").");
        try { E.encoding = "UTF-8"; E.lineFeed = "Unix"; if (E.open("w")) { E.write(out); E.close(); } } catch (x2) {}
        stop();
    }
    function lauf() {
        var p = app.project, i, j;
        if (p && p.renderQueue.rendering) return "FEHLER\nAfter Effects rendert gerade noch etwas - gleich nochmal versuchen.";
        schreib("LAEUFT");
        var tpl = p ? vorlageSuchen(p) : null;
        if (!tpl && A.vorlage_datei && (!p || (p.numItems == 0 && !p.dirty))) {
            var vf0 = new File(A.vorlage_datei);
            if (vf0.exists) { app.open(vf0); p = app.project; tpl = vorlageSuchen(p); }
        }
        if (!tpl) return "FEHLER\nKeine Vorlage offen - oeffne in After Effects dein Projekt mit der Short-Vorlage (Komp mit @donutclipsz).";
        var vf = new File(A.video);
        if (!vf.exists) return "FEHLER\nVideo nicht gefunden: " + A.video;

        var ordner = null;
        for (i = 1; i <= p.numItems; i++) if (p.item(i) instanceof FolderItem && p.item(i).name == A.projektordner) ordner = p.item(i);
        if (!ordner) ordner = p.items.addFolder(A.projektordner);

        var foot = p.importFile(new ImportOptions(vf));
        foot.parentFolder = ordner;
        var c = tpl.duplicate();
        var kname = A.ohne_titel ? A.name : A.titel;
        try { c.name = kname; } catch (eN) { try { c.name = kname.substring(0, 31); } catch (eN2) {} }
        c.parentFolder = ordner;
        var fps = c.frameRate;
        var laenge = Math.floor(foot.duration * fps + 0.0005) / fps;
        if (c.duration < laenge + 1) c.duration = Math.ceil(laenge + 1);

        var titel = null, wz = null, vid = null;
        for (j = 1; j <= c.numLayers; j++) {
            var L = c.layer(j);
            if (istText(L)) { if (textVon(L).charAt(0) == "@") wz = L; else if (!titel) titel = L; }
            else if (!vid && L.source instanceof FootageItem && L.source.hasVideo && !L.source.mainSource.isStill) vid = L;
        }
        if (!vid || (!titel && !A.ohne_titel)) { c.remove(); foot.remove(); return "FEHLER\nIn der Vorlage fehlt die Titel- oder die Videoebene."; }

        vid.replaceSource(foot, false);
        vid.startTime = 0;
        vid.inPoint = 0;
        vid.outPoint = laenge;
        c.workAreaStart = 0;
        c.workAreaDuration = laenge;
        if (wz && wz.outPoint < laenge) wz.outPoint = c.duration;
        var breite = 0, schrift = 0;
        if (A.ohne_titel) {
            if (titel) titel.enabled = false;              // ohne Titel: nur das Watermark bleibt
        } else {
            if (titel.outPoint < laenge) titel.outPoint = c.duration;
            var st = titel.property("Source Text");
            var tz = Math.max(titel.inPoint, 0.5);
            if (A.band && A.zeilen && A.zeilen.length) {
                var fit = imBalken(titel, c, tz);
                breite = fit.breite;
                schrift = fit.schrift;
            } else {
                var td = st.value;
                var groesse = td.fontSize;
                td.text = A.titel;
                st.setValue(td);
                var r = titel.sourceRectAtTime(tz, false);
                if (r.width > A.max_breite) {
                    td = st.value;
                    td.fontSize = Math.floor(groesse * A.max_breite / r.width);
                    st.setValue(td);
                    r = titel.sourceRectAtTime(tz, false);
                }
                breite = Math.round(r.width);
                schrift = st.value.fontSize;
            }
        }

        if (!A.rendern) {
            try { c.openInViewer(); } catch (eV) {}
            return "OK\ngeoeffnet=1\nkomp=" + c.name + "\ntitel_breite=" + breite + "\nschrift=" + schrift +
                "\nohne_titel=" + (A.ohne_titel ? 1 : 0) + "\nvorlage_komp=" + tpl.name + "\nvorlage_datei=" + (p.file ? p.file.fsName : "");
        }
        var rq = p.renderQueue, alt = null, zielOrdner = null;
        for (i = rq.numItems; i >= 1; i--) {
            try {
                var of = rq.item(i).outputModule(1).file;
                if (!alt) alt = rq.item(i);
                if (of && of.parent && of.parent.exists) { zielOrdner = of.parent; break; }
            } catch (e0) {}
        }
        if (A.ziel_ordner) { var zo = new Folder(A.ziel_ordner); if (zo.exists || zo.create()) zielOrdner = zo; }
        if (!zielOrdner) zielOrdner = vf.parent;
        for (i = 1; i <= rq.numItems; i++) if (rq.item(i).status == RQItemStatus.QUEUED) rq.item(i).render = false;
        var it = rq.items.add(c);
        try { if (alt) it.setSettings(alt.getSettings(GetSettingsFormat.STRING_SETTABLE)); } catch (e1) { try { it.applyTemplate("Best Settings"); } catch (e2) {} }
        it.timeSpanStart = 0;
        it.timeSpanDuration = laenge;
        var om = it.outputModule(1);
        var omName = "H.264 - Match Render Settings - 15 Mbps";
        try { if (alt) omName = alt.outputModule(1).name; } catch (e3) {}
        try { om.applyTemplate(omName); } catch (e4) { try { om.applyTemplate("H.264 - Match Render Settings - 15 Mbps"); } catch (e5) {} }
        var basis = zielOrdner.fsName + "/" + A.name;
        var ziel = new File(basis + ".mp4"), n = 2;
        while (ziel.exists) { ziel = new File(basis + " " + n + ".mp4"); n++; }
        om.file = ziel;
        var info = "\nfile=" + ziel.fsName + "\nlaenge=" + laenge.toFixed(3) + "\ntitel_breite=" + breite +
            "\nschrift=" + schrift + "\nohne_titel=" + (A.ohne_titel ? 1 : 0) + "\nkomp=" + c.name + "\nvorlage_komp=" + tpl.name +
            "\nvorlage_datei=" + (p.file ? p.file.fsName : "");
        if (typeof rq.renderAsync == "function") {
            // im Hintergrund rendern: After Effects bleibt bedienbar (render() friert unter Windows die Oberflaeche ein)
            var key = "sniploadAe" + new Date().getTime();
            schreib("LAEUFT" + info);
            $.global[key] = app.scheduleTask("(" + waechter.toString() + ")(" + q(ziel.fsName) + "," + q(A.ergebnis) + "," + q(key) + ");", 1000, true);
            rq.renderAsync();
            return "LAEUFT" + info;
        }
        rq.render();
        var fertig = new File(ziel.fsName);
        if (!fertig.exists || fertig.length <= 0) return "FEHLER\nAfter Effects hat nicht gerendert (Status " + it.status + ").";
        return "OK" + info + "\nsize=" + fertig.length;
    }
    try {
        return schreib(lauf());
    } catch (e) {
        return schreib("FEHLER\n" + e.toString() + (e.line ? " (Zeile " + e.line + ")" : ""));
    }
})();
//CLAUDE_END
"""


def vorschlaege_normal(eigene=(), zuletzt=(), liste=None):
    """Titel fuer normale Clips: zuerst der Titel aus der Liste (eigene), dann deine besten Titel ohne Jumpscare (bzw.
    liste, z. B. die traurigen) - kuerzlich benutzte nach hinten."""
    out, seen = [], set()
    for t in list(eigene) + [t for t, _v in (TITEL_NORMAL if liste is None else liste)]:
        t = (t or "").strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append(t)
    recent = {str(x).lower() for x in zuletzt or ()}
    first = [t for t in out[:len([e for e in eigene if e])]]
    rest = [t for t in out[len(first):]]
    rest.sort(key=lambda t: t.lower() in recent)
    return first + rest
