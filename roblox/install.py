"""Erzeugt den Luau-Code, der StoryKit als ModuleScript in ReplicatedStorage anlegt (fuer execute_luau).

    python roblox/install.py > /tmp/install_kit.luau
"""
import os
import re
import sys

here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, "storykit.luau"), encoding="utf-8").read()
level = 1
while ("]" + "=" * level + "]") in src:
    level += 1
eq = "=" * level
code = f'''local RS = game:GetService("ReplicatedStorage")
local m = RS:FindFirstChild("StoryKit")
if not m then
	m = Instance.new("ModuleScript")
	m.Name = "StoryKit"
	m.Parent = RS
end
m.Source = [{eq}[{src}]{eq}]
return "StoryKit: " .. #m.Source .. " Zeichen"
'''
sys.stdout.write(code)
