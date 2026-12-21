-- Durchdringungs-Pruefung (Client, waehrend des Spieltests): geht die Zeitleiste in Schritten durch und meldet, welche Koerperteile und
-- gehaltenen Requisiten in Waenden, Moebeln oder anderen Figuren stecken - nur, was im 9:16-Bild zu sehen ist.
-- Aufruf im Client: return require(game.ReplicatedStorage.ClipCheck)(0, 116, 0.35, 0.16)
-- Vor jeder Aufnahme laufen lassen (User 21.12.2026: "der Stuhl ist durch die Wand gegangen"). Ergebnis: Zeit, wer, worin, wie tief.
return function(FROM, TO, STEP, MIN)
STEP, MIN = STEP or 0.35, MIN or 0.16
local RS = game:GetService("ReplicatedStorage")
local set = workspace.StorySet_Kitchen
local SKIP = {Tile = true, HTile = true, Grass = true, DFloor = true, TFloor = true, Card = true, Papers = true, Pencil = true}
local OWN = {Kid = "ChairHero", Chase = "ChairChase"}
local cam = workspace.CurrentCamera
local function axes(p) local c = p.CFrame return {c.RightVector, c.UpVector, c.LookVector}, p.Size / 2 end
-- Eindringtiefe zweier Quader (Trennachsen); nil = getrennt
local function depth(a, b)
	local d = b.Position - a.Position
	local ra, rb = a.Size.Magnitude / 2, b.Size.Magnitude / 2
	if d.Magnitude > ra + rb then return nil end
	local A, ha = axes(a)
	local B, hb = axes(b)
	local best = math.huge
	local function test(n)
		if n.Magnitude < 1e-3 then return true end
		n = n.Unit
		local r = math.abs(n:Dot(A[1])) * ha.X + math.abs(n:Dot(A[2])) * ha.Y + math.abs(n:Dot(A[3])) * ha.Z
			+ math.abs(n:Dot(B[1])) * hb.X + math.abs(n:Dot(B[2])) * hb.Y + math.abs(n:Dot(B[3])) * hb.Z
		local o = r - math.abs(n:Dot(d))
		if o <= 0 then return false end
		if o < best then best = o end
		return true
	end
	for i = 1, 3 do if not test(A[i]) or not test(B[i]) then return nil end end
	for i = 1, 3 do for j = 1, 3 do if not test(A[i]:Cross(B[j])) then return nil end end end
	return best
end
local function seen(pos)
	local v = cam.CFrame:PointToObjectSpace(pos)
	if v.Z > -0.5 then return false end
	local h = math.tan(math.rad(cam.FieldOfView / 2)) * -v.Z
	return math.abs(v.Y) < h + 0.4 and math.abs(v.X) < h * 9 / 16 + 0.4
end
local LIMB = {}
for _, n in ipairs({"UpperTorso", "LowerTorso", "Head", "RightUpperArm", "RightLowerArm", "RightHand", "LeftUpperArm", "LeftLowerArm", "LeftHand",
	"RightUpperLeg", "RightLowerLeg", "RightFoot", "LeftUpperLeg", "LeftLowerLeg", "LeftFoot"}) do LIMB[n] = true end
local log = {}
local function note(t, a, b, d, at)
	if not seen(at) then return end
	local k = a .. " in " .. b
	local e = log[k]
	if not e then e = {t0 = t, t1 = t, d = 0, n = 0} log[k] = e end
	e.t1, e.n = t, e.n + 1
	if d > e.d then e.d, e.tm = d, t end
end
local nr = os.time() % 100000 * 1000
for t = FROM, TO, STEP do
	nr += 1
	RS.StoryCommand.Value = string.format("still:%.2f:%d", t, nr)
	task.wait(0.15)     -- Kit.play stellt Figuren und Kamera sofort, ein aelterer Lauf bricht selbst ab (Kit.gen)
	local solid = {}
	for _, p in ipairs(set:GetDescendants()) do
		if p:IsA("BasePart") and p.Transparency < 0.9 and not SKIP[p.Name] and p.Parent.Name ~= "Marks" then table.insert(solid, p) end
	end
	local figs = {}
	for _, m in ipairs(workspace:GetChildren()) do
		if m:IsA("Model") and m:FindFirstChild("UpperTorso") and m.UpperTorso.Position.Y > -5 and m ~= game.Players.LocalPlayer.Character then
			local L = {}
			for _, p in ipairs(m:GetChildren()) do if LIMB[p.Name] and p:IsA("BasePart") then table.insert(L, p) end end
			table.insert(figs, {m = m, L = L})
		end
	end
	for i, f in ipairs(figs) do
		for _, p in ipairs(f.L) do
			if seen(p.Position) then
				for _, s in ipairs(solid) do
					local own = OWN[f.m.Name]
					local prop = s:FindFirstAncestorWhichIsA("Model")
					local inOwn = own and s:IsDescendantOf(set.Props:FindFirstChild(own) or s)
					if not inOwn and not (prop and prop.Name == "Chair") then
						local d = depth(p, s)
						if d and d > MIN then note(t, f.m.Name .. "." .. p.Name, s.Name, d, p.Position) end
					end
				end
				for j = i + 1, #figs do
					for _, q in ipairs(figs[j].L) do
						local d = depth(p, q)
						if d and d > MIN then note(t, f.m.Name .. "." .. p.Name, figs[j].m.Name .. "." .. q.Name, d, p.Position) end
					end
				end
			end
		end
	end
	-- die zwei klebenden Stuehle gegen Waende, Rahmen, Tische
	for _, n in pairs(OWN) do
		local c = set.Props:FindFirstChild(n)
		if c then
			for _, p in ipairs(c:GetDescendants()) do
				if p:IsA("MeshPart") then
					for _, s in ipairs(solid) do
						if not s:IsDescendantOf(c) then
							local d = depth(p, s)
							if d and d > MIN then note(t, n .. "." .. p.Name, s.Name, d, p.Position) end
						end
					end
				end
			end
		end
	end
end
local out = {}
for k, e in pairs(log) do table.insert(out, {e.t0, string.format("%6.2f-%6.2f  %s  tief %.2f (bei %.2f, %dx)", e.t0, e.t1, k, e.d, e.tm, e.n)}) end
table.sort(out, function(a, b) return a[1] < b[1] end)
for i, o in ipairs(out) do out[i] = o[2] end
return #out .. " Stellen\n" .. table.concat(out, "\n")
end
