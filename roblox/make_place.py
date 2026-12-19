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
    return f"RBX{_n[0]:04d}"


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def item(cls, name, props="", children=""):
    return (f'<Item class="{cls}" referent="{ref()}"><Properties><string name="Name">{name}</string>{props}</Properties>'
            f'{children}</Item>')


def script(cls, name, path):
    src = open(path, encoding="utf-8").read()
    return item(cls, name, f'<ProtectedString name="Source">{cdata(src)}</ProtectedString>')


def main():
    timeline, out = sys.argv[1], sys.argv[2]
    sets = sys.argv[3:]
    tl = open(timeline, encoding="utf-8").read()
    rs = item("ReplicatedStorage", "ReplicatedStorage", "",
              script("ModuleScript", "StoryKit", os.path.join(here, "storykit.luau"))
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
    xml = ('<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">'
           '<External>null</External><External>nil</External>' + rs + sps + ss + sss + '</roblox>')
    with open(out, "w", encoding="utf-8") as f:
        f.write(xml)
    print(out, len(xml), "Zeichen")


if __name__ == "__main__":
    main()
