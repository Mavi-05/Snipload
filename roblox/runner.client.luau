-- StoryRunner (LocalScript in StarterPlayer.StarterPlayerScripts): startet im Spieltest die Story aus
-- ReplicatedStorage.StoryTimeline, sobald ReplicatedStorage.StoryCommand einen Befehl bekommt:
--   "play:<startAt>:<nr>"   abspielen ab startAt (Sekunden)
--   "still:<t>:<nr>"        Standbild bei t (zum Pruefen einzelner Einstellungen)
-- <nr> ist nur dazu da, denselben Befehl zweimal schicken zu koennen.
-- Warum ein LocalScript: execute_luau setzt die Kamera nach jedem Aufruf zurueck und beendet seine Threads;
-- hier laeuft die Wiedergabe unabhaengig davon sauber durch.
local RS = game:GetService("ReplicatedStorage")
local Kit = require(RS:WaitForChild("StoryKit"))
local cmd = RS:WaitForChild("StoryCommand")

local function run(v)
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
