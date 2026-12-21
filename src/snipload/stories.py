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
import http.client
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from .i18n import _, lang
from .util import IS_WIN, NO_WINDOW, clean_env

API = "https://api.elevenlabs.io"
# Dialog: mehrere Stimmen in einem Rutsch. Eleven v4 (seit 28.09.2026) ist ElevenLabs' bestes Modell: geklonte Stimmen
# klingen echter, und ein Klon aus deutscher Aufnahme spricht fluessiges Englisch ohne deutschen Akzent. Geht v4 nicht
# (Konto, Modell), Eleven v3.
MODELS_DIALOG = ("eleven_v4", "eleven_v3")
MODEL_DIALOG = MODELS_DIALOG[0]
MODEL_TTS = "eleven_multilingual_v2"    # Ersatz: Zeile fuer Zeile
LANG = "en"                             # die Stories sind englisch (bei v4 wichtig: sonst raet es die Sprache)
DIALOG_MAX = 1000                       # Zeichen je Dialog-Anfrage (ElevenLabs erlaubt 2000; kleiner = schneller da)
LINE_GAP = 0.18                         # Pause zwischen zwei Zeilen beim Ersatzweg (Sekunden)

MAIN = "narrator"                       # die Hauptfigur: in jeder Story der Nutzer selbst (seine Stimme, sein Roblox-Look)

# Bekannte Figuren-Arten: Anzeigename und wer das ist (uebersetzt). Die Hauptfigur erzaehlt und spricht ihre eigenen
# Saetze - mit der eigenen (bei ElevenLabs geklonten) Stimme des Nutzers.
ROLES = {
    MAIN: ("Main character", "Tells the story and speaks the kid's own lines. Best with your own voice."),
    "dad": ("Dad", "The kid's dad"),
    "mom": ("Mom", "The kid's mom"),
    "sister": ("Little sister", "A little girl, about 7"),
    "brother": ("Little brother", "A little boy, about 7"),
    "friend": ("Best friend", "The kid's best friend"),
    "teacher": ("Teacher", "A teacher at school"),
    "grandma": ("Grandma", "The kid's grandma"),
    "other": ("Someone else", "Anyone else in the story"),
}

# Stimmen, aus denen ich je Story fuer jede Figur die passende aussuche (es gibt keine festen Stimmen je Rolle - jede
# Story hat ihre eigenen Figuren, siehe "cast" in STORIES). voice_id -> (Name in der Bibliothek, inf, wie sie klingt)
# inf = Infinity-Stimme (ElevenLabs selbst, bleibt fuer immer). Die anderen stammen aus der Bibliothek und koennen von
# ihrem Besitzer zurueckgezogen werden - darum hat jede Figur Ersatzstimmen. Kinderstimmen oder kindlich klingende
# Stimmen gibt es bei ElevenLabs nicht (Regel der Bibliothek): kleine Geschwister sprechen helle, junge Stimmen.
VOICES = {
    # jung, hell, energisch (Hauptfigur ohne eigenen Klon, Freunde, Geschwister)
    "9XfYMbJVZqPHaQtYnTAO": ("Cody - Energetic and Upbeat Educator", False, "young man, bright, made for kids' content"),
    "TtRFBnwQdH1k01vR0hMz": ("Arthur - Energetic American Male Narrator", False, "young man, energetic narrator"),
    "yl2ZDV1MzN4HbQJbMihG": ("Alex - Upbeat, Energetic and Clear", False, "young man, upbeat"),
    "x8xv0H8Ako6Iw3cKXLoC": ("Haven Sands", False, "young man, storyteller"),
    "hxPRa8HUuKYsm1kiWDEi": ("Jake - Informative and Energetic", False, "young man, energetic"),
    "UGTtbzgh3HObxRjWaSpr": ("Brian - Energetic, Lively, Storytelling", False, "man, lively storyteller"),
    "DusUNVZxLmrLjz9sJF1w": ("The Enthusiastic Nerd", False, "young man, high, fast, giggly"),
    "7QN34D2r3hCNwbOYIeK0": ("Warren - Effortless and Cool", True, "young man, cool, relaxed"),
    "AaOhDHYJ1XLZk74lXhdE": ("Caleb - Trusted Guide", True, "man, calm guide"),
    # Maedchen/junge Frauen (Schwester, Freundin)
    "pPdl9cQBQq4p6mRkZy2Z": ("Emma - Adorable and Upbeat", False, "young woman, adorable, cartoon-like"),
    "dOfsIKyQVSTh6mnol7Yv": ("The Bubbly Optimist", False, "young woman, bright, playful"),
    "g7LVvkPWALzPxOQbF6OE": ("Jade - Upbeat and Natural", True, "young woman, upbeat"),
    "dvbL7qkNGZY1IqPGZAjM": ("Elowen - Upbeat Modern Narrator", True, "young woman, modern"),
    # Vaeter
    "tb9W2lO0OGBhOGgSG7EC": ("The Supportive Dad", False, "dad around 40, warm, patient, sighs, gentle humor"),
    "rMR2aFus0sn0UHn8eNS0": ("The Wise Protector Dad", False, "dad, calm, deep, firm but loving"),
    "hHdmXfQoc4ppRc1I7A3R": ("The Fun Weekend Dad", False, "young dad, playful, laughs a lot"),
    "PRzueyEBKBxBUcNtLtKj": ("The Multitasking Parent", False, "dad early 30s, quick, animated"),
    "fLvd5pHVZ06ZusMsu7TK": ("The Executive Father", False, "father late 40s, polished baritone"),
    "XkkF7TkvFkoWRi38zCO3": ("The Country Philosopher Dad", False, "older dad, Southern drawl, dry humor"),
    "l7kNoIfnJKPg7779LI2t": ("Eddie - Natural and Helpful", True, "man, natural, friendly"),
    "gOupLcAkjEnguROwi4oS": ("Darian - Warm Grounded Storyteller", True, "man, warm, grounded"),
    "8dEUmyPMdDdK91vboYih": ("Sawyer - Midnight Storyteller", True, "man, deep storyteller"),
    # Muetter
    "dRRLDzRFSmezEXHCe9CL": ("The Multitasking Mom", False, "mom late 30s, bright, quick, a bit tired"),
    "Qhy2bSYK542yAXdN9GOb": ("The Brooklyn Tough Love", False, "mom mid 40s, no-nonsense, Brooklyn accent"),
    "OQrrlJzzrWm1BHlZomP5": ("The Gentle Nurturer", False, "mom early 40s, soft, calm"),
    "k9S3oyJWPfTzcaxJDScE": ("The Devoted Mother", False, "mom early 40s, loving, a bit tired"),
    "XwfbHxoXQn8wQj8uMZU1": ("The Sophisticated Matriarch", False, "mother early 50s, British, dry wit"),
    "QtY3JBOUKEB5xzrRfOKc": ("Maisie - Friendly Casual Neighbor", True, "woman, friendly neighbor"),
    "OZ0L6eISlOejga3XjDFt": ("Talia - Warm Soft Guide", True, "woman, warm, soft"),
    # Grosseltern
    "H01UiGUynYadmEigD1zR": ("The Doting Grandmother", False, "grandma in her 70s, sweet, slightly trembling"),
    "22N9cF8z0o7y23njdyaY": ("Florence - Atmospheric Storyteller", True, "older woman, storyteller"),
    "vq19LR3VwLYdThwghfnq": ("The Wise Patriarch", False, "grandpa around 60, deep, Southern, gentle humor"),
    # Lehrer, Fremde, Boesewichte
    "fnYMz3F5gMEDGMWcH1ex": ("Finley - Articulate Anchor", True, "man, articulate, teacher-like"),
    "BFd5oBc2DDna33pSi4Gf": ("Alicia - Polished Global Anchor", True, "woman, polished, teacher-like"),
    "FrS6cKLB1wg4WYgPa9GW": ("Wyatt - Seasoned Mentor", True, "older man, mentor"),
    "6WwXjDDEMyNmFG95zycZ": ("Eldrin - Crisp British Baritone", True, "man, British baritone"),
    "IRHApOXLvnW57QJPQH2P": ("Adam - Brooding, Dark, Tough American", False, "man, tough, dark"),
    "2gPFXx8pN3Avh27Dw5Ma": ("Oxley - Evil Character", False, "man, ominous villain"),
    "flHkNRp1BlvT73UL6gyz": ("Jessica Anne Bogart - Character and Animation", False, "woman, calm villain"),
}
# Wem eine Bibliotheksstimme gehoert (fuer /v1/voices/add/{owner}/{voice_id}). Die "The ..."-Stimmen sind von
# ElevenLabs selbst und haben alle denselben Besitzer (steht in den "Open in App"-Links ihrer Bibliotheksseiten:
# elevenlabs.io/app/voice-lab/share/<owner>/<voice_id>). Fuer alle anderen wird der Besitzer gesucht.
EL_OWNER = "779d91788b0d9e364d32e0a0e4273ec722b92887fa710d82f50b2d034a9fb97b"
OWNERS = {vid: EL_OWNER for vid, (name, _inf, _d) in VOICES.items() if name.startswith("The ")}

# Hauptfigur, solange es keinen eigenen Klon gibt: jung, hell, energisch - "dass die Kinder zuhoeren wollen, aber auch
# Erwachsene". Lawrence (Infinity) klang ihm "wie ein alter Opa mit Halsschmerzen", Arthur nicht kindgerecht genug
MAIN_PICKS = ["9XfYMbJVZqPHaQtYnTAO", "TtRFBnwQdH1k01vR0hMz", "yl2ZDV1MzN4HbQJbMihG", "x8xv0H8Ako6Iw3cKXLoC",
              "hxPRa8HUuKYsm1kiWDEi", "UGTtbzgh3HObxRjWaSpr", "7QN34D2r3hCNwbOYIeK0", "AaOhDHYJ1XLZk74lXhdE"]
TEMPOS = (1.0, 1.05, 1.1, 1.15, 1.2, 1.25)
TEMPO_DEFAULT = "auto"                  # so schnell, dass es wie bei den grossen Story-Kanaelen klingt
TARGET_WPS = 3.75                       # Woerter je Sekunde im fertigen Ton (Vorbilder 3,95 - aber nicht ueber TEMPO_MAX)
# Sprechpausen: gekuerzt wird NUR echte Stille im Ton (gemessen, nicht nach den Wortzeiten von ElevenLabs - deren
# Wort-ENDEN liegen bis zu 0,4 s daneben, die Anfaenge stimmen). So viel Pause bleibt im fertigen Ton stehen:
KEEP_SENTENCE = 0.30                    # nach einem Satz oder vor dem naechsten Sprecher
KEEP_COMMA = 0.22                       # nach Komma, Semikolon, Doppelpunkt
KEEP_WORD = 0.18                        # mitten im Satz
CUT_MIN = 0.06                          # kleinere Schnitte lohnen nicht
SIL_DB = -38.0                          # darunter ist es Stille
SIL_MIN = 0.12                          # ... wenn sie mindestens so lange dauert
TEMPO_MAX = 1.15                        # schneller klingt es gehetzt ("der rappt") - Rueckmeldung vom 19.12.2026

# --------------------------------------------------------------------------------------------- Stories
# Zeilen: (Rolle, Text). [whispers] usw. sind Regieanweisungen fuer die Stimme (eleven_v3), sie stehen nicht im Bild.
# Einstellungen: was die Kamera in Roblox zeigt, ab welcher Zeile (Kuerzel siehe roblox_shots.lua).
STORIES = [
    {
        # 22.12.2026, geschrieben nach der Rueckmeldung "man ist nicht richtig drinne": je Zeile ist eine Frage offen (siehe "regie").
        # Ein Ort, Echtzeit, Schulglocke in vier Minuten. Der Gegner glaubt eine Regel, die es nicht gibt ("the morning dance").
        "id": "fake-substitute",
        "title": "My substitute teacher wasn't a teacher \U0001f440",
        "set": "classroom",
        "about": {
            "de": "Dein Vertretungslehrer schließt euch ein, und auf seinem Namensschild steht Linda. Draußen steht die Polizei, und in "
                  "seiner Tasche steckt das Geld für eure Klassenfahrt. Du hast vier Minuten bis zur Klingel und erfindest einen "
                  "„Morgentanz“, den jeder echte Lehrer kennen müsste.",
            "en": "Your substitute teacher locks everybody in, and his name tag says Linda. The police are outside, and the money for "
                  "your class trip is in his bag. You have four minutes until the bell, so you invent a \"morning dance\" every real "
                  "teacher would know."},
        "music": [(0, "school")],
        "sfx": [],
        "cast": {
            "sub": ("The substitute", "man around 35, fake teacher - nervous, in over his head, gets more and more humiliated",
                    ["UGTtbzgh3HObxRjWaSpr", "DusUNVZxLmrLjz9sJF1w", "7QN34D2r3hCNwbOYIeK0"]),
            "zoe": ("Zoe", "classmate, about 14 - quick, innocent face, plays along perfectly",
                    ["own:Lady", "dOfsIKyQVSTh6mnol7Yv", "pPdl9cQBQq4p6mRkZy2Z", "g7LVvkPWALzPxOQbF6OE"]),
            "officer": ("Officer", "police officer, dry humor",
                        ["FrS6cKLB1wg4WYgPa9GW", "fnYMz3F5gMEDGMWcH1ex", "8dEUmyPMdDdK91vboYih"]),
        },
        "lines": [
            # Hook (wie die Top-Videos vom Vorbild): verbotene Sache + fehlender Grund, 13 Woerter, dann sofort die Antwort + groessere Frage
            ("narrator", "Our substitute teacher locked us in and said nobody looks out the window."),
            ("narrator", "So I looked. There were three police cars in front of our school, and an officer was holding up a photo. It "
                         "was him."),
            ("sub", "[nervous] Eyes on your papers, kids! Or you all get an F!"),
            ("narrator", "Then I saw his name tag. It said Linda. And sticking out of his bag was the jar with our trip money."),
            ("narrator", "My heart stopped, because there were two thousand dollars in that jar, and we'd washed cars for a whole year "
                         "to see the ocean."),
            ("zoe", "[whispers] That's not a teacher."),
            ("narrator", "And if I screamed, he'd grab it and run, but if I did nothing, he'd walk right out with it when the bell "
                         "rang. And the bell was four minutes away."),
            ("sub", "[suspicious] Hey. Sunglasses. What are you looking at?"),
            # die Idee
            ("narrator", "[casual] Nothing, sir. I was just wondering why you didn't do the morning dance."),
            ("sub", "[confused] The... what?"),
            ("narrator", "There is no morning dance. I made that up. But a real teacher would know that, and he had no idea."),
            ("zoe", "[innocent] Our teacher does it every day. On the desk. By the window."),
            ("narrator", "The whole class nodded, and I have never been so proud of twenty-four people in my life."),
            ("narrator", "So this grown man climbed onto the desk and started to dance, and we clapped along, louder and louder, "
                         "because behind him was the biggest window in the whole school."),
            ("narrator", "But the police were looking the other way. Two minutes."),
            ("zoe", "[cheerful] And now the chicken part, sir!"),
            ("sub", "[defeated] The chicken part?"),
            ("narrator", "He flapped his arms, he clucked, he shook his butt right against the glass, and that's when one officer "
                         "slowly turned around."),
            ("narrator", "He looked at the photo. He looked at the chicken. He looked at the photo again."),
            # Hoehepunkt
            ("narrator", "Then the bell rang. The man grabbed the bag and ran for the door, but it was locked, and he couldn't find "
                         "the key."),
            ("zoe", "[innocent] Are you looking for this? You dropped it during the chicken part."),
            ("narrator", "So I opened the door for him, nice and polite, and he ran straight into six police officers."),
            ("officer", "[dry] Nice moves, Linda."),
            ("narrator", "We got our jar back, and two weeks later, I put my feet in the ocean for the very first time."),
            ("narrator", "But our real teacher has a problem now. Because every single morning, the whole class is waiting for the "
                         "dance."),
        ],
        "regie": [
            "HOOK 0-3,4 s: 1. Bild Schluessel dreht sich im Schloss (gross), 2. er dreht sich um, schwitzt, 3. Klasse erstarrt, 4. sein Finger zeigt zum Fenster, Blaulicht flackert auf seinem Gesicht. Frage: Was ist da draussen?",
            "1 (bis 9,5 s): Held schiebt sich zum Fenster, Schwenk raus auf 3 Streifenwagen, Foto gross, Schwenk zurueck auf dasselbe Gesicht. An der Tafel steht 2 + 2 = 5 (nur Bild, nicht erwaehnen).",
            "3-4: Namensschild LINDA ganz nah, das Glas mit dem Geld in der Tasche gross, Klasse beim Autowaschen (1 Bild).",
            "6-7: Wie kommen sie da raus? Wanduhr laeuft mit (4 -> 2 -> Klingel), Musik steigt. Er kommt auf den Helden zu.",
            "8-13: Glaubt er es? Klasse schaut sich an, dann nicken alle GLEICHZEITIG. Der Zuschauer sieht das Fenster vor dem Gegner.",
            "14-18: Dreht sich der Polizist um? Zweier-Einstellung durch die Scheibe: vorn der tanzende Mann, hinten der Ruecken des Polizisten.",
            "17: der Schluessel faellt beim Huhn aus der Tasche (kurz zeigen, nicht erklaeren), Zoes Fuss zieht ihn zu sich.",
            "19-22: Stillstand der Musik beim Schluessel, dann Tuer auf. 24: echte Lehrerin in der Tuer, 24 erwartungsvolle Gesichter.",
        ],
        "shots": [],
    },
    {
        # 22.12.2026: Familie (staerkstes Feld) + Geheimnis, das der Held kennt und nicht sagen darf. Spitzname "Cookie" gehoerte Opa -
        # der Gegner benutzt ihn, bis Oma aufhoert zu laecheln. Set "backyard" gibt es schon.
        "id": "grandma-truck",
        "title": "My grandma bet her truck in an arm wrestling match \U0001f4aa",
        "set": "backyard",
        "about": {
            "de": "Beim Grillfest setzt sich deine 78-jährige Oma an den Tisch und fordert Onkel Rick zum Armdrücken heraus. Verliert "
                  "sie, verkauft er Opas alten roten Truck. Rick hat noch nie verloren, aber du hast etwas gesehen, das sonst keiner "
                  "weiß, und Oma legt den Finger auf die Lippen.",
            "en": "At the family barbecue, your seventy-eight-year-old grandma challenges Uncle Rick to arm wrestling. If she loses, he "
                  "sells Grandpa's old red truck. Rick has never lost, but you saw something nobody else did, and Grandma puts a "
                  "finger on her lips."},
        "music": [(0, "sneaky")],
        "sfx": [],
        "cast": {
            "uncle": ("Uncle Rick", "man in his 40s, huge arms, loud, never lost - laughs at everyone",
                      ["PRzueyEBKBxBUcNtLtKj", "XkkF7TkvFkoWRi38zCO3", "l7kNoIfnJKPg7779LI2t"]),
            "grandma": ("Grandma", "78, sweet, tiny, calm - and suddenly ice cold",
                        ["H01UiGUynYadmEigD1zR", "22N9cF8z0o7y23njdyaY", "OZ0L6eISlOejga3XjDFt"]),
            "dad": ("Dad", "her son, around 40, worried",
                    ["tb9W2lO0OGBhOGgSG7EC", "gOupLcAkjEnguROwi4oS", "rMR2aFus0sn0UHn8eNS0"]),
        },
        "lines": [
            # Hook: das Unmoegliche in einem Satz (winzig gegen riesig, um den Truck), dann ein Geheimnis, das nur der Held kennt
            ("narrator", "My tiny grandma bet Grandpa's truck that she could beat my giant uncle at arm wrestling."),
            ("narrator", "Everybody begged her to stop, except me, because I was the only one who knew her secret."),
            ("uncle", "[laughs] You? Against me? I'll try not to break you, Cookie."),
            ("narrator", "Uncle Rick had never lost, not once, and if he won, he'd sell that truck for parts on Monday. It was the last "
                         "thing Grandpa ever gave her. She still sat in it every Sunday, just to turn on the radio."),
            ("dad", "[worried] Mom, please. You don't have to do this."),
            ("grandma", "[calm] Hush, honey. Somebody hold my pie."),
            ("narrator", "Then she looked right at me and put one finger on her lips, so I didn't say a word."),
            ("uncle", "[smug] Best of three. Winner keeps the truck. And no crying, Cookie."),
            ("narrator", "Their hands locked, my dad counted to three, and bang. Her hand hit the table so hard the ketchup fell over."),
            ("uncle", "[laughs] That's one! Should I use my left?"),
            ("narrator", "My stomach dropped, because one more and the truck was gone, and he was already spinning the keys around his "
                         "finger."),
            ("narrator", "But Grandma just wiped her hands on her apron and smiled. She had let him win."),
            ("grandma", "[sweet] Oh my, you are strong, Ricky. Let's make it interesting. If I win, you wash my dishes for a year."),
            ("uncle", "[laughs] Make it two!"),
            # die Aufloesung des Geheimnisses
            ("narrator", "Okay, now I can tell you the secret. Ten minutes earlier, Uncle Rick couldn't open the pickle jar. He tried it with a towel, he "
                         "tried it with his teeth, and then he said the jar was broken."),
            ("narrator", "And when he walked away, Grandma opened it with two fingers, because she'd been kneading bread for our whole "
                         "town, every single morning, for fifty-one years."),
            ("narrator", "So their hands locked again, and Uncle Rick pushed, and nothing moved. His face turned red, then purple, and "
                         "Grandma looked at her watch."),
            ("grandma", "[bored] Did we start yet?"),
            ("narrator", "Bang. His hat landed in the potato salad. One to one."),
            ("narrator", "Last round. He grabbed the table with his other hand, which is cheating, and her arm went down, and down, "
                         "until it was one inch above the wood."),
            ("uncle", "[straining] Say goodbye to the truck, Cookie!"),
            ("narrator", "And Grandma stopped smiling."),
            # Hoehepunkt
            ("grandma", "[cold] Only my husband calls me Cookie."),
            ("narrator", "She slammed him so hard that he flew off the bench, rolled down the whole yard, and landed in the kiddie pool."),
            ("narrator", "Everybody went crazy, and Grandma picked up the keys, her pie, and the pickles."),
            ("narrator", "That night, Uncle Rick washed forty-one plates. And I sat in the truck next to Grandma, and when she turned on "
                         "the radio, it was playing their song."),
        ],
        "regie": [
            "HOOK 0-4 s: 1. Bild Omas duenner Ellbogen knallt auf den Tisch, 2. Schluessel vom Truck fliegt daneben, 3. der rote Truck, 4. Ricks Riesenarm daneben - Groessenwitz. Frage: Ist sie verrueckt?",
            "1 (bis 8,5 s): alle reden auf sie ein, nur der Held steht still und grinst. Frage bis Zeile 14: Welches Geheimnis?",
            "3: Oma allein im Truck, Radio leuchtet. 6: Finger auf den Lippen gross, das Gurkenglas steht dabei unscharf im Hintergrund.",
            "8-11: Rueckschlag, dann ihr Laecheln. Strichliste auf einer Serviette laeuft mit (Rick I - Oma).",
            "16-18: Zweier-Einstellung, die Haende stehen still, nur Rick zittert. 19-20: ihre Hand sinkt, Kamera auf den Zentimeter Luft, Musik fast aus.",
            "21-23: Laecheln weg (nah), dann der Schlag in der weiten Einstellung mit dem ganzen Flug bis ins Planschbecken.",
            "24-25: ruhig enden: Truck bei Sonnenuntergang, Radio.",
        ],
        "shots": [],
    },
    {
        # 22.12.2026: Ungerechtigkeit + kleine Schwester. Regel des Bademeisters kommt zurueck ("No wristband, no pool").
        # Gepflanzt: Sonnencreme + 50 Armbaender. Neues Set noetig (Freibad mit Rutsche).
        "id": "vip-pool",
        "title": "My sister paid for my birthday with her teeth \U0001f9b7",
        "set": "pool",
        "about": {
            "de": "Deine kleine Schwester hat deine ganze Geburtstagsparty im Schwimmbad von ihrem Zahnfee-Geld bezahlt. Dann kauft der "
                  "reiche Preston alle fünfzig Armbänder, und ihr müsst aus dem Wasser. Du hast zehn Minuten, eine "
                  "Riesenrutsche und eine Flasche Sonnencreme.",
            "en": "Your little sister paid for your whole pool party with her tooth fairy money. Then rich kid Preston buys all fifty "
                  "wristbands and everybody has to get out. You have ten minutes, a giant slide and a bottle "
                  "of sunscreen."},
        "music": [(0, "sneaky")],
        "sfx": [],
        "cast": {
            "rich": ("Preston", "rich kid, about 14 - spoiled, loud, secretly scared of heights",
                     ["own:Bully", "7QN34D2r3hCNwbOYIeK0", "yl2ZDV1MzN4HbQJbMihG"]),
            "lifeguard": ("Lifeguard", "bored lifeguard who only knows one rule, soft heart at the end",
                          ["8dEUmyPMdDdK91vboYih", "FrS6cKLB1wg4WYgPa9GW", "AaOhDHYJ1XLZk74lXhdE"]),
            "sister": ("Mia", "the hero's little sister, 6 - tiny voice, very brave",
                       ["pPdl9cQBQq4p6mRkZy2Z", "dOfsIKyQVSTh6mnol7Yv", "g7LVvkPWALzPxOQbF6OE"]),
        },
        "lines": [
            # Hook: ein Satz, den man nicht glaubt (elf Woerter), dann die Ungerechtigkeit
            ("narrator", "My little sister paid for my birthday party with her teeth."),
            ("narrator", "Every single dollar from the tooth fairy, for one day at the pool. And then a rich kid walked in and bought "
                         "all the wristbands."),
            ("narrator", "The lifeguard grabbed my arm and cut mine right off."),
            ("lifeguard", "[bored] No wristband, no pool. No exceptions."),
            ("rich", "[smug] All fifty of them. Bye-bye, Birthday Boy."),
            ("narrator", "Preston pulled every single one onto his own arms, all the way up to his shoulders, and my friends had to get "
                         "out of the water."),
            ("narrator", "And that wasn't even the worst part, because the pool closed in ten minutes, and Mia was standing there "
                         "with her empty piggy bank."),
            ("sister", "[sad] Did I buy the wrong birthday?"),
            ("narrator", "I ran to the lifeguard and told him it wasn't fair, but he just tapped the sign."),
            ("lifeguard", "[bored] No wristband, no pool. Nine minutes."),
            ("narrator", "Preston lay down on a giant golden duck, all alone in the whole pool, and rubbed sunscreen on his arms until "
                         "he was shining like a glazed donut."),
            ("rich", "[laughs] Hey, Birthday Boy! How's the concrete?"),
            ("narrator", "My friends were already folding their towels, and Mia was trying really hard not to cry. Then I looked at his "
                         "arms again. And I looked up at the slide."),
            # die Idee
            ("narrator", "[casual] It's okay, Mia. He'd never go down the Cannonball anyway."),
            ("rich", "[offended] Excuse me?"),
            ("narrator", "The Cannonball was the tallest slide in the park, so steep that grown men climbed back down the ladder. And "
                         "now everybody was looking at Preston."),
            ("rich", "[nervous] I'm not scared. I'm... I'm VIP."),
            ("narrator", "So he climbed up with his knees shaking, and I was counting, because we had two minutes left. He looked down. "
                         "He turned around. And he grabbed the ladder."),
            ("sister", "[sweet] Hi, Preston!"),
            ("narrator", "Mia waved at him. And Preston let go of the ladder to wave back."),
            # Hoehepunkt
            ("narrator", "He shot down that tube screaming, and for one second, nothing came out. Then came Preston. And behind him, one "
                         "by one, came the wristbands."),
            ("narrator", "All fifty had slipped right off his greasy arms, and they floated across the water like little golden boats, "
                         "straight to my friends."),
            ("rich", "[shouts] Hey! Those are mine!"),
            ("narrator", "But the lifeguard blew his whistle and looked at Preston's empty arms."),
            ("lifeguard", "[deadpan] No wristband, no pool. No exceptions."),
            ("rich", "[small] Can I borrow one?"),
            ("narrator", "[smug] Sorry, Preston. It's VIP only."),
            ("narrator", "And then the lifeguard climbed up to the big clock, and turned it back one whole hour."),
        ],
        "regie": [
            "HOOK 0-3 s: 1. Bild Mias Riesen-Zahnluecke (Laecheln, nah), 2. sie kippt das Sparschwein aus, Muenzen und ein Zahn kullern auf den Kassentresen, 3. Held kriegt sein Armband. Frage: Mit ihren ZAEHNEN?",
            "1-2 (bis 11 s): goldene Karte knallt auf den Tresen, Stapel Armbaender verschwindet, Schere schnappt am Arm des Helden zu (gross).",
            "5-7: Mia mit leerem Sparschwein, alle steigen nass aus dem Wasser. Grosse Freibad-Uhr laeuft mit (10 -> 9 -> 2).",
            "10-12: Sonnencreme und die 50 Baender GROSS zeigen, danach Blick hoch zur Rutsche: der Zuschauer soll selbst drauf kommen.",
            "15-17: Kamera von oben die Rutsche runter (Hoehe!), Zittern, Musik steigt.",
            "19: Winken in Zeitlupe, eine Hand laesst los. 20: eine Sekunde Stille auf das leere Rutschenende.",
            "21: Baender treiben, Haende greifen zu, alle springen gleichzeitig rein.",
            "27: Bademeister dreht die Uhr zurueck, Mia jubelt.",
        ],
        "shots": [],
    },
    {
        # Wunsch 21.12.2026: "bitte eine neue Story". Nach dem Bauplan: Schule + Familie (Papas einziger Anzug), EINE Szene im
        # Klassenzimmer in Echtzeit mit ablaufender Uhr, Klasse als Zeugen, Lehrer hoert nicht zu. Zwei "because if".
        # Gepflanzt: "In my class, everybody stands" (Regel des Lehrers) und "Fancy Pants" (Spitzname vom Gegner) -
        # beides kommt zurueck. Die IDEE ist ein Bluff: "der Kleber faerbt die Finger gruen" - nur der Schuldige schaut auf
        # seine Haende. Der Gegner klebt sich selbst fest und bleibt mit dem Stuhl am Hintern im Tuerrahmen stecken.
        # Der weisse Anzug der Hauptfigur (sein eigener Avatar) ist hier Teil der Geschichte.
        "id": "glued-chair",
        "title": "My bully superglued me to my chair \U0001fa91",
        "set": "classroom",
        "about": {"de": "Chase klebt dich vor dem Referat an deinem Stuhl fest, und du trägst Dads einzigen Anzug. Mit einem Bluff bringst du ihn dazu, sich selbst zu verraten.",
                  "en": "Chase superglues you to your chair right before your presentation, and you're wearing Dad's only suit. One bluff makes him give himself away."},
        "music": [(0, "school")],
        "sfx": [   # nur echte Geraeusche dessen, was passiert - nichts doppeln, was eine Stimme schon macht
                (0, 17, "squish", -12), (6, 6, "tick", -14), (7, 3, "classlaugh", -14), (7, 19, "stitch", -8), (9, 0, "tick", -13), (12, 4, "tick", -13),
                (14, 11, "tick", -11),
                (17, 15, "squish", -8), (21, 29, "doorbang", -6), (22, 8, "classlaugh", -13), (24, 12, "pat", -10),
        ],
        "cast": {
            # Chase, ~14: grinst, spielt den Engel, am Ende zappelt er im Tuerrahmen
            "bully": ("Bully", "Chase, about 14 - class clown who superglued the hero to his chair",
                      ["own:Bully", "hxPRa8HUuKYsm1kiWDEi", "x8xv0H8Ako6Iw3cKXLoC", "yl2ZDV1MzN4HbQJbMihG"]),
            # die Stimme vom Nachbarn: "kannst du immer wieder gerne benutzen" (19.12.2026)
            "teacher": ("Teacher", "Mr. Grimes - strict teacher with a stopwatch who never listens",
                        ["IRHApOXLvnW57QJPQH2P", "fnYMz3F5gMEDGMWcH1ex", "FrS6cKLB1wg4WYgPa9GW"]),
        },
        "lines": [
            ("narrator", "I was about to give my presentation when I tried to stand up and couldn't, because somebody had "
                          "superglued me to my chair."),
            ("narrator", "Behind me, Chase was biting his sleeve so he wouldn't laugh, and I knew exactly who did it."),
            # Spitzname wird gepflanzt
            ("bully", "[smug] What's wrong, Fancy Pants? Scared?"),
            # because if 1
            ("narrator", "He'd been calling me that all day, because I was wearing my dad's only suit. And my stomach "
                          "dropped, because if this suit ripped, Dad had nothing to wear to his job interview tomorrow, and "
                          "he'd been waiting a whole year for that call."),
            # Regel wird gepflanzt
            ("teacher", "[stern] We're waiting. In my class, everybody stands."),
            ("narrator", "I told Mr. Grimes I was glued to my chair, but he didn't even look up from his stopwatch."),
            ("teacher", "[annoyed] And I'm glued to my schedule. Thirty seconds, or you get a zero."),
            ("narrator", "The whole class burst out laughing, so I pushed myself up, just a little, and heard the first "
                          "stitch pop."),
            ("bully", "[laughs] Come on, Fancy Pants. Everybody stands!"),
            # because if 2
            ("narrator", "My heart was pounding, because if I stayed down, I'd fail the class, but if I stood up, half of "
                          "Dad's suit would stay on that chair."),
            ("narrator", "So I pointed at Chase and said he did it, but he just held up his empty hands and put on his "
                          "angel face."),
            ("bully", "[innocent] Me? I was just reading, sir."),
            ("teacher", "[annoyed] No proof, no excuses. Ten seconds."),
            # die Idee
            ("narrator", "That's when it hit me. I couldn't prove it, but Chase didn't know that."),
            ("narrator", "[casual] That's fine, sir. This glue turns your fingers bright green after five minutes anyway."),
            ("narrator", "It doesn't. I made that up. But the whole class looked at me, and only one kid looked at his "
                          "hands."),
            ("teacher", "[suspicious] Chase? What are you looking at?"),
            ("narrator", "Chase went pale. He jumped up, stuffed the glue into his back pocket, and dropped back into his "
                          "seat like nothing happened. But he forgot to put the cap on."),
            ("teacher", "[stern] Stand up, Chase."),
            ("bully", "[nervous] I... I can't."),
            # Regel kommt zurueck
            ("narrator", "[smug] But Chase, in this class, everybody stands."),
            ("narrator", "So he jumped up and ran for the door, but the chair came with him. It hung off his butt like a "
                          "turtle shell, and all four legs got jammed in the door frame."),
            # Gegner festgesetzt, Zeugen lachen
            ("narrator", "He hung there kicking like a beetle, and the whole class was crying with laughter, and even "
                          "Mr. Grimes had to hide behind his clipboard."),
            ("narrator", "Then Zoe got me loose with her nail polish remover, without one scratch on the suit, and I gave "
                          "my whole presentation standing up."),
            ("narrator", "On my way out I had to squeeze past Chase, so I patted him on the chair."),
            # Spitzname kommt zurueck
            ("narrator", "[smug] Nice pants, Fancy Pants."),
            ("narrator", "And Dad? He wore that suit the next day, and he got the job."),
        ],
        "shots": [
            {"line": 0, "shot": "wide_class", "do": "ESTABLISH: bright classroom, blackboard, rows of desks, hero in his white suit at a front desk, Chase right behind him, Mr. Grimes at the board. Slow push-in."},
            {"line": 0, "at": 0.4, "shot": "knee_hero", "do": "hero tries to stand up, the chair lifts with him, he drops back"},
            {"line": 0, "at": 0.75, "shot": "insert_seat", "do": "shiny glue threads between the white trousers and the wooden seat"},
            {"line": 1, "shot": "knee_bully", "do": "Chase at the desk behind bites his sleeve, shoulders shaking"},
            {"line": 1, "at": 0.65, "shot": "face_hero", "do": "hero turns his head back, eyebrows down"},
            {"line": 2, "shot": "low_bully", "do": "Chase leans forward over his desk, grinning"},
            {"line": 3, "shot": "full_hero", "do": "hero in the white suit, clean and too fancy for a classroom"},
            {"line": 3, "at": 0.35, "shot": "face_hero", "do": "slow push-in, his face drops"},
            {"line": 3, "at": 0.55, "shot": "insert_photo", "do": "thought picture: Dad in a worn T-shirt looks at a calendar, JOB INTERVIEW circled"},
            {"line": 3, "at": 0.8, "shot": "knee_hero", "do": "hero looks down at the suit, hands off the fabric"},
            {"line": 4, "shot": "low_teacher", "do": "Mr. Grimes from below, stopwatch in hand, rule on the board behind him: EVERYBODY STANDS"},
            {"line": 5, "shot": "knee_hero", "do": "hero points down at his chair, talking"},
            {"line": 5, "at": 0.55, "shot": "insert_stopwatch", "do": "the stopwatch in Mr. Grimes' hand, big and readable"},
            {"line": 6, "shot": "knee_teacher", "do": "Mr. Grimes, unmoved, clicks the stopwatch"},
            {"line": 7, "shot": "wide_class", "do": "whole class laughs"},
            {"line": 7, "at": 0.35, "shot": "full_hero", "do": "hero pushes himself up from the desk, the chair hangs on"},
            {"line": 7, "at": 0.75, "shot": "insert_seat", "do": "a seam on the white trousers opens by one stitch"},
            {"line": 8, "shot": "knee_bully", "do": "Chase waves his arms up like a conductor: stand up"},
            {"line": 9, "shot": "face_hero", "do": "push-in, sweating"},
            {"line": 9, "at": 0.35, "shot": "insert_paper", "do": "grade sheet with a big red 0 waiting"},
            {"line": 9, "at": 0.65, "shot": "insert_seat", "do": "trousers stretched between him and the seat"},
            {"line": 10, "shot": "full_hero", "do": "hero points back at Chase"},
            {"line": 10, "at": 0.5, "shot": "knee_bully", "do": "Chase shows both empty hands, sweet smile"},
            {"line": 11, "shot": "knee_bully", "do": "Chase holds a book up - upside down"},
            {"line": 12, "shot": "low_teacher", "do": "Mr. Grimes holds the stopwatch right in front of the hero"},
            {"line": 13, "shot": "face_hero", "do": "slow push-in, his worried face turns into a tiny smile"},
            {"line": 14, "shot": "knee_hero", "do": "hero leans back in his chair, totally relaxed, talks to Mr. Grimes"},
            {"line": 15, "shot": "face_hero", "do": "hero winks into the camera"},
            {"line": 15, "at": 0.35, "shot": "wide_class", "do": "every head in class is turned to the hero"},
            {"line": 15, "at": 0.7, "shot": "knee_bully", "do": "only Chase stares down at his own two hands"},
            {"line": 16, "shot": "low_teacher", "do": "Mr. Grimes slowly lowers the stopwatch and looks at Chase"},
            {"line": 17, "shot": "knee_bully", "do": "Chase goes pale"},
            {"line": 17, "at": 0.12, "shot": "full_bully", "do": "he jumps up and pushes a glue tube into his back pocket"},
            {"line": 17, "at": 0.5, "shot": "full_bully", "do": "he drops back into his seat, whistling"},
            {"line": 17, "at": 0.75, "shot": "insert_cap", "do": "the little red cap of the glue tube lies on his desk"},
            {"line": 18, "shot": "low_teacher", "do": "Mr. Grimes, arms crossed, right next to Chase"},
            {"line": 19, "shot": "knee_bully", "do": "Chase pulls, the chair does not let go"},
            {"line": 20, "shot": "knee_hero", "do": "hero turns around, arm over the backrest, smiling; the rule on the board is visible behind him"},
            {"line": 21, "shot": "full_bully", "do": "Chase runs towards the camera with the chair on his butt"},
            {"line": 21, "at": 0.45, "shot": "full_bully", "do": "from the side: the chair on his back like a turtle shell"},
            {"line": 21, "at": 0.75, "shot": "wide_door", "do": "he hits the door frame, all four chair legs jam, his feet leave the floor"},
            {"line": 22, "shot": "wide_door", "do": "Chase hangs in the door frame, legs kicking"},
            {"line": 22, "at": 0.35, "shot": "wide_class", "do": "whole class bent over laughing"},
            {"line": 22, "at": 0.7, "shot": "knee_teacher", "do": "Mr. Grimes hides behind his clipboard, shoulders shaking"},
            {"line": 23, "shot": "knee_zoe", "do": "Zoe holds a little pink bottle, kneels at the hero's chair"},
            {"line": 23, "at": 0.4, "shot": "full_hero", "do": "hero stands up, the suit is spotless"},
            {"line": 23, "at": 0.7, "shot": "wide_class", "do": "hero at the board, standing, the class listens"},
            {"line": 24, "shot": "wide_door", "do": "hero squeezes past Chase and pats the chair"},
            {"line": 25, "shot": "knee_hero", "do": "hero straightens his jacket, smirks"},
            {"line": 26, "shot": "full_dad", "do": "Dad in the white suit at the front door, thumbs up, hero next to him"},
        ],
    },
    {
        # ~112 s, 440 Woerter. Wunsch 20.12.2026 abends: "die naechste Story ... ein bisschen interessanter machen". Nach dem
        # Bauplan (docs/roblox-stories.md): Familie ist das staerkste Feld, dazu ein Geheimnis und eine Ungerechtigkeit.
        # EINE Szene (Weihnachtsessen im Wohn-/Esszimmer), Echtzeit, Einstieg "I was ... when ...", zwei "because if",
        # der Gegner (Cousin Brad) hat einen Spitznamen fuer den Helden ("Sherlock") und einen Spruch ("thieves don't get
        # presents"), die IDEE kommt bei 62 % (Onkel Joes Metalldetektor unterm Baum), der Gegner endet unter dem
        # umgekippten Baum mit dem Stern auf dem Kopf, die Familie klatscht, Spruch und Spitzname kommen zurueck.
        # Passt in die Weihnachtszeit.
        "id": "christmas-ring",
        "title": "My cousin framed me at Christmas dinner 🎄",
        "set": "christmas",
        "about": {"de": "Beim Weihnachtsessen schiebt dir Cousin Brad Omas verschwundenen Ring unter. Onkel Joes Metalldetektor findet den echten Dieb.",
                  "en": "At Christmas dinner, cousin Brad frames you for Grandma's missing ring. Uncle Joe's metal detector finds the real thief."},
        "music": [(0, "christmas")],
        "sfx": [   # nur echte Geraeusche dessen, was passiert - nichts doppeln, was eine Stimme schon macht
                (6, 17, "familygasp", -12), (14, 2, "rip", -10), (14, 6, "switch", -6), (16, 15, "beep", -14),
                (18, 2, "beep", -19), (18, 11, "beep", -16), (18, 19, "beepfast", -13), (19, 8, "slip", -13),
                (19, 16, "treehit", -8), (20, 6, "treecrash", -4), (20, 16, "tink", -10), (21, 17, "cheer", -9),
        ],
        "cast": {
            # Brad, ~15: grinsender Angeber, hat das Kaestchen untergeschoben, am Ende ganz klein
            "cousin": ("Cousin", "Brad, about 15 - smug show-off cousin who frames the hero for stealing Grandma's ring",
                       ["7QN34D2r3hCNwbOYIeK0", "yl2ZDV1MzN4HbQJbMihG", "hxPRa8HUuKYsm1kiWDEi"]),
            "grandma": ("Grandma", "Sweet grandma whose diamond ring goes missing",
                        ["H01UiGUynYadmEigD1zR", "22N9cF8z0o7y23njdyaY"]),
            # nicht die "Multitasking Mom": die fand er in cookie-trap nervig
            "mom": ("Mom", "The hero's mom - believes Brad at first",
                    ["k9S3oyJWPfTzcaxJDScE", "OQrrlJzzrWm1BHlZomP5"]),
        },
        "lines": [
            ("narrator", "I was eating Christmas dinner when Grandma screamed that her diamond ring was gone, and my "
                          "cousin Brad pointed his fork straight at me."),
            # Spruch wird gepflanzt
            ("cousin", "It was him, Grandma! I saw him by your purse. And everybody knows thieves don't get presents."),
            ("narrator", "My whole family stopped chewing and stared at me, and Mom's face went white."),
            # because if 1
            ("narrator", "My stomach dropped, because that ring was the last thing Grandpa ever gave her, and if they "
                          "believed Brad, I wasn't just losing my presents, I was losing Grandma."),
            ("narrator", "I said I never even touched her purse, but Brad was already digging through my backpack on "
                          "the couch."),
            # Spitzname wird gepflanzt
            ("cousin", "[smug] Then what's this, Sherlock?"),
            ("narrator", "He held up Grandma's little red ring box so the whole table could see it, and everybody "
                          "gasped."),
            ("mom", "[shocked] Oh, honey... how could you?"),
            ("narrator", "Mom pulled my big present out from under the tree and handed it straight to Brad, and he "
                          "winked at me over the bow."),
            ("cousin", "[smug] Merry Christmas to me."),
            # Wendung: das Kaestchen ist leer - der Ring ist noch im Raum
            ("narrator", "But when Grandma opened the box, it was empty, and that's when it hit me. Whoever put that "
                          "box in my bag still had the ring, so it had to be somewhere in this room."),
            ("narrator", "I looked at Brad, and Brad wasn't eating. He was sitting very still, with his left foot "
                          "tucked way back under his chair."),
            # because if 2
            ("narrator", "But I couldn't just say it, because if I blamed him without proof, I'd look like a liar "
                          "trying to save himself, and nobody would ever believe me again."),
            # die Idee (62 %)
            ("narrator", "That's when I saw the long box under the tree with Uncle Joe's name on it. He'd been "
                          "bragging about his new metal detector all night."),
            ("narrator", "So I ripped off the paper, flipped the switch, and started walking around the table."),
            ("grandma", "[confused] Sweetie, what on earth are you doing?"),
            ("narrator", "It stayed quiet over Mom, quiet over Uncle Joe, but the second it got to Brad, it started "
                          "screaming."),
            ("cousin", "[nervous] That's my belt buckle, genius!"),
            ("narrator", "So I moved it down past his belt and past his knees, and the closer I got to his left shoe, "
                          "the louder it beeped."),
            ("narrator", "Brad jumped up and ran, but his shoes slid on the wrapping paper, and he flew headfirst "
                          "into the Christmas tree."),
            ("narrator", "The whole tree came down on top of him, his shoe flew off, and Grandma's ring bounced across "
                          "the floor and landed right between her slippers."),
            # Gegner festgesetzt, Zeugen jubeln
            ("narrator", "Brad lay there under the branches with the star stuck on his head, and the whole family "
                          "started clapping."),
            # Spitzname kommt zurueck - jetzt als Lob
            ("grandma", "[happy] That's my little Sherlock!"),
            # Spruch kommt zurueck
            ("narrator", "I took my present back out of his arms and leaned over the tree. Thieves don't get presents, "
                          "Brad."),
            ("narrator", "Grandma gave him one anyway. A lump of coal."),
        ],
        # Kuerzel wie bei shock-tower: wide = alle ganz im Bild, full = ganze Figur, knee = ab Knie (Standard),
        # low = von unten (Gegner), insert = Gegenstand gross und von der Seite, face = langsame Fahrt aufs Gesicht (selten).
        "shots": [
            {"line": 0, "shot": "wide_table", "do": "ESTABLISH: warm living room at night, long dinner table with turkey, big Christmas tree with presents behind it, family around the table, hero and Brad opposite each other. Slow push-in."},
            {"line": 0, "at": 0.35, "shot": "knee_grandma", "do": "Grandma stands up, both hands on her cheeks, looks at her bare ring finger"},
            {"line": 0, "at": 0.62, "shot": "insert_hand", "do": "Grandma's hand, empty ring finger, big in frame"},
            {"line": 0, "at": 0.8, "shot": "low_brad", "do": "Brad from below points his fork across the table"},
            {"line": 1, "shot": "knee_brad", "do": "Brad stands, points at the hero, talks to Grandma"},
            {"line": 1, "at": 0.45, "shot": "insert_purse", "do": "Grandma's purse on the side table next to the couch"},
            {"line": 1, "at": 0.7, "shot": "knee_brad", "do": "Brad smirks, nods at the presents under the tree"},
            {"line": 2, "shot": "wide_table", "do": "everyone at the table freezes mid-bite and turns to the hero"},
            {"line": 2, "at": 0.7, "shot": "knee_mom", "do": "Mom's face goes pale"},
            {"line": 3, "shot": "face_hero", "do": "slow push-in on the hero, shocked"},
            {"line": 3, "at": 0.35, "shot": "insert_photo", "do": "framed photo of Grandma and Grandpa on the shelf"},
            {"line": 3, "at": 0.7, "shot": "knee_grandma", "do": "Grandma looks at the hero, unsure, hurt"},
            {"line": 4, "shot": "knee_hero", "do": "hero shakes his head, hands up"},
            {"line": 4, "at": 0.55, "shot": "full_brad", "do": "Brad at the couch, digging through the hero's backpack"},
            {"line": 5, "shot": "low_brad", "do": "Brad turns around with something hidden in his hand"},
            {"line": 6, "shot": "insert_box", "do": "Brad's hand holds up the little red ring box, big and readable"},
            {"line": 6, "at": 0.6, "shot": "wide_table", "do": "whole family gasps, hands on mouths"},
            {"line": 7, "shot": "knee_mom", "do": "Mom, disappointed, hand on her chest"},
            {"line": 8, "shot": "full_mom", "do": "Mom pulls the hero's big present (green paper, red bow) from under the tree"},
            {"line": 8, "at": 0.55, "shot": "full_brad", "do": "Mom hands it to Brad"},
            {"line": 8, "at": 0.85, "shot": "knee_brad", "do": "Brad winks at the hero over the bow"},
            {"line": 9, "shot": "knee_brad", "do": "Brad hugs the present, grinning"},
            {"line": 10, "shot": "insert_box", "do": "Grandma opens the ring box: empty"},
            {"line": 10, "at": 0.35, "shot": "face_hero", "do": "push-in: the hero's eyes narrow, idea"},
            {"line": 10, "at": 0.6, "shot": "insert_backpack", "do": "the open backpack on the couch"},
            {"line": 10, "at": 0.82, "shot": "wide_table", "do": "slow pan across the room"},
            {"line": 11, "shot": "knee_brad", "do": "Brad sits very still at the table, not eating"},
            {"line": 11, "at": 0.6, "shot": "insert_foot", "do": "under the table: Brad's left shoe tucked far back under his chair"},
            {"line": 12, "shot": "knee_hero", "do": "hero opens his mouth, then closes it"},
            {"line": 12, "at": 0.5, "shot": "knee_mom", "do": "Mom with arms crossed"},
            {"line": 13, "shot": "insert_tree", "do": "under the tree: a long box with a tag FOR UNCLE JOE"},
            {"line": 13, "at": 0.62, "shot": "knee_joe", "do": "Uncle Joe at the table, proud, makes a sweeping motion like a metal detector"},
            {"line": 14, "shot": "insert_tree", "do": "hero rips the paper off the long box"},
            {"line": 14, "at": 0.4, "shot": "insert_detector", "do": "his thumb flips the switch, a green light comes on"},
            {"line": 14, "at": 0.7, "shot": "full_hero", "do": "hero walks along the table with the metal detector"},
            {"line": 15, "shot": "knee_grandma", "do": "Grandma, confused"},
            {"line": 16, "shot": "full_hero", "do": "detector over Mom: light stays green"},
            {"line": 16, "at": 0.35, "shot": "full_hero", "do": "detector over Uncle Joe: green"},
            {"line": 16, "at": 0.75, "shot": "insert_detector", "do": "detector over Brad: light turns red and flashes"},
            {"line": 17, "shot": "low_brad", "do": "Brad sweats, points at his belt buckle"},
            {"line": 18, "shot": "full_brad", "do": "detector moves down past belt and knees"},
            {"line": 18, "at": 0.75, "shot": "insert_foot", "do": "detector right over Brad's left shoe, red light blinking fast"},
            {"line": 19, "shot": "full_brad", "do": "Brad jumps up and runs"},
            {"line": 19, "at": 0.4, "shot": "insert_floor", "do": "his shoes slide on wrapping paper"},
            {"line": 19, "at": 0.7, "shot": "wide_tree", "do": "Brad flies headfirst into the Christmas tree"},
            {"line": 20, "shot": "wide_tree", "do": "the tree falls on top of him, ornaments bounce"},
            {"line": 20, "at": 0.4, "shot": "insert_shoe", "do": "his shoe flies through the air"},
            {"line": 20, "at": 0.62, "shot": "insert_floor", "do": "the diamond ring bounces across the wooden floor"},
            {"line": 20, "at": 0.85, "shot": "insert_slippers", "do": "the ring stops between Grandma's fuzzy slippers"},
            {"line": 21, "shot": "full_brad", "do": "Brad under the branches, the tree star stuck on his head"},
            {"line": 21, "at": 0.7, "shot": "wide_table", "do": "the whole family stands and claps"},
            {"line": 22, "shot": "knee_grandma", "do": "Grandma, ring back on her finger, hugs the hero"},
            {"line": 23, "shot": "knee_hero", "do": "hero takes his present back out of Brad's arms"},
            {"line": 23, "at": 0.6, "shot": "low_brad", "do": "hero leans over the fallen tree towards Brad"},
            {"line": 24, "shot": "knee_grandma", "do": "Grandma hands Brad a small present"},
            {"line": 24, "at": 0.6, "shot": "insert_coal", "do": "Brad opens it: a lump of coal"},
        ],
    },
    {
        # ~103 s. Eigene Geschichte zum Aufhaenger "I can't feel pain" (Wunsch 19.12.: Aufhaenger und Machart duerfen
        # vom Vorbild kommen, die Handlung nicht). Gebaut nach docs/roblox-stories.md "Bauplan" (52 Vorbilder ausgewertet):
        # EINE durchgehende Szene an EINEM Ort, Einstieg "I was ... when ...", Saetze mit but/so verkettet, der Einsatz
        # als "because if", der Held gewinnt durch eine Idee (Haendedruck), der Spruch des Gegners kommt am Ende zurueck.
        # Bild: 55 Einstellungen (~1,9 s), jede zeigt genau das, was gerade gesagt wird.
        "id": "shock-tower",
        "title": "The carnival scammer didn't know I can't feel pain ⚡",
        "set": "fair",
        "about": {"de": "Ein Betrüger auf dem Jahrmarkt lässt dich an den Elektro-Griff. Er weiß nicht, dass du keinen Schmerz spürst.",
                  "en": "A carnival scammer puts you on his shock machine. He doesn't know you can't feel pain."},
        "music": [(0, "carnival")],
        "sfx": [   # nur echte Geraeusche dessen, was passiert - nichts doppeln, was die Stimme schon macht (Lachen, Schreien)
                (0, 17, "zap", -8), (3, 17, "click", -8), (5, 2, "coin", -9), (7, 1, "click", -8), (7, 5, "zap", -8),
                (11, 1, "buzz", -10), (11, 12, "sizzle", -11), (15, 1, "zap", -6), (15, 15, "buzz", -9),
                (21, 19, "crash", -7), (22, 10, "coin", -10),
        ],
        "cast": {
            # der Budenbesitzer "Big Rick": laut, schmierig, am Ende ganz klein (die Stimme, die dem Nutzer als Nachbar gefiel)
            "carnie": ("Carnival guy", "Big Rick - runs the rigged Shock Tower booth and laughs at kids who lose",
                       ["IRHApOXLvnW57QJPQH2P", "2gPFXx8pN3Avh27Dw5Ma", "XkkF7TkvFkoWRi38zCO3"]),
            "sister": ("Little sister", "Mia, about 7 - loses all her savings at the booth",
                       ["pPdl9cQBQq4p6mRkZy2Z", "dOfsIKyQVSTh6mnol7Yv", "g7LVvkPWALzPxOQbF6OE"]),
        },
        "lines": [
            # Einstieg mitten in der Szene: "I was ... when ..." (so beginnen 40 von 52 ausgewerteten Vorbildern)
            ("narrator", "I was at the fair with my little sister when the carnival guy took her last dollar, "
                          "zapped her off his machine, and laughed in her face."),
            # sein Spruch wird gepflanzt und kommt am Ende zurueck
            ("carnie", "[laughs] Ten seconds on the handles wins the bear, sweetheart, and you lasted one. "
                        "Easy money!"),
            ("narrator", "Mia had saved all summer for that giant teddy, and now her piggy bank was empty and "
                          "she was crying into my shirt."),
            # Wendung 1: es ist Betrug
            ("narrator", "That's when I saw his boot, because every time a kid got close to ten, Big Rick "
                          "stomped a hidden pedal under the counter, and nobody had ever won that bear."),
            # der Aufhaenger des Nutzers ("I can't feel pain"), aber als Trumpf in der Szene, nicht als Vorrede
            ("narrator", "My fists shook, but there was one thing Rick didn't know about me. I can't feel "
                          "pain."),
            ("narrator", "So I slapped my last dollar on the counter and grabbed both handles."),
            ("carnie", "Another one! Hold on tight, tough guy."),
            # Runde 1
            ("narrator", "He stomped the pedal and sparks jumped across my knuckles, but I just yawned while "
                          "the timer counted eight, nine, ten."),
            ("narrator", "[bored] Is it plugged in?"),
            ("narrator", "The whole line burst out laughing, and Rick's face went red."),
            # Runde 2: Einsatz steigt, Zuschauer lachen ueber ihn
            ("carnie", "[angry] The machine's broken, that doesn't count! Double or nothing, thirty seconds, "
                        "full power!"),
            # Einsatz als "because if": ohne Schmerz heisst nicht ohne Schaden - der Held muss sich etwas einfallen lassen
            ("narrator", "He cranked the dial into the red, and that's when I smelled smoke. My stomach "
                          "dropped, because not feeling pain doesn't mean you can't get cooked. If I held on, "
                          "my hands would fry, but if I let go, Mia's money was gone for good."),
            ("narrator", "So I looked for a way out, and there it was. Rick was leaning on his metal cash box "
                          "with one hand, grinning at me."),
            # die Idee: Haendedruck - der Strom geht durch ihn in den Gegner
            ("narrator", "I let go of one handle and held out my free hand. Deal. Shake on it?"),
            ("carnie", "[laughs] Easy money, kid."),
            ("narrator", "He grabbed my hand, and every volt in that machine went straight through me and into "
                          "him."),
            ("carnie", "[screams] AAAAH!"),
            # der Gegner haengt an seinem eigenen Geraet fest
            ("narrator", "His hair shot straight up and his gold tooth lit up like a light bulb, but he "
                          "couldn't let go, because his own machine wouldn't let him."),
            ("carnie", "[screaming] Turn it off! Turn it off!"),
            ("narrator", "[casual] I can't, my hand's full. Mia, how long was it again?"),
            # seine eigene Regel (zehn Sekunden) wird gegen ihn gezaehlt
            ("sister", "[happy] Ten seconds! One! Two! Three!"),
            ("narrator", "Two hundred people counted with her, and at ten I let go and Rick flew backwards "
                          "into his own prize wall while teddies rained down on him."),
            ("narrator", "I put the giant bear in Mia's arms, took her dollars back out of the cash box, and "
                          "leaned over the counter."),
            # sein Spruch kommt zurueck
            ("narrator", "[smug] Easy money."),
            # Schlusssatz loest "get cooked" auf
            ("narrator", "I didn't feel a thing, but Mom still checked my hands twice."),
        ],
        # Kuerzel: wide = alle ganz im Bild (Figur <= 35 % der Bildhoehe), full = ganze Figur, knee = ab Knie (Standard),
        # low = von unten (Gegner), insert = Gegenstand gross und von der Seite, face = langsame Fahrt aufs Gesicht (selten).
        "shots": [
            {"line": 0, "shot": "wide_booth", "do": "ESTABLISH: whole Shock Tower booth at night, bulbs on, giant teddy on top, Mia at the handles, hero next to her, Rick behind the counter. Slow push-in."},
            {"line": 0, "at": 0.48, "shot": "insert_coin", "do": "Rick's hand sweeps Mia's dollar off the counter into the metal cash box"},
            {"line": 0, "at": 0.63, "shot": "full_mia", "do": "Mia full body at the handles: blue flash, she jumps back, hair on end"},
            {"line": 0, "at": 0.85, "shot": "low_rick", "do": "Rick from below, leaning over the counter, laughing, gold tooth"},
            {"line": 1, "shot": "knee_rick", "do": "Rick knees-up behind the counter, points up at the bear, then holds up one finger"},
            {"line": 1, "at": 0.73, "shot": "insert_cashbox", "do": "he pats the metal cash box"},
            {"line": 2, "shot": "insert_teddy", "do": "the giant teddy on the prize wall, big in frame"},
            {"line": 2, "at": 0.43, "shot": "insert_piggy", "do": "Mia holds her piggy bank upside down, nothing falls out"},
            {"line": 2, "at": 0.83, "shot": "knee_kids", "do": "Mia hugs the hero, face in his shirt; he looks over her head at the booth"},
            {"line": 3, "shot": "insert_pedal", "do": "under the counter: Rick's boot next to a pedal with a cable"},
            {"line": 3, "at": 0.23, "shot": "full_kid2", "do": "another kid at the handles, timer on the machine shows 8"},
            {"line": 3, "at": 0.55, "shot": "insert_pedal", "do": "the boot stomps the pedal, sparks"},
            {"line": 3, "at": 0.81, "shot": "insert_teddy", "do": "the teddy with a dusty sign: NEVER WON"},
            {"line": 4, "shot": "knee_hero", "do": "hero knees-up, fists clenched"},
            {"line": 4, "at": 0.76, "shot": "face_hero", "do": "slow push-in on his face, small grin"},
            {"line": 5, "shot": "insert_coin", "do": "his hand slaps a dollar on the counter"},
            {"line": 5, "at": 0.77, "shot": "full_hero", "do": "hero full body from the side, both hands on the two handles, machine and dial visible"},
            {"line": 6, "shot": "knee_rick", "do": "Rick rubs his hands"},
            {"line": 7, "shot": "insert_pedal", "do": "boot stomps the pedal"},
            {"line": 7, "at": 0.24, "shot": "insert_hands", "do": "close on the handles: sparks jump across his knuckles"},
            {"line": 7, "at": 0.48, "shot": "knee_hero", "do": "hero yawns, one eye on the timer"},
            {"line": 7, "at": 0.86, "shot": "insert_timer", "do": "timer on the machine: 8, 9, 10, bell"},
            {"line": 8, "shot": "knee_hero", "do": "hero looks at Rick, bored"},
            {"line": 9, "shot": "wide_line", "do": "the line of kids behind him laughs and points"},
            {"line": 9, "at": 0.64, "shot": "low_rick", "do": "Rick turns red"},
            {"line": 10, "shot": "knee_rick", "do": "Rick slams the counter, points at the machine"},
            {"line": 10, "at": 0.69, "shot": "insert_dial", "do": "his hand on the big dial"},
            {"line": 11, "shot": "insert_dial", "do": "the dial goes into the red zone"},
            {"line": 11, "at": 0.18, "shot": "insert_hands", "do": "smoke rises from the handles around his hands"},
            {"line": 11, "at": 0.29, "shot": "face_hero", "do": "push-in: his eyes go wide"},
            {"line": 11, "at": 0.58, "shot": "insert_hands", "do": "the handles glow"},
            {"line": 11, "at": 0.76, "shot": "knee_kids", "do": "Mia behind him, holding the empty piggy bank, watching"},
            {"line": 12, "shot": "knee_hero", "do": "hero looks left and right"},
            {"line": 12, "at": 0.44, "shot": "knee_rick", "do": "Rick leans with one hand on the metal cash box, grinning"},
            {"line": 12, "at": 0.64, "shot": "insert_cashbox", "do": "his hand flat on the metal cash box"},
            {"line": 13, "shot": "full_hero", "do": "hero lets go of ONE handle, holds out his free hand across the counter"},
            {"line": 13, "at": 0.75, "shot": "insert_hand", "do": "his open hand held out over the counter, steady"},
            {"line": 14, "shot": "low_rick", "do": "Rick laughs"},
            {"line": 15, "shot": "insert_shake", "do": "the two hands meet and shake, right in the middle of the frame"},
            {"line": 15, "at": 0.29, "shot": "wide_booth", "do": "whole booth: lightning runs from the machine through the hero's arms into Rick"},
            {"line": 15, "at": 0.88, "shot": "full_rick", "do": "Rick lights up, shaking, screaming"},
            {"line": 17, "shot": "knee_rick", "do": "his hair shoots up"},
            {"line": 17, "at": 0.22, "shot": "face_rick", "do": "his gold tooth glows like a bulb"},
            {"line": 17, "at": 0.56, "shot": "insert_shake", "do": "his hand cannot open, the hero holds on calmly"},
            {"line": 18, "shot": "full_rick", "do": "Rick shaking, begging"},
            {"line": 19, "shot": "knee_hero", "do": "hero shrugs, looks back at Mia"},
            {"line": 20, "shot": "knee_mia", "do": "Mia counts on her fingers, beaming"},
            {"line": 21, "shot": "wide_crowd", "do": "a big crowd behind them counts along, arms in the air"},
            {"line": 21, "at": 0.26, "shot": "insert_shake", "do": "the hero opens his hand"},
            {"line": 21, "at": 0.48, "shot": "wide_booth", "do": "Rick flies back into the prize wall, the wall comes down"},
            {"line": 21, "at": 0.81, "shot": "full_rick", "do": "teddies rain on Rick, only his boots stick out"},
            {"line": 22, "shot": "knee_kids", "do": "hero puts the giant bear in Mia's arms, it is bigger than her"},
            {"line": 22, "at": 0.36, "shot": "insert_cashbox", "do": "he takes her dollars out of the cash box"},
            {"line": 22, "at": 0.82, "shot": "low_hero", "do": "hero leans over the counter, looks down at Rick under the teddies, small smile, says it"},
            {"line": 24, "shot": "wide_booth", "do": "the two walk away with the bear, crowd cheering; cut: a flashlight on his open hands at home"},
        ],
    },
    {
        # ~100 s. Vorbild fuer Art und Spannungsbogen: His Story "I've Never Felt Pain" (Wunsch 18.12.: "sowas
        # aehnliches"). Gleiche Idee (spuert keinen Schmerz, Nachbar schikaniert den Vater, zweimal haelt der Vater
        # ihn zurueck, beim dritten Mal dreht er den Spiess um) - eigene Worte, eigene Einzelheiten, harmloser Schluss.
        "id": "no-pain-neighbor",
        "title": "My neighbor didn't know I can't feel pain 🔥",
        "set": "backyard",
        "about": {"de": "Der fiese Nachbar will dir eine Lektion erteilen. Er weiß nicht, dass du keinen Schmerz spürst.",
                  "en": "The mean neighbor wants to teach you a lesson. He doesn't know you can't feel pain."},
        # ein Stueck von Anfang bis Ende (so machen es die Vorbilder), frech und verspielt
        "music": [(0, "sneaky")],
        # Geraeusche: (Zeile, Wort, Name[, dB])
        "sfx": [(0, 0, "sizzle", -12), (1, 10, "sizzle", -7), (3, 7, "whoosh"), (3, 13, "clang", -6),
                (6, 15, "whoosh"), (6, 21, "hit", -6), (6, 25, "scream", -8), (6, 28, "clatter", -8),
                (10, 27, "laugh", -10), (11, 12, "whoosh"), (11, 14, "thud", -8), (13, 5, "whoosh"),
                (13, 8, "sizzle", -8), (14, 0, "gasp", -12), (16, 5, "sizzle", -8), (16, 10, "scream", -7),
                (16, 11, "boing", -10), (16, 13, "boing", -10), (16, 15, "boing", -10), (16, 19, "splash", -5),
                (16, 21, "sizzle", -12), (19, 19, "ding", -12), (20, 6, "ding", -10)],
        "cast": {
            # ruhig, will keinen Streit - haelt den Sohn zweimal zurueck
            "dad": ("Dad", "Broken leg, loves his Sunday barbecue, hates fights",
                    ["rMR2aFus0sn0UHn8eNS0", "tb9W2lO0OGBhOGgSG7EC", "gOupLcAkjEnguROwi4oS"]),
            # der neue Nachbar: laut, fies, am Ende ganz klein
            "neighbor": ("Neighbor", "The new neighbor who throws hot coals over the fence",
                         ["IRHApOXLvnW57QJPQH2P", "2gPFXx8pN3Avh27Dw5Ma", "XkkF7TkvFkoWRi38zCO3"]),
        },
        "lines": [
            # Aufhaenger: Faehigkeit + Versprechen, dass es jemand zu spueren bekommt
            ("narrator", "I can't feel pain. At all. And my new neighbor found that out the hard way."),
            ("narrator", "I was born like this. I can press my hand on a hot stove and feel nothing. "
                         "A pretty useless superpower. At least, that's what I thought."),
            ("narrator", "Dad broke his leg last month. The one thing that still makes him happy is his "
                         "Sunday barbecue."),
            ("narrator", "But one Sunday, a glowing hot coal came flying over the fence and smashed "
                         "into our grill."),
            ("neighbor", "[shouting] Hey! Your smoke is in my yard! Shut it down. Now!"),
            ("dad", "[calm] We don't want any trouble. Let it go, son."),
            ("narrator", "So I let it go. But the next Sunday, he leaned over the fence and threw another one. "
                         "This time it hit Dad's arm. Dad screamed and dropped his tongs."),
            ("narrator", "I jumped up. But Dad grabbed my sleeve."),
            ("dad", "[strained] No. He's not worth it."),
            ("neighbor", "[mocking] Yeah. Listen to your daddy."),
            ("narrator", "The Sunday after that, Dad didn't even go outside. He just sat at the window, staring "
                         "at his cold grill. And next door, the neighbor was grilling. Grinning right at us."),
            ("narrator", "That's when I was done letting it go. I walked outside and jumped his fence."),
            ("neighbor", "[laughing] Oh, you want one too?"),
            ("narrator", "He flicked a red hot coal straight at me. And I caught it. With my bare hand. "
                         "Then I just stood there. Holding it."),
            ("neighbor", "[scared] What... how are you holding that?!"),
            ("narrator", "I can't feel pain, buddy. Can you?"),
            ("narrator", "I dropped the coal right into his apron pocket. He screamed, hopped across the whole "
                         "yard, and jumped butt first into his kids' paddling pool."),
            ("narrator", "My dad grills on Sundays. Every Sunday. Got it?"),
            ("neighbor", "[whimpering] Got it! Got it!"),
            ("narrator", "The next Sunday, Dad was back at his grill. And guess who showed up at the fence with "
                         "a plate of steaks, saying sorry."),
            # Rueckgriff auf den Aufhaenger
            ("narrator", "And my hand? Not even a mark."),
        ],
        "shots": [
            {"line": 0, "shot": "kid_close", "do": "kid holds a glowing coal, grins into the camera (flash-forward)"},
            {"line": 1, "shot": "insert_stove", "do": "his hand flat on a glowing stove, he shrugs"},
            {"line": 2, "shot": "yard_wide", "do": "dad with a cast on his leg at the grill, happy"},
            {"line": 3, "shot": "insert_coal", "do": "a glowing coal flies over the fence and hits the grill"},
            {"line": 4, "shot": "neighbor_fence", "do": "neighbor leans over the fence, yelling"},
            {"line": 5, "shot": "dad_close", "do": "dad raises his hands, calm"},
            {"line": 6, "shot": "neighbor_fence", "do": "next sunday: he throws again, it hits dad's arm, tongs drop"},
            {"line": 7, "shot": "kid_close", "do": "kid jumps up, dad grabs his sleeve"},
            {"line": 8, "shot": "dad_close", "do": "dad shakes his head"},
            {"line": 9, "shot": "neighbor_fence", "do": "neighbor, arms crossed, smug"},
            {"line": 10, "shot": "window", "do": "dad at the window, cold grill outside, neighbor grilling and grinning"},
            {"line": 11, "shot": "kid_close", "do": "kid's face hardens, he walks out and jumps the fence"},
            {"line": 12, "shot": "neighbor_yard", "do": "neighbor laughs, picks up a coal with a glove"},
            {"line": 13, "shot": "insert_catch", "do": "the coal flies - caught in his bare hand, he holds it"},
            {"line": 14, "shot": "neighbor_close", "do": "neighbor's face falls, steps back"},
            {"line": 15, "shot": "kid_close", "do": "kid, calm, holds the coal up"},
            {"line": 16, "shot": "neighbor_yard", "do": "coal in the apron pocket, he hops around, lands in the paddling pool"},
            {"line": 17, "shot": "kid_low", "do": "kid stands over him at the pool"},
            {"line": 18, "shot": "neighbor_close", "do": "neighbor in the pool, nodding fast"},
            {"line": 19, "shot": "yard_wide", "do": "dad back at the grill, neighbor at the fence with a plate of steaks"},
            {"line": 20, "shot": "insert_hand", "do": "kid shows his open hand: nothing"},
        ],
    },
    {
        # ~60 s: erst mal kurz (Wunsch 18.12.). Gleiches Set wie die Zeugnis-Story (Kueche, Nacht/Tag)
        "id": "cookie-trap",
        "title": "My mom set a trap for the cookie thief 🍪",
        "set": "kitchen",
        "about": {"de": "Mom stellt dem Keksdieb eine Falle. In die Falle geht jemand ganz anderes.",
                  "en": "Mom sets a trap for the cookie thief, and somebody else walks right into it."},
        "music": [(0, "sneaky")],
        "cast": {
            # stellt die Falle, ist selbst die Diebin - streng, dann ertappt
            "mom": ("Mom", "Sets a flour trap for the cookie thief – and is the thief herself",
                    ["own:Lady", "dRRLDzRFSmezEXHCe9CL", "OQrrlJzzrWm1BHlZomP5", "QtY3JBOUKEB5xzrRfOKc", "Qhy2bSYK542yAXdN9GOb"]),
            # ein trockener Satz am Morgen - ruhig und tief wirkt am lustigsten
            "dad": ("Dad", "Finds the bunny-slipper footprints the next morning",
                    ["rMR2aFus0sn0UHn8eNS0", "tb9W2lO0OGBhOGgSG7EC", "gOupLcAkjEnguROwi4oS"]),
        },
        "lines": [
            # Aufhaenger: verspricht den Twist, verraet ihn nicht
            ("narrator", "My mom set a trap to catch the cookie thief in our house, and it caught the last person "
                         "anyone expected."),
            ("narrator", "Okay, I'll be honest. Every night at midnight, I sneak one cookie. Just one."),
            ("narrator", "But this morning, the jar was almost empty."),
            ("mom", "[angry] Twelve cookies. Gone. In one night! Whoever did this is grounded for a month!"),
            ("narrator", "Twelve? I only took one! So who ate the other eleven?"),
            ("narrator", "That night, Mom covered the entire kitchen floor in flour."),
            ("mom", "[smugly] Footprints don't lie."),
            ("narrator", "So at midnight, I didn't touch the floor. I climbed onto a chair and jumped from chair to "
                         "chair, all the way to the counter."),
            ("narrator", "[whispers] Then I heard it. Crunch. Crunch. Someone was standing in the dark, right next "
                         "to the cookie jar."),
            ("narrator", "My heart was pounding. I flipped on the light... and it was Mom. In her bunny slippers. "
                         "A cookie in each hand."),
            ("mom", "[nervously] I'm... checking the trap."),
            ("narrator", "With chocolate all over her face."),
            ("narrator", "The next morning, Dad walked in and stared at the floor."),
            ("dad", "Bunny slippers? Who in this house wears bunny slippers?"),
            ("narrator", "Everybody slowly turned to Mom. She was still wearing them."),
            ("narrator", "That day, Mom grounded herself. No dessert for a whole month."),
            # Pointe mit Rueckgriff auf die Stuehle: er selbst kommt davon
            ("narrator", "And me? Nobody ever found a single footprint of mine."),
        ],
        # Kamera-Plan (der Roblox-Regisseur schneidet danach, eine Aufnahme fuer die ganze Story)
        "shots": [
            {"line": 0, "shot": "insert_jar", "do": "the cookie jar on the counter, a hand reaches in"},
            {"line": 0, "at": 0.6, "shot": "mom_close", "do": "mom with flour, eyes narrow (flash-forward)"},
            {"line": 1, "shot": "kitchen_night", "do": "night: kid tiptoes in, takes ONE cookie"},
            {"line": 2, "shot": "insert_jar", "do": "morning: the jar is almost empty"},
            {"line": 3, "shot": "mom_close", "do": "mom, furious, holding the jar"},
            {"line": 4, "shot": "kid_close", "do": "kid, confused, counting on his fingers"},
            {"line": 5, "shot": "wide", "do": "mom pours flour over the whole floor"},
            {"line": 6, "shot": "mom_close", "do": "mom, smug, arms crossed"},
            {"line": 7, "shot": "kitchen_night", "do": "kid jumps from chair to chair to the counter"},
            {"line": 8, "shot": "dark_jar", "do": "a dark shape next to the jar, crunching"},
            {"line": 9, "shot": "light_on", "do": "light flips on: mom in bunny slippers, a cookie in each hand"},
            {"line": 10, "shot": "mom_close", "do": "mom, caught, fake smile"},
            {"line": 11, "shot": "insert_face", "do": "chocolate all over mom's face"},
            {"line": 12, "shot": "wide", "do": "morning: dad stares at the floor"},
            {"line": 13, "shot": "insert_prints", "do": "bunny-slipper footprints in the flour, to the jar"},
            {"line": 14, "shot": "wide", "do": "everyone turns to mom - she still wears the slippers"},
            {"line": 15, "shot": "mom_close", "do": "mom, defeated, pushes her dessert away"},
            {"line": 16, "shot": "kid_close", "do": "kid winks, eats a cookie"},
        ],
    },
    {
        "id": "report-card-freezer",
        "hidden": True,      # nie gedreht und zu nah am Vorbild (Rueckmeldung 19.12.: eigene Stories) - nicht mehr anbieten
        "title": "I hid my report card in the freezer 🧊",
        "set": "kitchen",
        # Figuren dieser Story (ausser der Hauptfigur): Name, wer das ist, passende Stimmen (erste = meine Wahl)
        "cast": {
            # streng mit Noten, bis sein eigenes Geheimnis rauskommt ("I can explain.") - warm, seufzt, leiser Humor
            "dad": ("Dad", "Strict about grades – until his own 30-year-old secret comes out",
                    ["tb9W2lO0OGBhOGgSG7EC", "rMR2aFus0sn0UHn8eNS0", "l7kNoIfnJKPg7779LI2t"]),
            # kommt gut gelaunt mit Einkaeufen rein, am Ende knallhart ("Fractions. Now.")
            "mom": ("Mom", "Cheerful with the groceries, then the boss: “Fractions. Now.”",
                    ["dRRLDzRFSmezEXHCe9CL", "Qhy2bSYK542yAXdN9GOb", "QtY3JBOUKEB5xzrRfOKc"]),
            # will ein Eis, sieht das Zeugnis, will Geld - frech und hell
            "sister": ("Little sister", "Sees the report card and wants five dollars",
                       ["pPdl9cQBQq4p6mRkZy2Z", "dOfsIKyQVSTh6mnol7Yv", "g7LVvkPWALzPxOQbF6OE"]),
        },
        "lines": [
            # Aufhaenger wie bei den grossen Story-Kanaelen: der erste Satz verspricht den Twist, verraet ihn aber nicht
            ("narrator", "I hid my report card in the freezer, and somehow my dad ended up in more trouble than me."),
            ("narrator", "I shoved it behind the frozen peas and slammed the freezer shut. When I turned around, "
                         "Dad was standing right behind me."),
            ("dad", "What are you hiding?"),
            ("narrator", "[nervous] Nothing! I said that way too fast."),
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
            ("sister", "[mischievously] Five dollars."),
            ("narrator", "I paid her. My whole allowance. Gone. And then the front door opened."),
            ("mom", "Who wants to help me with the groceries?"),
            ("narrator", "She had three bags of frozen food, and the freezer was already full. So she started "
                         "pulling everything out. The ice cream. The fish sticks. The peas."),
            ("narrator", "[whispers] I couldn't breathe."),
            ("narrator", "She shook the bag, and a paper fell out. But it wasn't mine. It was yellow, wrinkled, "
                         "and really, really old."),
            ("mom", "Math... F? Mark Dawson... nineteen ninety-six?"),
            ("narrator", "Dad turned completely white."),
            ("dad", "I can explain."),
            ("mom", "You hid your report card in the freezer... for thirty years?"),
            ("narrator", "I almost laughed. Until the peas tipped over, and my report card slid out right next "
                         "to his."),
            ("narrator", "Mom looked at the two F's. Then at us."),
            ("mom", "Both of you. Kitchen table. Fractions. Now."),
            # Pointe mit Rueckgriff auf Papas Regel vom Anfang
            ("narrator", "That night, Dad had to follow his own rule. One F, and the PC goes to the basement."),
            ("narrator", "So now our PCs are down there together. And honestly? He's worse at fractions than me."),
        ],
        "shots": [
            {"line": 0, "shot": "insert_card", "do": "the report card with the red F slides into the freezer"},
            {"line": 0, "at": 0.55, "shot": "dad_close", "do": "dad, shocked, sweating (flash-forward)"},
            {"line": 1, "shot": "freezer_close", "do": "kid pushes the paper behind the peas, door shuts"},
            {"line": 1, "at": 0.62, "shot": "ots_dad", "do": "kid turns around, dad right behind him"},
            {"line": 2, "shot": "dad_close", "do": "dad, arms crossed, suspicious"},
            {"line": 3, "shot": "kid_close", "do": "kid, nervous smile"},
            {"line": 4, "shot": "insert_card", "do": "the report card, big red F in math"},
            {"line": 4, "at": 0.55, "shot": "kid_close", "do": "kid gulps"},
            {"line": 5, "shot": "dad_close", "do": "dad puts on a chef hat, proud"},
            {"line": 6, "shot": "wide", "do": "dad reaches for the freezer, kid jumps in front of it"},
            {"line": 7, "shot": "kid_close", "do": "kid, huge fake smile"},
            {"line": 8, "shot": "wide", "do": "kid with the ice tray, kicks the freezer shut"},
            {"line": 8, "at": 0.7, "shot": "door", "do": "little sister walks in"},
            {"line": 9, "shot": "sister_close", "do": "sister, excited"},
            {"line": 10, "shot": "freezer_open", "do": "freezer open, paper corner sticks out next to her face"},
            {"line": 10, "at": 0.6, "shot": "kid_close", "do": "kid panics"},
            {"line": 11, "shot": "sister_close", "do": "sister holds out her hand"},
            {"line": 12, "shot": "insert_money", "do": "kid hands over the money"},
            {"line": 12, "at": 0.7, "shot": "door", "do": "front door opens"},
            {"line": 13, "shot": "mom_door", "do": "mom with grocery bags"},
            {"line": 14, "shot": "freezer_wide", "do": "mom pulls food out of the freezer, it piles up"},
            {"line": 15, "shot": "kid_close", "do": "kid frozen, sweating"},
            {"line": 16, "shot": "insert_old_card", "do": "a yellow old paper falls out of the peas"},
            {"line": 17, "shot": "mom_close", "do": "mom reads the paper, confused"},
            {"line": 18, "shot": "dad_close", "do": "dad's face turns white"},
            {"line": 19, "shot": "dad_close", "do": "dad, sheepish"},
            {"line": 20, "shot": "mom_close", "do": "mom, unbelieving"},
            {"line": 21, "shot": "kid_close", "do": "kid laughs"},
            {"line": 21, "at": 0.5, "shot": "insert_two_cards", "do": "the kid's card slides out next to dad's"},
            {"line": 22, "shot": "wide", "do": "mom looks at the two cards, then at both"},
            {"line": 23, "shot": "mom_close", "do": "mom points at the table"},
            {"line": 24, "shot": "table_night", "do": "night: kid and dad at the kitchen table with math homework"},
            {"line": 24, "at": 0.5, "shot": "basement_stairs", "do": "dad carries his PC down the basement stairs, sad"},
            {"line": 25, "shot": "basement_pcs", "do": "two PCs side by side in the basement"},
            {"line": 25, "at": 0.55, "shot": "table_night", "do": "dad stares at a fraction, kid shakes his head"},
        ],
    },
]


class StoryError(Exception):
    pass


class StoryFatal(StoryError):
    """Schluessel falsch oder Guthaben leer: dann hilft auch der Ersatzweg nicht."""


class StoryCancelled(StoryError):
    """Vom Nutzer abgebrochen."""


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
    # gesprochen wird auf TARGET_WPS gebracht (Tempo "automatisch"), dazu kurze Pausen zwischen den Zeilen
    return round(word_count(story) / TARGET_WPS + 0.15 * len(story["lines"]), 1)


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
    files = [f for f in os.listdir(clips) if f.lower().endswith((".mp4", ".mov", ".mkv"))] if os.path.isdir(clips) else []
    n_clips = len(files)
    if any(f.lower().startswith("take.") for f in files):     # eine Aufnahme der ganzen Story deckt alles ab
        n_clips = len(story.get("shots") or [])
    video = find_video(cfg, story)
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
            "tempo": story_tempo(cfg, story["id"]),
            "voice_s": dur, "clips": n_clips, "shots": len(story.get("shots") or []),
            "music": os.path.isfile(os.path.join(d, MUSIC_FILE)),
            "video": video, "video_at": os.path.getmtime(video) if video else None, "job": job_state(cfg, story, video)}


# ---------------------------------------------------------------- fertige Videos, Ordnung, Auftrag an Claude
DONE_DIR = "Finished videos"            # alle fertigen Videos an EINER Stelle (Wunsch 22.12.2026: "in meinen Ordner")
OLD_DIR = "_old"                        # alte Place-Zwischenstaende
JOB_FILE = "auftrag.json"
JOB_STALE = 45 * 60                     # so lange ohne Lebenszeichen: nachfragen, ob noch gearbeitet wird


def done_dir(cfg):
    return os.path.join(base_dir(cfg), DONE_DIR)


def find_video(cfg, story):
    """das neueste fertige Video dieser Story ("Titel.mp4", "Titel v2.mp4" ...), in Finished videos oder im Story-Ordner"""
    stem = os.path.splitext(_video_name(story))[0]
    pat = re.compile(re.escape(stem) + r"( v\d+)?\.mp4$", re.I)
    hits = []
    for d in (done_dir(cfg), story_dir(cfg, story["id"])):
        try:
            hits += [os.path.join(d, f) for f in os.listdir(d) if pat.match(f)]
        except OSError:
            pass
    return max(hits, key=os.path.getmtime) if hits else None


def tidy(cfg):
    """Ordnung im Ordner, nur verschieben, nie loeschen: das neueste fertige Video jeder Story nach "Finished videos",
    alte Place-Zwischenstaende (name-v7.rbxlx) nach _studio/_old. Gesperrte Dateien bleiben, wo sie sind."""
    n = 0

    def move(src, dst_dir):
        dst = os.path.join(dst_dir, os.path.basename(src))
        if os.path.exists(dst):
            return 0
        try:
            os.makedirs(dst_dir, exist_ok=True)
            os.rename(src, dst)
            return 1
        except OSError:
            return 0
    for s in STORIES:
        v = find_video(cfg, s)
        if v and os.path.dirname(v) != done_dir(cfg) and time.time() - os.path.getmtime(v) > 60:
            n += move(v, done_dir(cfg))
    studio = os.path.join(base_dir(cfg), "_studio")
    try:
        old = [f for f in os.listdir(studio) if re.search(r"-v\d+\.rbxlx(\.lock)?$", f, re.I)]
    except OSError:
        old = []
    for f in old:
        n += move(os.path.join(studio, f), os.path.join(studio, OLD_DIR))
    return n


def _job_path(cfg, sid):
    return os.path.join(story_dir(cfg, sid), JOB_FILE)


def job_read(cfg, sid):
    try:
        with open(_job_path(cfg, sid), encoding="utf-8-sig") as f:
            j = json.load(f)
        return j if isinstance(j, dict) else None
    except (OSError, ValueError):
        return None


def job_start(cfg, sid):
    """Auftrag anlegen; Claude schreibt in dieselbe Datei seinen Stand (state "arbeitet", step, of, text)"""
    story_dir(cfg, sid, make=True)
    j = {"id": sid, "state": "offen", "start": round(time.time())}
    with open(_job_path(cfg, sid), "w", encoding="utf-8") as f:
        json.dump(j, f)
    return j


def job_drop(cfg, sid):
    try:
        os.remove(_job_path(cfg, sid))
    except OSError:
        pass


def job_state(cfg, story, video=None):
    """None = kein Auftrag; sonst {"state": "offen"|"arbeitet"|"fertig", "text", "p", "quiet"}. Fertig ist er, sobald ein Video
    dieser Story juenger ist als der Auftrag."""
    j = job_read(cfg, story["id"])
    if not j:
        return None
    try:
        start = float(j.get("start") or 0)
    except (TypeError, ValueError):
        start = 0.0
    if video and os.path.getmtime(video) > start > 0:
        return {"state": "fertig", "text": "", "p": 1.0, "quiet": False}
    try:
        seen = os.path.getmtime(_job_path(cfg, story["id"]))
    except OSError:
        seen = start
    try:
        p = max(0.0, min(1.0, float(j.get("step") or 0) / float(j.get("of") or 8)))
    except (TypeError, ValueError, ZeroDivisionError):
        p = 0.0
    st = "arbeitet" if j.get("state") == "arbeitet" else "offen"
    return {"state": st, "text": str(j.get("text") or "")[:200], "p": p,
            "quiet": time.time() - seen > (JOB_STALE if st == "arbeitet" else 180)}


def order_text(cfg, story):
    """Der Auftrag, der in Claude vorausgefuellt wird. Kurz halten: Windows reicht Links nur bis ~2000 Zeichen weiter, der
    ganze Ablauf steht in docs/roblox-video-machen.md im Repo."""
    title = os.path.splitext(_video_name(story))[0]
    if lang() == "de":
        return (f"Mach bitte das Roblox-Video zur Story „{title}“ (Story-ID: {story['id']}) komplett fertig, ohne Rückfragen.\n\n"
                f"1. Lies im Repo Mavi-05/Snipload (Branch autoclips) zuerst docs/roblox-video-machen.md, da steht der ganze Ablauf.\n"
                f"2. Die Stimme liegt schon in „{os.path.join(base_dir(cfg), story['id'])}“.\n"
                f"3. Bau die Szenen in Roblox Studio (über den Roblox-Studio-MCP), nimm auf, prüf alles und schneide es.\n"
                f"4. Leg das fertige Video als „{title}.mp4“ in „Roblox Stories\\{DONE_DIR}“ und schick es mir hier.")
    return (f"Please make the Roblox video for the story \"{title}\" (story ID: {story['id']}) from start to finish, no questions.\n\n"
            f"1. First read docs/roblox-video-machen.md in the repo Mavi-05/Snipload (branch autoclips), it has the whole workflow.\n"
            f"2. The voice is already in \"{os.path.join(base_dir(cfg), story['id'])}\".\n"
            f"3. Build the scenes in Roblox Studio (through the Roblox Studio MCP), record, check everything and cut it.\n"
            f"4. Put the finished video as \"{title}.mp4\" into \"Roblox Stories\\{DONE_DIR}\" and send it to me here.")


def listing(cfg):
    out = []
    for s in STORIES:
        if s.get("hidden"):
            continue
        cast = cast_for(cfg, s)
        mine = (cfg.get("story_casts") or {}).get(s["id"]) or {}
        chars = []
        for c in characters(s):
            info = char_info(s, c)
            chars.append({"id": c, "label": _(info["label"]), "desc": info["desc"], "picks": resolve_picks(cfg, info["picks"]),
                          "voice": cast.get(c), "mine": c in mine})
        about = s.get("about") or {}
        out.append({"id": s["id"], "title": s["title"], "about": about.get("de" if lang() == "de" else "en") or "", "words": word_count(s), "est_s": est_seconds(s),
                    "roles": roles(s), "chars": chars,
                    "lines": [{"who": w, "text": spoken(t)} for w, t in s["lines"]],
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


def _key_file():
    from .util import config_dir
    return os.path.join(config_dir(), "elevenlabs.key")


def key_get(cfg):
    v = cfg.get("elevenlabs_key")
    if not v:
        # Ersatz: eigene Datei neben settings.json (gleich verschluesselt) - der Schluessel wird nur einmal angezeigt,
        # er darf nie verloren gehen
        try:
            with open(_key_file(), encoding="ascii") as f:
                v = f.read().strip()
        except (OSError, UnicodeDecodeError):
            v = None
        if not v:
            return None
        cfg["elevenlabs_key"] = v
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
        try:
            os.remove(_key_file())
        except OSError:
            pass
        return
    stored = key
    if IS_WIN:
        try:
            stored = "dpapi:" + base64.b64encode(_dpapi(key.encode("utf-8"), True)).decode("ascii")
        except Exception:
            stored = key
    cfg["elevenlabs_key"] = stored
    try:
        tmp = _key_file() + ".tmp"
        with open(tmp, "w", encoding="ascii") as f:
            f.write(stored)
        os.replace(tmp, _key_file())
    except OSError:
        pass


def _log(msg):
    """Was mit ElevenLabs passiert ist (ohne Schluessel): %APPDATA%\\Snipload\\stories.log - zum Nachsehen, wenn etwas
    haengt oder schiefgeht."""
    try:
        from .util import config_dir
        p = os.path.join(config_dir(), "stories.log")
        if os.path.isfile(p) and os.path.getsize(p) > 300_000:
            os.replace(p, p + ".old")
        with open(p, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + msg + "\n")
    except Exception:
        pass


# --------------------------------------------------------------------------------------------- ElevenLabs
def _call(method, path, key, body=None, query=None, timeout=180, raw=False):
    url = API + path
    if query:
        url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "xi-api-key": key, "Content-Type": "application/json", "Accept": "*/*" if raw else "application/json",
        "User-Agent": "Snipload"})
    t0 = time.time()
    nchars = (sum(len(i.get("text", "")) for i in body.get("inputs") or []) + len(body.get("text") or "")
              if isinstance(body, dict) else 0)
    what = f"{method} {path}" + (f" model={body.get('model_id')} chars={nchars}"
                                  if isinstance(body, dict) and body.get("model_id") else "")
    if method == "POST":
        _log(f"{what} -> gesendet")        # damit man sieht, worauf gewartet wird, falls die Antwort ausbleibt
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            out = r.read()
            if not raw:
                out = json.loads(out.decode("utf-8"))
        _log(f"{what} -> ok {time.time() - t0:.1f}s" + (f" {len(out)} Bytes" if raw else ""))
        return out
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
        low = (detail + " " + msg[:400]).lower()
        _log(f"{what} -> {e.code} {time.time() - t0:.1f}s {(detail or msg)[:200]}")
        if "missing_permissions" in low or "missing the permission" in low:
            # eingeschraenkter Schluessel ohne die noetige Freigabe (ElevenLabs: 401 "missing_permissions")
            m = re.search(r"missing the permission ([a-z_]+)", low)
            perm = m.group(1) if m else "?"
            if "music" in path or "sound" in path:
                txt = _("Your ElevenLabs key isn't allowed to do this yet ({perm}). In ElevenLabs open API Keys, edit your key and allow “Music Generation” and “Sound Effects” – or create a new key without restrictions.")  # noqa: E501
            else:
                txt = _("Your ElevenLabs key is missing a permission ({perm}). In ElevenLabs, allow “Text to Speech” and “Voices: Write” for the key, or create a new key.")  # noqa: E501
            raise StoryFatal(txt.format(perm=perm))
        if any(w in low for w in ("free tier", "free users", "free_users", "paid plan", "subscription", "upgrade")) \
                and "quota" not in low and "credits" not in low:
            raise StoryFatal(_("These voices only work through the API with a paid ElevenLabs plan (Starter is enough)."))
        if e.code == 401:
            raise StoryFatal(_("ElevenLabs doesn't accept the key. Copy it again from elevenlabs.io and save it."))
        if e.code in (402, 429) or "quota" in detail.lower() or "credits" in detail.lower():
            raise StoryFatal(_("Your ElevenLabs credits are used up for this month.") + (f" ({detail})" if detail else ""))
        raise StoryError(f"ElevenLabs {e.code}: {detail or e.reason}")
    except urllib.error.URLError as e:
        _log(f"{what} -> nicht erreichbar {time.time() - t0:.1f}s {e.reason}")
        raise StoryFatal(_("ElevenLabs can't be reached. Check your internet connection.") + f" ({e.reason})")
    except (OSError, http.client.HTTPException, ValueError) as e:
        # Antwort kam nicht rechtzeitig, Verbindung abgerissen oder kaputte Antwort: kein Grund aufzugeben
        _log(f"{what} -> {type(e).__name__} {time.time() - t0:.1f}s {e}")
        raise StoryError(f"ElevenLabs: {type(e).__name__} {e}".strip())


def _is_own(v):
    """Eigener Klon (Instant oder Professional Voice Clone) - keine Bibliotheksstimme, die nur hinzugefuegt wurde
    (die haben sharing.status "copied" und is_owner false), und kein Klon eines anderen aus dem Team."""
    sh = v.get("sharing") or {}
    if sh.get("status") in ("copied", "copied_disabled") or v.get("is_owner") is False:
        return False
    cat = v.get("category")
    return cat == "cloned" or (cat == "professional" and v.get("is_owner") is True)


def _voices_raw(key):
    """Stimmen im Konto: /v2/voices seitenweise, geht das nicht, das alte /v1/voices."""
    try:
        out, token = [], None
        for _page in range(20):
            q = {"page_size": 100, "include_total_count": "false"}
            if token:
                q["next_page_token"] = urllib.parse.quote(str(token))
            res = _call("GET", "/v2/voices", key, query=q, timeout=30)
            out += res.get("voices") or []
            token = res.get("next_page_token")
            if not res.get("has_more") or not token:
                break
        return out
    except StoryFatal:
        raise
    except StoryError:
        return _call("GET", "/v1/voices", key, timeout=30).get("voices") or []


def voices(key):
    """Alle Stimmen im Konto -> [{"id", "name", "desc", "preview", "own", "made"}] (own = eigener Klon)."""
    out = []
    for v in _voices_raw(key):
        lab = v.get("labels") or {}
        desc = ", ".join(str(x) for x in (lab.get("gender"), lab.get("age"), lab.get("accent"),
                                           lab.get("description") or lab.get("descriptive")) if x)
        try:
            made = int(v.get("created_at_unix") or 0)
        except (TypeError, ValueError):
            made = 0
        out.append({"id": v.get("voice_id"), "name": v.get("name") or "?", "desc": desc,
                    "preview": v.get("preview_url"), "own": _is_own(v), "made": made})
    seen, uniq = set(), []
    for v in out:
        if v["id"] and v["id"] not in seen:
            seen.add(v["id"])
            uniq.append(v)
    return uniq


def own_voices(vlist):
    """Eigene Klone im Konto, der neueste zuerst -> [voice_id]"""
    own = sorted((v for v in vlist if v.get("own")), key=lambda v: -int(v.get("made") or 0))
    return [v["id"] for v in own]


_lib = {}                               # voice_id -> {"owner", "preview"} aus der Bibliothek (pro Programmstart)


def library_info(key, ids):
    """Vorschau-Ton und Besitzer bekannter Stimmen (VOICES) aus der ElevenLabs-Bibliothek (nur lesen)."""
    for vid in ids or ():
        e = VOICES.get(vid)
        if not e or vid in _lib:
            continue
        for q in (e[0], e[0].split(" - ")[0], vid):
            query = {"search": urllib.parse.quote(q), "page_size": 50}
            if OWNERS.get(vid):
                query["owner_id"] = OWNERS[vid]
            try:
                res = _call("GET", "/v1/shared-voices", key, query=query, timeout=30)
            except StoryFatal:
                raise
            except StoryError:
                continue
            for v in res.get("voices") or []:
                if v.get("voice_id") in VOICES and v["voice_id"] not in _lib:
                    _lib[v["voice_id"]] = {"owner": v.get("public_owner_id"), "preview": v.get("preview_url")}
            if vid in _lib:
                break
    return {vid: _lib.get(vid) or {} for vid in ids or ()}


def options(vlist):
    """Alle Stimmen zur Auswahl: meine Sammlung (VOICES, mit inf-Zeichen und Beschreibung), dann die im Konto."""
    have = {v["id"]: v for v in vlist}
    out = []
    for vid, (name, inf, desc) in VOICES.items():
        v = have.get(vid) or {}
        out.append({"id": vid, "name": name, "inf": inf, "own": False, "desc": desc,
                    "preview": (_lib.get(vid) or {}).get("preview") or v.get("preview")})
    for v in vlist:
        if v["id"] not in VOICES:
            out.append(dict(v, inf=False))
    return out


# Eigene Klone, die der Nutzer fuer Nebenfiguren eingesprochen hat (21.12.2026): nie von selbst die Hauptstimme.
# In "cast" stehen sie als "own:<name>" - die id kennt nur sein Konto (cfg["story_own_ids"], fuellt das Backend).
OWN_ROLES = ("lady", "bully", "kid", "child", "teacher", "grandpa", "grandma", "opa", "oma", "dad", "mom", "sister", "brother")
OWN = "own:"


def own_role(name):
    """Ist dieser eigene Klon fuer eine Nebenfigur? (Lady, Bully ... - nicht "Martin 2.0")"""
    return any(w in OWN_ROLES for w in re.findall(r"[a-z]+", (name or "").lower()))


def own_ids(vlist):
    """{"lady": voice_id, ...} der eigenen Klone (bei gleichem Namen der neueste)"""
    out = {}
    for v in sorted((v for v in vlist if v.get("own")), key=lambda v: int(v.get("made") or 0)):
        out[(v.get("name") or "").strip().lower()] = v["id"]
    return out


def main_with_own(vlist, current=None, seen=(), repair=False):
    """Stimme der Hauptfigur: der erste eigene Klon (noch nicht in seen) wird sie; spricht schon ein eigener Klon, bleibt
    er es (weitere Klone sind fuer Nebenfiguren: "Lady", "Bully"). Danach bleibt, was der Nutzer selbst waehlt. Gibt es die
    Wahl nicht mehr: der neueste Klon, sonst mein erster Vorschlag. repair (einmal): bis 4.1.97 wurde jeder neue Klon
    Hauptstimme - steht dort eine Nebenfigur, zurueck zur eigentlichen Stimme.
    -> (voice_id, seen neu, id des neuen Klons oder None)"""
    ok = {v["id"] for v in vlist} | set(VOICES)
    seen = set(seen or ())
    own = own_voices(vlist)
    names = {v["id"]: v.get("name") for v in vlist}
    lead = [v for v in own if not own_role(names.get(v))]
    new = next((v for v in lead if v not in seen), None)
    if current in own and not (repair and own_role(names.get(current)) and lead):
        main, new = current, None
    elif repair and current in own:
        main, new = lead[0], None
    elif new:
        main = new
    elif current in ok:
        main = current
    else:
        main = lead[0] if lead else own[0] if own else MAIN_PICKS[0]
    return main, sorted(seen | set(own)), new


def characters(story):
    """Figuren der Story ausser der Hauptfigur, in der Reihenfolge ihres ersten Auftritts."""
    return [r for r in roles(story) if r != MAIN]


def resolve_picks(cfg, picks):
    """Vorschlaege als voice_ids: "own:Lady" -> der Klon des Nutzers, gibt es ihn im Konto nicht, faellt er weg"""
    ids = (cfg or {}).get("story_own_ids") or {}
    out = [ids.get(p[len(OWN):].lower()) if p.startswith(OWN) else p for p in picks]
    return [p for p in out if p]


def char_info(story, char):
    """Name, wer das ist, und meine Stimmen-Vorschlaege fuer eine Figur dieser Story."""
    c = (story.get("cast") or {}).get(char)
    if c:
        return {"label": c[0], "desc": c[1], "picks": list(c[2])}
    label, desc = ROLES.get(char, (char.replace("_", " ").title(), ""))
    return {"label": label, "desc": desc, "picks": []}


def cast_for(cfg, story):
    """Wer spricht mit welcher Stimme: Hauptfigur = Stimme des Nutzers (gilt fuer alle Stories), jede andere Figur
    die eigene Wahl fuer diese Story, sonst mein erster Vorschlag. -> {Figur: voice_id}"""
    main = (cfg.get("story_cast") or {}).get(MAIN) or MAIN_PICKS[0]
    mine = (cfg.get("story_casts") or {}).get(story["id"]) or {}
    out = {MAIN: main}
    used = {main}
    for c in characters(story):
        picks = resolve_picks(cfg, char_info(story, c)["picks"])
        vid = mine.get(c) or next((p for p in picks if p not in used), None) or (picks[0] if picks else None)
        if vid:
            out[c] = vid
            used.add(vid)
    return out


def add_to_account(key, vid):
    """Vorgeschlagene Bibliotheksstimme ins eigene Konto holen (nur wenn ElevenLabs sie sonst nicht findet)."""
    e = VOICES.get(vid)
    if not e:
        return False
    owner = OWNERS.get(vid) or (library_info(key, {vid}).get(vid) or {}).get("owner")
    if not owner:
        return False
    try:
        _call("POST", f"/v1/voices/add/{owner}/{vid}", key, {"new_name": e[0]}, timeout=30)
        return True
    except StoryFatal:
        raise
    except StoryError:
        return False


def ensure_voices(key, ids, progress=None):
    """Bibliotheksstimmen aus meiner Sammlung, die noch nicht im Konto sind, vorher hinzufuegen - sonst antwortet
    ElevenLabs mit "voice not found". -> Liste der hinzugefuegten"""
    try:
        have = {v["id"] for v in voices(key)}
    except StoryFatal:
        raise
    except StoryError:
        return []
    added = []
    for vid in sorted(set(ids)):
        if vid in have or vid not in VOICES or VOICES[vid][1]:      # schon da / nicht von mir / Infinity
            continue
        if progress:
            progress(0.03, _("ElevenLabs is speaking …"))
        if add_to_account(key, vid):
            added.append(vid)
    if added:
        _log("ins Konto geholt: " + ", ".join(VOICES[v][0] for v in added))
    return added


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


def _not_found(err):
    t = str(err).lower()
    if "model" in t and "voice" not in t:            # Modell gibt es nicht/geht nicht - das ist kein Stimmen-Problem
        return False
    return "voice_not_found" in t or "not found" in t or "404" in t or "does not exist" in t


_dialog_ok = None                       # Dialog-Modell, das bei diesem Programmstart geklappt hat
REQUEST_MAX = 240                       # laenger wartet keiner auf ein Stueck Stimme (Sekunden)


def _waiting(fn, tick=None, cancelled=None, limit=None):
    """fn() in eigenem Faden: jede Sekunde tick(sekunden), Abbrechen geht sofort, nach limit Sekunden ist Schluss.
    (Eine abgebrochene Anfrage laeuft im Hintergrund zu Ende, ihr Ergebnis wird verworfen.)"""
    limit = REQUEST_MAX if limit is None else limit
    box = {}

    def run():
        try:
            box["res"] = fn()
        except BaseException as e:  # noqa - wird unten weitergereicht
            box["err"] = e
    th = threading.Thread(target=run, daemon=True)
    t0 = time.time()
    th.start()
    while th.is_alive():
        th.join(1.0)
        if not th.is_alive():
            break
        el = time.time() - t0
        if cancelled and cancelled():
            _log(f"abgebrochen nach {el:.0f}s")
            raise StoryCancelled(_("Cancelled"))
        if tick:
            tick(el)
        if el > limit:
            _log(f"keine Antwort nach {el:.0f}s - aufgegeben")
            raise StoryError(f"ElevenLabs: no answer after {int(el)} s")
    if "err" in box:
        raise box["err"]
    return box.get("res")


def _dialogue(items, key, timeout=300, tick=None, cancelled=None):
    """text-to-dialogue/with-timestamps, erst Eleven v4, geht das Modell nicht (oder antwortet es nicht), Eleven v3.
    -> (Antwort, Modell). Stimme nicht gefunden, Schluessel, Guthaben, Abbruch: sofort weiterreichen.
    tick(sekunden, modell) kommt jede Sekunde, solange ElevenLabs arbeitet."""
    global _dialog_ok
    order = sorted(MODELS_DIALOG, key=lambda m: m != _dialog_ok)
    err = None
    for m in order:
        body = {"inputs": [{"text": it["text"], "voice_id": it["voice_id"]} for it in items], "model_id": m,
                "language_code": LANG}
        try:
            res = _waiting(lambda b=body: _call("POST", "/v1/text-to-dialogue/with-timestamps", key, b,
                                                query={"output_format": "mp3_44100_128"}, timeout=timeout),
                           tick=(lambda sec, mm=m: tick(sec, mm)) if tick else None, cancelled=cancelled)
        except (StoryFatal, StoryCancelled):
            raise
        except StoryError as e:
            if _not_found(e):
                raise
            err = e
            continue
        _dialog_ok = m
        return res, m
    raise err or StoryError("ElevenLabs: no model")


def _speak(inputs, key, tmp, progress, cancelled):
    """Ganze Story ueber text-to-dialogue, sonst Zeile fuer Zeile. -> parts, words, segs, raw, how"""
    try:
        return (*_by_dialogue(inputs, key, tmp, progress, cancelled), "dialogue")
    except StoryFatal:
        raise
    except StoryError as e:
        if cancelled and cancelled() or _not_found(e):
            raise                                   # fehlende Stimme: erst holen (make_voice), nicht anders weiter
        return (*_by_lines(inputs, key, tmp, progress, cancelled), "lines")


def make_voice(cfg, sid, key, cast, progress=None, cancelled=None, tempo=None):
    """Stimme fuer die ganze Story -> voice_raw.mp3 + words_raw.json (so wie ElevenLabs spricht), daraus im
    eingestellten Tempo voice.mp3 + words.json; timing.json mit allem, was ElevenLabs zurueckgibt."""
    story = get(sid)
    d = story_dir(cfg, sid, make=True)
    inputs = []
    for i, (who, text) in enumerate(story["lines"]):
        vid = cast.get(who) or cast.get(MAIN)
        if not vid:
            raise StoryError(_("Pick a voice for every role first."))
        inputs.append({"text": text, "voice_id": vid, "line": i})
    ensure_voices(key, [it["voice_id"] for it in inputs], progress)
    tmp = tempfile.mkdtemp(prefix="snip_story_")
    try:
        try:
            parts, words, segs, raw, how = _speak(inputs, key, tmp, progress, cancelled)
        except StoryFatal:
            raise
        except StoryError as e:
            # Bibliotheksstimme, die ElevenLabs ohne "Zu meinen Stimmen" nicht findet: einmal holen, noch mal
            if cancelled and cancelled() or not _not_found(e):
                raise
            if not any([add_to_account(key, v) for v in sorted(set(it["voice_id"] for it in inputs))]):
                raise
            parts, words, segs, raw, how = _speak(inputs, key, tmp, progress, cancelled)
        if cancelled and cancelled():
            raise StoryError(_("Cancelled"))      # abgebrochen: die bisherige Stimme bleibt unangetastet
        out = os.path.join(d, "voice_raw.mp3")
        if len(parts) == 1 and not parts[0][1]:
            shutil.copyfile(parts[0][0], out)
        else:
            _concat_mp3([p for p, _g in parts], out, [g for _p, g in parts])
        with open(os.path.join(d, "words_raw.json"), "w", encoding="utf-8") as f:
            json.dump(words, f, ensure_ascii=False)
        with open(os.path.join(d, "timing.json"), "w", encoding="utf-8") as f:
            models = sorted({r.get("model") for r in raw if r.get("model")}) if how == "dialogue" else [MODEL_TTS]
            json.dump({"how": how, "model": "+".join(models) or MODEL_DIALOG, "cast": cast,
                       "lines": [{"who": w, "text": t} for w, t in story["lines"]], "segments": segs,
                       "raw": raw}, f, ensure_ascii=False)
        tempo = set_tempo(cfg, sid, tempo if tempo is not None else cfg.get("story_tempo", TEMPO_DEFAULT))
        dur = _duration(os.path.join(d, "voice.mp3"))
        if progress:
            progress(1.0, _("Voice ready"))
        return {"folder": d, "voice": os.path.join(d, "voice.mp3"), "seconds": round(dur, 1), "words": len(words),
                "how": how, "tempo": tempo}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------------------------- Musik
# Hintergrundmusik wie bei den grossen Story-Kanaelen: ein leises Instrumental unter der Stimme, das mit der Stimmung
# der Geschichte wechselt (Einstieg/Spass - Aerger - traurig - Abrechnung - gutes Ende). Jede Story nennt unter "music"
# ihre Abschnitte als (ab Zeile, Stimmung); ElevenLabs Music komponiert je Abschnitt ein Stueck in passender Laenge.
# Wer eigene Musik will, legt einfach eine music.mp3 in den Story-Ordner - die wird dann genommen.
MUSIC_FILE = "music.mp3"
MUSIC_MODELS = ("music_v2", "music_v1")
MUSIC_XFADE = 0.7           # Ueberblendung zwischen zwei Stimmungen (Sekunden)
MUSIC_MIN = 8.0             # kuerzere Abschnitte gehen im Nachbarn auf
MUSIC_BED = "Instrumental background music for a short narrated cartoon story, no vocals, no spoken words. " \
            "Simple, clear melody that leaves room for a voice-over, starts right away without a long intro. "
MOODS = {
    "sneaky": "Playful, mischievous sneaky comedy underscore: pizzicato strings, light marimba, soft plucked bass, "
              "curious and cheeky, steady medium tempo around 110 bpm.",
    "trouble": "Tense comedic trouble: staccato low strings and bassoon, ticking percussion, a sense that something "
               "unfair is happening, slightly faster, around 120 bpm, building.",
    "sad": "Sad and gentle: slow solo piano with soft warm strings, lonely and touching, around 70 bpm.",
    "payback": "Confident payback moment: punchy hip hop drums with cheeky brass stabs and pizzicato, triumphant and "
               "funny, around 100 bpm, big energy.",
    "happy": "Warm happy ending: bright ukulele, hand claps, glockenspiel, cheerful and relieved, around 115 bpm.",
    "scary": "Creepy suspense: dark low drones, slow eerie music box, sparse hits, uneasy, around 80 bpm.",
    "christmas": "Cheeky Christmas comedy underscore: sleigh bells, pizzicato strings, celesta and glockenspiel over a "
                 "sneaky bouncing bass, light brushed drums, mischievous and warm, slowly building, around 105 bpm.",
    "school": "Cheeky classroom comedy underscore: pizzicato strings, clarinet and xylophone over a sneaky walking bass, a "
              "ticking clock feel in the light percussion, mischievous and slowly building, around 108 bpm.",
    "carnival": "Cheeky fairground underscore: playful calliope organ and pizzicato strings over a sneaky bouncing "
                "bass line, light brushed drums, mischievous and slowly building, around 105 bpm.",
}
MOOD_DEFAULT = "sneaky"


def music_plan(story, words):
    """Abschnitte der Musik aus dem Drehbuch und den Wortzeiten -> [(Start, Ende, Stimmung)], lueckenlos ab 0."""
    total = max((w["t1"] for w in words), default=0.0) + 0.6
    starts = {ln: t0 for ln, t0, _t1, _lo, _hi in _line_spans(words)}
    marks = []
    for line, mood in (story.get("music") or [(0, MOOD_DEFAULT)]):
        t = 0.0 if line <= 0 else starts.get(line)
        if t is None or mood not in MOODS:
            continue
        marks.append((max(0.0, t - 0.15), mood))
    marks.sort()
    if not marks or marks[0][0] > 0.01:
        marks.insert(0, (0.0, marks[0][1] if marks else MOOD_DEFAULT))
    out = []
    for i, (t0, mood) in enumerate(marks):
        t1 = marks[i + 1][0] if i + 1 < len(marks) else total
        if out and (t1 - t0 < MUSIC_MIN or out[-1][2] == mood):
            out[-1] = (out[-1][0], t1, out[-1][2])            # zu kurz oder gleiche Stimmung: zum Vorgaenger
        else:
            out.append((t0, t1, mood))
    if len(out) > 1 and out[0][1] - out[0][0] < MUSIC_MIN:
        out[1] = (0.0, out[1][1], out[1][2])
        out.pop(0)
    return out


def _compose(key, mood, seconds, tick=None, cancelled=None):
    """Ein Stueck von ElevenLabs Music -> mp3-Bytes. Neuestes Modell zuerst; kennt das Konto es nicht, das aeltere."""
    body = {"prompt": MUSIC_BED + MOODS[mood], "music_length_ms": int(max(3.0, min(600.0, seconds)) * 1000),
            "force_instrumental": True}
    last = None
    for model in MUSIC_MODELS:
        try:
            return _waiting(lambda m=model: _call("POST", "/v1/music", key, dict(body, model_id=m),
                                                  query={"output_format": "mp3_44100_128"}, timeout=600, raw=True),
                            tick, cancelled, limit=600)
        except StoryFatal:
            raise
        except StoryError as e:
            last = e
            if cancelled and cancelled():
                raise
    low = str(last).lower()
    if "401" in low or "403" in low or "permission" in low or "not available" in low or "plan" in low:
        raise StoryFatal(_("Your ElevenLabs plan or key can't make music. Allow “Music Generation” for the key, or put your own music.mp3 into the story folder."))  # noqa: E501
    raise last


def make_music(cfg, sid, key, progress=None, cancelled=None):
    """Musik fuer die ganze Story -> music.mp3 im Story-Ordner (so lang wie die Stimme), music.json mit dem Plan."""
    story = get(sid)
    d = story_dir(cfg, sid, make=True)
    try:
        ensure_level(cfg, sid)                     # aeltere Stimme erst auf den heutigen Stand (Tempo, Pausen)
    except StoryError:
        pass
    try:
        with open(os.path.join(d, "words.json"), encoding="utf-8") as f:
            words = json.load(f)
    except (OSError, ValueError):
        raise StoryError(_("Make the voice first."))
    ff = _ffmpeg()
    if not ff:
        raise StoryError(_("ffmpeg is missing."))
    plan = music_plan(story, words)
    total = plan[-1][1]
    prog0 = progress or (lambda p, l=None: None)
    n_new = make_sounds(cfg, story, key, progress=lambda p, l=None: prog0(0.3 * p, l), cancelled=cancelled)

    def prog(p, l=None):
        prog0((0.3 if n_new else 0.0) + (0.7 if n_new else 1.0) * p, l)
    tmp = tempfile.mkdtemp(prefix="snip_music_")
    try:
        parts = []
        for i, (t0, t1, mood) in enumerate(plan):
            if cancelled and cancelled():
                raise StoryError(_("Cancelled"))
            # Laenge so, dass die Ueberblendung genau auf der Grenze liegt
            need = (t1 - t0) + (MUSIC_XFADE / 2 if i == 0 else MUSIC_XFADE) * (len(plan) > 1) \
                - (MUSIC_XFADE / 2 if i == len(plan) - 1 and len(plan) > 1 else 0.0)
            lo, hi = 0.04 + 0.88 * i / len(plan), 0.04 + 0.88 * (i + 1) / len(plan)
            prog(lo, _("ElevenLabs is composing …"))
            data = _compose(key, mood, need + 1.5, cancelled=cancelled,
                            tick=lambda el, lo=lo, hi=hi: prog(min(hi - 0.01, lo + (hi - lo) * el / 60.0),
                                                               _("ElevenLabs is composing …")))
            if cancelled and cancelled():
                raise StoryError(_("Cancelled"))
            path = os.path.join(tmp, f"part{i}.mp3")
            with open(path, "wb") as f:
                f.write(data)
            parts.append((path, need))
        prog(0.94, _("ElevenLabs is composing …"))
        args, flt = [], []
        for i, (path, need) in enumerate(parts):
            args += ["-i", path]
            flt.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,apad=pad_dur={need:.3f},"
                       f"atrim=duration={need:.3f},asetpts=PTS-STARTPTS[p{i}]")
        cur = "[p0]"
        for i in range(1, len(parts)):
            flt.append(f"{cur}[p{i}]acrossfade=d={MUSIC_XFADE:.2f}:c1=tri:c2=tri[x{i}]")
            cur = f"[x{i}]"
        flt.append(f"{cur}loudnorm=I=-23:TP=-2:LRA=11,afade=t=in:st=0:d=0.3,"
                   f"afade=t=out:st={max(0.0, total - 1.2):.3f}:d=1.2,atrim=duration={total:.3f}[out]")
        out = os.path.join(d, MUSIC_FILE)
        part = out + ".part.mp3"
        r = subprocess.run([ff, "-hide_banner", "-v", "error", "-y", *args, "-filter_complex", ";".join(flt),
                            "-map", "[out]", "-ar", "44100", "-c:a", "libmp3lame", "-b:a", "192k", part],
                           capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
        if r.returncode != 0 or not os.path.isfile(part):
            raise StoryError("ffmpeg: " + (r.stderr or "?").strip()[-300:])
        os.replace(part, out)
        with open(os.path.join(d, "music.json"), "w", encoding="utf-8") as f:
            json.dump({"plan": [{"t0": round(a, 3), "t1": round(b, 3), "mood": m} for a, b, m in plan],
                       "seconds": round(total, 2)}, f, ensure_ascii=False)
        prog(1.0, _("Music and sounds ready"))
        return {"folder": d, "music": out, "seconds": round(total, 1), "parts": len(parts), "sounds": n_new}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# --------------------------------------------------------------------------------------------- Geraeusche
# Kurze Geraeusche an den passenden Stellen (Zischen, Schrei, Lachen, Platscher ...), wie bei den Vorbildern: fast jede
# Handlung hat ihren Ton. Jede Story nennt unter "sfx" ihre Stellen als (Zeile, Wort, Name[, dB]). Die Geraeusche macht
# ElevenLabs einmal und legt sie in den gemeinsamen Ordner "sounds" (eigene Dateien dort werden nicht ueberschrieben).
SOUND_DIR = "sounds"
SOUND_MODEL = "eleven_text_to_sound_v2"
SOUNDS = {
    "whoosh": ("Fast cartoon whoosh, something flies through the air, short swish", 0.6),
    "sizzle": ("Loud sizzling hiss, hot coal searing, steam hissing, close up", 1.4),
    "clang": ("Heavy metallic clang, a rock hits a metal barbecue grill, short", 0.8),
    "hit": ("Short punchy impact thump with a small fiery burst", 0.6),
    "scream": ("Adult man lets out a short sudden yelp of pain, cartoonish scream", 1.0),
    "laugh": ("A mean man laughing mockingly, short smug chuckle", 1.4),
    "gasp": ("A man gasps loudly in shock, short", 0.7),
    "boing": ("Cartoon boing, springy jump sound, short", 0.5),
    "splash": ("Big water splash, a heavy person jumps into a small paddling pool", 1.3),
    "clatter": ("Metal kitchen tongs dropping and clattering on a stone floor", 0.8),
    "thud": ("Dull landing thud, feet hit grass after a jump", 0.5),
    "ding": ("Bright happy bell ding, short sparkle chime", 0.8),
    "pop": ("Short cartoon pop", 0.5),
    "sad": ("Sad descending cartoon trombone, wah wah, short", 1.2),
    "zap": ("Sharp electric zap, short high voltage spark snap", 0.5),
    "buzz": ("Loud electric buzzing hum with crackling sparks, high voltage machine running", 1.8),
    "fair": ("Busy fairground ambience at night, distant carnival music, crowd chatter, rides", 3.0),
    "coin": ("A single coin dropped on a wooden counter, short", 0.6),
    "click": ("Heavy mechanical foot pedal clunk, short", 0.5),
    "crowd": ("A small crowd gasps in amazement, excited murmur", 1.8),
    "crash": ("Big crash into a shelf, boxes and plush toys tumbling down", 1.5),
    "powerdown": ("Power outage, electricity winding down with a descending hum, everything shuts off", 1.5),
    "cheer": ("A small crowd cheering and clapping happily", 2.0),
    "familygasp": ("A family at a dinner table gasps in shock at the same time, short", 0.8),
    "rip": ("Wrapping paper being ripped open fast, short crisp tear", 0.8),
    "switch": ("A plastic power switch clicks on, followed by a short electronic power-up blip", 0.6),
    "beep": ("Metal detector beeping, fast urgent electronic beeps", 1.6),
    "beepfast": ("Metal detector going crazy, very fast continuous high-pitched beeping, getting louder", 1.6),
    "treecrash": ("A Christmas tree crashes to the floor, glass ornaments jingle and clatter, small bells jingle", 1.8),
    "classlaugh": ("A classroom of kids bursts out laughing together, short", 1.8),
    "stitch": ("Fabric seam tears open by one stitch, tiny sharp rip and pop", 0.5),
    "squish": ("Wet squish, someone sits down on an open tube of glue, short and funny", 0.6),
    "doorbang": ("A wooden chair slams into a door frame and jams, loud wooden bang with a short rattle", 0.9),
    "tick": ("A stopwatch ticking fast, close up, clean", 1.0),
    "pat": ("Three friendly pats on a plastic chair, short dull knocks", 0.9),
    "treehit": ("Someone bumps into a Christmas tree, branches rustle, a few ornaments jingle, short", 0.8),
    "slip": ("Cartoon slip, someone slips on paper, quick squeaky slide up", 0.5),
    "tink": ("A small metal ring bouncing a few times on a wooden floor, tiny tinks", 0.9),
}
SOUND_GAIN = -7.0           # dB unter Vollpegel, wenn die Story nichts anderes sagt


def sound_dir(cfg, make=False):
    d = os.path.join(base_dir(cfg), SOUND_DIR)
    if make:
        os.makedirs(d, exist_ok=True)
    return d


def sound_path(cfg, name):
    p = os.path.join(sound_dir(cfg), name + ".mp3")
    return p if os.path.isfile(p) else None


def sound_cues(cfg, story, words):
    """-> [(Zeit, Datei, dB)] fuer alle Stellen der Story, zu denen es das Geraeusch gibt."""
    by = {}
    for w in words:
        by.setdefault(w.get("line"), []).append(w)
    out = []
    for cue in story.get("sfx") or []:
        line, word, name = cue[0], cue[1], cue[2]
        ws = by.get(line) or []
        p = sound_path(cfg, name)
        if not ws or not p:
            continue
        n_text = max(1, len(spoken(story["lines"][line][1]).split()))
        k = min(word, len(ws) - 1) if len(ws) == n_text else min(len(ws) - 1, int(round(word * len(ws) / n_text)))
        out.append((max(0.0, float(ws[k]["t0"]) - 0.03), p, float(cue[3]) if len(cue) > 3 else SOUND_GAIN))
    return sorted(out)


def make_sounds(cfg, story, key, progress=None, cancelled=None):
    """Fehlende Geraeusche der Story von ElevenLabs holen (auf gleichen Spitzenpegel gebracht). -> Anzahl neuer"""
    need = [n for n in dict.fromkeys(c[2] for c in story.get("sfx") or []) if n in SOUNDS and not sound_path(cfg, n)]
    if not need:
        return 0
    ff = _ffmpeg()
    d = sound_dir(cfg, make=True)
    done = 0
    for i, name in enumerate(need):
        if cancelled and cancelled():
            raise StoryError(_("Cancelled"))
        if progress:
            progress(i / len(need), _("ElevenLabs is making the sounds …"))
        text, secs = SOUNDS[name]
        data = _waiting(lambda: _call("POST", "/v1/sound-generation", key,
                                      {"text": text, "duration_seconds": secs, "prompt_influence": 0.5,
                                       "model_id": SOUND_MODEL}, query={"output_format": "mp3_44100_128"},
                                      timeout=180, raw=True), None, cancelled, limit=180)
        raw = os.path.join(d, name + ".raw.mp3")
        out = os.path.join(d, name + ".mp3")
        with open(raw, "wb") as f:
            f.write(data)
        ok = False
        if ff:
            # Spitzenpegel messen und auf -1 dB bringen, kurzes Ein-/Ausblenden gegen Knackser
            r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", raw, "-af", "volumedetect", "-f", "null", "-"],
                               capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
            m = re.search(r"max_volume:\s*(-?[\d.]+) dB", r.stderr or "")
            gain = max(-20.0, min(30.0, -1.0 - float(m.group(1)))) if m else 0.0
            r = subprocess.run([ff, "-hide_banner", "-v", "error", "-y", "-i", raw, "-af",
                                f"volume={gain:.2f}dB,afade=t=in:d=0.01,areverse,afade=t=in:d=0.08,areverse",
                                "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k", out],
                               capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
            ok = r.returncode == 0 and os.path.isfile(out)
        if ok:
            os.remove(raw)
        else:
            os.replace(raw, out)
        done += 1
    return done


def _tempo_ok(tempo):
    """"auto" oder ein Faktor zwischen 0,85 und 1,3."""
    if tempo is None or str(tempo).strip().lower() == "auto":
        return "auto"
    try:
        t = float(tempo)
    except (TypeError, ValueError):
        return "auto"
    return round(min(1.3, max(0.85, t)), 3)


def _silences(src):
    """Echte Stille im Ton -> [(von, bis)] in Sekunden (ffmpeg silencedetect)."""
    ff = _ffmpeg()
    if not ff or not os.path.isfile(src):
        return []
    r = subprocess.run([ff, "-hide_banner", "-nostats", "-i", src, "-af", f"silencedetect=noise={SIL_DB}dB:d={SIL_MIN}",
                        "-f", "null", "-"], capture_output=True, text=True, creationflags=NO_WINDOW, env=clean_env())
    out, start = [], None
    for m in re.finditer(r"silence_(start|end): (-?[\d.]+)", r.stderr or ""):
        if m.group(1) == "start":
            start = max(0.0, float(m.group(2)))
        elif start is not None:
            if float(m.group(2)) > start:
                out.append((start, float(m.group(2))))
            start = None
    return out


def _gap_cuts(words, tempo, sil):
    """Zu lange Sprechpausen kuerzen -> [(von, bis)] in Rohzeit. Geschnitten wird nur mitten in echter Stille (`sil` aus
    _silences): an beiden Raendern bleibt die halbe erlaubte Pause stehen, kein Wort wird angeschnitten. Wie lang die
    Pause bleiben darf, haengt am Satzzeichen des Wortes davor (Wort-ANFAENGE von ElevenLabs stimmen)."""
    import bisect
    starts = [float(w["t0"]) for w in words]
    cuts = []
    for a, b in sil or []:
        i = bisect.bisect_right(starts, (a + b) / 2) - 1
        if i < 0:                                       # Stille ganz am Anfang: bis kurz vor das erste Wort weg
            if b > 0.12:
                cuts.append((0.0, b - 0.06))
            continue
        if i >= len(words) - 1:                         # nach dem letzten Wort: so lassen
            continue
        prev, nxt = words[i], words[i + 1]
        end = str(prev.get("w") or "").rstrip('"\'”’)')[-1:]
        keep = KEEP_SENTENCE if (prev.get("line") != nxt.get("line") or end in ".!?…") else \
            KEEP_COMMA if end in ",;:" else KEEP_WORD
        keep *= tempo
        if (b - a) - keep >= CUT_MIN * tempo:
            cuts.append((a + keep / 2, b - keep / 2))
    return cuts


def _apply_cuts(words, cuts):
    """Wortzeiten nach dem Herausschneiden (ein Zeitpunkt in einem Schnitt rutscht an dessen Anfang)."""
    cuts = sorted(cuts)

    def at(t):
        gone = 0.0
        for a, b in cuts:
            if t >= b:
                gone += b - a
            elif t > a:
                return a - gone
            else:
                break
        return t - gone
    out = []
    for k, w in enumerate(words):
        t0 = at(float(w["t0"]))
        t1 = max(t0, at(float(w["t1"])))
        out.append(dict(w, t0=t0, t1=t1))
    for k in range(len(out) - 1):                       # ein Wort endet spaetestens, wenn das naechste anfaengt
        out[k]["t1"] = max(out[k]["t0"], min(out[k]["t1"], out[k + 1]["t0"]))
    return out


def _auto_tempo(words, sil=None):
    """Faktor, mit dem die Stimme (nach dem Kuerzen der Pausen) auf TARGET_WPS kommt - nie langsamer als gesprochen,
    hoechstens TEMPO_MAX."""
    if len(words) < 3:
        return 1.0
    tempo = 1.0
    for _n in range(3):                                 # die erlaubte Pause haengt vom Tempo ab: kurz einpendeln
        cut = sum(b - a for a, b in _gap_cuts(words, tempo, sil))
        span = float(words[-1]["t1"]) - float(words[0]["t0"]) - cut
        if span <= 0.5:
            return 1.0
        tempo = min(TEMPO_MAX, max(1.0, TARGET_WPS / (len(words) / span)))
    return round(tempo, 3)


LEVEL = 4                 # Fassung der Aufbereitung (steht in tempo.json; aeltere Stimmen werden nachgezogen):
#                           2 = Lautstaerke je Zeile angeglichen, 3 = Sprechpausen nach Wortzeiten gekuerzt (schnitt in
#                           Woerter - ersetzt), 4 = nur echte Stille gekuerzt, Tempo hoechstens 1,15
LEVEL_TARGET = -16.0      # Ziel-Lautheit in LUFS (ueblich fuer Shorts)


def _line_spans(words):
    """Je Zeile (Start, Ende) aus den Wortzeiten; die Grenzen liegen in der Pause zwischen zwei Zeilen."""
    by = {}
    for w in words:
        a, b = by.get(w["line"], (w["t0"], w["t1"]))
        by[w["line"]] = (min(a, w["t0"]), max(b, w["t1"]))
    lines = sorted(by)
    out = []
    for i, ln in enumerate(lines):
        t0, t1 = by[ln]
        lo = 0.0 if i == 0 else (by[lines[i - 1]][1] + t0) / 2
        hi = None if i == len(lines) - 1 else (t1 + by[lines[i + 1]][0]) / 2
        out.append((ln, t0, t1, lo, hi))
    return out


def _lufs(ff, src, t0, t1):
    r = subprocess.run([ff, "-hide_banner", "-nostats", "-ss", f"{t0:.3f}", "-t", f"{max(0.05, t1 - t0):.3f}", "-i", src,
                        "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, creationflags=NO_WINDOW,
                       env=clean_env())
    val = None
    for line in (r.stderr or "").splitlines():
        m = re.match(r"\s*I:\s*(-?[\d.]+) LUFS", line)
        if m:
            val = float(m.group(1))
    return val if val is not None and val > -60 else None


def _level_filter(ff, src, words):
    """Jede Zeile auf dieselbe Lautheit (ElevenLabs spricht wuetende/andere Stimmen oft deutlich lauter) -> Filter"""
    spans = _line_spans(words)
    loud = {ln: _lufs(ff, src, t0, t1) for ln, t0, t1, _lo, _hi in spans if t1 - t0 >= 0.5}
    known = sorted(v for v in loud.values() if v is not None)
    if not known:
        return []
    mid = known[len(known) // 2]
    flt = []
    for ln, _t0, _t1, lo, hi in spans:
        cur = loud.get(ln)
        if cur is None:
            cur = mid                                    # sehr kurze Zeile: wie die Mitte behandeln
        gain = max(-12.0, min(9.0, LEVEL_TARGET - cur))
        when = f"between(t,{lo:.3f},{hi:.3f})" if hi is not None else f"gte(t,{lo:.3f})"
        flt.append(f"volume=volume={gain:.2f}dB:enable='{when}'")
    flt.append("alimiter=limit=0.89:attack=3:release=60:level=disabled")
    return flt


def _atempo(src, dst, tempo, words=None, cuts=None):
    ff = _ffmpeg()
    if not ff:
        raise StoryError(_("ffmpeg is missing."))
    part = dst + ".part.mp3"
    chain = _level_filter(ff, src, words) if words else []
    if cuts:
        # Pausen raus: die Schnitte liegen mitten in gemessener Stille
        drop = "+".join(f"between(t,{a:.3f},{b:.3f})" for a, b in cuts)
        chain.append(f"aselect='not({drop})',asetpts=N/SR/TB")
    if abs(tempo - 1.0) > 1e-3:
        chain.append(f"atempo={tempo:.3f}")
    af = ["-filter:a", ",".join(chain)] if chain else []
    r = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", src, *af, "-c:a", "libmp3lame",
                        "-b:a", "192k", "-f", "mp3", part], capture_output=True, text=True, creationflags=NO_WINDOW,
                       env=clean_env())
    if r.returncode != 0 or not os.path.isfile(part):
        raise StoryError("ffmpeg: " + (r.stderr or "")[-300:])
    os.replace(part, dst)


def set_tempo(cfg, sid, tempo):
    """voice.mp3 + words.json im Tempo neu aus voice_raw.mp3 + words_raw.json (kostet kein Guthaben). -> Tempo"""
    tempo = _tempo_ok(tempo)
    d = story_dir(cfg, sid)
    raw, wraw = os.path.join(d, "voice_raw.mp3"), os.path.join(d, "words_raw.json")
    voice, wpath = os.path.join(d, "voice.mp3"), os.path.join(d, "words.json")
    if not (os.path.isfile(raw) and os.path.isfile(wraw)):
        if not (os.path.isfile(voice) and os.path.isfile(wpath)):
            return None
        shutil.copyfile(voice, raw)                  # aeltere Stimme ohne Rohfassung: die bisherige ist die Rohfassung
        shutil.copyfile(wpath, wraw)
    with open(wraw, encoding="utf-8") as f:
        words = json.load(f)
    auto = tempo == "auto"
    sil = _silences(raw)
    if auto:
        tempo = _auto_tempo(words, sil)
    tempo = min(tempo, TEMPO_MAX) if auto else tempo
    _keep_take_words(d)
    cuts = _gap_cuts(words, tempo, sil)
    _atempo(raw, voice, tempo, words, cuts)
    out = [dict(w, t0=round(w["t0"] / tempo, 3), t1=round(w["t1"] / tempo, 3)) for w in _apply_cuts(words, cuts)]
    with open(wpath, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    with open(os.path.join(d, "tempo.json"), "w", encoding="utf-8") as f:
        json.dump({"tempo": tempo, "auto": auto, "level": LEVEL, "cut": round(sum(b - a for a, b in cuts) / tempo, 2)}, f)
    return tempo


TAKE_WORDS = "take_words.json"      # in clips/: die Wortzeiten, zu denen die Roblox-Aufnahme gedreht wurde


def _keep_take_words(d):
    """Bevor sich die Wortzeiten aendern: gibt es schon eine Roblox-Aufnahme, merken, zu welchen Zeiten sie gedreht
    wurde - der Schnitt zieht das Bild dann auf die neuen Zeiten (storycut), statt dass neu gedreht werden muss."""
    clips = os.path.join(d, "clips")
    keep, wpath = os.path.join(clips, TAKE_WORDS), os.path.join(d, "words.json")
    try:
        has_take = any(f.lower().startswith("take.") and f.lower().endswith((".mp4", ".mov", ".mkv"))
                       for f in os.listdir(clips))
    except OSError:
        return
    if has_take and not os.path.isfile(keep) and os.path.isfile(wpath):
        try:
            shutil.copyfile(wpath, keep)
        except OSError:
            pass


def ensure_level(cfg, sid):
    """Stimme von vor dem Lautstaerke-Ausgleich nachziehen (gleiches Tempo, kein Guthaben, Wortzeiten bleiben)."""
    try:
        with open(os.path.join(story_dir(cfg, sid), "tempo.json"), encoding="utf-8") as f:
            j = json.load(f)
    except Exception:
        return False
    if j.get("level") == LEVEL:
        return False
    set_tempo(cfg, sid, "auto" if j.get("auto") else j.get("tempo", 1.0))
    return True


def story_tempo(cfg, sid):
    try:
        with open(os.path.join(story_dir(cfg, sid), "tempo.json"), encoding="utf-8") as f:
            return float(json.load(f)["tempo"])
    except Exception:
        return None


def _first_sentence(text, limit=170):
    t = text.strip()
    m = re.search(r"^(.{20,%d}?[.!?])(\s|$)" % limit, t)
    if m:
        return m.group(1)
    return t if len(t) <= limit else t[:limit].rsplit(" ", 1)[0] + " …"


def sample_text(role, sid=None):
    """Probe-Satz fuer eine Figur: ihr erster Satz in dieser Story (sonst in der ersten, in der sie vorkommt)."""
    order = [s for s in STORIES if s["id"] == sid] + [s for s in STORIES if s["id"] != sid]
    for st in order:
        for who, text in st["lines"]:
            if who == role:
                return _first_sentence(text)
    return "I couldn't believe what I was seeing. And that was only the beginning."


def sample(cfg, key, role, vid, tempo=None, sid=None):
    """Probe: der erste Satz der Figur in dieser Stimme, im eingestellten Tempo -> mp3 (wird gemerkt)."""
    tempo = _tempo_ok(tempo if tempo is not None else cfg.get("story_tempo", TEMPO_DEFAULT))
    text = sample_text(role, sid)
    import hashlib
    h = hashlib.sha1(f"{vid}|{text}|{MODEL_DIALOG}".encode("utf-8")).hexdigest()[:10]
    d = os.path.join(base_dir(cfg), "_proben")
    os.makedirs(d, exist_ok=True)
    raw = os.path.join(d, f"{role}_{vid}_{h}.mp3")
    wfile = raw + ".json"
    if tempo == "auto" and os.path.isfile(raw) and os.path.isfile(wfile):
        with open(wfile, encoding="utf-8") as f:
            tempo = _auto_tempo(json.load(f))
    if tempo != "auto" and os.path.isfile(os.path.join(d, f"{role}_{vid}_{h}_x{tempo:.2f}.mp3")):
        return os.path.join(d, f"{role}_{vid}_{h}_x{tempo:.2f}.mp3")
    if not os.path.isfile(raw):
        def once():
            # derselbe Weg wie bei der ganzen Story, damit die Probe genauso klingt
            try:
                return _dialogue([{"text": text, "voice_id": vid}], key, timeout=120)[0]
            except StoryFatal:
                raise
            except StoryError as e:
                if _not_found(e):
                    raise
                return _call("POST", f"/v1/text-to-speech/{vid}/with-timestamps", key,
                             {"text": spoken(text), "model_id": MODEL_TTS}, query={"output_format": "mp3_44100_128"},
                             timeout=120)
        try:
            res = once()
        except StoryFatal:
            raise
        except StoryError as e:
            if not (_not_found(e) and add_to_account(key, vid)):
                raise
            res = once()
        audio = base64.b64decode(res.get("audio_base64") or "")
        if not audio:
            raise StoryError("ElevenLabs: no audio")
        with open(raw, "wb") as f:
            f.write(audio)
        chars, t0, t1 = _alignment(res)
        with open(wfile, "w", encoding="utf-8") as f:
            json.dump(words_from_chars(chars, t0, t1), f)
    if tempo == "auto":
        try:
            with open(wfile, encoding="utf-8") as f:
                tempo = _auto_tempo(json.load(f))
        except Exception:
            tempo = 1.0
    out = os.path.join(d, f"{role}_{vid}_{h}_x{tempo:.2f}.mp3")
    if not os.path.isfile(out):
        _atempo(raw, out, tempo)
    return out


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
        def tick(sec, model, k=k):
            if progress:
                part = min(0.95, sec / 75.0)          # ein Stueck dauert meist unter eineinhalb Minuten
                progress(0.05 + 0.85 * (k + part) / len(chunks),
                         _("ElevenLabs is speaking … {n}/{total}").format(n=k + 1, total=len(chunks))
                         + f" · {int(sec) // 60}:{int(sec) % 60:02d}")
        res, model = _dialogue(ch, key, tick=tick, cancelled=cancelled)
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
        raw.append({"chars": len(chars), "segments": vs, "model": model})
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
