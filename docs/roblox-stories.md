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

## Nachgeholt am 18.12.2026: Bewegung Bild für Bild angesehen (nicht nur Standbilder)

Anlass: Feedback zur ersten fertigen Story (cookie-trap) – „Animationen machen keinen Sinn", Papa zu laut, Mama
nervig, und es war keine Story von His Story, sondern eine selbst geschriebene. Diesmal im Browser Einzelbilder im
Abstand von 0,14 s angesehen (His Story „She Had A Plan", Gneef „Snake Tales").

**His Story (Vorbild für Format und Kamera)**
- Weitwinkel ganz nah am Gesicht (wirkt wie Handkamera/Fischauge), oft von unten oder oben, leicht schräg.
- Die Kamera steht nie: Reißschwenk von einer Figur zur anderen (0,2–0,3 s, verwischt), Ruck-Zoom raus oder rein
  auf das betonte Wort (z. B. von ganz nah auf halbnah in 0,6 s bei „How?!"), dazwischen leichtes Wackeln.
- Alle 1–2 s ein neues Bild; jedes Bild zeigt genau das, was der Satz gerade sagt (Ausweis in der Hand bei
  „badge", Auto bei „drove past").
- Schauspiel vor allem im Gesicht (stark überzeichnet), dazu EINE einfache Geste passend zum Wort
  (Hände an die Brust bei „our savings", Arme auseinander bei „already"). Figuren schauen oft direkt in die Kamera.

**Gneef (Vorbild für Roblox-Umsetzung)**
- Klassische eckige Figuren mit gemalten Gesichtern; in Nahaufnahmen bewegt sich fast nur das Gesicht
  (Mund auf/zu im Takt, Ausdruck wechselt hart), der Körper steht.
- Pro Einstellung EINE klare, schnelle Aktion (Wurf in den Wagen in 0,4 s, Haut fliegt nach oben weg) – keine
  langen Abläufe, keine „herumfuchtelnden" Arme.
- Gespräche über die Schulter: Hinterkopf der anderen Figur unscharf im Vordergrund.
- Jede Szene hat ein eigenes, detailreiches Set und eine klare Lichtstimmung (warm/kalt), harte Schatten.

**Was bei cookie-trap falsch war**
- Lange ruhige Tele-Einstellungen statt naher Weitwinkel-Bilder mit Kamerabewegung.
- Arm-Posen als Hauptmittel (und oft im Bild im Weg) statt Gesicht + eine Geste.
- Bilder zeigten nicht immer das, was gerade gesagt wird.

**Daraus für StoryKit (nächster Umbau)**
- Kamera-Bausteine: Reißschwenk zwischen Figuren, Ruck-Zoom auf ein Wort, Handkamera-Wackeln, Schräglage;
  Standard Weitwinkel (FOV 80–90) nah am Gesicht statt FOV 50–60 aus der Distanz.
- Über-die-Schulter als Standard im Dialog; Figur schaut beim Erzählen in die Kamera.
- Gesten-Satz klein halten und jede einzeln im Bild prüfen; pro Einstellung höchstens eine Aktion.
- Nächste Story: eine echte His-Story-Geschichte als Vorlage (gleiche Handlungsschritte, eigene Worte).

## Stimmen und Ton
- Jede Zeile wird auf dieselbe Lautheit gebracht (ElevenLabs sprach wütende Zeilen ~7 dB lauter).
- Untertitel brennt Snipload nur noch auf Wunsch ein – er macht sie selbst in Premiere.


## Rueckmeldung zum zweiten Video (19.12.2026) - was daraus folgt

Das Video "no-pain-neighbor" war besser als das erste, aber noch nicht gut genug. Die Punkte des Nutzers und die
Regeln, die ab jetzt fuer jede Story gelten:

**Bild**
- *Zu nah.* Die Weitwinkel-Nahaufnahme ist das Gewuerz, nicht die Grundlage: Standard ist halbnah (Kopf bis Huefte,
  die Haende und das, womit die Figur etwas tut, sind im Bild), ganz nah nur auf dem betonten Wort.
- *Man sieht die Handlung nicht.* Jede Handlung, die der Satz nennt, braucht ein Bild, in dem man sie von vorn bis
  hinten sieht (Hand geht auf die Platte, es dampft; Kohle faellt in die Tasche). Nie verdeckt der eigene Arm das,
  worum es geht. Vor dem Drehen pro Einstellung pruefen: Was soll man sehen - und sieht man es?
- *Es buggt rum.* Bisher wurden nur Standbilder geprueft. Ab jetzt jede Einstellung auch in Bewegung (dichte
  Bildfolge um jeden Schnitt und jede Bewegung): nichts springt, nichts steckt ineinander, nichts schwebt.
  Figuren und Requisiten werden nie versetzt, waehrend sie im Bild sind.
- *Requisiten und Texturen.* Selbstgebaute Kloetze (Kohle als orange Kugel, Gips als weisser Block, Haare aus
  Quadern) sehen billig aus. Erst im Creator Store nach einem fertigen Modell suchen (search_asset/insert_asset),
  selbst bauen nur, wenn es nichts gibt. Wichtige Requisiten muss man auf den ersten Blick erkennen.
- Ziel bleibt: so sauber wie die guten Roblox-Animationskanaele. Was die eigene Posen-Technik nicht hergibt, offen
  sagen statt abliefern.

**Ton** (bei His Story an zwei Videos im Browser durchgemessen: Stereo-Seitensignal = Musik ohne Stimme)
- Ein Instrumental laeuft von der ersten bis zur letzten Sekunde durch, etwa 12-16 dB unter der Stimme, kein Wechsel
  je Szene. Das Stueck passt zur Story: lustig = Dur, ~97 BPM; traurig = Moll, ~74 BPM.
- Praktisch keine Sprechpausen: in 164 s keine Pause ueber 0,3 s (bei uns waren es mehrere, die laengste 0,75 s).
  Snipload kuerzt deshalb jede Pause (stories.GAP_*) und zielt auf 3,85 Woerter je Sekunde.
- Geraeusche zu fast jeder Handlung (Zischen, Schrei, Lachen, Platscher): story["sfx"].

**Snipload dazu:** Musik und Geraeusche kommen von ElevenLabs (Knopf "Make music and sounds", eigene music.mp3 geht
auch), Untertitel sind wieder an (Montserrat, weicher Schatten), kleines wanderndes Wasserzeichen. Aendern sich die
Wortzeiten (Tempo, Pausen, neue Stimme), zieht der Schnitt die vorhandene Roblox-Aufnahme mit
(clips/take_words.json = Zeiten, zu denen gedreht wurde) - neu drehen muss man nur, wenn sich das Bild aendern soll.


## So ist eine Story gebaut (aus den meistgesehenen His-Story-Videos, 19.12.2026)

Der Nutzer will eigene Geschichten: Aufhaenger und Machart duerfen vom Vorbild kommen, die Handlung nicht ("nicht 1:1").
Ausgewertet: die 60 meistgesehenen Shorts (Titel, Aufrufe) und der Wortlaut von vier davon (Untertitel), darunter die
Nummer 1 (86 Mio.) und eine reine Rache-Komoedie unter Kindern. Was sie gemeinsam haben:

1. **Der erste Satz ist schon die ganze Lage** - mitten in der Handlung, mit Ungerechtigkeit und einer offenen Frage
   ("... weil ihre Lehrerin nicht weiss, welche Farbe Blut hat", "... aber ich hatte eine zweite Hose drunter, weil
   ich wusste, dass dieser Tag kommt"). Keine Vorrede, kein "Ich bin so geboren".
2. **Ein Gegner mit Namen und Macht**, der noch nie verloren hat (Lehrerin seit 22 Jahren, der Schul-Prankster).
3. **Drei Runden, jede groesser**: Der Gegner legt nach, der Held dreht es um. Einsatz und Publikum wachsen
   (Flur -> Toilette -> Aula mit 1.200 Schuelern). Oft laeuft eine Frist.
4. **Zahlen und Einzelheiten** statt Allgemeinem: 28 Kinder, elf Versuche, 1.200 Schueler, das Buch ist von 1998.
5. **Viel woertliche Rede**, kurz. Nach jeder Runde eine Drohung des Gegners ("This isn't over") und ein knapper
   Spruch des Helden. Zeugen reagieren (Handys raus, die Halle tobt).
6. **Die Abrechnung spiegelt den Anfang**: Der Gegner faellt auf sein eigenes Mittel herein, vor dem groessten Publikum.
7. **Schluss: ein kurzer Satz**, der den Anfang aufgreift ("Truce?", "... or is it just a Mrs. Miller truth?").
8. **Dichte**: 3,9-4,2 Woerter je Sekunde, jeder Satz ein neues Bild, kein erklaerender Satz. Laenge 100-180 s.
9. **Was am besten laeuft** (Aufrufe): Ungerechtigkeit gegen Kinder/Schwaechere, die sich umdreht; Schule und Familie;
   ein Geheimnis ("Don't go in there"); ruehrend geht genauso gut wie lustig (Platz 1 ist ein ruehrendes).

Jede neue Story wird gegen diese neun Punkte geprueft, bevor die Stimme gemacht wird.

### Ideen fuer naechste Stories (eigene Handlung, gleiche Machart)
- *The lunch thief didn't know my mom is a chili farmer* - der Pausenbrot-Dieb, drei Runden, jede schaerfer.
- *My teacher said I cheated, so I took the test again. In front of the whole school.*
- *The babysitter didn't know our house has cameras* - Geheimnis, Frist bis die Eltern heimkommen.
- *He bet his whole allowance I couldn't hold my breath* - Wette unter Kindern, der Held hat einen Grund, den keiner kennt.
- *Grandpa let me win at chess for ten years. On his last day he didn't.* - ruehrend.
