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

SHEETS = {"report-card-freezer": REPORT_CARD}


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
        t = word_time(lines, line, word, n)
        if t is None:
            continue
        t = max(0.0, round(t - LEAD, 3)) if (line, word) != (0, 0) else 0.0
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
    return {"dur": round(total, 3), "actors": sheet["actors"], "talk": talk, "cues": cues}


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
