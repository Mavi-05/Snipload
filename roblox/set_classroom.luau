-- Klassenzimmer (Story "glued-chair"): helle warme Waende, Fenster im Osten (Morgensonne), Tafel und Regel-Plakat vorn (Sueden),
-- Pinnwand hinten (Norden), Tuer im Westen zum Flur mit Schliessfaechern. Dazu drei kleine Buehnen abseits: Papas Flur,
-- Naht-Nahaufnahme, Stuhl mit abgerissenem Stoff, Notenblatt.
-- Haengt (wie alle Sets) im Modell "StorySet_Kitchen", weil der Regisseur (StoryKit) Marken und Requisiten dort sucht.
-- Schueler schauen nach -Z (Sueden, yaw 0) zur Tafel. Hauptkamera steht vorn und schaut nach +Z: im Bild ist Osten LINKS.
-- Held vorn Mitte (0,0), Chase direkt dahinter (0,5.6), Zoe rechts vom Helden (-6,0). Modelle: ServerStorage.ClassAssets
local SS = game:GetService("ServerStorage")
local set = workspace:FindFirstChild("StorySet_Kitchen")
if set then set:Destroy() end
set = Instance.new("Model")
set.Name = "StorySet_Kitchen"
set.Parent = workspace
for _, n in ipairs({"Marks", "Props"}) do
	local f = Instance.new("Folder")
	f.Name = n
	f.Parent = set
end
local XO = Vector3.new(400, 0, 900)          -- weit weg vom Startpunkt des Spielers
local M = Enum.Material
local function rgb(r, g, b) return Color3.fromRGB(r, g, b) end
local room = Instance.new("Model")
room.Name = "Klasse"
room.Parent = set
local ASSETS = SS:FindFirstChild("ClassAssets")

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
	m:SetAttribute("Klasse", true)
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
	g.PixelsPerStud = 80      -- nicht hoeher: TextScaled endet bei 100 px, grosse Schrift wuerde winzig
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


local WALL, WAINS, TRIM = rgb(250, 220, 156), rgb(92, 166, 166), rgb(255, 250, 238)
local FL1, FL2 = rgb(226, 228, 214), rgb(178, 204, 200)
local WOOD, METAL, CHAIR = rgb(236, 180, 108), rgb(64, 66, 74), rgb(48, 112, 214)
local W, Z0, Z1, H = 12, -13, 15.5, 11
local SEAT, LIFT = 1.21, 0.33

-- Wand entlang einer Achse mit rechteckigen Loechern {a, b, y0, y1}; axis "x": Wand steht bei x = c und laeuft in z
local function wall(axis, c, a0, a1, holes, inward, col, wains)
	local function piece(u0, u1, y0, y1)
		if u1 - u0 < 0.02 or y1 - y0 < 0.02 then return end
		local function p(name, u, y, lu, ly, th, off, colr)
			local pos = axis == "x" and at(c + off, y, u) or at(u, y, c + off)
			part(room, name, axis == "x" and Vector3.new(th, ly, lu) or Vector3.new(lu, ly, th), pos, colr)
		end
		p("Wall", (u0 + u1) / 2, (y0 + y1) / 2, u1 - u0, y1 - y0, 0.5, -inward * 0.25, col or WALL)
		if wains ~= false and y0 < 2.6 then
			local t = math.min(y1, 2.6)
			p("Wains", (u0 + u1) / 2, (y0 + t) / 2, u1 - u0, t - y0, 0.1, inward * 0.05, WAINS)
			if t == 2.6 then p("Rail", (u0 + u1) / 2, 2.68, u1 - u0, 0.16, 0.18, inward * 0.09, TRIM) end
			p("Base", (u0 + u1) / 2, 0.2, u1 - u0, 0.4, 0.16, inward * 0.08, TRIM)
		end
	end
	local u = a0
	table.sort(holes, function(p, q) return p[1] < q[1] end)
	for _, h in ipairs(holes) do
		piece(u, h[1], 0, H)
		piece(h[1], h[2], 0, h[3])
		piece(h[1], h[2], h[4], H)
		u = h[2]
	end
	piece(u, a1, 0, H)
end

-- Boden im Schachbrett, Decke mit Leuchten. KEINE Punktlichter: sie ueberstrahlen alles (Kontrolle 21.12.); hell macht
-- die Umgebung (applyLight "class"), die Sonne kommt nur durch die Fenster
for ix = 0, 7 do
	for iz = 0, 9 do
		part(room, "Tile", Vector3.new(3, 0.2, 2.85), at(-W + 1.5 + ix * 3, -0.1, Z0 + 1.425 + iz * 2.85), (ix + iz) % 2 == 0 and FL1 or FL2, M.SmoothPlastic, {Reflectance = 0.03})
	end
end
part(room, "Ceiling", Vector3.new(2 * W + 1, 0.3, Z1 - Z0 + 1), at(0, H + 0.15, (Z0 + Z1) / 2), TRIM)
for _, x in ipairs({-5, 5}) do
	for _, z in ipairs({-7, 1, 9}) do
		part(room, "Lamp", Vector3.new(1.4, 0.16, 5), at(x, H - 0.08, z), rgb(255, 252, 240), nil, {CastShadow = false})
	end
end

-- Osten: drei grosse Fenster; Westen: Tuer in den Flur; Norden/Sueden geschlossen
local WIN = {{-10.5, -5.0, 3.2, 8.8}, {-1.6, 3.9, 3.2, 8.8}, {7.3, 12.8, 3.2, 8.8}}
local DOOR = {-9.0, -6.25, 0, 7.4}              -- schmal: der schraeg haengende Stuhl beruehrt beide Pfosten
wall("x", W, Z0, Z1, WIN, -1)
wall("x", -W, Z0, Z1, {DOOR}, 1)
wall("z", Z0, -W, W, {}, 1)
wall("z", Z1, -W, W, {}, -1)
for _, w in ipairs(WIN) do
	local zc, yc, lw, lh = (w[1] + w[2]) / 2, (w[3] + w[4]) / 2, w[2] - w[1], w[4] - w[3]
	for _, y in ipairs({w[3], w[4]}) do part(room, "Frame", Vector3.new(0.7, 0.3, lw + 0.5), at(W + 0.1, y, zc), TRIM) end
	for _, z in ipairs({w[1], w[2], zc}) do part(room, "Frame", Vector3.new(0.6, lh, z == zc and 0.2 or 0.3), at(W + 0.1, yc, z), TRIM) end
	part(room, "Frame", Vector3.new(0.5, 0.18, lw), at(W + 0.1, yc + 0.7, zc), TRIM)
	part(room, "Sill", Vector3.new(1.0, 0.2, lw + 0.8), at(W - 0.35, w[3] - 0.1, zc), TRIM)
end
-- draussen: Wiese, Huegel, Baeume
part(room, "Grass", Vector3.new(90, 0.4, 130), at(W + 46, -0.6, 0), rgb(112, 188, 84), M.Grass)
for i, h in ipairs({{40, -34, 30}, {52, 6, 40}, {44, 44, 32}}) do ball(room, "Hill", Vector3.new(h[3], h[3] * 0.5, h[3]), at(W + h[1], -1, h[2]), rgb(96, 168, 78)) end
for i, t in ipairs({{14, -12}, {19, -3}, {13, 8}, {20, 14}, {26, -18}, {27, 6}}) do
	cyl(room, "Trunk", 5, 1.1, at(W + t[1], 2, t[2]), rgb(122, 84, 54))
	ball(room, "Leaves", Vector3.new(6.4, 6, 6.4), at(W + t[1], 6.6, t[2]), i % 2 == 0 and rgb(84, 170, 78) or rgb(104, 186, 88))
end

-- Tafel (links von der Mitte) und das Regel-Plakat (rechts davon, gross und lesbar)
part(room, "BoardFrame", Vector3.new(11.4, 4.9, 0.2), at(-3.6, 5.7, Z0 + 0.12), rgb(166, 116, 68), M.Wood)
local bd = part(room, "Board", Vector3.new(11, 4.5, 0.12), at(-3.6, 5.7, Z0 + 0.2), rgb(44, 96, 78))
sign(bd, Enum.NormalId.Back, "TODAY:\nPRESENTATIONS", rgb(240, 246, 238), Enum.Font.IndieFlower)
-- verstecktes Wasserzeichen (User 21.12.): Kanalname klein in Kreide in der Tafelecke. Genau EINE Stelle je Video, gehoert zur
-- Welt und faellt nicht auf (nicht auf Uhr, Zettel, Spinde)
local nm = part(room, "ChalkName", Vector3.new(1.5, 0.42, 0.02), at(0.8, 7.35, Z0 + 0.27) * CFrame.Angles(0, 0, math.rad(4)), rgb(44, 96, 78))
sign(nm, Enum.NormalId.Back, "StoryBlox", rgb(196, 214, 200), Enum.Font.IndieFlower).Parent.PixelsPerStud = 200
part(room, "Tray", Vector3.new(11, 0.14, 0.5), at(-3.6, 3.3, Z0 + 0.4), rgb(166, 116, 68), M.Wood)
for i = 1, 4 do part(room, "Chalk", Vector3.new(0.5, 0.12, 0.12), at(-6 + i * 1.1, 3.43, Z0 + 0.4), i % 2 == 0 and rgb(255, 255, 255) or rgb(255, 220, 120)) end
local function rule(cf, w, h)
	part(room, "RuleFrame", Vector3.new(w + 0.3, h + 0.3, 0.12), cf, rgb(206, 52, 46))
	local rp = part(room, "Rule", Vector3.new(w, h, 0.12), cf * CFrame.new(0, 0, 0.05), rgb(255, 224, 84))
	sign(rp, Enum.NormalId.Back, "RULE #1\nEVERYBODY\nSTANDS!", rgb(40, 34, 36), Enum.Font.FredokaOne)
end
rule(at(4.6, 8.85, Z0 + 0.1), 4.0, 2.9)          -- haengt ueber dem Kopf des Lehrers (Marke CL_TeachBoard)

-- Lehrerpult
local TD = at(9.4, 0, -9.7)
part(room, "TDeskTop", Vector3.new(5.4, 0.25, 2.6), TD * CFrame.new(0, 3.1, 0), rgb(150, 94, 56), M.Wood)
for _, sx in ipairs({-1, 1}) do part(room, "TDeskSide", Vector3.new(1.3, 3, 2.3), TD * CFrame.new(sx * 1.95, 1.5, 0), rgb(168, 108, 64), M.Wood) end
part(room, "TDeskFront", Vector3.new(5.2, 2.2, 0.16), TD * CFrame.new(0, 1.9, 1.1), rgb(168, 108, 64), M.Wood)
for i = 0, 3 do part(room, "Papers", Vector3.new(1.1, 0.08, 1.4), TD * CFrame.new(-1.6, 3.27 + i * 0.08, 0.1) * CFrame.Angles(0, math.rad(i * 7), 0), rgb(250, 250, 246)) end
ball(room, "Apple", 0.55, TD * CFrame.new(1.9, 3.48, 0.4), rgb(222, 48, 44))
asset("Globe", room, 1, TD * CFrame.new(0.5, 3.22, -0.2))

-- Pinnwand hinten mit bunten Blaettern, Uhr, Regale, Pflanzen
part(room, "PinFrame", Vector3.new(15.4, 4.4, 0.16), at(0, 6.4, Z1 - 0.08), rgb(166, 116, 68), M.Wood)
part(room, "Pin", Vector3.new(15, 4, 0.12), at(0, 6.4, Z1 - 0.18), rgb(214, 168, 112), M.SmoothPlastic)
local PC = {rgb(255, 116, 98), rgb(255, 214, 92), rgb(120, 200, 246), rgb(150, 214, 124), rgb(250, 250, 246), rgb(236, 158, 226)}
local rnd = Random.new(4)
for ix = 0, 8 do
	for iy = 0, 1 do
		local cf = at(-6.6 + ix * 1.65, 5.45 + iy * 1.9, Z1 - 0.27) * CFrame.Angles(0, 0, math.rad(rnd:NextNumber(-5, 5)))
		part(room, "Note", Vector3.new(1.25, 1.5, 0.04), cf, PC[(ix * 2 + iy * 3) % 6 + 1])
		for l = 0, 2 do part(room, "Line", Vector3.new(0.85, 0.07, 0.02), cf * CFrame.new(0, 0.35 - l * 0.32, -0.03), rgb(90, 84, 84)) end
		ball(room, "PinDot", 0.14, cf * CFrame.new(0, 0.62, -0.06), rgb(222, 48, 44))
	end
end
local ck = cyl(room, "ClockRim", 0.2, 2.2, at(0, 9.8, Z1 - 0.12) * CFrame.Angles(math.rad(90), 0, 0), rgb(60, 60, 66))
cyl(room, "Clock", 0.1, 1.95, at(0, 9.8, Z1 - 0.24) * CFrame.Angles(math.rad(90), 0, 0), rgb(255, 255, 250))
part(room, "Hand", Vector3.new(0.09, 0.75, 0.04), at(0.0, 10.1, Z1 - 0.32), rgb(40, 40, 44))
part(room, "Hand", Vector3.new(0.55, 0.09, 0.04), at(-0.25, 9.8, Z1 - 0.32), rgb(40, 40, 44))
for _, x in ipairs({-8.9, 8.9}) do
	if not asset("Shelf", room, 1, at(x, 0, Z1 - 1.0)) then
		part(room, "ShelfBack", Vector3.new(4.6, 5, 0.2), at(x, 2.5, Z1 - 0.3), rgb(150, 94, 56), M.Wood)
		for y = 0, 3 do
			part(room, "ShelfRow", Vector3.new(4.6, 0.18, 1.3), at(x, 0.2 + y * 1.6, Z1 - 0.85), rgb(168, 108, 64), M.Wood)
			if y < 3 then
				local bx = -2.0
				while bx < 1.9 do
					local bw, bh = rnd:NextNumber(0.2, 0.42), rnd:NextNumber(0.95, 1.3)
					part(room, "Book", Vector3.new(bw, bh, 0.9), at(x + bx + bw / 2, 0.29 + y * 1.6 + bh / 2, Z1 - 0.85), PC[rnd:NextInteger(1, 6)])
					bx += bw + 0.03
				end
			end
		end
		for _, sx in ipairs({-1, 1}) do part(room, "ShelfSide", Vector3.new(0.18, 5.1, 1.3), at(x + sx * 2.3, 2.55, Z1 - 0.85), rgb(150, 94, 56), M.Wood) end
	end
end
-- Fensterbank: Blumentoepfe
for _, w in ipairs(WIN) do
	local z = (w[1] + w[2]) / 2 + 1.2
	cyl(room, "Pot", 0.6, 0.7, at(W - 0.4, 3.5, z), rgb(214, 108, 70))
	for k = 0, 5 do
		part(room, "Leaf", Vector3.new(0.16, 1.0, 0.3), at(W - 0.4, 3.9, z) * CFrame.Angles(0, math.rad(k * 60), 0) * CFrame.Angles(math.rad(32), 0, 0) * CFrame.new(0, 0.5, 0), rgb(86, 172, 82))
	end
end

-- Stuehle und Pulte. Der Stuhl (offizielles Roblox-Modell) wird auf die Sitzhoehe gebracht; Drehpunkt = Mitte am Boden
local CHAIR_SCALE = 1
do
	local c = ASSETS and ASSETS:FindFirstChild("Chair")
	if c then CHAIR_SCALE = SEAT / (c:GetAttribute("SeatH") or 1.8) * (c:GetScale()) end
end
local function chairAt(parent, cf)
	local m = asset("Chair", parent, CHAIR_SCALE, cf)
	if m then
		for _, d in ipairs(m:GetDescendants()) do
			if d:IsA("BasePart") and d:GetAttribute("Seat") then d.Color = CHAIR end
		end
		return m
	end
	-- Ersatz, falls das Modell fehlt
	part(parent, "SeatTop", Vector3.new(1.9, 0.16, 1.8), cf * CFrame.new(0, SEAT - 0.08, 0), CHAIR)
	part(parent, "Back", Vector3.new(1.9, 1.3, 0.16), cf * CFrame.new(0, SEAT + 1.5, 0.95) * CFrame.Angles(math.rad(8), 0, 0), CHAIR)
	for _, sx in ipairs({-1, 1}) do
		part(parent, "Post", Vector3.new(0.12, 1.6, 0.12), cf * CFrame.new(sx * 0.7, SEAT + 0.7, 0.92), METAL)
		for _, sz in ipairs({-1, 1}) do part(parent, "Leg", Vector3.new(0.13, SEAT, 0.13), cf * CFrame.new(sx * 0.8, SEAT / 2, sz * 0.75), METAL) end
	end
end
local TT = 2.42
local function desk(x, z, book)
	local cf = at(x, 0, z - 1.75)
	part(room, "DeskTop", Vector3.new(3.0, 0.16, 1.7), cf * CFrame.new(0, TT - 0.08, 0), WOOD, M.WoodPlanks)
	part(room, "DeskEdge", Vector3.new(3.06, 0.1, 1.76), cf * CFrame.new(0, TT - 0.2, 0), METAL)
	part(room, "DeskTray", Vector3.new(2.6, 0.06, 1.3), cf * CFrame.new(0, TT - 0.62, 0.05), METAL)
	for _, sx in ipairs({-1, 1}) do
		for _, sz in ipairs({-1, 1}) do part(room, "DeskLeg", Vector3.new(0.14, TT - 0.2, 0.14), cf * CFrame.new(sx * 1.35, (TT - 0.2) / 2, sz * 0.7), METAL) end
	end
	if book then
		part(room, "DeskBook", Vector3.new(0.8, 0.14, 1.0), cf * CFrame.new(-0.15, TT + 0.07, -0.32) * CFrame.Angles(0, math.rad(8), 0), PC[book])
		part(room, "Pencil", Vector3.new(0.07, 0.07, 0.8), cf * CFrame.new(0.5, TT + 0.04, -0.4) * CFrame.Angles(0, math.rad(-24), 0), rgb(255, 196, 60))
	end
end
local ROWS = {0, 5.6, 11.2}
local COL = 6.8          -- Gaenge 3,8 breit: eine Figur mit Armen (3,4) kommt durch, ohne in Tische zu greifen
local n = 0
for r, z in ipairs(ROWS) do
	for _, x in ipairs({-COL, 0, COL}) do
		n += 1
		desk(x, z, x ~= 0 and r > 1 and (n % 6 + 1))
		if not (x == 0 and r < 3) then chairAt(room, at(x, 0, z + 0.05)) end
	end
end
-- Karteikarten des Helden auf seinem Pult
for i = 0, 2 do part(room, "Card", Vector3.new(0.9, 0.03, 0.6), at(0.85, TT + 0.02 + i * 0.03, -1.9) * CFrame.Angles(0, math.rad(10 + i * 9), 0), rgb(252, 252, 248)) end

-- die beiden Stuehle, die kleben, mit Leimtropfen (glaenzend, milchig)
local function glue(parent, cf, hidden)
	local g = Instance.new("Model")
	g.Name = hidden and "GlueChase" or "GlueHero"
	if hidden then g:SetAttribute("Hidden", true) end
	g.Parent = parent
	local C = rgb(255, 246, 190)
	local ex = {Transparency = 0.12, Reflectance = 0.12, CastShadow = false}
	for _, sx in ipairs({-1, 1}) do
		for i, d in ipairs({{-0.55, 0.34, 0.2}, {-0.15, 0.62, 0.26}, {0.3, 0.42, 0.2}, {0.6, 0.26, 0.18}}) do
			ball(g, "Drop", Vector3.new(0.12, d[2] * 0.7 + 0.12, d[3] * 0.8), cf * CFrame.new(sx * 0.84, SEAT - d[2] * 0.35 + 0.1, d[1]), C, nil, ex)
		end
	end
	for i, x in ipairs({-0.55, -0.1, 0.4}) do ball(g, "Drop", Vector3.new(0.18, 0.3 + i * 0.07, 0.12), cf * CFrame.new(x, SEAT - 0.06 - i * 0.03, -0.82), C, nil, ex) end
end
for _, c in ipairs({{"ChairHero", 0}, {"ChairChase", 5.6}}) do
	local p = prop(c[1])
	local cf = at(0, 0, c[2] + 0.05)
	chairAt(p, cf)
	glue(p, cf, c[1] == "ChairChase")
	p.WorldPivot = cf
end

-- ------------------------------------------------------------------ Requisiten
local OFF = at(0, -60, 0)
local function txt(p, face, s, col, font, bg) return sign(p, face, s, col, font or Enum.Font.FredokaOne, bg) end
-- Leimtube (ohne Kappe) und die rote Kappe
local tube = prop("Tube", true)
part(tube, "Body", Vector3.new(0.42, 0.8, 0.24), OFF, rgb(255, 214, 60))
local lb = part(tube, "Label", Vector3.new(0.44, 0.42, 0.26), OFF * CFrame.new(0, -0.02, 0), rgb(214, 44, 44))
for _, f in ipairs({Enum.NormalId.Front, Enum.NormalId.Back}) do txt(lb, f, "SUPER\nGLUE", rgb(255, 255, 255)) end
part(tube, "Crimp", Vector3.new(0.46, 0.1, 0.1), OFF * CFrame.new(0, -0.44, 0), rgb(230, 230, 230))
cyl(tube, "Nozzle", 0.26, 0.14, OFF * CFrame.new(0, 0.52, 0), rgb(245, 245, 245))
tube.WorldPivot = OFF
local cap = prop("Cap", true)
local CP = at(0.75, TT, 3.75)
cyl(cap, "CapBody", 0.36, 0.26, CP * CFrame.new(0, 0.18, 0), rgb(222, 40, 40))
cyl(cap, "CapTip", 0.14, 0.14, CP * CFrame.new(0, 0.42, 0), rgb(222, 40, 40))
for k = 0, 7 do part(cap, "Rib", Vector3.new(0.03, 0.3, 0.05), CP * CFrame.Angles(0, math.rad(k * 45), 0) * CFrame.new(0, 0.18, 0.13), rgb(180, 26, 30)) end
ball(cap, "Dribble", Vector3.new(0.34, 0.05, 0.26), CP * CFrame.new(0.26, 0.02, 0.1), rgb(255, 246, 190), nil, {Transparency = 0.1, Reflectance = 0.12})
cap.WorldPivot = CP
-- Leimstrahl aus der Tube auf den (noch leeren) Stuhl des Helden: Rueckblende "somebody had superglued me"
local sq = prop("Squirt", true)
local SQ = at(-0.15, SEAT, -0.1)
cyl(sq, "Jet", 0.96, 0.09, SQ * CFrame.new(0, 0.52, 0), rgb(255, 246, 190), nil, {Transparency = 0.08, CastShadow = false})
ball(sq, "Blob", Vector3.new(0.9, 0.16, 0.7), SQ * CFrame.new(0, 0.07, 0), rgb(255, 246, 190), nil, {Transparency = 0.08, Reflectance = 0.12})
ball(sq, "Blob2", Vector3.new(0.5, 0.12, 0.4), SQ * CFrame.new(0.42, 0.05, 0.28), rgb(255, 246, 190), nil, {Transparency = 0.08, Reflectance = 0.12})
sq.WorldPivot = SQ
-- Stoppuhren (30 und 10 Sekunden): Zifferblatt schaut nach -Z
for _, s in ipairs({"30", "29", "20", "19", "10", "9", "3", "2"}) do
	local w = prop("Watch" .. s, true)
	local R = CFrame.Angles(math.rad(90), 0, 0)
	cyl(w, "Case", 0.24, 1.15, OFF * R, rgb(190, 196, 206), nil, {Reflectance = 0.15})
	cyl(w, "Rim", 0.27, 1.0, OFF * R, rgb(44, 46, 54))
	cyl(w, "Back", 0.02, 1.02, OFF * CFrame.new(0, 0, 0.14) * R, rgb(176, 182, 192), nil, {Reflectance = 0.1})      -- Rueckseite: Metall statt schwarz
	cyl(w, "Back2", 0.02, 0.7, OFF * CFrame.new(0, 0, 0.15) * R, rgb(150, 156, 166))
	local fc = part(w, "FaceP", Vector3.new(0.92, 0.92, 0.02), OFF * CFrame.new(0, 0, -0.145), rgb(255, 255, 255), nil, {Transparency = 1})
	fc:SetAttribute("BaseT", 1)
	cyl(w, "Dial", 0.02, 0.9, OFF * CFrame.new(0, 0, -0.14) * R, rgb(255, 255, 252))
	txt(fc, Enum.NormalId.Front, s, tonumber(s) <= 10 and rgb(222, 34, 34) or rgb(30, 32, 40))
	cyl(w, "Knob", 0.22, 0.2, OFF * CFrame.new(0, 0.68, 0), rgb(222, 44, 44))
	for _, sx in ipairs({-1, 1}) do cyl(w, "Knob2", 0.16, 0.13, OFF * CFrame.Angles(0, 0, math.rad(sx * 36)) * CFrame.new(0, 0.64, 0), rgb(150, 156, 166)) end
	w.WorldPivot = OFF
end
-- Klemmbrett (Papier schaut zum Lehrer = +Z, Rueckseite zur Kamera)
local cb = prop("Clipboard", true)
part(cb, "BoardC", Vector3.new(1.7, 2.2, 0.1), OFF, rgb(158, 102, 58), M.Wood)
part(cb, "Sheet", Vector3.new(1.45, 1.8, 0.03), OFF * CFrame.new(0, -0.08, 0.07), rgb(252, 252, 248))
part(cb, "Clip", Vector3.new(0.7, 0.26, 0.2), OFF * CFrame.new(0, 1.02, 0.04), rgb(186, 192, 202), nil, {Reflectance = 0.15})
cb.WorldPivot = OFF
-- Buch, verkehrt herum gehalten: Umschlag schaut nach -Z (zur Kamera), Schrift steht kopf
local bk = prop("Book", true)
for _, sx in ipairs({-1, 1}) do
	local c = OFF * CFrame.Angles(0, math.rad(sx * 14), 0) * CFrame.new(sx * 0.56, 0, 0)
	local cv = part(bk, "Cover", Vector3.new(1.1, 1.45, 0.08), c, rgb(52, 124, 220))
	part(bk, "Pages", Vector3.new(1.0, 1.34, 0.12), c * CFrame.new(0, 0, 0.09), rgb(250, 248, 240))
	if sx == 1 then
		local t = txt(cv, Enum.NormalId.Front, "MATH", rgb(255, 255, 255))
		t.Rotation = 180
		t.Size = UDim2.fromScale(0.9, 0.45)
		t.Position = UDim2.fromScale(0.05, 0.28)
	end
end
bk.WorldPivot = OFF
-- Heiligenschein
local halo = prop("Halo", true)
for k = 0, 15 do
	local a = math.rad(k * 22.5)
	part(halo, "Ring", Vector3.new(0.3, 0.13, 0.13), OFF * CFrame.new(math.cos(a) * 0.66, 0, math.sin(a) * 0.66) * CFrame.Angles(0, -a + math.rad(90), 0), rgb(255, 214, 60), nil, {CastShadow = false})
end
halo.WorldPivot = OFF
-- Nagellackentferner
local bo = prop("Bottle", true)
cyl(bo, "Glass", 0.95, 0.62, OFF, rgb(255, 128, 190), nil, {Transparency = 0.15, Reflectance = 0.1})
local bl = part(bo, "LabelB", Vector3.new(0.5, 0.5, 0.05), OFF * CFrame.new(0, -0.02, -0.3), rgb(255, 255, 255))
txt(bl, Enum.NormalId.Front, "NAIL POLISH\nREMOVER", rgb(214, 40, 130))
cyl(bo, "CapB", 0.34, 0.36, OFF * CFrame.new(0, 0.62, 0), rgb(255, 255, 255))
bo.WorldPivot = OFF
-- Vortrags-Plakat an der Tafel
local sh = prop("Show", true)
local SP = at(-1.9, 6.0, Z0 + 0.42)
part(sh, "Card", Vector3.new(3.0, 3.4, 0.08), SP, rgb(255, 255, 252))
local e = part(sh, "Pic", Vector3.new(2.3, 2.1, 0.02), SP * CFrame.new(0, -0.4, 0.05), rgb(200, 232, 255))
txt(e, Enum.NormalId.Back, "\u{1F30B}", rgb(0, 0, 0))
local tt = part(sh, "Ttl", Vector3.new(2.8, 0.7, 0.02), SP * CFrame.new(0, 1.15, 0.05), rgb(255, 255, 252))
txt(tt, Enum.NormalId.Back, "VOLCANOES", rgb(214, 60, 40))
sh.WorldPivot = SP
-- Handy, Zusage-Brief
local ph = prop("Phone", true)
part(ph, "Slab", Vector3.new(0.5, 0.95, 0.08), OFF, rgb(30, 32, 38))
part(ph, "Screen", Vector3.new(0.43, 0.84, 0.02), OFF * CFrame.new(0, 0, 0.05), rgb(150, 210, 255), M.Neon)
ph.WorldPivot = OFF
local hi = prop("Hired", true)
part(hi, "Letter", Vector3.new(1.7, 1.25, 0.05), OFF, rgb(255, 255, 250))
local hl = part(hi, "LetterT", Vector3.new(1.6, 1.15, 0.01), OFF * CFrame.new(0, 0, -0.03), rgb(255, 255, 250))
txt(hl, Enum.NormalId.Front, "YOU'RE\nHIRED!", rgb(32, 150, 74))
hi.WorldPivot = OFF

-- ------------------------------------------------------------------ Flur
local HX = -W - 0.5
for ix = 0, 2 do
	for iz = 0, 8 do
		part(room, "HTile", Vector3.new(3, 0.2, 3), at(HX - 1.5 - ix * 3, -0.1, -22 + iz * 3), (ix + iz) % 2 == 0 and rgb(236, 232, 220) or rgb(206, 194, 176), nil, {Reflectance = 0.04})
	end
end
part(room, "HWall", Vector3.new(0.5, H, 27), at(HX - 9.25, H / 2, -10), rgb(238, 232, 214))
part(room, "HWallE1", Vector3.new(0.1, H, 14.3), at(HX - 0.02, H / 2, -16.15), rgb(238, 232, 214))
part(room, "HWallE2", Vector3.new(0.1, H, 9.75), at(HX - 0.02, H / 2, -1.375), rgb(238, 232, 214))
part(room, "HWallE3", Vector3.new(0.1, H - 7.4, 2.75), at(HX - 0.02, (H + 7.4) / 2, -7.625), rgb(238, 232, 214))
part(room, "HEndN", Vector3.new(9.5, H, 0.5), at(HX - 4.5, H / 2, 3.6), rgb(238, 232, 214))
part(room, "HEndS", Vector3.new(9.5, H, 0.5), at(HX - 4.5, H / 2, -23.6), rgb(238, 232, 214))
part(room, "HCeil", Vector3.new(9.6, 0.3, 27.5), at(HX - 4.6, H + 0.15, -10), TRIM, nil, {CastShadow = false})
for _, z in ipairs({-18, -10, -2}) do
	part(room, "HLamp", Vector3.new(1.4, 0.16, 4), at(HX - 4.6, H - 0.08, z), rgb(255, 252, 240), nil, {CastShadow = false})
	local b = part(room, "HGlow", Vector3.new(0.2, 0.2, 0.2), at(HX - 4.6, H - 2.4, z), rgb(255, 255, 255), nil, {Transparency = 1, CastShadow = false})
	b:SetAttribute("BaseT", 1)
	light(b, "PointLight", rgb(255, 242, 220), 0.16, 18, {Shadows = false})
end
-- Schliessfaecher an der Westwand des Flurs
for i = 0, 13 do
	local z = -22.4 + i * 1.8
	local c = i % 2 == 0 and rgb(224, 84, 66) or rgb(236, 100, 78)
	part(room, "Locker", Vector3.new(1.3, 6.4, 1.74), at(HX - 8.4, 3.2, z), c)
	part(room, "LDoor", Vector3.new(0.08, 6.0, 1.5), at(HX - 7.72, 3.25, z), c:Lerp(rgb(255, 255, 255), 0.08))
	for k = 0, 2 do part(room, "LVent", Vector3.new(0.04, 0.08, 0.8), at(HX - 7.67, 5.3 - k * 0.24, z), rgb(120, 38, 32)) end
	part(room, "LKnob", Vector3.new(0.1, 0.34, 0.14), at(HX - 7.64, 3.4, z + 0.5), rgb(210, 214, 222), nil, {Reflectance = 0.2})
end
-- Tuerrahmen (kraeftig, damit man sieht, woran der Stuhl haengt) und die offene Tuer im Flur
for _, z in ipairs({DOOR[1] - 0.17, DOOR[2] + 0.17}) do part(room, "Jamb", Vector3.new(1.0, 7.5, 0.36), at(-W - 0.25, 3.75, z), rgb(150, 94, 56), M.Wood) end
part(room, "Lintel", Vector3.new(1.0, 0.4, 3.45), at(-W - 0.25, 7.6, -7.62), rgb(150, 94, 56), M.Wood)
part(room, "Leaf", Vector3.new(0.2, 7.3, 2.7), at(HX - 0.35, 3.7, -10.9), rgb(178, 116, 70), M.Wood)
part(room, "LeafGlass", Vector3.new(0.24, 1.8, 1.2), at(HX - 0.35, 5.4, -10.9), rgb(190, 226, 244), nil, {Transparency = 0.35})

-- ------------------------------------------------------------------ Papas Flur (Buehne bei x = 60, Kamera schaut nach +Z)
local DX = -70
part(room, "DFloor", Vector3.new(36, 0.2, 16), at(DX, -0.1, -2), rgb(196, 146, 98), M.WoodPlanks)
part(room, "DWall", Vector3.new(36, 22, 0.4), at(DX, 11, 3.2), rgb(160, 198, 214))
part(room, "DBase", Vector3.new(36, 0.6, 0.2), at(DX, 0.3, 2.95), TRIM)
-- Garderobe: Stange mit einem einzigen leeren Buegel
for _, sx in ipairs({-1, 1}) do part(room, "RackP", Vector3.new(0.18, 6.8, 0.18), at(DX + 2.9 + sx * 1.6, 3.4, 2.2), METAL) end
part(room, "RackB", Vector3.new(3.4, 0.16, 0.16), at(DX + 2.9, 6.7, 2.2), METAL)
for _, sx in ipairs({-1, 1}) do part(room, "HangerA", Vector3.new(1.0, 0.1, 0.1), at(DX + 2.9 + sx * 0.44, 5.95, 2.2) * CFrame.Angles(0, 0, math.rad(-sx * 22)), rgb(222, 170, 110), M.Wood) end
part(room, "HangerB", Vector3.new(1.8, 0.09, 0.09), at(DX + 2.9, 5.76, 2.2), rgb(222, 170, 110), M.Wood)
part(room, "HangerH", Vector3.new(0.06, 0.5, 0.06), at(DX + 2.9, 6.38, 2.2), rgb(200, 204, 212))
-- Kalender
local calP = prop("Calendar")
local cal = part(calP, "Cal", Vector3.new(2.6, 3.0, 0.1), at(DX - 3.0, 6.0, 2.92), rgb(255, 255, 252))
local ct = part(calP, "CalTop", Vector3.new(2.6, 0.8, 0.12), at(DX - 3.0, 7.1, 2.91), rgb(214, 52, 48))
txt(ct, Enum.NormalId.Front, "TOMORROW", rgb(255, 255, 255))
local cx = part(calP, "CalTx", Vector3.new(1.7, 1.2, 0.02), at(DX - 3.0, 5.6, 2.86), rgb(255, 255, 252))
txt(cx, Enum.NormalId.Front, "JOB\nINTERVIEW!", rgb(36, 40, 52))
for k = 0, 23 do
	local a = math.rad(k * 15)
	part(calP, "CalRing", Vector3.new(0.34, 0.09, 0.03), at(DX - 3.0 + math.cos(a) * 1.18, 5.6 + math.sin(a) * 0.95, 2.84) * CFrame.Angles(0, 0, a + math.rad(90)), rgb(222, 34, 34))
end
calP.WorldPivot = at(DX - 3.0, 6, 2.9)
-- Haustuer
part(room, "FDoorFr", Vector3.new(4.2, 8.0, 0.3), at(DX - 7.6, 4.0, 2.95), TRIM)
part(room, "FDoor", Vector3.new(3.6, 7.6, 0.3), at(DX - 7.6, 3.8, 2.85), rgb(206, 70, 58))
ball(room, "FKnob", 0.36, at(DX - 6.2, 3.6, 2.6), rgb(240, 200, 90), M.Metal)

-- ------------------------------------------------------------------ Naht gross (Buehne bei x = 60, z = 40)
local NZ = 40
part(room, "SeamBack", Vector3.new(7, 9, 0.2), at(DX, 6, NZ + 0.4), rgb(48, 40, 52))
local sl, sr = prop("SeamL"), prop("SeamR")
part(sl, "Cloth", Vector3.new(4, 9, 0.16), at(DX + 2.0, 6, NZ), rgb(246, 246, 242), M.SmoothPlastic)
part(sr, "Cloth", Vector3.new(4, 9, 0.16), at(DX - 2.0, 6, NZ), rgb(240, 240, 236), M.SmoothPlastic)
part(sl, "Fold", Vector3.new(0.14, 9, 0.1), at(DX + 0.34, 6, NZ - 0.1), rgb(222, 222, 218), M.SmoothPlastic)
part(sr, "Fold", Vector3.new(0.14, 9, 0.1), at(DX - 0.34, 6, NZ - 0.1), rgb(222, 222, 218), M.SmoothPlastic)
sl.WorldPivot, sr.WorldPivot = at(DX + 2, 6, NZ), at(DX - 2, 6, NZ)
for i = 0, 6 do
	local st = prop("Stitch" .. i)
	local cf = at(DX, 4.35 + i * 0.55, NZ - 0.18)
	part(st, "Thread", Vector3.new(0.62, 0.12, 0.1), cf * CFrame.Angles(0, 0, math.rad(16)), rgb(60, 104, 190))
	st.WorldPivot = cf
end
-- ------------------------------------------------------------------ Stuhl mit abgerissenem Hosenstoff (Buehne x = 60, z = 80)
local TZ = 80
part(room, "TFloor", Vector3.new(16, 0.2, 14), at(DX, -0.1, TZ), FL1)
part(room, "TWall", Vector3.new(16, 10, 0.4), at(DX, 5, TZ + 5), WALL)
part(room, "TWains", Vector3.new(16, 2.6, 0.2), at(DX, 1.3, TZ + 4.75), WAINS)
local TC = at(DX, 0, TZ) * CFrame.Angles(0, math.rad(24), 0)
chairAt(room, TC)
glue(room, TC, false)
for i, d in ipairs({{0, 0, 1.3, 1.1, 0}, {0.42, 0.2, 0.7, 0.8, 24}, {-0.45, -0.15, 0.7, 0.7, -18}, {0.05, -0.55, 0.9, 0.5, 8}, {-0.2, 0.5, 0.6, 0.5, 40}}) do
	part(room, "Rag", Vector3.new(d[3], 0.07, d[4]), TC * CFrame.new(d[1], SEAT + 0.05 + i * 0.02, d[2]) * CFrame.Angles(math.rad(i * 3 - 8), math.rad(d[5]), math.rad(6 - i * 3)), rgb(248, 248, 244), M.SmoothPlastic)
end
part(room, "RagHang", Vector3.new(0.7, 0.07, 0.75), TC * CFrame.new(0.25, SEAT - 0.24, -0.95) * CFrame.Angles(math.rad(68), 0, math.rad(8)), rgb(240, 240, 236), M.SmoothPlastic)
-- ------------------------------------------------------------------ Notenblatt (Buehne x = 60, z = 120)
local PZ = 120
part(room, "PDesk", Vector3.new(12, 0.2, 9), at(DX, 3, PZ), rgb(168, 108, 64), M.WoodPlanks)
local pp = part(room, "PSheet", Vector3.new(2.6, 0.04, 3.4), at(DX, 3.13, PZ), rgb(255, 255, 252))
local pt = part(room, "PTitle", Vector3.new(0.6, 0.02, 2.3), at(DX, 3.16, PZ + 1.2) * CFrame.Angles(0, math.rad(-90), 0), rgb(255, 255, 252))
local pt2 = part(room, "PLine", Vector3.new(1.9, 0.02, 0.07), at(DX, 3.17, PZ + 0.75), rgb(120, 130, 150))
local g1 = txt(pt, Enum.NormalId.Top, "PRESENTATION", rgb(40, 44, 56))
g1.Rotation = 180
local zero = prop("Zero", true)
local zp = part(zero, "ZeroP", Vector3.new(1.9, 0.02, 1.9), at(DX, 3.18, PZ - 0.4) * CFrame.Angles(0, math.rad(-90), 0), rgb(255, 255, 252), nil, {Transparency = 1})
zp:SetAttribute("BaseT", 1)
local g2 = txt(zp, Enum.NormalId.Top, "0", rgb(224, 28, 28))
g2.Rotation = 180
for k = 0, 23 do
	local a = math.rad(k * 15)
	part(zero, "ZRing", Vector3.new(0.3, 0.03, 0.1), at(DX + math.cos(a) * 1.0, 3.17, PZ - 0.4 + math.sin(a) * 1.0) * CFrame.Angles(0, -a + math.rad(90), 0), rgb(224, 28, 28))
end
zero.WorldPivot = at(DX, 3.18, PZ - 0.4)
local pen = prop("RedPen")
local PE = at(DX - 1.62, 3.2, PZ - 0.2) * CFrame.Angles(0, math.rad(12), 0)
part(pen, "PenB", Vector3.new(0.16, 0.16, 1.9), PE, rgb(224, 28, 28))
part(pen, "PenT", Vector3.new(0.1, 0.1, 0.24), PE * CFrame.new(0, 0, -1.05), rgb(40, 40, 44))
pen.WorldPivot = PE

-- ------------------------------------------------------------------ Marken
local function mark(name, x, y, z, yaw, pitch, roll)
	local m = Instance.new("Part")
	m.Name, m.Size, m.Transparency = name, Vector3.new(0.4, 0.4, 0.4), 1
	m.CFrame = at(x, y, z) * CFrame.Angles(0, math.rad(yaw or 0), 0) * CFrame.Angles(math.rad(pitch or 0), 0, 0) * CFrame.Angles(0, 0, math.rad(roll or 0))
	m.Anchored, m.CanCollide, m.CanQuery = true, false, false
	m.Parent = set.Marks
end
mark("CL_Off", 0, -40, -60, 0)
mark("CL_Hero", 0, LIFT, 0, 0)
mark("CL_HeroTurn", 0, LIFT, 0.7, 160)              -- mit dem Stuhl zu Chase umgedreht (Regel-Plakat hinter ihm)
mark("CL_HeroStand", 0.4, 0, -5.8, -70)
mark("CL_HeroStand2", 0.4, 0, -5.8, 10)
mark("CL_HeroBoard", 1.3, 0, -9.8, 176)
mark("CL_Chase", 0, LIFT, 5.6, 0)
mark("CL_Sneak", -2.35, 0, 0.15, -90)                -- vor der Stunde neben dem leeren Stuhl des Helden (Rueckblende)
mark("CL_ChaseUp", 0, 0, 5.75, 0)
mark("CL_Zoe", -COL, LIFT, 0, 0)
mark("CL_ZoeKneel", -3.1, 0, 0.5, -72)
mark("CL_ZoeShow", -3.4, 0, -1.2, -6)
for i, s in ipairs({{COL, 0}, {-COL, 5.6}, {COL, 5.6}, {-COL, 11.2}, {0, 11.2}, {COL, 11.2}}) do mark("CL_Kid" .. i, s[1], LIFT, s[2], 0) end
mark("CL_TeachBoard", 4.2, 0, -9.8, 180)            -- unter dem Regel-Plakat, schaut zur Klasse
mark("CL_TeachNear", 3.0, 0, -4.6, 148)             -- neben dem Pult des Helden, schaut zu ihm
mark("CL_TeachHero", 0, 0, -4.0, 180)               -- direkt vor dem Pult des Helden, schaut ihn an
mark("CL_TeachFront", 2.4, 0, -8.0, 176)            -- vor der Tafel, dem Helden gegenueber
mark("CL_TeachChase", 3.2, 0, 7.5, 16)              -- neben Chase, halb zur Kamera
-- Chases Lauf: aus der Bank, den Gang (x = -3) nach vorn, quer zur Tuer
mark("CL_Run0", -3.4, 0, 5.6, 0)
mark("CL_Run1", -3.4, 0, -4.6, 0)
mark("CL_RunA", 5.4, 0, -5.2, 90)
mark("CL_RunB", -7.4, 0, -5.2, 90)
mark("CL_Jam0", -7.4, 0, -7.6, 90)
mark("CL_Jam1", -11.4, 0.7, -7.3, 90, 0, 58)            -- im Sprung quer durch den Rahmen (Schultern sind breiter als die Tuer)
mark("CL_Jam", -11.9, 0.95, -7.2, 90, 0, 22)            -- verkeilt: der Stuhl beruehrt beide Pfosten
-- der Held neben der Tuer (Klassenseite)
mark("CL_Pat0", -8.6, 0, -6.1, 80)
mark("CL_Pat", -9.7, 0, -5.9, 58)
mark("CL_PatTalk", -8.7, 0, -5.9, -12)
-- im Flur
mark("CL_HallHero0", -15.1, 0, -9.0, 180)
mark("CL_HallHero1", -14.9, 0, -5.2, 180)
mark("CL_HallHero", -16.4, 0, -9.4, 180)
mark("CL_HallChase", -18.7, 0, -14.4, -150)
mark("CL_HallChase1", -17.9, 0, -11.6, 168)
-- Papa
mark("CL_Dad", DX + 0.4, 0, 0.2, 0)
mark("CL_DadDoor", DX - 5.0, 0, -0.2, 0)
mark("CL_DadKid", DX - 9.6, 0, -0.4, 6)
return "Klassenzimmer gebaut: " .. #room:GetDescendants() .. " Teile, " .. #set.Marks:GetChildren() .. " Marken"
