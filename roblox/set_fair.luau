-- Rummel bei Nacht (Story "shock-tower"): die Bude "Shock Tower" mit Theke, Stromturm, zwei Griffen, Pedal, Kasse und
-- Preiswand; drumherum Riesenrad, Zelte, Buden, Lichterketten. Steht fuer sich (eigener Ursprung FO), haengt aber im
-- selben Set-Modell "StorySet_Kitchen", weil der Regisseur (StoryKit) Marken und Requisiten dort sucht.
-- Blick der Kundschaft: nach +Z (Marken-Winkel 180). Rick hinter der Theke schaut nach -Z (Winkel 0).
local set = workspace:FindFirstChild("StorySet_Kitchen")
if not set then
	set = Instance.new("Model")
	set.Name = "StorySet_Kitchen"
	set.Parent = workspace
end
for _, n in ipairs({"Marks", "Props"}) do
	if not set:FindFirstChild(n) then
		local f = Instance.new("Folder")
		f.Name = n
		f.Parent = set
	end
end
local FO = Vector3.new(400, 0, 300)
local M = Enum.Material
local function rgb(r, g, b) return Color3.fromRGB(r, g, b) end
local old = set:FindFirstChild("Fair")
if old then old:Destroy() end
for _, p in ipairs(set.Props:GetChildren()) do
	if p:GetAttribute("Fair") then p:Destroy() end
end
for _, m in ipairs(set.Marks:GetChildren()) do
	if m.Name:sub(1, 3) == "FA_" then m:Destroy() end
end
local fair = Instance.new("Model")
fair.Name = "Fair"
fair.Parent = set

local function part(parent, name, size, cf, color, mat, extra)
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Color, p.Material = name, size, cf, color, mat or M.SmoothPlastic
	p.Anchored, p.CanCollide, p.TopSurface, p.BottomSurface = true, false, Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	for k, v in pairs(extra or {}) do p[k] = v end
	p.Parent = parent
	return p
end
local function at(x, y, z) return CFrame.new(FO + Vector3.new(x, y, z)) end
local function cyl(parent, name, h, d, cf, color, mat, extra)   -- Achse senkrecht
	local p = part(parent, name, Vector3.new(h, d, d), cf * CFrame.Angles(0, 0, math.rad(90)), color, mat, extra)
	p.Shape = Enum.PartType.Cylinder
	return p
end
local function ball(parent, name, size, cf, color, mat, extra)
	local s = typeof(size) == "number" and Vector3.new(size, size, size) or size
	local p = part(parent, name, s, cf, color, mat, extra)
	p.Shape = Enum.PartType.Ball
	if typeof(size) ~= "number" then
		p.Shape = Enum.PartType.Block
		local m = Instance.new("SpecialMesh")
		m.MeshType = Enum.MeshType.Sphere
		m.Parent = p
	end
	return p
end
local function prop(name, hidden)
	local m = Instance.new("Model")
	m.Name = name
	m:SetAttribute("Fair", true)
	if hidden then m:SetAttribute("Hidden", true) end
	m.Parent = set.Props
	return m
end
local function hide(m)
	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("BasePart") then d:SetAttribute("BaseT", d.Transparency) d.Transparency = 1 end
		if d:IsA("SurfaceGui") then d.Enabled = false end
		if d:IsA("Light") then d.Enabled = false end
	end
end
local function light(p, kind, color, bright, range, extra)
	local l = Instance.new(kind)
	-- im Spieltest (Future-Licht) sind Lampen viel heller als in der Bearbeiten-Ansicht: alles auf 30 %
	l.Color, l.Brightness, l.Range = color, bright * 0.3, range
	for k, v in pairs(extra or {}) do l[k] = v end
	l.Parent = p
	return l
end
local function sign(p, face, text, color, font, stroke)
	local g = Instance.new("SurfaceGui")
	g.Face = face
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 60
	g.LightInfluence = 0
	g.Parent = p
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = 1
	t.Text = text
	t.TextColor3 = color
	t.TextScaled = true
	t.Font = font or Enum.Font.LuckiestGuy
	t.Parent = g
	if stroke then
		local s = Instance.new("UIStroke")
		s.Thickness = 5
		s.Color = stroke
		s.Parent = t
	end
	return t
end

local RED, WHITE, YEL, WOOD, DARK = rgb(214, 44, 48), rgb(246, 242, 232), rgb(255, 206, 64), rgb(142, 92, 56), rgb(54, 40, 44)
local METAL = rgb(170, 176, 186)
local BULBS = {rgb(255, 200, 40), rgb(255, 60, 50), rgb(40, 200, 255), rgb(70, 240, 60), rgb(255, 70, 220)}   -- satt, sonst leuchten sie weiss aus

-- Boden und Himmel -------------------------------------------------------------------------------------------
local Lighting = game:GetService("Lighting")
local atm = Lighting:FindFirstChildOfClass("Atmosphere") or Instance.new("Atmosphere")
atm.Density, atm.Offset, atm.Color, atm.Decay, atm.Glare, atm.Haze = 0.3, 0.25, rgb(199, 206, 214), rgb(106, 118, 134), 0, 1.1   -- Tag
atm.Parent = Lighting
if not workspace:FindFirstChild("FairScenery") then
	part(fair, "Ground", Vector3.new(420, 1, 420), at(0, -0.5, 0), rgb(58, 60, 78), M.Asphalt)
	part(fair, "Path", Vector3.new(26, 0.06, 200), at(0, 0.03, -60), rgb(86, 78, 100), M.Slate)
end
for i = -3, 3 do
	part(fair, "Confetti", Vector3.new(0.5, 0.02, 0.3), at(i * 1.7 + 0.4, 0.07, 2.2 + (i % 3) * 0.9) * CFrame.Angles(0, i, 0), BULBS[(i % 5) + 1])
end

-- Lichterkette zwischen zwei Punkten
local function chain(a, b, n, sag)
	for i = 0, n do
		local k = i / n
		local p = a:Lerp(b, k) - Vector3.new(0, math.sin(k * math.pi) * sag, 0)
		ball(fair, "Bulb", 0.55, CFrame.new(FO + p), BULBS[(i % #BULBS) + 1], M.Neon, {CastShadow = false})
	end
	local mid = a:Lerp(b, 0.5) - Vector3.new(0, sag * 0.6, 0)
	part(fair, "Wire", Vector3.new(0.06, 0.06, (b - a).Magnitude), CFrame.lookAt(FO + mid, FO + b - Vector3.new(0, sag * 0.6, 0)), rgb(30, 30, 36), nil, {CastShadow = false})
end
local function pole(x, z, h)
	cyl(fair, "Pole", h, 0.5, at(x, h / 2, z), rgb(70, 70, 84), M.Metal)
	local b = ball(fair, "Lamp", 1.0, at(x, h + 0.5, z), rgb(255, 200, 110), M.Neon)
	light(b, "PointLight", rgb(255, 214, 150), 0.7, 30)
end

-- Die Bude ---------------------------------------------------------------------------------------------------
local booth = Instance.new("Model")
booth.Name = "Booth"
booth.Parent = fair
part(booth, "Floor", Vector3.new(15.4, 0.2, 6.2), at(0, 0.1, 8.3), rgb(120, 82, 56), M.WoodPlanks)
-- Theke: Platte + gestreifte Front (rot/weiss), rechts (bei +X) und hinten zu, links (bei -X) offen fuer die Pedal-Kamera
part(booth, "CounterTop", Vector3.new(14.6, 0.35, 1.4), at(0, 2.85, 6.6), rgb(196, 150, 104), M.Wood)
part(booth, "CounterEdge", Vector3.new(14.7, 0.2, 0.2), at(0, 2.95, 5.88), YEL)
for i = 0, 13 do
	part(booth, "FrontStripe", Vector3.new(1.04, 2.7, 0.25), at(-6.76 + i * 1.04, 1.35, 6.0), (i % 2 == 0) and RED or WHITE)
end
part(booth, "SideR", Vector3.new(0.25, 2.7, 5.0), at(7.2, 1.35, 8.4), RED)
for _, c in ipairs({{-7.3, 5.9}, {7.3, 5.9}, {-7.3, 10.9}, {7.3, 10.9}}) do
	cyl(booth, "Post", 11.2, 0.6, at(c[1], 5.6, c[2]), WHITE)
	for k = 0, 4 do
		cyl(booth, "PostBand", 0.5, 0.66, at(c[1], 1.3 + k * 2.2, c[2]), RED)
	end
end
-- Dach: gestreifte Markise, vorn Zackenkante
for i = 0, 15 do
	local col = (i % 2 == 0) and RED or WHITE
	part(booth, "Roof", Vector3.new(0.98, 0.3, 6.6), at(-7.35 + i * 0.98, 11.5, 8.4) * CFrame.Angles(math.rad(-6), 0, 0), col, M.Fabric)
	part(booth, "Valance", Vector3.new(0.98, 0.9, 0.12), at(-7.35 + i * 0.98, 10.75, 5.1), col, M.Fabric)
	ball(booth, "ValanceTip", 0.5, at(-7.35 + i * 0.98, 10.25, 5.1), col)
end
-- grosses Schild mit Gluehbirnen
local board = part(booth, "SignBoard", Vector3.new(13.6, 3.2, 0.4), at(0, 13.6, 5.3), rgb(150, 24, 34))
sign(board, Enum.NormalId.Front, "SHOCK TOWER", YEL, Enum.Font.LuckiestGuy, rgb(60, 10, 10))
part(booth, "SignFrame", Vector3.new(14.2, 3.8, 0.3), at(0, 13.6, 5.45), YEL)
for i = 0, 14 do
	for _, y in ipairs({11.95, 15.25}) do
		local b = ball(booth, "SignBulb", 0.5, at(-6.65 + i * 0.95, y, 5.15), BULBS[1], M.Neon, {CastShadow = false})
		if i % 5 == 2 then light(b, "PointLight", rgb(255, 210, 130), 0.5, 16) end
	end
end
ball(booth, "Bolt", Vector3.new(1.2, 1.9, 0.3), at(7.4, 13.6, 5.1), YEL, M.Neon)
ball(booth, "Bolt", Vector3.new(1.2, 1.9, 0.3), at(-7.4, 13.6, 5.1), YEL, M.Neon)
local rules = part(booth, "Rules", Vector3.new(4.6, 1.5, 0.12), at(4.3, 1.5, 5.84), YEL)
sign(rules, Enum.NormalId.Front, "HOLD 10 SECONDS\nWIN THE BEAR!  $1", rgb(150, 24, 34), Enum.Font.LuckiestGuy)
-- Licht in der Bude und von vorn auf die Figuren (warm), damit Gesichter bei Nacht hell bleiben
for _, x in ipairs({-4.5, 0, 4.5}) do
	local l = ball(booth, "BoothLamp", 0.7, at(x, 10.6, 8.0), rgb(255, 232, 170), M.Neon)
	light(l, "PointLight", rgb(255, 220, 160), 1.0, 22)
end
local front = part(booth, "FrontLight", Vector3.new(0.4, 0.4, 0.4), at(0, 9.5, -1.5), DARK, nil, {Transparency = 1})
light(front, "SpotLight", rgb(255, 232, 200), 0.9, 34, {Angle = 80, Face = Enum.NormalId.Bottom})
local fill = part(booth, "FillLight", Vector3.new(0.4, 0.4, 0.4), at(0, 5.5, 1.5), DARK, nil, {Transparency = 1})
light(fill, "PointLight", rgb(255, 226, 196), 0.6, 20, {Shadows = false})
local under = part(booth, "UnderLight", Vector3.new(0.3, 0.3, 0.3), at(-2.4, 1.7, 7.9), DARK, nil, {Transparency = 1})
light(under, "PointLight", rgb(255, 214, 160), 1.3, 9, {Shadows = false})

-- Preiswand hinten: roter Vorhang, drei Regalbretter voller Teddys
part(booth, "BackWall", Vector3.new(14.6, 10.4, 0.3), at(0, 5.3, 11.0), rgb(120, 26, 40), M.Fabric)
for i = 0, 6 do
	part(booth, "Curtain", Vector3.new(0.5, 10.4, 0.2), at(-6.3 + i * 2.1, 5.3, 10.8), rgb(150, 34, 48), M.Fabric)
end
local function teddy(parent, cf, s, color, bow)
	local dark = color:Lerp(rgb(0, 0, 0), 0.25)
	local lightc = color:Lerp(rgb(255, 255, 255), 0.45)
	ball(parent, "Body", Vector3.new(1.0, 1.15, 0.9) * s, cf * CFrame.new(0, 0.55 * s, 0), color, M.Fabric)
	ball(parent, "Belly", Vector3.new(0.62, 0.7, 0.3) * s, cf * CFrame.new(0, 0.5 * s, -0.36 * s), lightc, M.Fabric)
	ball(parent, "Head", 0.85 * s, cf * CFrame.new(0, 1.4 * s, 0), color, M.Fabric)
	ball(parent, "Snout", Vector3.new(0.42, 0.34, 0.3) * s, cf * CFrame.new(0, 1.3 * s, -0.36 * s), lightc, M.Fabric)
	ball(parent, "Nose", 0.14 * s, cf * CFrame.new(0, 1.38 * s, -0.5 * s), rgb(40, 28, 26))
	for _, sx in ipairs({-1, 1}) do
		ball(parent, "Ear", 0.34 * s, cf * CFrame.new(sx * 0.33 * s, 1.78 * s, 0), color, M.Fabric)
		ball(parent, "EarIn", 0.2 * s, cf * CFrame.new(sx * 0.33 * s, 1.78 * s, -0.1 * s), lightc, M.Fabric)
		ball(parent, "Eye", 0.12 * s, cf * CFrame.new(sx * 0.17 * s, 1.52 * s, -0.36 * s), rgb(30, 22, 22))
		ball(parent, "Arm", Vector3.new(0.34, 0.7, 0.34) * s, cf * CFrame.new(sx * 0.58 * s, 0.75 * s, -0.1 * s) * CFrame.Angles(0, 0, math.rad(sx * 28)), dark, M.Fabric)
		ball(parent, "Leg", Vector3.new(0.42, 0.42, 0.7) * s, cf * CFrame.new(sx * 0.32 * s, 0.18 * s, -0.42 * s), dark, M.Fabric)
		ball(parent, "Paw", Vector3.new(0.26, 0.26, 0.1) * s, cf * CFrame.new(sx * 0.32 * s, 0.18 * s, -0.76 * s), lightc, M.Fabric)
	end
	if bow then
		ball(parent, "Bow", Vector3.new(0.5, 0.22, 0.16) * s, cf * CFrame.new(0, 1.0 * s, -0.4 * s), bow)
	end
end
local TED = {rgb(170, 112, 66), rgb(226, 176, 110), rgb(255, 170, 190), rgb(150, 200, 255), rgb(250, 240, 220), rgb(200, 150, 255)}
for row, y in ipairs({4.3, 6.2, 8.1}) do
	part(booth, "Shelf", Vector3.new(14.2, 0.2, 1.3), at(0, y, 10.25), WOOD, M.Wood)
	for i = 0, 8 do
		local x = -6.2 + i * 1.55
		-- Platz fuer den Stromturm (x 1.3..3.7) und den grossen Teddy (x -6.4..-3.4 ab der zweiten Reihe)
		local free = not (x > 1.9 and x < 4.9) and not (row >= 2 and x < -3.2)
		if free then
			teddy(booth, at(x, y + 0.1, 10.2), 0.85, TED[((i + row) % #TED) + 1], BULBS[((i + row * 2) % #BULBS) + 1])
		end
	end
end
local gp = part(booth, "GrandSign", Vector3.new(3.0, 0.7, 0.12), at(-4.9, 5.85, 9.56), YEL)
sign(gp, Enum.NormalId.Front, "GRAND PRIZE", rgb(150, 24, 34))
local big = prop("BigTeddy")                                -- der Hauptpreis (verschwindet, wenn Mia ihn bekommt)
teddy(big, at(-4.9, 6.3, 9.9), 2.1, rgb(176, 116, 68), RED)

-- Stromturm: Saeule mit Leuchtskala, Zeiger-Uhr, Sekunden-Anzeige, Kugel obendrauf
local tower = Instance.new("Model")
tower.Name = "Tower"
tower.Parent = booth
local TX, TZ = 3.4, 9.2
part(tower, "Base", Vector3.new(2.6, 1.0, 2.2), at(TX, 0.6, TZ), DARK, M.Metal)
part(tower, "Column", Vector3.new(2.2, 8.4, 1.8), at(TX, 5.3, TZ), rgb(60, 66, 92), M.Metal)
part(tower, "Trim", Vector3.new(2.4, 0.3, 2.0), at(TX, 9.6, TZ), YEL, M.Metal)
cyl(tower, "Neck", 0.8, 0.5, at(TX, 10.1, TZ), METAL, M.Metal)
local orb = ball(tower, "Orb", 1.3, at(TX, 10.9, TZ), rgb(140, 220, 255), M.Neon)
light(orb, "PointLight", rgb(140, 210, 255), 1.2, 14)
for i = 0, 6 do                                              -- Skala gruen -> rot
	local c = rgb(80 + i * 28, 230 - i * 28, 90)
	part(tower, "Meter" .. i, Vector3.new(0.5, 0.32, 0.1), at(TX + 0.7, 2.2 + i * 0.42, TZ - 0.93), c, M.Neon)
end
local dial = cyl(tower, "DialFace", 0.14, 1.9, at(TX - 0.15, 5.0, TZ - 0.96) * CFrame.Angles(math.rad(90), 0, 0), rgb(248, 244, 232))
part(tower, "DialRed", Vector3.new(0.9, 0.5, 0.05), at(TX - 0.6, 5.55, TZ - 1.05) * CFrame.Angles(0, 0, math.rad(-35)), RED, M.Neon)
ball(tower, "DialHub", 0.3, at(TX - 0.15, 5.0, TZ - 1.06), DARK, M.Metal)
-- drei Zeigerstellungen als Requisiten (Zeiger zeigt aus Kundensicht: unten links = aus, oben = Stufe 1, rot = voll)
local function needle(name, deg, hidden)
	local m = prop(name, hidden)
	local c = at(TX - 0.15, 5.0, TZ - 1.08) * CFrame.Angles(0, 0, math.rad(deg))
	part(m, "Needle", Vector3.new(0.16, 0.86, 0.06), c * CFrame.new(0, 0.4, 0), DARK)
	ball(m, "Knob", 0.26, c * CFrame.new(0, 0.86, 0), RED)
	if hidden then hide(m) end
end
needle("Dial1", -60, false)
needle("Dial2", 0, true)
needle("Dial3", 55, true)
needle("Dial4", 80, true)
-- Sekunden-Anzeige
local scr = part(tower, "Screen", Vector3.new(1.9, 1.3, 0.1), at(TX, 7.6, TZ - 0.93), rgb(20, 22, 30))
part(tower, "ScreenFrame", Vector3.new(2.1, 1.5, 0.08), at(TX, 7.6, TZ - 0.9), YEL, M.Metal)
for _, n in ipairs({"0", "1", "2", "3", "8", "9", "10"}) do
	local m = prop("Timer" .. n, n ~= "0")
	local p = part(m, "T", Vector3.new(1.8, 1.2, 0.05), at(TX, 7.6, TZ - 1.0), rgb(20, 22, 30), nil, {Transparency = 1})
	p:SetAttribute("BaseT", 1)
	sign(p, Enum.NormalId.Front, n, n == "10" and rgb(120, 255, 120) or rgb(255, 80, 70), Enum.Font.Arcade)
	if n ~= "0" then hide(m) end
end

-- Die zwei Griffe vorn an der Theke (Kundenseite), Kabel zum Turm
local HX, HY, HZ = 0.85, 3.75, 5.75
for _, sx in ipairs({-1, 1}) do
	cyl(booth, "HandleBase", 0.5, 0.5, at(sx * HX, 3.2, HZ + 0.25), DARK, M.Metal)
	part(booth, "HandleArm", Vector3.new(0.22, 0.22, 0.6), at(sx * HX, 3.3, HZ + 0.05), METAL, M.Metal)
	cyl(booth, "HandleGrip", 1.0, 0.34, at(sx * HX, HY, HZ), METAL, M.Metal, {Reflectance = 0.25})
	cyl(booth, "HandleRing", 0.14, 0.42, at(sx * HX, HY - 0.5, HZ), RED)
	ball(booth, "HandleTop", 0.46, at(sx * HX, HY + 0.6, HZ), YEL, M.Metal)
	part(booth, "Cable", Vector3.new(0.14, 0.14, 3.2), CFrame.lookAt(FO + Vector3.new(sx * HX + 0.6, 3.1, 7.4), FO + Vector3.new(TX, 3.1, TZ - 1)), rgb(30, 30, 34))
end
local glow = prop("HandleGlow", true)                       -- Griffe gluehen
for _, sx in ipairs({-1, 1}) do
	local g = cyl(glow, "G", 1.02, 0.4, at(sx * HX, HY, HZ), rgb(255, 120, 40), M.Neon)
	light(g, "PointLight", rgb(255, 130, 50), 0.6, 5)
end
hide(glow)
local function emitter(name, pos, tex, color, rate, life, speed, size, accel, spread, le)
	local m = prop(name)
	local p = part(m, "Src", Vector3.new(0.3, 0.3, 0.3), at(pos[1], pos[2], pos[3]), DARK, nil, {Transparency = 1})
	p:SetAttribute("BaseT", 1)
	local e = Instance.new("ParticleEmitter")
	e.Texture = tex
	e.Color = ColorSequence.new(color)
	e.Rate, e.Lifetime, e.Speed = rate, NumberRange.new(life[1], life[2]), NumberRange.new(speed[1], speed[2])
	e.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, size[1]), NumberSequenceKeypoint.new(1, size[2])})
	e.Transparency = NumberSequence.new({NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.7, 0.2), NumberSequenceKeypoint.new(1, 1)})
	e.Acceleration = accel
	e.SpreadAngle = Vector2.new(spread, spread)
	e.LightEmission = le
	e.Enabled = false
	e.Parent = p
	m.PrimaryPart = p
	return m, p
end
local SPARK, SMOKE = "rbxasset://textures/particles/sparkles_main.dds", "rbxasset://textures/particles/smoke_main.dds"
emitter("SparksL", {HX, HY, HZ}, SPARK, rgb(150, 220, 255), 42, {0.15, 0.4}, {5, 11}, {0.5, 0.05}, Vector3.new(0, -18, 0), 180, 1)
emitter("SparksR", {-HX, HY, HZ}, SPARK, rgb(150, 220, 255), 42, {0.15, 0.4}, {5, 11}, {0.5, 0.05}, Vector3.new(0, -18, 0), 180, 1)
emitter("HandSmoke", {0, HY + 0.3, HZ}, SMOKE, rgb(200, 200, 206), 5, {0.9, 1.5}, {1.4, 2.4}, {0.22, 0.85}, Vector3.new(0, 1.5, 0), 14, 0)
emitter("BoxSpark", {-2.5, 3.5, 9.1}, SPARK, rgb(170, 228, 255), 34, {0.15, 0.35}, {4, 9}, {0.4, 0.05}, Vector3.new(0, -16, 0), 180, 1)
emitter("PedalSpark", {-0.6, 0.6, 7.45}, SPARK, rgb(255, 230, 140), 30, {0.15, 0.35}, {3, 7}, {0.35, 0.05}, Vector3.new(0, -14, 0), 180, 1)
emitter("TowerSparks", {TX, 10.9, TZ}, SPARK, rgb(160, 225, 255), 55, {0.2, 0.5}, {8, 16}, {0.7, 0.05}, Vector3.new(0, -16, 0), 180, 1)

-- Pedal unter der Theke (Ricks Seite) mit rotem Kabel
part(booth, "PedalBase", Vector3.new(1.0, 0.16, 1.3), at(-0.6, 0.28, 7.45), DARK, M.Metal)
part(booth, "Pedal", Vector3.new(0.84, 0.14, 1.1), at(-0.6, 0.5, 7.45) * CFrame.Angles(math.rad(-14), 0, 0), RED, M.Metal)
part(booth, "PedalCable", Vector3.new(0.16, 0.16, 4.6), CFrame.lookAt(FO + Vector3.new(0.1, 0.3, 8.5), FO + Vector3.new(TX, 0.3, TZ)), RED)
-- Kasse aus Metall auf einem Hocker NEBEN Rick (hinter der Theke): seine linke Hand liegt darauf. Auf der Theke stand sie
-- jeder Kamera zum Helden im Weg.
part(booth, "CashStand", Vector3.new(1.3, 2.55, 1.0), at(-2.5, 1.375, 9.1), WOOD, M.Wood)
local BX, BZ = -2.5, 9.1
part(booth, "CashBox", Vector3.new(1.6, 0.75, 1.15), at(BX, 3.03, BZ), METAL, M.Metal, {Reflectance = 0.2})
part(booth, "CashLid", Vector3.new(1.6, 0.1, 1.15), at(BX, 3.78, BZ + 0.75) * CFrame.Angles(math.rad(-70), 0, 0), METAL, M.Metal, {Reflectance = 0.2})
part(booth, "CashLock", Vector3.new(0.3, 0.3, 0.06), at(BX, 3.03, BZ - 0.6), YEL, M.Metal)
local bills = prop("BoxMoney")                              -- Mias Geld in der Kasse
for i = 0, 4 do
	part(bills, "Bill", Vector3.new(0.9, 0.04, 0.42), at(BX - 0.2 + (i % 2) * 0.35, 3.43 + i * 0.04, BZ + 0.05 * i) * CFrame.Angles(0, math.rad(i * 23), 0), rgb(110, 190, 110))
end
local function bill(name, x, z, hidden)
	local m = prop(name, hidden)
	local b = part(m, "Bill", Vector3.new(1.5, 0.05, 0.72), at(x, 3.06, z), rgb(110, 190, 110))
	part(m, "Mark", Vector3.new(0.36, 0.06, 0.36), at(x, 3.065, z), rgb(70, 140, 80))
	part(m, "Rim", Vector3.new(1.1, 0.055, 0.46), at(x, 3.062, z), rgb(150, 215, 150))
	m.PrimaryPart = b
	if hidden then hide(m) end
end
bill("MiaDollar", -0.2, 6.5, false)
bill("Dollar", -0.25, 6.5, true)
local held = prop("Dollars", true)                          -- Bündel in der Hand (am Ende)
for i = 0, 3 do
	part(held, "Bill", Vector3.new(0.9, 0.04, 0.42), at(0, 30 + i * 0.04, 0) * CFrame.Angles(0, math.rad(i * 14), 0), rgb(110, 190, 110))
end
held.PrimaryPart = held:FindFirstChild("Bill")
hide(held)
-- Sparschwein (Mia haelt es)
local pig = prop("Piggy", true)
local pb = ball(pig, "Body", Vector3.new(1.0, 0.8, 0.75), at(0, 30, 6), rgb(255, 160, 190))
ball(pig, "Snout", Vector3.new(0.3, 0.3, 0.2), at(0.5, 30, 6), rgb(255, 130, 170))
for _, sz in ipairs({-1, 1}) do
	ball(pig, "Ear", 0.24, at(0.3, 30.42, 6 + sz * 0.22), rgb(255, 130, 170))
	ball(pig, "Eye", 0.09, at(0.43, 30.16, 6 + sz * 0.17), rgb(30, 22, 22))
	for _, sx in ipairs({-0.28, 0.28}) do
		cyl(pig, "Leg", 0.26, 0.2, at(sx, 29.55, 6 + sz * 0.2), rgb(255, 130, 170))
	end
end
part(pig, "Slot", Vector3.new(0.34, 0.03, 0.08), at(0, 30.4, 6), rgb(40, 28, 26))
pig.PrimaryPart = pb
hide(pig)

-- Rick: Strohhut, Schnurrbart, gestreifte Weste, Goldzahn, dazu Haare-zu-Berge und Leuchten fuer den Stromschlag
local hat = prop("Boater", true)
-- Wurzel ohne Drehung (ein Zylinder als Wurzel wuerde den Hut beim Aufsetzen auf die Seite kippen)
local hb = part(hat, "Root", Vector3.new(0.2, 0.1, 0.2), at(0, 30, 12), DARK, nil, {Transparency = 1})
hb:SetAttribute("BaseT", 1)
cyl(hat, "Brim", 0.1, 2.3, at(0, 30, 12), rgb(240, 214, 150))
cyl(hat, "Crown", 0.62, 1.45, at(0, 30.34, 12), rgb(240, 214, 150))
cyl(hat, "Band", 0.24, 1.5, at(0, 30.2, 12), RED)
hat.PrimaryPart = hb
hide(hat)
-- Schnurrbart: das Walross-Mesh aus dem Avatar-Shop (braun eingefaerbt), sitzt ueber der Oberlippe (Halte-Versatz im
-- Ablauf: 0, -0.08, -0.82 am Kopf). Die Wurzel "Mid" bleibt unsichtbar.
local st = prop("Stache", true)
local sb = part(st, "Mid", Vector3.new(0.3, 0.16, 0.12), at(0, 30, 14), rgb(40, 28, 24), nil, {Transparency = 1})
sb:SetAttribute("BaseT", 1)
local sh = part(st, "Hair", Vector3.new(1, 0.25, 0.25), at(0, 30, 14), rgb(40, 28, 24), nil, {CastShadow = false})
local shm = Instance.new("SpecialMesh")
shm.MeshType = Enum.MeshType.FileMesh
shm.MeshId = "rbxassetid://4021536616"
shm.TextureId = "http://www.roblox.com/asset/?id=4510672130"
shm.VertexColor = Vector3.new(0.75, 0.5, 0.32)
shm.Parent = sh
st.PrimaryPart = sb
hide(st)
local vest = prop("Vest", true)
local vb = part(vest, "Back", Vector3.new(2.5, 2.4, 0.12), at(0, 30, 16.68), RED)
for i = 0, 5 do
	if i ~= 2 and i ~= 3 then
		part(vest, "Front", Vector3.new(0.42, 2.4, 0.1), at(-1.05 + i * 0.42, 30, 15.34), (i % 2 == 0) and RED or WHITE)
	end
end
part(vest, "SideL", Vector3.new(0.1, 2.4, 1.4), at(-1.27, 30, 16.0), RED)
part(vest, "SideR", Vector3.new(0.1, 2.4, 1.4), at(1.27, 30, 16.0), RED)
-- Fliege: zwei schraege Fluegel und ein Knoten (eine schwarze Kugel sah aus wie ein Loch im Hals)
for _, sx in ipairs({-1, 1}) do
	part(vest, "BowWing", Vector3.new(0.26, 0.22, 0.08), at(sx * 0.15, 31.05, 15.3) * CFrame.Angles(0, 0, math.rad(sx * 14)), rgb(150, 22, 30))
end
part(vest, "BowKnot", Vector3.new(0.1, 0.12, 0.11), at(0, 31.05, 15.29), rgb(110, 14, 22))
vest.PrimaryPart = vb
hide(vest)
local tooth = prop("GoldTooth", true)
-- Goldzahn in der oberen Zahnreihe, links von ihm (Halte-Versatz -0.09, -0.2, -0.67): steckt im Mund, man sieht ihn,
-- sobald er die Zaehne zeigt
local tb = part(tooth, "Tooth", Vector3.new(0.09, 0.085, 0.04), at(0, 30, 18), rgb(255, 196, 40), M.Metal, {Reflectance = 0.25, CastShadow = false})
tooth.PrimaryPart = tb
hide(tooth)
local tglow = prop("ToothGlow", true)
-- "lit up like a light bulb": goldenes Leuchten genau am Zahn, warmes Licht nur aufs Gesicht, ein paar Funkel
local tg = ball(tglow, "Glow", 0.17, at(0, 30, 19), rgb(255, 200, 60), M.Neon, {CastShadow = false})
light(tg, "PointLight", rgb(255, 200, 70), 2.5, 3.5)
local tse = Instance.new("ParticleEmitter")
tse.Name = "ToothSparkle"
tse.Texture = SPARK
tse.Color = ColorSequence.new(rgb(255, 215, 90))
tse.LightEmission = 1
tse.Rate, tse.Lifetime, tse.Speed = 24, NumberRange.new(0.25, 0.45), NumberRange.new(1.2, 2.4)
tse.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.4), NumberSequenceKeypoint.new(1, 0)})
tse.SpreadAngle = Vector2.new(180, 180)
tse.Enabled = false
tse.Parent = tg
tglow.PrimaryPart = tg
hide(tglow)
local hair = prop("HairUp", true)                           -- Haare zu Berge
local hbase = ball(hair, "Base", Vector3.new(1.3, 0.5, 1.3), at(0, 30, 21), rgb(40, 28, 24))
for i = 0, 8 do
	local a = i / 9 * math.pi * 2
	local r = (i == 8) and 0 or 0.38
	part(hair, "Spike", Vector3.new(0.2, 1.5 + (i % 3) * 0.25, 0.2), at(math.cos(a) * r, 30.85, 21 + math.sin(a) * r) * CFrame.Angles(math.sin(a) * 0.3 * (r > 0 and 1 or 0), 0, -math.cos(a) * 0.3 * (r > 0 and 1 or 0)), rgb(40, 28, 24))
end
hair.PrimaryPart = hbase
hide(hair)
local zap = prop("RickZap", true)                           -- Leuchten + Funken um Rick (haengt an seinem Rumpf)
local zb = ball(zap, "Aura", Vector3.new(1, 1, 1), at(0, 30, 24), rgb(150, 220, 255), nil, {Transparency = 1})
zb:SetAttribute("BaseT", 1)
light(zb, "PointLight", rgb(150, 215, 255), 0.8, 9)
local ze = Instance.new("ParticleEmitter")
ze.Texture = SPARK
ze.Color = ColorSequence.new(rgb(170, 228, 255))
ze.Rate, ze.Lifetime, ze.Speed = 70, NumberRange.new(0.2, 0.45), NumberRange.new(6, 13)
ze.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.7), NumberSequenceKeypoint.new(1, 0.05)})
ze.SpreadAngle = Vector2.new(180, 180)
ze.LightEmission = 1
ze.Enabled = false
ze.Parent = zb
zap.PrimaryPart = zb
hide(zap)
-- Blitz vom Griff durch den Helden zu Rick (zackige Neon-Linie, ein/aus)
local function bolt(name, pts, w)
	local m = prop(name, true)
	for i = 1, #pts - 1 do
		local a, b = FO + pts[i], FO + pts[i + 1]
		part(m, "Seg", Vector3.new(w, w, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), rgb(190, 235, 255), M.Neon, {CastShadow = false})
	end
	local l = part(m, "L", Vector3.new(0.2, 0.2, 0.2), CFrame.new(FO + pts[math.ceil(#pts / 2)]), DARK, nil, {Transparency = 1})
	l:SetAttribute("BaseT", 1)
	light(l, "PointLight", rgb(160, 220, 255), 0.5, 7)
	hide(m)
end
local V3 = Vector3.new
-- Weg des Stroms: Turmkugel -> +X-Griff -> durch den Helden -> Handschlag -> Rick -> seine Hand auf der Metallkasse / Boden
bolt("BoltA", {V3(TX, 10.9, TZ), V3(2.6, 8.7, 8.0), V3(2.0, 6.7, 7.1), V3(1.4, 5.1, 6.3), V3(HX, HY + 0.6, HZ)}, 0.2)
bolt("BoltB", {V3(HX, HY + 0.2, HZ), V3(0.5, 4.5, 5.2), V3(-0.3, 4.1, 5.1), V3(-0.7, 4.5, 5.7), V3(0, 4.1, 6.5), V3(0.8, 4.8, 7.1), V3(0.3, 5.3, 7.6)}, 0.18)
bolt("BoltC", {V3(-0.4, 5.5, 7.7), V3(-1.3, 4.9, 7.8), V3(-1.9, 4.4, 8.6), V3(-2.4, 3.5, 8.9)}, 0.16)
bolt("BoltD", {V3(-0.1, 3.6, 8.1), V3(0.4, 2.4, 8.3), V3(-0.5, 1.2, 8.0), V3(-0.1, 0.2, 8.3)}, 0.16)

-- grosser Teddy fuer Mias Arme, fallende Teddys, der Haufen ueber Rick
local bigHeld = prop("BigTeddyHeld", true)
teddy(bigHeld, at(0, 40, 0), 1.35, rgb(176, 116, 68), RED)
bigHeld.PrimaryPart = bigHeld:FindFirstChild("Body")
hide(bigHeld)
for i = 1, 6 do
	local m = prop("TeddyFall" .. i, true)
	teddy(m, at(-2.2 + i * 0.6, 12.5 + (i % 3) * 0.8, 9.6 - (i % 2) * 0.7) * CFrame.Angles(i, i * 2, i * 0.7), 0.95, TED[(i % #TED) + 1], BULBS[(i % #BULBS) + 1])
	m.PrimaryPart = m:FindFirstChild("Body")
	hide(m)
end
local pile = prop("TeddyPile", true)
for i = 0, 10 do
	local a = i * 1.7
	teddy(pile, at(-0.1 + math.cos(a) * (0.4 + (i % 4) * 0.4), 0.25 + (i % 3) * 0.75, 9.3 + math.sin(a) * 0.6) * CFrame.Angles(a, a * 1.3, a * 0.6), 0.95, TED[(i % #TED) + 1], BULBS[(i % #BULBS) + 1])
end
for _, sx in ipairs({-0.45, 0.45}) do                       -- nur seine Stiefel gucken raus
	part(pile, "Boot", Vector3.new(0.6, 1.3, 0.75), at(-0.1 + sx, 0.75, 8.2) * CFrame.Angles(math.rad(-80), 0, math.rad(sx * 20)), rgb(60, 40, 30))
	part(pile, "Sole", Vector3.new(0.62, 0.14, 0.8), at(-0.1 + sx, 0.78, 7.55) * CFrame.Angles(math.rad(-80), 0, math.rad(sx * 20)), rgb(30, 24, 22))
end
pile.PrimaryPart = pile:FindFirstChild("Body")
hide(pile)

-- Eigene Kulisse nur, wenn im Place keine fertige liegt (workspace.FairScenery: Terrain-Rasen + Creator-Store-Modelle)
local SCENERY = workspace:FindFirstChild("FairScenery")
if not SCENERY then
-- Hintergrund hinter der Bude (+Z): Riesenrad, Zelte, Buden -----------------------------------------------------
local wheel = Instance.new("Model")
wheel.Name = "FerrisWheel"
wheel.Parent = fair
local WC, WR = Vector3.new(34, 30, 86), 24
for i = 0, 35 do
	local a = i / 36 * math.pi * 2
	local p = WC + Vector3.new(math.cos(a) * WR, math.sin(a) * WR, 0)
	part(wheel, "Rim", Vector3.new(4.4, 0.7, 0.7), CFrame.new(FO + p) * CFrame.Angles(0, 0, a + math.pi / 2), BULBS[(i % #BULBS) + 1], M.Neon, {CastShadow = false})
	if i % 3 == 0 then
		part(wheel, "Spoke", Vector3.new(WR, 0.35, 0.35), CFrame.new(FO + WC + Vector3.new(math.cos(a) * WR / 2, math.sin(a) * WR / 2, 0)) * CFrame.Angles(0, 0, a), rgb(210, 210, 230), M.Neon, {CastShadow = false})
		part(wheel, "Cabin", Vector3.new(3.4, 3.0, 2.6), CFrame.new(FO + p - Vector3.new(0, 2.6, 0)), BULBS[((i / 3) % #BULBS) + 1], M.SmoothPlastic)
	end
end
ball(wheel, "Hub", 4, CFrame.new(FO + WC), YEL, M.Neon)
for _, sx in ipairs({-1, 1}) do
	part(wheel, "Leg", Vector3.new(1.4, 34, 1.4), CFrame.new(FO + WC + Vector3.new(sx * 9, -15.5, 0)) * CFrame.Angles(0, 0, math.rad(sx * 17)), rgb(90, 92, 120), M.Metal)
end
local function tent(x, z, r, h, c1, c2)
	cyl(fair, "TentWall", h * 0.45, r * 2, at(x, h * 0.225, z), c2, M.Fabric)
	for i = 0, 7 do
		local k = i / 8
		cyl(fair, "TentRoof", h * 0.07, r * 2.15 * (1 - k) + 0.6, at(x, h * 0.45 + h * 0.07 * i + h * 0.035, z), (i % 2 == 0) and c1 or c2, M.Fabric)
	end
	cyl(fair, "TentPole", 3, 0.3, at(x, h * 1.01 + 1.5, z), WHITE)
	part(fair, "Flag", Vector3.new(2.4, 1.2, 0.1), at(x + 1.2, h * 1.01 + 2.4, z), YEL, M.Fabric)
	local l = ball(fair, "TentGlow", 1.2, at(x, h * 0.3, z - r - 0.6), rgb(255, 214, 140), M.Neon)
	light(l, "PointLight", rgb(255, 200, 140), 1.0, 30)
end
tent(-36, 62, 17, 30, RED, WHITE)
tent(-74, 30, 12, 22, rgb(60, 110, 220), WHITE)
tent(76, 40, 12, 22, rgb(250, 190, 60), WHITE)
local function stall(x, z, yaw, c1, text, tc)
	local cf = at(x, 0, z) * CFrame.Angles(0, math.rad(yaw), 0)
	part(fair, "StallBody", Vector3.new(11, 3, 5), cf * CFrame.new(0, 1.5, 0), c1)
	part(fair, "StallBack", Vector3.new(11, 9, 0.4), cf * CFrame.new(0, 4.5, 2.4), c1:Lerp(rgb(0, 0, 0), 0.35))
	for i = 0, 10 do
		part(fair, "StallRoof", Vector3.new(1.0, 0.3, 6.4), cf * CFrame.new(-5 + i, 9.3, 0) * CFrame.Angles(math.rad(-8), 0, 0), (i % 2 == 0) and c1 or WHITE, M.Fabric)
	end
	local b = part(fair, "StallSign", Vector3.new(9, 2, 0.3), cf * CFrame.new(0, 11, -2.6), tc)
	sign(b, Enum.NormalId.Front, text, WHITE, Enum.Font.LuckiestGuy, rgb(30, 20, 40))
	for i = 0, 8 do
		ball(fair, "StallBulb", 0.5, cf * CFrame.new(-4.4 + i * 1.1, 9.85, -2.75), BULBS[(i % #BULBS) + 1], M.Neon, {CastShadow = false})
	end
	local l = part(fair, "StallLight", Vector3.new(0.3, 0.3, 0.3), cf * CFrame.new(0, 7, -1), DARK, nil, {Transparency = 1})
	light(l, "PointLight", rgb(255, 214, 160), 1.2, 26)
end
stall(-22, 12, 0, rgb(60, 150, 220), "RING TOSS", rgb(40, 90, 170))
stall(22, 12, 0, rgb(120, 200, 90), "DUCK POND", rgb(60, 130, 60))
stall(-46, 14, 0, rgb(250, 160, 60), "POPCORN", rgb(200, 90, 30))
stall(46, 14, 0, rgb(230, 110, 200), "COTTON CANDY", rgb(160, 60, 140))
-- gegenueber (-Z, hinter der Kundschaft): Bude an Bude, Karussell
stall(-30, -40, 180, rgb(230, 80, 90), "HOT DOGS", rgb(160, 40, 50))
stall(-8, -44, 180, rgb(250, 200, 70), "LEMONADE", rgb(200, 140, 30))
stall(14, -44, 180, rgb(90, 190, 200), "BALLOON POP", rgb(40, 120, 130))
stall(36, -40, 180, rgb(170, 120, 240), "PRIZES", rgb(100, 60, 170))
local CX, CZ = -58, -18
cyl(fair, "CarBase", 1.2, 26, at(CX, 0.6, CZ), rgb(240, 220, 150))
cyl(fair, "CarCore", 12, 5, at(CX, 7, CZ), RED)
for i = 0, 7 do
	local k = i / 8
	cyl(fair, "CarRoof", 1.0, 30 * (1 - k) + 1, at(CX, 13 + i, CZ), (i % 2 == 0) and rgb(250, 200, 70) or RED, M.Fabric)
end
for i = 0, 9 do
	local a = i / 10 * math.pi * 2
	cyl(fair, "CarPole", 12, 0.3, at(CX + math.cos(a) * 10.5, 7, CZ + math.sin(a) * 10.5), YEL, M.Metal)
	ball(fair, "CarHorse", Vector3.new(2.6, 1.6, 1.0), at(CX + math.cos(a) * 10.5, 3.6 + (i % 2) * 1.4, CZ + math.sin(a) * 10.5) * CFrame.Angles(0, -a, 0), WHITE)
	ball(fair, "CarBulb", 0.7, at(CX + math.cos(a) * 14.2, 12.6, CZ + math.sin(a) * 14.2), BULBS[(i % #BULBS) + 1], M.Neon, {CastShadow = false})
end
local cl = part(fair, "CarLight", Vector3.new(0.3, 0.3, 0.3), at(CX, 9, CZ), DARK, nil, {Transparency = 1})
light(cl, "PointLight", rgb(255, 214, 160), 1.6, 40)
-- Laternen und Lichterketten ueber dem Weg
for _, z in ipairs({-52, -26, 0}) do
	pole(-13, z, 13)
	pole(13, z, 13)
	chain(V3(-13, 13.5, z), V3(13, 13.5, z), 14, 2.2)
end
chain(V3(-13, 13.5, -26), V3(-7.3, 11.4, 5.9), 16, 2.0)
chain(V3(13, 13.5, -26), V3(7.3, 11.4, 5.9), 16, 2.0)
chain(V3(-13, 13.5, -52), V3(-13, 13.5, -26), 12, 1.6)
chain(V3(13, 13.5, -52), V3(13, 13.5, -26), 12, 1.6)
chain(V3(-7.3, 11.4, 10.9), V3(-22, 9.5, 12), 9, 1.2)
chain(V3(7.3, 11.4, 10.9), V3(22, 9.5, 12), 9, 1.2)

end
-- Marken -------------------------------------------------------------------------------------------------------
local function mark(name, x, y, z, yaw)
	local m = Instance.new("Part")
	m.Name, m.Size, m.Transparency = name, Vector3.new(0.4, 0.4, 0.4), 1
	m.CFrame = at(x, y, z) * CFrame.Angles(0, math.rad(yaw or 0), 0)
	m.Anchored, m.CanCollide, m.CanQuery = true, false, false
	m.Parent = set.Marks
end
-- Aufstellung "von der Seite": Kunde und Rick stehen sich an den Griffen gegenueber (gleiches x), die Hauptkamera schaut
-- von -X die Theke entlang - Haende an den Griffen, Pedal unter der Theke und Handschlag sind so im Profil zu sehen.
-- Die -X-Seite vor und in der Bude bleibt frei (Kamerakorridor); Mia und die Zuschauer stehen bei +X.
mark("FA_Off", 0, -40, -90, 0)
mark("FA_Rick", -0.1, 0, 8.1, 0)                -- hinter den Griffen, rechte Hand auf der Kasse
mark("FA_RickWall", -0.1, 0.9, 9.25, 0)         -- in die Preiswand geflogen
mark("FA_Hero", 0, 0, 4.6, 180)                 -- an den Griffen
mark("FA_HeroWait", 2.5, 0, 2.6, 180)           -- hinter Mia (Anfang)
mark("FA_HeroHug", 1.9, 0, 3.0, 8)              -- vor der Bude, zur Kamera (weg von der Bude)
mark("FA_HeroBack", 1.9, 0, 3.0, 180)           -- vor der Bude, schaut zu Rick
mark("FA_HeroLean", 0, 0, 5.1, 180)             -- am Ende ueber die Theke gebeugt
mark("FA_HeroBox", -3.9, 0, 9.1, -90)           -- hinter der Theke an der Kasse
mark("FA_HeroBox2", -3.6, 0, 8.3, 0)            -- zeigt das Geld
mark("FA_HeroGive", 1.9, 0, 3.0, 8)
mark("FA_HeroEnd", 0.9, 0, -0.5, 0)             -- geht mit Mia weg (zur Kamera)
mark("FA_Mia", 0, 0, 4.95, 180)                 -- an den Griffen
mark("FA_MiaHit", 0, 0, 3.4, 180)               -- vom Strom zurueckgeworfen
mark("FA_MiaLook", 0.6, 0, 3.3, 180)            -- neben dem Bruder, schaut zur Bude
mark("FA_MiaTurn", 0.3, 0, 2.6, 0)              -- dreht sich weg von der Bude (zur Kamera)
mark("FA_MiaHug", 1.2, 0, 2.75, -90)            -- am Bruder
mark("FA_MiaWatch", 4.4, 0, 3.4, 150)           -- schaut zu, waehrend der Bruder an den Griffen steht (neben ihm, nicht vor der Kamera)
mark("FA_MiaTeddy", 0.4, 0, 2.6, 0)             -- bekommt den Baeren
mark("FA_MiaEnd", -0.7, 0, -0.3, 0)
mark("FA_Boy", 0, 0, 4.9, 180)                  -- anderes Kind an den Griffen
mark("FA_BoyHit", 0, 0, 3.5, 180)
for i, c in ipairs({{3.6, 0.0, 190}, {5.6, 2.0, 200}, {0.4, 0.6, 180}, {2.3, 0.2, 185}, {-1.4, -0.8, 175}, {4.0, 0.4, 195},
	{0.9, -1.9, 180}, {-0.9, -2.8, 178}, {2.9, -2.3, 188}, {6.6, 4.4, 215}}) do
	mark("FA_C" .. i, c[1], 0, c[2], c[3])
end
-- Anfang: Besucher schlendern rundherum; NICHT bei -X neben der Bude (dort stehen die Seitenkameras)
for i, c in ipairs({{-15, -6, 110}, {9.8, 1.5, 210}, {-8.6, -5.5, 120}, {8.4, -4.5, 240}, {-11.5, -11, 90}, {11.8, -10, 270},
	{-9.2, -16, 60}, {9.6, -16, 300}, {-17, -12, 100}, {12.4, 7, 200}}) do
	mark("FA_S" .. i, c[1], 0, c[2], c[3])
end
-- Schluss: die Schlange steht jubelnd HINTER den beiden (zwischen ihnen und der Bude), die Kamera davor bleibt frei
for i, c in ipairs({{-4.4, 2.4, 10}, {-3.4, 1.2, 5}, {2.6, 3.4, -5}, {4.2, 2.2, -10}, {5.6, 3.8, -15}, {-5.6, 1.8, 15},
	{1.0, 4.2, 0}, {-1.8, 3.0, 5}, {6.8, 2.0, -20}, {-7.0, 2.2, 20}}) do
	mark("FA_E" .. i, c[1], 0, c[2], c[3])
end
return "Rummel gebaut: " .. #fair:GetDescendants() .. " Teile, " .. #set.Marks:GetChildren() .. " Marken"
