-- Stellt die Creator-Store-Modelle (Vorlagen in ServerStorage.FairAssets, Skripte entfernt) um die Bude auf.
-- Im Edit-Modus ausfuehren; baut workspace.FairScenery jedes Mal neu (ausser dem Terrain).
-- Koordinaten relativ zum Rummel-Ursprung FO = (400, 0, 300). Kundschaft schaut nach +Z zur Bude (x -7.7..7.7,
-- z 5..11.4). Die Hauptkameras stehen bei -X/-Z und schauen nach +X/+Z: dort muss die Kulisse dicht sein.
-- Frei bleiben: der Weg (x -16..16 ab z 6 nach -Z) und der Kamerakorridor links vor der Bude (x -16..-3, z -4..12).
local FO = Vector3.new(400, 0, 300)
local SS = game:GetService("ServerStorage")
local A = SS:FindFirstChild("FairAssets")
local f = workspace:FindFirstChild("FairScenery")
if f then f:ClearAllChildren() else
	f = Instance.new("Folder")
	f.Name = "FairScenery"
	f.Parent = workspace
end

local function ground(x, z)
	local r = workspace:Raycast(FO + Vector3.new(x, 50, z), Vector3.new(0, -100, 0), (function()
		local p = RaycastParams.new()
		p.FilterType = Enum.RaycastFilterType.Include
		p.FilterDescendantsInstances = {workspace.Terrain}
		return p
	end)())
	return r and r.Position.Y or 0
end

-- name, Vorlage, x, z, Drehung (Grad), Groesse, Absenken (Studs, damit nichts schwebt)
local function place(name, src, x, z, yaw, scale, sink)
	local t = A:FindFirstChild(src)
	if not t then return nil end
	local m = t:Clone()
	m.Name = name
	if scale and scale ~= 1 then m:ScaleTo(m:GetScale() * scale) end
	m:PivotTo(CFrame.new(m:GetPivot().Position) * CFrame.Angles(0, math.rad(yaw or 0), 0))
	local cf, size = m:GetBoundingBox()
	local want = FO + Vector3.new(x, ground(x, z) - (sink or 0.2), z)
	m:PivotTo(m:GetPivot() + (want - Vector3.new(cf.Position.X, cf.Position.Y - size.Y / 2, cf.Position.Z)))
	m.Parent = f
	return m
end

-- grosse Fahrgeschaefte im Hintergrund
place("FerrisWheel", "S_Wheel_ThemePark", 40, 82, 30, 1.0)
place("CircusTent", "S_Tent_Zara", -66, 84, 0, 0.9)
place("SwingRide", "S_Swing", 92, 26, 0, 0.9)
place("Carousel", "S_Carousel_A", 44, -50, 0, 1.0)
place("FoodCourt", "S_Food_Small", -62, -46, 90, 1.0)

-- Nachbarbuden links und rechts der Bude
place("GameBoothR", "S_Booth_Food", 30, 16, 0, 1.0)
place("GameBoothL", "S_Booth_Food", -32, 16, 180, 1.0)

-- Staende am Weg
place("FoodCart1", "S_Food_Cart", -22, -24, 90, 1.0)
place("FoodStand1", "S_Food_Better", 23, -36, 0, 1.0)
place("Cotton1", "S_Cotton", -21, -58, 90, 1.0)
place("Cotton2", "S_Cotton2", 20, -8, -90, 1.0)
place("Popcorn1", "S_Popcorn", 19, -18, -90, 1.2)
place("Balloons1", "S_Balloons", 13, 15, 0, 1.0, 0)
place("Balloons2", "S_Balloons", 21, -5, 0, 0.9, 0)

-- Laternen und Baenke am Weg
for i, z in ipairs({-12, -42, -72, -102}) do
	place("LampR" .. i, "S_Lamp_Real", 18, z, -90, 0.8)
	place("LampL" .. i, "S_Lamp_Real", -18, z - 15, 90, 0.8)
end
place("BenchR1", "S_Bench", 19, -28, -90, 1.0)
place("BenchL1", "S_Bench", -19, -40, 90, 1.0)
place("BenchR2", "S_Bench", 19, -60, -90, 1.0)

-- Baeume: nah hinter der Bude (Tiefe im Bild), weiter weg ein Kranz
local trees = {
	{"S_Tree_Oak", -26, 36, 0, 1.0}, {"S_Tree_B", 18, 40, 40, 1.0}, {"S_Tree_Oak", 62, 52, 90, 1.1},
	{"S_Tree_A", -24, 128, 0, 1.0}, {"S_Tree_B", 14, 132, 0, 1.2}, {"S_Tree_A", 78, 124, 60, 1.0},
	{"S_Tree_Oak", 128, 74, 0, 1.2}, {"S_Tree_A", 136, -14, 0, 1.0}, {"S_Tree_B", 110, -80, 0, 1.2},
	{"S_Tree_Oak", 52, -104, 0, 1.2}, {"S_Tree_A", -36, -112, 0, 1.0}, {"S_Tree_Oak", -104, -70, 0, 1.2},
	{"S_Tree_B", -110, 10, 0, 1.2}, {"S_Tree_A", -104, 56, 30, 1.0}, {"S_Tree_Oak", -46, 26, 0, 0.9},
	{"S_Tree_B", 40, 8, 0, 0.9}, {"S_Tree_Oak", 66, -22, 0, 1.0}, {"S_Tree_B", -42, -14, 0, 1.0},
}
for i, t in ipairs(trees) do place("Tree" .. i, t[1], t[2], t[3], t[4], t[5], 0.5) end

-- Buesche an den Ecken der Bude und an den Nachbarbuden
local bushes = {
	{"S_Bush_A", 11, 13, 0.45}, {"S_Bush_B", -11, 14, 0.5}, {"S_Bush_B", 17, 9, 0.4}, {"S_Bush_A", -22, 8, 0.45},
	{"S_Bush_B", 42, 22, 0.6}, {"S_Bush_A", -44, 22, 0.6}, {"S_Bush_B", 24, -46, 0.45}, {"S_Bush_A", -24, -70, 0.5},
}
for i, b in ipairs(bushes) do place("Bush" .. i, b[1], b[2], b[3], i * 47, b[4], 0.6) end

return #f:GetChildren() .. " Modelle aufgestellt"
