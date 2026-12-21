-- StoryKit: Figuren, Gesichter, Posen und der "Regisseur" fuer Roblox-Stories.
-- Liegt als ModuleScript in ReplicatedStorage.StoryKit. Im Edit-Modus baut buildActors() die Figuren-Vorlagen,
-- im Spieltest (Client) spielt play(json) eine ganze Story ab: Kamera schneidet, Figuren laufen und posieren,
-- Gesichter wechseln, Muender bewegen sich zu den Woertern. Ein weisser Blitz markiert den Start (fuer den Schnitt).
-- Figuren gibt es zweierlei: Katalog-Avatare (AVATARS, mit Dynamic Head; Mimik ueber FaceControls) und die
-- alten Bastel-Figuren (CAST, Gesicht als SurfaceGui). Die Hauptfigur "Me" ist sein eigener Avatar, 1:1.

local Kit = {}

local RS = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local Lighting = game:GetService("Lighting")

local rad = math.rad
local function rgb(r, g, b) return Color3.fromRGB(r, g, b) end
local function clamp(x, a, b) if x < a then return a elseif x > b then return b end return x end
local function smooth(x) x = clamp(x, 0, 1) return x * x * (3 - 2 * x) end

------------------------------------------------------------------------------------------------ Gesichter
-- Ein Gesicht ist eine SurfaceGui vorne am Kopf: Augen (Pupille, Lederhaut, Glanzpunkt, Lid, Bogen), Brauen,
-- verschiedene Muender und Extras (Roete, Schweisstropfen, Traenen).

local function corner(p, r)
	local c = Instance.new("UICorner")
	c.CornerRadius = r or UDim.new(0.5, 0)
	c.Parent = p
	return c
end

local function frame(parent, name, pos, size, color, anchor, z)
	local f = Instance.new("Frame")
	f.Name = name
	f.AnchorPoint = anchor or Vector2.new(0.5, 0.5)
	f.Position = pos
	f.Size = size
	f.BackgroundColor3 = color or rgb(0, 0, 0)
	f.BorderSizePixel = 0
	f.ZIndex = z or 2
	f.Parent = parent
	return f
end

local function ring(parent, name, thickness, color)
	local r = Instance.new("Frame")
	r.Name = name
	r.BackgroundTransparency = 1
	r.BorderSizePixel = 0
	corner(r)
	local s = Instance.new("UIStroke")
	s.Thickness = thickness
	s.Color = color or rgb(0, 0, 0)
	s.Parent = r
	r.Parent = parent
	return r
end

function Kit.buildFace(head, skin)
	local old = head:FindFirstChild("face")
	if old then old:Destroy() end
	local g = Instance.new("SurfaceGui")
	g.Name = "FaceGui"
	g.Face = Enum.NormalId.Front
	g.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	g.CanvasSize = Vector2.new(240, 240)
	g.LightInfluence = 0.85
	g.ClipsDescendants = false
	g.Parent = head
	local root = frame(g, "Root", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(1, 1), rgb(0, 0, 0))
	root.BackgroundTransparency = 1
	for _, side in ipairs({"L", "R"}) do
		local cx = side == "L" and 0.34 or 0.66
		local eye = frame(root, "Eye" .. side, UDim2.fromScale(cx, 0.5), UDim2.fromScale(0.16, 0.25), rgb(0, 0, 0))
		eye.BackgroundTransparency = 1
		local sclera = frame(eye, "Sclera", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(1.2, 1.2), rgb(255, 255, 255), nil, 2)
		corner(sclera)
		local st = Instance.new("UIStroke") st.Thickness = 3 st.Color = rgb(0, 0, 0) st.Parent = sclera
		sclera.Visible = false
		local pupil = frame(eye, "Pupil", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.62, 0.92), rgb(15, 15, 18), nil, 3)
		corner(pupil)
		local shine = frame(pupil, "Shine", UDim2.fromScale(0.66, 0.3), UDim2.fromScale(0.34, 0.24), rgb(255, 255, 255), nil, 4)
		corner(shine)
		local lid = frame(eye, "Lid", UDim2.fromScale(0.5, -0.15), UDim2.fromScale(1.5, 0.6), skin, Vector2.new(0.5, 0), 5)
		lid.Visible = false
		local arcClip = frame(eye, "Arc", UDim2.fromScale(0.5, 0.25), UDim2.fromScale(1.1, 0.5), rgb(0, 0, 0), Vector2.new(0.5, 0), 3)
		arcClip.BackgroundTransparency = 1
		arcClip.ClipsDescendants = true
		local ar = ring(arcClip, "Ring", 6)
		ar.Position = UDim2.fromScale(0, 0)
		ar.Size = UDim2.fromScale(1, 2)
		arcClip.Visible = false
		local tear = frame(eye, "Tear", UDim2.fromScale(0.5, 1.35), UDim2.fromScale(0.28, 0.9), rgb(120, 190, 255), Vector2.new(0.5, 0), 3)
		corner(tear, UDim.new(0.4, 0))
		tear.BackgroundTransparency = 0.15
		tear.Visible = false
		local brow = frame(root, "Brow" .. side, UDim2.fromScale(cx, 0.355), UDim2.fromScale(0.18, 0.05), rgb(30, 22, 18), nil, 6)
		corner(brow, UDim.new(0.5, 0))
		local blush = frame(root, "Blush" .. side, UDim2.fromScale(side == "L" and 0.22 or 0.78, 0.67), UDim2.fromScale(0.14, 0.08), rgb(255, 120, 140), nil, 2)
		corner(blush)
		blush.BackgroundTransparency = 0.45
		blush.Visible = false
	end
	-- Muender (alle um (0.5, 0.7))
	local m = frame(root, "Mouth", UDim2.fromScale(0.5, 0.75), UDim2.fromScale(0.36, 0.21), rgb(0, 0, 0))
	m.BackgroundTransparency = 1
	local smile = frame(m, "Smile", UDim2.fromScale(0.5, 0.35), UDim2.fromScale(0.62, 0.45), rgb(0, 0, 0), Vector2.new(0.5, 0))
	smile.BackgroundTransparency = 1
	smile.ClipsDescendants = true
	local sr = ring(smile, "Ring", 5)
	sr.Position = UDim2.fromScale(0, -1)
	sr.Size = UDim2.fromScale(1, 2)
	local frown = frame(m, "Frown", UDim2.fromScale(0.5, 0.35), UDim2.fromScale(0.5, 0.42), rgb(0, 0, 0), Vector2.new(0.5, 0))
	frown.BackgroundTransparency = 1
	frown.ClipsDescendants = true
	local fr = ring(frown, "Ring", 5)
	fr.Position = UDim2.fromScale(0, 0)
	fr.Size = UDim2.fromScale(1, 2)
	local open = frame(m, "Open", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.42, 0.62), rgb(25, 10, 12))
	corner(open)
	open.ClipsDescendants = true
	local tongue = frame(open, "Tongue", UDim2.fromScale(0.5, 0.95), UDim2.fromScale(0.75, 0.6), rgb(235, 90, 100), Vector2.new(0.5, 0.5), 3)
	corner(tongue)
	local d = frame(m, "D", UDim2.fromScale(0.5, 0.3), UDim2.fromScale(0.66, 0.6), rgb(0, 0, 0), Vector2.new(0.5, 0))
	d.BackgroundTransparency = 1
	d.ClipsDescendants = true
	local dIn = frame(d, "Fill", UDim2.fromScale(0.5, 0), UDim2.fromScale(1, 2), rgb(25, 10, 12), Vector2.new(0.5, 0.5))
	corner(dIn)
	local dT = frame(dIn, "Tongue", UDim2.fromScale(0.5, 0.82), UDim2.fromScale(0.6, 0.3), rgb(235, 90, 100), Vector2.new(0.5, 0.5), 3)
	corner(dT)
	local teethTop = frame(dIn, "Teeth", UDim2.fromScale(0.5, 0.52), UDim2.fromScale(0.8, 0.09), rgb(255, 255, 255), Vector2.new(0.5, 0), 3)
	teethTop.Visible = true
	local o = frame(m, "O", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.22, 0.42), rgb(25, 10, 12))
	corner(o)
	local flat = frame(m, "Flat", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.42, 0.11), rgb(0, 0, 0))
	corner(flat)
	local wavy = frame(m, "Wavy", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.6, 0.3), rgb(0, 0, 0))
	wavy.BackgroundTransparency = 1
	for i = 0, 3 do
		local seg = frame(wavy, "S" .. i, UDim2.fromScale(0.14 + i * 0.24, 0.5), UDim2.fromScale(0.3, 0.26), rgb(0, 0, 0))
		corner(seg)
		seg.Rotation = (i % 2 == 0) and 28 or -28
	end
	local teeth = frame(m, "Teeth", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.6, 0.38), rgb(255, 255, 255))
	corner(teeth, UDim.new(0.3, 0))
	local ts = Instance.new("UIStroke") ts.Thickness = 4 ts.Color = rgb(0, 0, 0) ts.Parent = teeth
	frame(teeth, "Line", UDim2.fromScale(0.5, 0.5), UDim2.fromScale(0.92, 0.1), rgb(0, 0, 0))
	local smirk = frame(m, "Smirk", UDim2.fromScale(0.58, 0.38), UDim2.fromScale(0.5, 0.4), rgb(0, 0, 0), Vector2.new(0.5, 0))
	smirk.BackgroundTransparency = 1
	smirk.ClipsDescendants = true
	smirk.Rotation = -14
	local smr = ring(smirk, "Ring", 5)
	smr.Position = UDim2.fromScale(0, -1)
	smr.Size = UDim2.fromScale(1, 2)
	-- Schweisstropfen
	local sweat = frame(root, "Sweat", UDim2.fromScale(0.86, 0.3), UDim2.fromScale(0.09, 0.13), rgb(140, 205, 255), nil, 7)
	corner(sweat)
	local tip = frame(sweat, "Tip", UDim2.fromScale(0.5, 0.12), UDim2.fromScale(0.62, 0.62), rgb(140, 205, 255), nil, 7)
	tip.Rotation = 45
	sweat.Visible = false
	return g
end

-- Ausdruecke: Augen, Brauen (Winkel links/rechts im Uhrzeigersinn, Hoehe), Mund, Extras.
-- Brauen: links positiv / rechts negativ = innere Enden runter (boese); umgekehrt = innere Enden hoch (besorgt).
local EXPR = {
	calm = {eyes = "normal", brows = {0, 0, 0.27}, mouth = "Smile"},
	happy = {eyes = "normal", brows = {-6, 6, 0.24}, mouth = "D"},
	proud = {eyes = "arc", brows = {-8, 8, 0.23}, mouth = "Smile"},
	laugh = {eyes = "arc", brows = {-8, 8, 0.23}, mouth = "D", blush = true},
	nervous = {eyes = "small", brows = {-14, 14, 0.25}, mouth = "Teeth", sweat = true},
	fakesmile = {eyes = "arc", brows = {-12, 12, 0.24}, mouth = "Teeth", sweat = true},
	shocked = {eyes = "wide", brows = {-4, 4, 0.18}, mouth = "O"},
	scared = {eyes = "wide", brows = {-16, 16, 0.2}, mouth = "Wavy", sweat = true},
	panic = {eyes = "wide", brows = {-18, 18, 0.19}, mouth = "Open", sweat = true},
	suspicious = {eyes = "squint", brows = {18, 4, 0.29}, mouth = "Flat"},
	angry = {eyes = "normal", brows = {22, -22, 0.29}, mouth = "Frown"},
	sad = {eyes = "normal", brows = {-18, 18, 0.26}, mouth = "Frown"},
	cry = {eyes = "normal", brows = {-20, 20, 0.25}, mouth = "Wavy", tears = true},
	smug = {eyes = "squint", brows = {6, -6, 0.25}, mouth = "Smirk"},
	sly = {eyes = "squint", brows = {14, 2, 0.27}, mouth = "Smirk"},
	excited = {eyes = "normal", brows = {-8, 8, 0.21}, mouth = "D", blush = true},
	confused = {eyes = "normal", brows = {-12, 2, 0.25}, mouth = "Wavy"},
	blank = {eyes = "small", brows = {0, 0, 0.25}, mouth = "Flat"},
	whisper = {eyes = "normal", brows = {-10, 10, 0.25}, mouth = "O"},
	strict = {eyes = "squint", brows = {14, -14, 0.29}, mouth = "Flat"},
	sheepish = {eyes = "normal", brows = {-16, 16, 0.25}, mouth = "Teeth", blush = true},
}
Kit.EXPR = EXPR

-- Dieselben Ausdruecke fuer Dynamic Heads als FACS-Werte (0..1). Schluessel ohne Left/Right gelten fuer beide
-- Seiten; einseitige Werte (schiefes Grinsen, eine Braue hoch) stehen mit Left/Right da.
local FACS_RAW = {
	calm = {LipCornerPuller = 0.2},
	happy = {LipCornerPuller = 0.85, CheekRaiser = 0.45, JawDrop = 0.12},
	proud = {LipCornerPuller = 0.75, CheekRaiser = 0.6, EyeClosed = 0.3, ChinRaiser = 0.25},
	laugh = {LipCornerPuller = 1, CheekRaiser = 0.9, JawDrop = 0.5, EyeClosed = 0.55, UpperLipRaiser = 0.25},
	nervous = {LipStretcher = 0.75, UpperLipRaiser = 0.35, LowerLipDepressor = 0.35, InnerBrowRaiser = 0.9, EyeUpperLidRaiser = 0.4},
	fakesmile = {LipCornerPuller = 0.95, LipStretcher = 0.55, UpperLipRaiser = 0.35, LowerLipDepressor = 0.45, InnerBrowRaiser = 0.85, EyeClosed = 0.2},
	shocked = {JawDrop = 0.85, Funneler = 0.3, InnerBrowRaiser = 1, OuterBrowRaiser = 1, EyeUpperLidRaiser = 1},
	scared = {JawDrop = 0.35, LipStretcher = 0.8, LowerLipDepressor = 0.4, InnerBrowRaiser = 1, OuterBrowRaiser = 0.6, EyeUpperLidRaiser = 1},
	panic = {JawDrop = 0.7, LipStretcher = 0.9, UpperLipRaiser = 0.35, InnerBrowRaiser = 1, OuterBrowRaiser = 0.8, EyeUpperLidRaiser = 1},
	suspicious = {LeftBrowLowerer = 0.9, RightBrowLowerer = 0.3, RightOuterBrowRaiser = 0.4, EyeClosed = 0.35, LipPresser = 0.5, MouthLeft = 0.25},
	angry = {BrowLowerer = 1, Corrugator = 0.8, NoseWrinkler = 0.4, LipStretcher = 0.35, LipCornerDown = 0.6, UpperLipRaiser = 0.3, LipPresser = 0.3},
	sad = {InnerBrowRaiser = 1, LipCornerDown = 0.9, ChinRaiser = 0.5, EyeClosed = 0.2, EyesLookDown = 0.3},
	cry = {InnerBrowRaiser = 1, LipCornerDown = 1, LipStretcher = 0.45, JawDrop = 0.2, ChinRaiser = 0.4, EyeClosed = 0.5},
	smug = {LeftLipCornerPuller = 0.95, RightLipCornerPuller = 0.15, LeftCheekRaiser = 0.45, EyeClosed = 0.3, RightOuterBrowRaiser = 0.55, MouthLeft = 0.2},
	sly = {LeftLipCornerPuller = 0.85, RightLipCornerPuller = 0.1, BrowLowerer = 0.4, EyeClosed = 0.35, EyesLookLeft = 0.35},
	excited = {JawDrop = 0.45, LipCornerPuller = 1, CheekRaiser = 0.7, InnerBrowRaiser = 0.5, OuterBrowRaiser = 0.7, EyeUpperLidRaiser = 0.5},
	confused = {LeftInnerBrowRaiser = 0.9, LeftOuterBrowRaiser = 0.6, RightBrowLowerer = 0.6, MouthRight = 0.35, LipCornerDown = 0.3},
	blank = {LipsTogether = 0.3},
	whisper = {Funneler = 0.4, Pucker = 0.25, JawDrop = 0.15, InnerBrowRaiser = 0.6},
	strict = {BrowLowerer = 0.6, LipPresser = 0.7, LipCornerDown = 0.3, EyeClosed = 0.15},
	sheepish = {LipCornerPuller = 0.6, LipStretcher = 0.5, UpperLipRaiser = 0.3, InnerBrowRaiser = 0.8, EyesLookDown = 0.3},
	chew = {LipsTogether = 0.6, CheekPuff = 0.5, LipCornerPuller = 0.3, EyeClosed = 0.25},
	wink = {LeftEyeClosed = 1, LeftLipCornerPuller = 1, RightLipCornerPuller = 0.45, LeftCheekRaiser = 0.7, RightOuterBrowRaiser = 0.4},
	dizzy = {JawDrop = 0.35, EyeClosed = 0.5, InnerBrowRaiser = 0.7, MouthRight = 0.3, LipStretcher = 0.2},
	determined = {BrowLowerer = 0.55, LipPresser = 0.5, LeftLipCornerPuller = 0.35, ChinRaiser = 0.3},
}
local SIDED = {BrowLowerer = true, CheekPuff = true, CheekRaiser = true, Dimpler = true, EyeClosed = true,
	EyeUpperLidRaiser = true, InnerBrowRaiser = true, LipCornerDown = true, LipCornerPuller = true, LipStretcher = true,
	LowerLipDepressor = true, NoseWrinkler = true, OuterBrowRaiser = true, UpperLipRaiser = true}
local FACS = {}
local FACS_KEYS = {JawDrop = true, LeftEyeClosed = true, RightEyeClosed = true, Funneler = true, LipsTogether = true}
for name, t in pairs(FACS_RAW) do
	local out = {}
	for k, v in pairs(t) do
		if SIDED[k] then
			out["Left" .. k] = v
			out["Right" .. k] = v
		else
			out[k] = v
		end
	end
	FACS[name] = out
	for k in pairs(out) do FACS_KEYS[k] = true end
end
Kit.FACS = FACS
EXPR.chew = EXPR.chew or {eyes = "arc", brows = {-6, 6, 0.24}, mouth = "Flat"}
EXPR.wink = EXPR.wink or EXPR.smug
EXPR.dizzy = EXPR.dizzy or EXPR.confused
EXPR.determined = EXPR.determined or EXPR.strict

-- Mimik am Dynamic Head: Ausdruck weich anfahren (cur merkt sich die Werte), Mund beim Sprechen (mouth 0..1),
-- Blinzeln schliesst die Augen ganz.
local FACS_OK = {}   -- welche Regler es am FaceControls wirklich gibt (einmal geprueft)
function Kit.setFacs(fc, cur, exprName, mouth, blink, dt)
	if not fc then return end
	local target = FACS[exprName] or FACS.calm
	local a = (dt == nil) and 1 or (1 - math.exp(-dt * 14))
	for k in pairs(FACS_KEYS) do
		if FACS_OK[k] == nil then
			FACS_OK[k] = pcall(function() return fc[k] end)
		end
		if not FACS_OK[k] then continue end
		local goal = target[k] or 0
		local v = cur[k] or 0
		v = v + (goal - v) * a
		cur[k] = v
		local out = v
		if mouth and mouth > 0 then
			if k == "JawDrop" then
				out = math.max(v, mouth)
			elseif k == "LipsTogether" or k == "LipPresser" or k == "Pucker" then
				out = v * clamp(1 - mouth * 2.5, 0, 1)
			elseif k == "Funneler" then
				out = math.max(v, mouth * 0.25)
			end
		end
		if blink and (k == "LeftEyeClosed" or k == "RightEyeClosed") then out = 1 end
		fc[k] = clamp(out, 0, 1)
	end
end

local MOUTHS = {"Smile", "Frown", "Open", "D", "O", "Flat", "Wavy", "Teeth", "Smirk"}
-- welcher Mund beim Sprechen "offen" ist (passend zum Ausdruck)
local TALK_OPEN = {Smile = "D", D = "D", Teeth = "Open", Frown = "Open", Flat = "Open", Smirk = "Open",
	O = "O", Wavy = "Open", Open = "Open"}

function Kit.setFace(g, exprName, talkOpen, blink)
	if not g then return end
	local e = EXPR[exprName] or EXPR.calm
	local root = g:FindFirstChild("Root")
	if not root then return end
	local mouth = e.mouth
	if talkOpen ~= nil then
		mouth = talkOpen and (TALK_OPEN[e.mouth] or "Open") or (e.mouth == "D" and "Smile" or e.mouth)
		if talkOpen == false and (e.mouth == "O" or e.mouth == "Open") then mouth = "Flat" end
	end
	local m = root.Mouth
	for _, n in ipairs(MOUTHS) do
		local x = m:FindFirstChild(n)
		if x then x.Visible = (n == mouth) end
	end
	for i, side in ipairs({"L", "R"}) do
		local eye = root["Eye" .. side]
		local pupil, sclera, lid, arc, tear = eye.Pupil, eye.Sclera, eye.Lid, eye.Arc, eye.Tear
		local kind = e.eyes
		if blink and kind ~= "arc" then kind = "closed" end
		sclera.Visible = (kind == "wide")
		arc.Visible = (kind == "arc")
		pupil.Visible = (kind ~= "arc")
		lid.Visible = (kind == "squint")
		tear.Visible = e.tears == true
		if kind == "wide" then
			pupil.Size = UDim2.fromScale(0.42, 0.46)
		elseif kind == "small" then
			pupil.Size = UDim2.fromScale(0.5, 0.72)
		elseif kind == "closed" then
			pupil.Size = UDim2.fromScale(0.7, 0.1)
		else
			pupil.Size = UDim2.fromScale(0.62, 0.92)
		end
		pupil.Shine.Visible = (kind ~= "closed")
		local brow = root["Brow" .. side]
		brow.Rotation = e.brows[i]
		brow.Position = UDim2.fromScale(side == "L" and 0.34 or 0.66, e.brows[3] + 0.085 - (kind == "wide" and 0.03 or 0))
		root["Blush" .. side].Visible = e.blush == true
	end
	root.Sweat.Visible = e.sweat == true
end

------------------------------------------------------------------------------------------------ Figuren
-- Haare und Kleidung aus einfachen Teilen (klassischer Roblox-Look), Farben direkt an den Koerperteilen.

local SKIN = {light = rgb(255, 214, 178), tan = rgb(226, 170, 126), brown = rgb(160, 106, 70)}

local CAST = {
	Kid = {height = 0.86, width = 0.86, head = 1.05, skin = SKIN.light, hair = rgb(92, 58, 34), hairStyle = "messy",
		shirt = rgb(52, 110, 235), sleeves = "long", pants = rgb(54, 58, 70), shoes = rgb(245, 245, 245), extra = "hoodie"},
	Dad = {height = 1.0, width = 1.05, head = 1.0, skin = SKIN.light, hair = rgb(70, 46, 30), hairStyle = "short",
		shirt = rgb(46, 112, 84), sleeves = "short", pants = rgb(190, 165, 120), shoes = rgb(90, 60, 40), extra = "beard"},
	Mom = {height = 0.96, width = 0.92, head = 1.0, skin = SKIN.light, hair = rgb(140, 70, 40), hairStyle = "long",
		shirt = rgb(240, 120, 105), sleeves = "long", pants = rgb(70, 95, 150), shoes = rgb(240, 240, 240)},
	Sister = {height = 0.7, width = 0.78, head = 1.12, skin = SKIN.light, hair = rgb(214, 170, 90), hairStyle = "pigtails",
		shirt = rgb(255, 140, 190), sleeves = "short", pants = rgb(255, 140, 190), shoes = rgb(255, 255, 255), extra = "dress"},
}
Kit.CAST = CAST

local function weldTo(p, base)
	local w = Instance.new("WeldConstraint")
	w.Part0 = base
	w.Part1 = p
	w.Parent = p
end

local function ellipsoid(parent, name, size, cf, color, mat)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = mat or Enum.Material.SmoothPlastic
	p.CanCollide = false
	p.CanQuery = false
	p.Massless = true
	p.Anchored = false
	p.CastShadow = true
	local m = Instance.new("SpecialMesh")
	m.MeshType = Enum.MeshType.Sphere
	m.Parent = p
	p.Parent = parent
	return p
end

local function block(parent, name, size, cf, color, mat)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = mat or Enum.Material.SmoothPlastic
	p.CanCollide = false
	p.CanQuery = false
	p.Massless = true
	p.Anchored = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

local function addHair(model, head, c)
	local s = head.Size.Y / 1.2
	local H = head.CFrame
	local acc = Instance.new("Model")
	acc.Name = "Hair"
	acc.Parent = model
	local col = c.hair
	local style = c.hairStyle
	-- Kappe oben/hinten fuer alle
	local cap = ellipsoid(acc, "Cap", Vector3.new(1.32, 0.8, 1.36) * s, H * CFrame.new(0, 0.38 * s, 0.06 * s), col)
	weldTo(cap, head)
	if style == "messy" then
		for i, o in ipairs({{-0.35, 0.62, -0.3, 20}, {0.05, 0.68, -0.38, -10}, {0.38, 0.6, -0.28, -25}, {0.2, 0.7, 0.2, 10}}) do
			local tuft = ellipsoid(acc, "Tuft" .. i, Vector3.new(0.5, 0.36, 0.5) * s, H * CFrame.new(o[1] * s, o[2] * s, o[3] * s) * CFrame.Angles(0, 0, rad(o[4])), col)
			weldTo(tuft, head)
		end
		local fringe = ellipsoid(acc, "Fringe", Vector3.new(1.1, 0.34, 0.4) * s, H * CFrame.new(0.05 * s, 0.42 * s, -0.5 * s) * CFrame.Angles(rad(-20), 0, rad(-6)), col)
		weldTo(fringe, head)
	elseif style == "short" then
		local fringe = ellipsoid(acc, "Fringe", Vector3.new(1.18, 0.26, 0.36) * s, H * CFrame.new(0, 0.5 * s, -0.45 * s) * CFrame.Angles(rad(-12), 0, 0), col)
		weldTo(fringe, head)
		for _, sx in ipairs({-1, 1}) do
			local side = ellipsoid(acc, "Side", Vector3.new(0.22, 0.6, 0.9) * s, H * CFrame.new(sx * 0.6 * s, 0.16 * s, 0.1 * s), col)
			weldTo(side, head)
		end
	elseif style == "long" then
		local back = ellipsoid(acc, "Back", Vector3.new(1.32, 1.9, 0.6) * s, H * CFrame.new(0, -0.2 * s, 0.48 * s), col)
		weldTo(back, head)
		for _, sx in ipairs({-1, 1}) do
			local side = ellipsoid(acc, "Side", Vector3.new(0.32, 1.35, 0.85) * s, H * CFrame.new(sx * 0.62 * s, -0.12 * s, 0.05 * s), col)
			weldTo(side, head)
		end
		local fringe = ellipsoid(acc, "Fringe", Vector3.new(1.2, 0.3, 0.4) * s, H * CFrame.new(-0.12 * s, 0.48 * s, -0.46 * s) * CFrame.Angles(rad(-15), 0, rad(10)), col)
		weldTo(fringe, head)
	elseif style == "pigtails" then
		local fringe = ellipsoid(acc, "Fringe", Vector3.new(1.18, 0.3, 0.4) * s, H * CFrame.new(0, 0.48 * s, -0.46 * s) * CFrame.Angles(rad(-15), 0, 0), col)
		weldTo(fringe, head)
		for _, sx in ipairs({-1, 1}) do
			local tail = ellipsoid(acc, "Pigtail", Vector3.new(0.45, 0.85, 0.45) * s, H * CFrame.new(sx * 0.82 * s, 0.05 * s, 0.12 * s) * CFrame.Angles(0, 0, rad(sx * 25)), col)
			weldTo(tail, head)
			local tie = ellipsoid(acc, "Tie", Vector3.new(0.22, 0.14, 0.22) * s, H * CFrame.new(sx * 0.66 * s, 0.32 * s, 0.12 * s), rgb(255, 80, 150))
			weldTo(tie, head)
		end
	end
	if c.extra == "beard" then
		local stub = ellipsoid(acc, "Stubble", Vector3.new(1.0, 0.5, 0.5) * s, H * CFrame.new(0, -0.38 * s, -0.32 * s), col:Lerp(c.skin, 0.55))
		stub.Transparency = 0.35
		weldTo(stub, head)
	end
end

local function colorBody(model, c)
	local function set(names, color, mat)
		for _, n in ipairs(names) do
			local p = model:FindFirstChild(n)
			if p and p:IsA("BasePart") then
				p.Color = color
				if mat then p.Material = mat end
			end
		end
	end
	set({"Head", "LeftHand", "RightHand"}, c.skin)
	set({"UpperTorso", "LeftUpperArm", "RightUpperArm"}, c.shirt)
	if c.sleeves == "long" then
		set({"LeftLowerArm", "RightLowerArm"}, c.shirt)
	else
		set({"LeftLowerArm", "RightLowerArm"}, c.skin)
	end
	set({"LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"}, c.pants)
	set({"LeftFoot", "RightFoot"}, c.shoes)
	if c.extra == "dress" then
		set({"LeftUpperLeg", "RightUpperLeg"}, c.shirt)
		set({"LeftLowerLeg", "RightLowerLeg"}, c.skin)
		local lt = model:FindFirstChild("LowerTorso")
		if lt then
			local skirt = block(model, "Skirt", Vector3.new(lt.Size.X * 1.25, lt.Size.Y * 1.6, lt.Size.Z * 1.3), lt.CFrame * CFrame.new(0, -lt.Size.Y * 0.45, 0), c.shirt)
			weldTo(skirt, lt)
		end
	end
	if c.extra == "hoodie" then
		local ut = model:FindFirstChild("UpperTorso")
		if ut then
			local hood = ellipsoid(model, "Hood", Vector3.new(ut.Size.X * 0.8, ut.Size.Y * 0.35, ut.Size.Z * 0.6), ut.CFrame * CFrame.new(0, ut.Size.Y * 0.42, ut.Size.Z * 0.42), c.shirt:Lerp(rgb(0, 0, 0), 0.12))
			weldTo(hood, ut)
			for _, sx in ipairs({-1, 1}) do
				local str = block(model, "String", Vector3.new(0.06, 0.45, 0.06), ut.CFrame * CFrame.new(sx * 0.18, ut.Size.Y * 0.18, -ut.Size.Z * 0.52), rgb(245, 245, 245))
				weldTo(str, ut)
			end
			local pocket = block(model, "Pocket", Vector3.new(ut.Size.X * 0.6, ut.Size.Y * 0.22, 0.05), ut.CFrame * CFrame.new(0, -ut.Size.Y * 0.28, -ut.Size.Z * 0.51), c.shirt:Lerp(rgb(0, 0, 0), 0.15))
			weldTo(pocket, ut)
		end
	end
	local bc = model:FindFirstChildOfClass("BodyColors")
	if bc then bc:Destroy() end
end

-- Katalog-Avatare. Koerper ueberall der blockige R6-Look aus seinem Avatar, damit die Familie zusammenpasst.
-- "Me" = sein Roblox-Avatar (UserId 1261779901), Stand 18.12.2026 fest abgeschrieben - bleibt so, auch wenn er
-- seinen Avatar spaeter aendert. scale = ganze Figur nachtraeglich groesser (Eltern sichtbar groesser als er).
local R6BODY = {Torso = 115549262489900, LeftArm = 104346518486342, RightArm = 99124156170983,
	LeftLeg = 94860308529404, RightLeg = 80745343360808}
local AVATARS = {
	Me = {head = 10725826963, skin = {211, 167, 131},             -- Man Face (Dynamic Head)
		scales = {h = 0.98, w = 0.86, d = 0.93, head = 1, bt = 0.4, pr = 0.42},
		shirt = 855779323, pants = 855785499,                       -- Roblox Yellow Shirt / Shorts (unter dem Anzug)
		rigid = {FaceAccessory = "14976500219"},                    -- pixel meme sunglasses
		layered = {{"Jacket", 12730748589}, {"Hair", 91257853194406}}}, -- White Suit 1.0, Messy Flow Hair in Brown
	Mom = {head = 10725626210, skin = {211, 167, 131}, scale = 1.12, -- Woman Face
		scales = {h = 1, w = 0.9, d = 0.9, head = 1, bt = 0.3, pr = 0.3},
		layered = {{"Pants", 85846099833104},                       -- rot-schwarz karierte Pyjamahose
			{"Jacket", 10723372645},                                -- Cute Bathrobe - Pink
			{"LeftShoe", 110304427838492}, {"RightShoe", 129394463797023}, -- pink bunny slippers
			{"Hair", 140517059711550}}},                            -- Brown Soft Wavy Long Hair
	Dad = {head = 11180212350, skin = {211, 167, 131}, torso = {240, 240, 240}, scale = 1.16, -- Classic Male Face
		scales = {h = 1, w = 1, d = 1, head = 1, bt = 0.3, pr = 0.3},
		rigid = {FaceAccessory = "4995497755"},                     -- Stubble Beard
		layered = {{"Pants", 95314484998181},                       -- Black Dress Pants
			{"Shirt", 131976806051839},                             -- White button up shirt w/tie
			{"LeftShoe", 9482987287}, {"RightShoe", 9482991343},    -- Sneakers - White
			{"Hair", 4903929776}}},                                 -- Brown Combed Cut
}
Kit.AVATARS = AVATARS

-- Rummel-Story: Budenbesitzer (Hut, Schnurrbart, Weste als Requisiten), kleine Schwester, Leute in der Schlange
AVATARS.Rick = {head = 11180212350, skin = {214, 160, 120}, torso = {48, 56, 96}, sleeves = {48, 56, 96}, scale = 1.22,   -- dunkles Hemd: die Arme heben sich von der Weste ab
	scales = {h = 1, w = 1.12, d = 1.05, head = 1, bt = 0.3, pr = 0.3},
	layered = {{"Pants", 95314484998181}, {"LeftShoe", 9482987287}, {"RightShoe", 9482991343}, {"Hair", 4903929776}}}
AVATARS.Mia = {head = 10725626210, skin = {211, 167, 131}, torso = {255, 150, 195}, pants = 855785499, scale = 0.72,
	scales = {h = 1, w = 0.9, d = 0.9, head = 1.12, bt = 0.2, pr = 0.2},
	layered = {{"Hair", 140517059711550}}}
AVATARS.Boy = {head = 10725826963, skin = {226, 180, 140}, torso = {60, 140, 230}, pants = 855785499, scale = 0.84,
	scales = {h = 1, w = 0.9, d = 0.9, head = 1.08, bt = 0.2, pr = 0.2}, layered = {{"Hair", 4903929776}}}
AVATARS.Girl2 = {head = 10725626210, skin = {196, 148, 108}, torso = {250, 200, 70}, pants = 855785499, scale = 0.86,
	scales = {h = 1, w = 0.9, d = 0.9, head = 1.08, bt = 0.2, pr = 0.2}, layered = {{"Hair", 140517059711550}}}
AVATARS.Man2 = {head = 11180212350, skin = {196, 148, 108}, torso = {90, 170, 110}, scale = 1.1,
	scales = {h = 1, w = 1, d = 1, head = 1, bt = 0.3, pr = 0.3},
	layered = {{"Pants", 95314484998181}, {"Hair", 4903929776}}}
AVATARS.Woman2 = {head = 10725626210, skin = {226, 180, 140}, torso = {170, 120, 240}, pants = 855785499, scale = 1.04,
	scales = {h = 1, w = 0.9, d = 0.9, head = 1, bt = 0.3, pr = 0.3}, layered = {{"Hair", 140517059711550}}}

-- Weihnachts-Story: Cousin Brad (blond, blauer Weihnachtspulli), Oma (weisser Dutt, Brille, Strickjacke, rosa
-- Hasen-Pantoffeln), Mama im roten Rentier-Pulli, Onkel Joe (Bart, gruener Pulli, kraeftig)
AVATARS.Brad = {head = 11180212350, skin = {226, 180, 140}, scale = 1.02,
	scales = {h = 1, w = 0.92, d = 0.92, head = 1, bt = 0.3, pr = 0.3},
	layered = {{"Pants", 124835249496687}, {"Sweater", 95637862516308}, {"LeftShoe", 9482987287}, {"RightShoe", 9482991343},
		{"Hair", 131966463748274}}}
AVATARS.Grandma = {head = 10725626210, skin = {226, 180, 140}, scale = 0.98,
	scales = {h = 0.95, w = 0.95, d = 0.95, head = 1, bt = 0.3, pr = 0.3},
	rigid = {FaceAccessory = "116791714841759"},                    -- Round Glasses
	layered = {{"DressSkirt", 113635422691447}, {"Sweater", 71719727646425}, -- Red Long Skirt, Cardigan - Beige
		{"LeftShoe", 110304427838492}, {"RightShoe", 129394463797023}, {"Hair", 134988931540034}}}  -- Cute Grandma Bun White
AVATARS.MomXmas = {head = 10725626210, skin = {211, 167, 131}, scale = 1.12,
	scales = {h = 1, w = 0.9, d = 0.9, head = 1, bt = 0.3, pr = 0.3},
	layered = {{"Pants", 98608710697719}, {"Sweater", 99266303918713}, {"LeftShoe", 9482987287}, {"RightShoe", 9482991343},
		{"Hair", 140517059711550}}}
AVATARS.Joe = {head = 11180212350, skin = {214, 160, 120}, scale = 1.2,
	scales = {h = 1, w = 1.12, d = 1.05, head = 1, bt = 0.3, pr = 0.3},
	rigid = {FaceAccessory = "87705922618179"},                     -- Brown Beard
	layered = {{"Pants", 84686856958118}, {"Sweater", 15265453060}, {"LeftShoe", 9482987287}, {"RightShoe", 9482991343},
		{"Hair", 4903929776}}}

-- Gelenke als Motor6D (neue Avatare kommen mit AnimationConstraints; Transform wirkt dort nicht wie gewohnt)
local function toMotors(model)
	for _, ac in ipairs(model:GetDescendants()) do
		if ac:IsA("AnimationConstraint") then
			local a0, a1 = ac.Attachment0, ac.Attachment1
			if a0 and a1 then
				local mo = Instance.new("Motor6D")
				mo.Name = ac.Name
				mo.Part0 = a0.Parent
				mo.Part1 = a1.Parent
				mo.C0 = a0.CFrame
				mo.C1 = a1.CFrame
				mo.Parent = ac.Parent
			end
			ac:Destroy()
		elseif ac:IsA("BallSocketConstraint") then
			ac:Destroy()
		end
	end
end

-- Teile entlang der Gelenke an ihren Platz rechnen (ausserhalb des Workspace loest das niemand fuer uns)
local function assemble(model)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not root then return end
	local byPart0 = {}
	for _, mo in ipairs(model:GetDescendants()) do
		if mo:IsA("Motor6D") and mo.Part0 and mo.Part1 then
			byPart0[mo.Part0] = byPart0[mo.Part0] or {}
			table.insert(byPart0[mo.Part0], mo)
		end
	end
	local queue, seen = {root}, {[root] = true}
	while #queue > 0 do
		local p0 = table.remove(queue, 1)
		for _, mo in ipairs(byPart0[p0] or {}) do
			local p1 = mo.Part1
			if not seen[p1] then
				p1.CFrame = p0.CFrame * mo.C0 * mo.C1:Inverse()
				seen[p1] = true
				table.insert(queue, p1)
			end
		end
	end
end

local function cleanModel(model, name)
	model.Name = name
	local hum = model:FindFirstChildOfClass("Humanoid")
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	for _, s in ipairs(model:GetDescendants()) do
		if s:IsA("Script") or s:IsA("LocalScript") then s:Destroy() end
	end
	toMotors(model)
	model:SetAttribute("Actor", name)
end

-- Nachbar (Grill-Story): gleicher Kopf-Typ wie die Hauptfigur ohne Brille, dunkler, kraeftig; Haare/Bart als Requisiten
AVATARS.Neighbor = {head = 10725826963, skin = {196, 148, 108}, torso = {34, 34, 38}, pants = 855785499, scale = 1.2,
	scales = {h = 1, w = 1.05, d = 1, head = 1, bt = 0.3, pr = 0.3}}

-- Klassenzimmer-Story: flache eckige Figuren wie bei Gneef (Kleidung = Farbe, kurze Aermel, keine aufgepufften Stoffe).
-- legs/shoes = Farbe, short = kurze Aermel, tie/vest/skirt = duenne angeschweisste Teile
local function flat(o)
	o.scales = o.scales or {h = 1, w = 0.88, d = 0.92, head = 1, bt = 0.3, pr = 0.3}
	return o
end
local HAIR_M, HAIR_W, HAIR_BLOND, HAIR_MESSY = 4903929776, 140517059711550, 131966463748274, 91257853194406
AVATARS.Chase = flat({head = 11180212350, skin = {238, 190, 150}, torso = {226, 74, 52}, sleeves = {226, 74, 52}, short = true,
	legs = {52, 62, 92}, shoes = {240, 240, 240}, stripe = {255, 214, 74}, layered = {{"Hair", HAIR_BLOND}}})
AVATARS.Grimes = flat({head = 11180212350, skin = {222, 176, 140}, torso = {236, 236, 230}, sleeves = {236, 236, 230}, scale = 1.2,
	legs = {74, 62, 56}, shoes = {40, 34, 32}, vest = {96, 112, 84}, tie = {150, 38, 44},
	rigid = {FaceAccessory = "116791714841759"}, layered = {{"Hair", HAIR_M}}, hairColor = {150, 150, 154}})
AVATARS.Zoe = flat({head = 10725626210, skin = {196, 144, 104}, torso = {150, 98, 220}, sleeves = {150, 98, 220}, short = true,
	legs = {60, 60, 78}, shoes = {255, 160, 200}, layered = {{"Hair", HAIR_W}}, hairColor = {54, 38, 34}})
AVATARS.KidA = flat({head = 10725826963, skin = {150, 100, 68}, torso = {62, 150, 230}, sleeves = {62, 150, 230}, short = true,
	legs = {70, 70, 76}, shoes = {230, 80, 60}, layered = {{"Hair", HAIR_M}}, hairColor = {30, 24, 22}})
AVATARS.KidB = flat({head = 10725626210, skin = {240, 196, 160}, torso = {255, 196, 60}, sleeves = {255, 196, 60}, short = true,
	legs = {66, 110, 190}, shoes = {250, 250, 250}, layered = {{"Hair", HAIR_W}}, hairColor = {214, 120, 50}})
AVATARS.KidC = flat({head = 11180212350, skin = {226, 178, 138}, torso = {72, 176, 104}, sleeves = {72, 176, 104}, short = true,
	legs = {54, 58, 70}, shoes = {60, 60, 66}, layered = {{"Hair", HAIR_MESSY}}, hairColor = {60, 40, 28}})
AVATARS.KidD = flat({head = 10725626210, skin = {120, 80, 56}, torso = {240, 120, 170}, sleeves = {240, 120, 170}, short = true,
	legs = {90, 70, 130}, shoes = {250, 250, 250}, layered = {{"Hair", HAIR_W}}, hairColor = {28, 22, 22}})
AVATARS.KidE = flat({head = 10725826963, skin = {240, 200, 166}, torso = {44, 190, 196}, sleeves = {44, 190, 196}, short = true,
	legs = {120, 92, 62}, shoes = {240, 240, 240}, layered = {{"Hair", HAIR_BLOND}}})
AVATARS.KidF = flat({head = 11180212350, skin = {206, 154, 112}, torso = {246, 142, 54}, sleeves = {246, 142, 54}, short = true,
	legs = {50, 56, 90}, shoes = {40, 40, 44}, layered = {{"Hair", HAIR_M}}})
-- Papa: zu Hause im T-Shirt, am Ende im weissen Anzug der Hauptfigur
AVATARS.DadHome = flat({head = 11180212350, skin = {211, 167, 131}, torso = {150, 176, 200}, sleeves = {150, 176, 200}, short = true, scale = 1.16,
	legs = {92, 84, 78}, shoes = {70, 60, 56}, rigid = {FaceAccessory = "4995497755"}, layered = {{"Hair", HAIR_M}}})
-- die Hauptfigur ohne den Anzug (glued-chair: es gibt nur EINEN Anzug, am Ende traegt ihn Papa)
AVATARS.MeCasual = flat({head = 10725826963, skin = {211, 167, 131}, torso = {70, 74, 86}, sleeves = {70, 74, 86}, short = true,
	scales = {h = 0.98, w = 0.86, d = 0.93, head = 1, bt = 0.4, pr = 0.42}, legs = {58, 92, 150}, shoes = {240, 240, 240},
	rigid = {FaceAccessory = "14976500219"}, layered = {{"Hair", 91257853194406}}})
AVATARS.DadSuit = {head = 11180212350, skin = {211, 167, 131}, scale = 1.16, scales = {h = 0.98, w = 0.86, d = 0.93, head = 1, bt = 0.4, pr = 0.42},
	shirt = 855779323, pants = 855785499, rigid = {FaceAccessory = "4995497755"}, layered = {{"Jacket", 12730748589}, {"Hair", HAIR_M}}}

local function flatParts(model, a)
	local function P(n) return model:FindFirstChild(n) end
	local function col(names, c) for _, n in ipairs(names) do local p = P(n) if p then p.Color = rgb(c[1], c[2], c[3]) p.Material = Enum.Material.SmoothPlastic end end end
	if a.legs then
		col({"LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg"}, a.legs)
		local bc = model:FindFirstChildOfClass("BodyColors")
		if bc then bc:Destroy() end
	end
	-- Roblox faerbt bei Figuren mit Humanoid den ganzen Arm wie den Oberarm und den Fuss wie das Bein (alle hatten Klotz-Arme ohne
	-- Haende, 21.12.2026). Darum: Unterarm, Hand und Schuh als eigene, anders benannte Kopie, das Original unsichtbar.
	local function look(n, c)
		local p = P(n)
		if not p then return end
		local q = p:Clone()
		q:ClearAllChildren()
		q.Name = "Look_" .. n
		q.Size = p.Size * 1.004
		q.TextureID = ""
		q.Material = Enum.Material.SmoothPlastic
		q.Color = rgb(c[1], c[2], c[3])
		q.CFrame = p.CFrame
		q.Parent = model
		weldTo(q, p)
		p.Transparency = 1
	end
	for _, sd in ipairs({"Left", "Right"}) do
		if a.short then look(sd .. "LowerArm", a.skin) end
		if a.sleeves then look(sd .. "Hand", a.skin) end
		if a.shoes then look(sd .. "Foot", a.shoes) end
	end
	local ut = P("UpperTorso")
	local function add(name, size, off, c)
		local b = block(model, name, size, ut.CFrame * off, rgb(c[1], c[2], c[3]))
		b.Material = Enum.Material.SmoothPlastic
		weldTo(b, ut)
	end
	local sz = ut and ut.Size
	if a.stripe then add("Stripe", Vector3.new(sz.X * 1.015, sz.Y * 0.2, sz.Z * 1.02), CFrame.new(0, sz.Y * 0.02, 0), a.stripe) end
	if a.vest then
		for _, sx in ipairs({-1, 1}) do add("Vest", Vector3.new(sz.X * 0.36, sz.Y * 0.98, sz.Z * 1.04), CFrame.new(sx * sz.X * 0.33, -sz.Y * 0.01, 0), a.vest) end
	end
	if a.tie then
		add("Tie", Vector3.new(sz.X * 0.13, sz.Y * 0.72, 0.07), CFrame.new(0, -sz.Y * 0.04, -sz.Z * 0.5), a.tie)
		add("Knot", Vector3.new(sz.X * 0.17, sz.Y * 0.11, 0.12), CFrame.new(0, sz.Y * 0.36, -sz.Z * 0.5), a.tie)
	end
	if a.hairColor then
		for _, acc in ipairs(model:GetChildren()) do
			if acc:IsA("Accessory") and (acc.AccessoryType == Enum.AccessoryType.Hair or acc.Name:lower():find("hair")) then
				for _, d in ipairs(acc:GetDescendants()) do
					if d:IsA("SurfaceAppearance") then
						pcall(function() d.Color = rgb(a.hairColor[1], a.hairColor[2], a.hairColor[3]) end)
					elseif d:IsA("MeshPart") then
						d.TextureID = "" d.Color = rgb(a.hairColor[1], a.hairColor[2], a.hairColor[3])
					end
				end
			end
		end
	end
end

local function buildAvatar(name, a)
	local d = Instance.new("HumanoidDescription")
	for k, v in pairs(R6BODY) do d[k] = v end
	d.Head = a.head
	local s = a.scales
	d.HeightScale = s.h
	d.WidthScale = s.w
	d.DepthScale = s.d
	d.HeadScale = s.head
	d.BodyTypeScale = s.bt
	d.ProportionScale = s.pr
	local skin = rgb(a.skin[1], a.skin[2], a.skin[3])
	d.HeadColor = skin
	d.LeftArmColor = skin
	d.RightArmColor = skin
	d.LeftLegColor = skin
	d.RightLegColor = skin
	d.TorsoColor = a.torso and rgb(a.torso[1], a.torso[2], a.torso[3]) or skin
	d.Shirt = a.shirt or 0
	d.Pants = a.pants or 0
	for k, v in pairs(a.rigid or {}) do d[k] = v end
	local acc = {}
	for i, l in ipairs(a.layered or {}) do
		table.insert(acc, {Order = i, AssetId = l[2], AccessoryType = Enum.AccessoryType[l[1]], IsLayered = true})
	end
	if #acc > 0 then d:SetAccessories(acc, false) end
	local model = Players:CreateHumanoidModelFromDescription(d, Enum.HumanoidRigType.R15)
	cleanModel(model, name)
	-- einmal in den Workspace, damit Accessoires und Layered Clothing sitzen (und mitskalieren)
	model.Parent = workspace
	if a.scale and a.scale ~= 1 then model:ScaleTo(a.scale) end
	if a.sleeves then
		-- Hemdaermel: Ober- und Unterarm in Hemdfarbe, die Haende bleiben Haut (nackte Arme wirken im Bild wie Kloetze)
		local c = rgb(a.sleeves[1], a.sleeves[2], a.sleeves[3])
		for _, n in ipairs(a.short and {"LeftUpperArm", "RightUpperArm"} or {"LeftUpperArm", "LeftLowerArm", "RightUpperArm", "RightLowerArm"}) do
			local p = model:FindFirstChild(n)
			if p then p.Color = c end
		end
		local bc = model:FindFirstChildOfClass("BodyColors")
		if bc then bc:Destroy() end
	end
	if a.legs then assemble(model) flatParts(model, a) end
	model.Parent = nil
	assemble(model)
	return model
end

function Kit.buildActor(name)
	if AVATARS[name] then return buildAvatar(name, AVATARS[name]) end
	local c = CAST[name]
	local d = Instance.new("HumanoidDescription")
	d.HeightScale = c.height
	d.WidthScale = c.width
	d.DepthScale = c.width
	d.HeadScale = c.head
	d.BodyTypeScale = 0
	d.ProportionScale = 0
	d.HeadColor = c.skin
	d.TorsoColor = c.shirt
	d.LeftArmColor = c.shirt
	d.RightArmColor = c.shirt
	d.LeftLegColor = c.pants
	d.RightLegColor = c.pants
	local model = Players:CreateHumanoidModelFromDescription(d, Enum.HumanoidRigType.R15)
	model.Name = name
	local hum = model:FindFirstChildOfClass("Humanoid")
	hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	local anim = model:FindFirstChild("Animate")
	if anim then anim:Destroy() end
	for _, s in ipairs(model:GetDescendants()) do
		if s:IsA("Script") or s:IsA("LocalScript") then s:Destroy() end
	end
	colorBody(model, c)
	local head = model:FindFirstChild("Head")
	Kit.buildFace(head, c.skin)
	addHair(model, head, c)
	toMotors(model)
	model:SetAttribute("Actor", name)
	return model
end

function Kit.buildActors()
	local folder = RS:FindFirstChild("StoryActors")
	if folder then folder:Destroy() end
	folder = Instance.new("Folder")
	folder.Name = "StoryActors"
	local names = {}
	for name in pairs(AVATARS) do names[name] = true end
	for name in pairs(CAST) do
		if not AVATARS[name] then names[name] = true end
	end
	for name in pairs(names) do
		local m = Kit.buildActor(name)
		m.Parent = folder
	end
	folder.Parent = RS
	return folder
end

------------------------------------------------------------------------------------------------ Posen
-- Winkel in Grad je Gelenk (X = nach vorn/hinten, Y = Drehung, Z = zur Seite). Rechter Arm: +X nach vorn,
-- +Z nach aussen; linker Arm gespiegelt (Z negativ = aussen). Huefte +X = Bein nach vorn, Knie -X = beugen.

local JOINTS = {
	Root = "LowerTorso", Waist = "UpperTorso", Neck = "Head",
	LeftShoulder = "LeftUpperArm", LeftElbow = "LeftLowerArm", LeftWrist = "LeftHand",
	RightShoulder = "RightUpperArm", RightElbow = "RightLowerArm", RightWrist = "RightHand",
	LeftHip = "LeftUpperLeg", LeftKnee = "LeftLowerLeg", LeftAnkle = "LeftFoot",
	RightHip = "RightUpperLeg", RightKnee = "RightLowerLeg", RightAnkle = "RightFoot",
}

local function V(x, y, z) return Vector3.new(x or 0, y or 0, z or 0) end

-- Arm-Winkel fuer die neuen Avatare: der Schulter-Drehpunkt sitzt innen am Rumpf (Ellbogen in Ruhe 0.54 aussen,
-- 0.63 tiefer). Die Cookie-Posen sind darauf ausgerechnet (Ziel-Handposition -> Winkel), nicht geschaetzt.
local POSES = {
	idle = {},
	stand = {},
	arms_crossed = {RightShoulder = V(65, 60, -65), RightElbow = V(65), LeftShoulder = V(50, -70, 60), LeftElbow = V(70)},
	hand_out = {RightShoulder = V(58, 0, 6), RightElbow = V(22), RightWrist = V(0, -80, 0)},
	reach = {RightShoulder = V(35, 10, -25), RightElbow = V(60)},
	push = {RightShoulder = V(82, 0, 0), RightElbow = V(6), Waist = V(-8)},
	block = {RightShoulder = V(0, 0, 82), LeftShoulder = V(0, 0, -82), RightElbow = V(12), LeftElbow = V(12)},
	hold_chest = {RightShoulder = V(42, 22, -4), RightElbow = V(62), LeftShoulder = V(42, -22, 4), LeftElbow = V(62)},
	hold_right = {RightShoulder = V(-40, 10, 25), RightElbow = V(105)},
	point = {RightShoulder = V(60, 30, -5), RightElbow = V(40)},
	point_down = {RightShoulder = V(55, 0, 4), RightElbow = V(0)},
	carry_low = {RightShoulder = V(6, 0, 8), LeftShoulder = V(6, 0, -8), RightElbow = V(14), LeftElbow = V(14)},
	carry_box = {RightShoulder = V(52, 24, 0), RightElbow = V(48), LeftShoulder = V(52, -24, 0), LeftElbow = V(48), Waist = V(4)},
	read = {RightShoulder = V(70, 26, 0), RightElbow = V(88), LeftShoulder = V(70, -26, 0), LeftElbow = V(88), Neck = V(-10)},
	shrug = {RightShoulder = V(-10, -30, -45), RightElbow = V(105), RightWrist = V(0, -60, 0), LeftShoulder = V(-10, 30, 45), LeftElbow = V(105), LeftWrist = V(0, 60, 0), Neck = V(0, 0, 8)},
	facepalm = {RightShoulder = V(122, 32, 0), RightElbow = V(124), Neck = V(-16)},
	laugh = {Waist = V(12), Neck = V(14), RightShoulder = V(28, 22, -10), RightElbow = V(62), LeftShoulder = V(28, -22, 10), LeftElbow = V(62)},
	scared = {RightShoulder = V(0, 60, -10), RightElbow = V(150), LeftShoulder = V(0, -60, 10), LeftElbow = V(150), Waist = V(8)},
	shocked = {RightShoulder = V(-40, 10, 25), RightElbow = V(75), LeftShoulder = V(-40, -10, -25), LeftElbow = V(75), Waist = V(6), Neck = V(6)},
	whisper = {RightShoulder = V(0, 80, -35), RightElbow = V(150), Neck = V(-6)},
	grab_door = {RightShoulder = V(72, -10, 0), RightElbow = V(28), Waist = V(8)},
	kick = {RightHip = V(-38), RightKnee = V(-42), Waist = V(-4), RightShoulder = V(20), LeftShoulder = V(-15)},
	tiptoe = {RightShoulder = V(-35, 20, 10), RightElbow = V(120), LeftShoulder = V(-35, -20, -10), LeftElbow = V(120)},
	sit = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1},
	sit_write = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(40), RightElbow = V(52), LeftShoulder = V(34), LeftElbow = V(58), Neck = V(-14)},
	sit_think = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(112, 22, 0), RightElbow = V(128), Neck = V(0, 0, 10)},
	sit_sad = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		Waist = V(-12), Neck = V(-18), RightShoulder = V(30), LeftShoulder = V(30), RightElbow = V(40), LeftElbow = V(40)},
	sad = {Neck = V(-18), Waist = V(-6), RightShoulder = V(-25, 20, 0), RightElbow = V(50), LeftShoulder = V(-25, -20, 0), LeftElbow = V(50)},
	hands_hips = {RightShoulder = V(8, 0, 34), RightElbow = V(96), LeftShoulder = V(8, 0, -34), LeftElbow = V(96)},
	-- breitbeinig und steif (unter Strom), Kopf im Nacken; die Arme setzt das Greifen
	zap_stiff = {RightHip = V(0, 0, 16), LeftHip = V(0, 0, -16), Waist = V(10), Neck = V(18), RightShoulder = V(20, 0, 70), RightElbow = V(40),
		LeftShoulder = V(20, 0, -70), LeftElbow = V(40)},
	lean_fwd = {Waist = V(-22), Neck = V(12)},
	yawn_head = {Neck = V(16), Waist = V(5)},
	belly_laugh = {Waist = V(-6), Neck = V(-12), RightShoulder = V(12, 0, 20), RightElbow = V(55), LeftShoulder = V(12, 0, -20), LeftElbow = V(55)},   -- zurueckgelehnt, Haende am Bauch, Gesicht frei
	fists = {RightShoulder = V(6, 0, 12), RightElbow = V(28), LeftShoulder = V(6, 0, -12), LeftElbow = V(28), Waist = V(-4), Neck = V(-6)},
	wave = {RightShoulder = V(10, 0, 150), RightElbow = V(30)},
	chef = {RightShoulder = V(10, 0, 34), RightElbow = V(96), LeftShoulder = V(8, 0, -34), LeftElbow = V(96), Waist = V(6), Neck = V(8)},
	type = {RightShoulder = V(40), RightElbow = V(50), LeftShoulder = V(40), LeftElbow = V(50), Neck = V(-10)},
	-- Cookie-Story
	jump = {RightShoulder = V(-10, 0, 0), LeftShoulder = V(-10, 0, 0), RightElbow = V(100), LeftElbow = V(100),
		RightHip = V(28), LeftHip = V(8), RightKnee = V(-45), LeftKnee = V(-25)},
	crouch = {RightHip = V(35), LeftHip = V(35), RightKnee = V(-55), LeftKnee = V(-55), Waist = V(14),
		RightShoulder = V(30, 0, 14), LeftShoulder = V(30, 0, -14), RightElbow = V(40), LeftElbow = V(40), _sit = 0.35},
	count = {RightShoulder = V(-25, 40, -10), RightElbow = V(105), LeftShoulder = V(-25, -40, 10), LeftElbow = V(105), Neck = V(-22)},
	show_up = {RightShoulder = V(0, 60, -15), RightElbow = V(150)},
	pour = {RightShoulder = V(0, 30, 0), RightElbow = V(85), LeftShoulder = V(-5, -40, 15), LeftElbow = V(85)},
	hold_two = {RightShoulder = V(-30, 20, 5), RightElbow = V(120), LeftShoulder = V(-30, -20, -5), LeftElbow = V(120)},
	hold_jar = {RightShoulder = V(-15, 30, -25), RightElbow = V(100), LeftShoulder = V(-15, -30, 25), LeftElbow = V(100)},
	eat_two = {RightShoulder = V(0, 70, -30), RightElbow = V(135), LeftShoulder = V(-30, -20, -5), LeftElbow = V(120), Neck = V(-4)},
	caught = {RightShoulder = V(0, 20, -20), RightElbow = V(150), LeftShoulder = V(0, -20, 20), LeftElbow = V(150), Neck = V(4)},
	eat = {RightShoulder = V(0, 70, -30), RightElbow = V(135), Neck = V(-4)},
	push_away = {RightShoulder = V(40, 30, -5), RightElbow = V(55), LeftShoulder = V(40, -30, 5), LeftElbow = V(55), Waist = V(-6), Neck = V(-14)},
	sit_push = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(40, 30, -5), RightElbow = V(55), LeftShoulder = V(40, -30, 5), LeftElbow = V(55), Waist = V(-6), Neck = V(-14)},
	hold_mug = {RightShoulder = V(-30, 40, -5), RightElbow = V(120)},
	look_down = {Neck = V(-30), Waist = V(-8)},
	mug_down = {RightShoulder = V(-30, 40, -5), RightElbow = V(120), Neck = V(-30), Waist = V(-8)},
	switch = {RightShoulder = V(60, 10, -10), RightElbow = V(60)},
	-- Grill-Story
	press_down = {RightShoulder = V(-30, 30, 10), RightElbow = V(90), Neck = V(-12)},
	lean_fence = {RightShoulder = V(-15, 30, -25), RightElbow = V(105), LeftShoulder = V(-15, -30, 25), LeftElbow = V(105), Waist = V(-14)},
	throw_back = {RightShoulder = V(45, -40, 20), RightElbow = V(150), Waist = V(6)},
	throw_fwd = {RightShoulder = V(50, 0, -30), RightElbow = V(55), Waist = V(-10)},
	calm_hands = {RightShoulder = V(-5, 20, -40), RightElbow = V(135), LeftShoulder = V(-5, -20, 40), LeftElbow = V(135)},
	hold_arm = {LeftShoulder = V(5, -90, -10), LeftElbow = V(85), RightShoulder = V(-25, 20, 0), RightElbow = V(50), Waist = V(-10), Neck = V(-10)},
	offer = {RightShoulder = V(10, 30, -15), RightElbow = V(90), LeftShoulder = V(10, -30, 15), LeftElbow = V(90)},
	sit_grill = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-6), _sit = 1, RightShoulder = V(-5, -10, -20), RightElbow = V(115)},
	sit_calm = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-6), _sit = 1, RightShoulder = V(-5, 20, -40), RightElbow = V(135), LeftShoulder = V(-5, -20, 40), LeftElbow = V(135)},
	sit_hurt = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-6), _sit = 1, LeftShoulder = V(5, -90, -10), LeftElbow = V(85), Waist = V(-12), Neck = V(-12)},
	sit_grab = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-6), _sit = 1, LeftShoulder = V(-5, -10, 0), LeftElbow = V(95)},
	hold_out = {RightShoulder = V(-10, 0, -45), RightElbow = V(120)},
	show_palm = {RightShoulder = V(5, -10, -20), RightElbow = V(150)},
	press_side = {RightShoulder = V(0, 0, 45), RightElbow = V(0)},
	hips = {RightShoulder = V(-35, 20, 10), RightElbow = V(65), LeftShoulder = V(-35, -20, -10), LeftElbow = V(65)},
	drop_in = {RightShoulder = V(-20, 20, 0), RightElbow = V(120)},
	-- Rummel-Story
	grab2 = {RightShoulder = V(78, 0, 8), RightElbow = V(8), LeftShoulder = V(78, 0, -8), LeftElbow = V(8)},
	grab2_up = {RightShoulder = V(112, 0, 8), RightElbow = V(6), LeftShoulder = V(108, 0, -8), LeftElbow = V(6)},
	yawn = {RightShoulder = V(0, 70, -30), RightElbow = V(135), LeftShoulder = V(78, 0, -8), LeftElbow = V(8), Neck = V(10)},
	offer_right = {LeftShoulder = V(78, 0, -8), LeftElbow = V(8), RightShoulder = V(62, 0, 30), RightElbow = V(14), RightWrist = V(0, -80, 0)},
	shake = {RightShoulder = V(72, 0, -14), RightElbow = V(8), RightWrist = V(0, 80, 0), Waist = V(-20), LeftShoulder = V(42, 0, -22), LeftElbow = V(24)},
	lean_box = {LeftShoulder = V(42, 0, -22), LeftElbow = V(24), Waist = V(-10), RightShoulder = V(8, 0, 34), RightElbow = V(96)},
	stomp = {RightHip = V(42), RightKnee = V(-60), Waist = V(-6), RightShoulder = V(-20), LeftShoulder = V(15)},
	dial = {LeftShoulder = V(84, 0, 0), LeftElbow = V(6), Waist = V(-6)},
	zapped = {RightShoulder = V(72, 0, -14), RightElbow = V(8), RightWrist = V(0, 80, 0), LeftShoulder = V(0, 0, -70), LeftElbow = V(40), Waist = V(8), Neck = V(12)},
	cheer = {RightShoulder = V(0, 0, 158), RightElbow = V(12), LeftShoulder = V(0, 0, -158), LeftElbow = V(12)},
	lean_counter = {RightShoulder = V(46, 0, 12), RightElbow = V(10), LeftShoulder = V(46, 0, -12), LeftElbow = V(10), Waist = V(-24), Neck = V(-12)},
	look_hands = {RightShoulder = V(10, 30, -15), RightElbow = V(90), LeftShoulder = V(10, -30, 15), LeftElbow = V(90), Neck = V(-22)},
	hug = {RightShoulder = V(70, 0, -18), RightElbow = V(40), LeftShoulder = V(70, 0, 18), LeftElbow = V(40), Neck = V(-16)},
	-- Weihnachts-Story
	show_left = {LeftShoulder = V(55, -25, 10), LeftElbow = V(95), Neck = V(-12)},           -- schaut auf die leere Hand
	dig = {Waist = V(-10), Neck = V(-8), RightShoulder = V(45, 0, 5), RightElbow = V(40), LeftShoulder = V(40, 0, -5), LeftElbow = V(45)},
	forkeat = {RightShoulder = V(35, 15, 0), RightElbow = V(85), LeftShoulder = V(30, -10, 0), LeftElbow = V(45)},   -- Gabel vor der Brust, Gesicht frei
	hold_lap = {RightShoulder = V(25, 20, 0), RightElbow = V(35), LeftShoulder = V(25, -20, 0), LeftElbow = V(35)},
	ring_up = {RightShoulder = V(110, 25, 0), RightElbow = V(50)},
	-- am Tisch: Haende liegen locker auf der Tischkante (Arme weit vor dem Koerper wirken bei diesen Avataren wie Kloetze
	-- vor dem Gesicht); "sit_fork": rechte Hand mit der Gabel etwas hoeher, Gesicht bleibt frei
	sit_table = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(18, 10, 0), RightElbow = V(35), LeftShoulder = V(18, -10, 0), LeftElbow = V(35)},
	sit_fork = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(25, 15, 0), RightElbow = V(60), LeftShoulder = V(18, -10, 0), LeftElbow = V(35)},
	floor_sit = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-8), LeftKnee = V(-8), _sit = 1},
	hold_det = {RightShoulder = V(45, 0, 0), RightElbow = V(15)},
	clap = {RightShoulder = V(40, 35, 0), RightElbow = V(60), LeftShoulder = V(40, -35, 0), LeftElbow = V(60)},   -- Haende vor der Brust
	hug_box = {RightShoulder = V(35, 25, 0), RightElbow = V(40), LeftShoulder = V(35, -25, 0), LeftElbow = V(40)},  -- Geschenk vor dem Bauch
	hug_box2 = {RightShoulder = V(20, 30, 0), RightElbow = V(55), LeftShoulder = V(20, -30, 0), LeftElbow = V(55)},
	sit_box = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(45, 15, 0), RightElbow = V(70), LeftShoulder = V(45, -15, 0), LeftElbow = V(70)},
	ring_left = {LeftShoulder = V(40, 0, -60), LeftElbow = V(80)},
	slide = {RightHip = V(55), LeftHip = V(25), RightKnee = V(-10), LeftKnee = V(-30), Waist = V(14), RightShoulder = V(10, 0, 110),
		LeftShoulder = V(10, 0, -110), RightElbow = V(20), LeftElbow = V(20)},
	dive = {RightShoulder = V(165, 0, 12), LeftShoulder = V(165, 0, -12), RightElbow = V(10), LeftElbow = V(10), Neck = V(20)},
	lie_hold = {RightShoulder = V(52, 24, 0), RightElbow = V(48), LeftShoulder = V(52, -24, 0), LeftElbow = V(48), Neck = V(20)},
	lie_empty = {RightShoulder = V(0, 0, 70), LeftShoulder = V(0, 0, -70), RightElbow = V(30), LeftElbow = V(30), Neck = V(20)},
}
-- Klassenzimmer-Story. Sitzen am Pult = sit_table; "stuck" = am Stuhl festgeklebt hochdruecken (Becken kippt, der Stuhl geht
-- mit); "turtle" = vorgebeugt mit dem Stuhl auf dem Ruecken (Oberkoerper fast waagerecht, Beine senkrecht)
local function onSit(t) for _, j in ipairs({"RightHip", "LeftHip"}) do t[j] = t[j] or V(90) end for _, j in ipairs({"RightKnee", "LeftKnee"}) do t[j] = t[j] or V(-90) end t._sit = t._sit or 1 return t end
POSES.stuck = onSit({Root = V(-24), RightKnee = V(-64), LeftKnee = V(-64), _sit = 0.7, Neck = V(16),
	RightShoulder = V(46, 0, 10), RightElbow = V(8), LeftShoulder = V(46, 0, -10), LeftElbow = V(8)})
POSES.sit_back = onSit({Waist = V(10), Neck = V(-4), RightShoulder = V(4, 0, 22), RightElbow = V(18), LeftShoulder = V(4, 0, -22), LeftElbow = V(18)})
POSES.sit_down_point = onSit({RightShoulder = V(14, 0, 30), RightElbow = V(4), LeftShoulder = V(38, -6, 0), LeftElbow = V(52), Neck = V(-10)})
POSES.sit_point_back = onSit({Waist = V(0, 30, 0), LeftShoulder = V(-62, 0, -38), LeftElbow = V(4), RightShoulder = V(40, -20, 0), RightElbow = V(54)})
POSES.sit_lean = onSit({Waist = V(-10), Neck = V(8), RightShoulder = V(48, 8, 0), RightElbow = V(54), LeftShoulder = V(48, -8, 0), LeftElbow = V(54)})
POSES.sit_bite = onSit({RightShoulder = V(30, 40, 0), RightElbow = V(80), LeftShoulder = V(38, -6, 0), LeftElbow = V(52), Waist = V(-2), Neck = V(-4)})
POSES.sit_laugh = onSit({Waist = V(8), Neck = V(12), RightShoulder = V(14, 44, 0), RightElbow = V(82), LeftShoulder = V(14, -44, 0), LeftElbow = V(82)})
POSES.sit_laugh2 = onSit({Waist = V(-8), Neck = V(8), RightShoulder = V(48, 4, 4), RightElbow = V(50), LeftShoulder = V(14, -44, 0), LeftElbow = V(90)})
POSES.sit_palms = onSit({RightShoulder = V(6, 0, 56), RightElbow = V(88), LeftShoulder = V(6, 0, -56), LeftElbow = V(88)})
POSES.sit_up_arms = onSit({RightShoulder = V(20, 0, 78), RightElbow = V(52), LeftShoulder = V(20, 0, -78), LeftElbow = V(52), Waist = V(4)})
POSES.sit_book = onSit({RightShoulder = V(26, 18, 0), RightElbow = V(58), LeftShoulder = V(26, -18, 0), LeftElbow = V(58), Neck = V(-4)})
POSES.sit_hands = onSit({RightShoulder = V(20, 14, 0), RightElbow = V(88), LeftShoulder = V(20, -14, 0), LeftElbow = V(88), Neck = V(-24), Waist = V(-2)})
POSES.sit_cool = onSit({Waist = V(9), RightShoulder = V(-18, 0, 96), RightElbow = V(128), LeftShoulder = V(-18, 0, -96), LeftElbow = V(128)})
POSES.sit_pull = onSit({Root = V(-16), _sit = 0.82, RightKnee = V(-74), LeftKnee = V(-74), Neck = V(14), RightShoulder = V(-6, 0, 16), RightElbow = V(6), LeftShoulder = V(-6, 0, -16), LeftElbow = V(6)})
POSES.pocket = {RightShoulder = V(-34, 0, 14), RightElbow = V(34), LeftShoulder = V(4, 0, -10), LeftElbow = V(12), Neck = V(0, 0, 0)}
POSES.turtle = {Root = V(-74), RightHip = V(74), LeftHip = V(74), Neck = V(58), RightShoulder = V(70, 0, 4), RightElbow = V(20), LeftShoulder = V(70, 0, -4), LeftElbow = V(20)}
POSES.hang = {Root = V(-70), RightHip = V(50), LeftHip = V(50), RightKnee = V(-24), LeftKnee = V(-24), Neck = V(56),
	RightShoulder = V(96, 0, 34), RightElbow = V(18), LeftShoulder = V(96, 0, -34), LeftElbow = V(18)}
POSES.watch = {RightShoulder = V(0, 22, 0), RightElbow = V(70), LeftShoulder = V(-6, 0, -6), LeftElbow = V(22), Neck = V(-22)}
POSES.watch_out = {RightShoulder = V(66, 4, 0), RightElbow = V(12), LeftShoulder = V(-6, 0, -6), LeftElbow = V(22)}
POSES.watch_point = {RightShoulder = V(20, 18, 0), RightElbow = V(74), LeftShoulder = V(0, 0, -96), LeftElbow = V(6)}
POSES.folded = {RightShoulder = V(8, 60, 0), RightElbow = V(84), LeftShoulder = V(2, -60, 0), LeftElbow = V(80)}
POSES.clip_face = {RightShoulder = V(38, 12, 0), RightElbow = V(64), LeftShoulder = V(38, -12, 0), LeftElbow = V(64), Waist = V(-8), Neck = V(6)}
POSES.side_down = {RightShoulder = V(2, 0, 9), RightElbow = V(10), LeftShoulder = V(2, 0, -9), LeftElbow = V(10)}
POSES.lapel = {RightShoulder = V(4, 30, 0), RightElbow = V(72), LeftShoulder = V(4, -30, 0), LeftElbow = V(72), Neck = V(4)}
POSES.present = {LeftShoulder = V(0, 0, -92), LeftElbow = V(8), RightShoulder = V(16, 20, 0), RightElbow = V(62)}
POSES.kneel = {RightHip = V(88), RightKnee = V(-90), LeftHip = V(4), LeftKnee = V(-88), _sit = 0.92, RightShoulder = V(40, 0, 4), RightElbow = V(26), LeftShoulder = V(10, 0, -8), LeftElbow = V(16)}
POSES.pat = {RightShoulder = V(76, 0, 16), RightElbow = V(10), LeftShoulder = V(2, 0, -9), LeftElbow = V(12)}
POSES.phone = {RightShoulder = V(22, 22, 0), RightElbow = V(78), LeftShoulder = V(2, 0, -9), LeftElbow = V(10), Neck = V(-20)}
POSES.point_fwd = {RightShoulder = V(84, 0, 4), RightElbow = V(4), LeftShoulder = V(8, 0, -30), LeftElbow = V(70), Waist = V(6)}
POSES.sit_desk = onSit({RightShoulder = V(38, 6, 0), RightElbow = V(52), LeftShoulder = V(38, -6, 0), LeftElbow = V(52), Waist = V(2)})
POSES.sit_slap = onSit({Waist = V(-4), Neck = V(8), RightShoulder = V(52, 0, 6), RightElbow = V(56), LeftShoulder = V(38, -6, 0), LeftElbow = V(52)})
POSES.sit_fingers = onSit({RightShoulder = V(8, 0, 40), RightElbow = V(118), LeftShoulder = V(38, -6, 0), LeftElbow = V(52), Waist = V(4)})
POSES.rule_point = {RightShoulder = V(26, 18, 0), RightElbow = V(78), LeftShoulder = V(0, 0, -146), LeftElbow = V(4), Neck = V(4)}
POSES.present_r = {RightShoulder = V(10, 0, 98), RightElbow = V(6), LeftShoulder = V(16, -20, 0), LeftElbow = V(62)}
POSES.show_side = {RightShoulder = V(18, 0, 34), RightElbow = V(104), LeftShoulder = V(2, 0, -9), LeftElbow = V(10)}
POSES.cheer = {RightShoulder = V(10, 0, 152), RightElbow = V(16), LeftShoulder = V(10, 0, -152), LeftElbow = V(16), Neck = V(8)}
POSES.arms_show = {RightShoulder = V(10, 0, 42), RightElbow = V(22), LeftShoulder = V(10, 0, -42), LeftElbow = V(22), Neck = V(-6)}
POSES.point_left = {LeftShoulder = V(14, 0, -86), LeftElbow = V(4), RightShoulder = V(6, 50, 0), RightElbow = V(68), Waist = V(4)}
POSES.point_side = {LeftShoulder = V(12, 0, -84), LeftElbow = V(4), RightShoulder = V(2, 0, 9), RightElbow = V(12), Neck = V(3)}
POSES.suit_show = {RightShoulder = V(12, 0, 14), RightElbow = V(34), LeftShoulder = V(12, 0, -14), LeftElbow = V(34), Neck = V(-6)}
POSES.hold_letter = {RightShoulder = V(30, 10, 0), RightElbow = V(56), LeftShoulder = V(30, -10, 0), LeftElbow = V(56), Neck = V(3)}
POSES.hold_front = {RightShoulder = V(24, 6, 0), RightElbow = V(52), LeftShoulder = V(24, 0, -14), LeftElbow = V(30)}
-- Gesten zum Reden (His Story: alle 1-2 s eine neue Geste, nie eine Pose halten). g_ = im Stehen, sit_ = am Pult
POSES.sit_point = onSit({RightShoulder = V(76, -4, 0), RightElbow = V(6), LeftShoulder = V(38, -6, 0), LeftElbow = V(52), Waist = V(-4), Neck = V(4)})
POSES.sit_self = onSit({RightShoulder = V(2, 48, 0), RightElbow = V(88), LeftShoulder = V(38, -6, 0), LeftElbow = V(52), Neck = V(4, 0, 6)})
POSES.sit_open = onSit({RightShoulder = V(26, 0, 30), RightElbow = V(74), LeftShoulder = V(26, 0, -30), LeftElbow = V(74), Waist = V(3)})
POSES.sit_thumb = onSit({RightShoulder = V(-6, 0, 58), RightElbow = V(124), LeftShoulder = V(4, 0, -14), LeftElbow = V(20), Waist = V(4), Neck = V(4, 0, -6)})
POSES.sit_push = onSit({Root = V(-24), RightKnee = V(-64), LeftKnee = V(-64), _sit = 0.7, Neck = V(16), RightShoulder = V(62, 0, 8), RightElbow = V(40), LeftShoulder = V(62, 0, -8), LeftElbow = V(40)})
POSES.g_open = {RightShoulder = V(14, 0, 26), RightElbow = V(70), LeftShoulder = V(14, 0, -26), LeftElbow = V(70)}
POSES.g_point = {RightShoulder = V(80, -4, 0), RightElbow = V(6), LeftShoulder = V(4, 0, -12), LeftElbow = V(24), Waist = V(-6), Neck = V(4)}
POSES.g_wag = {RightShoulder = V(30, -6, 10), RightElbow = V(100), LeftShoulder = V(2, 0, -26), LeftElbow = V(66)}
POSES.g_up = {RightShoulder = V(38, 0, 16), RightElbow = V(84), LeftShoulder = V(2, 0, -9), LeftElbow = V(10), Neck = V(4)}
POSES.g_up2 = {RightShoulder = V(66, 0, 22), RightElbow = V(92), LeftShoulder = V(2, 0, -9), LeftElbow = V(10), Neck = V(8)}
POSES.g_cut = {RightShoulder = V(16, 0, 44), RightElbow = V(34), LeftShoulder = V(16, 0, -44), LeftElbow = V(34), Neck = V(4)}
POSES.watch_tap = {RightShoulder = V(0, 22, 0), RightElbow = V(70), LeftShoulder = V(10, -52, 0), LeftElbow = V(96), Neck = V(-6)}
POSES.dive = {Root = V(-78), RightHip = V(30), LeftHip = V(30), RightKnee = V(-20), LeftKnee = V(-20), Neck = V(56), RightShoulder = V(150, 0, -6), RightElbow = V(6), LeftShoulder = V(150, 0, 6), LeftElbow = V(6)}
POSES.thumbs = {RightShoulder = V(34, 0, 26), RightElbow = V(70), LeftShoulder = V(8, 0, -30), LeftElbow = V(92)}
Kit.POSES = POSES

------------------------------------------------------------------------------------------------ Regisseur
local State = {}
-- zum Pruefen von aussen (Studio-Konsole): Posen aendern, Figuren und Kamera abfragen
function Kit.getState() return State end

local function findMark(name)
	local set = workspace:FindFirstChild("StorySet_Kitchen")
	local m = set and set:FindFirstChild("Marks") and set.Marks:FindFirstChild(name)
	return m
end

local function findProp(name)
	local set = workspace:FindFirstChild("StorySet_Kitchen")
	if not set then return nil end
	local p = set.Props:FindFirstChild(name)
	if p then return p end
	return set:FindFirstChild(name, true)
end

local function setVisible(obj, on)
	local parts = {}
	if obj:IsA("BasePart") or obj:IsA("Decal") then table.insert(parts, obj) end
	for _, d in ipairs(obj:GetDescendants()) do
		if d:IsA("BasePart") or d:IsA("Decal") or d:IsA("Texture") then table.insert(parts, d) end
		if d:IsA("SurfaceGui") then d.Enabled = on end
		if d:IsA("Light") then d.Enabled = on end              -- Lampen in Requisiten gehen mit an und aus
	end
	for _, p in ipairs(parts) do
		if p.Name ~= "Hinge" then
			-- eigene Grund-Transparenz (Glas usw.) behalten
			local base = p:GetAttribute("BaseT")
			if base == nil then
				base = p.Transparency < 1 and p.Transparency or 0
				p:SetAttribute("BaseT", base)
			end
			p.Transparency = on and base or 1
		end
	end
end

-- weich ein-/ausblenden: v = 0 sichtbar (mit der eigenen Grund-Transparenz), 1 = unsichtbar
local function fadeProp(obj, v)
	local list = {obj}
	for _, d in ipairs(obj:GetDescendants()) do table.insert(list, d) end
	for _, d in ipairs(list) do
		if d:IsA("BasePart") or d:IsA("Decal") or d:IsA("Texture") then
			local base = d:GetAttribute("BaseT")
			if base == nil then
				base = d.Transparency
				if base >= 1 then base = 0 end
				d:SetAttribute("BaseT", base)
			end
			if not (d:IsA("BasePart") and d.Name == "Hinge") then
				d.Transparency = base + (1 - base) * v
			end
		elseif d:IsA("SurfaceGui") then
			d.Enabled = v < 0.98
		end
	end
end

local function angles(v) return CFrame.Angles(rad(v.X), rad(v.Y), rad(v.Z)) end

local Actor = {}
Actor.__index = Actor

local function newActor(template, name)
	local m = template:Clone()
	m.Name = name
	local self = setmetatable({}, Actor)
	self.model = m
	self.name = name
	self.root = m:FindFirstChild("HumanoidRootPart")
	self.head = m:FindFirstChild("Head")
	self.face = self.head:FindFirstChild("FaceGui")
	self.fc = self.head:FindFirstChildOfClass("FaceControls")
	self.facs = {}
	self.hum = m:FindFirstChildOfClass("Humanoid")
	toMotors(m)
	self.motors = {}
	-- Gelenk-Achsen: neue Avatare haben gedrehte Rig-Attachments (C0 mit Drehung). Die Posen sind im Koerper-Rahmen
	-- gedacht (X = nach vorne heben, Z = zur Seite, Y = drehen); darum wird jede Drehung in den C0-Rahmen umgerechnet.
	self.jrot, self.jrotInv = {}, {}
	for joint, partName in pairs(JOINTS) do
		local p = m:FindFirstChild(partName)
		local mo = p and p:FindFirstChild(joint)
		if mo and mo:IsA("Motor6D") then
			self.motors[joint] = mo
			local r = mo.C0 - mo.C0.Position
			self.jrot[joint], self.jrotInv[joint] = r, r:Inverse()
		end
	end
	-- Abstand Wurzel -> Fusssohle aus der Geometrie (Skalierung und Schuhe inklusive)
	assemble(m)
	local minY = math.huge
	for _, p in ipairs(m:GetDescendants()) do
		if p:IsA("BasePart") and p ~= self.root and not p:FindFirstAncestorOfClass("Accessory") then
			minY = math.min(minY, p.Position.Y - p.Size.Y / 2)
		end
	end
	self.footY = self.root.Position.Y - minY
	self.root.Anchored = true
	for _, p in ipairs(m:GetDescendants()) do
		if p:IsA("BasePart") then
			p.CanCollide = false
			p.CanQuery = false
			if p ~= self.root then p.Anchored = false end
		end
	end
	self.hum.PlatformStand = true
	self.hum:SetStateEnabled(Enum.HumanoidStateType.FallingDown, false)
	self.hum:SetStateEnabled(Enum.HumanoidStateType.Ragdoll, false)
	self.pose = {}
	self.poseFrom = {}
	self.poseT0 = 0
	self.poseDur = 0.2
	self.expr = "calm"
	self.cf = self.root.CFrame
	self.move = nil
	self.hipY = (self.footY and self.footY < math.huge) and self.footY or (self.root.Size.Y * 0.5 + (self.hum.HipHeight or 2))
	self.scale = (m:FindFirstChild("Head").Size.Y / 1.2)
	self.lookYaw = 0
	self.speaking = nil
	self.seed = (#name * 7.31) % 3
	self.pale = 0
	self.skin = self.head.Color
	m.Parent = workspace
	return self
end

function Actor:place(markName)
	local mk = findMark(markName)
	if not mk then return end
	self.cf = CFrame.new(mk.Position + Vector3.new(0, self.hipY, 0)) * (mk.CFrame - mk.CFrame.Position)
	self.move = nil
end

function Actor:walkTo(markName, t, dur, arc, back, run, keep)
	local mk = findMark(markName)
	if not mk then return end
	local goal = CFrame.new(mk.Position + Vector3.new(0, self.hipY, 0)) * (mk.CFrame - mk.CFrame.Position)
	-- arc > 0: Sprung (Bogen nach oben, Beine angezogen) statt Gehen
	-- back: rueckwaerts (geschleudert) - die Figur dreht sich nicht in Laufrichtung
	-- run: rennen (gleichmaessig, grosse Schritte); keep: Schritte nicht ausklingen lassen (laeuft aus dem Bild)
	self.move = {from = self.cf, to = goal, t0 = t, dur = math.max(0.2, dur or 1.0), arc = arc, back = back, run = run, keep = keep}
end

-- "sit+point" usw.: zwei Posen uebereinander (die zweite gewinnt bei gleichen Gelenken)
local function poseOf(name)
	if POSES[name] then return POSES[name] end
	local a, b = tostring(name):match("^([%w_]+)%+([%w_]+)$")
	if a and POSES[a] and POSES[b] then
		local out = {}
		for k, v in pairs(POSES[a]) do out[k] = v end
		for k, v in pairs(POSES[b]) do out[k] = v end
		POSES[name] = out
		return out
	end
	return POSES.idle
end

function Actor:setPose(name, t, dur)
	local target = poseOf(name)
	self.poseFrom = self:currentPose(t)
	self.pose = target
	self.poseName = name
	self.poseT0 = t
	self.poseDur = dur or 0.22
end

-- schnell rein, minimal drueber, zurueck (wie von Hand animiert) statt gleichfoermig
local function springy(x)
	x = clamp(x, 0, 1)
	local c = 1.1
	return 1 + (c + 1) * (x - 1) ^ 3 + c * (x - 1) ^ 2
end

function Actor:currentPose(t)
	local x = (t - self.poseT0) / math.max(0.01, self.poseDur)
	local a = Kit.clean and springy(x) or smooth(x)
	local out = {}
	for joint in pairs(JOINTS) do
		local from = self.poseFrom[joint] or V()
		local to = self.pose[joint] or V()
		out[joint] = from:Lerp(to, a)
	end
	out._sit = (self.poseFrom._sit or 0) + ((self.pose._sit or 0) - (self.poseFrom._sit or 0)) * a
	return out
end

-- Drehung v (Grad, im Rahmen des Elternteils) als Motor6D.Transform im C0-Rahmen
function Actor:jointCF(joint, v)
	local r = self.jrot and self.jrot[joint]
	if r then return self.jrotInv[joint] * angles(v) * r end
	return angles(v)
end

-- wo die Haende in der Ziel-Pose landen (die Kamera wird gesetzt, bevor die Pose fertig eingeblendet ist)
function Actor:predictHands()
	local out = {}
	local ut = self.model:FindFirstChild("UpperTorso")
	if not ut then return out end
	local function T(j)
		local v = self.pose[j]
		return v and self:jointCF(j, v) or CFrame.new()
	end
	for _, side in ipairs({"Right", "Left"}) do
		local sh, el, wr = self.motors[side .. "Shoulder"], self.motors[side .. "Elbow"], self.motors[side .. "Wrist"]
		if sh and el and wr then
			local up = ut.CFrame * sh.C0 * T(side .. "Shoulder") * sh.C1:Inverse()
			local low = up * el.C0 * T(side .. "Elbow") * el.C1:Inverse()
			local hand = low * wr.C0 * T(side .. "Wrist") * wr.C1:Inverse()
			table.insert(out, hand.Position)
		end
	end
	return out
end

-- Greifen: Hand oder Fuss landet GENAU auf einem Punkt (zwei Gelenke, z. B. Schulter + Ellbogen). Posen allein
-- treffen Griffe, Kasse oder die Hand des anderen nie genau - und je nach Figurengroesse woanders.
local CHAINS = {
	Right = {a = "RightShoulder", b = "RightElbow", c = "RightWrist", pole = Vector3.new(0.7, -1, 0.5)},
	Left = {a = "LeftShoulder", b = "LeftElbow", c = "LeftWrist", pole = Vector3.new(-0.7, -1, 0.5)},
	RightFoot = {a = "RightHip", b = "RightKnee", c = "RightAnkle", pole = Vector3.new(0.1, 0.2, -1)},
	LeftFoot = {a = "LeftHip", b = "LeftKnee", c = "LeftAnkle", pole = Vector3.new(-0.1, 0.2, -1)},
}
local function arcRot(from, to)
	local dot = clamp(from:Dot(to), -1, 1)
	local axis = from:Cross(to)
	if axis.Magnitude < 1e-4 then
		if dot > 0 then return CFrame.new() end
		axis = from:Cross(Vector3.xAxis)
		if axis.Magnitude < 1e-3 then axis = from:Cross(Vector3.yAxis) end
	end
	return CFrame.fromAxisAngle(axis.Unit, math.acos(dot))
end

function Actor:setReach(key, r, t)
	self.reach = self.reach or {}
	if not CHAINS[key] then return end
	if r == false or r == nil then
		local cur = self.reach[key]
		if cur and not cur.offT then cur.offT = t end
		self.model:SetAttribute("Reach_" .. key, nil)
		return
	end
	local to = r.to or r
	local old = self.reach[key]
	-- fuer die Kontrolle von aussen: wohin diese Hand gerade greifen soll
	self.model:SetAttribute("Reach_" .. key, Vector3.new(to[1], to[2], to[3]))
	self.reach[key] = {to = Vector3.new(to[1], to[2], to[3]), t0 = t, dur = r.dur or 0.2, jit = r.jit, hz = r.hz,
		pole = r.pole and Vector3.new(r.pole[1], r.pole[2], r.pole[3]) or nil,
		-- schon am Greifen: von der alten Stelle zur neuen gleiten statt aus der Pose neu anzusetzen
		from = old and not old.offT and old.to or nil}
end

function Actor:solveReach(key, r, t)
	local ch = CHAINS[key]
	local A, B, C = self.motors[ch.a], self.motors[ch.b], self.motors[ch.c]
	if not (A and B and C and A.Part0 and A.Part1) then return end
	local w = smooth((t - r.t0) / math.max(0.01, r.dur))
	local T = r.to
	if r.from then
		T = r.from:Lerp(r.to, w)
		w = 1
	end
	if r.offT then
		w = w * (1 - smooth((t - r.offT) / 0.2))
		if t - r.offT >= 0.2 then self.reach[key] = nil return end
	end
	if w <= 0 then return end
	if r.jit then T = T + Vector3.new(0, r.jit * math.sin(t * (r.hz or 9) * 2 * math.pi), 0) end
	local P0 = A.Part0.CFrame
	local S = (P0 * A.C0).Position
	local restUp = P0 * A.C0 * A.C1:Inverse()
	local e0 = (restUp * B.C0).Position
	local L1 = (e0 - S).Magnitude
	local h0 = (restUp * B.C0 * B.C1:Inverse() * C.C0 * C.C1:Inverse()).Position
	local L2 = (h0 - e0).Magnitude
	local toT = T - S
	if toT.Magnitude < 1e-3 or L1 < 1e-3 or L2 < 1e-3 then return end
	local d = clamp(toT.Magnitude, math.abs(L1 - L2) + 0.02, L1 + L2 - 0.01)
	local dir = toT.Unit
	local a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
	local h = math.sqrt(math.max(L1 * L1 - a * a, 0))
	local pole = self.root.CFrame:VectorToWorldSpace(r.pole or ch.pole)
	local pp = pole - dir * pole:Dot(dir)
	pp = pp.Magnitude > 1e-3 and pp.Unit or Vector3.yAxis
	local E = S + dir * a + pp * h
	local W1 = CFrame.new(S) * arcRot((e0 - S).Unit, (E - S).Unit) * CFrame.new(-S) * restUp
	local restLow = W1 * B.C0 * B.C1:Inverse()
	local Ep = (W1 * B.C0).Position
	local hr = (restLow * C.C0 * C.C1:Inverse()).Position
	local W2 = CFrame.new(Ep) * arcRot((hr - Ep).Unit, (S + dir * d - Ep).Unit) * CFrame.new(-Ep) * restLow
	A.Transform = A.Transform:Lerp(A.C0:Inverse() * P0:Inverse() * W1 * A.C1, w)
	B.Transform = B.Transform:Lerp(B.C0:Inverse() * W1:Inverse() * W2 * B.C1, w)
	C.Transform = C.Transform:Lerp(CFrame.new(), w)
end

function Actor:lookNow(t)
	local L = self.lookMove
	if not L then return self.lookYaw end
	return L.from + (L.to - L.from) * smooth((t - L.t0) / 0.2)
end

function Actor:update(t, dt)
	-- Position (Gehen)
	local walking = false
	local cf = self.cf
	if self.move then
		local mv = self.move
		local a = (t - mv.t0) / mv.dur
		if a >= 1 then
			cf = mv.to
			self.cf = mv.to
			self.move = nil
		elseif a >= 0 then
			local jumping = mv.arc and mv.arc > 0
			walking = not jumping
			local e = (jumping or mv.run) and a or smooth(a)
			local pos = mv.from.Position:Lerp(mv.to.Position, e)
			if jumping then pos = pos + Vector3.new(0, mv.arc * math.sin(math.pi * a), 0) end
			local dir = (mv.to.Position - mv.from.Position) * Vector3.new(1, 0, 1)
			-- auf der Stelle: langsam umdrehen; beim Gehen: in Laufrichtung schauen
			local rot = (mv.from - mv.from.Position):Lerp(mv.to - mv.to.Position, smooth(a))
			if dir.Magnitude > 0.5 and a < 0.85 and not mv.back then
				rot = CFrame.lookAt(Vector3.new(), dir.Unit) - Vector3.new()
				if Kit.clean then
					-- weich in die Laufrichtung hinein und am Ziel weich heraus drehen
					local f = mv.from - mv.from.Position
					if a < 0.15 then rot = f:Lerp(rot, smooth(a / 0.15)) end
					if a > 0.7 and not mv.run then rot = rot:Lerp(mv.to - mv.to.Position, smooth((a - 0.7) / 0.15)) end
				end
			end
			cf = CFrame.new(pos) * rot
			self.jumping = jumping
		else
			cf = mv.from
		end
	end
	local pose = self:currentPose(t)
	if self.move and self.move.arc and self.move.arc > 0 then
		-- im Sprung: Beine anziehen, Arme raus
		local a = clamp((t - self.move.t0) / self.move.dur, 0, 1)
		local k = math.sin(math.pi * a)
		for joint, v in pairs(POSES.jump) do
			pose[joint] = (pose[joint] or V()):Lerp(v, k)
		end
	end
	local s = self.scale
	local sitDrop = (pose._sit or 0) * 1.0 * s
	local bob = 0
	if walking and Kit.clean and self.move then
		-- Schrittlaenge passt zum Weg: die Fuesse rutschen nicht. run = vorgelehnt, grosse Schritte, Arme angewinkelt
		local mv = self.move
		local dist = ((mv.to.Position - mv.from.Position) * Vector3.new(1, 0, 1)).Magnitude
		local a = clamp((t - mv.t0) / mv.dur, 0, 1)
		local run = mv.run
		local amp = run and 44 or 27
		local stride = (run and 6.6 or 3.9) * s
		local ph = (run and a or smooth(a)) * dist / stride * 2 * math.pi
		local sw, k = math.sin(ph), math.min(1, a / 0.12, (1 - a) / 0.12)
		if mv.keep then k = 1 end
		pose.RightHip = pose.RightHip + V(amp * sw * k)
		pose.LeftHip = pose.LeftHip + V(-amp * sw * k)
		pose.RightKnee = pose.RightKnee + V((run and -62 or -34) * math.max(0, math.sin(ph - 1.9)) * k)
		pose.LeftKnee = pose.LeftKnee + V((run and -62 or -34) * math.max(0, math.sin(ph - 1.9 + math.pi)) * k)
		if not self.pose.RightShoulder then pose.RightShoulder = pose.RightShoulder + V(-(run and 46 or 22) * sw * k) if run then pose.RightElbow = pose.RightElbow + V(70 * k) end end
		if not self.pose.LeftShoulder then pose.LeftShoulder = pose.LeftShoulder + V((run and 46 or 22) * sw * k) if run then pose.LeftElbow = pose.LeftElbow + V(70 * k) end end
		if run and not self.pose.Root then pose.Waist = pose.Waist + V(-12 * k) end
		bob = (run and 0.2 or 0.07) * s * math.abs(math.cos(ph)) * k
	elseif walking then
		local ph = t * 9.5
		local sw = math.sin(ph)
		pose.RightHip = pose.RightHip + V(28 * sw)
		pose.LeftHip = pose.LeftHip + V(-28 * sw)
		pose.RightKnee = pose.RightKnee + V(-32 * math.max(0, -sw))
		pose.LeftKnee = pose.LeftKnee + V(-32 * math.max(0, sw))
		if not self.pose.RightShoulder or (self.pose.RightShoulder.Magnitude < 1) then
			pose.RightShoulder = pose.RightShoulder + V(-24 * sw)
		end
		if not self.pose.LeftShoulder or (self.pose.LeftShoulder.Magnitude < 1) then
			pose.LeftShoulder = pose.LeftShoulder + V(24 * sw)
		end
		bob = 0.08 * s * math.abs(math.cos(ph))
	end
	if self.wiggle then
		local w = self.wiggle
		local a = t - w.t0
		if a >= 0 and a <= w.dur then
			local j = w.joint or "RightShoulder"
			pose[j] = (pose[j] or V()) + V((w.amp or 12) * math.sin(a * (w.hz or 10) * 2 * math.pi))
		elseif a > w.dur then
			self.wiggle = nil
		end
	end
	-- Schleifen (Lachen, Zappeln, Zittern): Liste {Gelenk, x, y, z, Hz, Phase}; "bob" hebt die ganze Figur
	if self.loop then
		local lt = t - (self.loopT0 or 0)
		local k = smooth(lt / 0.18)
		for _, l in ipairs(self.loop) do
			local w = math.sin((lt * l[5] + (l[6] or 0)) * 2 * math.pi) * k
			if l[1] == "bob" then bob = bob + (l[2] or 0) * (0.5 + 0.5 * w) else pose[l[1]] = (pose[l[1]] or V()) + V(l[2] * w, l[3] * w, l[4] * w) end
		end
	end
	if Kit.clean and self.speaking then
		-- beim Reden geht der Kopf mit (weich ein- und ausgeblendet), sonst wirkt die Figur wie eine Puppe
		local on = 0
		for _, w in ipairs(self.speaking) do if t >= w[1] - 0.05 and t <= w[2] + 0.08 then on = 1 break end end
		self.nod = (self.nod or 0) + (on - (self.nod or 0)) * math.min(1, dt * 9)
		pose.Neck = pose.Neck + V(3.4 * self.nod * math.sin(t * 9.4), 2.2 * self.nod * math.sin(t * 4.1), 1.6 * self.nod * math.sin(t * 5.3))
		pose.Waist = pose.Waist + V(1.4 * self.nod * math.sin(t * 4.7))
	end
	-- Atmen und leichtes Schwanken
	local br = math.sin(t * 2.1 + self.seed)
	pose.Waist = pose.Waist + V(1.2 * br)
	pose.Neck = pose.Neck + V(0.8 * math.sin(t * 1.3 + self.seed), Kit.clean and self:lookNow(t) or self.lookYaw, 0)
	self.root.CFrame = cf + Vector3.new(0, bob - sitDrop, 0)
	for joint, mo in pairs(self.motors) do
		local v = pose[joint]
		if v then mo.Transform = self:jointCF(joint, v) end
	end
	if self.reach then
		for key, r in pairs(self.reach) do self:solveReach(key, r, t) end
	end
	-- Gesicht: Blinzeln und Mund
	local blinkPhase = (t + self.seed * 1.7) % 3.6
	local blink = blinkPhase < 0.12
	local talk = nil
	local mouth = nil
	if self.speaking then
		talk = false
		mouth = 0
		for _, w in ipairs(self.speaking) do
			if t >= w[1] and t <= w[2] then
				talk = (math.floor((t - w[1]) / 0.1) % 2 == 0)
				-- etwa eine Silbe pro 0,16 s: Kiefer auf und zu
				local len = math.max(0.08, w[2] - w[1])
				local syl = math.max(1, math.floor(len / 0.16 + 0.5))
				mouth = 0.16 + 0.34 * math.abs(math.sin((t - w[1]) / len * math.pi * syl))
				break
			end
		end
	end
	if self.chewing and t >= self.chewing[1] and t <= self.chewing[2] then
		mouth = math.max(mouth or 0, 0.06 + 0.16 * math.abs(math.sin((t - self.chewing[1]) * 9)))
	end
	if self.face then
		Kit.setFace(self.face, self.expr, talk, blink)
	elseif self.fc then
		Kit.setFacs(self.fc, self.facs, self.expr, mouth, blink, dt)
	end
	-- Blass werden
	if self.pale > 0 then
		self.head.Color = self.skin:Lerp(rgb(245, 245, 240), self.pale)
	end
	-- rot anlaufen (Wut)
	if self.flush and self.flush > 0 then
		self.head.Color = self.skin:Lerp(rgb(226, 70, 56), self.flush)
	elseif self.flush == 0 then
		self.head.Color = self.skin
		self.flush = nil
	end
end

-- Kamera relativ zu Figuren / Requisiten / Marken
local function headPos(a) return a.head.Position end

-- steht eine andere Figur zwischen Kamera p und Blickpunkt look? (Kopf und Bauch als Kugeln)
local function blockedBy(A, p, look, own)
	local seg = look - p
	local len2 = seg:Dot(seg)
	if len2 < 1e-4 then return false end
	for _, B in pairs(State.actors) do
		if B ~= A and B.root then
			local flat = (p - B.root.Position) * Vector3.new(1, 0, 1)
			if flat.Magnitude < 1.8 * B.scale and p.Y < B.head.Position.Y + 1.2 then return true end
			local pts = {{B.head.Position, 1.0}, {B.root.Position, 1.4}}
			for _, hn in ipairs({"RightHand", "LeftHand"}) do
				local hp = B.model:FindFirstChild(hn)
				if hp then table.insert(pts, {hp.Position, 0.75}) end
			end
			for _, hp in ipairs(B:predictHands()) do table.insert(pts, {hp, 0.75}) end
			for _, q in ipairs(pts) do
				local tt = clamp((q[1] - p):Dot(seg) / len2, 0, 1)
				if (q[1] - (p + seg * tt)).Magnitude < q[2] * B.scale then return true end
			end
		end
	end
	-- eigene Haende und Gehaltenes zwischen Kamera und Gesicht
	if own and A and A.model and A.head then
		local face = A.head.Position
		local seg2 = face - p
		local l2 = seg2:Dot(seg2)
		if l2 > 1e-4 then
			-- nur die Haende der Ziel-Pose zaehlen (die jetzigen sind evtl. noch auf dem Weg dorthin)
			local pts = {}
			for _, hp in ipairs(A:predictHands()) do table.insert(pts, {hp, 0.4}) end
			for _, h in pairs(State.holds) do
				if State.actors[h.who] == A and h.hand ~= "Head" then
					local pr = findProp(h.prop)
					if pr then table.insert(pts, {pr:IsA("Model") and pr:GetPivot().Position or pr.Position, 0.6}) end
				end
			end
			for _, q in ipairs(pts) do
				local tt = (q[1] - p):Dot(seg2) / l2
				if tt > 0 and tt < 0.85 and (q[1] - (p + seg2 * tt)).Magnitude < q[2] * A.scale then return true end
			end
		end
	end
	return false
end

-- Kamera nicht hinter Waende/Schraenke stellen: vom Blickpunkt zur Kamera pruefen, notfalls davor ziehen
local function clearOfWalls(look, p)
	local set = workspace:FindFirstChild("StorySet_Kitchen")
	if not set then return p end
	local params = RaycastParams.new()
	-- Moebel-Requisiten (Stuehle usw.) zaehlen als Hindernis; nicht: Figuren, Marken, flache Bodensachen, Gehaltenes
	local ex = {set:FindFirstChild("Marks")}
	for _, B in pairs(State.actors) do table.insert(ex, B.model) end
	for _, n in ipairs({"Flour", "Prints"}) do
		local pr = set.Props:FindFirstChild(n)
		if pr then table.insert(ex, pr) end
	end
	for _, h in pairs(State.holds) do
		local pr = set.Props:FindFirstChild(h.prop)
		if pr then table.insert(ex, pr) end
	end
	params.FilterDescendantsInstances = ex
	params.FilterType = Enum.RaycastFilterType.Exclude
	local r = workspace:Raycast(look, p - look, params)
	if r then
		local q = r.Position - (p - look).Unit * 0.35
		return q, (q - look).Magnitude / math.max((p - look).Magnitude, 1e-3)
	end
	return p, 1
end

local function camFor(spec)
	local kind = spec.kind
	local A = spec.actor and State.actors[spec.actor]
	if kind == "mark" then
		local mk = findMark(spec.name)
		if not mk then return nil end
		local look = mk:GetAttribute("LookAt")
		local cf = look and CFrame.lookAt(mk.Position, look) or mk.CFrame
		return cf, spec.fov or mk:GetAttribute("Fov") or 55, spec.focus and Vector3.new(spec.focus[1], spec.focus[2], spec.focus[3]) or look
	elseif kind == "pos" then
		local p = Vector3.new(spec.pos[1], spec.pos[2], spec.pos[3])
		local l = Vector3.new(spec.look[1], spec.look[2], spec.look[3])
		return CFrame.lookAt(p, l), spec.fov or 50, spec.focus and Vector3.new(spec.focus[1], spec.focus[2], spec.focus[3]) or l
	elseif A then
		local s = A.scale
		local H = headPos(A)
		local fwd = (A.root.CFrame.LookVector * Vector3.new(1, 0, 1)).Unit
		local fov = spec.fov or 50
		-- Kamera-Punkt, Blickpunkt, Brennweite und Fokus je Einstellungsgroesse fuer einen Seitenwinkel
		local function framing(side)
			-- Abstaende fuer Hochformat (9:16-Ausschnitt): Nahe zeigt Kopf und Schultern, Halbnah bis zur Huefte
			local dir = CFrame.Angles(0, rad(side), 0) * fwd
			if kind == "close" then
				return H + dir * ((spec.dist or 3.7) * s) + Vector3.new(0, (spec.up or -0.05) * s, 0), H - Vector3.new(0, 0.6 * s, 0), spec.fov or 60, H
			elseif kind == "face" then
				-- Weitwinkel ganz nah am Gesicht (wie die Vorbilder): leicht von unten, Kopf und Schultern
				return H + dir * ((spec.dist or 2.7) * s) + Vector3.new(0, (spec.up or -0.3) * s, 0), H - Vector3.new(0, 0.12 * s, 0), spec.fov or 82, H
			elseif kind == "ecu" then
				return H + dir * ((spec.dist or 2.4) * s), H - Vector3.new(0, 0.15 * s, 0), spec.fov or 50, H
			elseif kind == "medium" then
				return H + dir * ((spec.dist or 5.4) * s) + Vector3.new(0, -0.3 * s, 0), H - Vector3.new(0, 1.3 * s, 0), spec.fov or 60, H - Vector3.new(0, 0.8 * s, 0)
			elseif kind == "full" then
				return H + dir * ((spec.dist or 7.7) * s) + Vector3.new(0, -0.8 * s, 0), H - Vector3.new(0, 2.1 * s, 0), spec.fov or 60, H - Vector3.new(0, 1.5 * s, 0)
			elseif kind == "low" then
				return H + dir * ((spec.dist or 4.2) * s) - Vector3.new(0, 1.9 * s, 0), H - Vector3.new(0, 0.4 * s, 0), spec.fov or 60, H
			elseif kind == "high" then
				return H + dir * ((spec.dist or 4.2) * s) + Vector3.new(0, 2.0 * s, 0), H - Vector3.new(0, 0.9 * s, 0), spec.fov or 60, H
			end
			return nil
		end
		local base = spec.side or 0
		if spec._side and framing(spec._side) then
			-- Winkel steht schon fest (mitfahrende Kamera, Schaerfe): nicht neu suchen, sonst springt das Bild
			local p, look, f, focus = framing(spec._side)
			p = clearOfWalls(look, p)
			return CFrame.lookAt(p, look), f, focus
		end
		if framing(base) then
			-- steht jemand im Bild oder eine Wand im Weg, den Winkel schrittweise wegdrehen;
			-- sonst den am wenigsten schlechten nehmen
			local best, bestScore
			for i, off in ipairs({0, 35, -35, 70, -70, 100, -100}) do
				local p, look, f, focus = framing(base + off)
				local q, frac = clearOfWalls(look, p)
				local blocked = blockedBy(A, q, look, kind ~= "full" and kind ~= "high")
				local behind = math.abs(((base + off + 180) % 360) - 180) > 115
				if not blocked and not behind and frac > 0.75 then
					best = {q, look, f, focus, base + off}
					break
				end
				-- lieber von vorne (auch leicht verdeckt) als von hinten: Winkel zur Blickrichtung der Figur zaehlt
				local absAng = math.abs(((base + off + 180) % 360) - 180)
				local score = (blocked and 0 or 2) + math.min(frac, 1) - absAng / 150 - (absAng > 115 and 3 or 0)
				if not bestScore or score > bestScore then
					bestScore = score
					best = {q, look, f, focus, base + off}
				end
			end
			spec._side = best[5]
			return CFrame.lookAt(best[1], best[2]), best[3], best[4]
		end
		if kind == "ots" then
			local B = State.actors[spec.to]
			if not B then return nil end
			local HB = headPos(B)
			local toB = ((HB - H) * Vector3.new(1, 0, 1))
			if toB.Magnitude < 0.1 then toB = fwd end
			toB = toB.Unit
			local right = toB:Cross(Vector3.new(0, 1, 0)).Unit
			local p = H - toB * (1.7 * s) + right * ((spec.shoulder or 0.55) * s) + Vector3.new(0, 0.15 * s, 0)
			return CFrame.lookAt(p, HB - Vector3.new(0, 0.35 * B.scale, 0)), spec.fov or 45, HB
		elseif kind == "povprop" then
			local pr = findProp(spec.prop)
			if not pr then return nil end
			local target = pr:IsA("Model") and pr:GetPivot().Position or pr.Position
			local eye = H + fwd * 0.32 * s + Vector3.new(0, 0.08 * s, 0)
			return CFrame.lookAt(eye, target), spec.fov or 45, target
		elseif kind == "pov" then
			local B = State.actors[spec.to]
			local target = B and (headPos(B) - Vector3.new(0, 0.4 * B.scale, 0)) or (H + fwd * 5)
			return CFrame.lookAt(H + fwd * 0.3 * s, target), spec.fov or 55, target
		elseif kind == "pan" then
			-- fester Standpunkt, die Kamera dreht der Figur hinterher (mit track = true jedes Bild)
			local p = Vector3.new(spec.pos[1], spec.pos[2], spec.pos[3])
			local target = H - Vector3.new(0, (spec.down or 1.2) * s, 0)
			return CFrame.lookAt(p, target), spec.fov or 50, H
		end
	elseif kind == "insert" then
		local p = findProp(spec.prop)
		if not p then return nil end
		local pos = p:IsA("Model") and p:GetPivot().Position or p.Position
		local dir = spec.dir and Vector3.new(spec.dir[1], spec.dir[2], spec.dir[3]).Unit or Vector3.new(0, 0.35, -1).Unit
		local d = spec.dist or 2.6
		return CFrame.lookAt(pos + dir * d, pos), spec.fov or 50, pos
	end
	return nil
end

local function applyLight(kind)
	local set = workspace:FindFirstChild("StorySet_Kitchen")
	-- Belichtung je Stimmung (Tag drinnen ist sonst ueberstrahlt, die dunkle Nacht zu schwarz)
	Lighting.ExposureCompensation = (kind == "day" and -0.25) or (kind == "dark" and 0.35) or 0
	if kind == "christmas" then
		-- Heiligabend: draussen blaue Daemmerung, drinnen warmes Licht von Kronleuchter, Kamin, Kerzen und Baum
		Lighting.ClockTime = 18.3
		Lighting.GeographicLatitude = 50
		Lighting.Brightness = 0.6
		Lighting.Ambient = rgb(84, 66, 58)
		Lighting.OutdoorAmbient = rgb(60, 66, 96)
		Lighting.EnvironmentDiffuseScale = 0.4
		Lighting.EnvironmentSpecularScale = 0.6
		Lighting.ExposureCompensation = 0.35
		local cc = Lighting:FindFirstChild("StoryCC") or Instance.new("ColorCorrectionEffect")
		cc.Name = "StoryCC"
		cc.Saturation = 0.1
		cc.Contrast = 0.08
		cc.Brightness = 0.02
		cc.TintColor = rgb(255, 246, 236)
		cc.Parent = Lighting
		return
	end
	if kind == "class" then
		-- heller Vormittag im Klassenzimmer (wie Gneef): Sonne faellt durch die Fenster, warme Waende, kraeftige Farben
		Lighting.ClockTime = 9.6
		Lighting.GeographicLatitude = 30
		Lighting.Brightness = 2.2
		Lighting.Ambient = rgb(142, 133, 120)
		Lighting.OutdoorAmbient = rgb(136, 131, 122)
		Lighting.EnvironmentDiffuseScale = 0.25
		Lighting.EnvironmentSpecularScale = 0.2
		Lighting.ExposureCompensation = 0.08
		local cc = Lighting:FindFirstChild("StoryCC") or Instance.new("ColorCorrectionEffect")
		cc.Name = "StoryCC"
		cc.Saturation = 0.14
		cc.Contrast = 0.07
		cc.Brightness = 0.01
		cc.TintColor = rgb(255, 250, 242)
		cc.Parent = Lighting
		return
	end
	if kind == "fair" then
		-- Rummel am Tag (wie Gneef): klarer Nachmittag, Sonne schraeg von vorn-links, weiche Schatten, kraeftige Farben
		Lighting.ClockTime = 14.4
		Lighting.GeographicLatitude = 35
		Lighting.Brightness = 2.8
		Lighting.Ambient = rgb(96, 94, 100)
		Lighting.OutdoorAmbient = rgb(128, 126, 134)
		Lighting.EnvironmentDiffuseScale = 1
		Lighting.EnvironmentSpecularScale = 1
		Lighting.ExposureCompensation = 0
		local cc = Lighting:FindFirstChild("StoryCC") or Instance.new("ColorCorrectionEffect")
		cc.Name = "StoryCC"
		cc.Saturation = 0.12
		cc.Contrast = 0.06
		cc.Brightness = 0.01
		cc.Parent = Lighting
		return
	end
	if kind == "night" then
		Lighting.ClockTime = 21.2
		Lighting.Brightness = 1.2
		Lighting.Ambient = rgb(30, 30, 40)
		for _, l in ipairs(set:GetDescendants()) do
			if l:IsA("PointLight") and l.Parent and l.Parent.Name:match("^CeilingLight") then l.Brightness = 0.25 end
		end
	elseif kind == "day" then
		Lighting.ClockTime = 13.5
		Lighting.Brightness = 2.2
		Lighting.Ambient = rgb(70, 68, 66)
		for _, l in ipairs(set:GetDescendants()) do
			if l:IsA("PointLight") and l.Parent and l.Parent.Name:match("^CeilingLight") then l.Brightness = 1.1 end
		end
	elseif kind == "basement" then
		Lighting.ClockTime = 21.2
		Lighting.Brightness = 1.0
		Lighting.Ambient = rgb(40, 38, 44)
	elseif kind == "dark" or kind == "lightson" then
		-- Mitternacht: "dark" = alle Lampen aus, nur Mondlicht durchs Fenster; "lightson" = Licht an
		local on = kind == "lightson"
		Lighting.ClockTime = 0.5
		Lighting.Brightness = on and 1.0 or 0.6
		Lighting.Ambient = on and rgb(70, 66, 62) or rgb(30, 34, 56)
		for _, l in ipairs(set:GetDescendants()) do
			if l:IsA("PointLight") or l:IsA("SpotLight") or l:IsA("SurfaceLight") then
				local owner = l.Parent and l.Parent.Name or ""
				if owner:match("^CeilingLight") or owner:match("^CounterLight") then
					l.Enabled = on
					l.Brightness = on and 1.3 or 0
					if l.Parent:IsA("BasePart") then l.Parent.Material = on and Enum.Material.Neon or Enum.Material.SmoothPlastic end
				elseif owner == "Bulb" and l.Parent.Parent and l.Parent.Parent.Name == "TableLamp" then
					l.Enabled = on
					l.Parent.Material = on and Enum.Material.Neon or Enum.Material.SmoothPlastic
				elseif owner == "MoonGlow" then
					l.Enabled = not on
				elseif owner == "Light" and l.Parent.Parent and l.Parent.Parent.Name == "Hallway" then
					l.Enabled = on
					l.Parent.Material = on and Enum.Material.Neon or Enum.Material.SmoothPlastic
				end
			end
		end
	end
	if kind ~= "dark" and kind ~= "lightson" then
		-- tagsueber/abends: Lampen wieder normal an, Mondlicht aus
		for _, l in ipairs(set:GetDescendants()) do
			if l:IsA("PointLight") or l:IsA("SpotLight") or l:IsA("SurfaceLight") then
				local owner = l.Parent and l.Parent.Name or ""
				if owner:match("^CeilingLight") or owner:match("^CounterLight") or owner == "Bulb" or owner == "Light" then
					l.Enabled = true
					if l.Parent:IsA("BasePart") then l.Parent.Material = Enum.Material.Neon end
				elseif owner == "MoonGlow" then
					l.Enabled = false
				end
			end
		end
	end
end

-- Requisiten bewegen / an Haende haengen
local function propCF(p)
	return p:IsA("Model") and p:GetPivot() or p.CFrame
end
local function setPropCF(p, cf)
	if p:IsA("Model") then p:PivotTo(cf) else p.CFrame = cf end
end

local function doorAngle(model, deg)
	local hinge = model.PrimaryPart
	if not hinge then return end
	if not model:GetAttribute("Closed") then model:SetAttribute("Closed", hinge.CFrame) end
	local closed = model:GetAttribute("Closed")
	local target = closed * CFrame.Angles(0, rad(deg), 0)
	-- alle Teile relativ zum Scharnier mitdrehen
	model:PivotTo(target)
end

local function runCue(c, t)
	if c.actor then
		local A = State.actors[c.actor]
		if not A then return end
		if c.place then A:place(c.place) end
		if c.walk then A:walkTo(c.walk, t, c.dur, c.arc, c.back, c.run, c.keep) end
		if c.loop ~= nil then A.loop = c.loop or nil A.loopT0 = t end
		if c.chew then A.chewing = {t, t + c.chew} end
		if c.shadow ~= nil then
			local hl = A.model:FindFirstChild("StoryShadow")
			if c.shadow and not hl then
				hl = Instance.new("Highlight")
				hl.Name = "StoryShadow"
				hl.FillColor = Color3.fromRGB(6, 6, 12)
				hl.FillTransparency = 0
				hl.OutlineColor = Color3.fromRGB(110, 130, 190)
				hl.OutlineTransparency = 0.65
				hl.DepthMode = Enum.HighlightDepthMode.Occluded
				hl.Adornee = A.model
				hl.Parent = A.model
			elseif not c.shadow and hl then
				hl:Destroy()
			end
		end
		if c.pose then A:setPose(c.pose, t, c.blend) end
		if c.hideacc then
			-- Accessoire aus-/einblenden (z. B. der Schuh, der wegfliegt): {Muster = true/false}
			for pat, hidden in pairs(c.hideacc) do
				for _, acc in ipairs(A.model:GetChildren()) do
					if acc:IsA("Accessory") and acc.Name:lower():find(pat:lower(), 1, true) then
						for _, d in ipairs(acc:GetDescendants()) do
							if d:IsA("BasePart") then d.LocalTransparencyModifier = hidden and 1 or 0 d.Transparency = hidden and 1 or 0 end
						end
					end
				end
			end
		end
		if c.reach then
			for key, r in pairs(c.reach) do A:setReach(key, r, t) end
		end
		if c.face then A.expr = c.face end
		if c.look ~= nil then A.lookMove = {from = A:lookNow(t), to = c.look, t0 = t} A.lookYaw = c.look end
		if c.pale then A.pale = c.pale end
		if c.flush ~= nil then A.flush = c.flush end
		if c.wiggle then A.wiggle = {joint = c.wiggle.joint, amp = c.wiggle.amp, hz = c.wiggle.hz, t0 = t, dur = c.wiggle.dur or 1} end
		if c.hold ~= nil then
			local hand = c.hand or "RightHand"
			if c.hold == false or c.hold == "" then
				for k, h in pairs(State.holds) do if h.who == c.actor and h.hand == hand and not h.keep then State.holds[k] = nil end end
			else
				State.holds[c.actor .. ":" .. hand .. ":" .. c.hold] = {who = c.actor, prop = c.hold, hand = hand, off = c.off, up = c.up, keep = c.keep}
			end
		end
		if c.hat ~= nil then
			State.hats[c.actor] = c.hat and c.hat ~= "" and c.hat or nil
			local hat = findProp(c.hat ~= "" and c.hat or "ChefHat")
			if hat then setVisible(hat, c.hat and c.hat ~= "" and true or false) end
		end
	end
	if c.prop then
		local p = findProp(c.prop)
		if p then
			if c.show ~= nil then setVisible(p, c.show) State.blink[c.prop] = nil end
			if c.blink ~= nil then
				-- Blitz: zuckt unregelmaessig an und aus (blink = Wechsel pro Sekunde, false = aus)
				State.blink[c.prop] = c.blink and {hz = c.blink, seed = #c.prop * 1.37} or nil
				if not c.blink then setVisible(p, false) end
			end
			if c.emit ~= nil then
				for _, e in ipairs(p:GetDescendants()) do
					if e:IsA("ParticleEmitter") then e.Enabled = c.emit end
				end
			end
			if c.fade ~= nil then
				-- weich ein-/ausblenden (0 = sichtbar, 1 = weg); merkt sich die Grund-Transparenz je Teil
				State.fades[c.prop] = {to = c.fade, t0 = t, dur = c.dur or 1.0, from = State.fadeVal[c.prop] or 1}
			end
			if c.follow ~= nil and p:IsA("BasePart") then
				local base = c.follow and findProp(c.follow)
				if base and base:IsA("BasePart") then
					State.follow[p] = {base = base, rel = base.CFrame:ToObjectSpace(p.CFrame)}
				else
					State.follow[p] = nil
				end
			end
			if c.door ~= nil then
				State.doors[c.prop] = {from = State.doorAngle[c.prop] or 0, to = c.door, t0 = t, dur = c.dur or 0.3}
			end
			if c.to then
				local goal
				if type(c.to) == "string" then
					local mk = findMark(c.to)
					goal = mk and mk.CFrame
				else
					goal = CFrame.new(c.to[1], c.to[2], c.to[3]) * (propCF(p) - propCF(p).Position)
					if c.rot then goal = CFrame.new(c.to[1], c.to[2], c.to[3]) * CFrame.Angles(rad(c.rot[1]), rad(c.rot[2]), rad(c.rot[3])) end
				end
				if goal then State.moves[c.prop] = {from = propCF(p), to = goal, t0 = t, dur = c.dur or 0.4, arc = c.arc} end
			end
		end
	end
	if c.cam then
		-- die Einstellung wird erst in update() berechnet, wenn alle Figuren schon an ihrem neuen Platz stehen
		State.shot = {cf = nil, fov = nil, t0 = t, push = c.cam.push or 0.12, shake = c.cam.shake or 0, spec = c.cam, track = c.cam.track, from = State.lastCF}
	end
	if c.light then applyLight(c.light) end
	if c.dim ~= nil then
		State.dim.BackgroundTransparency = 1 - c.dim
		State.dim.Visible = c.dim > 0
	end
end

local function update(t, dt)
	for _, A in pairs(State.actors) do A:update(t, dt) end
	-- Tueren
	for name, d in pairs(State.doors) do
		local a = smooth((t - d.t0) / d.dur)
		local deg = d.from + (d.to - d.from) * a
		State.doorAngle[name] = deg
		local p = findProp(name)
		if p then doorAngle(p, deg) end
		if name == "FreezerDoor" then
			local fl = findProp("FreezerLight")
			local glow = fl and fl:FindFirstChild("Glow")
			if glow then glow.Enabled = deg > 5 end
		end
		if a >= 1 then State.doors[name] = nil end
	end
	-- zuckende Blitze
	for name, b in pairs(State.blink) do
		local p = findProp(name)
		if p then
			local k = math.floor(t * b.hz + b.seed)
			local on = (math.sin(k * 12.9898 + b.seed) * 43758.5453) % 1 > 0.38
			if b.on ~= on then b.on = on setVisible(p, on) end
		end
	end
	-- weich ein-/ausblenden
	for name, f in pairs(State.fades) do
		local a = smooth((t - f.t0) / f.dur)
		local v = f.from + (f.to - f.from) * a
		State.fadeVal[name] = v
		local p = findProp(name)
		if p then fadeProp(p, v) end
		if a >= 1 then State.fades[name] = nil end
	end
	-- bewegte Requisiten
	for name, mv in pairs(State.moves) do
		local a = smooth((t - mv.t0) / mv.dur)
		local p = findProp(name)
		if p then setPropCF(p, mv.from:Lerp(mv.to, a) + Vector3.new(0, (mv.arc or 0) * math.sin(math.pi * a), 0)) end
		if a >= 1 then State.moves[name] = nil end
	end
	-- gehaltene Requisiten
	for _, h in pairs(State.holds) do
		local A = State.actors[h.who]
		local p = findProp(h.prop)
		local hand = A and A.model:FindFirstChild(h.hand)
		if A and h.hand == "Both" then
			local r, l = A.model:FindFirstChild("RightHand"), A.model:FindFirstChild("LeftHand")
			if r and l then hand = {Position = (r.Position + l.Position) / 2, CFrame = CFrame.new((r.Position + l.Position) / 2) * (A.root.CFrame - A.root.CFrame.Position)} end
		end
		if p and hand then
			local off = h.off and (CFrame.new(h.off[1], h.off[2], h.off[3]) * CFrame.Angles(rad(h.off[4] or 0), rad(h.off[5] or 0), rad(h.off[6] or 0))) or CFrame.new(0, -0.35 * A.scale, -0.25 * A.scale)
			if h.up then
				-- aufrecht vor dem Koerper (Blatt zeigt nicht mit der Hand mit), nur die Position kommt von der Hand
				local rot = A.root.CFrame - A.root.CFrame.Position
				setPropCF(p, CFrame.new(hand.Position) * rot * off)
			else
				setPropCF(p, hand.CFrame * off)
			end
		end
	end
	for p, f in pairs(State.follow) do
		p.CFrame = f.base.CFrame * f.rel
	end
	-- Huete
	for who, hatName in pairs(State.hats) do
		local A = State.actors[who]
		local hat = findProp(hatName)
		if A and hat then setPropCF(hat, A.head.CFrame * CFrame.new(0, 0.85 * A.scale, 0.05 * A.scale)) end
	end
	-- Kamera
	local sh = State.shot
	if sh and not sh.cf then
		local cf, fov = camFor(sh.spec)
		if cf then
			sh.cf, sh.fov = cf, fov
		else
			sh = nil
		end
	end
	if sh then
		local cf = sh.cf
		if sh.track then
			local tcf, tfov = camFor(sh.spec)
			if tcf then cf = tcf end
		end
		local age = t - sh.t0
		local sp = sh.spec
		if sp.pos2 then
			local a = sp.lin and clamp(age / (sp.dur or 2), 0, 1) or smooth(age / (sp.dur or 2))
			local p = Vector3.new(sp.pos[1], sp.pos[2], sp.pos[3]):Lerp(Vector3.new(sp.pos2[1], sp.pos2[2], sp.pos2[3]), a)
			local l = Vector3.new(sp.look[1], sp.look[2], sp.look[3]):Lerp(Vector3.new((sp.look2 or sp.look)[1], (sp.look2 or sp.look)[2], (sp.look2 or sp.look)[3]), a)
			cf = CFrame.lookAt(p, l)
			sh.focus = l                      -- Schaerfe faehrt mit (sonst wird die laufende Figur unscharf)
		end
		if sp.drift then
			-- wie von Hand gefuehrt: langsam seitlich um den Blickpunkt (His Story), das Motiv bleibt in der Mitte
			local tgt = cf.Position + cf.LookVector * (sp.focusd or 9)
			cf = CFrame.lookAt(cf.Position + cf.RightVector * (sp.drift * (age - 0.8)), tgt)
		end
		cf = cf * CFrame.new(0, 0, -sh.push * math.min(age, 4))
		-- Ruck-Zoom: startet weiter weg (snap > 0) oder naeher (snap < 0) und schnappt in 0,22 s auf die Einstellung
		if sp.snap and age < 0.22 then
			local k = 1 - (age / 0.22)
			cf = cf * CFrame.new(0, 0, sp.snap * 3 * k * k)
		end
		-- Schraeglage und Handkamera (leichtes Schwanken, immer an)
		local hand = sp.hand or (Kit.clean and 0.2 or 0.35)
		cf = cf * CFrame.Angles(rad(hand * 0.5 * math.sin(t * 2.3)), rad(hand * 0.6 * math.sin(t * 1.7 + 2)), rad((sp.roll or 0) + hand * 0.4 * math.sin(t * 1.3 + 1)))
		-- Reissschwenk: die ersten 0,16 s vom letzten Bild herueberziehen
		if sp.whip and sh.from and age < 0.16 then
			cf = sh.from:Lerp(cf, smooth(age / 0.16))
		end
		if sh.shake > 0 then
			cf = cf * CFrame.Angles(rad(sh.shake * math.sin(t * 31)), rad(sh.shake * math.sin(t * 23 + 1)), 0)
		end
		local cam = workspace.CurrentCamera
		-- andere Skripte (Studio-Werkzeuge, Kamera-Module) duerfen uns die Kamera nicht wegnehmen
		if cam.CameraType ~= Enum.CameraType.Scriptable then cam.CameraType = Enum.CameraType.Scriptable end
		cam.CFrame = cf
		State.lastCF = cf
		cam.FieldOfView = sh.fov
		-- Tiefenunschaerfe: scharf auf das Motiv (Kopf / Requisite), Hintergrund weich - je naeher, desto staerker
		local dof = State.dof
		if dof then
			local _, _, focus = camFor(sh.spec)
			focus = sh.focus or focus
			if focus then
				local d = (focus - cf.Position).Magnitude
				local k = sh.spec.kind
				local tight = (k == "ecu" or k == "face" or k == "insert" or k == "close" or k == "povprop")
				local mid = (k == "medium" or k == "ots" or k == "low" or k == "high" or k == "pov")
				dof.FocusDistance = d
				dof.InFocusRadius = clamp(d * (tight and 0.22 or 0.35), 0.6, 7)
				dof.FarIntensity = sh.spec.blur or (tight and 0.85 or (mid and 0.6 or 0.32))
				dof.NearIntensity = tight and 0.35 or 0.2
			end
		end
	end
end

function Kit.prepare()
	-- Spieler weg, Oberflaeche aus, Kamera in unsere Hand
	local lp = Players.LocalPlayer
	if lp and lp.Character then
		for _, p in ipairs(lp.Character:GetDescendants()) do
			if p:IsA("BasePart") then p.Transparency = 1 end
			if p:IsA("Decal") then p.Transparency = 1 end
		end
		local hrp = lp.Character:FindFirstChild("HumanoidRootPart")
		if hrp then hrp.Anchored = true hrp.CFrame = CFrame.new(0, -200, 0) end
	end
	pcall(function() game:GetService("StarterGui"):SetCoreGuiEnabled(Enum.CoreGuiType.All, false) end)
	local cam = workspace.CurrentCamera
	cam.CameraType = Enum.CameraType.Scriptable
	local dof = Lighting:FindFirstChild("StoryDOF")
	if not dof then
		dof = Instance.new("DepthOfFieldEffect")
		dof.Name = "StoryDOF"
		dof.FarIntensity = 0.5
		dof.NearIntensity = 0.2
		dof.FocusDistance = 10
		dof.InFocusRadius = 4
		dof.Parent = Lighting
	end
	Kit.dof = dof
	local pg = lp and lp:FindFirstChildOfClass("PlayerGui")
	local gui = pg and pg:FindFirstChild("StoryOverlay")
	if not gui and pg then
		gui = Instance.new("ScreenGui")
		gui.Name = "StoryOverlay"
		gui.IgnoreGuiInset = true
		gui.ResetOnSpawn = false
		gui.DisplayOrder = 100
		gui.Parent = pg
		local f = Instance.new("Frame")
		f.Name = "Flash"
		f.Size = UDim2.fromScale(1, 1)
		f.BackgroundColor3 = rgb(255, 255, 255)
		f.BorderSizePixel = 0
		f.Visible = false
		f.Parent = gui
		local d = Instance.new("Frame")
		d.Name = "Dim"
		d.Size = UDim2.fromScale(1, 1)
		d.BackgroundColor3 = rgb(0, 0, 0)
		d.BackgroundTransparency = 1
		d.BorderSizePixel = 0
		-- unsichtbar lassen, solange nicht abgedunkelt wird (sonst zeichnet der Client ein graues Bild)
		d.Visible = false
		d.Parent = gui
	end
	-- nur unsere eigenen Effekte (Story...) - die der Baseplate-Vorlage (Bloom, SunRays, DepthOfField) blenden zu sehr
	for _, e in ipairs(Lighting:GetChildren()) do
		if e:IsA("PostEffect") and not e.Name:match("^Story") then e.Enabled = false end
	end
	local bloom = Lighting:FindFirstChild("StoryBloom")
	if bloom then bloom.Intensity = 0.25 bloom.Size = 20 bloom.Threshold = 2.4 end
	return gui
end

function Kit.play(json, startAt, freeze)
	-- freeze = true: Standbild bei startAt (zum Pruefen einzelner Einstellungen), laeuft bis zum naechsten play()
	if Kit.conn then Kit.conn:Disconnect() Kit.conn = nil end
	-- schnell hintereinander gestartete Laeufe (Pruefung) duerfen nicht weiterlaufen: jeder Lauf hat eine Nummer
	Kit.gen = (Kit.gen or 0) + 1
	local gen = Kit.gen
	local data = HttpService:JSONDecode(json)
	Kit.clean = data.clean == true        -- saubere Bewegungen (seit glued-chair); aeltere Stories bleiben, wie sie sind
	-- Posen und Marken duerfen auch in der Zeitleiste stehen (zum Feilen ohne Neustart): poses = {name = {Gelenk = {x, y, z}}},
	-- marks = {Name = {x, y, z, drehung, neigung, rolle}} in Weltkoordinaten
	for name, p in pairs(data.poses or {}) do
		local q = {}
		for j, v in pairs(p) do q[j] = type(v) == "table" and V(v[1], v[2], v[3]) or v end
		POSES[name] = q
	end
	for name, v in pairs(data.marks or {}) do
		local folder = workspace.StorySet_Kitchen.Marks
		local m = folder:FindFirstChild(name) or Instance.new("Part")
		m.Name, m.Size, m.Transparency, m.Anchored, m.CanCollide, m.CanQuery = name, Vector3.new(0.4, 0.4, 0.4), 1, true, false, false
		m.CFrame = CFrame.new(v[1], v[2], v[3]) * CFrame.Angles(0, rad(v[4] or 0), 0) * CFrame.Angles(rad(v[5] or 0), 0, 0) * CFrame.Angles(0, 0, rad(v[6] or 0))
		m.Parent = folder
	end
	local gui = Kit.prepare()
	State = {actors = {}, holds = {}, hats = {}, doors = {}, doorAngle = {}, moves = {}, follow = {}, shot = nil, dim = gui.Dim,
		fades = {}, fadeVal = {}, blink = {}, dof = Kit.dof}
	-- Figuren aus den Vorlagen
	local tmpl = RS:WaitForChild("StoryActors")
	for _, a in ipairs(data.actors or {}) do
		local old = workspace:FindFirstChild(a.name)
		if old and old:GetAttribute("Actor") then old:Destroy() end
		local A = newActor(tmpl[a.template or a.name], a.name)
		State.actors[a.name] = A
		if a.place then A:place(a.place) end
		A.expr = a.face or "calm"
	end
	-- Mundbewegung: Woerter je Figur
	for name, A in pairs(State.actors) do
		local list = {}
		for _, w in ipairs(data.talk and data.talk[name] or {}) do table.insert(list, w) end
		A.speaking = list
	end
	-- Requisiten in Ausgangslage (versteckte bleiben versteckt)
	local set = workspace:FindFirstChild("StorySet_Kitchen")
	State.follow = {}
	for _, p in ipairs(set.Props:GetChildren()) do
		-- Ausgangslage merken bzw. wiederherstellen (bewegte Requisiten zurueck an ihren Platz)
		if p:GetAttribute("Home") == nil then
			p:SetAttribute("Home", propCF(p))
		else
			setPropCF(p, p:GetAttribute("Home"))
		end
		if p:GetAttribute("Hidden") then setVisible(p, false) else setVisible(p, true) end
		if p:GetAttribute("Faded") then
			fadeProp(p, 1)
			State.fadeVal[p.Name] = 1
		elseif not p:GetAttribute("Hidden") then
			fadeProp(p, 0)
			State.fadeVal[p.Name] = 0
		end
		for _, e in ipairs(p:GetDescendants()) do
			if e:IsA("ParticleEmitter") then e.Enabled = false end
		end
		for _, sub in ipairs(p:GetDescendants()) do
			if sub:GetAttribute("Hidden") then setVisible(sub, false) end
		end
		local base = p:GetAttribute("Follow") and set.Props:FindFirstChild(p:GetAttribute("Follow"))
		if base and p:IsA("BasePart") then
			State.follow[p] = {base = base, rel = base.CFrame:ToObjectSpace(p.CFrame)}
		end
	end
	for _, name in ipairs({"FreezerDoor", "FridgeDoor", "FrontDoor"}) do
		local d = findProp(name)
		if d then doorAngle(d, 0) end
	end
	applyLight("day")
	local cues = data.cues or {}
	for k, c in ipairs(cues) do c._i = k end
	table.sort(cues, function(a, b) if a.t ~= b.t then return a.t < b.t end return a._i < b._i end)
	-- alles bis startAt sofort ausfuehren (fuer Aufnahmen in Stuecken)
	startAt = startAt or 0
	local i = 1
	while i <= #cues and cues[i].t <= startAt do
		runCue(cues[i], cues[i].t)
		i = i + 1
	end
	update(startAt, 0)
	-- Blitz zum Ausrichten, dann los
	gui.Flash.Visible = true
	task.wait(0.25)
	if gen ~= Kit.gen then return end
	gui.Flash.Visible = false
	local t0 = os.clock() - startAt
	local dur = data.dur or 60
	local done = false
	Kit.playing = true
	local conn
	conn = RunService.RenderStepped:Connect(function(dt)
		if gen ~= Kit.gen then conn:Disconnect() return end
		local t = freeze and startAt or (os.clock() - t0)
		local ok, err = pcall(function()
			while i <= #cues and cues[i].t <= t do
				runCue(cues[i], t)
				i = i + 1
			end
			update(t, freeze and 0.03 or dt)
		end)
		-- Zustand fuer die Fehlersuche von aussen (execute_luau sieht die Modul-Variablen nicht)
		workspace:SetAttribute("StoryT", t)
		if not ok and workspace:GetAttribute("StoryErr") ~= tostring(err) then
			workspace:SetAttribute("StoryErr", tostring(err))
			warn("StoryKit: " .. tostring(err))
		end
		if not freeze and t >= dur + 0.6 and not done then
			done = true
			Kit.playing = false
			conn:Disconnect()
		end
	end)
	Kit.conn = conn
	return true
end

return Kit
