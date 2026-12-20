# Zeitleiste im Place nachziehen, ohne sie ganz zu schicken: nur die Hinweise, die sich gegenueber <base> geaendert haben.
#   tlpatch.py <base.json> <new.json>  -> Luau (stdout) fuer Edit oder Client: ersetzt die geaenderten Hinweise nach Nummer
# Geht nur, solange beide gleich viele Hinweise haben (gleiche Geschichte, andere Kameras/Posen/Orte).
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
assert len(a["cues"]) == len(b["cues"]), "Hinweise verschieden viele - ganze Zeitleiste schicken"
ch = [(i + 1, json.dumps(y, separators=(",", ":"))) for i, (x, y) in enumerate(zip(a["cues"], b["cues"])) if x != y]
extra = {k: b[k] for k in b if k != "cues" and a.get(k) != b[k]}
body = ",\n".join('{%d, [==[%s]==]}' % (i, s) for i, s in ch)
print("""local HS = game:GetService("HttpService")
local RS = game:GetService("ReplicatedStorage")
local data = HS:JSONDecode(RS.StoryTimeline.Value)
assert(#data.cues == %d, "andere Zeitleiste im Place: " .. #data.cues)
local ch = {
%s
}
for _, c in ipairs(ch) do data.cues[c[1]] = HS:JSONDecode(c[2]) end
local extra = HS:JSONDecode([==[%s]==])
for k, v in pairs(extra) do data[k] = v end
RS.StoryTimeline.Value = HS:JSONEncode(data)
return #ch .. " Hinweise ersetzt"
""" % (len(a["cues"]), body, json.dumps(extra)))
