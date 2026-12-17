"""Roblox-Stories: eigene Geschichten im Stil der grossen Story-Shorts (Ich-Erzaehler, mitten in der Action,
nach 15-20 s steht fest, was auf dem Spiel steht, dreimal wird es schlimmer, dann Twist und Pointe).

Je Story ein Ordner (Desktop/Youtube Shorts/Roblox Stories/<id>):
  voice.mp3       Erzaehler und Figuren (ElevenLabs, eigene Stimme je Rolle)
  timing.json     was ElevenLabs zurueckgibt (Zeit jedes Zeichens) + welche Zeile von wem
  words.json      Woerter mit Zeiten [{"w", "t0", "t1", "line"}] - fuer die Untertitel Wort fuer Wort
  clips/          Roblox-Aufnahmen je Einstellung (shot_01.mp4 ...)
  <Titel>.mp4     das fertige Video

ElevenLabs laeuft mit dem Schluessel des Nutzers (traegt er in Snipload selbst ein; unter Windows verschluesselt
gespeichert). Ganze Story in einem Rutsch ueber text-to-dialogue (jede Rolle ihre Stimme, Zeit fuer jedes Zeichen);
geht das nicht (Tarif, Modell), Zeile fuer Zeile ueber text-to-speech mit Zeiten.
"""
import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request

from .i18n import _
from .util import IS_WIN, NO_WINDOW, clean_env

API = "https://api.elevenlabs.io"
MODEL_DIALOG = "eleven_v3"              # Dialog: mehrere Stimmen in einem Rutsch, sehr ausdrucksstark
MODEL_TTS = "eleven_multilingual_v2"    # Ersatz: Zeile fuer Zeile
DIALOG_MAX = 1900                       # Zeichen je Dialog-Anfrage (ElevenLabs empfiehlt hoechstens 2000)
LINE_GAP = 0.18                         # Pause zwischen zwei Zeilen beim Ersatzweg (Sekunden)

# Rollen: Anzeigename, wer das ist, welche Stimmen von ElevenLabs gut passen (Namen der fertigen Stimmen)
ROLES = {
    "narrator": ("Narrator", "the kid who tells the story (about 12)", ["Will", "Liam", "Charlie", "Chris"]),
    "dad": ("Dad", "the dad", ["Eric", "Brian", "Chris", "Roger", "Bill"]),
    "mom": ("Mom", "the mom", ["Jessica", "Sarah", "Laura", "Matilda"]),
    "sister": ("Little sister", "a little girl (about 7)", ["Gigi", "Lily", "Laura", "Aria"]),
    "brother": ("Little brother", "a little boy (about 7)", ["Liam", "Will", "Charlie"]),
    "friend": ("Best friend", "the narrator's best friend", ["Charlie", "Liam", "Will"]),
    "teacher": ("Teacher", "a teacher", ["Alice", "Matilda", "George", "Daniel"]),
    "grandma": ("Grandma", "the grandma", ["Matilda", "Alice", "Laura"]),
    "other": ("Someone else", "any other character", ["George", "Daniel", "Callum"]),
}

# --------------------------------------------------------------------------------------------- Stories
# Zeilen: (Rolle, Text). [whispers] usw. sind Regieanweisungen fuer die Stimme (eleven_v3), sie stehen nicht im Bild.
# Einstellungen: was die Kamera in Roblox zeigt, ab welcher Zeile (Kuerzel siehe roblox_shots.lua).
STORIES = [
    {
        "id": "report-card-freezer",
        "title": "I hid my report card in the freezer 🧊",
        "set": "kitchen",
        "lines": [
            ("narrator", "I shoved my report card behind the frozen peas and slammed the freezer shut. "
                         "When I turned around, Dad was standing right behind me."),
            ("dad", "What are you hiding?"),
            ("narrator", "Nothing! I said that way too fast."),
            ("narrator", "My report card had a giant red F in math, and Dad had one rule. One F, and my gaming PC "
                         "goes to the basement. For a month."),
            ("dad", "Good. Because tonight, I'm making my famous homemade ice cream."),
            ("narrator", "He reached for the freezer. I jumped in front of it so fast, I almost knocked over the "
                         "fruit bowl."),
            ("narrator", "I'll get the ice! You relax!"),
            ("narrator", "I grabbed the ice tray, kicked the door shut, and thought I was safe. Then my little "
                         "sister walked in."),
            ("sister", "I want a popsicle!"),
            ("narrator", "She yanked the freezer open, and the corner of my report card was sticking out right "
                         "next to her face. She looked at it. She looked at me. Then she held out her hand."),
            ("sister", "Five dollars."),
            ("narrator", "I paid her. My whole allowance. Gone. And then the front door opened."),
            ("mom", "Who wants to help me with the groceries?"),
            ("narrator", "She had three bags of frozen food, and the freezer was already full. So she started "
                         "pulling everything out. The ice cream. The fish sticks. The peas."),
            ("narrator", "[whispers] I couldn't breathe."),
            ("narrator", "She shook the bag, and a paper fell out. But it wasn't mine. It was yellow, wrinkled, "
                         "and really, really old."),
            ("mom", "Math... F? Mark Miller... nineteen ninety-six?"),
            ("narrator", "Dad turned completely white."),
            ("dad", "I can explain."),
            ("mom", "You hid your report card in the freezer... for thirty years?"),
            ("narrator", "I almost laughed. Until the peas tipped over, and my report card slid out right next "
                         "to his."),
            ("narrator", "Mom looked at the two F's. Then at us."),
            ("mom", "Both of you. Kitchen table. Fractions. Now."),
            ("narrator", "And that's how I spent the whole night doing math with my dad. Honestly? He was worse "
                         "at it than me."),
        ],
        "shots": [
            {"line": 0, "shot": "freezer_close", "do": "kid pushes the paper behind the peas, door shuts"},
            {"line": 0, "at": 0.62, "shot": "ots_dad", "do": "kid turns around, dad right behind him"},
            {"line": 1, "shot": "dad_close", "do": "dad, arms crossed, suspicious"},
            {"line": 2, "shot": "kid_close", "do": "kid, nervous smile"},
            {"line": 3, "shot": "insert_card", "do": "the report card, big red F in math"},
            {"line": 3, "at": 0.55, "shot": "kid_close", "do": "kid gulps"},
            {"line": 4, "shot": "dad_close", "do": "dad puts on a chef hat, proud"},
            {"line": 5, "shot": "wide", "do": "dad reaches for the freezer, kid jumps in front of it"},
            {"line": 6, "shot": "kid_close", "do": "kid, huge fake smile"},
            {"line": 7, "shot": "wide", "do": "kid with the ice tray, kicks the freezer shut"},
            {"line": 7, "at": 0.7, "shot": "door", "do": "little sister walks in"},
            {"line": 8, "shot": "sister_close", "do": "sister, excited"},
            {"line": 9, "shot": "freezer_open", "do": "freezer open, paper corner sticks out next to her face"},
            {"line": 9, "at": 0.6, "shot": "kid_close", "do": "kid panics"},
            {"line": 10, "shot": "sister_close", "do": "sister holds out her hand"},
            {"line": 11, "shot": "insert_money", "do": "kid hands over the money"},
            {"line": 11, "at": 0.7, "shot": "door", "do": "front door opens"},
            {"line": 12, "shot": "mom_door", "do": "mom with grocery bags"},
            {"line": 13, "shot": "freezer_wide", "do": "mom pulls food out of the freezer, it piles up"},
            {"line": 14, "shot": "kid_close", "do": "kid frozen, sweating"},
            {"line": 15, "shot": "insert_old_card", "do": "a yellow old paper falls out of the peas"},
            {"line": 16, "shot": "mom_close", "do": "mom reads the paper, confused"},
            {"line": 17, "shot": "dad_close", "do": "dad's face turns white"},
            {"line": 18, "shot": "dad_close", "do": "dad, sheepish"},
            {"line": 19, "shot": "mom_close", "do": "mom, unbelieving"},
            {"line": 20, "shot": "kid_close", "do": "kid laughs"},
            {"line": 20, "at": 0.5, "shot": "insert_two_cards", "do": "the kid's card slides out next to dad's"},
            {"line": 21, "shot": "wide", "do": "mom looks at the two cards, then at both"},
            {"line": 22, "shot": "mom_close", "do": "mom points at the table"},
            {"line": 23, "shot": "table_night", "do": "night: kid and dad at the table doing math, dad confused"},
        ],
    },
]


class StoryError(Exception):
    pass


class StoryFatal(StoryError):
    """Schluessel falsch oder Guthaben leer: dann hilft auch der Ersatzweg nicht."""


def get(sid):
    for s in STORIES:
        if s["id"] == sid:
            return s
    raise StoryError(_("This story is gone."))


def roles(story):
    """Rollen in der Reihenfolge ihres ersten Auftritts."""
    out = []
    for who, _t in story["lines"]:
        if who not in out:
            out.append(who)
    return out


def spoken(text):
    """Was man hoert/liest: ohne Regieanweisungen in eckigen Klammern."""
    return re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", " ", text)).strip()


def word_count(story):
    return sum(len(spoken(t).split()) for _w, t in story["lines"])


def est_seconds(story):
    return round(word_count(story) / 2.6, 1)        # so schnell erzaehlen Story-Shorts etwa


# --------------------------------------------------------------------------------------------- Ordner
def base_dir(cfg):
    """Desktop/Youtube Shorts/Roblox Stories, wenn es "Youtube Shorts" gibt, sonst neben den Clips."""
    if cfg.get("stories_dir"):
        return cfg["stories_dir"]
    home = os.path.expanduser("~")
    for desk in (os.path.join(home, "Desktop"), os.path.join(home, "OneDrive", "Desktop")):
        ys = os.path.join(desk, "Youtube Shorts")
        if os.path.isdir(ys):
            return os.path.join(ys, "Roblox Stories")
    return os.path.join(cfg.get("folder") or home, "Roblox Stories")


def story_dir(cfg, sid, make=False):
    d = os.path.join(base_dir(cfg), sid)
    if make:
        os.makedirs(os.path.join(d, "clips"), exist_ok=True)
    return d


def _video_name(story):
    t = re.sub(r"[^\w\s.\-]", "", story["title"], flags=re.UNICODE).strip()
    return (re.sub(r"\s+", " ", t) or story["id"]) + ".mp4"


def status(cfg, story):
    d = story_dir(cfg, story["id"])
    clips = os.path.join(d, "clips")
    n_clips = len([f for f in os.listdir(clips) if f.lower().endswith((".mp4", ".mov", ".mkv"))]) \
        if os.path.isdir(clips) else 0
    video = os.path.join(d, _video_name(story))
    words = os.path.join(d, "words.json")
    dur = None
    if os.path.isfile(words):
        try:
            with open(words, encoding="utf-8") as f:
                w = json.load(f)
            dur = round(max((x["t1"] for x in w), default=0.0), 1)
        except Exception:
            dur = None
    vf = os.path.join(d, "voice.mp3")
    return {"folder": d, "voice": os.path.isfile(vf) and os.path.isfile(words), "voice_file": vf,
            "voice_s": dur, "clips": n_clips, "shots": len(story.get("shots") or []),
            "video": video if os.path.isfile(video) else None}


def listing(cfg):
    out = []
    for s in STORIES:
        out.append({"id": s["id"], "title": s["title"], "words": word_count(s), "est_s": est_seconds(s),
                    "roles": roles(s), "lines": [{"who": w, "text": spoken(t)} for w, t in s["lines"]],
                    "status": status(cfg, s)})
    return out


# --------------------------------------------------------------------------------------------- Schluessel
def _dpapi(data, protect):
    import ctypes
    from ctypes import wintypes

    class BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]
    buf = ctypes.create_string_buffer(data, len(data))
    inp = BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    out = BLOB()
    fn = ctypes.windll.crypt32.CryptProtectData if protect else ctypes.windll.crypt32.CryptUnprotectData
    if protect:
        ok = fn(ctypes.byref(inp), "Snipload", None, None, None, 0, ctypes.byref(out))
    else:
        ok = fn(ctypes.byref(inp), None, None, None, None, 0, ctypes.byref(out))
    if not ok:
        raise OSError("DPAPI")
    try:
        return ctypes.string_at(out.pbData, out.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(out.pbData)


def key_get(cfg):
    v = cfg.get("elevenlabs_key")
    if not v:
        return None
    if isinstance(v, str) and v.startswith("dpapi:"):
        try:
            return _dpapi(base64.b64decode(v[6:]), False).decode("utf-8")
        except Exception:
            return None
    return str(v)


def key_set(cfg, key):
    key = (key or "").strip()
    if not key:
        cfg.pop("elevenlabs_key", None)
        return
    if IS_WIN:
        try:
            cfg["elevenlabs_key"] = "dpapi:" + base64.b64encode(_dpapi(key.encode("utf-8"), True)).decode("ascii")
            return
        except Exception:
            pass
    cfg["elevenlabs_key"] = key


# --------------------------------------------------------------------------------------------- ElevenLabs
def _call(method, path, key, body=None, query=None, timeout=180):
    url = API + path
    if query:
        url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json",
        "User-Agent": "Snipload"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            msg = e.read().decode("utf-8", "replace")
        except Exception:
            msg = ""
        detail = ""
        try:
            j = json.loads(msg)
            d = j.get("detail")
            detail = (d.get("message") or d.get("status") or "") if isinstance(d, dict) else str(d or "")
        except Exception:
            detail = msg[:200]
        if e.code == 401:
            raise StoryFatal(_("ElevenLabs doesn't accept the key. Copy it again from elevenlabs.io and save it."))
        if e.code in (402, 429) or "quota" in detail.lower() or "credits" in detail.lower():
            raise StoryFatal(_("Your ElevenLabs credits are used up for this month.") + (f" ({detail})" if detail else ""))
        raise StoryError(f"ElevenLabs {e.code}: {detail or e.reason}")
    except urllib.error.URLError as e:
        raise StoryFatal(_("ElevenLabs can't be reached. Check your internet connection.") + f" ({e.reason})")


def voices(key):
    """Alle Stimmen im Konto (fertige + selbst hinzugefuegte) -> [{"id", "name", "desc"}]."""
    res = _call("GET", "/v1/voices", key, timeout=30)
    out = []
    for v in res.get("voices") or []:
        lab = v.get("labels") or {}
        desc = ", ".join(str(x) for x in (lab.get("gender"), lab.get("age"), lab.get("accent"),
                                           lab.get("description") or lab.get("descriptive")) if x)
        out.append({"id": v.get("voice_id"), "name": v.get("name") or "?", "desc": desc,
                    "preview": v.get("preview_url")})
    return [v for v in out if v["id"]]


def default_cast(vlist, have=None):
    """Je Rolle eine passende Stimme (nach Namen), ohne zweimal dieselbe; have: schon gewaehlte bleiben."""
    have = dict(have or {})
    ids = {v["id"] for v in vlist}
    used = {v for v in have.values() if v in ids}
    by_name = {}
    for v in vlist:
        by_name.setdefault(v["name"].split(" ")[0].split("-")[0].strip().lower(), v["id"])
    out = {}
    for role, (_lab, _d, wish) in ROLES.items():
        if have.get(role) in ids:
            out[role] = have[role]
            continue
        pick = next((by_name[w.lower()] for w in wish if by_name.get(w.lower()) and by_name[w.lower()] not in used),
                    None)
        if not pick:
            pick = next((v["id"] for v in vlist if v["id"] not in used), vlist[0]["id"] if vlist else None)
        if pick:
            out[role] = pick
            used.add(pick)
    return out


def _chunks(inputs):
    """Dialog-Eingaben in Pakete bis DIALOG_MAX Zeichen (an Zeilengrenzen)."""
    out, cur, n = [], [], 0
    for it in inputs:
        ln = len(it["text"])
        if cur and n + ln > DIALOG_MAX:
            out.append(cur)
            cur, n = [], 0
        cur.append(it)
        n += ln
    if cur:
        out.append(cur)
    return out


def _alignment(res):
    a = res.get("alignment") or res.get("normalized_alignment") or {}
    ch = a.get("characters") or []
    t0 = a.get("character_start_times_seconds") or []
    t1 = a.get("character_end_times_seconds") or []
    n = min(len(ch), len(t0), len(t1))
    return ch[:n], [float(x) for x in t0[:n]], [float(x) for x in t1[:n]]


def words_from_chars(chars, t0, t1, line_of=None, offset=0.0):
    """Zeichen mit Zeiten -> Woerter [{"w","t0","t1","line"}]; Regieanweisungen [..] fallen weg."""
    words = []
    cur, a, b, ln = "", None, None, None
    depth = 0

    def flush():
        nonlocal cur, a, b, ln
        w = cur.strip()
        if w and re.search(r"[\w']", w, flags=re.UNICODE):
            words.append({"w": w, "t0": round(a + offset, 3), "t1": round(b + offset, 3), "line": ln})
        cur, a, b, ln = "", None, None, None
    for i, c in enumerate(chars):
        if c == "[":
            flush()
            depth += 1
            continue
        if c == "]":
            depth = max(0, depth - 1)
            continue
        if depth:
            continue
        if c.isspace():
            flush()
            continue
        if a is not None and line_of and line_of(i) != ln:      # neue Zeile ohne Leerzeichen dazwischen
            flush()
        if a is None:
            a = t0[i]
            ln = line_of(i) if line_of else None
        cur += c
        b = t1[i]
    flush()
    return words


def _ffmpeg():
    from . import tools
    return tools.find_tool("ffmpeg")


def _concat_mp3(parts, out, gaps=None):
    """MP3-Teile hintereinander (mit Pause dazwischen) als ein MP3 (ffmpeg)."""
    ff = _ffmpeg()
    if not ff:
        raise StoryError(_("ffmpeg is missing."))
    args = [ff, "-hide_banner", "-loglevel", "error", "-y"]
    flt = []
    k = 0
    for i, p in enumerate(parts):
        args += ["-i", p]
        flt.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono[a{i}]")
    seq = []
    for i in range(len(parts)):
        seq.append(f"[a{i}]")
        g = (gaps or [0.0] * len(parts))[i] if i + 1 < len(parts) else 0.0
        if g > 0:
            flt.append(f"anullsrc=r=44100:cl=mono,atrim=0:{g:.3f}[s{k}]")
            seq.append(f"[s{k}]")
            k += 1
    flt.append("".join(seq) + f"concat=n={len(seq)}:v=0:a=1[out]")
    args += ["-filter_complex", ";".join(flt), "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", out]
    r = subprocess.run(args, capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
    if r.returncode != 0:
        raise StoryError("ffmpeg: " + (r.stderr or "")[-300:])


def _duration(path):
    """Laenge einer Ton-/Videodatei in Sekunden (ffprobe, sonst ffmpeg -i)."""
    from . import tools
    probe = tools.find_tool("ffprobe")
    if probe:
        r = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                           capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
        try:
            return float((r.stdout or "").strip().splitlines()[0])
        except Exception:
            pass
    ff = _ffmpeg()
    r = subprocess.run([ff, "-hide_banner", "-i", path], capture_output=True, text=True, creationflags=NO_WINDOW,
                       env=clean_env())
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr or "")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0.0


def make_voice(cfg, sid, key, cast, progress=None, cancelled=None):
    """Stimme fuer die ganze Story -> voice.mp3, timing.json, words.json im Story-Ordner. -> Zusammenfassung"""
    story = get(sid)
    d = story_dir(cfg, sid, make=True)
    inputs = []
    for i, (who, text) in enumerate(story["lines"]):
        vid = cast.get(who) or cast.get("other") or cast.get("narrator")
        if not vid:
            raise StoryError(_("Pick a voice for every role first."))
        inputs.append({"text": text, "voice_id": vid, "line": i})
    tmp = tempfile.mkdtemp(prefix="snip_story_")
    try:
        try:
            parts, words, segs, raw = _by_dialogue(inputs, key, tmp, progress, cancelled)
            how = "dialogue"
        except StoryFatal:
            raise
        except StoryError:
            if cancelled and cancelled():
                raise
            parts, words, segs, raw = _by_lines(inputs, key, tmp, progress, cancelled)
            how = "lines"
        out = os.path.join(d, "voice.mp3")
        if len(parts) == 1 and not parts[0][1]:
            shutil.copyfile(parts[0][0], out)
        else:
            _concat_mp3([p for p, _g in parts], out, [g for _p, g in parts])
        with open(os.path.join(d, "words.json"), "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False)
        with open(os.path.join(d, "timing.json"), "w", encoding="utf-8") as f:
            json.dump({"how": how, "model": MODEL_DIALOG if how == "dialogue" else MODEL_TTS, "cast": cast,
                       "lines": [{"who": w, "text": t} for w, t in story["lines"]], "segments": segs,
                       "raw": raw}, f, ensure_ascii=False)
        dur = _duration(out)
        if progress:
            progress(1.0, _("Voice ready"))
        return {"folder": d, "voice": out, "seconds": round(dur, 1), "words": len(words), "how": how}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _by_dialogue(inputs, key, tmp, progress, cancelled):
    """Ganze Story ueber text-to-dialogue/with-timestamps (Pakete bis DIALOG_MAX Zeichen)."""
    parts, words, segs, raw = [], [], [], []
    offset = 0.0
    chunks = _chunks(inputs)
    for k, ch in enumerate(chunks):
        if cancelled and cancelled():
            raise StoryError(_("Cancelled"))
        if progress:
            progress(0.05 + 0.85 * k / len(chunks), _("ElevenLabs is speaking … {n}/{total}").format(
                n=k + 1, total=len(chunks)))
        body = {"inputs": [{"text": it["text"], "voice_id": it["voice_id"]} for it in ch], "model_id": MODEL_DIALOG}
        res = _call("POST", "/v1/text-to-dialogue/with-timestamps", key, body,
                    query={"output_format": "mp3_44100_128"}, timeout=300)
        audio = base64.b64decode(res.get("audio_base64") or "")
        if not audio:
            raise StoryError("ElevenLabs: no audio")
        p = os.path.join(tmp, f"d{k}.mp3")
        with open(p, "wb") as f:
            f.write(audio)
        chars, t0, t1 = _alignment(res)
        vs = res.get("voice_segments") or []
        # Zeichen -> Zeile ueber die Stimm-Abschnitte (dialogue_input_index), sonst ueber die Textlaengen
        idx_line = {}
        for s in vs:
            li = s.get("dialogue_input_index")
            if li is None or li >= len(ch):
                continue
            for c in range(int(s.get("character_start_index") or 0), int(s.get("character_end_index") or 0)):
                idx_line[c] = ch[li]["line"]
            segs.append({"line": ch[li]["line"], "t0": round(float(s.get("start_time_seconds") or 0) + offset, 3),
                         "t1": round(float(s.get("end_time_seconds") or 0) + offset, 3)})
        if not idx_line:
            pos = 0
            for it in ch:
                for c in range(pos, pos + len(it["text"])):
                    idx_line[c] = it["line"]
                pos += len(it["text"])
        words += words_from_chars(chars, t0, t1, line_of=lambda i: idx_line.get(i), offset=offset)
        raw.append({"chars": len(chars), "segments": vs})
        dur = _duration(p) or (t1[-1] if t1 else 0.0)
        parts.append((p, 0.0))
        offset += dur
    return parts, words, segs, raw


def _by_lines(inputs, key, tmp, progress, cancelled):
    """Ersatz: jede Zeile einzeln ueber text-to-speech/with-timestamps, mit kurzer Pause dazwischen."""
    parts, words, segs = [], [], []
    offset = 0.0
    for k, it in enumerate(inputs):
        if cancelled and cancelled():
            raise StoryError(_("Cancelled"))
        if progress:
            progress(0.05 + 0.85 * k / len(inputs), _("ElevenLabs is speaking … {n}/{total}").format(
                n=k + 1, total=len(inputs)))
        text = spoken(it["text"])                    # alte Modelle lesen [whispers] sonst vor
        res = _call("POST", f"/v1/text-to-speech/{it['voice_id']}/with-timestamps", key,
                    {"text": text, "model_id": MODEL_TTS}, query={"output_format": "mp3_44100_128"})
        audio = base64.b64decode(res.get("audio_base64") or "")
        p = os.path.join(tmp, f"l{k}.mp3")
        with open(p, "wb") as f:
            f.write(audio)
        chars, t0, t1 = _alignment(res)
        words += words_from_chars(chars, t0, t1, line_of=lambda i, ln=it["line"]: ln, offset=offset)
        dur = _duration(p) or (t1[-1] if t1 else 0.0)
        segs.append({"line": it["line"], "t0": round(offset, 3), "t1": round(offset + dur, 3)})
        gap = LINE_GAP if k + 1 < len(inputs) else 0.0
        parts.append((p, gap))
        offset += dur + gap
    return parts, words, segs, []
