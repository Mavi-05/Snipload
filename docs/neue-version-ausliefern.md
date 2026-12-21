# Eine neue private Snipload-Version zum User bringen

Der User will **eine einzige Snipload.exe, die sich selbst aktualisiert** (mehrfach gesagt, zuletzt 22.12.2026, sehr veraergert). Darum:

- **Nie** `Snipload 4.1.xx.exe` in seinen Ordner legen.
- Die exe ist groesser als 25 MB, darum geht sie nur ueber `SendUserFile` + `fileUuid` auf den PC. In die Bildunterschrift: "Hier musst du nichts machen, Snipload holt sich diese Version selbst."
- Bauen: `gh workflow run build.yml --ref autoclips`, die exe aus dem privaten Entwurf (`privat-<version>`) holen.
- `python3 tools/privat.py <exe> <version> "<was ist neu, ein Satz>" <ordner>`
- Beide Dateien nach `C:\Users\<user>\AppData\Roaming\Snipload\privat-update` legen (`device_commit_files` mit `force: true`): **zuerst** `Snipload.exe`, **danach** `update.json`.
- Snipload merkt das im laufenden Betrieb nach hoechstens 30 s, zaehlt 10 s herunter und startet neu (nicht mitten in einem Export oder im Editor).
  Ist es zu, passiert es beim naechsten Start. "Nach Updates suchen" installiert sofort.
- Die alte `Snipload.exe` liegt in `Desktop\Youtube Shorts\Snipload 4.1`. Nummerierte exe-Dateien daneben raeumt Snipload selbst in den Papierkorb.
