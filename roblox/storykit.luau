-- StoryKit: Figuren, Gesichter, Posen und der "Regisseur" fuer Roblox-Stories.
-- Liegt als ModuleScript in ReplicatedStorage.StoryKit. Im Edit-Modus baut buildActors() die Figuren-Vorlagen,
-- im Spieltest (Client) spielt play(json) eine ganze Story ab: Kamera schneidet, Figuren laufen und posieren,
-- Gesichter wechseln, Muender bewegen sich zu den Woertern. Ein weisser Blitz markiert den Start (fuer den Schnitt).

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
		local eye = frame(root, "Eye" .. side, UDim2.fromScale(cx, 0.45), UDim2.fromScale(0.15, 0.22), rgb(0, 0, 0))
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
		local brow = frame(root, "Brow" .. side, UDim2.fromScale(cx, 0.27), UDim2.fromScale(0.17, 0.045), rgb(30, 22, 18), nil, 6)
		corner(brow, UDim.new(0.5, 0))
		local blush = frame(root, "Blush" .. side, UDim2.fromScale(side == "L" and 0.22 or 0.78, 0.63), UDim2.fromScale(0.14, 0.08), rgb(255, 120, 140), nil, 2)
		corner(blush)
		blush.BackgroundTransparency = 0.45
		blush.Visible = false
	end
	-- Muender (alle um (0.5, 0.7))
	local m = frame(root, "Mouth", UDim2.fromScale(0.5, 0.7), UDim2.fromScale(0.34, 0.2), rgb(0, 0, 0))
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
	local sweat = frame(root, "Sweat", UDim2.fromScale(0.86, 0.22), UDim2.fromScale(0.09, 0.13), rgb(140, 205, 255), nil, 7)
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
		brow.Position = UDim2.fromScale(side == "L" and 0.34 or 0.66, e.brows[3] - (kind == "wide" and 0.03 or 0))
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

function Kit.buildActor(name)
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
	model:SetAttribute("Actor", name)
	return model
end

function Kit.buildActors()
	local folder = RS:FindFirstChild("StoryActors")
	if folder then folder:Destroy() end
	folder = Instance.new("Folder")
	folder.Name = "StoryActors"
	for name in pairs(CAST) do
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

local POSES = {
	idle = {},
	stand = {},
	arms_crossed = {RightShoulder = V(25, 65, -6), RightElbow = V(105), LeftShoulder = V(25, -65, 6), LeftElbow = V(105)},
	hand_out = {RightShoulder = V(58, 0, 6), RightElbow = V(22), RightWrist = V(0, -80, 0)},
	reach = {RightShoulder = V(98, 0, 2), RightElbow = V(8)},
	push = {RightShoulder = V(82, 0, 0), RightElbow = V(6), Waist = V(-8)},
	block = {RightShoulder = V(0, 0, 82), LeftShoulder = V(0, 0, -82), RightElbow = V(12), LeftElbow = V(12)},
	hold_chest = {RightShoulder = V(42, 22, -4), RightElbow = V(62), LeftShoulder = V(42, -22, 4), LeftElbow = V(62)},
	hold_right = {RightShoulder = V(38, 12, 0), RightElbow = V(72)},
	point = {RightShoulder = V(88, 0, 0), RightElbow = V(0)},
	point_down = {RightShoulder = V(55, 0, 4), RightElbow = V(0)},
	carry_low = {RightShoulder = V(6, 0, 8), LeftShoulder = V(6, 0, -8), RightElbow = V(14), LeftElbow = V(14)},
	carry_box = {RightShoulder = V(52, 24, 0), RightElbow = V(48), LeftShoulder = V(52, -24, 0), LeftElbow = V(48), Waist = V(4)},
	read = {RightShoulder = V(70, 26, 0), RightElbow = V(88), LeftShoulder = V(70, -26, 0), LeftElbow = V(88), Neck = V(-10)},
	shrug = {RightShoulder = V(12, 0, 24), RightElbow = V(92), RightWrist = V(0, -60, 0), LeftShoulder = V(12, 0, -24), LeftElbow = V(92), LeftWrist = V(0, 60, 0), Neck = V(0, 0, 8)},
	facepalm = {RightShoulder = V(122, 32, 0), RightElbow = V(124), Neck = V(-16)},
	laugh = {Waist = V(12), Neck = V(14), RightShoulder = V(28, 22, -10), RightElbow = V(62), LeftShoulder = V(28, -22, 10), LeftElbow = V(62)},
	scared = {RightShoulder = V(102, 30, -8), RightElbow = V(112), LeftShoulder = V(102, -30, 8), LeftElbow = V(112), Waist = V(8)},
	shocked = {RightShoulder = V(18, 0, 22), LeftShoulder = V(18, 0, -22), RightElbow = V(30), LeftElbow = V(30), Waist = V(6), Neck = V(6)},
	whisper = {RightShoulder = V(100, 42, 0), RightElbow = V(132), Neck = V(-6)},
	grab_door = {RightShoulder = V(72, -10, 0), RightElbow = V(28), Waist = V(8)},
	kick = {RightHip = V(-38), RightKnee = V(-42), Waist = V(-4), RightShoulder = V(20), LeftShoulder = V(-15)},
	tiptoe = {RightShoulder = V(30, 0, 18), LeftShoulder = V(30, 0, -18), RightElbow = V(40), LeftElbow = V(40)},
	sit = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1},
	sit_write = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(40), RightElbow = V(52), LeftShoulder = V(34), LeftElbow = V(58), Neck = V(-14)},
	sit_think = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		RightShoulder = V(112, 22, 0), RightElbow = V(128), Neck = V(0, 0, 10)},
	sit_sad = {RightHip = V(90), LeftHip = V(90), RightKnee = V(-90), LeftKnee = V(-90), _sit = 1,
		Waist = V(-12), Neck = V(-18), RightShoulder = V(30), LeftShoulder = V(30), RightElbow = V(40), LeftElbow = V(40)},
	sad = {Neck = V(-18), Waist = V(-6), RightShoulder = V(4, 0, 4), LeftShoulder = V(4, 0, -4)},
	hands_hips = {RightShoulder = V(8, 0, 34), RightElbow = V(96), LeftShoulder = V(8, 0, -34), LeftElbow = V(96)},
	wave = {RightShoulder = V(10, 0, 150), RightElbow = V(30)},
	chef = {RightShoulder = V(10, 0, 34), RightElbow = V(96), LeftShoulder = V(8, 0, -34), LeftElbow = V(96), Waist = V(6), Neck = V(8)},
	type = {RightShoulder = V(40), RightElbow = V(50), LeftShoulder = V(40), LeftElbow = V(50), Neck = V(-10)},
}
Kit.POSES = POSES

------------------------------------------------------------------------------------------------ Regisseur
local State = {}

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
	if obj:IsA("BasePart") then table.insert(parts, obj) end
	for _, d in ipairs(obj:GetDescendants()) do
		if d:IsA("BasePart") then table.insert(parts, d) end
		if d:IsA("SurfaceGui") then d.Enabled = on end
	end
	for _, p in ipairs(parts) do
		if p.Name ~= "Hinge" then p.Transparency = on and 0 or 1 end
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
	self.hum = m:FindFirstChildOfClass("Humanoid")
	self.motors = {}
	for joint, partName in pairs(JOINTS) do
		local p = m:FindFirstChild(partName)
		local mo = p and p:FindFirstChild(joint)
		if mo and mo:IsA("Motor6D") then self.motors[joint] = mo end
	end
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
	self.hipY = self.root.Size.Y * 0.5 + (self.hum.HipHeight or 2)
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

function Actor:walkTo(markName, t, dur)
	local mk = findMark(markName)
	if not mk then return end
	local goal = CFrame.new(mk.Position + Vector3.new(0, self.hipY, 0)) * (mk.CFrame - mk.CFrame.Position)
	self.move = {from = self.cf, to = goal, t0 = t, dur = math.max(0.2, dur or 1.0)}
end

function Actor:setPose(name, t, dur)
	local target = POSES[name] or POSES.idle
	self.poseFrom = self:currentPose(t)
	self.pose = target
	self.poseName = name
	self.poseT0 = t
	self.poseDur = dur or 0.22
end

function Actor:currentPose(t)
	local a = smooth((t - self.poseT0) / math.max(0.01, self.poseDur))
	local out = {}
	for joint in pairs(JOINTS) do
		local from = self.poseFrom[joint] or V()
		local to = self.pose[joint] or V()
		out[joint] = from:Lerp(to, a)
	end
	out._sit = (self.poseFrom._sit or 0) + ((self.pose._sit or 0) - (self.poseFrom._sit or 0)) * a
	return out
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
			walking = true
			local e = smooth(a)
			local pos = mv.from.Position:Lerp(mv.to.Position, e)
			local dir = (mv.to.Position - mv.from.Position) * Vector3.new(1, 0, 1)
			local rot = mv.to - mv.to.Position
			if dir.Magnitude > 0.5 and a < 0.85 then
				rot = CFrame.lookAt(Vector3.new(), dir.Unit) - Vector3.new()
			end
			cf = CFrame.new(pos) * rot
		else
			cf = mv.from
		end
	end
	local pose = self:currentPose(t)
	local s = self.scale
	local sitDrop = (pose._sit or 0) * 1.0 * s
	local bob = 0
	if walking then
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
	-- Atmen und leichtes Schwanken
	local br = math.sin(t * 2.1 + self.seed)
	pose.Waist = pose.Waist + V(1.2 * br)
	pose.Neck = pose.Neck + V(0.8 * math.sin(t * 1.3 + self.seed), self.lookYaw, 0)
	self.root.CFrame = cf + Vector3.new(0, bob - sitDrop, 0)
	for joint, mo in pairs(self.motors) do
		local v = pose[joint]
		if v then mo.Transform = angles(v) end
	end
	-- Gesicht: Blinzeln und Mund
	local blinkPhase = (t + self.seed * 1.7) % 3.6
	local blink = blinkPhase < 0.12
	local talk = nil
	if self.speaking then
		talk = false
		for _, w in ipairs(self.speaking) do
			if t >= w[1] and t <= w[2] then
				talk = (math.floor((t - w[1]) / 0.1) % 2 == 0)
				break
			end
		end
	end
	Kit.setFace(self.face, self.expr, talk, blink)
	-- Blass werden
	if self.pale > 0 then
		self.head.Color = self.skin:Lerp(rgb(245, 245, 240), self.pale)
	end
end

-- Kamera relativ zu Figuren / Requisiten / Marken
local function headPos(a) return a.head.Position end

local function camFor(spec)
	local kind = spec.kind
	local A = spec.actor and State.actors[spec.actor]
	if kind == "mark" then
		local mk = findMark(spec.name)
		if not mk then return nil end
		local look = mk:GetAttribute("LookAt")
		local cf = look and CFrame.lookAt(mk.Position, look) or mk.CFrame
		return cf, spec.fov or mk:GetAttribute("Fov") or 55
	elseif kind == "pos" then
		local p = Vector3.new(spec.pos[1], spec.pos[2], spec.pos[3])
		local l = Vector3.new(spec.look[1], spec.look[2], spec.look[3])
		return CFrame.lookAt(p, l), spec.fov or 50
	elseif A then
		local s = A.scale
		local H = headPos(A)
		local fwd = (A.root.CFrame.LookVector * Vector3.new(1, 0, 1)).Unit
		local yaw = rad(spec.side or 0)
		local dir = (CFrame.Angles(0, yaw, 0) * fwd)
		local fov = spec.fov or 50
		if kind == "close" then
			local d = (spec.dist or 2.7) * s
			local p = H + dir * d + Vector3.new(0, (spec.up or -0.05) * s, 0)
			return CFrame.lookAt(p, H - Vector3.new(0, 0.42 * s, 0)), fov
		elseif kind == "ecu" then
			local d = (spec.dist or 1.5) * s
			local p = H + dir * d
			return CFrame.lookAt(p, H - Vector3.new(0, 0.12 * s, 0)), spec.fov or 40
		elseif kind == "medium" then
			local d = (spec.dist or 4.6) * s
			local p = H + dir * d + Vector3.new(0, -0.3 * s, 0)
			return CFrame.lookAt(p, H - Vector3.new(0, 1.25 * s, 0)), fov
		elseif kind == "full" then
			local d = (spec.dist or 7.5) * s
			local p = H + dir * d + Vector3.new(0, -0.8 * s, 0)
			return CFrame.lookAt(p, H - Vector3.new(0, 2.1 * s, 0)), fov
		elseif kind == "low" then
			local d = (spec.dist or 3.2) * s
			local p = H + dir * d - Vector3.new(0, 2.2 * s, 0)
			return CFrame.lookAt(p, H - Vector3.new(0, 0.2 * s, 0)), spec.fov or 55
		elseif kind == "high" then
			local d = (spec.dist or 3.2) * s
			local p = H + dir * d + Vector3.new(0, 2.0 * s, 0)
			return CFrame.lookAt(p, H - Vector3.new(0, 0.9 * s, 0)), spec.fov or 52
		elseif kind == "ots" then
			local B = State.actors[spec.to]
			if not B then return nil end
			local HB = headPos(B)
			local toB = ((HB - H) * Vector3.new(1, 0, 1))
			if toB.Magnitude < 0.1 then toB = fwd end
			toB = toB.Unit
			local right = toB:Cross(Vector3.new(0, 1, 0)).Unit
			local p = H - toB * (1.7 * s) + right * ((spec.shoulder or 0.55) * s) + Vector3.new(0, 0.15 * s, 0)
			return CFrame.lookAt(p, HB - Vector3.new(0, 0.35 * B.scale, 0)), spec.fov or 45
		elseif kind == "povprop" then
			local pr = findProp(spec.prop)
			if not pr then return nil end
			local target = pr:IsA("Model") and pr:GetPivot().Position or pr.Position
			local eye = H + fwd * 0.32 * s + Vector3.new(0, 0.08 * s, 0)
			return CFrame.lookAt(eye, target), spec.fov or 45
		elseif kind == "pov" then
			local B = State.actors[spec.to]
			local target = B and (headPos(B) - Vector3.new(0, 0.4 * B.scale, 0)) or (H + fwd * 5)
			return CFrame.lookAt(H + fwd * 0.3 * s, target), spec.fov or 55
		end
	elseif kind == "insert" then
		local p = findProp(spec.prop)
		if not p then return nil end
		local pos = p:IsA("Model") and p:GetPivot().Position or p.Position
		local dir = spec.dir and Vector3.new(spec.dir[1], spec.dir[2], spec.dir[3]).Unit or Vector3.new(0, 0.35, -1).Unit
		local d = spec.dist or 1.8
		return CFrame.lookAt(pos + dir * d, pos), spec.fov or 40
	end
	return nil
end

local function applyLight(kind)
	local set = workspace:FindFirstChild("StorySet_Kitchen")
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
		if c.walk then A:walkTo(c.walk, t, c.dur) end
		if c.pose then A:setPose(c.pose, t, c.blend) end
		if c.face then A.expr = c.face end
		if c.look ~= nil then A.lookYaw = c.look end
		if c.pale then A.pale = c.pale end
		if c.wiggle then A.wiggle = {joint = c.wiggle.joint, amp = c.wiggle.amp, hz = c.wiggle.hz, t0 = t, dur = c.wiggle.dur or 1} end
		if c.hold ~= nil then
			local hand = c.hand or "RightHand"
			if c.hold == false or c.hold == "" then
				State.holds[c.actor .. ":" .. hand] = nil
			else
				State.holds[c.actor .. ":" .. hand] = {who = c.actor, prop = c.hold, hand = hand, off = c.off, up = c.up}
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
			if c.show ~= nil then setVisible(p, c.show) end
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
				if goal then State.moves[c.prop] = {from = propCF(p), to = goal, t0 = t, dur = c.dur or 0.4} end
			end
		end
	end
	if c.cam then
		local cf, fov = camFor(c.cam)
		if cf then
			State.shot = {cf = cf, fov = fov, t0 = t, push = c.cam.push or 0.12, shake = c.cam.shake or 0, spec = c.cam, track = c.cam.track}
		end
	end
	if c.light then applyLight(c.light) end
	if c.dim ~= nil then
		State.dim.BackgroundTransparency = 1 - c.dim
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
	-- bewegte Requisiten
	for name, mv in pairs(State.moves) do
		local a = smooth((t - mv.t0) / mv.dur)
		local p = findProp(name)
		if p then setPropCF(p, mv.from:Lerp(mv.to, a)) end
		if a >= 1 then State.moves[name] = nil end
	end
	-- gehaltene Requisiten
	for _, h in pairs(State.holds) do
		local A = State.actors[h.who]
		local p = findProp(h.prop)
		local hand = A and A.model:FindFirstChild(h.hand)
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
	if sh then
		local cf = sh.cf
		if sh.track then
			local tcf, tfov = camFor(sh.spec)
			if tcf then cf = tcf end
		end
		local age = t - sh.t0
		cf = cf * CFrame.new(0, 0, -sh.push * math.min(age, 3))
		if sh.shake > 0 then
			cf = cf * CFrame.Angles(rad(sh.shake * math.sin(t * 31)), rad(sh.shake * math.sin(t * 23 + 1)), 0)
		end
		local cam = workspace.CurrentCamera
		cam.CFrame = cf
		cam.FieldOfView = sh.fov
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
		d.Parent = gui
	end
	return gui
end

function Kit.play(json, startAt)
	local data = HttpService:JSONDecode(json)
	local gui = Kit.prepare()
	State = {actors = {}, holds = {}, hats = {}, doors = {}, doorAngle = {}, moves = {}, follow = {}, shot = nil, dim = gui.Dim}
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
		if p:GetAttribute("Hidden") then setVisible(p, false) end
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
	table.sort(cues, function(a, b) return a.t < b.t end)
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
	gui.Flash.Visible = false
	local t0 = os.clock() - startAt
	local dur = data.dur or 60
	local done = false
	Kit.playing = true
	local conn
	conn = RunService.RenderStepped:Connect(function(dt)
		local t = os.clock() - t0
		while i <= #cues and cues[i].t <= t do
			runCue(cues[i], t)
			i = i + 1
		end
		update(t, dt)
		if t >= dur + 0.6 and not done then
			done = true
			Kit.playing = false
			conn:Disconnect()
		end
	end)
	return true
end

return Kit
