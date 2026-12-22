"""Look-Probe: Omas Armdruecken gegen Onkel Rick, Grillfest im Garten zur blauen Stunde (Bild aus der Story grandma-truck)."""
import sys, math, random, time
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from studio import *
import studio

ARG = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
W, H = int(ARG.get("w", 270)), int(ARG.get("h", 480))
SPP = int(ARG.get("spp", 24))
OUT = ARG.get("out", "/tmp/look/a.png")
sc = reset()
R = random.Random(7)

# ================================================================ Umgebung
env = coll("Garten")
GR = "#4f7a35"

# --- Boden
m, t, b = material("Boden")
n1 = t.noise(.35, 5, .6, t.coord()); n2 = t.noise(5, 6, .65, t.coord())
t.put(b.inputs["Base Color"], t.mix(t.math("MULTIPLY", n2, .7), t.ramp(n1, (.35, srgb("#2f4a1f")), (.65, srgb("#4a6a2a"))), srgb("#3a2f1c")))
b.inputs["Roughness"].default_value = .95
t.put(b.inputs["Normal"], t.bump(n2, .5, .15))
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=60, y_segments=60, size=45); ground = mesh_obj("Boden", bm, [m], True, env); ground.location = (0, 25, 0)

# --- Gras: Bueschel als Instanzen (Geometry Nodes), Halme mit Kruemmung
def blade_mat():
    m, t, b = material("Halm")
    rnd = t.n("ShaderNodeObjectInfo").outputs["Random"]
    o = t.n("ShaderNodeSeparateXYZ", inp={0: t.coord("UV")})
    base = t.ramp(t.math("FRACT", t.math("MULTIPLY", rnd, 7.3)), (0, srgb("#4c7a2c")), (.45, srgb("#69973a")), (.8, srgb("#8aae4a")), (1, srgb("#b3b364")))
    t.put(b.inputs["Base Color"], t.mix(o.outputs[1], srgb("#28441a"), base))
    b.inputs["Roughness"].default_value = .5
    b.inputs["Transmission Weight"].default_value = 0
    b.inputs["Subsurface Weight"].default_value = .25; b.inputs["Subsurface Radius"].default_value = (.05, .09, .02)
    return m


bmat = blade_mat()
tufts = coll("Bueschel", hide=True)
for k in range(5):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UV")
    for _ in range(26):
        a, d = R.uniform(0, 6.28), R.uniform(0, .16); x0, y0 = math.cos(a) * d, math.sin(a) * d
        h, w, lean, yaw = R.uniform(.16, .42), R.uniform(.012, .022), R.uniform(.02, .2), R.uniform(0, 6.28)
        dx, dy = math.cos(yaw), math.sin(yaw); prev = None
        for i in range(5):
            q = i / 4; z = h * q * (1 - .12 * q); s = lean * q * q; ww = w * (1 - q ** 1.6) + .0008
            cx, cy = x0 + dx * s, y0 + dy * s
            row = (bm.verts.new((cx - dy * ww, cy + dx * ww, z)), bm.verts.new((cx + dy * ww, cy - dx * ww, z)))
            if prev:
                f = bm.faces.new((prev[0], prev[1], row[1], row[0]))
                for l, v in zip(f.loops, (i - 1, i - 1, i, i)):
                    l[uv].uv = (.5, v / 4)
            prev = row
    mesh_obj("Bueschel%d" % k, bm, [bmat], True, tufts)


def scatter(name, surface_size, center, density, collection, smin, smax, seed=1, hole=None, tilt=.15):
    """Instanzen auf eine Flaeche streuen"""
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=.5)
    bmesh.ops.scale(bm, vec=(surface_size[0], surface_size[1], 1), verts=bm.verts)
    ob = mesh_obj(name, bm, [], False, env); ob.location = center
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = NT(g); gi, go = N.n("NodeGroupInput"), N.n("NodeGroupOutput")
    dp = N.n("GeometryNodeDistributePointsOnFaces", distribute_method="RANDOM", inp={"Mesh": gi.outputs[0], "Density": density, "Seed": seed})
    ci = N.n("GeometryNodeCollectionInfo", inp={"Collection": collection, "Separate Children": True, "Reset Children": True})
    rot = N.n("FunctionNodeRandomValue", data_type="FLOAT_VECTOR", inp={0: (-tilt, -tilt, 0), 1: (tilt, tilt, 6.283)})
    scl = N.n("FunctionNodeRandomValue", data_type="FLOAT", inp={0: smin, 1: smax})
    ip = N.n("GeometryNodeInstanceOnPoints", inp={"Points": dp.outputs[0], "Instance": ci.outputs[0], "Pick Instance": True})
    g.links.new(rot.outputs[0], ip.inputs["Rotation"]); g.links.new(scl.outputs[0], ip.inputs["Scale"])
    g.links.new(ip.outputs[0], go.inputs[0])
    md = ob.modifiers.new("Streu", "NODES"); md.node_group = g
    return ob


scatter("Rasen_vorn", (16, 12), (0, 0, 0), 52, tufts, .8, 1.35, 3)
scatter("Rasen_hinten", (40, 26), (0, 18.5, 0), 15, tufts, 1.2, 2.0, 4)

# --- kleine Blumen im Gras
fl = coll("Blumen", hide=True)
for k, (c, n) in enumerate((("#ffffff", 9), ("#f6d34a", 8), ("#e9a3d0", 6))):
    bm = bmesh.new()
    pm, st = plain("Blume%d" % k, c, .5), plain("Stiel", "#4f7d35", .6)
    for i in range(n):
        a = 2 * math.pi * i / n; ca, sa = math.cos(a), math.sin(a)
        v = [bm.verts.new((ca * r_ - sa * w_, sa * r_ + ca * w_, .34 + z_)) for r_, w_, z_ in ((.012, .008, 0), (.06, .02, .015), (.085, .008, .006), (.085, -.008, .006), (.06, -.02, .015), (.012, -.008, 0))]
        bm.faces.new(v)
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=.02, matrix=Matrix.Translation((0, 0, .345)))
    bmesh.ops.create_cone(bm, segments=6, radius1=.006, radius2=.005, depth=.34, matrix=Matrix.Translation((0, 0, .17)))
    ob = mesh_obj("Blume%d" % k, bm, [pm, plain("Mitte", "#f0b429", .6), st], True, fl)
    for p in ob.data.polygons:
        z = p.center.z; p.material_index = 2 if z < .32 else (1 if (p.center.x ** 2 + p.center.y ** 2) < .02 ** 2 else 0)
scatter("Blumenwiese", (15, 11), (0, 1, 0), .9, fl, .9, 1.4, 9)

# --- Haus: Holzverschalung aus einzelnen Brettern, Fenster mit warmem Licht, Dach
haus = coll("Haus")
siding = painted("Verschalung", "#a9bfc4", .6); trim = painted("Leisten", "#f3efe6", .45); shut = painted("Laeden", "#2f4858", .5)
hx, hy, hw, hh_ = -3.2, 15.5, 15.0, 8.6
nb = 22
for i in range(nb):
    h_ = hh_ / nb
    rbox("Brett%d" % i, (hw, .16, h_ + .07), (hx, hy + .05, .5 + h_ * (i + .5)), .02, 2, siding, (rad(-5), 0, 0), haus)
rbox("Sockel", (hw + .1, .5, .7), (hx, hy + .1, .3), .04, 2, plain("Stein", "#8b8680", .85, bump=.5, var=.2), c=haus)
for sx in (-1, 1):
    rbox("Eck", (.34, .3, hh_ + .1), (hx + sx * hw / 2, hy, .5 + hh_ / 2), .03, 2, trim, c=haus)
glow, tg, bg = material("Fensterlicht")
gxyz = tg.n("ShaderNodeSeparateXYZ", inp={0: tg.coord()})
gc = tg.ramp(tg.math("MULTIPLY_ADD", gxyz.outputs[2], .5, .5), (.05, srgb("#d9701f")), (.7, srgb("#ffb95c")))
tg.put(bg.inputs["Emission Color"], gc); bg.inputs["Emission Strength"].default_value = 2.6; bg.inputs["Base Color"].default_value = (0, 0, 0, 1)
curt = plain("Vorhang", "#f7e3c0", .8, emit="#ffa851", power=1.1)


def window(x, z, w=1.9, h=2.7):
    y = hy - .08
    rbox("Glas", (w, .04, h), (x, y - .02, z), 0, 1, glow, c=haus)
    for s in (-1, 1):
        rbox("Rahmen", (.2, .22, h + .4), (x + s * (w / 2 + .08), y - .08, z), .03, 2, trim, c=haus)
        rbox("Laden", (.85, .12, h + .3), (x + s * (w / 2 + .66), y - .06, z), .03, 2, shut, c=haus)
        for q in range(9):
            rbox("Lamelle", (.6, .05, .16), (x + s * (w / 2 + .66), y - .13, z - h / 2 + .25 + q * (h - .4) / 8), .01, 1, shut, (rad(-28), 0, 0), haus)
        bm = bmesh.new()                                         # Vorhang mit Falten
        vs = [[bm.verts.new((x + s * (w / 2 - q * w * .30 / 14 * (1 - .35 * (1 - zz))), y - .05 + .03 * math.sin(q * 2.2), z - h / 2 + h * zz)) for q in range(15)] for zz in (0, .3, .6, 1)]
        for a_, b_ in zip(vs, vs[1:]):
            for q in range(14):
                bm.faces.new((a_[q], a_[q + 1], b_[q + 1], b_[q]))
        mesh_obj("Vorhang", bm, [curt], True, haus)
    rbox("Sims", (w + .7, .34, .16), (x, y - .12, z - h / 2 - .1), .03, 2, trim, c=haus); rbox("Sturz", (w + .7, .3, .24), (x, y - .1, z + h / 2 + .14), .03, 2, trim, c=haus)
    rbox("Sprosse", (.07, .1, h), (x, y - .07, z), .01, 1, trim, c=haus); rbox("Sprosse", (w, .1, .07), (x, y - .07, z + .2), .01, 1, trim, c=haus)


for x in (-7.6, -3.0, 1.6):
    window(x, 3.6)
for x in (-5.4, -.6):
    window(x, 7.6, 1.6, 1.9)
roof, tr, br = material("Dach")
rn = tr.n("ShaderNodeTexBrick", inp={"Vector": tr.coord(), "Color1": srgb("#8a6a62"), "Color2": srgb("#6d5450"), "Mortar": srgb("#3a2c2c"), "Scale": 1.1, "Mortar Size": .02})
tr.put(br.inputs["Base Color"], rn.outputs[0]); br.inputs["Roughness"].default_value = .85; tr.put(br.inputs["Normal"], tr.bump(rn.outputs[1], .6, .05))
rbox("Dach", (hw + 1.6, 6.2, .3), (hx, hy + 1.8, 10.8), .05, 2, roof, (rad(36), 0, 0), haus)
rbox("Rinne", (hw + 1.7, .3, .3), (hx, hy - .8, 9.0), .08, 3, trim, c=haus)

# --- Lattenzaun
zaun = painted("Zaun", "#f1ede2", .5)
za = coll("Zaun")
for i in range(46):
    x = -13.5 + i * .62
    bm = bmesh.new(); w_, h_ = .23, 2.35 + R.uniform(-.03, .03)
    pr = [(-w_, 0), (w_, 0), (w_, h_ - .28), (0, h_), (-w_, h_ - .28)]
    lo = [bm.verts.new((a_, -.05, b_)) for a_, b_ in pr]; up = [bm.verts.new((a_, .05, b_)) for a_, b_ in pr]
    bm.faces.new(lo); bm.faces.new(up[::-1])
    for q in range(5):
        bm.faces.new((lo[q], up[q], up[(q + 1) % 5], lo[(q + 1) % 5]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.02, segments=2, profile=.5, affect="EDGES")
    ob = mesh_obj("Latte", bm, [zaun], True, za); ob.location = (x, 10.6, .1); ob.rotation_euler = (0, rad(R.uniform(-1, 1)), 0)
for z in (.75, 1.75):
    rbox("Riegel", (29, .1, .2), (.5, 10.72, z), .02, 2, zaun, c=za)

# --- Baeume und Buesche: Blaetter als Instanzen auf Wolkenform
leafs = coll("Blaetter", hide=True)
for k, (c1, c2) in enumerate((("#4e7f33", "#7fae45"), ("#5d8f3a", "#94b950"))):
    m, t, b = material("Blatt%d" % k)
    t.put(b.inputs["Base Color"], t.ramp(t.n("ShaderNodeObjectInfo").outputs["Random"], (0, srgb(c1)), (1, srgb(c2))))
    b.inputs["Roughness"].default_value = .45; b.inputs["Subsurface Weight"].default_value = .2; b.inputs["Subsurface Radius"].default_value = (.06, .1, .02)
    for q in range(2):
        bm = bmesh.new()
        for _ in range(7):
            M = Matrix.Translation((R.uniform(-.16, .16), R.uniform(-.16, .16), R.uniform(-.1, .1))) @ Euler((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(0, 6.3))).to_matrix().to_4x4()
            v = [bm.verts.new(M @ Vector(p)) for p in ((0, 0, 0), (.055, .07, .012), (.05, .15, .01), (0, .23, -.01), (-.05, .15, .01), (-.055, .07, .012))]
            bm.faces.new(v)
        mesh_obj("Blatt%d%d" % (k, q), bm, [m], True, leafs)


def foliage(name, blobs, density, smin, smax, seed):
    bm = bmesh.new()
    for x, y, z, r in blobs:
        q = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r, matrix=Matrix.Translation((x, y, z)))
        for v in q["verts"]:
            d = (v.co - Vector((x, y, z))).normalized()
            v.co += d * r * .16 * math.sin(d.x * 5 + x) * math.cos(d.y * 6 + z) + Vector((0, 0, -.1 * r * max(0, -d.z)))
    ob = mesh_obj(name, bm, [plain(name + "_innen", "#1d3214", .95)], True, env)
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = NT(g); gi, go = N.n("NodeGroupInput"), N.n("NodeGroupOutput")
    dp = N.n("GeometryNodeDistributePointsOnFaces", distribute_method="RANDOM", inp={"Mesh": gi.outputs[0], "Density": density, "Seed": seed})
    ci = N.n("GeometryNodeCollectionInfo", inp={"Collection": leafs, "Separate Children": True, "Reset Children": True})
    rv = N.n("FunctionNodeRandomValue", data_type="FLOAT_VECTOR", inp={0: (-1.2, -1.2, 0), 1: (1.2, 1.2, 6.28)}); sv = N.n("FunctionNodeRandomValue", data_type="FLOAT", inp={0: smin, 1: smax})
    ip = N.n("GeometryNodeInstanceOnPoints", inp={"Points": dp.outputs[0], "Instance": ci.outputs[0], "Pick Instance": True})
    g.links.new(rv.outputs[0], ip.inputs["Rotation"]); g.links.new(sv.outputs[0], ip.inputs["Scale"])
    jg = N.n("GeometryNodeJoinGeometry"); sc_ = N.n("GeometryNodeTransform", inp={"Geometry": gi.outputs[0], "Scale": (1, 1, 1)})
    g.links.new(ip.outputs[0], jg.inputs[0]); g.links.new(sc_.outputs[0], jg.inputs[0]); g.links.new(jg.outputs[0], go.inputs[0])
    ob.modifiers.new("Laub", "NODES").node_group = g


bark = plain("Rinde", "#5a4232", .9, bump=.7, var=.3, scale=4)
tube("Stamm", [(7.6, 12.6, 0), (7.4, 12.7, 2.5), (7.8, 12.6, 5), (7.5, 12.8, 7.5)], .55, bark, env, 12, taper=[1.3, 1, .85, .6])
for p in ((5.6, 12.2, 9), (9.6, 12.8, 8.6), (7.4, 11.6, 10)):
    tube("Ast", [(7.7, 12.6, 5), ((7.7 + p[0]) / 2, 12.5, 7), p], .28, bark, env, 8, taper=[1, .8, .4])
foliage("Baum", [(7.4, 12.6, 10.4, 2.9), (5.2, 12.2, 9.4, 2.1), (9.8, 12.8, 9.6, 2.5), (7.8, 11.4, 8.9, 1.9), (6.4, 13.4, 12.2, 2.0)], 26, 1.6, 2.6, 5)
foliage("Hecke", [(-9.8 + i * 1.5, 12.0 + .3 * math.sin(i), 1.2, 1.25) for i in range(9)], 34, 1.0, 1.7, 6)
foliage("Hinten", [(-15, 24, 6, 5), (14, 26, 7, 6), (20, 24, 5, 5), (8, 30, 8, 5)], 7, 3, 5, 8)

# --- Opas roter Truck, unscharf hinter dem Zaun
tr_ = coll("Truck")
red = plain("Lack", "#b3221f", .22, .0, coat=1.0); chrome = plain("Chrom", "#d8d8dc", .16, 1.0); tire = plain("Reifen", "#1b1b1d", .8); cream = plain("Creme", "#efe6cf", .35, coat=.6); dg = plain("Scheibe", "#243038", .06, 0, coat=1)
T0 = Vector((4.4, 8.0, 0))


def tb(size, loc, bev, mat, seg=5, rot=(0, 0, 0)):
    return rbox("Truck", size, tuple(T0 + Vector(loc)), bev, seg, mat, rot, tr_)


tb((3.0, 2.7, 1.5), (-2.4, 0, 1.75), .5, red); tb((2.5, 2.6, 1.3), (.1, 0, 1.75), .3, red); tb((2.1, 2.4, 1.35), (.0, 0, 3.0), .42, red); tb((3.6, 2.7, 1.1), (2.9, 0, 1.75), .2, red)
tb((1.5, 2.46, .75), (.05, 0, 3.05), .16, dg); tb((2.16, 1.9, .8), (0, 0, 3.05), .16, dg); tb((2.3, 2.0, .2), (0, 0, 3.72), .1, cream)
for x in (-2.5, 2.9):
    for y in (-1.32, 1.32):
        o_ = lathe("Rad", [(0, -.22), (.42, -.22), (.72, -.2), (.8, -.1), (.8, .1), (.72, .2), (.42, .22), (0, .22)], tire, tr_, 40, tuple(T0 + Vector((x, y, .8)))); o_.rotation_euler = (rad(90), 0, 0)
        o_ = lathe("Kappe", [(0, -.29), (.2, -.27), (.4, -.23), (.44, -.2)], chrome, tr_, 32, tuple(T0 + Vector((x, y * 1.0 + (-.02 if y < 0 else .02), .8)))); o_.rotation_euler = (rad(-90 if y < 0 else 90) * (1 if y < 0 else -1) * -1, 0, 0)
    tb((2.0, 2.9, .9), (x, 0, 1.45), .42, red)
tb((.3, 2.9, .34), (-4.0, 0, 1.1), .14, chrome); tb((.24, 1.5, .8), (-3.92, 0, 1.75), .1, chrome)
for y in (-1.0, 1.0):
    o_ = lathe("Lampe", [(0, .12), (.16, .1), (.24, 0), (.26, -.14)], plain("Scheinwerfer", "#fff3d2", .1, emit="#ffe2a8", power=6), tr_, 32, tuple(T0 + Vector((-3.95, y, 2.0)))); o_.rotation_euler = (0, rad(-90), 0)
tb((6.4, .05, .1), (0, -1.38, 1.62), .02, chrome)
for ob in tr_.objects:                                            # Truck schraeg drehen
    ob.matrix_basis = Matrix.Translation(T0) @ Matrix.Rotation(rad(-14), 4, "Z") @ Matrix.Translation(-T0) @ ob.matrix_basis

# ================================================================ Tisch, Baenke, Essen
ti = coll("Tisch"); TZ = 2.35
tw_ = wood("Tischholz", "#c68d54", "#7c4f2a", .5, 1.0, "Y")
for i in range(5):
    rbox("Planke", (.45, 4.6, .17), (-.96 + i * .48, .5, TZ - .085), .03, 3, tw_, c=ti)
for y in (-1.5, 2.2):
    rbox("Quer", (2.2, .2, .22), (0, y, TZ - .28), .03, 2, tw_, c=ti)
    for s in (-1, 1):
        rbox("Bein", (.26, .22, 2.6), (s * .72, y + .09 * s, TZ / 2 - .1), .03, 2, tw_, (0, rad(-s * 24), 0), ti)
    rbox("Strebe", (5.0, .18, .22), (0, y, 1.12), .03, 2, tw_, c=ti)
for s in (-1, 1):
    for q in (-1, 1):
        rbox("Bank", (.5, 5.0, .16), (s * 2.05 + q * .27, .5, 1.32), .03, 3, tw_, c=ti)

essen = coll("Essen")
gl, tl, bl = material("Glas"); bl.inputs["Transmission Weight"].default_value = 1; bl.inputs["Roughness"].default_value = .03; bl.inputs["IOR"].default_value = 1.13; bl.inputs["Base Color"].default_value = (.92, .98, .92, 1)
juice, tj, bj = material("Lake"); bj.inputs["Alpha"].default_value = .34; bj.inputs["Roughness"].default_value = .12; bj.inputs["Base Color"].default_value = srgb("#c9cf4e")
gurke = plain("Gurke", "#86ad3a", .35, bump=.6, var=.35, scale=9)
JX, JY = -.86, -1.58
lathe("Glas", [(0, .0), (.3, .0), (.36, .05), (.37, .7), (.31, .82), (.31, .92), (.29, .92), (.29, .82), (.345, .69), (.34, .07), (0, .05)], gl, essen, 48, (JX, JY, TZ))
lathe("Lake", [(0, .06), (.33, .08), (.335, .64), (0, .64)], juice, essen, 40, (JX, JY, TZ))
for o_ in essen.objects:
    if o_.name.startswith(("Glas", "Lake")):
        o_.visible_shadow = False
for k in range(7):
    a = k * 2 * math.pi / 7; o_ = tube("Gurke", [(JX + .2 * math.cos(a), JY + .2 * math.sin(a), TZ + .1), (JX + .23 * math.cos(a + .1), JY + .23 * math.sin(a + .1), TZ + .32), (JX + .2 * math.cos(a), JY + .2 * math.sin(a), TZ + .56)], .075, gurke, essen, 8, taper=[.6, 1, .6])
lathe("Deckel", [(0, .1), (.32, .1), (.34, .07), (.34, .0), (0, .0)], plain("Deckel", "#c9a23a", .3, 1), essen, 48, (JX + .62, JY - .25, TZ + .002))
# Schild am Glas
rbox("Etikett", (.4, .012, .3), (JX, JY - .372, TZ + .38), .004, 1, plain("Etikett", "#f6efd9", .7), c=essen)
rbox("Etikett2", (.4, .014, .07), (JX, JY - .374, TZ + .47), .004, 1, plain("Etikett2", "#3f7a3a", .7), c=essen)
# Ketchup liegt umgekippt, Klecks
kr = plain("Ketchup", "#c5251c", .28, coat=.5)
o_ = lathe("Ketchup", [(0, 0), (.2, 0), (.22, .04), (.22, .5), (.2, .6), (.1, .72), (.09, .78)], kr, essen, 36, (.62, -1.22, TZ + .22)); o_.rotation_euler = (rad(90), 0, rad(62))
o_ = lathe("Tuelle", [(.09, .78), (.1, .8), (.1, .86), (.03, 1.06), (0, 1.07)], plain("Tuelle", "#f4f1ea", .4), essen, 24, (.62, -1.22, TZ + .22)); o_.rotation_euler = (rad(90), 0, rad(62))
bm = bmesh.new()
for x, y, r in ((0, 0, .2), (.2, .08, .13), (-.16, .1, .11), (.1, -.14, .09)):
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=r, matrix=Matrix.Translation((x, y, 0)) @ Matrix.Scale(.16, 4, (0, 0, 1)))
o_ = mesh_obj("Klecks", bm, [kr], True, essen); o_.location = (-.3 + .05, -1.62 + .0, TZ + .01); o_.location = (-.12, -1.42, TZ + .008)
# Teller mit Hotdog
plate = plain("Teller", "#f7f7f5", .18, coat=.4)


def hotdog(x, y, z, yaw=0, c=essen, s=1.0):
    e = link(bpy.data.objects.new("Hotdog", None), c); e.location = (x, y, z); e.rotation_euler = (0, 0, rad(yaw)); e.scale = (s,) * 3
    bun = plain("Broetchen", "#d99a4e", .6, bump=.1, var=.14, scale=3); wurst = plain("Wurst", "#a8432a", .3, coat=.4, var=.12); senf = plain("Senf", "#eebb2b", .35)
    for q in (-1, 1):
        o = tube("Bun", [(-.5, q * .13, .13), (-.2, q * .15, .15), (.2, q * .15, .15), (.5, q * .13, .13)], .14, bun, c, 12, taper=[.75, 1, 1, .75]); o.parent = e
    o = tube("Wurst", [(-.62, 0, .22), (-.2, 0, .24), (.2, 0, .24), (.62, 0, .22)], .1, wurst, c, 12, taper=[.8, 1, 1, .8]); o.parent = e
    o = tube("Senf", [(-.5 + i * .1, .05 * (-1) ** i, .345) for i in range(11)], .024, senf, c, 6); o.parent = e
    return e


lathe("Teller", [(0, .03), (.42, .03), (.6, .09), (.62, .1), (.6, .07), (.42, 0), (0, 0)], plate, essen, 56, (.45, 2.0, TZ)); hotdog(.45, 2.0, TZ + .03, 24)
lathe("Teller2", [(0, .03), (.42, .03), (.6, .09), (.62, .1), (.6, .07), (.42, 0), (0, 0)], plate, essen, 56, (-.6, 1.5, TZ))
# Kuchen mit Gitter
crust = plain("Teig", "#cf8f45", .6, bump=.3, var=.2, scale=5); fill = plain("Kirschen", "#8e1524", .2, coat=.6, bump=.5)
lathe("Kuchen", [(0, .16), (.42, .16), (.42, .2), (.52, .24), (.55, .2), (.44, .02), (0, .02)], crust, essen, 60, (-.6, 1.5, TZ + .03)); lathe("Fuellung", [(0, .2), (.43, .19), (.43, .1)], fill, essen, 50, (-.6, 1.5, TZ + .03))
for k in range(5):
    for ax in (0, 1):
        q = -.3 + k * .15; L = math.sqrt(max(0, .42 ** 2 - q * q)); o_ = rbox("Gitter", (L * 2, .06, .03) if ax else (.06, L * 2, .03), (-.6 + (0 if ax else q), 1.5 + (q if ax else 0), TZ + .245 + ax * .012), .012, 2, crust, c=essen)
# Schluessel vom Truck
gold = plain("Messing", "#d9a93a", .25, 1.0); KX, KY = .12, -1.62
bm = bmesh.new(); o_ = tube("Ring", [(KX + .13 * math.cos(a), KY + .13 * math.sin(a), TZ + .02) for a in np.linspace(0, 2 * math.pi, 17)[:-1]], .012, chrome, essen, 8, cyclic=True)
for a in (-.5, .3):
    o_ = rbox("Bart", (.07, .34, .02), (KX + .13 * math.sin(a) + .16 * math.sin(a), KY - .13 * math.cos(a) - .17 * math.cos(a), TZ + .02), .008, 2, gold if a < 0 else chrome, (0, 0, a), essen)
    o_ = lathe("Kopf", [(0, .0), (.075, .0), (.08, .012), (.075, .024), (0, .024)], gold if a < 0 else chrome, essen, 28, (KX + .19 * math.sin(a), KY - .19 * math.cos(a), TZ + .008))
o_ = rbox("Anhaenger", (.17, .3, .05), (KX + .3, KY + .1, TZ + .03), .02, 3, red, (0, 0, rad(-50)), essen)

# ================================================================ Figuren
LL = 2.1
oma = Figure("Oma", ("oma_torso", "oma_arm", "oma_bein"), "#edc4a6", ("granny_calm", "granny_blink", "granny_wink", "granny_win"), scale=.92, tw=1.9, td=1.0, th=1.95, aw=.82, al=2.6, hr=.68, hh=1.24)
BZ = 1.40
oma.place(-1.72, .50, BZ + .45 - 2.1 * .92, 66)
rick = Figure("Rick", ("rick_torso", "rick_arm", "jeans"), "#d99a72", ("rick_strain", "rick_strain2", "rick_shock"), scale=1.22, tw=2.3, td=1.15, th=2.2, aw=.98, al=2.78, hr=.62, hh=1.16)
rick.place(2.0, 1.15, BZ + .22 - 2.1 * 1.22, -66)
held = Figure("Held", ("held_torso", "held_arm", "held_bein"), "#d9aa86", ("hero_grin", "hero_wow"), scale=.98)
held.place(-.47, 4.4, .88, 6)
papa = Figure("Papa", ("papa_torso", "papa_arm", "jeans"), "#e2b08c", ("dad_worried", "dad_blink", "dad_shock"), scale=1.42)
papa.place(-2.15, 5.8, .0, 16)
cush = plain("Kissen", "#d9657a", .85, bump=.2, var=.12); rbox("Kissen", (1.7, 1.7, .42), (-1.95, .45, BZ + .2), .19, 6, cush, (0, 0, rad(10)), ti)
for f in (oma, rick):
    for s, k in ((1, "L"), (-1, "R")):
        f.shift("leg" + k, s * .012, .34, -.16).rot("leg" + k, -84, 0, 0).rot("shin" + k, 80, 0, 0)
oma.rot("spine", 8, 0, 0).rot("head", -4, -5, -24)
rick.rot("spine", 18, 0, 0).rot("head", -8, 7, 22)
CL = Vector((-.12, -.66, TZ + 1.20))                                # hier treffen sich die Haende
bpy.context.view_layer.update()
ikO = oma.reach("R", CL + Vector((-.20, 0, .06)), (-1.2, -.7, -2.0)); ikR = rick.reach("L", CL + Vector((.28, 0, .20)), (1.2, -.7, -2.5))
rick.reach("R", (1.0, 1.9, TZ + .5), (1.6, 3.4, 1.0)); oma.reach("L", (-.85, 1.35, TZ + .30), (-1.2, 2.6, .5))
held.rot("armR", -8, 6, 0).rot("foreR", -16).rot("armL", -8, -6, 0).rot("foreL", -16).rot("head", 5, 4, 0)
papa.rot("armL", -14, -6, 0).rot("foreL", -30).rot("armR", -14, 6, 0).rot("foreR", -30).rot("head", 6, -5, -4)


def H3(a, el, r):                                                  # Punkt auf dem Kopf: Winkel (0 = vorn), Hoehe 0..1, Abstand
    return (r * math.sin(a), -r * math.cos(a), el)


def head_shell(f, top=.06):
    hr, hh = f.dim["hr"], f.dim["hh"]
    return hr, hh


# --- Oma: graue Haare, nach hinten gekaemmt, Dutt, Brille
hm = hair_mat("Oma_haar", "#d9d6da", "#ffffff", .42); st = []; hr, hh = oma.dim["hr"], oma.dim["hh"]
for k in range(34):
    a = rad(-128 + 256 * k / 33); lay = k % 2
    top = (.10 * math.sin(a), .10 + .1 * lay, hh + .15)
    zf = hh * (.80 if abs(a) < 1.0 else .80 - .30 * min(1, (abs(a) - 1.0) / .9))
    st.append(([H3(a, zf, hr + .05), H3(a * .97, hh * .97, hr * .98 + .04), (hr * .55 * math.sin(a), -hr * .45 * math.cos(a) + .06, hh + .13), top], .13, .055, (0, 0, hh * .5)))
for k in range(26):                                               # Hinterkopf
    a = rad(100 + 160 * k / 25)
    st.append(([H3(a, .16 + .1 * (k % 2), hr + .03), H3(a, hh * .5, hr + .07), H3(a, hh * .92, hr + .02), (.1 * math.sin(a), .1, hh + .14)], .12, .055, (0, 0, hh * .5)))
oma.on_head(hair("Oma_haare", st, hm, oma.coll))
bun = []
for k in range(22):
    a = 2 * math.pi * k / 22
    bun.append(([(.05 * math.cos(a), .05 * math.sin(a), .52), (.30 * math.cos(a + .3), .30 * math.sin(a + .3), .44), (.38 * math.cos(a + .7), .38 * math.sin(a + .7), .22), (.22 * math.cos(a + 1.1), .22 * math.sin(a + 1.1), .02)], .10, .07, (0, 0, .24)))
oma.on_head(hair("Oma_dutt", bun, hm, oma.coll), Matrix.Translation((0, .12, hh + .04)))
br_ = plain("Brille_oma", "#c9932f", .25, 1.0)
for s in (-1, 1):
    o_ = tube("Brille", [(s * .25 + .185 * math.cos(q), 0, .165 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 21)[:-1]], .018, br_, oma.coll, 8, cyclic=True); oma.on_head(o_, Matrix.Translation((0, -hr - .035, hh * .485)))
    o_ = tube("Buegel", [(s * .43, -hr - .02, hh * .52), (s * (hr + .03), -hr * .6, hh * .54), (s * (hr + .03), .1, hh * .52)], .014, br_, oma.coll, 6); oma.on_head(o_)
o_ = tube("Steg", [(-.07, -hr - .04, hh * .5), (0, -hr - .055, hh * .53), (.07, -hr - .04, hh * .5)], .016, br_, oma.coll, 6); oma.on_head(o_)
for s in (-1, 1):
    o_ = lathe("Perle", [(0, -.045), (.032, -.032), (.045, 0), (.032, .032), (0, .045)], plain("Perle", "#f6efe6", .15, coat=1), oma.coll, 20); oma.on_head(o_, Matrix.Translation((s * (hr + .02), -.05, hh * .30)))

# --- Rick: Trucker-Kappe, Koteletten
hr, hh = rick.dim["hr"], rick.dim["hh"]
cap_r, cap_w = plain("Kappe_rot", "#a9302a", .75, bump=.15), plain("Kappe_weiss", "#eee8da", .8, bump=.2)
prof = [(hr + .05, hh * .80), (hr + .055, hh * .95), (hr * .98, hh * 1.12), (hr * .78, hh * 1.27), (hr * .42, hh * 1.36), (0, hh * 1.385)]
cap_2, tk, bk_ = material("Kappe_zweifarbig")                      # vorn weiss, hinten rot, saubere Naht
kx = tk.n("ShaderNodeSeparateXYZ", inp={0: tk.coord()})
tk.put(bk_.inputs["Base Color"], tk.mix(tk.math("GREATER_THAN", kx.outputs[1], -.12), srgb("#eee8da"), srgb("#a9302a"))); bk_.inputs["Roughness"].default_value = .78
seam = tk.math("LESS_THAN", tk.math("ABSOLUTE", tk.math("ADD", kx.outputs[1], .12)), .012); tk.put(bk_.inputs["Normal"], tk.bump(tk.math("ADD", tk.math("MULTIPLY", seam, -1.0), tk.math("MULTIPLY", tk.noise(60, 2, .5, tk.coord()), .25)), .35, .02))
o_ = lathe("Kappe", prof, cap_2, rick.coll, 64); su_ = o_.modifiers.new("rund", "SUBSURF"); su_.levels = su_.render_levels = 2
o_.modifiers.new("dick", "SOLIDIFY").thickness = .03; rick.on_head(o_)
bm = bmesh.new(); rows = []
for i in range(9):
    q = i / 8; rr = hr + .03 + q * .62
    rows.append([bm.verts.new((rr * math.sin(a) * (1 - .10 * q), -rr * math.cos(a) * (1 if q else 1), hh * .82 - .05 * q - .14 * (math.sin(a) ** 2) * (.4 + q))) for a in np.linspace(-1.12 + .28 * q, 1.12 - .28 * q, 17)])
for a_, b_ in zip(rows, rows[1:]):
    for k in range(16):
        bm.faces.new((a_[k], a_[k + 1], b_[k + 1], b_[k]))
o_ = mesh_obj("Schirm", bm, [cap_r], True, rick.coll); sd = o_.modifiers.new("dick", "SOLIDIFY"); sd.thickness = .045; o_.modifiers.new("rund", "SUBSURF").render_levels = 1; rick.on_head(o_)
rick.on_head(lathe("Knopf", [(0, .05), (.05, .035), (.06, 0)], cap_r, rick.coll, 20), Matrix.Translation((0, 0, hh * 1.38)))
rm = hair_mat("Rick_haar", "#5a3a24", "#7a5236"); st = []
for k in range(30):
    a = rad(62 + 236 * k / 29); st.append(([H3(a, hh * .84, hr + .03), H3(a, hh * .62, hr + .05), H3(a, hh * (.34 if 90 < math.degrees(a) < 270 else .46), hr + .03)], .10, .05, (0, 0, hh * .5)))
rick.on_head(hair("Rick_haare", st, rm, rick.coll))

# --- Held: braune, wuschelige Haare + Pixelbrille
hr, hh = held.dim["hr"], held.dim["hh"]
hd = hair_mat("Held_haar", "#33241d", "#6a4a38", .36); st = []; rr = random.Random(5)
for k in range(30):                                               # Seiten und hinten
    a = rad(58 + 244 * k / 29); j = rr.uniform(-.12, .12)
    low = .12 if 110 < math.degrees(a) < 250 else .40
    st.append(([(.12 * math.sin(a), -.12 * math.cos(a) + .06, hh + .22), H3(a, hh * 1.06, hr * .92), H3(a + j, hh * .66, hr + .12), H3(a + j * 2, hh * (low + rr.uniform(-.06, .08)), hr + .10 + rr.uniform(0, .07))], .16, .075, (0, 0, hh * .5)))
for k in range(17):                                               # Pony, in Buescheln
    a = rad(-66 + 132 * k / 16); sw = .30 * math.sin(k * 1.9) + .16
    st.append(([(.18 * math.sin(a) - .08, .02, hh + .27), (.52 * math.sin(a) * hr * 1.25, -.62 * hr, hh + .22 + .05 * math.sin(k * 2.1)), H3(a + sw * .5, hh * .98, hr + .17), H3(a + sw, hh * (.70 + .07 * math.sin(k * 2.7)), hr + .10)], .145, .08, (0, 0, hh * .5)))
for k in range(12):                                               # Wirbel oben
    a = 2 * math.pi * k / 12
    st.append(([(.04 * math.cos(a), .04 * math.sin(a), hh + .30), (.3 * math.cos(a), .3 * math.sin(a), hh + .32), (.52 * math.cos(a + .4), .52 * math.sin(a + .4), hh + .14), (.66 * math.cos(a + .7), .66 * math.sin(a + .7), hh * .9)], .15, .08, (0, 0, hh * .5)))
held.on_head(hair("Held_haare", st, hd, held.coll))
PX = ["XXXXXXXXXXXXXXXXXXXXXXXX", ".XXXXXXXXXX..XXXXXXXXXX.", ".XXoXoXXXXX..XXoXoXXXXX.", ".XXXoXoXXXX..XXXoXoXXXX.", "..XXXoXoXX....XXXoXoXX..", "...XXXXXX......XXXXXX..."]
bk, wh = plain("Brille_schwarz", "#0c0c0e", .25, coat=.6), plain("Brille_weiss", "#f5f5f5", .4)
bm = bmesh.new(); s_ = .058; mi = {}
for r_, row in enumerate(PX):
    for c_, ch in enumerate(row):
        if ch in "Xo":
            q = bmesh.ops.create_cube(bm, size=s_ * 1.001, matrix=Matrix.Translation(((c_ - 11.5) * s_, 0, -r_ * s_)) @ Matrix.Diagonal((1, 1.4, 1, 1)))
            for f_ in {f for v in q["verts"] for f in v.link_faces}:
                f_.material_index = 1 if ch == "o" else 0
for s in (-1, 1):
    q = bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation((s * 11.6 * s_, .38, 0)) @ Matrix.Diagonal((s_ * .9, .8, s_, 1)))
o_ = mesh_obj("Pixelbrille", bm, [bk, wh], False, held.coll); held.on_head(o_, Matrix.Translation((0, -hr - .05, hh * .60)))
bpy.context.view_layer.update()

# --- Papa: kurze braune Haare
hr, hh = papa.dim["hr"], papa.dim["hh"]; pm_ = hair_mat("Papa_haar", "#6b4528", "#9a6a40"); st = []
for k in range(40):
    a = rad(-150 + 300 * k / 39); f_ = abs(a) < 1.1
    st.append(([(.1 + .2 * math.sin(a), .12, hh + .16), (hr * .75 * math.sin(a + .15), -hr * .72 * math.cos(a), hh + .12), H3(a, hh * .92, hr + .05), H3(a, hh * (.82 if f_ else .5), hr + .04)], .13, .06, (0, 0, hh * .5)))
papa.on_head(hair("Papa_haare", st, pm_, papa.coll))
# ================================================================ Licht
def light(kind, name, loc, energy, col, size=1.0, target=None, spread=None):
    l = bpy.data.lights.new(name, kind); l.energy = energy; l.color = srgb(col)[:3]
    if kind == "AREA":
        l.shape = "DISK"; l.size = size
        if spread: l.spread = rad(spread)
    elif kind in ("POINT", "SPOT"):
        l.shadow_soft_size = size
    ob = link(bpy.data.objects.new(name, l), env); ob.location = loc
    if target is not None:
        ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


# Lichterkette: vom Hausdach ueber den Tisch
wire = plain("Kabel", "#17181a", .6); bulb = plain("Birne", "#ffdf9e", .2, emit="#ffc061", power=34); sock = plain("Fassung", "#1c1c1e", .5)
kette = coll("Lichterkette")


def chain(a, b_, sag, n):
    a, b_ = Vector(a), Vector(b_); P = [a.lerp(b_, q) - Vector((0, 0, sag * 4 * q * (1 - q))) for q in np.linspace(0, 1, 25)]
    tube("Kabel", P, .022, wire, kette, 6)
    for i in range(n):
        q = (i + .5) / n; p = a.lerp(b_, q) - Vector((0, 0, sag * 4 * q * (1 - q)))
        lathe("Fassung", [(0, 0), (.05, 0), (.05, -.1), (.04, -.13)], sock, kette, 14, tuple(p))
        lathe("Birne", [(.035, -.12), (.06, -.17), (.085, -.24), (.075, -.31), (.035, -.355), (0, -.365)], bulb, kette, 20, tuple(p))


chain((-6.5, 14.0, 8.6), (3.9, 5.2, 7.7), 1.0, 13); chain((-5.8, 2.6, 8.5), (3.9, 5.2, 7.9), .75, 10); chain((3.9, 5.2, 7.7), (9, -1, 8.3), .8, 7)
rbox("Pfosten", (.24, .24, 7.8), (3.9, 5.25, 3.9), .03, 2, tw_, c=kette)
light("AREA", "Key", (-4.6, -6.2, 8.2), 620, "#ffc98d", 3.2, (0, .3, 3.2))                    # warmes Licht von der Kette her
light("AREA", "Kante", (4.6, 5.6, 7.4), 760, "#ffad5c", 2.0, (.6, .2, 3.4))                    # warme Kante von hinten rechts
light("AREA", "Himmel", (6, -9, 7), 420, "#86aaf0", 7, (0, 1, 3))                              # kuehle Aufhellung
light("AREA", "Kante2", (-6.4, 6.0, 6.2), 420, "#ffb870", 2.0, (-1.4, .4, 3.4))
light("POINT", "Held", (-.4, 2.6, 6.8), 70, "#ffc37a", .5)
light("AREA", "Hauslicht", (-3, 13.6, 4.5), 260, "#ffb566", 6, (-3, 6, 0))

# Himmel: blaue Stunde
w = sc.world; w.use_nodes = True; T = NT(w.node_tree); bgn = w.node_tree.nodes["Background"]
v = T.n("ShaderNodeSeparateXYZ", inp={0: T.coord("Generated")})
sky = T.ramp(v.outputs[2], (.0, srgb("#f0a36a")), (.06, srgb("#d98a86")), (.16, srgb("#6f78ab")), (.4, srgb("#2c4483")), (1, srgb("#16244f")))
cl = T.noise(2.6, 8, .62, T.mapping(T.coord("Generated"), (1, 1, 3.2)), .5)
sky = T.mix(T.math("MULTIPLY", T.ramp(cl, (.5, (0, 0, 0)), (.72, (1, 1, 1))), .55), sky, srgb("#e59a8c"))
T.put(bgn.inputs[0], sky); bgn.inputs[1].default_value = 1.5

# ================================================================ Kamera, Rendern
cd = bpy.data.cameras.new("Kamera"); cam = link(bpy.data.objects.new("Kamera", cd)); sc.camera = cam
cp, ct = Vector((-.7, -12.2, 3.7)), Vector((.12, .4, 3.5))
cam.location = cp; cam.rotation_euler = (ct - cp).to_track_quat("-Z", "Y").to_euler()
cd.sensor_fit = "VERTICAL"; cd.sensor_height = 36; cd.lens = 36 / (2 * math.tan(rad(float(ARG.get("fov", 38.5))) / 2))
cd.dof.use_dof = True; cd.dof.focus_distance = (Vector((0, -.35, 3.6)) - cp).length; cd.dof.aperture_fstop = float(ARG.get("f", .27)); cd.dof.aperture_blades = 7
r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = 100
cy = sc.cycles; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .02; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 12; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 12; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(ARG.get("exp", .35))
if ARG.get("ausschnitt"):                                        # x0,x1,y0,y1 (0..1, y von unten)
    q = [float(v) for v in ARG["ausschnitt"].split(",")]; r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = q
r.image_settings.file_format = "PNG"; r.filepath = OUT
if ARG.get("film"):
    exec(compile(open(__file__.rsplit("/", 1)[0] + "/film.py").read(), "film.py", "exec"))
if ARG.get("save"):
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=ARG["save"])
bpy.context.view_layer.update()
for f in (oma, rick):
    for k in "RL":
        print(f.name, k, *[tuple(round(q, 2) for q in f.rig.matrix_world @ v) for v in (f.rig.pose.bones["arm" + k].head, f.rig.pose.bones["fore" + k].head, f.rig.pose.bones["fore" + k].tail)])
if ARG.get("bilder"):                                            # bilder=1,20,45: einzelne Bilder zum Pruefen
    for f_ in ARG["bilder"].split(","):
        t0 = time.time(); sc.frame_set(int(f_)); r.filepath = OUT.replace(".png", "_%03d.png" % int(f_)); bpy.ops.render.render(write_still=True); print("RENDER %s %.1f s" % (f_, time.time() - t0), flush=True)
elif not ARG.get("nur"):
    t0 = time.time(); bpy.ops.render.render(write_still=True); print("RENDER %.1f s" % (time.time() - t0))
