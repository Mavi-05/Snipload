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

from .i18n import _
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
TARGET_WPS = 3.5                        # Woerter je Sekunde (die grossen Story-Shorts: 3,7-4,0)
TEMPO_MAX = 1.25                        # schneller klingt es gepresst

# --------------------------------------------------------------------------------------------- Stories
# Zeilen: (Rolle, Text). [whispers] usw. sind Regieanweisungen fuer die Stimme (eleven_v3), sie stehen nicht im Bild.
# Einstellungen: was die Kamera in Roblox zeigt, ab welcher Zeile (Kuerzel siehe roblox_shots.lua).
STORIES = [
    {
        # ~100 s. Vorbild fuer Art und Spannungsbogen: His Story "I've Never Felt Pain" (Wunsch 18.12.: "sowas
        # aehnliches"). Gleiche Idee (spuert keinen Schmerz, Nachbar schikaniert den Vater, zweimal haelt der Vater
        # ihn zurueck, beim dritten Mal dreht er den Spiess um) - eigene Worte, eigene Einzelheiten, harmloser Schluss.
        "id": "no-pain-neighbor",
        "title": "My neighbor didn't know I can't feel pain 🔥",
        "set": "backyard",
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
        "cast": {
            # stellt die Falle, ist selbst die Diebin - streng, dann ertappt
            "mom": ("Mom", "Sets a flour trap for the cookie thief – and is the thief herself",
                    ["dRRLDzRFSmezEXHCe9CL", "OQrrlJzzrWm1BHlZomP5", "QtY3JBOUKEB5xzrRfOKc", "Qhy2bSYK542yAXdN9GOb"]),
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
    video = os.path.join(d, _video_name(story))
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
            "video": video if os.path.isfile(video) else None}


def listing(cfg):
    out = []
    for s in STORIES:
        cast = cast_for(cfg, s)
        mine = (cfg.get("story_casts") or {}).get(s["id"]) or {}
        chars = []
        for c in characters(s):
            info = char_info(s, c)
            chars.append({"id": c, "label": _(info["label"]), "desc": info["desc"], "picks": info["picks"],
                          "voice": cast.get(c), "mine": c in mine})
        out.append({"id": s["id"], "title": s["title"], "words": word_count(s), "est_s": est_seconds(s),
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
def _call(method, path, key, body=None, query=None, timeout=180):
    url = API + path
    if query:
        url += "?" + "&".join(f"{k}={v}" for k, v in query.items())
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "xi-api-key": key, "Content-Type": "application/json", "Accept": "application/json",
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
            out = json.loads(r.read().decode("utf-8"))
        _log(f"{what} -> ok {time.time() - t0:.1f}s")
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
            txt = _("Your ElevenLabs key is missing a permission ({perm}). In ElevenLabs, allow “Text to Speech” and “Voices: Write” for the key, or create a new key.")  # noqa: E501
            raise StoryFatal(txt.format(perm=m.group(1) if m else "?"))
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


def main_with_own(vlist, current=None, seen=()):
    """Stimme der Hauptfigur: ein neuer eigener Klon (noch nicht in seen) wird sie - einmal je Klon, danach bleibt,
    was der Nutzer selbst waehlt. Gibt es die Wahl nicht mehr: der neueste Klon, sonst mein erster Vorschlag.
    -> (voice_id, seen neu, id des neuen Klons oder None)"""
    ok = {v["id"] for v in vlist} | set(VOICES)
    seen = set(seen or ())
    own = own_voices(vlist)
    new = next((v for v in own if v not in seen), None)
    if new:
        main = new
    elif current in ok:
        main = current
    else:
        main = own[0] if own else MAIN_PICKS[0]
    return main, sorted(seen | set(own)), new


def characters(story):
    """Figuren der Story ausser der Hauptfigur, in der Reihenfolge ihres ersten Auftritts."""
    return [r for r in roles(story) if r != MAIN]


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
        picks = char_info(story, c)["picks"]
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


def _tempo_ok(tempo):
    """"auto" oder ein Faktor zwischen 0,85 und 1,3."""
    if tempo is None or str(tempo).strip().lower() == "auto":
        return "auto"
    try:
        t = float(tempo)
    except (TypeError, ValueError):
        return "auto"
    return round(min(1.3, max(0.85, t)), 3)


def _auto_tempo(words):
    """Faktor, mit dem die Stimme auf TARGET_WPS kommt (nie langsamer als gesprochen, hoechstens TEMPO_MAX)."""
    if len(words) < 3:
        return 1.0
    span = float(words[-1]["t1"]) - float(words[0]["t0"])
    if span <= 0.5:
        return 1.0
    return round(min(TEMPO_MAX, max(1.0, TARGET_WPS / (len(words) / span))), 3)


LEVEL = 2                 # Fassung des Lautstaerke-Ausgleichs (steht in tempo.json; aeltere Stimmen werden nachgezogen)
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


def _atempo(src, dst, tempo, words=None):
    ff = _ffmpeg()
    if not ff:
        raise StoryError(_("ffmpeg is missing."))
    part = dst + ".part.mp3"
    chain = _level_filter(ff, src, words) if words else []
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
    if auto:
        tempo = _auto_tempo(words)
    _atempo(raw, voice, tempo, words)
    out = [dict(w, t0=round(w["t0"] / tempo, 3), t1=round(w["t1"] / tempo, 3)) for w in words]
    with open(wpath, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    with open(os.path.join(d, "tempo.json"), "w", encoding="utf-8") as f:
        json.dump({"tempo": tempo, "auto": auto, "level": LEVEL}, f)
    return tempo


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
