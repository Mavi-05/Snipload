-- Kulisse fuer den Rummel am Tag (Story "shock-tower"), einmal im Edit-Modus ausfuehren und mit dem Place speichern.
-- Legt Terrain-Rasen mit Grashalmen an (wie bei Gneef), Erdwege, wo Figuren und Bude stehen (dort keine Halme, die
-- durch Boeden stechen), und den Ordner workspace.FairScenery fuer die Creator-Store-Modelle.
-- Ursprung wie set_fair.luau: FO = (400, 0, 300); die Kundschaft schaut nach +Z zur Bude.
local FO = Vector3.new(400, 0, 300)
local T = workspace.Terrain
local MAT = Enum.Material

-- Terrain rundet auf 4er-Zellen: ein Block mit Oberkante 0 ergibt eine Flaeche bei y = 2 (die Figuren standen dann
-- halb im Boden). Mit Oberkante -2 liegt die Flaeche bei y = 0, wo Fuesse, Bude und Kulisse stehen.
local TOP = -2

local function box(x0, x1, z0, z1, mat, top, depth)
	top = top or TOP
	depth = depth or 8
	local c = FO + Vector3.new((x0 + x1) / 2, top - depth / 2, (z0 + z1) / 2)
	T:FillBlock(CFrame.new(c), Vector3.new(x1 - x0, depth, z1 - z0), mat)
end

T:Clear()
-- Rasen ringsum, Unterboden Erde
box(-300, 300, -300, 300, MAT.Grass, TOP, 12)
-- Hauptweg vor der Bude (von -Z kommend) und Platz vor/unter der Bude: Erde (keine Halme an Fuessen und Pedal)
box(-16, 16, -150, 6, MAT.Ground)
box(-10, 10, 4, 14, MAT.Ground)
-- Querweg hinter der Kundschaft zu den Nachbarbuden
box(-70, 70, -12, 2, MAT.Ground)

T:SetMaterialColor(MAT.Grass, Color3.fromRGB(96, 156, 62))
T:SetMaterialColor(MAT.Ground, Color3.fromRGB(150, 118, 84))
T.Decoration = true
T.WaterWaveSize = 0.1

local f = workspace:FindFirstChild("FairScenery")
if not f then
	f = Instance.new("Folder")
	f.Name = "FairScenery"
	f.Parent = workspace
end
-- alte Grundplatte der Vorlage weg (sie liegt sonst als graue Flaeche unter dem Rasen)
local bp = workspace:FindFirstChild("Baseplate")
if bp then bp:Destroy() end
return "Terrain fertig"
