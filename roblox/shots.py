# Einstellungs-Kontrolle: jede Kamera-Einstellung der Zeitleiste als Standbild, alle auf einem Bogen (9:16-Ausschnitt).
#   shots.py luau  <timeline.json>                    -> Luau fuer den Client (stdout): Blitz, dann je STEP s ein Standbild
#   shots.py sheet <timeline.json> <video> <out_stem> -> <out_stem>_1.jpg ... mit Nummer, Zeit und Zeile je Bild
# So sieht man in EINER Aufnahme alle Einstellungen, statt die Geschichte fuenfmal in Echtzeit aufzunehmen.
import json, subprocess, sys

STEP = 0.5


def times(tl):
    cams = [c["t"] for c in tl["cues"] if "cam" in c]
    out = []
    for i, t in enumerate(cams):
        nxt = cams[i + 1] if i + 1 < len(cams) else tl["dur"]
        out.append(round(t + min(0.7, 0.7 * (nxt - t)), 3))
    return cams, out


def luau(tl, a, b):
    _c, ts = times(tl)
    ts = ts[a:b]
    return """task.wait(1.0)
local RS = game:GetService("ReplicatedStorage")
local times = {%s}
local gui = Instance.new("ScreenGui"); gui.IgnoreGuiInset = true; gui.DisplayOrder = 1000
gui.Parent = game.Players.LocalPlayer.PlayerGui
local f = Instance.new("Frame"); f.Size = UDim2.fromScale(1, 1); f.BackgroundColor3 = Color3.new(1, 1, 1); f.BorderSizePixel = 0; f.Parent = gui
RS.StoryCommand.Value = "still:" .. times[1] .. ":100"
task.wait(0.5)
-- der Blitz der Kit (zum Ausrichten echter Aufnahmen) stoert hier: fuer die Kontrolle unsichtbar, danach wieder an.
-- Erst NACH dem ersten Standbild suchen: nach einem Neustart legt die Kit die Leinwand erst dabei an.
local flashes = {}
for _, d in ipairs(game.Players.LocalPlayer.PlayerGui:GetDescendants()) do
	if d.Name == "Flash" and d:IsA("GuiObject") then d.BackgroundTransparency = 1; table.insert(flashes, d) end
end
gui:Destroy()
local t0 = os.clock()
for i, t in ipairs(times) do
	RS.StoryCommand.Value = "still:" .. t .. ":" .. (100 + i)
	while os.clock() < t0 + i * %s do task.wait() end
end
for _, d in ipairs(flashes) do d.BackgroundTransparency = 0 end
return #times .. " Standbilder, " .. #flashes .. " Blitz"
""" % (", ".join(str(t) for t in ts), STEP)


def flash_end(f):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-t", "45", "-i", f, "-vf", "scale=64:36,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    last, inrun = None, False
    for i in range(len(raw) // 2304):
        fr = raw[i * 2304:(i + 1) * 2304]
        if sum(fr) / 2304 > 245 and min(fr) > 200:
            inrun, last = True, i
        elif inrun:
            break
    return (last + 1) / 30.0 if last is not None else 0.0


def sheet(tl, video, stem, a, b, tw=200, th=356, cols=9, rows=4):
    from PIL import Image, ImageDraw
    cams, ts = times(tl)
    cams, ts = cams[a:b], ts[a:b]
    sync = flash_end(video)
    lines = sorted((x["t"], i) for i, x in enumerate(tl.get("talk", [])) if isinstance(x, dict) and "t" in x)
    frames = [round((sync + i * STEP + 0.8 * STEP) * 30) for i in range(len(ts))]
    sel = "+".join("eq(n\\,%d)" % n for n in frames)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", video, "-vf",
                    "select='%s',crop=ih*9/16:ih,scale=%d:%d" % (sel, tw, th), "-vsync", "0", "-q:v", "3", stem + "_f%03d.jpg"], check=True)
    per = cols * rows
    out = []
    for page in range((len(ts) + per - 1) // per):
        img = Image.new("RGB", (cols * tw, rows * th), (20, 20, 20))
        d = ImageDraw.Draw(img)
        for k in range(per):
            i = page * per + k
            if i >= len(ts):
                break
            try:
                fr = Image.open(stem + "_f%03d.jpg" % (i + 1))
            except FileNotFoundError:
                continue
            x, y = (k % cols) * tw, (k // cols) * th
            img.paste(fr, (x, y))
            d.rectangle([x, y, x + 96, y + 16], fill=(0, 0, 0))
            d.text((x + 3, y + 2), "%d  %.1fs" % (a + i, cams[i]), fill=(255, 255, 0))
        name = "%s_%d.jpg" % (stem, page + 1)
        img.save(name, quality=85)
        out.append(name)
    print("sync %.2f s, %d Einstellungen ->" % (sync, len(ts)), " ".join(out))


if __name__ == "__main__":
    tl = json.load(open(sys.argv[2]))
    if sys.argv[1] == "luau":
        print(luau(tl, int(sys.argv[3]), int(sys.argv[4])))
    else:
        sheet(tl, sys.argv[3], sys.argv[4], int(sys.argv[5]), int(sys.argv[6]))
