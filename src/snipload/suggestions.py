"""Vorschlaege: beliebte Clips anderer Kanaele, deren Stelle im Stream schon gefunden ist.

Claude legt die Liste als JSON in einem Ordner "_vorschlaege" ab. Snipload sucht dort (die neueste Liste gewinnt):
neben der Snipload.exe, im Auto-Clips-Ordner (wenn eingestellt) und in Videos/Snipload Auto-Clips. Snipload zeigt sie auf der
Seite "Vorschlaege" an: ansehen, mit einem Klick die Stelle aus dem Stream laden oder ausblenden. Was geladen oder
ausgeblendet wurde, steht in _vorschlaege/state.json (damit die naechste Liste es weglassen kann).

suggestions.json:
  {"updated": "2026-12-06T21:40:00", "items": [
    {"id": "DrDonutTwo:hJmb9WPaaCg",               eindeutig, bleibt gleich
     "channel": "DrDonut Clips", "handle": "@DrDonutTwo",
     "short": "hJmb9WPaaCg", "title": "Bro is stuck forever...", "views": 69000000, "released": "2025-04-23",
     "stream": "FchG2rPXEsM", "stream_title": "…", "stream_date": "2025-04-23",
     "parts": [{"start": 2179.0, "end": 2207.0}],  Sekunden im Stream (schon mit etwas Luft davor/danach)
     "confidence": "sure" | "likely" | "maybe", "note": "…"}
  ], "download_folder": "C:/…/Reactions"}   optional: dorthin laedt Snipload die Vorschlaege
"""
import json
import os
import re
import sys
import time

DIR = "_vorschlaege"
FILE = "suggestions.json"
STATE = "state.json"
STATES = ("downloaded", "dismissed")


class SuggestionError(Exception):
    pass


def _exe_dir():
    """Ordner der Snipload.exe (nur in der gebauten App)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return None


def folders(cfg):
    """Alle Orte, an denen eine Liste liegen darf - der erste ist der Standard, wenn noch keine da ist."""
    out = []
    exe = _exe_dir()
    if exe:
        out.append(os.path.join(exe, DIR))
    base = cfg.get("autoclips_dir")
    if base:
        out.append(os.path.join(base, DIR))
    vids = os.path.join(os.path.expanduser("~"), "Videos")
    out.append(os.path.join(vids if os.path.isdir(vids) else os.path.expanduser("~"), "Snipload Auto-Clips", DIR))
    seen, res = set(), []
    for d in out:
        key = os.path.normcase(os.path.abspath(d))
        if key not in seen:
            seen.add(key)
            res.append(d)
    return res


def folder(cfg):
    """Ordner mit der neuesten Liste (sonst der Standard-Ort)."""
    cands = folders(cfg)
    best, best_t = None, -1.0
    for d in cands:
        try:
            t = os.path.getmtime(os.path.join(d, FILE))
        except OSError:
            continue
        if t > best_t:
            best, best_t = d, t
    return best or cands[0]


def _read_json(path, default):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _num(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _clean(it):
    """Eintrag pruefen und vereinheitlichen -> dict oder None."""
    if not isinstance(it, dict):
        return None
    stream = str(it.get("stream") or "").strip()
    m = re.search(r"(?:v=|youtu\.be/|/live/|/shorts/)([\w-]{11})", stream)
    if m:
        stream = m.group(1)
    if not re.fullmatch(r"[\w-]{11}", stream):
        return None
    parts = []
    for p in it.get("parts") or ([{"start": it.get("start"), "end": it.get("end")}] if it.get("start") is not None else []):
        s, e = _num((p or {}).get("start")), _num((p or {}).get("end"))
        if s is None or e is None or e - s < 1:
            continue
        parts.append({"start": max(0.0, s), "end": e})
    if not parts:
        return None
    short = str(it.get("short") or "").strip()
    m = re.search(r"(?:shorts/|v=)([\w-]{11})", short)
    if m:
        short = m.group(1)
    sid = str(it.get("id") or f"{it.get('handle') or ''}:{short or stream}").strip()[:120]
    return {
        "id": sid, "channel": str(it.get("channel") or it.get("handle") or "")[:80],
        "handle": str(it.get("handle") or "")[:60], "short": short if re.fullmatch(r"[\w-]{11}", short or "") else "",
        "title": str(it.get("title") or "").strip()[:200] or "Clip", "views": int(_num(it.get("views"), 0) or 0),
        "released": str(it.get("released") or "")[:10], "stream": stream,
        "stream_title": str(it.get("stream_title") or "")[:200], "stream_date": str(it.get("stream_date") or "")[:10],
        "parts": parts, "confidence": it.get("confidence") if it.get("confidence") in ("sure", "likely", "maybe") else "sure",
        "note": str(it.get("note") or "")[:300], "rank": int(_num(it.get("rank"), 0) or 0),
        # Titel fuer die After-Effects-Vorlage (in seinem Stil) und ob er den Clip schon selbst hochgeladen hat
        "ae_title": re.sub(r"\s+", " ", str(it.get("ae_title") or "")).strip()[:150],
        "uploaded": str(it.get("uploaded") or "").strip()[:150],
        "kind": "facecam" if sid.startswith("facecam:") else "clip",
    }


def load(cfg):
    """-> {"items": [...], "updated": str, "folder": str}; jedes Item mit "state" (None, downloaded, dismissed)."""
    d = folder(cfg)
    data = _read_json(os.path.join(d, FILE), {})
    items = []
    seen = set()
    for raw in (data.get("items") if isinstance(data, dict) else None) or []:
        it = _clean(raw)
        if it and it["id"] not in seen:
            seen.add(it["id"])
            items.append(it)
    state = _read_json(os.path.join(d, STATE), {})
    for it in items:
        st = state.get(it["id"]) if isinstance(state, dict) else None
        it["state"] = st.get("state") if isinstance(st, dict) and st.get("state") in STATES else None
        it["made"] = st.get("made") if isinstance(st, dict) and isinstance(st.get("made"), dict) else None
    dl = data.get("download_folder") if isinstance(data, dict) else None
    dl = os.path.expandvars(os.path.expanduser(dl.strip())) if isinstance(dl, str) and dl.strip() else ""
    return {"items": items, "updated": (data.get("updated") if isinstance(data, dict) else None) or "", "folder": d,
            "download_folder": dl}


def download_folder(cfg):
    """Ordner fuer geladene Vorschlaege (steht in der Liste als "download_folder") - sonst None."""
    return load(cfg)["download_folder"] or None


def get(cfg, sid):
    for it in load(cfg)["items"]:
        if it["id"] == sid:
            return it
    raise SuggestionError("not found")


def set_state(cfg, sid, state, extra=None):
    """Zustand merken (downloaded/dismissed) - None nimmt ihn zurueck."""
    d = folder(cfg)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, STATE)
    data = _read_json(path, {})
    if not isinstance(data, dict):
        data = {}
    old = data.get(sid) if isinstance(data.get(sid), dict) else {}
    if state in STATES:
        entry = {"state": state, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
        if extra:
            entry.update(extra)
        if old.get("made") and "made" not in entry:
            entry["made"] = old["made"]
        data[sid] = entry
    elif old.get("made"):                     # Zuruecknehmen: das fertige Video bleibt gemerkt
        data[sid] = {"made": old["made"], "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    else:
        data.pop(sid, None)
    _write_json(path, data)
    return state if state in STATES else None


def set_made(cfg, sid, made):
    """Was Snipload fertig gemacht hat (Auto-Clip + After Effects) - bleibt neben dem Zustand stehen."""
    d = folder(cfg)
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, STATE)
    data = _read_json(path, {})
    if not isinstance(data, dict):
        data = {}
    entry = data.get(sid) if isinstance(data.get(sid), dict) else {}
    entry = dict(entry)
    if made:
        entry["made"] = made
    else:
        entry.pop("made", None)
    entry["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    if any(k in entry for k in ("state", "made")):
        data[sid] = entry
    else:
        data.pop(sid, None)
    _write_json(path, data)


def part_names(it):
    """Dateinamen (ohne Endung), unter denen "Laden" die Teile ablegt."""
    from .util import safe_filename
    n = len(it["parts"])
    return [safe_filename(it["title"] + (f" {k + 1}" if n > 1 else "")) for k in range(n)]


VIDEO_EXT = (".mp4", ".mkv", ".webm", ".mov", ".m4v")
AUDIO_EXT = (".mp3", ".m4a", ".opus", ".webm", ".aac", ".wav", ".ogg")


def _find(folder_, stem, exts):
    for ext in exts:
        p = os.path.join(folder_, stem + ext)
        if os.path.isfile(p):
            return p
    return None


def raw_files(cfg, it, folder_=None):
    """Schon geladene Teile im Download-Ordner -> Liste (je Teil Pfad oder None)."""
    d = folder_ or download_folder(cfg)
    if not d or not os.path.isdir(d):
        return [None] * len(it["parts"])
    return [_find(d, stem, VIDEO_EXT) for stem in part_names(it)]


def short_audio_file(cfg, it, folder_=None):
    """Schon geladener Ton des Original-Shorts ("<Titel> (Short-Audio).mp3") oder None."""
    from .util import safe_filename
    d = folder_ or download_folder(cfg)
    if not d or not os.path.isdir(d):
        return None
    return _find(d, safe_filename(it["title"] + " (Short-Audio)"), AUDIO_EXT)


def stream_url(it):
    return f"https://www.youtube.com/watch?v={it['stream']}"
