"""Selbst-Update: neue Snipload-Version holen und die exe austauschen.

Zwei Quellen:
- privat: eine neue Version im Ordner %APPDATA%\\Snipload\\privat-update (Snipload.exe + update.json) - nur auf diesem
  PC, nie oeffentlich; wird beim Start und dann alle paar Minuten nachgesehen
- oeffentlich: die neueste Release-Version auf GitHub

Ablauf:
1. check()    - erst der private Ordner, dann die neueste Release-Version (oeffentliche GitHub-API, ohne Anmeldung)
2. download() - laedt Snipload.exe neben die laufende exe (Snipload.update.exe) und prueft Groesse/Hash
3. install()  - startet ein kleines Hilfsskript, das wartet bis Snipload beendet ist, die exe ersetzt
                und (auf Wunsch) die neue Version startet
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

from . import VERSION
from .util import NO_WINDOW, IS_WIN, clean_env, config_dir
from .i18n import _

REPO = "Mavi-05/Snipload"
ASSET = "Snipload.exe"
API = os.environ.get("SNIPLOAD_UPDATE_API", f"https://api.github.com/repos/{REPO}/releases/latest")
UA = {"User-Agent": "Snipload-Updater", "Accept": "application/vnd.github+json"}

try:
    from ._build import BUILD  # wird beim GitHub-Build geschrieben, z. B. "3.0.7"
    BUILD_KNOWN = True
except Exception:
    BUILD = VERSION
    BUILD_KNOWN = False

FROZEN = getattr(sys, "frozen", False)


def current_version():
    return BUILD


def parse_version(v):
    nums = [int(x) for x in re.findall(r"\d+", v or "")][:4]
    return tuple(nums + [0] * (4 - len(nums)))


def is_newer(remote, local):
    return parse_version(remote) > parse_version(local)


def can_self_update():
    """Nur die fertige exe kann sich selbst austauschen (nicht beim Starten aus dem Quellcode)."""
    if not (FROZEN and IS_WIN) and not os.environ.get("SNIPLOAD_UPDATE_TEST"):
        return False
    folder = os.path.dirname(sys.executable)
    return os.access(folder, os.W_OK)


class UpdateError(Exception):
    pass


def privat_dir():
    """Hier landen private Versionen (nur fuer diesen PC): Snipload.exe + update.json."""
    return os.path.join(config_dir(), "privat-update")


def check_privat():
    """Neuere private Version im Ordner privat-update? -> info (wie check) oder None. Wird gerade noch geschrieben
    (Groesse passt noch nicht), gilt sie noch nicht."""
    if FROZEN and not BUILD_KNOWN:
        return None
    d = privat_dir()
    exe, meta = os.path.join(d, ASSET), os.path.join(d, "update.json")
    try:
        with open(meta, encoding="utf-8") as f:
            data = json.load(f)
        size = os.path.getsize(exe)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    ver = str(data.get("version") or "").strip().lstrip("vV")
    if not ver or not is_newer(ver, current_version()):
        return None
    try:
        want = int(data.get("size") or 0)
    except (TypeError, ValueError):
        want = 0
    if want and want != size:
        return None
    return {"version": ver, "notes": str(data.get("notes") or "").strip(), "url": None, "local": exe, "size": size,
            "sha256": str(data.get("sha256") or "").lower() or None, "page": None}


def check(timeout=12):
    """Gibt ein dict mit version, notes, url, size, sha256, page zurueck - oder None, wenn aktuell.

    Wirft UpdateError mit verstaendlicher Meldung, wenn die Pruefung nicht klappt.
    """
    if FROZEN and not BUILD_KNOWN:  # ohne Build-Nummer wuerde jede Version als "neuer" gelten
        raise UpdateError(_("This Snipload version doesn't know its build number – please download it once by hand from GitHub."))
    mine = check_privat()                  # eine private Version (nur fuer dich) geht vor
    if mine:
        return mine
    req = urllib.request.Request(API, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise UpdateError(_("No releases found. (Is the GitHub repo private?)"))
        if e.code == 403:
            raise UpdateError(_("GitHub is rate-limiting requests right now. Try again later."))
        raise UpdateError(_("GitHub answered with error {code}.").format(code=e.code))
    except Exception:
        raise UpdateError(_("No connection to GitHub."))
    tag = (data.get("tag_name") or "").lstrip("vV")
    asset = next((a for a in data.get("assets") or [] if a.get("name") == ASSET), None)
    if not tag or not asset:
        raise UpdateError(_("The latest version doesn't contain a Snipload.exe."))
    if not is_newer(tag, current_version()):
        return None
    sha = None
    dig = asset.get("digest") or ""
    if dig.startswith("sha256:"):
        sha = dig.split(":", 1)[1].lower()
    notes = (data.get("body") or "").strip()
    m = (re.search(r"What's new:\s*(.+)", notes) or re.search(r"Änderung:\s*(.+)", notes)
         or re.search(r"Aenderung:\s*(.+)", notes))
    return {
        "version": tag,
        "notes": m.group(1).strip() if m else "",
        "url": asset.get("browser_download_url"),
        "size": int(asset.get("size") or 0),
        "sha256": sha,
        "page": data.get("html_url"),
    }


def staged_path():
    if FROZEN:
        return os.path.join(os.path.dirname(sys.executable), "Snipload.update.exe")
    return os.path.join(tempfile.gettempdir(), "Snipload.update.exe")


def download(info, progress=None, cancelled=lambda: False):
    """Laedt die neue exe herunter. progress(frac) wird regelmaessig aufgerufen. Gibt den Pfad zurueck."""
    dst = staged_path()
    part = dst + ".part"
    h = hashlib.sha256()
    got = 0
    if info.get("local"):                  # private Version: nur kopieren
        try:
            with open(info["local"], "rb") as r, open(part, "wb") as f:
                total = info.get("size") or os.path.getsize(info["local"])
                while True:
                    if cancelled():
                        raise UpdateError(_("Cancelled."))
                    chunk = r.read(1024 * 1024)
                    if not chunk:
                        break
                    f.write(chunk)
                    h.update(chunk)
                    got += len(chunk)
                    if progress and total:
                        progress(min(1.0, got / total))
        except UpdateError:
            _rm(part)
            raise
        except OSError:
            _rm(part)
            raise UpdateError(_("Downloading the update failed. Check your internet connection."))
        return _finish(info, part, dst, got, h)
    req = urllib.request.Request(info["url"], headers={"User-Agent": UA["User-Agent"],
                                                       "Accept": "application/octet-stream"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r, open(part, "wb") as f:
            total = int(r.headers.get("Content-Length") or info.get("size") or 0)
            while True:
                if cancelled():
                    raise UpdateError(_("Cancelled."))
                chunk = r.read(256 * 1024)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                got += len(chunk)
                if progress and total:
                    progress(min(1.0, got / total))
    except UpdateError:
        _rm(part)
        raise
    except Exception:
        _rm(part)
        raise UpdateError(_("Downloading the update failed. Check your internet connection."))
    return _finish(info, part, dst, got, h)


def _finish(info, part, dst, got, h):
    """Geladene exe pruefen (Groesse, Pruefsumme, echte exe) und bereitlegen."""
    if info.get("size") and got != info["size"]:
        _rm(part)
        raise UpdateError(_("The update arrived incomplete. Please try again."))
    if info.get("sha256") and h.hexdigest() != info["sha256"]:
        _rm(part)
        raise UpdateError(_("The update arrived damaged (wrong checksum). Please try again."))
    with open(part, "rb") as f:
        if f.read(2) != b"MZ":
            _rm(part)
            raise UpdateError(_("The downloaded file isn't a valid exe."))
    os.replace(part, dst)
    return dst


def install(staged, restart=True):
    """Startet das Hilfsskript, das nach dem Beenden von Snipload die exe austauscht.

    Danach muss sich Snipload selbst beenden.
    """
    exe = sys.executable if FROZEN else os.environ.get("SNIPLOAD_UPDATE_TARGET", "")
    if not exe:
        raise UpdateError(_("Self-update only works in the finished exe."))
    script = os.path.join(tempfile.gettempdir(), "snipload_update.cmd")
    log = os.path.join(tempfile.gettempdir(), "snipload_update.log")
    folder = os.path.dirname(exe) or "."
    start_line = f'start "" /d "{folder}" "{exe}"' if restart else "rem kein Neustart"
    # Wartet, bis die alte exe frei ist (max. ~60 s), tauscht sie aus und startet die neue.
    text = f"""@echo off
chcp 65001 >nul
set /a n=0
:retry
move /y "{staged}" "{exe}" >nul 2>&1
if not errorlevel 1 goto done
set /a n+=1
if %n% geq 60 goto fail
ping -n 2 127.0.0.1 >nul
goto retry
:done
echo ok > "{log}"
rem Interne Variablen der alten exe entfernen - sonst sucht die neue ihre Python-DLL
rem im (schon geloeschten) Temp-Ordner der alten ("Failed to load Python DLL").
for /f "delims==" %%v in ('set _PYI 2^>nul') do set "%%v="
for /f "delims==" %%v in ('set _MEI 2^>nul') do set "%%v="
set "TCL_LIBRARY="
set "TK_LIBRARY="
set "PYINSTALLER_RESET_ENVIRONMENT=1"
ping -n 2 127.0.0.1 >nul
{start_line}
goto end
:fail
echo fehlgeschlagen > "{log}"
:end
(goto) 2>nul & del "%~f0"
"""
    # newline="\r\n": Windows-Zeilenenden genau EINMAL (nicht doppelt "\r\r\n" - sonst haengt ein
    # unsichtbares \r am Pfad und "start" findet die neue exe nicht)
    with open(script, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(text)
    flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if IS_WIN else 0
    subprocess.Popen(["cmd", "/c", script], creationflags=flags, close_fds=True, env=clean_env(),
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- eine einzige exe (Wunsch 22.12.2026: "alles in einer Exe")
# "Snipload 4.1.99.exe" - so hiessen von Hand abgelegte Versionen. Es soll immer nur Snipload.exe geben.
NUMBERED = re.compile(r"^Snipload[ _-]*v?\d+(\.\d+)+\.exe$", re.I)


def exe_version(path):
    """Versionsnummer aus den Datei-Eigenschaften einer exe ("4.1.99") oder "" """
    try:
        import ctypes
        from ctypes import wintypes
        v = ctypes.windll.version
        n = v.GetFileVersionInfoSizeW(path, None)
        buf = ctypes.create_string_buffer(n)
        if not n or not v.GetFileVersionInfoW(path, 0, n, buf):
            return ""
        p, ln = ctypes.c_void_p(), wintypes.UINT()
        if not v.VerQueryValueW(buf, "\\", ctypes.byref(p), ctypes.byref(ln)) or ln.value < 52:
            return ""
        ms, ls = ctypes.cast(p, ctypes.POINTER(ctypes.c_uint32 * 13)).contents[2:4]
        return ".".join(str(x) for x in (ms >> 16, ms & 0xFFFF, ls >> 16))
    except Exception:
        return ""


def one_exe():
    """Laeuft hier eine nummerierte exe, wird sie zu Snipload.exe daneben (nur wenn sie neuer ist), Snipload.exe startet
    und diese hier beendet sich. -> True = beenden"""
    if not (FROZEN and IS_WIN) or not NUMBERED.match(os.path.basename(sys.executable)):
        return False
    folder = os.path.dirname(sys.executable)
    target, tmp = os.path.join(folder, ASSET), os.path.join(folder, "Snipload.neu.exe")
    if not os.path.exists(target) or is_newer(current_version(), exe_version(target)):
        try:
            shutil.copyfile(sys.executable, tmp)
            os.replace(tmp, target)                # scheitert, solange Snipload.exe laeuft: dann laeuft eben diese hier
        except OSError:
            _rm(tmp)
            return False
    try:
        subprocess.Popen([target], cwd=folder, env=clean_env(), close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
        return True
    except OSError:
        return False


def tidy_exes():
    """Alte nummerierte exe-Dateien neben Snipload.exe in den Papierkorb (nie endgueltig loeschen). -> Anzahl"""
    if not (FROZEN and IS_WIN) or os.path.basename(sys.executable).lower() != ASSET.lower():
        return 0
    folder, n = os.path.dirname(sys.executable), 0
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    for f in names:
        p = os.path.join(folder, f)
        if NUMBERED.match(f) and os.path.isfile(p) and not is_newer(exe_version(p), current_version()):
            n += _recycle(p)
    return n


def _recycle(path):
    try:
        import ctypes
        from ctypes import wintypes

        class Op(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", ctypes.c_void_p), ("pTo", ctypes.c_void_p),
                        ("fFlags", ctypes.c_ushort), ("aborted", wintypes.BOOL), ("maps", ctypes.c_void_p), ("title", ctypes.c_void_p)]
        try:                                       # laeuft sie noch? Dann beim naechsten Start
            with open(path, "r+b"):
                pass
        except OSError:
            return 0
        src = ctypes.create_unicode_buffer(path + "\0")
        # FO_DELETE; Papierkorb (0x40), keine Rueckfrage (0x10), still (0x4), keine Fehlerfenster (0x400), lieber fragen als endgueltig (0x4000)
        op = Op(None, 3, ctypes.cast(src, ctypes.c_void_p), None, 0x40 | 0x10 | 0x4 | 0x400 | 0x4000, False, None, None)
        r = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
        return 1 if r == 0 and not os.path.exists(path) else 0
    except Exception:
        return 0


def cleanup_leftovers():
    """Reste eines abgebrochenen oder alten Updates entfernen."""
    tmp = tempfile.gettempdir()
    for p in (staged_path() + ".part", staged_path(), os.path.join(os.path.dirname(staged_path()), "Snipload.neu.exe"), os.path.join(tmp, "snipload_update.cmd")):
        _rm(p)


def _rm(p):
    try:
        if os.path.exists(p):
            os.remove(p)
    except OSError:
        pass
