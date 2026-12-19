-- StoryRunner (LocalScript in StarterPlayer.StarterPlayerScripts): startet im Spieltest die Story aus
-- ReplicatedStorage.StoryTimeline, sobald ReplicatedStorage.StoryCommand einen Befehl bekommt:
--   "play:<startAt>:<nr>"   abspielen ab startAt (Sekunden)
--   "still:<t>:<nr>"        Standbild bei t (zum Pruefen einzelner Einstellungen)
--   "poses:<json>"          Posen zur Laufzeit aendern (zum Einrichten)
-- <nr> ist nur dazu da, denselben Befehl zweimal schicken zu koennen.
-- Warum ein LocalScript: execute_luau setzt die Kamera nach jedem Aufruf zurueck und beendet seine Threads;
-- hier laeuft die Wiedergabe unabhaengig davon sauber durch.
local RS = game:GetService("ReplicatedStorage")
local Kit = require(RS:WaitForChild("StoryKit"))
local cmd = RS:WaitForChild("StoryCommand")

local function run(v)
	-- "poses:<json>": Posen zur Laufzeit aendern (beim Einrichten), {"name": {"RightShoulder": [x, y, z], ...}}
	local js = v:match("^poses:(.+)$")
	if js then
		local ok, data = pcall(function() return game:GetService("HttpService"):JSONDecode(js) end)
		if ok then
			for name, joints in pairs(data) do
				local pose = {}
				for joint, a in pairs(joints) do
					pose[joint] = type(a) == "table" and Vector3.new(a[1] or 0, a[2] or 0, a[3] or 0) or a
				end
				Kit.POSES[name] = pose
			end
		end
		return
	end
	local kind, at = v:match("^(%a+):([%d%.]+)")
	if not kind then return end
	local t = tonumber(at) or 0
	task.spawn(function()
		local ok, err = pcall(Kit.play, RS.StoryTimeline.Value, t, kind == "still")
		if not ok then warn("StoryRunner: " .. tostring(err)) end
	end)
end

cmd.Changed:Connect(run)
if cmd.Value ~= "" then run(cmd.Value) end
