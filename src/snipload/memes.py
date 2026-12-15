"""Memes: fertige Meme-Vorlagen fuer Shorts, z. B. alle TikToks von @itsevantan mit dem Clown-Jumpscare.

Snipload bringt die Sammlungen mit (memes_data.py). Claude kann eine neuere Liste als "memes.json" in einen der Ordner
"_vorschlaege" legen (dieselben Orte wie bei den Vorschlaegen) - die neuere gewinnt. Was geladen, benutzt oder
ausgeblendet wurde, steht in memes_state.json im Einstellungsordner.

memes.json:
  {"updated": "2026-12-08T23:30:00", "collections": [
    {"id": "evantan-clown", "title": "Clown-Jumpscares", "creator": "@itsevantan", "platform": "tiktok", "prefix": "Clown",
     "url": "https://www.tiktok.com/@itsevantan/video/{id}",       Link je Eintrag ({id} wird ersetzt)
     "folder": "C:/…/Memes/Clown-Jumpscares",                      optional: dorthin laedt Snipload
     "items": [{"id": "7507627007669210375", "views": 142800000, "date": "2025-05-23",
                "at": 6.3,                                         Sekunde, in der es knallt (Jumpscare)
                "duration": 11.1, "text": "…",
                "nr": 1}]}]}                                      feste Nummer im Dateinamen (fehlt sie: nach Aufrufen)
Ein Eintrag mit "eigen" ist eine Szene aus einem anderen Video, in die Snipload den Clown selbst einbaut
(eigenclown.py) - "url" ist dann die Szene, "at"/"duration" gelten fuer das fertig gebaute Video.
Sammlungen mit "kind": "fake" sind normale Clips fuer Fake-Reactions (fakereact.py); ihre Eintraege haben dazu "art"
(welche Reaktion passt), "titel" (Titel-Vorschlag), "author" und optional "top" (so viel oben weg).
"""
import json
import os
import re
import threading
import time

from . import eigenclown, facefind, memes_data, suggestions
from .util import config_dir, default_folder, safe_filename

FILE = "memes.json"
STATE = "memes_state.json"
STATES = ("used", "dismissed")
KINDS = ("video", "audio", "scream")
_lock = threading.Lock()


class MemeError(Exception):
    pass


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


def _clean_item(raw, url_tpl):
    if not isinstance(raw, dict):
        return None
    iid = str(raw.get("id") or "").strip()
    url = str(raw.get("url") or "").strip()
    if not iid and url:
        m = re.search(r"/video/(\d+)", url)
        iid = m.group(1) if m else ""
    if not re.fullmatch(r"[\w-]{3,40}", iid):
        return None
    if not url:
        url = url_tpl.replace("{id}", iid) if url_tpl else ""
    if not re.match(r"^https?://", url):
        return None
    at = _num(raw.get("at"))
    nr = _num(raw.get("nr"))
    out = {"id": iid, "url": url, "views": int(_num(raw.get("views"), 0) or 0), "date": str(raw.get("date") or "")[:10],
           "at": max(0.0, at) if at is not None else None, "duration": _num(raw.get("duration"), 0) or 0,
           "text": str(raw.get("text") or "").strip()[:200], "nr": int(nr) if nr is not None and 1 <= nr < 10000 else None}
    if raw.get("eigen") is not None:
        eigen = eigenclown.clean_scene(raw.get("eigen"))
        if not eigen:
            return None
        out["eigen"] = eigen
    # Normale Clips (Fake-Reaction): welche Reaktion passt, Titel-Vorschlag, wie viel oben weg (Text im Clip)
    if raw.get("art"):
        out["art"] = str(raw.get("art"))[:20]
    if raw.get("titel"):
        out["titel"] = re.sub(r"\s+", " ", str(raw.get("titel"))).strip()[:120]
    if raw.get("reaktion"):     # feste Facecam aus deiner Sammlung (Name), z. B. aus einem aehnlichen Short von dir
        out["reaktion"] = re.sub(r"\s+", " ", str(raw.get("reaktion"))).strip()[:120]
    top = _num(raw.get("top"))
    if top is not None and 0.0 <= top <= 0.3:
        out["top"] = top
    if raw.get("author"):
        out["author"] = str(raw.get("author"))[:60]
    return out


def _clean_collection(raw):
    if not isinstance(raw, dict):
        return None
    cid = str(raw.get("id") or "").strip()[:60]
    if not cid:
        return None
    tpl = str(raw.get("url") or "")
    items, seen = [], set()
    for r in raw.get("items") or []:
        it = _clean_item(r, tpl)
        if it and it["id"] not in seen:
            seen.add(it["id"])
            items.append(it)
    if not items:
        return None
    # Nummer fuer Dateinamen ("Clown 07 ..."): fest aus der Liste ("nr"), damit sich die Nummern nicht verschieben, wenn
    # neue Memes dazukommen - Eintraege ohne Nummer bekommen die naechsten freien, nach Aufrufen (1 = beliebtestes)
    taken = set()
    for it in items:
        if it.get("nr") and it["nr"] not in taken:
            taken.add(it["nr"])
            it["rank"] = it["nr"]
    nxt = max(taken, default=0)
    for it in sorted(items, key=lambda x: -x["views"]):
        if "rank" not in it:
            nxt += 1
            it["rank"] = nxt
    for it in items:
        it.pop("nr", None)
    folder = raw.get("folder")
    folder = os.path.expandvars(os.path.expanduser(folder.strip())) if isinstance(folder, str) and folder.strip() else ""
    kind = raw.get("kind") if raw.get("kind") in ("jumpscare", "fake") else "jumpscare"
    return {"id": cid, "title": str(raw.get("title") or cid)[:80], "creator": str(raw.get("creator") or "")[:60],
            "platform": str(raw.get("platform") or "")[:20], "prefix": str(raw.get("prefix") or raw.get("title") or "Meme")[:30],
            "folder": folder, "items": items, "kind": kind}


def _external(cfg):
    """Neueste memes.json aus den _vorschlaege-Ordnern -> (data, Pfad) oder (None, None)."""
    best, best_t = None, -1.0
    for d in suggestions.folders(cfg):
        p = os.path.join(d, FILE)
        try:
            t = os.path.getmtime(p)
        except OSError:
            continue
        if t > best_t:
            best, best_t = p, t
    if not best:
        return None, None
    data = _read_json(best, None)
    return (data, best) if isinstance(data, dict) else (None, None)


def _state_path():
    return os.path.join(config_dir(), STATE)


def _state():
    data = _read_json(_state_path(), {})
    return data if isinstance(data, dict) else {}


def load(cfg):
    """-> {"collections": [...], "updated": str, "source": "builtin" | Pfad}. Jeder Eintrag mit "state" (None, used,
    dismissed), "files" (geladene Dateien je Art, nur wenn noch da) und "jobs" (laufende Downloads je Art)."""
    cols = {}
    for raw in memes_data.COLLECTIONS:
        c = _clean_collection(raw)
        if c:
            cols[c["id"]] = c
    updated, source = memes_data.UPDATED, "builtin"
    data, path = _external(cfg)
    if data and str(data.get("updated") or "") >= updated:
        for raw in data.get("collections") or []:
            c = _clean_collection(raw)
            if c:
                cols[c["id"]] = c       # gleiche id ersetzt die mitgelieferte Sammlung
        updated, source = str(data.get("updated") or updated), path
    st = _state()
    for c in cols.values():
        for it in c["items"]:
            e = st.get(it["id"]) if isinstance(st.get(it["id"]), dict) else {}
            it["state"] = e.get("state") if e.get("state") in STATES else None
            files = e.get("files") if isinstance(e.get("files"), dict) else {}
            it["files"] = {k: v for k, v in files.items() if k in KINDS and isinstance(v, str) and os.path.isfile(v)}
            jobs = e.get("jobs") if isinstance(e.get("jobs"), dict) else {}
            it["jobs"] = {k: v for k, v in jobs.items() if k in KINDS and isinstance(v, (int, str)) and not isinstance(v, bool)}
    return {"collections": list(cols.values()), "updated": updated, "source": source}


def get(cfg, iid):
    """-> (Sammlung, Eintrag)"""
    for c in load(cfg)["collections"]:
        for it in c["items"]:
            if it["id"] == iid:
                return c, it
    raise MemeError("not found")


def _edit(iid, fn):
    with _lock:
        os.makedirs(config_dir(), exist_ok=True)
        data = _state()
        e = data.get(iid) if isinstance(data.get(iid), dict) else {}
        fn(e)
        e = {k: v for k, v in e.items() if k != "ts" and v not in (None, {}, "")}
        if e:
            e["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            data[iid] = e
        else:
            data.pop(iid, None)
        _write_json(_state_path(), data)
        return e


def set_state(iid, state):
    """Benutzt / ausgeblendet merken - None nimmt es zurueck."""
    def fn(e):
        e["state"] = state if state in STATES else None
    _edit(iid, fn)
    return state if state in STATES else None


def set_job(iid, kind, job_id):
    def fn(e):
        jobs = dict(e.get("jobs") or {})
        jobs[kind] = job_id
        e["jobs"] = jobs
    _edit(iid, fn)


def finish_job(iid, kind, file=None):
    """Download fertig (file) oder abgebrochen/fehlgeschlagen (None)."""
    def fn(e):
        jobs = dict(e.get("jobs") or {})
        jobs.pop(kind, None)
        e["jobs"] = jobs
        if file:
            files = dict(e.get("files") or {})
            files[kind] = file
            e["files"] = files
    _edit(iid, fn)


def download_folder(cfg, coll):
    """Wohin die Memes einer Sammlung geladen werden: Ordner aus der Liste - sonst "Memes/<Sammlung>" neben dem
    Reactions-Ordner der Vorschlaege bzw. der Facecam-Sammlung, sonst im Export-Ordner."""
    if coll.get("folder"):
        return coll["folder"]
    sub = safe_filename(coll.get("title") or "Memes")
    base = None
    dl = suggestions.download_folder(cfg)
    if dl:
        base = os.path.dirname(os.path.normpath(dl))
    if not base:
        for d in facefind.candidates(cfg):
            if os.path.isfile(os.path.join(d, facefind.INDEX)):
                base = os.path.dirname(os.path.normpath(os.path.abspath(d)))
                break
    if not base:
        base = cfg.get("folder") or default_folder()
    return os.path.join(base, "Memes", sub)


def file_name(coll, it):
    """"Clown 07 (5.4s) - Schneeball faellt …" - Rang, Sekunde des Jumpscares, Text."""
    name = f"{coll.get('prefix') or 'Meme'} {it.get('rank', 0):02d}"
    if it.get("at") is not None:
        name += f" ({it['at']:.1f}s)"
    if it.get("text"):
        name += " - " + it["text"]
    return safe_filename(name, 120)


def thumb_path(iid):
    d = os.path.join(config_dir(), "memes", "thumbs")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, safe_filename(iid) + ".jpg")
