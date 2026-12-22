"""Baukasten fuer den Blender-Look: Roblox-Figuren (R15-Bloecke, biegsame Glieder), Haare aus Straehnen, Haus, Rasen, Zaun, Baeume,
Lichterkette, Licht und Kamera. 1 Einheit = 1 Stud, Z oben, Figuren schauen nach -Y."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion

TEX = "/tmp/look/tex"
rad = math.radians


def srgb(c):
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c[:3]) + (1.0,)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("Welt")
    return sc


def link(ob, coll=None):
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def coll(name, hide=False):
    c = bpy.data.collections.new(name)
    if not hide:
        bpy.context.scene.collection.children.link(c)
    return c


# ================================================================ Materialien
_img = {}


def image(path):
    if path not in _img:
        _img[path] = bpy.data.images.load(path)
    return _img[path]


class NT:
    """kleiner Helfer zum Bauen von Knotennetzen"""
    def __init__(self, tree):
        self.t = tree

    def n(self, kind, **kw):
        nd = self.t.nodes.new(kind)
        inp = kw.pop("inp", {})
        for k, v in kw.items():
            setattr(nd, k, v)
        for k, v in inp.items():
            self.put(nd.inputs[k], v)
        return nd

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(v.outputs[0], sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        nd = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(nd.inputs[0], a); self.put(nd.inputs[1], b)
        if c is not None:
            self.put(nd.inputs[2], c)
        return nd.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        nd = self.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        self.put(nd.inputs[0], f); self.put(nd.inputs[6], a); self.put(nd.inputs[7], b)
        return nd.outputs[2]

    def noise(self, scale, detail=4, rough=.55, vec=None, dist=0.0):
        nd = self.n("ShaderNodeTexNoise", inp={"Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})
        if vec is not None:
            self.put(nd.inputs["Vector"], vec)
        return nd.outputs[0]

    def ramp(self, f, *stops):
        nd = self.n("ShaderNodeValToRGB")
        self.put(nd.inputs[0], f)
        el = nd.color_ramp.elements
        while len(el) < len(stops):
            el.new(.5)
        for e, (p, c) in zip(el, stops):
            e.position = p; e.color = c if len(c) == 4 else (*c, 1)
        return nd.outputs[0]

    def bump(self, h, strength=.3, dist=.02):
        return self.n("ShaderNodeBump", inp={"Height": h, "Strength": strength, "Distance": dist}).outputs[0]

    def coord(self, which="Object"):
        return self.n("ShaderNodeTexCoord").outputs[which]

    def mapping(self, vec, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        return self.n("ShaderNodeMapping", inp={"Vector": vec, "Scale": scale, "Location": loc, "Rotation": rot}).outputs[0]


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = NT(m.node_tree)
    return m, nt, m.node_tree.nodes["Principled BSDF"]


def plain(name, col, rough=.55, metal=0.0, bump=0.0, emit=None, power=0.0, coat=0.0, var=0.0, scale=6):
    m, t, b = material(name)
    c = srgb(col)
    b.inputs["Base Color"].default_value = c
    if var:
        n = t.noise(scale, 5, .6, t.coord())
        dark = tuple(x * (1 - var) for x in c[:3]) + (1,)
        lite = tuple(min(1, x * (1 + var * .7)) for x in c[:3]) + (1,)
        t.put(b.inputs["Base Color"], t.ramp(n, (.3, dark), (.7, lite)))
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if bump:
        t.put(b.inputs["Normal"], t.bump(t.noise(60, 4, .6, t.coord()), bump, .01))
    if emit:
        b.inputs["Emission Color"].default_value = srgb(emit)
        b.inputs["Emission Strength"].default_value = power
    return m


def cloth(name, tex, weave=.12, rough=.82, sheen=.25, skin_below=None):
    """Stoff mit gemalter Textur (UV-Atlas), feiner Webung und weichem Schimmer"""
    m, t, b = material(name)
    im = t.n("ShaderNodeTexImage", image=image(os.path.join(TEX, tex + ".png")), interpolation="Cubic")
    t.put(b.inputs["Base Color"], im.outputs[0])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Sheen Weight"].default_value = sheen
    b.inputs["Sheen Roughness"].default_value = .5
    o = t.coord("UV")
    w = t.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", inp={"Vector": t.mapping(o, (4, 1, 1)), "Scale": 70, "Distortion": 1.2, "Detail": 1})
    soft = t.noise(3.2, 3, .5, t.coord(), .6)
    h = t.math("ADD", t.math("MULTIPLY", w.outputs[1], .16), soft)
    t.put(b.inputs["Normal"], t.bump(h, weave, .10))
    return m


def skin(name, col, face=None, r=.62, zc=0.0):
    """Haut; face = Gesichtsbild, von vorn aufgelegt (Objektkoordinaten des Kopfes). Eine Liste = mehrere Gesichter, umschaltbar mit
    Figure.face(): das erste ist die Ruhe, die anderen liegen auf Schaltern (Wert-Knoten 'Gesicht_<name>')."""
    m, t, b = material(name)
    c = srgb(col)
    base = t.ramp(t.noise(2.2, 3, .5, t.coord()), (.3, tuple(x * .95 for x in c[:3])), (.75, tuple(min(1, x * 1.04) for x in c[:3])))
    if face:
        o = t.n("ShaderNodeSeparateXYZ", inp={0: t.coord()})
        s = 1 / (r * 2 * 1.5)                                    # Bild = 1,5 Kopfbreiten
        v = t.n("ShaderNodeCombineXYZ", inp={0: t.math("MULTIPLY_ADD", o.outputs[0], s, .5), 1: t.math("MULTIPLY_ADD", t.math("SUBTRACT", o.outputs[2], zc), s, .5)})
        fcol = falp = None
        for fn in ([face] if isinstance(face, str) else face):
            im = t.n("ShaderNodeTexImage", image=image(os.path.join(TEX, "g_" + fn + ".png")), extension="CLIP", interpolation="Cubic", inp={0: v})
            if fcol is None:
                fcol, falp = im.outputs[0], im.outputs[1]
                continue
            sw = t.n("ShaderNodeValue"); sw.name = "Gesicht_" + fn; sw.outputs[0].default_value = 0
            fcol = t.mix(sw.outputs[0], fcol, im.outputs[0])
            falp = t.math("ADD", t.math("MULTIPLY", falp, t.math("SUBTRACT", 1.0, sw.outputs[0])), t.math("MULTIPLY", im.outputs[1], sw.outputs[0]))
        front = t.math("LESS_THAN", o.outputs[1], -.02)
        a = t.math("MULTIPLY", falp, front)
        base = t.mix(a, base, fcol)
        t.put(b.inputs["Roughness"], t.math("MULTIPLY_ADD", a, -.1, .48))
    else:
        b.inputs["Roughness"].default_value = .48
    t.put(b.inputs["Base Color"], base)
    b.inputs["Subsurface Weight"].default_value = .10
    b.inputs["Subsurface Radius"].default_value = (.12, .05, .03)
    b.inputs["Specular IOR Level"].default_value = .38
    t.put(b.inputs["Normal"], t.bump(t.noise(34, 3, .5, t.coord()), .04, .02))
    return m


def wood(name, light="#c08a52", dark="#7a4d28", rough=.5, scale=1.0, axis="X", wear=.35):
    m, t, b = material(name)
    o = t.coord()
    rnd = t.n("ShaderNodeObjectInfo").outputs["Random"]
    off = t.n("ShaderNodeCombineXYZ", inp={0: t.math("MULTIPLY", rnd, 37), 1: t.math("MULTIPLY", rnd, 91), 2: t.math("MULTIPLY", rnd, 53)})
    v = t.n("ShaderNodeVectorMath", operation="ADD", inp={0: o, 1: off.outputs[0]}).outputs[0]
    st = {"X": (.16, 2.2, 2.2), "Y": (2.2, .16, 2.2), "Z": (2.2, 2.2, .16)}[axis]
    g = t.noise(3.4 * scale, 8, .62, t.mapping(v, st), .9)
    fine = t.noise(26 * scale, 4, .7, t.mapping(v, tuple(x * .5 for x in st)), .2)
    f = t.math("ADD", t.math("MULTIPLY", g, .8), t.math("MULTIPLY", fine, .28))
    col = t.ramp(f, (.34, srgb(dark)), (.52, srgb(light)), (.72, tuple(min(1, x * 1.18) for x in srgb(light)[:3])))
    col = t.mix(t.math("MULTIPLY", rnd, .28), col, srgb(dark), "MULTIPLY")
    t.put(b.inputs["Base Color"], col)
    t.put(b.inputs["Roughness"], t.math("MULTIPLY_ADD", fine, .3, rough - .12))
    t.put(b.inputs["Normal"], t.bump(f, wear, .03))
    return m


def painted(name, col, rough=.45, chips=.0):
    m, t, b = material(name)
    o = t.coord()
    rnd = t.n("ShaderNodeObjectInfo").outputs["Random"]
    c = srgb(col)
    n = t.noise(1.6, 6, .6, o)
    base = t.ramp(n, (.3, tuple(x * .86 for x in c[:3])), (.7, c))
    base = t.mix(t.math("MULTIPLY", rnd, .10), base, (0, 0, 0, 1))
    t.put(b.inputs["Base Color"], base)
    b.inputs["Roughness"].default_value = rough
    g = t.noise(5, 6, .6, t.mapping(o, (.2, 3, 3)))
    t.put(b.inputs["Normal"], t.bump(g, .14, .02))
    return m


# ================================================================ Netze
def mesh_obj(name, bm, mats=(), smooth=True, c=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    if smooth:
        me.shade_smooth()
    return link(bpy.data.objects.new(name, me), c)


def rbox(name, size, loc=(0, 0, 0), bev=.06, seg=3, mat=None, rot=(0, 0, 0), c=None, cuts=0):
    """Quader mit runden Kanten"""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bev = min(bev, min(size) * .49)
    if bev > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=seg, profile=.5, affect="EDGES")
    for k in range(cuts):
        z = -size[2] / 2 + size[2] * (k + 1) / (cuts + 1)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z), plane_no=(0, 0, 1))
    ob = mesh_obj(name, bm, [mat] if mat else [], True, c)
    ob.location = loc; ob.rotation_euler = rot
    md = ob.modifiers.new("wn", "WEIGHTED_NORMAL"); md.keep_sharp = False
    return ob


def tube(name, pts, r, mat=None, c=None, res=8, cyclic=False, taper=None):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = max(1, res // 4); cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if len(pts) > 2 else "POLY"); sp.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(sp.points, pts)):
        p.co = (*q, 1); p.radius = taper[i] if taper else 1
    if len(pts) > 2:
        sp.order_u = min(4, len(pts)); sp.use_endpoint_u = True; sp.resolution_u = 8
    sp.use_cyclic_u = cyclic
    if mat:
        cu.materials.append(mat)
    return link(bpy.data.objects.new(name, cu), c)


def lathe(name, prof, mat=None, c=None, n=48, loc=(0, 0, 0)):
    """Drehkoerper aus (r, z)"""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z)) for k in range(n)] if r > 1e-5 else [bm.verts.new((0, 0, z))] for r, z in prof]
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            q = [a[k % len(a)], a[(k + 1) % len(a)], b[(k + 1) % len(b)], b[k % len(b)]]
            q = list(dict.fromkeys(q))
            if len(q) > 2:
                bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_obj(name, bm, [mat] if mat else [], True, c); ob.location = loc
    return ob


# ================================================================ Figuren
class Figure:
    """R15-Blockfigur mit Skelett. g = {torso_w, torso_h, torso_d, arm, leg, head} in Studs vor der Skalierung."""

    def __init__(self, name, texs, skin_col, face, scale=1.0, tw=2.0, td=1.0, th=2.0, aw=1.0, al=2.35, lw=1.0, ll=2.1, hr=.62, hh=1.18, neck=.0):
        self.name, self.s, self.dim = name, scale, dict(tw=tw, td=td, th=th, aw=aw, al=al, lw=lw, ll=ll, hr=hr, hh=hh)
        self.coll = coll(name)
        arm = bpy.data.armatures.new(name); self.rig = link(bpy.data.objects.new(name, arm), self.coll)
        self.rig.scale = (scale,) * 3
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        eb = arm.edit_bones

        def bone(n, a, b, parent=None, connect=False):
            e = eb.new(n); e.head, e.tail = a, b; e.roll = 0
            if parent:
                e.parent = eb[parent]; e.use_connect = connect
            return e
        z0 = ll
        bone("root", (0, 0, z0), (0, 0, z0 + .4)); bone("spine", (0, 0, z0 + .45), (0, 0, z0 + th), "root"); bone("head", (0, 0, z0 + th), (0, 0, z0 + th + hh), "spine")
        zs = z0 + th - .5 * aw                                       # Schulter-Drehpunkt
        for s, k in ((1, "L"), (-1, "R")):                           # +X = links der Figur (schaut nach -Y)
            x = s * (tw / 2 + aw / 2)
            bone("arm" + k, (x, 0, zs), (x, .02, zs - (al - .5 * aw) * .47), "spine"); bone("fore" + k, eb["arm" + k].tail, (x, 0, zs - (al - .5 * aw) + .12), "arm" + k, True)
            x = s * tw / 4
            bone("leg" + k, (x, 0, z0), (x, -.02, z0 - ll * .47), "root"); bone("shin" + k, eb["leg" + k].tail, (x, 0, .05), "leg" + k, True)
        bpy.ops.object.mode_set(mode="OBJECT")
        g = .012
        self._part("torso", (tw - g, td, th), (0, 0, z0 + th / 2), cloth(name + "_torso", texs[0]), [("root", z0 + .1, "spine", z0 + .8)], .11)
        for s, k in ((1, "L"), (-1, "R")):
            x = s * (tw / 2 + aw / 2)
            self._part("arm" + k, (aw - g, min(aw, max(td, aw)), al), (x, 0, z0 + th - al / 2), cloth(name + "_arm" + k, texs[1], .08, .62, .1), [("fore" + k, self._bz("arm" + k) - .3, "arm" + k, self._bz("arm" + k) + .3)], .13)
            x = s * tw / 4
            self._part("leg" + k, (tw / 2 - g, td * .98, ll), (x, 0, ll / 2), cloth(name + "_leg" + k, texs[2]), [("shin" + k, self._bz("leg" + k) - .3, "leg" + k, self._bz("leg" + k) + .3)], .11)
        # Kopf: klassischer runder Zylinder mit weichen Kanten
        b, prof = .30, [(0, 0)]
        prof += [(hr - b + b * math.sin(a), b - b * math.cos(a)) for a in np.linspace(0, math.pi / 2, 9)]
        prof += [(hr, z) for z in np.linspace(b, hh - b, 6)[1:-1]]
        prof += [(hr - b + b * math.cos(a), hh - b + b * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)] + [(0, hh)]
        self.head = lathe(name + "_kopf", prof, skin(name + "_haut", skin_col, face, hr, hh * .5), self.coll, 64)
        self._to_bone(self.head, "head", Matrix.Translation((0, 0, z0 + th)))
        self.z_head = z0 + th

    def _bz(self, b):
        return self.rig.data.bones[b].tail_local.z

    def _part(self, name, size, loc, mat, weights, bev):
        ob = rbox(self.name + "_" + name, size, (0, 0, 0), bev, 5, mat, c=self.coll, cuts=22)
        me = ob.data
        uv = me.uv_layers.new(name="UV")
        for p in me.polygons:
            n = p.normal
            k = 0 if -n.y >= abs(n.x) - .001 else (2 if n.y >= abs(n.x) else (1 if n.x > 0 else 3))
            for li in p.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co
                h = {0: v.x / size[0] + .5, 2: -v.x / size[0] + .5, 1: v.y / size[1] + .5, 3: -v.y / size[1] + .5}[k]
                uv.data[li].uv = ((k + min(.995, max(.005, h))) / 4, min(.997, max(.003, v.z / size[2] + .5)))
        for v in me.vertices:
            v.co += Vector(loc)
        lo, za, hi, zb = weights[0]
        A, B = ob.vertex_groups.new(name=lo), ob.vertex_groups.new(name=hi)
        for v in me.vertices:
            w = min(1, max(0, (v.co.z - za) / (zb - za))); w = w * w * (3 - 2 * w)
            if w < 1: A.add([v.index], 1 - w, "REPLACE")
            if w > 0: B.add([v.index], w, "REPLACE")
        ob.parent = self.rig
        md = ob.modifiers.new("rig", "ARMATURE"); md.object = self.rig; md.use_deform_preserve_volume = True
        ob.modifiers.move(1, 0)
        cs = ob.modifiers.new("glatt", "CORRECTIVE_SMOOTH"); cs.iterations = 14; cs.smooth_type = "LENGTH_WEIGHTED"; cs.factor = .6; cs.rest_source = "ORCO"   # Knick ohne Zacken
        ob.modifiers.move(len(ob.modifiers) - 1, 1)
        setattr(self, name, ob)
        return ob

    def _to_bone(self, ob, bone, m):
        """ob (Koordinaten m im Ruhezustand der Figur) an einen Knochen haengen"""
        b = self.rig.data.bones[bone]
        ob.parent = self.rig; ob.parent_type = "BONE"; ob.parent_bone = bone
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted() @ m
        return ob

    def on_head(self, ob, m=None):
        return self._to_bone(ob, "head", Matrix.Translation((0, 0, self.z_head)) @ (m or Matrix.Identity(4)))

    def place(self, x, y, z=0.0, yaw=0.0):
        self.rig.location = (x, y, z); self.rig.rotation_euler = (0, 0, rad(yaw))
        return self

    def rot(self, bone, x=0, y=0, z=0):
        """Drehung in Figuren-Achsen (Grad): x = vor/zurueck, y = seitlich kippen, z = drehen"""
        pb = self.rig.pose.bones[bone]
        r = self.rig.data.bones[bone].matrix_local.to_3x3()
        q = Euler((rad(x), rad(y), rad(z)), "XYZ").to_matrix()
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = (r.inverted() @ q @ r).to_quaternion()
        return self

    def key(self, f, bone, x=0, y=0, z=0):
        """rot + Schluesselbild"""
        self.rot(bone, x, y, z); self.rig.pose.bones[bone].keyframe_insert("rotation_quaternion", frame=f)
        return self

    def face(self, f, kind=None):
        """ab Bild f dieses Gesicht (None = das erste, die Ruhe)"""
        nt = self.head.data.materials[0].node_tree
        for n in nt.nodes:
            if n.name.startswith("Gesicht_"):
                n.outputs[0].default_value = 1.0 if n.name == "Gesicht_" + str(kind) else 0.0
                n.outputs[0].keyframe_insert("default_value", frame=f)
        return self

    def shift(self, bone, x=0, y=0, z=0):
        """Knochen in Figuren-Achsen verschieben (Studs)"""
        self.rig.pose.bones[bone].location = self.rig.data.bones[bone].matrix_local.to_3x3().inverted() @ Vector((x, y, z))
        return self

    def reach(self, side, target, pole=None, chain="arm"):
        """Hand (oder Fuss) an einen Weltpunkt legen"""
        fore = {"arm": "fore", "leg": "shin"}[chain] + side
        e = link(bpy.data.objects.new(self.name + "_ziel_" + chain + side, None), self.coll); e.location = target
        k = self.rig.pose.bones[fore].constraints.new("IK"); k.target = e; k.chain_count = 2
        if pole:
            p = link(bpy.data.objects.new(self.name + "_pol_" + chain + side, None), self.coll); p.location = pole
            k.pole_target = p; k.pole_angle = rad(90)
        return e


# ================================================================ Haare: Straehnen auf dem Kopf
def hair(name, strands, mat, c=None):
    """strands: Liste (Punkte, Breite, Dicke, Normalen-Zentrum) -> flache, spitz zulaufende Straehnen wie bei UGC-Haaren"""
    bm = bmesh.new()
    prof = [(math.cos(a), math.sin(a) * (1 if math.sin(a) > 0 else .35)) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    for pts, w, th, cen in strands:
        P = [Vector(p) for p in pts]
        n = 12                                                    # Catmull-Rom durch die Punkte
        Q = []
        ext = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
        for i in range(1, len(ext) - 2):
            for k in range(n):
                t = k / n
                a, b_, c_, d_ = ext[i - 1:i + 3]
                Q.append(.5 * ((2 * b_) + (-a + c_) * t + (2 * a - 5 * b_ + 4 * c_ - d_) * t * t + (-a + 3 * b_ - 3 * c_ + d_) * t ** 3))
        Q.append(P[-1])
        prev = None
        m = len(Q)
        for i, q in enumerate(Q):
            t = i / (m - 1)
            T = (Q[min(i + 1, m - 1)] - Q[max(i - 1, 0)]).normalized()
            N = (q - Vector(cen)); N = (N - T * N.dot(T)).normalized()
            B = T.cross(N)
            f = min(1, t / .12 + .55) * (1 - max(0, (t - .45) / .55) ** 1.8)
            f = max(f, .02)
            ring = [bm.verts.new(q + B * (x * w * f) + N * (y * th * (.35 + .65 * f))) for x, y in prof]
            if prev:
                for k in range(len(ring)):
                    bm.faces.new((prev[k], prev[(k + 1) % len(ring)], ring[(k + 1) % len(ring)], ring[k]))
            prev = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_obj(name, bm, [mat], True, c)


def hair_mat(name, col, tip=None, rough=.38):
    m, t, b = material(name)
    o = t.coord()
    st = t.noise(9, 5, .6, t.mapping(o, (3, 3, .6)))
    c = srgb(col); tp = srgb(tip or col)
    t.put(b.inputs["Base Color"], t.ramp(st, (.32, tuple(x * .55 for x in c[:3])), (.55, c), (.8, tuple(min(1, x * 1.25) for x in tp[:3]))))
    b.inputs["Roughness"].default_value = rough
    b.inputs["Anisotropic"].default_value = .5
    b.inputs["Specular IOR Level"].default_value = .6
    t.put(b.inputs["Normal"], t.bump(t.noise(22, 4, .6, t.mapping(o, (4, 4, .5))), .25, .03))
    return m
