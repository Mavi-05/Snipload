"""Baut Figuren und den Rummel in Blender (bpy) und exportiert sie als GLB fuer three.js.
Figuren: klassischer R6-Roblox-Bau mit abgerundeten Kanten. Jedes Glied hat seinen Drehpunkt im Gelenk:
  <Name>              Wurzel an den Fuessen
    Hips              Huefte (Torso dreht hier), darunter Torso
      Neck > Head     Kopf dreht im Hals, Gesichter als Ebenen Face_<ausdruck>
      ShoulderL/R > ArmL/R
    HipL/R > LegL/R
Blender ist Z-oben, Figuren schauen nach -Y; im GLB wird daraus Y-oben, Blick nach +Z.
Aufruf: python3 build_assets.py <tex_dir> <out_dir>"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

TEX, OUT = sys.argv[-2], sys.argv[-1]
os.makedirs(OUT, exist_ok=True)
_mats = {}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()


def mat(name, color=(1, 1, 1), tex=None, rough=0.7, emit=None, metal=0.0, alpha=False):
    key = (name, tex)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*[c ** 2.2 for c in color], 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if tex:
        im = nt.nodes.new("ShaderNodeTexImage")
        im.image = bpy.data.images.load(os.path.join(TEX, tex + ".png"))
        nt.links.new(im.outputs["Color"], b.inputs["Base Color"])
        if alpha:
            nt.links.new(im.outputs["Alpha"], b.inputs["Alpha"])
            m.blend_method = "BLEND" if hasattr(m, "blend_method") else None
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = 2.0
    _mats[key] = m
    return m


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def rbox(name, size, center, m, r=0.12, parent=None, uv=1.0):
    """abgerundeter Quader; center relativ zum Elternteil; UV wuerfelfoermig projiziert (Stoff kachelt sauber)"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    o.location = center
    me.materials.append(m)
    # Wuerfel-UV in Weltgroesse
    me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        n = poly.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            u, v = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]
            uvl[li].uv = (u / uv + 0.5, v / uv + 0.5)
    if r > 0:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width = min(r, min(size) * 0.45); mod.segments = 4; mod.limit_method = "NONE"
        mod.harden_normals = False
    for p in me.polygons:
        p.use_smooth = True
    return o


def cyl(name, r, h, center, m, parent=None, verts=32, bevel=0.02, axis="Z"):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    o.location = center
    if axis == "X":
        o.rotation_euler = (0, math.radians(90), 0)
    elif axis == "Y":
        o.rotation_euler = (math.radians(90), 0, 0)
    me.materials.append(m)
    me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl[li].uv = (math.atan2(co.y, co.x) / (2 * math.pi) * 4, co.z / max(h, 0.01))
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = 3
    for p in me.polygons:
        p.use_smooth = True
    return o


def sphere(name, r, center, m, parent=None, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    o.location = center; o.scale = scale
    me.materials.append(m)
    me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl[li].uv = (math.atan2(co.y, co.x) / math.pi * 2, co.z / r * 2)
    for p in me.polygons:
        p.use_smooth = True
    return o


def plane(name, w, h, center, m, parent=None, rot=(90, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    for v in bm.verts:
        v.co.x *= w; v.co.y *= h
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    if parent:
        o.parent = parent
    o.location = center; o.rotation_euler = tuple(math.radians(a) for a in rot)
    me.materials.append(m)
    me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl[li].uv = (co.x / w + 0.5, co.y / h + 0.5)
    return o


# ---------------------------------------------------------------- Figuren
def head_mesh(name, r, h, m, parent, center):
    """Roblox-Kopf: senkrechter Zylinder mit stark gerundeter Ober- und Unterkante"""
    o = cyl(name, r, h, center, m, parent, 40, 0)
    mod = o.modifiers.new("bevel", "BEVEL"); mod.width = r * 0.42; mod.segments = 6; mod.limit_method = "ANGLE"
    return o


def face_mesh(name, r, h, m, parent, center, span=150):
    """gebogene Gesichtsflaeche, liegt knapp ueber der Kopfoberflaeche; UV ueber Winkel und Hoehe"""
    bm = bmesh.new()
    nu, nv = 24, 4
    rows = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            a = math.radians(-span / 2 + span * i / nu) - math.pi / 2
            v = bm.verts.new((math.cos(a) * r, math.sin(a) * r, -h / 2 + h * j / nv))
            row.append(v)
        rows.append(row)
    faces = []
    for j in range(nv):
        for i in range(nu):
            faces.append(bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i])))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            a = math.degrees(math.atan2(co.y, co.x) + math.pi / 2)
            uvl[li].uv = ((a + span / 2) / span, (co.z + h / 2) / h)
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = parent; o.location = center
    me.materials.append(m)
    return o


def character(name, spec):
    skin = mat(name + "_skin", spec["skin"], rough=0.38)
    shirt = mat(name + "_shirt", spec.get("shirt_rgb", (1, 1, 1)), spec.get("shirt"), 0.62)
    sleeve = mat(name + "_sleeve", spec.get("sleeve_rgb", (1, 1, 1)), spec.get("sleeve", spec.get("shirt")), 0.62) if spec.get("sleeves") else skin
    pants = mat(name + "_pants", spec.get("pants_rgb", (1, 1, 1)), spec.get("pants"), 0.62)
    shoe = mat(name + "_shoe", spec.get("shoe", (0.12, 0.12, 0.14)), rough=0.45)
    root = empty(name)
    hips = empty("Hips", (0, 0, 2.0), root)
    rbox("Torso", (2.0, 1.0, 2.0), (0, 0, 1.0), shirt, 0.16, hips, uv=1.0)
    if spec.get("vest"):   # Weste vorn drauf
        rbox("Vest", (2.04, 0.12, 1.86), (0, -0.48, 1.0), mat(name + "_vest", (1, 1, 1), spec["vest"], 0.8), 0.04, hips, uv=1.0)
    if spec.get("jacket"):   # Jacke: Reissverschluss, Kragen, rote Streifen an der Seite
        trim = mat(name + "_trim", spec["jacket"], rough=0.6)
        rbox("Zip", (0.08, 0.06, 1.9), (0, -0.52, 1.0), mat("zip", (0.55, 0.55, 0.6), rough=0.3, metal=0.6), 0.02, hips)
        rbox("Collar", (1.5, 1.08, 0.24), (0, 0, 1.94), shirt, 0.1, hips)
        for sx in (-1, 1):
            rbox("Trim", (0.12, 1.04, 1.9), (sx * 0.95, 0, 1.0), trim, 0.04, hips)
    neck = empty("Neck", (0, 0, 2.0), hips)
    head = head_mesh("Head", 0.64, 1.24, skin, neck, (0, 0, 0.68))
    for i, (ex, tex) in enumerate(spec["faces"].items()):
        f = face_mesh("Face_" + ex, 0.652, 1.0, mat(name + "_face_" + ex, (1, 1, 1), tex, 0.45, alpha=True), neck, (0, 0, 0.66), 150)
    # Haare / Huete
    hair = spec.get("hair")
    if hair:
        hm = mat(name + "_hair", hair["rgb"], rough=0.75)
        kind = hair["kind"]
        if kind == "swoop":    # kurz, seitlich gekaemmt (Held)
            sphere("Hair1", 0.7, (0, 0.06, 1.2), hm, neck, scale=(1.0, 1.0, 0.62))
            sphere("Hair2", 0.38, (-0.22, -0.42, 1.3), hm, neck, scale=(1.35, 0.8, 0.7))
            sphere("Hair3", 0.62, (0, 0.28, 0.92), hm, neck, scale=(1.08, 0.72, 0.9))
        elif kind == "long":   # lang, Pony (Mia)
            sphere("Hair1", 0.71, (0, 0.06, 1.18), hm, neck, scale=(1.0, 1.0, 0.66))
            rbox("Hair2", (1.36, 0.42, 1.8), (0, 0.42, 0.42), hm, 0.2, neck)
            for sx in (-1, 1):
                rbox("HairSide", (0.26, 0.8, 1.45), (sx * 0.62, 0.05, 0.5), hm, 0.12, neck)
            sphere("Bangs", 0.4, (0.12, -0.5, 1.2), hm, neck, scale=(1.4, 0.45, 0.45))
        elif kind == "short":
            sphere("Hair1", 0.68, (0, 0.06, 1.16), hm, neck, scale=(1.0, 1.0, 0.55))
    if spec.get("boater"):   # Strohhut mit rotem Band
        st, red = mat("straw", (1, 1, 1), "straw", 0.8), mat("band_red", (0.8, 0.1, 0.14), rough=0.6)
        hat = empty("Hat", (0, 0, 1.3), neck)
        cyl("Brim", 1.15, 0.08, (0, 0, 0.0), st, hat, 40, 0.02)
        cyl("Crown", 0.72, 0.5, (0, 0, 0.28), st, hat, 40, 0.04)
        cyl("Band", 0.735, 0.16, (0, 0, 0.12), red, hat, 40, 0.0)
    if spec.get("shades"):   # pixelige schwarze Brille
        k = mat("shades", (0.05, 0.05, 0.06), rough=0.25)
        sh = empty("Shades", (0, -0.66, 0.74), neck)
        rbox("ShadeBar", (1.2, 0.06, 0.12), (0, 0, 0.1), k, 0.02, sh)
        for sx in (-1, 1):
            rbox("ShadeL", (0.46, 0.06, 0.3), (sx * 0.28, 0, -0.02), k, 0.04, sh)
    # Arme
    for side, sx in (("R", -1), ("L", 1)):   # Blick -Y: rechte Hand liegt bei -X
        sh = empty("Shoulder" + side, (sx * 1.5, 0, 1.75), hips)
        if spec.get("sleeves"):   # Aermel bis kurz vor dem Handgelenk, darunter die Hand in Hautfarbe
            rbox("Arm" + side, (0.98, 0.98, 1.6), (0, 0, -0.55), sleeve, 0.16, sh)
            rbox("Hand" + side, (0.9, 0.9, 0.5), (0, 0, -1.5), skin, 0.16, sh)
        else:
            rbox("Arm" + side, (0.98, 0.98, 2.0), (0, 0, -0.75), skin, 0.16, sh)
    for side, sx in (("R", -1), ("L", 1)):
        hp = empty("Hip" + side, (sx * 0.5, 0, 2.0), root)
        rbox("Leg" + side, (0.98, 0.98, 2.0), (0, 0, -1.0), pants, 0.14, hp)
        rbox("Shoe" + side, (1.0, 1.12, 0.36), (0, -0.05, -1.86), shoe, 0.12, hp)
    root.scale = (spec.get("scale", 1.0),) * 3
    return root


CAST = {
    "Kid": dict(skin=(0.98, 0.83, 0.62), shirt="jacket_white", sleeves=True, sleeve="jacket_white", pants="pants_white", jacket=(0.8, 0.12, 0.16),
                shoe=(0.1, 0.1, 0.12), hair=dict(kind="swoop", rgb=(0.32, 0.2, 0.12)), shades=True,
                faces={"calm": "face_kid_calm", "smug": "face_kid_smug", "angry": "face_kid_angry", "shock": "face_kid_shock",
                       "bored": "face_kid_bored", "sad": "face_kid_sad"}),
    "Mia": dict(skin=(0.98, 0.83, 0.64), shirt="knit_pink", sleeves=True, pants="denim", shoe=(0.95, 0.95, 0.97), scale=0.74,
                hair=dict(kind="long", rgb=(0.46, 0.28, 0.16)),
                faces={"happy": "face_mia_happy", "nervous": "face_mia_nervous", "shock": "face_mia_shock", "sad": "face_mia_sad",
                       "cry": "face_mia_cry"}),
    "Rick": dict(skin=(0.86, 0.64, 0.48), shirt="shirt_navy", sleeves=True, vest="vest_stripes", pants="pants_black",
                 shoe=(0.25, 0.14, 0.08), hair=dict(kind="short", rgb=(0.18, 0.12, 0.1)), boater=True, scale=1.18,
                 faces={"smug": "face_rick_smug", "laugh": "face_rick_laugh", "grin": "face_rick_grin", "angry": "face_rick_angry",
                        "shock": "face_rick_shock"}),
}


def export(path, sel=None):
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, use_selection=False,
                              export_yup=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")


def fair():
    """Die Bude "SHOCK TOWER" (Vorderkante der Theke bei y=0, Kunden stehen bei -y) und der Rummel drumherum."""
    root = empty("Fair")
    gm = mat("ground", (1, 1, 1), "ground", 0.95)
    g = rbox("Ground", (160, 160, 0.2), (0, 20, -0.1), gm, 0, root, uv=8.0)
    wall = mat("wood_wall", (1, 1, 1), "wood_wall", 0.85)
    top = mat("counter_top", (1, 1, 1), "counter_top", 0.6)
    front = mat("counter_front", (1, 1, 1), "counter_front", 0.7)
    floor = mat("wood_floor", (1, 1, 1), "wood_floor", 0.8)
    red, white, gold = mat("red", (0.82, 0.12, 0.16), rough=0.5), mat("white", (0.95, 0.94, 0.9), rough=0.5), mat("gold", (1.0, 0.78, 0.2), rough=0.35, metal=0.5)
    dark = mat("dark", (0.12, 0.12, 0.15), rough=0.5)
    b = empty("Booth", (0, 0, 0), root)
    rbox("BoothFloor", (14, 7, 0.3), (0, 3.4, 0.15), floor, 0.05, b, uv=3)
    rbox("BackWall", (14.4, 0.5, 10), (0, 6.6, 5), wall, 0.08, b, uv=4)
    for sx in (-1, 1):
        rbox("SideWall", (0.5, 7, 10), (sx * 7.2, 3.3, 5), wall, 0.08, b, uv=4)
        cyl("Post", 0.42, 11, (sx * 7.2, -0.2, 5.5), mat("post", (1, 1, 1), "awning", 0.5), b, 24, 0.05)
        sphere("PostTop", 0.55, (sx * 7.2, -0.2, 11.2), gold, b)
    rbox("Counter", (12.6, 1.4, 2.6), (0, 0.7, 1.3), front, 0.1, b, uv=3)
    rbox("CounterTop", (13.2, 1.9, 0.3), (0, 0.7, 2.75), top, 0.08, b, uv=3)
    rbox("Step", (2.6, 1.5, 1.0), (0, -1.0, 0.5), mat("step", (1, 1, 1), "wood_floor", 0.8), 0.08, b, uv=2)
    # Markise
    aw = rbox("Awning", (15.6, 3.6, 0.3), (0, 0.6, 10.4), mat("awning", (1, 1, 1), "awning", 0.6), 0.05, b, uv=2.2)
    aw.rotation_euler = (math.radians(-14), 0, 0)
    for i in range(16):
        x = -7.5 + i
        sphere("Scallop", 0.5, (x + 0.5, -1.15, 9.95), red if i % 2 == 0 else white, b, scale=(1, 0.25, 0.7))
    # Schild
    sg = plane("SignShock", 9, 2.25, (0, -1.6, 12.2), mat("sign_shock", (1, 1, 1), "sign_shock", 0.5), b)
    rbox("SignBack", (9.3, 0.25, 2.5), (0, -1.45, 12.2), red, 0.08, b)
    # Regale mit Teddys
    for z in (4.6, 6.8):
        rbox("Shelf", (12.6, 1.0, 0.25), (0, 6.0, z), wall, 0.05, b, uv=3)
    cols = ["plush_brown", "plush_pink", "plush_blue", "plush_tan"]
    k = 0
    for z in (4.75, 6.95):
        for i in range(9):
            x = -5.6 + i * 1.4
            if abs(x) < 1.0 and z > 6:
                continue
            teddy("Teddy", (x, 5.9, z), 0.62, cols[k % 4], b); k += 1
    teddy("BigTeddy", (0, 5.7, 7.05), 1.45, "plush_brown", b)
    plane("SignPrize", 4.6, 1.15, (0, 5.2, 9.55), mat("sign_prize", (1, 1, 1), "sign_prize", 0.5), b)
    # Turm (rechts hinter der Theke)
    t = empty("Tower", (4.4, 3.2, 0.3), b)
    rbox("TowerBase", (2.0, 2.0, 0.8), (0, 0, 0.4), dark, 0.1, t)
    cyl("TowerPole", 0.38, 8.4, (0, 0, 5.0), mat("metal", (0.75, 0.76, 0.8), rough=0.3, metal=0.8), t, 24, 0.02)
    for i in range(10):
        hue = (0.1 + 0.9 * i / 9)
        col = (min(1, 2 * hue), min(1, 2 * (1 - hue)), 0.08)
        rbox("Seg%d" % (i + 1), (1.2, 0.5, 0.55), (0, -0.4, 1.4 + i * 0.68), mat("seg%d" % i, col, rough=0.3, emit=col), 0.08, t)
    sphere("TopBall", 0.95, (0, 0, 9.6), mat("topball", (0.6, 0.85, 1.0), rough=0.1, emit=(0.4, 0.75, 1.0)), t)
    rbox("TimerBox", (2.2, 0.6, 1.4), (0, -0.4, 8.4), dark, 0.1, t)
    for n in ("0", "1", "8", "9", "10"):
        plane("Timer_" + n, 1.5, 1.0, (0, -0.72, 8.4), mat("timer_" + n, (1, 1, 1), "timer_" + n, 0.4), t)
    # Griffe auf der Theke
    yel = mat("grip", (1.0, 0.82, 0.15), rough=0.35)
    for side, sx in (("L", 1), ("R", -1)):
        h = empty("Handle" + side, (sx * 0.95, 0.55, 2.9), b)
        cyl("HandlePost", 0.13, 0.9, (0, 0, 0.45), mat("metal", (0.75, 0.76, 0.8), rough=0.3, metal=0.8), h, 16, 0.01)
        cyl("HandleGrip", 0.24, 0.85, (0, 0, 1.05), yel, h, 20, 0.05)
    rbox("Wire", (1.9, 0.12, 0.12), (0, 0.55, 2.95), dark, 0.04, b)
    # Dollarschein
    rbox("Dollar", (1.0, 0.5, 0.04), (0, 0.15, 2.93), mat("dollar", (0.45, 0.75, 0.42), rough=0.6), 0.01, b)
    # Hintergrund: Zelte, Riesenrad, Lichterketten
    for i, (x, y, s, tex) in enumerate([(-17, 10, 1.0, "tent_blue"), (17, 12, 1.1, "awning"), (-26, 24, 1.3, "awning"), (27, 26, 1.2, "tent_blue")]):
        tm = mat(tex + "_tent", (1, 1, 1), tex, 0.7)
        cyl("TentBody%d" % i, 4.2 * s, 5 * s, (x, y, 2.5 * s), tm, root, 32, 0.05)
        o = cyl("TentRoof%d" % i, 4.6 * s, 0.1, (x, y, 5 * s), tm, root, 32, 0)
        bm_cone(("TentCone%d" % i), 4.8 * s, 4 * s, (x, y, 5 * s + 2 * s), tm, root)
        sphere("TentFlag%d" % i, 0.4, (x, y, 9.3 * s), gold, root)
    fw = empty("Ferris", (14, 40, 16), root)
    ring = mat("ferris", (0.95, 0.95, 1.0), rough=0.4, metal=0.3)
    for k in range(48):
        a = k / 48 * 2 * math.pi
        sphere("FBulb", 0.35, (math.cos(a) * 13, 0, math.sin(a) * 13), mat("bulb_warm", (1, 0.85, 0.5), rough=0.2, emit=(1, 0.8, 0.45)), fw)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        sp = rbox("Spoke", (13, 0.3, 0.3), (math.cos(a) * 6.5, 0, math.sin(a) * 6.5), ring, 0.05, fw)
        sp.rotation_euler = (0, -a, 0)
        cab = rbox("Cabin", (2.2, 2.0, 2.2), (math.cos(a) * 13, 0, math.sin(a) * 13 - 1.5), mat("cab%d" % (k % 4), [(0.9, 0.2, 0.25), (0.2, 0.5, 0.9), (1, 0.8, 0.2), (0.3, 0.75, 0.35)][k % 4], rough=0.5), 0.3, fw)
    for sx in (-1, 1):
        lg = rbox("FLeg", (0.8, 0.8, 18), (sx * 4, 0, -8), ring, 0.1, fw)
        lg.rotation_euler = (0, math.radians(sx * 14), 0)
    # Lichterketten von den Pfosten nach aussen
    for sx in (-1, 1):
        for k in range(14):
            f = k / 13
            x = sx * (7.2 + f * 9)
            z = 11 - math.sin(f * math.pi) * 1.4 - f * 2
            sphere("Bulb", 0.2, (x, -0.2 - f * 2, z), mat("bulb_%d" % (k % 3), [(1, 0.4, 0.3), (1, 0.85, 0.4), (0.4, 0.8, 1)][k % 3], rough=0.2, emit=[(1, 0.4, 0.3), (1, 0.85, 0.4), (0.4, 0.8, 1)][k % 3]), root)
        cyl("LampPole", 0.22, 9, (sx * 16.5, -2.2, 4.5), dark, root, 16, 0.02)
        sphere("Lamp", 0.6, (sx * 16.5, -2.2, 9.3), mat("lamp", (1, 0.9, 0.7), rough=0.2, emit=(1, 0.85, 0.6)), root)
    return root


def bm_cone(name, r, h, center, m, parent):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=0.05, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    o.parent = parent; o.location = center
    me.materials.append(m)
    me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers.active.data
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl[li].uv = (math.atan2(co.y, co.x) / (2 * math.pi) * 4, co.z / h)
    for p in me.polygons:
        p.use_smooth = True
    return o


def teddy(name, loc, s, tex, parent):
    """Pluesch-Teddy (sitzend), Groesse s = Kopfhoehe"""
    t = empty(name, loc, parent)
    pm = mat(tex, (1, 1, 1), tex, 0.95)
    muzzle = mat("muzzle", (0.93, 0.84, 0.7), rough=0.9)
    k = mat("eye", (0.05, 0.04, 0.04), rough=0.2)
    sphere("Body", s * 0.62, (0, 0, s * 0.6), pm, t, scale=(1, 0.85, 1.05))
    sphere("Head", s * 0.48, (0, 0, s * 1.38), pm, t)
    for sx in (-1, 1):
        sphere("Ear", s * 0.18, (sx * s * 0.38, 0.05 * s, s * 1.75), pm, t, scale=(1, 0.6, 1))
        sphere("Arm", s * 0.18, (sx * s * 0.6, -0.1 * s, s * 0.75), pm, t, scale=(0.8, 0.8, 1.3))
        sphere("Foot", s * 0.2, (sx * s * 0.32, -0.45 * s, s * 0.18), pm, t, scale=(1, 1.3, 0.8))
        sphere("Eye", s * 0.06, (sx * s * 0.17, -s * 0.44, s * 1.47), k, t)
    sphere("Muzzle", s * 0.2, (0, -s * 0.4, s * 1.28), muzzle, t, scale=(1.1, 0.7, 0.85))
    sphere("Nose", s * 0.07, (0, -s * 0.54, s * 1.33), k, t)
    sphere("Bow", s * 0.12, (0, -s * 0.42, s * 0.98), mat("bow", (0.85, 0.1, 0.15), rough=0.5), t, scale=(1.8, 0.6, 0.9))
    return t


if __name__ == "__main__":
    for n, spec in CAST.items():
        reset()
        character(n, spec)
        export(os.path.join(OUT, n + ".glb"))
        print("Figur", n)
    reset(); fair(); export(os.path.join(OUT, "fair.glb")); print("Set fair")
