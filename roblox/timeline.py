"""Roblox-Stories: Ablaufplan (Timeline) fuer den Regisseur in Roblox aus Drehbuch + Wortzeiten.

    python roblox/timeline.py <words.json> <story-id> [ausgabe.json]

Jede Einstellung haengt an einem Wort einer Zeile ("Zeile 4, Wort 10"); mit den Zeiten aus words.json (von
ElevenLabs, schon im eingestellten Tempo) wird daraus eine Zeit in Sekunden. Geschnitten wird kurz vor dem Wort.
Zusaetzlich: welche Figur wann spricht (Mund bewegt sich), Gesamtlaenge.
"""
import json
import os
import sys

LEAD = 0.05            # Schnitt so viel vor dem Wort
O = (400.0, 0.0, 0.0)  # Ursprung des Kuechen-Sets (wie in set_kitchen.luau)


def W(x, y, z):
    """Position relativ zum Kuechen-Set -> Weltkoordinaten"""
    return [round(O[0] + x, 3), round(O[1] + y, 3), round(O[2] + z, 3)]


def cam(kind, **kw):
    kw["kind"] = kind
    return {"cam": kw}


def act(name, **kw):
    kw["actor"] = name
    return kw


def prop(name, **kw):
    kw["prop"] = name
    return kw


def light(kind):
    return {"light": kind}


# --------------------------------------------------------------------------------------------- Pilot
# Rollen -> Figuren; der Erzaehler ist der Junge, spricht aber nur sichtbar, wo es in "say" steht
REPORT_CARD = {
    "roles": {"narrator": "Kid", "dad": "Dad", "mom": "Mom", "sister": "Sister"},
    "say": {3: (0, 0), 7: (0, None)},
    "actors": [
        {"name": "Kid", "place": "Kid_Freezer", "face": "sly"},
        {"name": "Dad", "place": "Dad_Kitchen", "face": "calm"},
        {"name": "Mom", "place": "Mom_FrontDoor", "face": "happy"},
        {"name": "Sister", "place": "Sister_Door", "face": "excited"},
    ],
    "start": [
        prop("FreezerDoor", door=105, dur=0.01),
        prop("ReportCard", show=True),
        act("Kid", pose="hold_right", hold="ReportCard", up=True, off=[0, 0.1, -0.35, 0, 180, 0]),
    ],
    "beats": [
        # 0 Aufhaenger: "I hid my report card in the freezer, and somehow my dad ended up in more trouble than me."
        (0, 0, cam("povprop", actor="Kid", prop="ReportCard", fov=42)),
        (0, 5, cam("close", actor="Kid", side=25), act("Kid", face="sly", pose="push")),
        (0, 8, cam("close", actor="Dad", side=-10), act("Dad", face="panic", pale=0.35)),
        (0, 14, cam("close", actor="Kid", side=-20), act("Kid", face="smug"), act("Dad", face="calm", pale=0)),
        # 1 "I shoved it behind the frozen peas and slammed the freezer shut. When I turned around, Dad was standing right behind me."
        (1, 0, cam("mark", name="Cam_Freezer", fov=48), act("Kid", face="nervous")),
        (1, 2, act("Kid", hold=False), prop("ReportCard", to=W(8.0, 4.0, 10.45), rot=[0, 0, 0], dur=0.35)),
        (1, 5, cam("insert", prop="Peas", dist=1.6, dir=[0.15, 0.55, -1])),
        (1, 7, cam("full", actor="Kid", side=70), act("Kid", pose="push")),
        (1, 8, prop("FreezerDoor", door=0, dur=0.22), act("Kid", pose="idle")),
        (1, 12, cam("medium", actor="Kid", side=170), act("Dad", place="Dad_Behind", face="suspicious", pose="arms_crossed")),
        (1, 14, act("Kid", place="Kid_FreezerTurned", face="calm")),
        (1, 16, cam("low", actor="Dad", side=0, dist=3.0), act("Kid", face="shocked")),
        (1, 18, cam("close", actor="Kid", side=10), act("Kid", face="shocked", pose="shocked")),
        # 2 Papa: "What are you hiding?"
        (2, 0, cam("close", actor="Dad", side=-15), act("Dad", face="suspicious")),
        # 3 "Nothing! I said that way too fast."
        (3, 0, cam("close", actor="Kid", side=0), act("Kid", face="fakesmile", pose="idle")),
        (3, 1, cam("ecu", actor="Kid", side=20), act("Kid", face="nervous")),
        # 4 "My report card had a giant red F in math, and Dad had one rule. One F, and my gaming PC goes to the basement. For a month."
        (4, 0, cam("insert", prop="ReportCard", dist=1.5, dir=[0.1, 0.3, -1]), act("Kid", face="nervous")),
        (4, 5, cam("insert", prop="ReportCard", dist=0.95, dir=[0.05, 0.15, -1], push=0.05)),
        (4, 10, cam("low", actor="Dad", side=15), act("Dad", face="strict", pose="point")),
        (4, 15, cam("close", actor="Dad", side=-10), act("Dad", pose="point")),
        (4, 18, cam("mark", name="Cam_Basement"), light("basement")),
        (4, 25, cam("close", actor="Kid", side=-15), light("day"), act("Kid", face="sad"), act("Dad", pose="arms_crossed")),
        # 5 Papa: "Good. Because tonight, I'm making my famous homemade ice cream."
        (5, 0, cam("close", actor="Dad", side=10), act("Dad", face="calm", pose="idle")),
        (5, 1, cam("medium", actor="Dad", side=-15), act("Dad", hat="ChefHat", pose="chef", face="proud")),
        (5, 8, cam("close", actor="Kid", side=0), act("Kid", face="panic")),
        # 6 "He reached for the freezer. I jumped in front of it so fast, I almost knocked over the fruit bowl."
        (6, 0, cam("full", actor="Dad", side=60), act("Dad", walk="Dad_Reach", dur=0.7, pose="reach", face="happy"),
         act("Kid", place="Kid_SisterScene", face="panic")),
        (6, 5, cam("medium", actor="Kid", side=0, shake=0.6), act("Kid", place="Kid_Block", pose="block", face="panic"),
         act("Dad", place="Dad_Behind", pose="idle", face="confused")),
        (6, 13, cam("insert", prop="FruitBowl", dist=2.2, dir=[-0.4, 0.5, -1], shake=1.2)),
        # 7 Junge: "I'll get the ice! You relax!"
        (7, 0, cam("close", actor="Kid", side=-10), act("Kid", face="fakesmile", pose="idle")),
        (7, 4, cam("ots", actor="Dad", to="Kid"), act("Kid", pose="hand_out")),
        # 8 "I grabbed the ice tray, kicked the door shut, and thought I was safe. Then my little sister walked in."
        (8, 0, act("Kid", place="Kid_Freezer", pose="reach", face="nervous"), prop("FreezerDoor", door=105, dur=0.15),
         act("Dad", walk="Dad_Counter", dur=0.8, face="happy"), cam("mark", name="Cam_Freezer", fov=50)),
        (8, 2, act("Kid", hold="IceTray", pose="hold_right", off=[0, -0.2, -0.3, 0, 0, 0])),
        (8, 5, cam("full", actor="Kid", side=75), act("Kid", pose="kick")),
        (8, 6, prop("FreezerDoor", door=0, dur=0.2)),
        (8, 9, cam("close", actor="Kid", side=-20), act("Kid", pose="hold_right", face="proud")),
        (8, 14, cam("mark", name="Cam_Door"), act("Sister", walk="Sister_In", dur=1.8)),
        (8, 17, cam("medium", actor="Sister", side=0, track=True), act("Sister", face="excited")),
        # 9 Schwester: "I want a popsicle!"
        (9, 0, cam("close", actor="Sister", side=10), act("Sister", face="excited", pose="hand_out")),
        # 10 "She yanked the freezer open, and the corner of my report card ... She looked at it. She looked at me. Then she held out her hand."
        (10, 0, cam("mark", name="Cam_WideFridge"), act("Sister", place="Sister_Freezer", pose="grab_door", face="happy"),
         act("Kid", place="Kid_SisterScene", hold=False, face="nervous", pose="idle"), prop("IceTray", show=False)),
        (10, 1, prop("FreezerDoor", door=110, dur=0.25)),
        (10, 5, cam("close", actor="Sister", side=40, dist=3.2), act("Sister", pose="idle", face="calm")),
        (10, 7, cam("insert", prop="ReportCard", dist=1.2, dir=[-0.2, 0.1, -1])),
        (10, 20, cam("ecu", actor="Sister", side=25), act("Sister", face="suspicious")),
        (10, 24, cam("ots", actor="Kid", to="Sister"), act("Sister", place="Sister_Turn", face="sly")),
        (10, 27, cam("close", actor="Kid", side=0), act("Kid", face="panic")),
        (10, 28, cam("medium", actor="Sister", side=0), act("Sister", pose="hand_out", face="smug")),
        # 11 Schwester: "Five dollars."
        (11, 0, cam("close", actor="Sister", side=-10), act("Sister", face="sly")),
        # 12 "I paid her. My whole allowance. Gone. And then the front door opened."
        (12, 0, cam("insert", prop="Money", dist=1.4, dir=[0.6, 0.5, -1]), prop("Money", show=True),
         act("Kid", hold="Money", pose="hand_out", off=[0, -0.15, -0.2, 0, 0, 0])),
        (12, 3, cam("close", actor="Kid", side=15), act("Kid", face="cry", pose="sad")),
        (12, 6, cam("close", actor="Sister", side=-20), act("Kid", hold=False),
         act("Sister", hold="Money", pose="hold_right", face="laugh", off=[0, -0.15, -0.2, 0, 0, 0])),
        (12, 7, cam("mark", name="Cam_Hall"), prop("FrontDoor", door=-95, dur=0.5),
         prop("Bag1", show=True), prop("Bag2", show=True),
         act("Mom", hold="Bag1", hand="RightHand", pose="carry_low", off=[0, -0.75, 0, 0, 0, 0]),
         act("Mom", hold="Bag2", hand="LeftHand", off=[0, -0.75, 0, 0, 0, 0])),
        # 13 Mama: "Who wants to help me with the groceries?"
        (13, 0, cam("medium", actor="Mom", side=0, track=True), act("Mom", walk="Mom_Hall", dur=1.4, face="happy")),
        (13, 4, cam("close", actor="Kid", side=-10), act("Kid", face="panic", pose="idle"),
         act("Sister", place="Sister_In", hold=False, pose="idle", face="happy"), prop("Money", show=False)),
        # 14 "She had three bags of frozen food, and the freezer was already full. So she started pulling everything out.
        #     The ice cream. The fish sticks. The peas."
        (14, 0, cam("medium", actor="Mom", side=20), act("Mom", place="Mom_Kitchen", face="calm")),
        (14, 7, cam("mark", name="Cam_Freezer", fov=55), prop("FreezerDoor", door=105, dur=0.01)),
        (14, 13, cam("mark", name="Cam_WideFridge"), act("Mom", place="Mom_Freezer", hold=False, pose="reach"),
         act("Mom", hold=False, hand="LeftHand"), prop("Bag1", to=W(5.5, 3.6, 10.6), dur=0.01),
         prop("Bag2", to=W(4.3, 3.6, 10.7), dur=0.01), prop("Bag3", show=True), prop("Bag3", to=W(3.2, 3.6, 10.6), dur=0.01),
         act("Kid", place="Kid_Lineup", face="nervous"), act("Dad", place="Dad_Lineup", hat="", pose="idle", face="calm")),
        (14, 19, cam("close", actor="Mom", side=30), act("Mom", hold="IceCream", pose="hold_right", face="calm")),
        (14, 22, cam("insert", prop="FishSticks", dist=1.4, dir=[0.3, 0.3, -1], track=True),
         act("Mom", hold="FishSticks"), prop("IceCream", to=W(5.0, 3.35, 10.0), dur=0.01)),
        (14, 25, cam("insert", prop="Peas", dist=1.3, dir=[0.2, 0.3, -1], track=True, push=0.06),
         act("Mom", hold="Peas"), prop("FishSticks", to=W(6.2, 3.2, 10.1), dur=0.01), prop("ReportCard", show=False)),
        # 15 Fluestern: "I couldn't breathe."
        (15, 0, cam("ecu", actor="Kid", side=0, shake=0.4), act("Kid", face="scared")),
        # 16 "She shook the bag, and a paper fell out. But it wasn't mine. It was yellow, wrinkled, and really, really old."
        (16, 0, cam("close", actor="Mom", side=20), act("Mom", face="confused", wiggle={"amp": 14, "hz": 9, "dur": 1.2})),
        (16, 5, prop("OldCard", show=True), prop("OldCard", to=W(7.4, 0.03, 6.6), rot=[90, 0, 25], dur=0.55),
         cam("insert", prop="OldCard", dist=2.0, dir=[0.3, 0.8, -1], track=True)),
        (16, 9, cam("close", actor="Kid", side=10), act("Kid", face="confused")),
        (16, 13, cam("insert", prop="OldCard", dist=1.4, dir=[0.1, 1.0, -0.35])),
        (16, 18, cam("insert", prop="OldCard", dist=0.9, dir=[0.05, 1.0, -0.3], push=0.05)),
        # 17 Mama: "Math... F? Mark Dawson... nineteen ninety-six?"
        (17, 0, cam("close", actor="Mom", side=15), act("Mom", hold=False, pose="read", face="confused"),
         prop("Peas", to=W(5.8, 3.4, 10.6), rot=[90, 0, 0], dur=0.01),
         act("Mom", hold="OldCard", up=True, off=[0, 0.25, -0.45, 0, 180, 0])),
        (17, 2, cam("insert", prop="OldCard", dist=1.0, dir=[0, 0.15, 1], track=True)),
        (17, 4, cam("close", actor="Mom", side=-10), act("Mom", face="suspicious", look=35)),
        # 18 "Dad turned completely white."
        (18, 0, cam("close", actor="Dad", side=0), act("Dad", face="blank")),
        (18, 2, cam("ecu", actor="Dad", side=10, push=0.08), act("Dad", pale=1)),
        # 19 Papa: "I can explain."
        (19, 0, cam("close", actor="Dad", side=-15), act("Dad", face="sheepish", pose="shrug")),
        # 20 Mama: "You hid your report card in the freezer... for thirty years?"
        (20, 0, cam("ots", actor="Dad", to="Mom"), act("Mom", face="angry", pose="point_down", look=0)),
        (20, 8, cam("close", actor="Mom", side=0), act("Mom", face="shocked")),
        # 21 "I almost laughed. Until the peas tipped over, and my report card slid out right next to his."
        (21, 0, cam("close", actor="Kid", side=-10), act("Kid", face="laugh", pose="whisper")),
        (21, 3, act("Mom", hold=False), prop("OldCard", to=W(6.6, 2.98, 10.3), rot=[90, 0, -8], dur=0.01),
         cam("insert", prop="Peas", dist=1.8, dir=[0.2, 0.7, -1]), prop("Peas", to=W(5.8, 3.12, 10.2), rot=[0, 0, 0], dur=0.35)),
        (21, 8, prop("ReportCard", show=True), prop("ReportCard", to=W(5.6, 2.98, 10.35), rot=[90, 0, 10], dur=0.01),
         prop("ReportCard", to=W(6.0, 2.98, 10.25), rot=[90, 0, 4], dur=0.45),
         cam("insert", prop="OldCard", dist=1.7, dir=[-0.15, 1.0, -0.35])),
        (21, 14, cam("insert", prop="OldCard", dist=1.25, dir=[-0.3, 1.0, -0.3], push=0.05), act("Kid", face="panic", pose="idle")),
        # 22 "Mom looked at the two F's. Then at us."
        (22, 0, cam("close", actor="Mom", side=10), act("Mom", place="Mom_Counter", face="angry", pose="idle")),
        (22, 6, cam("pos", pos=W(6.4, 4.3, 9.0), look=W(6.4, 3.3, 4.6), fov=52),
         act("Mom", place="Mom_Turn"), act("Kid", face="nervous"), act("Dad", face="sheepish")),
        # 23 Mama: "Both of you. Kitchen table. Fractions. Now."
        (23, 0, cam("low", actor="Mom", side=0), act("Mom", face="angry", pose="point")),
        (23, 3, cam("mark", name="Cam_Table"), prop("Homework", show=True)),
        (23, 5, cam("insert", prop="Homework", dist=1.2, dir=[0, 1, 0.4])),
        (23, 6, cam("ecu", actor="Mom", side=0, push=0.08), act("Mom", pose="point_down")),
        # 24 "That night, Dad had to follow his own rule. One F, and the PC goes to the basement."
        (24, 0, light("night"), cam("mark", name="Cam_Table"),
         act("Kid", place="Seat_Kid", pose="sit_write", face="calm"), act("Dad", place="Seat_Dad", pose="sit_think", face="confused", pale=0),
         act("Mom", place="Mom_Table", face="strict", pose="arms_crossed"), act("Sister", place="Sister_Door", face="calm")),
        (24, 2, cam("close", actor="Dad", side=10), act("Dad", face="sad", pose="sit_sad")),
        (24, 9, light("basement"), cam("mark", name="Cam_Stairs"), act("Dad", place="Dad_StairsTop", pose="carry_box", face="sad"),
         act("Dad", walk="Dad_StairsBottom", dur=3.0), prop("CarryPC", show=True), prop("CarryPCRGB", show=True),
         act("Dad", hold="CarryPC", up=True, off=[0, 0.35, -0.65, 0, 0, 0])),
        # 25 "So now our PCs are down there together. And honestly? He's worse at fractions than me."
        (25, 0, cam("mark", name="Cam_Basement"), act("Dad", hold=False), prop("CarryPC", show=False), prop("CarryPCRGB", show=False)),
        (25, 8, light("night"), cam("close", actor="Kid", side=-15), act("Kid", place="Seat_Kid", pose="sit_write", face="smug"),
         act("Dad", place="Seat_Dad", pose="sit_think", face="confused")),
        (25, 10, cam("close", actor="Dad", side=15), act("Dad", face="confused")),
        (25, 14, cam("close", actor="Kid", side=-25), act("Kid", face="laugh")),
    ],
}

# --------------------------------------------------------------------------------------------- Cookie-Falle
# Hauptfigur = sein Avatar (Vorlage "Me"), Mama im rosa Bademantel mit Hasen-Pantoffeln, Papa mit Kaffee.
# Rueckblende am Anfang (Mama mit Mehl, Silhouette an der Dose), dann der Reihe nach: Keks klauen, leere Dose,
# Mehl-Falle, Stuhl-Weg, Licht an, Spuren am Morgen, Mama ohne Nachtisch, er kommt davon.
CT = 2.955                                   # Oberkante Arbeitsplatte
JAR_HOME = W(-4.6, CT + 0.65, 10.4)          # Mitte des Glases
UPRIGHT = [0, 0, 90]                         # Dose aufrecht (Glas ist ein liegender Roblox-Zylinder)
COOKIE_UP = [90, 0, 0]                       # Keks hochkant zur Kamera

COOKIE = {
    "roles": {"narrator": "Kid", "mom": "Mom", "dad": "Dad"},
    # der Junge spricht sichtbar nur hier (sonst Erzaehler aus dem Off)
    "say": {4: (0, None), 16: (0, 1)},
    "actors": [
        {"name": "Kid", "template": "Me", "place": "CK_Offstage", "face": "calm"},
        {"name": "Mom", "place": "CK_MomPourB", "face": "smug"},
        {"name": "Dad", "place": "CK_Offstage", "face": "calm"},
    ],
    "start": [
        light("night"),
        prop("Flour", fade=0, dur=0.01),
        prop("FlourBag", show=True),
        act("Mom", pose="hold_right", hold="FlourBag", up=True, off=[0.15, -0.55, -0.35, 0, 0, 0]),
    ],
    "beats": [
        # 0 "My mom set a trap to catch the cookie thief in our house, and it caught the last person anyone expected."
        (0, 0, cam("close", actor="Mom", side=30, push=0.1), act("Mom", face="smug")),
        (0, 5, light("dark"), cam("insert", prop="CookieJar", dist=2.8, dir=[-0.35, 0.3, -1], push=0.08)),
        (0, 13, cam("mark", name="CK_Cam_Dark", push=0.15), act("Mom", hold=False, place="CK_MomDark", pose="eat_two", face="chew"),
         prop("FlourBag", show=False), prop("CookieMomL", show=True), prop("CookieMomR", show=True),
         act("Mom", hold="CookieMomR", hand="RightHand", up=True, off=[0, 0.45, -0.15] + COOKIE_UP),
         act("Mom", hold="CookieMomL", hand="LeftHand", up=True, off=[0, 0.45, -0.15] + COOKIE_UP), act("Mom", chew=2.0),
         act("Mom", shadow=True)),
        # 1 "Okay, I'll be honest. Every night at midnight, I sneak one cookie. Just one."
        (1, 0, prop("Flour", fade=1, dur=0.01), act("Mom", hold=False, hand="RightHand"), act("Mom", hold=False, hand="LeftHand"),
         prop("CookieMomL", show=False), prop("CookieMomR", show=False), act("Mom", shadow=False),
         act("Mom", place="CK_Offstage", pose="idle", face="calm"),
         act("Kid", place="CK_KidJar", face="sly"), cam("close", actor="Kid", side=-35)),
        (1, 4, act("Kid", place="CK_KidDoor", pose="tiptoe", face="sly"), act("Kid", walk="CK_KidJar", dur=2.4),
         cam("medium", actor="Kid", side=70, track=True, push=0)),
        (1, 8, cam("insert", prop="CookieJar", dist=2.6, dir=[0.25, 0.4, -1]), act("Kid", pose="reach")),
        (1, 11, prop("CookieKid", show=True), act("Kid", hold="CookieKid", up=True, off=[0, 0.1, -0.4] + COOKIE_UP)),
        (1, 12, act("Kid", place="CK_KidJarTurn", pose="show_up", face="smug"), cam("close", actor="Kid", side=35)),
        # 2 "But this morning, the jar was almost empty."
        (2, 0, light("day"), act("Kid", hold=False, place="CK_Offstage", pose="idle"), prop("CookieKid", show=False),
         prop("CookiesFull", show=False), prop("CookiesFew", show=True), cam("mark", name="CK_Cam_JarDay", push=0.1)),
        (2, 6, cam("insert", prop="CookieJar", dist=2.0, dir=[0, 0.25, -1], push=0.06)),
        # 3 Mama: "Twelve cookies. Gone. In one night! Whoever did this is grounded for a month!"
        (3, 0, act("Mom", place="CK_MomDay", face="angry", pose="hold_jar", hold="CookieJar", hand="Both", up=True,
                   off=[0, -0.1, -0.1] + UPRIGHT),
         act("Kid", place="CK_KidDay", face="nervous", pose="idle"), cam("medium", actor="Mom", side=25)),
        (3, 6, cam("close", actor="Mom", side=35)),
        (3, 10, cam("ecu", actor="Mom", side=10, shake=0.4, push=0.1)),
        # 4 Junge: "Twelve? I only took one! So who ate the other eleven?"
        (4, 0, cam("close", actor="Kid", side=45), act("Kid", face="shocked", pose="shrug")),
        (4, 1, act("Kid", pose="count", face="confused"), cam("medium", actor="Kid", side=30)),
        (4, 5, cam("close", actor="Kid", side=40, push=0.15), act("Kid", pose="idle", face="suspicious", look=25)),
        # 5 "That night, Mom covered the entire kitchen floor in flour."
        (5, 0, light("night"), act("Kid", place="CK_Offstage", look=0),
         act("Mom", hold=False, hand="Both"), prop("CookieJar", to=JAR_HOME, rot=UPRIGHT, dur=0.01),
         prop("FlourBag", show=True), prop("FlourBag", emit=True),
         act("Mom", place="CK_MomPourA", pose="pour", face="smug", hold="FlourBag", up=True, off=[0, -0.55, -0.15, -110, 0, 0]),
         act("Mom", walk="CK_MomPourB", dur=3.0), prop("Flour", fade=0, dur=3.2),
         cam("pan", actor="Mom", pos=W(0.5, 5.0, 7.0), fov=45, down=1.5, track=True, push=0)),
        (5, 7, cam("pan", actor="Mom", pos=W(-6.0, 9.0, 8.5), fov=55, down=1.5, track=True, push=0)),
        # 6 Mama: "Footprints don't lie."
        (6, 0, prop("FlourBag", emit=False), act("Mom", hold=False, pose="arms_crossed", face="smug"),
         prop("FlourBag", show=False), cam("medium", actor="Mom", side=25, push=0.1)),
        # 7 "So at midnight, I didn't touch the floor. I climbed onto a chair and jumped from chair to chair,
        #    all the way to the counter."
        (7, 0, light("dark"), act("Mom", place="CK_Offstage", pose="idle"),
         prop("PathChair1", show=True), prop("PathChair2", show=True), prop("PathChair3", show=True),
         prop("PathChair4", show=True), act("Kid", place="CK_KidDoor", pose="tiptoe", face="sly"),
         cam("mark", name="CK_Cam_Night", push=0.08)),
        (7, 3, cam("close", actor="Kid", side=30)),
        (7, 8, act("Kid", walk="CK_Chair1", arc=1.6, dur=0.55), cam("full", actor="Kid", side=70, track=True, push=0)),
        (7, 14, act("Kid", walk="CK_Chair2", arc=2.2, dur=0.6), cam("full", actor="Kid", side=90, track=True, push=0)),
        (7, 16, act("Kid", walk="CK_Chair3", arc=2.2, dur=0.6)),
        (7, 19, act("Kid", walk="CK_Chair4", arc=2.0, dur=0.6), cam("medium", actor="Kid", side=100, track=True, push=0)),
        (7, 23, act("Kid", place="CK_Chair4Mom", face="proud", pose="idle"), cam("close", actor="Kid", side=0)),
        # 8 Fluestern: "Then I heard it. Crunch. Crunch. Someone was standing in the dark, right next to the cookie jar."
        (8, 0, cam("close", actor="Kid", side=60), act("Kid", face="whisper", pose="whisper"),
         act("Mom", place="CK_MomDark", pose="eat_two", face="chew"),
         prop("CookieMomL", show=True), prop("CookieMomR", show=True), prop("ChocoSmudge", show=True),
         act("Mom", hold="CookieMomR", hand="RightHand", up=True, off=[0, 0.45, -0.15] + COOKIE_UP),
         act("Mom", hold="CookieMomL", hand="LeftHand", up=True, off=[0, 0.45, -0.15] + COOKIE_UP),
         act("Mom", hold="ChocoSmudge", hand="Head", off=[0, -0.3, -0.64, 0, 0, 0]), act("Mom", shadow=True)),
        (8, 4, cam("mark", name="CK_Cam_Dark", push=0.12), act("Mom", chew=2.2)),
        (8, 5, cam("mark", name="CK_Cam_Dark", fov=42, push=0.2)),
        (8, 6, cam("pos", pos=W(-2.3, 6.4, 6.6), look=W(-5.68, 6.5, 7.88), fov=50, shake=0.3),
         act("Kid", face="scared", pose="caught")),
        (8, 12, cam("mark", name="CK_Cam_Dark", fov=48, push=0.2)),
        # 9 "My heart was pounding. I flipped on the light... and it was Mom. In her bunny slippers. A cookie in each hand."
        (9, 0, cam("close", actor="Kid", side=60, shake=0.5, push=0.25), act("Kid", pose="idle")),
        (9, 4, cam("mark", name="CK_Cam_Switch"), act("Kid", pose="switch")),
        (9, 8, prop("SwitchOff", show=False), prop("SwitchOn", show=True), light("lightson"), prop("Prints", show=True),
         act("Mom", place="CK_MomCaught", face="shocked", pose="caught", shadow=False),
         act("Kid", place="CK_Chair4Mom", face="shocked", pose="shocked"),
         cam("full", actor="Mom", side=0)),
        (9, 12, cam("close", actor="Mom", side=-15)),
        (9, 13, cam("pos", pos=W(-5.85, 2.0, 3.07), look=W(-2.6, 0.4, 8.7), fov=40, push=0.05)),
        (9, 17, cam("medium", actor="Mom", side=-20), act("Mom", pose="hold_two")),
        # 10 Mama: "I'm... checking the trap."
        (10, 0, cam("close", actor="Mom", side=-25), act("Mom", face="fakesmile", wiggle={"amp": 6, "hz": 3, "dur": 1.2})),
        # 11 "With chocolate all over her face."
        (11, 0, cam("ecu", actor="Mom", side=-10, push=0.15), act("Mom", face="sheepish")),
        # 12 "The next morning, Dad walked in and stared at the floor."
        (12, 0, light("day"), act("Mom", hold=False, hand="RightHand"), act("Mom", hold=False, hand="LeftHand"),
         act("Mom", hold=False, hand="Head"), prop("CookieMomL", show=False), prop("CookieMomR", show=False),
         prop("ChocoSmudge", show=False), act("Mom", place="CK_MomMorning", pose="idle", face="calm"),
         act("Kid", place="CK_KidMorning", pose="idle", face="calm"),
         prop("PathChair1", show=False), prop("PathChair2", show=False), prop("PathChair3", show=False),
         prop("PathChair4", show=False),
         prop("CoffeeMug", show=True), act("Dad", place="CK_DadHall", pose="hold_mug", face="calm", hold="CoffeeMug",
                                           up=True, off=[0, -0.1, -0.3, 0, 0, 0]),
         cam("mark", name="CK_Cam_Door")),
        (12, 3, act("Dad", walk="CK_DadDoor", dur=1.2)),
        (12, 7, cam("close", actor="Dad", side=20, track=True, push=0), act("Dad", pose="mug_down", face="shocked")),
        # 13 Papa: "Bunny slippers? Who in this house wears bunny slippers?"
        (13, 0, cam("pos", pos=W(-12.6, 5.8, -1.0), look=W(-8.0, 0, 3.6), fov=55, push=0.1)),
        (13, 2, cam("close", actor="Dad", side=-15), act("Dad", pose="hold_mug", face="suspicious")),
        (13, 6, cam("medium", actor="Dad", side=10), act("Dad", face="confused")),
        # 14 "Everybody slowly turned to Mom. She was still wearing them."
        (14, 0, cam("close", actor="Kid", side=-30), act("Kid", walk="CK_KidTurn", dur=1.2, face="suspicious"),
         act("Dad", walk="CK_DadTurn", dur=1.2, face="suspicious")),
        (14, 1, cam("close", actor="Dad", side=-40)),
        (14, 3, cam("close", actor="Mom", side=0), act("Mom", face="fakesmile")),
        (14, 5, cam("mark", name="CK_Cam_Slippers", push=0.08)),
        # 15 "That day, Mom grounded herself. No dessert for a whole month."
        (15, 0, act("Mom", place="CK_MomSeat", pose="sit", face="sad"), prop("Dessert", show=True),
         act("Kid", place="CK_Offstage"), act("Dad", place="CK_Offstage", hold=False), prop("CoffeeMug", show=False),
         cam("mark", name="CK_Cam_Table", push=0.08)),
        (15, 5, act("Mom", pose="sit_push", face="cry"), prop("Dessert", to=W(-5.6, 2.79, -3.4), dur=0.6)),
        (15, 9, cam("close", actor="Mom", side=10), act("Mom", pose="sit")),
        # 16 Junge: "And me? Nobody ever found a single footprint of mine."
        (16, 0, act("Kid", place="CK_KidMorning", face="smug", pose="eat"), prop("CookieKidEnd", show=True),
         act("Kid", hold="CookieKidEnd", up=True, off=[0, 0.25, -0.15] + COOKIE_UP), cam("close", actor="Kid", side=10)),
        (16, 2, cam("mark", name="CK_Cam_Prints", push=0.06), act("Kid", chew=3.5, face="chew")),
        (16, 7, cam("close", actor="Kid", side=20, push=0.06), act("Kid", face="sly")),
    ],
}

# --------------------------------------------------------------------------------------------- Grill-Story
# "My neighbor didn't know I can't feel pain". Stil nach den Vorbildern: Weitwinkel nah am Gesicht ("face"),
# Ruck-Zoom (snap) aufs betonte Wort, Reissschwenk (whip) zwischen Figuren, alle 1-2 s ein neues Bild,
# pro Bild eine klare Aktion.
SIT = "BY_DadSeat"
HEADGEAR = [
    act("Neighbor", hold="NHair", hand="Head", off=[0, 0.78, 0, 0, 0, 0], keep=True),
    act("Neighbor", hold="NStache", hand="Head", off=[0, -0.3, -0.74, 0, 0, 0], keep=True),
    act("Neighbor", hold="Apron", hand="UpperTorso", off=[0, -1.95, -0.68, 0, 0, 0], keep=True),
    act("Neighbor", hold="Glove", hand="RightHand", off=[0, -0.1, 0, 0, 0, 0], keep=True),
    prop("NHair", show=True), prop("NStache", show=True), prop("Apron", show=True), prop("Glove", show=True),
    act("Dad", hold="LegCast", hand="LeftLowerLeg", off=[0, -0.1, 0, 0, 0, 0], keep=True), prop("LegCast", show=True),
    act("Dad", hold="Footstool", hand="LeftFoot", up=True, off=[0, -0.9, 0.5, 0, 0, 0], keep=True), prop("Footstool", show=True),
]
TONGS = dict(hold="Tongs", hand="RightHand", up=True, off=[0.61, 0.05, -0.52, 0, -49.5, 0])   # zeigt waagerecht zum Grill
COAL_UP = dict(hold="CoalHand", up=True, off=[0, 0.45, 0, 0, 0, 0])      # Kohle liegt auf der offenen Hand
GRILL = W(-1.5, 3.5, 20.1)                       # Rost unseres Grills
ARM = W(-1.81, 3.5, 17.95)                       # Papas rechter Oberarm im Stuhl
WIDE_A = dict(pos=W(8.8, 4.8, 24.5), look=W(-1.2, 3.3, 17.0), fov=60)    # Junge, Papa, Grill von vorn
COALCAM = dict(pos=W(17.3, 4.7, 25.6), look=W(13.9, 4.5, 25.05), fov=70)   # Junge von vorn mit der Kohle auf der Hand
FENCE = dict(pos=W(3.0, 5.0, 19.0), look=W(11.2, 6.6, 19.5), fov=60)     # aus unserem Garten auf den Zaun
PAIN = {
    "roles": {"narrator": "Kid", "dad": "Dad", "neighbor": "Neighbor"},
    "say": {15: (0, None), 17: (0, None)},
    "actors": [
        {"name": "Kid", "template": "Me", "place": "BY_KidN", "face": "smug"},
        {"name": "Dad", "place": SIT, "face": "happy"},
        {"name": "Neighbor", "place": "BY_NStand", "face": "scared"},
    ],
    "start": [light("day")] + HEADGEAR + [prop("NSmoke", emit=True)],
    "beats": [
        # 0 "I can't feel pain. At all. And my new neighbor found that out the hard way."   (Vorgriff)
        (0, 0, act("Kid", pose="hold_out", **COAL_UP), prop("CoalHand", show=True),
         act("Neighbor", pose="idle", face="scared"), cam("pos", snap=0.5, **COALCAM)),
        (0, 4, cam("face", actor="Kid", side=-10, dist=2.3, snap=0.5), act("Kid", face="sly")),
        (0, 6, cam("face", actor="Neighbor", side=-15, whip=True, roll=-5)),
        (0, 13, cam("close", actor="Kid", side=0, snap=-0.3), act("Kid", face="smug")),
        # 1 "I was born like this. I can press my hand on a hot stove and feel nothing. A pretty useless superpower.
        #    At least, that's what I thought."
        (1, 0, act("Kid", hold=False, place="BY_KidRoom", pose="idle", face="calm"), prop("CoalHand", show=False),
         act("Neighbor", place="CK_Offstage"), act("Dad", place="CK_Offstage"), prop("Footstool", show=False),
         cam("face", actor="Kid", side=20, snap=0.3)),
        (1, 5, act("Kid", place="BY_KidStove", pose="press_side", face="blank"), prop("HotBurner", show=True),
         prop("Sizzle", emit=True), cam("pos", pos=W(-2.6, 4.6, 9.2), look=W(-7.3, 3.9, 8.7), fov=70, snap=0.4)),
        (1, 11, cam("pos", pos=W(-5.7, 4.1, 9.2), look=W(-7.3, 3.25, 10.2), fov=60, snap=0.3)),
        (1, 14, cam("face", actor="Kid", side=-15, snap=0.4)),
        (1, 17, act("Kid", place="BY_KidRoom", pose="shrug", face="confused"), prop("HotBurner", show=False),
         prop("Sizzle", emit=False), cam("close", actor="Kid", side=-20)),
        (1, 21, cam("face", actor="Kid", side=10, snap=0.4), act("Kid", face="sly", pose="idle")),
        # 2 "Dad broke his leg last month. The one thing that still makes him happy is his Sunday barbecue."
        (2, 0, act("Kid", place="BY_KidPatio", pose="idle", face="calm"), act("Dad", place=SIT, pose="sit_grill", face="sad"),
         act("Dad", **TONGS), prop("Tongs", show=True), prop("Footstool", show=True), prop("OurSmoke", emit=True),
         cam("pos", pos=W(4.6, 4.4, 18.8), look=W(-0.2, 3.0, 16.8), fov=55, snap=0.4)),
        (2, 6, cam("face", actor="Dad", side=-20, snap=0.4), act("Dad", face="happy")),
        (2, 14, cam("pos", push=0.35, **WIDE_A), act("Dad", face="laugh"), act("Kid", face="happy")),
        # 3 "But one Sunday, a glowing hot coal came flying over the fence and smashed into our grill."
        (3, 0, cam("close", actor="Dad", side=-10), act("Dad", face="happy"),
         act("Neighbor", place="BY_NFence", pose="throw_back", face="angry"), prop("Coal1", show=True),
         act("Neighbor", hold="Coal1", hand="RightHand", off=[0, -0.9, 0, 0, 0, 0])),
        (3, 3, cam("pos", push=0.2, **FENCE)),
        (3, 7, act("Neighbor", pose="throw_fwd"), act("Neighbor", hold=False, hand="RightHand"),
         prop("Coal1", to=W(10.6, 8.3, 19.5), dur=0.01)),
        (3, 8, prop("Coal1", to=GRILL, dur=1.2, arc=4.5)),
        (3, 12, cam("pos", pos=W(-1.0, 5.0, 24.6), look=W(-1.5, 3.4, 20.1), fov=55, shake=1.4, snap=0.5),
         act("Neighbor", pose="lean_fence")),
        (3, 13, prop("Sparks", to=GRILL, dur=0.01), prop("Sparks", emit=True), act("Dad", pose="sit_calm", face="shocked"),
         prop("Coal1", show=False)),
        (3, 15, prop("Sparks", emit=False)),
        # 4 Nachbar: "Hey! Your smoke is in my yard! Shut it down. Now!"
        (4, 0, cam("face", actor="Neighbor", side=20, snap=0.6, shake=0.5, roll=5)),
        (4, 7, cam("face", actor="Neighbor", side=-10, dist=2.2, snap=0.4)),
        (4, 10, cam("ecu", actor="Neighbor", side=0, snap=0.5, shake=1.0)),
        # 5 Papa: "We don't want any trouble. Let it go, son."
        (5, 0, cam("face", actor="Dad", side=-15, whip=True), act("Dad", face="nervous")),
        (5, 5, cam("face", actor="Kid", side=20, whip=True), act("Kid", face="angry")),
        # 6 "So I let it go. But the next Sunday, he leaned over the fence and threw another one. This time it hit
        #    Dad's arm. Dad screamed and dropped his tongs."
        (6, 0, cam("close", actor="Kid", side=-25), act("Kid", face="sad"), act("Dad", pose="sit_grill", face="calm"),
         act("Neighbor", place="CK_Offstage")),
        (6, 5, cam("pos", push=0.3, **WIDE_A), act("Dad", face="happy"), act("Kid", face="calm")),
        (6, 9, act("Neighbor", place="BY_NFence", pose="throw_back", face="smug"), prop("Coal1", show=True),
         act("Neighbor", hold="Coal1", hand="RightHand", off=[0, -0.9, 0, 0, 0, 0]),
         cam("medium", actor="Neighbor", side=30, snap=0.4)),
        (6, 15, act("Neighbor", pose="throw_fwd"), act("Neighbor", hold=False, hand="RightHand"),
         prop("Coal1", to=W(10.6, 8.0, 19.5), dur=0.01)),
        (6, 16, prop("Coal1", to=ARM, dur=1.45, arc=4.5)),
        (6, 18, cam("close", actor="Dad", side=-25, push=0.2), act("Neighbor", pose="lean_fence", face="laugh")),
        (6, 21, prop("Sparks", to=ARM, dur=0.01), prop("Sparks", emit=True), prop("Coal1", show=False),
         act("Dad", pose="sit_hurt", face="panic"), cam("face", actor="Dad", side=-20, snap=0.6, shake=1.8)),
        (6, 23, prop("Sparks", emit=False)),
        (6, 24, cam("face", actor="Dad", side=15, dist=2.1, snap=0.4, shake=2.0, roll=6), act("Dad", face="cry")),
        (6, 26, act("Dad", hold=False, hand="RightHand"), prop("Tongs", to=W(-0.9, 0.25, 18.5), dur=0.3),
         cam("pos", pos=W(1.4, 0.9, 20.3), look=W(-0.9, 0.35, 18.5), fov=55, shake=0.6)),
        # 7 "I jumped up. But Dad grabbed my sleeve."
        (7, 0, act("Kid", walk="BY_KidUp", arc=0.9, dur=0.3, face="angry"), cam("close", actor="Kid", side=20, snap=0.5)),
        (7, 3, cam("pos", pos=W(0.6, 3.6, 20.6), look=W(0.2, 3.1, 16.3), fov=55, snap=0.4),
         act("Dad", pose="sit_grab", face="scared")),
        # 8 Papa: "No. He's not worth it."
        (8, 0, cam("face", actor="Dad", side=-10, snap=0.3), act("Dad", face="sad")),
        # 9 Nachbar: "Yeah. Listen to your daddy."
        (9, 0, act("Neighbor", pose="arms_crossed", face="smug"), cam("face", actor="Neighbor", side=-20, whip=True, roll=6)),
        (9, 1, cam("face", actor="Neighbor", side=10, dist=2.6, snap=0.4), act("Neighbor", face="laugh")),
        # 10 "The Sunday after that, Dad didn't even go outside. He just sat at the window, staring at his cold grill.
        #     And next door, the neighbor was grilling. Grinning right at us."
        (10, 0, prop("Tongs", show=False), prop("OurSmoke", emit=False), prop("OurCoals", show=False),
         prop("Footstool", show=False), act("Dad", place="BY_DadWindow", pose="sad", face="sad"),
         act("Kid", place="CK_Offstage"), act("Neighbor", place="BY_NGrill", pose="hips", face="smug"),
         cam("pos", pos=W(5.5, 3.6, 22.5), look=W(-1.4, 2.6, 17.6), fov=50, push=0.25)),
        (10, 4, cam("pos", pos=W(-1.6, 3.9, 29.0), look=W(-2.2, 6.0, 12.5), fov=40, push=0.3)),
        (10, 11, cam("pos", pos=W(-2.3, 6.9, 15.2), look=W(-2.5, 6.75, 9.6), fov=40, push=0.2), act("Dad", face="cry")),
        (10, 15, cam("pos", pos=W(-2.2, 6.9, 11.2), look=W(-1.5, 3.0, 20.1), fov=50, push=0.25)),
        (10, 20, cam("pos", pos=W(8.2, 6.2, 19.0), look=W(18.4, 5.2, 19.5), fov=50, push=0.4)),
        (10, 27, cam("face", actor="Neighbor", side=0, snap=0.6), act("Neighbor", face="laugh")),
        # 11 "That's when I was done letting it go. I walked outside and jumped his fence."
        (11, 0, act("Kid", place="BY_KidWindow", pose="idle", face="angry"),
         cam("pos", pos=W(0.5, 6.6, 16.5), look=W(0.5, 6.4, 9.6), fov=40, snap=0.5)),
        (11, 4, cam("pos", pos=W(1.0, 6.6, 14.6), look=W(0.5, 6.4, 9.6), fov=45, snap=0.5, roll=6)),
        (11, 8, act("Kid", place="BY_KidYard"), act("Kid", walk="BY_KidFence", dur=0.9),
         cam("pan", actor="Kid", pos=W(8.0, 3.6, 32.0), fov=50, track=True, push=0)),
        (11, 12, act("Kid", walk="BY_KidN", arc=4.8, dur=0.7), act("Neighbor", place="BY_NStand", pose="idle", face="smug"),
         cam("pan", actor="Kid", pos=W(16.5, 2.2, 27.0), fov=55, track=True, push=0)),
        # 12 Nachbar: "Oh, you want one too?"
        (12, 0, act("Neighbor", pose="throw_back", face="laugh"), prop("Coal1", show=True),
         act("Neighbor", hold="Coal1", hand="RightHand", off=[0, -0.9, 0, 0, 0, 0]),
         cam("face", actor="Neighbor", side=25, snap=0.5)),
        # 13 "He flicked a red hot coal straight at me. And I caught it. With my bare hand. Then I just stood there.
        #     Holding it."
        (13, 0, cam("pos", pos=W(23.0, 7.6, 26.7), look=W(13.8, 4.6, 24.5), fov=38, push=0.2)),
        (13, 4, act("Neighbor", pose="throw_fwd"), act("Neighbor", hold=False, hand="RightHand"),
         prop("Coal1", to=W(18.3, 4.8, 23.5), dur=0.01)),
        (13, 5, prop("Coal1", to=W(14.9, 4.45, 25.7), dur=0.65, arc=1.0)),
        (13, 7, prop("Coal1", show=False), prop("CoalHand", show=True), act("Kid", pose="hold_out", face="calm", **COAL_UP),
         cam("pos", snap=0.6, shake=0.8, **COALCAM)),
        (13, 9, cam("close", actor="Kid", side=-25, snap=0.4)),
        (13, 13, cam("insert", prop="CoalHand", dist=3.2, dir=[0.8, 0.3, 0.6], push=0.2)),
        (13, 17, cam("medium", actor="Kid", side=-20, push=0.3), act("Kid", face="smug")),
        (13, 22, cam("face", actor="Kid", side=10, dist=2.4, snap=0.5)),
        # 14 Nachbar: "What... how are you holding that?!"
        (14, 0, act("Neighbor", pose="idle", face="shocked"), cam("face", actor="Neighbor", side=-10, snap=0.7, roll=-6)),
        (14, 4, act("Neighbor", place="BY_NBack"), cam("ecu", actor="Neighbor", side=10, snap=0.5, shake=0.8)),
        # 15 Junge: "I can't feel pain, buddy. Can you?"
        (15, 0, cam("face", actor="Kid", side=15, snap=0.4), act("Kid", face="smug")),
        (15, 5, act("Kid", walk="BY_KidN2", dur=0.5),
         cam("pos", pos=W(20.6, 4.6, 32.5), look=W(20.6, 4.2, 24.2), fov=50, push=0.3)),
        # 16 "I dropped the coal right into his apron pocket. He screamed, hopped across the whole yard, and jumped
        #     butt first into his kids' paddling pool."
        (16, 0, act("Kid", pose="drop_in", hold="CoalHand", up=True, off=[0, -0.35, 0, 0, 0, 0]),
         cam("pos", pos=W(20.6, 4.4, 28.2), look=W(20.8, 3.6, 24.5), fov=45, snap=0.4)),
        (16, 4, act("Kid", hold=False), act("Kid", pose="idle"),
         act("Neighbor", hold="CoalHand", hand="UpperTorso", off=[0, -1.3, -0.95, 0, 0, 0])),
        (16, 6, cam("insert", prop="CoalHand", dist=2.6, dir=[-0.6, 0.15, 0.8], snap=0.4)),
        (16, 9, cam("face", actor="Neighbor", side=0, snap=0.7, shake=2.0), act("Neighbor", face="panic", pose="idle")),
        (16, 11, act("Neighbor", walk="BY_NHop1", arc=2.4, dur=0.45, pose="scared"), act("Kid", place="BY_KidPool", pose="hips", face="strict"),
         cam("pan", actor="Neighbor", pos=W(29.5, 2.6, 33.5), fov=55, track=True, push=0)),
        (16, 13, act("Neighbor", walk="BY_NHop2", arc=2.4, dur=0.45)),
        (16, 15, act("Neighbor", walk="BY_NHop3", arc=2.4, dur=0.45)),
        (16, 17, act("Neighbor", walk="BY_NPool", arc=3.6, dur=0.65, pose="sit"), prop("Sizzle", to=W(22.6, 1.6, 33.2), dur=0.01)),
        (16, 19, cam("pos", pos=W(18.3, 3.6, 30.3), look=W(22.6, 2.6, 33.2), fov=65, shake=1.2, snap=0.5), prop("PoolSplash", emit=True)),
        (16, 20, act("Neighbor", hold=False, hand="UpperTorso"), prop("CoalHand", show=False),
         prop("Sizzle", emit=True), act("Neighbor", face="shocked")),
        (16, 23, prop("PoolSplash", emit=False)),
        # 17 Junge: "My dad grills on Sundays. Every Sunday. Got it?"
        (17, 0, cam("close", actor="Kid", side=20, snap=0.3), prop("Sizzle", emit=False)),
        (17, 5, cam("pos", pos=W(21.5, 3.4, 31.6), look=W(19.0, 4.9, 28.0), fov=55, snap=0.4)),
        (17, 7, cam("face", actor="Kid", side=-10, dist=2.2, snap=0.5)),
        # 18 Nachbar: "Got it! Got it!"
        (18, 0, cam("close", actor="Neighbor", side=20, snap=0.4),
         act("Neighbor", face="cry", wiggle={"joint": "Neck", "amp": 14, "hz": 4, "dur": 1.4})),
        # 19 "The next Sunday, Dad was back at his grill. And guess who showed up at the fence with a plate of steaks,
        #     saying sorry."
        (19, 0, act("Dad", place=SIT, pose="sit_grill", face="happy"), prop("OurCoals", show=True), prop("OurSmoke", emit=True),
         prop("Tongs", show=True), act("Dad", **TONGS), prop("Footstool", show=True),
         act("Neighbor", place="BY_NFence", pose="offer", face="sheepish"), prop("Steaks", show=True),
         act("Neighbor", hold="Steaks", hand="Both", up=True, off=[0, 0.15, -0.3, 0, 0, 90]),
         act("Kid", place="BY_KidPatio", pose="idle", face="happy"), cam("pos", push=0.35, **WIDE_A)),
        (19, 3, cam("face", actor="Dad", side=-20, snap=0.4), act("Dad", face="laugh")),
        (19, 9, cam("pos", pos=W(5.5, 5.6, 19.2), look=W(11.4, 5.9, 19.5), fov=45, whip=True, push=0.2)),
        (19, 17, cam("insert", prop="Steaks", dist=2.4, dir=[-1, 0.6, 0.5], push=0.2)),
        (19, 22, cam("pos", pos=W(7.6, 6.6, 19.9), look=W(11.5, 6.6, 19.5), fov=40, snap=0.3), act("Neighbor", face="sad")),
        # 20 "And my hand? Not even a mark."
        (20, 0, act("Kid", pose="show_palm", face="smug"), cam("pos", pos=W(4.28, 5.0, 18.26), look=W(0.5, 4.9, 15.8), fov=70, snap=0.5)),
        (20, 3, cam("close", actor="Kid", side=0, push=0.3), act("Kid", face="sly")),
    ],
}

# --------------------------------------------------------------------------------------------- Rummel (shock-tower)
FO = (400.0, 0.0, 300.0)   # Ursprung des Rummel-Sets (wie in set_fair.luau)


def F(x, y, z):
    return [round(FO[0] + x, 3), round(FO[1] + y, 3), round(FO[2] + z, 3)]


def P(pos, look, H, **kw):
    """feste Kamera im Rummel-Set: Standpunkt, Blickpunkt und wie viele Studs HOCH das Bild am Blickpunkt sein soll.
    Im 9:16-Ausschnitt ist das Bild nur 0,5625 x H breit - eine Figur (3 Studs breit, 5,5 hoch) braucht also H >= 7,
    ab Knie H ~ 5,5. Daraus wird die Brennweite gerechnet (nicht geschaetzt)."""
    import math
    d = math.dist(pos, look)
    fov = max(14.0, min(88.0, math.degrees(2 * math.atan(H / (2 * d)))))
    return cam("pos", pos=F(*pos), look=F(*look), fov=round(fov, 1), **kw)


# Einstellungen nach docs/roblox-stories.md "Bauplan". Gelernt aus den Kontrollboegen vom 19.12.:
#  - Roblox-Gesichter sieht man nur von vorn: reines Profil zeigt keine Mimik. Hauptbild ist darum das "Duell" schraeg
#    von der Kundenseite (-X): Kunde links von hinten/seitlich, Rick rechts von vorn, der Turm dazwischen im Hintergrund.
#  - Kamera mindestens ~6-7 Studs von Figuren weg (lieber Tele als nah) - sonst fuellt ein Arm das halbe Bild.
#  - Rick gestikuliert mit dem RECHTEN Arm (von der Kamera weg), der linke liegt auf der Kasse neben ihm.
#  - Kleine Figuren (Mia) nie ueber die Theke filmen (die Theke fuellt dann das halbe Bild) - von vorn oder von oben.
#  - Die -X-Seite vor und in der Bude bleibt frei (Kamerakorridor); Zuschauer stehen bei +X und hinter dem Helden.
# Kameras im Gneef-Stil (20.12.): weiter weg, Figuren ab Knie oder ganz, die Kirmes dahinter sichtbar; NIE jemand
# vor dem, um den es geht. Darum Schuss/Gegenschuss statt Ueber-die-Schulter:
#  - Rick von der Kundenseite schraeg-links-oben: der Strahl zu Rick laeuft links UEBER dem Helden vorbei
#  - der Held aus der Bude von rechts (neben dem Turm): Rick und Turm liegen ausserhalb des Bildes
#  - Zweier nur aus der Ferne schraeg von vorn-links: der Held steht links vorn, Rick rechts hinten, keiner verdeckt
#  - nah nur fuer Gesichter (von vorn) und Einschuebe (Uhr, Zeiger, Pedal, Kasse, Hand auf dem Schein)
CAMS = {
    "wide": ((0, 7, -26), (0, 6, 7), 22),
    "duel": ((-15, 8, -5), (-0.1, 4.6, 6.4), 14),
    "duel_mia": ((-13, 7, -4), (-0.1, 4.2, 6.4), 12),
    "duel_wide": ((-18, 9, -8), (0.3, 5.0, 7.0), 18),
    "duel_hands": ((-11, 7, -1.5), (-0.1, 4.4, 6.4), 9),
    "hands": ((5.5, 7.2, 7.8), (0, 3.85, 5.75), 4.8),
    "side_low": ((-9, 1.6, 6.5), (-0.6, 0.8, 7.6), 4.5),
    "side_lean": ((-8.5, 5.0, 6.8), (0, 4.0, 6.0), 7),
    "rick34": ((-12, 9, -1), (-0.3, 5.0, 8.1), 11),
    "rick_face": ((-8, 8.2, -1), (-0.2, 6.0, 8.1), 5.0),
    "rick_tooth": ((-8, 8.2, -1), (-0.4, 6.0, 8.55), 2.9),       # ganz nah auf Mund und Goldzahn (Zeile 17)
    "rick_box": ((-12, 7.5, 0), (-1.4, 4.6, 8.4), 10),
    "hero34": ((8.5, 7, 9.0), (0, 4.3, 4.6), 8),
    "hero_face": ((1.4, 5.4, 7.1), (0, 4.9, 4.6), 3.0),
    "hero_wait": ((6.0, 6.4, 9.5), (2.5, 3.6, 2.6), 10),
    "hero_wait_face": ((6.0, 7.2, 9.5), (2.5, 4.9, 2.6), 4.5),
    "hero_low": ((0.3, 2.2, 9.5), (0, 5.0, 5.0), 6),
    "front_kids": ((1.2, 4.6, -12), (1.2, 3.4, 2.8), 10),
    "front_hug": ((1.2, 4.2, -9), (1.2, 3.1, 2.9), 7.5),
    "slap": ((-6, 4.0, 6.45), (-0.25, 3.1, 6.45), 2.8),
    "teddy": ((-4.9, 8.5, -0.5), (-4.9, 7.5, 9.9), 6.8),
    "timer": ((2.9, 7.3, 4.2), (3.4, 7.6, 8.25), 3),
    "dial": ((2.7, 5.5, 3.0), (3.25, 5.0, 8.2), 3.6),
    "cashbox": ((-2.6, 3.9, 4.6), (-2.5, 3.6, 9.1), 3.2),
    "box_take": ((-6.5, 5.6, 4.0), (-3.4, 4.4, 8.9), 6.5),
    "mia_watch": ((6.5, 6.5, 9.5), (4.4, 2.6, 3.4), 6.5),
    "crowd": ((-2, 11, 9.5), (0.5, 2.8, -3.0), 14),
    "pile": ((-3.5, 8.5, 4.5), (-0.1, 1.2, 9.0), 6),
    "end": ((0, 5.2, -18), (0, 3.8, 0), 12),
    "end_hands": ((0.9, 5.6, -12), (0.9, 4.0, -0.5), 8),
}


def _camfn(key):
    pos, look, H = CAMS[key]

    def f(**k):
        c = P(pos, look, H, **k)
        c["cam"]["key"] = key
        return c
    return f


C = {k: _camfn(k) for k in CAMS}
RICK_GEAR = [
    prop("Boater", show=True), prop("Stache", show=True), prop("Vest", show=True), prop("GoldTooth", show=True),
    act("Rick", hold="Boater", hand="Head", off=[0, 0.72, 0, 0, 0, 0]),
    # Walross-Schnurrbart (Katalog-Mesh) direkt ueber der Oberlippe, Goldzahn in der oberen Zahnreihe (links von ihm):
    # sitzt im Mund, sieht man also nur, wenn er die Zaehne zeigt (Lachen, Grinsen, Schreck)
    act("Rick", hold="Stache", hand="Head", off=[0, -0.08, -0.82, 0, 0, 0], keep=True),
    act("Rick", hold="Vest", hand="UpperTorso", off=[0, 0, 0.72, 0, 0, 0], keep=True),
    act("Rick", hold="GoldTooth", hand="Head", off=[-0.09, -0.2, -0.67, 0, 0, 0], keep=True),
]
CROWD = [("C1", "Man2"), ("C2", "Woman2"), ("C3", "Boy"), ("C4", "Girl2"), ("C5", "Dad"), ("C6", "Mom"), ("C7", "Boy"),
         ("C8", "Woman2"), ("C9", "Man2"), ("C10", "Girl2")]


def crowd(**kw):
    return [act(n, **kw) for n, _t in CROWD]


def timer(n):
    return [prop("Timer" + k, show=(k == n)) for k in ("0", "1", "2", "3", "8", "9", "10")]


def dial_at(n):
    return [prop("Dial%d" % k, show=(k == n)) for k in (1, 2, 3, 4)]


def sparks(on):
    return [prop("SparksL", emit=on), prop("SparksR", emit=on)]


BOLTS = (("BoltA", 15), ("BoltB", 19), ("BoltC", 23), ("BoltD", 17))


def bolts(on):
    """Blitze zucken unregelmaessig (blink = Wechsel pro Sekunde) statt starr zu leuchten"""
    return [prop(n, blink=hz if on else False) for n, hz in BOLTS]


def R(x, y, z, **kw):
    """Greifpunkt im Rummel-Set: die Hand (der Fuss) landet genau dort"""
    kw["to"] = F(x, y, z)
    return kw


# Wer wohin greift. Der Kunde schaut zur Bude (+Z): seine RECHTE Hand ist bei -X. Rick schaut zurueck (-Z): seine LINKE
# Hand ist bei -X und liegt auf der Kasse neben ihm, mit der rechten zeigt er und schlaegt ein.
GRIP = {"Right": R(-0.85, 3.8, 5.72), "Left": R(0.85, 3.8, 5.72)}
NOGRIP = {"Right": False, "Left": False}
RICK_BOX = {"Left": R(-2.5, 3.52, 8.85)}
RICK_REST = {"Left": R(-2.5, 3.52, 8.85), "Right": False}
PEDAL_UP = {"LeftFoot": R(-0.6, 1.15, 7.6, jit=0.1, hz=1.6)}
PEDAL_DOWN = {"LeftFoot": R(-0.6, 0.78, 7.5, dur=0.1)}
PEDAL_OFF = {"LeftFoot": False}
SHAKE_HERO = R(0, 4.1, 6.3)
SHAKE_RICK = R(0, 4.1, 6.72)


SHOCK_WORDS = [
    # (Zeile, Wort oder 0 = Zeilenanfang, Befehle ...)
    # 0 "I was at the fair with my little sister when the carnival guy took her last dollar, zapped her off his machine,
    #    and laughed in her face."
    (0, 0, C["wide"](push=4.0), act("Mia", face="happy", reach=GRIP), act("Rick", reach=RICK_BOX), prop("MiaDollar", show=False)),
    (0, "took", C["rick34"](push=0.4), prop("MiaDollar", show=True),
     act("Rick", face="smug", reach={"Right": R(1.0, 5.0, 7.0)}, hold="MiaDollar", up=True, off=[0, 0.45, -0.25, 90, 0, 0])),
    (0, "zapped", C["duel_mia"](shake=0.9), *sparks(True), *timer("1"), act("Mia", pose="zap_stiff", face="shocked"),
     act("Rick", hold=False, reach={"Right": False, **PEDAL_DOWN}), prop("MiaDollar", show=False), prop("PedalSpark", emit=True)),
    (0, "off", act("Mia", reach=NOGRIP, walk="FA_MiaHit", dur=0.32, arc=0.7, back=True, pose="shocked", face="scared"), *sparks(False),
     prop("PedalSpark", emit=False)),
    (0, "laughed", C["rick34"](push=0.3), act("Rick", pose="belly_laugh", face="laugh", reach={"Left": False, **PEDAL_OFF},
                                            wiggle={"joint": "Neck", "amp": 9, "hz": 4.5, "dur": 2.2})),
    # 1 Rick: "Ten seconds on the handles wins the bear, sweetheart, and you lasted one. Easy money!"
    (1, 0, C["duel"](push=0.4), act("Rick", pose="idle", face="smug", reach={"Right": R(0.4, 4.4, 6.5), "Left": R(-2.5, 3.52, 8.85)}),
     act("Mia", pose="sad", face="sad")),
    (1, "wins", C["teddy"](push=0.3)),
    (1, "sweetheart,", C["rick34"](push=0.3), act("Rick", pose="lean_fwd", face="sly", reach={"Right": R(1.0, 3.3, 7.0)})),
    (1, "lasted", C["timer"]()),
    (1, "Easy", C["rick_box"](push=0.3), act("Rick", pose="idle", face="laugh", reach={"Left": R(-2.5, 3.6, 8.85, jit=0.14, hz=4), "Right": False})),
    # 2 "Mia had saved all summer for that giant teddy, and now her piggy bank was empty and she was crying into my shirt."
    (2, 0, C["front_kids"](push=0.3), *timer("0"), act("Mia", place="FA_MiaTurn", pose="sad", face="sad"),
     act("Kid", place="FA_HeroHug", face="sad", pose="look_down", look=20), act("Rick", reach=RICK_REST)),
    (2, "now", C["front_hug"](push=0.3), prop("Piggy", show=True), act("Mia", pose="idle", face="sad",
     reach={"Right": R(0.65, 2.5, 2.0, jit=0.12, hz=3), "Left": R(-0.05, 2.5, 2.0, jit=0.12, hz=3)},
     hold="Piggy", hand="Both", off=[0, 0.15, -0.1, 0, -90, 180])),
    (2, "crying", C["front_hug"](push=0.3), act("Mia", hold=False, hand="Both"), prop("Piggy", show=False),
     act("Mia", place="FA_MiaHug", pose="lean_fwd", face="cry", reach={"Right": R(1.9, 2.7, 3.45), "Left": R(1.85, 2.7, 2.5)}),
     act("Kid", face="sad", look=0, reach={"Left": R(1.15, 4.05, 2.7)})),
    # 3 "That's when I saw his boot, because every time a kid got close to ten, Big Rick stomped a hidden pedal under the
    #    counter, and nobody had ever won that bear."
    (3, 0, C["side_low"](push=0.3), act("Rick", pose="idle", face="smug", reach=PEDAL_UP),
     act("Kid", place="FA_HeroBack", pose="idle", face="suspicious", reach=NOGRIP),
     act("Mia", reach=NOGRIP, pose="sad", place="FA_MiaWatch"), act("Boy", place="FA_Boy", face="nervous", reach=GRIP), *timer("8")),
    (3, "every", C["duel_mia"](push=0.3)),
    (3, "close", C["timer"](), *timer("9")),
    (3, "stomped", C["side_low"](shake=0.7), act("Rick", reach=PEDAL_DOWN), prop("PedalSpark", emit=True)),
    (3, "hidden", C["duel_mia"](shake=0.8), *sparks(True), act("Boy", pose="zap_stiff", face="shocked")),
    (3, "under", act("Boy", reach=NOGRIP, walk="FA_BoyHit", dur=0.3, arc=0.7, back=True, pose="shocked", face="scared"), *sparks(False),
     prop("PedalSpark", emit=False)),
    (3, "nobody", C["teddy"](push=0.3), *timer("0"), act("Boy", place="FA_Off"), act("Rick", reach=PEDAL_OFF)),
    # 4 "My fists shook, but there was one thing Rick didn't know about me. I can't feel pain."
    (4, 0, C["hero_wait"](push=0.3), act("Kid", face="angry", pose="fists", wiggle={"joint": "RightElbow", "amp": 5, "hz": 9, "dur": 1.6})),
    (4, "Rick", C["rick34"](push=0.3), act("Rick", pose="idle", face="smug")),
    (4, "I", C["hero_wait_face"](push=0.4), act("Kid", face="sly", pose="idle")),
    # 5 "So I slapped my last dollar on the counter and grabbed both handles."
    (5, 0, C["slap"](shake=0.5), act("Kid", place="FA_Hero", pose="idle", face="smug", reach={"Right": R(-0.25, 3.32, 6.45, dur=0.12)}),
     prop("Dollar", show=True), act("Mia", place="FA_MiaWatch", pose="idle", face="nervous"),
     *[act(n, walk="FA_" + n, dur=1.6) for n, _t in CROWD]),
    (5, "grabbed", C["hero34"](push=0.3), act("Kid", reach=GRIP, face="calm")),
    # 6 Rick: "Another one! Hold on tight, tough guy."
    (6, 0, C["rick34"](push=0.3), act("Rick", pose="idle", face="laugh", reach={"Right": R(0.3, 4.9, 6.5)}), prop("Dollar", show=False)),
    # 7 "He stomped the pedal and sparks jumped across my knuckles, but I just yawned while the timer counted eight, nine, ten."
    (7, 0, C["side_low"](shake=0.7), act("Rick", face="sly", reach={"Right": False, **PEDAL_DOWN}), prop("PedalSpark", emit=True)),
    (7, "sparks", C["hands"](shake=0.5), *sparks(True)),
    (7, "but", C["hero34"](push=0.3), act("Kid", face="blank", pose="yawn_head", reach={"Left": R(0.12, 4.72, 5.2)}), prop("PedalSpark", emit=False)),
    (7, "eight,", C["timer"](), *timer("8")),
    (7, "nine,", *timer("9")),
    (7, "ten.", *timer("10")),
    # 8 Held: "Is it plugged in?"
    (8, 0, C["duel"](push=0.4), act("Kid", pose="idle", face="blank", reach=GRIP), *sparks(False), act("Rick", face="shocked", reach=PEDAL_OFF)),
    # 9 "The whole line burst out laughing, and Rick's face went red."
    (9, 0, C["crowd"](push=0.4), *crowd(pose="laugh", face="laugh"), act("Mia", face="laugh", pose="idle")),
    (9, "Rick's", C["rick_face"](push=0.5), act("Rick", face="angry", flush=0.55)),
    # 10 Rick: "The machine's broken, that doesn't count! Double or nothing, thirty seconds, full power!"
    (10, 0, C["rick34"](shake=0.4), act("Rick", pose="lean_fwd", face="angry", reach={"Right": R(0.3, 4.9, 6.3, jit=0.12, hz=5)}),
     *crowd(pose="idle", face="happy"), *timer("0")),
    (10, "Double", C["duel"](push=0.4)),
    (10, "thirty", C["dial"](), act("Rick", pose="idle", reach={"Right": False}), *dial_at(2)),
    (10, "full", *dial_at(3)),
    # 11 "He cranked the dial into the red, and that's when I smelled smoke. My stomach dropped, because not feeling pain
    #     doesn't mean you can't get cooked. If I held on, my hands would fry, but if I let go, Mia's money was gone for good."
    (11, 0, C["dial"](shake=0.6, push=0.3), *dial_at(4), prop("TowerSparks", emit=True), *sparks(True), act("Rick", flush=0.25)),
    (11, "that's", C["hands"](push=0.3), prop("HandSmoke", emit=True), act("Rick", face="smug", flush=0)),
    (11, "My", C["hero_face"](push=0.4), act("Kid", face="shocked")),
    (11, "you", act("Kid", face="nervous")),
    (11, "If", C["hands"](push=0.4), prop("HandleGlow", show=True)),
    (11, "but", C["mia_watch"](push=0.3), prop("Piggy", show=True), act("Mia", face="scared",
     reach={"Right": R(3.88, 2.5, 3.61), "Left": R(4.48, 2.5, 3.97)}, hold="Piggy", hand="Both", off=[0, 0.15, -0.1, 0, -90, 0])),
    # 12 "So I looked for a way out, and there it was. Rick was leaning on his metal cash box with one hand, grinning at me."
    (12, 0, C["hero34"](push=0.3), act("Kid", face="nervous", look=30)),
    (12, "way", act("Kid", look=-30)),
    (12, "there", act("Kid", face="sly", look=-12)),
    (12, "Rick", C["rick_box"](push=0.4)),
    (12, "grinning", C["rick34"](push=0.3), act("Rick", face="smug", pose="idle")),
    # 13 "I let go of one handle and held out my free hand. Deal. Shake on it?"
    (13, 0, C["duel"](push=0.4), act("Kid", face="fakesmile", look=0, reach={"Right": SHAKE_HERO}), prop("SparksR", emit=False)),
    (13, "Deal.", C["duel_hands"](push=0.3)),
    # 14 Rick: "Easy money, kid."
    (14, 0, C["rick34"](push=0.3), act("Rick", pose="lean_fwd", face="laugh", reach={"Right": R(0.3, 4.6, 7.0)})),
    # 15 "He grabbed my hand, and every volt in that machine went straight through me and into him."
    (15, 0, C["duel_hands"](push=0.3), act("Rick", face="smug", reach={"Right": dict(SHAKE_RICK, dur=0.15)})),
    (15, "every", C["duel"](shake=1.3), *bolts(True), prop("RickZap", show=True, emit=True), prop("BoxSpark", emit=True),
     act("Rick", hold="RickZap", hand="UpperTorso", off=[0, 0, 0, 0, 0, 0]),
     act("Rick", pose="zap_stiff", face="shocked", reach={"Right": dict(SHAKE_RICK, jit=0.1, hz=12)},
         wiggle={"joint": "Waist", "amp": 5, "hz": 13, "dur": 14}),
     act("Kid", face="smug", reach={"Right": dict(SHAKE_HERO, jit=0.1, hz=12)})),
    (15, "into", C["rick34"](shake=1.5), act("Rick", hold=False, hand="Head"), prop("Boater", show=False),
     prop("HairUp", show=True), act("Rick", hold="HairUp", hand="Head", off=[0, 0.6, 0, 0, 0, 0]), act("Rick", face="panic")),
    # 16 Rick schreit
    (16, 0, C["rick_face"](shake=1.6)),
    # 17 "His hair shot straight up and his gold tooth lit up like a light bulb, but he couldn't let go, because his own
    #     machine wouldn't let him."
    (17, 0, C["rick34"](shake=0.8, push=0.4)),
    (17, "his", C["rick_tooth"](shake=0.6, push=0.3), prop("ToothGlow", show=True, emit=True),
     act("Rick", hold="ToothGlow", hand="Head", off=[-0.09, -0.2, -0.71, 0, 0, 0], keep=True)),
    (17, "but", C["duel_hands"](shake=0.8, push=0.3)),
    (17, "because", C["duel"](shake=0.9)),
    # 18 Rick: "Turn it off! Turn it off!"
    (18, 0, C["rick34"](shake=1.2), act("Rick", face="panic")),
    # 19 Held: "I can't, my hand's full. Mia, how long was it again?"
    (19, 0, C["hero34"](push=0.3), act("Kid", face="smug", look=0)),
    (19, "Mia,", act("Kid", look=40)),
    # 20 Mia: "Ten seconds! One! Two! Three!"
    (20, 0, C["mia_watch"](push=0.3), act("Mia", hold=False, hand="Both", reach=NOGRIP), prop("Piggy", show=False),
     act("Mia", pose="cheer", face="excited"), *timer("0")),
    (20, "One!", *timer("1"), act("Mia", wiggle={"joint": "RightShoulder", "amp": 10, "hz": 2.4, "dur": 4})),
    (20, "Two!", *timer("2")),
    (20, "Three!", *timer("3")),
    # 21 "Two hundred people counted with her, and at ten I let go and Rick flew backwards into his own prize wall while
    #     teddies rained down on him."
    (21, 0, C["crowd"](push=0.4), *crowd(pose="cheer", face="excited"), act("Kid", look=0)),
    (21, "at", C["timer"](), *timer("10")),
    (21, "I", C["duel_wide"]()),
    (21, "let", act("Kid", face="smug", reach={"Right": R(-0.85, 3.8, 5.72)}), *bolts(False), prop("RickZap", emit=False), prop("BoxSpark", emit=False),
     prop("TowerSparks", emit=False), *sparks(False), prop("HandSmoke", emit=False), prop("HandleGlow", show=False)),
    (21, "Rick", C["duel_wide"](shake=1.1), act("Rick", reach={"Left": False, "Right": False}, walk="FA_RickWall", dur=0.3, arc=1.3, back=True, pose="shocked"),
     act("Rick", hold=False, hand="UpperTorso"), prop("RickZap", show=False)),
    (21, "prize", act("Rick", place="FA_Off"), prop("TeddyPile", show=True), prop("HairUp", show=False), prop("ToothGlow", show=False, emit=False),
     prop("Stache", show=False), prop("Vest", show=False), prop("GoldTooth", show=False),
     *[prop("TeddyFall%d" % i, show=True, to=F(-2.0 + i * 0.6, 0.5 + (i % 2) * 0.9, 8.4 + (i % 3) * 0.55), dur=0.45 + 0.08 * i, arc=0.0)
       for i in range(1, 7)]),
    (21, "teddies", C["pile"](shake=0.6)),
    # 22 "I put the giant bear in Mia's arms, took her dollars back out of the cash box, and leaned over the counter."
    (22, 0, C["front_kids"](push=0.3), prop("BigTeddy", show=False), prop("BigTeddyHeld", show=True),
     act("Kid", place="FA_HeroGive", pose="idle", face="happy", reach={"Right": False, "Left": R(0.75, 3.55, 2.7)}),
     act("Mia", place="FA_MiaTeddy", pose="idle", face="excited", hold="BigTeddyHeld", hand="Both", off=[0, -1.66, -0.15, 0, 0, 0],
         reach={"Right": R(1.05, 2.4, 1.9), "Left": R(-0.25, 2.4, 1.9)}),
     *dial_at(1), *timer("0"), *[act(n, place="FA_E" + n[1:], pose="laugh", face="happy") for n, _t in CROWD]),
    (22, "took", P((-7.5, 5.4, 4.0), (-3.4, 4.6, 8.6), 6.5, push=0.3), act("Kid", place="FA_HeroBox", face="smug", reach={"Left": False, "Right": R(-2.6, 3.6, 9.0)})),
    (22, "dollars", act("Kid", place="FA_HeroBox2", reach={"Right": R(-3.0, 5.3, 7.7)}, hold="Dollars", up=True, off=[0, 0.35, -0.2, 90, 0, 0]),
     prop("BoxMoney", show=False), prop("Dollars", show=True)),
    (22, "leaned", C["side_lean"](push=0.3), act("Kid", place="FA_HeroLean", pose="lean_fwd", face="smug", hold=False,
     reach={"Right": R(-0.75, 3.3, 6.3), "Left": R(0.75, 3.3, 6.3)}), prop("Dollars", show=False)),
    # 23 Held: "Easy money."
    (23, 0, C["hero_low"](push=0.3)),
    # 24 "I didn't feel a thing, but Mom still checked my hands twice."
    (24, 0, C["end"](push=0.5), act("Kid", place="FA_HeroEnd", pose="idle", face="calm", reach=NOGRIP),
     act("Mia", place="FA_MiaEnd", face="laugh", reach={"Right": R(-0.05, 2.4, -1.0), "Left": R(-1.35, 2.4, -1.0)})),
    (24, "Mom", C["end_hands"](push=0.3), act("Kid", pose="look_hands", face="sheepish")),
]


def _shock():
    import os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "src"))
    from snipload import stories as S
    st = S.get("shock-tower")
    beats = []
    for line, word, *items in SHOCK_WORDS:
        ws = S.spoken(st["lines"][line][1]).split()
        if word == 0:
            k = 0
        else:
            assert word in ws, (line, word, ws)
            k = ws.index(word)
        beats.append((line, k, *items))
    return {
        "roles": {"narrator": "Kid", "carnie": "Rick", "sister": "Mia"},
        "say": {8: (0, None), 13: (12, None), 19: (0, None), 23: (0, None)},
        "actors": [
            {"name": "Kid", "template": "Me", "place": "FA_HeroWait", "face": "calm"},
            {"name": "Mia", "place": "FA_Mia", "face": "nervous"},
            {"name": "Rick", "place": "FA_Rick", "face": "smug"},
        ] + [{"name": n, "template": t, "place": "FA_S" + n[1:], "face": "happy"} for n, t in CROWD]
          + [{"name": "Boy", "template": "Boy", "place": "FA_Off", "face": "happy"}],
        "start": [light("fair")] + RICK_GEAR + timer("0") + dial_at(1) + [act("Rick", pose="idle", reach=RICK_BOX)],
        "beats": beats,
    }


SHOCK = _shock()


# --------------------------------------------------------------------------------------------- Weihnachten (christmas-ring)
XO = (400.0, 0.0, 600.0)   # Ursprung des Weihnachtszimmers (wie in set_christmas.luau)


def X(x, y, z):
    return [round(XO[0] + x, 3), round(XO[1] + y, 3), round(XO[2] + z, 3)]


def XP(pos, look, H, **kw):
    """feste Kamera im Weihnachtszimmer (wie P: H = Bildhoehe in Studs am Blickpunkt, 9:16 ist 0,5625 H breit)"""
    import math
    d = math.dist(pos, look)
    fov = max(14.0, min(88.0, math.degrees(2 * math.atan(H / (2 * d)))))
    return cam("pos", pos=X(*pos), look=X(*look), fov=round(fov, 1), **kw)


# Blickrichtung der Hauptkamera ist +Z (Norden): im Bild ist Osten (+X) LINKS, Westen rechts.
# Sitzordnung: Nordseite Joe (-3.2), Mama (0), Held (3.2) schauen zur Kamera; Brad am Westende schaut nach Osten,
# Oma am Ostende nach Westen. Kameras nach dem Bauplan: weit genug weg, Gesichter von vorn, nie jemand davor.
XCAMS = {
    "intro": ((2.4, 6.2, -2.6), (1.6, 4.0, 8.2), 8.4),          # Held und Mama beim Essen, Truthahn vorn
    "grandma": ((1.6, 5.2, 2.4), (6.6, 3.6, 5.0), 5.2),
    "brad_med": ((-1.6, 5.2, 7.0), (-6.6, 3.8, 5.0), 4.8),
    "brad_face": ((-2.8, 5.0, 3.4), (-6.55, 4.2, 5.0), 4.4),
    "kid_face": ((3.8, 5.1, 2.8), (3.2, 4.15, 8.3), 4.4),
    "mom_face": ((0.3, 5.4, 3.0), (0.0, 4.6, 8.3), 4.4),
    "joe_face": ((-3.3, 5.7, 3.0), (-3.6, 4.9, 8.3), 4.8),
    "purse": ((2.4, 5.0, -2.4), (4.4, 3.2, -7.0), 5.0),
    "presents": ((-5.8, 1.6, 6.2), (-9.2, 1.2, 10.4), 4.0),
    "stare": ((1.0, 6.2, -2.2), (0.6, 4.3, 8.2), 8.6),
    "photo": ((4.8, 5.7, 14.4), (5.5, 5.55, 17.75), 2.4),
    "sofa": ((-1.6, 5.2, -1.6), (-2.0, 3.4, -7.0), 5.6),
    "show": ((-1.0, 5.8, 1.4), (-2.6, 5.4, -5.2), 7.6),
    "box_up": ((-2.4, 8.8, -2.8), (-3.42, 6.95, -4.94), 2.2),
    "tree_mom": ((-4.4, 6.0, 4.2), (-7.4, 4.4, 8.2), 5.6),
    "give": ((-7.35, 7.2, -3.2), (-7.35, 4.6, 2.0), 5.6),
    "brad_wink": ((-4.0, 5.6, 2.0), (-8.4, 4.4, 2.4), 5.0),
    "grandma_box": ((3.6, 4.6, 3.4), (5.8, 3.6, 5.0), 3.2),
    "box_empty": ((4.2, 5.4, 4.4), (5.1, 3.0, 5.0), 1.8),
    "room_high": ((11.5, 10.6, -5.5), (-2.0, 3.0, 6.5), 15.0),
    "foot_low": ((-8.6, 0.6, 1.4), (-7.75, 0.4, 4.7), 2.4),
    "joebox": ((-11.2, 4.6, 5.0), (-11.2, 1.03, 8.3), 4.2),
    "kid_tree": ((-15.2, 4.2, 3.0), (-10.6, 2.6, 7.2), 6.6),
    "det_up": ((-2.6, 5.6, 11.4), (-8.6, 5.2, 7.4), 7.0),
    "walk": ((8.0, 5.0, 12.4), (-4.0, 4.0, 11.6), 5.2),
    "behind_mom": ((0.6, 6.2, 0.8), (0.6, 5.0, 9.6), 7.6),
    "behind_joe": ((-2.6, 6.4, 0.8), (-2.6, 5.2, 9.6), 7.8),
    "behind_brad": ((-2.2, 6.0, 3.2), (-7.6, 4.6, 5.8), 7.4),
    "sweep": ((-5.6, 5.0, -1.6), (-8.4, 3.6, 2.0), 5.8),
    "sweep_low": ((-6.6, 1.0, -0.4), (-8.3, 0.5, 2.0), 3.2),
    "brad_stand_face": ((-4.0, 5.4, 2.8), (-8.4, 4.6, 2.4), 4.6),
    "run": ((-8.6, 5.2, 9.2), (-8.8, 3.2, 3.2), 7.4),
    "slide_low": ((-6.0, 5.8, 11.4), (-9.6, 3.1, 7.3), 8.0),
    "crash": ((-14.6, 5.0, 2.0), (-10.6, 3.4, 9.0), 9.4),
    "tree_fall": ((-9.6, 5.6, -7.6), (-11.2, 2.2, 9.0), 19.4),
    "ring_floor": ((0.0, 1.1, 4.2), (5.6, 0.5, 5.0), 3.0),
    "brad_lie": ((-11.4, 5.6, 1.9), (-11.4, 0.5, 0.5), 3.6),     # von den Fuessen her: Gesicht steht richtig
    "family_clap": ((-1.8, 6.6, -1.6), (-1.8, 4.6, 8.4), 9.0),
    "grandma_ring": ((0.6, 4.9, 5.9), (6.1, 4.3, 5.9), 5.2),
    "lie_two": ((-12.4, 6.6, 6.4), (-10.4, 3.6, 0.8), 8.0),
    "kid_over": ((-13.4, 4.8, 0.8), (-9.8, 4.2, 0.6), 4.8),
    "coal": ((-6.6, 5.0, 3.8), (-11.2, 2.4, -0.6), 7.2),
}


def _xcamfn(key):
    pos, look, H = XCAMS[key]

    def f(**k):
        c = XP(pos, look, H, **k)
        c["cam"]["key"] = key
        return c
    return f


XC = {k: _xcamfn(k) for k in XCAMS}


def XR(x, y, z, **kw):
    """Greifpunkt im Weihnachtszimmer"""
    kw["to"] = X(x, y, z)
    return kw


# Metalldetektor (Katalog-Modell, Massstab 0,95): Griff und Spule relativ zum Drehpunkt (Mitte unten)
DET_GRIP = (0.0, 3.37, -1.235)
DET_COIL = (0.0, 0.067, 0.73)


def det(yaw, coil, up, fwd, **kw):
    """Held haelt den Detektor so, dass die Spule genau bei coil (Zimmer-Koordinaten) liegt; up/fwd = Richtung
    Griff -> Spule (hoch, nach vorn) im Koerper des Helden. Liefert act-Argumente: hold mit Versatz + Hand-Ziel."""
    import math
    vy, vz = DET_COIL[1] - DET_GRIP[1], DET_COIL[2] - DET_GRIP[2]
    L = math.hypot(vy, vz)
    dy, dz = up, -fwd
    n = math.hypot(dy, dz)
    dy, dz = dy / n * L, dz / n * L
    a = math.atan2(dz, dy) - math.atan2(vz, vy)
    c, s_ = math.cos(a), math.sin(a)
    gy, gz = DET_GRIP[1] * c - DET_GRIP[2] * s_, DET_GRIP[1] * s_ + DET_GRIP[2] * c
    off = [0, round(-gy, 3), round(-gz, 3), round(math.degrees(a), 2), 0, 0]
    fx, fz = -math.sin(math.radians(yaw)), -math.cos(math.radians(yaw))
    # Spule relativ zur Hand in Weltrichtung: nach vorn -dz, nach oben dy
    hx = coil[0] - fx * (-dz)
    hy = coil[1] - dy
    hz = coil[2] - fz * (-dz)
    kw.update(hold="Detector", up=True, off=off, reach={"Right": XR(round(hx, 3), round(hy, 3), round(hz, 3), dur=kw.pop("dur", 0.25))})
    return kw


# Kopfdrehung (look): positiv = zur eigenen LINKEN Seite. Wer nach Sueden schaut (Nordseite), hat Osten (+X) rechts.
LOOK_KID = {"Mom": -45, "Joe": -35, "Grandma": 40, "Brad": -15}     # alle schauen zum Helden
LOOK_SOFA = {"Mom": 25, "Joe": 20, "Grandma": -35, "Kid": 30}        # alle schauen zu Brad am Sofa (Suedwest)
FORK_HOLD = dict(hold="Fork", off=[0, -0.35, -0.05, -90, 0, 0])
# Geschenk: Versatz von der Mitte beider Haende (im Koerper gemessen) - so sitzt es vor dem Bauch, das Gesicht bleibt frei
PRESENT_STAND = dict(hold="BigPresent", hand="Both", off=[0, -0.1, 0.2, 0, 0, 0])        # Pose hug_box
PRESENT_SIT = dict(hold="BigPresent", hand="Both", off=[0, -0.02, 0.17, 0, 0, 0])        # Pose sit+hold_lap
PRESENT_KID = dict(hold="BigPresent", hand="Both", off=[0, -0.08, 0.1, 0, 0, 0])         # Pose hug_box2
BOX_UP = dict(hold="RingBox", up=True, off=[0, 0.55, 0, 0, 180, 0])


def looks(m, **kw):
    return [act(n, look=v, **kw) for n, v in m.items()]


XMAS_WORDS = [
    # 0 "I was eating Christmas dinner when Grandma screamed that her diamond ring was gone, and my cousin Brad
    #    pointed his fork straight at me."
    (0, 0, XC["intro"](push=0.5), act("Kid", pose="sit_fork", face="chew"), act("Mom", pose="sit_table", face="happy"),
     act("Joe", pose="sit_table", face="happy"), act("Grandma", pose="sit_table", face="happy"),
     act("Brad", pose="sit_fork", face="calm", **FORK_HOLD), prop("Fork", show=True)),
    (0, "Grandma", XC["grandma"](push=0.3), act("Grandma", pose="sit+shocked", face="panic")),
    (0, "her", act("Grandma", pose="sit+show_left", face="shocked")),
    (0, "and", XC["brad_med"](push=0.3), act("Brad", pose="sit+point", face="angry", look=-15)),
    (0, "straight", XC["kid_face"](push=0.3), act("Kid", pose="sit_table", face="shocked", look=40)),
    # 1 Brad: "It was him, Grandma! I saw him by your purse. And everybody knows thieves don't get presents."
    (1, 0, XC["brad_face"](push=0.3), act("Brad", face="angry", pose="sit+point")),
    (1, "I", XC["purse"](push=0.25)),
    (1, "And", XC["brad_face"](push=0.3), act("Brad", face="smug", pose="sit_fork", look=0)),
    (1, "presents.", XC["presents"](push=0.3)),
    # 2 "My whole family stopped chewing and stared at me, and Mom's face went white."
    (2, 0, XC["stare"](push=0.4), *[act(n, pose="sit_table", face="shocked") for n in ("Joe", "Mom", "Grandma")],
     *looks(LOOK_KID), act("Kid", face="nervous", pose="sit_table", look=0), act("Brad", hold=False, pose="sit_table"),
     prop("Fork", show=False)),
    (2, "Mom's", XC["mom_face"](push=0.4), act("Mom", pale=0.45, face="shocked")),
    # 3 "My stomach dropped, because that ring was the last thing Grandpa ever gave her, and if they believed
    #    Brad, I wasn't just losing my presents, I was losing Grandma."
    (3, 0, XC["kid_face"](push=0.4), act("Kid", face="scared"), act("Mom", pale=0)),
    (3, "that", XC["photo"](push=0.35)),
    (3, "and", XC["kid_face"](push=0.3), act("Kid", face="sad")),
    (3, "my", XC["presents"](push=0.3)),
    (3, 25, XC["grandma"](push=0.3), act("Grandma", face="sad", pose="sit_sad", look=0)),
    # 4 "I said I never even touched her purse, but Brad was already digging through my backpack on the couch."
    (4, 0, XC["kid_face"](push=0.3), act("Kid", pose="sit+shrug", face="nervous"),
     act("Brad", place="XM_BradSofa", pose="sit+dig", face="sly", look=0),
     act("Brad", hold="Backpack", hand="Both", off=[0, -0.6, -0.4, 0, 180, 0])),
    (4, "but", XC["sofa"](push=0.3)),
    # 5 Brad: "Then what's this, Sherlock?"
    (5, 0, XC["show"](push=0.3), act("Brad", hold=False, hand="Both"), prop("Backpack", to=X(-3.0, 1.43, -7.3), dur=0.01),
     act("Brad", place="XM_BradShow", pose="wave", face="smug", **BOX_UP), prop("RingBox", show=True), prop("LidOpen", show=False)),
    # 6 "He held up Grandma's little red ring box so the whole table could see it, and everybody gasped."
    (6, 0, XC["box_up"](push=0.15)),
    (6, "so", XC["show"](push=0.3)),
    (6, "everybody", XC["stare"](shake=0.3), *[act(n, face="shocked", pose="sit+shocked") for n in ("Mom", "Joe", "Grandma")],
     *looks(LOOK_SOFA), act("Kid", face="panic", pose="sit+shocked")),
    # 7 Mama: "Oh, honey... how could you?"
    (7, 0, XC["mom_face"](push=0.3), act("Mom", face="sad", pose="sit_table", look=-15)),
    # 8 "Mom pulled my big present out from under the tree and handed it straight to Brad, and he winked at me over
    #    the bow."
    (8, 0, XC["tree_mom"](push=0.3), act("Mom", place="XM_MomTree", pose="hug_box", face="sad", look=0),
     act("Mom", hold="BigPresent", hand="Both", off=[0, -0.6, 0.3, 0, 0, 0]),
     act("Brad", place="XM_BradTake", pose="idle", face="smug", hold=False), prop("RingBox", show=False)),
    (8, "handed", XC["give"](push=0.15), act("Mom", place="XM_MomGive", pose="hug_box", face="sad"),
     act("Mom", hold="BigPresent", hand="Both", off=[0, -0.45, 0.35, 0, 0, 0])),
    (8, "to", act("Mom", hold=False, hand="Both", pose="idle"), act("Brad", pose="hug_box", **PRESENT_STAND)),
    (8, 16, XC["brad_wink"](push=0.3), act("Brad", face="wink"), act("Mom", place="XM_Mom", pose="sit_sad")),
    # 9 Brad: "Merry Christmas to me."
    (9, 0, XC["brad_wink"](push=0.4), act("Brad", face="smug")),
    # 10 "But when Grandma opened the box, it was empty, and that's when it hit me. Whoever put that box in my bag
    #     still had the ring, so it had to be somewhere in this room."
    # das Kaestchen steht vor Oma auf dem Tisch (in den Haenden hielt sie es vors Gesicht)
    (10, 0, XC["grandma_box"](push=0.3), prop("RingBox", show=True, to=X(5.1, 2.72, 5.0), rot=[0, -90, 0], dur=0.01),
     prop("LidOpen", show=False), act("Grandma", pose="sit_table", face="sad"),
     act("Brad", place="XM_Brad", pose="sit+hold_lap", face="blank", **PRESENT_SIT),
     act("Mom", pose="sit_table", face="sad", look=0), act("Joe", look=0, pose="sit_table"), act("Kid", look=0, pose="sit_table")),
    (10, "box,", prop("LidClosed", show=False), prop("LidOpen", show=True)),
    (10, "empty,", XC["box_empty"](push=0.2)),
    (10, "that's", XC["kid_face"](push=0.4), act("Kid", face="shocked")),
    (10, "Whoever", act("Kid", face="suspicious")),
    (10, "so", XC["room_high"](push=0.5)),
    # 11 "I looked at Brad, and Brad wasn't eating. He was sitting very still, with his left foot tucked way back
    #     under his chair."
    (11, 0, XC["kid_face"](push=0.3), act("Kid", look=45, face="suspicious")),
    (11, "and", XC["brad_med"](push=0.3), act("Brad", face="nervous"), act("Joe", pose="sit_fork", face="chew"),
     act("Mom", pose="sit_fork", face="chew")),
    (11, "with", XC["foot_low"](push=0.3), act("Brad", reach={"LeftFoot": XR(-7.7, 0.2, 4.7)})),
    # 12 "But I couldn't just say it, because if I blamed him without proof, I'd look like a liar trying to save
    #     himself, and nobody would ever believe me again."
    (12, 0, XC["kid_face"](push=0.3), act("Kid", look=0, pose="sit_think", face="nervous")),
    (12, "I'd", XC["stare"](push=0.3), *[act(n, face="strict", pose="sit_table") for n in ("Mom", "Joe")], *looks(LOOK_KID),
     act("Grandma", face="sad", pose="sit_sad")),
    (12, "nobody", XC["kid_face"](push=0.3), act("Kid", face="sad", pose="sit_table")),
    # 13 "That's when I saw the long box under the tree with Uncle Joe's name on it. He'd been bragging about his
    #     new metal detector all night."
    (13, 0, XC["kid_face"](push=0.3), act("Kid", look=60, face="sly"), act("Mom", look=0), act("Joe", look=0)),
    (13, "the", XC["joebox"](push=0.3)),
    (13, "He'd", XC["joe_face"](push=0.3), act("Joe", pose="sit+shrug", face="laugh",
     wiggle={"joint": "Waist", "amp": 4, "hz": 3, "dur": 3})),
    # 14 "So I ripped off the paper, flipped the switch, and started walking around the table."
    (14, 0, XC["kid_tree"](push=0.3), act("Kid", place="XM_KidTree", pose="crouch", face="determined", look=0),
     act("Joe", pose="sit_table", face="calm")),
    (14, "ripped", prop("JoeBox", show=False), prop("JoeBoxOpen", show=True),
     *[prop("Paper%d" % i, show=True) for i in range(1, 7)]),
    (14, "flipped", XC["det_up"](push=0.2), prop("Detector", show=True), prop("DetRed", show=False), prop("DetGreen", show=True),
     act("Kid", place="XM_KidTreeUp", pose="idle", **det(-90, (-7.9, 7.6, 7.4), 3.4, 0.8))),
    # erst nach hinten hinter die Stuehle, dann hinter allen entlang (sonst laeuft er quer durch Joes Stuhl)
    # feste Kamera am Ostende, dreht dem Jungen hinterher (er kommt hinter den Stuehlen auf sie zu)
    (14, "started", cam("pan", actor="Kid", pos=X(8.0, 5.0, 12.4), fov=40, down=1.0, track=True, push=0),
     act("Kid", walk="XM_KidWalkMid", dur=0.7, face="determined", reach={"Right": False})),
    (14, "around", act("Kid", walk="XM_KidBehindMom", dur=1.2)),
    # 15 Oma: "Sweetie, what on earth are you doing?"
    (15, 0, XC["grandma"](push=0.3), act("Grandma", pose="sit_table", face="confused", hold=False, hand="Both", look=40),
     prop("RingBox", show=False)),
    # 16 "It stayed quiet over Mom, quiet over Uncle Joe, but the second it got to Brad, it started screaming."
    (16, 0, XC["behind_mom"](push=0.3), act("Kid", place="XM_KidBehindMom", face="determined", **det(33, (0.15, 6.2, 8.5), 2.6, 2.2)),
     act("Mom", face="confused", look=-30), act("Grandma", look=0)),
    (16, 5, XC["behind_joe"](push=0.3), act("Kid", place="XM_KidBehindJoe", **det(33, (-3.45, 6.6, 8.5), 2.6, 2.2)),
     act("Joe", face="confused", look=-30), act("Mom", look=0)),
    (16, "but", XC["behind_brad"](push=0.3), act("Kid", place="XM_KidBehindBrad", **det(-55, (-6.6, 5.8, 5.2), 2.6, 2.2)),
     act("Joe", look=0)),
    (16, "Brad,", prop("DetGreen", show=False), prop("DetRed", blink=7), act("Brad", face="panic"), XC["behind_brad"](shake=0.4)),
    # 17 Brad: "That's my belt buckle, genius!"
    (17, 0, XC["brad_face"](push=0.3), act("Brad", face="nervous", pose="sit+hold_lap")),
    # 18 "So I moved it down past his belt and past his knees, and the closer I got to his left shoe, the louder it beeped."
    (18, 0, XC["sweep"](push=0.3), act("Brad", place="XM_BradStand", pose="hug_box", face="nervous", look=35, reach={"LeftFoot": False}, **PRESENT_STAND),
     act("Kid", place="XM_KidSweep", pose="idle", face="determined", **det(180, (-8.35, 2.5, 1.6), -0.3, 3.2))),
    (18, "knees,", act("Kid", **det(180, (-8.35, 1.3, 1.6), -1.5, 3.0, dur=0.5))),
    (18, "the", XC["sweep_low"](push=0.3), prop("DetRed", blink=14),
     act("Kid", place="XM_KidSweep2", **det(180, (-8.35, 0.35, 1.7), -2.4, 2.6, dur=0.5))),
    (18, "louder", XC["brad_stand_face"](shake=0.5), act("Brad", face="panic")),
    # 19 "Brad jumped up and ran, but his shoes slid on the wrapping paper, and he flew headfirst into the Christmas tree."
    (19, 0, XC["run"](push=0.3), act("Brad", walk="XM_BradStand", dur=0.35, arc=0.8, pose="shocked", face="panic"),
     act("Kid", pose="idle", face="shocked", reach={"Right": False}, hold=False), prop("Detector", show=False),
     prop("DetRed", blink=False)),
    (19, "ran,", act("Brad", walk="XM_BradRun", dur=0.8, pose="hug_box")),
    (19, "slid", XC["slide_low"](push=0.2), act("Brad", walk="XM_BradSlide", dur=0.5, pose="slide", face="scared"),
     act("Brad", hold=False, hand="Both"), prop("BigPresent", to=X(-14.2, 0.75, 1.6), rot=[0, 25, 0], dur=0.7, arc=3.5)),
    (19, "he", XC["crash"](push=0.2), act("Brad", walk="XM_BradHit", dur=0.45, arc=0.6, back=True, pose="dive", face="panic")),
    (19, "Christmas", XC["crash"](shake=1.0), prop("Tree", to="XM_TreeWobble", dur=0.12)),
    (19, "tree.", prop("Tree", to=X(-11.4, 0, 13.2), rot=[0, 0, 0], dur=0.15)),
    # 20 "The whole tree came down on top of him, his shoe flew off, and Grandma's ring bounced across the floor and
    #     landed right between her slippers."
    (20, 0, XC["tree_fall"](push=0.2), act("Brad", walk="XM_BradLie", dur=0.45, arc=2.0, back=True, pose="lie_empty", face="scared"),
     act("Kid", place="XM_KidEnd", pose="idle", face="shocked")),
    (20, "came", prop("Tree", to="XM_TreeFallen", dur=0.55)),
    (20, "him,", XC["tree_fall"](shake=1.2), act("Brad", face="dizzy")),
    (20, "his", act("Brad", hideacc={"leftshoe": True}), prop("FlyShoe", show=True, to=X(-11.4, 0.4, 4.2), dur=0.01)),
    (20, "flew", prop("FlyShoe", to=X(-8.6, 0.25, 6.4), rot=[40, 70, 10], dur=0.6, arc=3.0)),
    (20, "Grandma's", XC["ring_floor"](push=0.1), prop("Ring", show=True, to=X(1.0, 0.02, 4.4), rot=[0, 30, 0], dur=0.01)),
    (20, "bounced", prop("Ring", to=X(3.0, 0.02, 4.6), rot=[0, 200, 0], dur=0.35, arc=0.7)),
    (20, "the", prop("Ring", to=X(4.2, 0.02, 4.8), rot=[0, 330, 0], dur=0.3, arc=0.45)),
    (20, "landed", prop("Ring", to=X(5.3, 0.02, 5.0), rot=[0, 420, 0], dur=0.3, arc=0.25)),
    # 21 "Brad lay there under the branches with the star stuck on his head, and the whole family started clapping."
    (21, 0, XC["brad_lie"](push=0.3), prop("HeadStar", show=True),
     act("Brad", hold="HeadStar", hand="Head", off=[0, 0.75, 0, 0, 0, 0], keep=True),
     prop("TreeStar", show=False), act("Kid", place="XM_KidOverBrad", pose="idle", face="smug")),
    (21, "and", XC["family_clap"](push=0.3), *[act(n, pose="sit+clap", face="laugh", look=0,
     wiggle={"joint": "RightShoulder", "amp": 8, "hz": 5, "dur": 4}) for n in ("Mom", "Joe")],
     act("Grandma", pose="sit+clap", face="happy", look=0)),
    # 22 Oma: "That's my little Sherlock!"
    (22, 0, XC["grandma_ring"](push=0.3), prop("Ring", to=X(0, -50, 0), dur=0.01),
     act("Grandma", pose="sit+ring_left", face="happy", hold="Ring", hand="LeftHand", up=True, off=[0, 0.25, 0, 0, 0, 0])),
    # 23 "I took my present back out of his arms and leaned over the tree. Thieves don't get presents, Brad."
    (23, 0, XC["lie_two"](push=0.15), act("Kid", pose="hug_box2", **PRESENT_KID),
     act("Brad", hold=False, hand="Both", pose="lie_empty", face="sad")),
    (23, "leaned", XC["kid_over"](push=0.2), act("Kid", pose="hug_box2+lean_fwd", face="smug")),
    (23, "Brad.", act("Brad", face="cry")),
    # 24 "Grandma gave him one anyway. A lump of coal."
    (24, 0, XC["coal"](push=0.3), act("Grandma", place="XM_GrandmaBrad", pose="hand_out", face="happy", hold=False, look=0),
     act("Grandma", hold="Coal", off=[0, -0.3, -0.2, 0, 0, 0]), prop("Coal", show=True), act("Kid", place="XM_KidEnd")),
    (24, "A", XC["brad_lie"](push=0.3), act("Grandma", hold=False),
     prop("Coal", to=X(-11.4, 1.35, 1.35), rot=[0, 30, 0], dur=0.25, arc=0.4), act("Brad", pose="lie_empty", face="cry")),
]


def _xmas():
    import os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "src"))
    from snipload import stories as S
    st = S.get("christmas-ring")
    beats = []
    for line, word, *items in XMAS_WORDS:
        ws = S.spoken(st["lines"][line][1]).split()
        if isinstance(word, int):
            k = word                      # Wortnummer (bei Woertern, die in der Zeile mehrmals vorkommen)
        else:
            assert word in ws, (line, word, ws)
            k = ws.index(word)
        beats.append((line, k, *items))
    return {
        "roles": {"narrator": "Kid", "cousin": "Brad", "grandma": "Grandma", "mom": "Mom"},
        "say": {23: (14, None)},
        "actors": [
            {"name": "Kid", "template": "Me", "place": "XM_Kid", "face": "calm"},
            {"name": "Mom", "template": "MomXmas", "place": "XM_Mom", "face": "happy"},
            {"name": "Joe", "template": "Joe", "place": "XM_Joe", "face": "happy"},
            {"name": "Brad", "template": "Brad", "place": "XM_Brad", "face": "calm"},
            {"name": "Grandma", "template": "Grandma", "place": "XM_Grandma", "face": "happy"},
        ],
        "start": [light("christmas")],
        "beats": beats,
    }


XMAS = _xmas()


# --------------------------------------------------------------------------------------------- Klassenzimmer (glued-chair)
KO = (400.0, 0.0, 900.0)   # Ursprung des Klassenzimmers (wie in set_classroom.luau)
KD = -70.0                 # Nebenbuehnen (Papas Flur z=0, Naht z=40, zerrissene Hose z=80, Notenblatt z=120)


def K(x, y, z):
    return [round(KO[0] + x, 3), round(KO[1] + y, 3), round(KO[2] + z, 3)]


# Blickrichtung +Z: im Bild ist +X LINKS. Schueler schauen nach -Z. Gaenge (x = +-1.5..4.5) sind die Kamerakorridore.
# Regel (User): nichts vor der Figur, Figur meist ganz oder ab Knie, eine klare Bewegung pro Bild.
KCAMS = {
    "open": ((8.2, 4.9, -5.2), (0.0, 3.0, -0.35), 9.0),
    "squeeze": ((4.6, 3.0, -1.5), (-0.5, 2.45, 0.05), 4.1),
    "chase_glue": ((5.0, 3.6, 4.2), (0.1, 2.6, 5.5), 6.2),
    "pan_chase": ((4.4, 6.0, -3.2), (6.4, 3.2, 5.6), 7.6),
    "door_in": ((-6.2, 4.9, -9.0), (-12.0, 3.3, -7.2), 7.6),          # von innen: der Stuhl steckt mit den Beinen im Rahmen
    "teach_face_r": ((4.3, 6.0, 2.3), (-0.5, 4.7, -3.65), 7.2),
    "teach_near_r": ((4.6, 6.2, 1.7), (0.2, 4.5, -4.0), 7.4),
    "wide": ((5.0, 7.6, -12.2), (-0.5, 3.2, 2.0), 11.8),
    "side_l": ((8.8, 6.3, -5.4), (0.1, 2.7, 0.0), 7.8),            # ueber Kid1 hinweg: Held von vorn-links, der Stuhl ist zu sehen
    "side_r": ((-8.8, 6.3, -5.4), (-0.1, 2.7, 0.0), 7.8),
    "glue": ((4.8, 2.9, 1.0), (0.2, 1.95, 0.0), 5.0),
    "hero": ((1.6, 5.2, -10.2), (0.0, 3.3, 0.0), 6.8),
    "hero_face": ((1.0, 5.1, -10.0), (0.0, 3.95, 0.0), 5.0),
    "hero_r": ((-3.8, 5.2, -9.6), (0.0, 3.3, 0.0), 6.6),
    "two_l": ((4.9, 5.7, -8.8), (0.9, 3.5, 0.6), 7.4),             # Held rechts, Chase dahinter links
    "two_r": ((-4.9, 5.7, -8.8), (-0.9, 3.5, 0.6), 7.4),           # Held links, Chase dahinter rechts
    "chase_l": ((3.6, 5.7, -1.0), (0.0, 3.4, 5.6), 6.4),
    "chase_r": ((2.2, 6.3, -1.4), (0.0, 3.5, 5.6), 5.9),
    "chase_face": ((2.0, 5.7, -1.4), (0.0, 4.05, 5.6), 4.7),
    "chase_side": ((8.8, 6.3, 0.2), (0.1, 3.0, 5.6), 8.2),
    "chase_side_r": ((6.6, 6.6, -3.6), (0.4, 2.9, 5.4), 8.2),
    "chase_two": ((3.4, 6.3, -2.4), (1.6, 4.0, 6.4), 9.2),
    "teach_side": ((-3.7, 6.4, -3.0), (2.4, 4.6, 6.4), 7.0),
    "hall_chase": ((-13.9, 5.6, 1.7), (-16.3, 3.2, -9.2), 10.6),
    "hall_hero": ((-15.8, 3.8, 1.6), (-16.5, 3.0, -9.4), 7.6),
    "dad": ((KD + 1.0, 4.9, -12.0), (KD + 1.0, 3.7, 1.0), 9.6),
    "calendar": ((KD - 3.6, 5.8, -5.0), (KD - 3.0, 6.0, 2.9), 5.4),
    "dad_phone": ((KD - 0.6, 5.6, -8.8), (KD + 0.8, 3.9, 0.2), 7.2),
    "teach_rule": ((2.9, 6.3, 2.2), (4.6, 6.3, -9.8), 9.0),
    "teach_near": ((-4.7, 6.2, 1.7), (-0.2, 4.5, -4.0), 7.4),
    "teach_face": ((-4.7, 6.2, 1.7), (-0.2, 5.0, -4.0), 5.8),
    "watch": ((-1.3, 6.2, 2.1), (-1.57, 5.88, -1.62), 2.9),
    "paper": ((KD, 9.6, 117.0), (KD, 3.15, 119.9), 4.6),
    "class": ((-4.6, 8.8, -12.2), (0.5, 2.9, 5.0), 14.6),
    "class_r": ((4.6, 8.8, -12.2), (-0.5, 2.9, 5.0), 14.6),
    "seam": ((KD + 0.6, 6.2, 33.5), (KD, 6.0, 40.0), 3.4),
    "torn": ((KD + 3.2, 5.2, 73.0), (KD, 1.75, 80.0), 5.2),
    "cap": ((3.0, 4.4, 0.7), (0.85, 2.55, 3.75), 2.0),
    "hero_turn": ((-2.4, 4.5, 9.4), (0.12, 4.45, 0.7), 6.3),
    "aisle": ((-2.8, 5.0, -6.2), (-3.4, 2.8, 5.6), 9.8),
    "cross": ((4.6, 4.4, -12.7), (4.4, 2.9, -5.2), 10.2),
    "door": ((-20.0, 4.6, -10.2), (-12.9, 3.6, -7.7), 9.8),
    "door2": ((-20.1, 3.2, -8.6), (-12.9, 3.0, -7.8), 8.6),
    "clip": ((3.0, 6.0, 1.8), (4.6, 4.7, -9.8), 7.2),
    "kneel": ((0.9, 5.8, -10.8), (-1.9, 2.5, 0.2), 8.4),
    "zoe": ((-2.9, 5.3, -11.4), (-2.45, 4.0, -1.2), 7.8),
    "stand": ((0.9, 5.0, -12.6), (0.4, 3.0, -5.8), 7.6),
    "board": ((-0.1, 7.0, 3.4), (-0.1, 4.7, -10.6), 11.4),
    "pat": ((-9.8, 5.8, -12.7), (-10.5, 3.3, -6.3), 8.8),
    "pat_talk": ((-7.6, 5.4, -12.8), (-10.0, 3.5, -5.8), 8.2),
    "jump_up": ((6.6, 7.0, -4.6), (-0.9, 3.0, 5.2), 10.0),
    "two_teach": ((7.4, 5.9, -5.0), (0.0, 3.7, -2.0), 11.2),
    "home": ((KD - 7.0, 5.6, -14.5), (KD - 7.0, 4.7, -0.2), 14.6),
}


def _kcamfn(key):
    pos, look, H = KCAMS[key]

    def f(pos2=None, look2=None, **k):
        import math
        d = math.dist(pos, look)
        fov = max(12.0, min(88.0, math.degrees(2 * math.atan(H / (2 * d)))))
        c = cam("pos", pos=K(*pos), look=K(*look), fov=round(fov, 1), **k)
        if pos2:
            c["cam"]["pos2"] = K(*pos2)
        if look2:
            c["cam"]["look2"] = K(*look2)
        c["cam"]["key"] = key
        if key not in STEADY and not pos2:
            _side[0] = -_side[0]
            c["cam"]["drift"] = 0.26 * _side[0]          # langsamer Bogen um das Motiv, abwechselnd links und rechts
            c["cam"]["focusd"] = round(d, 2)
        return c
    return f


STEADY = ("paper", "calendar", "seam", "cap", "watch", "door")      # Einschuebe und der Aufprall stehen still
_side = [1]
KC = {k: _kcamfn(k) for k in KCAMS}
ON_HERO = dict(hold="ChairHero", hand="LowerTorso", off=[0, -1.855, 0.05, 0, 0, 0])     # Stuhl klebt am Becken (gemessen)
ON_CHASE = dict(hold="ChairChase", hand="LowerTorso", off=[0, -1.829, 0.05, 0, 0, 0])
OFF_HERO = dict(hold=False, hand="LowerTorso")
KIDS = ("K1", "K2", "K3", "K4", "K5", "K6", "Zoe")
TO_HERO = {"K1": 58, "K2": -44, "K3": 44, "K4": -28, "K5": 0, "K6": 28, "Zoe": -58}      # Blick zum Helden (0,0)
TO_CHASE = {"K1": 80, "K2": -72, "K3": 72, "K4": -44, "K5": 0, "K6": 44, "Zoe": -80}
# Schleifen {Gelenk, x, y, z, Hz, Phase}
LAUGH = [["Waist", 3, 0, 1, 3.0, 0], ["Neck", 8, 0, 0, 3.0, 0.2], ["bob", 0.07, 0, 0, 3.0, 0]]
LAUGH_B = [["Waist", 3, 0, 3, 2.6, 0.4], ["Neck", 8, 0, 4, 2.6, 0.1], ["bob", 0.07, 0, 0, 2.6, 0.3]]
SHAKE = [["Waist", 1.6, 0, 0, 7.5, 0], ["Neck", 2.0, 0, 0, 7.5, 0.3], ["bob", 0.05, 0, 0, 7.5, 0]]
TREMBLE = [["Root", 1.6, 0, 1.0, 6.5, 0], ["RightShoulder", 2, 0, 0, 6.5, 0.2], ["LeftShoulder", 2, 0, 0, 6.5, 0.4]]
PULL = [["Root", -9, 0, 0, 2.2, 0], ["RightKnee", 9, 0, 0, 2.2, 0], ["LeftKnee", 9, 0, 0, 2.2, 0], ["Neck", 5, 0, 0, 2.2, 0.2]]
BREATHE = [["Waist", 3, 0, 0, 1.7, 0], ["bob", 0.05, 0, 0, 1.7, 0], ["Neck", 2, 0, 0, 1.7, 0.3]]
KICK = [["RightHip", 30, 0, 0, 2.6, 0], ["LeftHip", 30, 0, 0, 2.6, 0.5], ["RightKnee", 26, 0, 0, 2.6, 0.2], ["LeftKnee", 26, 0, 0, 2.6, 0.7],
        ["RightShoulder", 26, 0, 10, 2.2, 0.3], ["LeftShoulder", 26, 0, -10, 2.2, 0.8], ["Neck", 6, 10, 0, 1.3, 0]]


def klass(face="laugh", looks=None, laugh=True, names=KIDS):
    """die Mitschueler: abwechselnd zwei Lach-Schleifen, damit nicht alle gleich wippen"""
    out = []
    for i, n in enumerate(names):
        k = dict(face=face, look=(looks or {}).get(n, 0))
        if laugh:
            L = LAUGH if i % 2 == 0 else LAUGH_B
            k["loop"] = [[*q[:5], round(q[5] + i * 0.17, 2)] for q in L]
            k["pose"] = ("sit_laugh", "sit_slap", "sit_laugh2")[i % 3]
        else:
            k["loop"] = False
            k["pose"] = "sit_desk"
        out.append(act(n, **k))
    return out


def KR(x, y, z, **kw):
    """Greifpunkt im Klassenzimmer"""
    kw["to"] = K(x, y, z)
    return kw


WATCH_LOOK = dict(hold="Watch30", up=True, off=[0, 1.2, -0.12, -24, 180, 0])        # er schaut selbst aufs Zifferblatt; steht auf der Faust
WATCH_OUT = dict(hold="Watch30", up=True, off=[0, 1.24, -0.14, 0, 0, 0])            # Zifferblatt nach vorn
WATCH_29, WATCH_20, WATCH_19, WATCH_10, WATCH_9, WATCH_3, WATCH_2 = (dict(WATCH_OUT, hold="Watch%d" % h) for h in (29, 20, 19, 10, 9, 3, 2))
TUBE_UP = dict(hold="Tube", up=True, off=[0, 1.0, -0.12, 0, 0, 0])
TUBE_DOWN = dict(hold="Tube", up=True, off=[0, -0.72, 0, 0, -90, 180])        # Spitze nach unten, Etikett zur Kamera
SEAT_Y = 1.21       # Sitzhoehe der Stuehle (set_classroom SEAT)

def tick(line, word, dt, a, b, watch):
    """die Uhr springt von Requisite a auf b. b wird 0,12 s vorher genau hinter a gehalten - Roblox zeichnet die Schrift erst ein
    Bild nach dem Einblenden, sonst blitzt ein leeres Zifferblatt auf"""
    behind = dict(watch, off=[watch["off"][0], watch["off"][1], watch["off"][2] + 0.07, *watch["off"][3:]])
    return [(line, (word, round(dt - 0.12, 2)), prop(b, show=True), act("Grimes", **behind)),
            (line, (word, dt), prop(a, show=False), act("Grimes", **watch))]


CLASS_WORDS = [
    # 0 "I was about to give my presentation when I tried to stand up and couldn't, because somebody had superglued me to my chair."
    # Einstieg mitten im Problem: im ersten Bild huepft er schon mit dem Stuhl am Hintern; WER es war, bleibt noch offen (nur Hand und Tube)
    (0, 0, KC["open"](push=0.5), act("K1", place="CL_Off"), act("Kid", pose="sit_push", face="shocked", loop=False, **ON_HERO), act("Chase", pose="sit_desk", face="smug"),
     *klass("calm", looks=TO_HERO, laugh=False)),
    (0, (0, 0.03), act("Kid", walk="CL_Hero", dur=0.42, arc=0.75, back=True)),
    (0, "give", act("Kid", face="confused", look=28)),
    (0, ("presentation", -0.05), act("Kid", walk="CL_Hero", dur=0.5, arc=1.15, back=True, face="panic", look=0)),
    (0, "tried", KC["glue"](push=0.3), act("Kid", pose="sit_push", blend=0.3, loop=PULL, face="shocked", look=0)),
    (0, "couldn't,", KC["hero"](push=0.25), act("K1", place="CL_Kid1"), act("Kid", pose="sit_desk", blend=0.2, loop=False, face="shocked", look=30)),
    (0, "because", KC["squeeze"](push=0.35), act("Kid", place="CL_Off", look=0, **OFF_HERO), act("K2", place="CL_Off"), act("Zoe", place="CL_Off"),
     act("Chase", place="CL_Sneak", pose="side_down", face="smug", look=0, reach={"Right": KR(-0.15, SEAT_Y + 1.98, -0.1)}, **TUBE_DOWN), prop("Tube", show=True)),
    (0, ("somebody", 0.12), prop("Squirt", show=True)),
    (0, "me", KC["hero_face"](push=0.45), prop("Squirt", show=False), prop("Tube", show=False), act("K2", place="CL_Kid2"), act("Zoe", place="CL_Zoe"),
     act("Chase", place="CL_Chase", pose="sit_desk", hold=False, reach={"Right": False}), act("Kid", place="CL_Hero", face="panic", look=0, pose="sit_pull", loop=PULL, **ON_HERO)),
    # 1 "Behind me, Chase was biting his sleeve so he wouldn't laugh, and I knew exactly who did it."
    (1, 0, KC["chase_l"](push=0.25), act("Kid", pose="sit_desk", loop=False), act("Chase", pose="sit_bite", face="laugh", loop=SHAKE, reach={"Right": KR(0.3, 3.45, 4.62, dur=0.12)})),
    (1, "and", KC["two_l"](push=0.2), act("Kid", pose="sit_desk", face="suspicious", look=0)),
    (1, "knew", act("Kid", look=-50, pose="sit_lean")),
    # 2 Chase: "What's wrong, Fancy Pants? Scared?"
    (2, 0, KC["chase_r"](push=0.25), act("Chase", pose="sit_lean", face="smug", loop=False, reach={"Right": False}), act("Kid", look=0, pose="sit_desk")),
    (2, "Fancy", act("Chase", pose="sit_point", blend=0.25)),
    (2, "Scared?", act("Chase", pose="sit_palms", blend=0.25, look=12, face="laugh", loop=[["RightShoulder", 0, 0, 7, 3.2, 0], ["LeftShoulder", 0, 0, -7, 3.2, 0], ["Neck", 0, 0, 6, 1.6, 0]])),
    # 3 "He'd been calling me that all day, because I was wearing my dad's only suit. ..."
    (3, 0, KC["hall_chase"](push=0.3), act("Kid", place="CL_HallHero0", walk="CL_HallHero1", dur=1.9, keep=True, pose="side_down", face="sad", look=0, **OFF_HERO),
     act("Chase", place="CL_HallChase1", pose="point_left", face="laugh", look=0, loop=LAUGH)),
    (3, "because", KC["hall_hero"](look2=(-16.5, 3.9, -9.4), pos2=(-15.8, 4.6, -0.4), dur=1.8), act("Chase", place="CL_Off", loop=False),
     act("Kid", place="CL_HallHero", pose="side_down", face="sad")),
    (3, "dad's", act("Kid", pose="arms_show", blend=0.5, loop=[["Neck", -8, 0, 0, 0.6, 0]])),
    (3, "And", KC["hero_face"](push=0.35), act("Kid", place="CL_Hero", pose="sit_desk", face="nervous", loop=False, **ON_HERO),
     act("Chase", place="CL_Chase", pose="sit_desk", face="smug", loop=False)),
    (3, "dropped,", act("Kid", face="scared", look=14)),
    (3, "because", KC["hero"](push=0.2), act("Kid", pose="sit_hands", face="sad", look=0)),
    (3, "ripped,", act("Kid", pose="sit_self", blend=0.3, face="scared")),
    (3, "Dad", KC["dad"](push=0.3), act("Dad", place="CL_Dad", pose="side_down", face="sad", look=0)),
    (3, "nothing", act("Dad", look=-42, pose="arms_show", blend=0.4)),
    (3, "his", KC["calendar"](push=0.5), act("Dad", place="CL_Off")),
    (3, "and", KC["dad_phone"](push=0.25), act("Dad", place="CL_Dad", look=0, pose="phone", face="sad", hold="Phone", up=True, off=[0, 0.5, -0.62, 14, 0, 0]), prop("Phone", show=True)),
    (3, "whole", act("Dad", face="calm", loop=[["Neck", -6, 0, 0, 0.5, 0]])),
    # 4 Mr. Grimes: "We're waiting. In my class, everybody stands."
    (4, 0, KC["teach_rule"](push=0.3), act("Dad", place="CL_Off"), prop("Phone", show=False), act("Grimes", place="CL_TeachBoard", pose="folded", face="strict", look=0)),
    (4, "In", act("Grimes", pose="rule_point", blend=0.35)),
    (4, "stands.", act("Grimes", pose="g_up2", blend=0.25)),
    # 5 "I told Mr. Grimes I was glued to my chair, but he didn't even look up from his stopwatch."
    (5, 0, KC["two_teach"](push=0.25), act("K1", place="CL_Off"), prop("Watch30", show=True), act("Grimes", place="CL_TeachHero", pose="watch", face="strict", look=0, **WATCH_LOOK),
     act("Kid", pose="sit_open", face="nervous", look=0, loop=[["RightElbow", 8, 0, 0, 2.4, 0], ["LeftElbow", 8, 0, 0, 2.4, 0.5]]), *klass("calm", laugh=False)),
    (5, "glued", act("Kid", pose="sit_down_point", blend=0.25, loop=[["RightShoulder", 9, 0, 0, 2.4, 0]])),
    (5, "but", KC["teach_near"](push=0.25), act("K1", place="CL_Kid1"), act("Grimes", pose="watch", loop=[["Neck", 0, 5, 0, 1.2, 0]])),
    # 6 Mr. Grimes: "And I'm glued to my schedule. Thirty seconds, or you get a zero."
    (6, 0, KC["teach_face_r"](push=0.3), act("K1", place="CL_Off"), act("Kid", loop=False), act("Grimes", pose="watch_tap", face="strict", look=0, loop=[["LeftElbow", 10, 0, 0, 2.6, 0]])),
    (6, "Thirty", KC["watch"](push=0.15), act("K1", place="CL_Kid1"), act("Grimes", pose="watch_out", blend=0.22, loop=False, **WATCH_OUT)),
    *tick(6, "Thirty", 0.45, "Watch30", "Watch29", WATCH_29),
    (6, "or", KC["paper"](push=0.35), prop("Zero", show=False)),
    (6, "zero.", prop("Zero", show=True), KC["paper"](push=0.2, shake=0.25)),
    # 7 "The whole class burst out laughing, so I pushed myself up, just a little, and heard the first stitch pop."
    (7, 0, KC["class"](push=0.4), prop("Watch29", show=False), act("Grimes", place="CL_Off", hold=False), *klass(looks=TO_HERO),
     act("Chase", pose="sit_laugh2", face="laugh", loop=LAUGH_B), act("Kid", pose="sit_desk", face="sad", loop=False)),
    (7, "so", KC["side_l"](push=0.3), act("K1", place="CL_Off"), act("Kid", pose="sit_push", blend=1.0, face="determined")),
    (7, "just", act("Kid", loop=TREMBLE, face="nervous")),
    (7, "and", KC["seam"](push=0.12), act("K1", place="CL_Kid1"), prop("SeamL", to=K(KD + 2.07, 6, 40), dur=0.8), prop("SeamR", to=K(KD - 2.07, 6, 40), dur=0.8)),
    (7, "pop.", prop("Stitch3", to=K(KD + 0.5, 4.6, 38.2), rot=[30, 40, 160], dur=0.6, arc=0.8),
     prop("SeamL", to=K(KD + 2.2, 6, 40), dur=0.12), prop("SeamR", to=K(KD - 2.2, 6, 40), dur=0.12)),
    (7, ("pop.", 0.55), KC["hero_face"](push=0.1), act("Kid", face="shocked", loop=False, pose="sit_desk")),
    # 8 Chase: "Come on, Fancy Pants. Everybody stands!"
    (8, 0, KC["chase_l"](push=0.2), act("Chase", pose="sit_up_arms", face="laugh", loop=[["RightShoulder", 0, 0, 20, 1.9, 0], ["LeftShoulder", 0, 0, -20, 1.9, 0]])),
    (8, "Everybody", KC["class_r"](push=0.35)),
    # 9 "My heart was pounding, because if I stayed down, I'd fail the class, but if I stood up, half of Dad's suit would stay on that chair."
    (9, 0, KC["watch"](push=0.15), prop("Watch20", show=True), act("Grimes", place="CL_TeachHero", pose="watch_out", face="strict", look=0, loop=False, **WATCH_20),
     act("Kid", pose="sit_desk", face="panic", loop=BREATHE, look=0), *klass("calm", laugh=False), act("Chase", pose="sit_desk", face="smug", loop=False)),
    *tick(9, 0, 0.3, "Watch20", "Watch19", WATCH_19),
    (9, ("was", 0.1), KC["hero_face"](push=0.8), prop("Watch19", show=False), act("Grimes", place="CL_Off", hold=False)),
    (9, "because", KC["hero_r"](push=0.2), act("Kid", pose="sit_down_point", face="sad", loop=False)),
    (9, "I'd", KC["paper"](push=0.4)),
    (9, "but", KC["side_r"](push=0.25), act("Zoe", place="CL_Off"), act("Kid", pose="sit_push", blend=0.5, face="nervous", loop=TREMBLE)),
    (9, "half", KC["torn"](push=0.5), act("Zoe", place="CL_Zoe")),
    # 10 "So I pointed at Chase and said he did it, but he just held up his empty hands and put on his angel face."
    (10, 0, KC["two_r"](push=0.25), act("Kid", pose="sit_desk", face="angry", loop=False), act("Chase", face="smug")),
    (10, "pointed", act("Kid", pose="sit_point_back", blend=0.25, look=36, reach={"Left": KR(-2.3, 3.15, 1.7, dur=0.25)}), act("Chase", face="shocked")),
    (10, "but", KC["chase_l"](push=0.2), act("Kid", reach={"Left": False}, pose="sit_desk", look=0), act("Chase", pose="sit_palms", face="sheepish", loop=[["RightShoulder", 0, 0, 5, 1.4, 0], ["LeftShoulder", 0, 0, -5, 1.4, 0], ["Neck", 0, 9, 0, 1.4, 0]])),
    (10, "and", KC["chase_face"](push=0.2), prop("Halo", show=True), act("Chase", pose="sit_desk", face="proud", loop=[["Neck", 0, 0, 8, 0.8, 0]]),
     act("Chase", hold="Halo", hand="Head", off=[0, 1.2, 0, -24, 0, 0])),
    # 11 Chase: "Me? I was just reading, sir."
    (11, 0, KC["chase_r"](push=0.25), prop("Halo", show=False), act("Chase", hold=False, hand="Head"), act("Chase", pose="sit_self", face="sheepish", loop=False)),
    (11, "just", prop("Book", show=True), act("Chase", pose="sit_book", blend=0.2, hold="Book", hand="Both", off=[0, 0.2, -0.35, -20, -8, 0], reach={"Right": KR(0.8, 3.5, 4.1, dur=0.2), "Left": KR(-0.8, 3.5, 4.1, dur=0.2)}), act("Kid", pose="sit_desk", look=0)),
    (11, "sir.", act("Chase", face="fakesmile", loop=[["Neck", 5, 0, 0, 2.2, 0]])),
    # 12 Mr. Grimes: "No proof, no excuses. Ten seconds."
    (12, 0, KC["teach_near_r"](push=0.25), act("K1", place="CL_Off"), prop("Book", show=False), act("Chase", hold=False, hand="Both", pose="sit_desk", loop=False, reach={"Right": False, "Left": False}),
     act("Grimes", place="CL_TeachHero", pose="g_wag", face="strict", look=0, loop=[["RightElbow", 0, 0, 16, 2.6, 0], ["Neck", 0, 9, 0, 1.3, 0]])),
    (12, "no", act("Grimes", pose="g_cut", blend=0.22, loop=False)),
    (12, "Ten", KC["watch"](push=0.15), act("K1", place="CL_Kid1"), prop("Watch10", show=True), act("Grimes", pose="watch_out", blend=0.22, **WATCH_10)),
    *tick(12, "Ten", 0.5, "Watch10", "Watch9", WATCH_9),
    # 13 "That's when it hit me. I couldn't prove it, but Chase didn't know that."
    (13, 0, KC["hero_face"](push=0.3), prop("Watch9", show=False), act("Grimes", place="CL_Off", hold=False), act("Kid", pose="sit_desk", face="sad", look=0, loop=False)),
    (13, "hit", act("Kid", face="excited", look=8)),
    (13, "I", KC["hero"](push=0.2), act("Kid", face="calm", look=0, pose="sit_open", blend=0.3, loop=[["Neck", 0, 11, 0, 1.3, 0]])),
    (13, "but", KC["chase_l"](push=0.2), act("Chase", pose="sit_back", face="proud", loop=[["Waist", 2.5, 0, 0, 0.9, 0], ["Neck", 0, 7, 0, 0.7, 0]])),
    (13, "know", KC["hero_face"](push=0.2), act("Kid", face="sly", pose="sit_desk", loop=False, look=-22)),
    # 14 Held: "That's fine, sir. This glue turns your fingers bright green after five minutes anyway."
    (14, 0, KC["hero_r"](push=0.2), act("Kid", pose="sit_back", blend=0.4, face="calm", look=0)),
    (14, "sir.", act("Kid", pose="sit_open", blend=0.3)),
    (14, "This", KC["hero"](push=0.25), act("Kid", pose="sit_fingers", blend=0.3, face="sly", loop=[["RightWrist", 0, 0, 22, 1.8, 0], ["RightElbow", 7, 0, 0, 1.8, 0.2]])),
    (14, "bright", KC["chase_face"](push=0.45), act("Chase", pose="sit_desk", face="shocked", loop=False)),
    (14, "five", KC["watch"](push=0.2), prop("Watch3", show=True), act("Grimes", place="CL_TeachHero", pose="watch_out", face="strict", look=0, loop=False, **WATCH_3)),
    *tick(14, "five", 0.5, "Watch3", "Watch2", WATCH_2),
    # 15 "It doesn't. I made that up. But the whole class looked at me, and only one kid looked at his hands."
    (15, 0, KC["hero_face"](push=0.45), prop("Watch2", show=False), act("Grimes", place="CL_Off", hold=False), act("Kid", pose="sit_desk", face="calm", loop=False)),
    (15, "doesn't.", act("Kid", face="wink", look=10)),
    (15, "made", act("Kid", face="smug", look=-6)),
    (15, "But", KC["class"](push=0.35), *klass("confused", looks=TO_HERO, laugh=False), act("Kid", pose="sit_back", face="calm", look=0),
     act("Chase", pose="sit_desk", face="nervous", look=0)),
    # die Kamera sucht die Reihe ab und findet den einen, der auf seine Haende schaut
    (15, "and", KC["pan_chase"](pos2=(3.2, 5.7, -1.2), look2=(0.0, 3.4, 5.6), dur=0.85, push=0.0)),
    (15, "looked", act("Chase", pose="sit_hands", blend=0.3, face="scared",
     loop=[["RightElbow", 10, 0, 0, 1.3, 0], ["LeftElbow", 10, 0, 0, 1.3, 0.5], ["Neck", 0, 14, 0, 1.3, 0.25]])),
    # 16 Mr. Grimes: "Chase? What are you looking at?"
    (16, 0, KC["teach_near"](push=0.35), act("Grimes", place="CL_TeachHero", pose="side_down", face="suspicious", look=0)),
    (16, "What", act("Grimes", pose="g_point", blend=0.25)),
    # 17 "Chase went pale. He jumped up, stuffed the glue into his back pocket, and dropped back into his seat like nothing happened. ..."
    (17, 0, KC["chase_face"](push=0.3), act("Chase", pose="sit_desk", face="scared", pale=0.45, loop=False)),
    (17, "pale.", act("Chase", look=38)),
    (17, "He", KC["chase_side"](push=0.2), prop("Cap", show=True), act("K3", place="CL_Off"), prop("Tube", show=True), act("Chase", look=0, walk="CL_ChaseUp", dur=0.3, arc=0.35, pose="hold_front", blend=0.2, face="panic", **TUBE_UP),
     act("Grimes", place="CL_Off"), *klass("confused", looks=TO_CHASE, laugh=False)),
    (17, "stuffed", act("Chase", pose="pocket", blend=0.4, look=-30)),
    (17, ("stuffed", 0.28), prop("Tube", show=False), act("Chase", hold=False)),
    (17, "pocket,", act("Chase", look=30)),
    (17, "dropped", act("Chase", walk="CL_Chase", dur=0.3, arc=0.3, pose="sit_desk", blend=0.25, look=0)),
    (17, "seat", act("Chase", face="whisper", **ON_CHASE), prop("GlueChase", show=True)),
    (17, "like", KC["chase_glue"](push=0.25), act("Chase", face="whisper", pose="sit_desk", look=-38, pale=0.15, loop=[["Neck", 0, 0, 7, 1.6, 0], ["Waist", 0, 0, 3, 1.6, 0.2]])),
    (17, "But", KC["cap"](push=0.35), act("K3", place="CL_Kid3")),
    # 18 Mr. Grimes: "Stand up, Chase."
    (18, 0, KC["chase_two"](push=0.25), act("Grimes", place="CL_TeachChase", pose="g_up", face="strict", look=24),
     act("Chase", pose="sit_desk", face="nervous", look=-34, loop=False)),
    (18, "up,", act("Grimes", pose="g_up2", blend=0.22)),
    (18, "Chase.", act("Grimes", pose="folded", blend=0.3), act("Chase", face="scared")),
    # 19 Chase: "I... I can't."
    (19, 0, KC["chase_side_r"](push=0.25), act("K1", place="CL_Off"), act("Chase", pose="sit_pull", blend=0.25, face="panic", look=0, loop=PULL, pale=0.3)),
    (19, "can't.", act("Chase", pose="sit_push", blend=0.3, loop=TREMBLE)),
    # 20 Held: "But Chase, in this class, everybody stands."
    (20, 0, KC["hero_turn"](push=0.35), act("Chase", place="CL_Off"), act("Grimes", place="CL_Off"), act("Kid", place="CL_HeroTurn", pose="sit_back", face="smug", look=-14)),
    (20, "in", act("Kid", pose="sit_down_point", blend=0.3)),
    (20, "everybody", act("Kid", pose="sit_palms", blend=0.3, look=0)),
    # 21 "So he jumped up and ran for the door, but the chair came with him. It hung off his butt like a turtle shell, and all four legs got jammed in the door frame."
    (21, 0, KC["jump_up"](push=0.1), act("Chase", place="CL_Chase", pose="sit_push", face="panic", loop=False), act("Grimes", place="CL_TeachChase", pose="folded"), act("Kid", place="CL_Off", look=0, **OFF_HERO)),
    (21, "jumped", act("Chase", walk="CL_Run0", dur=0.55, arc=1.5, back=True, pose="turtle", blend=0.5)),
    (21, "ran", act("K1", place="CL_Kid1"), KC["aisle"](pos2=(-2.8, 5.0, -12.7), look2=(-3.4, 2.8, -4.6), dur=2.15, lin=True),
     act("Chase", place="CL_Run0", walk="CL_Run1", dur=2.15, run=True, keep=True, pose="turtle", face="panic"),
     act("Grimes", place="CL_TeachChase", pose="folded", face="shocked", look=0), *klass(looks=TO_HERO)),
    (21, "It", act("Kid", place="CL_Hero", pose="sit_laugh", look=0, loop=LAUGH, **ON_HERO), KC["cross"](pos2=(-8.2, 4.4, -12.7), look2=(-8.4, 2.9, -5.2), dur=1.85, lin=True),
     act("Chase", place="CL_RunA", walk="CL_RunB", dur=1.85, run=True, keep=True)),
    (21, "and", KC["door"](push=0.1), act("Chase", place="CL_RunB", walk="CL_Jam0", dur=0.25, run=True, keep=True)),
    (21, "four", act("Chase", walk="CL_Jam1", dur=0.32, arc=0.5, back=True, pose="dive", blend=0.2, face="shocked")),
    (21, ("four", 0.33), act("Chase", walk="CL_Jam", dur=0.24, back=True, pose="hang", blend=0.22)),
    (21, "jammed", KC["door"](push=0.15, shake=1.1), act("Chase", face="dizzy", loop=[["RightHip", 8, 0, 0, 3, 0], ["LeftHip", 8, 0, 0, 3, 0.5]])),
    # 22 "He hung there kicking like a beetle, and the whole class was crying with laughter, and even Mr. Grimes had to hide behind his clipboard."
    (22, 0, KC["door_in"](push=0.3), act("Chase", face="panic", loop=KICK)),
    (22, "and", KC["class_r"](push=0.4), *klass(looks={}), act("Kid", pose="sit_laugh2", face="laugh", loop=LAUGH_B),
     act("Grimes", place="CL_Off")),
    (22, 15, KC["clip"](push=0.25), prop("Clipboard", show=True), act("Grimes", place="CL_TeachBoard", pose="folded", face="laugh", look=0, loop=SHAKE)),
    (22, "hide", act("Grimes", pose="clip_face", blend=0.3, hold="Clipboard", hand="Both", off=[0, 0.12, -0.66, -8, 0, 0])),
    # 23 "Then Zoe got me loose with her nail polish remover, without one scratch on the suit, and I gave my whole presentation standing up."
    (23, 0, KC["kneel"](push=0.25), prop("Clipboard", show=False), act("Grimes", place="CL_Off", hold=False, hand="Both"),
     act("Zoe", place="CL_ZoeKneel", pose="kneel", face="happy", look=34, loop=[["Waist", 4, 0, 0, 2.2, 0]], reach={"Right": KR(-1.45, 1.55, 0.35, jit=0.14, hz=2.4)}),
     act("Kid", pose="sit_desk", face="happy", look=34, loop=False)),
    (23, "nail", KC["zoe"](push=0.25), prop("Bottle", show=True), act("Kid", place="CL_Off", look=0, **OFF_HERO), act("Zoe", reach={"Right": False}, place="CL_ZoeShow", pose="show_side", face="happy", loop=[["Neck", 0, 0, 5, 1.1, 0], ["RightElbow", 0, 0, 7, 1.4, 0]], look=0,
     hold="Bottle", up=True, off=[0.0, 0.95, -0.15, 0, 0, 0])),
    (23, "without", KC["stand"](push=0.2), act("Zoe", place="CL_Zoe", pose="sit_desk", hold=False, loop=False), prop("Bottle", show=False),
     act("Kid", place="CL_HeroStand", walk="CL_HeroStand2", dur=1.0, blend=0.01, pose="arms_show", face="happy", look=0, **OFF_HERO)),
    (23, "and", KC["board"](push=0.4), prop("Show", show=True), act("Kid", place="CL_HeroBoard", pose="present_r", face="happy", blend=0.3,
     loop=[["LeftElbow", 14, 0, 0, 1.5, 0], ["RightShoulder", 0, 0, 5, 1.1, 0]])),
    (23, "standing", act("Kid", pose="g_open", blend=0.3)),
    # 24 "On my way out I had to squeeze past Chase, so I patted him on the chair."
    (24, 0, KC["pat"](push=0.25), prop("Show", show=False), act("Kid", place="CL_Pat0", walk="CL_Pat", dur=1.7, pose="side_down", face="smug", loop=False),
     act("Chase", face="cry", loop=[["RightHip", 7, 0, 0, 1.4, 0], ["LeftHip", 7, 0, 0, 1.4, 0.5]])),
    (24, "so", act("Kid", pose="pat", blend=0.3, look=-24, reach={"Right": KR(-10.95, 4.45, -7.25, dur=0.3)})),
    (24, "patted", act("Kid", reach={"Right": KR(-10.95, 4.3, -7.25, dur=0.05, jit=0.32, hz=3.0)})),
    # 25 Held: "Nice pants, Fancy Pants."
    (25, 0, KC["pat_talk"](push=0.25), act("Kid", reach={"Right": False}, place="CL_PatTalk", pose="point_side", blend=0.35, face="smug", look=0, loop=False)),
    (25, "Fancy", act("Kid", pose="g_open", blend=0.3, look=16)),
    # 26 "And Dad? He wore that suit the next day, and he got the job."   (nur Papa im Anzug: es gibt nur einen)
    (26, 0, KC["home"](push=0.35), prop("Calendar", show=False), act("DadS", place="CL_DadDoor", pose="side_down", face="happy", look=0), act("Son", place="CL_DadKid", pose="side_down", face="happy", look=-24)),
    (26, "He", act("DadS", pose="suit_show", blend=0.4, loop=[["Neck", -10, 0, 0, 0.6, 0]])),
    (26, "suit", act("Son", look=-40)),
    (26, "got", act("DadS", walk="CL_DadDoor", dur=0.5, arc=0.9, pose="hold_letter", blend=0.2, face="excited", loop=False, hold="Hired", hand="Both", off=[0, 0.05, -0.62, 0, 0, 0]),
     prop("Hired", show=True), act("Son", pose="cheer", blend=0.25, face="excited", loop=[["bob", 0.35, 0, 0, 2.2, 0]])),
]


def _words_to_beats(sid, table):
    """(Zeile, Wort | Wortnummer | (Wort, Sekunden spaeter), ...) -> Beats mit Wortnummer; Woerter, die mehrmals vorkommen,
    nehmen das erste Vorkommen nach dem vorigen Beat derselben Zeile"""
    import os, sys
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "src"))
    from snipload import stories as S
    st = S.get(sid)
    out, last = [], {}
    for line, word, *items in table:
        ws = S.spoken(st["lines"][line][1]).split()
        dt = 0.0
        if isinstance(word, tuple):
            word, dt = word
        if isinstance(word, int):
            k = word
        else:
            assert word in ws, (line, word, ws)
            a = last.get(line, -1)
            k = ws.index(word, a + 1 if not dt else a) if word in ws[max(0, a + (0 if dt else 1)):] else ws.index(word)
        last[line] = k
        if any("cam" in it for it in items):
            items = [dict(it, blend=0.01) if it.get("pose") and "blend" not in it and "walk" not in it else it for it in items]
        out.append((line, (k, dt) if dt else k, *items))
    return out


GLUED = {
    "roles": {"narrator": "Kid", "bully": "Chase", "teacher": "Grimes"},
    "say": {14: (0, None), 15: (0, 5), 20: (0, None), 25: (0, None)},
    "clean": True,
    "actors": [
        {"name": "Kid", "template": "Me", "place": "CL_Hero", "face": "calm"},
        {"name": "Chase", "template": "Chase", "place": "CL_Chase", "face": "smug"},
        {"name": "Grimes", "template": "Grimes", "place": "CL_Off", "face": "strict"},
        {"name": "Zoe", "template": "Zoe", "place": "CL_Zoe", "face": "calm"},
        *[{"name": "K%d" % i, "template": "Kid" + "ABCDEF"[i - 1], "place": "CL_Kid%d" % i, "face": "calm"} for i in range(1, 7)],
        {"name": "Dad", "template": "DadHome", "place": "CL_Dad", "face": "sad"},
        {"name": "DadS", "template": "DadSuit", "place": "CL_Off", "face": "happy"},
        {"name": "Son", "template": "MeCasual", "place": "CL_Off", "face": "happy"},      # der Held am naechsten Tag, ohne den Anzug
    ],
    "start": [light("class")],
    "beats": _words_to_beats("glued-chair", CLASS_WORDS),
}


SHEETS = {"report-card-freezer": REPORT_CARD, "cookie-trap": COOKIE, "no-pain-neighbor": PAIN, "shock-tower": SHOCK, "christmas-ring": XMAS, "glued-chair": GLUED}


def _by_line(words):
    out = {}
    for w in words:
        out.setdefault(w.get("line"), []).append(w)
    return out


def word_time(lines, line, word, text_words):
    """Zeit eines Wortes; passt die Woerterzahl nicht (ElevenLabs trennt anders), wird anteilig gesucht."""
    ws = lines.get(line) or []
    if not ws:
        return None
    n_text = max(1, text_words)
    if len(ws) == n_text:
        k = min(word, len(ws) - 1)
    else:
        k = min(len(ws) - 1, int(round(word * len(ws) / n_text)))
    return ws[k]["t0"]


def build(story, words, sheet, total=None):
    from snipload import stories as S   # noqa
    lines = _by_line(words)
    total = total or (max((w["t1"] for w in words), default=0.0) + 0.6)
    cues = []
    for c in sheet.get("start", []):
        cues.append(dict(c, t=0.0))
    for line, word, *items in sheet["beats"]:
        n = len(S.spoken(story["lines"][line][1]).split())
        word, dt = word if isinstance(word, tuple) else (word, 0.0)
        t = word_time(lines, line, word, n)
        if t is None:
            continue
        t = max(0.0, round(t + dt - LEAD, 3)) if (line, word) != (0, 0) else 0.0
        for it in items:
            cues.append(dict(it, t=t))
    # wer spricht wann (Mund)
    talk = {}
    roles = sheet["roles"]
    for li, (who, text) in enumerate(story["lines"]):
        ws = lines.get(li) or []
        actor = roles.get(who)
        if not actor or not ws:
            continue
        if who == "narrator":
            rng = sheet.get("say", {}).get(li)
            if not rng:
                continue
            a, b = rng
            ws = ws[a:(b + 1) if b is not None else None]
        talk.setdefault(actor, []).extend([[round(w["t0"], 3), round(w["t1"], 3)] for w in ws])
    cues.sort(key=lambda c: c["t"])
    out = {"dur": round(total, 3), "actors": sheet["actors"], "talk": talk, "cues": cues}
    if sheet.get("clean"):
        out["clean"] = True       # federnde Posen, Schritte ohne Rutschen (StoryKit "clean")
    return out


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "src"))
    from snipload import stories as S
    words_path, sid = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) > 3 else None
    with open(words_path, encoding="utf-8") as f:
        words = json.load(f)
    tl = build(S.get(sid), words, SHEETS[sid])
    js = json.dumps(tl, ensure_ascii=False, separators=(",", ":"))
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(js)
    print(f"{len(tl['cues'])} Anweisungen, {tl['dur']} s, {len(js)} Zeichen, Sprecher: "
          + ", ".join(f"{k} {len(v)}" for k, v in tl["talk"].items()))


if __name__ == "__main__":
    main()
