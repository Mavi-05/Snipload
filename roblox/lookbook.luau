-- Testbild: alle Figuren nebeneinander mit Ausdruck und Pose, zum Pruefen per screen_capture (Edit-Modus).
-- Erwartet ReplicatedStorage.StoryKit und ReplicatedStorage.StoryActors (Kit.buildActors()).
local RS = game:GetService("ReplicatedStorage")
local Kit = require(RS.StoryKit)

local SPOT = Vector3.new(300, 0, 0)
local old = workspace:FindFirstChild("Lookbook")
if old then old:Destroy() end
local lb = Instance.new("Model")
lb.Name = "Lookbook"
lb.Parent = workspace

local floor = Instance.new("Part")
floor.Name = "Floor"
floor.Anchored = true
floor.Size = Vector3.new(40, 1, 20)
floor.CFrame = CFrame.new(SPOT + Vector3.new(0, -0.5, 0))
floor.Color = Color3.fromRGB(181, 132, 92)
floor.Material = Enum.Material.WoodPlanks
floor.Parent = lb

-- ROWS wird vor dem Ausfuehren ersetzt: {{actor, expr, pose}, ...}
local ROWS = __ROWS__

local function applyPose(model, poseName)
	local pose = Kit.POSES[poseName] or {}
	for _, m in ipairs(model:GetDescendants()) do
		if m:IsA("Motor6D") then
			local v = pose[m.Name]
			if v then
				m.Transform = CFrame.Angles(math.rad(v.X), math.rad(v.Y), math.rad(v.Z))
			else
				m.Transform = CFrame.new()
			end
		end
	end
end

for i, row in ipairs(ROWS) do
	local tmpl = RS.StoryActors[row[1]]
	local m = tmpl:Clone()
	m.Name = row[1] .. "_" .. i
	local hrp = m:FindFirstChild("HumanoidRootPart")
	local hum = m:FindFirstChildOfClass("Humanoid")
	local y = hrp.Size.Y * 0.5 + hum.HipHeight
	local x = (i - (#ROWS + 1) / 2) * 3.2
	m:PivotTo(CFrame.new(SPOT + Vector3.new(x, y, 0)))
	for _, p in ipairs(m:GetDescendants()) do
		if p:IsA("BasePart") then p.Anchored = (p == hrp) end
	end
	m.Parent = lb
	Kit.setFace(m.Head:FindFirstChild("FaceGui"), row[2], nil, false)
	applyPose(m, row[3])
end
return "Lookbook: " .. #ROWS .. " Figuren bei " .. tostring(SPOT)
