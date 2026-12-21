# Ein Roblox-Story-Video von Anfang bis Ende machen (Anleitung fuer Claude)

Der User drueckt in Snipload auf "Video machen". Snipload macht (falls noetig) die Stimme, legt `auftrag.json` in den Story-Ordner und
oeffnet einen neuen Claude-Chat mit dem Auftrag. Ab da laeuft alles nach dieser Anleitung, **ohne Rueckfragen**. Kleine Entscheidungen
selbst treffen und am Ende kurz nennen. Antworten auf Deutsch, kurz, in Alltagssprache. Der User ist oft nicht am Rechner.

Vorher lesen: `docs/roblox-stories.md`, mindestens "Bauplan" mit "Hook", alle "Gelernt bei ..." und die letzte "Rueckmeldung".

## Feste Regeln
- Nur in der Place-Datei der Story bauen (`Roblox Stories\_studio\<id>.rbxlx`), nie in den Spielen des Users. Nichts veroeffentlichen.
- ElevenLabs-Schluessel und `settings.json` von Snipload nie lesen, nie danach fragen. Die Stimme macht nur Snipload.
- Keine Dateien des Users loeschen oder ueberschreiben. Zweite Fassung = "Titel v2.mp4" daneben.
- Modelle aus dem Creator Store: nur kostenlose, und vor dem Benutzen alle Skripte daraus entfernen.
- Private Snipload-Builds, nur Branch `autoclips`, nie nach main pushen. Neue Snipload-Version: siehe `docs/neue-version-ausliefern.md`.
- Hauptfigur ist immer der eigene Avatar des Users (Vorlage "Me") mit seiner Stimme. "StoryBlox" genau EINMAL versteckt in der Welt.

## 0. Vorbereiten
1. Repo Mavi-05/Snipload (Branch `autoclips`) holen. `git log -3` und den Text der Story ansehen: `src/snipload/stories.py`, Eintrag `<id>`:
   `lines` (Text), `regie` (offene Frage und Bilder je Abschnitt, HOOK zuerst), `cast` (wer ist wer), `set`.
2. Vom PC holen (`device_stage_files`; ist der Ordner nicht verbunden: `device_request_folder_access` fuer `Desktop\Youtube Shorts`):
   `Roblox Stories\<id>\voice.mp3, words.json, timing.json, tempo.json`, `Roblox Stories\sounds\*.mp3` und als Grundlage eine Place-Datei
   aus `_studio` (Klassenzimmer: `glued-chair.rbxlx`, darin die Modelle Stuhl und Globus).
3. `python3 roblox/werkstatt.py start <id> "<gestagter Ordner Roblox Stories>"`, dann `werkstatt.py woerter <id>`.
4. Stand melden (siehe unten), Schritt 1.

**Stand melden:** nach jedem Schritt `Roblox Stories\<id>\auftrag.json` neu schreiben (`device_commit_files`, `force: true`), Snipload zeigt es an.
`start` aus der vorhandenen Datei uebernehmen, sonst erkennt Snipload das fertige Video nicht:
`{"id": "<id>", "state": "arbeitet", "start": <unveraendert>, "step": 3, "of": 8, "text": "Baue das Klassenzimmer um"}`
Schritte: 1 vorbereiten, 2 Set, 3 Ablauf, 4 Standbilder, 5 Aufnahme, 6 Korrekturen, 7 Musik und Schnitt, 8 abliefern.

## 1. Set (`roblox/set_*.luau`)
Vorhanden: classroom (mit Flur und kleiner Wohnung), christmas, fair, kitchen, backyard. Vorhandenes erweitern, statt neu zu bauen; fuer einen
neuen Ort `set_classroom.luau` als Vorlage nehmen (Hilfsfunktionen part/ball/cyl/prop/mark/txt). Beim Anfassen gemeinsamer Sets nichts
wegnehmen, was andere Stories brauchen. Ursprung (400, 0, 900), weit weg vom Startpunkt. Gaenge mindestens 3,8 breit. Keine Punktlichter.

## 2. Ablauf (`roblox/timeline.py`)
Neue Liste wie `CLASS_WORDS` (Zeile, Wort, Kamera, Figuren, Requisiten) und Eintrag in `SHEETS`. `_words_to_beats` haengt alles an die Woerter.
- Hook nach Regie: 5-8 Bilder in den ersten 5,5 s, Bild 1 schon in Bewegung. `werkstatt.py bauen` zeigt die Zahl an.
- Alle ~1,5-2 s ein neues Bild, beim Reden alle 1-2 s eine neue Geste, Figuren schauen einander an, Kamera mit `drift`.
- Eine sichtbare Bedrohung laeuft mit (Uhr, Strichliste ...). Schrift, die umspringt: `tick()`.
- Figuren, die im Weg sind, fuer diese Einstellung auf `CL_Off`. Hand nie vor dem Gesicht, Gegenstaende gross und lesbar.
- Logik: einmal ganz durchgehen, wer was traegt, haelt, wo sitzt.

## 3. Bauen und nach Studio
1. `python3 roblox/werkstatt.py bauen <id> 1 <grund.rbxlx> set_<ort>.luau`
2. `list_roblox_studios` (Studio laeuft nicht: `mcp__remote-devices__computer_*` nur, um Roblox Studio zu starten). Ist noch eine Place offen:
   `start_stop_play false` -> `save_place` -> `close_place` (ohne vorheriges Speichern haengt es an einer Rueckfrage).
3. Datei nach `Roblox Stories\_studio\<id>.rbxlx` legen (`device_commit_files`, beim zweiten Mal mit `expectedMtimeMs`), `open_place`, `start_stop_play true`.
   Die studio_id aendert sich nach jedem Schliessen.
4. Warten: im Client auf `ReplicatedStorage:GetAttribute("StoryReady")`, dann `StoryCommand.Value = "still:5:1"` und 5 s warten. `workspace:GetAttribute("StoryErr")` muss nil sein.
Kleine Aenderungen ohne neue Datei: `python3 roblox/tlpatch.py alt.json neu.json` gibt Luau aus, das in **Edit** laeuft; danach Spieltest neu starten.

## 4. Pruefen, bevor aufgenommen wird
1. `require(RS.ClipCheck)(0, <dauer>, 0.4, 0.2)` im Client (timeout 280): nichts steckt in Waenden, Tischen, Figuren. Unter 0,25 meist egal.
2. `werkstatt.py bilder <id> <nr>`: `video_capture` an, Luau im Client, `video_capture` aus, Datei stagen, `werkstatt.py stills`. Bogen ANSEHEN:
   Sieht man das Gesagte? Gesicht frei? Kamera im Raum? Nichts abgeschnitten?

## 5. Aufnehmen
`werkstatt.py teile <id>` gibt Luau und Zeiten aus: je Stueck `video_capture` an, Luau, aus (30 s sind die Grenze). Hoechstens 500 MB je Stage-Aufruf
(drei Stuecke + zwei). Dann je Stueck `werkstatt.py bogen ...` (alle 0,4 s ein Bild) und **alle Boegen ansehen**. Fehler sammeln, gebuendelt beheben, nur
betroffene Stuecke neu aufnehmen. Eine zweite Runde ist normal, eine dritte nur fuer grobe Fehler.

## 6. Musik und Geraeusche
`roblox/audio_school.py` als Vorlage kopieren (Musik aus Code, keine fremden Rechte): Abschnitte an die Wortzeiten der Story legen, zur Entscheidung hin schneller
und hoeher, kurz davor fast still. Geraeusche nur fuer echte Ereignisse im Bild, nie doppelt zur Stimme: `sfx` in `stories.py` (Zeile, Wort, Name, dB).
Eigene Geraeusche des Users: `Youtube Shorts\Soundeffekte`.

## 7. Schneiden
`python3 roblox/werkstatt.py schnitt <id> teil1.mp4 0 teil2.mp4 23@25 ...` (3-5 Minuten, im Hintergrund starten). Danach Pegel lesen und den Kontrollbogen ansehen.

## 8. Abliefern
1. Mit `SendUserFile` schicken, dann per `fileUuid` nach `Roblox Stories\Finished videos\<Titel>.mp4` (`device_commit_files`). Musik und neue Geraeusche nach
   `<id>\` und `sounds\`. Snipload merkt am neuen Video von selbst, dass es fertig ist.
2. In Studio `save_place`. Aenderungen im Repo committen und nach `autoclips` pushen; Neues unter "Gelernt bei <id>" in `docs/roblox-stories.md`.
3. Kurze Antwort: Video fertig, wo es liegt, was man wissen muss.
