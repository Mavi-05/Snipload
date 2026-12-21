-- Weihnachts-Wohnzimmer (Story "christmas-ring"): Esstisch mit Truthahn, Kamin mit Struempfen, geschmueckter Baum mit
-- Geschenken, Sofa mit dem Rucksack, Beistelltisch mit Omas Handtasche, Fenster mit Schnee draussen.
-- Haengt (wie alle Sets) im Modell "StorySet_Kitchen", weil der Regisseur (StoryKit) Marken und Requisiten dort sucht.
-- Eigener Ursprung XO; Hauptblick der Kamera nach +Z (Norden): dort Kamin, Fenster, Baum (Nordwest-Ecke).
-- Sitzordnung: Nordseite (schaut nach -Z zur Kamera) von West nach Ost Onkel Joe, Mama, Held; Brad am Westende
-- (schaut nach +X), Oma am Ostende (schaut nach -X). Die Suedseite des Tisches bleibt frei (Kamera wie im Sitcom-Set).
-- Creator-Store-Modelle liegen (ohne Skripte) in ServerStorage.XmasAssets und werden hier hineinkopiert.
local SS = game:GetService("ServerStorage")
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
local XO = Vector3.new(400, 0, 600)
local M = Enum.Material
local function rgb(r, g, b) return Color3.fromRGB(r, g, b) end
local old = set:FindFirstChild("Xmas")
if old then old:Destroy() end
for _, p in ipairs(set.Props:GetChildren()) do
	if p:GetAttribute("Xmas") then p:Destroy() end
end
for _, m in ipairs(set.Marks:GetChildren()) do
	if m.Name:sub(1, 3) == "XM_" then m:Destroy() end
end
local room = Instance.new("Model")
room.Name = "Xmas"
room.Parent = set
local ASSETS = SS:FindFirstChild("XmasAssets")

local function part(parent, name, size, cf, color, mat, extra)
	local p = Instance.new("Part")
	p.Name, p.Size, p.CFrame, p.Color, p.Material = name, size, cf, color, mat or M.SmoothPlastic
	p.Anchored, p.CanCollide, p.TopSurface, p.BottomSurface = true, false, Enum.SurfaceType.Smooth, Enum.SurfaceType.Smooth
	p.CastShadow = true
	for k, v in pairs(extra or {}) do p[k] = v end
	p.Parent = parent
	return p
end
local function at(x, y, z) return CFrame.new(XO + Vector3.new(x, y, z)) end
local function V3(x, y, z) return XO + Vector3.new(x, y, z) end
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
local function wedge(parent, name, size, cf, color, mat)
	local p = Instance.new("WedgePart")
	p.Name, p.Size, p.CFrame, p.Color, p.Material = name, size, cf, color, mat or M.SmoothPlastic
	p.Anchored, p.CanCollide = true, false
	p.Parent = parent
	return p
end
local function prop(name, hidden)
	local m = Instance.new("Model")
	m.Name = name
	m:SetAttribute("Xmas", true)
	if hidden then m:SetAttribute("Hidden", true) end
	m.Parent = set.Props
	return m
end
local function light(p, kind, color, bright, range, extra)
	local l = Instance.new(kind)
	-- im Spieltest (Future-Licht) sind Lampen viel heller als in der Bearbeiten-Ansicht: alles auf 30 %
	l.Color, l.Brightness, l.Range = color, bright * 0.3, range
	for k, v in pairs(extra or {}) do l[k] = v end
	l.Parent = p
	return l
end
local function sign(p, face, text, color, font, bg)
	local g = Instance.new("SurfaceGui")
	g.Face = face
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 80
	g.LightInfluence = 0.6
	g.Parent = p
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundTransparency = bg and 0 or 1
	if bg then t.BackgroundColor3 = bg end
	t.Text = text
	t.TextColor3 = color
	t.TextScaled = true
	t.Font = font or Enum.Font.FredokaOne
	t.Parent = g
	return t
end
-- Kopie eines Creator-Store-Modells: verankert, ohne Kollision, unsichtbare Teile bleiben unsichtbar (BaseT = 1,
-- sonst macht der Regisseur beim Start alle Teile einer Requisite sichtbar)
local function asset(name, parent, scale, cf)
	local src = ASSETS and ASSETS:FindFirstChild(name)
	if not src then return nil end
	local m = src:Clone()
	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("Script") or d:IsA("LocalScript") or d:IsA("ModuleScript") or d:IsA("Camera") or d:IsA("Seat") then
			if d:IsA("Seat") then
				local p = Instance.new("Part")
				p.Name, p.Size, p.CFrame, p.Color, p.Material, p.Transparency = "SeatPart", d.Size, d.CFrame, d.Color, d.Material, d.Transparency
				p.Parent = d.Parent
			end
			d:Destroy()
		end
	end
	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("BasePart") then
			d.Anchored, d.CanCollide = true, false
			if d.Transparency >= 0.99 then d:SetAttribute("BaseT", 1) end
		elseif d:IsA("Weld") or d:IsA("WeldConstraint") or d:IsA("Motor6D") then
			d:Destroy()
		end
	end
	m.Parent = parent
	if scale and scale ~= 1 then m:ScaleTo(scale) end
	m:PivotTo(cf)
	return m
end

-- Farben
local FLOOR = rgb(122, 78, 48)
local WAINS = rgb(92, 52, 36)        -- dunkles Holz unten an den Waenden
local PAPER = rgb(150, 42, 46)       -- weinrote Tapete
local PAPER2 = rgb(136, 36, 40)
local TRIM = rgb(238, 226, 204)      -- cremefarbene Leisten
local CEIL = rgb(236, 228, 214)
local WOOD = rgb(104, 62, 36)
local CLOTH = rgb(246, 244, 238)
local RUNNER = rgb(170, 30, 40)
local GOLD = rgb(222, 176, 72)
local PINE = rgb(36, 92, 54)

local W, D, H = 32, 28, 12            -- Raum: x -16..16, z -9..19, Decke bei 12
local Z0, Z1 = -9, 19

---------------------------------------------------------------------------------------------- Raum
part(room, "Floor", Vector3.new(W + 2, 1, D + 2), at(0, -0.5, (Z0 + Z1) / 2), FLOOR, M.WoodPlanks)
part(room, "Ceiling", Vector3.new(W + 2, 1, D + 2), at(0, H + 0.5, (Z0 + Z1) / 2), CEIL, M.Plaster)
-- Deckenbalken
for i, x in ipairs({-11, -3.7, 3.7, 11}) do
	part(room, "Beam" .. i, Vector3.new(1.1, 0.8, D), at(x, H - 0.4, (Z0 + Z1) / 2), rgb(96, 60, 38), M.Wood)
end
-- Waende mit Aussparungen (Fenster, Kuechendurchgang): jede Schicht (Tapete, Vertaefelung, Leisten) wird um die
-- Loecher herum in Stuecke geteilt. side = {axis, face (Innenflaeche), n (Richtung ins Zimmer), u0, u1, holes}
-- hole = {Mitte entlang der Wand, Breite, y0, y1}
local function piece(parent, nm, side, u0, u1, y0, y1, out, thick, col, mat)
	local uc, ul = (u0 + u1) / 2, u1 - u0
	local dc = side.face + side.n * (out - thick / 2)
	local size, pos
	if side.axis == "x" then
		size, pos = Vector3.new(ul, y1 - y0, thick), Vector3.new(uc, (y0 + y1) / 2, dc)
	else
		size, pos = Vector3.new(thick, y1 - y0, ul), Vector3.new(dc, (y0 + y1) / 2, uc)
	end
	return part(parent, nm, size, CFrame.new(XO + pos), col, mat)
end
local function layer(parent, side, nm, y0, y1, out, thick, col, mat, u0, u1)
	u0, u1 = u0 or side.u0, u1 or side.u1
	local ys = {y0, y1}
	for _, h in ipairs(side.holes) do
		for _, y in ipairs({h[3], h[4]}) do if y > y0 and y < y1 then table.insert(ys, y) end end
	end
	table.sort(ys)
	for i = 1, #ys - 1 do
		local a, b = ys[i], ys[i + 1]
		if b - a > 0.01 then
			local mid = (a + b) / 2
			local cuts = {}
			for _, h in ipairs(side.holes) do
				if mid > h[3] and mid < h[4] then table.insert(cuts, {h[1] - h[2] / 2, h[1] + h[2] / 2}) end
			end
			table.sort(cuts, function(p, q) return p[1] < q[1] end)
			local u = u0
			for _, c in ipairs(cuts) do
				if c[1] > u then piece(parent, nm, side, u, math.min(c[1], u1), a, b, out, thick, col, mat) end
				u = math.max(u, c[2])
				if u >= u1 then break end
			end
			if u1 > u then piece(parent, nm, side, u, u1, a, b, out, thick, col, mat) end
		end
	end
end
local function wall(name, side)
	-- dunkle Holzvertaefelung unten, weinrote Streifentapete oben, cremefarbene Leisten
	local w = Instance.new("Model")
	w.Name = name
	w.Parent = room
	layer(w, side, "Paper", 0, H, 0, 1, PAPER, M.Plaster)
	-- Streifen: jeder zweite Streifen etwas dunkler und minimal vor der Wand
	local u = side.u0 + 0.4
	while u < side.u1 - 0.4 do
		layer(w, side, "Stripe", 3.9, H - 0.5, 0.02, 0.02, PAPER2, M.Plaster, u, u + 0.8)
		u = u + 1.6
	end
	layer(w, side, "Wainscot", 0, 3.6, 0.35, 0.4, WAINS, M.Wood)
	for k = 0, math.floor((side.u1 - side.u0) / 2.4) do
		local uu = side.u0 + 1.2 + k * 2.4
		layer(w, side, "Panel", 0.9, 3.1, 0.42, 0.07, rgb(104, 60, 40), M.Wood, uu - 0.9, uu + 0.9)
	end
	layer(w, side, "ChairRail", 3.6, 3.9, 0.48, 0.5, TRIM, M.SmoothPlastic)
	layer(w, side, "Baseboard", 0, 0.55, 0.45, 0.5, rgb(70, 40, 28), M.Wood)
	layer(w, side, "Crown", H - 0.55, H, 0.45, 0.5, TRIM, M.SmoothPlastic)
	return w
end
local WIN_Y0, WIN_Y1 = 4.0, 9.2
wall("WallN", {axis = "x", face = Z1, n = -1, u0 = -W / 2 - 1, u1 = W / 2 + 1,
	holes = {{-5.6, 3.6, WIN_Y0, WIN_Y1}, {11.2, 3.6, WIN_Y0, WIN_Y1}}})
wall("WallS", {axis = "x", face = Z0, n = 1, u0 = -W / 2 - 1, u1 = W / 2 + 1,
	holes = {{-7, 4.2, WIN_Y0, WIN_Y1}, {9, 4.2, WIN_Y0, WIN_Y1}}})
wall("WallW", {axis = "z", face = -W / 2, n = 1, u0 = Z0, u1 = Z1, holes = {}})
wall("WallE", {axis = "z", face = W / 2, n = -1, u0 = Z0, u1 = Z1,
	holes = {{12.5, 3.6, WIN_Y0, WIN_Y1}, {2.5, 4.6, 0, 7.6}}})

-- Fenster mit verschneitem Abend draussen (Rahmen weiss, Sprossen, Schnee auf dem Sims, Flocken)
local function window(name, cx, cz, normal, wdt)
	local w = Instance.new("Model")
	w.Name = name
	w.Parent = room
	local along = normal.Z ~= 0 and Vector3.new(1, 0, 0) or Vector3.new(0, 0, 1)
	local c = V3(cx, 6.6, cz)
	local hgt = 5.2
	local function box(n, a, h, dpt, off, col, mat, extra)
		local s = along * a + Vector3.new(0, h, 0) + (Vector3.new(1, 1, 1) - along - Vector3.new(0, 1, 0)) * dpt
		return part(w, n, s, CFrame.new(c + off), col, mat, extra)
	end
	-- Durchblick: dunkelblauer Abendhimmel (leuchtet leicht), davor Schneehuegel und Tannen-Silhouetten
	box("Sky", wdt, hgt, 0.2, -normal * 1.9, rgb(46, 74, 128), M.Neon, {Transparency = 0.15})
	box("SkyBack", wdt + 1, hgt + 1, 0.2, -normal * 2.1, rgb(20, 30, 60), M.SmoothPlastic)
	box("SnowHill", wdt, 1.6, 0.3, -normal * 1.6 + Vector3.new(0, -hgt / 2 + 0.8, 0), rgb(226, 236, 250), M.Snow)
	for k = -1, 1 do
		local tp = c - normal * 1.4 + along * (k * wdt * 0.33) + Vector3.new(0, -hgt / 2 + 1.9 + (k % 2) * 0.3, 0)
		local tr = wedge(w, "PineL", Vector3.new(0.2, 2.2, 0.8), CFrame.lookAt(tp, tp + normal) * CFrame.new(-0.4, 0, 0) * CFrame.Angles(0, math.rad(90), 0), rgb(18, 40, 40), M.SmoothPlastic)
		tr.Size = Vector3.new(0.2, 2.2, 0.8)
		local tr2 = wedge(w, "PineR", Vector3.new(0.2, 2.2, 0.8), CFrame.lookAt(tp, tp + normal) * CFrame.new(0.4, 0, 0) * CFrame.Angles(0, math.rad(-90), 0), rgb(18, 40, 40), M.SmoothPlastic)
	end
	-- Rahmen und Sprossen
	box("FrameTop", wdt + 0.8, 0.4, 1.3, Vector3.new(0, hgt / 2 + 0.2, 0), TRIM, M.Wood)
	box("FrameBot", wdt + 1.2, 0.35, 1.6, Vector3.new(0, -hgt / 2 - 0.15, 0) + normal * 0.15, TRIM, M.Wood)
	box("SillSnow", wdt + 0.2, 0.2, 0.9, Vector3.new(0, -hgt / 2 + 0.1, 0) - normal * 0.35, rgb(244, 248, 255), M.Snow)
	box("FrameL", 0.4, hgt, 1.3, -along * (wdt / 2 + 0.2), TRIM, M.Wood)
	box("FrameR", 0.4, hgt, 1.3, along * (wdt / 2 + 0.2), TRIM, M.Wood)
	box("BarV", 0.18, hgt, 0.5, Vector3.new(0, 0, 0), TRIM, M.Wood)
	box("BarH", wdt, 0.18, 0.5, Vector3.new(0, 0.4, 0), TRIM, M.Wood)
	box("Glass", wdt, hgt, 0.08, -normal * 0.1, rgb(200, 220, 255), M.Glass, {Transparency = 0.85})
	-- Vorhaenge (dunkelgruener Samt) links und rechts
	box("CurtainL", 1.1, hgt + 2.4, 0.4, -along * (wdt / 2 + 0.9) + normal * 0.7 + Vector3.new(0, 0.3, 0), rgb(30, 80, 52), M.Fabric)
	box("CurtainR", 1.1, hgt + 2.4, 0.4, along * (wdt / 2 + 0.9) + normal * 0.7 + Vector3.new(0, 0.3, 0), rgb(30, 80, 52), M.Fabric)
	box("Rod", wdt + 3.4, 0.15, 0.15, Vector3.new(0, hgt / 2 + 1.4, 0) + normal * 0.75, GOLD, M.Metal)
	-- Schneeflocken draussen
	local em = box("SnowEmitter", wdt, 0.2, 0.2, -normal * 1.0 + Vector3.new(0, hgt / 2, 0), rgb(255, 255, 255), M.SmoothPlastic, {Transparency = 1})
	em:SetAttribute("BaseT", 1)
	local pe = Instance.new("ParticleEmitter")
	pe.Name = "Snowfall"
	pe.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	pe.Color = ColorSequence.new(rgb(255, 255, 255))
	pe.Size = NumberSequence.new(0.12)
	pe.Lifetime = NumberRange.new(3, 4)
	pe.Rate = 18
	pe.Speed = NumberRange.new(1.2, 1.8)
	pe.EmissionDirection = Enum.NormalId.Bottom
	pe.SpreadAngle = Vector2.new(15, 15)
	pe.LightEmission = 0.3
	pe.Parent = em
	return w
end
window("WindowNW", -5.6, Z1 - 0.2, Vector3.new(0, 0, -1), 3.6)
window("WindowNE", 11.2, Z1 - 0.2, Vector3.new(0, 0, -1), 3.6)
window("WindowS1", -7, Z0 + 0.2, Vector3.new(0, 0, 1), 4.2)
window("WindowS2", 9, Z0 + 0.2, Vector3.new(0, 0, 1), 4.2)
window("WindowE", W / 2 - 0.2, 12.5, Vector3.new(-1, 0, 0), 3.6)

-- Tuer zum Flur (Westwand) und Durchgang zur Kueche (Ostwand, warm beleuchtet)
local door = Instance.new("Model")
door.Name = "HallDoor"
door.Parent = room
part(door, "Panel", Vector3.new(0.3, 7.6, 3.6), at(-W / 2 + 0.75, 3.8, -2.5), rgb(236, 230, 216), M.Wood)
part(door, "PanelInsetA", Vector3.new(0.12, 2.6, 2.6), at(-W / 2 + 0.95, 5.4, -2.5), rgb(226, 218, 200), M.Wood)
part(door, "PanelInsetB", Vector3.new(0.12, 2.6, 2.6), at(-W / 2 + 0.95, 2.2, -2.5), rgb(226, 218, 200), M.Wood)
ball(door, "Knob", 0.3, at(-W / 2 + 1.0, 3.6, -1.1), GOLD, M.Metal)
part(door, "FrameL", Vector3.new(0.7, 8.0, 0.35), at(-W / 2 + 0.75, 4.0, -4.45), TRIM, M.Wood)
part(door, "FrameR", Vector3.new(0.7, 8.0, 0.35), at(-W / 2 + 0.75, 4.0, -0.55), TRIM, M.Wood)
part(door, "FrameTop", Vector3.new(0.7, 0.4, 4.25), at(-W / 2 + 0.75, 7.8, -2.5), TRIM, M.Wood)
local wr = asset("Wreath", door, 0.55, at(-W / 2 + 1.1, 5.6, -2.5) * CFrame.Angles(0, math.rad(-90), 0))

local arch = Instance.new("Model")
arch.Name = "KitchenArch"
arch.Parent = room
part(arch, "Opening", Vector3.new(0.4, 7.6, 4.6), at(W / 2 + 2.2, 3.8, 2.5), rgb(255, 222, 160), M.Neon, {Transparency = 0.2})
part(arch, "KFloor", Vector3.new(2.4, 0.2, 4.6), at(W / 2 + 1.0, -0.1, 2.5), rgb(220, 210, 196), M.Marble)
part(arch, "SideA", Vector3.new(2.6, 8, 0.3), at(W / 2 + 1.1, 4, 0.05), rgb(232, 210, 170), M.Plaster)
part(arch, "SideB", Vector3.new(2.6, 8, 0.3), at(W / 2 + 1.1, 4, 4.95), rgb(232, 210, 170), M.Plaster)
part(arch, "Top", Vector3.new(2.6, 0.4, 5), at(W / 2 + 1.1, 7.8, 2.5), rgb(232, 210, 170), M.Plaster)
light(part(arch, "KitchenGlow", Vector3.new(0.2, 0.2, 0.2), at(W / 2 - 0.6, 6, 2.5), rgb(255, 220, 160), M.SmoothPlastic, {Transparency = 1}),
	"PointLight", rgb(255, 214, 150), 2.0, 12)
part(arch, "FrameL", Vector3.new(0.9, 8.0, 0.5), at(W / 2 - 0.35, 4.0, -0.05), TRIM, M.Wood)
part(arch, "FrameR", Vector3.new(0.9, 8.0, 0.5), at(W / 2 - 0.35, 4.0, 5.05), TRIM, M.Wood)
part(arch, "FrameTop", Vector3.new(0.9, 0.5, 5.5), at(W / 2 - 0.35, 7.85, 2.5), TRIM, M.Wood)
for _, d in ipairs(arch:GetDescendants()) do if d:IsA("BasePart") and d.Transparency >= 0.99 then d:SetAttribute("BaseT", 1) end end

-- Teppich unter dem Tisch
part(room, "Rug", Vector3.new(15, 0.06, 10), at(0, 0.03, 5), rgb(126, 30, 38), M.Carpet)
part(room, "RugBorder", Vector3.new(16, 0.04, 11), at(0, 0.02, 5), rgb(196, 156, 82), M.Carpet)
part(room, "RugInner", Vector3.new(12, 0.07, 7), at(0, 0.035, 5), rgb(146, 40, 46), M.Carpet)

---------------------------------------------------------------------------------------------- Kamin (Nordwand)
local FP = Instance.new("Model")
FP.Name = "FireplaceArea"
FP.Parent = room
local fpm = asset("Fireplace", FP, 0.72, at(2.0, 0, Z1 - 2.25))
if fpm then
	for _, d in ipairs(fpm:GetDescendants()) do
		if d:IsA("Fire") then d.Size = d.Size * 0.8 end
	end
end
local glow = part(FP, "FireGlow", Vector3.new(0.3, 0.3, 0.3), at(1.6, 1.4, Z1 - 1.8), rgb(255, 140, 40), M.SmoothPlastic, {Transparency = 1})
glow:SetAttribute("BaseT", 1)
light(glow, "PointLight", rgb(255, 130, 50), 3.2, 14, {Shadows = true})
-- Kranz ueber dem Kamin, Lichterkette am Sims, Bilderrahmen
asset("Wreath", FP, 0.9, at(2.0, 8.4, Z1 - 0.15))
asset("Lights", FP, 0.62, at(1.6, 5.2, Z1 - 2.9))
local frame = part(FP, "PhotoFrame", Vector3.new(1.2, 1.5, 0.15), at(5.5, 5.55, Z1 - 1.25) * CFrame.Angles(math.rad(-8), math.rad(-12), 0), GOLD, M.Metal)
local photo = part(FP, "Photo", Vector3.new(1.0, 1.3, 0.05), frame.CFrame * CFrame.new(0, 0, -0.08), rgb(214, 186, 140), M.SmoothPlastic)
sign(photo, Enum.NormalId.Front, "\u{1F474}\u{2764}\u{FE0F}\u{1F475}", rgb(80, 50, 30), Enum.Font.GothamBold, rgb(222, 196, 150))
photo.Name = "GrandpaPhoto"
-- Kerzen auf dem Sims
for i, x in ipairs({-2.6, -1.8}) do
	cyl(FP, "MantelCandle", 0.9 - i * 0.2, 0.32, at(x, 5.4 + (0.9 - i * 0.2) / 2, Z1 - 1.3), rgb(240, 236, 226), M.SmoothPlastic)
	local fl = ball(FP, "MantelFlame", Vector3.new(0.14, 0.26, 0.14), at(x, 5.4 + (0.9 - i * 0.2) + 0.15, Z1 - 1.3), rgb(255, 200, 90), M.Neon)
	light(fl, "PointLight", rgb(255, 190, 110), 1.2, 5)
end

---------------------------------------------------------------------------------------------- Baum (Nordwest-Ecke)
-- Der Baum ist eine Requisite: er kippt in Zeile 20 nach Sueden auf Brad (Drehpunkt = Stamm am Boden)
local TREE_POS = Vector3.new(-11.4, 0, 13.2)
local treeProp = prop("Tree")
local tree = asset("Tree", treeProp, 1.0, CFrame.new(XO + TREE_POS))
treeProp.WorldPivot = CFrame.new(XO + TREE_POS)
local star
if tree then
	for _, d in ipairs(tree:GetDescendants()) do
		if d:IsA("BasePart") and d.Name == "Star" then star = d end
		if d:IsA("PointLight") then d.Brightness = d.Brightness * 0.6 d.Range = math.min(d.Range, 9) end
	end
end
-- Stern zum Abfallen: eigener Stern als Requisite (gold, leuchtend), der am Baum sitzt und spaeter auf Brads Kopf
local function makeStar(name, cf, hidden)
	local s = prop(name, hidden)
	local core = part(s, "Core", Vector3.new(0.5, 0.5, 0.2), cf, rgb(255, 214, 70), M.Neon)
	for k = 0, 4 do
		local a = math.rad(k * 72)
		local tip = part(s, "Tip", Vector3.new(0.26, 0.7, 0.16), cf * CFrame.Angles(0, 0, a) * CFrame.new(0, 0.42, 0), rgb(255, 214, 70), M.Neon)
	end
	light(core, "PointLight", rgb(255, 220, 120), 1.5, 6)
	s.PrimaryPart = core
	return s
end
if star then star.Transparency = 1 star:SetAttribute("BaseT", 1) end
local starTop = star and star.Position or (XO + TREE_POS + Vector3.new(0, 10.2, 0))
local treeStar = makeStar("TreeStar", CFrame.new(starTop) * CFrame.Angles(0, math.rad(35), 0))
treeStar.Parent = treeProp   -- kippt mit dem Baum
treeStar:SetAttribute("Xmas", nil)
makeStar("HeadStar", at(0, -50, 0), true)
-- Geschenke unter dem Baum
local function present(parent, name, size, cf, col, ribbon)
	local g = Instance.new("Model")
	g.Name = name
	g.Parent = parent
	part(g, "Box", size, cf, col, M.SmoothPlastic)
	part(g, "RibbonA", Vector3.new(size.X + 0.04, size.Y + 0.04, 0.22), cf, ribbon, M.Fabric)
	part(g, "RibbonB", Vector3.new(0.22, size.Y + 0.04, size.Z + 0.04), cf, ribbon, M.Fabric)
	local top = cf * CFrame.new(0, size.Y / 2 + 0.12, 0)
	ball(g, "BowL", Vector3.new(0.5, 0.28, 0.32), top * CFrame.new(-0.2, 0, 0) * CFrame.Angles(0, 0, math.rad(25)), ribbon, M.Fabric)
	ball(g, "BowR", Vector3.new(0.5, 0.28, 0.32), top * CFrame.new(0.2, 0, 0) * CFrame.Angles(0, 0, math.rad(-25)), ribbon, M.Fabric)
	ball(g, "BowKnot", 0.2, top, ribbon, M.Fabric)
	g.WorldPivot = cf
	return g
end
local gifts = Instance.new("Model")
gifts.Name = "Gifts"
gifts.Parent = room
for i, g in ipairs({
	{-13.6, 0.7, 9.8, 1.4, 1.4, 1.4, rgb(40, 90, 180), rgb(240, 240, 240), 20},
	{-14.4, 0.5, 11.6, 1.0, 1.0, 1.6, rgb(230, 200, 60), rgb(200, 30, 40), -15},
	{-8.6, 0.6, 15.2, 1.6, 1.2, 1.2, rgb(150, 60, 170), rgb(255, 214, 70), 10},
	{-9.9, 0.45, 16.4, 1.0, 0.9, 1.0, rgb(200, 30, 40), rgb(255, 255, 255), 35},
	{-13.0, 0.4, 15.9, 1.2, 0.8, 1.2, rgb(240, 240, 240), rgb(200, 30, 40), -30},
	{-7.8, 0.4, 12.8, 0.9, 0.8, 0.9, rgb(60, 160, 90), rgb(255, 214, 70), 5},
}) do
	present(gifts, "Gift" .. i, Vector3.new(g[4], g[5], g[6]), at(g[1], g[2], g[3]) * CFrame.Angles(0, math.rad(g[9]), 0), g[7], g[8])
end
-- Sein grosses gruenes Geschenk mit roter Schleife (Mama gibt es Brad)
local big = prop("BigPresent")
local bigG = present(big, "Present", Vector3.new(1.7, 1.5, 1.7), at(-8.6, 0.75, 9.8) * CFrame.Angles(0, math.rad(18), 0), rgb(40, 150, 70), rgb(214, 30, 40))
big.WorldPivot = at(-8.6, 0.75, 9.8) * CFrame.Angles(0, math.rad(18), 0)
local tag = part(big, "Tag", Vector3.new(0.8, 0.45, 0.04), big.WorldPivot * CFrame.new(0.4, 0.3, -0.88), rgb(250, 246, 232), M.SmoothPlastic)
sign(tag, Enum.NormalId.Front, "TO: ME", rgb(40, 40, 40), Enum.Font.FredokaOne)
-- Langer Karton fuer Onkel Joe (darin der Metalldetektor); eingepackt und aufgerissen
local JOE_CF = at(-11.2, 0.5, 7.0) * CFrame.Angles(0, math.rad(90), 0)   -- liegt laengs (Nord-Sued) vor dem Baum
local joeBox = prop("JoeBox")
part(joeBox, "Box", Vector3.new(4.4, 1.0, 1.3), JOE_CF, rgb(30, 70, 150), M.SmoothPlastic)
for k = -2, 2 do
	part(joeBox, "Stripe", Vector3.new(0.3, 1.02, 1.32), JOE_CF * CFrame.new(k * 0.9, 0, 0), rgb(236, 236, 246), M.SmoothPlastic)
end
part(joeBox, "Ribbon", Vector3.new(4.42, 1.04, 0.2), JOE_CF, rgb(255, 214, 70), M.Fabric)
ball(joeBox, "Bow", Vector3.new(0.7, 0.3, 0.5), JOE_CF * CFrame.new(0, 0.6, 0), rgb(255, 214, 70), M.Fabric)
-- Anhaenger quer gedreht, damit die Schrift von Sueden (Kamera) aus waagerecht zu lesen ist
local jtag = part(joeBox, "Tag", Vector3.new(0.75, 0.05, 1.7), CFrame.new((JOE_CF * CFrame.new(-1.3, 0.53, 0)).Position) * CFrame.Angles(0, math.rad(90), 0), rgb(250, 246, 232), M.SmoothPlastic)
sign(jtag, Enum.NormalId.Top, "FOR UNCLE JOE", rgb(170, 20, 30), Enum.Font.FredokaOne)
joeBox.WorldPivot = JOE_CF
local joeOpen = prop("JoeBoxOpen", true)
part(joeOpen, "Bottom", Vector3.new(4.4, 0.12, 1.3), JOE_CF * CFrame.new(0, -0.44, 0), rgb(176, 136, 92), M.Cardboard)
part(joeOpen, "SideA", Vector3.new(4.4, 0.8, 0.1), JOE_CF * CFrame.new(0, -0.1, 0.6), rgb(176, 136, 92), M.Cardboard)
part(joeOpen, "SideB", Vector3.new(4.4, 0.8, 0.1), JOE_CF * CFrame.new(0, -0.1, -0.6), rgb(176, 136, 92), M.Cardboard)
part(joeOpen, "EndA", Vector3.new(0.1, 0.8, 1.3), JOE_CF * CFrame.new(2.15, -0.1, 0), rgb(176, 136, 92), M.Cardboard)
part(joeOpen, "EndB", Vector3.new(0.1, 0.8, 1.3), JOE_CF * CFrame.new(-2.15, -0.1, 0), rgb(176, 136, 92), M.Cardboard)
part(joeOpen, "Flap", Vector3.new(4.4, 0.06, 1.1), JOE_CF * CFrame.new(0, 0.25, 1.15) * CFrame.Angles(math.rad(-60), 0, 0), rgb(176, 136, 92), M.Cardboard)
-- Papierfetzen auf dem Boden (nach dem Aufreissen; darauf rutscht Brad aus)
local PAPER_SPOTS = {{-9.4, 7.0, 20}, {-10.0, 7.8, -35}, {-9.0, 8.2, 70}, {-9.8, 6.4, 10}, {-8.8, 7.4, -60}, {-10.2, 8.6, 45}}
for i, s in ipairs(PAPER_SPOTS) do
	local pp = prop("Paper" .. i, true)
	local col = (i % 2 == 0) and rgb(30, 70, 150) or rgb(236, 236, 246)
	part(pp, "Sheet", Vector3.new(1.3 - (i % 3) * 0.2, 0.05, 0.9 + (i % 2) * 0.3), at(s[1], 0.06 + i * 0.008, s[2]) * CFrame.Angles(math.rad((i % 3) * 4), math.rad(s[3]), math.rad((i % 2) * 5)), col, M.Fabric)
end

---------------------------------------------------------------------------------------------- Esstisch
-- Masse aus dem Abgleich mit den sitzenden Figuren (21.12.): Oberschenkel-Unterseite im Sitzen bei 1,13 (Oma) bis
-- 1,45 (Joe); Tischplatte in Bauchhoehe. Plaetze 3,2 auseinander (Joe ist breit, sonst verdeckt er Mama).
local TT = 2.7                -- Oberkante Tischdecke
local TL = 5.4                -- halbe Tischlaenge (Tisch x -5.4..5.4, z 2.7..7.3)
local tbl = Instance.new("Model")
tbl.Name = "DiningTable"
tbl.Parent = room
part(tbl, "Top", Vector3.new(2 * TL - 0.3, 0.35, 4.6), at(0, TT - 0.24, 5), WOOD, M.Wood)
part(tbl, "Cloth", Vector3.new(2 * TL, 0.06, 4.9), at(0, TT - 0.04, 5), CLOTH, M.SmoothPlastic)
part(tbl, "ClothHangS", Vector3.new(2 * TL, 0.7, 0.06), at(0, TT - 0.4, 2.53), CLOTH, M.SmoothPlastic)
part(tbl, "ClothHangN", Vector3.new(2 * TL, 0.7, 0.06), at(0, TT - 0.4, 7.47), CLOTH, M.SmoothPlastic)
part(tbl, "ClothHangW", Vector3.new(0.06, 0.7, 4.9), at(-TL + 0.03, TT - 0.4, 5), CLOTH, M.SmoothPlastic)
part(tbl, "ClothHangE", Vector3.new(0.06, 0.7, 4.9), at(TL - 0.03, TT - 0.4, 5), CLOTH, M.SmoothPlastic)
part(tbl, "Runner", Vector3.new(2 * TL + 0.05, 0.07, 1.3), at(0, TT - 0.02, 5), RUNNER, M.SmoothPlastic)
for _, z in ipairs({4.4, 5.6}) do part(tbl, "RunnerGold", Vector3.new(2 * TL + 0.06, 0.075, 0.1), at(0, TT - 0.02, z), GOLD, M.SmoothPlastic) end
for _, s in ipairs({{-TL + 0.6, 2.9}, {TL - 0.6, 2.9}, {-TL + 0.6, 7.1}, {TL - 0.6, 7.1}}) do
	part(tbl, "Leg", Vector3.new(0.42, TT - 0.4, 0.42), at(s[1], (TT - 0.4) / 2, s[2]), WOOD, M.Wood)
end
-- Gedeck je Platz: Teller, Glas, Besteck
local function setting(x, z, yaw)
	local base = at(x, TT, z) * CFrame.Angles(0, math.rad(yaw), 0)
	cyl(tbl, "Plate", 0.06, 1.5, base * CFrame.new(0, 0.03, 0), rgb(250, 250, 250), M.SmoothPlastic)
	cyl(tbl, "PlateRim", 0.05, 1.62, base * CFrame.new(0, 0.02, 0), rgb(200, 160, 80), M.SmoothPlastic)
	-- Essen auf dem Teller
	ball(tbl, "Mash", Vector3.new(0.5, 0.22, 0.5), base * CFrame.new(-0.22, 0.12, 0.1), rgb(246, 230, 180), M.SmoothPlastic)
	ball(tbl, "Meat", Vector3.new(0.55, 0.16, 0.38), base * CFrame.new(0.22, 0.11, -0.05), rgb(200, 140, 90), M.SmoothPlastic)
	for k = 0, 3 do
		ball(tbl, "Pea", 0.12, base * CFrame.new(0.05 + k * 0.1, 0.09, 0.35), rgb(90, 170, 60), M.SmoothPlastic)
	end
	cyl(tbl, "Glass", 0.55, 0.34, base * CFrame.new(0.85, 0.3, 0.45), rgb(220, 235, 255), M.Glass, {Transparency = 0.55})
	cyl(tbl, "Juice", 0.35, 0.3, base * CFrame.new(0.85, 0.2, 0.45), rgb(170, 30, 50), M.Glass, {Transparency = 0.2})
	part(tbl, "Knife", Vector3.new(0.08, 0.03, 0.8), base * CFrame.new(0.9, 0.02, -0.15), rgb(200, 204, 210), M.Metal)
	part(tbl, "Napkin", Vector3.new(0.5, 0.05, 0.8), base * CFrame.new(-0.95, 0.03, -0.1), rgb(170, 30, 40), M.Fabric)
end
-- Plaetze: Nordseite schaut nach Sueden (yaw 180 = Teller zum Sitzenden hin gedreht ist egal, rund)
setting(-3.6, 6.6, 0)    -- Joe
setting(0.0, 6.6, 0)     -- Mama
setting(3.2, 6.6, 0)     -- Held
setting(-4.5, 5.0, 0)    -- Brad (Westende)
setting(4.5, 5.0, 0)     -- Oma (Ostende)
-- Truthahn, Kerzen, Schuesseln
local turkey = asset("Turkey", tbl, 0.75, at(0.2, TT + 0.02, 4.4) * CFrame.Angles(0, math.rad(90), 0))
for i, x in ipairs({-2.2, 2.6}) do
	cyl(tbl, "CandleHolder", 0.25, 0.5, at(x, TT + 0.12, 4.8), GOLD, M.Metal)
	cyl(tbl, "Candle", 1.4, 0.28, at(x, TT + 0.95, 4.8), rgb(200, 30, 40), M.SmoothPlastic)
	local fl = ball(tbl, "Flame", Vector3.new(0.14, 0.28, 0.14), at(x, TT + 1.8, 4.8), rgb(255, 204, 100), M.Neon)
	light(fl, "PointLight", rgb(255, 196, 120), 1.6, 7, {Shadows = true})
end
local function bowl(name, x, z, food)
	cyl(tbl, name, 0.4, 1.1, at(x, TT + 0.2, z), rgb(244, 240, 232), M.SmoothPlastic)
	ball(tbl, name .. "Food", Vector3.new(0.95, 0.35, 0.95), at(x, TT + 0.42, z), food, M.SmoothPlastic)
end
bowl("BowlMash", -1.3, 4.1, rgb(246, 232, 184))
bowl("BowlPeas", 1.8, 3.9, rgb(96, 170, 64))
bowl("BowlCranberry", -0.9, 5.7, rgb(176, 24, 44))
bowl("BowlRolls", 3.3, 4.2, rgb(214, 160, 90))
-- Brads Gabel (haelt er in Zeile 0)
local fork = prop("Fork")
local FORK_CF = at(-4.5, TT + 0.03, 5.95) * CFrame.Angles(0, math.rad(90), 0)
part(fork, "Handle", Vector3.new(0.07, 0.04, 0.6), FORK_CF, rgb(205, 208, 214), M.Metal)
part(fork, "Head", Vector3.new(0.18, 0.04, 0.22), FORK_CF * CFrame.new(0, 0, -0.4), rgb(205, 208, 214), M.Metal)
for k = -1, 1 do
	part(fork, "Prong", Vector3.new(0.035, 0.035, 0.22), FORK_CF * CFrame.new(k * 0.06, 0, -0.62), rgb(205, 208, 214), M.Metal)
end
ball(fork, "Bite", Vector3.new(0.2, 0.16, 0.2), FORK_CF * CFrame.new(0, 0.07, -0.5), rgb(200, 140, 90), M.SmoothPlastic)
fork.WorldPivot = FORK_CF
-- Stuehle (Sitzhoehe je Platz, abgeglichen mit den Figuren)
local function chair(name, x, z, yaw, seatY)
	local c = Instance.new("Model")
	c.Name = name
	c.Parent = tbl
	local base = at(x, 0, z) * CFrame.Angles(0, math.rad(yaw), 0)
	-- yaw 0: Sitzender schaut nach -Z, Lehne bei +Z
	part(c, "Seat", Vector3.new(1.9, 0.3, 1.9), base * CFrame.new(0, seatY - 0.15, 0), WOOD, M.Wood)
	part(c, "Cushion", Vector3.new(1.7, 0.18, 1.7), base * CFrame.new(0, seatY + 0.06, 0), rgb(150, 30, 40), M.Fabric)
	part(c, "Back", Vector3.new(1.9, 2.8, 0.25), base * CFrame.new(0, seatY + 1.45, 0.85), WOOD, M.Wood)
	part(c, "BackPad", Vector3.new(1.4, 1.8, 0.1), base * CFrame.new(0, seatY + 1.55, 0.7), rgb(150, 30, 40), M.Fabric)
	for _, s in ipairs({{-0.8, -0.8}, {0.8, -0.8}, {-0.8, 0.8}, {0.8, 0.8}}) do
		part(c, "Leg", Vector3.new(0.22, seatY - 0.3, 0.22), base * CFrame.new(s[1], (seatY - 0.3) / 2, s[2]), WOOD, M.Wood)
	end
	return c
end
-- Sitzpose senkt die Figur um 1,0 x Skalierung - fuer diese Avatare zu viel (Fuesse im Boden): die Sitz-Marken liegen
-- darum etwas hoeher (LIFT), die Sitzflaeche dort, wo dann die Oberschenkel sind (gemessen im Spieltest).
local LIFT = {Joe = 0.40, Mom = 0.37, Kid = 0.32, Brad = 0.34, Grandma = 0.36}
local SEAT = {Joe = 1.35, Mom = 1.34, Kid = 1.21, Brad = 1.22, Grandma = 1.08}
chair("ChairJoe", -3.6, 8.4, 0, SEAT.Joe)
chair("ChairMom", 0.0, 8.4, 0, SEAT.Mom)
chair("ChairKid", 3.2, 8.4, 0, SEAT.Kid)
chair("ChairBrad", -6.75, 5.0, -90, SEAT.Brad)        -- schaut nach +X (Lehne bei -X)
chair("ChairGrandma", 6.75, 5.0, 90, SEAT.Grandma)    -- schaut nach -X (Lehne bei +X)
-- Kronleuchter ueber dem Tisch
-- Fuelllicht fuer die Baum-Ecke (dort spielt der Schluss, sonst zu dunkel)
local fill = part(room, "CornerFill", Vector3.new(0.2, 0.2, 0.2), at(-7.6, 7.4, 3.6), rgb(255, 220, 170), M.SmoothPlastic, {Transparency = 1})
fill:SetAttribute("BaseT", 1)
light(fill, "PointLight", rgb(255, 214, 160), 4.0, 16, {Shadows = true})
-- Fuelllicht vorne links (Geschenk-Uebergabe, Detektor an den Beinen): die Gesichter schauen dort nach Sueden
local fill2 = part(room, "GiveFill", Vector3.new(0.2, 0.2, 0.2), at(-7.4, 6.0, -1.5), rgb(255, 220, 170), M.SmoothPlastic, {Transparency = 1})
fill2:SetAttribute("BaseT", 1)
light(fill2, "PointLight", rgb(255, 214, 160), 1.4, 11, {Shadows = false})
-- Fuelllicht vor dem liegenden Brad: sonst sind sein Gesicht und das des Jungen darueber dunkel
local fill4 = part(room, "LieFill", Vector3.new(0.2, 0.2, 0.2), at(-13.6, 6.0, 1.2), rgb(255, 224, 184), M.SmoothPlastic, {Transparency = 1})
fill4:SetAttribute("BaseT", 1)
light(fill4, "PointLight", rgb(255, 224, 184), 1.4, 9, {Shadows = false})
-- Fuelllicht unter Omas Tischende: dort landet der Ring zwischen ihren Pantoffeln
local fill3 = part(room, "FloorFill", Vector3.new(0.2, 0.2, 0.2), at(4.0, 1.1, 3.2), rgb(255, 220, 170), M.SmoothPlastic, {Transparency = 1})
fill3:SetAttribute("BaseT", 1)
light(fill3, "PointLight", rgb(255, 214, 160), 1.8, 5, {Shadows = false})
local ch = asset("Chandelier", room, 0.42, at(0, H - 3.75, 5))
if ch then for _, d in ipairs(ch:GetDescendants()) do if d:IsA("ParticleEmitter") then d.Enabled = false end end end
part(room, "ChainTop", Vector3.new(0.12, 0.4, 0.12), at(0, H - 0.2, 5), GOLD, M.Metal)
local chl = part(room, "ChandelierLight", Vector3.new(0.2, 0.2, 0.2), at(0, H - 2.9, 5), rgb(255, 230, 180), M.SmoothPlastic, {Transparency = 1})
chl:SetAttribute("BaseT", 1)
light(chl, "PointLight", rgb(255, 214, 160), 2.6, 22, {Shadows = true})

---------------------------------------------------------------------------------------------- Sofa, Rucksack, Handtasche (Suedwand)
-- Sofa kleiner (0,62): Sitzflaeche auf 1,43 - so kommen die Fuesse der Figuren fast auf den Boden
local sofa = asset("Couch", room, 0.62, at(-1.0, 0, Z0 + 1.6) * CFrame.Angles(0, math.rad(180), 0))
-- Rucksack auf dem Sofa (Requisite: Brad wuehlt darin)
local bp = prop("Backpack")
asset("Backpack", bp, 0.5, at(-3.0, 1.43, Z0 + 1.7) * CFrame.Angles(0, math.rad(200), 0))
bp.WorldPivot = at(-3.0, 1.43, Z0 + 1.7)
-- Kissen
part(room, "PillowA", Vector3.new(0.9, 0.9, 0.35), at(1.1, 1.95, Z0 + 1.1) * CFrame.Angles(math.rad(-15), math.rad(10), 0), rgb(40, 110, 70), M.Fabric)
-- Beistelltisch mit Lampe und Omas Handtasche
part(room, "SideTop", Vector3.new(2.2, 0.2, 2.2), at(4.6, 2.4, Z0 + 1.8), WOOD, M.Wood)
cyl(room, "SideLeg", 2.3, 0.35, at(4.6, 1.15, Z0 + 1.8), WOOD, M.Wood)
cyl(room, "SideFoot", 0.15, 1.4, at(4.6, 0.08, Z0 + 1.8), WOOD, M.Wood)
cyl(room, "LampBase", 1.3, 0.3, at(5.2, 3.15, Z0 + 1.4), GOLD, M.Metal)
local shade = cyl(room, "LampShade", 1.0, 1.4, at(5.2, 4.2, Z0 + 1.4), rgb(250, 236, 206), M.Fabric)
light(shade, "PointLight", rgb(255, 210, 150), 1.4, 10)
local purse = prop("Purse")
local PURSE_CF = at(4.2, 2.5, Z0 + 2.1) * CFrame.Angles(0, math.rad(168), 0)   -- Klappe zeigt ins Zimmer
part(purse, "Body", Vector3.new(1.3, 0.85, 0.5), PURSE_CF * CFrame.new(0, 0.42, 0), rgb(150, 60, 40), M.Leather)
part(purse, "Flap", Vector3.new(1.32, 0.45, 0.06), PURSE_CF * CFrame.new(0, 0.62, -0.27), rgb(130, 50, 34), M.Leather)
ball(purse, "Clasp", Vector3.new(0.16, 0.16, 0.08), PURSE_CF * CFrame.new(0, 0.42, -0.31), GOLD, M.Metal)
for k = 0, 6 do
	local a = math.rad(-90 + k * 30)
	part(purse, "Strap", Vector3.new(0.09, 0.22, 0.09), PURSE_CF * CFrame.new(0.42 * math.sin(a), 0.85 + 0.45 * math.cos(a), 0) * CFrame.Angles(0, 0, -a), rgb(110, 44, 30), M.Leather)
end
purse.WorldPivot = PURSE_CF
-- Regal mit Buechern an der Ostwand (suedlich vom Kuechendurchgang)
local shelf = Instance.new("Model")
shelf.Name = "Shelf"
shelf.Parent = room
part(shelf, "Body", Vector3.new(1.4, 8, 5), at(W / 2 - 0.75, 4, -4.5), WOOD, M.Wood)
for k = 1, 3 do
	part(shelf, "Board", Vector3.new(1.2, 0.18, 4.6), at(W / 2 - 1.05, k * 2.2, -4.5), rgb(80, 48, 30), M.Wood)
	for b = 0, 7 do
		local col = ({rgb(170, 40, 40), rgb(40, 90, 150), rgb(60, 120, 70), rgb(200, 170, 80), rgb(120, 70, 140)})[(b + k) % 5 + 1]
		part(shelf, "Book", Vector3.new(0.9, 1.3 + ((b * 7 + k) % 3) * 0.2, 0.35), at(W / 2 - 1.15, k * 2.2 + 0.75 + ((b * 7 + k) % 3) * 0.1, -6.4 + b * 0.5), col, M.SmoothPlastic)
	end
end

---------------------------------------------------------------------------------------------- Kleine Requisiten
-- Ringschachtel (rot, Samt). Der Deckel steckt zweimal darin (zu / aufgeklappt) und wird umgeschaltet - eine
-- Tuer-Drehung geht nicht, solange jemand die Schachtel in der Hand haelt (sie bewegt sich jedes Bild mit)
local RB = at(-2.0, 2.0, Z0 + 2.0)
local rbox = prop("RingBox", true)
part(rbox, "Base", Vector3.new(0.62, 0.34, 0.62), RB * CFrame.new(0, 0.17, 0), rgb(176, 20, 36), M.Fabric)
part(rbox, "Inside", Vector3.new(0.5, 0.04, 0.5), RB * CFrame.new(0, 0.33, 0), rgb(240, 236, 228), M.Fabric)
part(rbox, "Slot", Vector3.new(0.08, 0.05, 0.3), RB * CFrame.new(0, 0.345, 0), rgb(30, 20, 24), M.Fabric)
part(rbox, "Trim", Vector3.new(0.64, 0.04, 0.64), RB * CFrame.new(0, 0.34, 0), GOLD, M.Metal)
local lidC = Instance.new("Model")
lidC.Name = "LidClosed"
lidC.Parent = rbox
part(lidC, "Lid", Vector3.new(0.62, 0.16, 0.62), RB * CFrame.new(0, 0.44, 0), rgb(176, 20, 36), M.Fabric)
local lidO = Instance.new("Model")
lidO.Name = "LidOpen"
lidO:SetAttribute("Hidden", true)
lidO.Parent = rbox
part(lidO, "Lid", Vector3.new(0.62, 0.16, 0.62), RB * CFrame.new(0, 0.36, 0.31) * CFrame.Angles(math.rad(105), 0, 0) * CFrame.new(0, 0.08, 0.31), rgb(176, 20, 36), M.Fabric)
rbox.WorldPivot = RB
-- Ring (Katalog-Modell, klein) - steckt am Ende in Brads Schuh und huepft zu Omas Pantoffeln
local ringP = prop("Ring", true)
asset("Ring", ringP, 0.16, at(0, -50, 0))
ringP.WorldPivot = at(0, -50, 0)
-- kleines Glitzerlicht am Ring: unter dem Tisch ist es dunkel, so sieht man ihn rollen und liegen
do
	local rp
	for _, d in ipairs(ringP:GetDescendants()) do if d:IsA("BasePart") then rp = d; break end end
	if rp then light(rp, "PointLight", rgb(255, 244, 214), 3.0, 3.2, {Shadows = false}) end
end
-- Detektor (Katalog-Modell) mit Lampe auf dem Bedienkasten: gruen = still, rot = piept (Lampen stecken im Detektor
-- und bewegen sich mit; der Regisseur findet sie trotzdem beim Namen)
local DET = at(-10.6, 0.6, 9.5)
local det = prop("Detector", true)
local detM = asset("Detector", det, 0.95, DET)
det.WorldPivot = DET
local function detLamp(name, col)
	local l = Instance.new("Model")
	l.Name = name
	l:SetAttribute("Hidden", true)
	l.Parent = det
	local b = ball(l, "Lamp", 0.26, DET * CFrame.new(0, 3.42, -1.0), col, M.Neon)
	light(b, "PointLight", col, 3.0, 5)
	return l
end
detLamp("DetGreen", rgb(60, 255, 90))
detLamp("DetRed", rgb(255, 40, 40))
-- fliegender Schuh (Brads linker Turnschuh)
local shoeP = prop("FlyShoe", true)
local shoes = asset("Shoes", shoeP, 0.3, at(0, -50, 0))
if shoes then
	local first = true
	for _, d in ipairs(shoes:GetChildren()) do
		if d:IsA("BasePart") then
			if first then first = false d.Color = rgb(246, 246, 246) else d:Destroy() end
		end
	end
end
shoeP.WorldPivot = at(0, -50, 0)
-- Kohle (Oma gibt sie Brad)
local coal = prop("Coal", true)
ball(coal, "LumpA", Vector3.new(0.6, 0.45, 0.5), at(0, -50, 0), rgb(30, 30, 34), M.Slate)
ball(coal, "LumpB", Vector3.new(0.4, 0.38, 0.42), at(0.22, -49.92, 0.1), rgb(36, 36, 40), M.Slate)
coal.WorldPivot = at(0, -50, 0)

---------------------------------------------------------------------------------------------- Marken
-- yaw: 0 schaut nach -Z (Sueden, zur Hauptkamera), 180 nach +Z, -90 nach +X, 90 nach -X.
-- pitch: Figur kippt um ihre Querachse (90 = auf dem Ruecken liegend, Kopf nach hinten; -80 = Hechtsprung nach vorn).
-- Liegende/fliegende Marken liegen tiefer: der Regisseur setzt die Wurzel um hipY ueber die Marke.
local function mark(name, x, y, z, yaw, pitch)
	local m = Instance.new("Part")
	m.Name, m.Size, m.Transparency = name, Vector3.new(0.4, 0.4, 0.4), 1
	m.CFrame = at(x, y, z) * CFrame.Angles(0, math.rad(yaw or 0), 0) * CFrame.Angles(math.rad(pitch or 0), 0, 0)
	m.Anchored, m.CanCollide, m.CanQuery = true, false, false
	m.Parent = set.Marks
end
mark("XM_Off", 0, -40, -60, 0)
-- am Tisch (Sitzpose)
mark("XM_Joe", -3.6, LIFT.Joe, 8.4, 0)
mark("XM_Mom", 0.0, LIFT.Mom, 8.4, 0)
mark("XM_Kid", 3.2, LIFT.Kid, 8.4, 0)
mark("XM_Brad", -6.75, LIFT.Brad, 5.0, -90)
mark("XM_Grandma", 6.75, LIFT.Grandma, 5.0, 90)
-- Brad am Sofa (wuehlt im Rucksack, dann zeigt er die Schachtel zum Tisch)
mark("XM_BradSofa", -2.0, 0.55, Z0 + 2.0, 180)   -- sitzt auf dem Sofa (Sitz 1,43), schaut zum Tisch
mark("XM_BradShow", -2.0, 0, Z0 + 3.6, 180)
-- Mama holt das Geschenk unter dem Baum hervor und gibt es Brad (beide stehen westlich vom Tisch)
mark("XM_MomTree", -7.4, 0, 8.2, -40)           -- steht mit dem Geschenk vor dem Baum, schaut zur Kamera
mark("XM_MomGive", -6.3, 0, 2.4, 45)         -- schraeg zur Kamera (Sueden): beide Gesichter zu sehen
mark("XM_BradTake", -8.4, 0, 2.4, -45)
mark("XM_BradStand", -8.4, 0, 2.4, -90)
-- Held am Baum (reisst Onkel Joes Karton auf), dann mit dem Detektor hinter Mama, Joe und Brad
mark("XM_KidTree", -9.8, 0, 8.0, 54.5)            -- kniet am Karton (Suedwest von ihm)
mark("XM_KidTreeUp", -9.4, 0, 7.4, -90)          -- steht mit dem Detektor auf, schaut nach Osten
mark("XM_KidWalkMid", -6.2, 0, 11.6, -90)        -- Umweg hinter die Stuehle
-- schraeg hinter Mama/Joe (nicht genau dahinter, sonst verdeckt der Sitzende ihn), schaut zu ihnen
mark("XM_KidBehindMom", 1.95, 0, 11.35, 33)
mark("XM_KidBehindJoe", -1.6, 0, 11.35, 33)
mark("XM_KidBehindBrad", -9.3, 0, 7.0, -55)
-- suedlich von Brad, schaut nach Norden (Brads linke Seite); der Detektor ist lang, darum mit Abstand
mark("XM_KidSweep", -8.3, 0, -2.6, 180)
mark("XM_KidSweep2", -8.3, 0, -1.9, 180)
-- Brad rennt los, rutscht auf dem Papier aus, fliegt in den Baum und liegt dann auf dem Ruecken darunter
local BH = 3.37                       -- Brads hipY (Wurzel ueber Fusssohle), gemessen
mark("XM_BradRun", -9.4, 0, 5.8, 180)
mark("XM_BradSlide", -9.6, 0, 7.6, 180)
mark("XM_BradHit", -10.2, 1.6 - BH, 8.8, 160, -75)
-- prallt ab und liegt auf dem Ruecken, Kopf nach Sueden; der umgekippte Baum liegt auf seinen Beinen, Oberkoerper
-- und Kopf schauen unter der Baumspitze hervor (Kamera von den Fuessen her, sonst steht das Gesicht auf dem Kopf)
mark("XM_BradLie", -11.4, 0.55 - BH, 1.8, 180, 90)
mark("XM_KidOverBrad", -9.6, 0, 0.6, 90)
mark("XM_GrandmaBrad", -11.4, 0, -2.6, 180)
mark("XM_KidEnd", -4.6, 0, -3.0, 110)
-- Baum: Ausgangslage, Wackeln beim Aufprall, umgekippt (Drehpunkt Stamm am Boden)
mark("XM_TreeWobble", TREE_POS.X, 0, TREE_POS.Z, 0, -7)
mark("XM_TreeFallen", TREE_POS.X, 0, TREE_POS.Z - 1.4, 0, -84)   -- rutscht beim Fallen etwas nach vorn: Zweige liegen auf Beinen und Bauch, Gesicht bleibt frei

-- Sitzhoehen fuer den Abgleich mitgeben
for k, v in pairs(SEAT) do set:SetAttribute("Seat_" .. k, v) end
set:SetAttribute("TableTop", TT)
return "Weihnachtszimmer gebaut: " .. #room:GetDescendants() .. " Teile, " .. #set.Marks:GetChildren() .. " Marken"
