"""Baut eine Roblox-Place-Datei (.rbxlx) mit allem, was der Dreh braucht - so muss kein Skript von Hand in Studio
eingefuegt werden:  python roblox/make_place.py <timeline.json> <ausgabe.rbxlx> [set_fair.luau ...]

  ReplicatedStorage: StoryKit (ModuleScript), StoryTimeline, StoryCommand (StringValue)
  StarterPlayer.StarterPlayerScripts: StoryRunner (LocalScript)
  ServerStorage: je Set-Skript ein ModuleScript (Name = Dateiname) - in Studio einmal require(...) ausfuehren
"""
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
_n = [0]


def ref():
    _n[0] += 1
    return f"RBXSTORY{_n[0]:05d}"   # eigener Bereich, kollidiert nicht mit den Referenzen, die Studio vergibt


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def item(cls, name, props="", children=""):
    return (f'<Item class="{cls}" referent="{ref()}"><Properties><string name="Name">{name}</string>{props}</Properties>'
            f'{children}</Item>')


def script(cls, name, path):
    src = open(path, encoding="utf-8").read()
    return item(cls, name, f'<ProtectedString name="Source">{cdata(src)}</ProtectedString>')


BASE = None


def main():
    global BASE
    args = sys.argv[1:]
    if "--base" in args:
        i = args.index("--base")
        BASE = args[i + 1]
        del args[i:i + 2]
    timeline, out = args[0], args[1]
    sets = args[2:]
    tl = open(timeline, encoding="utf-8").read()
    rs = item("ReplicatedStorage", "ReplicatedStorage", "",
              script("ModuleScript", "StoryKit", os.path.join(here, "storykit.luau"))
              + script("ModuleScript", "ClipCheck", os.path.join(here, "clipcheck.luau"))
              + item("StringValue", "StoryTimeline", f'<string name="Value">{cdata(tl)}</string>')
              + item("StringValue", "StoryCommand", '<string name="Value"></string>'))
    sps = item("StarterPlayer", "StarterPlayer", "",
               item("StarterPlayerScripts", "StarterPlayerScripts", "",
                    script("LocalScript", "StoryRunner", os.path.join(here, "runner.client.luau"))))
    ss = item("ServerStorage", "ServerStorage", "",
              "".join(script("ModuleScript", os.path.splitext(os.path.basename(p))[0], p) for p in sets))
    setup = """-- baut beim Start des Spieltests das Set und die Figuren (nichts muss von Hand ausgefuehrt werden)
local SS = game:GetService("ServerStorage")
local RS = game:GetService("ReplicatedStorage")
for _, m in ipairs(SS:GetChildren()) do
	if m:IsA("ModuleScript") then print("StorySetup:", require(m)) end
end
require(RS:WaitForChild("StoryKit")).buildActors()
RS:SetAttribute("StoryReady", true)
print("StorySetup: fertig")
"""
    sss = item("ServerScriptService", "ServerScriptService", "",
               item("Script", "StorySetup", f'<ProtectedString name="Source">{cdata(setup)}</ProtectedString>'))
    if BASE:
        merge(BASE, out, [("ReplicatedStorage", rs), ("StarterPlayer", sps), ("ServerStorage", ss), ("ServerScriptService", sss)])
        return
    xml = ('<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">'
           '<External>null</External><External>nil</External>' + rs + sps + ss + sss + '</roblox>')
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    print(out, len(xml), "Zeichen")


def _name(it):
    for pr in it.findall("Properties/string"):
        if pr.get("name") == "Name":
            return pr.text
    return None


def _graft(dst, src):
    """Kinder von src (gleiche Klasse) in dst uebernehmen; gleichnamige Kinder in dst werden ersetzt, Unterbaeume rekursiv"""
    for ch in src.findall("Item"):
        nm, cls = _name(ch), ch.get("class")
        twin = next((d for d in dst.findall("Item") if _name(d) == nm and d.get("class") == cls), None)
        if twin is not None and cls in ("StarterPlayerScripts",):
            _graft(twin, ch)
            continue
        if twin is not None:
            dst.remove(twin)
        dst.append(ch)


def merge(base, out, services):
    """Mit --base: eine in Studio gespeicherte Datei (mit Terrain und Creator-Store-Modellen) als Grundlage nehmen und
    nur unsere Skripte, die Zeitleiste und die Set-Module darin austauschen. So bleibt alles, was in Studio von Hand
    oder per insert_asset gebaut wurde, erhalten."""
    import xml.etree.ElementTree as ET
    tree = ET.parse(base)
    root = tree.getroot()
    for cls, snippet in services:
        new = ET.fromstring(snippet)
        svc = next((it for it in root.findall("Item") if it.get("class") == cls), None)
        if svc is None:
            root.append(new)
        else:
            _graft(svc, new)
    tree.write(out, encoding="utf-8", xml_declaration=False)
    print(out, os.path.getsize(out), "Bytes (Grundlage", os.path.basename(base) + ")")


if __name__ == "__main__":
    main()
