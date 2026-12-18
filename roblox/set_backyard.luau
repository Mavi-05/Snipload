-- Garten hinter der Kueche (Story "no-pain-neighbor"): unser Garten mit Grill direkt vor dem Kuechenfenster,
-- Holzzaun, daneben der Garten des Nachbarn mit Grill und Planschbecken. Haengt als Modell "Backyard" im
-- Kuechen-Set (gleicher Ursprung O), Requisiten liegen in dessen Props-Ordner. Erst set_kitchen.luau ausfuehren.
local set = workspace:FindFirstChild("StorySet_Kitchen")
assert(set, "erst das Kuechen-Set bauen")
local O = Vector3.new(400, 0, 0)
local M = Enum.Material
local function rgb(r, g, b) return Color3.fromRGB(r, g, b) end
local old = set:FindFirstChild("Backyard")
if old then old:Destroy() end
for _, n in ipairs({"OurCoals", "OurSmoke", "Coal1", "Coal2", "CoalHand", "Tongs", "Steaks", "LegCast", "Apron", "Glove", "PoolSplash", "NCoals", "NSmoke",
	"NHair", "NStache", "HotBurner", "Sizzle", "Sparks", "Footstool"}) do
	local p = set.Props:FindFirstChild(n)
	if p then p:Destroy() end
end
local yard = Instance.new("Model")
yard.Name = "Backyard"
yard.Parent = set
local function part(parent, name, size, cf, color, mat, extra)
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Color, p.Material = name, size, cf, color, mat or M.SmoothPlastic
	p.Anchored, p.CanCollide, p.TopSurface, p.BottomSurface = true, false, Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	for k, v in pairs(extra or {}) do p[k] = v end
	p.Parent = parent
	return p
end
local function at(x, y, z) return CFrame.new(O + Vector3.new(x, y, z)) end
local function cyl(parent, name, h, d, cf, color, mat, extra)
	local p = part(parent, name, Vector3.new(h, d, d), cf * CFrame.Angles(0, 0, math.rad(90)), color, mat, extra)
	p.Shape = Enum.PartType.Cylinder
	return p
end
local function ball(parent, name, d, cf, color, mat, extra)
	local p = part(parent, name, Vector3.new(d, d, d), cf, color, mat, extra)
	p.Shape = Enum.PartType.Ball
	return p
end
local function prop(name, hidden)
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = set.Props
	if hidden then m:SetAttribute("Hidden", true) end
	return m
end
local function hide(m)
	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("BasePart") then d:SetAttribute("BaseT", d.Transparency) d.Transparency = 1 end
	end
end

-- Boden: Rasen ueber beide Gaerten, Terrasse vor unserem Haus, Beet am Zaun
local GRASS, WOOD, WOOD2 = rgb(96, 168, 74), rgb(150, 104, 66), rgb(128, 86, 54)
part(yard, "Lawn", Vector3.new(170, 0.6, 120), at(8, -0.28, 73), GRASS, M.Grass)
-- Hecke und Nachbarhaeuser hinter dem hinteren Zaun, damit nirgends die leere Welt zu sehen ist
part(yard, "Hedge", Vector3.new(120, 8.5, 3.5), at(8, 4.2, 49.5), rgb(52, 120, 58), M.Grass)
part(yard, "HedgeL", Vector3.new(3.5, 8.5, 40), at(-25, 4.2, 31), rgb(52, 120, 58), M.Grass)
part(yard, "HedgeR", Vector3.new(3.5, 8.5, 40), at(41, 4.2, 31), rgb(52, 120, 58), M.Grass)
for i, h in ipairs({{-18, 62, 226, 214, 196}, {6, 66, 196, 150, 130}, {30, 63, 170, 190, 205}}) do
	part(yard, "FarHouse", Vector3.new(18, 13, 12), at(h[1], 6.5, h[2]), rgb(h[3], h[4], h[5]), M.SmoothPlastic)
	part(yard, "FarRoof", Vector3.new(20, 1.2, 14), at(h[1], 13.5, h[2]), rgb(84, 70, 70), M.Slate)
	part(yard, "FarWin", Vector3.new(4, 3.4, 0.3), at(h[1] - 3, 8, h[2] - 6.1), rgb(190, 220, 240), M.Glass)
end
part(yard, "Patio", Vector3.new(17, 0.12, 9), at(-4.5, 0.08, 17.6), rgb(170, 172, 176), M.Concrete)
for i = 0, 5 do
	part(yard, "PatioLine", Vector3.new(0.08, 0.02, 9), at(-11.5 + i * 2.8, 0.15, 17.6), rgb(150, 144, 134))
end
-- Hauswand aussen (um das Kuechenfenster herum), Dachkante, Regenrinne
local SIDING, TRIM = rgb(176, 204, 224), rgb(244, 244, 240)
part(yard, "WallL", Vector3.new(14, 12, 0.3), at(-11, 6, 13.15), SIDING, M.WoodPlanks)
part(yard, "WallR", Vector3.new(10, 12, 0.3), at(7, 6, 13.15), SIDING, M.WoodPlanks)
part(yard, "WallLow", Vector3.new(6, 5, 0.3), at(-1, 2.5, 13.15), SIDING, M.WoodPlanks)
part(yard, "WallTop", Vector3.new(6, 3, 0.3), at(-1, 10.5, 13.15), SIDING, M.WoodPlanks)
for _, f in ipairs({{-1, 9.15, 6.6, 0.3}, {-1, 4.85, 6.6, 0.3}, {-4.15, 7, 0.3, 4.6}, {2.15, 7, 0.3, 4.6}, {-1, 7, 0.16, 4}}) do
	part(yard, "WinTrim", Vector3.new(f[3], f[4], 0.5), at(f[1], f[2], 13.3), TRIM)
end
part(yard, "Sill", Vector3.new(7, 0.25, 0.9), at(-1, 4.7, 13.5), TRIM)
part(yard, "Eave", Vector3.new(34, 0.5, 2.4), at(-1, 12.2, 13.9), rgb(62, 66, 78), M.Slate)
part(yard, "Gutter", Vector3.new(34, 0.3, 0.3), at(-1, 11.85, 15.0), TRIM)
-- Haus des Nachbarn (weiter hinten versetzt, andere Farbe) mit Hintertuer
part(yard, "NWall", Vector3.new(22, 12, 0.6), at(24, 6, 13.2), rgb(214, 196, 160), M.WoodPlanks)
part(yard, "NEave", Vector3.new(23, 0.5, 2.4), at(24, 12.2, 13.9), rgb(112, 60, 52), M.Slate)
part(yard, "NDoor", Vector3.new(3.4, 7, 0.3), at(27, 3.5, 13.6), rgb(120, 60, 50), M.Wood)
ball(yard, "NKnob", 0.35, at(25.8, 3.4, 13.85), rgb(220, 190, 90), M.Metal)
part(yard, "NWin", Vector3.new(5, 3.6, 0.3), at(19.5, 6.6, 13.55), rgb(170, 210, 235), M.Glass, {Transparency = 0.35, Reflectance = 0.2})
part(yard, "NWinTrim", Vector3.new(5.6, 4.2, 0.2), at(19.5, 6.6, 13.45), TRIM)

-- Holzzaun zwischen den Gaerten (x = 11) und hinten quer; Latten einzeln mit kleinen Luecken
local function fence(name, x0, z0, x1, z1, h)
	local a, b = Vector3.new(x0, 0, z0), Vector3.new(x1, 0, z1)
	local len = (b - a).Magnitude
	local dir = (b - a).Unit
	local rot = CFrame.lookAt(Vector3.zero, dir)
	local n = math.floor(len / 1.0)
	for i = 0, n - 1 do
		local p = a + dir * ((i + 0.5) * len / n)
		local hh = h + ((i * 7) % 3) * 0.06
		part(yard, name, Vector3.new(0.22, hh, 0.9), CFrame.new(O + p + Vector3.new(0, hh / 2, 0)) * rot * CFrame.Angles(0, math.rad(90), 0),
			(i % 2 == 0) and WOOD or WOOD2, M.Wood)
	end
	for _, y in ipairs({1.0, h - 0.8}) do
		part(yard, name .. "Rail", Vector3.new(0.3, 0.35, len), CFrame.new(O + (a + b) / 2 + Vector3.new(0, y, 0)) * rot, WOOD2, M.Wood)
	end
end
fence("Fence", 11, 13.5, 11, 46, 4.3)
fence("FenceBack", -27, 46, 43, 46, 5.2)
fence("FenceLeft", -22, 13.5, -22, 46, 5.2)
-- Baeume und Buesche hinter dem Zaun und in den Ecken
local function tree(x, z, s)
	part(yard, "Trunk", Vector3.new(1.1 * s, 7 * s, 1.1 * s), at(x, 3.5 * s, z), rgb(104, 72, 48), M.Wood)
	for _, o in ipairs({{0, 8.5, 0, 6.5}, {-2, 7.2, 1, 4.6}, {2.2, 7.4, -0.8, 4.8}, {0.4, 10.6, 0.6, 4.2}}) do
		ball(yard, "Leaves", o[4] * s, at(x + o[1] * s, o[2] * s, z + o[3] * s), rgb(64 + (x % 3) * 8, 140, 62), M.Grass)
	end
end
tree(-16, 50, 1.25) tree(-2, 51, 1.0) tree(18, 50.5, 1.3) tree(34, 50, 1.1) tree(-19, 40, 0.8)
for _, b in ipairs({{-20, 22, 2.6}, {-20, 27, 3.0}, {8.6, 43, 2.8}, {-12, 44, 3.2}, {30, 44, 3.0}}) do
	ball(yard, "Bush", b[3], at(b[1], b[3] * 0.38, b[2]), rgb(58, 128, 60), M.Grass)
end
for i = 0, 6 do
	ball(yard, "Flower", 0.5, at(9.6, 0.9 + (i % 2) * 0.25, 16 + i * 3.6), ({rgb(240, 90, 110), rgb(250, 210, 70), rgb(250, 250, 250)})[i % 3 + 1])
	part(yard, "Stem", Vector3.new(0.1, 0.9, 0.1), at(9.6, 0.45, 16 + i * 3.6), rgb(60, 130, 60))
end

-- Kugelgrill (huefthoch, Rost auf 3.2): Schale, Rost, drei Beine, Ablage. kind = Farbe der Schale
local function grill(name, x, z, color, shelfSide)
	local g = Instance.new("Model")
	g.Name = name
	g.Parent = yard
	for i = 0, 2 do
		local ang = math.rad(i * 120 + 30)
		part(g, "Leg", Vector3.new(0.16, 1.9, 0.16), at(x + math.cos(ang) * 0.9, 0.9, z + math.sin(ang) * 0.9) * CFrame.Angles(math.sin(ang) * 0.22, 0, -math.cos(ang) * 0.22), rgb(190, 190, 195), M.Metal)
	end
	local bowl = ball(g, "Bowl", 3.0, at(x, 1.7, z), color, M.Metal)
	bowl.Reflectance = 0.15
	cyl(g, "Top", 0.5, 3.1, at(x, 2.95, z), rgb(40, 40, 44), M.Metal)   -- flache Oberkante (deckt die obere Kugelhaelfte)
	cyl(g, "Grate", 0.08, 2.7, at(x, 3.22, z), rgb(70, 70, 74), M.DiamondPlate)
	part(g, "Shelf", Vector3.new(1.6, 0.12, 1.2), at(x + 2.1 * (shelfSide or 1), 2.7, z), rgb(150, 104, 66), M.Wood)
	return g
end
local GX, GZ, NGX, NGZ = -1.5, 20.1, 16.5, 19.5      -- unser Grill vor dem Fenster, der des Nachbarn nah am Zaun
grill("OurGrill", GX, GZ, rgb(170, 40, 36), -1)
grill("NGrill", NGX, NGZ, rgb(30, 30, 34))
-- Gartenstuhl fuer Papa neben dem Grill, kleiner Tisch
local chair = Instance.new("Model")
chair.Name = "LawnChair"
chair.Parent = yard
-- Papa sitzt schraeg neben dem Grill und schaut in den Garten (zur Kamera), der Grill steht rechts vor ihm
local cc = at(-1.47, 0, 16.33) * CFrame.Angles(0, math.rad(-126.9), 0)
part(chair, "Seat", Vector3.new(2.2, 0.25, 2.1), cc * CFrame.new(0, 1.75, 0), rgb(240, 240, 236), M.Fabric)
part(chair, "Back", Vector3.new(2.2, 2.6, 0.25), cc * CFrame.new(0, 3.0, 1.05) * CFrame.Angles(math.rad(-10), 0, 0), rgb(72, 150, 200), M.Fabric)
for _, s in ipairs({{-1, -0.9}, {1, -0.9}, {-1, 0.9}, {1, 0.9}}) do
	part(chair, "Leg", Vector3.new(0.14, 1.7, 0.14), cc * CFrame.new(s[1], 0.85, s[2]), rgb(200, 200, 205), M.Metal)
end
-- Planschbecken beim Nachbarn
local pool = Instance.new("Model")
pool.Name = "Pool"
pool.Parent = yard
-- Kiste, auf der der Nachbar am Zaun steht (Marke BY_NFence)
part(yard, "NCrate", Vector3.new(2.6, 0.9, 2.2), at(12.5, 0.45, 19.5), rgb(150, 104, 66), M.WoodPlanks)
cyl(pool, "Ring", 1.3, 9, at(22, 0.65, 33), rgb(70, 170, 235), M.SmoothPlastic)
cyl(pool, "Water", 0.2, 8.2, at(22, 1.22, 33), rgb(120, 215, 255), M.Glass, {Transparency = 0.25, Reflectance = 0.1})
for i = 0, 7 do
	ball(pool, "Dot", 0.7, at(22 + math.cos(i * math.pi / 4) * 4.45, 0.7, 33 + math.sin(i * math.pi / 4) * 4.45), rgb(255, 235, 90))
end
ball(pool, "Duck", 0.9, at(23.5, 1.6, 34.2), rgb(255, 214, 60))

-- Requisiten ------------------------------------------------------------------------------------------------
local GLOW = rgb(255, 96, 30)
local coals = prop("OurCoals")                      -- Glut in unserem Grill (aus = kalter Grill)
for i = 0, 8 do
	ball(coals, "C", 0.42, at(GX + math.cos(i * 0.7) * (0.25 + (i % 3) * 0.3), 3.4, GZ + math.sin(i * 0.7) * (0.25 + (i % 3) * 0.3)), GLOW, M.Neon)
end
local ncoals = prop("NCoals")
for i = 0, 8 do
	ball(ncoals, "C", 0.42, at(NGX + math.cos(i * 0.7) * (0.25 + (i % 3) * 0.3), 3.4, NGZ + math.sin(i * 0.7) * (0.25 + (i % 3) * 0.3)), GLOW, M.Neon)
end
local function smoke(name, x, z)
	local m = prop(name)
	local p = part(m, "Src", Vector3.new(1.6, 0.1, 1.6), at(x, 3.6, z), rgb(0, 0, 0), M.SmoothPlastic, {Transparency = 1})
	p:SetAttribute("BaseT", 1)
	local e = Instance.new("ParticleEmitter")
	e.Name = "Dust"
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Rate, e.Lifetime, e.Speed = 9, NumberRange.new(2.2, 3.2), NumberRange.new(2.2, 3.4)
	e.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.9), NumberSequenceKeypoint.new(1, 3.6)})
	e.Transparency = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 1)})
	e.Color = ColorSequence.new(rgb(225, 225, 225))
	e.SpreadAngle = Vector2.new(14, 14)
	e.Acceleration = Vector3.new(0.6, 1.2, 0)
	e.Enabled = false
	e.Parent = p
	m.PrimaryPart = p
end
smoke("OurSmoke", GX, GZ)
smoke("NSmoke", NGX, NGZ)
-- fliegende / gehaltene Kohlen: gluehende Kugel mit Licht und Funken-Schweif
for _, n in ipairs({"Coal1", "Coal2", "CoalHand"}) do
	local m = prop(n, true)
	local c = ball(m, "Core", 0.62, at(0, 30, 20), GLOW, M.Neon)
	local l = Instance.new("PointLight")
	l.Color, l.Brightness, l.Range = rgb(255, 120, 40), 2.2, 7
	l.Parent = c
	local tr = Instance.new("Trail")
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Position, a1.Position = Vector3.new(0, 0.25, 0), Vector3.new(0, -0.25, 0)
	a0.Parent, a1.Parent = c, c
	tr.Attachment0, tr.Attachment1, tr.Lifetime = a0, a1, 0.25
	tr.Color = ColorSequence.new(rgb(255, 150, 60), rgb(255, 60, 20))
	tr.Transparency = NumberSequence.new(0.2, 1)
	tr.LightEmission = 1
	tr.Parent = c
	m.PrimaryPart = c
	hide(m)
end
local tongs = prop("Tongs", true)
local tg = part(tongs, "A", Vector3.new(0.16, 0.12, 1.9), at(0, 30, 24), rgb(112, 114, 122), M.Metal)
part(tongs, "B", Vector3.new(0.16, 0.12, 1.9), at(0.22, 30, 24) * CFrame.Angles(0, math.rad(7), 0), rgb(112, 114, 122), M.Metal)
part(tongs, "Grip", Vector3.new(0.3, 0.16, 0.55), at(0.05, 30, 24.75), rgb(200, 44, 40), M.SmoothPlastic)
tongs.PrimaryPart = tg
hide(tongs)
local steaks = prop("Steaks", true)
local pl = cyl(steaks, "Plate", 0.1, 2.0, at(0, 30, 28), rgb(250, 250, 250))
for i, o in ipairs({{-0.4, 0.1}, {0.4, -0.2}, {0, 0.5}}) do
	cyl(steaks, "Steak", 0.22, 0.85, at(o[1], 30.16, 28 + o[2]), rgb(134, 70, 46), M.Slate)
end
steaks.PrimaryPart = pl
hide(steaks)
local cast = prop("LegCast", true)                 -- Gips fuer Papas Unterschenkel (haengt per hold am RightLowerLeg)
local cs = part(cast, "Cast", Vector3.new(1.45, 1.9, 1.45), at(0, 30, 32), rgb(255, 255, 255), M.SmoothPlastic)
part(cast, "Foot", Vector3.new(1.45, 0.6, 1.95), at(0, 28.9, 31.75), rgb(255, 255, 255), M.SmoothPlastic)
for i = -1, 1 do
	part(cast, "Wrap", Vector3.new(1.5, 0.07, 1.5), at(0, 30 + i * 0.5, 32) * CFrame.Angles(0, 0, math.rad(7)), rgb(206, 212, 222), M.SmoothPlastic)
end
cast.PrimaryPart = cs
hide(cast)
local apron = prop("Apron", true)                  -- Grillschuerze des Nachbarn (hold an UpperTorso)
local ap = part(apron, "Front", Vector3.new(2.5, 2.4, 0.12), at(0, 30, 36), rgb(210, 50, 44), M.Fabric)
part(apron, "Bib", Vector3.new(1.7, 1.5, 0.12), at(0, 31.95, 36), rgb(210, 50, 44), M.Fabric)
part(apron, "Band", Vector3.new(2.56, 0.16, 0.14), at(0, 31.15, 36), rgb(150, 30, 28), M.Fabric)
part(apron, "Pocket", Vector3.new(1.2, 0.85, 0.1), at(0, 30.45, 35.9), rgb(250, 250, 250), M.Fabric)
apron.PrimaryPart = ap
hide(apron)
local glove = prop("Glove", true)                  -- Grillhandschuh (hold an RightHand)
local gl = part(glove, "Mitt", Vector3.new(1.15, 1.35, 1.15), at(0, 30, 40), rgb(60, 150, 110), M.Fabric)
glove.PrimaryPart = gl
hide(glove)
local splash = prop("PoolSplash")
local sp = part(splash, "Src", Vector3.new(5, 0.1, 5), at(22, 1.4, 33), rgb(0, 0, 0), M.SmoothPlastic, {Transparency = 1})
sp:SetAttribute("BaseT", 1)
local se = Instance.new("ParticleEmitter")
se.Name = "Dust"
se.Texture = "rbxasset://textures/particles/sparkles_main.dds"
se.Rate, se.Lifetime, se.Speed = 120, NumberRange.new(0.6, 1.0), NumberRange.new(14, 22)
se.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.7), NumberSequenceKeypoint.new(1, 0.2)})
se.Color = ColorSequence.new(rgb(190, 235, 255))
se.SpreadAngle = Vector2.new(35, 35)
se.Acceleration = Vector3.new(0, -40, 0)
se.Enabled = false
se.Parent = sp
splash.PrimaryPart = sp
-- Haare und Schnurrbart des Nachbarn (hold am Head), gluehende Herdplatte in der Kueche
local DARK = rgb(26, 22, 20)
local hair = prop("NHair", true)
-- flach auf dem Kopf (Kopf ist 1.42 breit): Deckel, Hinterkopf, kurze Seiten, kleine Tolle vorn
local h1 = part(hair, "P1", Vector3.new(1.5, 0.3, 1.5), at(30, 30, 20), DARK)
part(hair, "P2", Vector3.new(1.5, 0.75, 0.2), at(30, 29.57, 20.72), DARK)
part(hair, "P3", Vector3.new(0.14, 0.5, 0.9), at(29.26, 29.64, 20.25), DARK)
part(hair, "P4", Vector3.new(0.14, 0.5, 0.9), at(30.74, 29.64, 20.25), DARK)
part(hair, "P5", Vector3.new(1.3, 0.2, 0.16), at(30, 29.9, 19.37), DARK)
hair.PrimaryPart = h1
hide(hair)
local stache = prop("NStache", true)
local s1 = part(stache, "P1", Vector3.new(0.62, 0.15, 0.1), at(30, 30, 24), DARK)
part(stache, "P2", Vector3.new(0.15, 0.2, 0.1), at(29.7, 29.87, 24), DARK)
part(stache, "P3", Vector3.new(0.15, 0.2, 0.1), at(30.3, 29.87, 24), DARK)
stache.PrimaryPart = s1
hide(stache)
local burner = prop("HotBurner", true)
local hb = cyl(burner, "P1", 0.06, 1.0, at(-7.3, 3.13, 10.2), rgb(255, 70, 30), M.Neon)
burner.PrimaryPart = hb
hide(burner)
-- kleine Effekte zum Versetzen: Dampf (Hand auf dem Herd, Kohle im Wasser) und Funken (Kohle schlaegt ein)
local function fx(name, texture, setup)
	local m = prop(name)
	local p = part(m, "Src", Vector3.new(0.5, 0.1, 0.5), at(-7.3, 3.4, 10.2), rgb(0, 0, 0), M.SmoothPlastic, {Transparency = 1})
	p:SetAttribute("BaseT", 1)
	local e = Instance.new("ParticleEmitter")
	e.Name, e.Texture, e.Enabled = "Dust", texture, false
	setup(e)
	e.Parent = p
	m.PrimaryPart = p
end
fx("Sizzle", "rbxasset://textures/particles/smoke_main.dds", function(e)
	e.Rate, e.Lifetime, e.Speed = 16, NumberRange.new(0.7, 1.1), NumberRange.new(2.2, 3.2)
	e.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(1, 1.3)})
	e.Transparency = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1)})
	e.Color = ColorSequence.new(rgb(245, 245, 245))
	e.SpreadAngle = Vector2.new(12, 12)
end)
fx("Sparks", "rbxasset://textures/particles/sparkles_main.dds", function(e)
	e.Rate, e.Lifetime, e.Speed = 170, NumberRange.new(0.25, 0.55), NumberRange.new(9, 17)
	e.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(1, 0.1)})
	e.Color = ColorSequence.new(rgb(255, 190, 80), rgb(255, 80, 20))
	e.LightEmission = 1
	e.SpreadAngle = Vector2.new(180, 180)
	e.Acceleration = Vector3.new(0, -30, 0)
end)
-- Hocker unter Papas Gipsbein (hold am RightFoot, aufrecht)
local stool = prop("Footstool", true)
local st = cyl(stool, "Top", 0.3, 1.7, at(0, 30, 44), rgb(150, 104, 66), M.Wood)
for i = 0, 2 do
	local ang = math.rad(i * 120)
	part(stool, "Leg", Vector3.new(0.18, 0.5, 0.18), at(math.cos(ang) * 0.55, 29.6, 44 + math.sin(ang) * 0.55), rgb(128, 86, 54), M.Wood)
end
stool.PrimaryPart = st
hide(stool)
for _, d in ipairs(yard:GetDescendants()) do
	if d:IsA("BasePart") then d.CastShadow = d.Size.Magnitude > 1.2 end
end

-- Marken der Garten-Story (x, y, z ab O, Blick: 0 = -Z, 180 = +Z, 90 = -X, -90 = +X)
for _, m in ipairs(set.Marks:GetChildren()) do
	if m.Name:sub(1, 3) == "BY_" then m:Destroy() end
end
local function mark(name, x, y, z, yaw)
	local m = Instance.new("Part")
	m.Name, m.Size, m.Transparency = name, Vector3.new(0.4, 0.4, 0.4), 1
	m.CFrame = at(x, y, z) * CFrame.Angles(0, math.rad(yaw or 0), 0)
	m.Anchored, m.CanCollide, m.CanQuery = true, false, false
	m.Parent = set.Marks
end
mark("BY_KidRoom", -7.3, 0, 7.68, 0)             -- Kueche: schaut in den Raum
mark("BY_KidStove", -7.3, 0, 7.68, -90)          -- seitlich am Herd, rechte Hand reicht auf die Platte
mark("BY_DadSeat", -1.47, 0, 16.33, -126.9)      -- Gartenstuhl
mark("BY_KidPatio", 0.95, 0, 14.77, -126.9)      -- steht links neben Papa
mark("BY_KidUp", 1.59, 0, 15.25, -126.9)         -- ein Satz nach vorn
mark("BY_DadWindow", -2.5, 1.1, 9.6, 180)        -- am Kuechenfenster (erhoeht, damit man ihn von draussen sieht)
mark("BY_KidWindow", 0.5, 1.5, 9.6, 180)
mark("BY_NFence", 12.3, 0.9, 19.5, 90)           -- Nachbar lehnt ueber den Zaun (steht auf der Kiste)
mark("BY_NGrill", 18.4, 0, 19.5, 90)             -- Nachbar hinter seinem Grill
mark("BY_KidYard", 3.5, 0, 24.5, -90)
mark("BY_KidFence", 9.3, 0, 24.5, -90)
mark("BY_KidN", 13.8, 0, 24.5, -90)              -- drueben gelandet
mark("BY_NStand", 20.4, 0, 24.5, 90)
mark("BY_NBack", 21.7, 0, 24.5, 90)
mark("BY_KidN2", 19.5, 0, 23.64, -90)            -- so versetzt, dass die rechte Hand vor der Schuerzentasche ist
mark("BY_NHop1", 24.6, 0, 25.6, -110.8)
mark("BY_NHop2", 26.6, 0, 27.6, -135)
mark("BY_NHop3", 26.6, 0, 30.0, 180)
mark("BY_NPool", 22.6, -0.6, 33.2, 34.8)         -- sitzt im Planschbecken (Huefte auf Wasserhoehe), schaut zum Jungen
mark("BY_KidPool", 19.0, 0, 28.0, -149)
return "Backyard: " .. #yard:GetDescendants() .. " Teile"
