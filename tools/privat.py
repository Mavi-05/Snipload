"""Neue private Version so ablegen, dass Snipload sie sich selbst holt (NIE eine nummerierte exe in den Ordner des Users legen):
  python3 tools/privat.py <Snipload.exe> <4.1.123> "Was ist neu" <Zielordner>
macht <Zielordner>/Snipload.exe + update.json. Beide gehoeren nach %APPDATA%\\Snipload\\privat-update: zuerst die exe, dann update.json."""
import hashlib
import json
import os
import shutil
import sys

exe, ver, notes, out = sys.argv[1:5]
data = open(exe, "rb").read()
assert data[:2] == b"MZ", "keine exe"
os.makedirs(out, exist_ok=True)
if os.path.abspath(exe) != os.path.abspath(os.path.join(out, "Snipload.exe")):
    shutil.copyfile(exe, os.path.join(out, "Snipload.exe"))
j = {"version": ver, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "notes": notes}
json.dump(j, open(os.path.join(out, "update.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(j)
