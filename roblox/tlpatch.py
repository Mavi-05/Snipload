# tlpatch2.py base.json new.json -> Luau: applies cue differences (replace/insert/delete) to RS.StoryTimeline
import json, sys, difflib
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
A = [json.dumps(c, separators=(",", ":")) for c in a["cues"]]
B = [json.dumps(c, separators=(",", ":")) for c in b["cues"]]
ops = []
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
    if tag != "equal":
        ops.append((i1, i2, B[j1:j2]))
ops.reverse()  # apply from the end so indices stay valid
body = ",\n".join("{%d, %d, {%s}}" % (i1 + 1, i2 - i1, ", ".join("[==[%s]==]" % s for s in new)) for i1, i2, new in ops)
extra = {k: b[k] for k in b if k != "cues" and a.get(k) != b[k]}
print("""local HS = game:GetService("HttpService")
local RS = game:GetService("ReplicatedStorage")
local data = HS:JSONDecode(RS.StoryTimeline.Value)
assert(#data.cues == %d, "andere Zeitleiste im Place: " .. #data.cues)
local ops = {
%s
}
for _, op in ipairs(ops) do
	for k = 1, op[2] do table.remove(data.cues, op[1]) end
	for k = #op[3], 1, -1 do table.insert(data.cues, op[1], HS:JSONDecode(op[3][k])) end
end
local extra = HS:JSONDecode([==[%s]==])
for k, v in pairs(extra) do data[k] = v end
RS.StoryTimeline.Value = HS:JSONEncode(data)
-- Pruefung: Anzahl und Summe aller Zeiten
local n, st = #data.cues, 0
for _, c in ipairs(data.cues) do st += c.t end
return #ops .. " Stellen, " .. n .. " Hinweise, Zeitsumme " .. string.format("%%.3f", st)""" % (len(A), body, json.dumps(extra)))
