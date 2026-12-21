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

## Bauplan (Auswertung vom 19.12.2026 - VOR JEDER STORY LESEN)

Anlass: Der Nutzer war zu Recht sauer, weil die erste Fassung dieses Abschnitts aus vier Videos geraten war.
Diese Fassung stuetzt sich auf: 624 Shorts von His Story (Titel + Aufrufe), 52 davon mit vollem Wortlaut (Untertitel,
u. a. die 40 meistgesehenen der letzten 624), 11 davon Satz fuer Satz gelesen, Bildreihen im 0,25-s-Raster aus vier
Videos von His Story und aus dem meistgesehenen Roblox-Video von Gneef (36 Mio.). Die erste Fassung lag in zwei
Punkten falsch (siehe "Was ich falsch hatte").

### Zahlen (52 Videos)
| | Vorbild | unser 2. Video | shock-tower neu |
|---|---|---|---|
| Laenge | Mittel 115 s (82-163) | 87 s | ~103 s |
| Tempo | 3,95 Woerter/s, fast immer 3,9-4,0 | 3,5 | Ziel 3,95 (TARGET_WPS) |
| Woerter | ~450 | ~300 | 401 |
| Woerter je Satz | 11,5 (Saetze mit but/so/and verkettet) | - | 10,3 |
| erster Satz | ~19 Woerter | - | 27 |
| letzter Satz | ~12 Woerter, 18 von 52 hoechstens 8 | - | 12 |
| Zeitspruenge ("next day", "later") | 1,3 je Story | 2 | 0 |
| Zeugen (Klasse, Menge, Handys) | 37 von 52 | nein | ja |
| Bildwechsel | alle ~1-2,5 s, Aktion bis ~6 s am Stueck | ~3,2 s | 55 Einstellungen, ~1,9 s |

Aufrufe (624 Videos): Median 1,6 Mio., 69 ueber 5 Mio., 16 ueber 10 Mio. Familie (Papa, Mama, Oma, Bruder, Sohn) ist
das staerkste Feld: 21 der 69 Videos ueber 5 Mio. Danach Geheimnis/"das ist nicht mein ...", Schule/Lehrer, Essen.

### Text
1. **Einstieg: siehe "Hook" direkt hier drunter** (geaendert 22.12.2026; das alte Muster "I was [etwas Normales], when ..."
   ist bei den allergroessten Videos die Ausnahme). Mitten in der Szene, Ich-Form, Vergangenheit, KEINE Vorrede.
2. **Eine Szene, ein Ort, Echtzeit.** Die meistgesehenen spielen an einem Ort ohne Zeitsprung (Etagenbett,
   Haibecken, Turnhalle, Wasserrutsche). Die Story ist EINE Lage, die immer schlimmer wird.
3. **Der Motor: "X passiert, so I ..., but ...".** Fast jeder Satz ist eine sichtbare Handlung und haengt mit
   but / so / that's when am vorigen. Etwa 4 Saetze je Story beginnen damit, viel mehr haben es in der Mitte.
4. **Einsatz ausgesprochen als "because if":** Koerpergefuehl + Grund + Folge ("mein Magen sackte ab, weil wenn das
   Glas bricht, ..."). 2-3 mal je Story, jedes Mal steht mehr auf dem Spiel.
5. **Der Gegner hoert nicht zu und macht es schlimmer** (Lehrerin, Coach, Bully, Aushilfslehrer). Der Held hat recht,
   keiner glaubt ihm. Der Gegner hat einen Namen und einen Spitznamen fuer den Helden ("Einstein", "nerd", "bud").
6. **Der Held gewinnt durch eine IDEE, nicht durch eine Gabe.** Bei ~65 % kommt "da fiel mir ein / da sah ich":
   Physik, Schwindel, Quittungen sammeln. Eine Faehigkeit allein (kein Schmerz, Profi-Spieler) traegt nicht.
7. **Spruch pflanzen, Spruch zurueckgeben.** Der Gegner sagt frueh einen Satz, der Held sagt ihn am Ende gegen ihn
   (seine Regel, sein Lieblingswort). Das ist das haeufigste Ende der Top-Videos.
8. **Der Gegner endet sichtbar laecherlich festgesetzt** (klebt an der Scheibe, liegt auf dem Ruecken, sitzt im
   Kinderbecken). Die Zeugen lachen erst ueber den Helden, dann jubeln sie ihm zu.
9. **Viel woertliche Rede, kurz** (im Schnitt 9 Anfuehrungszeichen), erste Rede nach ~24 % des Textes oder sofort.
   Genaue Dinge statt allgemeiner: Markenchips, Klemmbrett, gepolsterte Stange, 150-Pfund-Schild.
10. **Schluss:** ein Satz, Rueckgriff auf den Anfang oder den gepflanzten Spruch. Keine Moral.

### Hook: die ersten 3-5 Sekunden (22.12.2026, auf Wunsch des Users: "es muss die geilste Hook sein")
Angesehen: 15 der 40 meistgesehenen Shorts von His Story (26-86 Mio. Aufrufe), Anfangssaetze und alle 0,5 s ein Bild.
1. **Satz 1 = etwas, das man nicht glaubt, und der GRUND fehlt.** 10-15 Woerter, fertig in 3-4 s, starkes Verb ganz vorn. Der
   Zuschauer muss "Warum?!" denken. Muster (eigene Beispiele): das Verbotene ("... said nobody looks out the window"), das Absurde ("paid for
   my birthday party with her teeth"), das Unmoegliche ("my tiny grandma bet ... she could beat my giant uncle"), die boese Tat mit
   gutem Grund, die Drohung mit falscher Reaktion. NICHT: wo ich gerade sass, was ich gerade tat, wie das Fach heisst.
2. **Der Grund kommt nach 4-10 s und oeffnet sofort eine groessere Frage.** Nie eine Antwort ohne neue Frage.
3. **5-8 verschiedene Bilder in den ersten 5,5 s.** Jedes Hauptwort ist in dem Moment gross im Bild (Zettel, Schluessel, Messer, Karte).
   Der wichtigste Gegenstand ist bei Sekunde 1,5-2,5 bildfuellend. Von ganz auf Gesicht in 1-1,5 s, dazwischen Reissschwenks.
4. Bild 1 ist schon Bewegung (eine Tuer geht auf, jemand greift zu, etwas faellt), nie jemand, der nur dasteht.
5. Der Einsatz (Geld, Truck, Schwester) steht bis Sekunde 10.
6. Ein Versprechen vorab ist erlaubt ("I was the only one who knew her secret"), auch ein kurzer Sprung zurueck danach - beides
   kommt in den Top-Videos vor. (Der alte Satz "kommt bei ihm nicht vor" war falsch.)

**Danach dauernd beschaeftigt halten:** jede Zeile bringt etwas Neues (Gegenstand, Wendung, Witz oder Rueckschlag); alle ~8 s eine neue
offene Frage; alle ~2 s ein neues Bild; keine zwei Zeilen hintereinander, die nur beschreiben. Pruefung vor dem Drehen: Zeile fuer
Zeile "Wuerde ich hier wegwischen?" - wenn ja, streichen oder umbauen.

### Bild (His Story: 3D-Figuren; Gneef: Roblox - fuer uns massgeblich)
1. **Erstes Bild = Bewegung, siehe Hook.** Ort und Figuren trotzdem sofort erkennbar (Totale nur, wenn darin schon etwas passiert).
2. **Das Bild zeigt, was gerade gesagt wird.** Faellt ein Ding oder eine Person im Satz, ist sie in dem Moment gross
   im Bild ("my teacher" -> Lehrerin, "clipboard" -> Klemmbrett, "the crack" -> der Riss). Neuer Satzteil = neues Bild.
3. **Bildwechsel alle 1-2,5 s.** Im Haibecken-Video ~14 Bilder in den ersten 12 s. Nur der Hoehepunkt laeuft am Stueck
   (Rutsche ~6 s), dann mit mitfahrender Kamera.
4. **Abstand (unser Hauptfehler):** Standard ist AB KNIE oder GANZE FIGUR, Figur mittig. Bei Gneef sieht man fast
   immer den ganzen Koerper, in Totalen fuellt eine Figur nur 20-35 % der Bildhoehe. Gesicht gross nur fuer den einen
   Gefuehls-Satz, als langsame Fahrt. Gegner von unten.
5. **Gegenstaende gross, lesbar, von der Seite.** Die Hand und das Ding sind zusammen im Bild, nichts verdeckt die
   Aktion. Chipstuete, Schild, Schubkarre fuellen ein Viertel des Bildes; Zahlen/Schilder sind lesbar.
6. **Die Kamera steht nie still:** langsame Fahrt ran oder Schwenk; zwischen zwei Figuren Reissschwenk mit
   Bewegungsunschaerfe statt hartem Schnitt.
7. **Ein Ort = eine kraeftige Farbe**, hell, aufgeraeumt (Aquarium tuerkis, Rutsche orange, Gneef: Wiese/Himmel).
8. **Roblox-Animation ist einfach, aber eindeutig** (Gneef): laufen, springen, stehen, zeigen; Gesichter wechseln
   (Mund auf, wuetend); eine Idee je Bild. Lieber 50 klare einfache Bilder als 20 aufwendige unklare.
9. **Untertitel:** 1-2 Woerter, klein, weiss mit dunklem Rand, bei ~70 % der Hoehe.

### Was ich falsch hatte (erste Fassung, aus 4 Videos)
- "Drei Runden ueber mehrere Tage" - stimmt nur fuer wenige; die Regel ist EINE durchgehende Szene.
- "Erster Satz fasst die ganze Lage zusammen" - nein, er beginnt mitten in einer Handlung ("I was ... when").
- Abgehackte Kurzsaetze ("Eight. Nine. Ten.") sind meine Gewohnheit, nicht sein Stil: er verkettet.

### Pruefliste vor "Make the voice"
Hook-Regeln 1-6 erfuellt (Satz 1 hoechstens 15 Woerter, Grund fehlt, Einsatz bis Sek. 10)? Ein Ort, keine Zeitspruenge? Gegner mit Namen und Spruch? Mindestens zwei "because if"?
Idee des Helden bei ~65 %? Spruch kommt zurueck? Gegner am Ende festgesetzt, Zeugen jubeln? 100-120 s, ~10 Woerter
je Satz? Je ~2 s eine Einstellung, und jede zeigt das gerade Gesagte? Erstes Bild in Bewegung?

### Geschrieben
- *christmas-ring* (20.12.2026): "My cousin framed me at Christmas dinner" - Weihnachtsessen, Cousin Brad schiebt dem
  Helden Omas leeres Ringkaestchen unter, Idee: Onkel Joes Metalldetektor unterm Baum, Brad landet unter dem Baum.
- *glued-chair* (21.12.2026): "My bully superglued me to my chair" - Klassenzimmer, Held im einzigen Anzug vom Papa, Idee:
  Bluff ("der Kleber faerbt die Finger gruen"), nur Chase schaut auf seine Haende; er klebt am Ende mit dem Stuhl im Tuerrahmen.

- *fake-substitute* (22.12.2026): "My substitute teacher wasn't a teacher" - falscher Lehrer mit der Klassenkasse, Idee: ein erfundener
  "Morgentanz" am Fenster, bis die Polizei hinschaut.
- *grandma-truck* (22.12.2026): "My grandma bet her truck in an arm wrestling match" - Grillfest, Onkel Rick, Geheimnis: das Gurkenglas.
- *vip-pool* (22.12.2026): "My sister paid for my birthday with her teeth" - Freibad, Preston kauft alle Armbaender, Idee: Sonnencreme + Rutsche.

### Ideen fuer naechste Stories (eigene Handlung; je EINE Szene, Familie/Schule bevorzugt)
- *My dad didn't know the fishing rod was glued to the boat* - Angelwette mit dem angeberischen Onkel, alles am Steg.
- *The lunch lady said no seconds* - Mensa, die Kelle, die ganze Schlange schaut zu.
- *My brother bet his room I couldn't beat grandma at arm wrestling* - Wohnzimmer, Oma hat ein Geheimnis.
- *The lifeguard blew his whistle at the wrong kid* - Freibad, Sprungturm, sein eigenes Regel-Schild.
- *Grandpa let me win at chess for ten years. On his last day he didn't.* - ruehrend, ein Tisch, eine Partie.
- *The substitute said I couldn't use the bathroom* - Klassenzimmer, Ersatzlehrer Mr. Grimes mit Stoppuhr-Regel.
- *My sister's babysitter ate her birthday cake* - Kueche, Babysitterin mit "what happens here stays here".
- *The bus driver kicked me off for my brother's prank* - Schulbus, Fahrerin mit Spiegel und eigener Regel.
- *The hotel kid said the pool was "VIP only"* - Hotelpool, reiches Kind mit Armband, die Ente im Pool.
- *My uncle cheated at the family bowling night* - Bowlingbahn, Onkel mit "Lucky Ball", die Kugel hat ein Geheimnis.

### Gelernt bei christmas-ring (21.12.2026)
- Nach dem Start des Spieltests braucht Studio etwa 4 s, bis Licht und Schatten fertig sind: erst ein Standbild schicken,
  warten, dann aufnehmen. Jedes Stueck 2 s frueher beginnen (stitch.py: "18@20").
- Der Hoehepunkt braucht eine WEITE Kamera, die das ganze Ereignis zeigt (Baum von der Spitze bis zum Boden), nicht nur
  das Ergebnis. Standbilder reichen zur Kontrolle nicht: Bewegungen alle 0,3 s aus der echten Aufnahme ansehen.
- Wer rennt, laeuft auf die Kamera zu (Gesicht sichtbar). Kisten in den Haenden verdecken Gesichter: beim Ausrutschen
  wegfliegen lassen. Liegende Figuren von schraeg oben filmen.
- Ton ohne ElevenLabs: roblox/audio_christmas.py (gemeinfreie Melodien, Piepen, Ring, Klatschen selbst erzeugt).
  Musik real 15-18 dB unter der Stimme messen (Ducking kostet zusaetzlich), Geraeusche mindestens 6 dB darunter.
- roblox/tlpatch.py kann jetzt auch Hinweise einfuegen und loeschen.

### Gelernt bei glued-chair (21.12.2026)
- **Ablauf, der schnell geht:** Set + Zeitleiste schreiben -> Place-Datei bauen (`make_place.py --base` mit den Modellen aus der
  alten Datei) -> Bogen mit einem Standbild je Einstellung -> ganze Story in fuenf Stuecken aufnehmen (30 s ist die Grenze
  je Aufnahme) -> alle 0,4 s ein Bild ansehen -> gebuendelt korrigieren -> noch einmal aufnehmen.
- **Licht:** keine Punktlichter im Raum, sie ueberstrahlen alles. Umgebungslicht um 140, Sonne nur durch die Fenster, Decke wirft
  Schatten (`applyLight("class")`). Weisse Kleidung ist der Pruefstein: man muss Falten sehen.
- **Figuren im Weg:** wer am Bildrand oder davor stoert (Sitznachbar, Lehrer, der Held selbst), geht fuer diese eine Einstellung auf
  die Marke `CL_Off`. Beim Schnitt merkt das niemand.
- **Beim Schnitt steht die neue Pose sofort** (blend 0,01 setzt `_words_to_beats` von selbst); Bewegung im Bild nur, wenn sie
  gewollt ist (blend/walk nennen).
- **Neue Posen zuerst als Bogen pruefen** (18 Figuren nebeneinander, Zeitleiste mit `marks`), nicht erst in der Geschichte.
  Arme in Ellbogen + Schulter zusammen hoechstens ~90 Grad, sonst liegt der Arm vor dem Gesicht.
- **Kamera:** Figur beim Reden H 6,4-7,5, Gesicht 4,6-5, mindestens zwei Drittel der Einstellungen zeigen den Koerper ab Tisch
  oder ganz. Faehrt die Kamera mit, `lin=True` (sonst ueberholt sie den Laeufer), Laeufer mittig halten.
- **TextScaled endet bei 100 px:** Schilder mit 80 Pixeln je Stud lassen, hoehere Werte machen grosse Schrift winzig.
- **Wasserzeichen (User 21.12.):** "StoryBlox" klein in der Welt selbst, genau EINE Stelle je Video, passend zum Ort (hier Kreide in
  der Tafelecke, `nm` in set_classroom.luau). Nie als Einblendung, nie auf mehreren Dingen, nicht auf der Uhr.
- **Untertitel (User 21.12.):** Rand und Schatten satt schwarz wie bei Gneef (STYLE in storycut.py).
- **Eigene Stimmen des Users:** "Lady" fuer ein paar Frauen, "Bully" fuer freche Jungs - in `cast` als `own:Lady` / `own:Bully` nach
  vorn stellen. Weitere kommen. Hauptfigur bleibt immer "Martin 2.0".

### Rueckmeldung zu glued-chair, Fassung 1 (User 21.12.2026, 23:10 und 23:26) - gilt ab jetzt immer
"besser, auf jeden Fall gut", aber: mehr wie His Story (in Roblox), mehr Feinschliff, und man ist noch nicht "richtig drinne" - man will
nicht unbedingt wissen, was als Naechstes passiert.
- **Hook = offene Fragen, nicht nur Handlung.** Vor "Make the voice" je Zeile aufschreiben: Welche Frage ist gerade offen? Nach jeder
  Antwort muss sofort die naechste offen sein; nie laenger als ~8 s ohne offene Frage. Was auf dem Spiel steht, muss vor Sekunde 10
  gesagt UND gezeigt sein (hier erst bei 17 s: zu spaet). Wer es war, nicht sofort verraten: erst Hand/Rueckseite zeigen.
- **Erstes Bild = das Seltsame selbst, in Bewegung** (Held huepft mit dem Stuhl am Hintern), nicht die ruhige Totale vorher.
- **Eine Bedrohung laeuft sichtbar mit** und kommt immer wieder kurz ins Bild (Stoppuhr 30 -> 20 -> 10 -> 3 -> 2, die Naht, der Akku ...).
  Die Musik steigt mit (Halbton hoeher, schneller) und setzt kurz vor jeder Entscheidung fast aus ("stop" in audio_school.py).
- **Der Zuschauer weiss mehr als der Gegner** (Leim quillt unter Chase hervor, waehrend er pfeift; danach erst die Kappe).
- **Aufloesungen suchen statt zeigen:** Schwenk ueber die Klasse, der beim Schuldigen landet, statt Schnitt auf ihn.
- **Nach dem Hoehepunkt hoechstens ~15 s** bis zum letzten Satz (hier 29 s: zu lang, naechstes Mal kuerzer schreiben).
- **Logik je Einstellung pruefen: wer traegt/hat was?** Es gibt nur EINEN Anzug -> am Ende traegt ihn nur Papa, der Held seine eigenen
  Sachen (Vorlage `MeCasual`). Gegenstaende, Kleidung, Uhrzeiten, wer sitzt wo - einmal ganz durchgehen, bevor aufgenommen wird.
- **Nichts geht durch Waende, Tische, andere Figuren:** vor jeder Aufnahme `require(RS.ClipCheck)(0, dauer, 0.4, 0.2)` im Client
  (roblox/clipcheck.luau). Gaenge mindestens 3,8 breit. Ein Stuhl passt nicht durch die Tuer -> er verkeilt sich davor.
- **Wie His Story spielt:** Figuren schauen einander an, nicht in die Kamera; Zweier-Einstellungen; beim Reden alle 1-2 s eine neue
  Geste (zeigen, Haende auf, abwinken) und klare Gesichter; Haende fassen Dinge wirklich an; Kamera immer leicht in Bewegung (`drift`).
- **Hand nie vor dem Gesicht:** die redende Hand auf die kameraferne Seite, sonst Kamera auf die andere Seite stellen.
- **Bewegungen am Requisit:** Schrift auf Schildern erscheint erst ein Bild nach dem Einblenden - neues Teil 0,12 s vorher hinter dem
  alten halten (`tick()` in timeline.py). Hemdaermel/Haende: `look()`-Kopien in der Kit, sonst faerbt Roblox ganze Arme ein.
- `Kit.play` bricht aeltere Laeufe selbst ab (`Kit.gen`); vorher haben schnelle Standbilder die Kamera wegfahren lassen.
