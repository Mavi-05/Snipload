-- Roblox-Stories: Set fuer "I hid my report card in the freezer"
-- Kueche (Kuehl-Gefrier-Kombi zum Aufklappen), Flur mit Haustuer, Keller mit zwei PCs, dazu Marken fuer
-- Figuren und Kameras. Alles weit weg vom Spawn (Ursprung O), damit der Spieler nie im Bild ist.
-- Wird im Edit-Modus ueber execute_luau ausgefuehrt; baut neu, wenn es das Set schon gibt.

local O = Vector3.new(400, 0, 0)
local KELLER = Vector3.new(400, 0, 80)
local NAME = "StorySet_Kitchen"

local old = workspace:FindFirstChild(NAME)
if old then old:Destroy() end
local root = Instance.new("Model")
root.Name = NAME

local function rgb(r, g, b) return Color3.fromRGB(r, g, b) end
local M = Enum.Material

local function part(parent, name, size, cf, color, mat, extra)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color or rgb(200, 200, 200)
	p.Material = mat or M.SmoothPlastic
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if extra then
		for k, v in pairs(extra) do p[k] = v end
	end
	p.Parent = parent
	return p
end

local function folder(parent, name)
	local f = Instance.new("Model")
	f.Name = name
	f.Parent = parent
	return f
end

local function at(base, x, y, z) return CFrame.new(base + Vector3.new(x, y, z)) end

local function ball(parent, name, size, cf, color, mat)
	-- Kugel oder Ellipsoid (Block mit Kugel-Mesh, das sich der Teilgroesse anpasst)
	local p = part(parent, name, size, cf, color, mat)
	local m = Instance.new("SpecialMesh")
	m.MeshType = Enum.MeshType.Sphere
	m.Parent = p
	return p
end

local function cyl(parent, name, height, diameter, cf, color, mat)
	-- Zylinder steht aufrecht (Roblox-Zylinder liegen entlang X)
	local p = part(parent, name, Vector3.new(height, diameter, diameter), cf * CFrame.Angles(0, 0, math.rad(90)), color, mat)
	p.Shape = Enum.PartType.Cylinder
	return p
end

local function label(p, face, text, color, bg, font, scale)
	local g = Instance.new("SurfaceGui")
	g.Name = "Label"
	g.Face = face
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 120
	g.LightInfluence = 0.6
	g.Parent = p
	local t = Instance.new("TextLabel")
	t.Size = UDim2.fromScale(1, 1)
	t.BackgroundColor3 = bg or rgb(255, 255, 255)
	t.BackgroundTransparency = bg and 0 or 1
	t.TextColor3 = color or rgb(20, 20, 20)
	t.Font = font or Enum.Font.FredokaOne
	t.TextScaled = true
	t.Text = text
	t.Parent = g
	if scale then
		local c = Instance.new("UITextSizeConstraint")
		c.MaxTextSize = scale
		c.Parent = t
	end
	return g, t
end

local function light(p, kind, color, brightness, range, extra)
	local l = Instance.new(kind)
	l.Color = color
	l.Brightness = brightness
	l.Range = range
	l.Shadows = true
	if extra then
		for k, v in pairs(extra) do l[k] = v end
	end
	l.Parent = p
	return l
end

-- Farben
local WALL = rgb(242, 233, 218)
local FLOOR = rgb(181, 132, 92)
local CAB = rgb(124, 160, 140)
local TOP = rgb(238, 238, 236)
local WHITE = rgb(246, 246, 246)
local STEEL = rgb(206, 210, 214)
local DARK = rgb(40, 40, 44)
local WOOD = rgb(150, 104, 66)

--------------------------------------------------------------------------------------------- Kueche
local k = folder(root, "Kitchen")
part(k, "Floor", Vector3.new(30, 1, 24), at(O, 0, -0.5, 0), FLOOR, M.WoodPlanks)
part(k, "Ceiling", Vector3.new(30, 1, 24), at(O, 0, 12.5, 0), WHITE, M.Plaster)
-- Rueckwand mit Fenster (x -4..2, y 5..9)
part(k, "WallBackLow", Vector3.new(30, 5, 1), at(O, 0, 2.5, 12.5), WALL, M.Plaster)
part(k, "WallBackHigh", Vector3.new(30, 3, 1), at(O, 0, 10.5, 12.5), WALL, M.Plaster)
part(k, "WallBackL", Vector3.new(11, 4, 1), at(O, -9.5, 7, 12.5), WALL, M.Plaster)
part(k, "WallBackR", Vector3.new(13, 4, 1), at(O, 8.5, 7, 12.5), WALL, M.Plaster)
part(k, "Window", Vector3.new(6, 4, 0.2), at(O, -1, 7, 12.6), rgb(190, 225, 255), M.Glass, {Transparency = 0.55, CastShadow = false})
part(k, "WindowFrameT", Vector3.new(6.4, 0.3, 0.5), at(O, -1, 9.05, 12.2), WHITE)
part(k, "WindowFrameB", Vector3.new(6.6, 0.3, 0.8), at(O, -1, 4.95, 12.1), WHITE)
part(k, "WindowFrameM", Vector3.new(0.2, 4, 0.4), at(O, -1, 7, 12.3), WHITE)
-- Vorderwand mit Uhr und Bildern
part(k, "WallFront", Vector3.new(30, 12, 1), at(O, 0, 6, -12.5), WALL, M.Plaster)
-- linke Wand mit Durchgang zum Flur (z -4..0, Hoehe 8)
part(k, "WallLeftA", Vector3.new(1, 12, 8), at(O, -15.5, 6, -8), WALL, M.Plaster)
part(k, "WallLeftB", Vector3.new(1, 12, 12), at(O, -15.5, 6, 6), WALL, M.Plaster)
part(k, "WallLeftTop", Vector3.new(1, 4, 4), at(O, -15.5, 10, -2), WALL, M.Plaster)
-- rechte Wand mit Kellertuer (z -6..-3)
part(k, "WallRightA", Vector3.new(1, 12, 6), at(O, 15.5, 6, -9), WALL, M.Plaster)
part(k, "WallRightB", Vector3.new(1, 12, 15), at(O, 15.5, 6, 4.5), WALL, M.Plaster)
part(k, "WallRightTop", Vector3.new(1, 4.5, 3), at(O, 15.5, 9.75, -4.5), WALL, M.Plaster)
part(k, "BasementDoor", Vector3.new(0.3, 7.5, 3), at(O, 15.1, 3.75, -4.5), WOOD, M.Wood)
cyl(k, "BasementKnob", 0.2, 0.25, at(O, 14.9, 3.6, -3.4), rgb(200, 170, 90), M.Metal)
-- Fussleisten
part(k, "BaseboardBack", Vector3.new(30, 0.4, 0.15), at(O, 0, 0.2, 11.93), WHITE)
part(k, "BaseboardFront", Vector3.new(30, 0.4, 0.15), at(O, 0, 0.2, -11.93), WHITE)

-- Unterschraenke an der Rueckwand (x -12..6), Arbeitsplatte, Spuele, Herd
part(k, "Cabinets", Vector3.new(18, 2.7, 2.3), at(O, -3, 1.35, 10.85), CAB, M.SmoothPlastic)
part(k, "Kick", Vector3.new(18, 0.3, 2.0), at(O, -3, 0.15, 10.9), DARK)
part(k, "Countertop", Vector3.new(18.4, 0.25, 2.7), at(O, -3, 2.83, 10.75), TOP, M.Marble)
for i = 0, 5 do
	local x = -11.25 + i * 3
	part(k, "CabDoor" .. i, Vector3.new(2.8, 2.2, 0.1), at(O, x, 1.55, 9.66), rgb(136, 172, 152))
	part(k, "CabHandle" .. i, Vector3.new(0.8, 0.1, 0.12), at(O, x, 2.35, 9.58), DARK, M.Metal)
end
part(k, "Backsplash", Vector3.new(18, 2.0, 0.15), at(O, -3, 3.95, 11.93), WHITE, M.CeramicTiles)   -- endet unter dem Fenster
part(k, "SinkBasin", Vector3.new(3, 0.3, 1.6), at(O, -1, 2.8, 10.7), rgb(170, 175, 180), M.Metal)
cyl(k, "FaucetBase", 0.6, 0.3, at(O, -1, 3.2, 11.6), STEEL, M.Metal)
part(k, "FaucetArm", Vector3.new(0.18, 0.18, 1.0), at(O, -1, 3.5, 11.2), STEEL, M.Metal)
part(k, "StoveTop", Vector3.new(3, 0.12, 2.2), at(O, -8, 3.0, 10.75), DARK, M.Glass)
for i, off in ipairs({Vector3.new(-0.7, 0, -0.5), Vector3.new(0.7, 0, -0.5), Vector3.new(-0.7, 0, 0.5), Vector3.new(0.7, 0, 0.5)}) do
	cyl(k, "Burner" .. i, 0.04, 0.9, at(O, -8 + off.X, 3.07, 10.75 + off.Z), rgb(70, 70, 74), M.Metal)
end
part(k, "OvenDoor", Vector3.new(2.8, 2.0, 0.12), at(O, -8, 1.5, 9.62), DARK, M.Glass)
-- Oberschraenke
part(k, "UpperL", Vector3.new(7, 3, 1.4), at(O, -8.5, 8.5, 11.3), CAB)
part(k, "UpperR", Vector3.new(3.5, 3, 1.4), at(O, 4.25, 8.5, 11.3), CAB)
-- Obstschale neben dem Kuehlschrank
local bowl = folder(k, "FruitBowl")
cyl(bowl, "Bowl", 0.45, 1.5, at(O, 4.6, 3.18, 10.4), rgb(250, 250, 250), M.Plastic)
ball(bowl, "Apple1", Vector3.new(0.45, 0.45, 0.45), at(O, 4.35, 3.55, 10.3), rgb(205, 40, 45))
ball(bowl, "Apple2", Vector3.new(0.45, 0.45, 0.45), at(O, 4.85, 3.55, 10.55), rgb(120, 190, 60))
ball(bowl, "Orange", Vector3.new(0.48, 0.48, 0.48), at(O, 4.6, 3.6, 10.15), rgb(245, 145, 30))
part(bowl, "Banana", Vector3.new(0.9, 0.22, 0.25), at(O, 4.65, 3.68, 10.5) * CFrame.Angles(0, 0.4, 0.2), rgb(250, 215, 70))
for _, p in ipairs(bowl:GetChildren()) do p.Anchored = true end

-- Kuehl-Gefrier-Kombi (links Gefrierfach mit Tuer zum Aufklappen, rechts Kuehlschrank)
local fr = folder(k, "Fridge")
local FX0, FX1, FZ0, FZ1, FH = 7, 11.6, 9.2, 12, 7.2
part(fr, "Back", Vector3.new(4.6, FH, 0.2), at(O, 9.3, FH / 2, 11.9), WHITE)
part(fr, "SideL", Vector3.new(0.2, FH, 2.8), at(O, FX0 + 0.1, FH / 2, 10.6), WHITE)
part(fr, "SideR", Vector3.new(0.2, FH, 2.8), at(O, FX1 - 0.1, FH / 2, 10.6), WHITE)
part(fr, "Top", Vector3.new(4.6, 0.2, 2.8), at(O, 9.3, FH - 0.1, 10.6), WHITE)
part(fr, "Bottom", Vector3.new(4.6, 0.5, 2.8), at(O, 9.3, 0.25, 10.6), DARK)
part(fr, "Divider", Vector3.new(0.15, FH, 2.6), at(O, 9.3, FH / 2, 10.7), WHITE)
part(fr, "FreezerInside", Vector3.new(2.0, FH - 0.8, 0.05), at(O, 8.2, FH / 2, 11.75), rgb(222, 236, 246), M.SmoothPlastic)
for i, y in ipairs({2.0, 3.4, 4.8, 6.1}) do
	part(fr, "Shelf" .. i, Vector3.new(2.05, 0.08, 2.4), at(O, 8.2, y, 10.6), rgb(215, 235, 245), M.Glass, {Transparency = 0.3})
end
local fl = part(fr, "FreezerLight", Vector3.new(0.6, 0.05, 0.3), at(O, 8.2, FH - 0.35, 11.2), rgb(230, 245, 255), M.Neon)
light(fl, "PointLight", rgb(210, 235, 255), 1.2, 7, {Enabled = false, Name = "Glow"})
-- Tuer des Gefrierfachs: Modell mit Scharnier links (PrimaryPart), oeffnet um -105 Grad
local fd = folder(fr, "FreezerDoor")
local hinge = part(fd, "Hinge", Vector3.new(0.1, FH, 0.1), at(O, FX0, FH / 2, FZ0 - 0.15), WHITE, nil, {Transparency = 1, CanCollide = false})
part(fd, "Panel", Vector3.new(2.28, FH - 0.1, 0.3), at(O, FX0 + 1.15, FH / 2, FZ0 - 0.15), rgb(240, 241, 243))
part(fd, "Handle", Vector3.new(0.15, 3.2, 0.25), at(O, FX0 + 2.05, 3.9, FZ0 - 0.45), STEEL, M.Metal)
part(fd, "InnerShelf", Vector3.new(1.8, 0.1, 0.4), at(O, FX0 + 1.15, 2.6, FZ0 + 0.15), rgb(220, 232, 240))
fd.PrimaryPart = hinge
local frd = folder(fr, "FridgeDoor")
local hinge2 = part(frd, "Hinge", Vector3.new(0.1, FH, 0.1), at(O, FX1, FH / 2, FZ0 - 0.15), WHITE, nil, {Transparency = 1, CanCollide = false})
part(frd, "Panel", Vector3.new(2.28, FH - 0.1, 0.3), at(O, FX1 - 1.15, FH / 2, FZ0 - 0.15), rgb(240, 241, 243))
part(frd, "Handle", Vector3.new(0.15, 3.2, 0.25), at(O, FX1 - 2.05, 3.9, FZ0 - 0.45), STEEL, M.Metal)
frd.PrimaryPart = hinge2
for _, d in ipairs({fd, frd}) do
	for _, p in ipairs(d:GetChildren()) do p.CanCollide = false end
end

--------------------------------------------------------------------------------------------- Requisiten
local props = folder(root, "Props")
local function prop(name, size, cf, color, mat, hidden)
	local p = part(props, name, size, cf, color, mat, {CanCollide = false})
	if hidden then p.Transparency = 1 p:SetAttribute("Hidden", true) end
	return p
end
-- Gefrorene Erbsen (gruen) auf dem mittleren Fach, vorne
local peas = prop("Peas", Vector3.new(1.1, 0.3, 0.8), at(O, 8.1, 3.6, 10.0), rgb(70, 165, 75), M.SmoothPlastic)
label(peas, Enum.NormalId.Top, "PEAS", rgb(255, 255, 255), rgb(60, 150, 65))
-- Zeugnis (spaeter hinter den Erbsen): weisses Blatt mit rotem F
local card = prop("ReportCard", Vector3.new(0.85, 1.1, 0.03), at(O, 8.0, 4.0, 10.45), rgb(255, 255, 255), M.SmoothPlastic)
do
	local g = Instance.new("SurfaceGui")
	g.Name = "Label"
	g.Face = Enum.NormalId.Front
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 200
	g.LightInfluence = 0.5
	g.Parent = card
	local bg = Instance.new("Frame")
	bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = rgb(255, 255, 255)
	bg.Parent = g
	local function tl(text, y, h, color, font)
		local t = Instance.new("TextLabel")
		t.BackgroundTransparency = 1
		t.Position = UDim2.fromScale(0.06, y)
		t.Size = UDim2.fromScale(0.88, h)
		t.TextScaled = true
		t.Font = font or Enum.Font.GothamBold
		t.TextColor3 = color
		t.Text = text
		t.Parent = bg
		return t
	end
	tl("REPORT CARD", 0.05, 0.12, rgb(40, 40, 60))
	tl("Reading   B", 0.22, 0.09, rgb(70, 70, 80), Enum.Font.Gotham)
	tl("Science   C", 0.33, 0.09, rgb(70, 70, 80), Enum.Font.Gotham)
	tl("Math", 0.46, 0.1, rgb(70, 70, 80), Enum.Font.GothamBold)
	local f = tl("F", 0.55, 0.42, rgb(225, 30, 35), Enum.Font.FredokaOne)
	f.Rotation = -8
end
card.Transparency = 1
card:SetAttribute("Hidden", true)
for _, d in ipairs(card:GetDescendants()) do
	if d:IsA("SurfaceGui") then d.Enabled = false end
end
-- Altes Zeugnis von Papa (gelb, zerknittert, 1996)
local oldc = prop("OldCard", Vector3.new(0.85, 1.1, 0.03), at(O, 8.1, 3.9, 10.0), rgb(236, 214, 140), M.Fabric, true)
do
	local g = Instance.new("SurfaceGui")
	g.Name = "Label"
	g.Face = Enum.NormalId.Front
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = 200
	g.LightInfluence = 0.5
	g.Enabled = false
	g.Parent = oldc
	local function tl(text, y, h, color, font)
		local t = Instance.new("TextLabel")
		t.BackgroundTransparency = 1
		t.Position = UDim2.fromScale(0.06, y)
		t.Size = UDim2.fromScale(0.88, h)
		t.TextScaled = true
		t.Font = font or Enum.Font.Garamond
		t.TextColor3 = color
		t.Text = text
		t.Parent = g
		return t
	end
	tl("REPORT CARD  1996", 0.05, 0.12, rgb(90, 70, 40), Enum.Font.GothamBold)
	tl("Mark Dawson", 0.2, 0.1, rgb(90, 70, 40), Enum.Font.Garamond)
	tl("Math", 0.42, 0.1, rgb(90, 70, 40), Enum.Font.GothamBold)
	local f = tl("F", 0.52, 0.44, rgb(200, 40, 30), Enum.Font.FredokaOne)
	f.Rotation = 10
end
prop("IceCream", Vector3.new(0.8, 0.7, 0.8), at(O, 8.6, 5.25, 10.4), rgb(250, 230, 240), M.SmoothPlastic)
local fish = prop("FishSticks", Vector3.new(1.2, 0.5, 0.7), at(O, 8.2, 2.3, 10.2), rgb(40, 110, 200), M.SmoothPlastic)
label(fish, Enum.NormalId.Front, "FISH STICKS", rgb(255, 230, 80), rgb(40, 110, 200))
prop("IceTray", Vector3.new(1.1, 0.18, 0.5), at(O, 8.2, 6.22, 10.3), rgb(245, 250, 255), M.Glass)
local pop = prop("Popsicle", Vector3.new(0.18, 0.55, 0.1), at(O, 8.7, 6.35, 10.2), rgb(240, 90, 120), M.SmoothPlastic)
local stick = prop("PopsicleStick", Vector3.new(0.06, 0.3, 0.04), at(O, 8.7, 6.0, 10.2), rgb(225, 195, 140), M.Wood)
local money = prop("Money", Vector3.new(0.8, 0.02, 0.4), at(O, 3, 3.0, 7), rgb(130, 190, 120), M.SmoothPlastic, true)
label(money, Enum.NormalId.Top, "$5", rgb(30, 90, 40), rgb(150, 205, 140))
for i = 1, 3 do
	local b = prop("Bag" .. i, Vector3.new(1.0, 1.3, 0.7), at(O, -25, 0.65, -2 + i), rgb(196, 160, 112), M.Cardboard, true)
	b:SetAttribute("Group", "Bags")
end
-- Kochmuetze fuer Papa (wird an den Kopf gehaengt)
local hat = folder(props, "ChefHat")
cyl(hat, "Band", 0.55, 1.25, at(O, 0, -50, 0), rgb(250, 250, 250), M.Fabric)
local puff = ball(hat, "Puff", Vector3.new(1.55, 1.0, 1.55), at(O, 0, -49.45, 0), rgb(252, 252, 252), M.Fabric)
for _, p in ipairs(hat:GetChildren()) do p.CanCollide = false p.Transparency = 1 end
hat:SetAttribute("Hidden", true)
hat.PrimaryPart = hat:FindFirstChild("Band")
-- Mathe-Hausaufgabe fuer den Tisch am Abend
local hw = prop("Homework", Vector3.new(1.4, 0.02, 1.0), at(O, -4.6, 2.78, -2.6), rgb(255, 255, 255), M.SmoothPlastic, true)
label(hw, Enum.NormalId.Top, "3/4 + 1/8 = ?", rgb(30, 30, 60))

--------------------------------------------------------------------------------------------- Tisch, Lampen, Deko
local t = folder(k, "Table")
part(t, "Top", Vector3.new(6.5, 0.3, 4.2), at(O, -4, 2.6, -3), rgb(198, 150, 104), M.Wood)
for _, s in ipairs({{-2.9, -1.8}, {2.9, -1.8}, {-2.9, 1.8}, {2.9, 1.8}}) do
	part(t, "Leg", Vector3.new(0.3, 2.45, 0.3), at(O, -4 + s[1], 1.225, -3 + s[2]), rgb(170, 125, 85), M.Wood)
end
local function chair(name, x, z, yaw)
	local c = folder(t, name)
	local base = at(O, x, 0, z) * CFrame.Angles(0, math.rad(yaw), 0)
	part(c, "Seat", Vector3.new(1.7, 0.25, 1.7), base * CFrame.new(0, 1.6, 0), rgb(120, 160, 190))
	part(c, "Back", Vector3.new(1.7, 2.0, 0.25), base * CFrame.new(0, 2.7, 0.75), rgb(120, 160, 190))
	for _, s in ipairs({{-0.7, -0.7}, {0.7, -0.7}, {-0.7, 0.7}, {0.7, 0.7}}) do
		part(c, "Leg", Vector3.new(0.18, 1.5, 0.18), base * CFrame.new(s[1], 0.75, s[2]), DARK, M.Metal)
	end
end
chair("ChairKid", -5.6, -5.6, 180)
chair("ChairDad", -2.4, -5.6, 180)
chair("ChairMom", -5.6, -0.4, 0)
chair("ChairSis", -2.4, -0.4, 0)
-- Haengelampe ueber dem Tisch (abends an)
local lamp = folder(k, "TableLamp")
part(lamp, "Cord", Vector3.new(0.06, 3.5, 0.06), at(O, -4, 10.25, -3), DARK)
local shade = cyl(lamp, "Shade", 0.9, 2.0, at(O, -4, 8.1, -3), rgb(40, 60, 70), M.Metal)
local bulb = ball(lamp, "Bulb", Vector3.new(0.5, 0.5, 0.5), at(O, -4, 7.55, -3), rgb(255, 230, 180), M.Neon)
light(bulb, "PointLight", rgb(255, 214, 160), 1.6, 16, {Name = "Glow"})
-- Deckenlampen
for i, x in ipairs({-6, 6}) do
	local l = part(k, "CeilingLight" .. i, Vector3.new(2.2, 0.2, 2.2), at(O, x, 11.9, 2), rgb(255, 248, 235), M.Neon)
	light(l, "PointLight", rgb(255, 238, 215), 1.1, 22, {Name = "Glow"})
end
-- Uhr und Bilder an der Vorderwand
ball(k, "Clock", Vector3.new(2.0, 2.0, 0.2), at(O, 4, 8, -11.95), WHITE)
part(k, "Frame1", Vector3.new(2.4, 1.8, 0.15), at(O, -6, 7, -11.9), rgb(70, 50, 35), M.Wood)
part(k, "Pic1", Vector3.new(2.0, 1.4, 0.05), at(O, -6, 7, -11.8), rgb(120, 180, 220))
part(k, "Frame2", Vector3.new(1.6, 2.2, 0.15), at(O, -2.5, 7.2, -11.9), rgb(70, 50, 35), M.Wood)
part(k, "Pic2", Vector3.new(1.2, 1.8, 0.05), at(O, -2.5, 7.2, -11.8), rgb(235, 180, 120))
part(k, "Plant", Vector3.new(1.0, 1.4, 1.0), at(O, 13.5, 0.7, -10.5), rgb(150, 90, 60), M.Cardboard)
ball(k, "PlantLeaves", Vector3.new(1.8, 1.8, 1.8), at(O, 13.5, 2.1, -10.5), rgb(70, 150, 70), M.Grass)

--------------------------------------------------------------------------------------------- Flur mit Haustuer
local h = folder(root, "Hallway")
part(h, "Floor", Vector3.new(12, 1, 8), at(O, -21.5, -0.5, -2), FLOOR, M.WoodPlanks)
part(h, "Ceiling", Vector3.new(12, 1, 8), at(O, -21.5, 12.5, -2), WHITE, M.Plaster)
part(h, "WallN", Vector3.new(12, 12, 1), at(O, -21.5, 6, 2.5), rgb(214, 226, 236), M.Plaster)
part(h, "WallS", Vector3.new(12, 12, 1), at(O, -21.5, 6, -6.5), rgb(214, 226, 236), M.Plaster)
part(h, "WallEndTop", Vector3.new(1, 4, 8), at(O, -28, 10, -2), rgb(214, 226, 236), M.Plaster)
part(h, "WallEndL", Vector3.new(1, 8, 2), at(O, -28, 4, -5), rgb(214, 226, 236), M.Plaster)
part(h, "WallEndR", Vector3.new(1, 8, 2), at(O, -28, 4, 1), rgb(214, 226, 236), M.Plaster)
local door = folder(h, "FrontDoor")
local dh = part(door, "Hinge", Vector3.new(0.1, 8, 0.1), at(O, -27.6, 4, 0), WOOD, nil, {Transparency = 1, CanCollide = false})
part(door, "Panel", Vector3.new(0.35, 7.9, 4), at(O, -27.6, 4, -2), rgb(160, 52, 45), M.Wood)
ball(door, "Knob", Vector3.new(0.35, 0.35, 0.35), at(O, -27.3, 3.8, -3.5), rgb(215, 180, 90), M.Metal)
door.PrimaryPart = dh
for _, p in ipairs(door:GetChildren()) do p.CanCollide = false end
part(h, "Outside", Vector3.new(0.5, 8, 4), at(O, -29.5, 4, -2), rgb(250, 252, 255), M.Neon)
part(h, "Mat", Vector3.new(2.5, 0.05, 3), at(O, -26, 0.03, -2), rgb(120, 70, 50), M.Fabric)
part(h, "CoatRack", Vector3.new(0.3, 6, 0.3), at(O, -18, 3, 1.6), rgb(90, 60, 40), M.Wood)
local hl = part(h, "Light", Vector3.new(1.5, 0.2, 1.5), at(O, -21.5, 11.9, -2), rgb(255, 248, 235), M.Neon)
light(hl, "PointLight", rgb(255, 238, 215), 1.0, 16, {Name = "Glow"})

--------------------------------------------------------------------------------------------- Keller mit zwei PCs
local b = folder(root, "Basement")
part(b, "Floor", Vector3.new(20, 1, 16), at(KELLER, 0, -0.5, 0), rgb(150, 150, 150), M.Concrete)
part(b, "Ceiling", Vector3.new(20, 1, 16), at(KELLER, 0, 12.5, 0), rgb(120, 110, 100), M.Wood)
part(b, "WallBack", Vector3.new(20, 12, 1), at(KELLER, 0, 6, 8.5), rgb(160, 160, 158), M.Concrete)
part(b, "WallFront", Vector3.new(20, 12, 1), at(KELLER, 0, 6, -8.5), rgb(160, 160, 158), M.Concrete)
part(b, "WallLeft", Vector3.new(1, 12, 16), at(KELLER, -10.5, 6, 0), rgb(160, 160, 158), M.Concrete)
part(b, "WallRight", Vector3.new(1, 12, 16), at(KELLER, 10.5, 6, 0), rgb(160, 160, 158), M.Concrete)
-- Treppe an der linken Wand, von oben (hinten) nach unten (vorne)
for i = 0, 9 do
	part(b, "Step" .. i, Vector3.new(3, 0.35, 1.2), at(KELLER, -8.4, 11.2 - i * 1.15, 6.5 - i * 1.2), rgb(150, 110, 70), M.Wood)
end
part(b, "Rail", Vector3.new(0.15, 0.15, 13), at(KELLER, -6.8, 8.2, 1.1) * CFrame.Angles(math.rad(-43), 0, 0), rgb(90, 70, 50), M.Wood)
local function desk(name, x)
	local d = folder(b, name)
	part(d, "Top", Vector3.new(4.2, 0.25, 2.2), at(KELLER, x, 2.7, 6.6), rgb(60, 60, 66), M.Wood)
	for _, s in ipairs({-1.9, 1.9}) do
		part(d, "Leg", Vector3.new(0.25, 2.6, 2.0), at(KELLER, x + s, 1.3, 6.6), rgb(50, 50, 55))
	end
	part(d, "Monitor", Vector3.new(2.6, 1.6, 0.15), at(KELLER, x, 4.0, 7.2), rgb(20, 20, 24))
	local scr = part(d, "Screen", Vector3.new(2.4, 1.4, 0.05), at(KELLER, x, 4.0, 7.11), rgb(60, 120, 255), M.Neon)
	light(scr, "SurfaceLight", rgb(110, 150, 255), 1.2, 10, {Face = Enum.NormalId.Front, Name = "Glow"})
	part(d, "Stand", Vector3.new(0.3, 0.7, 0.3), at(KELLER, x, 3.1, 7.25), rgb(20, 20, 24))
	part(d, "Keyboard", Vector3.new(1.8, 0.08, 0.6), at(KELLER, x, 2.86, 6.1), rgb(30, 30, 34))
	local pc = part(d, "Tower", Vector3.new(1.0, 2.2, 2.0), at(KELLER, x + 2.9, 1.1, 6.6), rgb(25, 25, 30))
	part(d, "RGB", Vector3.new(0.05, 1.8, 0.1), at(KELLER, x + 2.38, 1.1, 5.65), rgb(255, 60, 200), M.Neon)
	return d, pc
end
desk("DeskKid", -2.2)
desk("DeskDad", 3.6)
part(b, "Box1", Vector3.new(2, 1.6, 2), at(KELLER, 8, 0.8, -5), rgb(196, 160, 112), M.Cardboard)
part(b, "Box2", Vector3.new(1.6, 1.2, 1.6), at(KELLER, 7.8, 2.2, -5.2), rgb(190, 152, 104), M.Cardboard)
local bulb2 = ball(b, "Bulb", Vector3.new(0.6, 0.6, 0.6), at(KELLER, 1, 10.6, 2), rgb(255, 220, 160), M.Neon)
light(bulb2, "PointLight", rgb(255, 205, 150), 1.4, 22, {Name = "Glow"})
-- Papas PC zum Tragen (versteckt, bis er ihn die Treppe runterbringt)
local carry = prop("CarryPC", Vector3.new(0.9, 1.8, 1.7), at(KELLER, -8.4, 12, 6), rgb(25, 25, 30), M.SmoothPlastic, true)
local rgbs = prop("CarryPCRGB", Vector3.new(0.05, 1.5, 0.08), at(KELLER, -8.0, 12, 5.2), rgb(80, 255, 140), M.Neon, true)
rgbs:SetAttribute("Follow", "CarryPC")

--------------------------------------------------------------------------------------------- Cookie-Story
-- "My mom set a trap for the cookie thief": Keksdose mit Glas, Mehl auf dem Boden, Hasen-Pantoffel-Spuren,
-- Stuhl-Weg fuer den Jungen, Lichtschalter, Unterschrank-Licht, Mondlicht, Kaffee fuer Papa, Nachtisch.
-- Requisiten aus dem Creator Store werden per GetObjects geladen (nur im Edit-Modus/Plugin), Skripte fliegen raus.
local function asset(id)
	local ok, objs = pcall(function() return game:GetObjects("rbxassetid://" .. id) end)
	if not ok or not objs or not objs[1] then return nil end
	local o = objs[1]
	for _, d in ipairs(o:GetDescendants()) do
		if d:IsA("LuaSourceContainer") or d:IsA("Camera") then d:Destroy() end
	end
	for _, d in ipairs(o:IsA("BasePart") and {o} or o:GetDescendants()) do
		if d:IsA("BasePart") then d.Anchored = true d.CanCollide = false d.CanQuery = false end
	end
	return o
end

local COOKIE_ID = 11641572923                -- "Chocolate Chip Cookie" (Mesh mit Textur)
local cookieTmpl = asset(COOKIE_ID)
local function cookie(parent, name, cf, size)
	local c
	if cookieTmpl then
		c = cookieTmpl:Clone()
		c.Name = name
		c.Size = Vector3.new(size or 0.6, (size or 0.6) * 0.18, size or 0.6)
		c.CFrame = cf
		c.Parent = parent
	else
		c = cyl(parent, name, 0.1, size or 0.6, cf, rgb(205, 150, 85))
	end
	return c
end

-- Keksdose (Glas) auf der Arbeitsplatte zwischen Herd und Spuele; Pivot = Mitte des Glases
local CT = 2.955                              -- Oberkante Arbeitsplatte
local JX, JZ = -4.6, 10.4
local jar = Instance.new("Model")
jar.Name = "CookieJar"
jar.Parent = props
local glass = cyl(jar, "Glass", 1.3, 1.05, at(O, JX, CT + 0.65, JZ), rgb(215, 235, 245), M.SmoothPlastic)
glass.Transparency = 0.5
glass.Reflectance = 0.2
glass:SetAttribute("BaseT", 0.5)
glass.CastShadow = false
cyl(jar, "Bottom", 0.06, 1.0, at(O, JX, CT + 0.03, JZ), rgb(225, 240, 248), M.SmoothPlastic)
cyl(jar, "Rim", 0.1, 1.09, at(O, JX, CT + 1.27, JZ), rgb(235, 245, 250), M.SmoothPlastic)
cyl(jar, "Lid", 0.18, 1.14, at(O, JX, CT + 1.39, JZ), rgb(150, 98, 58), M.Wood)
ball(jar, "Knob", Vector3.new(0.32, 0.26, 0.32), at(O, JX, CT + 1.58, JZ), rgb(120, 76, 44), M.Wood)
local tag = part(jar, "Tag", Vector3.new(0.62, 0.3, 0.02), at(O, JX, CT + 0.95, JZ - 0.535), rgb(255, 245, 225), M.SmoothPlastic)
label(tag, Enum.NormalId.Front, "COOKIES", rgb(150, 80, 40), rgb(255, 245, 225))
jar.PrimaryPart = glass
-- voll: 12 Kekse kreuz und quer gestapelt; fast leer: 1 Keks am Boden
local full = Instance.new("Model")
full.Name = "CookiesFull"
full.Parent = jar
local rnd = Random.new(7)
for i = 1, 12 do
	local y = CT + 0.12 + (i - 1) * 0.085
	local ox, oz = (i % 2 == 0) and 0.14 or -0.12, (i % 3 == 0) and 0.1 or -0.08
	cookie(full, "Cookie" .. i, at(O, JX + ox, y, JZ + oz) * CFrame.Angles(math.rad(rnd:NextNumber(-22, 22)), rnd:NextNumber(0, 6.28), math.rad(rnd:NextNumber(-22, 22))), 0.62)
end
local few = Instance.new("Model")
few.Name = "CookiesFew"
few.Parent = jar
few:SetAttribute("Hidden", true)
cookie(few, "Cookie1", at(O, JX + 0.1, CT + 0.11, JZ - 0.05) * CFrame.Angles(math.rad(8), 0.6, math.rad(-12)), 0.62)
for _, d in ipairs(few:GetDescendants()) do if d:IsA("BasePart") then d.Transparency = 1 end end

-- einzelne Kekse fuer die Haende (versteckt)
for _, n in ipairs({"CookieKid", "CookieMomL", "CookieMomR", "CookieKidEnd"}) do
	local c = cookie(props, n, at(O, JX, CT + 3, JZ), 0.62)
	c.Transparency = 1
	c:SetAttribute("Hidden", true)
end

-- Mehltuete (Papier, Aufschrift), mit Staub beim Ausschuetten
local bag = Instance.new("Model")
bag.Name = "FlourBag"
bag.Parent = props
local bagBody = part(bag, "Body", Vector3.new(0.95, 1.35, 0.62), at(O, 3.0, CT + 0.675, 11.2), rgb(246, 242, 232), M.Fabric)
part(bag, "Fold", Vector3.new(0.97, 0.16, 0.64), at(O, 3.0, CT + 1.3, 11.2), rgb(232, 226, 212), M.Fabric)
label(bagBody, Enum.NormalId.Front, "FLOUR", rgb(40, 90, 170), nil, Enum.Font.FredokaOne)
bag.PrimaryPart = bagBody
local spout = part(bag, "Spout", Vector3.new(0.3, 0.1, 0.3), at(O, 3.0, CT + 1.4, 11.2), rgb(246, 242, 232), M.Fabric, {Transparency = 1})
spout:SetAttribute("BaseT", 1)
local dust = Instance.new("ParticleEmitter")
dust.Name = "Dust"
dust.Enabled = false
dust.Color = ColorSequence.new(rgb(255, 255, 252))
dust.LightEmission = 0.15
dust.Size = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1.4)})
dust.Transparency = NumberSequence.new({NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1)})
dust.Lifetime = NumberRange.new(0.6, 1.2)
dust.Rate = 90
dust.Speed = NumberRange.new(2, 4)
dust.SpreadAngle = Vector2.new(25, 25)
dust.Acceleration = Vector3.new(0, -14, 0)
dust.EmissionDirection = Enum.NormalId.Bottom
dust.Parent = spout

-- Mehl auf dem ganzen Kuechenboden (startet unsichtbar, wird beim Ausschuetten eingeblendet)
local flour = prop("Flour", Vector3.new(30, 0.04, 24), at(O, 0, 0.02, 0), rgb(250, 248, 242), M.Sand)
flour.CastShadow = false
flour:SetAttribute("Faded", true)
flour.Transparency = 1

-- Hasen-Pantoffel-Spuren im Mehl: von der Flurtuer bis vor die Keksdose (versteckt bis zum Licht)
local prints = Instance.new("Model")
prints.Name = "Prints"
prints.Parent = props
prints:SetAttribute("Hidden", true)
local P0, P1 = Vector3.new(-14.2, 0, -1.7), Vector3.new(-3.4, 0, 8.3)
local N = 12
local PRINT = rgb(150, 112, 80)
for i = 0, N - 1 do
	local a = i / (N - 1)
	local bend = math.sin(a * math.pi) * 1.2
	local dir = (P1 - P0).Unit
	local side = Vector3.new(-dir.Z, 0, dir.X)
	local pos = P0:Lerp(P1, a) + side * (bend + ((i % 2 == 0) and 0.32 or -0.32))
	local cf = CFrame.lookAt(O + pos + Vector3.new(0, 0.05, 0), O + pos + dir + Vector3.new(0, 0.05, 0))
	ball(prints, "Sole" .. i, Vector3.new(0.58, 0.03, 0.98), cf, PRINT, M.SmoothPlastic)
	for _, s in ipairs({-1, 1}) do
		ball(prints, "Ear" .. i .. "_" .. s, Vector3.new(0.19, 0.03, 0.48), cf * CFrame.new(s * 0.16, 0, -0.72) * CFrame.Angles(0, math.rad(s * -14), 0), PRINT, M.SmoothPlastic)
	end
end
for _, d in ipairs(prints:GetDescendants()) do if d:IsA("BasePart") then d.CastShadow = false d.Transparency = 1 end end

-- Stuehle als Weg von der Tuer bis zur Arbeitsplatte (versteckt bis Mitternacht)
local CHAIRS = {{-12.6, -1.4}, {-10.2, 1.8}, {-7.8, 4.9}, {-5.6, 7.9}}
for i, c in ipairs(CHAIRS) do
	local ch = Instance.new("Model")
	ch.Name = "PathChair" .. i
	ch.Parent = props
	ch:SetAttribute("Hidden", true)
	local yaw = (i == #CHAIRS) and 160 or -143 + (i % 2) * 18
	local base = at(O, c[1], 0, c[2]) * CFrame.Angles(0, math.rad(yaw), 0)
	part(ch, "Seat", Vector3.new(1.7, 0.25, 1.7), base * CFrame.new(0, 1.6, 0), rgb(120, 160, 190))
	part(ch, "Back", Vector3.new(1.7, 2.0, 0.25), base * CFrame.new(0, 2.7, 0.75), rgb(120, 160, 190))
	for _, s in ipairs({{-0.7, -0.7}, {0.7, -0.7}, {-0.7, 0.7}, {0.7, 0.7}}) do
		part(ch, "Leg", Vector3.new(0.18, 1.5, 0.18), base * CFrame.new(s[1], 0.75, s[2]), DARK, M.Metal)
	end
	for _, d in ipairs(ch:GetDescendants()) do if d:IsA("BasePart") then d.Transparency = 1 d.CanCollide = false end end
end

-- Lichtschalter an der Rueckwand (Fliesenspiegel) links von der Dose
local sw = Instance.new("Model")
sw.Name = "LightSwitch"
sw.Parent = props
local plate = part(sw, "Plate", Vector3.new(0.42, 0.62, 0.05), at(O, -6.7, 4.35, 11.84), rgb(250, 250, 248), M.SmoothPlastic)
sw.PrimaryPart = plate
part(sw, "SwitchOff", Vector3.new(0.14, 0.24, 0.08), at(O, -6.7, 4.29, 11.79) * CFrame.Angles(math.rad(-18), 0, 0), rgb(235, 235, 232))
local on = part(sw, "SwitchOn", Vector3.new(0.14, 0.24, 0.08), at(O, -6.7, 4.41, 11.79) * CFrame.Angles(math.rad(18), 0, 0), rgb(235, 235, 232))
on.Transparency = 1
on:SetAttribute("Hidden", true)

-- Unterschrank-Licht (geht nachts mit dem Schalter an)
for i, x in ipairs({-10.5, -7.0}) do
	local l = part(k, "CounterLight" .. i, Vector3.new(2.6, 0.06, 0.3), at(O, x, 6.97, 11.1), rgb(255, 240, 210), M.Neon)
	light(l, "SpotLight", rgb(255, 228, 190), 2.2, 12, {Face = Enum.NormalId.Bottom, Angle = 110, Name = "Glow"})
end
-- Mondlicht durchs Fenster (nur in der dunklen Nacht an)
local moon = part(k, "MoonGlow", Vector3.new(0.5, 0.5, 0.5), CFrame.lookAt(O + Vector3.new(-1, 10.5, 16), O + Vector3.new(-3.5, 0, 6.5)), rgb(0, 0, 0), M.SmoothPlastic, {Transparency = 1, CastShadow = false})
light(moon, "SpotLight", rgb(150, 170, 255), 3, 30, {Face = Enum.NormalId.Front, Angle = 38, Enabled = false, Name = "Glow"})

-- Kaffeebecher fuer Papa (mit Dampf), versteckt bis zum Morgen
local mug = asset(12380346849)
if mug then
	mug.Name = "CoffeeMug"
	if mug:IsA("Model") then
		mug:ScaleTo(1.3)
		mug:PivotTo(at(O, 5.6, CT + 0.45, 10.6))
	end
	mug.Parent = props
	mug:SetAttribute("Hidden", true)
	for _, d in ipairs(mug:GetDescendants()) do
		if d:IsA("BasePart") then d:SetAttribute("BaseT", d.Transparency) d.Transparency = 1 end
	end
end

-- Nachtisch (Schokopudding auf Teller) fuer Mamas Platz am Tisch
local dessert = Instance.new("Model")
dessert.Name = "Dessert"
dessert.Parent = props
dessert:SetAttribute("Hidden", true)
local plateD = cyl(dessert, "Plate", 0.08, 1.1, at(O, -5.6, 2.79, -1.7), rgb(252, 252, 252), M.SmoothPlastic)
cyl(dessert, "Pudding", 0.5, 0.62, at(O, -5.6, 3.08, -1.7), rgb(96, 56, 34), M.SmoothPlastic)
ball(dessert, "Cream", Vector3.new(0.5, 0.25, 0.5), at(O, -5.6, 3.38, -1.7), rgb(255, 250, 240), M.SmoothPlastic)
ball(dessert, "Cherry", Vector3.new(0.18, 0.18, 0.18), at(O, -5.6, 3.55, -1.7), rgb(210, 30, 40), M.SmoothPlastic)
dessert.PrimaryPart = plateD
for _, d in ipairs(dessert:GetDescendants()) do if d:IsA("BasePart") then d.Transparency = 1 end end

-- Schoko im Gesicht (haengt sich per hold an Mamas Kopf; versteckt bis sie erwischt wird)
local choco = Instance.new("Model")
choco.Name = "ChocoSmudge"
choco.Parent = props
choco:SetAttribute("Hidden", true)
local cc = at(O, 0, 30, 0)
local center = part(choco, "Center", Vector3.new(0.05, 0.05, 0.05), cc, rgb(0, 0, 0), M.SmoothPlastic, {Transparency = 1})
center:SetAttribute("BaseT", 1)
-- {x, y, Breite, Hoehe, Drehung}: Streifen ueber der Oberlippe, vom Mundwinkel zur Wange, Wange, Kinn, Fleck
-- (seitliche Teile leicht nach hinten und zur Wange gedreht, damit sie auf dem runden Kopf liegen)
for i, s in ipairs({{0.0, -0.13, 0.34, 0.07, 4}, {0.24, -0.08, 0.24, 0.08, 28}, {-0.26, -0.02, 0.22, 0.07, -22}, {0.05, -0.3, 0.13, 0.09, 0}, {0.3, 0.1, 0.09, 0.07, 0}}) do
	local back = math.abs(s[1]) > 0.2 and 0.05 or 0
	local yaw = s[1] > 0.2 and -22 or (s[1] < -0.2 and 22 or 0)
	local b = ball(choco, "Smear" .. i, Vector3.new(s[3], s[4], 0.05), cc * CFrame.new(s[1], s[2], back) * CFrame.Angles(0, math.rad(yaw), math.rad(s[5])), rgb(92, 50, 26), M.SmoothPlastic)
	b.Reflectance = 0.08
	b.CastShadow = false
	b.Transparency = 1
end
choco.PrimaryPart = center

--------------------------------------------------------------------------------------------- Marken
local marks = Instance.new("Folder")
marks.Name = "Marks"
marks.Parent = root
local function mark(name, base, x, y, z, yawDeg)
	local m = Instance.new("Part")
	m.Name = name
	m.Size = Vector3.new(0.4, 0.4, 0.4)
	m.CFrame = at(base, x, y, z) * CFrame.Angles(0, math.rad(yawDeg or 0), 0)
	m.Transparency = 1
	m.Anchored = true
	m.CanCollide = false
	m.CanQuery = false
	m.Parent = marks
	return m
end
-- Figuren: Blickrichtung um Y in Grad. 0 = schaut nach -Z (Vorderwand), 180 = nach +Z (Kuehlschrank),
-- 90 = nach -X (Flur), -90 = nach +X (Kellertuer). Allgemein: Richtung (dx, dz) -> Winkel atan2(-dx, -dz).
mark("Kid_Freezer", O, 8.25, 0, 7.6, 180)
mark("Kid_FreezerTurned", O, 8.25, 0, 7.6, 0)
mark("Kid_Block", O, 8.25, 0, 8.25, 0)
mark("Kid_SisterScene", O, 9.9, 0, 6.6, 110)
mark("Kid_Corner", O, 11.5, 0, 6.0, 120)
mark("Dad_Behind", O, 8.25, 0, 4.9, 180)
mark("Dad_Reach", O, 7.9, 0, 6.3, 180)
mark("Dad_Counter", O, 1.5, 0, 7.6, 180)
mark("Dad_Kitchen", O, 4.0, 0, 3.4, -143)
mark("Dad_Watch", O, 6.0, 0, 4.6, -150)
mark("Sister_Door", O, -14.2, 0, -2, -90)
mark("Sister_In", O, -6.0, 0, 2.0, -120)
mark("Sister_Freezer", O, 8.1, 0, 7.9, 180)
mark("Sister_Turn", O, 8.1, 0, 7.7, -70)
mark("Mom_FrontDoor", O, -25.5, 0, -2, -90)
mark("Mom_Hall", O, -17.5, 0, -2, -90)
mark("Mom_Kitchen", O, 5.5, 0, 6.4, -136)
mark("Mom_Freezer", O, 8.5, 0, 7.4, 180)
mark("Mom_Turn", O, 8.2, 0, 7.2, 20)
mark("Seat_Kid", O, -5.6, 0, -5.6, 180)
mark("Seat_Dad", O, -2.4, 0, -5.6, 180)
mark("Mom_Table", O, -1.0, 0, -1.0, 56)
mark("Kid_Lineup", O, 5.6, 0, 4.6, 180)
mark("Dad_Lineup", O, 7.2, 0, 4.6, 180)
mark("Mom_Counter", O, 6.0, 0, 8.3, 180)
-- Cookie-Story (Stuhl-Marken auf Sitzhoehe 1.725)
local SEAT = 1.725
mark("CK_Offstage", O, 0, 0, -30, 0)
mark("CK_KidDay", O, 0.4, 0, 4.0, 135)
mark("CK_MomDay", O, -3.2, 0, 7.6, -45)
mark("CK_KidJar", O, -5.2, 0, 8.3, -164)
mark("CK_KidJarTurn", O, -5.2, 0, 8.3, 20)
mark("CK_MomPourA", O, -12.0, 0, 4.0, -69.4)
mark("CK_MomPourB", O, -4.0, 0, 1.0, -69.4)
mark("CK_KidHall", O, -17.0, 0, -1.8, -90)
mark("CK_KidDoor", O, -14.4, 0, -1.6, -90)
mark("CK_Chair1", O, -12.6, SEAT, -1.4, -143.1)
mark("CK_Chair2", O, -10.2, SEAT, 1.8, -142.3)
mark("CK_Chair3", O, -7.8, SEAT, 4.9, -143.7)
mark("CK_Chair4", O, -5.6, SEAT, 7.9, -158.2)
mark("CK_Chair4Mom", O, -5.6, SEAT, 7.9, -104.9)
mark("CK_MomDark", O, -2.6, 0, 8.7, 130.4)
mark("CK_MomCaught", O, -2.6, 0, 8.7, 30)
mark("CK_DadHall", O, -19.5, 0, -2.0, -90)
mark("CK_DadDoor", O, -14.6, 0, -2.0, -90)
mark("CK_DadTurn", O, -14.6, 0, -2.0, -121.4)
mark("CK_KidMorning", O, -4.8, 0, 2.6, 64.9)
mark("CK_KidTurn", O, -4.8, 0, 2.6, -135.9)
mark("CK_MomMorning", O, -1.5, 0, 6.0, 44.1)
mark("CK_MomSeat", O, -5.6, 0, -0.4, 0)
mark("Dad_StairsTop", KELLER, -8.4, 11.4, 6.6, 0)
mark("Dad_StairsBottom", KELLER, -8.4, 0, -4.4, 0)
mark("Dad_DeskBasement", KELLER, 3.6, 0, 4.6, 180)
-- feste Kameras: Position + Blickziel (Attribut LookAt, Weltkoordinaten)
local function cam(name, base, pos, look, fov)
	local m = mark(name, base, pos.X, pos.Y, pos.Z, 0)
	m.CFrame = CFrame.lookAt(base + pos, base + look)
	m:SetAttribute("LookAt", base + look)
	m:SetAttribute("Fov", fov or 55)
	return m
end
cam("Cam_Wide", O, Vector3.new(-6, 6.0, -10.6), Vector3.new(7, 2.8, 8), 62)
cam("Cam_WideFridge", O, Vector3.new(2.2, 5.2, -1.5), Vector3.new(8.5, 3.2, 8.5), 55)
cam("Cam_Door", O, Vector3.new(-3, 4.2, 4.2), Vector3.new(-15.5, 3.6, -2), 50)
cam("Cam_Hall", O, Vector3.new(-16.2, 4.4, -2), Vector3.new(-27.5, 3.8, -2), 55)
cam("Cam_Table", O, Vector3.new(-4, 5.2, 3.2), Vector3.new(-4, 2.6, -4.5), 52)
cam("Cam_TableTop", O, Vector3.new(-4.6, 6.4, -1.4), Vector3.new(-4.6, 2.8, -2.7), 45)
cam("Cam_Stairs", KELLER, Vector3.new(-3.5, 5.5, -6.5), Vector3.new(-8.4, 5.5, 1.0), 60)
cam("Cam_Basement", KELLER, Vector3.new(0.7, 4.6, -3.0), Vector3.new(0.7, 3.4, 7.0), 58)
cam("Cam_Freezer", O, Vector3.new(8.2, 3.9, 6.6), Vector3.new(8.2, 3.6, 10.6), 50)
-- Cookie-Story
cam("CK_Cam_Night", O, Vector3.new(-3.5, 6.0, -5.5), Vector3.new(-12.5, 1.5, 0.0), 60)
cam("CK_Cam_Jar", O, Vector3.new(1.2, 4.4, 4.6), Vector3.new(-3.4, 3.8, 9.4), 50)
cam("CK_Cam_JarDay", O, Vector3.new(-4.6, 4.4, 7.3), Vector3.new(-4.6, 3.75, 10.4), 42)
cam("CK_Cam_Prints", O, Vector3.new(-12.8, 9.0, -0.4), Vector3.new(-8.3, 0, 3.5), 55)
-- dunkle Silhouette an der Dose: vom Raum aus gegen das Mondfenster
cam("CK_Cam_Dark", O, Vector3.new(-4.8, 4.8, 1.6), Vector3.new(-3.43, 4.4, 9.99), 55)
cam("CK_Cam_Wide", O, Vector3.new(7.0, 6.8, -7.0), Vector3.new(-6.0, 1.8, 3.0), 60)
cam("CK_Cam_Pour", O, Vector3.new(2.5, 5.5, 6.5), Vector3.new(-8.0, 1.0, 2.0), 60)
cam("CK_Cam_Slippers", O, Vector3.new(-0.99, 2.05, 1.03), Vector3.new(-1.5, 0.45, 6.0), 40)
cam("CK_Cam_Table", O, Vector3.new(-5.6, 4.3, -4.2), Vector3.new(-5.6, 3.6, -0.6), 50)
cam("CK_Cam_Switch", O, Vector3.new(-6.3, 4.6, 10.6), Vector3.new(-6.7, 4.35, 11.84), 40)
cam("CK_Cam_Door", O, Vector3.new(-9.5, 4.0, 1.5), Vector3.new(-15.5, 3.4, -2.0), 50)

root.Parent = workspace
for _, d in ipairs(root:GetDescendants()) do
	if d:IsA("BasePart") then d.Anchored = true end
end

-- Licht: Tag, weiche Schatten, Zukunftsbeleuchtung (wenn erlaubt)
local L = game:GetService("Lighting")
pcall(function() L.Technology = Enum.Technology.Future end)
L.ClockTime = 13.5
L.Brightness = 2.2
L.Ambient = rgb(70, 68, 66)
L.OutdoorAmbient = rgb(140, 140, 145)
L.EnvironmentDiffuseScale = 0.7
L.EnvironmentSpecularScale = 0.6
L.GlobalShadows = true
L.ExposureCompensation = 0.15
pcall(function() L.ShadowSoftness = 0.25 end)
if not L:FindFirstChild("StoryColor") then
	local cc = Instance.new("ColorCorrectionEffect")
	cc.Name = "StoryColor"
	cc.Saturation = 0.12
	cc.Contrast = 0.06
	cc.Parent = L
end
if not L:FindFirstChild("StoryBloom") then
	local bl = Instance.new("BloomEffect")
	bl.Name = "StoryBloom"
	bl.Intensity = 0.35
	bl.Size = 24
	bl.Threshold = 1.6
	bl.Parent = L
end

return string.format("Set gebaut: %d Teile", #root:GetDescendants())
