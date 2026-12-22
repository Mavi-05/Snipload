# Bewegungs-Probe (laeuft in garten.py mit film=1): 5,5 s, vier Einstellungen, 30 Bilder/s
E_ = 165
sc.frame_start, sc.frame_end = 1, E_; r.fps = 30


def empty(name, loc, objs=()):
    e = link(bpy.data.objects.new(name, None), essen); e.location = loc; bpy.context.view_layer.update()
    for o in objs:
        o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted()
    return e


def wob(f, a=1.0, s=0.0):                                         # Zittern: schnell, klein, jedes Mal anders
    return a * (.6 * math.sin(f * 1.9 + s) + .4 * math.sin(f * 3.1 + 2 * s + 1) + .3 * math.sin(f * .7 + s * 3))


def kl(o, f, loc=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert("location", frame=f)
    if rot is not None: o.rotation_euler = [rad(q) for q in rot]; o.keyframe_insert("rotation_euler", frame=f)


SLAM = 122                                                        # in diesem Bild knallt es
# --- Haende: gemeinsamer Punkt, an dem beide Arme haengen
cz = empty("Klammer", tuple(CL), (ikO, ikR))
for f in range(1, SLAM - 8):
    q = f / SLAM; push = .16 * math.sin(f * .11) - .10 * max(0, math.sin((f - 60) * .05))
    kl(cz, f, CL + Vector((wob(f, .012), push + wob(f, .014, 2), -.05 * abs(push) + wob(f, .012, 4))))
kl(cz, SLAM - 5, CL + Vector((.02, .30, .10)))                    # Ausholen
kl(cz, SLAM - 3, CL + Vector((.04, .22, .14)))
D_ = Vector((.30, -.46, -.74))
kl(cz, SLAM, CL + D_); kl(cz, SLAM + 2, CL + D_ + Vector((0, .02, .09))); kl(cz, SLAM + 5, CL + D_); kl(cz, E_, CL + D_ + Vector((0, 0, .01)))

# --- Oma: ganz ruhig, blinzelt, zwinkert in die Kamera, zieht durch, jubelt
for f in range(1, SLAM - 6, 3):
    oma.key(f, "spine", 8 + wob(f, .35), 0, wob(f, .3, 1))
for f, x, y, z in ((1, -4, -5, -24), (30, -4, -3, -22), (50, -4, -5, -24), (62, -4, -4, -24), (66, -2, -9, -46), (84, -2, -10, -48), (90, -4, -5, -24), (SLAM - 6, -4, -5, -24), (SLAM - 1, 6, 4, -14), (SLAM + 6, -10, -6, -34), (SLAM + 12, -7, -9, -38), (E_, -7, -10, -40)):
    oma.key(f, "head", x, y, z)
oma.key(SLAM - 5, "spine", 2, 0, -6); oma.key(SLAM, "spine", 27, 0, 16); oma.key(SLAM + 6, "spine", 23, 0, 14); oma.key(E_, "spine", 22, 0, 14)
oma.face(1); oma.face(22, "granny_blink"); oma.face(25); oma.face(68, "granny_wink"); oma.face(83); oma.face(SLAM - 1, "granny_win")

# --- Rick: kaempft, merkt es, wird umgerissen
for f in range(1, SLAM - 6, 2):
    rick.key(f, "spine", 18 + wob(f, .9), wob(f, .5, 3), wob(f, .6, 5)); rick.key(f, "head", -8 + wob(f, 1.8, 2), 7 + wob(f, 1.5, 1), 22 + wob(f, 1.6))
rick.key(SLAM - 4, "spine", 12, 0, 0).key(SLAM - 4, "head", -14, 4, 20)
rick.key(SLAM, "spine", 31, -8, 14).key(SLAM + 1, "head", 16, 12, 26); rick.key(SLAM + 5, "spine", 27, -7, 12).key(SLAM + 6, "head", -4, 10, 20)
rick.key(E_, "spine", 28, -7, 12).key(E_, "head", -6, 10, 22)
rick.face(1); rick.face(30, "rick_strain2"); rick.face(44); rick.face(SLAM - 24, "rick_strain2"); rick.face(SLAM - 14, "rick_shock")

# --- Kappe fliegt hoch und landet schief
kp = [o for o in rick.coll.objects if o.name.split(".")[0] in ("Kappe", "Schirm", "Knopf")]
ce = link(bpy.data.objects.new("Kappe_halter", None), rick.coll); rick.on_head(ce); M0 = ce.matrix_basis.copy()
for o in kp:
    m_ = M0.inverted() @ o.matrix_basis; o.parent, o.parent_type, o.parent_bone = ce, "OBJECT", ""; o.matrix_parent_inverse = Matrix.Identity(4); o.matrix_basis = m_
ce.rotation_mode = "QUATERNION"
for f, z, rx, ry, dy in ((1, 0, 0, 0, 0), (SLAM, 0, 0, 0, 0), (SLAM + 5, .62, -16, 8, .05), (SLAM + 8, .74, -10, 16, .05), (SLAM + 13, .04, 13, 9, -.08), (SLAM + 15, .10, 9, 8, -.06), (SLAM + 17, .03, 13, 9, -.08), (E_, .03, 13, 9, -.08)):
    ce.matrix_basis = M0 @ Matrix.Translation((0, dy, z)) @ Euler((rad(rx), rad(ry), 0)).to_matrix().to_4x4()
    ce.keyframe_insert("location", frame=f); ce.keyframe_insert("rotation_quaternion", frame=f)

# --- Zuschauer
for f in range(1, SLAM - 1, 10):
    held.key(f, "head", 5 + wob(f, 1.2), 4 + wob(f, 1.5, 1), 6 * math.sin(f * .06)); papa.key(f, "head", 6 + wob(f, 1.2, 4), -5 + wob(f, 1.2, 5), -4 + 7 * math.sin(f * .07 + 1))
papa.face(1); papa.face(36, "dad_blink"); papa.face(39); papa.face(SLAM, "dad_shock"); held.face(1); held.face(SLAM + 1, "hero_wow")
for s, k in ((1, "L"), (-1, "R")):
    for f, a, b_, c_ in ((1, -8, -6 * s, -16), (SLAM + 1, -8, -6 * s, -16), (SLAM + 7, -178, -16 * s, -10), (SLAM + 11, -165, -20 * s, -34), (SLAM + 17, -176, -15 * s, -8), (SLAM + 24, -165, -20 * s, -34), (SLAM + 31, -176, -15 * s, -8), (E_, -166, -20 * s, -32)):
        held.key(f, "arm" + k, a, b_, 0).key(f, "fore" + k, c_)
    for f, a, b_, c_ in ((1, -14, -6 * s, -30), (SLAM + 2, -14, -6 * s, -30), (SLAM + 10, -140, 22 * s, -84), (E_, -138, 22 * s, -86)):
        papa.key(f, "arm" + k, a, b_, 0).key(f, "fore" + k, c_)
held.key(SLAM + 1, "head", 5, 4, 0).key(SLAM + 8, "head", -12, -4, 0).key(E_, "head", -9, 5, 6); papa.key(SLAM + 2, "head", 6, -5, -4).key(SLAM + 9, "head", 10, 0, 4).key(E_, "head", 8, 4, 4)

# --- alles auf dem Tisch springt hoch
nm = lambda o: o.name.split(".")[0]
jar = empty("E_glas", (JX, JY, TZ), [o for o in essen.objects if nm(o) in ("Glas", "Lake", "Gurke", "Etikett", "Etikett2")])
ket = empty("E_ketchup", (.62, -1.22, TZ + .2), [o for o in essen.objects if nm(o) in ("Ketchup", "Tuelle")])
lid = empty("E_deckel", (JX + .62, JY - .25, TZ), [o for o in essen.objects if nm(o) == "Deckel"])
keys = empty("E_schluessel", (KX, KY, TZ), [o for o in essen.objects if nm(o) in ("Ring", "Bart", "Kopf", "Anhaenger")])
P0 = {e.name: e.location.copy() for e in (jar, ket, lid, keys)}
for e, up, dx, dy, a, b_, c_ in ((jar, .34, -.10, -.02, 6, -9, 14), (lid, .9, .05, -.05, 170, 200, 40), (keys, .55, -.25, -.06, 30, -40, 120)):
    p = P0[e.name]; end = p + Vector((dx, dy, 0)); er = (0, 0, c_)
    kl(e, 1, p, (0, 0, 0)); kl(e, SLAM, p, (0, 0, 0)); kl(e, SLAM + 6, p.lerp(end, .55) + Vector((0, 0, up)), (a, b_, c_ * .5))
    kl(e, SLAM + 12, end, (360 if e is lid else 0, 0, er[2])); kl(e, SLAM + 14, end + Vector((0, 0, up * .16)), (360 if e is lid else 0, 4, er[2])); kl(e, SLAM + 16, end, (360 if e is lid else 0, 0, er[2]))

# --- Ricks Faust landet auf der Ketchup-Flasche
kl(ket, 1, P0[ket.name], (0, 0, 0)); ket.scale = (1, 1, 1); ket.keyframe_insert("scale", frame=SLAM - 1); ket.scale = (1.35, 1.35, .22); ket.keyframe_insert("scale", frame=SLAM); kl(ket, SLAM - 1, P0[ket.name]); kl(ket, SLAM, P0[ket.name] - Vector((0, 0, .15)))
rk = random.Random(12)
for i in range(46):
    r_ = rk.uniform(.035, .10) * (1.5 if i < 6 else 1)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r_); o_ = mesh_obj("Spritzer", bm, [kr], True, essen)
    a_ = rk.uniform(-2.9, .1); sp = rk.uniform(.6, 3.4); v_ = Vector((math.cos(a_) * sp, math.sin(a_) * sp * .55, rk.uniform(1.6, 5.4))); p0_ = P0[ket.name] + Vector((math.cos(a_) * .2, -.15, -.05)); land = None
    o_.scale = (.001,) * 3; o_.keyframe_insert("scale", frame=SLAM - 1); o_.location = p0_; o_.keyframe_insert("location", frame=SLAM - 1)
    for f in range(SLAM, SLAM + 34, 1):
        q = (f - SLAM + .5) / 30; p = p0_ + v_ * q + Vector((0, 0, -9.0 * q * q)); vz = v_ + Vector((0, 0, -18 * q))
        on = abs(p.x) < 1.18 and -1.78 < p.y < 2.7
        if vz.z < 0 and p.z < TZ + .012 and on and land is None:
            land = f; o_.location = Vector((p.x, p.y, TZ + .008)); o_.scale = (1.7, 1.5, .22)
        elif land is None:
            o_.location = p; st__ = 1 + min(.8, vz.length * .10); o_.rotation_mode = "QUATERNION"; o_.rotation_quaternion = vz.to_track_quat("Z", "Y"); o_.scale = (1 / math.sqrt(st__), 1 / math.sqrt(st__), st__); o_.keyframe_insert("rotation_quaternion", frame=f)
        else:
            o_.rotation_quaternion = (1, 0, 0, 0); o_.keyframe_insert("rotation_quaternion", frame=f)
        o_.keyframe_insert("location", frame=f); o_.keyframe_insert("scale", frame=f)
        if land is not None and f > land:
            break
for x, y, s_ in ((.62, -1.5, .30), (.30, -1.62, .17), (.98, -1.60, .20), (.80, -1.70, .13)):   # Pfuetze quillt vor der Faust heraus
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1); o_ = mesh_obj("Pfuetze", bm, [kr], True, essen); o_.location = (x, y, TZ + .004)
    for f, q in ((SLAM - 1, .001), (SLAM + 2, .75), (SLAM + 12, 1.0), (E_, 1.06)):
        o_.scale = (s_ * q, s_ * q * .8, .05 * min(1, q)); o_.keyframe_insert("scale", frame=f)

# --- der Held springt vor Freude
h0 = held.rig.location.copy()
for f, z in ((1, 0), (SLAM + 3, 0), (SLAM + 5, -.10), (SLAM + 11, 1.05), (SLAM + 17, 0), (SLAM + 19, -.10), (SLAM + 25, .95), (SLAM + 31, 0), (SLAM + 33, -.08), (SLAM + 39, .8), (E_, .55)):
    held.rig.location = h0 + Vector((-.10 if f > SLAM else 0, 0, z)); held.rig.keyframe_insert("location", frame=f)

# --- Kameras
def camera(name, f0, fov, fst, pts, focus, shake=0.0):
    """pts: (Bild, Ort, Ziel); focus: Punkt oder Objekt"""
    d_ = bpy.data.cameras.new(name); c_ = link(bpy.data.objects.new(name, d_), env)
    d_.sensor_fit = "VERTICAL"; d_.sensor_height = 36; d_.lens = 36 / (2 * math.tan(rad(fov) / 2)); d_.dof.use_dof = True; d_.dof.aperture_fstop = fst; d_.dof.aperture_blades = 7
    c_.rotation_mode = "QUATERNION"
    for f in range(pts[0][0], pts[-1][0] + 1):
        i = max(k for k in range(len(pts)) if pts[k][0] <= f); a_ = pts[i]; b_ = pts[min(i + 1, len(pts) - 1)]
        q = 0 if a_ is b_ else (f - a_[0]) / (b_[0] - a_[0])
        p, z = Vector(a_[1]).lerp(Vector(b_[1]), q), Vector(a_[2]).lerp(Vector(b_[2]), q)
        k = .004 + (.16 * math.exp(-(f - SLAM) / 5) if shake and f >= SLAM else 0)
        p += Vector((wob(f * .5, k, 1), 0, wob(f * .5, k, 7))); z += Vector((wob(f * .8, k, 3), 0, wob(f * .8, k * 1.4, 5)))
        c_.location = p; c_.rotation_quaternion = (z - p).to_track_quat("-Z", "Y"); c_.keyframe_insert("location", frame=f); c_.keyframe_insert("rotation_quaternion", frame=f)
        d_.dof.focus_distance = (Vector(focus) - p).length; d_.dof.keyframe_insert("focus_distance", frame=f)
    mk = sc.timeline_markers.new(name, frame=f0); mk.camera = c_
    return c_


def kopf(fig, f):
    sc.frame_set(f); pb = fig.rig.pose.bones["head"]; return fig.rig.matrix_world @ ((pb.head + pb.tail) / 2)


camera("K1", 1, 38.5, .27, [(1, cp, ct), (54, cp + Vector((.25, 1.5, .02)), ct + Vector((0, 0, .06)))], (0, -.35, 3.6))
ho, hr_ = kopf(oma, 75), kopf(rick, 95)
camera("K2", 55, 34, .30, [(55, ho + Vector((1.5, -5.2, -.05)), ho + Vector((.28, 0, -.22))), (84, ho + Vector((1.3, -4.5, .0)), ho + Vector((.20, 0, -.16)))], ho + Vector((.1, -.6, 0)))
camera("K3", 85, 34, .32, [(85, hr_ + Vector((-1.9, -5.8, -.15)), hr_ + Vector((-.22, 0, -.12))), (111, hr_ + Vector((-1.5, -4.6, .0)), hr_ + Vector((-.08, 0, .0)))], hr_ + Vector((-.25, -.65, 0)))
camera("K4", 112, 42, .30, [(112, (-1.1, -10.6, 3.0), (.10, .3, 3.75)), (SLAM + 4, (-1.05, -10.4, 3.0), (.08, .3, 3.78)), (E_, (-1.0, -10.2, 3.05), (.05, .3, 4.05))], (0, -.6, 3.6), 1)
if hasattr(bpy.types, "Action"):                                  # Gesichter hart umschalten, nicht ueberblenden
    for mt in bpy.data.materials:
        ad = mt.node_tree.animation_data if mt.node_tree else None
        if ad and ad.action:
            for lay in ad.action.layers:
                for st_ in lay.strips:
                    for cb in st_.channelbags:
                        for fc in cb.fcurves:
                            for kp_ in fc.keyframe_points:
                                kp_.interpolation = "CONSTANT"
r.use_motion_blur = True; r.motion_blur_shutter = .35
