# Kameras einer neuen Zeitleiste in die laufende Wiedergabe (Client) uebernehmen, ohne die ganze Zeitleiste zu schicken:
#   campatch.py <timeline.json>  -> Luau (stdout), ersetzt pos/look/fov/key aller Kamera-Hinweise der Reihe nach
import json, sys
tl = json.load(open(sys.argv[1]))
rows = []
for c in tl["cues"]:
    if "cam" in c:
        k = c["cam"]
        rows.append("{%s,%s,%s,%s,%s,%s,%s,%q}".replace("%q", '"%s"') % (*[round(v, 2) for v in k["pos"]], *[round(v, 2) for v in k["look"]], k["fov"], k.get("key", "")))
print("""local HS = game:GetService("HttpService")
local RS = game:GetService("ReplicatedStorage")
local new = {%s}
local data = HS:JSONDecode(RS.StoryTimeline.Value)
local i = 0
for _, c in ipairs(data.cues) do
	if c.cam then
		i += 1
		local n = new[i]
		if n then c.cam.pos = {n[1], n[2], n[3]}; c.cam.look = {n[4], n[5], n[6]}; c.cam.fov = n[7]; c.cam.key = n[8] end
	end
end
RS.StoryTimeline.Value = HS:JSONEncode(data)
return i .. " Kameras, neu " .. #new""" % ",".join(rows))
