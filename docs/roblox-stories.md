# Roblox-Stories – was die großen Story-Kanäle machen und wie wir es nachbauen

Stand 17.12.2026. Grundlage: die 336 beliebtesten Shorts von @HisYTStory (10–86 Mio. Aufrufe) nach Titel,
dazu 37 Shorts im Detail (automatische englische Untertitel mit Wortzeiten, Standbilder im Sekundentakt).
Nur Analyse von Aufbau und Technik – die Geschichten selbst schreiben wir neu.

## Zahlen

| | Wert |
|---|---|
| Länge | Median 118 s, die Hälfte zwischen 105 und 135 s (Spanne 75–180 s) |
| Sprechtempo | Median 3,98 Wörter/s (neuere Videos 3,65–3,9) – sehr schnell, immer gleich |
| Wörter je Story | 300–670, meist 420–520 |
| Satzlänge | 7–12 Wörter im Schnitt |
| Schnitte | etwa jede Sekunde ein neues Bild (0,8–1,5 s) |
| Untertitel | ein Wort, kurze Wörter paarweise („I was“, „in my“, „a giant“), weiß, fett, weicher Schatten, eher klein, bei ~75 % der Höhe (ältere Videos ~55–60 %) |

## Aufbau einer Story

1. **Satz 1 = Aufhänger** (0–4 s): die ganze Prämisse oder der verrückteste Moment in einem Satz, oft mit
   Versprechen auf die Pointe, ohne sie zu verraten. Muster:
   - „[Ungerechtigkeit/komische Lage], so I made sure [Rache/Folge].“
   - „[Schock-Reaktion auf etwas Harmloses].“ (Lehrerin rennt schreiend raus – wegen einer Zeichnung)
   - „I was [Alltag] when [Auslöser].“
2. **Satz 2–3**: sofort in die Szene, nur so viel Vorgeschichte wie nötig.
3. **Was auf dem Spiel steht**, spätestens nach 15–20 s (eine Regel, ein Verbot, eine Gefahr).
4. **Drei bis fünf Steigerungen**, etwa alle 10–15 s eine neue. Oft dramatische Ironie: der Zuschauer sieht die
   Gefahr, der Erzähler nicht (Robux-Betrüger fragt nach Adresse, Kameras, Wertsachen).
5. **Wendung**: ein Verbündeter, ein verstecktes Detail oder ein Können dreht die Lage (Mamas Tresorraum,
   Papas Foto als Beweis).
6. **Auflösung**: der Gegenspieler kriegt sein Karma, öffentlich – oder es wird herzlich.
7. **Letzter Satz = Pointe mit Rückgriff** auf etwas vom Anfang, oft eine kurze wörtliche Rede
   („So can I still get the Robux?“, „…labeled it donkey in case there was any confusion.“).

Keine Titelkarte, kein Intro, kein Outro: das Video beginnt mit dem Aufhänger und endet mit der Pointe.

## Themen, die laufen (aus den 336 Titeln)

- Schule: unfaire Lehrer, Direktor, Mobbing, Klassenfahrt, Prüfungen
- Eltern: strenge Väter, Regeln, Verbote, Taschengeld, Zeugnis
- Rache/Karma an Karens, Bullys, Betrügern
- Gaming: Fortnite, Roblox/Robux, Minecraft, Konsolen, Nintendo Switch als Preis
- Gefahr/Thriller: Fremde, „Geh da nicht rein“, falscher Pilot, Mann im Schulbus
- Herz: Zwillinge, Oma, Opfer für die Familie

Titel: kurz, erste Person oder Rätsel, ein Emoji am Ende („He Promised Me Unlimited Robux 👀“).

## Bildsprache

- Jedes Bild zeigt wörtlich, was gerade gesagt wird (Wort „Kalender“ → Kalender, „Arzt“ → Arzt kommt rein).
- Mischung pro 10 s: 1 Totale (Ort), mehrere Halbnahe, Großaufnahmen für Reaktionen, Details/Einschübe
  (Bildschirm, Zettel, Hände), Über-die-Schulter bei Gesprächen, ab und zu Untersicht.
- Gesichter sind sehr ausdrucksstark; Figuren sprechen sichtbar.
- Leise Hintergrundmusik.
- Wiederkehrender Hauptdarsteller mit Kanal-Logo auf dem Shirt.

## Umsetzung in Roblox (Plan)

- **Eine Aufnahme pro Story statt vieler Clips**: ein Regie-Skript („Director“) spielt die ganze Story im
  Takt von `words.json` ab und schneidet die Kamera selbst (ca. jede Sekunde), Figuren bewegen sich, Gesichter
  wechseln, Münder bewegen sich, solange die Figur spricht. Ein weißer Blitz am Anfang dient zum Ausrichten.
- **Kamera relativ zu Figuren** (nah/halbnah/über die Schulter/Untersicht/Einschub), immer mittig, damit der
  9:16-Ausschnitt passt.
- **Figuren**: R15, klassischer Roblox-Look, Gesichter als Oberflächen-GUI (Augen, Brauen, Mund) – damit gehen
  Ausdrücke, Blinzeln und Lippenbewegung ohne hochgeladene Bilder.
- **Posen** über die Gelenke (Arme verschränkt, Hand ausstrecken, zeigen, tragen), dazu Gehen.
- Snipload schneidet danach: 9:16-Ausschnitt, Stimme, Untertitel Wort für Wort.
- **Tempo**: Stimme automatisch auf ~3,5 Wörter/s (höchstens 1,25×), Ziel 90–120 s pro Story.

## Stimmen (Stand 18.12.2026)

- **Hauptfigur = die eigene Stimme des Nutzers**: Er klont sie bei ElevenLabs (Instant Voice Clone, ab
  Starter-Abo, 1–2 Minuten saubere Aufnahme). Snipload erkennt eigene Klone im Konto (Kategorie `cloned`, bzw.
  `professional` mit `is_owner`; keine aus der Bibliothek hinzugefügten Stimmen) und setzt einen neuen Klon einmal
  als Hauptfigur. Wählt er danach selbst etwas anderes, bleibt das.
- **Nebenfiguren: Stimmen je Story, nicht fest je Rolle** (Wunsch 18.12.: „Es soll jetzt nicht feste Stimmen
  geben … die Stimmen sollst du dann raussuchen“). Jede Story hat in `cast` ihre Figuren mit Name, kurzer
  Beschreibung und meinen Stimmen-Vorschlägen (erste = meine Wahl, dahinter Ersatz). Die Vorschläge kommen aus
  der Sammlung `VOICES` (ElevenLabs-Bibliothek, z. B. Väter/Mütter-Seiten, und ∞-Stimmen). Der Nutzer kann je
  Story und Figur umstellen (`story_casts`), das gilt nur für diese Story.
- **Keine Kinderstimmen**: ElevenLabs lässt Kinderstimmen und kindlich klingende Stimmen nicht in die Bibliothek.
  Kleine Geschwister bekommen helle, junge Stimmen (z. B. „Emma – Adorable and Upbeat“).
- **Hauptfigur-Look**: ein fester Roblox-Skin für den Nutzer, in jeder Story gleich (wie bei His Story die
  Figur mit den orangen Haaren) – wird in Studio gebaut, sobald eine neue Baseplate offen ist.
- **Modell**: Eleven v4 über `text-to-dialogue/with-timestamps` (`language_code: en`), geht das nicht, Eleven v3.
  Laut ElevenLabs bildet v4 Instant-Klone genauer ab und spricht bei einem Klon aus einer anderen Sprache
  flüssiges Englisch ohne den Akzent der Aufnahme.
- **API-Schlüssel**: trägt der Nutzer selbst in Snipload ein (unter Windows verschlüsselt). Eingeschränkter
  Schlüssel braucht „Text to Speech“ und „Voices: Write“; fehlt eine Freigabe, sagt Snipload welche.
